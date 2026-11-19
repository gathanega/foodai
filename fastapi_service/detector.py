"""Detektor objek + segmentasi instance.

``YoloSegDetector`` memakai Ultralytics YOLOv8-seg dengan bobot hasil
pelatihan. ``DemoDetector`` dipakai hanya saat bobot belum tersedia dan
``ALLOW_DEMO=true``; keluarannya deterministik dan selalu ditandai demo.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from typing import Any

import cv2
import numpy as np

from config import Settings
from taxonomy import TARGET_CLASSES, canonical_class

logger = logging.getLogger(__name__)


class DetectorUnavailable(RuntimeError):
    """Dilempar ketika dependensi atau bobot model tidak tersedia."""


@dataclass
class Detection:
    class_name: str
    confidence: float
    box: tuple[float, float, float, float]  # x_min, y_min, x_max, y_max (piksel)
    mask: np.ndarray | None = None  # boolean HxW
    mask_area_px: int = 0
    polygon: list[list[float]] = field(default_factory=list)

    @property
    def width_px(self) -> float:
        return max(0.0, self.box[2] - self.box[0])

    @property
    def height_px(self) -> float:
        return max(0.0, self.box[3] - self.box[1])

    @property
    def bbox_area_px(self) -> float:
        return self.width_px * self.height_px


def _mask_polygon(mask: np.ndarray) -> list[list[float]]:
    binary = (mask.astype(np.uint8) * 255)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return []
    contour = max(contours, key=cv2.contourArea)
    perimeter = cv2.arcLength(contour, True)
    epsilon = max(0.5, 0.002 * perimeter)
    approx = cv2.approxPolyDP(contour, epsilon, True)
    return [
        [round(float(point[0][0]), 1), round(float(point[0][1]), 1)]
        for point in approx
    ]


class YoloSegDetector:
    def __init__(self, settings: Settings) -> None:
        try:
            from ultralytics import YOLO
        except ImportError as error:  # pragma: no cover - bergantung lingkungan
            raise DetectorUnavailable(
                "Paket ultralytics belum terpasang. Jalankan pip install -r requirements.txt."
            ) from error

        weights = settings.model_path
        if not weights.exists():
            raise DetectorUnavailable(
                f"Bobot model tidak ditemukan di {weights}. Latih YOLOv8n-seg lalu letakkan best.pt di folder weights/."
            )

        self.settings = settings
        self.weights = weights
        self.model = YOLO(str(weights))
        self.names: dict[int, str] = dict(self.model.names)

    def info(self) -> dict[str, Any]:
        return {
            "name": "yolov8-seg",
            "demo": False,
            "model_variant": self.settings.model_variant,
            "model_path": str(self.weights),
            "classes": list(TARGET_CLASSES),
        }

    def detect(self, image_rgb: np.ndarray) -> list[Detection]:
        result = self.model.predict(
            source=image_rgb,
            conf=self.settings.confidence_threshold,
            iou=self.settings.iou_threshold,
            imgsz=self.settings.imgsz,
            verbose=False,
            retina_masks=True,
        )[0]

        detections: list[Detection] = []
        if result.boxes is None or len(result.boxes) == 0:
            return detections

        boxes = result.boxes.xyxy.cpu().numpy()
        confidences = result.boxes.conf.cpu().numpy()
        classes = result.boxes.cls.cpu().numpy().astype(int)
        masks = None
        if result.masks is not None and result.masks.data is not None:
            masks = result.masks.data.cpu().numpy()

        height, width = image_rgb.shape[:2]
        for index in range(len(boxes)):
            raw_name = self.names.get(int(classes[index]), str(classes[index]))
            class_name = canonical_class(raw_name)
            if class_name is None:
                logger.debug("Kelas model '%s' diabaikan karena di luar taksonomi.", raw_name)
                continue

            x1, y1, x2, y2 = (float(value) for value in boxes[index])
            mask = None
            mask_area = 0
            polygon: list[list[float]] = []
            if masks is not None and index < len(masks):
                mask_small = masks[index]
                if mask_small.shape != (height, width):
                    mask_small = cv2.resize(
                        mask_small, (width, height), interpolation=cv2.INTER_NEAREST
                    )
                mask = mask_small > 0.5
                mask_area = int(np.count_nonzero(mask))
                polygon = _mask_polygon(mask)

            detections.append(
                Detection(
                    class_name=class_name,
                    confidence=float(confidences[index]),
                    box=(x1, y1, x2, y2),
                    mask=mask,
                    mask_area_px=mask_area,
                    polygon=polygon,
                )
            )

        return detections


class DemoDetector:
    """Detektor sintetis untuk pengembangan antarmuka tanpa bobot model."""

    SCENARIOS: dict[str, list[tuple[str, float, tuple[float, float, float, float]]]] = {
        "mixed": [
            ("daging_sapi", 0.94, (0.07, 0.18, 0.38, 0.32)),
            ("sosis_babi", 0.89, (0.55, 0.28, 0.30, 0.15)),
        ],
        "halal": [
            ("daging_ayam", 0.92, (0.10, 0.20, 0.34, 0.34)),
            ("daging_sapi", 0.90, (0.52, 0.24, 0.34, 0.30)),
        ],
        "syubhat": [
            ("makanan_kemasan", 0.86, (0.28, 0.18, 0.40, 0.44)),
        ],
        "packaged": [
            ("makanan_kemasan", 0.88, (0.24, 0.14, 0.44, 0.50)),
            ("daging_ayam", 0.84, (0.70, 0.55, 0.22, 0.20)),
        ],
        "empty": [],
    }

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.requested_scenario = (settings.demo_scenario or "").lower()
        self.last_scenario = "mixed"

    def info(self) -> dict[str, Any]:
        return {
            "name": "demo-detector",
            "demo": True,
            "model_variant": self.settings.model_variant,
            "model_path": None,
            "classes": list(TARGET_CLASSES),
            "scenario": self.last_scenario,
        }

    def _choose_scenario(self, image_rgb: np.ndarray) -> str:
        if self.requested_scenario in self.SCENARIOS:
            return self.requested_scenario
        digest = hashlib.sha256(image_rgb.tobytes()).digest()
        # Distribusi deterministik: campuran, halal, kemasan, kosong.
        bucket = digest[0] % 100
        if bucket < 42:
            return "mixed"
        if bucket < 72:
            return "halal"
        if bucket < 90:
            return "syubhat"
        return "empty"

    def detect(self, image_rgb: np.ndarray) -> list[Detection]:
        scenario = self._choose_scenario(image_rgb)
        self.last_scenario = scenario
        height, width = image_rgb.shape[:2]
        digest = hashlib.sha256(image_rgb.tobytes()).digest()
        detections: list[Detection] = []

        for index, (class_name, base_conf, relative_box) in enumerate(
            self.SCENARIOS[scenario]
        ):
            rx, ry, rw, rh = relative_box
            x1 = rx * width
            y1 = ry * height
            x2 = min(width, (rx + rw) * width)
            y2 = min(height, (ry + rh) * height)

            mask = np.zeros((height, width), dtype=bool)
            center = (int((x1 + x2) / 2), int((y1 + y2) / 2))
            axes = (max(1, int((x2 - x1) / 2)), max(1, int((y2 - y1) / 2)))
            ellipse = np.zeros((height, width), dtype=np.uint8)
            cv2.ellipse(ellipse, center, axes, 0, 0, 360, 255, -1)
            mask = ellipse > 0

            jitter = ((digest[1 + index] % 7) - 3) / 100.0
            confidence = float(np.clip(base_conf + jitter, 0.51, 0.99))

            detections.append(
                Detection(
                    class_name=class_name,
                    confidence=confidence,
                    box=(x1, y1, x2, y2),
                    mask=mask,
                    mask_area_px=int(np.count_nonzero(mask)),
                    polygon=_mask_polygon(mask),
                )
            )

        return detections


def create_detector(settings: Settings) -> tuple[YoloSegDetector | DemoDetector, str | None]:
    """Kembalikan detektor dan alasan fallback (jika ada)."""
    try:
        return YoloSegDetector(settings), None
    except DetectorUnavailable as error:
        if not settings.allow_demo:
            raise
        logger.warning("%s Mode demo diaktifkan.", error)
        return DemoDetector(settings), str(error)
