#!/usr/bin/env bash
# 把 aidog 部署到 WAVEGO 树莓派并启动网页控制。
# 用法: AIDOG_PASSWORD=raspberry ./scripts/deploy.sh [host]
set -euo pipefail

HOST="${1:-${AIDOG_HOST:-192.168.10.121}}"
USER_NAME="${AIDOG_USER:-pi}"
PASSWORD="${AIDOG_PASSWORD:-raspberry}"
DEST="${AIDOG_DEST:-/home/pi/aidog}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

ssh_cmd() {
  if command -v sshpass >/dev/null 2>&1; then
    sshpass -p "$PASSWORD" ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 "$USER_NAME@$HOST" "$@"
  else
    ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 "$USER_NAME@$HOST" "$@"
  fi
}

scp_cmd() {
  if command -v sshpass >/dev/null 2>&1; then
    sshpass -p "$PASSWORD" scp -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 -r "$@"
  else
    scp -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 -r "$@"
  fi
}

echo "==> 部署 $ROOT -> $USER_NAME@$HOST:$DEST"
ssh_cmd "mkdir -p '$DEST'"
scp_cmd \
  "$ROOT/app.py" \
  "$ROOT/robot.py" \
  "$ROOT/info.py" \
  "$ROOT/requirements.txt" \
  "$USER_NAME@$HOST:$DEST/"
ssh_cmd "mkdir -p '$DEST/templates' '$DEST/static/css' '$DEST/static/js' '$DEST/scripts' '$DEST/systemd'"
scp_cmd "$ROOT/templates/index.html" "$USER_NAME@$HOST:$DEST/templates/"
scp_cmd "$ROOT/static/css/style.css" "$USER_NAME@$HOST:$DEST/static/css/"
scp_cmd "$ROOT/static/js/app.js" "$USER_NAME@$HOST:$DEST/static/js/"
scp_cmd "$ROOT/scripts/run.sh" "$USER_NAME@$HOST:$DEST/scripts/"
scp_cmd "$ROOT/systemd/aidog.service" "$USER_NAME@$HOST:$DEST/systemd/"

ssh_cmd "bash -s" <<EOF
set -euo pipefail
cd '$DEST'
chmod +x scripts/run.sh
python3 -m pip install --user -r requirements.txt
# 停掉可能占用串口的官方 webServer
pkill -f webServer.py || true
pkill -f 'aidog/app.py' || true
if [ -w /etc/systemd/system ] || sudo -n true 2>/dev/null; then
  sudo cp systemd/aidog.service /etc/systemd/system/aidog.service
  sudo systemctl daemon-reload
  sudo systemctl enable aidog.service
  sudo systemctl restart aidog.service
  sudo systemctl --no-pager --full status aidog.service || true
else
  nohup python3 app.py --host 0.0.0.0 --port 5000 > /tmp/aidog.log 2>&1 &
  echo "已后台启动，日志 /tmp/aidog.log"
fi
sleep 1
python3 robot.py walk --seconds 1.5 || true
echo "打开浏览器访问: http://$HOST:5000"
EOF
