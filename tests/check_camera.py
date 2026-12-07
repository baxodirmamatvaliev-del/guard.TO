"""Ruxsat berilgan kameradan bitta kadr o'qiladi; tasvir diskka yozilmaydi."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.fireguard.capture import test_connection


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=int, default=0)
    args = parser.parse_args()
    result = test_connection(args.index)
    import torch
    result['mps_available'] = torch.backends.mps.is_available()
    result['camera_index'] = args.index
    Path('output/validation').mkdir(parents=True, exist_ok=True)
    Path('output/validation/macbook-camera.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result))
