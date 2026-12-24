#!/bin/sh
# 解除官方镜像对 apt 包的 hold（出厂冻结策略），然后安装开发包
set -e

echo "== 解除 hold =="
apt-mark unhold $(apt-mark showhold | tr '\n' ' ') > /dev/null 2>&1 || true
echo "剩余 hold 数量: $(apt-mark showhold | wc -l)"

echo "== apt update =="
apt-get update -qq

echo "== 安装开发包 =="
DEBIAN_FRONTEND=noninteractive apt-get install -y \
  -o Dpkg::Options::=--force-confdef \
  -o Dpkg::Options::=--force-confold \
  build-essential git cmake pkg-config sqlite3 jq tree minicom \
  python3-venv python3-dev libffi-dev libssl-dev \
  mosquitto mosquitto-clients 2>&1 | tail -15

echo "== 结果核对 =="
for p in gcc g++ make git cmake pkg-config sqlite3 jq minicom python3-venv mosquitto; do
  s=$(dpkg -s "$p" 2>/dev/null | grep -m1 '^Status:' | awk '{print $4}')
  echo "$p : ${s:-NOT_INSTALLED}"
done
