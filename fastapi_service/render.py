"""Penggambaran overlay hasil deteksi ke gambar (base64 PNG)."""
from __future__ import annotations

import base64
import io
from typing import Any

from PIL import Image, ImageDraw, ImageFont

STATUS_COLORS = {
    "HALAL": (22, 138, 95),
    "HARAM": (192, 57, 43),
    "SYUBHAT": (196, 127, 0),
}
REFERENCE_COLOR = (0, 150, 199)


def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow < 10.1
        return ImageFont.load_default()


def render_overlay(
    image_rgb: Any,
    items: list[dict[str, Any]],
    calibration: dict[str, Any],
) -> str:
    image = Image.fromarray(image_rgb).convert("RGB")
    width, height = image.size
    line_width = max(2, round(min(width, height) / 260))
    font_size = max(13, round(min(width, height) / 34))
    font = _load_font(font_size)
    padding = max(4, font_size // 3)

    # Lapisan transparan untuk area segmentasi.
    tint = Image.new("RGBA", image.size, (0, 0, 0, 0))
    tint_draw = ImageDraw.Draw(tint)

    for item in items:
        color = STATUS_COLORS.get(item.get("halal_status", "SYUBHAT"), STATUS_COLORS["SYUBHAT"])
        polygon = item.get("mask_polygon") or []
        if len(polygon) >= 3:
            points = [(float(x), float(y)) for x, y in polygon]
            tint_draw.polygon(points, fill=(*color, 62))

    image = Image.alpha_composite(image.convert("RGBA"), tint).convert("RGB")
    draw = ImageDraw.Draw(image)

    for item in items:
        color = STATUS_COLORS.get(item.get("halal_status", "SYUBHAT"), STATUS_COLORS["SYUBHAT"])
        box = item.get("bounding_box", {})
        x1 = float(box.get("x_min", 0))
        y1 = float(box.get("y_min", 0))
        x2 = float(box.get("x_max", 0))
        y2 = float(box.get("y_max", 0))
        draw.rectangle([x1, y1, x2, y2], outline=color, width=line_width)

        display_name = str(item.get("display_name") or item.get("class_name", "objek"))
        status = str(item.get("halal_status", "SYUBHAT"))
        confidence = float(item.get("confidence_score", 0.0))
        label = f"#{item.get('object_id', '?')} {display_name} · {status} {confidence:.0%}"
        text_box = draw.textbbox((0, 0), label, font=font)
        label_width = text_box[2] - text_box[0] + padding * 2
        label_height = text_box[3] - text_box[1] + padding * 2
        label_x = max(0, min(x1, width - label_width))
        label_y = y1 - label_height
        if label_y < 0:
            label_y = min(y1, height - label_height)
        draw.rectangle(
            [label_x, label_y, label_x + label_width, label_y + label_height],
            fill=color,
        )
        draw.text(
            (label_x + padding, label_y + padding - text_box[1]),
            label,
            fill=(255, 255, 255),
            font=font,
        )

    # Kotak/penanda acuan kalibrasi.
    reference = calibration.get("reference", {}) if calibration else {}
    ref_box = reference.get("box_px")
    if ref_box and len(ref_box) == 4:
        x, y, w, h = (float(value) for value in ref_box)
        draw.rectangle(
            [x, y, x + w, y + h],
            outline=REFERENCE_COLOR,
            width=max(2, line_width - 1),
        )
        draw.text(
            (x + padding, max(0, y - font_size - padding)),
            "REF",
            fill=REFERENCE_COLOR,
            font=font,
        )
    corners = reference.get("corners")
    if corners and len(corners) >= 4:
        points = [(float(px), float(py)) for px, py in corners]
        draw.line(points + [points[0]], fill=REFERENCE_COLOR, width=line_width)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return base64.b64encode(buffer.getvalue()).decode("ascii")
