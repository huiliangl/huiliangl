#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""树莓派运行状态。"""

from __future__ import annotations

import os
from typing import Any, Dict


def cpu_temp() -> str:
    path = "/sys/class/thermal/thermal_zone0/temp"
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read().strip()
        return str(round(float(raw) / 1000.0, 1))
    except Exception:
        return "--"


def cpu_use() -> str:
    try:
        import psutil  # type: ignore

        return str(psutil.cpu_percent(interval=0.1))
    except Exception:
        return "--"


def ram_use() -> str:
    try:
        import psutil  # type: ignore

        return str(psutil.virtual_memory().percent)
    except Exception:
        try:
            meminfo: Dict[str, int] = {}
            with open("/proc/meminfo", "r", encoding="utf-8") as handle:
                for line in handle:
                    key, value = line.split(":", 1)
                    meminfo[key] = int(value.strip().split()[0])
            total = meminfo.get("MemTotal", 0)
            available = meminfo.get("MemAvailable", meminfo.get("MemFree", 0))
            if total:
                return str(round((1 - available / total) * 100, 1))
        except Exception:
            pass
        return "--"


def hostname() -> str:
    return os.uname().nodename if hasattr(os, "uname") else "aidog"


def snapshot() -> Dict[str, Any]:
    return {
        "hostname": hostname(),
        "cpu_temp": cpu_temp(),
        "cpu_use": cpu_use(),
        "ram_use": ram_use(),
    }
