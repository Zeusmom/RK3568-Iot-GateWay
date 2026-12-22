> 来源: https://doc.kickpi.cn/Products/Question/System/

# 系统启动常见问题

# 系统启动常见问题

开机启动与常见问题排查

- 前提注意：不同板型 / 系统（Android / Debian / Ubuntu / Armbian / Buildroot）的启动流程与登录方式略有差异，请以对应板卡的「快速入门」文档为准。

- 排查原则：先观察指示灯状态判断系统是否启动，再检查电源与接线，最后确认镜像 / 系统是否与板型匹配。

## 开机启动流程与指示灯判断

### 正常启动流程

- Android：开机 Logo → 开机动画 → 「Android 正在启动」 → 进入桌面。

- Linux 桌面版：开机 Logo → 内核启动 → 登录界面（默认自动登录）→ 进入桌面。

- Linux 无桌面版：开机 Logo → 直接进入终端（无图形界面）。

### 上电指示灯状态判断（重点）

- 电源灯（绿灯）不亮：供电异常（适配器或接口故障）。请确认供电方式并更换电源适配器；若仍无效，可能是硬件短路，需返厂维修。

- 绿灯闪烁：可能供电不稳定。请勿将主板放置在金属操作台上使用，并更换适配器测试；若仍无效，可能是硬件问题，需返厂维修。

- 绿灯常亮、蓝灯持续闪烁：系统正常启动，请等待进入桌面。若屏幕无任何显示，请排查镜像、屏幕硬件与主板接线。

- 绿灯常亮、蓝灯不闪：系统未正常启动。可能是供电不足（供电电流不应低于 2A）或天线覆盖在主板上造成干扰，请尝试重新烧录系统。

## 系统登录与自动登录

### 默认账号和密码

- KICKPI 主板的默认系统密码与用户名相同：Debian 系统为 `linaro`，Ubuntu 系统为 `kickpi`，root 用户密码为 `root`。

- 默认自动登录进入桌面；需要 root 权限时，在命令前加 `sudo` 或执行 `su` 切换用户。

- Android 系统无登录界面，开机直接进入桌面。

### 修改密码

- 在 Linux 命令行终端执行 `sudo passwd 用户名` 命令，即可修改用户密码。

- 输入当前用户密码后，依次输入两次新密码即可；密码输入时不显示字符，属正常现象。

### WiFi 首次连接弹窗报错（重点）

- 图形界面连接：点击桌面右上角网络图标 → 选择 WiFi → 输入密码连接即可。

- 命令行连接（nmcli）：请参考维基文档「功能测试」板块中的网络测试部分。

- 报错提示：`authentication-required: an application wants access to the keyring default key`（连接 WiFi 时反复弹窗要求输入密码）。

- 原因：第一次连接 WiFi 时会生成系统密钥环（keyring），若密钥环密码不为空，之后每次连接都会弹窗。

- 解决方法：

- 已出现弹窗时，删除密钥环文件后重启再连接：`rm -rf ~/.local/share/keyrings`。

- 重新连接 WiFi 时，弹出设置密钥环密码的界面留空直接确认，即可彻底避免后续弹窗。

- 桌面无 WiFi 按钮时，先用 `ifconfig` 确认 `wlan0`，再连接：

```
sudo nmcli dev wifi connect "you_WIFI_name" password "WiFi_password" ifname wlan0

```

![alt text](../../assets/Products_Question_System/WIFI____.png)

## Q&A

### Q1：上电只亮绿灯、蓝灯不闪（系统未启动）？

- 该现象表示系统未正常启动，请先排查供电；供电不足会导致启动中途失败或反复重启。

- 若接有 TF 卡，系统优先从 TF 卡启动，TF 卡内系统损坏会导致启动异常，请先拔出 TF 卡后重新上电测试。

- 尝试重新烧录系统；烧录前请确认镜像名称与板型匹配，烧错板型镜像会导致无法启动。

### Q2：启动时卡在 Logo 界面，进不去桌面？

- Ubuntu 系统首次启动加载较慢，请耐心等待一段时间；若仍无效，可尝试重新上电或重启几次观察。

- 天线含有金属导电部分，请勿直接平铺在主板上方，否则可能造成干扰和短路，导致系统启动异常。

- 若供电不足，请更换电源适配器供电，并拔掉主板上所有其他外设，仅保留屏幕和电源后重新上电。

- 重新烧录系统；若仍无效，请用 TTL 串口线连接调试串口，并提供完整的串口启动日志。

### Q3：系统卡在登录页面或输入密码后无法进入？

- 尝试重启设备；首次启动可能出现图形界面启动失败，或停留在登录界面的情况。

- 使用调试串口或 ADB 登录系统，执行 `df -h` 检查分区占用是否已满；若分区已满，请清理无用文件或日志后重启。

- Ubuntu 默认使用 LightDM 桌面管理器，执行 `sudo systemctl status lightdm` 查看运行状态，或执行 `sudo systemctl restart lightdm` 重启服务尝试。

- 若修改系统配置文件后导致无法登录，可通过串口登录，还原修改的文件。

### Q4：Linux 下开机自启动脚本在哪里配置？

- Linux 系统默认开机执行的脚本：`/etc/init.d/kickpi.sh`、`/usr/bin/hardware-optimization`。

- `hardware-optimization` 在 `/etc/systemd/system/hardware-optimize.service` 中启动。

- systemd 服务方式（推荐）：在 `/etc/systemd/system/` 下创建 `.service` 文件，定义 `[Service] ExecStart=你的脚本路径` 和 `[Install] WantedBy=multi-user.target`，再执行 `systemctl enable 你的服务` 即可实现开机自启动。

### Q5：如何查看设备唯一标识（chipid）？

- chipid 由芯片原厂在出厂时烧录，不可更改，可作为设备唯一标识。Allwinner 平台：`cat /sys/class/sunxi_info/sys_info`；Rockchip 平台：`cat /sys/devices/platform/*-serial/rockchip_serial`。

- chipid 可用于设备授权绑定、License 管理、设备身份识别等场景；因其出厂固化、不可篡改，比 MAC 地址（可修改）更可靠。

- RK3588 部分系统也可通过 `cat /proc/cpuinfo | grep Serial` 查看 CPU 序列号。

- 全志平台也可使用 `cat /sys/class/sunxi_info/sys_info | grep chipid` 提取 chipid 值，或读取 `/proc/cpuinfo` 中的 sunxi 信息。

### Q6：如何查看 CPU 频率？

- `cat /sys/devices/system/cpu/cpufreq/policy0/cpuinfo_cur_freq`

- `cat /sys/devices/system/cpu/cpufreq/policy4/cpuinfo_cur_freq`

- `cat /sys/devices/system/cpu/cpufreq/policy6/cpuinfo_cur_freq`

- 使用 `watch -n 1 "cat /sys/devices/system/cpu/cpufreq/policy*/cpuinfo_cur_freq"` 实时观察各核频率变化。

### Q7：SSH 无法连接？

- 确认开发板与电脑处于同一网络，并查看板卡 IP（`ip addr` / `ifconfig`）。

- 默认账号：Ubuntu 为 `kickpi`，Debian 为 `linaro`，密码与账号相同。

- 确认 SSH 服务已开启：执行 `sudo systemctl status ssh` 查看状态；未开启时执行 `sudo systemctl enable --now ssh` 启用。

### Q8：系统时间不对？

- 联网后系统会自动同步时间（需先连接网络）。

- 接好 RTC 电池后，系统掉电也能保持时间。

- Linux 系统手动校准：执行 `sudo date -s "2026-08-17 12:00:00"`，或配置 RTC 同步服务。

### Q9：配置安卓内核使用什么命令？

```
./build.sh -M

```

### Q10：RK3576 在 Ubuntu 24.04 中如何修改 CMA 大小？

- 参考 `kernel-6.1/Documentation/devicetree/bindings/reserved-memory/reserved-memory.txt`，修改 `kernel-6.1/arch/arm64/boot/dts/rockchip/rk3576-linux.dtsi` 中的 `reserved-memory` 节点。
