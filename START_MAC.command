#!/bin/bash
# FireGuard AI mahalliy panelini ishga tushirish.
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -x .venv/bin/python ]]; then
  echo 'Python muhiti topilmadi. INSTALL_KO.md bo‘yicha o‘rnating.'
  read -r -p 'Yopish uchun Enter bosing... ' _
  exit 1
fi
.venv/bin/python - <<'PY'
import cv2, torch, ultralytics, yaml
from pathlib import Path
assert Path('models/yolo11n-smoke.pt').is_file()
assert Path('models/industrial-yolov8n.pt').is_file()
PY
open 'http://127.0.0.1:8765' || true
exec .venv/bin/python dashboard.py --config config.yaml --port 8765
