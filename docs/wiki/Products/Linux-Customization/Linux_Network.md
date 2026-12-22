> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Network/

# 网络与 WiFi 热点配置

# 网络与 WiFi 热点配置

本文介绍 Linux 系统的静态 IP 配置和 WiFi 热点配置方法。

## 网络配置

### 常用 ifconfig 命令

```
ifconfig -a                                               # 查看所有接口
ifconfig eth0                                             # 查看指定接口
ifconfig eth0 192.168.1.101 netmask 255.255.255.0        # 设定 IP（临时）
ifconfig eth0 up                                          # 启用接口
ifconfig eth0 down                                        # 禁用接口
ifconfig eth0 hw ether 00:11:22:33:44:55                  # 设定 MAC（需先 down）

```

### 静态 IP 配置

Note

下面两种方法任选一种即可，不要同时配置，以免冲突。

#### 方法 A：Netplan（Debian 需安装，Ubuntu 通常已预装）

```
sudo apt update
sudo apt install -y netplan.io
sudo mkdir -p /etc/netplan

```

```
sudo tee /etc/netplan/01-static-ip.yaml

```
sudo netplan apply

```

Note

`renderer: networkd` 适用于使用 `systemd-networkd` 管理网络的系统。桌面版如果使用 NetworkManager，请将 `renderer` 改为 `NetworkManager`，或直接使用方法 B。

验证：

```
ip addr show eth0                                         # 查看 IP
ping -c 3 192.168.199.3                                   # 测试网关
ping -c 3 8.8.8.8                                         # 测试外网

```

恢复 DHCP：

```
sudo rm /etc/netplan/01-static-ip.yaml && sudo reboot

```

#### 方法 B：nmcli（NetworkManager）

```
nmcli con show    # 查看连接名（如 "Wired connection 1"）

```

```
nmcli con mod "Wired connection 1" \
  ipv4.method manual \
  ipv4.addresses 192.168.199.100/24 \
  ipv4.gateway 192.168.199.3 \
  ipv4.dns "8.8.8.8 8.8.4.4"

```

```
nmcli con down "Wired connection 1" && nmcli con up "Wired connection 1"

```

恢复 DHCP：

```
nmcli con mod "Wired connection 1" ipv4.method auto ipv4.addresses "" ipv4.gateway "" ipv4.dns ""
nmcli con down "Wired connection 1" && nmcli con up "Wired connection 1"

```

#### 参数参考

| 参数 | 示例值 | 说明 |
|---|---|---|
| IP 地址 | 192.168.199.100 | 按需修改 |
| 子网掩码 | 255.255.255.0（即 /24） | 按实际子网调整 |
| 网关 | 192.168.199.3 | 通过 ip route \| grep default 查询 |
| DNS | 8.8.8.8、8.8.4.4 | 可选 114.114.114.114 |

## WiFi 热点

### 检查 AP 模式支持

```
iw list | grep AP

```

输出包含 `AP` 或 `AP/VLAN` 表示硬件支持 AP 模式。

### 方案一：虚拟接口热点（不影响原 WiFi 连接）

```
# 1. 安装依赖
sudo apt-get install -y util-linux hostapd dnsmasq iptables iproute2 haveged make

# 2. 创建虚拟网卡（wlan0 → wlo2）
sudo iw dev wlan0 interface add wlo2 type __ap

# 3. 为虚拟网卡设置 MAC
sudo ip link set dev wlo2 address 22:33:44:55:66:00

# 4. 安装 create_ap
git clone https://github.com/oblique/create_ap
cd create_ap && sudo make install

# 5. 启动热点（-c 11 = 信道）
sudo create_ap -c 11 wlo2 wlan0 MySSID MyPassword

```

Note

重启后虚拟网卡会失效，需要重新创建。

遇到 `Device or resource busy` 时，先停止热点：

```
sudo create_ap --stop wlo2

```

### 方案二：物理接口热点（独占 WiFi 网卡）

```
# 1. 安装依赖 + create_ap
sudo apt-get install -y util-linux hostapd dnsmasq iptables iproute2 haveged make
git clone https://github.com/oblique/create_ap
cd create_ap && sudo make install

# 2. 修改防火墙，切换 iptables 兼容模式
sudo update-alternatives --set iptables /usr/sbin/iptables-legacy
sudo update-alternatives --set ip6tables /usr/sbin/ip6tables-legacy

# 3. 创建热点，共享 eth0 网络（后台运行）
sudo create_ap --no-virt wlan0 eth0 MyAccessPoint 12345678 &

# 4. 恢复 WiFi 节点
sudo create_ap --fix-unmanaged

```

## 常见问题

### Q1：create_ap dnsmasq 端口冲突

```
dnsmasq: failed to bind DHCP server socket: Address already in use

```

解决：

```
sudo lsof -i | grep dnsmasq             # 查找 PID
sudo kill -9

```

### Q2：create_ap 与 iw ≥ 6.7 兼容问题

iw 6.7+ 输出频率可能带小数（如 `2412.0 MHz`），create_ap 的正则表达式无法匹配。可修改 `/usr/bin/create_ap`：

```
@@ -321,9 +321,9 @@ can_transmit_to_channel() {

    if [[ $USE_IWCONFIG -eq 0 ]]; then
        if [[ $FREQ_BAND == 2.4 ]]; then
-           CHANNEL_INFO=$(get_adapter_info ${IFACE} | grep " 24[0-9][0-9] MHz \[${CHANNEL_NUM}\]")
+           CHANNEL_INFO=$(get_adapter_info ${IFACE} | grep " 24[0-9][0-9]\(\.0\+\)\? MHz \[${CHANNEL_NUM}\]")
        else
-           CHANNEL_INFO=$(get_adapter_info ${IFACE} | grep " \(49[0-9][0-9]\|5[0-9]\{3\}\) MHz \[${CHANNEL_NUM}\]")
+           CHANNEL_INFO=$(get_adapter_info ${IFACE} | grep " \(49[0-9][0-9]\|5[0-9]\{3\}\)\(\.0\+\)\? MHz \[${CHANNEL_NUM}\]")
        fi
        [[ -z "${CHANNEL_INFO}" ]] && return 1
        [[ "${CHANNEL_INFO}" == *no\ IR* ]] && return 1
@@ -339,7 +339,9 @@ can_transmit_to_channel() {

# taken from iw/util.c
ieee80211_frequency_to_channel() {
-   local FREQ=$1
+   local FREQ_MAYBE_FRACTIONAL=$1
+   local FREQ=${FREQ_MAYBE_FRACTIONAL%.*}

    if [[ $FREQ -eq 2484 ]]; then
        echo 14
    elif [[ $FREQ -lt 2484 ]]; then
@@ -356,7 +358,7 @@ ieee80211_frequency_to_channel() {
}

is_5ghz_frequency() {
-    [[ $1 =~ ^(49[0-9]{2})|(5[0-9]{3})$ ]]
+   [[ $1 =~ ^(49[0-9]{2})|(5[0-9]{3})(\.0+)?$ ]]
}

is_wifi_connected() {
    return 1
}

```

## 相关文档

- [系统基础配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Common/)

- [共享与远程访问](https://doc.kickpi.cn/Products/Linux-Customization/Linux_Remote_Access/)

- [4G/5G 配置](https://doc.kickpi.cn/Products/Linux-Customization/Linux_4G_5G/)
