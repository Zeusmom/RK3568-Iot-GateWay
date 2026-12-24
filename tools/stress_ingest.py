#!/usr/bin/env python3
"""MQTT 入库压力测试：模拟 N 个虚拟设备按固定频率上报，统计网关吞吐 / CPU / 内存 / 丢帧。

在 RK3568 上执行：
    /home/kickpi/venv/bin/python stress_ingest.py --devices 30 --hz 10 --seconds 20

说明：
  - 测试帧走真实链路（本机 broker -> 网关 MQTT 客户端 -> SQLite），报文格式与固件一致；
  - seq 使用独立段（默认 900000000 起），同一帧不重复发送，靠 (ts,seq) 唯一约束之外的
    "已发送帧数 vs 入库行数" 计算丢帧；
  - 结束后用 --clean 删除测试数据，避免污染历史与云端补传。
"""

import argparse
import json
import os
import sqlite3
import threading
import time

import paho.mqtt.client as mqtt

DB_PATH = "/home/kickpi/iot-gateway/data/gateway.db"
BASE_SEQ = 900_000_000
DEV_STRIDE = 1_000_000


def find_gateway_pid():
    """定位 uvicorn/run.py 的进程号，用于读 /proc/<pid> 的 CPU 与 RSS。"""
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        try:
            with open(f"/proc/{name}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf-8", "ignore")
            if "run.py" not in cmd:
                continue
            cwd = os.readlink(f"/proc/{name}/cwd")
            if cwd.rstrip("/").endswith("iot-gateway"):
                return int(name)
        except (OSError, UnicodeDecodeError):
            continue
    return None


def read_cpu_ticks(pid):
    with open(f"/proc/{pid}/stat", "r") as f:
        parts = f.read().split()
    return int(parts[13]) + int(parts[14])   # utime + stime（单位：时钟滴答）


def read_rss_kb(pid):
    with open(f"/proc/{pid}/status", "r") as f:
        for line in f:
            if line.startswith("VmRSS:"):
                return int(line.split()[1])
    return 0


def count_rows(seq_lo, seq_hi):
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5)
    try:
        return conn.execute(
            "SELECT COUNT(*) FROM samples WHERE seq >= ? AND seq <= ?", (seq_lo, seq_hi)
        ).fetchone()[0]
    finally:
        conn.close()


def publish_worker(args, dev, sent, stop_at):
    """单个虚拟设备：按 hz 频率发帧，seq 按设备分段。"""
    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2, client_id=f"stress-dev-{dev}"
    ) if hasattr(mqtt, "CallbackAPIVersion") else mqtt.Client(client_id=f"stress-dev-{dev}")
    client.connect(args.host, args.port, keepalive=30)
    client.loop_start()

    interval = 1.0 / args.hz
    i = 0
    next_t = time.time()
    while time.time() < stop_at:
        now = time.time()
        if now < next_t:
            time.sleep(min(0.005, next_t - now))
            continue
        seq = BASE_SEQ + dev * DEV_STRIDE + i
        payload = {
            "ts": round(now, 3),
            "id": str(seq),
            "params": {
                "temp": f"{20 + (i % 50) / 10:.1f}",
                "humi": f"{40 + (i % 30) / 10:.1f}",
                "lux": str(100 + i % 400),
                "press": f"{1010 + (i % 20) / 10:.1f}",
                "temp_ext": "null",
                "humi_ext": "null",
            },
        }
        client.publish(args.topic, json.dumps(payload, separators=(",", ":")), qos=0)
        sent[dev] += 1
        i += 1
        next_t += interval

    client.loop_stop()
    client.disconnect()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--devices", type=int, default=10)
    ap.add_argument("--hz", type=float, default=10)
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=1883)
    ap.add_argument("--topic", default="edge/property")
    ap.add_argument("--clean", action="store_true", help="结束后删除本次测试数据")
    args = ap.parse_args()

    pid = find_gateway_pid()
    if pid is None:
        print("!! 找不到网关进程，请确认 iot-gateway 已启动")
        return

    seq_lo = BASE_SEQ
    seq_hi = BASE_SEQ + args.devices * DEV_STRIDE

    rows_before = count_rows(seq_lo, seq_hi)
    cpu0 = read_cpu_ticks(pid)
    t0 = time.time()
    rss_samples = []

    def sampler():
        while time.time() - t0 < args.seconds + 2:
            try:
                rss_samples.append(read_rss_kb(pid))
            except OSError:
                pass
            time.sleep(0.5)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()

    sent = [0] * args.devices
    stop_at = t0 + args.seconds
    workers = [
        threading.Thread(target=publish_worker, args=(args, d, sent, stop_at), daemon=True)
        for d in range(args.devices)
    ]
    for w in workers:
        w.start()
    for w in workers:
        w.join()

    time.sleep(3)                       # 给网关留出落库时间
    elapsed = time.time() - t0
    cpu1 = read_cpu_ticks(pid)

    total_sent = sum(sent)
    inserted = count_rows(seq_lo, seq_hi) - rows_before
    hz = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
    cpu_pct = 100.0 * (cpu1 - cpu0) / hz / elapsed

    print("\n===== 压测结果 =====")
    print(f"设备数        : {args.devices}")
    print(f"单设备频率    : {args.hz} Hz")
    print(f"理论速率      : {args.devices * args.hz:.0f} 帧/秒")
    print(f"时长          : {elapsed:.1f} s")
    print(f"已发送        : {total_sent} 帧")
    print(f"实际入库      : {inserted} 行")
    print(f"入库速率      : {inserted / elapsed:.0f} 行/秒")
    print(f"丢帧          : {total_sent - inserted} 帧"
          f"（{(total_sent - inserted) / max(1, total_sent) * 100:.2f}%）")
    print(f"网关 CPU      : {cpu_pct:.1f}%（单核占比）")
    if rss_samples:
        print(f"网关 RSS     : 峰值 {max(rss_samples) / 1024:.1f} MB，"
              f"均值 {sum(rss_samples) / len(rss_samples) / 1024:.1f} MB")

    if args.clean:
        conn = sqlite3.connect(DB_PATH, timeout=10)
        conn.execute("DELETE FROM samples WHERE seq >= ? AND seq <= ?", (seq_lo, seq_hi))
        conn.commit()
        deleted = conn.total_changes
        conn.close()
        print(f"已清理测试数据 {deleted} 行")


if __name__ == "__main__":
    main()
