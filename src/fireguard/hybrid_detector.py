"""Hybrid V3 natijasini mavjud Detection turiga moslaydi."""

from .detector import Detection
from .hybrid.engine import Engine
from .hybrid.models import Models
from .hybrid.verification import StreamVerifier, video_candidates


class HybridDetector:
    def __init__(self, config):
        self.models = Models(config)
        self.engine = Engine(self.models, config.verification)
        self.device = self.models.device
        self.stream = StreamVerifier(config.verification)

    def analyze(self, frame, references=(), *, context=None, timestamp=None):
        result, ev = self.engine.analyze(frame, references)
        boxes = result['detections']
        if context is not None:
            if timestamp is None:
                raise ValueError('Video verification requires a capture timestamp')
            candidates = video_candidates(result, ev, context.settings)
            boxes, _ = context.update(frame, candidates, ev, timestamp)
        detections = [Detection(box['class_name'].lower(), box.get('confidence'),
                      tuple(round(v) for v in box['xyxy']), box['source'])
                      for box in boxes]
        return detections, result['warnings']

    def predict(self, frame):
        import time
        return self.analyze(frame, context=self.stream, timestamp=time.monotonic())[0]

    def reset(self):
        self.stream.reset()
