"""Buat penanda ArUco untuk kalibrasi piksel ke sentimeter.

Contoh:
    python scripts/generate_aruco.py --size-cm 5 --output data/aruco_5cm.png

Cetak gambar pada kertas dengan ukuran sisi fisik sesuai --size-cm, lalu
letakkan di bidang yang sama dengan makanan saat difoto.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marker-id", type=int, default=0)
    parser.add_argument(
        "--dictionary",
        default="DICT_4X4_50",
        help="Nama kamus ArUco, misalnya DICT_4X4_50 atau DICT_5X5_50.",
    )
    parser.add_argument("--size-cm", type=float, default=5.0)
    parser.add_argument("--pixels", type=int, default=1000)
    parser.add_argument("--output", default="data/aruco_5cm.png")
    args = parser.parse_args()

    if not hasattr(cv2, "aruco"):
        raise SystemExit("OpenCV tanpa modul aruco. Pasang opencv-python-headless >= 4.8.")

    dictionary_id = getattr(cv2.aruco, args.dictionary)
    dictionary = cv2.aruco.getPredefinedDictionary(dictionary_id)
    marker = cv2.aruco.generateImageMarker(dictionary, args.marker_id, args.pixels)

    # Tambahkan quiet zone putih 10% agar mudah dideteksi.
    margin = args.pixels // 10
    canvas = cv2.copyMakeBorder(
        marker, margin, margin, margin, margin, cv2.BORDER_CONSTANT, value=255
    )
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(args.output, canvas)
    print(
        f"Tersimpan: {args.output} | id={args.marker_id} | "
        f"sisi fisik={args.size_cm} cm"
    )


if __name__ == "__main__":
    main()
