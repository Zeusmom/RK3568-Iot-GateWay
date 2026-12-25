"""网关运行配置：全部可用环境变量覆盖，默认值面向本板（K1 MINI / Ubuntu 24.04）。

数据源可同时开启多个，上行报文格式与 STM32 固件 app_pack.c 完全一致：
    {"id":"42","params":{"temp":"25.5","humi":"56.0","lux":"320",
                         "press":"1013.2","temp_ext":"26.6","humi_ext":"68.7"}}
无效通道用字符串 "null"。
"""

import os


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except ValueError:
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


# ---------------------------- 数据源 ----------------------------
# 模拟数据源默认关闭：没接设备时宁可页面空着，也不要静默上报假数据。
# 需要无硬件演示时显式开：SIM_ENABLED=true ./run.sh 或写进 override.conf
SIM_ENABLED = _env_bool("SIM_ENABLED", False)
SIM_INTERVAL_S = _env_float("SIM_INTERVAL_S", 2.0)    # 模拟上报周期

SERIAL_ENABLED = _env_bool("SERIAL_ENABLED", False)   # 串口接 STM32（UART3）
SERIAL_PORT = os.getenv("SERIAL_PORT", "/dev/ttyS3")
SERIAL_BAUD = _env_int("SERIAL_BAUD", 115200)

TCP_ENABLED = _env_bool("TCP_ENABLED", False)         # 双网口：STM32 走以太网推 JSON 行
TCP_PORT = _env_int("TCP_PORT", 9000)

# ---------------------------- 北向 MQTT ----------------------------
MQTT_ENABLED = _env_bool("MQTT_ENABLED", True)
MQTT_HOST = os.getenv("MQTT_HOST", "127.0.0.1")
MQTT_PORT = _env_int("MQTT_PORT", 1883)
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", "k1mini-gateway")
MQTT_USER = os.getenv("MQTT_USER", "")
MQTT_PASS = os.getenv("MQTT_PASS", "")
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "edge/property")
# 下行命令独立主题：避免设备订阅自身上行主题导致 broker 回环投递
MQTT_CMD_TOPIC = os.getenv("MQTT_CMD_TOPIC", "edge/cmd")  # 与固件 CLOUD_TOPIC_POST 对齐
MQTT_ACK_TOPIC = os.getenv("MQTT_ACK_TOPIC", "edge/ack")
MQTT_DIAG_TOPIC = os.getenv("MQTT_DIAG_TOPIC", "edge/diag")
MQTT_PUBLISH_S = _env_float("MQTT_PUBLISH_S", 2.0)     # 上行节流

# STM32 经 ESP8266 直接把同一主题的帧发到本机 mosquitto 时，把 MQTT 也当成数据源：
#   开启后网关从 MQTT 收帧入库/上网页，并且默认不再向同主题转发（避免自己收自己）。
MQTT_SOURCE_ENABLED = _env_bool("MQTT_SOURCE_ENABLED", False)
MQTT_FORWARD = _env_bool("MQTT_FORWARD", not MQTT_SOURCE_ENABLED)

# ---------------------------- 北向补传（上云） ----------------------------
# 南向：STM32 -> 本机 mosquitto(1883) -> 网关
# 北向：网关 -> 云端 broker(默认 1884) -> cloud/property
# 云端断开时数据只在 SQLite 里堆着（fwd=0），恢复后按 rowid 顺序 QoS1 补发。
CLOUD_ENABLED = _env_bool("CLOUD_ENABLED", True)
CLOUD_HOST = os.getenv("CLOUD_HOST", "127.0.0.1")
CLOUD_PORT = _env_int("CLOUD_PORT", 1884)
CLOUD_TOPIC = os.getenv("CLOUD_TOPIC", "cloud/property")
CLOUD_ALARM_TOPIC = os.getenv("CLOUD_ALARM_TOPIC", CLOUD_TOPIC)
CLOUD_CLIENT_ID = os.getenv("CLOUD_CLIENT_ID", "k1mini-forwarder")
CLOUD_USER = os.getenv("CLOUD_USER", "")
CLOUD_PASS = os.getenv("CLOUD_PASS", "")
CLOUD_BATCH = _env_int("CLOUD_BATCH", 50)             # 每轮补传条数
CLOUD_POLL_S = _env_float("CLOUD_POLL_S", 0.5)        # 补传轮询间隔
# 公有云（如巴法云）不回 PUBACK，QoS1 等确认会一直超时，需按平台设 QoS0；
# QoS0 下只要 publish 成功入队即视为送达，可靠性依赖 broker 端收包。
CLOUD_QOS = _env_int("CLOUD_QOS", 1)
CLOUD_ACK_TIMEOUT = _env_float("CLOUD_ACK_TIMEOUT", 5.0)   # QoS1 等 PUBACK 的秒数
CLOUD_RATE_S = _env_float("CLOUD_RATE_S", 0.0)             # 两条之间的最小间隔，防云平台限速
CLOUD_AGGREGATE_S = _env_float("CLOUD_AGGREGATE_S", 10.0)  # 公有云环境数据聚合窗口
CLOUD_FIRMWARE_DIR = os.getenv("CLOUD_FIRMWARE_DIR", "data/firmware")
CLOUD_OTA_HOST = os.getenv("CLOUD_OTA_HOST", "192.168.10.1")
CLOUD_OTA_PORT = _env_int("CLOUD_OTA_PORT", 9000)

# ---------------------------- 告警 ----------------------------
ALARM_ENABLED = _env_bool("ALARM_ENABLED", True)
ALARM_RULES_PATH = os.getenv("ALARM_RULES_PATH", "data/rules.json")
ALARM_TOPIC = os.getenv("ALARM_TOPIC", "edge/alarm")

# ---------------------------- Web / 存储 ----------------------------
HTTP_PORT = _env_int("HTTP_PORT", 8000)
DB_PATH = os.getenv("DB_PATH", "data/gateway.db")
OFFLINE_SEC = _env_float("OFFLINE_SEC", 30.0)          # 未获得实际周期时的最小离线阈值
MAX_POINTS = _env_int("MAX_POINTS", 1800)              # 内存曲线点数（约 1 小时 @2s）
KEEP_DAYS = _env_int("KEEP_DAYS", 7)                   # SQLite 保留天数
