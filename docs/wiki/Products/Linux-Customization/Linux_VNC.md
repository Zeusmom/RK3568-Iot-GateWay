> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_VNC/

# VNC 远程控制

# VNC 远程控制

VNC（Virtual Network Computing）是一种基于 RFB 协议的图形桌面共享系统，可通过网络远程查看和操作开发板桌面。

Note

本文方法适用于运行 X11 桌面会话的 Debian / Ubuntu 系统。Wayland 会话不支持 x11vnc 直接共享桌面。

VNC 通信默认未加密，建议仅在可信局域网中使用，不要直接暴露到公网。

## 一、主板端配置 VNC 服务器

### 1. 安装软件

```
sudo apt update
sudo apt install x11-utils x11vnc -y

```

### 2. 设置 VNC 密码

```
x11vnc -storepasswd

```

操作示例：

```
Enter VNC password:
Verify password:
Write password to /home/kickpi/.vnc/passwd? [y]/n y
Password written to: /home/kickpi/.vnc/passwd

```

Note

密码文件默认保存在当前用户的 `~/.vnc/passwd`。以下命令以 `kickpi` 用户为例，实际用户名和路径请按设备环境替换。

### 3. 启动 VNC 服务器

先确认当前用户已登录桌面会话，然后进入设备终端执行：

```
export DISPLAY=:0
x11vnc -display :0 \
  -auth /home/kickpi/.Xauthority \
  -rfbport 5900 \
  -rfbauth /home/kickpi/.vnc/passwd

```

Tip

如果希望客户端断开后 VNC 服务继续运行，可在命令末尾增加 `-forever`。如无法连接，请确认防火墙已放行 TCP 5900 端口，并确认设备与电脑位于可互通的网络。

## 二、Windows 连接 VNC

### 使用 MobaXterm

1. 下载 [MobaXterm](https://pan.baidu.com/s/1_OnQ2-piI4UJU9r56OllrA?pwd=hghp)，点击菜单中的 `Session` 新建会话。
2. 选择会话类型为 `VNC`。
3. 输入开发板 IP 地址。
4. 输入端口号，默认 `5900`。
5. 点击 `OK` 启动会话。

![image-20250421141430650](../../assets/Products_Linux-Customization_Linux_VNC/image-20250421141430650.png)

6. 输入前面设置的 VNC 密码，点击 `OK`。

![image-20250422152029118](../../assets/Products_Linux-Customization_Linux_VNC/image-20250422152029118.png)
