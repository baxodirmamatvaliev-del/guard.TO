"""Faqat 10 asl CCTV suratida tekshiruv; video aniqligi deb talqin qilinmaydi."""

import argparse
import json
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2
from src.fireguard.config import load_config
from src.fireguard.hybrid.engine import annotate
from src.fireguard.hybrid_detector import HybridDetector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--images', type=Path, default=Path('../Smoke/results/cctv_comparison/originals'))
    parser.add_argument('--output', type=Path, default=Path('output/validation/images'))
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--tiled', action='store_true')
    parser.add_argument('--image-size', type=int, default=640)
    parser.add_argument('--reference', type=Path, action='append', default=[])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    config = replace(load_config('config.yaml').model, device=args.device,
                     tiled=args.tiled, image_size=args.image_size)
    detector = HybridDetector(config)
    references = [cv2.imread(str(path)) for path in args.reference]
    if any(image is None for image in references):
        raise ValueError('Reference could not be decoded')
    rows = []
    for path in sorted(args.images.glob('*.jpg')):
        frame = cv2.imread(str(path))
        start = time.monotonic()
        boxes, warnings = detector.analyze(frame, references)
        seconds = time.monotonic()-start
        rendered = annotate(frame, [dict(class_name=b.label.upper(), confidence=b.confidence,
                                        xyxy=b.xyxy) for b in boxes])
        if not cv2.imwrite(str(args.output/path.name), rendered):
            raise RuntimeError('Could not write evaluation image')
        rows.append(dict(image=path.name, detections=[asdict(b) for b in boxes],
                         seconds=round(seconds, 3), warnings=warnings))
        print(path.name, len(boxes), f'{seconds:.2f}s', flush=True)
    result = dict(device=detector.device, image_size=args.image_size, tiled=args.tiled,
        references=[str(p) for p in args.reference], models=detector.models.metadata,
        weights_unchanged=detector.models.verify_weights(), images=rows,
        limitations='Development images, no held-out accuracy claim. No real CCTV video, alarm latency or false alarms/hour validation.')
    (args.output/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    assert len(rows) == 10, 'Expected the 10 original CCTV images'
    assert result['weights_unchanged']


if __name__ == '__main__':
    main()
