from __future__ import annotations

import io
import tempfile
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from config import settings
from pipeline import AnalyzeOptions, CalibrationRequired, Pipeline

MISSING_WEIGHTS = Path(tempfile.gettempdir()) / "foodai-definitely-missing.pt"


def make_image(width: int = 1200, height: int = 800) -> bytes:
    image = Image.new("RGB", (width, height), (232, 232, 228))
    draw = ImageDraw.Draw(image)
    draw.rectangle([40, 120, 420, 520], fill=(166, 74, 52))
    draw.rounded_rectangle([620, 220, 1050, 420], radius=24, fill=(188, 72, 72))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


def make_pipeline(scenario: str = "mixed", **overrides) -> Pipeline:
    config = replace(
        settings,
        model_path=MISSING_WEIGHTS,
        allow_demo=True,
        demo_scenario=scenario,
        require_calibration=False,
        frame_width_cm=40.0,
    )
    for key, value in overrides.items():
        config = replace(config, **{key: value})
    return Pipeline(config)


def options(**overrides) -> AnalyzeOptions:
    base = AnalyzeOptions(reference_type="none", frame_width_cm=40.0, render=False)
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


def test_mixed_frame_counts_and_measures_objects() -> None:
    result = make_pipeline().analyze(make_image(), None, options())

    assert result["total_objects_detected"] == 2
    assert result["summary"]["total_item_count"] == 2
    assert result["summary"]["halal_count"] == 1
    assert result["summary"]["haram_count"] == 1
    assert result["summary"]["overall_safety_flag"] == "HARAM_DETECTED"
    assert result["engine"]["demo"] is True
    assert result["warning"]

    first, second = result["detected_items"]
    assert first["class_name"] == "daging_sapi"
    assert first["halal_status"] == "HALAL"
    assert second["class_name"] == "sosis_babi"
    assert second["halal_status"] == "HARAM"
    assert first["object_id"] == 1 and second["object_id"] == 2

    # 1200 px / 40 cm = 30 px per cm; kotak demo 38% lebar.
    assert first["measurements"]["width_cm"] == pytest.approx(15.2, abs=0.05)
    assert first["measurements"]["area_cm2"] > 0
    assert result["calibration"]["method"] == "assumed_frame"
    assert result["calibration"]["calibrated"] is False


def test_packaging_barcode_can_be_verified() -> None:
    result = make_pipeline("syubhat").analyze(
        make_image(), None, options(barcode="8990000000001")
    )
    assert result["total_objects_detected"] == 1
    item = result["detected_items"][0]
    assert item["class_name"] == "makanan_kemasan"
    assert item["halal_status"] == "HALAL"
    assert item["certificate"]


def test_unverified_packaging_stays_syubhat() -> None:
    result = make_pipeline("syubhat").analyze(make_image(), None, options())
    assert result["detected_items"][0]["halal_status"] == "SYUBHAT"
    assert result["summary"]["overall_safety_flag"] == "NEEDS_VERIFICATION"


def test_empty_scene_has_no_objects() -> None:
    result = make_pipeline("empty").analyze(make_image(), None, options())
    assert result["total_objects_detected"] == 0
    assert result["summary"]["overall_safety_flag"] == "NO_OBJECTS"


def test_overlay_is_rendered_when_requested() -> None:
    result = make_pipeline().analyze(
        make_image(800, 600), None, options(render=True)
    )
    overlay = result["overlay_png_base64"]
    assert overlay
    assert overlay.startswith("iVBOR")  # signature PNG base64


def test_require_calibration_rejects_assumed_scale() -> None:
    pipeline = make_pipeline(require_calibration=True)
    with pytest.raises(CalibrationRequired):
        pipeline.analyze(make_image(), None, options())
