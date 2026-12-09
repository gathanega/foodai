"""Proses berkas video atau stream RTSP frame demi frame.

Contoh:
    python scripts/process_video.py --source video.mp4 --output hasil.jsonl
    python scripts/process_video.py --source rtsp://user:pass@host/stream \
        --stride 5 --limit 100 --render-dir frames/

Setiap baris JSONL mengikuti kontrak respons /predict, ditambah
``frame_index`` dan ``source``. Mode demo mengikuti konfigurasi layanan.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
from pathlib import Path

import cv2

SERVICE_DIR = Path(__file__).resolve().parents[1]
if str(SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICE_DIR))

from config import settings  # noqa: E402
from pipeline import AnalyzeOptions, Pipeline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Path video atau URL RTSP")
    parser.add_argument("--output", default="stream_results.jsonl")
    parser.add_argument("--limit", type=int, default=0, help="0 = semua frame")
    parser.add_argument("--stride", type=int, default=1, help="Proses setiap N frame")
    parser.add_argument("--reference-type", default="aruco")
    parser.add_argument("--pixel-per-metric", type=float, default=None)
    parser.add_argument("--frame-width-cm", type=float, default=settings.frame_width_cm)
    parser.add_argument("--aruco-marker-cm", type=float, default=settings.aruco_marker_cm)
    parser.add_argument("--barcode", default=None)
    parser.add_argument("--ingredients", default=None)
    parser.add_argument(
        "--render-dir",
        default=None,
        help="Folder untuk menyimpan overlay PNG tiap frame yang diproses",
    )
    args = parser.parse_args()

    capture = cv2.VideoCapture(args.source)
    if not capture.isOpened():
        raise SystemExit(f"Sumber tidak dapat dibuka: {args.source}")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    render_dir = Path(args.render_dir) if args.render_dir else None
    if render_dir:
        render_dir.mkdir(parents=True, exist_ok=True)

    pipeline = Pipeline(settings)
    options = AnalyzeOptions(
        reference_type=args.reference_type,
        pixel_per_metric=args.pixel_per_metric,
        frame_width_cm=args.frame_width_cm,
        aruco_marker_cm=args.aruco_marker_cm,
        barcode=args.barcode,
        ingredients=args.ingredients,
        render=bool(render_dir),
    )

    started = time.perf_counter()
    index = 0
    processed = 0
    with output_path.open("w", encoding="utf-8") as handle:
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            index += 1
            if args.limit and processed >= args.limit:
                break
            if index % max(1, args.stride) != 0:
                continue

            encoded, buffer = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 90])
            if not encoded:
                continue

            result = pipeline.analyze(buffer.tobytes(), None, options)
            overlay = result.pop("overlay_png_base64", None)
            if overlay and render_dir:
                (render_dir / f"frame_{index:05d}.png").write_bytes(
                    base64.b64decode(overlay)
                )
            result["frame_index"] = index
            result["source"] = args.source
            handle.write(json.dumps(result, ensure_ascii=False) + "\n")
            processed += 1

            if processed % 30 == 0:
                print(f"{processed} frame diproses...", file=sys.stderr)

    capture.release()
    elapsed = time.perf_counter() - started
    print(
        f"Selesai: {processed} frame dari {args.source} dalam {elapsed:.2f} detik. "
        f"Hasil: {output_path}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
