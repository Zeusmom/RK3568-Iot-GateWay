#!/bin/sh
# 双出口自动切换：有线 end1 优先，板载 WiFi wlan0 兜底。
#
# 覆盖三种情况：
#   1) 网线热插拔：rk_gmac 的 carrier 检测有延迟，NetworkManager 可能不自动连，这里主动补连；
#   2) 有线「假在线」：carrier 正常但 ping 不到网关（上游路由器断网/掉电），连续失败后把有线
#      metric 抬到 700，让 WiFi（600）接管；恢复后 metric 还原 101，自动切回；
#   3) WiFi 掉线：只要没连上就重连，保证兜底出口始终在线。
#
# 部署：/usr/local/bin/edge-net-failover.sh + systemd 服务 edge-net-failover.service
# 调试：环境变量可覆盖，例如 PROBE_IP=192.0.2.1 INTERVAL=2 sh ./net-failover.sh   # 验证假在线分支

IF_WIRED=${IF_WIRED:-end1}
IF_WIFI=${IF_WIFI:-wlan0}
PROBE_IP=${PROBE_IP:-192.168.1.1}
WIRED_CONN=${WIRED_CONN:-"Wired connection 2"}
METRIC_GOOD=${METRIC_GOOD:-101}
METRIC_BAD=${METRIC_BAD:-700}
INTERVAL=${INTERVAL:-10}
FAIL_LIMIT=${FAIL_LIMIT:-3}
STATE_FILE=${STATE_FILE:-/run/edge-net-failover.json}

carrier() { cat "/sys/class/net/$1/carrier" 2>/dev/null || echo 0; }

dev_state() {
    nmcli -t -f DEVICE,STATE device 2>/dev/null | awk -F: -v d="$1" '$1 == d { print $2 }'
}

exit_dev() {
    ip route show default 2>/dev/null | awk '{print $5}' | head -n 1
}

wired_metric() {
    nmcli -g ipv4.route-metric connection show "$WIRED_CONN" 2>/dev/null
}

set_wired_metric() {
    nmcli connection modify "$WIRED_CONN" ipv4.route-metric "$1" || return 1
    # reapply 不重启连接即可生效；老版本 nmcli 没有该命令时退回复连
    nmcli device reapply "$IF_WIRED" >/dev/null 2>&1 || nmcli device connect "$IF_WIRED" >/dev/null 2>&1
}

# 按接口探测网关：本板 ping 是 GNU inetutils（没有 -I/-S），不能按网卡/源地址绑定，
# 所以先试 iputils 风格 -I，失败再退回 python3 原始 ICMP + SO_BINDTODEVICE。
ping_dev() {
    ping -I "$1" -c 1 -W 2 -q "$PROBE_IP" >/dev/null 2>&1 && return 0
    command -v python3 >/dev/null 2>&1 || return 1
    python3 - "$1" "$PROBE_IP" <<'PY'
import os, socket, struct, sys, time

dev, ip = sys.argv[1], sys.argv[2]
SO_BINDTODEVICE = 25  # 仅允许该网卡收发，确保探的是有线这条路


def checksum(buf):
    if len(buf) % 2:
        buf += b"\0"
    total = sum(struct.unpack("!%dH" % (len(buf) // 2), buf))
    total = (total >> 16) + (total & 0xFFFF)
    total += total >> 16
    return ~total & 0xFFFF


try:
    sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
    sock.setsockopt(socket.SOL_SOCKET, SO_BINDTODEVICE, dev.encode() + b"\0")
    sock.settimeout(2)
    ident = os.getpid() & 0xFFFF
    head = struct.pack("!BBHHH", 8, 0, 0, ident, 1)
    packet = struct.pack("!BBHHH", 8, 0, checksum(head + b"probe"), ident, 1) + b"probe"
    sock.sendto(packet, (ip, 0))
    t0 = time.time()
    while time.time() - t0 < 2:
        data, addr = sock.recvfrom(1024)
        if addr[0] == ip and data[20] == 0:  # 0 = echo reply
            sys.exit(0)
except Exception:
    sys.exit(1)
sys.exit(1)
PY
}

# 有线是否真能用：有线已是默认出口时直接 ping，否则按接口探
wired_ok() {
    if [ "$(exit_dev)" = "$IF_WIRED" ]; then
        ping -c 1 -W 2 -q "$PROBE_IP" >/dev/null 2>&1 && return 0
    fi
    ping_dev "$IF_WIRED"
}

log() { logger -t edge-net-failover -- "$*"; echo "$(date '+%F %T') $*"; }

fail=0
last=""
while :; do
    wired_carrier=$(carrier "$IF_WIRED")
    wired_state=$(dev_state "$IF_WIRED")
    wifi_state=$(dev_state "$IF_WIFI")

    # 1) 网线插回：设备有 carrier 但 NM 没连上时主动连
    if [ "$wired_carrier" = "1" ] && [ "$wired_state" != "connected" ]; then
        nmcli device connect "$IF_WIRED" >/dev/null 2>&1 && log "网线插回，连接 $IF_WIRED"
    fi

    # 2) WiFi 兜底始终在线（有线正常时也连着，切换才够快）
    if [ "$wifi_state" != "connected" ]; then
        nmcli device connect "$IF_WIFI" >/dev/null 2>&1 && log "WiFi 重连 $IF_WIFI"
    fi

    # 3) 有线可用性判定：carrier 通 ≠ 能上网，用 ping 网关作为「真在线」判据
    if [ "$wired_state" = "connected" ]; then
        if wired_ok; then
            fail=0
            cur=$(wired_metric)
            if [ "$cur" != "$METRIC_GOOD" ]; then
                set_wired_metric "$METRIC_GOOD" && log "有线恢复：metric $cur -> $METRIC_GOOD，出口切回有线"
            fi
        else
            fail=$((fail + 1))
            cur=$(wired_metric)
            if [ "$fail" -ge "$FAIL_LIMIT" ] && [ "$cur" != "$METRIC_BAD" ]; then
                set_wired_metric "$METRIC_BAD" && \
                    log "有线假在线（ping $PROBE_IP 连续 $fail 次失败）：metric -> $METRIC_BAD，出口切 WiFi"
            fi
        fi
    else
        fail=0
    fi

    # 4) 状态落盘，供网关 /api/status 读取（避免网关每次请求都起子进程）
    printf '{"wired_carrier":%s,"wired_state":"%s","wifi_state":"%s","exit_dev":"%s","probe_fail":%s,"ts":%s}\n' \
        "${wired_carrier:-0}" "${wired_state:-unknown}" "${wifi_state:-unknown}" \
        "$(exit_dev)" "$fail" "$(date +%s)" > "$STATE_FILE"

    # 5) 只在出口或链路状态变化时写日志，避免刷屏
    cur="$wired_state/$wifi_state/$(exit_dev)"
    if [ "$cur" != "$last" ]; then
        log "出口=$(exit_dev) 有线=$wired_state(carrier=$wired_carrier) WiFi=$wifi_state"
        last="$cur"
    fi

    sleep "$INTERVAL"
done
