#!/bin/sh
# NTP：板子自己的时间从哪来 + 对南向提供 SNTP 服务
#
# 实测结论（2026-12-25 上电核对）：
#   - 镜像里装的是 ntpsec（Ubuntu 24.04 的 ntp 是过渡包，只依赖 ntpsec），
#     ntpsec.service 开机自启；同一个 ntpd 进程既做客户端（上游 Ubuntu pool）
#     又做服务端（监听 123），STM32 的 SNTP 请求由它应答；
#   - systemd-timesyncd 在本镜像里是 not-found，所以 timedatectl 永远显示
#     "NTP service: n/a / System clock synchronized: no"——那是假象，
#     真实状态要看 ntpq -p（带 * 的是当前选中源，rv 里 stratum/offset）；
#   - RTC 从出厂起没被回写过（/etc/adjtime 时间戳停在 2026-10-15），
#     冷启动时系统时间先错约两个月，靠 ntpd -g 联网后一次跳变纠正。
#
# 用法：
#   sudo sh 04-ntp.sh           应用配置（幂等，可重复跑）
#   sudo sh 04-ntp.sh --check   只体检，不改任何东西
#
# 三件事：
#   1. ntpsec 配置：上游保持 Ubuntu pool；额外显式放行 192.168.10.0/24 校时；
#   2. 每小时把系统时间回写 RTC，冷启动基数不再离谱；
#   3. 自检：123 监听、ntpq 有选中源、从 192.168.10.1 实发一次 SNTP 查询。

set -e

CONF=/etc/ntpsec/ntp.conf
MARK="# --- edge-gateway: 南向 SNTP 服务 ---"

check_time() {
    echo "== 1. 系统时间 =="
    timedatectl | sed -n '1,8p'
    echo "（NTP service 显示 n/a 是正常现象：本镜像没有 systemd-timesyncd，校时的是 ntpd）"

    echo "== 2. 123 端口监听 =="
    ss -lunp | grep ':123' || echo "未监听 123！"

    echo "== 3. 上游源状态 =="
    ntpq -p 2>&1 | head -8
    ntpq -c rv 2>&1 | head -2

    echo "== 4. 南向自检（向 192.168.10.1 发一次 SNTP 查询）=="
    python3 - <<'PY' || echo "SNTP 查询失败（end0 未起来或 restrict 拦了）"
import socket, struct, time
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.settimeout(3)
s.sendto(b'\x1b' + 47 * b'\x00', ('192.168.10.1', 123))
d, peer = s.recvfrom(64)
sec = struct.unpack('!I', d[40:44])[0] - 2208988800
frac = struct.unpack('!I', d[44:48])[0] / 2 ** 32
print("应答来源 %s:%d  stratum=%d  偏差 %+.1f ms"
      % (peer[0], peer[1], d[1], (sec + frac - time.time()) * 1000))
PY

    echo "== 5. RTC =="
    hwclock -r 2>&1
}

apply_time() {
    echo "== 1. ntpsec 包与自启 =="
    if ! dpkg -s ntpsec >/dev/null 2>&1; then
        apt-mark unhold ntpsec >/dev/null 2>&1 || true
        DEBIAN_FRONTEND=noninteractive apt-get install -y ntpsec
    fi
    systemctl enable ntpsec

    echo "== 2. 南向放行 192.168.10.0/24 =="
    if grep -q "$MARK" "$CONF"; then
        echo "已存在，跳过"
    else
        cat >> "$CONF" <<EOF

$MARK
# STM32 走点对点网段来校时：允许服务时间，禁止改配置/查询/对等
# （noquery 只挡 ntpq 模式 6/7，不影响客户端取时）
restrict 192.168.10.0 mask 255.255.255.0 nomodify notrap nopeer
EOF
    fi
    systemctl restart ntpsec
    sleep 3

    echo "== 3. 每小时回写 RTC =="
    cat > /etc/systemd/system/rtc-save.service <<'EOF'
[Unit]
Description=Write system clock to RTC

[Service]
Type=oneshot
ExecStart=/sbin/hwclock --systohc
EOF
    cat > /etc/systemd/system/rtc-save.timer <<'EOF'
[Unit]
Description=Hourly RTC writeback

[Timer]
OnBootSec=5min
OnUnitActiveSec=1h

[Install]
WantedBy=timers.target
EOF
    systemctl daemon-reload
    systemctl enable --now rtc-save.timer
    hwclock --systohc

    echo "== 4. 结果 =="
    check_time
}

if [ "$1" = "--check" ]; then
    check_time
else
    apply_time
fi
