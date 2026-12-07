# Detection-quality changes — 7 December 2026

The existing two checkpoints, camera protocols, camera registry and dashboard
are preserved. No models were trained, exported or replaced. All hashes of the
original Smoke workspace files and weights match `models/smoke_provenance.json`.
Changes are confined to detection/confirmation code, its configuration and
evaluation tools/documentation. New code comments are Uzbek.

## What changed

- `hybrid/motion.py` estimates camera motion, compensates global gain/exposure,
  measures residual optical flow and tracks background contrast attenuation.
  An initial frame is an unverified texture anchor, never declared smoke-free.
- `hybrid/verification.py` keeps bounded per-camera/class/object histories. FIRE
  requires warm-pixel shape evolution and nonrigid deformation. A stationary
  lamp, blinking light or skin-colored moving patch cannot pass on score alone.
  SMOKE needs diffusion/texture evidence. A single model's proposal additionally
  requires correlated background attenuation and trustworthy, stable geometry;
  a high confidence score cannot bypass those checks.
- The original clear-reference alignment/veil analysis remains available. No
  static light, person, wall or coordinate is placed on an exclusion list.
  A rejected location can immediately gather new evidence if fire/smoke appears.
- `verification.fire_confidence=0.15` and `smoke_confidence=0.20` are separate
  candidate floors. Original model scores are unchanged. OpenCV-only veil
  regions still have `confidence=null`.
- The monitor uses one verifier per camera, while sharing the existing model
  runner. Scene cuts, disconnects and long gaps discard the old evidence.
  `main.py` defaults to Hybrid. Explicit YOLO-only and OpenCV-only modes retain
  their diagnostic behavior and do not provide these quality guarantees.
- Normal verification needs three observations over at least 0.8 seconds.
  Sparse FIRE observations can qualify with two samples separated by at least
  1.5 seconds, using stricter shape/change/deformation requirements. Then alerts
  require three verified samples spanning at least three seconds. The former
  eight-frame alert count added excessive delay after the new verification
  stage at low FPS. Gap tolerance, cooldown, audio, snapshots and history remain.

No upward-only rule is imposed on smoke, and confidence values are not inflated
to make examples pass. Every output box comes from current decoded pixels and
actual model/OpenCV evidence. FIRE stays red and SMOKE stays blue, with labels
above boxes. Spatial candidate diagnostics on a single still cannot establish
flame dynamics or distinguish every light/veil from a real hazard.

## Real footage and evaluation method

Twenty-seven usable public clips from the [FIRESENSE dataset](https://zenodo.org/records/836749)
and one 24-second MacBook recording were evaluated: **28 clips, 1,064 sampled
frames**, including 14 normal and 14 positive clips. Portions are capped at
24 seconds and sampled at about 2 FPS. Normal portions total **244.35 seconds**
and 504 sampled frames. A second replay at about 1 FPS uses 537 frames.

The MacBook recording visibly includes a face, lit ceiling fixtures, white
surfaces and daylight. Public negatives add hands/bodies, headlight reflections,
glitter/point lights, sunlight/lens flare, foliage and traffic. The lamp technology
cannot be established from pixels: this is not a certified physical LED test.
Metal, walls and plastic also appear in the factory-image regression set.
Live camera footage stayed local; no live fire or audio recording was used.

The baseline source/configuration was copied **before editing** into
`output/detection-quality/baseline/`. Genuine YOLO predictions were computed on
Apple MPS and cached alongside lossless decoded frames. Before/after replay uses
the exact same frames, raw boxes, scores and preprocessing; only filtering and
confirmation differ. The baseline keeps its original eight-frame alert rule.
Fresh uncached model calls also verified independent normal/fire/smoke contexts
and confirmed both predictors actually used MPS. This is not a real-time camera
capacity benchmark or a live end-to-end alarm-latency measurement.

Clips from the same identifiable scene, such as the night junction, motorway
and courtyard bucket, stay in the same group. Initial held-out tests exposed
person-motion and sunlight regressions and were subsequently used for fixes;
their failed results are retained. Three later reserved clips did not guide
the rule tuning: a normal scene remained clear, a real fire was detected and
alerted, and a smoke sequence remained missed. Their result was unchanged by
the final general tightening of the single-model background requirement.
This is a small exploratory test, not a broad held-out accuracy estimate.
Overlap between these public clips and checkpoint training data is unknown.

Clip labels were visually reviewed. Uncertain class labels are excluded. One
video/class pair means one expected class in one video; a fire-with-smoke video
can contribute two positive pairs. Repeated boxes on one lamp count repeatedly
in the false-box total, not as separate physical incidents. Alert totals include
the existing cooldown. No exhaustive per-frame bounding-box ground truth exists,
so AP, object-level precision/recall and physical false alarms/hour are **not**
claimed. Sample coverage in the JSON is not frame-level recall.

## Before/after results

At approximately 2 sampled FPS:

| Measure | Before | After |
| --- | ---: | ---: |
| False boxes in normal footage | 100 | 0 |
| False alert notifications | 2 | 0 |
| FIRE video/class pairs detected | 7 / 7 | 7 / 7 |
| SMOKE video/class pairs found automatically | 3 / 10 | 8 / 10 |
| SMOKE pairs with clearly localized boxes after manual review | 3 / 10 | 7 / 10 |
| Positive video/class pairs without an alert | 8 / 17 | 3 / 17 |

**Important localization qualification:** the automated presence check credits
one SMOKE box in `smoke-testpos07.823.avi`, at 13 seconds, on a roof edge. Its
overlap with the plume is uncertain, so it is **not counted as a verified smoke
recovery** in the reviewed count. It did not emit an alert. This questionable
box remains a known limitation; zero false boxes in normal clips does not mean
zero misplaced boxes in positive footage. `manual-review.json` and
`positive-review.jpg` preserve the observation. The runtime never imports these
review notes or clip names.

The definite missed smoke clips are `smoke-testpos10.826.avi` and
`smoke-testpos13.829.avi`. Both had high-scoring smoke proposals, but the recovery
path could not establish stable background geometry. The roof-edge case and
these two clips did not alert. Conservative filtering can reject genuine smoke;
there is no claim to detect only real hazards perfectly.

At approximately 1 sampled FPS, false boxes were **46 → 0**, false alerts
**2 → 0**, automatically missed positive video/class pairs **8/17 → 5/17**,
and pairs without an alert **10/17 → 5/17**. All seven FIRE pairs remained
detected; FIRE alert misses improved from one to zero. Smoke sensitivity still
falls at low sampling rates. These are replay measurements, not live FPS or
physical onset-to-alert times.

The final three reserved clips, considered alone, had zero false boxes/alerts
before and after. The fire remained detected/alerted and the smoke remained
missed. They are not evidence that every new scene improves.

## Factory stills and synthetic regressions

The 10 original factory images were also run through the old/new spatial engine
using identical model outputs and explicit clear-reference pixels. All four
normal images retained zero candidates. Both flame images and all four smoke
images retained their expected class as a spatial candidate. The number of
candidate boxes changed from nine to eight: a weak smoke model box was removed
while a background-supported smoke region remained. These are previously used
development images; they do not validate video dynamics or generalization.

Synthetic tests are separate from real-video results. They cover confident
stationary/blinking lamps, global exposure changes, deforming skin-colored
patches, a flame appearing where a lamp/skin patch was rejected, static plastic-
like veils, growing diffuse veils, sparse frames, uncertain camera geometry,
stream isolation and reset behavior. **43 unit/integration tests pass**, including
existing camera, reconnection, credential, history, snapshot and audio tests.
Python compilation also passes. Synthetic images and repeated stills are not
included in the 28-video metric table.

One public file (`fire-negsVideo14.1076.avi`) crashes this OpenCV decoder and is
excluded. `smoke-testpos05.821.avi` has existing detection overlays and is
excluded. Only the roughly six-second decodable prefix of
`smoke-testneg03.809.avi` is measured; later seek/decode is unreliable.
Some retained source clips have existing FPS text. Full source durations are
not claimed when only sampled/capped/decoded portions were evaluated.

## Artifacts and reproduction

Artifacts under `output/detection-quality/` include original/model integrity
checks, download provenance/checksums, baseline code and raw inference, all
comparisons, failed intermediate experiments, manual notes and actual annotated
frames. The normal camera recording is private local data. Evaluation labels,
source names and review notes never enter production inference.

```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python tests/quality_benchmark.py --split all
.venv/bin/python tests/quality_benchmark.py --split all --stride 2
.venv/bin/python tests/check_quality_pipeline.py
.venv/bin/python tests/quality_benchmark.py --stills --device mps
```

The fresh-model check currently explicitly selects MPS; the filter replay and
unit tests run on CPU. Linux/Pi hardware was not retested in this quality pass.
Detection parameters remain in `config.yaml`. Deployment has not occurred.
Normal testing here is short and site-limited. Further site recordings with
frame/box annotations are needed for localization AP, calibrated thresholds,
missed-event/latency bounds, low-light/blue-flame tests, steam/fog/dust/welding
negatives and long-duration false-alarm rates.

Data attribution: N. Grammalidis, K. Dimitropoulos and A. E. Cetin (2017),
*FIRESENSE database of videos for flame and smoke detection*,
[DOI 10.5281/zenodo.836749](https://doi.org/10.5281/zenodo.836749), CC BY 4.0.
The existing model licenses/provenance are unchanged; the industrial download
metadata does not establish an independently audited training-data license.
