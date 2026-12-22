> 来源: https://doc.kickpi.cn/Products/Linux-Customization/Linux_Docker/

# Docker 环境搭建

# Docker 环境搭建

Docker 适用于所有 KICKPI 主板，系统默认未预装，需要根据系统版本手动安装。

| 系统 | 默认安装 | 说明 |
|---|---|---|
| Ubuntu 24.04 | 否 | 手动安装 Docker CE |
| Debian 12 | 否 | 手动安装 Docker CE |
| Debian 11 | 否 | 手动安装 docker.io |

以下命令均在开发板上执行。

## 一、配置 iptables 兼容模式（Ubuntu 24.04 / Debian 12）

```
sudo apt update
sudo apt install -y iptables
sudo update-alternatives --set iptables /usr/sbin/iptables-legacy
sudo update-alternatives --set ip6tables /usr/sbin/iptables-legacy

```

检查配置结果：

```
iptables --version

```

输出示例：

```
iptables v1.8.10 (legacy)

```

## 二、添加 Docker 软件源

### Ubuntu 24.04

使用 Docker 官方源：

```
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-ce.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-ce.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

```

国内环境可使用 [清华 TUNA 镜像源](https://mirrors.tuna.tsinghua.edu.cn/)：

```
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-ce.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-ce.gpg] https://mirrors.tuna.tsinghua.edu.cn/docker-ce/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

```

### Debian 12

使用 Docker 官方源：

```
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-ce.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-ce.gpg] https://download.docker.com/linux/debian $(lsb_release -sc) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

```

国内环境可使用清华 TUNA 源：

```
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-ce.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-ce.gpg] https://mirrors.tuna.tsinghua.edu.cn/docker-ce/linux/debian $(lsb_release -sc) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

```

Note

如果系统未安装 `lsb_release`，先执行 `sudo apt install -y lsb-release`。

## 三、安装并启动 Docker CE（Ubuntu 24.04 / Debian 12）

1. 更新软件源并安装 Docker CE：

```
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io

```

2. 创建 Docker 配置文件：

```
sudo mkdir -p /etc/docker
sudo nano /etc/docker/daemon.json

```

写入以下内容：

```
{
  "iptables": false
}

```

Warning

关闭 Docker 的 iptables 管理后，容器网络规则需要自行维护。如果当前系统不需要该兼容配置，请删除 `daemon.json` 中的 `"iptables": false` 后重启 Docker。

3. 启动服务并设置开机自启：

```
sudo systemctl enable --now docker

```

4. 运行测试：

```
sudo docker run hello-world
sudo docker run -it debian bash

```

如果 Docker 无法启动，可使用调试模式查看日志：

```
sudo dockerd --debug

```

## 四、Debian 11 安装 docker.io

Debian 11 使用发行版自带的 `docker.io` 软件包：

```
sudo apt update
sudo apt install -y docker.io
sudo update-alternatives --set iptables /usr/sbin/iptables-legacy
sudo update-alternatives --set ip6tables /usr/sbin/iptables-legacy
sudo systemctl enable --now docker

```

查看服务状态并运行测试：

```
sudo systemctl status docker
sudo docker run hello-world
sudo docker run -it ubuntu bash

```
