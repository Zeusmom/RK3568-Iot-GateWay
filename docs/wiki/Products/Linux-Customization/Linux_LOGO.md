> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_LOGO/

# 开机 LOGO

# 开机 LOGO

本文介绍 Linux 系统 U-Boot / Kernel 阶段开机 LOGO 的替换方法，以及使用 psplash 显示用户空间开机画面的方法。

Note

1. Allwinner 平台通常由 U-Boot 显示 `bootlogo.bmp`；如果 SDK 目录中存在 `bootlogo_kernel.bmp`，则用于 Kernel 阶段，具体以实际 SDK 文件为准。

2. Rockchip 平台区分两个阶段：`logo.bmp` 用于 U-Boot，`logo_kernel.bmp` 用于 Kernel。

3. LOGO 分辨率不能超过显示屏分辨率。

4. 替换图片格式必须与原图一致，例如 BMP、位深等参数。

## LOGO 路径

### Allwinner

Allwinner 平台 LOGO 位于 `device/config/chips//` 下，文件名为 `bootlogo.bmp`。

```
# a733-linux
device/config/chips/a733/configs/demo_aiot/bootlogo.bmp

# a733-android13.0
longan/device/config/chips/a733/configs/demo_aiot/bootlogo.bmp

# a133-linux
device/config/chips/a133/configs/c3/android/bootlogo.bmp

# t527-linux
device/config/chips/t527/boot-resource/boot-resource/bootlogo.bmp

# t527-android13.0
longan/device/config/chips/a527/boot-resource/boot-resource/bootlogo.bmp

# t113-linux
device/config/chips/t113/configs/evb1_auto/ubuntu/bootlogo.bmp

```

### Rockchip

Rockchip 平台 LOGO 位于内核源码目录下，同一 SDK 内的板卡共用同一组文件。

```
# rk356x-linux
kernel/logo.bmp
kernel/logo_kernel.bmp

# rk-linux6.1
kernel-6.1/logo.bmp
kernel-6.1/logo_kernel.bmp

# rk-android13.0
kernel-5.10/logo.bmp
kernel-5.10/logo_kernel.bmp

# rk3576-linux、rk3576-android14.0
kernel-6.1/logo.bmp
kernel-6.1/logo_kernel.bmp

```

## 使用 psplash 显示用户空间开机画面

psplash 是嵌入式 Linux 常用的轻量级开机画面工具，用于显示静态 Logo 和进度条。

Note

本节适用于支持 Framebuffer 的 Linux 系统。编译时请选择与目标板 CPU 架构匹配的交叉编译工具链。

### 编译

1. 安装编译依赖：

```
sudo apt update
sudo apt install -y build-essential autoconf automake libtool git libgdk-pixbuf2.0-dev

```

2. 下载并进入 psplash 源码目录：

```
git clone https://git.yoctoproject.org/psplash
cd psplash

```

3. 创建 `autogen.sh`：

```
cat > autogen.sh
4. 配置并编译：

```
./autogen.sh
./configure --host=aarch64-linux-gnu
make

```

Note

以上命令以 64 位 ARM 平台为例。32 位平台请将 `--host=aarch64-linux-gnu` 替换为 `--host=arm-linux-gnueabihf`。

### 替换 LOGO 图片

方式一：直接替换默认图片

```
./make-image-header.sh psplash-poky.png POKY
make clean && make

```

方式二：使用自定义 PNG 图片

```
./make-image-header.sh logo.png POKY

```

使用自定义图片时，需要修改源码中的头文件引用：

```
--- a/Makefile.am
+++ b/Makefile.am
-                 psplash-poky-img.h psplash-bar-img.h $(FONT_NAME)-font.h
+                 logo-img.h psplash-bar-img.h $(FONT_NAME)-font.h

--- a/psplash.c
+++ b/psplash.c
-#include "psplash-poky-img.h"
+//#include "psplash-poky-img.h"
+#include "logo-img.h"

```

### 配置开机启动

#### 方法一：脚本方式

1. 创建启动脚本 `/etc/init.d/psplash.sh`：

```
sudo nano /etc/init.d/psplash.sh

```

写入以下内容：

```
#!/bin/sh
export TMPDIR=/mnt/.psplash
mkdir -p "$TMPDIR"
mount -t tmpfs -o size=40k tmpfs "$TMPDIR"
exec /usr/bin/psplash --angle 0

```

2. 设置执行权限：

```
sudo chmod 755 /etc/init.d/psplash.sh

```

#### 方法二：systemd 服务

1. 创建服务文件 `/usr/lib/systemd/system/psplash.service`：

```
sudo nano /usr/lib/systemd/system/psplash.service

```

写入以下内容：

```
[Unit]
Description=Psplash Boot Logo
DefaultDependencies=no

[Service]
ExecStart=/etc/init.d/psplash.sh
Restart=always
Type=simple

[Install]
WantedBy=multi-user.target

```

2. 部署程序并启用服务：

```
sudo cp psplash /usr/bin/
sudo chmod 755 /usr/bin/psplash /etc/init.d/psplash.sh
sudo systemctl daemon-reload
sudo systemctl enable --now psplash.service

```

### 其他定制

#### 禁用启动信息和进度条

```
--- a/psplash-config.h
+++ b/psplash-config.h
-#define PSPLASH_STARTUP_MSG ""
+//#define PSPLASH_STARTUP_MSG ""

-#define PSPLASH_SHOW_PROGRESS_BAR 1
+//#define PSPLASH_SHOW_PROGRESS_BAR 1

```

#### 关闭内核 Framebuffer 控制台日志

为避免内核控制台日志覆盖开机画面，以 H618 平台为例，修改对应 defconfig：

```
--- a/longan/kernel/linux-4.9/arch/arm64/configs/linux_h618_defconfig
+++ b/longan/kernel/linux-4.9/arch/arm64/configs/linux_h618_defconfig
+CONFIG_VT_HW_CONSOLE_BINDING=y
-CONFIG_FRAMEBUFFER_CONSOLE=y
-CONFIG_FRAMEBUFFER_CONSOLE_ROTATION=y
-CONFIG_FRAMEBUFFER_CONSOLE_DEFERRED_TAKEOVER=y

```

### 常见问题

- 编译报错 `command not found`：安装依赖 `sudo apt install -y build-essential autoconf automake libtool`。

- 运行后屏幕无显示：执行 `ls -l /dev/fb0`，确认 Framebuffer 设备存在且当前用户有权限访问。

- 开机启动不生效：检查 `sudo systemctl status psplash.service` 和 `sudo journalctl -u psplash.service`。

- Logo 显示异常：确认输入图片为 PNG 格式，并重新执行 `./make-image-header.sh logo.png POKY`。
