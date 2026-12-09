"""Latih model YOLOv8 untuk deteksi elemen kemasan halal.

Contoh:
    python training/train_packaging.py --epochs 100 --imgsz 640
    python training/train_packaging.py --model yolov8s.pt --batch 8
    python training/train_packaging.py --no-copy

Setelah selesai, bobot terbaik disalin ke
fastapi_service/weights/packaging.pt agar bisa dipakai layanan AI.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
DEFAULT_DATA = BASE_DIR / "packaging_data.yaml"
DEFAULT_DATASET = BASE_DIR / "packaging_dataset"
DEFAULT_MODEL = BASE_DIR / "weights" / "yolov8n.pt"
DEFAULT_COPY = PROJECT_DIR / "fastapi_service" / "weights" / "packaging.pt"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def count_images(directory: Path) -> int:
    if not directory.is_dir():
        return 0
    return sum(
        1 for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def resolve_data_yaml(source: Path, dataset_root: Path, output_dir: Path) -> Path:
    """Tulis salinan data.yaml dengan path absolut agar tidak bergantung cwd."""
    if not source.is_file():
        raise FileNotFoundError(f"data.yaml tidak ditemukan: {source}")
    lines = []
    for line in source.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("path:"):
            lines.append(f"path: {dataset_root.as_posix()}")
        else:
            lines.append(line)
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "data.resolved.yaml"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Berkas packaging_data.yaml")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET, help="Folder dataset kemasan")
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="Bobot awal, mis. training/weights/yolov8n.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--patience", type=int, default=30, help="Early stopping")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", default="", help="'', 0, cpu, atau 0,1")
    parser.add_argument("--project", type=Path, default=PROJECT_DIR / "runs" / "packaging")
    parser.add_argument("--name", default="train")
    parser.add_argument("--copy-to", type=Path, default=DEFAULT_COPY)
    parser.add_argument("--no-copy", action="store_true", help="Jangan salin best.pt")
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except ImportError:
        print("Ultralytics belum terpasang.")
        print("Jalankan: pip install -r training/requirements-training.txt")
        return 2

    dataset_root = args.dataset.expanduser().resolve()
    train_images = count_images(dataset_root / "images" / "train")
    val_images = count_images(dataset_root / "images" / "val")
    print(f"Dataset : {dataset_root}")
    print(f"Train   : {train_images} gambar")
    print(f"Val     : {val_images} gambar")

    if train_images == 0:
        print("\nTidak ada gambar training. Isi images/train dan labels/train lebih dulu.")
        print("Panduan: training/README_packaging.md")
        return 1
    if val_images == 0:
        print("\nTidak ada gambar validasi. Jalankan:")
        print("  python training/prepare_packaging_dataset.py --split")
        return 1
    if train_images < 50:
        print("\nPERINGATAN: data training masih sangat sedikit (< 50 gambar).")
        print("Hasil model belum bisa dianggap valid; ini hanya uji pipeline.")

    resolved = resolve_data_yaml(args.data.resolve(), dataset_root, args.project)
    print(f"Data    : {resolved}")

    DEFAULT_MODEL.parent.mkdir(parents=True, exist_ok=True)
    model = YOLO(args.model)
    model.train(
        data=str(resolved),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        patience=args.patience,
        seed=args.seed,
        device=args.device or None,
        project=str(args.project.resolve()),
        name=args.name,
        exist_ok=True,
        task="detect",
    )

    trainer = getattr(model, "trainer", None)
    save_dir = Path(trainer.save_dir) if trainer is not None else args.project / args.name
    best = save_dir / "weights" / "best.pt"
    print(f"\nHasil training: {save_dir}")
    if best.is_file():
        print(f"Bobot terbaik : {best}")
        if not args.no_copy:
            args.copy_to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(best, args.copy_to)
            print(f"Disalin ke    : {args.copy_to.resolve()}")
    else:
        print("best.pt tidak ditemukan; periksa keluaran training di atas.")

    metrics = getattr(trainer, "metrics", None)
    if isinstance(metrics, dict) and metrics:
        print("Metrik validasi:")
        for key, value in metrics.items():
            print(f"  {key}: {value}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
