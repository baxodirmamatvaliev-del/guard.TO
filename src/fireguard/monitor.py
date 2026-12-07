"""Bitta model ishchisi, mustaqil kamera holatlari va chegaralangan navbatlar."""

import json
import queue
import threading
import time
from collections import deque
from dataclasses import asdict

from .alerts import AlertManager
from .capture import Capture
from .tracking import DetectionTracker
from .hybrid.verification import StreamVerifier


# Har kamera uchun kadr, holat va detektor dalillarini alohida saqlaydi.
class CameraSession:
    def __init__(self, camera, config):
        self.camera, self.config = camera, config
        self.capture = Capture(camera.resolved_source(), config.video.reconnect_delay_seconds)
        self.tracker = DetectionTracker(config.alert)
        self.verifier = StreamVerifier(config.model.verification)
        self.status, self.state = 'connecting', 'clear'
        self.jpeg, self.raw, self.reference = None, None, None
        self.last_frame, self.fps, self.processed = 0., 0., 0
        self.capture_seen = time.monotonic()
        self.warnings, self.detections = [], []
        self.request_reference = False
        self.reference_loaded = False

    def reset(self):
        self.tracker.reset()
        self.verifier.reset()
        self.reference = None
        self.reference_loaded = False
        self.request_reference = False
        self.state, self.detections = 'clear', []

    def public(self):
        age = time.monotonic()-self.last_frame if self.last_frame else None
        stale = self.status == 'connected' and age is not None and age > 8
        available = self.status == 'connected' and self.last_frame > 0 and not stale
        return dict(**self.camera.public(), status='stale' if stale else self.status,
            state=self.state if available else 'unknown',
            fps=round(self.fps, 1) if available else 0,
            frame_age=round(age, 1) if age is not None else None,
            frames_processed=self.processed, warnings=self.warnings,
            has_frame=self.jpeg is not None,
            detections=self.detections if not stale and self.status == 'connected' else [],
            reference_available=self.reference is not None)


# Kameralarni bitta ishchi oqimda kuzatadi va hodisalarni yozadi.
class Monitor:
    def __init__(self, config, registry):
        self.config, self.registry = config, registry
        for camera in registry.items.values():
            camera.enabled = False
        self.lock, self.stop = threading.RLock(), threading.Event()
        self.sessions, self.detectors = {}, {}
        self.loading, self.detector_errors = set(), set()
        self.events = deque(maxlen=200)
        if config.alert.event_log.exists():
            with config.alert.event_log.open() as handle:
                for line in deque(handle, maxlen=200):
                    try:
                        event = json.loads(line)
                        self.events.append(self.public_event(event))
                    except (ValueError, TypeError, KeyError):
                        continue
        self.alerts = AlertManager(config.alert.event_log, config.alert.snapshot_directory,
                                   config.alert.save_snapshot, config.alert.audible_bell)
        self.thread = threading.Thread(target=self.run, daemon=True, name='fireguard-inference')
        self.thread.start()

    @staticmethod
    def public_event(event):
        from pathlib import Path
        return dict(timestamp_utc=event['timestamp_utc'], camera_id=event.get('camera_id'),
            detections=[{key: box.get(key) for key in ('label', 'confidence', 'xyxy', 'source')}
                        for box in event.get('detections', [])],
            snapshot=Path(event['snapshot']).name if event.get('snapshot') else None)

    def start(self, camera):
        with self.lock:
            if camera.id in self.sessions:
                return
            self.sessions[camera.id] = CameraSession(camera, self.config)
            camera.enabled = True
            self.registry.save()

    def stop_camera(self, camera_id):
        with self.lock:
            session = self.sessions.pop(camera_id, None)
            camera = self.registry.get(camera_id)
            camera.enabled = False
            self.registry.save()
        if session:
            session.capture.close()

    def snapshot(self):
        with self.lock, self.registry.lock:
            cameras = [self.sessions[c.id].public() if c.id in self.sessions else
                dict(**c.public(), status='stopped', state='unknown', fps=0, detections=[], warnings=[])
                for c in self.registry.items.values()]
            return dict(cameras=cameras, events=list(reversed(self.events)),
                devices={kind: str(detector.device) for kind, detector in self.detectors.items()},
                loading=sorted(self.loading), detector_errors=sorted(self.detector_errors))

    def detector(self, kind):
        if kind in self.detectors:
            return self.detectors[kind]
        with self.lock:
            self.loading.add(kind)
        try:
            model, opencv = self.config.model, self.config.opencv
            if kind == 'hybrid':
                from .hybrid_detector import HybridDetector
                detector = HybridDetector(model)
            elif kind == 'yolo':
                from .detector import FireSmokeDetector
                detector = FireSmokeDetector(model.weights, model.confidence, model.iou,
                    model.image_size, model.device, model.target_labels)
            else:
                from .opencv_detector import OpenCVFireDetector
                detector = OpenCVFireDetector(opencv.min_area, opencv.hsv_lower,
                    opencv.hsv_upper, opencv.min_warm_pixel_ratio)
            with self.lock:
                self.detectors[kind] = detector
            return detector
        finally:
            with self.lock:
                self.loading.discard(kind)

    def run(self):
        while not self.stop.is_set():
            with self.lock:
                sessions = list(self.sessions.values())
            for session in sessions:
                if self.stop.is_set():
                    break
                try:
                    self.step(session)
                except Exception:
                    # Xato matnida URL bo'lishi mumkin: faqat xavfsiz holat qaytariladi.
                    with self.lock:
                        session.status = 'error'
                        session.reset()
                        session.warnings = ['Monitoring failed. Check model files, device and event storage.']
                        self.detector_errors.add(session.camera.detector)
            self.stop.wait(.01)

    # Bitta kameraning eng yangi kadrini tekshiradi va natijani yangilaydi.
    def step(self, session):
        import cv2
        from .hybrid.engine import annotate

        with self.lock:
            if self.sessions.get(session.camera.id) is not session:
                return
            if time.monotonic()-session.capture_seen > 12 and session.camera.kind != 'file':
                session.capture.close()
                session.capture = Capture(session.camera.resolved_source(), self.config.video.reconnect_delay_seconds)
                session.capture_seen = time.monotonic()
                session.status = 'connecting'
                session.reset()
            while True:
                try:
                    status, _ = session.capture.messages.get_nowait()
                    if status != session.status and status != 'connected':
                        session.reset()
                    session.status = status
                except queue.Empty:
                    break
            if session.status in ('disconnected', 'connecting', 'ended'):
                session.reset()
            try:
                stamp, frame = session.capture.frames.get_nowait()
            except queue.Empty:
                return
            session.capture_seen = stamp
            if session.status != 'connected' or time.monotonic()-stamp > 8:
                return
            if session.request_reference:
                session.reference = frame.copy()
                session.tracker.reset()
                session.verifier.reset()
                session.request_reference = False
                session.reference_loaded = True
            if not session.reference_loaded and session.camera.reference_path:
                image = cv2.imread(session.camera.reference_path)
                if image is None or image.size > 120_000_000:
                    raise ValueError('Reference image could not be decoded')
                session.reference = image
                session.reference_loaded = True
            reference = session.reference
        start = time.monotonic()
        detector = self.detector(session.camera.detector)
        if hasattr(detector, 'analyze'):
            detections, warnings = detector.analyze(frame, [reference] if reference is not None else (),
                context=session.verifier, timestamp=stamp)
        else:
            detections, warnings = detector.predict(frame), []
        elapsed = time.monotonic()-start
        with self.lock:
            if self.sessions.get(session.camera.id) is not session:
                return
            interrupted = False
            while True:
                try:
                    status, _ = session.capture.messages.get_nowait()
                    interrupted = interrupted or status != 'connected'
                    session.status = status
                except queue.Empty:
                    break
            if interrupted:
                session.reset()
                return
            # Bitta sekin inference eski natijani jonli deb ko'rsatmaydi.
            if time.monotonic()-stamp > 8:
                session.reset()
                session.status = 'stale'
                return
            visible, confirmed, state = session.tracker.update(detections, stamp)
            boxes = [dict(class_name=box.label.upper(), confidence=box.confidence, xyxy=box.xyxy)
                     for box in visible]
            rendered = annotate(frame, boxes)
            ok, encoded = cv2.imencode('.jpg', rendered, [cv2.IMWRITE_JPEG_QUALITY, 80])
            session.jpeg = encoded.tobytes() if ok else None
            session.raw = frame
            interval = stamp-session.last_frame if session.last_frame else elapsed
            if interval > self.config.alert.max_detection_gap_seconds:
                warnings = list(warnings) + ['Frame interval exceeds the temporal gap. Reduce camera load or validate a larger confirmation gap.']
            session.fps = 1/max(interval, .001)
            session.last_frame, session.state = stamp, state.value
            session.status = 'connected'
            session.processed += 1
            session.detections, session.warnings = [asdict(box) for box in visible], warnings
            self.detector_errors.discard(session.camera.detector)
            if confirmed:
                path = self.alerts.emit(rendered, confirmed, session.camera.id)
                from datetime import datetime, timezone
                event = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),
                    camera_id=session.camera.id, detections=[asdict(box) for box in confirmed],
                    snapshot=path.name if path else None)
                self.events.append(event)

    def close(self):
        self.stop.set()
        with self.lock:
            sessions = list(self.sessions.values())
            self.sessions.clear()
        for session in sessions:
            session.capture.close()
        self.thread.join(timeout=10)
