# Existing trained weights

The application references the genuine Smoke checkpoints through `config.yaml`:

- Industrial YOLOv8n: `../../Smoke/industrial_fire_smoke.pt` from this directory.
- YOLO11n smoke: `../../Smoke/runs/resume_20261206_210929_214777/weights/best.pt`.

Weights stay in their original locations and are opened only for inference.
`smoke_provenance.json` records SHA-256 hashes before integration, including the
original Hybrid V3 source. No weights are retrained, replaced, or downloaded.
The runtime validates checkpoint class names; the YOLO11n model is smoke-only.
