"""Pencarian langsung ke portal publik resmi:

- BPJPH  ``https://bpjph.halal.go.id/cari/sertifikat`` (sertifikat halal);
- BPOM   ``https://cekbpom.pom.go.id/all-produk`` (izin edar).

Hanya membaca hasil pencarian publik yang sama dengan yang dilihat pengguna di
browser. Hasil tidak pernah dikarang: bila portal gagal diakses, fungsi
mengembalikan ``None``/``[]`` dan galat dicatat di ``last_error``.
"""
from __future__ import annotations

import http.cookiejar
import json
import re
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Any

from kemenag import normalize_bpom as normalize_bpom_number
BPJPH_URL = "https://bpjph.halal.go.id/cari/sertifikat"
BPOM_PAGE = "https://cekbpom.pom.go.id/all-produk"
BPOM_DT = "https://cekbpom.pom.go.id/produk-dt/all"
UA = "Mozilla/5.0 (food.ai verifier)"

_COMPANY_NOISE = re.compile(r"\b(pt|cv|tbk|ud|persero|koperasi)\b")


def norm_text(value: Any) -> str:
    text = re.sub(r"[^0-9a-z]+", " ", str(value or "").lower())
    return re.sub(r"\s+", " ", text).strip()


def norm_company(value: Any) -> str:
    return re.sub(r"\s+", " ", _COMPANY_NOISE.sub(" ", norm_text(value))).strip()


def similarity(a: Any, b: Any) -> float:
    a, b = norm_text(a), norm_text(b)
    if not a or not b:
        return 0.0
    ratio = SequenceMatcher(None, a, b).ratio()
    ta, tb = set(a.split()), set(b.split())
    overlap = len(ta & tb) / max(1, min(len(ta), len(tb)))
    return round(max(ratio, 0.5 * ratio + 0.5 * overlap), 3)


def parse_bpjph_html(raw: str) -> list[dict[str, Any]]:
    """Ambil array ``data`` dari payload React Server Components halaman BPJPH."""
    text = raw.replace('\\"', '"').replace("\\\\", "\\")
    idx = text.find('"data":[{')
    if idx < 0:
        return []
    try:
        items, _ = json.JSONDecoder().raw_decode(text[idx + 7 :])
    except ValueError:
        return []
    return [normalize_bpjph(item) for item in items if isinstance(item, dict)]


def normalize_bpjph(item: dict[str, Any]) -> dict[str, Any]:
    cert = (item.get("sertifikat") or {}) if isinstance(item.get("sertifikat"), dict) else {}
    pu = (item.get("pelaku_usaha") or {}) if isinstance(item.get("pelaku_usaha"), dict) else {}
    pabrik = item.get("pabrik") if isinstance(item.get("pabrik"), list) else []
    number = cert.get("no_sertifikat")
    return {
        "certificate_number": number,
        "product_name": item.get("nama_produk"),
        "brand": item.get("merek_dagang"),
        "company": pu.get("nama_pelaku_usaha"),
        "issued_at": cert.get("tgl_terbit_sertifikat"),
        "factory": (pabrik[0] or {}).get("nama") if pabrik else None,
        "valid_until": None,
        "status": "HALAL" if number else "UNKNOWN",
        "revoked": False,
        "expired": False,
        "official": True,
        "demo": False,
        "source": "bpjph_live",
        "url": BPJPH_URL + "?" + urllib.parse.urlencode({"no_regis": number}) if number else None,
    }


def normalize_bpom(item: dict[str, Any]) -> dict[str, Any]:
    register = str(item.get("PRODUCT_REGISTER") or "").strip()
    return {
        "bpom_number": register.replace(" ", ""),
        "registration": register,
        "product_name": str(item.get("PRODUCT_NAME") or "").strip() or None,
        "brand": str(item.get("PRODUCT_BRANDS") or "").strip() or None,
        "company": str(item.get("REGISTRAR") or "").strip() or None,
        "manufacturer": str(item.get("MANUFACTURER_NAME") or "").strip() or None,
        "package": item.get("PRODUCT_PACKAGE"),
        "status": item.get("STATUS"),
        "issued_at": item.get("PRODUCT_DATE"),
        "valid_until": item.get("PRODUCT_EXPIRED"),
        "qr": item.get("PRODUCT_QR"),
        "official": True,
        "source": "bpom_live",
        "url": BPOM_PAGE + "?" + urllib.parse.urlencode({"query": register.replace(" ", "")}),
    }


@dataclass
class OfficialPortals:
    enabled: bool = True
    timeout: float = 20.0
    cache_ttl: float = 900.0
    last_error: str | None = None
    _cache: dict[str, tuple[float, Any]] = field(default_factory=dict)

    # ---------- util ----------
    def _cached(self, key: str, loader):
        hit = self._cache.get(key)
        if hit and time.time() - hit[0] < self.cache_ttl:
            return hit[1]
        value = loader()
        self._cache[key] = (time.time(), value)
        return value

    # ---------- BPJPH ----------
    def bpjph(self, **params: str) -> list[dict[str, Any]]:
        params = {k: v for k, v in params.items() if v}
        if not self.enabled or not params:
            return []
        key = "bpjph:" + json.dumps(params, sort_keys=True)

        def load() -> list[dict[str, Any]]:
            url = BPJPH_URL + "?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return parse_bpjph_html(resp.read().decode("utf-8", "replace"))

        try:
            records = self._cached(key, load)
            self.last_error = None
            return records
        except Exception as error:  # noqa: BLE001
            self.last_error = f"Portal BPJPH tidak dapat diakses: {error}"
            return []

    def bpjph_certificate(self, number: str) -> list[dict[str, Any]]:
        number = re.sub(r"[^0-9A-Za-z]", "", number or "").upper()
        records = self.bpjph(no_regis=number)
        return [r for r in records if (r.get("certificate_number") or "").upper() == number]

    def bpjph_product(self, text: str) -> list[dict[str, Any]]:
        return self.bpjph(produk=(text or "").strip())

    # ---------- BPOM ----------
    def bpom(self, number: str) -> dict[str, Any] | None:
        number = normalize_bpom_number(number)
        if not self.enabled or not number:
            return None

        def load() -> dict[str, Any] | None:
            jar = http.cookiejar.CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
            page_url = BPOM_PAGE + "?" + urllib.parse.urlencode({"query": number})
            page = opener.open(
                urllib.request.Request(page_url, headers={"User-Agent": UA}),
                timeout=self.timeout,
            ).read().decode("utf-8", "replace")
            token = re.search(r'name="csrf-token" content="([^"]+)"', page)
            body = urllib.parse.urlencode(
                {"draw": "1", "start": "0", "length": "10", "query": number}
            ).encode()
            req = urllib.request.Request(
                BPOM_DT,
                data=body,
                headers={
                    "User-Agent": UA,
                    "X-CSRF-TOKEN": token.group(1) if token else "",
                    "X-Requested-With": "XMLHttpRequest",
                    "Referer": page_url,
                    "Accept": "application/json",
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                },
            )
            data = json.loads(opener.open(req, timeout=self.timeout).read().decode("utf-8"))
            for item in data.get("data") or []:
                record = normalize_bpom(item)
                if record["bpom_number"].upper() == number:
                    return record
            return None

        try:
            record = self._cached("bpom:" + number, load)
            self.last_error = None
            return record
        except Exception as error:  # noqa: BLE001
            self.last_error = f"Portal BPOM tidak dapat diakses: {error}"
            return None


def best_match(
    records: list[dict[str, Any]],
    *,
    product: str | None,
    brand: str | None = None,
    company: str | None = None,
) -> tuple[dict[str, Any] | None, float]:
    """Pilih catatan BPJPH paling cocok. Pelaku usaha harus sama bila diketahui."""
    target = " ".join(part for part in (brand, product) if part)
    company_key = norm_company(company)
    best, best_score = None, 0.0
    for record in records:
        if company_key:
            other = norm_company(record.get("company"))
            if not other or (company_key not in other and other not in company_key):
                continue
        candidate = " ".join(
            part for part in (record.get("brand"), record.get("product_name")) if part
        )
        score = max(
            similarity(target, candidate),
            similarity(product, record.get("product_name")),
        ) if target else 0.0
        if score > best_score:
            best, best_score = record, score
    return best, best_score
