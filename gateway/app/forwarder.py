"""北向补传（store-and-forward）：断网期间数据留在 SQLite，恢复后按顺序补发。

为什么不用内存队列：
    断网可能持续很久，甚至中间重启；内存队列会丢。SQLite 的 fwd 列就是队列本身，
    重启后 pending 依然在，天然满足"断电不丢、恢复补传"。

可靠性：
    QoS1 发布 + wait_for_publish 确认，确认成功的才置 fwd=1；失败留在库里下一轮重试。
    顺序按 rowid 递增，保证云端收到的数据时间有序。
"""

import json
import threading
import time

import paho.mqtt.client as mqtt

from app.mqtt_link import build_payload


class Forwarder:
    def __init__(self, cfg, store):
        self.cfg = cfg
        self.store = store
        self.client = None
        self.connected = False
        self.topic = cfg.CLOUD_TOPIC
        self.topic_alarm = getattr(cfg, "CLOUD_ALARM_TOPIC", self.topic)
        self.sent_total = 0
        self.last_sent_ts = 0.0
        self.last_error = ""
        self.aggregated_total = 0
        self.cloud_samples_total = 0
        self.last_batch = 0
        self._stop = threading.Event()
        self._thread = None

    # ---------------------------- 生命周期 ----------------------------
    def start(self):
        if not self.cfg.CLOUD_ENABLED:
            print("[CLOUD] disabled")
            return
        try:
            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2, client_id=self.cfg.CLOUD_CLIENT_ID
            )
        except AttributeError:                       # paho 1.x
            client = mqtt.Client(client_id=self.cfg.CLOUD_CLIENT_ID)

        if self.cfg.CLOUD_USER:
            client.username_pw_set(self.cfg.CLOUD_USER, self.cfg.CLOUD_PASS or None)

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.reconnect_delay_set(min_delay=1, max_delay=15)
        client.connect_async(self.cfg.CLOUD_HOST, self.cfg.CLOUD_PORT, keepalive=30)
        client.loop_start()
        self.client = client

        self._thread = threading.Thread(target=self._run, name="cloud-fwd", daemon=True)
        self._thread.start()
        print(f"[CLOUD] -> {self.cfg.CLOUD_HOST}:{self.cfg.CLOUD_PORT} topic={self.topic}")

    def stop(self):
        self._stop.set()
        if self.client is not None:
            self.client.loop_stop()
            self.client.disconnect()
            self.client = None

    # ---------------------------- 回调 ----------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        try:
            rc = int(reason_code)
        except (TypeError, ValueError):
            rc = getattr(reason_code, "value", 1)
        self.connected = rc == 0
        if self.connected:
            pending = self.store.pending_count()
            print(f"[CLOUD] connected, 待补传 {pending} 条")
        else:
            print(f"[CLOUD] connect failed rc={rc}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = False
        print(f"[CLOUD] disconnected rc={reason_code}, 数据转入本地缓存")

    # ---------------------------- 补传线程 ----------------------------
    def _select_batches(self, rows, now=None):
        now = time.time() if now is None else now
        window = max(1.0, float(getattr(self.cfg, "CLOUD_AGGREGATE_S", 0.0)))
        groups = {}
        for row in rows:
            key = int(float(row["ts"]) // window)
            groups.setdefault(key, []).append(row)
        batches = []
        for key, group in sorted(groups.items()):
            if window > 0 and (key + 1) * window > now:
                continue
            payload = build_payload(group[-1])
            if len(group) > 1:
                payload["aggregate"] = {"count": len(group), "window_s": window}
            batches.append((group, payload))
        return batches

    def _run(self):
        while not self._stop.wait(self.cfg.CLOUD_POLL_S):
            if not self.connected:
                continue                      # 断网：什么都不做，数据留在库里
            try:
                rows = self.store.fetch_pending(max(self.cfg.CLOUD_BATCH, 500))
            except Exception as exc:          # 数据库异常不要弄死补传线程
                self.last_error = f"db: {exc}"
                continue
            if not rows:
                continue

            # 公有云只接收环境状态摘要；SQLite 仍保留全部原始采样。
            # 每个完整窗口选最后一帧，窗口内其它行标记为已交给摘要出口。
            window = max(1.0, float(getattr(self.cfg, "CLOUD_AGGREGATE_S", 0.0)))
            batches = self._select_batches(rows)
            for group, payload in batches:
                if len(group) > 1:
                    self.aggregated_total += len(group) - 1
            acked = []
            for group, payload in batches:
                body = json.dumps(payload, separators=(",", ":"))
                info = self.client.publish(self.topic, body, qos=self.cfg.CLOUD_QOS)
                try:
                    info.wait_for_publish(timeout=self.cfg.CLOUD_ACK_TIMEOUT)
                except (ValueError, RuntimeError) as exc:
                    self.last_error = f"publish: {exc}"
                # QoS0 没有 PUBACK，rc==0 即代表已写入 socket/broker；
                # QoS1 只有收到 PUBACK 才会 is_published()。
                done = info.is_published() or (self.cfg.CLOUD_QOS == 0 and info.rc == 0)
                if done:
                    acked.extend(row["rowid"] for row in group)
                    self.cloud_samples_total += 1
                else:
                    self.last_error = "publish timeout"
                    break                     # 链路有问题，剩下的下一轮再来
                if self.cfg.CLOUD_RATE_S > 0:
                    time.sleep(self.cfg.CLOUD_RATE_S)   # 防公有云限速丢包
            if acked:
                self.store.mark_forwarded(acked)
                self.sent_total += len(acked)
                self.last_batch = len(acked)
                self.last_sent_ts = time.time()

    # ---------------------------- 状态 ----------------------------
    def stats(self) -> dict:
        return {
            "enabled": self.cfg.CLOUD_ENABLED,
            "connected": self.connected,
            "host": self.cfg.CLOUD_HOST,
            "port": self.cfg.CLOUD_PORT,
            "topic": self.topic,
            "pending": self.store.pending_count(),
            "sent_total": self.sent_total,
            "last_sent_ts": round(self.last_sent_ts, 1) if self.last_sent_ts else None,
            "last_error": self.last_error,
            "aggregate_s": getattr(self.cfg, "CLOUD_AGGREGATE_S", 0.0),
            "cloud_samples_total": self.cloud_samples_total,
            "aggregated_total": self.aggregated_total,
            "last_batch": self.last_batch,
            "delivery": "socket_queued_qos0" if self.cfg.CLOUD_QOS == 0 else "puback_qos1",
        }

    def publish_alarm(self, event: dict) -> bool:
        if self.client is None or not self.connected:
            return False
        body = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
        info = self.client.publish(self.topic_alarm, body, qos=0)
        return info.rc == mqtt.MQTT_ERR_SUCCESS
