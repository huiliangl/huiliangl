#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WAVEGO 下位机串口驱动。

协议来自 Waveshare 官方例程：树莓派通过 UART 向 ESP32 发送 JSON
``{"var": "...", "val": N}``，波特率 115200。
文档：https://www.waveshare.net/wiki/WAVEGO
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("aidog.robot")

DEFAULT_PORTS = (
    "/dev/ttyS0",
    "/dev/serial0",
    "/dev/ttyAMA0",
    "/dev/ttyUSB0",
)

MOVE = {
    "forward": 1,
    "left": 2,
    "stop_fb": 3,
    "right": 4,
    "backward": 5,
    "stop_lr": 6,
}

FUNC = {
    "steady": 1,
    "stay_low": 2,
    "handshake": 3,
    "jump": 4,
    "action_a": 5,
    "action_b": 6,
    "action_c": 7,
    "init_pos": 8,
    "middle_pos": 9,
}

GES = {
    "look_up": 1,
    "look_down": 2,
    "look_stop_ud": 3,
    "look_left": 4,
    "look_right": 5,
    "look_stop_lr": 6,
}

LIGHTS = {
    "off": 0,
    "blue": 1,
    "red": 2,
    "green": 3,
    "yellow": 4,
    "cyan": 5,
    "magenta": 6,
    "cyber": 7,
}

COMMANDS = {
    "forward": ("move", MOVE["forward"]),
    "backward": ("move", MOVE["backward"]),
    "left": ("move", MOVE["left"]),
    "right": ("move", MOVE["right"]),
    "stop_fb": ("move", MOVE["stop_fb"]),
    "stop_lr": ("move", MOVE["stop_lr"]),
    "stop": ("stop", 0),
    "look_up": ("ges", GES["look_up"]),
    "look_down": ("ges", GES["look_down"]),
    "look_stop_ud": ("ges", GES["look_stop_ud"]),
    "look_left": ("ges", GES["look_left"]),
    "look_right": ("ges", GES["look_right"]),
    "look_stop_lr": ("ges", GES["look_stop_lr"]),
    "steady": ("funcMode", FUNC["steady"]),
    "stay_low": ("funcMode", FUNC["stay_low"]),
    "handshake": ("funcMode", FUNC["handshake"]),
    "jump": ("funcMode", FUNC["jump"]),
    "action_a": ("funcMode", FUNC["action_a"]),
    "action_b": ("funcMode", FUNC["action_b"]),
    "action_c": ("funcMode", FUNC["action_c"]),
    "init_pos": ("funcMode", FUNC["init_pos"]),
    "middle_pos": ("funcMode", FUNC["middle_pos"]),
}


def encode_command(var: str, val: int) -> bytes:
    """编码官方 JSON 指令（不含换行，与原版 robot.py 一致）。"""
    return json.dumps({"var": var, "val": int(val)}, separators=(",", ":")).encode("utf-8")


def resolve_command(name: str) -> Optional[Tuple[str, int]]:
    return COMMANDS.get(name)


class WaveGo:
    """通过串口控制 WAVEGO。无硬件时可用 mock 模式。"""

    def __init__(
        self,
        port: Optional[str] = None,
        baudrate: int = 115200,
        mock: Optional[bool] = None,
    ) -> None:
        env_mock = os.environ.get("AIDOG_MOCK", "").strip() in {"1", "true", "True", "yes"}
        self.mock = env_mock if mock is None else mock
        self.port_name = port or os.environ.get("AIDOG_SERIAL", "")
        self.baudrate = baudrate
        self._lock = threading.Lock()
        self._ser = None
        self.last_command: Optional[Dict[str, Any]] = None
        self.last_error: Optional[str] = None
        self.voltage: Optional[float] = None
        self.connected = False
        self._reader_stop = threading.Event()
        self._open()

    def _open(self) -> None:
        if self.mock:
            logger.warning("AIDOG 运行在 mock 模式，不会向舵机发送指令")
            self.connected = False
            return
        try:
            import serial  # type: ignore
        except ImportError as exc:
            self.last_error = "未安装 pyserial，请执行: pip3 install pyserial"
            logger.error(self.last_error)
            self.mock = True
            return

        candidates = []
        if self.port_name:
            candidates.append(self.port_name)
        candidates.extend(p for p in DEFAULT_PORTS if p not in candidates)

        last_err = None
        for candidate in candidates:
            if not os.path.exists(candidate):
                continue
            try:
                ser = serial.Serial(candidate, self.baudrate, timeout=0.2)
                try:
                    ser.setDTR(False)
                    ser.setRTS(False)
                except Exception:
                    pass
                self._ser = ser
                self.port_name = candidate
                self.connected = True
                logger.info("已连接 WAVEGO 串口 %s @ %s", candidate, self.baudrate)
                thread = threading.Thread(target=self._read_loop, daemon=True)
                thread.start()
                return
            except Exception as exc:  # pragma: no cover - 依赖真实设备
                last_err = str(exc)
                logger.warning("打开串口 %s 失败: %s", candidate, exc)

        self.last_error = last_err or "未找到可用串口（/dev/ttyS0、/dev/serial0、/dev/ttyAMA0）"
        logger.error(self.last_error)
        self.mock = True
        self.connected = False

    def _read_loop(self) -> None:
        while not self._reader_stop.is_set() and self._ser:
            try:
                line = self._ser.readline()
                if not line:
                    continue
                text = line.decode("utf-8", errors="ignore").strip()
                if not text:
                    continue
                if text.startswith("{") and text.endswith("}"):
                    payload = json.loads(text)
                    vol = payload.get("vol")
                    if vol is not None:
                        self.voltage = float(vol)
                else:
                    logger.debug("ESP32: %s", text)
            except Exception:
                time.sleep(0.05)

    def send(self, var: str, val: int = 0) -> Dict[str, Any]:
        payload = {"var": var, "val": int(val)}
        raw = encode_command(var, val)
        self.last_command = payload
        if self.mock or self._ser is None:
            logger.info("mock 发送 %s", payload)
            return {"ok": True, "mock": True, "sent": payload}

        with self._lock:
            try:
                self._ser.write(raw)
                self._ser.flush()
                self.last_error = None
                logger.info("发送 %s", payload)
                return {"ok": True, "mock": False, "sent": payload, "port": self.port_name}
            except Exception as exc:  # pragma: no cover
                self.last_error = str(exc)
                logger.error("串口写入失败: %s", exc)
                return {"ok": False, "error": str(exc), "sent": payload}

    def command(self, name: str) -> Dict[str, Any]:
        key = name.strip().replace("-", "_").replace(" ", "_").lower()
        aliases = {
            "stopfb": "stop_fb",
            "stoplr": "stop_lr",
            "staylow": "stay_low",
            "lookup": "look_up",
            "lookdown": "look_down",
            "lookleft": "look_left",
            "lookright": "look_right",
            "actiona": "action_a",
            "actionb": "action_b",
            "actionc": "action_c",
            "initpos": "init_pos",
            "middlepos": "middle_pos",
            "handshake": "handshake",
        }
        key = aliases.get(key, key)
        if key == "stop":
            fb = self.send("move", MOVE["stop_fb"])
            lr = self.send("move", MOVE["stop_lr"])
            return {"ok": fb.get("ok") and lr.get("ok"), "sent": [fb.get("sent"), lr.get("sent")], "mock": self.mock}
        resolved = resolve_command(key)
        if not resolved:
            return {"ok": False, "error": f"未知指令: {name}"}
        var, val = resolved
        return self.send(var, val)

    def light(self, color: str) -> Dict[str, Any]:
        if color not in LIGHTS:
            return {"ok": False, "error": f"未知灯光: {color}"}
        return self.send("light", LIGHTS[color])

    def buzzer(self, on: bool) -> Dict[str, Any]:
        return self.send("buzzer", 1 if on else 0)

    def walk(self, seconds: float = 2.0) -> Dict[str, Any]:
        """前进一段时间后停止，用来让机器狗跑起来。"""
        start = self.command("forward")
        time.sleep(max(0.2, float(seconds)))
        stop = self.command("stop")
        return {"ok": True, "forward": start, "stop": stop, "seconds": seconds}

    def status(self) -> Dict[str, Any]:
        return {
            "connected": bool(self.connected and not self.mock),
            "mock": self.mock,
            "port": self.port_name or None,
            "baudrate": self.baudrate,
            "voltage": self.voltage,
            "last_command": self.last_command,
            "last_error": self.last_error,
        }

    def close(self) -> None:
        self._reader_stop.set()
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
        self.connected = False


_dog: Optional[WaveGo] = None
_dog_lock = threading.Lock()


def get_robot() -> WaveGo:
    global _dog
    with _dog_lock:
        if _dog is None:
            _dog = WaveGo()
        return _dog


def main() -> None:
    import argparse

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="AiDog WAVEGO 串口控制")
    parser.add_argument("action", nargs="?", default="status", help="指令名，例如 forward / walk / status")
    parser.add_argument("--seconds", type=float, default=2.0, help="walk 持续时间")
    parser.add_argument("--port", default=None, help="串口设备，默认自动探测")
    parser.add_argument("--mock", action="store_true", help="不连接硬件，只打印指令")
    args = parser.parse_args()

    dog = WaveGo(port=args.port, mock=True if args.mock else None)
    try:
        if args.action == "status":
            print(json.dumps(dog.status(), ensure_ascii=False, indent=2))
        elif args.action == "walk":
            print(json.dumps(dog.walk(args.seconds), ensure_ascii=False, indent=2))
        elif args.action.startswith("light:"):
            print(json.dumps(dog.light(args.action.split(":", 1)[1]), ensure_ascii=False))
        else:
            print(json.dumps(dog.command(args.action), ensure_ascii=False))
    finally:
        dog.close()


if __name__ == "__main__":
    main()
