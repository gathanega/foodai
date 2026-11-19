"""Taksonomi kelas yang dikenali model.

Urutan dan ejaan harus sama dengan nama kelas pada dataset YOLOv8.
"""
from __future__ import annotations

TARGET_CLASSES: tuple[str, ...] = (
    "daging_sapi",
    "daging_babi",
    "daging_ayam",
    "sosis_babi",
    "sosis_sapi",
    "alkohol_botol",
    "makanan_kemasan",
)

# Nama alternatif yang mungkin muncul pada bobot hasil pelatihan atau
# pada metadata model pihak ketiga. Kunci sudah dinormalisasi (huruf kecil,
# spasi menjadi garis bawah).
CLASS_ALIASES: dict[str, str] = {
    "beef": "daging_sapi",
    "daging__sapi": "daging_sapi",
    "pork": "daging_babi",
    "daging__babi": "daging_babi",
    "chicken": "daging_ayam",
    "ayam": "daging_ayam",
    "pork_sausage": "sosis_babi",
    "sosis__babi": "sosis_babi",
    "beef_sausage": "sosis_sapi",
    "sosis__sapi": "sosis_sapi",
    "alcohol": "alkohol_botol",
    "alkohol": "alkohol_botol",
    "bottle": "alkohol_botol",
    "packaged_food": "makanan_kemasan",
    "kemasan": "makanan_kemasan",
}


def canonical_class(name: str) -> str | None:
    """Ubah nama kelas model menjadi nama kanonis, atau None jika asing."""
    normalized = str(name).strip().lower().replace(" ", "_")
    if normalized in TARGET_CLASSES:
        return normalized
    return CLASS_ALIASES.get(normalized)
