"""Har kamera alohida jarayonda; eskirgan kadrlar navbatda to'planmaydi."""

import multiprocessing as mp
import os
import queue
import sys
import time


# So‘nggi kadrni umumiy xotirada navbatsiz uzatadi.
class FrameSlot:
    """Umumiy xotira: jarayon uzilsa ham katta pipe yozuvi bloklamaydi."""

    max_pixels = 1920*1080

    def __init__(self, ctx):
        self.pixels = ctx.RawArray('B', self.max_pixels*3)
        self.metadata = ctx.RawArray('d', 3)
        self.lock, self.ready = ctx.Lock(), ctx.Event()

    def put_nowait(self, item):
        import cv2
        import numpy as np
        stamp, frame = item
        h, w = frame.shape[:2]
        if h*w > self.max_pixels:
            scale = (self.max_pixels/(h*w))**.5
            frame = cv2.resize(frame, (int(w*scale), int(h*scale)))
            h, w = frame.shape[:2]
        if not self.lock.acquire(timeout=.02):
            raise queue.Full
        try:
            np.frombuffer(self.pixels, np.uint8)[:h*w*3] = frame.reshape(-1)
            self.metadata[:] = [stamp, h, w]
            self.ready.set()
        finally:
            self.lock.release()

    def get(self, timeout=None):
        import numpy as np
        if not self.ready.wait(timeout):
            raise queue.Empty
        if not self.lock.acquire(timeout=.02):
            raise queue.Empty
        try:
            stamp, h, w = self.metadata[:]
            h, w = int(h), int(w)
            frame = np.frombuffer(self.pixels, np.uint8)[:h*w*3].reshape(h, w, 3).copy()
            self.ready.clear()
            return stamp, frame
        finally:
            self.lock.release()

    def get_nowait(self):
        return self.get(timeout=0)


def latest(mailbox, item):
    try:
        mailbox.put_nowait(item)
    except queue.Full:
        try:
            mailbox.get_nowait()
        except queue.Empty:
            pass
        try:
            mailbox.put_nowait(item)
        except queue.Full:
            pass


def open_capture(source):
    import cv2

    if isinstance(source, int):
        backend = cv2.CAP_AVFOUNDATION if sys.platform == 'darwin' else cv2.CAP_V4L2
        return cv2.VideoCapture(source, backend)
    if '://' in source:
        return cv2.VideoCapture(source, cv2.CAP_FFMPEG, [
            cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 5000, cv2.CAP_PROP_READ_TIMEOUT_MSEC, 5000])
    return cv2.VideoCapture(source)


# Kadrni o‘qib, faqat eng yangi natijani monitorga yetkazadi.
def _capture_worker(source, frames, messages, stop, retry_delay, probe):
    # FFmpeg/OpenCV xatolari URL yoki parolni stdout/stderr ga chiqarmaydi.
    with open(os.devnull, 'w') as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
    os.environ['OPENCV_LOG_LEVEL'] = 'SILENT'
    os.environ['OPENCV_FFMPEG_LOGLEVEL'] = '-8'
    os.environ.setdefault('OPENCV_FFMPEG_CAPTURE_OPTIONS', 'rtsp_transport;tcp')
    import cv2

    if hasattr(cv2, 'setLogLevel'):
        cv2.setLogLevel(0)
    messages.cancel_join_thread()
    is_file = isinstance(source, str) and '://' not in source
    while not stop.is_set():
        capture = None
        try:
            latest(messages, ('connecting', None))
            capture = open_capture(source)
            if not capture.isOpened():
                raise RuntimeError('unavailable')
            fps = float(capture.get(cv2.CAP_PROP_FPS))
            fps = fps if 0 < fps <= 240 else 25.0
            due = time.monotonic()
            last_sent = 0.0
            while not stop.is_set():
                ok, frame = capture.read()
                if not ok:
                    if is_file:
                        latest(messages, ('ended', None))
                        return
                    raise RuntimeError('disconnected')
                stamp = time.monotonic()
                if stamp-last_sent >= 1/12 or probe:
                    latest(frames, (stamp, frame))
                    latest(messages, ('connected', {'width': frame.shape[1], 'height': frame.shape[0]}))
                    last_sent = stamp
                if probe:
                    stop.wait(15)  # Katta kadr parentga yetib borguncha jarayon yashaydi.
                    return
                if is_file:
                    due += 1/fps
                    stop.wait(max(0, due-time.monotonic()))
        except Exception as error:
            latest(messages, ('disconnected', {'error_type': type(error).__name__}))
            if probe or is_file:
                stop.wait(.25)
                return
        finally:
            if capture is not None:
                capture.release()
        stop.wait(retry_delay)


# Har manbani alohida jarayonda ochib, uzilishlarda qayta ulaydi.
class Capture:
    def __init__(self, source, retry_delay=2, probe=False):
        ctx = mp.get_context('spawn')
        self.frames, self.messages = FrameSlot(ctx), ctx.Queue(8)
        self.stop = ctx.Event()
        self.process = ctx.Process(target=_capture_worker,
            args=(source, self.frames, self.messages, self.stop, retry_delay, probe), daemon=True)
        self.process.start()

    def close(self):
        self.stop.set()
        self.process.join(timeout=.2)
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(timeout=1)
        self.messages.close()
        self.messages.cancel_join_thread()


def test_connection(source, timeout=9):
    capture = Capture(source, probe=True)
    try:
        _, frame = capture.frames.get(timeout=timeout)
        return dict(ok=True, width=frame.shape[1], height=frame.shape[0], message='Frame decoded successfully')
    except queue.Empty:
        states = []
        while True:
            try:
                state, details = capture.messages.get_nowait()
                states.append(dict(status=state, details=details))
            except queue.Empty:
                break
        return dict(ok=False, message='No frame decoded. Check permissions, address, credentials and codec.',
                    capture_states=states, process_exitcode=capture.process.exitcode)
    finally:
        capture.close()
