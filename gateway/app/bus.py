"""数据总线：最新值快照 + 历史曲线 + WebSocket 广播 + 同步监听器（落库/北向）。"""

import time
from collections import deque


class Bus:
    def __init__(self, max_points: int, offline_sec: float):
        self.samples = deque(maxlen=max_points)
        self.last_rx = 0.0
        self.offline_sec = offline_sec
        self.clients = set()      # 已连接的 WebSocket
        self.listeners = []       # 同步回调：store.insert、mqtt.publish_up

    def add_listener(self, fn):
        self.listeners.append(fn)

    def online(self) -> bool:
        return (time.time() - self.last_rx) < self.offline_sec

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
