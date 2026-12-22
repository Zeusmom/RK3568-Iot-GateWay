> 来源: https://doc.kickpi.cn/Products/Peripherals-and-Interfaces/UART/

# UART

# UART

本章节介绍 UART 串口的硬件连接、DTS 配置、命令行测试，以及 RS485 / RS232 转换模块的接线方法。

Note

表格中 UART X4 代表主板扩展引脚至多可配置 4 路 UART。

Rockchip 平台 UART 基于 16550A 串口标准，扩展引脚 UART 信息如下

| 主板 | SOC | 平台 | 扩展引脚 |
|---|---|---|---|
| K1 | RK3568 | Rockchip | UART X4 |
| K1B | RK3568 | Rockchip | UART X2 |
| K3 | RK3562 | Rockchip | UART X3 |
| K7 | RK3576 | Rockchip | UART X5 |
| K7C | RK3576 | Rockchip | UART X4 |
| K8 | RK3588 | Rockchip | UART X5 |
| K11C | RK3566 | Rockchip | UART X3 |

Allwinner 平台 UART 兼容 16550 UART，扩展引脚 UART 信息如下：

| 主板 | SOC | 平台 | 扩展引脚 |
|---|---|---|---|
| K2B | H618 | Allwinner | UART X2 |
| K2C | H618 | Allwinner | UART X2 |
| K4B | T113 | Allwinner | UART X3 |
| K5C | A133 | Allwinner | UART X1 |
| K9 | T527 | Allwinner | UART X2 |
| K10B | A733 | Allwinner | UART X2 |

## 相关术语介绍

| 术语 | 说明 |
|---|---|
| UART | Universal Asynchronous Receiver/Transmitter |
| Console | 控制台，Linux 内核中用于输出调试信息的 TTY 设备 |
| TTY | TeleType/TeleTypewriters ，原指电传打字机，现在泛指和计算机串行端口连接的终端设备。TTY 设备还包括虚拟控制台，串口以及伪终端设备 |
| /dev/ttyS | 普通串口设备名称 |
| /dev/ttySA | Allwinner 平台串口名称 |
| /dev/ttyUSB | USB 转串口设备 |

## 硬件连接

UART 通信至少需要 3 根线即可工作（全双工通信）：

- TXD（Transmit Data）：发送数据端，设备通过此线向外发送数据。

- RXD（Receive Data）：接收数据端，设备通过此线接收外部数据。

- GND（Ground）：地线，用于保证两个设备的电平参考一致（共地）。

两个设备之间的 UART 需要交叉连接 RX TX，GND 直连，VCC 直连（可选）。

![uart_connect](../../assets/Products_Peripherals-and-Interfaces_UART/uart_connect.png)

## DTS 配置

使能 UART 设备 0 为例，dts 中添加以下节点：

```
&uart0 {
    status = "okay";
}

```

## 驱动路径

Rockchip 平台 UART 使用 8250 串口驱动：

```
drivers/tty/serial/8250/8250_core.c
drivers/tty/serial/8250/8250_dw.c
drivers/tty/serial/8250/8250_dma.c
drivers/tty/serial/8250/8250_port.c
drivers/tty/serial/8250/8250_early.c

```

Allwinner 平台 UART 使用专属串口驱动：

```
longan/kernel/linux-4.9/drivers/tty/serial/sunxi-uart.c
longan/kernel/linux-4.9/drivers/tty/serial/serial_core.c

```

## stty 测试

主板配置 UART 设备 5，输入输出波特率为 115200 ，8 位数据位：

```
stty -F /dev/ttyS5 ispeed 115200 ospeed 115200 cs8

```

向 UART 设备 5 发送数据 kickpi ：

```
echo "kickpi" > /dev/ttyS5

```

抓取 UART 设备 5 接收到的数据：

```
cat /dev/ttyS5

```

## 硬件使用示例

以 K7 主板为例，介绍如何连接开发板 UART 引脚。

1. 查看主板扩展引脚图以及实际物理位置。

Note

由图可知 K7 配备五路 UART 和一路 DEBUG UART，UART8 位于引脚 17 和引脚 19。

DEBUG UART 仅用于 DEBUG 调试，不用于其他功能。

![image-20251110162807174](../../assets/Products_Peripherals-and-Interfaces_UART/image-20251110162807174.png)

2. 查看扩展引脚电压图，可知 UART8 的电源域为 1.8V。

![image-20251110162913710](../../assets/Products_Peripherals-and-Interfaces_UART/image-20251110162913710.png)

3. 连接相同电源域的设备。

Warning

UART 连接，TX RX 电源域必须一致！

4. UART8 电源域为 1.8V，使用两块开发板 UART8 进行连接，RX 和 TX 交叉连接，GND 直连。

![image-20251110164209245](../../assets/Products_Peripherals-and-Interfaces_UART/image-20251110164209245.png)

## RS485转换模块

RS485通信使用芯片 UART，本章节介绍 UART 转 RS485模块接线（建议从KICKPI官方购买此模块）。

接线方式

RS485模块 VCC 可以使用 3.3V/5V 供电。

Warning

RS485 模块只能在3.3V电平的 UART 口使用。

Note

4PIN端连接开发板UART口接线方式为（上下对应）：

主板： RX     TX    GND  VCC

模块：RXD  TXD  GND   VCC

3PIN端连接RS485设备，接线方式为（上下对应）：

模块：          A     GND    B

RS485 设备： A     GND    B

![image-20250324143115205](../../assets/Products_Peripherals-and-Interfaces_UART/image-20250324143115205.png)

## RS232转换模块

RS232通信使用芯片UART，本章节介绍UART 转 RS232模块接线（建议从KICKPI官方购买此模块）。

接线方式

RS232模块VCC可以使用3.3V/5V 供电。

Warning

RS232模块只能在3.3V电平的UART使用。

Note

4PIN端连接开发板UART，接线方式为（上下对应）：

主板： TX     RX    GND  VCC

模块：RXD  TXD  GND   VCC

3PIN端连接RS232设备，接线方式为（上下对应）：

模块：          RXD    GND      TXD

RS232 设备： TXD    GND      RXD

![image-20250324142614631](../../assets/Products_Peripherals-and-Interfaces_UART/image-20250324142614631.png)

## USB 转 UART 模块适配

由于各厂商 USB 转 UART 模块的设备 ID 各不相同，内核默认并未集成所有型号的驱动支持。

适配步骤

1. 接入 USB 转 UART 模块，查看新增的 USB `PID` 及 `VID`

```
$ lsusb
Bus 003 Device 001: ID 1a86:7523

```

2. 内核添加对应设备 PID 及 VID。各芯片内核路径如下：

| 芯片 | 内核路径 |
|---|---|
| A133 | kernel/linux-4.9/drivers/usb/serial/option.c |
| H618 | longan/kernel/linux-5.4/drivers/usb/serial/option.c |
| T113 | kernel/linux-5.4/drivers/usb/serial/option.c |
| T527 | kernel/linux-5.15/drivers/usb/serial/option.c |
| RK356x (Linux 5.10) | kernel/drivers/usb/serial/option.c |
| RK356x/RK3588 (Linux 6.1) | kernel-6.1/drivers/usb/serial/option.c |
| RK3576 (Linux 6.1) | kernel/drivers/usb/serial/option.c |

以 RK356x Linux 5.10 为例，打开 `kernel/drivers/usb/serial/option.c`，在 `option_ids[]` 末尾的终止条目上方添加：

```
--- a/kernel/drivers/usb/serial/option.c
+++ b/kernel/drivers/usb/serial/option.c
@@ -2210,6 +2210,7 @@ static const struct usb_device_id option_ids[] = {
         { USB_DEVICE_AND_INTERFACE_INFO(OPPO_VENDOR_ID, OPPO_PRODUCT_R11, 0xff, 0xff, 0x30) },
         { USB_DEVICE_AND_INTERFACE_INFO(SIERRA_VENDOR_ID, SIERRA_PRODUCT_EM9191, 0xff, 0xff, 0x30) },
         { USB_DEVICE_AND_INTERFACE_INFO(SIERRA_VENDOR_ID, SIERRA_PRODUCT_EM9191, 0xff, 0, 0) },
+        { USB_DEVICE(0x1a86, 0x7523) }, /* 1a86:7523 QinHeng Electronics HL-340 USB-serial adapter */
         { } /* Terminating entry */
 };

```

其他芯片操作完全一致——根据上表找到对应路径的 `option.c`，搜索 `/* Terminating entry */` 定位数组末尾，在它上方插入即可。不同内核版本 `option_ids[]` 长度不同，但添加位置始终是终止条目之前。

3. 重新编译内核并烧录系统，接入 USB 转 UART 模块后，通过新增的 tty 设备进行串口通信。

```
$ ls /dev/tty*

```
