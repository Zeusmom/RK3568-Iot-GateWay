# KICKPI K1 MINI（RK3568）开发指南 —— 无屏起步版

> 面向"物联网工业网络终端"目标整理。所有信息来自 KICKPI 官方 Wiki（doc.kickpi.cn）与官网，离线副本见 `docs/wiki/`。
> 配套方案：[物联网终端-移植方案.md](物联网终端-移植方案.md)（结合 STM32F407 `IoTEdgeGateway` 工程）。

---

## 0. 先给结论

| 问题 | 结论 |
|---|---|
| 能不能无屏开发？ | **能，而且是官方支持的标准用法**。烧录后不接屏幕，靠 **SSH（网口 DHCP）+ 调试串口（USB-TTL，1500000 8N1）** 登录；绿 LED 常亮 + 蓝 LED 闪烁即系统正常。 |
| 用什么工具开发？ | 主力：**PC 上 VS Code + Remote-SSH 直接编辑/运行板上的代码**；备选：MobaXterm（串口 + SSH + SCP）、`scp/rsync` 传文件。板上有 Debian/Ubuntu，直接 `apt install build-essential python3` 就能板内编译。 |
| 需要编译 SDK 吗？ | **前期不需要**。写应用（Python/C/C++/Go）、装软件、跑 MQTT/Web/Modbus 全部不用 SDK。只有要改 **U-Boot / 内核 / 设备树 / 根文件系统并自己出镜像** 时才需要 SDK（需 Ubuntu 22.04 主机，16GB+ 内存、500GB 硬盘）。 |
| 开发板内开发还是交叉编译？ | 都行：Python/脚本/中小型 C 程序**直接在板内编译**最省事；大型 C/C++ 工程再上 PC 交叉编译（`aarch64-linux-gnu-gcc` 或 SDK 工具链）。 |
| 和 STM32 工程怎么结合？ | 推荐 **STM32 继续做采集/执行节点，K1 MINI 做边缘网关**：STM32 用原来的 USART6（原 ESP8266 口）发 JSON 行，K1 MINI 用 UART3 收，负责 MQTT 上云、Web 仪表盘、断网缓存、看门狗、OTA。详见配套方案。 |

---

## 1. 板卡速览

### 1.1 核心参数（官方手册）

| 项目 | 参数 |
|---|---|
| SoC | Rockchip **RK3568B2** |
| CPU | 四核 ARM Cortex-A55 @ 2.0 GHz |
| GPU / NPU | Mali-G52 2EE / RKNN **1 TOPS** |
| 内存 / 存储 | 2GB 或 4GB DDR；16GB / 32GB / 64GB eMMC；支持 TF 卡、M.2 M-Key（PCIe 2.0）SSD |
| 电源 | **DC 12V**，5.5mm×2.1mm 圆口，建议 **≥2A**（手册基准 2A；裸板功耗约 2.4W） |
| 网络 | **双千兆以太网**；板载 WiFi/蓝牙模块 **VS6621SR80**（2.4G/5G 双频、WiFi 6、BT 5.4）；支持 PH2.0 4G 模块（EC200A/EC200M） |
| USB | USB3.0 Type-A ×1、USB2.0 Type-A ×1、**USB2.0 Type-C OTG ×1（烧录用）** |
| 显示 | HDMI ×1（最高 4096×2304@60Hz）；MIPI-DSI ×2（1080P）；单路 LVDS ×2（720P）；双路 LVDS ×1（1080P） |
| 摄像头 | MIPI CSI 4-Lane ×1（22Pin FPC，兼容 OV5647） |
| 扩展 | **40Pin 2.54mm 排针**：GPIO×26、UART×5、SPI×1、PWM×10、ADC×1、I2C×2、PDM×3、I2S×1、CAN×2 |
| 其他 | RTC 电池座（MX1.25 2Pin）、5V 风扇座、3.5mm 耳机（仅输出）、TF 卡槽 |
| 系统 | 出厂 Android 13；官方镜像 Debian 11/12、Ubuntu 20.04/24.04、Android 13/14、OpenHarmony 6.1 |
| 工作温度 | 0℃ ~ 80℃ |
| PCB | 141mm × 80mm |

> 注意：**K1 MINI 板载没有 RS485 收发器、没有 AHT20/BMP280 等传感器**。工业 485 需要外接 USB-RS485 或 3.3V TTL 转 RS485 模块（见第 7 节）。

### 1.2 按键与指示灯

| 器件 | 说明 |
|---|---|
| **POWER** | 开机/关机；长按强制断电 |
| **RESET** | 热复位 |
| **RECOVERY** | U-Boot 识别：断电时长按 + 上电（或通电时长按 + 短按 RESET）→ **LOADER 模式**，用于整包/分区烧录 |
| **MASKROM** | SoC 识别：同样操作 → **MASKROM 模式**，系统损坏/变砖时的强制烧录模式 |
| 绿色 LED | 电源指示灯，接 12V 即常亮（直接由电源供电） |
| 蓝色 LED | 内核心跳灯，**闪烁 = 内核正常**；熄灭或常亮 = 内核异常 |

### 1.3 默认账号

| 系统 | 普通用户 | root |
|---|---|---|
| Debian 11/12 | `linaro / linaro`（部分新镜像也有 `kickpi / kickpi`） | `root / root` |
| Ubuntu 20.04/24.04 | `kickpi / kickpi` | `root / root` |
| Android | 无（用 ADB） | — |

### 1.4 40Pin 扩展引脚（2×20，2.54mm）

带 `*` 为默认复用功能。电平：**22/24/36/38/40 为 1.8V，其余信号脚为 3.3V**（见官方电压图 `docs/wiki/assets/Products_Peripherals-and-Interfaces_Pinout/image-20260612111734559.png`）。

| 引脚 | 功能（*为默认） | 引脚 | 功能（*为默认） |
|---|---|---|---|
| 1 | VCC_3V3 | 2 | VCC_5V0 |
| 3 | CAN1_RX_M0 / UART3_RX_M0 / ***I2C3_SDA_M0** / GPIO1_A0 | 4 | VCC_5V0 |
| 5 | CAN1_TX_M0 / UART3_TX_M0 / ***I2C3_SCL_M0** / GPIO1_A1 | 6 | GND |
| 7 | PDM_CLK1_M0 / *GPIO1_A4 | 8 | GPIO3_B7 / PWM12_M0 / ***UART3_TX_M1** |
| 9 | GND | 10 | GPIO3_C0 / PWM13_M0 / ***UART3_RX_M1** |
| 11 | PDM_SDI3_M0 / *GPIO1_B0 | 12 | GPIO0_C2 / *PWM3_IR |
| 13 | PDM_SDI2_M0 / *GPIO1_B1 | 14 | GND |
| 15 | PDM_SDI1_M0 / *GPIO1_B2 | 16 | GPIO3_C4 / ***UART7_TX_M1** / PWM14_M0 |
| 17 | VCC_3V3 | 18 | GPIO3_C5 / ***UART7_RX_M1** / PWM15_IR_M0 |
| 19 | CAN1_TX_M1 / PWM15_IR_M1 / ***SPI3_MOSI_M1** / I2S3_SCLK_M1 / GPIO4_C3 | 20 | GND |
| 21 | UART9_TX_M1 / PWM12_M1 / ***SPI3_MISO_M1** / I2S3_SDO_M1 / GPIO4_C5 | 22 | GPIO4_B4 / CAN2_RX_M0 / ***I2C2_SDA_M1（1.8V）** |
| 23 | CAN1_RX_M1 / PWM14_M1 / ***SPI3_CLK_M1** / I2S3_MCLK_M1 / GPIO4_C2 | 24 | GPIO4_B5 / CAN2_TX_M0 / ***I2C2_SCL_M1（1.8V）** |
| 25 | UART9_RX_M1 / SPI3_CS0_M1 / I2S3_SDI_M1 / *GPIO4_C6 | 26 | GPIO0_C0 / ***UART0_RX** / PWM1_M0 |
| 27 | I2S3_LRCK_M1 / *GPIO4_C4 | 28 | GPIO0_C1 / ***UART0_TX** / PWM2_M0 |
| 29 | *GPIO3_B5 | 30 | GND |
| 31 | PWM8_M0 / ***UART4_RX_M1** / GPIO3_B1 | 32 | *GPIO3_B6 / PWM11_IR_M0 |
| 33 | PWM9_M0 / ***UART4_TX_M1** / GPIO3_B2 | 34 | GND |
| 35 | ***DEBUG_UART2_RX**（调试口，3.3V） | 36 | *GPIO1_D0（1.8V） |
| 37 | ***DEBUG_UART2_TX**（调试口，3.3V） | 38 | *GPIO1_D4（1.8V） |
| 39 | GND | 40 | *SARADC_VIN3（1.8V） |

常用组合：
- **调试串口**：Pin 35 / 37 / 39（DEBUG UART，1500000 8N1）。
- **UART3**（接 STM32/RS485 模块）：Pin 8 TX、Pin 10 RX（3.3V）。
- **UART7**：Pin 16 TX、Pin 18 RX（3.3V）；**UART0**：Pin 26 RX、Pin 28 TX；**UART4**：Pin 31 RX、Pin 33 TX。
- **I2C3**（3.3V，可直接挂 AHT20/BMP280/BH1750 等 3.3V 模块）：Pin 3 SDA、Pin 5 SCL。
- **SPI3**：Pin 19 MOSI、21 MISO、23 CLK、25 CS0。
- **CAN1**：Pin 3/5（M0）或 19/23（M1），需外接 CAN 收发器（如 TJA1050/SN65HVD230）；**CAN2**：Pin 22/24（1.8V 域，注意电平）。
- **ADC**：Pin 40 `SARADC_VIN3`，1.8V 量程。

> 完整引脚图/电压图：`docs/wiki/Products/Peripherals-and-Interfaces/Pinout.md`；手册：`docs/wiki/Products/Beginner-Guide/KICKPI-K1MINI.md`。

---

## 2. 无屏开发准备清单

| 物品 | 规格 / 说明 | 是否必需 |
|---|---|---|
| DC 12V 电源 | 5.5×2.1mm 圆口，**≥2A** | 必需 |
| Type-C **数据线** | 电脑 ↔ 板子 Type-C OTG，纯充电线不识别 | 烧录必需 |
| USB-TTL 调试线 | 3.3V 电平（CH340/CP2102/FT232 均可），杜邦线 3 根 | **强烈建议**（无屏时的"救命口"） |
| 网线 | 接路由器，DHCP 自动分配 IP | 必需（SSH 主力通道） |
| TF 卡 + 读卡器 | ≥16GB（仅备用烧录方案时需要） | 可选 |
| 显示器/HDMI 线 | 后期接屏幕再用 | 可选 |
| 散热风扇 | 5V MX1.25 2Pin（高负载时建议） | 可选 |
| RTC 纽扣电池 | CR1220（需要断电保时间时） | 可选 |

---

## 3. 烧录系统

### 3.0 前置：出厂是 Android，必须先烧 Linux

K1 MINI **出厂预装 Android 13**（官方客服确认），无屏状态下无法像 Linux 那样 SSH 登录，所以第一步就是重刷 **Ubuntu 24.04 / Debian** 镜像。刷完后才有 SSH / 串口登录，进入正常开发流程。

烧录前需要准备好的三样东西（都要从网盘下，链接见 `docs/资料下载链接.md`）：

| 序号 | 下载内容 | 用途 | 大概大小 |
|---|---|---|---|
| 1 | **K1 MINI 镜像**（选 `ubuntu2404` 或 `debian`，文件名带日期最新 + `multi`） | 要刷进板子的系统 | 1~4 GB |
| 2 | **DriverAssitant** | 瑞芯微 USB 驱动，装完电脑才能认出板子 | 十几 MB |
| 3 | **RKDevTool** | 烧录工具（Windows 图形界面） | 几 MB |

> 本机环境已确认：Windows 11 家庭中文版（build 26300）、MobaXterm 在 `D:\File\Mobatem\MobaXterm\MobaXterm.exe`；目前**镜像和两个烧录工具都还没下载**。

### 3.1 获取镜像与工具（百度网盘，链接见 `docs/资料下载链接.md`）

- 镜像：K1MINI 镜像网盘 → `RK3568-K1 MINI/` 下有 `Android13.0`、`Debian11`、`Ubuntu2004` 等目录，**选日期最新的镜像**，并先读云盘里的 `使用说明（必读）.txt`。
- 命名规则：`update-rk3568-kickpi-k1mini-<系统>-<显示标识>-<日期>.img`，`multi` 表示自动识别官方 MIPI/LVDS 屏，不接屏默认 HDMI 输出。
- 工具：**DriverAssitant**（USB 驱动）+ **RKDevTool**（烧录工具，Windows）；备选 **SDDiskTool**（TF 卡制作）。

> 建议首刷 **Debian 11 或 Ubuntu 20.04**（桌面版镜像也能无屏跑，只是多占点资源）。

### 3.2 USB 烧录步骤（推荐）

0. **硬件准备**：12V ≥2A 电源、**Type-C 数据线**（能传数据的，纯充电线不行）、一根牙签/镊子（按 RECOVERY）。板子当前没接任何 USB 设备时，电脑设备管理器里不会出现 Rockchip 相关项，属正常。
1. 解压 DriverAssitant，运行 `DriverInstall.exe` → 点击"驱动安装" → 提示成功。
   - 若 Windows 提示驱动签名/兼容性错误：设置 → 恢复 → 高级启动 → 疑难解答 → 启动设置 → **禁用驱动程序强制签名** 后重试。
   - 若装过旧版驱动，先卸载再安装。
2. 解压 RKDevTool，运行 `RKDevTool.exe`，停在 **Upgrade Firmware** 标签页。
3. 板子先接好 12V 电源和 Type-C 数据线（接电脑）。
4. 让板子进入烧录模式（二选一）：
   - **LOADER 模式**（常规整包烧录）：断电 → 长按 **RECOVERY** 不放 → 接通电源/插 USB → RKDevTool 状态栏出现 `Found One LOADER Device` → 松开。
   - **MASKROM 模式**（系统损坏/变砖时用）：断电 → 长按 **MASKROM** 不放 → 接通电源/插 USB → 出现 `Found One MASKROM Device` → 松开。
   - 通电状态下也可以：插好 USB，长按 RECOVERY（或 MASKROM）不放，再短按一下 **RESET**，识别到设备后松开。
5. 点击 **Firmware** 选择 `.img` 镜像 → 点击 **Upgrade** → 等待进度条完成。
6. 烧录完成**不要立刻断电**，板子会自动重启进入系统：
   - 正常标志：**绿色 LED 常亮，蓝色 LED 持续闪烁**（无屏判断标准）。
   - 首次开机（尤其 Ubuntu）可能较慢，首次启动会自动安装差异包并重启一次，属正常现象。
7. 若失败：换 USB 口（台式机优先后置）、换数据线、以管理员身份运行 RKDevTool、确认进入的是 LOADER/MASKROM 模式、重新下载镜像；多次失败改用 **MASKROM 模式** 重刷。

### 3.3 TF 卡烧录（无 USB 数据线时的备选）

1. 解压 SDDiskTool，运行 `SD_Firmware_Tool.exe`；TF 卡 >16GB 时先改 `SDDiskTool_v1.78/config.ini` 中 `USER_DISK_FS=NTFS`。
2. 选择镜像 → 选择 TF 卡 → 制作 **SD 安装卡**（会提示格式化，若格式化成功但提示"烧录失败"，重新创建即可）。
3. 板子断电 → 插 TF 卡 → 上电，自动把镜像写入 eMMC。
4. 完成标志：接屏会显示 `Please remove SD CARD!!!,wait for reboot`；**无屏时看红/蓝（绿/蓝）LED 同时常亮** → 拔出 TF 卡 → 等待重启 → 蓝色 LED 开始闪烁即完成。

### 3.4 烧录常见问题

| 现象 | 处理 |
|---|---|
| 识别不到设备 | 换数据线/USB 口、管理员运行、重装驱动、确认按键与模式 |
| "设备类型不匹配" | 没进 LOADER/MASKROM 模式，重新按步骤进入 |
| "校验芯片失败" | 镜像与板型不匹配，重新下载 K1MINI 对应镜像 |
| 下载 Boot 失败/测试设备失败 | USB 通讯不稳，换线换口，改用 MASKROM |
| 烧完不开机/蓝灯不闪 | 核对镜像是否为 K1MINI；重新用 MASKROM 烧录；接 HDMI 看是否有输出 |

---

## 4. 无屏登录与调试

### 4.1 方式一：SSH（主力，走网线）

1. 网线接板子任一网口 → 路由器（DHCP 自动分配）。
2. 获取 IP：
   - 路由器管理界面看 DHCP 客户端列表（**无屏时最方便**）；
   - 或串口登录后执行 `ip addr show eth0` / `ifconfig eth0`。
3. 电脑执行：
   ```bash
   ssh kickpi@<板子IP>     # Ubuntu 20.04/24.04
   ssh linaro@<板子IP>     # Debian 11/12（部分镜像为 kickpi）
   # 密码与用户名相同；root/root 也可
   ```
4. 想固定 IP（可选）：
   - `nmcli`（NetworkManager）：
     ```bash
     nmcli con show
     sudo nmcli con mod "Wired connection 1" ipv4.method manual \
       ipv4.addresses 192.168.1.100/24 ipv4.gateway 192.168.1.1 ipv4.dns "114.114.114.114 8.8.8.8"
     sudo nmcli con down "Wired connection 1" && sudo nmcli con up "Wired connection 1"
     ```
   - 或 Netplan（Ubuntu 默认）：`/etc/netplan/01-static-ip.yaml` → `sudo netplan apply`。
   - 恢复 DHCP：`sudo nmcli con mod "Wired connection 1" ipv4.method auto && sudo nmcli con down ... && up`。

### 4.2 方式二：串口调试口（最可靠，网络挂了也能进）

- 接线（40Pin）：
  - 板子 **Pin 35（DEBUG_UART2_RX）** ← USB-TTL 的 **TXD**
  - 板子 **Pin 37（DEBUG_UART2_TX）** → USB-TTL 的 **RXD**
  - 板子 **Pin 39（GND）** ↔ USB-TTL 的 **GND**
  - 调试线的红色 VCC **不要接**
  - 若无输出/乱码，对调 35 与 37 两根线。
- 软件：MobaXterm → Session → **Serial** → 选 COM 口 → **Speed = 1500000** → OK。
- 上电即可看到启动日志；回车出现登录提示符，输入账号密码。

### 4.3 方式三：WiFi 联网（可选）

```bash
sudo nmcli radio wifi on
sudo nmcli device wifi list
sudo nmcli device wifi connect "你的SSID" password "你的密码"
```
连接成功后同样用 SSH 访问（WiFi 与有线可同时在线）。

### 4.4 方式四：ADB（仅 Android 系统）

Type-C 数据线连电脑 → 使用 ADB 工具：`adb shell`、`adb push/pull`。Linux 系统不用 ADB，用 SSH/SCP。

---

## 5. 开发方式与工具选型

### 5.1 三种开发模式对比

| 模式 | 怎么做 | 适合 | 结论 |
|---|---|---|---|
| **A. 板内原生开发** | SSH 登录后在板上 `apt install build-essential python3`，直接 `gcc`/`python3` 编译运行 | Python 应用、小型 C/C++ 工具、脚本、联调 | **首选**，零门槛，改完立刻跑 |
| **B. PC 编辑 + 板上运行** | PC 装 VS Code + **Remote-SSH** 插件，远程打开板上的目录，保存即生效 | 所有应用开发 | **最推荐**，体验和本地开发几乎一样 |
| **C. PC 交叉编译** | PC 用 `aarch64-linux-gnu-gcc` 编译成 ARM64 可执行文件，`scp` 到板子运行 | 大型 C/C++ 工程、依赖复杂、板子算力/空间紧张 | 需要时再用，不必一开始就上 |

> 说明：K1 MINI 是完整 Linux（Debian/Ubuntu，aarch64），不是单片机，**没有"烧录应用程序"的概念**——程序就是普通 Linux 进程/服务，用 systemd 管理即可。

### 5.2 推荐工具清单

| 用途 | 工具 | 说明 |
|---|---|---|
| 远程编辑/调试 | **VS Code + Remote-SSH** | 电脑上直接编辑板内文件、开终端、跑程序 |
| 串口 + SSH + 文件 | **MobaXterm** | 官方推荐；串口 1500000，SCP 拖文件 |
| 文件同步 | `scp` / `rsync` | 命令行传文件 |
| 烧录 | DriverAssitant + RKDevTool | Windows；Linux 可用 SDK 内 `Linux_Upgrade_Tool`/`rkdeveloptool` |
| TF 卡制作 | SDDiskTool | 可选 |
| 版本管理 | Git | 板上或 PC 建仓库 |
| 抓包/MQTT 调试 | mosquitto_pub/sub、MQTTX | 验证上行/下行 |
| Web 仪表盘 | Python FastAPI + uvicorn | 可直接复用 STM32 工程 `tools/web` |
| 串口/Modbus 调试 | minicom/picocom、pymodbus、mbpoll | 板上 apt 安装 |
| 抓系统状态 | `htop`、`dmesg`、`journalctl -u <服务>` | 无屏排障必备 |

### 5.3 第一次登录后建议做的 6 件事（无屏环境）

```bash
# 1) 更新软件源并装基础工具（中科大源加速，可选）
sudo sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g; s|archive.ubuntu.com|mirrors.ustc.edu.cn|g; s|security.ubuntu.com|mirrors.ustc.edu.cn|g' /etc/apt/sources.list 2>/dev/null
sudo apt update
sudo apt install -y build-essential git python3 python3-pip python3-venv vim htop

# 2) 串口权限（非 root 访问 /dev/ttyS*）
sudo usermod -aG dialout $USER    # 重新登录生效

# 3) 时区与时间
sudo timedatectl set-timezone Asia/Shanghai

# 4) 可选：桌面镜像切成纯命令行，省内存（之后接屏再切回 graphical.target）
sudo systemctl set-default multi-user.target

# 5) 确认 UART 设备节点（后面接 STM32 / RS485 用）
ls -l /dev/ttyS* /dev/ttyFIQ* 2>/dev/null
dmesg | grep -i tty

# 6) 确认网络
ip addr show eth0
ping -c 3 www.baidu.com
```

开机自启：推荐写 **systemd 服务**（`/etc/systemd/system/xxx.service` → `systemctl enable --now xxx`），比往 `/etc/init.d/kickpi.sh` 里塞命令更规范、可看日志（`journalctl -u xxx -f`）。

---

## 6. 要不要编译 SDK？

### 6.1 结论

- **做应用（网关程序、MQTT、Web、Modbus、Python/C/C++）→ 不需要 SDK。** 用官方预编译的 Debian/Ubuntu 镜像 + `apt`/`pip` + systemd 就够了。
- **需要 SDK 的场景**（任一）：
  1. 改内核配置/驱动（例如给 USB 转串口加 VID/PID、开 CAN/SPI 驱动、开 watchdog）；
  2. 改设备树 DTS（改引脚复用、换 UART/I2C 功能、配新屏幕）；
  3. 定制根文件系统、分区、开机 LOGO、预装软件，并生成自己的量产镜像；
  4. 自己构建带 A/B 分区的系统级 OTA 镜像；
  5. 需要用 SDK 里的交叉工具链（其实单独装 `gcc-aarch64-linux-gnu` 更轻）。

### 6.2 官方 SDK 编译条件（来自官方 Linux SDK 文档）

| 项目 | 要求 |
|---|---|
| 主机系统 | **Ubuntu 22.04**（虚拟机/实体机；不要用 root 登录编译；SDK 不能放在共享目录） |
| 硬件 | RAM ≥ 16GB，CPU ≥ 4 核，硬盘 ≥ 500GB（虚拟机磁盘 ≥ 200GB） |
| 依赖 | 一大串 apt 包（见 `docs/wiki/Products/SDK-Compilation/RK356x-RK3588/Linux_SDK.md`） |

### 6.3 官方 Linux SDK 编译流程（摘要）

```bash
# 1) 网盘下载：rk356x-linux-*.tar.gz、rk356x-linux-*.md5sum、release_sdk.sh 放同一级目录
chmod +x ./release_sdk.sh
./release_sdk.sh                      # 还原 SDK 源码

# 2) 准备 rootfs（三选一，放指定目录）
#    buildroot-dl-*.tar.gz -> 解压后 cp -rf dl rk356x-linux/buildroot/
#    linaro-rootfs-*.tar.gz -> 解压后 cp linaro-rootfs.img rk356x-linux/debian/
#    ubuntu-rootfs-*.tar.gz -> 解压后 cp ubuntu-rootfs.img rk356x-linux/ubuntu/

# 3) 配置编译目标
cd rk356x-linux
./build.sh lunch
#   Pick a chip -> 1 (rk3566_rk3568)
#   再选 K1MINI 对应 defconfig（列表以实际 SDK 为准）

# 4) 完整编译
./build.sh
# 产物在 rockdev/

# 单独编译
./build.sh uboot
./build.sh kernel
./build.sh kernel-config
./build.sh kernel_multi_dtb     # 多屏自动识别内核
./build.sh all_multi_dtb        # 多屏自动识别整包
```

### 6.4 K1 MINI 的 SDK 版本注意点

- 官方 SDK 版本表：
  | 版本 | 支持主板 | 是否维护 |
  |---|---|---|
  | Android 13 | RK356x-RK3588 全系列 | 否 |
  | Linux | RK356x-RK3588 全系列 | 否 |
  | Android 14 | 仅 K1 MINI、K11C、K8D、K8C | 是 |
  | **linux-kernel-6.1（rk-linux6.1）** | **仅 K1 MINI、K11C、K8C、K8D** | **是** |
- 官方 Linux_SDK 页面的 defconfig 表格只列了 K1/K1B/K3/K8，**没列 K1 MINI**；K1 MINI 属于 `rk-linux6.1` 维护分支，`./build.sh lunch` 里实际出现的 K1MINI 选项以 SDK 内 `device/rockchip/.chip/` 下的 defconfig 为准（命名风格如 `rockchip_rk3568_kickpi_k1mini_*_defconfig`）。
- K1 MINI 设备树路径：
  - rk356x-linux：`kernel/arch/arm64/boot/dts/rockchip/rk3568-kickpi-k1Mini-linux.dts`
  - rk-linux6.1：`kernel-6.1/arch/arm64/boot/dts/rockchip/rk3568-kickpi-k1Mini-linux.dts`
- 分区表：`device/rockchip/.chips/rk3566_rk3568/parameter-buildroot-fit.txt`。
- 网盘里 `RK356x-3588 SDK下载链接` 对应 `RK356x/RK3588` 的 SDK 包；如果同时有 `rk-linux6.1` 单独目录，优先用 6.1（维护中）。

### 6.5 不编译 SDK 的替代做法

| 需求 | 不编译 SDK 的做法 |
|---|---|
| 装软件/跑服务 | 板上 `apt` / `pip` / 直接拷贝二进制 |
| 开机自启 | systemd 服务 |
| 传文件/改配置 | VS Code Remote-SSH、scp、Samba/NFS |
| 备份/恢复系统 | 导出 rootfs / 备份脚本；官方文档有"系统备份与固件打包"（见 `docs/wiki` 中 Linux_Rootfs 等页） |
| 改引脚复用/驱动 | 这时才需要 SDK 重编内核/设备树，或临时用 `/sys/class/gpio`、`/sys/class/leds` 验证 |

---

## 7. 外设开发要点（结合工业网关）

### 7.1 串口 / RS485

- 普通 UART 设备节点一般是 `/dev/ttyS*`（Rockchip 8250 驱动），以 `ls /dev/ttyS*` 和 `dmesg | grep tty` 为准；调试口是 DEBUG_UART2（Pin 35/37），不要拿它当业务串口。
- 测试：
  ```bash
  sudo stty -F /dev/ttyS3 115200 cs8 -cstopb -parenb
  echo "hello" | sudo tee /dev/ttyS3
  sudo cat /dev/ttyS3
  ```
- **K1 MINI 没有板载 RS485**，两种接法：
  1. **UART + 3.3V TTL 转 RS485 模块**（推荐，稳定、可控）：模块 VCC 接 3V3，GND 共地，模块 TXD/RXD 与板 UART 交叉；A/B 接变送器。注意官方明确要求 **RS485 模块只能接在 3.3V 电平的 UART 口**（UART3/UART7/UART0/UART4 均为 3.3V）。
  2. **USB 转 RS485 转换器**：插 USB-A 口，出现 `/dev/ttyUSB*`；部分型号内核没带驱动，需按官方 UART 文档在 `drivers/usb/serial/option.c` 加 VID/PID 重编内核（这属于"需要 SDK"的场景），或换常见 CH340/CP2102/FT232 方案。
- Modbus RTU 主站：板上 `pip install pymodbus` 或 `apt install libmodbus-dev`，直接读写 `/dev/ttyS3`。KTH2-R 变送器参数沿用 STM32 工程：地址 1、9600 8N1、寄存器 0x0300 温度 / 0x0301 湿度。
- ⚠️ 同一条 RS485 总线上**只能有一个主站**：STM32 已经在轮询 KTH2-R 时，K1 MINI 不要再直接去读变送器，应通过 UART 问 STM32 要数据（见配套方案）。

### 7.2 I2C（3.3V 传感器）

- **I2C3**：Pin 3（SDA）/ Pin 5（SCL），3.3V 域，默认使能。可直接接 AHT20(0x38)、BMP280(0x76/0x77)、BH1750(0x23)。
- **I2C2**：Pin 22/24，**1.8V 域**，接 3.3V 模块会损坏/不通，必须电平转换。
- 板上工具：`i2cdetect -y <bus>`（`apt install i2c-tools`）；总线号以 `ls /dev/i2c-*` 和 `i2cdetect -l` 为准。

### 7.3 GPIO / PWM / ADC / SPI / CAN

- 引脚号计算：`GPIO号 = bank×32 + port×8 + index`（A=0,B=1,C=2,D=3），如 `GPIO1_C4 = 1×32+2×8+4 = 52`。
- 临时验证可用 `/sys/class/gpio/export`（先确认未被占用：`cat /sys/kernel/debug/pinctrl/pinctrl-rockchip-pinctrl/pinmux-pins`）或 `/sys/class/leds/*`。
- 正式使用建议改设备树（需要 SDK 编内核）。
- CAN1/CAN2 需要外接 CAN 收发器，K1 MINI 只引出控制器引脚；`ip link set can0 up type can bitrate 500000` 需内核 CAN 驱动与设备树使能。
- 详细命令见 `docs/wiki/Products/Peripherals-and-Interfaces/` 下 GPIO/UART/I2C/SPI/PWM/ADC/CAN/DTS 各页。

### 7.4 看门狗

```bash
ls -l /dev/watchdog*
cat /sys/class/watchdog/watchdog0/identity
cat /sys/class/watchdog/watchdog0/timeout
sudo sh -c 'echo A > /dev/watchdog'       # 启动/喂狗
sudo sh -c 'echo V > /dev/watchdog'       # 关闭（需支持 magic close）
```
服务程序里建议用 systemd `WatchdogSec=` 或自己开线程定时喂狗。

### 7.5 系统备份 / 远程访问 / 容器

- Samba / NFS / SSH / SCP：`docs/wiki/Products/Linux-Customization/Linux_Remote_Access.md`
- Docker：`docs/wiki/Products/Linux-Customization/Linux_Docker.md`
- 远程桌面（VNC）：`docs/wiki/Products/Linux-Customization/Linux_VNC.md`
- 4G 模块：`docs/wiki/Products/Linux-Customization/Linux_4G_5G.md`、`Networktest.md`

---

## 8. 无屏阶段：虚拟屏幕（把板子桌面投到电脑）

**可以，完全不用买屏**。官方 Debian/Ubuntu 镜像自带 Xfce 桌面（自动登录），不接显示器时桌面会话照样在跑，只要把它"投"到 Windows 上就行。四种方式按需选：

| 方式 | 效果 | 电脑端工具 | 适合 | 推荐度 |
|---|---|---|---|---|
| **x11vnc**（官方 Wiki 方案） | 镜像板子当前真实桌面 | MobaXterm → Session → VNC（或 TigerVNC/RealVNC Viewer） | 想看"板子屏幕"长什么样、验证 Qt/桌面程序 | ★★★ |
| **xrdp** | 远程桌面新建一个虚拟 X 会话 | Windows 自带"远程桌面连接"`mstsc` | 纯无屏、要稳定、要自定义分辨率 | ★★★ |
| **SSH X11 转发** | 只把单个 GUI 程序窗口投到电脑 | MobaXterm 自带 X Server | 调试单个 Qt/GTK 窗口 | ★ |
| **浏览器看 Web 仪表盘** | 不是镜像桌面，但界面就在电脑上 | 电脑浏览器 | 你的网关 UI 是 Web 时（最省事） | ★★★ |

### 8.1 方案 A：x11vnc（镜像真实桌面，官方文档做法）

板上执行：

```bash
sudo apt update
sudo apt install -y x11-utils x11vnc
x11vnc -storepasswd                 # 设置 VNC 密码，写入 ~/.vnc/passwd
export DISPLAY=:0
x11vnc -display :0 -auth /home/kickpi/.Xauthority \
  -rfbport 5900 -rfbauth /home/kickpi/.vnc/passwd -forever
# 注意：Debian 用户名是 linaro，把路径换成 /home/linaro/.Xauthority
```

电脑端：MobaXterm → Session → **VNC** → 填板子 IP、端口 `5900` → 输入刚才的密码，即可看到板子桌面。

> **本板已落地（2026-12-21）**：板上已装 `x11vnc`，密码文件 `/etc/x11vnc.pass`（VNC 密码 `kickpi`），并注册为 systemd 服务 `/etc/systemd/system/x11vnc.service`（`enabled`，开机随 graphical.target 自启，重启后不用再手工起）。当前虚拟桌面分辨率 1024×768（HDMI-1 未接屏）。管理：`systemctl status/restart x11vnc`，日志 `/var/log/x11vnc.log`。
> **卡顿调优**：`ExecStart` 已加 `-threads -wait 8 -defer 8`（降低轮询/延迟），并关闭了 Xfce 窗口合成（`xfconf-query -c xfwm4 -p /general/use_compositing -s false`）。若仍卡，改用 xrdp/RDP 或 TigerVNC 客户端。
- 想让它在后台常驻：把上面命令写成 systemd 服务（`After=graphical.target`），或追加到 `/etc/init.d/kickpi.sh`；必须加 `-forever`，否则客户端断开服务就退出。
- 前提：当前是 **X11 会话**（`echo $XDG_SESSION_TYPE` 应输出 `x11`；官方 Xfce 镜像是 X11，Wayland 不支持 x11vnc）。
- 若没接显示器导致 X 起不来（极少见）：装 `xserver-xorg-video-dummy` 配一个虚拟输出，或直接用方案 B 的 xrdp（它自带虚拟显示，不依赖物理输出）。
- 画面太大/太小：x11vnc 加 `-scale 1280x800`，或客户端里缩放。

### 8.2 方案 B：xrdp + Windows 远程桌面（纯无屏最稳）

板上执行：

```bash
sudo apt update
sudo apt install -y xrdp
sudo systemctl enable --now xrdp
sudo systemctl status xrdp        # 确认 3389 在监听
# 如遇黑屏/闪退，把会话指向 xfce：
echo "xfce4-session" > ~/.xsession
```

电脑端：`Win + R` → `mstsc` → 输入板子 IP → 用户名/密码（kickpi 或 linaro）→ 连接。在远程桌面客户端里可以把分辨率设成 `1280×800` 之类，提前模拟 7/10 寸屏的显示效果。

### 8.3 方案 C：SSH X11 转发（单窗口）

MobaXterm 新建 SSH 会话时勾选 X11-Forwarding（默认开启），登录后执行：

```bash
export DISPLAY=:0   # 不需要，ssh -X 会自动设置；仅当手工用 ssh 时：ssh -X kickpi@IP
xclock              # 或你的 Qt 程序
```

程序窗口会直接弹在 Windows 桌面上，但不会出现整个 Xfce 桌面。

### 8.4 方案 D：Web 界面直接看（你的网关项目首选）

你的网关 UI 如果就是 `tools/web` 那套 FastAPI + WebSocket 页面，那么**根本不需要 VNC**：在板子上跑起服务后，电脑浏览器打开 `http://<板子IP>:8000` 就是"屏幕"。等以后买了真屏，再用 Chromium kiosk 全屏打开同一个地址即可无缝切换。

> 注意：VNC/RDP 默认不加密，只在可信局域网用；xrdp 建议改默认密码或限制来源。无屏开发阶段把 `systemctl set-default multi-user.target` 关了桌面的，需要先 `sudo systemctl set-default graphical.target && sudo reboot` 才能用 VNC/RDP。

---

## 9. 以后接屏幕（跑通后再做）

1. **最简单：HDMI 显示器**——直接插，`multi` 镜像默认 HDMI 输出，无需改任何东西；GUI 桌面登录后即可看到。
2. **官方 MIPI/LVDS 屏**：断电状态下接 FPC/排线（注意金手指方向与翻盖），确认屏供电电压跳线（LVDS 有 12V/5V/3.3V 选择），烧录或使用 `multi` 镜像自动识别。官方支持型号：MIPI 5 寸 720×1280、8 寸 800×1280、10 寸 800×1280；LVDS 7 寸 1024×600、32 寸 1920×1080 等。
3. **界面方案**：
   - 先复用现有 **Web 仪表盘**，用 Chromium kiosk 全屏打开 `http://127.0.0.1:8000`（改动最小，和 STM32 工程 `tools/web` 一致）；
   - 或用 Qt（官方文档 `Linux_QT`：板上装 Qt/交叉编译 Qt，EGLFS/Wayland 全屏）；
   - 需要双屏异显时用 `all_multi_dtb` 镜像。
4. 详细接线与屏参：`docs/wiki/Products/Peripherals-and-Interfaces/LCD.md`、`docs/wiki/Products/Linux-Customization/Linux_QT.md`。

---

## 10. 资料索引

### 10.1 本地离线资料（都在 `d:\RK3568`）

| 路径 | 内容 |
|---|---|
| `docs/wiki/` | **50 篇官方 Wiki 离线副本**（Markdown + 77MB 图片），覆盖 K1 MINI 手册、烧录、SDK、串口/SSH、40Pin、GPIO/UART/I2C/SPI/CAN/PWM/ADC/RTC/DTS/LCD、Linux 定制、网络、VNC、Docker、Qt、看门狗、NPU、常见问题等 |
| `docs/wiki/Products/Beginner-Guide/KICKPI-K1MINI.md` | **K1 MINI 使用手册**（最核心，含全部接口定义、按键、LED、系统使用） |
| `docs/wiki/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation.md` | 烧录全流程（USB / TF / 工厂） |
| `docs/wiki/Products/SDK-Compilation/RK356x-RK3588/Linux_SDK.md` | Linux SDK 编译 |
| `docs/wiki/Products/System-Login/` | 串口调试 / SSH / ADB |
| `docs/wiki/Products/Peripherals-and-Interfaces/` | 外设与引脚 |
| `docs/wiki/Products/Linux-Customization/` | Linux 系统定制 |
| `docs/wiki/Products/Question/` | 常见问题（安装/外设/系统） |
| `docs/资料下载链接.md` | 百度网盘链接汇总（镜像、SDK、原理图、数据手册、工具） |
| `docs/物联网终端-移植方案.md` | 与 STM32 `IoTEdgeGateway` 结合的实施方案 |
| `tools/fetch_wiki.py` | 重新抓取/更新离线 Wiki 的脚本（`python tools/fetch_wiki.py --force`） |

### 10.2 在线入口

- K1 MINI 手册：<https://doc.kickpi.cn/Products/Beginner-Guide/KICKPI-K1MINI/>
- 镜像安装：<https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/>
- Linux SDK：<https://doc.kickpi.cn/Products/SDK-Compilation/RK356x-RK3588/Linux_SDK/>
- 资料下载：<https://doc.kickpi.cn/Products/Download/Download/>
- 产品页：<https://kickpi.cn/product/k1mini/>

---

## 11. 常见坑清单

1. **供电不足**：用 5V/手机充电头 + 转接或 12V 1A 电源容易掉电重启，务必 12V ≥2A。
2. **Type-C 线是充电线**：烧录识别不到设备，先换数据线。
3. **调试串口波特率不是 115200**：RK3568 是 **1500000 8N1**；TX/RX 要交叉；红色 VCC 不接。
4. **蓝灯不闪 = 内核没起来**：不要以为"通电就行"，绿常亮 + 蓝闪烁才是正常。
5. **40Pin 电平**：Pin 22/24/36/38/40 是 **1.8V**，其余信号 3.3V；严禁 5V 直接灌 IO；RS485 模块只能接 3.3V UART 口。
6. **K1 MINI 没有板载 RS485**：要么 UART+TTL-RS485 模块，要么 USB-RS485；同一条 485 总线不要挂两个主站。
7. **UART 节点号别猜**：用 `ls /dev/ttyS*`、`dmesg | grep tty` 确认；非 root 要加 `dialout` 组。
8. **不要用 root 登录编译 SDK**，SDK 不要放共享目录（VMware 共享文件夹/网络盘），磁盘预留 ≥200GB。
9. **首次开机自动重启一次**是正常现象（安装差异包），别断电。
10. **不要带电插拔 MIPI/LVDS 屏和 FPC 排线**，会烧屏/短路。
11. **Android 不支持 TF 卡启动**；Linux 从 TF 启动优先于 eMMC，维护完记得拔卡。
12. **root SSH 登录**：默认可能禁止，按官方文档在 `/etc/ssh/sshd_config` 或 `sshd_config.d/root.conf` 加 `PermitRootLogin yes` 后重启 ssh。
13. **网口不叫 eth0**：Ubuntu 24.04（内核 6.1）镜像里两个网口是 **`end0` / `end1`**（旧命名才是 eth0/enx*），查 IP 要用 `ip -4 addr show end0`。
14. **SSH 默认没开**：官方 Ubuntu 24.04 镜像 `ssh.service` 是 `disabled`，首次必须
    ```bash
    sudo systemctl enable --now ssh
    ```
    否则 `ssh kickpi@IP` 连不上（22 端口不监听）。USB 直连时也可用 `adb shell`（此时默认是 root，无需密码）先进去开 SSH。
15. **带电挪板/在板面上放元器件 = 高危短路**：2026-12-21 实测事故——取 STM32 时元器件搭到 K1 MINI 板面，短接电源导致**瞬间掉电重启**（VNC 报 `10054`，日志戛然而止、无关机记录、`last` 标记 crash）。板子背面焊点多，务必：
    - 接线、挪动板子前**先拔 12V**；
    - 装**铜柱 + 亚麻/亚克力绝缘底板**，不要直接放桌面或元器件堆上；
    - 不要把螺丝、杜邦线、元器件随手放在板面上。
    判断是否"被短接掉电"：`uptime` 很短 + `last -x | head` 出现 `crash` + `journalctl -b -1` 末尾没有 `Shutting down`。数据安全靠 SQLite WAL，实测掉电后 `PRAGMA integrity_check` 仍为 ok。
16. **热插拔 40Pin 也别带电**：3.3V/5V 一旦错接到 GND 或 IO，轻则重启，重则击穿引脚与稳压器。
