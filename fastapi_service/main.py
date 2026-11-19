"""Layanan AI food.ai: FastAPI + YOLOv8-seg.

Jalankan:
    uvicorn main:app --host 0.0.0.0 --port 8001

Pipeline:
    ingest → deteksi/segmentasi → kalibrasi piksel-metrik → hitung objek &
    dimensi → verifikasi halal → JSON + overlay.

Tanpa bobot ``weights/best.pt`` layanan berjalan dalam mode demo
(``ALLOW_DEMO=true``) agar antarmuka tetap dapat diuji. Semua keluaran demo
ditandai ``engine.demo=true`` dan ``warning``.
"""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from detector import DetectorUnavailable
from halal_db import HalalRegistry
from kemenag import KemenagRegistry
from official_portals import OfficialPortals
from pipeline import (
    AnalyzeOptions,
    CalibrationRequired,
    ImageDecodeError,
    Pipeline,
)
from schemas import HealthResponse, PredictionResponse, TextVerifyRequest
from verification import TextVerifier

logging.basicConfig(
    level=getattr(logging, settings.log_level, logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("foodai")

app = FastAPI(
    title="food.ai inference",
    version="2.0.0",
    description=(
        "Deteksi makanan, klasifikasi halal, penghitungan objek, dan estimasi "
        "dimensi fisik dari citra."
    ),
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@lru_cache(maxsize=1)
def get_pipeline() -> Pipeline:
    return Pipeline(settings)


@lru_cache(maxsize=1)
def get_text_verifier() -> TextVerifier:
    return TextVerifier(
        registry=HalalRegistry(settings.halal_registry_path, settings.halal_api_url),
        kemenag=KemenagRegistry(
            snapshot_path=settings.kemenag_snapshot_path,
            api_url=settings.kemenag_api_url,
            api_key=settings.kemenag_api_key,
            timeout=settings.kemenag_timeout,
            api_official=settings.kemenag_api_official,
        ),
        portals=OfficialPortals(
            enabled=settings.official_portals, timeout=settings.portal_timeout
        ),
    )


def _parse_reference_box(raw: str | None) -> dict[str, Any] | list[float] | None:
    if raw is None or not raw.strip():
        return None
    text = raw.strip()
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        try:
            values = [float(part) for part in text.split(",")]
        except ValueError as error:
            raise HTTPException(
                status_code=422,
                detail="reference_box harus berupa JSON {x,y,w,h} atau empat angka dipisah koma.",
            ) from error
        if len(values) != 4:
            raise HTTPException(
                status_code=422, detail="reference_box memerlukan empat angka."
            )
        return values
    if isinstance(parsed, dict):
        required = {"x", "y", "w", "h"}
        if not required.issubset(parsed):
            raise HTTPException(
                status_code=422, detail="reference_box memerlukan kunci x, y, w, dan h."
            )
        return {key: float(parsed[key]) for key in required}
    if isinstance(parsed, list) and len(parsed) == 4:
        return [float(value) for value in parsed]
    raise HTTPException(status_code=422, detail="Format reference_box tidak dikenali.")


def _read_upload(upload: UploadFile, label: str) -> bytes:
    data = upload.file.read()
    if not data:
        raise HTTPException(status_code=400, detail=f"{label} kosong.")
    limit = settings.max_upload_mb * 1024 * 1024
    if len(data) > limit:
        raise HTTPException(
            status_code=413,
            detail=f"{label} melebihi batas {settings.max_upload_mb} MB.",
        )
    return data


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "service": "food.ai inference",
        "version": "2.0.0",
        "docs": "/docs",
        "endpoints": [
            "/health",
            "/classes",
            "/predict",
            "/verify-text",
            "/kemenag/status",
        ],
    }


@app.get("/health", response_model=HealthResponse)
def health() -> dict[str, Any]:
    try:
        return get_pipeline().health()
    except DetectorUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.get("/classes")
def classes() -> dict[str, Any]:
    return get_pipeline().classes()


@app.get("/kemenag/status")
def kemenag_status() -> dict[str, Any]:
    """Status sumber database Kemenag yang sedang aktif."""
    verifier = get_text_verifier()
    status = dict(verifier.kemenag.status())
    portals = verifier.portals
    status["portals"] = {
        "enabled": bool(portals and portals.enabled),
        "bpjph": "https://bpjph.halal.go.id/cari/sertifikat",
        "bpom": "https://cekbpom.pom.go.id/all-produk",
        "last_error": portals.last_error if portals else None,
    }
    return status


@app.post("/verify-text")
def verify_text(payload: TextVerifyRequest) -> dict[str, Any]:
    """Verifikasi nama produk/barcode/sertifikat/bahan ke database Kemenag."""
    try:
        return get_text_verifier().verify(
            product_name=payload.product_name,
            barcode=payload.barcode,
            certificate_number=payload.certificate_number,
            bpom_number=payload.bpom_number,
            company=payload.company,
            ingredients=payload.ingredients,
        )
    except Exception as error:  # noqa: BLE001
        logger.exception("Verifikasi teks gagal")
        raise HTTPException(
            status_code=500, detail="Verifikasi teks gagal diproses."
        ) from error


@app.post("/predict", response_model=PredictionResponse)
def predict(
    file: UploadFile = File(..., description="Foto objek makanan"),
    reference_file: UploadFile | None = File(
        None, description="Foto penanda ArUco (opsional, jika difoto terpisah)"
    ),
    reference_type: str = Form("aruco"),
    reference_width_cm: float = Form(8.56),
    reference_height_cm: float = Form(5.398),
    reference_box: str | None = Form(None),
    reference_box_unit: str = Form("percent"),
    pixel_per_metric: float | None = Form(None),
    aruco_marker_cm: float | None = Form(None),
    frame_width_cm: float | None = Form(None),
    barcode: str | None = Form(None),
    ingredients: str | None = Form(None),
    frame_id: str | None = Form(None),
    render: bool = Form(True),
) -> dict[str, Any]:
    image_bytes = _read_upload(file, "Berkas gambar")
    reference_bytes = (
        _read_upload(reference_file, "Berkas acuan") if reference_file else None
    )
    box = _parse_reference_box(reference_box)

    if reference_box_unit not in {"percent", "pixel"}:
        raise HTTPException(
            status_code=422, detail="reference_box_unit harus 'percent' atau 'pixel'."
        )
    if reference_width_cm <= 0 or reference_height_cm <= 0:
        raise HTTPException(
            status_code=422, detail="Ukuran acuan harus lebih besar dari nol."
        )
    if pixel_per_metric is not None and pixel_per_metric <= 0:
        raise HTTPException(
            status_code=422, detail="pixel_per_metric harus lebih besar dari nol."
        )
    if aruco_marker_cm is not None and aruco_marker_cm <= 0:
        raise HTTPException(
            status_code=422, detail="aruco_marker_cm harus lebih besar dari nol."
        )
    if frame_width_cm is not None and frame_width_cm <= 0:
        raise HTTPException(
            status_code=422, detail="frame_width_cm harus lebih besar dari nol."
        )

    options = AnalyzeOptions(
        frame_id=frame_id,
        reference_type=reference_type,
        reference_width_cm=reference_width_cm,
        reference_height_cm=reference_height_cm,
        reference_box=box,
        reference_box_unit=reference_box_unit,
        pixel_per_metric=pixel_per_metric,
        aruco_marker_cm=aruco_marker_cm or settings.aruco_marker_cm,
        frame_width_cm=frame_width_cm or settings.frame_width_cm,
        barcode=barcode,
        ingredients=ingredients,
        render=render,
    )

    try:
        return get_pipeline().analyze(image_bytes, reference_bytes, options)
    except DetectorUnavailable as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except ImageDecodeError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except CalibrationRequired as error:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Kalibrasi metrik diperlukan tetapi acuan tidak terdeteksi.",
                "calibration": error.calibration.to_dict(),
            },
        ) from error
    except Exception as error:  # noqa: BLE001
        logger.exception("Inferensi gagal")
        raise HTTPException(
            status_code=500, detail="Inferensi gagal diproses pada layanan AI."
        ) from error


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=False)
