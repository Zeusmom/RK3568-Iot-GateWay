"""数据源：模拟 / 串口（UART3 接 STM32）/ TCP（双网口，STM32 走以太网）。

三者输出统一为 sample dict 并交给 Bus，上层不区分来源。
"""

import asyncio
import random
import time

from app.models import parse_frame


async def start_sources(cfg, bus):
    """按配置启动数据源，返回 task 列表供退出时取消。"""
    tasks = []
    if cfg.SIM_ENABLED:
        tasks.append(asyncio.create_task(_sim_loop(cfg, bus)))
        print(f"[SIM] enabled, {cfg.SIM_INTERVAL_S}s")
    if cfg.SERIAL_ENABLED:
        tasks.append(asyncio.create_task(_serial_loop(cfg, bus)))
        print(f"[SERIAL] {cfg.SERIAL_PORT} @ {cfg.SERIAL_BAUD}")
    if cfg.TCP_ENABLED:
        tasks.append(asyncio.create_task(_tcp_server(cfg, bus)))
        print(f"[TCP] listen 0.0.0.0:{cfg.TCP_PORT}")
    if not tasks:
        print("[SRC] 没有启用任何数据源")
    return tasks


# ------------------------------- 模拟数据 -------------------------------
class _SimState:
    """围绕一组合理初值做小幅随机游走，模拟真实传感器抖动。"""

    def __init__(self):
        self.seq = 0
        self.temp = 25.4
        self.humi = 56.0
        self.lux = 320.0
        self.uv = 1.2
        self.press = 1013.2
        self.temp_ext = 26.6
        self.humi_ext = 68.7
        self.interval = None      # 由 interval 命令改写

    def step(self) -> dict:
        self.seq += 1
        self.temp = min(45.0, max(5.0, self.temp + random.uniform(-0.15, 0.15)))
        self.humi = min(95.0, max(20.0, self.humi + random.uniform(-0.4, 0.4)))
        self.lux = min(2000.0, max(0.0, self.lux + random.uniform(-18, 18)))
        self.uv = min(11.0, max(0.0, self.uv + random.uniform(-0.08, 0.08)))
        self.press = min(1060.0, max(960.0, self.press + random.uniform(-0.3, 0.3)))
        self.temp_ext = min(60.0, max(0.0, self.temp_ext + random.uniform(-0.2, 0.2)))
        self.humi_ext = min(100.0, max(0.0, self.humi_ext + random.uniform(-0.5, 0.5)))
        return {
            "ts": round(time.time(), 1),
            "seq": self.seq,
            "temp": round(self.temp, 1),
            "humi": round(self.humi, 1),
            "lux": round(self.lux, 0),
            "uv": round(self.uv, 1),
            "press": round(self.press, 1),
            "temp_ext": round(self.temp_ext, 1),
            "humi_ext": round(self.humi_ext, 1),
            "source": "sim",
        }


SIM = _SimState()


async def _sim_loop(cfg, bus):
    """周期产生模拟采样；interval 命令可实时改变周期。"""
    if SIM.interval is None:
        SIM.interval = cfg.SIM_INTERVAL_S
    while True:
        await bus.publish(SIM.step())
        await asyncio.sleep(max(0.5, SIM.interval))


def sim_set_interval(seconds: float):
    SIM.interval = max(0.5, float(seconds))


# ------------------------------- 串口 -------------------------------
async def _serial_loop(cfg, bus):
    """读 UART 上的 JSON 行（固件每行一条），复用同一套解析。"""
    import serial  # 延迟导入：未启用串口时不需要该依赖

    while True:
        try:
            ser = serial.Serial(cfg.SERIAL_PORT, cfg.SERIAL_BAUD, timeout=1)
        except Exception as exc:
            print(f"[SERIAL] open failed: {exc}, retry in 5s")
            await asyncio.sleep(5)
            continue

        print(f"[SERIAL] opened {cfg.SERIAL_PORT}")
        try:
            while True:
                line = await asyncio.to_thread(ser.readline)
                if not line:
                    continue
                sample = parse_frame(line)
                if sample is None:
                    print(f"[SERIAL] bad line: {line[:80]!r}")
                    continue
                sample["source"] = "serial"
                await bus.publish(sample)
        except Exception as exc:
            print(f"[SERIAL] error: {exc}")
        finally:
            ser.close()
        await asyncio.sleep(3)


# ------------------------------- TCP -------------------------------
async def _tcp_server(cfg, bus):
    """双网口方案：STM32 主动连上本机 TCP 端口，按行推送 JSON。"""

    async def handle(reader, writer):
        peer = writer.get_extra_info("peername")
        print(f"[TCP] client {peer}")
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                sample = parse_frame(line)
                if sample is None:
                    print(f"[TCP] bad line: {line[:80]!r}")
                    continue
                sample["source"] = "tcp"
                await bus.publish(sample)
        except Exception as exc:
            print(f"[TCP] {peer} error: {exc}")
        finally:
            print(f"[TCP] client {peer} closed")
            writer.close()

    server = await asyncio.start_server(handle, "0.0.0.0", cfg.TCP_PORT)
    async with server:
        await server.serve_forever()
