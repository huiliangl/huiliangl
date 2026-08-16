#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AiDog 网页控制服务。

在树莓派上运行后，浏览器访问 http://<树莓派IP>:5000
"""

from __future__ import annotations

import argparse
import logging
import os
import time
from typing import Any, Dict, Optional

from flask import Flask, Response, jsonify, render_template, request

import info
from robot import WaveGo, get_robot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("aidog.app")

APP_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, template_folder=os.path.join(APP_DIR, "templates"), static_folder=os.path.join(APP_DIR, "static"))


def robot() -> WaveGo:
    return get_robot()


@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    payload = robot().status()
    payload.update(info.snapshot())
    payload["server_time"] = int(time.time())
    return jsonify(payload)


@app.route("/api/command", methods=["POST", "OPTIONS"])
def api_command():
    if request.method == "OPTIONS":
        return ("", 204)
    body: Dict[str, Any] = request.get_json(silent=True) or {}
    cmd = body.get("cmd") or body.get("action") or request.args.get("cmd")
    if not cmd:
        var = body.get("var")
        val = body.get("val")
        if var is None or val is None:
            return jsonify({"ok": False, "error": "缺少 cmd 或 var/val"}), 400
        return jsonify(robot().send(str(var), int(val)))
    return jsonify(robot().command(str(cmd)))


@app.route("/api/light", methods=["POST"])
def api_light():
    body = request.get_json(silent=True) or {}
    color = body.get("color") or request.args.get("color") or "off"
    return jsonify(robot().light(str(color)))


@app.route("/api/buzzer", methods=["POST"])
def api_buzzer():
    body = request.get_json(silent=True) or {}
    on = bool(body.get("on", True))
    return jsonify(robot().buzzer(on))


@app.route("/api/walk", methods=["POST"])
def api_walk():
    body = request.get_json(silent=True) or {}
    seconds = float(body.get("seconds", 2.0))
    return jsonify(robot().walk(seconds))


def _camera_frames():
    try:
        import cv2  # type: ignore
    except ImportError:
        return None
    source = int(os.environ.get("AIDOG_CAMERA", "0"))
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        return None

    def generate():
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            ok, jpg = cv2.imencode(".jpg", frame)
            if not ok:
                continue
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + jpg.tobytes() + b"\r\n"
            )

    return generate


@app.route("/video_feed")
def video_feed():
    frames = _camera_frames()
    if frames is None:
        return jsonify({"ok": False, "error": "摄像头不可用"}), 503
    return Response(frames(), mimetype="multipart/x-mixed-replace; boundary=frame")


def create_app(dog: Optional[WaveGo] = None) -> Flask:
    if dog is not None:
        import robot as robot_mod

        robot_mod._dog = dog
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="AiDog WAVEGO 网页控制")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=int(os.environ.get("AIDOG_PORT", "5000")))
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    if args.mock:
        os.environ["AIDOG_MOCK"] = "1"
    dog = get_robot()
    logger.info("AiDog 控制页: http://%s:%s  mock=%s connected=%s", args.host, args.port, dog.mock, dog.connected)
    app.run(host=args.host, port=args.port, threaded=True)


if __name__ == "__main__":
    main()
