from __future__ import annotations

from pathlib import Path

from halal_db import HalalRegistry
from kemenag import KemenagRegistry
from official_portals import OfficialPortals, best_match, normalize_bpjph, parse_bpjph_html
from verification import TextVerifier

BASE = Path(__file__).resolve().parents[1]

RAW_ITEM = {
    "merek_dagang": "365",
    "nama_produk": "OATSY Oatmeal Instant (Instant Oatmeal)",
    "pabrik": [{"nama": "PT. Global Delarya Pratama - Sedayu"}],
    "pelaku_usaha": {"nama_pelaku_usaha": "PT. Global Delarya Pratama"},
    "sertifikat": {"no_sertifikat": "ID00310000208851120", "tgl_terbit_sertifikat": "25 April 2025"},
}
OTHER = normalize_bpjph({
    "nama_produk": "Keripik Bawang",
    "pelaku_usaha": {"nama_pelaku_usaha": "DIKI CHANDRA"},
    "sertifikat": {"no_sertifikat": "ID12110084998041126"},
})
BPOM = {
    "bpom_number": "MD240935000500047",
    "registration": "MD 240935000500047",
    "product_name": "Oatmeal Instan (Instant Oatmeal)",
    "brand": "OATSY",
    "company": "GLOBAL DELARYA PRATAMA",
    "status": "Berlaku",
    "official": True,
    "source": "bpom_live",
}


class FakePortals(OfficialPortals):
    def bpom(self, number):
        return BPOM if "240935000500047" in (number or "") else None

    def bpjph(self, **params):
        record = normalize_bpjph(RAW_ITEM)
        if params.get("no_regis") == "ID00310000208851120":
            return [record]
        if "oatsy" in (params.get("produk") or "").lower():
            return [OTHER, record]
        return []


def verifier() -> TextVerifier:
    return TextVerifier(
        HalalRegistry(BASE / "data" / "halal_registry.json"),
        KemenagRegistry(BASE / "data" / "kemenag_snapshot.json"),
        portals=FakePortals(),
    )


def test_parse_bpjph_flight_payload() -> None:
    import json
    inner = json.dumps({"data": [RAW_ITEM]}, separators=(",", ":"))
    raw = "self.__next_f.push([1," + json.dumps(inner) + "])"
    records = parse_bpjph_html(raw)
    assert records[0]["certificate_number"] == "ID00310000208851120"
    assert records[0]["company"] == "PT. Global Delarya Pratama"


def test_best_match_requires_same_company() -> None:
    record, score = best_match(
        [OTHER, normalize_bpjph(RAW_ITEM)],
        product="Oatmeal Instan (Instant Oatmeal)", brand="OATSY",
        company="GLOBAL DELARYA PRATAMA",
    )
    assert record["certificate_number"] == "ID00310000208851120"
    assert score >= 0.6


def test_bpom_qr_links_to_bpjph_certificate() -> None:
    result = verifier().verify(bpom_number="MD240935000500047")
    assert result["status"] == "HALAL"
    assert result["verified"] is True
    assert result["official"] is True
    assert result["source"] == "bpjph_live"
    assert result["bpom"]["company"] == "GLOBAL DELARYA PRATAMA"
    assert result["kemenag"]["record"]["certificate_number"] == "ID00310000208851120"


def test_certificate_number_is_verified_live() -> None:
    result = verifier().verify(certificate_number="ID00310000208851120")
    assert result["status"] == "HALAL"
    assert result["verified"] is True


def test_unknown_certificate_stays_syubhat() -> None:
    result = verifier().verify(certificate_number="ID99999999999999999")
    assert result["status"] == "SYUBHAT"
    assert result["verified"] is False
