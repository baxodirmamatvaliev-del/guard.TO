import unittest
from dataclasses import replace

from src.fireguard.config import AlertConfig
from src.fireguard.detector import Detection
from src.fireguard.tracking import DetectionTracker


class TrackingTests(unittest.TestCase):
    def setUp(self):
        self.config = replace(AlertConfig(), confirm_seconds=1, min_positive_frames=3,
                              max_detection_gap_seconds=.6, cooldown_seconds=10)
        self.fire = Detection('fire', .9, (0, 0, 50, 50))
        self.smoke = Detection('smoke', .8, (0, 0, 50, 50))

    def test_alternating_labels_do_not_confirm(self):
        tracker = DetectionTracker(self.config)
        for index, box in enumerate([self.fire, self.smoke]*4):
            self.assertEqual(tracker.update([box], index*.5)[1], [])

    def test_distant_objects_do_not_combine(self):
        tracker = DetectionTracker(self.config)
        for index in range(4):
            box = replace(self.fire, xyxy=(index*100, 0, index*100+50, 50))
            self.assertEqual(tracker.update([box], index*.5)[1], [])

    def test_cameras_and_classes_have_independent_confirmation(self):
        a, b = DetectionTracker(self.config), DetectionTracker(self.config)
        self.assertEqual(a.update([self.fire], 0)[0], [])
        a.update([self.fire], .5)
        self.assertEqual(a.update([self.fire], 1)[1], [self.fire])
        self.assertEqual(b.update([self.fire], 1)[1], [])
        self.assertEqual(a.update([self.smoke], 1.5)[1], [])

    def test_gap_and_disconnect_reset_without_fabricated_boxes(self):
        tracker = DetectionTracker(self.config)
        tracker.update([self.fire], 0)
        tracker.update([self.fire], .5)
        self.assertEqual(tracker.update([], .7)[0], [])
        self.assertEqual(tracker.update([self.fire], 1.2)[1], [])
        tracker.reset()
        self.assertEqual(tracker.update([self.fire], 1.7)[1], [])

    def test_persistent_detection_and_cooldown(self):
        tracker = DetectionTracker(self.config)
        for stamp in [0, .5]:
            self.assertEqual(tracker.update([self.fire], stamp)[1], [])
        self.assertEqual(tracker.update([self.fire], 1)[1], [self.fire])
        self.assertEqual(tracker.update([self.fire], 1.5)[1], [])

    def test_short_gap_preserves_alert_state_without_reusing_boxes(self):
        tracker = DetectionTracker(self.config)
        for stamp in [0, .5, 1]:
            tracker.update([self.fire], stamp)
        visible, confirmed, state = tracker.update([], 1.2)
        self.assertEqual((visible, confirmed, state.value), ([], [], 'alert'))
        self.assertEqual(tracker.update([], 1.7)[2].value, 'clear')
