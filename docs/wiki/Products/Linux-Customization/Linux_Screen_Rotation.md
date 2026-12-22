> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Screen_Rotation/

# Linux 屏幕旋转

# Linux 屏幕旋转

本文介绍在 Linux 系统中配置屏幕显示方向和触摸坐标旋转的方法。

Note

以下方法适用于使用 X11 桌面的 Debian / Ubuntu 系统，通过 `xrandr` 和 `xinput` 生效。Wayland 会话通常不支持 `xrandr` 和 `xorg.conf` 配置，需要在登录界面切换到 Xorg 会话，或使用桌面环境自带的显示设置。

## 屏幕显示方向配置

### 查看当前屏幕信息

```
xrandr

```

输出示例：

```
Screen 0: minimum 320 x 200, current 1920 x 1080, maximum 16384 x 16384
HDMI-1 connected primary 1920x1080+0+0 (normal left inverted right x axis y axis) 0mm x 0mm
   1920x1080     60.00*+  60.00    50.00    59.94    30.00    24.00    29.97    23.98
   1920x1080i    60.00    50.00    50.00    59.94
   1280x1024     60.02
   1440x900      59.90
   1360x768      60.02
   1280x720      60.00    50.00    50.00    59.94
   1024x768      60.00
   800x600       60.32
   720x576       50.00    50.00
   720x576i      50.00
   720x480       60.00    60.00    59.94    59.94
   720x480i      60.00    59.94
   640x480       60.00    59.94    59.94

```

根据输出可以确认当前显示设备名称，例如 `HDMI-1`。

### 旋转屏幕显示方向

| 参数 | 旋转效果 |
|---|---|
| normal | 正常显示 |
| left | 逆时针旋转 90° |
| inverted | 旋转 180° |
| right | 顺时针旋转 90° |

设置指定显示设备的旋转方向：

```
xrandr --output  --rotate

```

例如，将 `HDMI-1` 逆时针旋转 90°：

```
xrandr --output HDMI-1 --rotate left

```

### 开机自动旋转

#### Ubuntu 系统

以下示例将 `LVDS-1` 设置为逆时针旋转 90°。

1. 创建 systemd 服务文件：

```
sudo nano /etc/systemd/system/xrandr-startup.service

```

2. 写入以下内容：

```
[Unit]
Description=Start xrandr script on boot
After=graphical.target

[Service]
Type=oneshot
Environment="DISPLAY=:0"
Environment="XAUTHORITY=/home/kickpi/.Xauthority"
ExecStart=/usr/bin/xrandr --output LVDS-1 --rotate left
User=kickpi

[Install]
WantedBy=graphical.target

```

3. 启用并启动服务：

```
sudo systemctl daemon-reload
sudo systemctl enable --now xrandr-startup.service

```

Note

请根据实际桌面登录用户修改 `User` 和 `XAUTHORITY` 路径。其他旋转方向替换 `--rotate` 后的参数即可。

#### Debian 系统

以下示例将 `DSI-1` 设置为逆时针旋转 90°。

1. 创建 systemd 服务文件：

```
sudo nano /etc/systemd/system/xrandr-startup.service

```

2. 写入以下内容：

```
[Unit]
Description=Start xrandr script on boot
After=graphical.target

[Service]
Type=oneshot
TimeoutStartSec=10
Environment="DISPLAY=:0"
Environment="XAUTHORITY=/home/linaro/.Xauthority"
ExecStart=/usr/local/bin/wait-for-x11.sh /usr/bin/xrandr --output DSI-1 --rotate left
User=linaro

[Install]
WantedBy=graphical.target

```

3. 创建等待 X Server 就绪的脚本：

```
sudo nano /usr/local/bin/wait-for-x11.sh

```

```
#!/bin/bash

while ! xrandr --query > /dev/null 2>&1; do
        sleep 1
        echo "Waiting for X server to be ready..."
done
exec "$@"

```

4. 赋予脚本执行权限并启用服务：

```
sudo chmod +x /usr/local/bin/wait-for-x11.sh
sudo systemctl daemon-reload
sudo systemctl enable --now xrandr-startup.service

```

Note

请根据实际桌面登录用户修改 `User` 和 `XAUTHORITY` 路径。

## 触摸显示方向配置

屏幕旋转后，如果触摸坐标方向不一致，需要同步修改触摸坐标转换矩阵。

### 安装工具

```
sudo apt update
sudo apt install -y xinput xinput-calibrator

```

### 查看触摸设备和 ID

```
xinput_calibrator --list

```

输出示例：

```
Device "goodix-ts" id=10

```

以下示例中触摸设备为 `goodix-ts`，ID 为 `10`。实际设备名和 ID 请按输出替换。

### 设置校准矩阵

```
xinput set-prop  --type=float "libinput Calibration Matrix" 1.0 0.0 0.0 0.0 1.0 0.0 0.0 0.0 1.0

```

例如：

```
xinput set-prop 10 --type=float "libinput Calibration Matrix" 1.0 0.0 0.0 0.0 1.0 0.0 0.0 0.0 1.0

```

### 设置坐标转换矩阵

按屏幕旋转方向选择对应的矩阵：

| 方向 | Coordinate Transformation Matrix |
|---|---|
| normal | 1 0 0 0 1 0 0 0 1 |
| left | 0 -1 1 1 0 0 0 0 1 |
| right | 0 1 0 -1 0 1 0 0 1 |
| inverted | -1 0 1 0 -1 1 0 0 1 |

执行命令：

```
xinput set-prop  'Coordinate Transformation Matrix'

```

例如，将 ID 为 10 的触摸设备设置为 `left`（逆时针旋转 90° 时对应的触摸矩阵）：

```
xinput set-prop 10 'Coordinate Transformation Matrix' 0 -1 1 1 0 0 0 0 1

```

### 校准触摸

```
xinput_calibrator -v --device

```

例如：

```
xinput_calibrator -v --device 10

```

### 永久保存触摸旋转配置

`xinput` 命令重启后失效。永久生效需要修改 Xorg 的 libinput 配置文件：

```
sudo cp /usr/share/X11/xorg.conf.d/40-libinput.conf /usr/share/X11/xorg.conf.d/40-libinput.conf.bak
sudo nano /usr/share/X11/xorg.conf.d/40-libinput.conf

```

在配置文件中添加或修改以下内容。以下示例中的 `TransformationMatrix` 对应 `left` 方向：

```
Section "InputClass"
        Identifier "libinput touchscreen catchall"
        MatchIsTouchscreen "on"
        MatchDevicePath "/dev/input/event*"
        Driver "libinput"
        Option "TransformationMatrix" "0 -1 1 1 0 0 0 0 1"
EndSection

```

Warning

该配置会匹配所有 libinput 触摸屏。设备只有一块触摸屏时可直接使用；如果有多块触摸屏，请增加 `MatchProduct` 等条件，只匹配需要旋转的设备。
