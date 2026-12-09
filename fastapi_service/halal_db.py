"""Verifikasi status kehalalan berbasis kelas, barcode, dan label bahan.

Sumber utama adalah basis data lokal (JSON) yang dapat diganti dengan hasil
sinkronisasi BPJPH/LPPOM MUI. Jika ``HALAL_API_URL`` diisi, layanan akan
mencoba lookup barcode ke API tersebut lebih dahulu.
"""
from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

VALID_STATUS = ("HALAL", "HARAM", "SYUBHAT")


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", str(value).lower()).strip()


def _normalize_barcode(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z]", "", str(value)).upper()


def _find_keywords(text: str, keywords: list[str]) -> list[str]:
    found: list[str] = []
    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        if re.search(pattern, text):
            found.append(keyword)
    return found


@dataclass
class HalalRegistry:
    path: Path
    api_url: str | None = None
    _data: dict[str, Any] = field(default_factory=dict, init=False)
    _mtime: float = field(default=0.0, init=False)

    def __post_init__(self) -> None:
        self.reload()

    # ------------------------------------------------------------------
    # Pemuatan data
    # ------------------------------------------------------------------
    def reload(self) -> None:
        with Path(self.path).open("r", encoding="utf-8") as handle:
            self._data = json.load(handle)
        self._mtime = Path(self.path).stat().st_mtime

    def _ensure_fresh(self) -> None:
        try:
            mtime = Path(self.path).stat().st_mtime
        except OSError:
            return
        if mtime != self._mtime:
            self.reload()

    @property
    def classes(self) -> dict[str, dict[str, Any]]:
        self._ensure_fresh()
        return self._data.get("classes", {})

    @property
    def barcodes(self) -> dict[str, dict[str, Any]]:
        self._ensure_fresh()
        return self._data.get("barcodes", {})

    @property
    def ingredient_rules(self) -> dict[str, list[str]]:
        self._ensure_fresh()
        return self._data.get("ingredient_rules", {})

    @property
    def disclaimer(self) -> str:
        self._ensure_fresh()
        return str(self._data.get("disclaimer", ""))

    def class_info(self, class_name: str) -> dict[str, Any]:
        return self.classes.get(
            class_name,
            {
                "display_name": class_name,
                "status": "SYUBHAT",
                "reason": "Kelas belum terdaftar pada basis data kehalalan.",
            },
        )

    def display_name(self, class_name: str) -> str:
        return str(self.class_info(class_name).get("display_name", class_name))

    def analyze_text(self, text: str | None) -> dict[str, list[str]]:
        """Cari kata kunci haram/syubhat pada teks bebas (nama/bahan)."""
        if not text:
            return {"haram": [], "syubhat": []}
        normalized = _normalize_text(text)
        return {
            "haram": _find_keywords(normalized, self.ingredient_rules.get("haram", [])),
            "syubhat": _find_keywords(
                normalized, self.ingredient_rules.get("syubhat", [])
            ),
        }

    def barcode_record(self, barcode: str | None) -> dict[str, Any] | None:
        """Ambil catatan barcode lokal/remote tanpa menerapkan aturan kelas."""
        if not barcode:
            return None
        return self._lookup_barcode(_normalize_barcode(barcode))

    # ------------------------------------------------------------------
    # Lookup
    # ------------------------------------------------------------------
    def lookup(
        self,
        class_name: str,
        confidence: float,
        threshold: float,
        barcode: str | None = None,
        ingredients: str | None = None,
    ) -> dict[str, Any]:
        """Kembalikan dict keputusan kehalalan untuk satu objek."""
        info = self.class_info(class_name)
        class_status = str(info.get("status", "SYUBHAT")).upper()
        if class_status not in VALID_STATUS:
            class_status = "SYUBHAT"

        status = class_status
        reasons: list[str] = [str(info.get("reason", ""))]
        source = "class_registry"
        matched_keywords: list[str] = []
        certificate: str | None = None
        product: str | None = None
        normalized_barcode = _normalize_barcode(barcode) if barcode else None

        # 1) Barcode: hanya dapat menaikkan status menjadi HARAM, atau
        #    memberi HALAL untuk produk kemasan yang benar-benar terdaftar.
        if normalized_barcode:
            record = self._lookup_barcode(normalized_barcode)
            if record:
                record_status = str(record.get("status", "")).upper()
                source = str(record.get("source", "barcode_registry"))
                product = record.get("product")
                certificate = record.get("certificate")
                note = record.get("note")
                if record_status == "HARAM":
                    status = "HARAM"
                    reasons.append(
                        f"Barcode {normalized_barcode} terdaftar sebagai produk haram."
                    )
                elif record_status == "HALAL" and status != "HARAM":
                    status = "HALAL"
                    reasons.append(
                        f"Barcode {normalized_barcode} terdaftar pada basis data halal."
                    )
                elif record_status == "HALAL" and status == "HARAM":
                    reasons.append(
                        "Barcode produk halal tidak menimpa hasil deteksi visual kelas haram."
                    )
                elif record_status == "SYUBHAT" and status != "HARAM":
                    status = "SYUBHAT"
                    reasons.append(
                        f"Barcode {normalized_barcode} belum memiliki sertifikat terverifikasi."
                    )
                if note:
                    reasons.append(str(note))
            else:
                reasons.append(
                    f"Barcode {normalized_barcode} tidak ditemukan pada basis data lokal."
                )
                if class_name == "makanan_kemasan":
                    status = "SYUBHAT"
                    source = "barcode_registry"

        # 2) Label bahan. Kata kunci haram selalu menang.
        if ingredients:
            text = _normalize_text(ingredients)
            haram_hits = _find_keywords(text, self.ingredient_rules.get("haram", []))
            syubhat_hits = _find_keywords(text, self.ingredient_rules.get("syubhat", []))
            matched_keywords = haram_hits + syubhat_hits
            if haram_hits:
                status = "HARAM"
                source = "ingredient_label"
                reasons.append(
                    "Label bahan memuat kata kunci haram: " + ", ".join(haram_hits) + "."
                )
            elif syubhat_hits and status == "HALAL":
                status = "SYUBHAT"
                source = "ingredient_label"
                reasons.append(
                    "Label bahan memuat istilah yang perlu ditelusuri: "
                    + ", ".join(syubhat_hits)
                    + "."
                )
            elif syubhat_hits:
                reasons.append(
                    "Label bahan memuat istilah yang perlu ditelusuri: "
                    + ", ".join(syubhat_hits)
                    + "."
                )

        # 3) Keyakinan rendah tidak boleh meloloskan objek sebagai halal.
        if confidence < threshold and status == "HALAL":
            status = "SYUBHAT"
            if source == "class_registry":
                source = "confidence_gate"
            reasons.append(
                f"Keyakinan deteksi {confidence:.2f} di bawah ambang {threshold:.2f}; "
                "perlu verifikasi manual."
            )

        if class_name == "makanan_kemasan" and status == "HALAL" and not certificate:
            status = "SYUBHAT"
            reasons.append(
                "Produk kemasan belum memiliki nomor sertifikat yang dapat diverifikasi."
            )

        return {
            "status": status,
            "reason": " ".join(reason for reason in reasons if reason).strip(),
            "source": source,
            "matched_keywords": matched_keywords,
            "barcode": normalized_barcode,
            "product": product,
            "certificate": certificate,
        }

    def _lookup_barcode(self, barcode: str) -> dict[str, Any] | None:
        if self.api_url:
            remote = self._lookup_remote(barcode)
            if remote:
                return remote
        return self.barcodes.get(barcode)

    def _lookup_remote(self, barcode: str) -> dict[str, Any] | None:
        """Hook ke API BPJPH/LPPOM MUI. Kontrak yang diharapkan: JSON
        ``{"status": "HALAL|HARAM|SYUBHAT", "product": ..., "certificate": ...}``.
        Kegagalan jaringan tidak boleh menggagalkan inferensi.
        """
        if not self.api_url:
            return None
        url = self.api_url.rstrip("/") + "/lookup?" + urllib.parse.urlencode(
            {"barcode": barcode}
        )
        try:
            with urllib.request.urlopen(url, timeout=2.5) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except Exception:  # noqa: BLE001 - kegagalan eksternal tidak fatal
            return None
        if not isinstance(payload, dict):
            return None
        status = str(payload.get("status", "")).upper()
        if status not in VALID_STATUS:
            return None
        return {
            "status": status,
            "product": payload.get("product"),
            "certificate": payload.get("certificate"),
            "source": "remote_halal_api",
            "note": payload.get("note"),
        }
