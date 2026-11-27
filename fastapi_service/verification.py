"""Verifikasi teks (nama produk, barcode, sertifikat, bahan) ke database
Kemenag/BPJPH dan registry lokal.

Urutan keputusan:
1. Kata kunci haram pada nama/bahan selalu menang.
2. Sertifikat Kemenag yang ditemukan dan masih berlaku -> HALAL.
3. Sertifikat kedaluwarsa/dicabut atau barcode SYUBHAT -> SYUBHAT.
4. Barcode pada registry lokal demo dapat memberi keputusan tambahan, tetapi
   tidak pernah diklaim sebagai verifikasi resmi.
5. Tanpa bukti apa pun -> SYUBHAT.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from halal_db import HalalRegistry
from kemenag import KemenagRegistry, normalize_barcode, record_is_usable
from official_portals import OfficialPortals, best_match

SOURCE_LABELS = {
    "kemenag_api": "API Kemenag",
    "kemenag_snapshot": "Snapshot Kemenag",
    "bpjph_live": "Portal BPJPH",
    "bpom_live": "Portal BPOM",
    "local_registry": "Registry lokal",
    "ingredient_rules": "Aturan bahan",
    "not_found": "Tidak ditemukan",
}

STATUS_LABELS = {
    "HALAL": "Halal terverifikasi",
    "HARAM": "Haram",
    "SYUBHAT": "Perlu verifikasi",
}


@dataclass
class TextVerifier:
    registry: HalalRegistry
    kemenag: KemenagRegistry
    portals: OfficialPortals | None = None

    def _live_lookup(
        self,
        *,
        product_name: str | None,
        certificate_number: str | None,
        bpom_number: str | None,
        company: str | None,
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None, list[dict[str, Any]], str | None]:
        """Cari langsung ke portal BPOM dan BPJPH. Mengembalikan
        (catatan_bpjph, catatan_bpom, kandidat, catatan_pencocokan)."""
        portals = self.portals
        if portals is None or not portals.enabled:
            return None, None, [], None

        bpom = portals.bpom(bpom_number) if bpom_number else None
        product = product_name or (bpom or {}).get("product_name")
        brand = (bpom or {}).get("brand")
        owner = company or (bpom or {}).get("company")

        if certificate_number:
            records = portals.bpjph_certificate(certificate_number)
            if not records:
                return None, bpom, [], None
            if product:
                record, score = best_match(records, product=product, brand=brand)
                if record and score >= 0.6:
                    return record, bpom, records, f"kecocokan nama produk {score:.0%}"
            return records[0], bpom, records, None

        queries = [q for q in dict.fromkeys(
            [" ".join(p for p in (brand, product) if p), brand, product_name]
        ) if q]
        candidates: list[dict[str, Any]] = []
        for query in queries:
            candidates.extend(portals.bpjph_product(query))
        candidates = list({
            (r.get("certificate_number"), r.get("product_name")): r for r in candidates
        }.values())
        record, score = best_match(candidates, product=product, brand=brand, company=owner)
        # Tanpa pelaku usaha yang cocok, nama saja harus sangat mirip.
        threshold = 0.6 if owner else 0.85
        if not (record and score >= threshold) and owner and brand and product:
            # Nama di BPJPH sering memakai sub-merek ("Richoco Roll's") alih-alih
            # merek lengkap BPOM ("Nabati Big Rolls Richoco"): coba tiap kata merek.
            head = " ".join(product.split()[:2])
            words = [w for w in brand.split() if len(w) >= 4]
            for word in words[::-1][:3]:
                candidates.extend(portals.bpjph_product(f"{word} {head}"))
            candidates = list({
                (r.get("certificate_number"), r.get("product_name")): r for r in candidates
            }.values())
            record, score = best_match(candidates, product=product, brand=brand, company=owner)
        if record and score >= threshold:
            return record, bpom, candidates, f"kecocokan nama produk {score:.0%}"
        return None, bpom, candidates, None

    def verify(
        self,
        *,
        product_name: str | None = None,
        barcode: str | None = None,
        certificate_number: str | None = None,
        bpom_number: str | None = None,
        company: str | None = None,
        ingredients: str | None = None,
    ) -> dict[str, Any]:
        product_name = _clean(product_name)
        barcode = _clean(barcode)
        certificate_number = _clean(certificate_number)
        bpom_number = _clean(bpom_number)
        company = _clean(company)
        ingredients = _clean(ingredients)

        combined_text = " ".join(
            part for part in (product_name, ingredients) if part
        ).strip()
        keywords = self.registry.analyze_text(combined_text)
        haram_hits = keywords["haram"]
        syubhat_hits = keywords["syubhat"]

        kemenag_status = self.kemenag.status()
        kemenag_matches = self.kemenag.search(
            barcode=barcode,
            product_name=product_name,
            certificate_number=certificate_number,
            bpom_number=bpom_number,
            company=company,
        )
        best = kemenag_matches[0] if kemenag_matches else None
        live, bpom_record, live_candidates, match_note = self._live_lookup(
            product_name=product_name,
            certificate_number=certificate_number,
            bpom_number=bpom_number,
            company=company,
        )
        if live:
            best = live
            kemenag_matches = [live] + [m for m in kemenag_matches if m is not live]
        local = self.registry.barcode_record(barcode) if barcode else None

        reasons: list[str] = []
        warnings: list[str] = []
        sources: list[str] = []
        status = "SYUBHAT"
        source = "not_found"
        official = False
        verified = False

        if bpom_record:
            sources.append("bpom_live")
            reasons.append(
                f"BPOM {bpom_record['registration']} terdaftar untuk "
                f"{bpom_record.get('brand') or ''} {bpom_record.get('product_name') or ''}".rstrip()
                + f" ({bpom_record.get('company')}), status {bpom_record.get('status')}."
            )
        elif bpom_number and self.portals is not None and self.portals.enabled:
            warnings.append(
                self.portals.last_error
                or "Nomor BPOM tidak ditemukan di portal cekbpom.pom.go.id."
            )
        if live and match_note:
            warnings.append(
                "Sertifikat dipilih berdasarkan " + match_note
                + " dan pelaku usaha; periksa nama produk pada tautan BPJPH."
            )

        # 1) Kata kunci haram pada teks selalu menang.
        if haram_hits:
            status = "HARAM"
            source = "ingredient_rules"
            sources.append(source)
            reasons.append(
                "Teks memuat kata kunci haram: " + ", ".join(haram_hits) + "."
            )

        # 2) Database Kemenag.
        if best:
            official = bool(best.get("official"))
            source = str(best.get("source") or "kemenag_snapshot")
            sources.append(source)
            label = _record_label(best)
            if best.get("revoked"):
                status = "SYUBHAT" if status != "HARAM" else status
                reasons.append(
                    f"{label} ditemukan, tetapi sertifikatnya berstatus dicabut."
                )
            elif best.get("expired"):
                status = "SYUBHAT" if status != "HARAM" else status
                reasons.append(
                    f"{label} ditemukan, tetapi masa berlakunya berakhir pada "
                    f"{best.get('valid_until')}."
                )
            elif best.get("status") == "HALAL":
                if status != "HARAM":
                    status = "HALAL"
                verified = status == "HALAL" and official and record_is_usable(best)
                reasons.append(
                    f"{label} ditemukan dan berlaku"
                    + (
                        f" sampai {best.get('valid_until')}."
                        if best.get("valid_until")
                        else "."
                    )
                )
            else:
                if status != "HARAM":
                    status = "SYUBHAT"
                reasons.append(
                    f"{label} ditemukan, tetapi statusnya belum dapat dipastikan."
                )
            if best.get("demo"):
                warnings.append(
                    "Catatan Kemenag berasal dari snapshot contoh, bukan data resmi."
                )
        elif barcode or certificate_number or bpom_number or product_name or company:
            reasons.append(
                "Tidak ditemukan pada " + _source_description(kemenag_status) + "."
            )
            if kemenag_status.get("last_error"):
                warnings.append(str(kemenag_status["last_error"]))
            if bpom_number:
                warnings.append(
                    "Nomor BPOM adalah izin edar, bukan sertifikat halal. Status halal "
                    "tetap perlu dicocokkan dengan nomor sertifikat BPJPH."
                )

        # 3) Registry lokal (contoh/prototipe atau cache barcode).
        if local:
            local_status = str(local.get("status", "")).upper()
            sources.append("local_registry")
            product = local.get("product")
            label = f"Barcode {normalize_barcode(barcode)}"
            if product:
                label += f" ({product})"
            if local_status == "HARAM":
                status = "HARAM"
                source = "local_registry"
                reasons.append(f"{label} terdaftar sebagai produk haram pada registry lokal.")
            elif local_status == "HALAL":
                if status != "HARAM":
                    status = "HALAL"
                    if not best:
                        source = "local_registry"
                    reasons.append(
                        f"{label} terdaftar sebagai produk halal pada registry lokal."
                    )
            elif local_status == "SYUBHAT":
                if status != "HARAM":
                    status = "SYUBHAT"
                    if not best:
                        source = "local_registry"
                    reasons.append(
                        f"{label} belum memiliki sertifikat terverifikasi pada registry lokal."
                    )
            if local.get("note"):
                warnings.append(str(local["note"]))

        # 4) Istilah bahan yang perlu ditelusuri tidak boleh lolos sebagai halal.
        if syubhat_hits:
            if status == "HALAL":
                status = "SYUBHAT"
                sources.append("ingredient_rules")
            reasons.append(
                "Teks memuat istilah yang perlu ditelusuri: "
                + ", ".join(syubhat_hits)
                + "."
            )

        if not reasons:
            reasons.append(
                "Tidak ada bukti sertifikat atau bahan haram; hasil perlu diverifikasi manual."
            )

        if kemenag_status.get("mode") == "none":
            warnings.append(
                "Database Kemenag belum dikonfigurasi. Impor snapshot resmi atau isi "
                "KEMENAG_API_URL agar verifikasi bersifat resmi."
            )
        elif (
            not live
            and kemenag_status.get("mode") == "snapshot"
            and kemenag_status.get("snapshot", {}).get("demo")
        ):
            warnings.append(
                "Snapshot Kemenag saat ini berisi data contoh. Jangan gunakan sebagai "
                "bukti sertifikasi."
            )

        if haram_hits:
            # Kata kunci haram adalah alasan utama, bukan sertifikat.
            source = "ingredient_rules"
            verified = False

        sources = list(dict.fromkeys(sources)) or [source]
        # Satu keputusan UI yang jelas: BPOM terdaftar + nomor sertifikat
        # BPJPH ditemukan + status tidak dibatalkan = cocok sebagai halal.
        # `verified` tetap membedakan apakah sumbernya resmi atau snapshot contoh.
        halal_match = bool(
            status == "HALAL"
            and bpom_record
            and best
            and best.get("certificate_number")
            and not best.get("revoked")
            and not best.get("expired")
        )

        return {
            "query": {
                "product_name": product_name,
                "barcode": barcode,
                "certificate_number": certificate_number,
                "bpom_number": bpom_number,
                "company": company,
                "ingredients": ingredients,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "status": status,
            "status_label": STATUS_LABELS[status],
            "verified": verified,
            "official": official,
            "halal_match": halal_match,
            "source": source,
            "source_label": SOURCE_LABELS.get(source, source),
            "sources": [
                {"id": item, "label": SOURCE_LABELS.get(item, item)} for item in sources
            ],
            "reason": " ".join(reason for reason in reasons if reason).strip(),
            "matched_keywords": haram_hits + syubhat_hits,
            "ingredients": {
                "checked": bool(combined_text),
                "haram_keywords": haram_hits,
                "syubhat_keywords": syubhat_hits,
            },
            "kemenag": {
                "configured": bool(kemenag_status.get("configured")),
                "mode": kemenag_status.get("mode"),
                "official": official,
                "found": bool(best),
                "record": _without_score(best) if best else None,
                "matches": [_without_score(item) for item in kemenag_matches[:3]],
                "snapshot": kemenag_status.get("snapshot"),
                "last_error": kemenag_status.get("last_error"),
            },
            "local_registry": local,
            "bpom": bpom_record,
            "bpjph": {
                "live": bool(self.portals and self.portals.enabled),
                "found": bool(live),
                "match": match_note,
                "candidates": [
                    {k: c.get(k) for k in ("certificate_number", "product_name", "company", "issued_at", "url")}
                    for c in live_candidates[:5]
                ],
            },
            "warnings": warnings,
            "disclaimer": (
                "Verifikasi ini bersifat informatif. Keputusan resmi tetap mengacu pada "
                "sertifikat halal BPJPH dan laman resmi Kemenag."
            ),
        }


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _record_label(record: dict[str, Any]) -> str:
    certificate = record.get("certificate_number")
    product = record.get("product_name")
    if certificate and product:
        return f"Sertifikat {certificate} untuk {product}"
    if certificate:
        return f"Sertifikat {certificate}"
    if product:
        return f"Produk {product}"
    return "Catatan Kemenag"


def _source_description(status: dict[str, Any]) -> str:
    if status.get("mode") == "api":
        return "API Kemenag"
    if status.get("mode") == "snapshot":
        return "snapshot Kemenag"
    return "database Kemenag (belum dikonfigurasi)"


def _without_score(record: dict[str, Any] | None) -> dict[str, Any] | None:
    if record is None:
        return None
    return {key: value for key, value in record.items() if key != "_score"}
