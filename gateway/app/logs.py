"""日志查看：把 systemd journal 的尾巴取出来给网页显示。

安全考虑：
  - 只允许白名单内的 unit，不接受任意路径或命令
  - 关键字用参数传给 journalctl --grep，不拼 shell，避免注入
  - 行数有上下限，避免一次拉爆内存
"""

import asyncio

UNITS = {
    "gateway": "iot-gateway",      # 网关本体（采集/入库/补传）
    "mqtt": "mosquitto",           # 南向 broker（STM32 连的那个）
    "cloud": "mosquitto-cloud",    # 北向"云端" broker
    "system": None,                # 不分 unit，整个 journal 的尾巴
}

MIN_LINES, MAX_LINES = 20, 1000


async def tail(source: str, lines: int, grep: str = "") -> dict:
    unit = UNITS.get(source, "iot-gateway")
    count = max(MIN_LINES, min(MAX_LINES, lines))

    cmd = ["journalctl", "-n", str(count), "--no-pager", "-o", "short-iso"]
    if unit:
        cmd += ["-u", unit]
    if grep:
        cmd += ["--grep", grep]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    out, err = await proc.communicate()

    text = out.decode("utf-8", "replace")
    if proc.returncode != 0 and not text.strip():
        # 典型原因：kickpi 不在 adm/systemd-journal 组，或 unit 不存在
        text = (err.decode("utf-8", "replace") or "").strip() or "（无日志）"

    return {
        "source": source,
        "unit": unit or "all",
        "count": len(text.splitlines()),
        "lines": text.splitlines(),
    }
