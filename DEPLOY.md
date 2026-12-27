# v0.13-ota2 · RK3568 网关部署与验收

适用 KICKPI K1 MINI、Ubuntu 24.04 arm64、Python 3.12、Qt 5.15，登录用户 `kickpi`。使用 [对应 STM32 固件](https://github.com/Zeusmom/STM32F407-IoTEdgeGateWay/releases/tag/v0.13-ota2)。发布包内含 Python 网关、Web、Qt 源码和板上编译的 `qt-gateway/qt-gateway`。用 `sha256sum -c SHA256SUMS` 校验附件，解压后从包含本文件的目录运行以下 Bash 命令。

**仅在可信隔离网络部署。** Web 控制和固件上传接口没有访问认证；MQTT 与 OTA 使用明文，CRC32 只校验传输错误。勿向公网开放 8000、1883、9000。新板先修改系统默认口令。旧板升级前备份数据库、规则、固件目录、broker 和 systemd 配置，保留原有凭据；不要照搬新板建号步骤。早期版本中的口令与云端密钥应轮换。

## 1. 安装依赖

```bash
sudo apt update
sudo apt install python3-venv mosquitto mosquitto-clients sqlite3 curl openssl \
    build-essential qt5-qmake qtbase5-dev libqt5charts5-dev libqt5websockets5-dev x11-utils
python3 -m venv ~/venv
~/venv/bin/python -m pip install -r gateway/requirements.txt
```

若厂商镜像冻结了软件包，先看 `apt-mark showhold` 和 `tools/board-setup/01-unhold-and-install.sh`。源码包没有预编译 Qt 文件，可在 `qt-gateway` 内运行 `qmake && make -j2`。

无硬件时可先验证网页：在 `gateway` 目录执行 `SIM_ENABLED=true MQTT_ENABLED=false CLOUD_ENABLED=false DB_PATH=data/demo.db ~/venv/bin/python run.py`，访问 `http://<管理IP>:8000`。用 Ctrl+C 退出并回到包根目录。模拟模式不会产生真实的设备诊断或 OTA 回执。

## 2. 新板网络和 MQTT

管理网走 end1 或 WiFi；先用 `ip -br addr` 确认 end0 是空闲的 STM32 专口。已有该地址的设备跳过网络配置。

```bash
sudo nmcli con add type ethernet ifname end0 con-name stm32-direct \
    ipv4.method manual ipv4.addresses 192.168.10.1/24 ipv4.never-default yes
sudo nmcli con up stm32-direct
sudo sh tools/board-setup/04-ntp.sh
```

以下脚本会写入 Mosquitto `acl`、`conf.d/dev.conf`，更新两个账号并重启 broker。确认没有重复的 1883 监听配置。实验固件用公开设备密码；正式部署请将 `DEVICE_PASS` 改为随机十六进制密码，并填入 STM32 的 `EDGE_MQTT_PASS` 重新编译。

```bash
export PASS="$(openssl rand -hex 24)"
export DEVICE_PASS=OTA2-LAB-ONLY
sudo --preserve-env=PASS,DEVICE_PASS sh tools/board-setup/03-mqtt-auth.sh --close-anon
sudo install -m 600 /dev/null /etc/iot-gateway.env
printf 'MQTT_PASS=%s\n' "$PASS" | sudo tee /etc/iot-gateway.env >/dev/null
unset PASS DEVICE_PASS
```

## 3. 注册网关与运行 Qt

```bash
mkdir -p ~/iot-gateway ~/qt-gateway
cp -a gateway/. ~/iot-gateway/
cp -a qt-gateway/. ~/qt-gateway/
sudo install -m 644 gateway/iot-gateway.service /etc/systemd/system/
sudo install -Dm644 gateway/override.example.conf /etc/systemd/system/iot-gateway.service.d/override.conf
sudo systemctl daemon-reload
sudo systemctl enable --now mosquitto iot-gateway
systemctl is-active mosquitto iot-gateway
curl -fsS http://127.0.0.1:8000/api/health
```

刚启动时等服务就绪再访问。已运行的服务改配置后需 `sudo systemctl restart iot-gateway`。Qt 连接本机 8000，在板载图形桌面终端运行 `bash ~/qt-gateway/run.sh`。只用 Web 时无需启动 Qt。可选双出口脚本见源码 README §5.5。

## 4. 接线和验收

1. 断电接线：STM32 B1 ON，LAN8720 网线连 end0，I2C2（PB10 SCL、PB11 SDA）接 AHT20、BMP280、BH1750，使用兼容电平并共地。按 [烧录指南](https://github.com/Zeusmom/STM32F407-IoTEdgeGateWay/blob/v0.13-ota2/RELEASE.md) 烧录，设备静态地址 `192.168.10.2`。
2. `http://<管理IP>:8000` 查看曲线和诊断页，确认采样持续更新、版本 `v0.13`、LED 命令收到执行确认。检查 `mqtt.connected`、`device.fresh`、`link.online`。诊断每 10 秒更新。
3. OTA 使用 TCP 9000，保持 `TCP_ENABLED=false`，不要并行运行 `ota_server.py`。按 [应用使用说明](docs/应用使用说明.md) 第 9 章核对版本和 CRC；同名上传会覆盖旧文件。等待启动确认后再验收。故障时查看 `journalctl -u iot-gateway -u mosquitto -n 100`。
4. 默认不向外发送数据。如需巴法云，在 `/etc/iot-gateway.env` 另设 `CLOUD_ENABLED=true`、`CLOUD_HOST=mqtt.bemfa.com`、`CLOUD_PORT=9501`、`CLOUD_CLIENT_ID=自己的新密钥`、`CLOUD_TOPIC=自己的主题`、`CLOUD_QOS=0`、`CLOUD_RATE_S=2`，每项一行，重启网关。启用前检查积压数据和云端限额。
