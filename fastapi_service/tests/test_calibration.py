from __future__ import annotations

import cv2
import numpy as np
import pytest

from calibration import calibrate


def test_manual_pixel_per_metric_wins() -> None:
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    result = calibrate(image, pixel_per_metric=24.0)
    assert result.calibrated is True
    assert result.method == "manual_pixel_per_metric"
    assert result.px_per_cm == 24.0


def test_reference_box_uses_known_width() -> None:
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    result = calibrate(
        image,
        reference_type="custom",
        reference_box={"x": 10, "y": 10, "w": 25, "h": 10},
        reference_box_unit="percent",
        reference_width_cm=10.0,
    )
    assert result.calibrated is True
    assert result.px_per_cm == pytest.approx(20.0)


def test_credit_card_orientation() -> None:
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    landscape = calibrate(
        image,
        reference_type="credit_card",
        reference_box=[0, 0, 256, 161],
        reference_box_unit="pixel",
    )
    assert landscape.px_per_cm == pytest.approx(256 / 8.56, rel=1e-3)

    portrait = calibrate(
        image,
        reference_type="credit_card",
        reference_box=[0, 0, 161, 256],
        reference_box_unit="pixel",
    )
    assert portrait.px_per_cm == pytest.approx(256 / 8.56, rel=1e-3)


def test_aruco_marker_is_detected() -> None:
    if not hasattr(cv2, "aruco") or not hasattr(cv2.aruco, "generateImageMarker"):
        pytest.skip("OpenCV build without ArUco marker generator")

    marker_px = 200
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker = cv2.aruco.generateImageMarker(dictionary, 0, marker_px)
    canvas = np.full((600, 600), 255, dtype=np.uint8)
    canvas[200:400, 200:400] = marker
    image = cv2.cvtColor(canvas, cv2.COLOR_GRAY2RGB)

    result = calibrate(
        image, reference_type="aruco", aruco_marker_cm=5.0, frame_width_cm=40
    )
    assert result.calibrated is True
    assert result.method == "aruco"
    assert result.px_per_cm == pytest.approx(marker_px / 5.0, rel=0.12)


def test_missing_reference_is_flagged_as_assumption() -> None:
    image = np.zeros((600, 800, 3), dtype=np.uint8)
    result = calibrate(image, reference_type="none", frame_width_cm=40)
    assert result.calibrated is False
    assert result.method == "assumed_frame"
    assert result.px_per_cm == pytest.approx(20.0)
    assert result.notes
