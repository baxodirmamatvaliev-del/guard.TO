"""Keshlangan bashorat emas: asl modellar va uchta mustaqil video holati."""

import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.fireguard.config import load_config
from src.fireguard.hybrid.verification import StreamVerifier
from src.fireguard.hybrid_detector import HybridDetector


if __name__ == '__main__':
    config = replace(load_config(ROOT/'config.yaml').model, device='mps')
    detector = HybridDetector(config)
    sources = ['macbook-normal', 'fire-posVideo2.871', 'smoke-testpos06.822']
    contexts = {name: StreamVerifier(config.verification) for name in sources}
    rows = {name: json.loads((ROOT/'output/detection-quality/frames'/name/'baseline.json').read_text())['frames'][:26]
            for name in sources}
    outputs, elapsed = {name: [] for name in sources}, []
    for index in range(max(map(len, rows.values()))):
        for name in sources:
            if index >= len(rows[name]):
                continue
            row = rows[name][index]
            frame = cv2.imread(str(ROOT/row['frame']))
            start = time.monotonic()
            boxes, _ = detector.analyze(frame, context=contexts[name], timestamp=row['timestamp'])
            elapsed.append(time.monotonic()-start)
            outputs[name].append([box.label for box in boxes])
    result = dict(device=detector.device, labels_per_frame=outputs,
                  weights_unchanged=detector.models.verify_weights(), seconds=elapsed,
                  backend_devices={key: model.predictor.device.type for key, (model, _, _) in detector.models.models.items()})
    path = ROOT/'output/detection-quality/live-model-pipeline.json'
    path.write_text(json.dumps(result, indent=2)+'\n')
    assert not any(outputs['macbook-normal']), 'Normal scene produced a verified box'
    assert any('fire' in labels for labels in outputs['fire-posVideo2.871']), 'Known kitchen fire not detected'
    assert any('smoke' in labels for labels in outputs['smoke-testpos06.822']), 'Known smoke not detected'
    assert result['weights_unchanged']
    assert set(result['backend_devices'].values()) == {'mps'}
    print('Real-model three-stream check passed; normal scene has no verified boxes.', flush=True)
