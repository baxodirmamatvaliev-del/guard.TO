"""Oddiy MacBook sahnasi mahalliy yoziladi; ovoz va tarmoq uzatish yo'q."""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.fireguard.capture import Capture


def main():
    import cv2
    import queue
    root = Path('output/detection-quality/footage')
    capture, writer = Capture(0), None
    frames, start = 0, None
    path = root/'macbook-normal.avi'
    print('Recording 24 seconds of the current MacBook camera view locally; no audio.', flush=True)
    deadline = time.monotonic()+35
    try:
        while time.monotonic() < deadline:
            try:
                _, frame = capture.frames.get(timeout=.2)
            except queue.Empty:
                continue
            if writer is None:
                start = time.monotonic()
                deadline = start+24
                writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 8,
                                        (frame.shape[1], frame.shape[0]))
                if not writer.isOpened():
                    raise RuntimeError('Recording encoder unavailable')
            if frames/8 <= time.monotonic()-start:
                writer.write(frame)
                frames += 1
    finally:
        capture.close()
        if writer:
            writer.release()
    result = dict(path=str(path.resolve()), frames=frames, fps=8, audio=False,
        note='Normal current camera scene; category coverage must be visually inspected, not assumed.')
    (root/'macbook-normal.json').write_text(json.dumps(result, indent=2)+'\n')
    if not frames:
        raise RuntimeError('No camera frames decoded')
    print('Recorded', frames, 'frames', flush=True)


if __name__ == '__main__':
    main()
