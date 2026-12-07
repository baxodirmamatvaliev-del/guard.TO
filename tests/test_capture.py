import multiprocessing as mp
import queue
import time
import unittest

import numpy as np
from src.fireguard.capture import FrameSlot


class CaptureTests(unittest.TestCase):
    def test_only_latest_frame_is_retained_and_high_resolution_is_bounded(self):
        slot = FrameSlot(mp.get_context('spawn'))
        slot.put_nowait((1., np.zeros((100, 100, 3), np.uint8)))
        slot.put_nowait((2., np.full((2160, 3840, 3), 12, np.uint8)))
        stamp, image = slot.get_nowait()
        self.assertEqual(stamp, 2.)
        self.assertEqual(image.shape, (1080, 1920, 3))
        self.assertTrue((image == 12).all())
        with self.assertRaises(queue.Empty):
            slot.get_nowait()

    def test_abandoned_writer_lock_cannot_block_monitor(self):
        slot = FrameSlot(mp.get_context('spawn'))
        slot.ready.set()
        slot.lock.acquire()
        start = time.monotonic()
        try:
            with self.assertRaises(queue.Empty):
                slot.get_nowait()
            self.assertLess(time.monotonic()-start, .5)
        finally:
            slot.lock.release()
