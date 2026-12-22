> 来源: https://doc.kickpi.cn/Products/Beginner-Guide/KICKPI-K1MINI/

# KICKPI-K1 MINI 使用手册

# KICKPI-K1 MINI 使用手册

## 产品概述

K1 MINI 是一款基于瑞芯微 RK3568 的高性能 AIoT 主板与开发板。RK3568 搭载四核 ARM Cortex-A55 CPU（主频 2.0GHz），集成 1 TOPS 算力 NPU 与 Mali-G52 GPU，支持 4K 显示输出；具有丰富的显示接口（HDMI 4096×2304@60Hz、双路 MIPI-DSI 1920×1080@60Hz、LVDS 1280×720@60Hz、双路 LVDS 1920×1080@60Hz），MIPI-CSI 摄像头输入（最高 800 万像素）；高速通信接口（双千兆以太网、USB3.0 HOST、USB2.0 HOST、USB2.0 Type-C OTG、双频 Wi-Fi 6/蓝牙 5.4、M.2 SSD）；工业互联接口（40Pin 扩展排针，GPIO×26、UART×5、CAN×2、PWM×10、I2C、SPI、I2S、PDM、ADC）；支持 DC 12V 供电，板载 2GB/4GB 内存与 16GB/32GB/64GB eMMC，出厂预装 Android 13 / Debian 11 / Ubuntu 20.04 多系统。普遍适用于边缘 AI 计算、智慧显示、智能网关、工业自动化终端等产品。应用可覆盖边缘计算、人工智能、工业自动化、智能物联网、智慧零售、智慧医疗、智慧教育、商业显示等行业。

![rk3568基本信息](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/rk3568bd.png)

## 产品外观

### 接口功能

![image-20261028152426379](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028152426379.png)

### 尺寸图

![image-20261028152517963](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028152517963.png)

## 技术参数

### 硬件参数

| 类型 | 主要参数 | 类型 | 主要参数 |
|---|---|---|---|
| SoC | Rockchip RK3568B2 | USB OTG | USB2.0 TYPE-C |
| CPU | ARM A55 X4，2.0 GHz | HDMI OUT | X1 / 4096x2304@60Hz |
| GPU | Mali G52 2EE | MIPI DSI LCD | X2 / 1920x1080@60Hz |
| NPU | RKNN 1TOPS | Single LVDS LCD | X2 / 1280x720@60Hz |
| DDR | 2GB / 4GB | Dual LVDS LCD | X1 / 1920x1080@60Hz |
| EMMC | 16GB / 32GB | MIPI CSI CAMERA | OV5647（支持型号）FPC0.5 22Pin 4LANE X1 |
| PCB 尺寸 | 141mm*80mm | 耳机 | 仅音频输出 |
| 电源供电 | DC 12V | WIFI/蓝牙 | VS6621SR80 |
| LED 指示灯 | Power LED 电源指示灯 Work LED 工作指示灯 | 移动网络 | 4G Quecte EC200A PH2.04G Quecte EC200M PH2.0 |
| 调试串口 | PH2.54 3Pin | 以太网 | 1000M X2 |
| 散热风扇 | MX1.25 2Pin 5V | TF Card | 支持 |
| RTC | MX1.25 2Pin | M.2 SSD Disk | 支持 |
| USB HOST | USB2.0 TYPE-A X1 USB3.0 TYPE-A X1 | 系统 | • Android 13/14 • Debian 11 / 12• Ubuntu 20.04 / 24.04• OpenHarmony6.1 |
| 按键 | • RESET KEY 复位按键 • POWER KEY 电源按键• RECOVERY KEY 恢复按键 • MASKROM KEY 烧录按键 | 显示屏支持 | • MIPI 5' 720X1280 V1 • MIPI 8' 800X1280 V1 • MIPI 10' 800X1280 V2 • LVDS 7' 1024X600 • LVDS 32' 1920X1080 |
| 扩展引脚 | • GPIO X26 • UART X5 • SPI X1 • PWM X10 • ADC X1 • I2C X2 • PDM X3 • I2S X1 • CAN X2 |  |  |

### 工作环境

| 参数 | 数值 |
|---|---|
| 工作温度 | 0℃ ~ 80℃ |
| 工作电压 | 12V |
| 功耗（裸板） | 2.4W |

## 接口定义

### 电源接口

K1 MINI 支持 DC 12V 直流供电（外径 5.5mm × 内径 2.1mm），可单独使用此接口对主板进行供电。

主板已安装系统时，上电后电源指示灯（绿色）常亮、工作指示灯（蓝色）闪烁为正常现象；若工作指示灯熄灭而电源指示灯仍常亮，表示系统运行异常，请先点按主板 `POWER` 按键重启，仍无法恢复时请参考镜像烧录章节重新烧录系统。

| 供电方式 | 接口规格 | 电气参数 | 使用说明 |
|---|---|---|---|
| DC 12V | 外径 5.5mm × 内径 2.1mm | 12V / 2A（2A为基准值，不建议低于此值） | 可单独使用此接口对主板进行供电。 |

电源接线示意图

![image-20261028155752397](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028155752397.png)

### 扩展引脚 40Pin

K1 MINI 板载一路 2×20Pin 扩展排针（间距 2.54mm），引出 GPIO、UART、SPI、PWM、ADC、I2C、PDM、I2S、CAN 等多功能复用引脚。 “*” 标记为引脚默认配置功能。

1. 40Pin 引脚定义功能图版

![image-20261028160204394](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028160204394.png)

2. 40Pin 引脚定义表格版

| ![image-20261028172016728](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028172016728.png) |
|---|
| 引脚定义 |
| 定义 | 序号 | 序号 | 定义 |
| VCC_3V3 | 1 | 2 | VCC_5V0 |
| CAN1_RX_M0 / UART3_RX_M0 / *I2C3_SDA_M0 / GPIO1_A0 | 3 | 4 | VCC_5V0 |
| CAN1_TX_M0 / UART3_TX_M0 / *I2C3_SCL_M0 / GPIO1_A1 | 5 | 6 | GND |
| PDM_CLK1_M0 / *GPIO1_A4 | 7 | 8 | GPIO3_B7 / PWM12_M0 / *UART3_TX_M1 |
| GND | 9 | 10 | GPIO3_C0 / PWM13_M0 / *UART3_RX_M1 |
| PDM_SDI3_M0 / *GPIO1_B0 | 11 | 12 | GPIO0_C2 / *PWM3_IR |
| PDM_SDI2_M0 / *GPIO1_B1 | 13 | 14 | GND |
| PDM_SDI1_M0 / *GPIO1_B2 | 15 | 16 | GPIO3_C4 / *UART7_TX_M1 / PWM14_M0 |
| VCC_3V3 | 17 | 18 | GPIO3_C5 / *UART7_RX_M1 / PWM15_IR_M0 |
| CAN1_TX_M1 / PWM15_IR_M1 / *SPI3_MOSI_M1 / I2S3_SCLK_M1 / GPIO4_C3 | 19 | 20 | GND |
| UART9_TX_M1 / PWM12_M1 / *SPI3_MISO_M1 / I2S3_SDO_M1 / GPIO4_C5 | 21 | 22 | GPIO4_B4 / CAN2_RX_M0 / *I2C2_SDA_M1 |
| CAN1_RX_M1 / PWM14_M1 / *SPI3_CLK_M1 / I2S3_MCLK_M1 / GPIO4_C2 | 23 | 24 | GPIO4_B5 / CAN2_TX_M0 / *I2C2_SCL_M1 |
| UART9_RX_M1 / SPI3_CS0_M1 / I2S3_SDI_M1 / *GPIO4_C6 | 25 | 26 | GPIO0_C0 / *UART0_RX / PWM1_M0 |
| I2S3_LRCK_M1 / *GPIO4_C4 | 27 | 28 | GPIO0_C1 / *UART0_TX / PWM2_M0 |
| *GPIO3_B5 | 29 | 30 | GND |
| PWM8_M0 / *UART4_RX_M1 / GPIO3_B1 | 31 | 32 | *GPIO3_B6 / PWM11_IR_M0 |
| PWM9_M0 / *UART4_TX_M1 / GPIO3_B2 | 33 | 34 | GND |
| *DEBUG_UART2_RX | 35 | 36 | *GPIO1_D0 |
| *DEBUG_UART2_TX | 37 | 38 | *GPIO1_D4 |
| GND | 39 | 40 | *SARADC_VIN3 |

### 调试串口

K1MINI 支持调试串口（DEBUG UART，间距 2.54mm），通过 40Pin 扩展排针的 Pin 35 / Pin 37 / Pin 39 引出。调试串口使用请阅读[串口/ ADB / SSH（点击跳转）](https://doc.kickpi.cn/Products/System-Login/System-Login/)文档。

| ![image-20261028173252737](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028173252737.png) |
|---|
| 引脚定义 |
| 序号 | 定义 |
| 35 | DEBUG_UART0_RX(发送) |
| 37 | DEBUG_UART0_TX(接收) |
| 39 | GND |

2. 安装示意图

串口调试线安装示意图

线序说明

红色：VCC（无需连接）；绿色：TX（发送）；白色：RX（接收）；黑色：GND（接地）。若在 MobaXterm 中无法获取串口输出，只需调换绿色与白色接线后重试即可。

![调试串口线](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/_____.jpg)

![image-20261028173639909](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028173639909.png)

### HDMI 接口

K1 MINI 配备一路 HDMI 输出接口，最高支持 4096×2304@60Hz 视频输出，适合超高清大屏显示场景。

![image-20261029112821546](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029112821546.png)

### MIPI/LVDS LCD 接口

K1 MINI 标配两路 MIPI LCD、两路 LVDS LCD 显示接口（30Pin FPC 座，间距 0.5mm）；MIPI 显示屏最高支持 1920×1080 分辨率，LVDS 显示屏最高支持 1280×720 分辨率。

1. 接口信号定义

| ![image-20261028183811915](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028183811915.png) |
|---|
| 引脚定义 |
| 序号 | 定义 | 序号 | 定义 |
| 1 | 5V0 | 16 | D3P |
| 2 | 5V0 | 17 | D3N |
| 3 | 5V0 | 18 | GND |
| 4 | GND | 19 | D2P |
| 5 | TP_RST | 20 | D2N |
| 6 | TP_INT | 21 | GND |
| 7 | TP_I2C_SDA | 22 | CLKP / AUXP |
| 8 | TP_I2C_SCL | 23 | CLKN / AUXN |
| 9 | LCD_PWREN | 24 | GND |
| 10 | LCD_ID | 25 | D1P |
| 11 | LCD_RST | 26 | D1N |
| 12 | VCC3V3_LCD | 27 | GND |
| 13 | LCD_TE | 28 | D0P |
| 14 | LCD_PWM_BL | 29 | D0N |
| 15GND | 30 | GND |

2. 接线示意图

FPC 排线使用须知（必看）

KICKPI 官方所售开发板搭载的 FPC 接口通常为翻盖或上拉式接口，在实际操作中，请勿将 FPC 排线直接插入，需先将翻盖或上拉式接口打开，将 FPC 排线金手指（即带有金属亮片的一面）与主板 FPC 接口 Pin 脚相贴，确认安装方向正确后，合上接口。

正面背面

![image](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/K1_MINI_MIPI____.jpg)

![image](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/K1_MINI_LVDS____.jpg)

### DUAL LVDS LCD 接口

K1 MINI 板载一路 Dual LVDS 接口（2×15Pin 排针，间距 2.0mm），由两组单路 LVDS 合并组成，支持最高 1920×1080 分辨率显示输出。

1. 接口信号定义

| ![image-20261029152522028](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029152522028.png) |
|---|
| 引脚定义 |
| 序号 | 定义 | 序号 | 定义 |
| 1 | 5V0 | 16 | CLKP_0 |
| 2 | 5V0 | 17 | D3N_0 |
| 3 | 5V0 | 18 | D3P_0 |
| 4 | GND | 19 | D0N_1 |
| 5 | GND | 20 | D0P_1 |
| 6 | GND | 21 | D1N_1 |
| 7 | D0N_0 | 22 | D1P_1 |
| 8 | D0P_0 | 23 | D2N_1 |
| 9 | D1N_0 | 24 | D2P_1 |
| 10 | D1P_0 | 25 | GND |
| 11 | D2N_0 | 26 | GND |
| 12 | D2P_0 | 27 | CLKN_1 |
| 13 | GND | 28 | CLKP_1 |
| 14 | GND | 29 | D3N_1 |
| 15 | CLKN_0 | 30 | D3P_1 |

### DUAL LVDS 背光调光接口

K1 MINI 提供一路 6Pin 显示屏供电/背光接口，集成 12V 供电、背光 PWM 调光与使能控制。

| ![image-20261029095738317](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029095738317.png) |
|---|
| 引脚定义 |
| 序号 | 定义 | 序号 | 定义 |
| 1 | GND | 2 | GND |
| 3 | LCD_PWREN_H(屏供电/背光使能) | 4 | LCD0_BL_PWM4(背光亮度 PWM 调光) |
| 5 | VCC12V_DCIN(12V供电) | 6 | VCC12V_DCIN(12V供电) |

### DUAL LVDS 供电切换/背光

K1MINI 板载一路 LVDS 屏供电切换接口（2×3Pin 排针，间距 2.0mm），用于给 LVDS 显示屏供电。该接口引出三路可选供电电压，客户可根据所接 LVDS 屏幕的实际供电要求，选择 12V、3.3V 或 5V 其中一路为屏幕供电，并配合 LVDS_ON 使能信号使用，无需外接独立电源。

| ![image-20261029103502261](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029103502261.png) |
|---|
| 引脚定义 |
| 序号 | 定义 | 序号 | 定义 |
| 1 | VCC12V_DCIN | 2 | LVDS_ON |
| 3 | VCC3V3_SYS | 4 | LVDS_ON |
| 5 | VCC5V0_SYS | 6 | LVDS_ON |

### MIPI 摄像头接口

K1 MINI 搭载一路 4-Lane MIPI CSI 摄像头接口（22Pin FPC 座，间距 0.5mm），兼容 KICKPI 官方售卖的OV5647摄像模组，支持通道拆分，可切换为 2-Lane 工作模式，最多外接两路 MIPI CSI 摄像头。基于 RK3568 主控，芯片内置高性能 ISP，最大支持 800 万像素图像采集。

1. 接口信号定义

| ![image-20261029105647691](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029105647691.png) |
|---|
| 引脚定义 |
| 序号 | 定义 | 序号 | 定义 |
| 1 | 3.3V | 12 | D2N |
| 2 | SDA | 13 | GND3 |
| 3 | SCL | 14 | CLKP |
| 4 | GND | 15 | CLKN |
| 5 | IR-CUT | 16 | GND4 |
| 6 | GPIO-H | 17 | D1P |
| 7 | GND1 | 18 | D1N |
| 8 | D3P | 19 | GND5 |
| 9 | D3N | 20 | D0P |
| 10 | GND2 | 21 | D0N |
| 11 | D2P | 22 | GND6 |

2. 接线示意图

FPC 排线使用须知（必看）

KICKPI 官方所售开发板搭载的 FPC 接口通常为翻盖或上拉式接口，在实际操作中，请勿将 FPC 排线直接插入，需先将翻盖或上拉式接口打开，将 FPC 排线金手指（即带有金属亮片的一面）与主板 FPC 接口 Pin 脚相贴，确认安装方向正确后，合上接口。

![image-20261029105428990](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029105428990.png)

### 以太网接口

K1 MINI 配备两路千兆以太网接口，支持 10/100/1000M 自适应，有线双通道，稳定低延迟。

![image-20261029112733786](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029112733786.png)

### USB 接口

K1 MINI 搭载 1 路 `USB3.0 Type-A` HOST 接口（蓝色）、1 路 `USB2.0 Type-A` HOST 接口和 1 路 `USB2.0 Type-C` OTG 接口。

- USB3.0 Type-A ×1：可外接 U 盘、USB 摄像头、键鼠等高速外设。

- USB2.0 Type-A ×1：可外接 U 盘、键鼠等外设。

- USB2.0 Type-C OTG ×1：支持 OTG 数据传输与镜像烧录。

| 接口类型 | 最大输出 |
|---|---|
| USB3.0 | 5V / 1A |
| USB2.0 | 5V / 0.5A |

![image-20261121162510664](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261121162510664.png)

### USB 4Pin

K1 MINI 板载 USB2.0 Host 端子（间距2.0mm 4Pin），独立引出 USB 数据与 5V 供电，可外接 U 盘、键盘鼠标、USB 摄像头等 USB 外设。

| ![image-20261029114051092](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029114051092.png) |
|---|
| 引脚定义 |
| 序号 | 定义 |
| 1 | 5V |
| 2 | DM |
| 3 | DP |
| 4 | GND |

### 4G 移动网络

K1 MINI 支持外接 PH2.0 4Pin 接口的 4G 模块；由于不同厂家模块的线序可能不一致，接线时请严格按引脚定义连接，避免接错导致损坏（图示为KICKPI 官方售卖的4G模块）。

![image-20261029175731359](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029175731359.png)

### WIFI / 蓝牙

K1 板载 WiFi/蓝牙二合一模块，支持 2.4G / 5G 双频 Wi-Fi 与蓝牙。

| 型号 | 接口 | 工作频率 | 总无线速率 | IEEE 802.11 | AP模式 | 蓝牙 |
|---|---|---|---|---|---|---|
| VS6621SR80 | SDIO | 2.4G/5GHz | 600Mbps | a/b/g/n/ac/ax | 支持 | BT5.4 |

### 耳机接口

K1 MINI 板载 4 段式耳机座，仅支持音频输出。

### 风扇接口

K1 MINI 提供一路 2Pin1.25 风扇接口，用于外接散热风扇。

| ![image-20261029143541639](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029143541639.png) |
|---|
| 引脚定义 |
| 序号 | 定义 |
| 1 | FAN_VCC（VCC5V0_SYS） |
| 2 | GND |

### RTC 电池接口

K1 MINI 板载 RTC 实时时钟电路，提供一路电池接口（间距1.25mm 2Pin），用于外接 3V 纽扣电池（如 CR1220）。系统断电后由电池持续为板载 RTC 供电，确保时间、日期不掉电丢失，重新上电后系统时间保持准确。

1. 接口信号定义

| ![image-20261121105415732](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261121105415732.png) |
|---|
| 引脚定义 |
| 序号 | 定义 |
| 1 | BAT+（电池正极） |
| 2 | BAT-（电池负极） |

### TF 卡接口

K1 MINI 板载 TF 卡座，支持 Micro SD 卡（TF Card），可用于系统烧录、数据存储与扩展。

### M.2 SSD 接口

K1 MINI 支持 M.2 SSD 固态硬盘扩展（M Key，PCIe2.0），可扩展高速存储，满足大容量数据存储需求。

### 实体按键

K1 MINI 板载 4 个实体按键：POWER（电源键）、RESET（复位键）、RECOVERY（恢复键）、MASKROM（烧录键）。

- RECOVERY：RECOVERY 按键由 U-boot 进行识别。无论 eMMC 中已安装何种操作系统，长按此按键并同时上电，设备将进入 loader 模式，配合瑞芯微烧录工具即可向 eMMC 烧录系统镜像。

- MASKROM：该按键用于向板载 eMMC 烧录系统镜像。长按此按键并同时上电，系统初始化程序会将设备切换至 MASKROM 模式，配合瑞芯微烧录工具即可向 eMMC 烧录镜像。MASKROM 模式会让 SoC 初始化程序判定 eMMC 为空白状态，即便 eMMC 中未写入 U-boot 或 U-boot 已损坏，均可实现该判定，为设备变砖后重新烧录提供途径。

- POWER：电源按键，用于开机 / 关机控制。

- RESET：复位按键，用于系统复位。

![image-20261029160405426](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261029160405426.png)

### LED 指示灯

| 配件名称 | 型号 | 规格资料 | 图片 |
|---|---|---|---|
| Type-C 5V电源适配器 | / | / | ![image-20261028134537150](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261028134537150.png) |
| 5寸MIPI屏 | F050008M01分辨率：720*1280 | [点击下载](https://pan.baidu.com/s/1yXrwmlFFsgCPDSx8HldKsw?pwd=a4v4) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 7寸LVDS屏 | MX070IBC分辨率：600*1280 | [点击下载](https://pan.baidu.com/s/1B_Rn3rE8lMjv8G8xIAMepw?pwd=jwnt) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 8寸MIPI屏 | MX080B2140分辨率：800*1280 | [点击下载](https://pan.baidu.com/s/17J1Qp04e3iYnL2sl_nY3kg?pwd=varc) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 10寸MIPI屏 | MX101BA1340分辨率：800*1280 | [点击下载](https://pan.baidu.com/s/1Sh3yOgKiut-RFwKNdvdLRA?pwd=tawt) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| RTC 电池 | / | / | ![image-20261021171906794](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171906794.png) |
| 喇叭 | XHXDZ-3525-4Ω3W-2P1.25 | [点击下载](https://pan.baidu.com/s/1BqZ_iaR3Z5qNNCHnu7M_Aw?pwd=7crg) | ![image-20261021171724494](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171724494.png) |
| 调试串口线 | / | / | ![image-20261021171706257](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171706257.png) |

- 绿色 LED 为电源指示灯，连接电源适配器默认常亮。

- 蓝色 LED 为系统工作心跳灯，内核运行正常会持续闪烁。

## 系统使用

K1 MINI 支持 Android 13.0、Debian 11、Ubuntu 20.04 多系统，出厂默认搭载系统请以实际出货固件为准。在进行系统使用前，请参考上文接口定义中的电源接口和显示接口，安装好电源和对应显示器。

### 系统登录

首次启动Linux系统时，无需输入密码。但在后续使用中，例如系统休眠，关机或重启之后，会要求输入密码。

| 系统 | 用户名 | 密码 |
|---|---|---|
| Debian11/12 | linaro | linaro |
| Debian11/12 | root | root |
| Ubuntu20.04/24.04 | kickpi | kickpi |
| Ubuntu20.04/24.04 | root | root |

### WIFI / 蓝牙

此处仅展示在图形化界面如何连接 WiFi / 蓝牙。

KICKPI 开发板支持 Android、Debian、Ubuntu 以及 Armbian 系统。本章将介绍在上述不同系统环境下图形化界面连接 Wi‑Fi 和蓝牙的操作方法。

Note

本小节仅做简单演示，如需通过命令行等方式测试WiFi/蓝牙/移动网络（仅部分板卡支持移动网络），请移步至功能测试中网络测试章节。

Android 系统Debian 系统Ubuntu 系统

桌面下拉通知栏，打开蓝牙WiFi，长按进入连接界面。

![image-20260814101154196](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20260814101154196.png)

![image](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/Debian_WIFI_BT.png)

![image](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/Ubuntu_WIFI_BT__.png)

### 开机 / 关机 / 休眠

KICKPI 主板连接电源自动开机，连接电源状态下，可通过物理或软件上的方式进行关机。

物理关机：长按（10s）主板上搭载的Power按键进行关机，或者拔插电源线进行关机（不建议使用此方式，可能会造成数据丢失和主板损坏）

软件关机：在系统桌面中，找到对应窗口，然后选择 关机。

AndroidUbuntu

![image-20260814154434137](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20260814154434137.png)

功能说明：Lock Screen（锁屏）、Switch User（切换用户）、Suspend（休眠）、Shut Down（关机）、Log Out（注销）。

![image-20260814153312615](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20260814153312615.png)

## 支持配件

| 配件名称 | 型号 | 规格资料 | 图片 |
|---|---|---|---|
| DC 12V电源适配器 | / | / | ![image-20261021171639513](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171639513.png) |
| 5寸MIPI屏 | F050008M01分辨率：600*1024 | [点击下载](https://pan.baidu.com/s/1yXrwmlFFsgCPDSx8HldKsw?pwd=a4v4) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 7寸LVDS屏 | MX070IBC分辨率：600*1280 | [点击下载](https://pan.baidu.com/s/1B_Rn3rE8lMjv8G8xIAMepw?pwd=jwnt) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 8寸MIPI屏 | MX080B2140分辨率：800*1280 | [点击下载](https://pan.baidu.com/s/17J1Qp04e3iYnL2sl_nY3kg?pwd=varc) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 10寸MIPI屏 | MX101BA1340分辨率：800*1280 | [点击下载](https://pan.baidu.com/s/1Sh3yOgKiut-RFwKNdvdLRA?pwd=tawt) | ![image-20261021171040704](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171040704.png) |
| 摄像头 | OV5647 | [点击下载](https://pan.baidu.com/s/1yYnreG0Z_7f1xN-sIJRwEg?pwd=xijv) | ![image-20261021171935153](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171935153.png) |
| RTC 电池 | / | / | ![image-20261021171906794](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171906794.png) |
| 风扇 | / | / | ![image-20261021171746414](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171746414.png) |
| 调试串口线 | / | / | ![image-20261021171706257](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261021171706257.png) |
| 4G 模块(PH2.0) | 4G Quecte EC200A PH2.04G Quecte EC200M PH2.0 | [点击下载](https://pan.baidu.com/s/16qngpiYgoj82cETdI6sgrg?pwd=d348) | ![image-20261027140601916](../../assets/Products_Beginner-Guide_KICKPI-K1MINI/image-20261027140601916.png) |

## 使用事项

- 在组装过程中请注意不要带电操作接线等。

- 接触 PCBA 主板时必须佩戴静电手环（套）等静电防护工具。

- 外接设备在接入主板时，必须严格核对 PIN 定义，不能出现接错、接反等现象。

- 在安装固定过程中，避免结构原因而导致板卡变形等问题。

- 在安装 LCD 屏时，一定注意屏电压的选择，及电流的大小，注意第一脚的位置。

- 在安装 LCD 屏时，一定注意背光电压，电源是否在电源适配器的功率范围内。

- 在外接设备时，注意外设数据的电平匹配，电流的大小等问题。

- 串口安装时，注意连接的是什么类型的串口设备，TX、RX 的引脚是否接反。

- 整体功率的考虑，整个设备连接后，整体功率是多少，电源供给是否足够。
