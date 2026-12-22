> 来源: https://doc.kickpi.cn/Products/Peripherals-and-Interfaces/GPIO/

# GPIO

# GPIO

## 概述

GPIO（General Purpose I/O，通用输入输出端口）是 MCU/CPU 的可控制引脚，核心支持高低电平输入检测与输出。

Note

表格中 `GPIO X10` 代表主板扩展引脚至多可配置 10 路 GPIO。

## 平台支持

### Rockchip

| 主板 | SOC | 平台 | 扩展引脚 |
|---|---|---|---|
| K1 | RK3568 | Rockchip | GPIO X25 |
| K1 MINI | RK3568 | Rockchip | GPIO X26 |
| K1B | RK3568 | Rockchip | GPIO X12 |
| K3 | RK3562 | Rockchip | GPIO X9 |
| K3B | RK3562 | Rockchip | GPIO X12 |
| K7 | RK3576 | Rockchip | GPIO X22 |
| K7C | RK3576 | Rockchip | GPIO X23 |
| K7S | RK3576 | Rockchip | / |
| K8 | RK3588 | Rockchip | GPIO X22 |
| K8D | RK3588S2 | Rockchip | GPIO X25 |
| K11C | RK3566 | Rockchip | GPIO X19 |

### Allwinner

| 主板 | SOC | 平台 | Kernel | 扩展引脚 |
|---|---|---|---|---|
| K2B | H618 | Allwinner | 5.4 | GPIO X10 |
| K2C | H618 | Allwinner | 5.4 | GPIO X15 |
| K4B | T113 | Allwinner | 5.4 | GPIO X22 |
| K5C | A133 | Allwinner | 4.9 | GPIO X17 |
| K9 | T527 | Allwinner | 5.15 | GPIO X18 |
| K10B | A733 | Allwinner | 5.15 | GPIO X19 |

## 引脚号计算

### Rockchip

Rockchip 平台引脚的 ID 由控制器（Bank）+ 端口（Port）+ 索引序号（Pin）组成，例如 `GPIO1_C4`。

Rockchip 平台引脚号 = (控制器 × 32) + (端口 × 8) + 索引序号。

其中端口 A=0、B=1、C=2、D=3。

例如 `GPIO1_C4`：第 1 组控制器，端口 C，索引 4，引脚号 = (1 × 32) + (2 × 8) + 4 = 52。

### Allwinner

Allwinner 平台引脚的 ID 由控制器端口（Port）+ 索引序号（Pin）组成，例如 `PH8`。

Allwinner 平台引脚号 = (控制器端口 × 32) + 索引序号。

例如 `PH8`：第 7 组控制器，索引 8，引脚号 = (7 × 32) + 8 = 232。

可通过命令在主板查看引脚号：

```
cat /d/pinctrl/pio/pins
cat /d/pinctrl/r_pio/pins

```

T527 平台的引脚号通过以下命令查看：

```
cat /sys/kernel/debug/pinctrl/2000000.pinctrl/pinmux-pins
cat /sys/kernel/debug/pinctrl/7022000.pinctrl/pinmux-pins

```

## 设备树 GPIO 配置

各平台设备树中 GPIO 配置语法不同，请根据实际平台查看。

### Rockchip

Rockchip 平台 dts 节点 `gpios` 配置如下：

```
gpios = ;

```

Note

`&gpio3`：引用 GPIO 控制器节点，Rockchip 常见控制器为 `&gpio0`~`&gpio7`。
`RK_PA4`：引脚标识宏，格式为 `RK_`，Bank 为 PA~PD 端口组。
`GPIO_ACTIVE_HIGH` / `GPIO_ACTIVE_LOW`：引脚极性配置。

### Allwinner Kernel 4.9

Allwinner 平台 Kernel 4.9 版本 dts 节点 `gpios` 配置如下：

```
gpios = ;
gpios = ;

```

Note

`&pio` / `&r_pio`：指定 PIO，属于 CPUS 的引脚使用 `&r_pio`。
`PH` / `PL`：指定 GPIO 的 Bank。
`0x8` / `0x4`：指定 Bank 中的引脚序号。
后续字段依次为复用类型、上下拉、驱动能力、输出电平（仅 output 有效）。

### Allwinner Kernel 5.4 / 5.15

Allwinner 平台 Kernel 5.4 / 5.15 版本 dts 节点 `gpios` 配置如下：

```
gpios = ;
gpios = ;

```

Note

`&pio` / `&r_pio`：引用 GPIO 控制器节点。
`PH` / `PL`：GPIO 端口（Bank）。
`8` / `4`：端口内引脚序号。
`GPIO_ACTIVE_HIGH` / `GPIO_ACTIVE_LOW`：引脚极性配置。

## LED 控制

### 设备树配置

`leds` 节点配置示例如下：

```
leds {
    compatible = "gpio-leds";
    gpio3a4: gpio3a4 {
        label = "gpio3a4";
        gpios = ; // 根据不同平台修改 gpios 配置
        default-state = "off";
    };
};

```

### sysfs 接口控制

Tip

`$gpio` 指列举的控制节点。

列举已注册的 GPIO 控制节点：

```
ls /sys/class/leds/

```

控制 GPIO 输出电平状态：

| 操作目的 | 执行命令 | 说明 |
|---|---|---|
| 点亮 LED | echo 1 > /sys/class/leds/$gpio/brightness | 仅适用于 GPIO_ACTIVE_HIGH 配置 |
| 熄灭 LED | echo 0 > /sys/class/leds/$gpio/brightness | 仅适用于 GPIO_ACTIVE_HIGH 配置 |
| 点亮 LED（低电平有效） | echo 0 > /sys/class/leds/$gpio/brightness | 适用于 GPIO_ACTIVE_LOW 配置（电平反转） |
| 熄灭 LED（低电平有效） | echo 1 > /sys/class/leds/$gpio/brightness | 适用于 GPIO_ACTIVE_LOW 配置（电平反转） |

### 硬件使用示例（K7）

此处采用 K7 进行操作示例。

- GPIO3_A4 引脚

查看 K7 扩展引脚图可知引脚 32 为 GPIO3_A4。

![image-20251110143102413](../../assets/Products_Peripherals-and-Interfaces_GPIO/image-20251110143102413.png)

![image-20251110185100746](../../assets/Products_Peripherals-and-Interfaces_GPIO/image-20251110185100746.png)

查看控制节点，控制 GPIO3_A4 输出高电平，万用表测量引脚电压为 1.8V。

```
root@kickpi-k7:/home/kickpi# su kickpi
kickpi@kickpi-k7:~$ su root
Password:
root@kickpi-k7:/home/kickpi# ls /sys/class/leds/
4g_pwr  fan  gpio0a5  gpio3a4  gpio3b0  gpio3d0  gpio4b0  mmc0::  sd_pwr  work
root@kickpi-k7:/home/kickpi# echo 1 >  /sys/class/leds/gpio3a4/brightness

```

## 空闲引脚控制

当 GPIO 未经任何使用时，可通过 `/sys/class/gpio` 进行控制，用作输入/输出。

### 确认引脚未被占用

Tip

GPIO 引脚号请参考「引脚号计算」。

首先确认对应 GPIO 未被注册，`/sys/class/gpio/export` 只能导入未注册的 GPIO。

```
cat /sys/kernel/debug/pinctrl/pinctrl-rockchip-pinctrl/pinmux-pins

```

Note

未注册示例：`pin 100 (gpio1-24): (MUX UNCLAIMED) (GPIO UNCLAIMED)`

### 导出并控制引脚

通过 `/sys/class/gpio/export` 注册 100 并进行控制：

```
echo 100 > /sys/class/gpio/export

```

查看是否生成：

```
ls /sys/class/gpio/
# export  gpio100  gpiochip0  gpiochip352  unexport

```

注册后的节点内容：

```
ls /sys/class/gpio/gpio100
# active_low  device  direction  edge  power  subsystem  uevent  value

```

设置 GPIO 模式：

Note

`in`：输入；`out`：输出。

```
echo in > /sys/class/gpio/gpio100/direction
echo out > /sys/class/gpio/gpio100/direction

```

读取及控制电平：

Note

`0`：低电平；`1`：高电平。

```
cat /sys/class/gpio/gpio100/value
echo 1 > /sys/class/gpio/gpio100/value
echo 0 > /sys/class/gpio/gpio100/value

```

## WiringKP

### 命令说明

| 主板 | 主控 | 平台 |
|---|---|---|
| K2B/K2C | H618 | Allwinner |

WiringKP 基于 [WiringPi](https://github.com/WiringPi/WiringPi) 修改，适用于 K2B/K2C 平台的引脚控制工具。

```
# 获取所有引脚状态
gpio readall

# 读取引脚电平
gpio read

# 设置引脚工作模式
gpio mode
# mode 支持：out / in / up / down / pwm

# 设置引脚输出电平
gpio write

```

PWM 相关命令：

| 命令 | 说明 |
|---|---|
| gpio pwmr   | 设置 ARR（自动重装载值） |
| gpio pwm   | 设置 CCR（捕获比较值） |
| gpio pwmc   | 设置分频系数 |
| gpio pwmTone   | 直接设置频率（Hz） |

### 使用示例

获取所有引脚状态：

```
gpio readall

```

设置 PH5 为输出模式，输出高电平：

Note

PC 引脚输出电压 1.8V，PH 引脚输出电压 3.3V。

```
gpio mode 0 out         # 设置输出模式
gpio write 0 1          # 输出高电平
gpio read 0             # 确认输出
# 1

```

设置 PH5 为输入模式：

```
gpio mode 0 in          # 设置输入模式
gpio mode 0 down        # 设置下拉（up=上拉）
gpio read 0
# 0

```

## 安全注意事项

- 接线前请核对引脚定义，避免接错、接反。

- 扩展引脚电压为 3.3V / 1.8V，严禁 5V 直接接入。

- 主板带电操作时，避免表笔或线缆同时触碰相邻针脚造成短路。

## 常见问题

- 量到电压与预期不符：检查写入值、表笔方向及 GND 是否接对。

- 命令报错：使用 `ls /sys/class/leds` 确认引脚名称是否正确。

- 无法导出引脚：确认该 GPIO 未被注册，详见「空闲引脚控制」。

- 修改后不生效：确认设备树中引脚未被占用或已正确复用。
