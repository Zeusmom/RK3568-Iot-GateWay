> 来源: https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/

# 安装操作系统

# 安装操作系统

烧录供电说明

由于绝大多数开发板的 OTG 烧录口与供电口（通常为 DC 12V）相互独立，烧录前请对照使用手册找到电源接口与 OTG 接口，烧录镜像时需为开发板接入电源（OTG 烧录口与供电口共用同一接口时，无需额外接入电源）。

注意事项

Android 系统目前不支持从 TF 卡中启动。
rk356x-rk3588 系列主板中，目前仅搭载 rk3566 平台的 K11C 主板支持 Armbian 镜像安装，[安装 Armbian 镜像](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#Armbian)请阅读下文。

## OTG 接口/按键

RK356x-RK3588 系列包含的板型较多，且各板卡 OTG 接口进入安装模式时需配合实体按键操作，本章无法逐一用示意图标明位置。阅读本章时，请参考对应开发板使用手册中的 USB 接口章节和实体按键章节。此外，各板卡的 OTG 接口类型并不统一（通常分为 Type-A 与 Type-C），请根据实际板卡准备对应线缆。

- 烧录按键

| 按键名称 | 使用方法 |
|---|---|
| RECOVERY（又称Loader） | 断电状态：长按 RECOVERY 按键不放，接通电源并连接 USB 烧录线，RKDevTool 识别到 LOADER 设备后松开按键。通电状态：插入 USB 烧录线，长按 RECOVERY 按键不放，再短按一下 RESET 按键，RKDevTool 识别到 LOADER 设备后松开按键。 |
| MASKROM | 断电状态：长按 MASKROM 按键不放，接通电源并连接 USB 烧录线，RKDevTool 识别到 MASKROM 设备后松开按键。通电状态：插入 USB 烧录线，长按 MASKROM 按键不放，再短按一下 RESET 按键，RKDevTool 识别到 MASKROM 设备后松开按键。 |

- USB烧录线

Type A to CType-A to A

![image-20261127100754238](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20261127100754238.png)

使用提示

当开发板仅提供 Type-A OTG 烧录口时，可使用 Type-A to C 烧录线烧录系统：Type-A 端连接开发板，Type-C 端连接电脑，并确保 Windows 主机带有 Type-C 接口。该方式可能出现烧录失败；若多次尝试仍无法成功，建议改用 Type-A to A 烧录线。

![image-20261127101507293](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20261127101507293.png)

## 安装方式

本章提供以下几种镜像安装方式，请根据需求选择：

| 安装方式 | 说明 | 适用场景 |
|---|---|---|
| [USB 安装](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#usb) | 通过 USB 线将镜像烧录至主板 eMMC | 最常用的安装方式 |
| [SD 启动卡](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#sdbootcard) | 制作可启动 SD 卡，从 SD 卡启动系统 | 设备维护、故障修复、验证自定义系统 |
| [SD 安装卡](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#sdinstallcard) | 通过 SD 卡向板载 eMMC 烧录镜像 | 无 USB 数据线时 |
| [Armbian 镜像安装](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#Armbian) | 仅 K11C 主板支持 | Armbian 系统 |
| [HarmonyOS 镜像安装](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#harmonyos) | 仅 K1MINI 主板支持 | HarmonyOS 系统 |
| [工厂烧录](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#factory) | 批量烧录 | 生产场景 |

## USB 安装

通过 USB 烧录线将镜像安装至主板 eMMC 中（使用 TF 卡安装或从 TF 卡中启动系统，请阅读下文 [TF 卡安装与启动](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#sd-card)）。

### 工具准备

- 硬件：Windows 电脑 / 笔记本，HDMI 显示器（可选），电源适配器，USB 烧录线。

- 软件：USB 驱动 [DriverAssitant（点击下载）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，烧录工具 [RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，[镜像（点击下载）](https://pan.baidu.com/s/1935lSYb1ZhoF82FfOrByhg?pwd=7tsc)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

### 安装步骤

1. 进入 [DriverAssitant（点击下载）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp) 解压目录，运行 DriverInstall.exe，点击驱动安装，提示安装成功。

Tip

若已安装旧版本驱动，可先卸载驱动再重新安装，保持驱动版本为最新。

![image-20251117112611028](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112611028.png)

2. 进入 [RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5) 解压目录，运行 RKDevTool.exe。

![image-20251117113022284](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117113022284.png)

（可选）修改烧录工具语言：默认界面为中文，可按下图所示切换为英文。

![image-20251117112938390](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112938390.png)

3. 运行 RKDevTool并进入 Upgrade Firmware 标签页。

![image-20260202165541333](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202165541333.png)

4. 使用USB烧录线连接主板和电脑，并使主板进入安装模式，RKDevTool 识别到设备。

安装模式

MASKROM 模式：常用于系统损坏后，强制烧录镜像。

LOADER 模式：常用于完整镜像烧录、分区烧录。

断电状态：长按 MASKROM / RECOVERY 按键不放，接通电源并连接 USB 烧录线，RKDevTool 识别到 MASKROM / LOADER 设备后松开按键。

通电状态：插入 USB 烧录线，长按 MASKROM / RECOVERY 按键不放，再短按一下 RESET 按键，RKDevTool 识别到 MASKROM / LOADER 设备后松开按键。

![image-20260202165942465](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202165942465.png)

5. 点击 Upgrade Firmware 进入升级固件界面，点击 Firmware，选择要烧录的[镜像（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)。

![image-20260202170127078](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202170127078.png)

7. 点击 Upgrade，等待烧录完成。

Success

连接显示屏时：安装完成后请勿立即断电，系统会自动开机，等待系统进入桌面。

未连接显示屏时：安装完成后请勿立即断电，系统会自动开机，LED 状态发生变化（绿色 LED 常亮、蓝色 LED 持续闪烁）。

![image-20260202170400543](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202170400543.png)

## TF 卡安装与启动

rk356x-rk3588 系列主板配备 1 个 TF 卡槽（兼容微型 SD 卡，又称 TransFlash 或 TF 卡），该卡槽亦可作为可引导启动设备。启动顺序中 TF 卡拥有更高优先级，设备会优先尝试从 STF 卡启动；未检测到可挂载的 TF 卡时，再从板载 eMMC 启动。本文档均采用 TF 卡表述，TF 卡与 SD 卡含义一致。

Warning

Android 系统目前不支持从 TF 卡中启动。

通过芯片原厂工具可制作两种类型的启动卡：

- TF 启动卡：类似便携版操作系统（如 Windows PE），主要用于设备维护、故障修复，也可用于验证自定义系统配置。

- TF 安装卡：内置专用脚本，可完成 eMMC 的分区创建、文件系统格式化及镜像拷贝，用于通过 TF卡向板载 eMMC 烧录新系统。

请务必确认自身需求，制作对应的 TF 卡。

### TF 启动卡

#### 工具准备

- 硬件：Windows 电脑 / 笔记本，HDMI 显示器（可选），电源适配器，TF 卡，TF 卡读卡器。

- 软件：[SDDiskTool（点击下载）](https://pan.baidu.com/s/1OIWkXmTyYBvCxAAhodCCxg?pwd=r7xq)，[镜像（点击下载）](https://pan.baidu.com/s/1935lSYb1ZhoF82FfOrByhg?pwd=7tsc)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

#### 安装步骤

1. 进入 SDDiskTool_v1.78.zip 解压目录，运行 SD_Firmware_Tool.exe。

![image-20251117114614916](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117114614916.png)

（可选）SDDiskTool 默认中文，可通过 SDDiskTool_v1.78 目录下的 config.ini 修改默认语言。

Note

Selected=1（中文）；Selected=2（英文）

```
[Language]
Kinds=2
Selected=1
LangPath=Language\

```

2. 创建 SD 启动卡，按图示步骤操作。

Note

创建过程中 SDDiskTool 会询问是否格式化 SD 卡；格式化成功后若提示「烧录失败」，重新创建即可。

若 SDDiskTool 出现格式化失败，请阅读下文[常见问题](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#SDDiskTool)。

![image-20260202142755354](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202142755354.png)

3. 如图所示，TF 启动卡创建成功。主板断电，将 TF 启动卡插入主板，重新上电，观察是否正常进入桌面。

Note

Ubuntu 从 TF 启动卡首次启动时，受 TF 卡传输速率影响，可能长时间停留在命令行界面（约 5 分钟），请耐心等待。

首次关闭 SD 启动卡中的 Ubuntu 系统时，请勿直接断电或按 RESET 复位，应通过图形界面的关机功能关机，否则可能导致再次启动时长时间停留在命令行界面。

![image-20260202141727769](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202141727769.png)

### TF 安装卡

#### 工具准备

- 硬件：Windows主机，TF卡，TF 卡读卡器。

- 软件：[SDDiskTool（点击下载）](https://pan.baidu.com/s/1OIWkXmTyYBvCxAAhodCCxg?pwd=r7xq)，[镜像（点击下载）](https://pan.baidu.com/s/1935lSYb1ZhoF82FfOrByhg?pwd=7tsc)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

#### 安装步骤

1. 进入[SDDiskTool（点击下载）](https://pan.baidu.com/s/1OIWkXmTyYBvCxAAhodCCxg?pwd=r7xq)解压目录，若 TF 卡大于 16GB，可能出现安装失败，请修改 `SDDiskTool_v1.78/config.ini`，指定格式化格式为 NTFS，保存后重新启动 SDDiskTool。

```
USER_DISK_FS=NTFS

```

![image-20260114150058808](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114150058808.png)

2. 进入 SDDiskTool.zip 解压目录，运行 SD_Firmware_Tool.exe。

![image-20251117114614916](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117114614916.png)

（可选）SDDiskTool 默认中文，可通过 config.ini 修改默认语言。

Note

Selected=1（中文）；Selected=2（英文）

```
[Language]
Kinds=2
Selected=1
LangPath=Language\

```

3. 创建 SD 安装卡，按图示步骤操作。

Note

创建过程中 SDDiskTool 会询问是否格式化 SD 卡；格式化成功后若提示「烧录失败」，重新创建即可。

若 SDDiskTool 出现格式化失败，请阅读下文[常见问题](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#SDDiskTool)。

![image-20260202161359065](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202161359065.png)

4. SD 安装卡创建完成，将主板断电，连接显示屏并插入 SD 安装卡，重新上电，显示器将显示安装进度条和 "check userdata/oem partition success" 等字样。

Success

安装完成时，显示器显示 "Please remove SD CARD!!!,wait for reboot"，此时拔出 SD 卡等待系统重启（首次开机请勿立即断电）。

未连接显示器时，在蓝色 LED 和绿色 LED 同时常亮状态下拔出 SD 卡，等待系统重启，蓝色 LED 持续闪烁。

![image-20260202161111540](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260202161111540.png)

## Armbian 镜像安装

rk356x-rk3588 系列主板中，目前仅搭载 rk3566 平台的 K11C 主板支持 Armbian 镜像安装。

Note

与 Android 及其他 Linux 发行版不同，Armbian 无法以完整镜像的形式直接安装，详情请参阅下文。

### USB 安装

通过 USB Type-C 将镜像安装至主板 eMMC 中（从 TF 卡启动 Armbian 系统请阅读 [TF 启动卡](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/#SDArmbian)）。

#### 工具准备

- 硬件：Windows 电脑 / 笔记本，HDMI 显示器（可选），电源适配器，TF 卡，TF 卡读卡器。

- 软件：[DriverAssitant（驱动）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，[RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，[镜像（点击下载）](https://pan.baidu.com/s/1CaWt4IreQ6LZpnf2VvZCAg?pwd=aekb)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

#### 安装步骤

1. 下载 USB 驱动 [DriverAssitant](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，打开解压文件夹中的 DriverInstall.exe，安装驱动。

![image-20251117112611028](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112611028.png)

2. 下载 [RKDevTool](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，打开解压文件夹中的 RKDevTool.exe。

![6f52ad7c-b238-450a-8412-7c3dc8bc244b](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/6f52ad7c-b238-450a-8412-7c3dc8bc244b.png)

3. 下载`armbian.cfg`和`MiniLoaderAll_rk3566.bin`配置文件（和镜像文件处于同一云盘内）和[镜像（点击下载）](https://pan.baidu.com/s/1P3MIm_TO-GjKFGHjjjDKtw?pwd=j2w1)，用 USB 烧录线连接主板和电脑，使主板进入安装模式，RKDevTool 识别到设备。

Note

MASKROM 模式：常用于系统损坏后，强制烧录镜像。

LOADER 模式：常用于完整镜像烧录、分区烧录。

断电状态：长按 MASKROM / RECOVERY 按键不放，接通电源并连接 USB 烧录线，RKDevTool 识别到设备后松开按键。

通电状态：插入 USB 烧录线，长按 MASKROM / RECOVERY 按键不放，再短按一下 RESET 按键，RKDevTool 识别到设备后松开按键。

![image-20251107102611421](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251107102611421.png)

4. 点击 Download Image 标签页，在分区表区域查看多个分区（如 Loader、Parameter 等）。

![image-20260114162811326](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114162811326.png)

5. 鼠标右键点击分区框内任意位置，打开配置选项，点击 Load Config，选择 armbian_*.cfg 文件。

![image-20260114163203453](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114163203453.png)

6. 导入 armbian.cfg 后，分区表区域会同步更新，仅保留 Loader 与 Image 两个分区。先为 Loader 分区指定文件：点击标注 (1) 的区域，选择 MiniLoaderAll_rk3566.bin文件。

![image-20260126110736708](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260126110736708.png)

7. 再为 Image 分区指定文件：点击标注 (2) 的区域，选择 Armbian-*.img 格式的镜像文件。

![image-20260126110808538](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260126110808538.png)

8. 勾选分区安装配置以及 Write by Address 选项（必须勾选！）。

![image-20260114163615983](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114163615983.png)

9. 点击 Run，等待安装完成，观察是否正常显示 Armbian 桌面。

Success

若已连接显示器：烧录完成后设备自动重启，等待显示器显示系统桌面即可。

若未连接显示器：可通过指示灯判断——正常状态为绿色常亮、蓝色持续闪烁；烧录过程中蓝色熄灭，蓝色开始闪烁即表示重启完成。

![image-20260114163923086](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114163923086.png)

### TF 启动卡

#### 工具准备

- 硬件：Windows 电脑 / 笔记本，HDMI 显示器（可选），电源适配器，TF 卡，TF 卡读卡器。

- 软件：[DriverAssitant（点击下载）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，[RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，烧录工具 [balenaEtcher（点击下载）](https://pan.baidu.com/s/1g5e0Stj300g0lKJNYgCENw?pwd=99r4)，[Armbian 镜像（点击下载）](https://pan.baidu.com/s/1CaWt4IreQ6LZpnf2VvZCAg?pwd=aekb)。

镜像文件说明

`armbian.cfg` 和 `MiniLoaderAll_rk35xx.bin` 仅适用于USB烧录，使用TF卡启动无需下载此文件。

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

#### eMMC 擦除

注意事项

当板载 eMMC 已预装其他系统（Ubuntu / Debian / Android），而 SD 卡写入的是 Armbian 并尝试从 SD 卡启动时，启动会失败。原因：启动流程会优先进入板载 eMMC 的 U-boot；检测到外置 SD 卡时，eMMC 的 U-boot 会尝试将控制权移交给 SD 卡的 U-boot，但 Armbian 使用的是新版本 U-boot，与 eMMC 上的旧版本不兼容，旧版无法加载 Armbian 的 U-boot。此时需先擦除板载 eMMC 中的系统。

1. 下载 USB 驱动 [DriverAssitant（点击下载）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，打开解压文件夹中的 DriverInstall.exe。

![image-20251117112611028](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112611028.png)

2. 运行 [RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，先关闭设备电源，长按 RECOVERY 按键并保持，随后上电；RKDevTool 状态栏显示 Found One LOADER Device 时松开 RECOVERY 按键。

![image-20260126140500595](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260126140500595.png)

3. 选择 Advanced Function 标签页，点击 EraseAll，擦除板载 eMMC 中的所有数据。

![image-20260121134844278](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260121134844278.png)

4. 文本框显示擦除成功。擦除成功后请阅读安装步骤章节。

![image-20260121134923143](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260121134923143.png)

#### 安装步骤

1. 下载云盘中的[balenaEtcher（点击下载）](https://pan.baidu.com/s/1g5e0Stj300g0lKJNYgCENw?pwd=99r4)安装工具并进行安装，工具界面如下。

![image-20250704104936954](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251107140256597.png)

2. 将TF卡插入windows主机，按照图示步骤进行操作：①选择下载好的[Armbian 镜像文件（点击下载）](https://pan.baidu.com/s/1CaWt4IreQ6LZpnf2VvZCAg?pwd=aekb)；②将TF卡插入Windows电脑并选择TF卡；③将镜像安装至TF启动卡。

![image-20261202114631930](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20261202114631930.png)

3. 等待烧录完成，关闭安装工具，拔出TF卡，将TF 卡插入开发板，重新上电，等待 TF 卡启动系统，连接 HDMI 显示器，查看桌面是否为 Armbian 系统桌面。

首次启动指引

1. 耐心等待：首次开机后系统会自动初始化，请勿断电或重启。

2. 完成标志：屏幕显示图形化桌面或命令行登录提示符时，即表示启动完成。

![image-20260114165939240](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114165939240.png)

若镜像无损坏却出现图示情况，可能是 USB 接口接触不良，请更换 USB 接口重试。

![17859058bae58c8ee8daf31212804ee2](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/17859058bae58c8ee8daf31212804ee2.png)

## HarmonyOS 镜像安装

通过 USB 方式将镜像安装至主板 eMMC 中。

镜像适配问题

HarmonyOS 镜像仅适用于 K1MINI，其他型号请勿刷入。

HarmonyOS 目前存在以下问题：U-Boot 暂未定制（开机无 LOGO）；蓝牙未调通；LVDS1 接口 7 寸屏未完成适配；仅支持单屏显示，双屏同显需单独适配（如需该功能请联系商务）。请谨慎使用。

### 工具准备

- 硬件：Windows 电脑 / 笔记本，HDMI 显示器（可选），电源适配器，Type-C USB 烧录线。

- 软件：USB 驱动 [DriverAssitant（点击下载）](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，烧录工具 [RKDevTool（点击下载）](https://pan.baidu.com/s/16bayJej4FFSt2odY1-cccA?pwd=y8t5)，[HarmonyOS 镜像（点击下载）](https://pan.baidu.com/s/1TdeBVTpeiutoZqIbDlTkLA?pwd=qvj3)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

### 安装步骤

1. 进入 [DriverAssitant](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp（点击下载）) 解压目录，运行 DriverInstall.exe 安装驱动。

Tip

若已安装旧版本驱动，可先卸载再重新安装，保持驱动版本为最新。

![image-20251117112611028](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112611028.png)

2. 下载 [HarmonyOS 镜像（点击下载）](https://pan.baidu.com/s/1TdeBVTpeiutoZqIbDlTkLA?pwd=qvj3)压缩包，复制到 `D:\rk3568` 文件夹（若无 D 盘请换成其他盘符），解压到当前文件夹，并将生成的文件夹改名为 `images`。

文件夹名称修改

`K1MINI_OHOS6.1_HDMI.zip` 解压后的文件夹名为 `K1MINI_OHOS6.1_HDMI`，需将其改名为 `images`。

![image-20260907104320066](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907104320066.png)

3. 运行 RKDevTool，进入 Download Image 标签页，鼠标右键点击任意位置展开菜单，选择 Load config，进入 `D:\rk3568\images` 文件夹选择 `config.cfg`。

![image-20260907110756030](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907110756030.png)

![image-20260907111114983](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907111114983.png)

（可选）若无 D 盘，请将路径中的 D 改为实际盘符。

![image-20260907111937342](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907111937342.png)

4. 将开发板通过 USB Type-C 连接 Windows 电脑，并进入安装模式（MASKROM 模式）。

安装模式

MASKROM 模式：常用于系统损坏后，强制烧录镜像。

断电状态：长按 MASKROM 按键不放，接通电源并连接 USB 烧录线，RKDevTool 识别到 MASKROM 设备后松开按键。

通电状态：插入 USB 烧录线，长按 MASKROM 按键不放，再短按一下 RESET 按键，RKDevTool 识别到设备后松开按键。

![image-20260907113122401](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907113122401.png)

5. 点击 Run，等待烧录成功。

Success

连接显示屏时：安装完成后请勿立即断电，系统会自动开机，等待系统进入桌面。

未连接显示屏时：安装完成后请勿立即断电，系统会自动开机，LED 状态变化（绿色常亮、蓝色持续闪烁）。

![image-20260907113756209](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260907113756209.png)

## 工厂烧录

工厂烧录用于生产时的批量烧录，可同时烧录多块主板。

### 工具准备

- 硬件：电源适配器，USB 烧录线。

- 软件：USB 驱动 [DriverAssitant](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp)，烧录工具 [FactoryTool](https://pan.baidu.com/s/16-Q3lY_zCvdfNhwXKLJ0mw?pwd=74f8)，[镜像](https://pan.baidu.com/s/1CaWt4IreQ6LZpnf2VvZCAg?pwd=aekb)文件。

镜像下载说明

您从云盘中下载镜像时，请阅读云盘中的`使用说明（必读）.txt`文件。

### 安装 USB 驱动

1. 进入 [DriverAssitant](https://pan.baidu.com/s/1ubfF8xsSzIQHCBwWDQhQ4w?pwd=vwrp) 解压目录，运行 DriverInstall.exe 安装驱动。

Tip

若已安装旧版本驱动，可先卸载再重新安装，保持驱动版本为最新。

![image-20251117112611028](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117112611028.png)

### 安装 FactoryTool

1. 进入 FactoryTool 解压目录，运行 FactoryTool.exe。

![image-20251117134600590](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20251117134600590.png)

### 安装步骤

1. 点击 Firmware 选择要烧录的镜像；点击 Run 启动工厂烧录模式。

![image-20250422101009222](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20250422101009222.png)

2. 点击 FactoryTool 右上角按钮，使其变为绿色（开始状态）。

3. 使用烧录线连接板卡，使开发板进入 LOADER 模式或 MASKROM 模式。

Note

MASKROM 模式：常用于系统损坏后，强制烧录镜像。

LOADER 模式：常用于完整镜像烧录、分区烧录。

断电状态：长按 MASKROM（主板背部）/ RECOVERY 按键不放，接通电源并连接 USB 烧录线，识别到设备后松开按键。

通电状态：插入 USB 烧录线，长按 MASKROM（主板背部）/ RECOVERY 按键不放，再短按一下 RESET 按键，识别到设备后松开按键。

4. 观察 FactoryTool 右上角信号灯：识别到设备后变为红色，此时不要拔出或接入设备。

5. 烧录成功后变为绿色；重复步骤 2~4 可同时烧录更多板卡。

![image-20250422103006729](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20250422103006729.png)

6. 所有设备烧录完成，点击 Stop。

## 常见问题

### SDDiskTool 格式化用户盘失败？

出现原因：大于 32GB 的 SD 卡需要使用 NTFS 格式的文件系统。

解决方法：修改 `SDDiskTool_v1.78/config.ini`，指定格式化格式为 NTFS，保存后重新启动 SDDiskTool。

```
USER_DISK_FS=NTFS

```

![image-20260114150058808](../../assets/Products_Rockchip-Image-Installing_RK356x-RK3588-Image-Installation/image-20260114150058808.png)

### RKDevTool 其他功能使用？

进入 RKDevTool 解压目录，根据路径寻找使用文档：

```
RKDevTool_v3.30_for_window/开发工具使用文档_v1.0.pdf

```

[balenaEtcher]:
