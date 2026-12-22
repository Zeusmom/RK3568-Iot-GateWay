> 来源: https://doc.kickpi.cn/Products/SDK-Compilation/RK356x-RK3588/Android_SDK/

# RK356x / RK3588 Android SDK 编译

# RK356x / RK3588 Android SDK 编译

SDK（Software Development Kit，软件开发工具包）是为特定硬件平台和操作系统提供的开发工具集合。本文介绍 RK356x / RK3588 平台 Android SDK 的编译方法。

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
sudo pip install pyelftools
sudo ln -s /usr/bin/python2 /usr/bin/python

```

## 获取 SDK 源码

Note

1. SDK 不可放在共享目录下编译。

2. 编译主机不可使用 root 账号登录。

1. [点击下载 Android SDK 源码](https://pan.baidu.com/s/1-Pux9LHM9d32aBqwgM8eHg?pwd=jwda)，[点击下载 release_sdk.sh](https://pan.baidu.com/s/10iqV7zAhhJgPh3QFf4MC-w?pwd=43tk) 脚本，通常下载日期后缀最新的文件。

SDK 版本与支持主板：

| SDK 版本 | 支持主板 | 是否维护 |
|---|---|---|
| Android 13 | RK356x-RK3588 全系列 | 否 |
| Linux | RK356x-RK3588 全系列 | 否 |
| Android 14 | 仅适配 K1 MINI、K11C、K8D、K8C | 是 |
| linux-kernel-6.1 | 仅适配 K1 MINI、K11C、K8C、K8D | 是 |

2. 将 `tar.gz`、`md5sum` 和 `release_sdk.sh` 放到编译主机的同一级目录下：

```
rk-android13.0-*.tar.gz
rk-android13.0-*.md5sum
release_sdk.sh

```

3. 运行脚本还原 SDK 源码：

```
chmod +x ./release_sdk.sh
./release_sdk.sh

```

还原过程示意图：

![SDK 还原示意图](../../../assets/Products_SDK-Compilation_RK356x-RK3588_Android_SDK/K7_RESET_SDK.gif)

## 完整编译

1. 进入编译主机的代码目录，配置编译目标：

```
./build.sh lunch

```

根据板卡型号和 SoC 选择配置文件：

| 主板 | SoC | 配置文件 |
|---|---|---|
| K1 | rk3568 | BoardConfig-rk3568-kickpi-k1.mk |
| K1B | rk3568 | BoardConfig-rk3568-kickpi-k1b.mk |
| K1 Mini | rk3568 | BoardConfig-rk3568-kickpi-k1Mini.mk |
| K3 | rk3562 | BoardConfig-rk3562-kickpi-k3.mk |
| K3B | rk3562 | BoardConfig-rk3562-kickpi-k3b.mk |
| K8 | rk3588 | BoardConfig-rk3588-kickpi-k8.mk |
| K8C | rk3588 | BoardConfig-rk3588-kickpi-k8c.mk |
| K8D | rk3588s | BoardConfig-rk3588s-kickpi-k8d.mk |
| K11C | rk3566 | BoardConfig-rk3566-kickpi-k11c.mk |
| TX66 | rk3566 | BoardConfig-rk3566-kickpi-tx66.mk |

K1 配置示例：

```
./build.sh lunch
will lunch sdk

You're building on Linux
Lunch menu...pick a combo:

1. rk356x
2. rk3588
3. rk3562
Which would you like? [0]: 1

You're building on Linux
Lunch menu...pick a combo:

1. BoardConfig-rk3566-kickpi-tx66.mk
2. BoardConfig-rk3568-kickpi-k1.mk
3. BoardConfig-rk3568-kickpi-k1b.mk
4. BoardConfig.mk
Which would you like? [0]: 2
switching to board: /home/work/rockchip/rk-android13.0/device/rockchip/rk356x/BoardConfig-rk3568-kickpi-k1.mk

```

2. 编译完整镜像：

```
./build.sh -AUCKu

```

## 单独编译

先执行 `./build.sh lunch` 选择配置后，可按需单独编译：

| 编译目标 | 命令 |
|---|---|
| 多屏识别镜像 | ./build.sh -UCKAum |
| U-Boot | ./build.sh -Uu |
| Android | ./build.sh -Au |
| Kernel | ./build.sh -CKu |
| 配置 Kernel defconfig | ./build.sh -M |

Tip

编译多屏识别镜像后，一套固件可自动适配不同显示屏。

## 常见问题

### 代码位置变化导致路径错误、Android 编译失败

先清除数据，然后重新编译：

```
source build/envsetup.sh
lunch rk3568_t-userdebug
make clean -j32

```

### 编译空间不足

默认编译线程数为 `-j32`，可通过 `-J` 参数降低线程数，例如修改为 1：

```
./build.sh -AUCKu -J1

```
