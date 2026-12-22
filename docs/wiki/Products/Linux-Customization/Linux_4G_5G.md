> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_4G_5G/

# 4G/5G 模块配置

# 4G/5G 模块配置

开发板支持通过 USB 接口或板载 MiniPCIe 接口连接 4G/5G 模块。各主板支持的板载 MiniPCIe 模块如下：

| 主板 | 主控 | 平台 | 板载 MiniPCIe 接口 |
|---|---|---|---|
| K1 | RK3568 | Rockchip | EC20、EC200M |
| K1B | RK3568 | Rockchip | / |
| K1MINI | RK3568 | Rockchip | / |
| K2B | H618 | Allwinner | / |
| K2C | H618 | Allwinner | EC20、EC200M |
| K3 | RK3562 | Rockchip | EC20、EC200M |
| K3B | RK3562 | Rockchip | / |
| K4B | T113 | Allwinner | EC20、EC200M |
| K5C | A133 | Allwinner | EC20、EC200M |
| K7 | RK3576 | Rockchip | EC20、EC200M、RG200U |
| K7C | RK3576 | Rockchip | EC20、EC200M |
| K7S | RK3576 | Rockchip | EC20、EC200M |
| K8 | RK3588 | Rockchip | EC20、EC200M、RG200U |
| K8D | RK3588S2 | Rockchip | / |
| K9 | T527 | Allwinner | EC20 |
| K10B | A733 | Allwinner | / |
| K11C | RK3566 | Rockchip | / |

Note

表中 `/` 表示该主板没有板载 MiniPCIe 接口，但仍可通过 USB 接口外接 4G/5G 模块。未列出的型号请以实际硬件和接口丝印为准。

## 一、硬件安装

以 K7 的 MiniPCIe 接口为例：

Warning

请在断电状态下安装或拆卸网络模块。SIM 卡支持热插拔。

![image-20260526145001152](../../assets/Products_Linux-Customization_Linux_4G_5G/image-20260526145001152.png)

![image-20260526145105133](../../assets/Products_Linux-Customization_Linux_4G_5G/image-20260526145105133.png)

## 二、自动拨号脚本

系统开机时会自动检测 4G/5G 模块并执行拨号配置。

Tip

开机默认只尝试拨号一次。如果信号较差或通信异常导致拨号失败，可手动再次运行拨号脚本。

启动配置脚本位于 `/usr/bin/hardware-optimization`：

```
cat /usr/bin/hardware-optimization

```

脚本中的 4G 配置部分如下：

```
4g_config() {
    wait_time=30
    for((i=1;i> $LOG_FILE
            /usr/bin/4G_dialing.sh
            break;
        else
            echo "$i: 4g /dev/ttyUSB2 does not exist or is not a character device." >> $LOG_FILE
            sleep 1
        fi
    done
}

```

拨号脚本位于 `/usr/bin/4G_dialing.sh`，当前已适配 RG200U、EC200 和 EC20：

```
cat /usr/bin/4G_dialing.sh

```

```
#!/bin/bash
DIRECTORY="/dev/serial/by-id"
Serial_port=""
counter=0
FORCE_CONFIG=0

Switching_mode() {
    PRODUCT_NAME=$(cat "$device_dir/product")
    MANUFACTURER=$(cat "$device_dir/manufacturer")
    SERIAL_NUMBER=$(cat "$device_dir/serial")

    if [ "$SERIAL_NUMBER" == "" ]; then
        Serial="usb-${MANUFACTURER}_${PRODUCT_NAME}"
    else
        Serial="usb-${MANUFACTURER}_${PRODUCT_NAME}_$SERIAL_NUMBER"
    fi

    for file in $(ls "$DIRECTORY" | grep "$Serial" | sort); do
        if [ "$counter" -eq 2 ]; then
            Serial_port=$file
            break
        fi
        counter=$((counter + 1))
    done
}

for device_dir in /sys/bus/usb/devices/*; do
    if [ -e "$device_dir/idProduct" ]; then
        product_id=$(cat "$device_dir/idProduct")

        # EC200: 6002 / 6001 / 6005
        if [ "$product_id" = "6002" ] || [ "$product_id" = "6001" ] || [ "$product_id" = "6005" ]; then
            for interface in ${device_dir}/*/net/*; do
                name=$(basename $interface)
            done
            if [ ! -e "/sys/class/net/$name" ]; then
                Switching_mode "$device_dir"
                if [ -e $DIRECTORY/$Serial_port ]; then
                    echo -e "AT+QCFG=\"usbnet\",1" >$DIRECTORY/$Serial_port
                    sleep 1
                    /usr/bin/quectel-CM >>/tmp/4G.log 2>&1 &
                fi
            fi
        fi

        # EC20: 0125
        if [ "$product_id" = "0125" ]; then
            for interface in ${device_dir}/*/net/*; do
                name=$(basename $interface)
            done
            if [ ! -e "/sys/class/net/$name" ]; then
                Switching_mode "$device_dir"
                if [ -e $DIRECTORY/$Serial_port ]; then
                    echo -e "AT+QCFG=\"usbnet\",0" >$DIRECTORY/$Serial_port
                    sleep 1
                    /usr/bin/quectel-CM >>/tmp/4G.log 2>&1 &
                fi
            fi
        fi

        # RG200U: 0900
        if [ "$product_id" = "0900" ]; then
            RG200U_config "$device_dir"
        fi
    fi
done

```

Note

不同系统镜像的脚本内容可能略有差异，请以板端实际文件为准。普通使用无需修改脚本。

## 三、网络测试

### 1. 检查模块是否识别成功

查看启动日志：

```
cat /tmp/kickpi-hardware.log

```

输出示例：

```
1: 4g /dev/ttyUSB2 does not exist or is not a character device.
2: 4g /dev/ttyUSB2 does not exist or is not a character device.
...
24: 4g /dev/ttyUSB2 does not exist or is not a character device.
25: 4g /dev/ttyUSB2 exists and is a character device.

```

Tip

出现 `4g /dev/ttyUSB2 exists and is a character device.` 表示模块已被系统识别。

也可以直接检查 `/dev/ttyUSB2` 是否存在：

```
ls /dev/ttyUSB*

```

输出示例：

```
/dev/ttyUSB0  /dev/ttyUSB1  /dev/ttyUSB2  /dev/ttyUSB3  /dev/ttyUSB4

```

### 2. 检查拨号是否成功

```
ifconfig

```

拨号成功后，会看到以 `enx*` 开头的设备名称（`*` 为可变后缀），例如：

```
enxca7f24fb0e94: flags=4163  mtu 1500
        inet 10.138.192.102  netmask 255.255.255.0  broadcast 10.138.192.255
        inet6 fe80::583f:ed51:782d:318d  prefixlen 64  scopeid 0x20
        ether ca:7f:24:fb:0e:94  txqueuelen 1000  (Ethernet)
        RX packets 181  bytes 15185 (14.8 KiB)
        RX errors 0  dropped 0  overruns 0  frame 0
        TX packets 194  bytes 17394 (16.9 KiB)
        TX errors 0  dropped 0  overruns 0  carrier 0  collisions 0

```

如果没有看到 `enx*` 接口，可手动重新拨号：

```
sudo /usr/bin/4G_dialing.sh
tail -f /tmp/4G.log

```

### 3. Ping 网络测试

指定 `enx*` 设备进行网络测试：

```
ping www.baidu.com -I enxca7f24fb0e94

```

输出示例：

```
PING www.wshifen.com (103.235.46.115) from 10.138.192.102 enxca7f24fb0e94: 56(84) bytes of data.
64 bytes from 103.235.46.115 (103.235.46.115): icmp_seq=1 ttl=45 time=1094 ms
64 bytes from 103.235.46.115 (103.235.46.115): icmp_seq=2 ttl=45 time=3924 ms
64 bytes from 103.235.46.115 (103.235.46.115): icmp_seq=3 ttl=45 time=1870 ms

```

## 四、定制拨号功能

主板默认使用官方 `quectel-CM` 工具拨号。如需定制拨号流程，可下载 [移远官方 Linux 软件](https://github.com/quectel-open-source/Quectel_QConnectManager_Linux) 进行修改。

```
git clone https://github.com/quectel-open-source/Quectel_QConnectManager_Linux.git
cd Quectel_QConnectManager_Linux
make

```
