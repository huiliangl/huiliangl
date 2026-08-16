# AiDog

基于 [WAVEGO](https://www.waveshare.net/wiki/WAVEGO) 官方协议的树莓派网页控制项目。

树莓派作为上位机，通过 UART（默认 `/dev/ttyS0`，115200）向 ESP32 下位机发送 JSON 指令，由下位机完成连杆逆解和步态生成。浏览器打开控制页即可让机器狗前进、转向、做动作。

## 在 192.168.10.121 上运行

默认账号：`pi`（Wiki FAQ：密码一般为 `raspberry`）。

**推荐：直接在树莓派上执行**

```bash
# 若 GitHub HTTP/2 报错，用下面这组（zip + HTTP/1.1 + 镜像）
git config --global http.version HTTP/1.1
mkdir -p ~/aidog /tmp/aidog-dl && cd /tmp/aidog-dl
curl --http1.1 -fL --retry 3 -o aidog.zip \
  https://ghfast.top/https://github.com/huiliangl/huiliangl/archive/refs/heads/cursor/aidog-wavego-web-e507.zip \
  || curl --http1.1 -fL --retry 3 -o aidog.zip \
  https://codeload.github.com/huiliangl/huiliangl/zip/refs/heads/cursor/aidog-wavego-web-e507
python3 -c "import zipfile; zipfile.ZipFile('aidog.zip').extractall('.')"
cp -a */aidog/. ~/aidog/
cd ~/aidog
python3 -m pip install --user -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
pkill -f webServer.py || true
python3 app.py --host 0.0.0.0 --port 5000
```

或从能访问机器狗局域网的电脑部署：

```bash
cd aidog
AIDOG_PASSWORD=raspberry ./scripts/deploy.sh 192.168.10.121
```

或 SSH 登录后手动安装：

```bash
ssh pi@192.168.10.121
mkdir -p ~/aidog
# 把本目录文件拷到 ~/aidog 后：
cd ~/aidog
python3 -m pip install --user -r requirements.txt
python3 app.py --host 0.0.0.0 --port 5000
```

浏览器访问：**http://192.168.10.121:5000**

让机器狗先跑一小段：

```bash
python3 robot.py walk --seconds 2
```

## 网页功能

- 前进 / 后退 / 左转 / 右转（按住移动，松开停止）
- 键盘 WASD / 方向键
- 抬头低头、左右看
- 自平衡、趴下、握手、跳跃、动作 A/B/C
- RGB 灯、蜂鸣器
- 「跑起来」按钮：前进指定秒数后自动停止
- 可选树莓派摄像头 MJPEG 预览（`/video_feed`）

## 串口协议（官方）

发送：`{"var":"move","val":1}`

| var | val | 含义 |
| --- | --- | --- |
| move | 1/5/2/4/3/6 | 前进 / 后退 / 左转 / 右转 / 前后停 / 左右停 |
| ges | 1-6 | 抬头、低头、停、左看、右看、停 |
| funcMode | 1-9 | 自平衡、趴下、握手、跳跃、动作 A/B/C、初始位、中间位 |
| light | 0-7 | 关、蓝、红、绿、黄、青、品红、赛博 |
| buzzer | 0/1 | 关 / 开 |

ESP32 会周期性回传 `{"vol": <电池电压>}`。

## 本机无硬件调试

```bash
AIDOG_MOCK=1 python3 app.py --port 5000
python3 -m unittest tests/test_robot.py
```

## 开机自启

```bash
sudo cp systemd/aidog.service /etc/systemd/system/
sudo systemctl enable --now aidog.service
```

如果官方 `WAVEGO/RPi/webServer.py` 已在跑，会占用串口，部署脚本会先尝试结束该进程。
