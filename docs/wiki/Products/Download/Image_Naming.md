> 来源: https://doc.kickpi.cn/Products/Download/Image_Naming/

# 镜像文件说明

# 镜像文件说明

本文档介绍 KICKPI 开发板镜像文件的获取方式、目录结构、命名规则及各系统类型的说明。

## 获取镜像

镜像文件可通过以下两种方式获取：

- 网盘下载（推荐）：下载日期较新的[镜像文件](https://pan.baidu.com/s/1u_SEK24sG2x8W1kwQeoW_Q?pwd=krj6)进行烧录。

- SDK 编译：自行编译生成镜像，详细步骤请参考文档：[SDK编译](https://doc.kickpi.cn/overview/sdk/)

## 系统类型说明

| 系统类型 | 说明 |
|---|---|
| Android | 基于 Rockchip / 全志官方代码定制，提供 Android 系统镜像。 |
| Debian | 基于 Rockchip 官方代码定制，提供 Debian Xfce 桌面版镜像。 |
| Ubuntu | 基于 Rockchip 官方代码定制，提供 Ubuntu Xfce / GNOME 桌面版镜像。 |
| Armbian | 基于 Armbian 官方代码定制，提供 Ubuntu 24.04 GNOME / Xfce 桌面版和服务器版镜像。 |
| Buildroot | 基于全志官方代码定制的最小系统镜像（T113）。 |
| OpenHarmony | 基于 OpenHarmony 定制的镜像（仅部分板型，如 K1Mini）。 |

## 镜像命名规则

### 通用镜像名称解析（适用于 Android / Ubuntu / Debian / Buildroot）

格式：

```
update-{SoC型号}-kickpi-{板型}[{-硬件版本}]-{系统类型}-{显示/接口标识}-{日期时间}.img

```

示例：`update-rk3576-kickpi-k7-android-multi-202504171451.img`

各部分含义：

| 部分 | 示例值 | 说明 |
|---|---|---|
| A | update | 表示完整镜像包。 |
| B | rk3576-kickpi-k7 | SoC 型号（rk3576）与板型（k7）。 |
| C | android / debian12 / ubuntu2404 等 | 系统类型（见下表）。 |
| D | multi / hdmi / edp / dual-lvds 等 | 显示接口 / 屏幕型号标识（见下表）。 |
| E | 202504171451 | 镜像构建日期时间。 |

注意：部分板型在 B 与 C 之间会带有硬件版本（如 `v10`、`v11`、`v1.1`、`v1.2`），用于区分同一板型的不同硬件版本，详见下文。

### 板型与 SoC 对照

| SoC 型号 | 板型 |
|---|---|
| a133 | K5、K5C |
| a733 | K10B |
| h618 | K2B、K2C |
| rk3562 | K3、K3B |
| rk3566 | K11C、KA_3566A、TX66、QHZIW（TX6S） |
| rk3568 | K1、K1B、K1Mini、YS-962 |
| rk3576 | K7、K7C、K7S |
| rk3588 | K8、K8C |
| rk3588s | K8D |
| rv1126b | K12C |
| t113 | K4B |
| t527 | K9 |

### C 部分（系统类型）取值对照

| 值 | 系统类型 |
|---|---|
| android / android10 / android11 / android12 / android13 / android14 | Android 系统镜像 |
| android12-tablet / android12-tv | Android 平板版 / TV 版 |
| debian / debian11 / debian12 | Debian 系统镜像 |
| linux-debian / linux-debian12 | Debian 系统镜像（带 linux- 前缀，部分板型） |
| ubuntu / ubuntu16.04 / ubuntu2004 / ubuntu2204 / ubuntu2404 | Ubuntu 系统镜像 |
| linux-ubuntu / linux-ubuntu2404 | Ubuntu 系统镜像（带 linux- 前缀，部分板型） |
| buildroot | Buildroot 最小系统（T113） |

说明：`ubuntu2004` = Ubuntu 20.04，`ubuntu2204` = Ubuntu 22.04，`ubuntu2404` = Ubuntu 24.04；`linux-debian` / `linux-ubuntu` 与不带 `linux-` 前缀的表示同一系统，只是不同板型的命名习惯不同。

### D 部分（显示/接口标识）取值对照

| 值 | 接口类型 | 说明 |
|---|---|---|
| hdmi | HDMI | 标准 HDMI 输出。 |
| multi / multi-lcd / multi-mipi-lcd / mipi0-multi-detect | 多屏自动识别 | 自动识别 MIPI 屏；不接 MIPI 屏时默认输出 HDMI。 |
| lvds / lvds-lcd / lvds0 | LVDS（单通道） | LVDS 屏输出。 |
| dual-lvds | LVDS（双通道） | 双通道 LVDS，用于高分辨率屏。 |
| edp | eDP | eDP 屏输出。 |
| mipi / mipi-lcd / mipi0 / mipi1 | MIPI DSI | MIPI 屏输出，mipi0 / mipi1 表示第 1 / 2 路。 |
| 10-800-1280 / 8-800-1280 / 5-720-1280 | 尺寸-分辨率 | 指定屏尺寸与分辨率（如 10 寸 800×1280）。 |
| 21-1920-1080 / 7-1024-600 | 尺寸-分辨率 | 指定 LVDS 屏尺寸与分辨率。 |
| 1920-1080 / 1366-768 / 1024x600 / 1920x1080 | 分辨率 | 指定分辨率。 |
| 1366-768-1lane | eDP 单通道 | eDP 单通道 1366×768。 |
| 256MB / 512MB | 内存版本 | T113 专用，区分 DDR 容量。 |
| sdboot | SD 卡启动 | T113 专用，SD 卡启动版本。 |
| tablet / tv | Android 变体 | H618 专用，平板版 / TV 版。 |

### 屏幕型号标识

| D 部分 | 接口类型 | 适用屏幕型号（尺寸/分辨率） | 触摸支持 |
|---|---|---|---|
| 10.1-AT101DS40I | MIPI DSI | AT101DS40I（10.1", 800×1280） | 支持 |
| 10.1-MX101BA1340 | MIPI DSI | MX101BA1340（10.1", 800×1280） | 支持 |
| 8-MX080B2140 | MIPI DSI | MX080B2140（8.0", 800×1280） | 支持 |
| 5-F050008M01 | MIPI DSI | F050008M01（5.0", 720×1280） | 支持 |

### 硬件版本标识

当同一板型存在多个硬件版本时，镜像名中会加入版本号，需按主板上印刷的硬件版本选择对应镜像：

| 标识示例 | 含义 |
|---|---|
| v10 / v11 / v12 | 硬件版本 1.0 / 1.1 / 1.2（如 K11C、KA_3566A） |
| v1.1 / v1.2 | 硬件版本 1.1 / 1.2（如 K11C） |
| v1 / v2 | 硬件版本 V1.x / V2.x（如 H618 K2B / K2C） |

### 日期时间格式

镜像名的末尾为构建日期时间，常见格式如下：

| 格式 | 示例 | 说明 |
|---|---|---|
| YYYYMMDDHHMM | 202504171451 | 最常见的格式。 |
| YYYYMMDD-HHMMSS | 20251209-154728 | 部分板型使用。 |
| YYMMDD | 261029 | RV1126B 使用。 |

注意：下载时选择日期最新、且与硬件版本匹配的镜像即可。

### 其他特殊标识

- `lpddr5-1968`：RK3576 专用，表示 LPDDR5 内存版本（如 `update-rk3576-kickpi-k7-android-multi-202609090934-lpddr5-1968.img`）。

- `sdboot`：T113 专用，表示从 SD 卡启动的镜像。

- `256MB` / `512MB`：T113 专用，表示 DDR 内存容量版本。

## Armbian 镜像名称解析

Armbian 镜像文件通常包含多个组成部分，以下为典型示例及说明。

### 相关文件

- `armbian.cfg`：Rockchip 烧录工具使用的 Armbian 分区配置文件。

- `MiniLoaderAll_rkXXXX.bin`：对应 SoC 的 Loader 分区配置文件（如 `MiniLoaderAll_rk3576.bin`、`MiniLoaderAll_rk3566.bin`）。

- `Armbian-*.img`：系统镜像主文件。

### 镜像文件名解析

格式：

```
Armbian-unofficial_{版本号}-trunk_Kickpi-{板型}{-硬件版本}_{发行版代号}_{内核分支}_{内核版本}{_桌面环境}{_日期}.img

```

示例：
`Armbian-unofficial_25.11.0-trunk_Kickpi-k2b-v2_noble_current_6.12.47_xfce_desktop_2026110907.img`

各部分含义：

| 字段 | 示例值 | 说明 |
|---|---|---|
| Armbian-unofficial | 固定前缀 | 基于 Armbian 的非官方版本镜像。 |
| 25.11.0-trunk | 版本号 | 镜像版本标识。 |
| Kickpi-k2b-v2 | 开发板型号 | 板型，-v2 为硬件版本。 |
| noble | Ubuntu 24.04 LTS 代号 | 对应 Ubuntu 24.04 LTS。 |
| current / vendor | 内核分支 | current = 主线内核；vendor = 厂商内核。 |
| 6.12.47 | 内核版本 | Linux 内核版本号。 |
| xfce_desktop / gnome_desktop / minimal | 桌面环境 | 桌面版（Xfce / GNOME）或最小服务器版。 |
| 2026110907 | 构建日期时间（可选） | 部分镜像带日期后缀。 |

说明：若文件名中省略桌面环境字段，则为标准服务器版；`minimal` 为最小服务器版（无额外桌面组件）。

### 常见 Armbian 镜像类型对照

| 镜像描述 | 对应文件名示例 |
|---|---|
| K7 Ubuntu 24.04 GNOME 桌面版 | Armbian-unofficial_25.08.0-trunk_Kickpi-k7_noble_vendor_6.1.115_gnome_desktop.img |
| K7 Ubuntu 24.04 标准服务器版 | Armbian-unofficial_25.08.0-trunk_Kickpi-k7_noble_vendor_6.1.115.img |
| K7 Ubuntu 24.04 最小服务器版 | Armbian-unofficial_25.08.0-trunk_Kickpi-k7_noble_vendor_6.1.115_minimal.img |
| K2B（V2.x）Xfce 桌面版 | Armbian-unofficial_25.11.0-trunk_Kickpi-k2b-v2_noble_current_6.12.47_xfce_desktop_2026110907.img |
| K2B（V2.x）最小服务器版 | Armbian-unofficial_25.11.0-trunk_Kickpi-k2b-v2_noble_current_6.12.47_minimal_2026110907.img |

## 其他命名格式

### H618 Ubuntu 镜像（无 `update-` 前缀）

H618 系列（K2B / K2C）的 Ubuntu 22.04 镜像使用独立命名：

```
kickpi-{板型}-ubuntu-jammy-{desktop|server}-xfce-linux-{内核版本}-{日期}.img

```

示例：
- `kickpi-k2b-ubuntu-jammy-desktop-xfce-linux-5.4.125-20261109.img`
- `kickpi-k2b-ubuntu-jammy-server-linux-5.4.125-20261109.img`

### OpenHarmony 镜像

OpenHarmony 镜像使用 `.zip` 格式，命名格式：

```
K1MINI_OHOS{版本}_{显示接口}.zip

```

示例：`K1MINI_OHOS6.1_HDMI.zip`、`K1MINI_OHOS6.1_LVDS0-7.zip`、`K1MINI_OHOS6.1_MIPI1-5.zip`
