from __future__ import annotations

import io

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from main import app

client = TestClient(app)


def sample_jpeg() -> bytes:
    image = Image.new("RGB", (640, 480), (230, 230, 225))
    draw = ImageDraw.Draw(image)
    draw.rectangle([80, 120, 300, 340], fill=(170, 80, 55))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=86)
    return buffer.getvalue()


def test_health_reports_demo_or_model() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert "model" in payload
    assert payload["model"]["demo"] in (True, False)


def test_classes_contains_seven_targets() -> None:
    response = client.get("/classes")
    assert response.status_code == 200
    names = [item["class_name"] for item in response.json()["classes"]]
    assert names == [
        "daging_sapi",
        "daging_babi",
        "daging_ayam",
        "sosis_babi",
        "sosis_sapi",
        "alkohol_botol",
        "makanan_kemasan",
    ]


def test_predict_with_credit_card_reference_box() -> None:
    response = client.post(
        "/predict",
        files={"file": ("foto.jpg", sample_jpeg(), "image/jpeg")},
        data={
            "reference_type": "credit_card",
            "reference_box": '{"x": 10, "y": 10, "w": 25, "h": 10}',
            "reference_box_unit": "percent",
            "reference_width_cm": "8.56",
            "render": "false",
        },
    )
    assert response.status_code == 200, response.text
    calibration = response.json()["calibration"]
    assert calibration["calibrated"] is True
    assert calibration["method"] == "reference_box"
    # 25% dari 640 px = 160 px; 160 / 8.56 = 18.69 px/cm.
    assert abs(calibration["pixel_per_metric"] - 160 / 8.56) < 0.01


def test_predict_rejects_invalid_scale() -> None:
    response = client.post(
        "/predict",
        files={"file": ("foto.jpg", sample_jpeg(), "image/jpeg")},
        data={"pixel_per_metric": "-2", "render": "false"},
    )
    assert response.status_code == 422


def test_kemenag_status_reports_snapshot() -> None:
    response = client.get("/kemenag/status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] in {"snapshot", "api", "none"}
    assert "snapshot" in payload


def test_verify_text_halal_certificate() -> None:
    response = client.post("/verify-text", json={"barcode": "8990000000001"})
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "HALAL"
    assert payload["kemenag"]["found"] is True
    assert payload["kemenag"]["record"]["certificate_number"] == "ID0010000000001"


def test_verify_text_bpom_number_is_detected_but_not_halal_proof() -> None:
    response = client.post(
        "/verify-text", json={"bpom_number": "(90)MD240935000500047"}
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "SYUBHAT"
    assert payload["query"]["bpom_number"] == "(90)MD240935000500047"
    assert payload["kemenag"]["found"] is False
    assert any("izin edar" in warning.lower() for warning in payload["warnings"])


def test_verify_text_haram_ingredient() -> None:
    response = client.post(
        "/verify-text", json={"ingredients": "gula, lemak babi, perisa"}
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["status"] == "HARAM"
    assert payload["source"] == "ingredient_rules"


def test_verify_text_requires_at_least_one_field() -> None:
    response = client.post("/verify-text", json={})
    assert response.status_code == 422


def test_predict_contract() -> None:
    response = client.post(
        "/predict",
        files={"file": ("foto.jpg", sample_jpeg(), "image/jpeg")},
        data={
            "reference_type": "none",
            "frame_width_cm": "40",
            "render": "false",
        },
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["frame_id"].startswith("FRAME_")
    assert "detected_items" in payload
    assert "summary" in payload
    assert payload["calibration"]["method"] in {
        "assumed_frame",
        "aruco",
        "reference_box",
        "manual_pixel_per_metric",
    }
    assert payload["summary"]["total_item_count"] == payload["total_objects_detected"]
