#!/usr/bin/env bash
# Qt 监控界面启动脚本（板内运行）
# 用法：
#   ./run.sh            启动（源码有改动会自动编译）
#   ./run.sh restart    重启
#   ./run.sh stop       停止
#   ./run.sh status     查看状态

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
APP="$APP_DIR/qt-gateway"
LOG=/tmp/qt-gateway.log
export DISPLAY="${DISPLAY:-:0}"

is_running() { pgrep -x qt-gateway >/dev/null 2>&1; }
has_desktop() { xdpyinfo >/dev/null 2>&1; }
gateway_ok() { systemctl is-active --quiet iot-gateway; }

build_if_needed() {
    local need=0
    if [ ! -x "$APP" ]; then
        need=1
    elif [ -n "$(find "$APP_DIR" -maxdepth 1 \( -name '*.cpp' -o -name '*.h' -o -name '*.pro' \) \
                 -newer "$APP" -print -quit 2>/dev/null)" ]; then
        need=1
    fi
    if [ "$need" = "1" ]; then
        echo "检测到源码有改动，开始编译..."
        ( cd "$APP_DIR" && qmake && make -j4 ) || {
            echo "[失败] 编译没通过，把上面的报错发我"
            exit 1
        }
        echo "[完成] 编译通过"
    fi
}

do_start() {
    if is_running; then
        echo "界面已经在运行（PID $(pgrep -x qt-gateway | tr '\n' ' ')）"
        echo "想重启请执行：$0 restart"
        return 0
    fi

    build_if_needed

    if ! has_desktop; then
        echo "[失败] 当前没有可用的图形桌面（DISPLAY=$DISPLAY）"
        echo "       先确认板子已自动登录桌面，或用 VNC 连 192.168.1.205:5900"
        return 1
    fi

    if gateway_ok; then
        echo "[正常] 网关服务 iot-gateway 在跑"
    else
        echo "[注意] 网关服务 iot-gateway 没运行，界面会没有数据"
        echo "       修复：sudo systemctl start iot-gateway"
    fi

    nohup "$APP" > "$LOG" 2>&1 &
    sleep 2

    if is_running; then
        echo "[完成] 界面已启动（PID $(pgrep -x qt-gateway | tr '\n' ' ')）"
        echo "       日志：$LOG"
        echo "       停止：$0 stop"
    else
        echo "[失败] 启动没成功，最近日志："
        tail -n 20 "$LOG"
        return 1
    fi
}

do_stop() {
    if is_running; then
        pkill -x qt-gateway
        sleep 1
        echo "[完成] 已停止"
    else
        echo "本来就没在运行"
    fi
}

do_status() {
    if is_running; then
        echo "界面：运行中（PID $(pgrep -x qt-gateway | tr '\n' ' ')）"
    else
        echo "界面：未运行"
    fi
    has_desktop && echo "桌面：$DISPLAY 可用" || echo "桌面：$DISPLAY 不可用"
    gateway_ok && echo "网关：iot-gateway 正常" || echo "网关：iot-gateway 未运行"
    if [ -f "$LOG" ]; then
        echo "日志最后 5 行（$LOG）："
        tail -n 5 "$LOG"
    fi
}

case "${1:-start}" in
    start)   do_start ;;
    restart) do_stop; do_start ;;
    stop)    do_stop ;;
    status)  do_status ;;
    *)
        echo "用法：$0 [start|restart|stop|status]"
        exit 1
        ;;
esac
