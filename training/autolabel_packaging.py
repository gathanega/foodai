"""Buat label awal QR code dan barcode dari foto kemasan.

Skrip ini memakai detector bawaan OpenCV, jadi tidak perlu model terlatih.
Hasilnya adalah *prelabel* yang harus diperiksa manusia sebelum dipakai.
Logo halal dan area label tetap dianotasi manual karena bentuknya bervariasi.

Contoh:
    python training/autolabel_packaging.py
    python training/autolabel_packaging.py --input foto/ --preview

Kelas yang ditulis:
    1 = qr_code
    2 = barcode
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "packaging_dataset" / "inbox"
DEFAULT_OUTPUT = BASE_DIR / "packaging_dataset" / "prelabels"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

CLASS_NAMES = {
    0: "logo_halal",
    1: "qr_code",
    2: "barcode",
    3: "label_komposisi",
    4: "label_gizi",
}


def images_in(directory: Path) -> list[Path]:
    return sorted(
        path for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def quad_to_box(points: np.ndarray, width: int, height: int) -> tuple[float, float, float, float] | None:
    """Ubah empat titik sudut menjadi bbox YOLO ternormalisasi."""
    corners = np.asarray(points, dtype=float).reshape(-1, 2)
    if corners.shape[0] < 4:
        return None
    x1 = max(0.0, min(width, float(corners[:, 0].min())))
    y1 = max(0.0, min(height, float(corners[:, 1].min())))
    x2 = max(0.0, min(width, float(corners[:, 0].max())))
    y2 = max(0.0, min(height, float(corners[:, 1].max())))
    if x2 - x1 < 4 or y2 - y1 < 4:
        return None
    return (
        ((x1 + x2) / 2) / width,
        ((y1 + y2) / 2) / height,
        (x2 - x1) / width,
        (y2 - y1) / height,
    )


def detect_qr(image: np.ndarray) -> list[tuple[float, float, float, float]]:
    height, width = image.shape[:2]
    detector = cv2.QRCodeDetector()
    boxes: list[tuple[float, float, float, float]] = []

    try:
        ok, _decoded, points, _ = detector.detectAndDecodeMulti(image)
    except cv2.error:
        ok, points = False, None

    if ok and points is not None:
        for quad in np.asarray(points, dtype=float):
            box = quad_to_box(quad, width, height)
            if box:
                boxes.append(box)
        return boxes

    # Cadangan untuk OpenCV lama / QR tunggal.
    try:
        _decoded, points, _ = detector.detectAndDecode(image)
    except cv2.error:
        return boxes
    if points is not None:
        box = quad_to_box(points, width, height)
        if box:
            boxes.append(box)
    return boxes


def detect_barcode(image: np.ndarray) -> list[tuple[float, float, float, float]]:
    height, width = image.shape[:2]
    if not hasattr(cv2, "barcode"):
        return []

    try:
        detector = cv2.barcode.BarcodeDetector()
        result = detector.detectAndDecodeWithType(image)
    except Exception:  # detector OpenCV melempar error saat tidak ada barcode
        return []

    if not isinstance(result, tuple) or len(result) < 3:
        return []
    points = result[2]
    if points is None:
        return []

    try:
        array = np.asarray(points, dtype=float)
    except (TypeError, ValueError):
        return []
    if array.ndim == 2:
        array = array.reshape(1, 4, 2)
    if array.ndim != 3 or array.shape[1] != 4:
        return []

    boxes: list[tuple[float, float, float, float]] = []
    for quad in array:
        box = quad_to_box(quad, width, height)
        if box:
            boxes.append(box)
    return boxes


def write_label(path: Path, rows: list[tuple[int, tuple[float, float, float, float]]]) -> None:
    lines = [
        f"{class_id} {box[0]:.6f} {box[1]:.6f} {box[2]:.6f} {box[3]:.6f}"
        for class_id, box in rows
    ]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def draw_preview(image: np.ndarray, rows: list[tuple[int, tuple[float, float, float, float]]]) -> np.ndarray:
    preview = image.copy()
    height, width = preview.shape[:2]
    for class_id, (xc, yc, bw, bh) in rows:
        x1 = int((xc - bw / 2) * width)
        y1 = int((yc - bh / 2) * height)
        x2 = int((xc + bw / 2) * width)
        y2 = int((yc + bh / 2) * height)
        color = (0, 200, 0) if class_id == 1 else (0, 150, 255)
        cv2.rectangle(preview, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            preview, CLASS_NAMES[class_id], (x1, max(16, y1 - 6)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA,
        )
    return preview


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Folder foto mentah")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Folder prelabel YOLO")
    parser.add_argument("--preview", action="store_true", help="Simpan gambar dengan kotak deteksi")
    args = parser.parse_args()

    input_dir = args.input.expanduser().resolve()
    output_dir = args.output.expanduser().resolve()
    if not input_dir.is_dir():
        print(f"Folder input tidak ditemukan: {input_dir}")
        return 1

    images = images_in(input_dir)
    if not images:
        print(f"Tidak ada gambar di {input_dir}")
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    preview_dir = output_dir / "preview"
    if args.preview:
        preview_dir.mkdir(parents=True, exist_ok=True)

    total_qr = total_barcode = 0
    for image_path in images:
        image = cv2.imread(str(image_path))
        if image is None:
            print(f"  SKIP  {image_path.name} (tidak dapat dibaca)")
            continue

        rows: list[tuple[int, tuple[float, float, float, float]]] = []
        for box in detect_qr(image):
            rows.append((1, box))
        for box in detect_barcode(image):
            rows.append((2, box))

        qr_count = sum(1 for class_id, _ in rows if class_id == 1)
        barcode_count = sum(1 for class_id, _ in rows if class_id == 2)
        total_qr += qr_count
        total_barcode += barcode_count

        write_label(output_dir / f"{image_path.stem}.txt", rows)
        if args.preview:
            cv2.imwrite(str(preview_dir / f"{image_path.stem}.jpg"), draw_preview(image, rows))
        print(f"  {image_path.name}: {qr_count} QR, {barcode_count} barcode")

    print(f"\nSelesai. {len(images)} gambar, {total_qr} QR, {total_barcode} barcode.")
    print(f"Prelabel: {output_dir}")
    print("Periksa dan gabungkan dengan anotasi logo/label sebelum dipakai training.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
