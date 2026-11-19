from __future__ import annotations

from pathlib import Path

from halal_db import HalalRegistry

REGISTRY = Path(__file__).resolve().parents[1] / "data" / "halal_registry.json"


def registry() -> HalalRegistry:
    return HalalRegistry(REGISTRY)


def test_class_status_defaults() -> None:
    db = registry()
    assert db.lookup("daging_babi", 0.95, 0.5)["status"] == "HARAM"
    assert db.lookup("daging_sapi", 0.95, 0.5)["status"] == "HALAL"
    assert db.lookup("makanan_kemasan", 0.95, 0.5)["status"] == "SYUBHAT"


def test_verified_barcode_can_clear_packaged_food() -> None:
    verdict = registry().lookup("makanan_kemasan", 0.9, 0.5, barcode="8990000000001")
    assert verdict["status"] == "HALAL"
    assert verdict["certificate"] == "SAMPLE-HALAL-0001"


def test_haram_barcode_is_not_overridden_by_visual_class() -> None:
    verdict = registry().lookup(
        "sosis_sapi", 0.9, 0.5, barcode="8990000000002"
    )
    assert verdict["status"] == "HARAM"


def test_ingredient_haram_keyword() -> None:
    verdict = registry().lookup(
        "daging_sapi",
        0.95,
        0.5,
        ingredients="Daging sapi, garam, lemak babi, gula",
    )
    assert verdict["status"] == "HARAM"
    assert "babi" in verdict["matched_keywords"]


def test_ingredient_doubtful_keyword() -> None:
    verdict = registry().lookup(
        "daging_sapi", 0.95, 0.5, ingredients="Gula, gelatin, pewarna"
    )
    assert verdict["status"] == "SYUBHAT"


def test_low_confidence_never_passes_as_halal() -> None:
    assert registry().lookup("daging_sapi", 0.4, 0.5)["status"] == "SYUBHAT"


def test_low_confidence_haram_stays_haram() -> None:
    assert registry().lookup("daging_babi", 0.4, 0.5)["status"] == "HARAM"
