import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from src.fireguard.alerts import AlertManager
from src.fireguard.detector import Detection
from src.fireguard.hybrid.engine import annotate


class AlertTests(unittest.TestCase):
    def test_opencv_score_is_null_and_audio_path_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            manager = AlertManager(root/'events.jsonl', root, False, True)
            box = Detection('smoke', None, (10, 10, 50, 50), 'OpenCV veil evidence')
            with patch.object(manager, '_play_sound') as sound:
                manager.emit(np.zeros((80, 100, 3), np.uint8), [box], 'camera-a')
            sound.assert_called_once()
            event = json.loads((root/'events.jsonl').read_text())
            self.assertIsNone(event['detections'][0]['confidence'])
            self.assertEqual(event['camera_id'], 'camera-a')

    def test_box_colors_and_top_label_margin(self):
        frame = np.zeros((100, 160, 3), np.uint8)
        image = annotate(frame, [dict(class_name='FIRE', confidence=.7, xyxy=[10, 0, 50, 60]),
                                 dict(class_name='SMOKE', confidence=None, xyxy=[80, 0, 120, 60])])
        self.assertEqual(image.shape, (156, 160, 3))
        self.assertEqual(image[90, 10].tolist(), [0, 0, 255])
        self.assertEqual(image[90, 80].tolist(), [255, 0, 0])
        self.assertTrue((image[:56, :, 0] == 255).any())

    def test_macos_sound_is_nonblocking_and_does_not_overlap(self):
        manager = AlertManager(Path('unused'), Path('unused'), False, True)
        with patch('src.fireguard.alerts.sys.platform', 'darwin'), patch('src.fireguard.alerts.subprocess.Popen') as popen:
            popen.return_value.poll.return_value = None
            manager._play_sound(); manager._play_sound()
            popen.assert_called_once()
            self.assertEqual(popen.call_args.args[0][0], '/usr/bin/afplay')
