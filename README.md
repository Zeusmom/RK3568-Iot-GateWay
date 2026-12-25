# STM32 + ARM Linux 异构数据采集与监控终端

> 在一块 KICKPI K1 MINI（RK3568）上做的**工业边缘网关**：STM32F407 负责传感器采集与执行器控制，
> RK3568 跑 Ubuntu 承担接入、存储、断网补传、阈值告警与可视化，同时提供 **Web** 和 **Qt** 两套界面。
> 开发全程无屏（SSH + VNC），复用了 `D:\EveryProject\STM32F4Project\IoTEdgeGateway` 的 STM32 工程。
> **当前接入方式**：STM32 网口版固件（`APP_NET_ETH=1`，LAN8720 + LwIP MQTT over TCP）静态 `192.168.10.2`
> 直连 RK3568 网口A `192.168.10.1:1883`；ESP8266 WiFi（`APP_NET_ETH=0`）与串口/裸 TCP 网关数据源作为备选保留。

![深色主页](docs/screenshots/qt-q_home.png)

## 1. 做了什么

| 能力 | 说明 |
|---|---|
| 实时采集 | 温度 / 湿度 / 光照 / 气压，STM32 周期上报，周期可下发；界面保留紫外与外部探头卡片，但网口版固件已移除 GUVA 且 RS485 编译关闭，这两路暂为 `null` |
| 链路诊断 | 采集端 → 以太网 → 网关 → MQTT → 云端补传 → 显示端，逐段亮灯判断；设备诊断页显示实际周期、最近帧年龄和动态离线阈值 |
| 断网补传 | 采到即入库，`fwd=0` 当持久化队列；云端恢复后按行号补发。本机 broker 走 QoS1 逐条确认，公有云（巴法云不回 PUBACK）走 QoS0 + 限速 |
| 阈值告警 | 规则前端可编辑（下限/上限/启用），`hold_s` 防抖，触发与恢复都落库并发 `edge/alarm` |
| 链路事件 | 超过动态阈值（最低默认 30s）无采样帧判定离线，写一条 `link` 离线事件；恢复上报再写一条并带离线时长，同样发 `edge/alarm` |
| 设备诊断 | Web 和板上 Qt 的「设备诊断」展示 STM32 运行时间、复位原因、FreeRTOS/LVGL 堆、任务栈高水位、W25Q、MQTT、SNTP 和传感器状态 |
| 远程控制 | 下行 `led` / `beep` / `interval`，通过 `cmd_id` + `edge/ack` 确认执行和实际状态；上报周期 1~300 秒 |
| 页面看日志 | 通过 `journalctl` 读网关 / mosquitto / 云端 broker 日志，不依赖 SSH |
| 双出口 failover | 有线 `end1` 优先、板载 WiFi `wlan0` 兜底：网线插拔自动重连，有线「假在线」（carrier 正常但 ping 不到网关）自动降级到 WiFi，恢复后自动回切；出口实时显示在状态页 |
| MQTT 鉴权 | mosquitto 关匿名 + 账号密码 + 主题 ACL：设备账号写 `edge/property`/`edge/ack`、读 `edge/cmd`；网关账号读 `edge/property`/`edge/ack`、写 `edge/cmd`/`edge/alarm` |
| 双前端 | Web 单文件（Canvas 手绘图表，零 CDN）+ Qt 5.15 桌面端（**EdgeScope**），都支持深/浅主题 |

## 2. 系统架构

```
       温度/湿度/光照/气压 + LED/蜂鸣器
                          │
       STM32F407（采集 + 执行，网口版 APP_NET_ETH=1）
                          │ RMII + LAN8720A，静态 192.168.10.2
                          │ 以太网（MQTT over TCP :1883，B1 拨码 ON）
                          ▼
        ┌──────── mosquitto :1883 ────────┐   edge/property
        │         RK 网口A 192.168.10.1   │
        │        RK3568 · Ubuntu 24.04    │
        │   ┌─────────────────────────┐   │
        └──▶│ 边缘网关 Python/FastAPI │   │  systemd: iot-gateway
            │  ├ SQLite(WAL) samples   │   │
            │  ├ SQLite events         │   │
            │  ├ 补传队列 fwd=0/1      │───┼──▶ 巴法云 mqtt.bemfa.com:9501
            │  ├ 告警引擎（阈值+防抖） │───┼──▶ edge/alarm
            │  └ HTTP :8000 + WS /ws   │   │
            └───────────┬─────────────┘   │
                        │                 │
            ┌───────────┴───────────┐     │
            ▼                       ▼     ▼
       Web 前端               Qt 5.15 显示端
   （单文件 Canvas）        （Widgets + QtCharts）
```

> 备选链路：网关启用 `SERIAL_ENABLED` / `TCP_ENABLED`（9000）接收串口 / 裸 TCP JSON 行；
> STM32 也可切回 WiFi 版（`APP_NET_ETH=0`）经 ESP8266 连本机 mosquitto。
> 板载 WiFi（`wlan0`，SWT6621S）已可用并连上 `CMCC-uf39`（`192.168.1.3`，metric 600），
> 作为 `end1`（metric 101）之外的备份出口；`edge-net-failover.service` 负责插拔自愈与假在线降级（见 5.5）。

MQTT 报文与 STM32 固件 `app_pack.c` 一致。网口版通过 `app_config.h` 的 `APP_NET_ETH=1` 启用 LAN8720 + LwIP，
broker/主题在 `app_secrets.h` 的 `EDGE_MQTT_*` 宏里配置；`ts` 为 UTC 秒（RTC 授时后才出现），`null` 表示该通道无效：

```json
{"id":"<seq>","ts":1798008101,"params":{"temp":"6.1","humi":"61.4","lux":"44","press":"1016.5","temp_ext":"null","humi_ext":"null"}}
```

控制 API 返回 `cmd_id` 和 `waiting_ack`。设备执行后发布
`edge/ack`：`{"cmd_id":1,"status":"executed","cmd":"led","state":{"led":1,"interval":5}}`。
`GET /api/commands` 可查等待确认、超时和最近结果。需在 Mosquitto ACL 允许设备账号写 `edge/ack`、
网关账号读 `edge/ack` 后再启用此版本；旧的不带 `cmd_id` 命令仍兼容，但不会回 ACK。

网口固件通过 `edge/diag` 每 10 秒发布一份 QoS0 非保留快照。Mosquitto ACL 中
`user stm32` 下增加 `topic write edge/diag`，`user gateway` 下增加 `topic read edge/diag`。
`/api/status` 和 `/api/health` 的 `device` 返回 `data`、`age_s`、`fresh`。
35 秒无更新时快照过期。内存单位为字节，栈最小剩余量单位为 32 位字；
传感器与授时状态 1/0/-1 表示成功/失败/未知，重连只计首次连接后的成功次数。
诊断帧不入采样库、不触发阈值告警、不刷新采样时间。

网关优先使用诊断帧和 ACK 的周期，缺失时根据连续实时帧推算，离线阈值为
`max(OFFLINE_SEC, 实际周期 × 2.5 + 10 秒)`，避免把 60 秒等长周期误判为离线。
`/api/health` 和 Web 的“设备诊断”页会显示该阈值；补传帧不会参与周期和在线判定。

## 3. 界面

| 页面 | 内容 |
|---|---|
| 主页 | 5 指标曲线（`uv` 已随固件移除而删除；外部探头卡片保留但当前为 `null`），时间窗 5/30/120 分钟，Y 轴分格可调（自动 4 格 / 细 8 / 中 6 / 粗 2，步长按各卡自身量程自适应，刻度最多 6 条），网格 4×4 |
| 状态 | 6 段链路逐段诊断 + 汇总（库中行数、待补传、序号、周期、当前出口、当前告警数） |
| 系统 | 本机 CPU 使用率、内存/磁盘占用、SoC 温度、运行时长、系统负载（读 `/proc` 与 `thermal_zone0`，1.5s 刷新） |
| 控制 | LED 开/关、蜂鸣器、上报周期 1/5/10/30/60 秒 |
| 事件 | 告警横幅、阈值规则编辑与保存、历史事件表 |

<p>
<img src="docs/screenshots/qt-q_p1.png" width="49%">
<img src="docs/screenshots/qt-q_p3.png" width="49%">
</p>
<p>
<img src="docs/screenshots/qt-q_light_home.png" width="49%">
<img src="docs/screenshots/dashboard-dark.jpg" width="49%">
</p>

## 4. 先看三条结论

1. **无屏开发完全可行**：烧录 Linux 镜像后不接屏，用 **SSH（网口）+ 调试串口（USB-TTL，1500000 8N1）** 登录；绿灯常亮 + 蓝灯闪烁 = 系统正常；桌面用 **x11vnc** 投到电脑上。
2. **板内编译就够**：`apt install build-essential python3` + `qmake && make`，**不需要交叉编译、不需要编 SDK**。只有要改 U-Boot / 内核 / 设备树 / 根文件系统出镜像时才需要 SDK（Ubuntu 22.04 主机，16GB+ 内存、500GB 硬盘）。
3. **固件形态由配置切换**：`app_config.h` 的 `APP_NET_ETH` 一个宏决定网口版（1，LwIP + LAN8720）或 WiFi 版（0，ESP8266 AT），再配 `app_secrets.h` 的 `EDGE_MQTT_*` 宏；当前用网口版直连板内 mosquitto，业务层未重写。

## 5. 快速开始

### 5.1 资料与烧录

1. 按 [docs/资料下载链接.md](docs/资料下载链接.md) 下载 `DriverAssitant`、`RKDevTool` 和 K1 MINI 镜像（读云盘里的 `使用说明（必读）.txt`）。
2. 装 DriverAssitant → 开 RKDevTool → 板子进 **LOADER 模式**（`adb reboot loader`，或断电长按 RECOVERY + 上电）→ Upgrade Firmware 选 `.img` → Upgrade → 等重启（绿常亮 + 蓝闪烁）。

### 5.2 登录与开发环境

- 网线接路由器，`ssh kickpi@<IP>`（Ubuntu，密码同名；root/root 亦可）
- 保底通道：USB-TTL 接 40Pin **Pin35/37/39**（交叉 TX/RX、GND 共地、VCC 不接），串口 **1500000**
- 板内：`sudo apt update && sudo apt install -y build-essential git python3 python3-pip qtbase5-dev libqt5charts5-dev`

### 5.3 网关部署（板内）

```bash
# 从 Windows 推送
scp -r gateway/* kickpi@192.168.1.205:/home/kickpi/iot-gateway/

# 板内装依赖并注册服务
ssh kickpi@192.168.1.205
cd ~/iot-gateway
python3 -m venv .venv && .venv/bin/pip install fastapi uvicorn paho-mqtt
sudo cp iot-gateway.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now iot-gateway
```

打开 `http://192.168.1.205:8000` 即为 Web 界面。

### 5.4 Qt 显示端（板内编译运行）

```bash
ssh kickpi@192.168.1.205
cd ~/qt-gateway
qmake && make -j4
nohup ./qt-gateway > /tmp/qt.log 2>&1 &     # 需要 X 桌面，VNC 连 192.168.1.205:5900
```

Qt 只做显示端，业务逻辑全在 Python 网关，避免两套实现漂移。窗口标题与侧栏品牌为 **EdgeScope**。

### 5.5 双出口 failover（可选，板内）

```bash
scp tools/net-failover.sh tools/edge-net-failover.service kickpi@192.168.1.3:/tmp/
ssh kickpi@192.168.1.3
sudo install -m 755 /tmp/net-failover.sh /usr/local/bin/edge-net-failover.sh
sudo cp /tmp/edge-net-failover.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now edge-net-failover
journalctl -u edge-net-failover -f          # 出口变化会打一行日志
```

`/run/edge-net-failover.json` 记录当前出口，网关 `/api/status` 的 `net` 字段读它，Web 与 Qt 状态页显示「出口 有线 end1 / WiFi wlan0」。

### 5.6 接入 STM32

**当前方案：网口直连（MQTT over TCP）。** RK3568 网口A 配静态 `192.168.10.1`，STM32 网口版（B1 拨码 **ON**）
静态 `192.168.10.2`，经 LAN8720 + LwIP 直连板内 mosquitto 的 `1883` 端口，主题 `edge/property`，
clientId `stm32-edgegw-eth`；板内同时设 `MQTT_SOURCE_ENABLED=true`、`SIM_ENABLED=false`（见 `gateway/override.conf`）。

```c
// App/Config/app_config.h
#define APP_NET_ETH 1                      // 1=网口版，0=ESP8266 WiFi 版

// App/Config/app_secrets.h
#define EDGE_MQTT_HOST     "192.168.10.1"  // RK3568 网口A（点对点网段）
#define EDGE_MQTT_PORT     1883
#define EDGE_MQTT_CLIENT   "stm32-edgegw"  // 网口版实际用 stm32-edgegw-eth
#define EDGE_MQTT_TOPIC    "edge/property"
```

网口版当前只有 AHT20/BMP280/BH1750 三路采集：RS485 因 PA2 被 ETH_MDIO 占用被编译排除，GUVA 紫外模块已移除，
所以 `temp_ext`/`humi_ext` 上报 `null`、`uv` 字段不再出现。网口版还支持经 RK3568 的 SNTP 授时与 raw TCP OTA。

备选：
- **ESP8266 WiFi 版**：`APP_NET_ETH=0`，`EDGE_MQTT_HOST` 改成 RK3568 无线地址（如 `192.168.1.205`），B1 拨到 ESP8266 一侧；
- **串口 / 裸 TCP**：STM32 USART6 ↔ K1 MINI UART3（PC6→Pin10、PC7←Pin8、GND↔GND）或 STM32 以太网推 JSON 行到网关 `:9000`，
  详见 [docs/物联网终端-移植方案.md](docs/物联网终端-移植方案.md) 第 3 节与 `gateway/config.py`。

### 5.7 MQTT 鉴权（板内）

```bash
# 建账号 + ACL（stm32 只能写 edge/property、读 edge/cmd；gateway 反向 + edge/alarm）
sudo PASS=你的密码 sh tools/board-setup/03-mqtt-auth.sh              # 先保留匿名，等固件刷完
sudo PASS=你的密码 sh tools/board-setup/03-mqtt-auth.sh --close-anon # 固件与网关都带账号后再关匿名
```

两端凭据：固件在 `App/Config/app_secrets.h` 的 `EDGE_MQTT_USER/PASS`（编译进 CONNECT 报文），
网关在 `iot-gateway.service.d/override.conf` 的 `MQTT_USER/MQTT_PASS`。切换顺序必须是
「先建号（留匿名）→ 刷固件带账号 → 网关带账号 → 关匿名」，否则关匿名那一刻设备就断了，OTA 也发不进去。

## 6. 关键技术点

| 问题 | 做法 | 为什么这样做 |
|---|---|---|
| 断网丢数据 | 入库即持久化，`fwd=0` 当队列；恢复后按 rowid 补发，QoS1 确认成功才置 1 | 用数据库当队列，掉电也不丢；逐条确认避免"发出去就当成功" |
| 告警抖动 | 阈值 + `hold_s` 持续满足才触发，恢复也记事件 | 现场传感器毛刺多，防抖比单点阈值实用 |
| 非法接入 | broker 关匿名 + 账号密码 + 主题 ACL（设备账号只能写上行主题） | 局域网里任何设备都能冒充设备发数据的话，网关数据就不可信 |
| 双端界面 | Web 单文件（零依赖、零 CDN）+ Qt 桌面端 | Web 方便远程看；Qt 是嵌入式岗位的真实交付形态 |
| Y 轴刻度难看 | 量程选 `1/2/5×10ⁿ` 步长后对齐上下界，小数位跟随步长 | 固定小数位会在小量程下出现 6.22/6.16/6.10 这类碎刻度 |
| 窗口被截断 | 排查发现是头部按钮行把窗口**最小宽度**撑到 1181px，而非 `resize` 写死 | Qt 最大化不会小于 minimumSize，改布局才有效 |
| 告警横幅不变色 | `QLabel#banner` 红色写在全局样式表，`setStyleSheet("")` 会回退到红色 | 改为全局绿色 + 告警时显式覆盖 |

更多踩坑记录（掉电事故、AlarmEngine 死锁、`pkill -f` 杀掉 ssh 会话、QtCharts 命名空间等）
见 [docs/开发日志.md](docs/开发日志.md)。

## 7. 目录结构

```text
d:\RK3568\
├─ README.md                     ← 本文件（入口）
├─ docs\
│  ├─ 开发日志.md                 ← 环境基线 + 时间线 + 事故复盘（先读这个）
│  ├─ 应用使用说明.md             ← 日常使用、网页操作、OTA 与故障排查
│  ├─ K1MINI-开发指南.md          ← 主指南：烧录、串口、VNC、网络、外设
│  ├─ 物联网终端-移植方案.md       ← 与 STM32 工程结合的方案（含已实现网关说明）
│  ├─ 环境安装清单.md              ← 装什么、什么时候装
│  ├─ 资料下载链接.md              ← 网盘/在线链接汇总
│  ├─ screenshots\               ← 网页与 Qt 界面截图
│  └─ wiki\                      ← 官方 Wiki 离线副本（50 篇 + 图片）
├─ gateway\                      ← 板内网关源码（部署到 /home/kickpi/iot-gateway）
│  ├─ config.py                  ← 数据源/MQTT/端口/告警全部可配
│  ├─ run.py
│  ├─ app\                       ← main / store / forwarder / alarm / mqtt_link / logs / bus / models
│  ├─ web\index.html             ← Web 前端（单文件，Canvas 手绘图表）
│  ├─ iot-gateway.service        ← 网关 systemd 单元
│  └─ cloud-broker.conf          ← 本机模拟云端 broker（1884，备用/离线演示）
├─ qt-gateway\                   ← Qt 5.15 显示端（板内 qmake && make）
│  ├─ apiclient.h/.cpp           ← HTTP 历史 + WebSocket 实时 + 断线重连 + 控制下发
│  ├─ chartcard.h/.cpp           ← 单指标卡片：当前值 + QLineSeries + 整齐刻度
│  ├─ mainwindow.h/.cpp          ← 左侧导航 + 五页 + 深/浅主题
│  └─ qtgateway.pro
└─ tools\                        ← 烧录工具、VNC 客户端、文档抓取脚本（不入 git）
```

## 8. 文档导航

| 文档 | 内容 |
|---|---|
| [docs/应用使用说明.md](docs/应用使用说明.md) | 面向使用者的启动、监控、控制、告警、OTA 和故障排查说明 |
| [docs/开发日志.md](docs/开发日志.md) | 环境基线、按时间记录的关键步骤与验证结果、事故复盘（如掉电短路）、已知问题、待办 |
| [docs/K1MINI-开发指南.md](docs/K1MINI-开发指南.md) | 板卡参数、按键/LED、40Pin 引脚与电平、烧录步骤、无屏登录、工具选型、接屏幕、常见坑 |
| [docs/物联网终端-移植方案.md](docs/物联网终端-移植方案.md) | 与 STM32 结合的实施方案、接线、JSON 协议、两侧改动、分阶段验收 |
| [docs/环境安装清单.md](docs/环境安装清单.md) | PC 工具、板内开发包、编译链、Qt 三条路线、后续安防/车载项目要加的包 |
| [docs/资料下载链接.md](docs/资料下载链接.md) | 镜像、SDK、原理图、数据手册、DriverAssitant/RKDevTool/SDDiskTool 等链接 |
| [docs/wiki/](docs/wiki/) | 50 篇官方 Wiki 离线副本：镜像安装、SDK 编译、GPIO/UART/I2C/SPI/CAN/PWM/ADC/RTC/DTS/LCD、VNC、Docker、Qt、看门狗、NPU 等 |

## 9. 已知限制

- **入库吞吐实测**（`tools/stress_ingest.py`，虚拟设备走真实 MQTT→落库链路）：100 帧/秒 与 300 帧/秒 **零丢帧**（单核 27%/68%）；~410 帧/秒 时入库 363 行/秒、丢帧 12%、单核 97% 打满。瓶颈先后为 SQLite 每行 fsync（已用 `synchronous=NORMAL` 缓解，丢帧 46%→12%）与单线程解析/广播
- 板载 WiFi 实测可用（`wlan0` 能扫描并连上 2.4G AP）；内核里 `SEEKWAVE_NV_SWT6621S.bin` 加载失败只影响蓝牙 NV，蓝牙控制器 `hci0` 仍正常工作
- 网口版 STM32 固件占用了 PA2，板载 RS485（KTH2-R）编译关闭，`temp_ext`/`humi_ext` 为 `null`（卡片保留，等 RS485 迁 UART4 后恢复）；`uv` 通道已从固件、网关解析、Web/Qt 界面与告警规则中彻底删除
- 时间戳：优先用固件 `ts`（UTC 秒），缺失或与网关时钟偏差超 1 天时回退接收时间（防 RTC 未授时）
- Qt 端尚未接实体屏（现通过 x11vnc 远程查看），EGLFS 全屏待接屏后验证
- 北向已接真实公有云（巴法云 `mqtt.bemfa.com:9501`，主题 `DEMOTEST`）。该平台不回 PUBACK，只能用 QoS0 + `CLOUD_RATE_S` 限速，送达确认弱于本机 broker
- 上下行主题已拆分：设备只发布 `edge/property`、只订阅 `edge/cmd`，网关订阅上行、向 `edge/cmd` 下发，避免 broker 回环投递撑爆设备接收队列
- 传感器未做工业级标定，数据用于功能验证
