> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Key_Custom/

# 按键定制

# 按键定制

本文介绍如何取消 Linux 系统默认按键功能，以及在应用中监听按键事件。

## 一、取消按键默认功能

Linux 系统按键功能由 `systemd-logind` 处理。修改配置文件即可取消或自定义电源键、休眠键等按键行为。

1. 编辑配置文件：

```
sudo nano /etc/systemd/logind.conf

```

2. 取消注释并修改以下配置：

```
HandlePowerKey=ignore
HandleSuspendKey=ignore
HandleHibernateKey=ignore
HandleLidSwitch=ignore

```

3. 重启服务使配置生效：

```
sudo systemctl restart systemd-logind

```

Note

- 桌面版：`USER_KEY` 默认打开注销界面，可在桌面设置中另行取消。

- 服务器版：`USER_BUTTON` 默认关机，可通过上述配置忽略按键事件。

## 二、监听按键事件

取消默认功能后，应用可通过 Linux input 事件设备读取按键上报。

1. 查看输入设备，确认按键对应的 `eventX`：

```
cat /proc/bus/input/devices

```

2. 监听按键事件。以下示例监听 `/dev/input/event1`，请根据实际设备修改：

```
sudo hexdump /dev/input/event1

```

操作示例输出：

```
0000000 6ba5 691e 0000 0000 15d7 0003 0000 0000
0000010 0001 0074 0001 0000 6ba5 691e 0000 0000
0000020 15d7 0003 0000 0000 0000 0000 0000 0000
...

```

Note

`/dev/input/eventX` 的编号可能随内核和设备树变化，重启后请重新通过 `/proc/bus/input/devices` 确认。应用读取事件时通常需要 root 权限或加入 `input` 用户组。
