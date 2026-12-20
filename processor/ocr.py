"""Read bounded raster images in the isolated worker. Never pass user paths to OCR."""

import io
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageOps

TESSERACT = "/usr/bin/tesseract"


def recognize(image, timeout):
    if not Path(TESSERACT).is_file():
        raise FileNotFoundError
    page = ImageOps.exif_transpose(image)
    if "A" in page.getbands() or "transparency" in page.info:
        layer = page.convert("RGBA")
        page = Image.new("RGB", layer.size, "white")
        page.paste(layer, mask=layer.getchannel("A"))
    page = page.convert("L")
    page.thumbnail((2400, 2400))
    buffer = io.BytesIO()
    page.save(buffer, format="PPM")
    result = subprocess.run(
        [TESSERACT, "stdin", "stdout", "-l", "spa+eng", "--psm", "6"],
        input=buffer.getvalue(),
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        timeout=timeout,
        check=True,
    )
    return result.stdout.decode("utf8", "replace").strip()


class Reader:
    def __init__(self, gaps, inspect):
        self.gaps = gaps
        self.inspect = inspect
        self.remaining = 4
        self.deadline = time.monotonic() + 15

    def __call__(self, image, source):
        available = self.deadline - time.monotonic()
        if self.remaining <= 0 or available < 0.25:
            self.gaps.add("limit")
            return False
        self.remaining -= 1
        try:
            text = recognize(image, min(5, available))
        except (OSError, ValueError, subprocess.SubprocessError):
            self.gaps.add("ocr_failed")
            return False
        if not any(c.isalpha() for c in text) or len(text.strip()) < 4:
            self.gaps.add("ocr_empty")
            return False
        if len(text) > 16000:
            self.gaps.add("limit")
        self.gaps.add("ocr_partial")
        self.inspect(text[:16000], source)
        return True
