import json
import queue
import tempfile
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np

from src.fireguard.cameras import CameraRegistry
from src.fireguard.capture import test_connection
from src.fireguard.config import AlertConfig, AppConfig, ModelConfig, OpenCVConfig
from src.fireguard.monitor import Monitor


def make_clip(path, warm=False, seconds=4):
    # Xavfsiz sun'iy video faqat dastur yo'lini tekshiradi, aniqlikni emas.
    frame = np.zeros((120, 160, 3), np.uint8)
    if warm:
        frame[30:90, 30:100] = (0, 180, 255)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 12, (160, 120))
    if not writer.isOpened():
        raise RuntimeError('MJPG fixture encoder unavailable')
    for _ in range(12*seconds):
        writer.write(frame)
    writer.release()


class MonitorTests(unittest.TestCase):
    def test_recorded_sources_independent_alert_snapshot_history_and_eof(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a, b = root/'warm.avi', root/'dark.avi'
            make_clip(a, True); make_clip(b)
            probe = test_connection(str(a), timeout=5)
            self.assertTrue(probe['ok'], probe)
            config = AppConfig(root, ModelConfig(root/'unused.pt'),
                opencv=OpenCVConfig(min_area=100),
                alert=AlertConfig(confirm_seconds=.1, min_positive_frames=2,
                    max_detection_gap_seconds=.5, cooldown_seconds=30, audible_bell=False,
                    event_log=root/'events.jsonl', snapshot_directory=root/'snapshots'))
            registry = CameraRegistry(root/'cameras.json')
            ca = registry.add(dict(name='Warm fixture', kind='file', source=str(a), detector='opencv'))
            cb = registry.add(dict(name='Dark fixture', kind='file', source=str(b), detector='opencv'))
            monitor = Monitor(config, registry)
            try:
                monitor.start(ca); monitor.start(cb)
                end = time.monotonic()+9
                while not monitor.events and time.monotonic() < end:
                    time.sleep(.05)
                events = monitor.snapshot()['events']
                self.assertEqual(len(events), 1)
                self.assertEqual(events[0]['camera_id'], ca.id)
                self.assertTrue((root/'snapshots'/events[0]['snapshot']).is_file())
                stored = json.loads(config.alert.event_log.read_text().splitlines()[0])
                self.assertEqual(stored['camera_id'], ca.id)
                self.assertEqual(monitor.sessions[cb.id].state, 'clear')
                while time.monotonic() < end and any(s.status != 'ended' for s in monitor.sessions.values()):
                    time.sleep(.05)
                self.assertTrue(all(s.status == 'ended' for s in monitor.sessions.values()))
                self.assertTrue(all(c['state'] == 'unknown' for c in monitor.snapshot()['cameras']))
                monitor.stop_camera(ca.id)
                self.assertEqual(monitor.snapshot()['cameras'][0]['status'], 'stopped')
            finally:
                monitor.close()
            self.assertFalse(monitor.thread.is_alive())
            restored = Monitor(config, registry)
            try:
                self.assertEqual(restored.snapshot()['events'][0]['camera_id'], ca.id)
            finally:
                restored.close()

    def test_watchdog_restarts_stalled_capture_and_clears_confirmation(self):
        class FakeCapture:
            def __init__(self, *args):
                self.frames, self.messages, self.closed = queue.Queue(), queue.Queue(), False
            def close(self): self.closed = True
        with tempfile.TemporaryDirectory() as folder, patch('src.fireguard.monitor.Capture', FakeCapture):
            root = Path(folder)
            config = AppConfig(root, ModelConfig(root/'unused.pt'), alert=replace(AlertConfig(), event_log=root/'events'))
            registry = CameraRegistry(root/'cameras.json')
            camera = registry.add(dict(name='Watchdog', source=0))
            monitor = Monitor(config, registry)
            try:
                monitor.start(camera)
                with monitor.lock:
                    session = monitor.sessions[camera.id]
                    previous = session.capture
                    session.capture_seen = time.monotonic()-13
                    session.state, session.reference = 'alert', np.zeros((10, 10, 3), np.uint8)
                    monitor.step(session)
                    self.assertTrue(previous.closed)
                    self.assertIsNot(session.capture, previous)
                    self.assertEqual(session.state, 'clear')
                    self.assertIsNone(session.reference)
            finally:
                monitor.close()
