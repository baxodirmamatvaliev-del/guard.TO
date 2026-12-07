"""YAML sozlamalarini tekshiradi va fayl yo‘llarini aniqlaydi."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class VerificationConfig:
    fire_confidence: float = 0.15
    smoke_confidence: float = 0.20
    smoke_pair_strong: float = 0.65
    smoke_pair_weak: float = 0.25
    min_samples: int = 3
    min_seconds: float = 0.8
    max_gap_seconds: float = 6.0
    window_seconds: float = 6.0


@dataclass(frozen=True)
class ModelConfig:
    weights: Path
    confidence: float = 0.60
    iou: float = 0.45
    image_size: int = 1280
    device: str = "auto"
    target_labels: tuple[str, ...] = ("fire", "flame", "smoke")
    industrial_weights: Path = Path("../Smoke/industrial_fire_smoke.pt")
    smoke_weights: Path = Path("../Smoke/runs/resume_20261206_210929_214777/weights/best.pt")
    tiled: bool = True
    verification: VerificationConfig = field(default_factory=VerificationConfig)


@dataclass(frozen=True)
class OpenCVConfig:
    min_area: int = 600
    hsv_lower: tuple[int, int, int] = (0, 110, 170)
    hsv_upper: tuple[int, int, int] = (38, 255, 255)
    min_warm_pixel_ratio: float = 0.20


@dataclass(frozen=True)
class VideoConfig:
    source: int | str = 0
    display: bool = True
    reconnect_attempts: int = 5
    reconnect_delay_seconds: float = 2.0


@dataclass(frozen=True)
class AlertConfig:
    confirm_seconds: float = 3.0
    min_positive_frames: int = 8
    max_detection_gap_seconds: float = 0.40
    cooldown_seconds: float = 10.0
    audible_bell: bool = True
    event_log: Path = Path("events/alerts.jsonl")
    save_snapshot: bool = True
    snapshot_directory: Path = Path("events")


@dataclass(frozen=True)
class AppConfig:
    root: Path
    model: ModelConfig
    opencv: OpenCVConfig = field(default_factory=OpenCVConfig)
    video: VideoConfig = field(default_factory=VideoConfig)
    alert: AlertConfig = field(default_factory=AlertConfig)


def _resolve(root: Path, value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else (root / path).resolve()


def _source(value: Any) -> int | str:
    override = os.getenv("FIREGUARD_SOURCE")
    value = override if override not in (None, "") else value
    if isinstance(value, int):
        return value
    text = str(value).strip()
    return int(text) if text.isdigit() else text


# Sozlamalarni tekshiradi va nisbiy yo‘llarni loyiha ildiziga bog‘laydi.
def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path).expanduser().resolve()
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    root = config_path.parent
    model = raw.get("model", {})
    opencv = raw.get("opencv", {})
    video = raw.get("video", {})
    alert = raw.get("alert", {})
    verification = raw.get("verification", {})
    verification_config = VerificationConfig(**verification)
    if not all(0 < value <= 1 for value in (verification_config.fire_confidence,
            verification_config.smoke_confidence, verification_config.smoke_pair_strong,
            verification_config.smoke_pair_weak)):
        raise ValueError("Verification confidences must be in (0, 1]")
    if (verification_config.min_samples < 3 or verification_config.min_seconds <= 0
            or verification_config.max_gap_seconds <= 0
            or verification_config.window_seconds < verification_config.min_seconds):
        raise ValueError("Invalid verification sampling window")

    confidence = float(model.get("confidence", 0.60))
    if not 0.0 < confidence <= 1.0:
        raise ValueError("model.confidence must be in the interval (0, 1]")

    return AppConfig(
        root=root,
        model=ModelConfig(
            weights=_resolve(root, str(model.get("weights", "models/best.pt"))),
            confidence=confidence,
            iou=float(model.get("iou", 0.45)),
            image_size=int(model.get("image_size", 1280)),
            device=str(model.get("device", "auto")),
            target_labels=tuple(
                str(label).lower() for label in model.get(
                    "target_labels", ["fire", "flame", "smoke"]
                )
            ),
            industrial_weights=_resolve(root, str(model.get("industrial_weights", "../Smoke/industrial_fire_smoke.pt"))),
            smoke_weights=_resolve(root, str(model.get("smoke_weights", "../Smoke/runs/resume_20261206_210929_214777/weights/best.pt"))),
            tiled=bool(model.get("tiled", True)),
            verification=verification_config,
        ),
        opencv=OpenCVConfig(
            min_area=max(1, int(opencv.get("min_area", 600))),
            hsv_lower=tuple(
                int(value) for value in opencv.get("hsv_lower", [0, 110, 170])
            ),
            hsv_upper=tuple(
                int(value) for value in opencv.get("hsv_upper", [38, 255, 255])
            ),
            min_warm_pixel_ratio=float(opencv.get("min_warm_pixel_ratio", 0.20)),
        ),
        video=VideoConfig(
            source=_source(video.get("source", 0)),
            display=bool(video.get("display", True)),
            reconnect_attempts=max(0, int(video.get("reconnect_attempts", 5))),
            reconnect_delay_seconds=max(
                0.0, float(video.get("reconnect_delay_seconds", 2.0))
            ),
        ),
        alert=AlertConfig(
            confirm_seconds=max(0.0, float(alert.get("confirm_seconds", 3.0))),
            min_positive_frames=max(2, int(alert.get("min_positive_frames", 8))),
            max_detection_gap_seconds=max(
                0.0, float(alert.get("max_detection_gap_seconds", 0.40))
            ),
            cooldown_seconds=max(0.0, float(alert.get("cooldown_seconds", 10.0))),
            audible_bell=bool(alert.get("audible_bell", True)),
            event_log=_resolve(root, str(alert.get("event_log", "events/alerts.jsonl"))),
            save_snapshot=bool(alert.get("save_snapshot", True)),
            snapshot_directory=_resolve(
                root, str(alert.get("snapshot_directory", "events"))
            ),
        ),
    )

