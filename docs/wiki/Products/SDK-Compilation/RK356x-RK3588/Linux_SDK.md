> 来源: https://doc.kickpi.cn/Products/SDK-Compilation/RK356x-RK3588/Linux_SDK/

# RK356x / RK3588 Linux SDK 编译

# RK356x / RK3588 Linux SDK 编译

SDK（Software Development Kit，软件开发工具包）是为特定硬件平台和操作系统提供的开发工具集合。本文介绍 RK356x / RK3588 平台 Linux SDK 的编译方法。

## 编译环境配置

| 项目 | 要求 |
|---|---|
| 硬件 | RAM ≥ 16 GB，CPU 核心数 ≥ 4，硬盘 ≥ 500 GB |
| 系统 | Ubuntu 22.04 |
| 磁盘 | 虚拟机磁盘空间 ≥ 200 GB |

### 安装依赖

```
sudo apt-get update
sudo apt install autoconf bc binfmt-support bison build-essential bzip2
sudo apt install chrpath cmake cpp-aarch64-linux-gnu curl device-tree-compiler diffstat
sudo apt install expat expect expect-dev fakeroot flex
sudo apt install g++ g++-multilib gawk gcc gcc-multilib git gnupg gperf gpgv2 imagemagick
sudo apt install lib32ncurses5-dev lib32readline-dev lib32z1-dev libgmp-dev
sudo apt install libgucharmap-2-90-dev liblz4-tool libmpc-dev
sudo apt install libncurses5-dev libsdl1.2-dev libssl-dev libwxgtk3.0-gtk3-dev
sudo apt install libxml2 libxml2-utils live-build lzop
sudo apt install make module-assistant ncurses-dev openjdk-8-jdk
sudo apt install patchelf pngcrush python2 python-is-python3 python-pip
sudo apt install qemu-user-static rsync schedtool squashfs-tools ssh sudo
sudo apt install texinfo u-boot-tools unzip
sudo apt install xsltproc yasm zip zlib1g-dev pip
sudo apt-get install binfmt-support qemu-user-static --reinstall
sudo pip install pyelftools
sudo ln -s /usr/bin/python2 /usr/bin/python

```

## 获取 SDK 源码

Note

1. SDK 不可放在共享目录下编译。

2. 编译主机不可使用 root 账号登录。

1. [点击下载 Linux SDK 源码](https://pan.baidu.com/s/18OiA0bn8QFxYt03vdQeEfA?pwd=qmx6)，[点击下载 release_sdk.sh](https://pan.baidu.com/s/1M1X-V4HcOcG8Kjgjph7UHw?pwd=3ir8) 脚本，通常下载日期后缀最新的文件。

SDK 版本与支持主板：

| SDK 版本 | 支持主板 | 是否维护 |
|---|---|---|
| Android 13 | RK356x-RK3588 全系列 | 否 |
| Linux | RK356x-RK3588 全系列 | 否 |
| Android 14 | 仅适配 K1 MINI、K11C、K8D、K8C | 是 |
| linux-kernel-6.1 | 仅适配 K1 MINI、K11C、K8C、K8D | 是 |

2. 将 `tar.gz` 包、`md5sum` 文件和 `release_sdk.sh` 放到编译主机的同一级目录下：

```
rk356x-linux-*.tar.gz
rk356x-linux-*.md5sum
release_sdk.sh

```

3. 运行脚本还原 SDK 源码：

```
chmod +x ./release_sdk.sh
./release_sdk.sh

```

还原过程示意图：

![SDK 还原示意图](../../../assets/Products_SDK-Compilation_RK356x-RK3588_Linux_SDK/K7_RESET_SDK.gif)

## 获取 rootfs

下载 [rootfs](https://pan.baidu.com/s/1NDfB_OyDacVxpms0dTmUCQ?pwd=7mkm)，通常下载日期后缀最新的文件。

### buildroot-dl

`buildroot-dl-*.tar.gz` 为 dl 库离线包，用于减少首次编译时间：

```
tar -zxvf buildroot-dl-*.tar.gz
cp -rf ./dl rk356x-linux/buildroot/
ls rk356x-linux/buildroot/dl

```

### Debian 文件系统镜像

Note

- KICKPI 仅提供 Debian 桌面版系统镜像。

- Debian 镜像文件的名称、目录必须为 `rk356x-linux/debian/linaro-rootfs.img`。

完整编译前，需要将 Debian 文件系统解压并放到指定目录：

```
tar -zxvf linaro-rootfs-*.tar.gz
cp linaro-rootfs.img rk356x-linux/debian/
ls rk356x-linux/debian/linaro-rootfs.img

```

### Ubuntu 文件系统镜像

Note

1. KICKPI 仅提供 Ubuntu 桌面版系统镜像。

2. Ubuntu 镜像文件的名称、目录必须为 `rk356x-linux/ubuntu/ubuntu-rootfs.img`。

完整编译前，需要将 Ubuntu 文件系统解压并放到指定目录：

```
tar -zxvf ubuntu-rootfs-*.tar.gz
mkdir -p rk356x-linux/ubuntu/
cp ubuntu-rootfs.img rk356x-linux/ubuntu/
ls rk356x-linux/ubuntu/ubuntu-rootfs.img

```

## 完整编译

Note

SDK 源码支持 buildroot 系统编译，但不提供 buildroot 系统维护。

1. 进入 SDK 源码根目录，配置编译目标：

```
./build.sh lunch

```

根据板卡型号和系统选择配置文件：

| 主板 | 系统 | 配置文件 |
|---|---|---|
| K1 | debian11 | rockchip_rk3568_kickpi_k1_debian_defconfig |
| K1 | ubuntu20.04 | rockchip_rk3568_kickpi_k1_ubuntu_defconfig |
| K1B | debian11 | rockchip_rk3568_kickpi_k1b_debian_defconfig |
| K1B | ubuntu20.04 | rockchip_rk3568_kickpi_k1b_ubuntu_defconfig |
| K3 | debian11 | rockchip_rk3562_kickpi_k3_debian_defconfig |
| K3 | ubuntu20.04 | rockchip_rk3562_kickpi_k3_ubuntu_defconfig |
| K8 | debian11 | rockchip_rk3588_kickpi_k8_debian_defconfig |
| K8 | ubuntu20.04 | rockchip_rk3588_kickpi_k8_ubuntu_defconfig |

K1 配置 Debian 编译环境示例：

```
./build.sh lunch
Log saved at /home/work/rockchip/rk356x-linux/output/sessions/2025-11-07_15-52-37

Pick a chip:

1. rk3566_rk3568
2. rk3588
Which would you like? [1]: 1
Switching to chip: rk3566_rk3568
Pick a defconfig:

1. rockchip_defconfig
2. rockchip_rk3562_kickpi_k3_buildroot_defconfig
3. rockchip_rk3562_kickpi_k3_debian_defconfig
4. rockchip_rk3562_kickpi_k3_ubuntu_defconfig
5. rockchip_rk3568_kickpi_k1_buildroot_defconfig
6. rockchip_rk3568_kickpi_k1_debian_defconfig
7. rockchip_rk3568_kickpi_k1_ubuntu_defconfig
8. rockchip_rk3568_kickpi_k1b_buildroot_defconfig
9. rockchip_rk3568_kickpi_k1b_debian_defconfig
10. rockchip_rk3568_kickpi_k1b_ubuntu_defconfig
Which would you like? [1]: 6

```

2. 编译完整镜像：

```
./build.sh

```

3. 编译完成后，镜像位于：

```
rockdev

```

## 单独编译

先执行 `./build.sh lunch` 选择配置后，可按需执行以下命令：

| 功能 | 命令 |
|---|---|
| 多屏识别镜像编译 | ./build.sh all_multi_dtb |
| U-Boot 编译 | ./build.sh uboot |
| Kernel defconfig 配置 | ./build.sh kernel-config |
| Kernel 编译 | ./build.sh kernel |
| Kernel 多屏识别编译 | ./build.sh kernel_multi_dtb |

Tip

编译多屏识别镜像后，一套固件可自动适配不同显示屏。

## 常见问题

### buildroot 镜像源无法拉取

如果中科大镜像源无法通过编译拉取，可以替换成清华源：

```
--- a/buildroot/configs/rockchip/base/common.config
+++ b/buildroot/configs/rockchip/base/common.config
@@ -11,7 +11,7 @@ BR2_PRIMARY_SITE="https://sources.buildroot.net"
 BR2_BACKUP_SITE=""

 # Mirror for GNU packages
-BR2_GNU_MIRROR="https://mirrors.ustc.edu.cn/gnu"
+BR2_GNU_MIRROR="https://mirrors.tuna.tsinghua.edu.cn/gnu"

 # Rockchip BSP packages
 BR2_PACKAGE_ROCKCHIP=y

```
