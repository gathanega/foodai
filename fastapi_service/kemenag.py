"""Adapter database halal Kemenag/BPJPH.

Kemenag tidak menyediakan API publik yang stabil untuk pencarian bebas.
Karena itu modul ini mendukung dua jalur:

1. ``snapshot`` — berkas JSON hasil ekspor/impor resmi (aman untuk operasi
   offline). Format: ``{"metadata": {...}, "records": [...]}``. Gunakan
   ``scripts/import_kemenag.py`` untuk mengubah CSV ekspor menjadi snapshot.
2. ``api`` — endpoint yang dikonfigurasi lewat ``KEMENAG_API_URL``. Endpoint
   harus diisi hanya bila Anda memiliki izin/akses resmi. Kontrak yang
   diharapkan: JSON list, atau objek dengan kunci ``data``/``records``/
   ``items``/``results``.

Modul ini tidak melakukan scraping dan tidak mengarang data. Bila tidak ada
sumber yang terkonfigurasi, hasil pencarian kosong dan verifikasi menjadi
``SYUBHAT``.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

VALID_STATUS = ("HALAL", "HARAM", "SYUBHAT")

CERT_KEYS = (
    "certificate_number",
    "nomor_sertifikat",
    "no_sertifikat",
    "nomor_sertifikat_halal",
    "certificate",
    "sertifikat",
)
PRODUCT_KEYS = ("product_name", "nama_produk", "product", "nama")
COMPANY_KEYS = (
    "company",
    "nama_pelaku_usaha",
    "pelaku_usaha",
    "perusahaan",
    "nm_pelaku_usaha",
)
BARCODE_KEYS = ("barcode", "ean", "kode_barcode", "kode_ean")
BPOM_KEYS = (
    "bpom_number",
    "nomor_bpom",
    "no_bpom",
    "nie",
    "nomor_izin_edar",
    "registration_no",
    "registration_number",
)
VALID_KEYS = (
    "valid_until",
    "berlaku_sampai",
    "tanggal_berakhir",
    "tgl_berakhir",
    "expired_at",
    "masa_berlaku",
)
STATUS_KEYS = ("status", "status_halal", "keterangan_status")
ADDRESS_KEYS = ("address", "alamat", "alamat_pelaku_usaha")
TYPE_KEYS = ("product_type", "jenis_produk", "kategori")
REVOKED_KEYS = ("revoked", "dicabut", "dibatalkan")

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d %B %Y")


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "").lower()).strip()


def normalize_barcode(value: Any) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", str(value or "")).upper()


def normalize_certificate(value: Any) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", str(value or "")).upper()


def normalize_bpom(value: Any) -> str:
    """Rapikan nomor izin edar BPOM, termasuk payload GS1 ``(90)MD...(91)...``."""
    raw = str(value or "")
    gs1 = re.search(r"\(90\)\s*((?:MD|ML)\d{12,15})(?!\d)", raw, flags=re.IGNORECASE)
    if gs1:
        return gs1.group(1).upper()
    text = re.sub(r"^\s*\(?90\)?\s*(?=(?:MD|ML)\d)", "", raw, flags=re.IGNORECASE)
    text = re.sub(r"^bpom", "", text.strip(), flags=re.IGNORECASE)
    return re.sub(r"[^0-9A-Za-z]", "", text).upper()


def _first(raw: dict[str, Any], keys: Iterable[str]) -> Any:
    for key in keys:
        value = raw.get(key)
        if value not in (None, "", []):
            return value
    return None


def parse_date(value: Any) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    candidates = (text, text[:10])
    for candidate in candidates:
        for fmt in DATE_FORMATS:
            try:
                return datetime.strptime(candidate, fmt).date()
            except ValueError:
                continue
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on", "ya"}


def normalize_record(
    raw: dict[str, Any],
    *,
    source: str,
    official: bool,
    demo: bool,
) -> dict[str, Any]:
    """Seragamkan nama kolom dari snapshot/API menjadi satu bentuk."""
    certificate = _first(raw, CERT_KEYS)
    bpom = _first(raw, BPOM_KEYS)
    valid_until = _first(raw, VALID_KEYS)
    valid_date = parse_date(valid_until)
    status = str(_first(raw, STATUS_KEYS) or "").upper()
    if status not in VALID_STATUS:
        # Registry sertifikat halal identik dengan produk bersertifikat.
        status = "HALAL" if certificate else "SYUBHAT"
    revoked = _as_bool(_first(raw, REVOKED_KEYS))
    expired = valid_date is not None and valid_date < date.today()

    return {
        "certificate_number": str(certificate).strip() if certificate else None,
        "certificate_key": normalize_certificate(certificate),
        "product_name": str(_first(raw, PRODUCT_KEYS)).strip()
        if _first(raw, PRODUCT_KEYS)
        else None,
        "company": str(_first(raw, COMPANY_KEYS)).strip()
        if _first(raw, COMPANY_KEYS)
        else None,
        "barcode": str(_first(raw, BARCODE_KEYS)).strip()
        if _first(raw, BARCODE_KEYS)
        else None,
        "barcode_key": normalize_barcode(_first(raw, BARCODE_KEYS)),
        "bpom_number": str(bpom).strip() if bpom else None,
        "bpom_key": normalize_bpom(bpom),
        "valid_until": valid_date.isoformat() if valid_date else None,
        "status": status,
        "revoked": revoked,
        "expired": expired,
        "product_type": str(_first(raw, TYPE_KEYS)).strip()
        if _first(raw, TYPE_KEYS)
        else None,
        "address": str(_first(raw, ADDRESS_KEYS)).strip()
        if _first(raw, ADDRESS_KEYS)
        else None,
        "official": official,
        "demo": demo,
        "source": source,
    }


def record_is_usable(record: dict[str, Any]) -> bool:
    """Sertifikat hanya dianggap berlaku bila tidak dicabut/kedaluwarsa."""
    return (
        record.get("status") == "HALAL"
        and not record.get("revoked")
        and not record.get("expired")
    )


@dataclass
class KemenagRegistry:
    snapshot_path: Path
    api_url: str | None = None
    api_key: str | None = None
    timeout: float = 4.0
    api_official: bool = True
    _records: list[dict[str, Any]] = field(default_factory=list, init=False)
    _metadata: dict[str, Any] = field(default_factory=dict, init=False)
    _mtime: float = field(default=0.0, init=False)
    _last_error: str | None = field(default=None, init=False)
    _loaded: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        self.reload()

    # ------------------------------------------------------------------
    # Snapshot
    # ------------------------------------------------------------------
    def reload(self) -> None:
        path = Path(self.snapshot_path)
        self._records = []
        self._metadata = {}
        self._mtime = 0.0
        self._loaded = True
        if not path.exists():
            return
        try:
            with path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            self._last_error = "Snapshot Kemenag tidak dapat dibaca."
            return
        self._mtime = path.stat().st_mtime

        if isinstance(payload, list):
            raw_records, metadata = payload, {}
        elif isinstance(payload, dict):
            raw_records = payload.get("records") or payload.get("data") or []
            metadata = payload.get("metadata") or {}
        else:
            raw_records, metadata = [], {}

        if not isinstance(raw_records, list):
            raw_records = []
        if not isinstance(metadata, dict):
            metadata = {}

        official = _as_bool(metadata.get("official"))
        demo = _as_bool(metadata.get("demo"), default=not official)
        self._metadata = metadata
        self._records = [
            normalize_record(
                record,
                source="kemenag_snapshot",
                official=official,
                demo=demo,
            )
            for record in raw_records
            if isinstance(record, dict)
        ]

    def _ensure_fresh(self) -> None:
        path = Path(self.snapshot_path)
        try:
            mtime = path.stat().st_mtime
        except OSError:
            return
        if not self._loaded or mtime != self._mtime:
            self.reload()

    @property
    def records(self) -> list[dict[str, Any]]:
        self._ensure_fresh()
        return self._records

    @property
    def metadata(self) -> dict[str, Any]:
        self._ensure_fresh()
        return self._metadata

    def status(self) -> dict[str, Any]:
        self._ensure_fresh()
        mode = "api" if self.api_url else ("snapshot" if self.records else "none")
        return {
            "configured": bool(self.api_url or self.records),
            "mode": mode,
            "api": {
                "configured": bool(self.api_url),
                "official": self.api_official if self.api_url else False,
            },
            "snapshot": {
                "records": len(self.records),
                "official": _as_bool(self.metadata.get("official")),
                "demo": _as_bool(self.metadata.get("demo"), default=True),
                "source": self.metadata.get("source"),
                "updated_at": self.metadata.get("updated_at"),
                "note": self.metadata.get("note"),
            },
            "last_error": self._last_error,
        }

    # ------------------------------------------------------------------
    # Pencarian
    # ------------------------------------------------------------------
    def search(
        self,
        *,
        barcode: str | None = None,
        product_name: str | None = None,
        certificate_number: str | None = None,
        bpom_number: str | None = None,
        company: str | None = None,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        self._ensure_fresh()
        filters = {
            "barcode": normalize_barcode(barcode),
            "certificate": normalize_certificate(certificate_number),
            "bpom": normalize_bpom(bpom_number),
            "product": normalize_text(product_name),
            "company": normalize_text(company),
        }
        if not any(filters.values()):
            return []

        results: list[dict[str, Any]] = []
        if self.api_url:
            try:
                results = self._search_api(filters)
                self._last_error = None
            except Exception as error:  # noqa: BLE001 - fallback ke snapshot
                self._last_error = f"API Kemenag gagal dihubungi: {error}"

        if not results:
            results = self._search_records(self.records, filters)

        deduped: dict[tuple[Any, ...], dict[str, Any]] = {}
        for record in results:
            key = (
                record.get("certificate_key"),
                record.get("barcode_key"),
                record.get("bpom_key"),
                normalize_text(record.get("product_name")),
            )
            if key not in deduped:
                deduped[key] = record
        ordered = sorted(
            deduped.values(),
            key=lambda record: (record.get("_score", 0), record.get("product_name") or ""),
            reverse=True,
        )
        for record in ordered:
            record.pop("_score", None)
        return ordered[:limit]

    def _search_api(self, filters: dict[str, str]) -> list[dict[str, Any]]:
        if not self.api_url:
            return []
        params: dict[str, str] = {}
        if filters["barcode"]:
            params["barcode"] = filters["barcode"]
        if filters["certificate"]:
            params["certificate_number"] = filters["certificate"]
        if filters["bpom"]:
            params["bpom_number"] = filters["bpom"]
        if filters["product"]:
            params["product_name"] = filters["product"]
            params["q"] = filters["product"]
        if filters["company"]:
            params["company"] = filters["company"]
        params["limit"] = "10"

        separator = "&" if "?" in self.api_url else "?"
        url = self.api_url + separator + urllib.parse.urlencode(params)
        headers = {"Accept": "application/json", "User-Agent": "food.ai/2.0"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))

        raw_records = _extract_records(payload)
        return self._search_records(
            [
                normalize_record(
                    raw,
                    source="kemenag_api",
                    official=self.api_official,
                    demo=False,
                )
                for raw in raw_records
                if isinstance(raw, dict)
            ],
            filters,
        )

    @staticmethod
    def _search_records(
        records: list[dict[str, Any]], filters: dict[str, str]
    ) -> list[dict[str, Any]]:
        matched: list[dict[str, Any]] = []
        for record in records:
            score = _match_score(record, filters)
            if score is None:
                continue
            enriched = dict(record)
            enriched["_score"] = score
            matched.append(enriched)
        return matched


def _extract_records(payload: Any) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("data", "records", "items", "results", "products", "produk"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            nested = _extract_records(value)
            if nested:
                return nested
    if any(key in payload for key in PRODUCT_KEYS + CERT_KEYS + BPOM_KEYS):
        return [payload]
    return []


def _match_score(record: dict[str, Any], filters: dict[str, str]) -> int | None:
    score = 0
    barcode = filters["barcode"]
    certificate = filters["certificate"]
    bpom = filters["bpom"]
    product = filters["product"]
    company = filters["company"]

    if barcode:
        if record.get("barcode_key") != barcode:
            return None
        score += 120
    if certificate:
        if record.get("certificate_key") != certificate:
            return None
        score += 120
    if bpom:
        if record.get("bpom_key") != bpom:
            return None
        score += 120
    if product:
        haystack = normalize_text(record.get("product_name"))
        if not haystack or product not in haystack:
            return None
        if haystack == product:
            score += 100
        elif haystack.startswith(product):
            score += 80
        else:
            score += 60
    if company:
        haystack = normalize_text(record.get("company"))
        if not haystack or company not in haystack:
            return None
        score += 10

    return score or 50
