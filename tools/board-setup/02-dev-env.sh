#!/bin/sh
# 板内开发环境：时区、用户组、MQTT、Python 虚拟环境
set -e

echo "== 1. 时区 =="
timedatectl set-timezone Asia/Shanghai
date

echo "== 2. 用户组（串口/I2C/GPIO）=="
usermod -aG dialout,i2c,gpio,plugdev,adm kickpi 2>/dev/null || usermod -aG dialout,plugdev,adm kickpi
id kickpi

echo "== 3. MQTT broker =="
cat > /etc/mosquitto/conf.d/dev.conf <<'EOF'
listener 1883 0.0.0.0
allow_anonymous true
EOF
systemctl enable --now mosquitto
sleep 1
systemctl is-active mosquitto
ss -lntp | grep 1883 || true

echo "== 4. pip 镜像 =="
mkdir -p /home/kickpi/.config/pip
cat > /home/kickpi/.config/pip/pip.conf <<'EOF'
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
trusted-host = pypi.tuna.tsinghua.edu.cn
EOF
chown -R kickpi:kickpi /home/kickpi/.config

echo "== 5. Python 虚拟环境 =="
su - kickpi -c "python3 -m venv /home/kickpi/venv"
su - kickpi -c "/home/kickpi/venv/bin/pip install -q --upgrade pip"
su - kickpi -c "/home/kickpi/venv/bin/pip install -q pyserial paho-mqtt fastapi 'uvicorn[standard]' websockets pymodbus httpx pyyaml"

echo "== 6. 目录 =="
mkdir -p /home/kickpi/iot-gateway/{app,web,logs,data}
chown -R kickpi:kickpi /home/kickpi/iot-gateway

echo "== 7. 验证 =="
su - kickpi -c "/home/kickpi/venv/bin/python -c \"import serial, paho.mqtt.client, fastapi, uvicorn, pymodbus; print('py deps OK')\""
gcc --version | head -1
g++ --version | head -1
cmake --version | head -1
git --version
sqlite3 --version | cut -d' ' -f1
