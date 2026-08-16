#!/usr/bin/env bash
# 在 WAVEGO 树莓派本机执行（用户 pi）：安装依赖、部署 aidog、启动网页控制。
set -euo pipefail

DEST="${AIDOG_DEST:-$HOME/aidog}"
PORT="${AIDOG_PORT:-5000}"
BRANCH="${AIDOG_BRANCH:-cursor/aidog-wavego-web-e507}"
REPO_URL="${AIDOG_REPO:-https://github.com/huiliangl/huiliangl.git}"

echo "==> 安装 aidog 到 $DEST"
mkdir -p "$DEST"
if command -v git >/dev/null 2>&1; then
  if [ -d "$DEST/.git" ]; then
    git -C "$DEST" fetch origin "$BRANCH"
    git -C "$DEST" checkout "$BRANCH"
    git -C "$DEST" pull --ff-only origin "$BRANCH" || true
  elif [ -d "$HOME/huiliangl/.git" ]; then
    DEST="$HOME/huiliangl/aidog"
  else
    TMP="$(mktemp -d)"
    git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$TMP/repo"
    mkdir -p "$DEST"
    cp -a "$TMP/repo/aidog/." "$DEST/"
    rm -rf "$TMP"
  fi
fi

cd "$DEST"
python3 -m pip install --user -r requirements.txt
chmod +x scripts/run.sh robot.py app.py

# 避免官方例程占串口
pkill -f webServer.py || true
pkill -f 'aidog/app.py' || true
sleep 1

if command -v systemctl >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
  sudo cp systemd/aidog.service /etc/systemd/system/aidog.service
  sudo systemctl daemon-reload
  sudo systemctl enable --now aidog.service
  sudo systemctl --no-pager --full status aidog.service || true
else
  nohup python3 app.py --host 0.0.0.0 --port "$PORT" > /tmp/aidog.log 2>&1 &
  echo "已后台启动，日志 /tmp/aidog.log  PID $!"
fi

IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "==> 浏览器打开: http://${IP:-192.168.10.121}:$PORT"
echo "==> 试跑 1.5 秒..."
python3 robot.py walk --seconds 1.5 || true
