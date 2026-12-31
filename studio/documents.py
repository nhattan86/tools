"""Local PDF, image and password utilities."""

import hashlib
import io
import math
import os
import re
import secrets
import shutil
import string
import tempfile
import urllib.request
from collections.abc import Callable
from pathlib import Path
from threading import RLock
from urllib.parse import urlsplit

import pymupdf
from PIL import Image, ImageChops, ImageFilter, ImageOps

MODEL_URL = "https://github.com/danielgatis/rembg/releases/download/v0.0.0/u2netp.onnx"
MODEL_SHA256 = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
MODEL_SIZE = 4574861
Progress = Callable[[int], None]
PDF_LOCK = RLock()


def page_numbers(text: str, count: int) -> list[int]:
    if not text.strip():
        return list(range(1, count + 1))
    pages = {}
    for part in text.split(","):
        match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", part)
        if not match:
            raise ValueError("Use page numbers or ranges such as 1, 3-5.")
        start = int(match[1])
        end = int(match[2] or start)
        if not 1 <= start <= end <= count:
            raise ValueError(f"Choose ascending ranges within pages 1–{count}.")
        pages.update(dict.fromkeys(range(start, end + 1)))
    return list(pages)


def password(length: int, upper: bool, lower: bool, digits: bool, symbols: bool) -> str:
    alphabet = (string.ascii_uppercase, string.ascii_lowercase, string.digits, string.punctuation)
    groups = [g for g, enabled in zip(alphabet, (upper, lower, digits, symbols)) if enabled]
    if not groups or length < len(groups):
        raise ValueError("Select at least one group and allow one character per group.")
    pool = "".join(groups)
    chars = [secrets.choice(group) for group in groups]
    chars.extend(secrets.choice(pool) for _ in range(length - len(groups)))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def _publish_new(tmp: Path, dest: Path) -> None:
    if os.name == "nt":
        tmp.rename(dest)  # Windows rejects an existing destination.
    else:
        dest.hardlink_to(tmp)


class ModelRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if url.scheme != "https" or url.netloc != "release-assets.githubusercontent.com":
            raise ValueError("Unexpected model download redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _model(opts: dict, progress: Progress) -> bytes:
    path = Path(opts["model"])
    fetch = not path.exists() and opts.get("download") is True
    if fetch:
        with urllib.request.build_opener(ModelRedirect()).open(MODEL_URL, timeout=30) as src:
            data = bytearray()
            while len(data) <= MODEL_SIZE and (chunk := src.read(131072)):
                data.extend(chunk)
                progress(min(50, len(data) * 50 // MODEL_SIZE))
        content = bytes(data)
    else:
        with path.open("rb") as src:
            content = src.read(MODEL_SIZE + 1)
    if hashlib.sha256(content).hexdigest() != MODEL_SHA256:
        raise ValueError("Invalid U2NetP model. Check the model file or download it again.")
    if fetch:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as work:
            tmp = Path(work) / "model"
            tmp.write_bytes(content)
            _publish_new(tmp, path)
    return content


def _cutout(img: Image.Image, opts: dict, progress: Progress) -> None:
    model = _model(opts, progress)
    import numpy as np
    import onnxruntime as ort

    progress(55)
    session = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
    small = img.convert("RGB").resize((320, 320), Image.Resampling.LANCZOS)
    rgb = np.asarray(small, dtype=np.float32)
    rgb = rgb / max(1.0, float(rgb.max()))
    rgb -= (0.485, 0.456, 0.406)
    rgb /= (0.229, 0.224, 0.225)
    progress(70)
    tensor = rgb.transpose(2, 0, 1)[None]
    result = session.run([session.get_outputs()[0].name], {session.get_inputs()[0].name: tensor})
    mask = result[0][0, 0]
    mask = (mask - mask.min()) / max(float(np.ptp(mask)), 1e-8)
    alpha = Image.fromarray((mask * 255).astype("uint8")).resize(img.size, Image.Resampling.LANCZOS)
    img.putalpha(ImageChops.multiply(alpha, img.getchannel("A")))


def _edit_regions(img: Image.Image, opts: dict, progress: Progress) -> None:
    regions = opts.get("regions")
    if not regions:
        raise ValueError("Select a region first.")
    for i, (x, y, w, h) in enumerate(regions):
        if not (0 <= x < x + w <= 1.000001 and 0 <= y < y + h <= 1.000001):
            raise ValueError("Region outside the image.")
        box = (int(x * img.width), int(y * img.height),
               math.ceil(min(1, x + w) * img.width), math.ceil(min(1, y + h) * img.height))
        patch = opts.get("color") or img.crop(box).filter(ImageFilter.GaussianBlur(12))
        img.paste(patch, box)
        progress((i + 1) * 90 // len(regions))


def _read_image(path: Path) -> Image.Image:
    with Image.open(path) as source:
        return ImageOps.exif_transpose(source).convert("RGBA")


def _flatten(img: Image.Image) -> Image.Image:
    rgb = Image.new("RGB", img.size, "white")
    rgb.paste(img, mask=img.getchannel("A"))
    return rgb


def _imgpdf(paths: list[Path], out: Path, progress: Progress) -> None:
    with PDF_LOCK, pymupdf.open() as doc:
        for i, path in enumerate(paths):
            img = _flatten(_read_image(path))
            stream = io.BytesIO()
            img.save(stream, "PNG")
            page = doc.new_page(width=img.width, height=img.height)
            page.insert_image(page.rect, stream=stream.getvalue())
            progress((i + 1) * 90 // len(paths))
        doc.save(out, deflate=True, garbage=4)


def _pdfimages(doc, stem, folder, opts, progress):
    fmt = opts.get("format", "PNG").upper()
    ext = {"PNG": "png", "JPEG": "jpg", "JPG": "jpg"}.get(fmt)
    dpi = int(opts.get("dpi", 150))
    if not ext or dpi <= 0:
        raise ValueError("Choose PNG or JPEG and a positive DPI.")
    pages = page_numbers(opts.get("pages", ""), len(doc))
    targets = [folder / f"{stem}_{n:04d}.{ext}" for n in pages]
    for target in targets:
        if target.exists():
            raise FileExistsError(f"File already exists: {target}")
    with tempfile.TemporaryDirectory(dir=folder) as work:
        for i, (n, target) in enumerate(zip(pages, targets)):
            page = doc[n - 1]
            if page.rect.get_area() * (dpi / 72) ** 2 > 100_000_000:
                raise ValueError("Page too large. Reduce the DPI.")
            page.get_pixmap(dpi=dpi).save(Path(work) / target.name)
            progress((i + 1) * 100 // len(pages))
        for target in targets:
            _publish_new(Path(work) / target.name, target)


def run(tool: str, sources: list[str], dest: str, opts: dict, progress: Progress) -> None:
    paths = [Path(p) for p in sources]
    target = Path(dest)
    if not paths or (len(paths) != 1 and tool != "imgpdf"):
        raise ValueError("Choose one input, or multiple images for image to PDF.")
    if any(p.resolve() == target.resolve() for p in paths):
        raise ValueError("Choose a different output path.")
    progress(0)
    source = paths[0]
    if tool == "pdfimages":
        target.mkdir(parents=True, exist_ok=True)
        with PDF_LOCK, pymupdf.open(source) as doc:
            _pdfimages(doc, source.stem, target, opts, progress)
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        out = Path(work) / target.name
        if tool == "imgpdf":
            _imgpdf(paths, out, progress)
        elif tool in ("split", "compress"):
            with PDF_LOCK, pymupdf.open(source) as doc:
                if tool == "split":
                    pages = page_numbers(opts.get("pages", ""), len(doc))
                    doc.select([n - 1 for n in pages])
                progress(40)
                doc.save(out, deflate=True, garbage=4, use_objstms=1)
            if tool == "compress" and out.stat().st_size >= source.stat().st_size:
                shutil.copyfile(source, out)
        elif tool in ("blur", "convert", "cutout"):
            img = _read_image(source)
            if tool == "blur":
                _edit_regions(img, opts, progress)
            elif tool == "cutout":
                _cutout(img, opts, progress)
            if out.suffix.lower() in (".jpg", ".jpeg", ".bmp"):
                img = _flatten(img)
            img.save(out, quality=95)
        else:
            raise ValueError(f"Unknown tool: {tool}")
        progress(100)
        if opts.get("overwrite") is True:
            out.replace(target)
        else:
            _publish_new(out, target)
