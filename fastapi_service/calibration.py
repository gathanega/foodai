"""Kalibrasi piksel ke satuan metrik.

Urutan prioritas:
1. ``pixel_per_metric`` yang diberikan eksplisit.
2. Penanda ArUco yang terdeteksi otomatis.
3. Kotak objek acuan (kartu kredit, koin, atau objek dengan ukuran diketahui).
4. Asumsi lebar bingkai (tidak terkalibrasi, hanya perkiraan).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import cv2
import numpy as np


@dataclass
class CalibrationResult:
    calibrated: bool
    method: str
    px_per_cm: float | None
    reference: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "calibrated": self.calibrated,
            "method": self.method,
            "pixel_per_metric": round(self.px_per_cm, 4) if self.px_per_cm else None,
            "reference": self.reference,
            "notes": self.notes,
        }


def _box_to_pixels(
    box: dict[str, Any] | list[float] | tuple[float, ...],
    image_width: int,
    image_height: int,
    unit: str = "percent",
) -> tuple[float, float, float, float]:
    if isinstance(box, dict):
        x = float(box.get("x", 0))
        y = float(box.get("y", 0))
        w = float(box.get("w", 0))
        h = float(box.get("h", 0))
    else:
        x, y, w, h = (float(value) for value in box[:4])

    if unit == "percent":
        x = x / 100.0 * image_width
        y = y / 100.0 * image_height
        w = w / 100.0 * image_width
        h = h / 100.0 * image_height

    x = max(0.0, min(x, image_width - 1))
    y = max(0.0, min(y, image_height - 1))
    w = max(0.0, min(w, image_width - x))
    h = max(0.0, min(h, image_height - y))
    return x, y, w, h


def _detect_aruco(
    image_rgb: np.ndarray, marker_size_cm: float
) -> dict[str, Any] | None:
    """Deteksi ArUco dan hitung piksel per cm dari sisi penanda."""
    if not hasattr(cv2, "aruco"):
        return None

    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    dictionary_ids = [
        cv2.aruco.DICT_4X4_50,
        cv2.aruco.DICT_5X5_50,
        cv2.aruco.DICT_6X6_50,
        cv2.aruco.DICT_ARUCO_ORIGINAL,
    ]

    best: dict[str, Any] | None = None
    for dictionary_id in dictionary_ids:
        try:
            dictionary = cv2.aruco.getPredefinedDictionary(dictionary_id)
            if hasattr(cv2.aruco, "ArucoDetector"):
                parameters = cv2.aruco.DetectorParameters()
                corners, ids, _ = cv2.aruco.ArucoDetector(
                    dictionary, parameters
                ).detectMarkers(gray)
            else:  # OpenCV < 4.7
                corners, ids, _ = cv2.aruco.detectMarkers(gray, dictionary)
        except Exception:  # noqa: BLE001 - kamus tidak tersedia pada build tertentu
            continue

        if corners is None or len(corners) == 0:
            continue

        for index, marker_corners in enumerate(corners):
            points = np.asarray(marker_corners, dtype=np.float32).reshape(4, 2)
            sides = [
                float(np.linalg.norm(points[i] - points[(i + 1) % 4]))
                for i in range(4)
            ]
            side_px = float(np.mean(sides))
            if side_px < 12:
                continue
            ppcm = side_px / marker_size_cm
            flat_ids = np.asarray(ids).reshape(-1) if ids is not None else []
            marker_id = int(flat_ids[index]) if len(flat_ids) > index else None
            candidate = {
                "px_per_cm": ppcm,
                "side_px": side_px,
                "marker_id": marker_id,
                "marker_cm": marker_size_cm,
                "corners": [[round(float(x), 2), round(float(y), 2)] for x, y in points],
            }
            if best is None or candidate["side_px"] > best["side_px"]:
                best = candidate

    return best


def _calibrate_from_box(
    box: dict[str, Any] | list[float] | tuple[float, ...],
    image_width: int,
    image_height: int,
    unit: str,
    reference_type: str,
    reference_width_cm: float,
    reference_height_cm: float,
) -> tuple[float, dict[str, Any], str, list[str]]:
    x, y, w, h = _box_to_pixels(box, image_width, image_height, unit)
    if w <= 0 or h <= 0:
        raise ValueError("Kotak acuan tidak valid (lebar/tinggi nol).")

    notes: list[str] = []
    if reference_type == "credit_card":
        long_cm = max(reference_width_cm, reference_height_cm)
        short_cm = min(reference_width_cm, reference_height_cm)
        if w >= h:
            ppcm = w / reference_width_cm
            orientation = "landscape"
        else:
            ppcm = h / reference_width_cm
            orientation = "portrait"
        aspect = max(w, h) / max(1e-6, min(w, h))
        expected = long_cm / short_cm
        if abs(aspect - expected) > 0.45:
            notes.append(
                "Rasio kotak acuan berbeda dari rasio kartu kredit; "
                "gambar kotak serapat mungkin pada tepi kartu."
            )
        reference = {
            "type": "credit_card",
            "box_px": [round(x, 2), round(y, 2), round(w, 2), round(h, 2)],
            "known_width_cm": reference_width_cm,
            "known_height_cm": reference_height_cm,
            "orientation": orientation,
        }
    elif reference_type == "coin":
        diameter_cm = reference_width_cm
        ppcm = max(w, h) / diameter_cm
        reference = {
            "type": "coin",
            "box_px": [round(x, 2), round(y, 2), round(w, 2), round(h, 2)],
            "known_diameter_cm": diameter_cm,
        }
    else:
        ppcm = w / reference_width_cm
        reference = {
            "type": "reference_box",
            "box_px": [round(x, 2), round(y, 2), round(w, 2), round(h, 2)],
            "known_width_cm": reference_width_cm,
            "known_height_cm": reference_height_cm,
        }

    return ppcm, reference, "reference_box", notes


def calibrate(
    image_rgb: np.ndarray,
    *,
    pixel_per_metric: float | None = None,
    reference_type: str = "aruco",
    reference_file_rgb: np.ndarray | None = None,
    reference_box: dict[str, Any] | list[float] | tuple[float, ...] | None = None,
    reference_box_unit: str = "percent",
    reference_width_cm: float = 8.56,
    reference_height_cm: float = 5.398,
    aruco_marker_cm: float = 5.0,
    frame_width_cm: float = 40.0,
) -> CalibrationResult:
    image_height, image_width = image_rgb.shape[:2]
    reference_type = (reference_type or "aruco").lower()
    notes: list[str] = []

    # 1) Nilai eksplisit.
    if pixel_per_metric is not None and pixel_per_metric > 0:
        return CalibrationResult(
            calibrated=True,
            method="manual_pixel_per_metric",
            px_per_cm=float(pixel_per_metric),
            reference={
                "type": "manual",
                "pixel_per_metric": float(pixel_per_metric),
                "source": "request",
            },
            notes=["Skala diberikan langsung oleh klien."],
        )

    # 2) ArUco.
    if reference_type in {"aruco", "auto", "marker"}:
        candidates: list[tuple[np.ndarray, str]] = []
        if reference_file_rgb is not None:
            candidates.append((reference_file_rgb, "reference_file"))
        candidates.append((image_rgb, "main_image"))

        for target_image, source in candidates:
            marker = _detect_aruco(target_image, aruco_marker_cm)
            if marker:
                reference = {
                    "type": "aruco",
                    "marker_id": marker["marker_id"],
                    "marker_cm": marker["marker_cm"],
                    "side_px": round(marker["side_px"], 2),
                    "corners": marker["corners"],
                    "source": source,
                }
                return CalibrationResult(
                    calibrated=True,
                    method="aruco",
                    px_per_cm=marker["px_per_cm"],
                    reference=reference,
                    notes=["Skala dihitung dari sisi penanda ArUco."],
                )
        notes.append("Penanda ArUco tidak terdeteksi.")

    # 3) Kotak acuan manual.
    if reference_box is not None:
        try:
            ppcm, reference, method, box_notes = _calibrate_from_box(
                reference_box,
                image_width,
                image_height,
                reference_box_unit,
                reference_type,
                reference_width_cm,
                reference_height_cm,
            )
            return CalibrationResult(
                calibrated=True,
                method=method,
                px_per_cm=ppcm,
                reference=reference,
                notes=box_notes,
            )
        except ValueError as error:
            notes.append(str(error))

    # 4) Asumsi lebar bingkai.
    if reference_type in {"aruco", "auto", "marker", "credit_card", "coin", "custom", "none", "frame"}:
        ppcm = image_width / frame_width_cm if frame_width_cm > 0 else None
        notes.append(
            "Tidak ada acuan terdeteksi. Ukuran dihitung dengan asumsi lebar bingkai "
            f"{frame_width_cm:g} cm dan perlu dianggap perkiraan."
        )
        return CalibrationResult(
            calibrated=False,
            method="assumed_frame",
            px_per_cm=ppcm,
            reference={
                "type": "frame",
                "frame_width_cm": frame_width_cm,
                "frame_width_px": image_width,
            },
            notes=notes,
        )

    return CalibrationResult(
        calibrated=False,
        method="none",
        px_per_cm=None,
        notes=notes + ["Kalibrasi tidak tersedia; dimensi metrik tidak dihitung."],
    )
