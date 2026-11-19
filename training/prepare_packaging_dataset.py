"""Validasi dan pembagian dataset deteksi elemen kemasan halal.

Contoh:
    python training/prepare_packaging_dataset.py --check
    python training/prepare_packaging_dataset.py --check --strict
    python training/prepare_packaging_dataset.py --split --val-fraction 0.2

Format label mengikuti YOLO deteksi:
    <class_id> <x_center> <y_center> <width> <height>
Semua koordinat ternormalisasi 0..1. Berkas label kosong berarti gambar
negatif (tidak ada elemen kemasan yang dianotasi).
"""
from __future__ import annotations

import argparse
import hashlib
import random
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = BASE_DIR / "packaging_dataset"

CLASS_NAMES = [
    "logo_halal",
    "qr_code",
    "barcode",
    "label_komposisi",
    "label_gizi",
]
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


@dataclass
class SplitReport:
    name: str
    images: int = 0
    labels: int = 0
    empty_labels: int = 0
    missing_labels: list[str] = field(default_factory=list)
    invalid_lines: list[str] = field(default_factory=list)
    instances: Counter = field(default_factory=Counter)

    def add_instances(self, values: Counter) -> None:
        self.instances.update(values)


def images_in(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def validate_label(path: Path) -> tuple[Counter, list[str], bool]:
    """Kembalikan (jumlah per kelas, daftar kesalahan, apakah berkas kosong)."""
    counts: Counter = Counter()
    errors: list[str] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    meaningful = [line.strip() for line in lines if line.strip()]
    if not meaningful:
        return counts, errors, True

    for number, line in enumerate(meaningful, start=1):
        parts = line.split()
        where = f"{path.name}:{number}"
        if len(parts) != 5:
            errors.append(f"{where} harus 5 nilai, ditemukan {len(parts)}")
            continue
        try:
            class_id = int(parts[0])
            coords = [float(value) for value in parts[1:]]
        except ValueError:
            errors.append(f"{where} berisi angka yang tidak valid")
            continue
        if class_id < 0 or class_id >= len(CLASS_NAMES):
            errors.append(f"{where} class_id {class_id} di luar 0..{len(CLASS_NAMES) - 1}")
            continue
        if any(value < 0 or value > 1 for value in coords):
            errors.append(f"{where} koordinat harus 0..1")
            continue
        if coords[2] <= 0 or coords[3] <= 0:
            errors.append(f"{where} lebar/tinggi harus lebih dari 0")
            continue
        counts[class_id] += 1
    return counts, errors, False


def check_split(root: Path, split: str) -> SplitReport:
    report = SplitReport(split)
    image_dir = root / "images" / split
    label_dir = root / "labels" / split
    images = images_in(image_dir)
    report.images = len(images)

    for image in images:
        label = label_dir / f"{image.stem}.txt"
        if not label.is_file():
            report.missing_labels.append(image.name)
            continue
        report.labels += 1
        counts, errors, empty = validate_label(label)
        if empty:
            report.empty_labels += 1
        report.add_instances(counts)
        report.invalid_lines.extend(errors)

    return report


def image_digest(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def print_report(root: Path, reports: list[SplitReport]) -> int:
    print(f"Dataset : {root}")
    total_instances: Counter = Counter()
    failures = 0

    for report in reports:
        print(
            f"  {report.name:5s}: {report.images:4d} gambar, "
            f"{report.labels:4d} label, {report.empty_labels:3d} negatif"
        )
        total_instances.update(report.instances)
        if report.missing_labels:
            failures += len(report.missing_labels)
            print(f"    PERINGATAN: {len(report.missing_labels)} gambar belum punya label.")
            for name in report.missing_labels[:8]:
                print(f"      - {name}")
            if len(report.missing_labels) > 8:
                print(f"      ... dan {len(report.missing_labels) - 8} lainnya")
        if report.invalid_lines:
            failures += len(report.invalid_lines)
            print(f"    KESALAHAN: {len(report.invalid_lines)} baris label tidak valid.")
            for line in report.invalid_lines[:8]:
                print(f"      - {line}")

    print("  Kelas :")
    for class_id, name in enumerate(CLASS_NAMES):
        print(f"    {class_id} {name:18s} {total_instances[class_id]:5d} instance")

    if sum(report.images for report in reports) == 0:
        print("\nDataset masih kosong. Letakkan foto di images/train dan images/val,")
        print("atau anotasi di images/all + labels/all lalu jalankan --split.")

    if total_instances:
        smallest = min(total_instances.values())
        if smallest < 50:
            print(
                "\nPERINGATAN: salah satu kelas punya < 50 instance. "
                "Model belum layak dipakai produksi."
            )

    return failures


def split_dataset(root: Path, val_fraction: float, seed: int, force: bool) -> int:
    source_images = root / "images" / "all"
    source_labels = root / "labels" / "all"
    images = images_in(source_images)
    if not images:
        print(f"Tidak ada gambar di {source_images}.")
        print("Anotasi dulu semua foto, lalu simpan gambar dan label YOLO di sana.")
        return 1

    missing = [image.name for image in images if not (source_labels / f"{image.stem}.txt").is_file()]
    if missing:
        print(f"Batal: {len(missing)} gambar belum punya label.")
        for name in missing[:10]:
            print(f"  - {name}")
        return 1

    targets = [root / "images" / split for split in ("train", "val")]
    targets += [root / "labels" / split for split in ("train", "val")]
    if any(directory.exists() and any(directory.iterdir()) for directory in targets) and not force:
        print("Folder train/val sudah berisi berkas. Gunakan --force untuk menimpanya.")
        return 1

    rng = random.Random(seed)
    shuffled = images[:]
    rng.shuffle(shuffled)
    if len(shuffled) == 1:
        val_count = 0
    else:
        val_count = max(1, round(len(shuffled) * val_fraction))
        val_count = min(val_count, len(shuffled) - 1)
    val_images = shuffled[:val_count]
    train_images = shuffled[val_count:]

    for split, items in (("train", train_images), ("val", val_images)):
        image_dir = root / "images" / split
        label_dir = root / "labels" / split
        image_dir.mkdir(parents=True, exist_ok=True)
        label_dir.mkdir(parents=True, exist_ok=True)
        if force:
            for directory in (image_dir, label_dir):
                for old in directory.iterdir():
                    if old.is_file():
                        old.unlink()
        for image in items:
            shutil.copy2(image, image_dir / image.name)
            shutil.copy2(
                source_labels / f"{image.stem}.txt",
                label_dir / f"{image.stem}.txt",
            )
        print(f"{split:5s}: {len(items)} gambar")

    print("\nPeringatan: pembagian acak bisa menaruh produk yang sama di train dan val.")
    print("Untuk evaluasi jujur, kelompokkan foto per produk/variasi sebelum split.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Folder dataset kemasan")
    parser.add_argument("--check", action="store_true", help="Validasi label train/val (bawaan)")
    parser.add_argument("--split", action="store_true", help="Bagi images/all + labels/all ke train/val")
    parser.add_argument("--val-fraction", type=float, default=0.2, help="Porsi validasi (bawaan 0.2)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true", help="Timpa isi folder train/val saat split")
    parser.add_argument("--strict", action="store_true", help="Keluar dengan kode 1 bila ada masalah")
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    if args.split:
        return split_dataset(root, args.val_fraction, args.seed, args.force)

    reports = [check_split(root, "train"), check_split(root, "val")]
    failures = print_report(root, reports)

    duplicates: dict[str, list[str]] = {}
    for split in ("train", "val"):
        for image in images_in(root / "images" / split):
            duplicates.setdefault(image_digest(image), []).append(f"{split}/{image.name}")
    repeated = [names for names in duplicates.values() if len(names) > 1]
    if repeated:
        print("\nPERINGATAN: ada gambar identik di beberapa tempat (risiko kebocoran data):")
        for names in repeated[:5]:
            print("  - " + ", ".join(names))

    if args.strict and (failures or repeated):
        return 1
    if not args.strict and failures:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
