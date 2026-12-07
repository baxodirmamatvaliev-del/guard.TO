"""Har kamera uchun qisqa dinamik dalil: statik chiroq yoki devor quti chiqarmaydi."""

from collections import deque
from dataclasses import dataclass, field

import cv2
import numpy as np

from ..config import VerificationConfig
from .evidence import crop_map
from .engine import appearance
from .models import iou
from .motion import SceneMotion, scaled_box


def video_candidates(result, ev, settings):
    candidates = [dict(box, spatial_verified=True) for box in result['detections']]
    # Bitta model tutunni ko'rsa ham tekshirish mumkin; kuchli video dalili shart.
    for box in result['model_candidates']:
        if box['accepted'] or box['class_name'] != 'SMOKE' or box['confidence'] < settings.smoke_confidence:
            continue
        if appearance(box['xyxy'], ev)['neutral_fraction'] < .35:
            continue
        if any(other['class_name'] == 'SMOKE' and iou(box['xyxy'], other['xyxy']) > .5 for other in candidates):
            continue
        candidates.append(dict(box, spatial_verified=False))
    return candidates


@dataclass
class Candidate:
    box: dict
    timestamp: float
    observations: deque = field(default_factory=lambda: deque(maxlen=12))


def patch(field, box, maps):
    x1, y1, x2, y2 = scaled_box(box, maps)
    return field[y1:y2, x1:x2]


def difference(previous, current):
    a, b = previous['gray'], current['gray']
    aligned_mask, aligned_gray = previous['mask'], a
    shift, response = cv2.phaseCorrelate(a.astype(np.float32), b.astype(np.float32))
    if response > .3 and np.linalg.norm(shift) < 12:
        matrix = np.float32([[1, 0, shift[0]], [0, 1, shift[1]]])
        aligned_gray = cv2.warpAffine(a, matrix, (48, 48), borderMode=cv2.BORDER_REFLECT)
        aligned_mask = cv2.warpAffine(aligned_mask, matrix, (48, 48), flags=cv2.INTER_NEAREST)
    union = (aligned_mask > 0) | (current['mask'] > 0)
    shape = float(np.mean((aligned_mask > 0)[union] != (current['mask'] > 0)[union])) if union.any() else 0.
    aa, bb = aligned_gray.astype(float).ravel(), b.astype(float).ravel()
    aa -= aa.mean(); bb -= bb.mean()
    correlation = float(np.dot(aa, bb)/max(1, np.linalg.norm(aa)*np.linalg.norm(bb)))
    return shape, correlation


class StreamVerifier:
    def __init__(self, settings=None):
        self.settings = settings or VerificationConfig()
        self.scene, self.tracks = SceneMotion(), []
        self.last_timestamp = None

    def reset(self):
        self.scene.reset()
        self.tracks.clear()
        self.last_timestamp = None

    def describe(self, box, ev, motion, timestamp):
        coords = box['xyxy']
        gray_patch = patch(motion['gray'], coords, motion)
        if gray_patch.size < 9:
            return None
        field = ev['warm'] if box['class_name'] == 'FIRE' else ev['mask'] > 0
        mask = crop_map(field, coords, ev).astype(np.uint8)
        if not mask.size:
            return None
        if box['class_name'] == 'FIRE' and mask.mean() < .02:
            return None
        flow = patch(motion['flow'], coords, motion).reshape(-1, 2)
        median = np.median(flow, axis=0)
        magnitude = np.linalg.norm(flow, axis=1)
        deformation = np.linalg.norm(flow-median, axis=1)
        coherence = float(np.linalg.norm(median)/max(.05, np.mean(magnitude)))
        color = crop_map(ev['small'], coords, ev)
        ycrcb = cv2.cvtColor(color, cv2.COLOR_BGR2YCrCb)
        hsv = cv2.cvtColor(color, cv2.COLOR_BGR2HSV)
        warm = crop_map(ev['warm'], coords, ev)
        skin = ((ycrcb[:, :, 1] >= 133) & (ycrcb[:, :, 1] <= 173)
                & (ycrcb[:, :, 2] >= 77) & (ycrcb[:, :, 2] <= 127))
        denominator = max(1, int(warm.sum()))
        return dict(timestamp=timestamp,
            mask=cv2.resize(mask, (48, 48), interpolation=cv2.INTER_NEAREST),
            gray=cv2.resize(gray_patch, (48, 48), interpolation=cv2.INTER_AREA),
            area=float(mask.sum()), support=float(mask.mean()),
            change=float(np.mean(patch(motion['delta'], coords, motion))),
            attenuation=float(np.mean(patch(motion['attenuation'], coords, motion))),
            veil=float(np.mean(patch(motion['veil'], coords, motion))),
            stable_camera=motion['stable_camera'],
            skin_fraction=float((skin & warm).sum()/denominator),
            saturated_flame_fraction=float(((hsv[:, :, 1] >= 160) & warm).sum()/denominator),
            speed=float(np.mean(magnitude)), coherence=coherence,
            deformation=float(np.mean(deformation > .2)))

    def decide(self, track):
        rows = list(track.observations)
        settings = self.settings
        duration = rows[-1]['timestamp']-rows[0]['timestamp'] if rows else 0.
        sparse_fire = (track.box['class_name'] == 'FIRE' and len(rows) == 2
                       and duration >= max(1.5, settings.min_seconds))
        if ((len(rows) < settings.min_samples and not sparse_fire) or duration < settings.min_seconds):
            return False, dict(reason='insufficient_video_evidence', samples=len(rows))
        pairs = [difference(a, b) for a, b in zip(rows, rows[1:])]
        shape = float(np.median([p[0] for p in pairs]))
        correlation = float(np.median([p[1] for p in pairs]))
        change = float(np.median([r['change'] for r in rows[1:]]))
        deformation = float(np.median([r['deformation'] for r in rows[1:]]))
        rigid = (np.median([r['coherence'] for r in rows[1:]]) > .85
                 and np.median([r['speed'] for r in rows[1:]]) > .4 and correlation > .96)
        features = dict(shape_change=shape, texture_correlation=correlation,
                        local_change=change, nonrigid_fraction=deformation, rigid_motion=bool(rigid))
        if track.box['class_name'] == 'FIRE':
            weak = (track.box.get('confidence') or 0) < .6
            dynamic = (shape >= (.10 if weak else .06) and change >= .006
                       and correlation < .995 and deformation >= .03)
            if sparse_fire:
                dynamic = shape >= .2 and change >= .02 and correlation < .9 and deformation >= .2
            skin_like = np.median([r['skin_fraction'] for r in rows]) > .65
            flame_color = np.median([r['saturated_flame_fraction'] for r in rows]) >= .12
            dynamic = dynamic and (not skin_like or flame_color)
            features.update(skin_like=bool(skin_like), flame_color=bool(flame_color))
            return bool(dynamic and not rigid), dict(features, reason='flame_shape_dynamics')
        supported = max(r['support'] for r in rows) >= .12
        veil_change = np.ptp([r['attenuation'] for r in rows]) >= .03
        diffusion = ((supported and shape >= .07 and change >= .004)
                     or (deformation >= .08 and change >= .01 and correlation < .99)
                     or (supported and veil_change and change >= .004))
        if not track.box.get('spatial_verified', True):
            changing_background = max(r['veil'] for r in rows) >= .15 and veil_change
            diffusion = (deformation >= .15 and change >= .01 and correlation < .98
                         and changing_background)
            stable_background = rows[-1]['stable_camera'] and sum(r['stable_camera'] for r in rows[-3:]) >= 2
            diffusion = diffusion and stable_background
            features['stable_background'] = bool(stable_background)
            features['background_veil'] = bool(changing_background)
        return bool(diffusion and not rigid), dict(features, reason='smoke_diffusion_and_background')

    def update(self, frame, boxes, ev, timestamp):
        if self.last_timestamp is not None:
            if timestamp <= self.last_timestamp or timestamp-self.last_timestamp > self.settings.max_gap_seconds:
                self.reset()
        self.last_timestamp = timestamp
        motion = self.scene.update(frame, boxes, timestamp)
        if motion['cut']:
            self.tracks.clear()
        self.tracks = [t for t in self.tracks if timestamp-t.timestamp <= self.settings.max_gap_seconds]
        accepted, audit, used = [], [], set()
        for box in sorted(boxes, key=lambda b: -(b.get('confidence') or 0))[:64]:
            matches = [(iou(t.box['xyxy'], box['xyxy']), index, t) for index, t in enumerate(self.tracks)
                       if index not in used and t.box['class_name'] == box['class_name']]
            score, index, track = max(matches, key=lambda row: row[0], default=(0, -1, None))
            if score < .15:
                if len(self.tracks) >= 64:
                    continue
                track = Candidate(box, timestamp)
                self.tracks.append(track)
                index = len(self.tracks)-1
            used.add(index)
            track.box, track.timestamp = box, timestamp
            observation = self.describe(box, ev, motion, timestamp)
            if observation is None:
                continue
            track.observations.append(observation)
            while track.observations and timestamp-track.observations[0]['timestamp'] > self.settings.window_seconds:
                track.observations.popleft()
            ok, features = self.decide(track)
            audit.append(dict(box, verified=ok, temporal=features))
            if ok:
                accepted.append(box)
        return accepted, audit
