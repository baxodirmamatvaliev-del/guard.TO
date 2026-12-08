# Validation — 7 December 2026 (Asia/Seoul)

Historical integration checks. The subsequent detector-quality work and current
before/after measurements are in [DETECTION_QUALITY.md](DETECTION_QUALITY.md).
The transient output files and the pre-authentication manual dashboard check
mentioned below were removed during the 8 December cleanup; this is a historical
record, not a current test command.

## Scope and preservation

Work continued inside the existing FireGuard-AI 2 project, retaining Python,
OpenCV, both command-line entry points, original OpenCV candidate detection,
JSONL events, snapshots and macOS audio alerts. There is no separate application
repository/framework. The new dashboard uses Python's standard HTTP server and
plain local HTML/CSS/JavaScript.

No training or model export was performed. Source checkpoints were read in place.
All six hashes in `models/smoke_provenance.json` still match: original Hybrid V3
engine, evidence, model runner, configuration and both integrated weights.
`output/validation/original-integrity.json` records the final comparison. The old
README and broken Python 3.13 environment were preserved. Existing event history
was not used as a destination for validation alerts.

## Actual checks

| Feature | Evidence | Result / boundary |
| --- | --- | --- |
| Existing environment | Python 3.14.4, OpenCV 5.1.0, Torch 2.15.0, Ultralytics 8.4.228, PyYAML 6.0.4; `pip check` | Pass; local environment reuses Smoke packages through `.pth` |
| Unit and recorded-fixture tests | `output/validation/unit-tests.txt` | 34 tests pass |
| Python/JS syntax | `compileall`, `node --check` | Pass |
| Both genuine checkpoints | Class sets validated; 10 original CCTV images, CPU and MPS | Pass; no held-out accuracy claim |
| MacBook camera | `tests/check_camera.py`, final shared-memory path | Decoded 1920×1080; MPS available; no live camera image saved |
| Multi-camera isolation | Two simultaneous repeated-still files, real Hybrid V3, Apple MPS | Independent FIRE/SMOKE tracks, boxes, state and events |
| Temporal filtering | Alternating classes/locations, gaps, reset, cooldown tests | Pass; no synthesized boxes or boosted scores |
| Color and label placement | Actual rendered frames and pixel tests | FIRE red, SMOKE blue; labels above boxes |
| Event storage | Snapshot creation/download, camera IDs, history reload | Pass; QA events remain in `output/validation/` |
| Audio | Nonblocking macOS dispatch mocked; audible flag tested | Dispatch preserved; acoustic audibility not measured |
| Reconnection | Watchdog replacement and state-reset tests | Pass in simulation; physical RTSP outage/recovery pending |
| Stalled/terminated capture | Shared-memory slot lock timeout tests, actual source EOF | Pass; avoids partial large-frame pipe reads |
| Camera registry | Manual browser registration, connection test, start/stop and API QA cleanup | Pass; no stream URI returned in state |
| Credentials | API redaction, persistent environment names, file permissions, native-output suppression | Pass; test secrets absent from API and registry |
| Local HTTP controls | Host and mutation-token rejection | Pass |
| ONVIF discovery | Mocked datagrams, duplicates, credential/query exclusion | Pass; no claim of physical camera discovery |
| ONVIF S / T | Media1/Media2 profiles, stream setup and WS-Security password digest tests | Pass with mocked responses; vendor hardware pending |
| macOS / USB / Linux capture adapters | AVFoundation, V4L2 and FFmpeg paths implemented | Built-in MacBook tested; USB/Linux hardware pending |
| DVR/NVR | Per-channel stream registration and common FFmpeg stream path | Implemented; physical recorder/codec validation pending |
| Dashboard | Chromium 1440×1000 and 390×844, registration, monitoring, management, history | Pass; no document-level mobile horizontal overflow |
| Legacy CLI | `main.py --headless` on a safe dark recorded fixture | Started on CPU and exited normally at EOF |

## Image results and speed

The inputs are exactly `Smoke/results/cctv_comparison/originals/dec03_{A,B}_0{1..5}.jpg`.
These are development images previously used in the Smoke workspace. No filenames,
expected classes, labels, or evaluation notes enter the production detector API.
Clear reference candidates are supplied explicitly as pixels from the existing
Smoke evaluation setup: A_01, A_02, A_03 and B_01. Identical self-reference pixels
are rejected by the preserved alignment code.

| Run | Accepted boxes across 10 images | Median warm analysis time |
| --- | ---: | ---: |
| CPU, 640 full frame, no reference | 0 | 0.094 s |
| CPU, 1280 + crops, no reference | 5 | 2.371 s |
| CPU, 1280 + crops, clear references | 9 | 2.769 s |
| MPS, 1280 + crops, clear references | 9 | 0.980 s |

These times include inference/filtering only, excluding image decode/render and
startup. They are measured on this Mac, not Linux/Pi or a production NVR. A box
count is not precision, recall or the number of true incidents. Model scores are
not calibrated probabilities. Multiple boxes may describe one plume.

With references, both CPU and MPS accepted FIRE in A_04/A_05 and SMOKE in
B_02/B_03/B_04/B_05. Without references, B_03/B_04/B_05 retained no boxes in the
1280 CPU check. Thus missing a known development smoke image remains an explicit
limitation. Lowering resolution to 640 full frame lost every accepted candidate
in this check, so the default retains the original V3 1280 + crop inference.

Artifacts are under `output/validation/images*`: annotated images, original
checkpoint hashes/classes, warnings and per-image measured times.

## Two-camera recorded-fixture test

`repeated-still-a.avi` and `repeated-still-b.avi` repeat the original A_04 and B_02
images for 60 seconds each. They are safe interface/pipeline fixtures, **not real
CCTV recordings or evidence of temporal generalization**. The second source uses
clear B_01 pixels as its reference. MJPEG compression changes model outputs:
B_02's unreferenced compressed fixture retained no visible smoke boxes in the
first run; the referenced run retained actual OpenCV veil evidence with a null
confidence score. No inference rule was changed to conceal that miss.

`tests/check_dashboard.py` verified both sources, trained-model processing,
credential redaction, token/Host checks, ten actual emitted QA events, snapshot
download and responsive EOF handling. The two sources processed 49 and 47 samples
respectively and ended with `status=ended`, `state=unknown`. Measured throughput
was approximately 0.7–0.8 processed FPS per source (about 1.5 combined), with latest
frames replacing older frames. This is not a live-camera throughput guarantee.

`output/validation/dashboard-api.json` records the results. Browser screenshots
are in `output/playwright/`, including the two-feed desktop/mobile views,
camera-management view and event history. QA alert audio was disabled. QA API
registrations were removed without touching other camera registrations.

## Fixes found by verification

- The installed OpenCV 5 build no longer exposes `setLogLevel`; the worker now
  checks availability and suppresses native stdout/stderr independently.
- Large NumPy arrays in a multiprocessing pipe queue could leave a partial frame
  behind when a child exited at EOF. Capture now uses bounded shared memory, with
  timed locks; a terminated child cannot indefinitely block the monitor reader.
- Confirmation is per spatial track and class rather than one Boolean shared by
  all boxes. A disconnected/stale camera cannot inherit another camera's state.
- Reference capture requests are cleared after connection loss. Explicit clear
  image files are reloaded per connection and still require geometric matching.

## Pending validation and limits

Actual real CCTV video remains pending at the user's instruction. There is no
validated recall/precision, false alarms/hour, evacuation-level alarm latency,
long-duration soak test or site-specific threshold calibration. Fog, dust, steam,
plastic, lighting changes and textureless/opaque smoke can still defeat the
heuristics. Cross-model agreement and appearance checks trade sensitivity for
fewer nuisance candidates; a lower false-positive rate has not been measured.

Physical USB, RTSP/ONVIF Profile T/S, DVR/NVR and Raspberry Pi hardware were not
available for validation. ONVIF conformance, device-clock skew, unusual HTTP
Digest variants, self-signed HTTPS cameras, vendor URI formats and H.265 decoding
must be checked on the intended devices. Discovery is IPv4 multicast on the
current subnet; local enumeration is limited to indices 0–3, with manual entries
available. macOS Camera permission is required.

CPU inference was tested on macOS; Linux portability is implemented but untested
on a Linux host. Future Pi deployment needs an available ARM PyTorch/Ultralytics
runtime and a hardware throughput budget. No deployment occurred.

One inference worker shares both models across cameras. At low FPS, eight
positive samples take longer than the three-second minimum duration. Excessive
camera load can exceed the temporal gap and continually reset confirmation.
The dashboard warns about that case. The 16-camera registration bound is not a
16-camera real-time capacity claim. Capture downsizes frames above 2,073,600
pixels, which may reduce small-target sensitivity. Backend timeouts and the
12-second watchdog can delay reconnection; unavailable/stale/ended sources are
shown as detection unavailable, never as a healthy clear scene.

Network credentials stay in memory or externally managed environment variables;
local privileged processes can inspect both. The local dashboard is intended for
a trusted workstation, not direct internet exposure. No remote authentication,
TLS reverse proxy, automatic event retention policy, certified alarm delivery,
physical sound-level measurement or production deployment is included.
