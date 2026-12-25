"""北向 MQTT：把采样按固件格式转发给 broker，并接收下行命令。

约定（与 STM32 App/Config/app_config.h 对齐）：
  上行  MQTT_TOPIC            形如 edge/property，payload 与 app_pack.c 一致
  下行  MQTT_TOPIC            {"cmd":"led|beep|interval","val":N}
"""

import json

import paho.mqtt.client as mqtt

from app.models import parse_frame


def _fmt(value, decimals: int) -> str:
    """数值转固件同款字符串；None 输出 "null"（不伪造 0）。"""
    if value is None:
        return "null"
    return f"{value:.{decimals}f}"


def build_payload(sample: dict) -> dict:
    """构造与 STM32 app_pack.c 一致的上行报文（补传模块也复用这一份）。"""
    payload = {
        "id": str(sample.get("seq", 0)),
        "params": {
            "temp": _fmt(sample.get("temp"), 1),
            "humi": _fmt(sample.get("humi"), 1),
            "lux": _fmt(sample.get("lux"), 0),
            "press": _fmt(sample.get("press"), 1),
            "temp_ext": _fmt(sample.get("temp_ext"), 1),
            "humi_ext": _fmt(sample.get("humi_ext"), 1),
        },
    }
    if sample.get("ts"):
        payload["ts"] = round(float(sample["ts"]), 3)
    return payload


class MqttLink:
    def __init__(self, cfg):
        self.cfg = cfg
        self.client = None
        self.connected = False
        self.on_control = None      # 由 main 注入：cmd, val -> None
        self.on_ack = None
        self.on_diag = None
        self.topic_diag = cfg.MQTT_DIAG_TOPIC
        self.on_sample = None       # 由 main 注入：收到设备上行帧时的回调（线程安全）
        self.topic_down = getattr(cfg, "MQTT_CMD_TOPIC", cfg.MQTT_TOPIC)
        self.topic_ack = getattr(cfg, "MQTT_ACK_TOPIC", "edge/ack")
        self.topic_up = cfg.MQTT_TOPIC
        self.topic_alarm = getattr(cfg, "ALARM_TOPIC", "edge/alarm")

    # ------------------------------ 生命周期 ------------------------------
    def start(self):
        if not self.cfg.MQTT_ENABLED:
            print("[MQTT] disabled")
            return
        try:
            client = mqtt.Client(
                mqtt.CallbackAPIVersion.VERSION2, client_id=self.cfg.MQTT_CLIENT_ID
            )
        except AttributeError:                      # paho 1.x
            client = mqtt.Client(client_id=self.cfg.MQTT_CLIENT_ID)

        if self.cfg.MQTT_USER:
            client.username_pw_set(self.cfg.MQTT_USER, self.cfg.MQTT_PASS or None)

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        client.reconnect_delay_set(min_delay=1, max_delay=15)
        client.connect_async(self.cfg.MQTT_HOST, self.cfg.MQTT_PORT, keepalive=30)
        client.loop_start()
        self.client = client
        print(f"[MQTT] -> {self.cfg.MQTT_HOST}:{self.cfg.MQTT_PORT} topic={self.topic_up}")

    def stop(self):
        if self.client is not None:
            self.client.loop_stop()
            self.client.disconnect()
            self.client = None

    # ------------------------------ 回调 ------------------------------
    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        try:
            rc = int(reason_code)
        except (TypeError, ValueError):
            rc = getattr(reason_code, "value", 1)
        self.connected = rc == 0
        if self.connected:
            client.subscribe(self.topic_up, 0)
            client.subscribe(self.topic_ack, 1)
            client.subscribe(self.topic_diag, 0)
            print(f"[MQTT] connected, subscribe {self.topic_up}/{self.topic_ack} (cmd -> {self.topic_down})")
        else:
            print(f"[MQTT] connect failed rc={rc}")

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = False
        print(f"[MQTT] disconnected rc={reason_code}")

    def _on_message(self, client, userdata, msg):
        try:
            body = json.loads(msg.payload.decode("utf-8", "ignore"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return
        if not isinstance(body, dict):
            return
        if msg.topic == self.topic_diag:
            if self.on_diag and not getattr(msg, "retain", False):
                self.on_diag(body)
            return
        if msg.topic == self.topic_ack:
            if self.on_ack is not None:
                self.on_ack(body)
            return

        # 设备上行帧（带 params）：交给总线入库/上网页
        if "params" in body and self.on_sample is not None:
            sample = parse_frame(msg.payload)
            if sample is not None:
                sample["source"] = "mqtt"
                if body.get("replay") is True:
                    sample["replay"] = True
                self.on_sample(sample)
            return

        # 下行命令帧
        if "cmd" not in body:
            return
        name = str(body.get("cmd"))
        val = body.get("val")
        print(f"[MQTT] <- {msg.topic} {body}")
        if self.on_control is not None:
            self.on_control(name, val)

    # ------------------------------ 上行 ------------------------------
    def publish_up(self, sample: dict):
        if self.client is None or not self.connected:
            return
        self.client.publish(
            self.topic_up,
            json.dumps(build_payload(sample), separators=(",", ":")),
            qos=0,
        )

    def publish_cmd(self, cmd_id: int, name: str, val) -> bool:
        return self.publish_command_payload({"cmd_id": cmd_id, "cmd": name, "val": val})

    def publish_command_payload(self, body: dict) -> bool:
        if self.client is None or not self.connected:
            return False
        payload = json.dumps(body, separators=(",", ":"))
        info = self.client.publish(self.topic_down, payload, qos=0)
        return info.rc == mqtt.MQTT_ERR_SUCCESS

    def publish_alarm(self, event: dict) -> bool:
        """告警外发：独立主题，QoS1，云端/其他系统可直接订阅。"""
        if self.client is None or not self.connected:
            return False
        body = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
        info = self.client.publish(self.topic_alarm, body, qos=1)
        return info.rc == mqtt.MQTT_ERR_SUCCESS
