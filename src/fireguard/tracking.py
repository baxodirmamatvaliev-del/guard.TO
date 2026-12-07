"""Har obyekt va sinf alohida tasdiqlanadi; eski qutilar yaratilmaydi."""

from dataclasses import dataclass

from .detector import Detection
from .temporal import DetectionState, TemporalAlert


def overlap(a, b):
    x1, y1, x2, y2 = a
    u1, v1, u2, v2 = b
    common = max(0, min(x2, u2)-max(x1, u1))*max(0, min(y2, v2)-max(y1, v1))
    return common/max(1, (x2-x1)*(y2-y1)+(u2-u1)*(v2-v1)-common)


@dataclass
class Track:
    box: Detection
    temporal: TemporalAlert
    last_seen: float


class DetectionTracker:
    def __init__(self, config):
        self.config, self.tracks, self.last_alert = config, [], {}

    def reset(self):
        self.tracks.clear()

    def update(self, detections, now):
        config = self.config
        self.tracks = [t for t in self.tracks if now-t.last_seen <= config.max_detection_gap_seconds]
        matched, visible, confirmed = set(), [], []
        state = DetectionState.CLEAR
        for box in sorted(detections, key=lambda b: -(b.confidence or 0)):
            candidates = [(overlap(t.box.xyxy, box.xyxy), i, t) for i, t in enumerate(self.tracks)
                          if i not in matched and t.box.label == box.label]
            score, index, track = max(candidates, key=lambda item: item[0], default=(0, -1, None))
            if score < .15:
                track = Track(box, TemporalAlert(config.confirm_seconds, config.cooldown_seconds,
                    config.max_detection_gap_seconds, config.min_positive_frames), now)
                self.tracks.append(track)
                index = len(self.tracks)-1
            matched.add(index)
            track.box, track.last_seen = box, now
            result = track.temporal.update(True, now)
            # Ikki haqiqiy kadrdan oldin tasodifiy quti ekranga chiqmaydi.
            if track.temporal.positive_frames >= 2:
                visible.append(box)
            if result.state == DetectionState.ALERT:
                state = DetectionState.ALERT
                last = self.last_alert.get(box.label, float('-inf'))
                if result.should_alert and now-last >= config.cooldown_seconds:
                    confirmed.append(box)
                    self.last_alert[box.label] = now
            elif state != DetectionState.ALERT:
                state = DetectionState.CHECKING
        for index, track in enumerate(self.tracks):
            if index in matched:
                continue
            result = track.temporal.update(False, now)
            if result.state == DetectionState.ALERT:
                state = DetectionState.ALERT
            elif state == DetectionState.CLEAR and result.state == DetectionState.CHECKING:
                state = DetectionState.CHECKING
        return visible, confirmed, state
