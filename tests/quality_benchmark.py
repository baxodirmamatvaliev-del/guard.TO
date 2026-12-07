"""Haqiqiy videolar: bir xil kadr va model natijasi bilan oldin/keyin o'lchov."""

import argparse
import hashlib
import importlib.util
import json
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.fireguard.config import load_config
from src.fireguard.detector import Detection
from src.fireguard.hybrid.models import Models

OUT = ROOT/'output/detection-quality'

# Yorliqlar faqat baholashda; ishlab turgan detektor bu jadvalni import qilmaydi.
CLIPS = [
    ('fire-negsVideo2.859.avi', 'dev', 'night_junction', False, False),
    ('fire-negsVideo3.860.avi', 'dev', 'night_junction', False, False),
    ('fire-negsVideo5.862.avi', 'holdout', 'playground', False, False),
    ('smoke-testneg01.807.avi', 'holdout', 'tree', False, False),
    ('smoke-testneg02.808.avi', 'holdout', 'parking_people', False, False),
    ('smoke-testneg05.811.avi', 'holdout', 'reeds', False, False),
    ('smoke-testneg06.812.avi', 'holdout', 'motorway', False, False),
    ('smoke-testneg08.814.avi', 'dev', 'flags', False, False),
    ('macbook-normal.avi', 'dev', 'macbook_cafe', False, False),
    ('fire-posVideo1.868.avi', 'holdout', 'burning_train', True, True),
    ('fire-posVideo2.871.avi', 'dev', 'kitchen_pan', True, None),
    ('fire-posVideo3.872.avi', 'holdout', 'ground_flames', True, None),
    ('fire-posVideo10.869.avi', 'holdout', 'forest_fire', True, True),
    ('smoke-testpos01.817.avi', 'holdout', 'garden_smoke', False, True),
    ('smoke-testpos06.822.avi', 'dev', 'courtyard_bucket', False, True),
    ('smoke-testpos07.823.avi', 'dev', 'courtyard_bucket', False, True),
    ('smoke-testpos08.824.avi', 'holdout', 'garden_flare', None, True),
    ('fire-negsVideo7.864.avi', 'test', 'unseen_negative7', False, False),
    ('fire-negsVideo9.866.avi', 'test', 'unseen_negative9', False, False),
    ('smoke-testneg03.809.avi', 'test', 'unseen_smoke_negative3', False, False),
    ('smoke-testneg09.815.avi', 'holdout', 'motorway', False, False),
    ('fire-posVideo4.873.avi', 'test', 'unseen_fire4', True, None),
    ('fire-posVideo6.875.avi', 'test', 'field_fire', True, True),
    ('smoke-testpos09.825.avi', 'test', 'unseen_smoke9', None, True),
    ('smoke-testpos13.829.avi', 'test', 'unseen_smoke13', None, True),
    ('smoke-testneg04.810.avi', 'lockbox', 'reserved_normal4', False, False),
    ('fire-posVideo9.878.avi', 'lockbox', 'reserved_fire9', True, None),
    ('smoke-testpos10.826.avi', 'lockbox', 'reserved_smoke10', None, True),
]


def frozen_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def collect(args):
    config = load_config(ROOT/'config.yaml')
    baseline_alert = load_config(OUT/'baseline/config.yaml').alert
    models = Models(replace(config.model, device=args.device))
    before = frozen_module('src.fireguard.hybrid._baseline', OUT/'baseline/src/fireguard/hybrid/engine.py')
    tracking = frozen_module('src.fireguard._baseline_tracking', OUT/'baseline/src/fireguard/tracking.py')

    class Recorder:
        def predict(self, image):
            self.last = models.predict(image)
            return self.last
    recorder = Recorder()
    engine = before.Engine(recorder)
    manifest = []
    for name, split, group, fire, smoke in CLIPS:
        path, folder = OUT/'footage'/name, OUT/'frames'/Path(name).stem
        folder.mkdir(parents=True, exist_ok=True)
        cache_path = folder/'baseline.json'
        if cache_path.exists():
            manifest.append(json.loads(cache_path.read_text()))
            continue
        capture = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
        if not capture.isOpened():
            raise RuntimeError(f'Cannot decode evaluation clip: {name}')
        fps = capture.get(cv2.CAP_PROP_FPS)
        total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        step = max(1, round(fps/args.sample_fps))
        tracker, rows, index = tracking.DetectionTracker(baseline_alert), [], 0
        try:
            while index < min(total, int(args.seconds*fps)):
                ok, frame = capture.read()
                if not ok:
                    break
                if index % step == 0:
                    stamp = index/fps
                    frame_path = folder/f'{len(rows):04d}.png'
                    assert cv2.imwrite(str(frame_path), frame)
                    start = time.monotonic()
                    result, _ = engine.analyze(frame)
                    seconds = time.monotonic()-start
                    boxes = [Detection(b['class_name'].lower(), b.get('confidence'),
                             tuple(round(v) for v in b['xyxy']), b['source']) for b in result['detections']]
                    visible, alerts, state = tracker.update(boxes, stamp)
                    rows.append(dict(frame=str(frame_path.relative_to(ROOT)), timestamp=stamp,
                        raw=recorder.last, spatial=result['detections'], visible=[asdict(b) for b in visible],
                        alerts=[asdict(b) for b in alerts], state=state.value, seconds=seconds))
                index += 1
        finally:
            capture.release()
        item = dict(name=name, split=split, group=group, expected=dict(fire=fire, smoke=smoke),
            source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            fps=fps, sample_period=step/fps, duration=min(index/fps, args.seconds), frames=rows)
        cache_path.write_text(json.dumps(item, indent=2)+'\n')
        manifest.append(item)
        print(name, len(rows), 'frames, baseline boxes', sum(len(r['visible']) for r in rows), flush=True)
    output = dict(clips=manifest, model_metadata=models.metadata, weights_unchanged=models.verify_weights(),
        sample_fps=args.sample_fps, seconds_limit=args.seconds,
        label_policy='Visually reviewed clip-level class presence. Unknown classes excluded; not box-IoU/AP ground truth.',
        limitations='Development/holdout scene groups separated here; checkpoint training overlap with public datasets is unknown.')
    (OUT/'baseline-results.json').write_text(json.dumps(output, indent=2)+'\n')


def metrics(clips, output_key):
    counts = dict(false_boxes=0, false_positive_frames=0, negative_class_frames=0,
                  missed_positive_frames=0, positive_class_frames=0, true_positive_frames=0,
                  false_alerts=0, missed_positive_clips=0, positive_clip_classes=0,
                  missed_alert_clip_classes=0)
    details = []
    for clip in clips:
        visible_labels, alert_labels = set(), set()
        per_clip = dict(name=clip['name'], expected=clip['expected'], false_boxes=0,
                        first_visible={}, first_alert={})
        for row in clip['frames']:
            data = row if output_key == 'baseline' else row[output_key]
            labels = {b['label'] for b in data['visible']}
            alarms = {b['label'] for b in data['alerts']}
            for label in labels:
                per_clip['first_visible'].setdefault(label, row['timestamp'])
            for label in alarms:
                per_clip['first_alert'].setdefault(label, row['timestamp'])
            visible_labels.update(labels); alert_labels.update(alarms)
            for label, present in clip['expected'].items():
                if present is False:
                    false = sum(b['label'] == label for b in data['visible'])
                    counts['false_boxes'] += false
                    per_clip['false_boxes'] += false
                    counts['false_positive_frames'] += int(label in labels)
                    counts['negative_class_frames'] += 1
                    counts['false_alerts'] += sum(b['label'] == label for b in data['alerts'])
                elif present is True:
                    counts['missed_positive_frames'] += int(label not in labels)
                    counts['positive_class_frames'] += 1
                    counts['true_positive_frames'] += int(label in labels)
        for label, present in clip['expected'].items():
            if present is True:
                counts['positive_clip_classes'] += 1
                counts['missed_positive_clips'] += int(label not in visible_labels)
                counts['missed_alert_clip_classes'] += int(label not in alert_labels)
        details.append(per_clip)
    tp, fp = counts['true_positive_frames'], counts['false_positive_frames']
    # Uchqun/tutunning aniq boshlanishi va qutilari belgilanmagan: bu AP/recall emas.
    counts['positive_clip_frame_coverage'] = tp/max(1, counts['positive_class_frames'])
    counts['positive_clip_frames_without_detection'] = counts.pop('missed_positive_frames')
    counts['positive_clip_class_frames'] = counts.pop('positive_class_frames')
    counts['positive_clip_frames_with_detection'] = counts.pop('true_positive_frames')
    counts['clips'] = details
    return counts


def replay(args):
    from src.fireguard.hybrid.engine import Engine
    from src.fireguard.hybrid.verification import StreamVerifier, video_candidates
    from src.fireguard.tracking import DetectionTracker
    config = load_config(ROOT/'config.yaml')
    baseline_alert = load_config(OUT/'baseline/config.yaml').alert
    baseline = json.loads((OUT/'baseline-results.json').read_text())
    clips = [c for c in baseline['clips'] if args.split == 'all' or c['split'] == args.split]

    class Replay:
        def predict(self, _): return self.raw
    replay = Replay()
    engine = Engine(replay, config.model.verification)
    for clip in clips:
        if args.stride > 1:
            old = frozen_module('src.fireguard._slower_baseline_tracking', OUT/'baseline/src/fireguard/tracking.py')
            baseline_tracker = old.DetectionTracker(baseline_alert)
            clip['frames'] = clip['frames'][::args.stride]
            for row in clip['frames']:
                boxes = [Detection(b['class_name'].lower(), b.get('confidence'),
                         tuple(round(v) for v in b['xyxy']), b['source']) for b in row['spatial']]
                visible, alerts, state = baseline_tracker.update(boxes, row['timestamp'])
                row.update(visible=[asdict(b) for b in visible], alerts=[asdict(b) for b in alerts], state=state.value)
        verifier, tracker = StreamVerifier(config.model.verification), DetectionTracker(config.alert)
        for row in clip['frames']:
            frame = cv2.imread(str(ROOT/row['frame']))
            replay.raw = row['raw']
            start = time.monotonic()
            result, ev = engine.analyze(frame)
            boxes, audit = verifier.update(frame, video_candidates(result, ev, verifier.settings), ev, row['timestamp'])
            detections = [Detection(b['class_name'].lower(), b.get('confidence'),
                          tuple(round(v) for v in b['xyxy']), b['source']) for b in boxes]
            visible, alerts, state = tracker.update(detections, row['timestamp'])
            row['after'] = dict(visible=[asdict(b) for b in visible], alerts=[asdict(b) for b in alerts],
                               state=state.value, audit=audit, filter_seconds=time.monotonic()-start)
        print(clip['name'], 'after boxes', sum(len(r['after']['visible']) for r in clip['frames']), flush=True)
    result = dict(split=args.split, stride=args.stride, before=metrics(clips, 'baseline'), after=metrics(clips, 'after'), clips=clips)
    suffix = f'-stride{args.stride}' if args.stride > 1 else ''
    (OUT/f'comparison-{args.split}{suffix}.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({key: {k:v for k,v in result[key].items() if k != 'clips'} for key in ['before','after']}, indent=2))


def stills(args):
    from src.fireguard.hybrid.engine import Engine, annotate
    config = load_config(ROOT/'config.yaml')
    models = Models(replace(config.model, device=args.device))
    old = frozen_module('src.fireguard.hybrid._baseline_stills', OUT/'baseline/src/fireguard/hybrid/engine.py')
    class Replay:
        def predict(self, _): return self.raw
    replay = Replay()
    before, after = old.Engine(replay), Engine(replay, config.model.verification)
    source = ROOT.parent/'Smoke/results/cctv_comparison/originals'
    references = [cv2.imread(str(source/name)) for name in
                  ['dec03_A_01.jpg', 'dec03_A_02.jpg', 'dec03_A_03.jpg', 'dec03_B_01.jpg']]
    rows = []
    folder = OUT/'factory-stills'
    folder.mkdir(exist_ok=True)
    for path in sorted(source.glob('*.jpg')):
        frame = cv2.imread(str(path))
        replay.raw = models.predict(frame)
        a, _ = before.analyze(frame, references)
        b, _ = after.analyze(frame, references)
        rows.append(dict(image=path.name, before=a['detections'], after=b['detections']))
        cv2.imwrite(str(folder/path.name), annotate(frame, b['detections']))
    result = dict(images=rows, weights_unchanged=models.verify_weights(),
        note='Spatial candidate regression only. Single stills cannot verify flame/smoke dynamics; these are development images.')
    (folder/'results.json').write_text(json.dumps(result, indent=2)+'\n')
    print([(r['image'], len(r['before']), len(r['after'])) for r in rows])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--collect', action='store_true')
    parser.add_argument('--stills', action='store_true')
    parser.add_argument('--device', default='cpu')
    parser.add_argument('--sample-fps', type=float, default=2.)
    parser.add_argument('--seconds', type=float, default=24.)
    parser.add_argument('--split', choices=['dev', 'holdout', 'test', 'lockbox', 'all'], default='dev')
    parser.add_argument('--stride', type=int, default=1)
    args = parser.parse_args()
    if args.stills:
        stills(args)
    elif args.collect:
        collect(args)
    else:
        replay(args)


if __name__ == '__main__':
    main()
