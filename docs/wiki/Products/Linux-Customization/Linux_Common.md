> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Common/

# Linux 系统基础配置

# Linux 系统基础配置

本文介绍 Linux 系统的 APT 源、开机自启、账号与登录、语言、时区和时间等基础配置。

Tip

网络与 WiFi 热点见 [网络与 WiFi 热点配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Network/)，Samba、NFS、SSH、SCP 见 [文件共享与远程访问](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Remote_Access/)，4G/5G 模块见 [4G/5G 配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_4G_5G/)。

## APT 软件源配置

### 查看系统版本

```
lsb_release -a

```

输出示例：

```
Distributor ID: Ubuntu
Description:    Ubuntu 20.04.6 LTS
Release:        20.04
Codename:       focal

```

### 配置文件路径

| 格式类型 | 配置文件路径 | 适用系统 |
|---|---|---|
| One-Line-Style（旧） | /etc/apt/sources.list | Debian ≤ 11 / Ubuntu ≤ 22.04 |
| DEB822（新） | /etc/apt/sources.list.d/debian.sources | Debian ≥ 12 |
| DEB822（新） | /etc/apt/sources.list.d/ubuntu.sources | Ubuntu ≥ 24.04 |

### 切换为中科大镜像源

#### sources.list 格式

```
# Debian
sudo sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list

# Ubuntu
sudo sed -i 's|archive.ubuntu.com|mirrors.ustc.edu.cn|g; s|security.ubuntu.com|mirrors.ustc.edu.cn|g' /etc/apt/sources.list

sudo apt update

```

#### DEB822 格式

```
# Debian
sudo sed -i 's|deb.debian.org|mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/debian.sources

# Ubuntu
sudo sed -i 's|archive.ubuntu.com|mirrors.ustc.edu.cn|g; s|security.ubuntu.com|mirrors.ustc.edu.cn|g' /etc/apt/sources.list.d/ubuntu.sources

sudo apt update

```

Note

国内用户建议替换为 `mirrors.ustc.edu.cn`；也可替换为 `mirrors.aliyun.com`、`mirrors.tuna.tsinghua.edu.cn` 等其他镜像站。

## 开机自启脚本

系统预置开机自启脚本 `/etc/init.d/kickpi.sh`，直接在脚本末尾追加命令即可实现开机执行。

### 操作示例

```
sudo nano /etc/init.d/kickpi.sh

```

在 `dmesg -n1` 后追加：

```
sudo sh /usr/bin/test_boot.sh

```

## 开机自启服务（systemd）

使用 systemd 服务单元管理开机自启任务。

### 步骤 1：创建服务单元

```
sudo nano /usr/lib/systemd/system/test-boot.service

```

内容：

```
[Unit]
Description=boot test service
After=multi-user.target

[Service]
Type=simple
ExecStart=/usr/bin/test.sh
User=root

[Install]
WantedBy=multi-user.target

```

Note

以上示例适用于普通后台服务。如果需要启动图形界面程序，请将 `After` 和 `WantedBy` 改为 `graphical.target`，并补充 `DISPLAY`、`XAUTHORITY` 环境变量。

### 步骤 2：创建执行脚本

```
sudo nano /usr/bin/test.sh

```

```
#!/bin/bash
echo "hello test boot service" > /tmp/test.log

```

```
sudo chmod 755 /usr/bin/test.sh

```

### 步骤 3：启用 / 禁用服务

```
sudo systemctl daemon-reload

# 启用（开机自启）
sudo systemctl enable test-boot.service

# 禁用
sudo systemctl disable test-boot.service

```

Tip

启动后可检查 `/tmp/test.log` 确认服务运行状态。

## 串口自动登录

`serial-getty@.service` 管理串口（`/dev/ttyS0`、`ttyS1` 等）的终端登录。修改 `/lib/systemd/system/serial-getty@.service` 中的 `ExecStart` 行即可实现自动登录。

### 配置对照

| 场景 | ExecStart 行 |
|---|---|
| 默认（需输入凭证） | ExecStart=-/sbin/agetty -o "-p -- \\u" --keep-baud 115200,57600,38400,9600 - $TERM |
| 自动以 kickpi 登录 | ExecStart=-/sbin/agetty --autologin kickpi --keep-baud 115200,38400,9600 %I $TERM |
| 自动以 root 登录 | ExecStart=-/sbin/agetty --autologin root --keep-baud 115200,38400,9600 %I $TERM |

## 用户管理

### 默认账号

| 系统 | 用户名 | 密码 |
|---|---|---|
| Debian | linaro | linaro |
| Debian | kickpi | kickpi |
| Debian | root | root |
| Ubuntu | kickpi | kickpi |
| Ubuntu | root | root |
| Buildroot | root | root |

### 修改密码

```
sudo passwd root           # 修改 root 密码
sudo passwd $(whoami)      # 修改当前用户密码

```

### 切换用户

桌面版默认登录用户为 `kickpi`。需要 root 权限时，可在命令前加 `sudo`，或使用 `su` 切换用户：

```
su               # 例如：su root

```

## 桌面登录配置

### 确认当前显示管理器

```
cat /etc/X11/default-display-manager

```

### SLiM

```
sudo nano /etc/slim.conf

```

修改自动登录用户：

```
# 修改前
#default_user kickpi
# 修改后
default_user root

```

修改后重启生效。

### LightDM

配置文件路径（视系统版本而定）：

```
/etc/lightdm/lightdm.conf
/etc/lightdm/lightdm.conf.d/50-myconfig.conf

```

修改自动登录用户：

```
autologin-user=kickpi

```

如需启用 root 登录，编辑 `/etc/pam.d/lightdm-autologin`，注释掉限制行：

```
sudo nano /etc/pam.d/lightdm-autologin

```

```
#auth required pam_succeed_if.so user != root quiet_success

```

## 命令行 / 桌面模式切换

### 查看当前模式

```
sudo systemctl get-default

```

### 设置命令行模式（无桌面）

```
sudo systemctl set-default multi-user.target
sudo reboot

```

### 恢复桌面模式

```
sudo systemctl set-default graphical.target
sudo reboot

```

## 语言配置

修改完成后需要重启系统生效。

### 设为英文

```
sudo sed -i 's/^# *\(en_US.UTF-8\)/\1/' /etc/locale.gen
sudo locale-gen
sudo update-locale LANG=en_US.UTF-8
sudo tee /etc/profile.d/lang.sh > /dev/null

### 设为中文

```
sudo sed -i 's/^# *\(zh_CN.UTF-8\)/\1/' /etc/locale.gen
sudo locale-gen
sudo update-locale LANG=zh_CN.UTF-8
sudo tee /etc/profile.d/lang.sh > /dev/null

```
sudo reboot

```

## 时区配置

```
# 查看当前时区
timedatectl

# 设置为上海时区
sudo timedatectl set-timezone Asia/Shanghai

# 验证
date

```

备选方案（兼容所有系统）：

```
# 设为北京时间
sudo ln -sf /usr/share/zoneinfo/Asia/Shanghai /etc/localtime

# 设为纽约时间
sudo ln -sf /usr/share/zoneinfo/America/New_York /etc/localtime

```

## 时间配置

### 系统时间

```
date -s "2026-04-14 15:30:00"           # 同时设置日期和时间
date -s "2026-04-14"                    # 只设置日期
date -s "15:35:00"                      # 只设置时间
date                                    # 查看系统时间

```

### 硬件 RTC 时间

```
hwclock -r                              # 读取 RTC
hwclock -r --rtc=/dev/rtc0              # 指定 RTC 设备
hwclock -w                              # 系统时间写入 RTC
hwclock --systohc                       # 系统时间写入 RTC
hwclock -s                              # RTC 时间写入系统
hwclock --hctosys                       # RTC 时间写入系统

```

### RTC 节点

```
cat /sys/class/rtc/rtc0/date
cat /sys/class/rtc/rtc0/time

```

### 开机自动同步 RTC 到系统时间

编辑 `/etc/init.d/kickpi.sh`，将：

```
[ -f /dev/rtc0 ] && hwclock --systohc

```

改为：

```
[ -f /dev/rtc0 ] && hwclock --hctosys

```

Note

`--systohc` 表示系统时间写入 RTC；`--hctosys` 表示 RTC 时间写入系统。

## 编译工具链

安装 gcc、g++、make 等核心编译工具：

```
sudo apt update && sudo apt install -y build-essential manpages-dev

```

## 常见问题

### Q：烧录后首次开机自动重启

首次启动时，系统会根据芯片型号自动安装差异包（libmali、ISP 等），安装完成后重启显示服务。此为正常现象。独立项目可在制作镜像时预先处理差异包。

## 相关文档

- [网络与 WiFi 热点配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Network/)

- [文件共享与远程访问](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Remote_Access/)

- [4G/5G 配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_4G_5G/)
