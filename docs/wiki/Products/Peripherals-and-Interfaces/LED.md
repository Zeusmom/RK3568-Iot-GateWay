> 来源: https://doc.kickpi.cn/Products/Peripherals-and-Interfaces/LED/

# LED 与红外遥控

# LED 与红外遥控

## LED 状态

开发板 LED 默认触发模式为 `heartbeat`（心跳），内核接管控制，无法通过命令手动开关。

如需命令控制，先将触发模式改为 `none`，再通过 `brightness` 控制亮灭：

```
# 关闭心跳模式，释放手动控制权
echo none > /sys/class/leds/sys_led/trigger

# 点亮
echo 1 > /sys/class/leds/sys_led/brightness

# 熄灭
echo 0 > /sys/class/leds/sys_led/brightness

```

恢复心跳模式：`echo heartbeat > /sys/class/leds/sys_led/trigger`

## 红外遥控

### Android 系统

直接使用 KICKPI 遥控器操作主界面即可，无需额外配置。

### Ubuntu 系统

```
# 1. 查看红外输入设备
cat /proc/bus/input/devices

# 2. 监听按键事件（device 编号以实际为准）
hexdump /dev/input/event0

```

操作示例：

![image-20250412151436282](../../assets/Products_Peripherals-and-Interfaces_LED/image-20250412151436282.png)
