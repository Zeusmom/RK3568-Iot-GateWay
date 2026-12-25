"""数据总线：最新值快照 + 历史曲线 + WebSocket 广播 + 同步监听器（落库/北向）。"""

import time
from collections import deque


class Bus:
    def __init__(self, max_points: int, offline_sec: float):
        self.samples = deque(maxlen=max_points)
        self.last_rx = 0.0
        self.offline_sec = float(offline_sec)
        self.report_interval = None
        self.interval_source = "configured"
        self.interval_updated_at = None
        self.clients = set()      # 已连接的 WebSocket
        self.listeners = []       # 同步回调：store.insert、mqtt.publish_up

    def add_listener(self, fn):
        self.listeners.append(fn)

    def online(self) -> bool:
        return (time.time() - self.last_rx) < self.offline_timeout()

    def set_report_interval(self, seconds: float, source="observed"):
        """记录设备实际上报周期，避免长周期设备被固定阈值误判离线。"""
        if (source == "observed" and self.interval_source != "observed"
                and self.interval_updated_at is not None
                and time.monotonic() - self.interval_updated_at < self.offline_timeout()):
            return
        if 1.0 <= float(seconds) <= 300.0:
            self.report_interval = float(seconds)
            self.interval_source = source
            self.interval_updated_at = time.monotonic()

    def offline_timeout(self) -> float:
        if self.report_interval is None:
            return self.offline_sec
        return max(self.offline_sec, self.report_interval * 2.5 + 10.0)

    def link_diagnostics(self):
        now = time.time()
        age = None if not self.last_rx else max(0.0, now - self.last_rx)
        timeout = self.offline_timeout()
        return {
            "online": bool(age is not None and age < timeout),
            "last_age_s": None if age is None else round(age, 1),
            "report_interval_s": None if self.report_interval is None
                else round(self.report_interval, 1),
            "offline_timeout_s": round(timeout, 1),
            "interval_source": self.interval_source,
        }

    def latest(self):
        return self.samples[-1] if self.samples else None

    def history(self, minutes: int = 0):
        if minutes <= 0 or not self.samples:
            return list(self.samples)
        since = time.time() - minutes * 60
        return [s for s in self.samples if s["ts"] >= since]

    async def publish(self, sample: dict):
        self.samples.append(sample)
        self.last_rx = time.time()

        for fn in list(self.listeners):
            try:
                fn(sample)
            except Exception as exc:                      # 监听器故障不影响主链路
                print(f"[BUS] listener error: {exc}")

        await self._fanout(sample)

    async def _fanout(self, sample: dict):
        if not self.clients:
            return
        dead = []
        for ws in list(self.clients):
            try:
                await ws.send_json({"type": "sample", "data": sample})
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.clients.discard(ws)
