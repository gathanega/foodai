"""Konfigurasi layanan inferensi food.ai.

Semua nilai bisa ditimpa lewat environment variable supaya mudah dipakai
di mesin pengembang maupun server produksi.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _env_path(name: str, default: Path) -> Path:
    raw = os.getenv(name)
    if not raw:
        return default
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path).resolve()


@dataclass(frozen=True)
class Settings:
    # --- Model ---
    model_path: Path
    model_variant: str
    confidence_threshold: float
    iou_threshold: float
    imgsz: int

    # --- Mode pengembangan ---
    allow_demo: bool
    demo_scenario: str | None
    require_calibration: bool

    # --- Kalibrasi ---
    aruco_marker_cm: float
    frame_width_cm: float

    # --- Basis data kehalalan ---
    halal_registry_path: Path
    halal_api_url: str | None

    # --- Database Kemenag/BPJPH ---
    kemenag_snapshot_path: Path
    kemenag_api_url: str | None
    kemenag_api_key: str | None
    kemenag_timeout: float
    kemenag_api_official: bool
    official_portals: bool
    portal_timeout: float

    # --- Lain-lain ---
    max_upload_mb: int
    log_level: str


def load_settings() -> Settings:
    return Settings(
        model_path=_env_path("MODEL_PATH", BASE_DIR / "weights" / "best.pt"),
        model_variant=os.getenv("MODEL_VARIANT", "yolov8n-seg.pt"),
        confidence_threshold=_env_float("CONF_THRESHOLD", 0.5),
        iou_threshold=_env_float("IOU_THRESHOLD", 0.45),
        imgsz=int(os.getenv("IMGSZ", "640")),
        allow_demo=_env_bool("ALLOW_DEMO", True),
        demo_scenario=os.getenv("DEMO_SCENARIO") or None,
        require_calibration=_env_bool("REQUIRE_CALIBRATION", False),
        aruco_marker_cm=_env_float("ARUCO_MARKER_CM", 5.0),
        frame_width_cm=_env_float("FRAME_WIDTH_CM", 40.0),
        halal_registry_path=_env_path("HALAL_REGISTRY", BASE_DIR / "data" / "halal_registry.json"),
        halal_api_url=os.getenv("HALAL_API_URL") or None,
        kemenag_snapshot_path=_env_path(
            "KEMENAG_SNAPSHOT", BASE_DIR / "data" / "kemenag_snapshot.json"
        ),
        kemenag_api_url=os.getenv("KEMENAG_API_URL") or None,
        kemenag_api_key=os.getenv("KEMENAG_API_KEY") or None,
        kemenag_timeout=_env_float("KEMENAG_TIMEOUT", 4.0),
        kemenag_api_official=_env_bool("KEMENAG_API_OFFICIAL", True),
        official_portals=_env_bool("OFFICIAL_PORTALS", True),
        portal_timeout=_env_float("PORTAL_TIMEOUT", 20.0),
        max_upload_mb=int(os.getenv("MAX_UPLOAD_MB", "12")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
    )


settings = load_settings()
