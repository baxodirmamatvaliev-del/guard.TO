import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.fireguard.cameras import CameraRegistry, authenticated_uri, validate_source


class CameraTests(unittest.TestCase):
    def test_network_secrets_are_neither_persisted_nor_returned(self):
        with tempfile.TemporaryDirectory() as folder:
            registry = CameraRegistry(Path(folder)/'cameras.json')
            camera = registry.add(dict(name='Hall', source='rtsp://admin:s3cret@host/live?token=hidden'))
            visible = json.dumps(camera.public()) + registry.path.read_text() + repr(camera)
            for secret in ['s3cret', 'hidden', 'admin', 'rtsp://']:
                self.assertNotIn(secret, visible)
            self.assertEqual(CameraRegistry(registry.path).items, {})

    def test_environment_registration_survives_without_source_value(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, FIREGUARD_CAM_1='rtsp://a:b@host/live'):
            path = Path(folder)/'cameras.json'
            camera = CameraRegistry(path).add(dict(name='Line', source_env='FIREGUARD_CAM_1'))
            self.assertNotIn('rtsp', path.read_text())
            restored = CameraRegistry(path).get(camera.id)
            self.assertEqual(restored.resolved_source(), 'rtsp://a:b@host/live')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_camera_index_and_invalid_protocol(self):
        self.assertEqual(validate_source('2'), 2)
        with self.assertRaises(ValueError):
            validate_source('file:///etc/passwd')
        with self.assertRaises(ValueError):
            validate_source(64)

    def test_reserved_characters_in_credentials(self):
        self.assertEqual(authenticated_uri('rtsp://[::1]:554/live', 'a@b', 'p:/?#'),
                         'rtsp://a%40b:p%3A%2F%3F%23@[::1]:554/live')
