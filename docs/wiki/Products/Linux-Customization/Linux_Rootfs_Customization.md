> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs_Customization/

# 根文件系统与分区定制

# 根文件系统与分区定制

本文介绍 Linux 根文件系统定制、分区配置以及 Ubuntu 文件系统的修改方法。

Tip

系统备份、文件系统导出和固件解包打包请参考 [系统备份与固件打包](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/)。

## 根文件系统定制

Note

img 或 tar.gz 格式的根文件系统定制，建议导出主板上的文件系统进行替换。

| SDK | Rootfs | Overlay |
|---|---|---|
| rk356x_linux | debian/linaro-rootfs.imgubuntu/ubuntu-rootfs.img | - |
| rk-linux6.1 | debian/mk-rootfs-bookworm.shubuntu/mk-rootfs-noble.sh | debian/overlayubuntu/overlay |
| rk3576-linux | debian/mk-rootfs-bookworm.shubuntu/mk-rootfs-ubuntu2404.sh | debian/overlayubuntu/overlay |
| t113-linux | device/config/rootfs_tar/ubuntu-armhf.tar.gz | device/config/rootfs_tar/install_libs/evb1_auto/ |
| a133-linux | device/config/rootfs_tar/rootfs_ubuntu_kickpi_k5_1604lts.tar.gz | overlay |
| t527-linux | debian/compressed_files/linaro-bullseye-xfce-arm64.tar.gz | debian/overlay |
| a733-linux | debian/compressed_files/linaro-bullseye-xfce-arm64.tar.gz | debian/overlay |

## 分区配置

### Allwinner 分区

| 主板 | SDK | 分区表 |
|---|---|---|
| K4B | t113-linux | device/config/chips/t113/configs/evb1_auto/buildroot/sys_partition.fexdevice/config/chips/t113/configs/evb1_auto/ubuntu/sys_partition.fex |
| K5C | a133-linux | device/config/chips/a133/configs/c3/android/sys_partition.fex |
| K9 | t527-linux | device/config/chips/t527/configs/demo_linux_aiot/debian/sys_partition.fex |
| K10B | a733-linux | device/config/chips/a733/configs/demo_aiot/debian/sys_partition.fex |

A133 分区示例：

```
# fdisk -l
/dev/mmcblk0p1    32M
/dev/mmcblk0p2    16M
/dev/mmcblk0p3    64M
/dev/mmcblk0p4     6G  (rootfs)
/dev/mmcblk0p5    16M
/dev/mmcblk0p6   1.1G (UDISK)

```

修改 rootfs 分区大小：

```
--- a/device/config/chips/a133/configs/default/sys_partition.fex
+++ b/device/config/chips/a133/configs/default/sys_partition.fex
@@ -53,7 +53,7 @@ size = 16384
 [partition]
     name         = rootfs
-    size         = 14931722
+    size         = 12582912
     downloadfile = "rootfs.fex"
     user_type    = 0x8000

```

### Rockchip 分区

可通过两种方式修改分区：

1. 完整镜像修改：参考 [系统备份与固件打包](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/#Pack)，修改 `parameter.txt` 后重新打包。
2. SDK 内修改：修改对应分区表文件后重新编译。

| 主板 | SDK | 芯片 | 分区表路径（相对于 SDK 根目录） |
|---|---|---|---|
| K1/K1B/K11C/K1MINI | rk356x-linux | RK3566/RK3568 | device/rockchip/.chips/rk3566_rk3568/parameter-buildroot-fit.txt |
| K3/K3B | rk356x-linux | RK3562 | device/rockchip/.chips/rk3562/parameter-buildroot-fit.txt |
| K8/K8D | rk356x-linux | RK3588 | device/rockchip/.chips/rk3588/parameter.txt |
| K1MINI/K11C | rk-linux6.1 | RK3566/RK3568 | device/rockchip/.chips/rk3566_rk3568/parameter-buildroot-fit.txt |
| K3B | rk-linux6.1 | RK3562 | device/rockchip/.chips/rk3562/parameter-buildroot-fit.txt |
| K8D | rk-linux6.1 | RK3588S2 | device/rockchip/.chips/rk3588/parameter.txt |
| K7/K7C/K7S | rk3576-linux | RK3576 | device/rockchip/.chips/rk3576/parameter.txt |

重新分区主要修改 `parameter.txt`。

操作示例：将剩余所有空间放至根文件系统分区：

```
mtdparts=:0x00002000@0x00004000(uboot),0x00002000@0x00006000(misc),0x00020000@0x00008000(boot),0x00040000@0x00028000(recovery),0x00010000@0x00068000(backup),-@0x00078000(rootfs:grow)

```

Note

文件分区规则：

分区大小：`0x01c00000 * 512 Byte / 1024 / 1024 / 1024 ≈ 14G`

分区起始地址：前一个分区起始地址 + 前一个分区大小。

最后一个分区格式为 `-@0x0xxxxx(xxx:grow)`，`-` 表示使用剩余所有空间自适应。

Linux 系统需要额外修改，注释掉 `oem userdata` 的自动挂载：

```
sudo mount -o loop rootfs.img rootfs
sudo vim rootfs/etc/fstab
sudo umount rootfs

```

## Ubuntu 文件系统修改

本操作仅适用于搭载 T113 平台的主板。编译前如需修改 Ubuntu 根文件系统（安装软件、替换配置等），提供 chroot 挂载修改（适合大量改动）和 overlay 覆盖替换（适合少量文件修改）两种方式。

### 方式一：chroot 挂载修改

通过在主机上模拟 ARM 环境，直接进入 Ubuntu 镜像进行修改。

1. 搭建构建环境，只需安装一次：

```
sudo apt-get install qemu-user-static

```

2. 备份原始镜像：

```
cp device/config/rootfs_tar/ubuntu-armhf.tar.gz device/config/rootfs_tar/ubuntu-armhf.tar.gz-backup

```

3. 解压镜像：

```
cd device/config/rootfs_tar/
mkdir rootfs_k4b
tar -zxf ubuntu-armhf.tar.gz -C rootfs_k4b

```

4. 挂载并进入 chroot 环境：

```
# 挂载
./ch-mount.sh -m rootfs_k4b

# 配置 DNS 和 QEMU 模拟器
sudo cp -b /etc/resolv.conf rootfs_k4b/etc/resolv.conf
sudo cp -b /usr/bin/qemu-arm-static rootfs_k4b/usr/bin/

# 进入 chroot
sudo chroot rootfs_k4b

```

5. 在 chroot 中修改：

```
export LC_ALL=C.UTF-8

# 配置 DNS
echo "nameserver 8.8.8.8" >> etc/resolv.conf
echo "nameserver 114.114.114.114" >> etc/resolv.conf

# 验证网络
ping www.baidu.com

# 更新软件源
apt-get update
apt-get upgrade

# 安装所需软件或修改文件
apt install

```

完成后退出 chroot：

```
exit

```

6. 取消挂载（必须先取消挂载，否则镜像会被损坏）：

```
./ch-mount.sh -u rootfs_k4b

```

7. 重新打包镜像：

```
rm -v ubuntu-armhf.tar.gz
cd rootfs_k4b/
sudo tar -zcf ../ubuntu-armhf.tar.gz .
cd ..
ls ubuntu-armhf.tar.gz   # 确认新镜像已生成

```

8. 重新编译，编译时会将新的 rootfs 打包进最终镜像：

```
./build.sh

```

### 方式二：overlay 覆盖替换

适合少量文件的快速替换，无需挂载和重新打包。将文件放入指定目录，编译时会自动覆盖到 rootfs 对应路径。

目标目录：

```
device/config/rootfs_tar/install_libs/evb1_auto/

```

示例：将 `test.sh` 放到根文件系统的 `/etc/test.sh`：

```
cp test.sh device/config/rootfs_tar/install_libs/evb1_auto/etc/test.sh

```

目录结构与目标 rootfs 一一对应。例如 `evb1_auto/usr/bin/myapp` 会被编译到 `/usr/bin/myapp`。

放置完成后直接编译：

```
./build.sh

```

## 相关文档

- [系统备份与固件打包](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Rootfs/)

- [系统基础配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Common/)
