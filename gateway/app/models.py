"""上行报文解析：与 STM32 固件 App/Cloud/app_pack.c 的输出格式严格一致。"""

import json
import time

# 固件里所有数值字段都以字符串承载，无效时为 "null"
METRIC_KEYS = ("temp", "humi", "lux", "press", "uv", "temp_ext", "humi_ext")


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

    sample = {"ts": round(time.time(), 1), "seq": seq}
    for key in METRIC_KEYS:
        sample[key] = _num(params.get(key))
    return sample
