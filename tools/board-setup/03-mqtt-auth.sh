#!/bin/sh
# mosquitto 账号密码 + 主题 ACL（南向 STM32 ↔ 本机 broker 这一段）
#
# 用法：
#   新板专用：设置 PASS 和可选的 DEVICE_PASS 后运行。默认关闭匿名。
#   --allow-anon 仅限隔离网络迁移时临时使用。
#
# 账号划分：
#   stm32   ：只能写 edge/property（上报），只能读 edge/cmd（收命令）
#   gateway ：读 edge/property、写 edge/cmd 与 edge/alarm
# 固件侧对应 App/Config/app_secrets.h 的 EDGE_MQTT_USER / EDGE_MQTT_PASS。

set -e

: "${PASS:?Set PASS for the gateway account}"
DEVICE_PASS=${DEVICE_PASS:-$PASS}
ACL=/etc/mosquitto/acl
CONF=/etc/mosquitto/conf.d/dev.conf

case "${1:---close-anon}" in
    --close-anon) ANON=false ;;
    --allow-anon) ANON=true ;;
    *) echo "Usage: $0 [--close-anon|--allow-anon]" >&2; exit 2 ;;
esac

cat > "$ACL" <<'ACL_EOF'
# 设备：只上报数据，只收命令
user stm32
topic write edge/property
topic write edge/ack
topic write edge/diag
topic read edge/cmd

# 网关：读设备上行，写命令与告警
user gateway
topic read edge/property
topic read edge/ack
topic read edge/diag
topic write edge/cmd
topic write edge/alarm
topic read edge/alarm
ACL_EOF

touch /etc/mosquitto/passwd
chmod 600 /etc/mosquitto/passwd
mosquitto_passwd -b /etc/mosquitto/passwd gateway "$PASS"
mosquitto_passwd -b /etc/mosquitto/passwd stm32 "$DEVICE_PASS"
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
