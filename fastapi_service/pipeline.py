"""Orkestrasi pipeline: ingest → segmentasi → kalibrasi → hitung → verifikasi → JSON."""
from __future__ import annotations

import hashlib
import io
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import numpy as np
from PIL import Image, ImageOps

from calibration import CalibrationResult, calibrate
from config import Settings, settings as default_settings
from detector import Detection, DemoDetector, YoloSegDetector, create_detector
from halal_db import HalalRegistry
from render import render_overlay
from taxonomy import TARGET_CLASSES


class ImageDecodeError(ValueError):
    pass


class CalibrationRequired(ValueError):
    def __init__(self, calibration: CalibrationResult) -> None:
        super().__init__("Kalibrasi metrik diperlukan.")
        self.calibration = calibration


@dataclass
class AnalyzeOptions:
    frame_id: str | None = None
    reference_type: str = "aruco"
    reference_width_cm: float = 8.56
    reference_height_cm: float = 5.398
    reference_box: dict[str, Any] | list[float] | None = None
    reference_box_unit: str = "percent"
    pixel_per_metric: float | None = None
    aruco_marker_cm: float = 5.0
    frame_width_cm: float = 40.0
    barcode: str | None = None
    ingredients: str | None = None
    render: bool = True
    extra: dict[str, Any] = field(default_factory=dict)


PACKAGED_CLASSES = {"makanan_kemasan", "sosis_sapi", "sosis_babi"}


def decode_image(data: bytes) -> np.ndarray:
    try:
        image = Image.open(io.BytesIO(data))
        image = ImageOps.exif_transpose(image).convert("RGB")
    except Exception as error:  # noqa: BLE001
        raise ImageDecodeError("Berkas bukan gambar yang valid.") from error
    if image.width < 32 or image.height < 32:
        raise ImageDecodeError("Resolusi gambar terlalu kecil (minimum 32 x 32 piksel).")
    return np.asarray(image)


def _rounded(value: float | None) -> float | None:
    return round(float(value), 2) if value is not None else None


class Pipeline:
    def __init__(self, config: Settings | None = None) -> None:
        self.settings = config or default_settings
        self.detector, self.fallback_reason = create_detector(self.settings)
        self.registry = HalalRegistry(
            self.settings.halal_registry_path, self.settings.halal_api_url
        )
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Informasi layanan
    # ------------------------------------------------------------------
    def health(self) -> dict[str, Any]:
        info = self.detector.info()
        info.update(
            {
                "confidence_threshold": self.settings.confidence_threshold,
                "iou_threshold": self.settings.iou_threshold,
                "fallback_reason": self.fallback_reason,
            }
        )
        return {
            "status": "ok",
            "model": info,
            "calibration_required": self.settings.require_calibration,
            "max_upload_mb": self.settings.max_upload_mb,
        }

    def classes(self) -> dict[str, Any]:
        return {
            "classes": [
                {"class_name": name, **self.registry.class_info(name)}
                for name in TARGET_CLASSES
            ],
            "disclaimer": self.registry.disclaimer,
        }

    # ------------------------------------------------------------------
    # Analisis
    # ------------------------------------------------------------------
    def analyze(
        self,
        image_bytes: bytes,
        reference_bytes: bytes | None,
        options: AnalyzeOptions,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        image_rgb = decode_image(image_bytes)
        reference_rgb = decode_image(reference_bytes) if reference_bytes else None
        height, width = image_rgb.shape[:2]

        calibration = calibrate(
            image_rgb,
            pixel_per_metric=options.pixel_per_metric,
            reference_type=options.reference_type,
            reference_file_rgb=reference_rgb,
            reference_box=options.reference_box,
            reference_box_unit=options.reference_box_unit,
            reference_width_cm=options.reference_width_cm,
            reference_height_cm=options.reference_height_cm,
            aruco_marker_cm=options.aruco_marker_cm,
            frame_width_cm=options.frame_width_cm,
        )

        if self.settings.require_calibration and not calibration.calibrated:
            raise CalibrationRequired(calibration)

        with self._lock:
            detections = self.detector.detect(image_rgb)

        detections = [
            detection
            for detection in detections
            if detection.confidence >= self.settings.confidence_threshold
        ]
        detections.sort(key=lambda detection: (round(detection.box[0]), round(detection.box[1])))

        items: list[dict[str, Any]] = []
        for index, detection in enumerate(detections, start=1):
            item = self._build_item(
                detection=detection,
                object_id=index,
                calibration=calibration,
                options=options,
            )
            items.append(item)

        summary = self._summarize(items)
        engine = self.detector.info()
        engine.update(
            {
                "confidence_threshold": self.settings.confidence_threshold,
                "iou_threshold": self.settings.iou_threshold,
                "fallback_reason": self.fallback_reason,
            }
        )

        warnings: list[str] = []
        if engine.get("demo"):
            warnings.append(
                "Mode demo aktif karena bobot YOLOv8-seg belum tersedia. Keluaran "
                "bukan hasil inferensi model nyata."
            )
        if not calibration.calibrated:
            warnings.append(
                "Kalibrasi metrik tidak terverifikasi; ukuran cm hanya perkiraan."
            )

        calibration_dict = calibration.to_dict()
        overlay = (
            render_overlay(image_rgb, items, calibration_dict) if options.render else None
        )
        processing_ms = int(round((time.perf_counter() - started) * 1000))

        return {
            "frame_id": options.frame_id or self._frame_id(image_bytes),
            "timestamp": datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z"),
            "total_objects_detected": len(items),
            "detected_items": items,
            "summary": summary,
            "calibration": calibration_dict,
            "image": {"width": width, "height": height},
            "engine": engine,
            "processing_ms": processing_ms,
            "overlay_png_base64": overlay,
            "warning": " ".join(warnings) if warnings else None,
        }

    # ------------------------------------------------------------------
    # Pembentukan item
    # ------------------------------------------------------------------
    def _build_item(
        self,
        detection: Detection,
        object_id: int,
        calibration: CalibrationResult,
        options: AnalyzeOptions,
    ) -> dict[str, Any]:
        ppcm = calibration.px_per_cm
        width_cm = _rounded(detection.width_px / ppcm) if ppcm else None
        height_cm = _rounded(detection.height_px / ppcm) if ppcm else None
        bounding_area_cm2 = (
            _rounded(detection.bbox_area_px / (ppcm**2)) if ppcm else None
        )

        area_px = detection.mask_area_px or detection.bbox_area_px
        area_cm2 = _rounded(area_px / (ppcm**2)) if ppcm else None
        volume_cm3 = (
            _rounded(area_cm2 * height_cm) if area_cm2 and height_cm else None
        )

        use_barcode = options.barcode if detection.class_name in PACKAGED_CLASSES else None
        use_ingredients = (
            options.ingredients if detection.class_name in PACKAGED_CLASSES else None
        )
        verdict = self.registry.lookup(
            class_name=detection.class_name,
            confidence=detection.confidence,
            threshold=self.settings.confidence_threshold,
            barcode=use_barcode,
            ingredients=use_ingredients,
        )

        x1, y1, x2, y2 = detection.box
        return {
            "object_id": object_id,
            "class_name": detection.class_name,
            "display_name": self.registry.display_name(detection.class_name),
            "confidence_score": round(float(detection.confidence), 4),
            "halal_status": verdict["status"],
            "halal_reason": verdict["reason"],
            "halal_source": verdict["source"],
            "matched_keywords": verdict["matched_keywords"],
            "barcode": verdict["barcode"],
            "certificate": verdict["certificate"],
            "measurements": {
                "width_cm": width_cm,
                "height_cm": height_cm,
                "area_cm2": area_cm2,
                "bounding_area_cm2": bounding_area_cm2,
                "estimated_volume_cm3": volume_cm3,
                "bbox_width_px": round(float(detection.width_px), 1),
                "bbox_height_px": round(float(detection.height_px), 1),
                "mask_area_px": int(area_px),
            },
            "bounding_box": {
                "x_min": int(round(x1)),
                "y_min": int(round(y1)),
                "x_max": int(round(x2)),
                "y_max": int(round(y2)),
            },
            "mask_polygon": detection.polygon,
        }

    @staticmethod
    def _summarize(items: list[dict[str, Any]]) -> dict[str, Any]:
        halal = sum(1 for item in items if item["halal_status"] == "HALAL")
        haram = sum(1 for item in items if item["halal_status"] == "HARAM")
        syubhat = sum(1 for item in items if item["halal_status"] == "SYUBHAT")

        class_counts: dict[str, int] = {}
        for item in items:
            name = item["class_name"]
            class_counts[name] = class_counts.get(name, 0) + 1

        if haram > 0:
            flag = "HARAM_DETECTED"
        elif syubhat > 0:
            flag = "NEEDS_VERIFICATION"
        elif items:
            flag = "HALAL_ONLY"
        else:
            flag = "NO_OBJECTS"

        return {
            "halal_count": halal,
            "haram_count": haram,
            "syubhat_count": syubhat,
            "total_item_count": len(items),
            "overall_safety_flag": flag,
            "class_counts": class_counts,
        }

    @staticmethod
    def _frame_id(image_bytes: bytes) -> str:
        digest = hashlib.sha256(image_bytes).digest()
        number = int.from_bytes(digest[:3], "big") % 100_000
        return f"FRAME_{number:05d}"
