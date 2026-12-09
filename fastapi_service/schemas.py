"""Skema JSON respons layanan inferensi (dokumentasi OpenAPI + validasi)."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

HalalStatus = Literal["HALAL", "HARAM", "SYUBHAT"]
SafetyFlag = Literal[
    "HARAM_DETECTED", "NEEDS_VERIFICATION", "HALAL_ONLY", "NO_OBJECTS"
]


class BoundingBox(BaseModel):
    x_min: int
    y_min: int
    x_max: int
    y_max: int


class Measurements(BaseModel):
    width_cm: float | None = None
    height_cm: float | None = None
    area_cm2: float | None = None
    bounding_area_cm2: float | None = None
    estimated_volume_cm3: float | None = None
    bbox_width_px: float
    bbox_height_px: float
    mask_area_px: int


class DetectedItem(BaseModel):
    object_id: int
    class_name: str
    display_name: str
    confidence_score: float
    halal_status: HalalStatus
    halal_reason: str
    halal_source: str
    matched_keywords: list[str] = Field(default_factory=list)
    barcode: str | None = None
    certificate: str | None = None
    measurements: Measurements
    bounding_box: BoundingBox
    mask_polygon: list[list[float]] = Field(default_factory=list)


class Summary(BaseModel):
    halal_count: int
    haram_count: int
    syubhat_count: int
    total_item_count: int
    overall_safety_flag: SafetyFlag
    class_counts: dict[str, int] = Field(default_factory=dict)


class CalibrationInfo(BaseModel):
    calibrated: bool
    method: str
    pixel_per_metric: float | None = None
    reference: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)


class ImageInfo(BaseModel):
    width: int
    height: int


class EngineInfo(BaseModel):
    name: str
    demo: bool
    model_variant: str
    model_path: str | None = None
    confidence_threshold: float
    iou_threshold: float
    classes: list[str] = Field(default_factory=list)
    scenario: str | None = None
    fallback_reason: str | None = None


class PredictionResponse(BaseModel):
    frame_id: str
    timestamp: str
    total_objects_detected: int
    detected_items: list[DetectedItem]
    summary: Summary
    calibration: CalibrationInfo
    image: ImageInfo
    engine: EngineInfo
    processing_ms: int
    overlay_png_base64: str | None = None
    warning: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok"]
    model: EngineInfo
    calibration_required: bool
    max_upload_mb: int


class TextVerifyRequest(BaseModel):
    """Masukan verifikasi teks. Minimal satu field harus diisi."""

    product_name: str | None = Field(None, max_length=200)
    barcode: str | None = Field(None, max_length=64)
    certificate_number: str | None = Field(None, max_length=120)
    bpom_number: str | None = Field(None, max_length=40)
    company: str | None = Field(None, max_length=200)
    ingredients: str | None = Field(None, max_length=4000)

    @model_validator(mode="after")
    def at_least_one_field(self) -> "TextVerifyRequest":
        values = (
            self.product_name,
            self.barcode,
            self.certificate_number,
            self.bpom_number,
            self.company,
            self.ingredients,
        )
        if not any(str(value or "").strip() for value in values):
            raise ValueError(
                "Isi minimal satu: product_name, barcode, certificate_number, "
                "bpom_number, company, atau ingredients."
            )
        return self
