#!/usr/bin/env bash
# 在 WAVEGO 树莓派本机执行（用户 pi）：安装依赖、部署 aidog、启动网页控制。
# 默认用 zip + HTTP/1.1，避开国内访问 GitHub 时常见的 HTTP/2 断流。
set -euo pipefail

DEST="${AIDOG_DEST:-$HOME/aidog}"
PORT="${AIDOG_PORT:-5000}"
BRANCH="${AIDOG_BRANCH:-cursor/aidog-wavego-web-e507}"
PIP_MIRROR="${PIP_MIRROR:-https://pypi.tuna.tsinghua.edu.cn/simple}"

ZIP_URLS=(
  "https://codeload.github.com/huiliangl/huiliangl/zip/refs/heads/${BRANCH}"
  "https://ghfast.top/https://github.com/huiliangl/huiliangl/archive/refs/heads/${BRANCH}.zip"
  "https://ghproxy.net/https://github.com/huiliangl/huiliangl/archive/refs/heads/${BRANCH}.zip"
  "https://github.com/huiliangl/huiliangl/archive/refs/heads/${BRANCH}.zip"
)

download_zip() {
  local out="$1"
  local url
  for url in "${ZIP_URLS[@]}"; do
    echo "尝试下载: $url"
    if command -v curl >/dev/null 2>&1; then
      if curl --http1.1 -fL --retry 3 --retry-delay 2 --connect-timeout 20 -o "$out" "$url"; then
        return 0
      fi
    elif command -v wget >/dev/null 2>&1; then
      if wget --timeout=20 -O "$out" "$url"; then
        return 0
      fi
    fi
    echo "该地址失败，换下一个..."
  done
  return 1
}

fetch_project() {
  mkdir -p "$DEST"
  if [ -f "$DEST/app.py" ] && [ -f "$DEST/robot.py" ]; then
    echo "已存在 $DEST，跳过下载"
    return
  fi
  TMP="$(mktemp -d)"
  if ! download_zip "$TMP/repo.zip"; then
    echo "所有下载地址都失败。请检查树莓派能否访问 GitHub。"
    exit 1
  fi
  if command -v unzip >/dev/null 2>&1; then
    unzip -q "$TMP/repo.zip" -d "$TMP"
  else
    python3 - "$TMP/repo.zip" "$TMP" <<'PY'
import sys, zipfile
zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])
PY
  fi
  cp -a "$TMP"/*/aidog/. "$DEST/"
  rm -rf "$TMP"
}

echo "==> 安装 aidog 到 $DEST"
git config --global http.version HTTP/1.1 >/dev/null 2>&1 || true
if [ -d "$HOME/huiliangl/aidog" ] && [ ! -f "$DEST/app.py" ]; then
  DEST="$HOME/huiliangl/aidog"
else
  fetch_project
fi

cd "$DEST"
if ! python3 -m pip install --user -i "$PIP_MIRROR" -r requirements.txt; then
  python3 -m pip install --user -r requirements.txt
fi
chmod +x scripts/run.sh robot.py app.py 2>/dev/null || true

pkill -f webServer.py || true
pkill -f 'python3 app.py' || true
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
