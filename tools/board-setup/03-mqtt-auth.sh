#!/bin/sh
# mosquitto 账号密码 + 主题 ACL（南向 STM32 ↔ 本机 broker 这一段）
#
# 用法：
#   sudo sh 03-mqtt-auth.sh                 建账号/ACL 并启用，但保留 allow_anonymous true
#                                           （等固件刷入账号期间不打断数据）
#   sudo PASS=xxx sh 03-mqtt-auth.sh --close-anon
#                                           关匿名：只有带账号的客户端能连（最终状态）
#
# 账号划分：
#   stm32   ：只能写 edge/property（上报），只能读 edge/cmd（收命令）
#   gateway ：读 edge/property、写 edge/cmd 与 edge/alarm
# 固件侧对应 App/Config/app_secrets.h 的 EDGE_MQTT_USER / EDGE_MQTT_PASS。

set -e

PASS=${PASS:-edge2026gw}
ACL=/etc/mosquitto/acl
CONF=/etc/mosquitto/conf.d/dev.conf

if [ "$1" = "--close-anon" ]; then
    ANON=false
else
    ANON=true
fi

cat > "$ACL" <<'ACL_EOF'
# 设备：只上报数据，只收命令
user stm32
topic write edge/property
topic read edge/cmd

# 网关：读设备上行，写命令与告警
user gateway
topic read edge/property
topic write edge/cmd
topic write edge/alarm
topic read edge/alarm
ACL_EOF

mosquitto_passwd -b -c /etc/mosquitto/passwd gateway "$PASS"
mosquitto_passwd -b /etc/mosquitto/passwd stm32 "$PASS"
chmod 640 /etc/mosquitto/passwd
chown root:mosquitto /etc/mosquitto/passwd

cat > "$CONF" <<CONF_EOF
listener 1883 0.0.0.0
allow_anonymous $ANON
password_file /etc/mosquitto/passwd
acl_file /etc/mosquitto/acl
CONF_EOF

systemctl restart mosquitto
sleep 2
systemctl is-active mosquitto
echo "allow_anonymous=$ANON，账号 gateway/stm32 已就绪（密码见传入的 PASS）"
