> 来源: https://doc.kickpi.cn/Products/Extended-Operations/DeviceIdentification/

# 设备识别

# 设备识别

Note

适用于搭载T113或A133平台的开发板使用。

## Chip ID 识别

Chip id 为芯片原厂出厂时烧录的id，第三方无法自定义烧录，可以作为设备识别使用。

```
# cat /sys/class/sunxi_info/sys_info
sunxi_platform    : sun50iw10
sunxi_secure      : normal
sunxi_chipid      : 544014001c00481400c713305486251d
sunxi_serial      : 5486251d00c7133000001c0000000000
sunxi_chiptype    : 00001400
sunxi_batchno     : 0x18550006
console:/sys/class/sunxi_info #

```

## SN 识别

1. SN可通过[DragonSN](https://pan.baidu.com/s/1LKakCN7Su3wl3b4hFIVMFQ?pwd=yz9z)自定义烧录，按照图示步骤进行操作。

![burn_sn](../../assets/Products_Extended-Operations_DeviceIdentification/burn_sn.gif)

2. 烧录成功后，关闭软件，再将主板重新上电，否则将重新进入烧录状态；烧录完成后，可通过挂载private分区读取烧录的内容；挂载private分区，只有被DragonSN工具烧录过后 private 才会被格式化为vfat，才能被挂载。

Note

private分区对应设备：

K5C----/dev/block/mmcblk0p12

K4B----/dev/mmcblk0p6

```
mkdir /mnt/tmp/
mount -t vfat /dev/block/mmcblk0p12 /mnt/tmp/

ls -al /mnt/tmp/ULI/factory/
total 2
drwxr-xr-x 2 root root 512 Jan  1  1980 .
drwxr-xr-x 3 root root 512 Jan  1  1980 ..
-rwxr-xr-x 1 root root  12 Jan  1  1980 SIGN.txt
-rwxr-xr-x 1 root root  12 Jan  1  1980 SN.txt

cat /mnt/tmp/ULI/factory/SIGN.txt
testtest

```
