"""Yakka kamera ilovasini mavjud detektor va ogohlantirishlarga ulaydi."""

from __future__ import annotations

import logging
import queue
import time

from .alerts import AlertManager
from .capture import Capture
from .config import AppConfig
from .detector import FireSmokeDetector
from .opencv_detector import OpenCVFireDetector
from .tracking import DetectionTracker

LOGGER = logging.getLogger(__name__)


def build_detector(config, kind):
    model, opencv = config.model, config.opencv
    if kind == 'opencv':
        return OpenCVFireDetector(opencv.min_area, opencv.hsv_lower,
                                  opencv.hsv_upper, opencv.min_warm_pixel_ratio)
    if kind == 'yolo':
        return FireSmokeDetector(model.weights, model.confidence, model.iou,
                                 model.image_size, model.device, model.target_labels)
    if kind == 'hybrid':
        from .hybrid_detector import HybridDetector
        return HybridDetector(model)
    raise ValueError('Unsupported detector kind')


def run(config: AppConfig, headless: bool | None = None, detector_kind='opencv'):
    import cv2
    from .hybrid.engine import annotate

    display = config.video.display if headless is None else not headless
    detector = build_detector(config, detector_kind)
    tracker = DetectionTracker(config.alert)
    alerts = AlertManager(config.alert.event_log, config.alert.snapshot_directory,
                          config.alert.save_snapshot, config.alert.audible_bell)
    capture = Capture(config.video.source, config.video.reconnect_delay_seconds)
    failures, last_frame, previous = 0, time.monotonic(), None
    LOGGER.info('Monitoring on %s', detector.device)
    try:
        while True:
            ended = False
            while True:
                try:
                    status, _ = capture.messages.get_nowait()
                    if status != 'connected':
                        tracker.reset()
                        if hasattr(detector, 'reset'):
                            detector.reset()
                    ended = ended or status == 'ended'
                except queue.Empty:
                    break
            if ended:
                LOGGER.info('Video file ended')
                break
            try:
                stamp, frame = capture.frames.get(timeout=.1)
            except queue.Empty:
                if display and cv2.waitKey(1) & 0xFF in (ord('q'), 27):
                    break
                if time.monotonic()-last_frame < 12:
                    continue
                tracker.reset()
                if hasattr(detector, 'reset'):
                    detector.reset()
                capture.close()
                if failures >= config.video.reconnect_attempts:
                    raise RuntimeError('No fresh frames; reconnection attempts exhausted')
                failures += 1
                LOGGER.warning('Camera unavailable; reconnect attempt %d', failures)
                capture = Capture(config.video.source, config.video.reconnect_delay_seconds)
                last_frame = time.monotonic()
                continue
            failures, last_frame = 0, stamp
            if hasattr(detector, 'analyze'):
                detections, _ = detector.analyze(frame, context=detector.stream, timestamp=stamp)
            else:
                detections = detector.predict(frame)
            if time.monotonic()-stamp > 8:
                tracker.reset()
                if hasattr(detector, 'reset'):
                    detector.reset()
                continue
            visible, confirmed, state = tracker.update(detections, stamp)
            rendered = annotate(frame, [dict(class_name=d.label.upper(), confidence=d.confidence,
                                            xyxy=d.xyxy) for d in visible])
            fps = 1/max(.001, stamp-previous) if previous else 0
            previous = stamp
            cv2.putText(rendered, f'{state.value.upper()} | {fps:.1f} FPS', (12, rendered.shape[0]-12),
                        cv2.FONT_HERSHEY_SIMPLEX, .5, (240, 240, 240), 1)
            if confirmed:
                alerts.emit(rendered, confirmed)
            if display:
                cv2.imshow('FireGuard-AI', rendered)
                if cv2.waitKey(1) & 0xFF in (ord('q'), 27):
                    break
    finally:
        capture.close()
        if display:
            cv2.destroyAllWindows()
