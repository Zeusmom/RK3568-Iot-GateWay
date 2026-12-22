> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Remote_Access/

# 文件共享与远程访问

# 文件共享与远程访问

本文介绍 Linux 系统的 Samba 共享、NFS 共享、SSH 登录和 SCP 文件传输配置。

## Samba 共享

Tip

请先确认系统用户已经存在；以下示例以 `kickpi` 用户和 `/home/kickpi` 目录为例，使用其他账号时请替换路径和用户名。

```
# 1. 安装
sudo apt install samba samba-common

# 2. 设置目录权限
sudo chmod 755 /home/kickpi/

# 3. 添加 Samba 用户
sudo smbpasswd -a

# 4. 编辑配置
sudo vim /etc/samba/smb.conf

```

在文件末尾追加：

```
[kickpi]
    comment = kickpi
    path = /home/kickpi
    public = yes
    writable = yes
    workgroup = kickpi

```

Warning

`public = yes` 允许匿名访问，`writable = yes` 允许写入。生产环境建议删除 `public = yes`，并通过 `valid users = ` 限制访问账号，仅在可信局域网内开启共享。

```
# 5. 重启服务
sudo systemctl restart smbd

```

Tip

Windows 访问：`\\\kickpi`

## NFS 共享

### 环境安装

```
sudo apt install nfs-kernel-server rpcbind nfs-common

```

### 服务端

```
# 配置共享目录
mkdir -p /home/kickpi/nfs_share
chmod 775 /home/kickpi/nfs_share

sudo vim /etc/exports

```

添加以下内容：

```
/home/kickpi/nfs_share 192.168.1.0/24(rw,sync,no_subtree_check)

```

Warning

以上示例仅允许 `192.168.1.0/24` 网段访问共享目录。请将网段修改为实际局域网网段或指定客户端 IP，不要在公网或不可信网络中放开写入权限。

```
# 启动服务
sudo systemctl restart nfs-kernel-server

# 查看当前服务器共享目录
showmount -e localhost

```

### 客户端

```
# 查看服务端共享列表
showmount -e

# 挂载
mkdir nfs_tmp
sudo mount -t nfs :/home/kickpi/nfs_share nfs_tmp/

# 验证
ls nfs_tmp/

```

## SSH 配置

### SSH 连接

```
ssh @

```

### 启用 root 登录

Warning

允许 root 密码登录会降低设备安全性。建议优先使用普通用户配合 `sudo`，或使用 SSH 公钥登录；仅在可信内网调试时开启 root 登录。

#### 方式一（传统）

```
sudo vim /etc/ssh/sshd_config           # 添加 PermitRootLogin yes
sudo systemctl restart ssh

```

#### 方式二（推荐：升级不覆盖）

```
echo "PermitRootLogin yes" | sudo tee /etc/ssh/sshd_config.d/root.conf
sudo systemctl restart ssh

```

SDK 中预置此配置的路径：

```
debian/overlay/etc/ssh/sshd_config.d/root.conf

```

### 清理旧密钥

目标 Linux 主机重装系统或重置 SSH 后，密钥指纹会发生变化。如果 Windows 本地仍保存旧密钥，连接时会被拒绝。执行以下命令清理：

```
ssh-keygen -R

```

## SCP 文件传输

```
scp  @:

```

### 示例

```
scp ./1.wav linaro@192.168.77.165:/home/linaro/Desktop/

```

| 参数 | 含义 |
|---|---|
| $local_path | 本地文件路径 |
| $username | 主板用户名 |
| $ip | 主板 IP |
| $target_path | 目标路径 |

## 常见问题

### Q：修改用户名后自动登录异常

Note

以下操作涉及 LightDM、SLiM 和串口自动登录配置。不同系统使用的登录管理器不同，请根据实际系统跳过不存在的文件。

```
# 1. 修改 hostname
sudo hostnamectl set-hostname

# 2. 更新自动登录配置
/etc/lightdm/lightdm.conf
/etc/pam.d/lightdm-autologin
/lib/systemd/system/serial-getty@.service

# 3. 修改用户名
sudo usermod -l

# 4. 迁移 home 目录
sudo mv /home/ /home/
sudo usermod -d /home/ -m

# 5. 清理图形缓存
sudo rm -f /home//.Xauthority
sudo rm -rf /var/run/slim/*
sudo rm -rf /var/lib/slim/

# 6. 重新配置 slim
sudo pam-auth-update

```

## 相关文档

- [系统基础配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Common/)

- [网络与 WiFi 热点](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Network/)

- [4G/5G 配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_4G_5G/)
