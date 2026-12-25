"""事件汇聚：类型/级别归一 + 抑制 + 落库 + 外发。

为什么单独一层：
    阈值告警（alarm.py）和链路看门狗（main.py）都要写事件，口径必须一致：
    统一 type（alarm/link/sos）、level（info/warn/crit）；
    同一事件短时间反复触发要抑制，否则传感器抖动会把事件表刷爆；
    确认（ack）只改库里状态并留痕，不动告警引擎的 active 集合。
"""

TYPE_ALARM = "alarm"
TYPE_LINK = "link"
TYPE_SOS = "sos"

# 类型 -> 触发时的级别；恢复一律 info
LEVEL_OF_TYPE = {
    TYPE_ALARM: "warn",
    TYPE_LINK: "warn",
    TYPE_SOS: "crit",
}


class EventSink:
    def __init__(self, store, publish, suppress_s: float = 300.0):
        self.store = store
        self.publish = publish              # fn(event: dict) -> None，发 MQTT edge/alarm
        self.suppress_s = suppress_s
        self._last = {}                     # (type, key, state) -> 上次记录时刻
        self._muted = set()                 # 触发被抑制、尚未恢复的 (type, key)
        self.suppressed = 0

    def emit(self, ev: dict, event_type: str = TYPE_ALARM) -> bool:
        """归一字段 → 抑制判断 → 落库 → 外发。返回 False 表示被抑制。"""
        state = ev.get("state") or "trigger"
        etype = ev.get("type") or event_type
        level = ev.get("level") or ("info" if state == "recover" else
                                    LEVEL_OF_TYPE.get(etype, "warn"))

        ts = ev.get("ts")
        key = ev.get("key") or ""

        # 抑制：窗口内重复触发不再记一条；若某次触发被抑制，它对应的恢复也不记，
        # 否则事件页会冒出"没有触发过的恢复"
        if state == "trigger" and self.suppress_s > 0:
            slot = (etype, key, state)
            last = self._last.get(slot)
            if last is not None and ts is not None and (ts - last) < self.suppress_s:
                self.suppressed += 1
                self._muted.add((etype, key))
                print(f"[EVT] 抑制重复触发 {etype}/{key}（{ts - last:.0f}s < {self.suppress_s:.0f}s）")
                return False
            self._last[slot] = ts
            self._muted.discard((etype, key))
        elif state == "recover" and (etype, key) in self._muted:
            # 触发的记录被抑制了，对应的恢复也不记，避免事件页冒出"孤立的恢复"
            self._muted.discard((etype, key))
            self.suppressed += 1
            print(f"[EVT] 抑制恢复 {etype}/{key}（对应触发已被抑制）")
            return False

        item = {
            "ts": ts,
            "type": etype,
            "level": level,
            "key": key,
            "rule": ev.get("rule"),
            "value": ev.get("value"),
            "state": state,
            "msg": ev.get("msg"),
        }
        try:
            self.store.insert_event(item)
        except Exception as exc:
            print(f"[EVT] 事件落库失败: {exc}")
        try:
            self.publish(item)
        except Exception as exc:
            print(f"[EVT] 事件外发失败: {exc}")
        return True

    def ack(self, event_id: int, by: str = "web"):
        """确认事件：落库留痕（谁、何时），返回确认后的事件；不存在或已确认返回 None。"""
        ev = self.store.ack_event(event_id, by)
        if ev is not None:
            print(f"[EVT] ack #{event_id} by {by}")
        return ev

    def stats(self) -> dict:
        return {"suppressed": self.suppressed, "suppress_s": self.suppress_s}
