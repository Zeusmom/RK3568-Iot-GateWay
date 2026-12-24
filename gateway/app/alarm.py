"""告警引擎：带持续时间的阈值判断 + 事件落库 + MQTT 通知。

判定逻辑：
    条件成立并持续 hold_s 秒 → 触发（写事件、发 edge/alarm、页面横幅）
    条件不再成立            → 恢复（写事件、发 edge/alarm、横幅消失）

为什么要"持续时间"：
    传感器抖动、人手碰一下、开门关门的瞬间都会造成越限，工业现场必须防抖，
    否则告警会变成噪声。默认 5 秒，前端可改。

规则存在 data/rules.json，默认阈值故意放宽，避免调试阶段频繁误报。
"""

import json
import os
import threading
import time

DEFAULT_RULES = {
    "hold_s": 5,
    "rules": [
        {"key": "temp",     "label": "温度",     "unit": "°C",  "dec": 1, "lo": 0,    "hi": 40,   "enabled": True},
        {"key": "humi",     "label": "湿度",     "unit": "%RH", "dec": 1, "lo": 5,    "hi": 95,   "enabled": True},
        {"key": "lux",      "label": "光照",     "unit": "lx",  "dec": 0, "lo": 2,    "hi": None, "enabled": True},
        {"key": "press",    "label": "气压",     "unit": "hPa", "dec": 1, "lo": 950,  "hi": 1050, "enabled": True},
        {"key": "temp_ext", "label": "外部温度", "unit": "°C",  "dec": 1, "lo": 0,    "hi": 40,   "enabled": True},
        {"key": "humi_ext", "label": "外部湿度", "unit": "%RH", "dec": 1, "lo": 5,    "hi": 95,   "enabled": True},
    ],
}

EDITABLE = ("lo", "hi", "enabled")


class AlarmEngine:
    def __init__(self, store, path: str, publish):
        self.store = store
        self.path = path
        self.publish = publish          # fn(event: dict) -> None
        self.lock = threading.Lock()
        self.cfg = DEFAULT_RULES
        self.active = {}                # key -> {"value","since","msg"}
        self.pending = {}               # key -> 条件初次成立的时刻
        self.load()

    # ---------------------------- 规则读写 ----------------------------
    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            rules = data.get("rules")
            if isinstance(rules, list) and rules:
                # 丢弃默认规则里已不存在的通道（如已移除的 uv），并回写清理后的文件
                known = {r["key"] for r in DEFAULT_RULES["rules"]}
                kept = [r for r in rules if r.get("key") in known]
                self.cfg = {
                    "hold_s": float(data.get("hold_s", 5)),
                    "rules": kept or [dict(r) for r in DEFAULT_RULES["rules"]],
                }
                if len(kept) != len(rules):
                    self.save()
                return
        except FileNotFoundError:
            pass
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            print(f"[ALARM] 规则文件异常，改用默认值: {exc}")
        self.save()

    def save(self):
        try:
            directory = os.path.dirname(os.path.abspath(self.path))
            os.makedirs(directory, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.cfg, fh, ensure_ascii=False, indent=2)
        except OSError as exc:
            print(f"[ALARM] 规则保存失败: {exc}")

    def snapshot(self) -> dict:
        with self.lock:
            return {
                "hold_s": self.cfg["hold_s"],
                "rules": [dict(r) for r in self.cfg["rules"]],
                "active": [
                    {"key": k, "value": v["value"], "since": v["since"], "msg": v["msg"]}
                    for k, v in self.active.items()
                ],
            }

    def brief(self) -> dict:
        """给 /api/status 用的精简版（前端横幅每 3s 拉一次）。"""
        with self.lock:
            return {
                "hold_s": self.cfg["hold_s"],
                "active": [{"key": k, "msg": v["msg"]} for k, v in self.active.items()],
            }

    def update(self, payload: dict) -> dict:
        """前端改阈值：只允许改 lo/hi/enabled 和 hold_s，其余字段保持原样。"""
        with self.lock:
            hold = payload.get("hold_s")
            if hold is not None:
                self.cfg["hold_s"] = max(0, min(600, float(hold)))

            incoming = payload.get("rules") or []
            by_key = {r["key"]: r for r in self.cfg["rules"]}
            for item in incoming:
                key = item.get("key")
                target = by_key.get(key)
                if target is None:
                    continue
                for field in EDITABLE:
                    if field not in item:
                        continue
                    if field == "enabled":
                        target[field] = bool(item[field])
                    else:
                        value = item[field]
                        target[field] = None if value is None else float(value)
                if target.get("lo") is not None and target.get("hi") is not None:
                    if target["lo"] > target["hi"]:      # 上下限写反了就纠正
                        target["lo"], target["hi"] = target["hi"], target["lo"]
            self.cfg["rules"] = list(by_key.values())
            self.pending.clear()                          # 阈值变了，旧的计时作废
            self.save()
        # 注意：snapshot() 自己要拿同一把锁，必须放在 with 之外，否则死锁
        return self.snapshot()

    # ---------------------------- 判定 ----------------------------
    def evaluate(self, sample: dict):
        """bus 的同步监听器：每条样本都会进这里。"""
        ts = sample.get("ts") or time.time()
        fired = []
        with self.lock:
            for rule in self.cfg["rules"]:
                if not rule.get("enabled", True):
                    continue
                key = rule["key"]
                value = sample.get(key)
                if value is None:
                    continue

                lo, hi = rule.get("lo"), rule.get("hi")
                over = hi is not None and value > hi
                under = lo is not None and value < lo
                bad = over or under

                if bad:
                    start = self.pending.get(key)
                    if start is None:
                        self.pending[key] = ts       # 条件刚成立，开始计时
                        continue
                    if key in self.active:           # 已在告警中，只刷新当前值
                        self.active[key]["value"] = value
                        self._refresh_msg(rule, value, over)
                        continue
                    if ts - start >= self.cfg["hold_s"]:
                        fired.append(self._fire(rule, value, ts, over, "trigger"))
                else:
                    self.pending.pop(key, None)
                    if key in self.active:
                        fired.append(self._fire(rule, value, ts, over, "recover"))

        for ev in fired:
            try:
                self.store.insert_event(ev)
            except Exception as exc:
                print(f"[ALARM] 事件落库失败: {exc}")
            try:
                self.publish(ev)
            except Exception as exc:
                print(f"[ALARM] 告警外发失败: {exc}")
            print(f"[ALARM] {ev['state']} {ev['msg']}")
        return fired

    def _refresh_msg(self, rule: dict, value, over: bool):
        key = rule["key"]
        if key in self.active:
            self.active[key]["msg"] = self._msg(rule, value, over)

    def _msg(self, rule: dict, value, over: bool) -> str:
        dec = rule.get("dec", 1)
        unit = rule.get("unit", "")
        limit = rule["hi"] if over else rule["lo"]
        side = "超上限" if over else "低于下限"
        return (f"{rule['label']}{side} {limit}{unit}，"
                f"当前 {value:.{dec}f}{unit}")

    def _fire(self, rule: dict, value, ts, over: bool, state: str) -> dict:
        key = rule["key"]
        dec = rule.get("dec", 1)
        unit = rule.get("unit", "")
        if state == "trigger":
            msg = self._msg(rule, value, over)
            self.active[key] = {"value": value, "since": ts, "msg": msg}
            self.pending.pop(key, None)
            text = "告警：" + msg
        else:
            # 恢复可能是数值回落，也可能是阈值被改宽，所以只描述"回到正常范围"
            msg = f"{rule['label']}恢复正常，当前 {value:.{dec}f}{unit}"
            self.active.pop(key, None)
            text = "恢复：" + msg
        return {
            "ts": ts,
            "key": key,
            "rule": rule["label"],
            "value": value,
            "state": state,
            "msg": text,
        }
