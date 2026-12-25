"""上行报文解析：与 STM32 固件 App/Cloud/app_pack.c 的输出格式严格一致。"""

import json
import math
import time

# 固件里所有数值字段都以字符串承载，无效时为 "null"
# 紫外（uv）通道已在 STM32 网口版移除，不再解析
METRIC_KEYS = ("temp", "humi", "lux", "press", "temp_ext", "humi_ext")

# 固件 RTC 未授时时 ts 缺失或明显偏离，超过该偏差一律不用设备时间
TS_MAX_SKEW_S = 86400.0


def _device_ts(msg):
    """取固件上报的 ts（UTC 秒）；缺失、非法或偏离过大时返回 None。"""
    try:
        ts = float(msg.get("ts"))
    except (TypeError, ValueError):
        return None
    # 300 秒周期下 16384 条历史可跨 57 天。只放宽补传帧的过去时间窗口。
    age = time.time() - ts
    max_age = 16384 * 300 if msg.get("replay") is True else TS_MAX_SKEW_S
    if not math.isfinite(ts) or ts <= 0 or not -TS_MAX_SKEW_S <= age <= max_age:
        return None
    return ts


def _device_ms(msg):
    """取固件上报的秒内毫秒（ms 字段，0~999）；缺失或越界返回 0。"""
    try:
        ms = int(float(msg.get("ms")))
    except (TypeError, ValueError):
        return 0
    return ms if 0 <= ms <= 999 else 0


def _num(value):
    """把固件的字符串数值转成 float；"null"/空/非法一律返回 None（不伪造 0）。"""
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() == "null":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_frame(payload: bytes):
    """解析一帧 JSON，返回 sample dict；不是采样帧（如下行命令）返回 None。"""
    try:
        msg = json.loads(payload.decode("utf-8", "ignore"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None

    if not isinstance(msg, dict) or "params" not in msg:
        return None

    params = msg.get("params") or {}
    try:
        seq = int(msg.get("id", 0))
    except (TypeError, ValueError):
        seq = 0

    # 优先用设备时间（端到端时延可追溯），固件未授时才回退网关本地时间。
    # 固件的 ts 只到秒，秒内毫秒单独放在 ms 字段，这里拼成带毫秒的秒值，
    # 库里仍存 REAL 秒，Web/Qt 那边照旧 *1000 即可，不用改协议。
    ts = _device_ts(msg)
    if ts is not None:
        ts = round(ts + _device_ms(msg) / 1000.0, 3)
    sample = {"ts": ts if ts is not None else round(time.time(), 1), "seq": seq}
    for key in METRIC_KEYS:
        sample[key] = _num(params.get(key))
    return sample
