#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PYTHONUNBUFFERED=1
exec python3 "$ROOT/app.py" --host 0.0.0.0 --port "${AIDOG_PORT:-5000}" "$@"
