"""Sun'iy sahnalar faqat qoida regressiyasi; haqiqiy video metrikalari alohida."""

import unittest

import cv2
import numpy as np

from src.fireguard.hybrid.evidence import evidence
from src.fireguard.hybrid.verification import Candidate, StreamVerifier


class VerificationTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(17)
        texture = rng.integers(20, 150, (60, 80, 3), dtype=np.uint8)
        self.background = cv2.resize(texture, (320, 240), interpolation=cv2.INTER_NEAREST)
        self.box = dict(class_name='FIRE', confidence=.99, xyxy=[100, 65, 190, 190], source='test')

    def run_frames(self, frames, box=None, references=()):
        verifier, outputs = StreamVerifier(), []
        for index, frame in enumerate(frames):
            ev = evidence(frame, references)
            accepted, _ = verifier.update(frame, [box or self.box], ev, index*.5)
            outputs.append(accepted)
        return outputs

    def lamp(self, shift=0):
        image = self.background.copy()
        cv2.circle(image, (145, 125), 24, (0, 185, 255), -1)
        return np.clip(image.astype(int)+shift, 0, 255).astype(np.uint8)

    def flames(self, count=20):
        images = []
        for index in range(count):
            image = self.background.copy()
            tips = [(105, 180), (110+index%5*4, 130), (132, 74+index%4*17),
                    (148, 135-index%3*18), (175-index%4*5, 96), (185, 180)]
            cv2.fillPoly(image, [np.array(tips, np.int32)], (0, 170, 255))
            images.append(image)
        return images

    def test_confident_stationary_lamp_and_global_exposure_do_not_pass(self):
        self.assertFalse(any(self.run_frames([self.lamp() for _ in range(20)])))
        frames = [self.lamp((index%4-2)*5) for index in range(20)]
        self.assertFalse(any(self.run_frames(frames)))

    def test_blinking_led_does_not_pass(self):
        frames = [self.lamp() if index%2 else self.background.copy() for index in range(20)]
        self.assertFalse(any(self.run_frames(frames)))

    def test_dynamic_flame_can_appear_where_lamp_was_rejected(self):
        results = self.run_frames([self.lamp() for _ in range(12)]+self.flames())
        self.assertFalse(any(results[:12]))
        self.assertTrue(any(results[12:]))

    def test_deforming_skin_colored_object_is_not_a_flame_exclusion_zone(self):
        frames = self.flames()
        for frame in frames:
            active = (frame[:, :, 2] == 255) & (frame[:, :, 1] == 170)
            frame[active] = (120, 170, 230)
        self.assertFalse(any(self.run_frames(frames)))
        results = self.run_frames(frames+self.flames())
        self.assertTrue(any(results[len(frames):]))

    def test_static_translucent_plastic_is_not_smoke(self):
        image = self.background.copy()
        image[50:200, 70:250] = (.45*image[50:200, 70:250]+.55*230).astype(np.uint8)
        box = dict(class_name='SMOKE', confidence=None, xyxy=[70, 50, 250, 200], source='test')
        self.assertFalse(any(self.run_frames([image]*15, box, [self.background])))

    def test_growing_diffuse_veil_can_pass_without_an_upward_motion_rule(self):
        frames = []
        y, x = np.mgrid[:240, :320]
        for index in range(18):
            radius = 15+index*3
            alpha = .75*np.exp(-((x-155)**2+(y-125)**2)/(2*radius**2))
            image = self.background*(1-alpha[:, :, None])+235*alpha[:, :, None]
            frames.append(image.astype(np.uint8))
        box = dict(class_name='SMOKE', confidence=None, xyxy=[70, 40, 250, 210], source='test')
        self.assertTrue(any(self.run_frames(frames, box, [self.background])))

    def test_stream_state_is_independent_and_reset_discards_old_evidence(self):
        a, b = StreamVerifier(), StreamVerifier()
        for index, frame in enumerate(self.flames()):
            a.update(frame, [self.box], evidence(frame), index*.5)
        self.assertTrue(a.tracks)
        self.assertEqual(b.tracks, [])
        a.reset()
        self.assertEqual(a.tracks, [])
        accepted, audit = a.update(self.flames()[0], [self.box], evidence(self.flames()[0]), 11)
        self.assertEqual(accepted, [])
        self.assertEqual(audit[0]['temporal']['reason'], 'insufficient_video_evidence')

    def test_single_model_score_cannot_bypass_uncertain_camera_motion(self):
        rng = np.random.default_rng(21)
        verifier = StreamVerifier()
        track = Candidate(dict(class_name='SMOKE', confidence=.99, spatial_verified=False), 2)
        for index in range(5):
            track.observations.append(dict(timestamp=index*.5,
                gray=rng.integers(0, 255, (48, 48), np.uint8), mask=np.zeros((48, 48), np.uint8),
                change=.08, deformation=.9, coherence=.2, speed=2., support=0.,
                attenuation=index*.1, veil=.3, stable_camera=False))
        self.assertFalse(verifier.decide(track)[0])
        for observation in track.observations:
            observation['stable_camera'] = True
        self.assertTrue(verifier.decide(track)[0])

    def test_sparse_frames_keep_flame_evidence_but_not_a_lamp(self):
        frames = self.flames()
        verifier = StreamVerifier()
        verifier.update(frames[0], [self.box], evidence(frames[0]), 0.)
        accepted, _ = verifier.update(frames[3], [self.box], evidence(frames[3]), 2.)
        self.assertTrue(accepted)
        verifier = StreamVerifier()
        for stamp in [0., 2.]:
            accepted, _ = verifier.update(self.lamp(), [self.box], evidence(self.lamp()), stamp)
            self.assertEqual(accepted, [])
