# RK3568 / KICKPI K1 MINI 资料库

> 目标：把 K1 MINI（RK3568）做成"物联网工业网络终端"，先无屏开发，跑通后再接屏幕；复用 `D:\EveryProject\STM32F4Project\IoTEdgeGateway` 的 STM32 工程。

## 先看这三条结论

1. **无屏开发完全可行**：烧录 Linux（Debian/Ubuntu）镜像后不接屏，用 **SSH（网口 DHCP）+ 调试串口（USB-TTL，1500000 8N1）** 登录；绿灯常亮 + 蓝灯闪烁 = 系统正常。
2. **开发工具**：PC 上 **VS Code + Remote-SSH** 直接编辑/运行板上的代码（最推荐）；MobaXterm 做串口 + SSH + SCP；板上 `apt install build-essential python3` 即可板内编译，**不需要交叉编译也能开始**。
3. **不需要编译 SDK**：写应用（Python/C/C++/Go）、装 MQTT/Web/Modbus 都直接用官方镜像 + apt/pip。只有要改 **U-Boot/内核/设备树/根文件系统出镜像** 时才需要 SDK（Ubuntu 22.04 主机，16GB+ 内存、500GB 硬盘）。

## 文档导航

| 文档 | 内容 |
|---|---|
| [docs/开发日志.md](docs/开发日志.md) | **开发日志**：环境基线、按时间记录的关键步骤与验证结果、事故复盘（如掉电短路）、已知问题、待办 |
| [docs/K1MINI-开发指南.md](docs/K1MINI-开发指南.md) | **主文档**：板卡参数、按键/LED、40Pin 引脚与电平、烧录步骤（USB/TF）、无屏登录（SSH/串口/WiFi/ADB）、工具选型、SDK 要不要编、外设要点、接屏幕、常见坑 |
| [docs/物联网终端-移植方案.md](docs/物联网终端-移植方案.md) | **与 STM32 `IoTEdgeGateway` 结合的实施方案**：推荐架构、接线（STM32 USART6 ↔ K1 MINI UART3）、JSON 行协议、两侧改动、功能对照、M0~M5 分阶段验收 |
| [docs/环境安装清单.md](docs/环境安装清单.md) | **装什么、什么时候装**：PC 工具、板内开发包、编译链（板内/交叉/SDK）、Qt 三条路线、以后做安防监控/车载系统要加装的包 |
| [docs/资料下载链接.md](docs/资料下载链接.md) | 百度网盘链接汇总：K1 MINI 镜像、RK356x-3588 SDK、原理图、RK3568 数据手册、DriverAssitant/RKDevTool/SDDiskTool/MobaXterm/ADB |
| [docs/wiki/](docs/wiki/) | **50 篇官方 Wiki 离线副本**（Markdown + 本地图片，约 77MB）：K1 MINI 手册、镜像安装、SDK 编译、串口/SSH、GPIO/UART/I2C/SPI/CAN/PWM/ADC/RTC/DTS/LCD、Linux 定制、网络、VNC、Docker、Qt、看门狗、NPU、常见问题 |
| [tools/fetch_wiki.py](tools/fetch_wiki.py) | 离线文档更新脚本：`python tools/fetch_wiki.py --force` |

## 5 分钟上手路径

1. **下资料**：按 [docs/资料下载链接.md](docs/资料下载链接.md) 下载 `DriverAssitant`、`RKDevTool` 和 K1 MINI 的 Debian/Ubuntu 镜像（读云盘里的 `使用说明（必读）.txt`）。
2. **烧录**：装 DriverAssitant → 开 RKDevTool → 板子进 **LOADER 模式**（断电长按 RECOVERY + 上电，或通电长按 RECOVERY + 短按 RESET）→ Upgrade Firmware 选 `.img` → Upgrade → 等重启（绿常亮 + 蓝闪烁）。
3. **无屏登录**：
   - 网线接路由器 → 路由器里查 IP → `ssh kickpi@<IP>`（Ubuntu）或 `ssh linaro@<IP>`（Debian），密码同名（root/root 亦可）；
   - 同时接好 USB-TTL 到 40Pin **Pin35/37/39**（交叉 TX/RX、GND 共地、VCC 不接），MobaXterm 串口 **1500000**，作为保底通道。
4. **建开发环境**：VS Code 装 Remote-SSH 连板子；板上 `sudo apt update && sudo apt install -y build-essential git python3 python3-pip`；`sudo usermod -aG dialout $USER`。
5. **接 STM32**：按 [docs/物联网终端-移植方案.md](docs/物联网终端-移植方案.md) 第 3 节把 STM32 **PC6(TX)→Pin10、PC7(RX)←Pin8、GND↔GND**，先验证串口 JSON 行，再跑网关程序。

## 目录结构

```text
d:\RK3568\
├─ README.md                     ← 本文件（入口）
├─ docs\
│  ├─ 开发日志.md                 ← 环境基线 + 时间线 + 事故复盘（先读这个）
│  ├─ K1MINI-开发指南.md          ← 主指南
│  ├─ 物联网终端-移植方案.md       ← STM32 工程结合方案（含 8.5 已实现网关）
│  ├─ 环境安装清单.md              ← 装什么、什么时候装
│  ├─ 资料下载链接.md              ← 网盘/在线链接汇总
│  └─ wiki\                      ← 官方 Wiki 离线副本（50 篇 + 图片）
│     ├─ overview\
│     ├─ Products\
│     └─ assets\                 ← 离线图片（引脚图、电压图、接线图等）
├─ gateway\                      ← 板内网关源码（部署到 /home/kickpi/iot-gateway）
│  ├─ config.py                  ← 数据源/MQTT/端口全部可配
│  ├─ run.py
│  ├─ app\                       ← models / bus / store / mqtt_link / sources / main
│  ├─ web\index.html             ← 复用 STM32 工程 tools/web 的仪表盘
│  └─ iot-gateway.service        ← systemd 单元
└─ tools\
   ├─ fetch_wiki.py              ← 重新抓取/更新离线文档
   ├─ board-setup\               ← 板内环境初始化脚本（解除 apt hold + 装开发包）
   ├─ RKDevTool_v3.30_for_window\ ← 烧录工具
   ├─ DriverAssitant_v5.13\      ← 瑞芯微 USB 驱动
   └─ vncviewer64-1.16.2.exe     ← TigerVNC 客户端
```
