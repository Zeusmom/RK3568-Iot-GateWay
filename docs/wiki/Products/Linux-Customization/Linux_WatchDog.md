> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_WatchDog/

# 看门狗（Watchdog）配置与测试

# 看门狗（Watchdog）配置与测试

本文介绍 Linux 系统看门狗的查看、开启、喂狗、关闭和基础测试方法。

Note

不同平台的看门狗驱动和默认超时时间可能不同。本文以 16 秒超时为例，请以设备实际 sysfs 信息为准。

## 一、查看设备与超时时间

1. 检查设备节点：

```
ls -l /dev/watchdog*

```

2. 查看驱动名称和当前超时时间：

```
cat /sys/class/watchdog/watchdog0/identity
cat /sys/class/watchdog/watchdog0/timeout

```

如果系统不存在 `/dev/watchdog`，说明当前镜像未启用看门狗驱动，需要先在设备树或内核配置中开启。

## 二、开启看门狗与喂狗

向 `/dev/watchdog` 写入除大写 `V` 外的任意内容即可启动看门狗。启动后必须在超时时间内再次写入（喂狗），否则系统会自动复位。

```
sudo sh -c 'echo A > /dev/watchdog'

```

需要持续喂狗时，可循环执行：

```
while true; do
    sudo sh -c 'echo A > /dev/watchdog'
    sleep 5
done

```

## 三、关闭看门狗

如果驱动支持 magic close（未配置 `CONFIG_WATCHDOG_NOWAYOUT`），写入大写 `V` 即可关闭看门狗：

```
sudo sh -c 'echo V > /dev/watchdog'

```

Warning

如果内核配置了 `CONFIG_WATCHDOG_NOWAYOUT=y`，写入 `V` 也无法停止看门狗，系统仍会在超时后复位。

## 四、测试方法

1. 复位测试：开启看门狗后停止喂狗，等待超时时间（例如 16 秒），确认系统自动重启。
2. 喂狗测试：开启看门狗后按固定间隔循环喂狗，确认系统能够持续正常运行。
3. 关闭测试：在支持 magic close 的平台上写入 `V`，确认看门狗已停止。

Warning

测试前请保存重要数据，并确认设备可重新上电或重新烧录。

## 五、常见问题

### 找不到 `/dev/watchdog`

检查内核是否开启 Watchdog 驱动、设备树是否启用对应控制器。不同平台可能使用 `watchdog0` 或 `watchdog1`，可通过 `cat /sys/class/watchdog/watchdog*/identity` 确认。

### 写入 `V` 后仍会重启

确认内核是否启用了 `CONFIG_WATCHDOG_NOWAYOUT`，或驱动是否支持 magic close。如果配置了 nowayout，则无法通过写入 `V` 关闭看门狗。
