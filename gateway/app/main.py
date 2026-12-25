"""FastAPI 应用：网页仪表盘 + WebSocket 实时推送 + 控制命令。

接口与 STM32 工程 tools/web/server.py 保持一致，前端页面可直接复用：
  GET  /                 仪表盘页面
  GET  /api/latest       最新一帧 + 在线状态
  GET  /api/history      历史曲线点（?minutes=N）
  GET  /api/health       网关自检信息
  POST /api/control      下发命令 {"cmd","val"}
  WS   /ws               实时推送
"""

import asyncio
import json
import os
import time
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import config
from app.alarm import AlarmEngine
from app.bus import Bus
from app.events import EventSink, TYPE_LINK
from app.forwarder import Forwarder
from app.mqtt_link import MqttLink
from app.sources import start_sources, sim_set_interval
from app.store import Store
from app.ota_manager import OtaManager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "web")
STARTED_AT = time.time()

bus = Bus(config.MAX_POINTS, config.OFFLINE_SEC)
store = Store(config.DB_PATH, config.KEEP_DAYS)
mqtt_link = MqttLink(config)
forwarder = Forwarder(config, store)
ota_manager = OtaManager(config)
# 事件统一走 EventSink：类型/级别归一、重复触发抑制、落库、发 edge/alarm
def _publish_alarm(event):
    local = mqtt_link.publish_alarm(event)
    cloud = forwarder.publish_alarm(event)
    return local or cloud


event_sink = EventSink(store, _publish_alarm,
                       float(getattr(config, "EVENT_SUPPRESS_S", 300)))
alarm = AlarmEngine(config.ALARM_RULES_PATH, event_sink.emit)

ALLOWED_CMDS = ("led", "beep", "interval")
state = {"led": 0, "beep": 0, "interval": int(config.SIM_INTERVAL_S)}
command_lock = threading.Lock()
next_cmd_id = 1
pending_commands = {}
command_results = []
device_diag = None


def _receive_diag(data):
    """paho 回调：仅保存完整的设备快照，不走采样总线。"""
    global device_diag
    def uint(v):
        return type(v) is int and 0 <= v <= 0xffffffff

    fields = "uptime_s interval heap_total heap_free heap_min lv_total lv_free cache capacity dropped reconnects"
    if not all(uint(data.get(k)) for k in fields.split()):
        return
    if not (1 <= data["interval"] <= 300 and data["heap_total"] > 0
            and data["heap_free"] <= data["heap_total"] and data["lv_free"] <= data["lv_total"]
            and 0 < data["capacity"] and data["cache"] <= data["capacity"]):
        return
    if not all(isinstance(data.get(k), str) and 0 < len(data[k]) <= 48 for k in ("fw", "reset")):
        return
    stacks = data.get("stack_words")
    if not isinstance(stacks, dict) or not all(uint(stacks.get(k)) for k in ("key","sensor","cloud","gui","wdg")):
        return
    if not all(type(data.get(k)) is int and data[k] in (-1, 0, 1)
               for k in ("aht20", "bmp280", "bh1750", "sync_ok")):
        return
    if not (uint(data.get("sync_age_s")) or data.get("sync_age_s") == -1):
        return
    with command_lock:
        device_diag = (time.monotonic(), data)
        bus.set_report_interval(data["interval"], "device")
        state["interval"] = data["interval"]
    ota_manager.note_boot(data)


def _device_snapshot():
    with command_lock:
        snapshot = device_diag
    if snapshot is None:
        return {"fresh": False, "age_s": None, "data": None}
    received, data = snapshot
    age = time.monotonic() - received
    return {"fresh": age < 35, "age_s": round(age, 1), "data": data}

# 出口状态由 tools/net-failover.sh 每 10s 写入 /run；没装该服务时返回 None，前端按「未知」处理
NET_STATE_FILE = os.environ.get("NET_STATE_FILE", "/run/edge-net-failover.json")


def _net_brief():
    """当前互联网出口：有线优先（end1），掉线时自动走 WiFi（wlan0）。"""
    try:
        with open(NET_STATE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    dev = d.get("exit_dev") or ""
    wired = d.get("wired_state") or ""
    if dev == "end1" and wired == "connected":
        kind = "wired"
    elif dev == "wlan0":
        kind = "wifi"
    else:
        kind = "none"
    return {
        "exit_dev": dev,
        "exit_kind": kind,
        "wired_carrier": d.get("wired_carrier"),
        "wired_state": wired,
        "wifi_state": d.get("wifi_state") or "",
        "probe_fail": d.get("probe_fail"),
    }


def _apply_control(name: str, val):
    """执行下行命令；模拟模式下 interval 直接改变上报节奏。"""
    if name == "interval":
        seconds = max(1, min(300, int(val)))
        state["interval"] = seconds
        sim_set_interval(seconds)
        print(f"[CMD] interval -> {seconds}s")
    else:
        state[name] = 1 if val in (None, 1, True) else 0
        print(f"[CMD] {name} -> {state[name]}")


def _command_snapshot():
    now = time.monotonic()
    with command_lock:
        for item in pending_commands.values():
            if item["status"] == "waiting_ack" and now - item["created"] >= 5:
                item["status"] = "timeout"
        while len(pending_commands) > 64:
            old_id = next(iter(pending_commands))
            old = pending_commands.pop(old_id)
            command_results.append({"cmd_id": old_id, "cmd": old["cmd"],
                                    "status": old["status"], "ts": time.time()})
            del command_results[:-32]
        pending = [{"cmd_id": k, "cmd": v["cmd"], "val": v["val"],
                    "status": v["status"], "age_s": round(now-v["created"], 1)}
                   for k, v in pending_commands.items()]
        return {"pending": pending, "recent": list(command_results[-8:])}


async def _link_watchdog():
    """采集端离线/恢复各写一条事件：界面变灰的同时事件页要留痕迹。

    只跟踪本进程生命周期内观察到的状态变化，启动时尚未收到任何帧不判定。
    """
    phase = "init"                 # init / up / down
    offline_from = 0.0             # 判定离线时最后一次收到帧的时刻
    while True:
        await asyncio.sleep(2)
        if bus.last_rx == 0.0:
            continue
        now_online = bus.online()
        now = round(time.time(), 1)

        if phase == "init":
            phase = "up" if now_online else "down"
            offline_from = bus.last_rx
            continue

        if phase == "up" and not now_online:
            phase = "down"
            offline_from = bus.last_rx
            ev = {
                "ts": now,
                "key": "link",
                "rule": f"无帧超过 {int(round(bus.offline_timeout()))} 秒",
                "value": round(now - offline_from, 1),
                "state": "trigger",
                "msg": "采集端离线：已超时无上报帧",
            }
        elif phase == "down" and now_online:
            phase = "up"
            gap = int(max(0, now - offline_from))
            ev = {
                "ts": now,
                "key": "link",
                "rule": "采集端恢复",
                "value": float(gap),
                "state": "recover",
                "msg": f"采集端恢复上报（离线 {gap} 秒）",
            }
        else:
            continue

        try:
            event_sink.emit(ev, TYPE_LINK)
        except Exception as exc:
            print(f"[LINK] 事件处理失败: {exc}")
        print(f"[LINK] {ev['state']} {ev['msg']}")


@asynccontextmanager
async def lifespan(app):
    store.open()
    bus.add_listener(store.insert)
    if config.ALARM_ENABLED:
        bus.add_listener(alarm.evaluate)      # 阈值判断 + 事件落库 + MQTT 外发

    # MQTT 三件事：当数据源收帧、转发上行、接收下行命令
    loop = asyncio.get_running_loop()
    last_frame = {"ts": 0.0}

    def _ingest(sample):
        # 历史补传只入库并进入北向队列，不覆盖实时读数、刷新在线时间或触发告警。
        if sample.get("replay"):
            loop.call_soon_threadsafe(store.insert, sample)
            return
        # 用相邻帧间隔反推真实上报周期（比配置值更可信，STM32 侧可远程改）
        ts = sample.get("ts") or time.time()
        prev = last_frame["ts"]
        if prev and 1.0 <= ts - prev <= 300.0 and bus.online():
            observed_interval = ts - prev
            with command_lock:
                bus.set_report_interval(observed_interval)
                state["interval"] = round(bus.report_interval)
        last_frame["ts"] = ts
        # paho 在自己的线程回调，这里切回事件循环再进总线
        asyncio.run_coroutine_threadsafe(bus.publish(sample), loop)

    mqtt_link.on_sample = _ingest
    mqtt_link.on_diag = _receive_diag
    mqtt_link.on_control = _apply_control

    def _command_ack(body):
        cmd_id = body.get("cmd_id")
        try:
            cmd_id = int(cmd_id)
        except (TypeError, ValueError):
            return
        with command_lock:
            pending = pending_commands.pop(cmd_id, None)
            result = {"cmd_id": cmd_id, "status": body.get("status", "invalid"),
                      "cmd": body.get("cmd"), "ts": time.time()}
            if pending is None:
                result["status"] = "late_or_unknown"
            elif result["status"] in ("executed", "accepted") and isinstance(body.get("state"), dict):
                state.update(body["state"])
                if body["state"].get("interval") is not None:
                    try:
                        bus.set_report_interval(float(body["state"]["interval"]), "ack")
                    except (TypeError, ValueError):
                        pass
            if pending is not None:
                result["cmd"] = pending["cmd"]
                result["val"] = pending["val"]
            command_results.append(result)
            del command_results[:-32]
        print(f"[CMD] ACK {result}")

    mqtt_link.on_ack = _command_ack
    mqtt_link.start()

    if config.MQTT_FORWARD:
        bus.add_listener(mqtt_link.publish_up)

    # 北向补传：断网时数据只在库里堆着，恢复后按顺序补发
    forwarder.start()

    tasks = await start_sources(config, bus)
    tasks.append(asyncio.create_task(_link_watchdog()))
    print(f"[WEB] http://0.0.0.0:{config.HTTP_PORT}")
    yield

    for task in tasks:
        task.cancel()
    forwarder.stop()
    mqtt_link.stop()
    store.close()


app = FastAPI(title="K1 MINI IoT Edge Gateway", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/latest")
def api_latest():
    return {
        "online": bus.online(),
        "count": len(bus.samples),
        "topic": {"up": mqtt_link.topic_up, "down": mqtt_link.topic_down},
        "sample": bus.latest(),
        "sources": {
            "sim": config.SIM_ENABLED,
            "serial": config.SERIAL_ENABLED,
            "tcp": config.TCP_ENABLED,
            "mqtt": config.MQTT_SOURCE_ENABLED,
        },
        "state": state,
        "commands": _command_snapshot(),
    }


@app.get("/api/history")
def api_history(minutes: int = 0):
    """时间窗历史：优先查库（长时间窗也能拿全），库里没数据才退回内存。"""
    if minutes > 0:
        points = store.history(minutes * 60)
        if points:
            return {"points": points, "origin": "db"}
    return {"points": bus.history(minutes), "origin": "memory"}


@app.get("/api/health")
def api_health():
    link = bus.link_diagnostics()
    return {
        "ok": True,
        "ts": round(time.time(), 1),
        "uptime_s": round(time.time() - STARTED_AT, 0),
        "mqtt": {
            "enabled": config.MQTT_ENABLED,
            "connected": mqtt_link.connected,
            "host": config.MQTT_HOST,
            "topic": mqtt_link.topic_up,
        },
        "db_rows": store.count(),
        "memory_points": len(bus.samples),
        "device": _device_snapshot(),
        "link": link,
        "diagnostics": {
            "device_seen": bus.last_rx > 0,
            "device_source": (bus.latest() or {}).get("source"),
            "mqtt_source_enabled": config.MQTT_SOURCE_ENABLED,
            "mqtt_connected": mqtt_link.connected,
            "forward": forwarder.stats(),
            "pending_commands": len(_command_snapshot()["pending"]),
        },
        "clients": len(bus.clients),
        "state": state,
    }


@app.get("/api/status")
def api_status():
    """链路与运行状态：前端顶部的链路状态条靠它判断每一段是否在线。"""
    sample = bus.latest()
    link = bus.link_diagnostics()
    return {
        "ts": round(time.time(), 1),
        "uptime_s": round(time.time() - STARTED_AT, 0),
        "online": link["online"],
        "ota": ota_manager.snapshot(),
        "last_age_s": link["last_age_s"],
        "link": link,
        "source": sample.get("source") if sample else None,
        "seq": sample.get("seq") if sample else None,
        "count": len(bus.samples),
        "db_rows": store.count(),
        "clients": len(bus.clients),
        "mqtt": {
            "enabled": config.MQTT_ENABLED,
            "connected": mqtt_link.connected,
            "host": config.MQTT_HOST,
            "port": config.MQTT_PORT,
            "topic": mqtt_link.topic_up,
        },
        "sources": {
            "sim": config.SIM_ENABLED,
            "serial": config.SERIAL_ENABLED,
            "tcp": config.TCP_ENABLED,
            "mqtt": config.MQTT_SOURCE_ENABLED,
        },
        "forward": forwarder.stats(),
        "alarm": alarm.brief(),
        "net": _net_brief(),
        "device": _device_snapshot(),
        "state": state,
        "commands": _command_snapshot(),
    }


class Control(BaseModel):
    cmd: str
    val: int | None = None


@app.get("/api/logs")
async def api_logs(source: str = "gateway", lines: int = 200, grep: str = ""):
    """网页日志页：返回 systemd journal 的尾部若干行。"""
    from app.logs import UNITS, tail

    if source not in UNITS:
        raise HTTPException(400, f"source 只支持 {list(UNITS)}")
    return await tail(source, lines, grep.strip())


@app.get("/api/alarm")
def api_alarm():
    """当前规则 + 正在告警的条目。"""
    return alarm.snapshot()


class RulesUpdate(BaseModel):
    hold_s: float | None = None
    rules: list[dict] | None = None


@app.post("/api/alarm/rules")
def api_alarm_rules(u: RulesUpdate):
    """前端改阈值：只接受 lo/hi/enabled 与 hold_s，改完立即生效并持久化。"""
    return alarm.update(u.model_dump(exclude_none=True))


@app.get("/api/events")
def api_events(limit: int = 100):
    return {"events": store.list_events(limit), "total": store.count_events(),
            "suppress": event_sink.stats()}


@app.post("/api/events/{event_id}/ack")
def api_event_ack(event_id: int, by: str = "web"):
    """人工确认：只对未确认的事件生效，重复确认返回 404。"""
    ev = event_sink.ack(event_id, by)
    if ev is None:
        raise HTTPException(404, "事件不存在或已确认")
    return {"ok": True, "event": ev}


@app.post("/api/control")
def api_control(c: Control):
    if c.cmd not in ALLOWED_CMDS:
        raise HTTPException(400, f"cmd 只支持 {list(ALLOWED_CMDS)}")

    if c.cmd == "interval":
        if c.val is None:
            raise HTTPException(400, "interval 需要 val（1~300 秒）")
        val = max(1, min(300, c.val))
    else:
        val = 1 if (c.val is None or c.val) else 0

    global next_cmd_id
    with command_lock:
        cmd_id = next_cmd_id
        next_cmd_id = (next_cmd_id % 2147483647) + 1
        pending_commands[cmd_id] = {"cmd": c.cmd, "val": val,
                                    "created": time.monotonic(), "status": "waiting_ack"}
        sent = mqtt_link.publish_cmd(cmd_id, c.cmd, val)
        if not sent:
            pending_commands.pop(cmd_id, None)
            command_results.append({"cmd_id": cmd_id, "status": "publish_failed",
                                    "cmd": c.cmd, "ts": time.time()})
            del command_results[:-32]
    return {"sent": sent, "cmd_id": cmd_id, "status": "waiting_ack" if sent else "publish_failed",
            "topic": mqtt_link.topic_down, "ack_topic": mqtt_link.topic_ack,
            "payload": {"cmd_id": cmd_id, "cmd": c.cmd, "val": val}}


@app.get("/api/commands")
def api_commands():
    return _command_snapshot()


@app.get("/api/firmware")
def api_firmware():
    return {"firmware": ota_manager.catalog(), "job": ota_manager.snapshot(),
            "history": ota_manager.history[-20:]}


@app.put("/api/firmware/{version}")
async def api_upload_firmware(version: str, request: Request):
    try:
        data = await request.body()
        return {"ok": True, "firmware": ota_manager.upload(version, data)}
    except ValueError as exc:
        raise HTTPException(400, str(exc))


class OtaStart(BaseModel):
    version: str


@app.post("/api/ota")
def api_ota_start(req: OtaStart):
    global next_cmd_id
    with command_lock:
        cmd_id = next_cmd_id
        next_cmd_id = (next_cmd_id % 2147483647) + 1
    with command_lock:
        pending_commands[cmd_id] = {"cmd": "ota", "val": req.version,
                                    "created": time.monotonic(), "status": "waiting_ack"}
    try:
        job = ota_manager.start(req.version, cmd_id, mqtt_link.publish_command_payload)
    except ValueError as exc:
        with command_lock:
            pending_commands.pop(cmd_id, None)
        raise HTTPException(400, str(exc))
    if job["status"] == "publish_failed":
        with command_lock:
            pending_commands.pop(cmd_id, None)
        raise HTTPException(503, job["error"])
    return {"ok": job["status"] != "publish_failed", "cmd_id": cmd_id, "job": job}


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    bus.clients.add(ws)
    try:
        await ws.send_json({
            "type": "hello",
            "online": bus.online(),
            "count": len(bus.samples),
            "sample": bus.latest(),
        })
        while True:
            await ws.receive_text()       # 前端不主动发消息，仅用于感知断开
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        bus.clients.discard(ws)
