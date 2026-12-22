> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Buildroot/

# Buildroot 系统定制

# Buildroot 系统定制

本文介绍 Buildroot 系统的基础定制方法。当前已适配的主板如下：

| 主板 | SoC | 平台 | 系统 |
|---|---|---|---|
| K4B | T113 | Allwinner | Buildroot |

## T113 平台

Note

请区分“板端操作”和“SDK 根目录操作”。修改源码后通常需要重新编译并打包镜像。

### 开机 LOGO

挂载 `/dev/mmcblk0p1`，替换其中的 `bootlogo.bmp` 文件。

### 开机自启动

#### 关闭开机自启动 Qt 程序

在开发板上删除或重命名启动脚本，使其不再以 `S` 开头：

```
ls /etc/init.d/S90deviceTest_QT
sudo mv /etc/init.d/S90deviceTest_QT /etc/init.d/D90deviceTest_QT

```

对应 SDK 源码路径（相对于 SDK 根目录）：

```
buildroot/config/buildroot/allwinner/system/busybox-init-base-files/etc/init.d/S90deviceTest_QT

```

#### 添加开机自启动程序

参考板端 `/etc/init.d/` 目录下现有脚本的格式编写启动脚本。

对应 SDK 源码目录：

```
buildroot/config/buildroot/allwinner/system/busybox-init-base-files/etc/init.d/

```

### 添加应用与构建工具

Buildroot 系统不支持使用 `apt` 安装软件，需要通过 SDK 的 Buildroot 配置添加或裁剪软件包。

#### 添加或裁剪 Buildroot 软件包

以下命令在 SDK 根目录执行：

```
./build.sh buildroot_menuconfig
# 在图形化界面中配置并保存退出
./build.sh buildroot_saveconfig
# 配置结果保存到 sun8iw20p1_t113_defconfig
./build.sh && ./build.sh pack

```

如果配置修改后未生效，执行以下清理步骤：

```
rm -rf out/t113/evb1_auto/buildroot/buildroot/target
find out/t113/evb1_auto/buildroot/buildroot -name ".stamp_target_installed" -delete
./build.sh lunch
./build.sh && ./build.sh pack

```

#### 添加用户应用或工具

方法一：修改 target 目录

编译完成后，将文件放入以下目录，再重新编译打包：

```
t113-linux/out/t113/evb1_auto/buildroot/buildroot/target

```

方法二：修改 skeleton 目录

将文件放入以下目录，再重新编译打包：

```
t113-linux/buildroot/buildroot-201902/system/skeleton

```

重新编译打包命令：

```
./build.sh && ./build.sh pack

```

如果修改未生效，执行上方“清理 target 和 stamp 文件”的步骤后重新编译。

### Buildroot Qt

#### 配置界面

在 SDK 根目录执行：

```
./build.sh buildroot_menuconfig

```

Buildroot 下 Qt5 配置路径如下：

```
Target packages
├── Libraries
│   └── Graphics
│       ├── libdrm
│       └── mesa3d
└── Graphic libraries and applications
    └── Qt5
        ├── qt5base
        ├── qt5charts
        ├── qt5declarative
        ├── qt5quickcontrols / qt5quickcontrols2
        └── qt5svg / qt5virtualkeyboard

```

保存配置：

```
./build.sh buildroot_saveconfig

```

#### 编译

重新编译后，`out` 目录下会生成 Qt5 库，可使用 `qmake` 编译 Qt 工程：

```
out/t113/evb1_auto/buildroot/buildroot/host/bin/qmake

```

#### 板端运行

运行 Qt 程序前设置环境变量：

```
export QT_QPA_PLATFORM=linuxfb:tty=/dev/fb0
export QT_QPA_FB_DISABLE_INPUT=1

```

#### 常见问题

1. 中文显示异常：系统缺少 `wqy-zenhei.ttc` 字体，可将字体文件放入 `/usr/share/fonts/`。
2. 在 Ubuntu 主机上可执行 `sudo apt install fonts-wqy-zenhei` 获取字体文件。
