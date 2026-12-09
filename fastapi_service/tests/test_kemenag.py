from __future__ import annotations

import io
import json
from pathlib import Path

from halal_db import HalalRegistry
from kemenag import KemenagRegistry, normalize_barcode, normalize_bpom, normalize_record
from verification import TextVerifier

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "data" / "kemenag_snapshot.json"
REGISTRY = BASE / "data" / "halal_registry.json"


def kemenag() -> KemenagRegistry:
    return KemenagRegistry(SNAPSHOT)


def verifier() -> TextVerifier:
    return TextVerifier(HalalRegistry(REGISTRY), kemenag())


def test_snapshot_status_and_records() -> None:
    status = kemenag().status()
    assert status["mode"] == "snapshot"
    assert status["configured"] is True
    assert status["snapshot"]["records"] == 3
    assert status["snapshot"]["demo"] is True
    assert status["snapshot"]["official"] is False


def test_search_by_barcode() -> None:
    results = kemenag().search(barcode="8990000000001")
    assert len(results) == 1
    assert results[0]["certificate_number"] == "ID0010000000001"
    assert results[0]["product_name"] == "Sosis Sapi Contoh"


def test_normalize_bpom_handles_gs1_and_bpom_prefix() -> None:
    assert normalize_bpom("(90)MD240935000500047") == "MD240935000500047"
    assert normalize_bpom("(90)MD219331003145(91)221211") == "MD219331003145"
    assert normalize_bpom("BPOM MD 240935000500047") == "MD240935000500047"
    assert normalize_bpom("md240935000500047") == "MD240935000500047"
    assert normalize_bpom("") == ""


def test_search_by_bpom_number(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot-bpom.json"
    snapshot.write_text(
        json.dumps(
            {
                "metadata": {"official": False, "demo": True},
                "records": [
                    {
                        "certificate_number": "ID-BPOM-1",
                        "bpom_number": "MD240935000500047",
                        "product_name": "Produk BPOM Contoh",
                        "status": "HALAL",
                        "valid_until": "2030-01-01",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    results = KemenagRegistry(snapshot).search(
        bpom_number="(90)MD240935000500047"
    )

    assert len(results) == 1
    assert results[0]["bpom_number"] == "MD240935000500047"
    assert results[0]["bpom_key"] == "MD240935000500047"


def test_unknown_bpom_number_is_syubhat_with_warning() -> None:
    result = verifier().verify(bpom_number="(90)MD240935000500047")

    assert result["status"] == "SYUBHAT"
    assert result["source"] == "not_found"
    assert result["kemenag"]["found"] is False
    assert result["query"]["bpom_number"] == "(90)MD240935000500047"
    assert any("izin edar" in warning.lower() for warning in result["warnings"])


def test_search_by_product_name_is_case_insensitive() -> None:
    results = kemenag().search(product_name="mie instan")
    assert len(results) == 1
    assert results[0]["company"] == "PT Contoh Mi Sejahtera"


def test_expired_certificate_is_flagged() -> None:
    record = kemenag().search(barcode="8990000000003")[0]
    assert record["expired"] is True


def test_verified_snapshot_barcode_is_halal_but_not_official() -> None:
    result = verifier().verify(barcode="8990000000001")
    assert result["status"] == "HALAL"
    assert result["source"] == "kemenag_snapshot"
    assert result["kemenag"]["found"] is True
    assert result["official"] is False
    assert result["verified"] is False
    assert any("contoh" in warning.lower() for warning in result["warnings"])


def test_expired_certificate_needs_verification() -> None:
    result = verifier().verify(barcode="8990000000003")
    assert result["status"] == "SYUBHAT"
    assert "berakhir" in result["reason"]


def test_haram_ingredient_overrides_certificate() -> None:
    result = verifier().verify(
        barcode="8990000000001", ingredients="gula, lemak babi, garam"
    )
    assert result["status"] == "HARAM"
    assert result["source"] == "ingredient_rules"
    assert "babi" in result["ingredients"]["haram_keywords"]


def test_doubtful_ingredient_downgrades_halal() -> None:
    result = verifier().verify(
        barcode="8990000000001", ingredients="gula, gelatin, pewarna"
    )
    assert result["status"] == "SYUBHAT"
    assert "gelatin" in result["ingredients"]["syubhat_keywords"]


def test_local_demo_haram_barcode_is_haram() -> None:
    result = verifier().verify(barcode="8990000000002")
    assert result["status"] == "HARAM"
    assert result["source"] == "local_registry"
    assert result["kemenag"]["found"] is False


def test_unknown_text_is_syubhat() -> None:
    result = verifier().verify(product_name="Produk Tidak Dikenal")
    assert result["status"] == "SYUBHAT"
    assert result["source"] == "not_found"


def test_missing_snapshot_reports_unconfigured(tmp_path: Path) -> None:
    empty = KemenagRegistry(tmp_path / "missing.json")
    result = TextVerifier(HalalRegistry(REGISTRY), empty).verify(
        product_name="Apa Saja"
    )
    assert result["status"] == "SYUBHAT"
    assert result["kemenag"]["configured"] is False
    assert any("belum dikonfigurasi" in warning for warning in result["warnings"])


def test_alias_columns_are_normalized() -> None:
    record = normalize_record(
        {
            "nomor_sertifikat": "ID009",
            "nama_produk": "Produk Alias",
            "nama_pelaku_usaha": "PT Alias",
            "berlaku_sampai": "31/12/2030",
            "status_halal": "halal",
        },
        source="kemenag_snapshot",
        official=True,
        demo=False,
    )
    assert record["certificate_number"] == "ID009"
    assert record["product_name"] == "Produk Alias"
    assert record["company"] == "PT Alias"
    assert record["valid_until"] == "2030-12-31"
    assert record["expired"] is False
    assert normalize_barcode("899-000 1") == "8990001"


def test_official_usable_record_is_marked_verified(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(
        json.dumps(
            {
                "metadata": {"official": True, "demo": False, "source": "Uji resmi"},
                "records": [
                    {
                        "certificate_number": "ID-RESMI-1",
                        "product_name": "Produk Resmi",
                        "barcode": "8997777777777",
                        "valid_until": "2030-01-01",
                        "status": "HALAL",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = TextVerifier(HalalRegistry(REGISTRY), KemenagRegistry(snapshot)).verify(
        barcode="8997777777777"
    )

    assert result["status"] == "HALAL"
    assert result["official"] is True
    assert result["verified"] is True
    assert result["source"] == "kemenag_snapshot"
    assert result["warnings"] == []


def test_revoked_certificate_is_not_verified(tmp_path: Path) -> None:
    snapshot = tmp_path / "snapshot.json"
    snapshot.write_text(
        json.dumps(
            {
                "metadata": {"official": True, "demo": False, "source": "Uji resmi"},
                "records": [
                    {
                        "certificate_number": "ID-RESMI-2",
                        "product_name": "Produk Dicabut",
                        "barcode": "8997777777778",
                        "valid_until": "2030-01-01",
                        "status": "HALAL",
                        "revoked": True,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    result = TextVerifier(HalalRegistry(REGISTRY), KemenagRegistry(snapshot)).verify(
        barcode="8997777777778"
    )

    assert result["status"] == "SYUBHAT"
    assert result["verified"] is False
    assert "dicabut" in result["reason"]


class _FakeResponse(io.BytesIO):
    def __enter__(self) -> "_FakeResponse":
        return self

    def __exit__(self, *args: object) -> None:
        self.close()


def test_api_mode_parses_json_records(monkeypatch, tmp_path: Path) -> None:
    captured: dict[str, str] = {}

    def fake_urlopen(request, timeout=None):
        captured["url"] = request.full_url
        captured["auth"] = request.headers.get("Authorization", "")
        return _FakeResponse(
            json.dumps(
                {
                    "data": [
                        {
                            "nomor_sertifikat": "ID-API-1",
                            "nama_produk": "Produk API",
                            "nama_pelaku_usaha": "PT API",
                            "berlaku_sampai": "2031-01-01",
                        }
                    ]
                }
            ).encode()
        )

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    registry = KemenagRegistry(
        tmp_path / "missing.json",
        api_url="https://contoh.invalid/api/halal/search",
        api_key="rahasia",
        timeout=1,
    )
    results = registry.search(product_name="Produk API")
    assert len(results) == 1
    assert results[0]["certificate_number"] == "ID-API-1"
    assert results[0]["source"] == "kemenag_api"
    assert "Authorization" in captured["auth"] or captured["auth"] == "Bearer rahasia"
    assert "product_name=produk+api" in captured["url"]
