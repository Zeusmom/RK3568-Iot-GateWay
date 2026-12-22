> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/

# 系统备份与固件打包

# 系统备份与固件打包

本文介绍 Linux 系统的文件系统导出、整机备份、定制固件打包，以及 Rockchip 固件的解包和重新打包方法。

Tip

根文件系统定制、分区配置和 Ubuntu 文件系统修改见 [根文件系统与分区定制](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs_Customization/)。

| SDK | 适配主板 | Buildroot | Debian | Ubuntu |
|---|---|---|---|---|
| rk356x_linux | K1 / K1B / K1MINI / K3 / K3B / K8 / K8D / K11C | - | Debian11 | Ubuntu20.04 |
| rk-linux6.1 | K1MINI / K3B / K8D / K11C | - | Debian12 | Ubuntu24.04 |
| rk3576-linux | K7 / K7C / K7S-K7F | - | Debian12 | Ubuntu24.04 |
| a733-linux | K10B | - | Debian11 | - |
| a133-linux | K5C | - | - | - |
| t113-linux | K4B | buildroot2019 | - | Ubuntu20.04 |
| t527-linux | K9 | - | Debian11 | - |

## 文件系统备份

### 导出文件系统

使用 `ff_export_rootfs` 工具将根文件系统导出为镜像：

```
# 确认工具存在
ls /usr/bin/ff_export_rootfs

```

Note

FAT32 单文件不能超过 4G，U 盘建议格式化为 ext4 或 exFAT。以下命令假设 U 盘已挂载到 `/mnt/usb`。

```
sudo chmod +x /usr/bin/ff_export_rootfs
sudo ff_export_rootfs /mnt/usb -t ext4

```

导出成功时输出类似：

```
Export rootfs to /mnt/usb/rootfs.img Success

```

确认镜像格式：

```
file /mnt/usb/rootfs.img

```

输出示例：

```
Linux rev 1.0 ext4 filesystem data ...

```

### 制作定制固件镜像

在主板系统上完成定制（安装软件、修改配置等）后，可按以下方式将文件系统打包为可烧录固件。

#### 方式一：固件解包替换（Rockchip，无需 SDK 编译）

Note

适用场景：已有编译好的原始固件，仅需替换 rootfs，无需重新编译。

工具：`Linux_Pack_Firmware`（SDK 内置）。

1. 参考[导出文件系统](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/#1)，导出并获取 `rootfs.img`。
2. 从 SDK 中获取打包工具：

```
# Linux SDK 路径
rk356x-linux/tools/linux/Linux_Pack_Firmware
rk-linux6.1/tools/linux/Linux_Pack_Firmware
rk3576-linux/tools/linux/Linux_Pack_Firmware

# Android SDK 路径
rk-android13.0/RKTools/linux/Linux_Pack_Firmware

```

3. 参考下方 [固件解包与打包](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/#Pack)，解包原始固件，得到 `output/` 目录。
4. 替换 rootfs：

```
cp /path/to/rootfs.img Linux_Pack_Firmware/rockdev/output/rootfs.img

```

5. 运行对应芯片的打包脚本：

| 芯片 / 主板 | 打包脚本 |
|---|---|
| RK3562 / K3B | ./rk356x-mkupdate.sh |
| RK3566 / K11C | ./rk356x-mkupdate.sh |
| RK3568 / K1 / K1B / K1MINI | ./rk356x-mkupdate.sh |
| RK3576 / K7 / K7C / K7S | ./rk3576-mkupdate.sh |
| RK3588 / K8 | ./rk3588-mkupdate.sh |
| RK3588S2 / K8D | ./rk3588-mkupdate.sh |

6. 打包产物 `rockdev/update.img` 即为可烧录固件。

#### 方式二：固件解包替换（Allwinner，无需 SDK 编译）

Note

适用场景：已有编译好的固件 `.img`，无需 SDK 编译环境。

工具：下载 [Allwinner_Pack_Firmware](https://pan.baidu.com/s/1vQOUWS2rcik4k6vA_V-aQA?pwd=w8gc)（包含 `unpack.sh` 和 `repack.sh`）。

```
# 1. 解包固件
cd Allwinner_Pack_Firmware
./unpack.sh firmware.img
# 输出目录：firmware.img.dump/（包含 rootfs.fex、boot.fex、image.cfg 等）

# 2. 替换 rootfs
cp /path/to/exported/rootfs.img firmware.img.dump/rootfs.fex

# 3. 重新打包
./repack.sh firmware.img.dump/ output.img

```

Note

`repack.sh` 需要 Allwinner SDK 中的 `dragon` 打包程序，脚本会自动搜索 SDK 路径。如果找不到，需手动将 `tina/tools/pack/pctools/linux/eDragonEx/` 下的 `dragon`、`*.dll`、`FileAddSum` 复制到解包目录。

#### 方式三：SDK 内替换打包（Allwinner，无需额外工具）

Tip

适用场景：已有 SDK 编译环境且已执行过一次 `./build.sh`。

AW SDK 编译后的中间文件会保留在 `out/` 下，无需解包即可直接替换 rootfs 并重新打包。

1. 参考[导出文件系统](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/#1)导出 `rootfs.img`。
2. 替换 rootfs 中间产物：

| SDK | rootfs 路径 | 说明 |
|---|---|---|
| a733-linux | out/a733/kickpi-k10b/debian/rootfs.ext4 | pack_out/rootfs.fex 为其符号链接 |
| t527-linux | out/ 下对应 debian/rootfs.ext4 | 结构相同 |

3. 仅执行打包：

```
./build.sh pack

```

4. 固件位于 `out/` 目录下。

完整操作示例（a733-linux K10B）：

```
./build.sh                           # 1) 首次编译
cp custom-rootfs.img out/a733/kickpi-k10b/debian/rootfs.ext4  # 2) 替换 rootfs
./build.sh pack                      # 3) 仅打包
# 固件示例：out/a733_linux_kickpi-k10b_uart0.img

```

Note

a133-linux、t113-linux 可能不支持 `./build.sh pack`，请以实际 SDK 为准。可使用方式二作为替代。

## 系统整体备份

### 导出系统至 SD 卡

dd 方式

Note

硬件要求：SD 卡写入速度建议不低于 Class 10。

```
# 查看块设备
lsblk

```

输出示例：

```
mmcblk0      179:0    0  7.2G  0 disk        # eMMC（系统盘）
mmcblk1      179:48   0 58.6G  0 disk        # SD 卡

```

Warning

以下操作会清空 SD 卡数据。请确认 `/dev/mmcblk1` 是目标 SD 卡，不要误选系统盘 `/dev/mmcblk0`。

```
# 卸载分区并格式化 SD 卡
sudo umount /dev/mmcblk1p1
sudo mkfs.ext4 /dev/mmcblk1

# 整盘拷贝（约 10~25 分钟，镜像大小等于整盘容量）
sudo dd if=/dev/mmcblk0 of=/dev/mmcblk1 bs=4M status=progress conv=fsync

```

nand-sata-install 方式

```
sudo nand-sata-install 2 1

```

### 导出系统镜像至 U 盘

将部署好应用的 eMMC 系统导出为可量产的系统镜像：

1. 使用 SD 卡启动系统，并插入 U 盘。
2. 确认 eMMC 所属块设备：

```
lsblk

```

![image-20261107101807865](../../assets/Products_Linux-Customization_Linux_Rootfs/image-20261107101807865.png)

3. 运行导出脚本：

```
export_img.sh /dev/mmcblk2 /mnt/usb/output.img

```

生成的 `output.img` 可用于直接烧录。

## 固件解包与打包

Note

Rockchip 固件支持解包和重新打包。

### 工具获取

1. [点击下载工具](https://pan.baidu.com/s/1UcYoh6_3msC7m7FM2KDgVQ?pwd=v2mu)，或从 SDK 中查找。
2. SDK 中工具路径：

```
# Linux SDK
rk356x-linux/tools/linux/Linux_Pack_Firmware

# Android SDK
rk-android13.0/RKTools/linux/Linux_Pack_Firmware

```

### 解包

1. 将 `Linux_Pack_Firmware` 放到虚拟机工作目录中：

```
ls Linux_Pack_Firmware/

```

输出示例：

```
rockdev

```

2. 将需要解包的固件放入 `rockdev` 目录，并重命名为 `update.img`：

```
cd Linux_Pack_Firmware/rockdev
mv update-rk3568-kickpi-k1-linux-debian--20250403-150845.img update.img

```

3. 运行解包脚本：

```
./unpack.sh

```

4. 查看解包结果：

```
ls output/

```

输出示例：

```
Image  MiniLoaderAll.bin  package-file  parameter.txt

```

### 打包

Tip

修改解包出的镜像后，可重新打包。

1. 将文件拷贝到 rockdev 对应路径，并删除之前用于解包的 `update.img`：

```
cp -rf output/* ./
mv parameter.txt Image/
mv MiniLoaderAll.bin Image/
rm update.img

```

2. 修改 `package-file`，使文件路径与文件实际放置路径一致：

```
# NAME  PATH
package-file    package-file
parameter       Image/parameter.txt
bootloader      Image/MiniLoaderAll.bin
uboot           Image/uboot.img
misc            Image/misc.img
boot            Image/boot.img
recovery        Image/recovery.img
backup          RESERVED
rootfs          Image/rootfs.img

```

3. 运行对应芯片的打包脚本：

| 芯片 | 打包脚本 |
|---|---|
| RK3562 / RK3566 / RK3568 | ./rk356x-mkupdate.sh |
| RK3576 | ./rk3576-mkupdate.sh |
| RK3588 / RK3588S2 | ./rk3588-mkupdate.sh |

例如 RK3568：

```
./rk356x-mkupdate.sh

```

4. 打包完成的镜像位于 `rockdev` 目录下：

```
ls update.img

```

## 相关文档

- [根文件系统与分区定制](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs_Customization/)

- [Linux 系统基础配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Common/)
