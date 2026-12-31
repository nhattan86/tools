"""Serialized access to PDFium and detached RGB page previews."""

import math
from contextlib import closing, contextmanager
from threading import RLock

import pypdfium2 as pdfium
from PIL import Image

PDF_LOCK = RLock()


@contextmanager
def open_pdf(path):
    with PDF_LOCK:
        try:
            doc = pdfium.PdfDocument(path)
        except pdfium.PdfiumError as exc:
            raise ValueError(f"Cannot open PDF: {exc}") from exc
        with doc:
            if not len(doc):
                raise ValueError("PDF has no pages.")
            yield doc


def render_scaled(page, scale: float) -> Image.Image:
    width, height = page.get_size()
    if math.ceil(width * scale) * math.ceil(height * scale) > 100_000_000:
        raise ValueError("Page too large. Reduce the DPI.")
    with closing(page.render(scale=scale)) as bitmap:
        return bitmap.to_pil().convert("RGB")


def render(page, size: int) -> Image.Image:
    scale = size / max(page.get_size())
    return render_scaled(page, math.nextafter(scale, 0))
