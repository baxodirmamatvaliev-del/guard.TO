# FireGuard-AI

The existing Python/OpenCV project now includes a local industrial multi-camera
dashboard. `main.py`, `yolo_main.py`, the original OpenCV detector, alert storage,
and temporal logic remain in the same project. No training was run and no
original weights were changed.

## Project structure

| Path | Responsibility |
| --- | --- |
| `dashboard.py` | Local dashboard entry point |
| `main.py`, `yolo_main.py` | Single-camera diagnostic entry points |
| `src/fireguard/server.py` | Local API and static dashboard files |
| `src/fireguard/cameras.py`, `capture.py`, `onvif.py` | Camera registration, frame capture and ONVIF |
| `src/fireguard/monitor.py`, `alerts.py` | Independent camera states, events, snapshots and audio |
| `src/fireguard/hybrid/` | Existing YOLO/OpenCV evidence and temporal verification |
| `src/fireguard/web/` | Korean/English dashboard HTML, JavaScript, CSS and font |
| `config.yaml`, `requirements*.txt` | Local configuration and install requirements |
| `tests/`, `docs/` | Automated tests and validation notes |
| `START_MAC.command`, `INSTALL_KO.md` | macOS demo startup and Korean guide |

For a clean demo installation, extract `FireGuard-AI-V1.0.zip`, follow
[`INSTALL_KO.md`](INSTALL_KO.md), then run `START_MAC.command`. The release
contains local model copies and does not need the neighboring Smoke workspace.
The source checkout's `config.yaml` still points to the original read-only
Smoke files; the release copy uses the bundled `models/` files.

## Start

The repaired environment is ready on this Mac:

```bash
.venv/bin/python dashboard.py
```

Open **http://127.0.0.1:8765**. On first launch, create an administrator ID, name and password of at least 12 characters. The salted scrypt hash is stored in `data/admin.json` with owner-only permissions; the password is never stored. Log in to access the dashboard, camera frames, snapshots and API. Sessions last eight hours and end on logout or server restart. Keep this local service on a trusted Mac; it listens only on loopback and does not provide HTTPS for remote access.

`START_MAC.command` opens the dashboard after the server starts. If port 8765 is busy, FireGuard chooses a free local port and prints the working URL in the terminal.

Register a camera, test its connection, then start
monitoring. Cameras do not start automatically after a service restart.

The original single-window entry points still work:

```bash
.venv/bin/python main.py                       # Verified YOLO + OpenCV hybrid
.venv/bin/python main.py --detector opencv     # Legacy heuristic diagnostics
.venv/bin/python main.py --source /path/to/video.mp4 --headless
.venv/bin/python yolo_main.py                  # Trained YOLO11n, smoke only
```

Use Ctrl+C to stop a server/headless monitor, or Q/Escape in the OpenCV window.
Video files stop at EOF rather than replaying and producing duplicate incidents.

## Models and filtering

`config.yaml` references these existing, read-only Smoke workspace weights:

- `../Smoke/industrial_fire_smoke.pt`: Industrial YOLOv8n, FIRE and SMOKE.
- `../Smoke/runs/resume_20261206_210929_214777/weights/best.pt`: trained YOLO11n,
  SMOKE only. Class IDs come from each checkpoint, not a shared numeric mapping.

`src/fireguard/hybrid/engine.py` and `evidence.py` retain the Smoke Hybrid V3
spatial evidence, with separate FIRE/SMOKE confidence floors. The model adapter supports MPS, CUDA and CPU, verifies class
sets, and performs class-aware NMS. Local weights must exist; no checkpoint is
downloaded. `models/smoke_provenance.json` records hashes of source code and weights.

The default is the original V3 1280-pixel full-frame plus overlapping crop path.
A tested 640-pixel full-frame configuration missed all accepted candidates in the
10 development images; lowering resolution is an accuracy tradeoff, not a proven
Raspberry Pi optimization.

A verified clear reference can be registered as a local image file, or captured
with **Set clear reference** after the operator verifies a clear scene. The engine
geometrically aligns references and excludes identical target/reference pixels.
No startup frame is assumed clear. Without a matched reference, smoke uses model
agreement or single-model proposals supported by stable camera geometry, changing
correlated background attenuation and nonrigid motion. Smoke can still be missed. Reference images are not
expected boxes, labels, or confidence overrides.

Hybrid monitoring now verifies flame shape/deformation, smoke diffusion, local
texture changes and camera/exposure compensation before displaying boxes.
Stationary warm lights and static veil-like surfaces cannot pass on score alone.
Skin-color evidence is local and temporary; no person or image region is banned.
State is independent per camera and resets on disconnection, long gaps and scene cuts.
Normally three observations spanning at least 0.8 seconds are required. Two sparse
FIRE observations need stronger dynamics and at least 1.5 seconds of history.
After verification, `config.yaml` requires three positive samples spanning at
least three seconds before alerting, with the existing six-second gap tolerance
and ten-second notification cooldown. The former eight-frame post-filter wait
was reduced to avoid stacking two lengthy confirmation stages at low FPS.
Frame dropping and slow inference can still delay or miss real events.

FIRE boxes are red; SMOKE boxes are blue, with labels above them. YOLO scores
are unchanged model scores. OpenCV veil regions have no fabricated confidence.
The original OpenCV-only warm-region detector remains explicitly a heuristic
`FIRE-CANDIDATE` mode and does not classify smoke.
YOLO-only/OpenCV-only modes remain diagnostics; use Hybrid for the new quality gates.
`HybridDetector.analyze` without a stream context and the image evaluation scripts
return spatial candidates only, not verified video detections.

See [detection-quality results](docs/DETECTION_QUALITY.md) for the before/after
measurements, real-video/synthetic separation, remaining misses and localization limits.

## Camera sources

| Source | Registration and behavior |
| --- | --- |
| MacBook / USB | Local index; AVFoundation on macOS, V4L2 on Linux |
| RTSP / DVR / NVR | Exact vendor stream URL; register each channel separately |
| ONVIF Profile S | WS-Discovery, Device services, Media1 profiles and stream URI |
| ONVIF Profile T | Media2 profiles and stream URI; Media1 fallback when offered |
| Recorded video | Absolute local file path; paced playback and explicit EOF |

Discovery probes local indices 0–3 and ONVIF multicast on the current subnet.
Other local indices (up to 63) and ONVIF device endpoints can be entered manually.
An ONVIF camera exposes selectable profiles; the application does not change its
settings. PTZ, talkback, analytics subscriptions and ONVIF conformance certification
are outside this implementation. Vendor codec/authentication behavior still needs
physical-camera testing. Valid HTTPS certificates are required.

Each camera has an isolated capture process and a single shared-memory latest
frame slot. Frames above 2,073,600 pixels are reduced proportionally before
inference. Capture publishes up to 12 FPS; the displayed FPS measures processed
samples, not the camera's advertised rate. One model worker serves cameras in
round-robin order. Stalled network reads use backend timeouts; a 12-second watchdog
replaces a stalled capture process. Live sources reconnect with the configured
delay. Eight-second-old frames/results are discarded. A registration limit of 16
bounds resources; it is not a claim that 16 cameras run at useful FPS on a Mac/Pi.

## Credentials and local data

The service binds only to loopback. Requests validate Host, origin and a per-run
mutation token. No camera URL, username or password is returned in camera state,
written into event history, or printed in logs. Capture-process native stdout and
stderr are suppressed to keep FFmpeg errors from leaking embedded credentials.

Direct network addresses, credentials and file registrations are session only.
For persistent network/file registration, set a `FIREGUARD_` environment variable
before starting the service and enter its **name** in the registration form. The
registry saves the name, never its value. ONVIF credentials and temporary profile
sessions remain in memory; profile sessions expire after five minutes.

`data/cameras.json` uses owner-only permissions. `data/`, `.env` files, snapshots,
event logs and validation artifacts are ignored by Git. Environment variables and
process memory are not a vault against other privileged local processes. Give
cameras restricted viewing accounts and secure the host/network appropriately.

Events retain camera IDs, UTC timestamps, actual detections and snapshots in
`events/alerts.jsonl` / `events/`. Existing events are readable. The dashboard shows
the latest 200 events; it does not delete older history. macOS sound uses the
existing nonblocking `afplay` alert; Linux has a terminal-bell fallback. Optional
browser audio requires its enable button. Audio-device audibility is not certified.

## Environment and portability

The old Python 3.13 environment referenced a missing interpreter and was removed.
The repaired `.venv` runs Python 3.14.4, installs PyYAML,
and reuses the already working Smoke packages through a local `.pth` entry. Keep
the adjacent Smoke environment in place for this installation.

For an independent Linux/macOS installation, use a platform-supported Python and:

```bash
python -m venv .venv
.venv/bin/python -m pip install -r requirements-yolo.txt
```

Point the model paths to the two original checkpoints. `model.device: auto` selects
available acceleration, otherwise CPU; use `cpu` to force it. An explicitly requested
unavailable accelerator fails visibly. Raspberry Pi uses the Linux/CPU path but has
not been benchmarked on hardware. Reduce camera count before sacrificing model
resolution, and validate any changed sampling/thresholds against site footage.

## Verification

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m compileall -q dashboard.py main.py yolo_main.py src tests
.venv/bin/python tests/evaluate_smoke.py --image-size 1280 --tiled
.venv/bin/python tests/check_camera.py
```

See `docs/VALIDATION.md` for actual results, fixture qualifications, performance
measurements, known misses and unverified hardware. Development images and
repeated-still videos do not establish recall, precision, false alarms/hour or
real CCTV alert latency. Real CCTV video validation remains pending.

This is experimental visual monitoring. Keep certified smoke/heat detection,
alarms and emergency procedures in place. Never light a fire to test software.
