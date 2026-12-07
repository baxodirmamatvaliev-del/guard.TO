"""Asl vaznlar o'qiladi; CPU/MPS tanlovi ochiq ko'rsatiladi."""

import hashlib
import math
import os
from pathlib import Path

import numpy as np

from ..detector import choose_device


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def iou(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    overlap = np.maximum(np.minimum(a[2:], b[2:]) - np.maximum(a[:2], b[:2]), 0).prod()
    return float(overlap / max(1, np.prod(a[2:]-a[:2]) + np.prod(b[2:]-b[:2]) - overlap))


def nms(boxes, threshold=.5):
    pending = sorted(boxes, key=lambda box: -box['confidence'])
    kept = []
    while pending:
        box = pending.pop(0)
        kept.append(box)
        pending = [other for other in pending if other['class_name'] != box['class_name']
                   or iou(box['xyxy'], other['xyxy']) <= threshold]
    return kept


def starts(length, size):
    points = list(range(0, max(1, length-size+1), max(1, round(size*.8))))
    return sorted(set(points + [max(0, length-size)]))


class Models:
    def __init__(self, config):
        os.environ.setdefault('YOLO_OFFLINE', 'true')
        os.environ.setdefault('YOLO_AUTOINSTALL', 'false')
        os.environ.setdefault('YOLO_CONFIG_DIR', str(Path(__file__).resolve().parents[3]/'data/ultralytics'))
        from ultralytics import YOLO

        self.device = choose_device(config.device)
        self.imgsz, self.tiled = config.image_size, config.tiled
        self.models, self.metadata = {}, {}
        paths = {'industrial': (config.industrial_weights, {'fire', 'smoke'}, .1),
                 'smoke_v2': (config.smoke_weights, {'smoke'}, .05)}
        for key, (path, classes, threshold) in paths.items():
            path = path.resolve(strict=True)
            model = YOLO(str(path), task='detect')
            names = {int(k): str(v).strip().lower() for k, v in model.names.items()}
            if set(names.values()) != classes:
                raise ValueError(f'Model class mapping mismatch: {key}')
            self.models[key] = (model, names, threshold)
            self.metadata[key] = dict(sha256=digest(path), classes=names, path=str(path))

    def predict(self, image):
        h, w = image.shape[:2]
        size = max(640, math.ceil(max(h, w)/3))
        windows = [(0, 0, w, h)]
        if self.tiled and (h > size or w > size):
            windows += [(x, y, min(w, x+size), min(h, y+size))
                        for y in starts(h, size) for x in starts(w, size)]
        candidates = []
        for key, (model, names, threshold) in self.models.items():
            individual = []
            for x, y, x2, y2 in windows:
                result = model.predict(image[y:y2, x:x2].copy(), imgsz=self.imgsz,
                    conf=threshold, device=self.device, rect=False, iou=.5, max_det=300,
                    save=False, save_txt=False, save_crop=False, show=False, verbose=False)[0]
                for bx1, by1, bx2, by2, score, cls in result.boxes.data.detach().cpu().tolist():
                    if not np.isfinite([bx1, by1, bx2, by2, score]).all():
                        continue
                    coords = [max(0, bx1+x), max(0, by1+y), min(w, bx2+x), min(h, by2+y)]
                    if coords[2] <= coords[0] or coords[3] <= coords[1]:
                        continue
                    individual.append(dict(class_name=names[int(cls)].upper(), confidence=score,
                        xyxy=coords, source=key, class_id=int(cls)))
            candidates.extend(nms(individual))
        return candidates

    def verify_weights(self):
        return all(digest(item['path']) == item['sha256'] for item in self.metadata.values())
