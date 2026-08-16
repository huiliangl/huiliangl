# 本地 Agent 任务：登录树莓派并让 WAVEGO 跑起来

你在**用户本机**（Windows + 本地 Cursor Agent）上执行，和机器狗同一局域网。  
云端 Agent 登不了 `192.168.10.121`，不要再尝试从云主机 SSH。

## 目标

1. SSH 登录树莓派  
2. 把本仓库的 `aidog` 项目拷到树上并启动  
3. 用网页控制机器狗走路  

项目协议见 [WAVEGO Wiki](https://www.waveshare.net/wiki/WAVEGO)：树莓派经串口 `/dev/ttyS0`、115200 向 ESP32 发 JSON，例如 `{"var":"move","val":1}` 前进。

## 设备

| 项 | 值 |
| --- | --- |
| IP | `192.168.10.121` |
| 用户 | `pi` |
| 密码 | `123456`（用户已用 PowerShell 验证可登录） |
| 网页 | http://192.168.10.121:5000 |

先确认本机能连上（PowerShell）：

```powershell
ssh pi@192.168.10.121
```

能出现 `pi@raspberrypi` 再继续。周围留空，避免狗突然走动。

## 推荐做法（在 Windows 上下载，再 scp 上去）

树莓派访问 GitHub 容易 HTTP/2 断流，**不要在树上 git clone**。在本机 PowerShell 执行：

```powershell
cd $env:TEMP
curl.exe -L -o aidog.zip https://github.com/huiliangl/huiliangl/archive/refs/heads/cursor/aidog-wavego-web-e507.zip
Expand-Archive -Force aidog.zip
scp -r .\huiliangl-cursor-aidog-wavego-web-e507\aidog pi@192.168.10.121:~/aidog
```

提示密码输入 `123456`。

然后启动服务：

```powershell
ssh pi@192.168.10.121 "python3 -m pip install --user -i https://pypi.tuna.tsinghua.edu.cn/simple flask pyserial psutil; pkill -f webServer.py; cd ~/aidog && nohup python3 app.py --host 0.0.0.0 --port 5000 >/tmp/aidog.log 2>&1 &"
```

若本机已有仓库（例如打开了 `huiliangl` 项目），也可以直接：

```powershell
scp -r <本机仓库路径>\aidog pi@192.168.10.121:~/aidog
```

## 登录后检查

```powershell
ssh pi@192.168.10.121 "hostname -I; ls ~/aidog; tail -n 30 /tmp/aidog.log; ss -lnt | grep 5000"
```

浏览器打开 **http://192.168.10.121:5000**，点「跑起来」，或：

```powershell
ssh pi@192.168.10.121 "cd ~/aidog && python3 robot.py walk --seconds 2"
```

## 网页能力

- 前进 / 后退 / 左转 / 右转（按住走、松开停，WASD）  
- 抬头低头、左右看  
- 自平衡、趴下、握手、跳跃  
- RGB、蜂鸣器  

## 注意

- 官方 `~/WAVEGO/RPi/webServer.py` 会占串口，启动前先 `pkill -f webServer.py`。  
- 串口一般是 `/dev/ttyS0` 或 `/dev/serial0`。  
- 不要把密码写进 git 提交。  
- 用中文向用户汇报结果。  
