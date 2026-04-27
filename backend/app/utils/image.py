"""Image preprocessing for the vision pipeline.

Per the proposal: resize to 512px (longest side, aspect preserved), then
hand off as base64 JPEG. Keeps payload predictable and reduces token cost.
"""
from __future__ import annotations

import io

from PIL import Image, ImageOps

MAX_SIDE = 512
JPEG_QUALITY = 88


def preprocess(image_bytes: bytes) -> tuple[bytes, str]:
    """Resize to MAX_SIDE on the longest edge, re-encode as JPEG.

    Returns (jpeg_bytes, media_type). Raises ValueError if the bytes are
    not a recognizable image.
    """
    try:
        img = Image.open(io.BytesIO(image_bytes))
        # Honor EXIF orientation so a phone-rotated selfie isn't sideways
        img = ImageOps.exif_transpose(img)
        img.load()
    except Exception as exc:  # PIL raises a variety of exceptions
        raise ValueError(f"Could not decode image: {exc}") from exc

    # Convert away from palette / alpha so JPEG encoding doesn't choke
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")

    w, h = img.size
    longest = max(w, h)
    if longest > MAX_SIDE:
        scale = MAX_SIDE / longest
        new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
        img = img.resize(new_size, Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return buf.getvalue(), "image/jpeg"
