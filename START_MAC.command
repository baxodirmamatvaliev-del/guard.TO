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
from src.fireguard.config import load_config

model = load_config('config.yaml').model
missing = [str(path) for path in {model.weights, model.smoke_weights, model.industrial_weights}
           if not path.is_file()]
if missing:
    raise SystemExit('Model fayli topilmadi: ' + ', '.join(missing))
PY
exec .venv/bin/python dashboard.py --config config.yaml --port 8765 --open
