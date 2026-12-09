"""Impor ekspor resmi database halal Kemenag/BPJPH menjadi snapshot JSON.

Contoh:
    python scripts/import_kemenag.py data/ekspor_halal.csv \
        --output data/kemenag_snapshot.json --official \
        --source "Ekspor SIHALAL BPJPH 2026-11-11"

Format CSV yang didukung (nama kolom boleh salah satu alias):
    certificate_number | nomor_sertifikat | no_sertifikat
    product_name       | nama_produk
    company            | nama_pelaku_usaha | pelaku_usaha
    barcode            | ean | kode_barcode
    valid_until        | berlaku_sampai | tanggal_berakhir
    status             | status_halal
    product_type       | jenis_produk
    address            | alamat

Tanpa ``--official`` metadata ditandai sebagai contoh dan antarmuka akan
menampilkan peringatan bahwa data bukan data resmi.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kemenag import (  # noqa: E402
    normalize_barcode,
    normalize_certificate,
    normalize_record,
)

CANONICAL_FIELDS = (
    "certificate_number",
    "product_name",
    "company",
    "barcode",
    "product_type",
    "address",
    "valid_until",
    "status",
)


def read_input(path: Path) -> list[dict[str, Any]]:
    if path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8-sig") as handle:
            payload = json.load(handle)
        if isinstance(payload, list):
            return [row for row in payload if isinstance(row, dict)]
        if isinstance(payload, dict):
            for key in ("records", "data", "items", "results"):
                value = payload.get(key)
                if isinstance(value, list):
                    return [row for row in value if isinstance(row, dict)]
        raise SystemExit("JSON harus berupa list atau objek dengan kunci records/data.")

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(handle, dialect=dialect)
        return [dict(row) for row in reader]


def to_snapshot_record(raw: dict[str, Any], *, official: bool) -> dict[str, Any]:
    normalized = normalize_record(
        raw,
        source="kemenag_snapshot",
        official=official,
        demo=not official,
    )
    result: dict[str, Any] = {}
    for field in CANONICAL_FIELDS:
        value = normalized.get(field)
        if value not in (None, ""):
            result[field] = value
    if normalized.get("revoked"):
        result["revoked"] = True
    return result


def dedupe_key(record: dict[str, Any]) -> tuple[str, str, str]:
    return (
        normalize_certificate(record.get("certificate_number")),
        normalize_barcode(record.get("barcode")),
        str(record.get("product_name") or "").strip().lower(),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Berkas CSV/JSON ekspor halal")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "kemenag_snapshot.json",
    )
    parser.add_argument(
        "--official",
        action="store_true",
        help="Tandai snapshot sebagai data resmi (hanya bila sumbernya resmi).",
    )
    parser.add_argument("--source", default="Impor Kemenag/BPJPH")
    parser.add_argument("--note", default="")
    parser.add_argument(
        "--merge",
        action="store_true",
        help="Gabungkan dengan snapshot yang sudah ada, bukan menimpa.",
    )
    args = parser.parse_args()

    rows = read_input(args.input)
    records: list[dict[str, Any]] = []
    if args.merge and args.output.exists():
        with args.output.open("r", encoding="utf-8") as handle:
            existing = json.load(handle)
        if isinstance(existing, dict):
            records.extend(
                row for row in existing.get("records", []) if isinstance(row, dict)
            )

    records.extend(to_snapshot_record(row, official=args.official) for row in rows)

    merged: dict[tuple[str, str, str], dict[str, Any]] = {}
    for record in records:
        if record:
            merged[dedupe_key(record)] = record

    snapshot = {
        "version": "1.0.0",
        "metadata": {
            "source": args.source,
            "official": bool(args.official),
            "demo": not args.official,
            "updated_at": date.today().isoformat(),
            "note": args.note
            or (
                "Snapshot data resmi hasil impor."
                if args.official
                else "Snapshot contoh. Bukan data resmi Kemenag/BPJPH."
            ),
            "imported_rows": len(rows),
        },
        "records": list(merged.values()),
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as handle:
        json.dump(snapshot, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    print(
        f"{len(snapshot['records'])} catatan ditulis ke {args.output} "
        f"({'resmi' if args.official else 'contoh'})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
