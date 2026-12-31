"""Local file utilities. All generated files require unused destination names."""

import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Callable
from contextlib import contextmanager
from html.parser import HTMLParser
from pathlib import Path, PureWindowsPath
from .pdf import PDF_LOCK as _PDF_LOCK

from PIL import Image, ImageOps




def _unused(path):
    if os.path.lexists(path):
        raise FileExistsError(str(path))


def _move_new(source, target):
    if os.name == "nt":
        source.rename(target)  # Windows rename rejects an existing destination.
    else:
        os.link(source, target)
        try:
            source.unlink()
        except OSError:
            target.unlink()
            raise


@contextmanager
def _output(target):
    _unused(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        tmp = Path(folder) / target.name
        yield tmp
        _move_new(tmp, target)


def rename_plan(sources, pattern: str) -> list[tuple[Path, Path]]:
    if not sources or not pattern.strip():
        raise ValueError("Select files and enter a name pattern.")
    if not re.fullmatch(r"(?:[^{}]|\{n(?::0?[1-9][0-9]?d)?\})+", pattern):
        raise ValueError("Use {n} or {n:03d} for numbering.")
    plan = []
    targets = set()
    seen = set()
    for index, source in enumerate(map(Path, sources), 1):
        if source in seen or source.is_symlink() or not source.is_file():
            raise ValueError(f"Invalid or repeated source: {source}")
        seen.add(source)
        name = pattern.format(n=index) + source.suffix
        if (re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or name.endswith((" ", "."))
                or PureWindowsPath(name).is_reserved() or len(name) > 255):
            raise ValueError(f"Invalid filename: {name}")
        target = source.with_name(name)
        if target in targets:
            raise ValueError(f"Repeated target: {target}")
        targets.add(target)
        _unused(target)
        plan.append((source, target))
    return plan


def _rename(paths, opts, progress):
    if opts.get("confirmed") is not True:
        raise ValueError("Confirm the rename preview first.")
    plan = rename_plan(paths, opts["pattern"])
    moved = []
    try:
        for source, target in plan:
            _move_new(source, target)
            moved.append((source, target))
            progress(len(moved) * 100 // len(plan))
    except BaseException as error:
        failures = []
        for source, target in reversed(moved):
            try:
                _move_new(target, source)
            except OSError:
                failures.append(str(target))
        if failures:
            raise RuntimeError("Could not restore: " + ", ".join(failures)) from error
        raise
    return "\n".join(str(target) for _, target in moved)


def _photos(paths, folder, clean, opts, progress):
    quality = int(opts.get("quality", 85))
    if not clean and not 1 <= quality <= 100:
        raise ValueError("JPEG quality must be between 1 and 100.")
    ending = "_clean.png" if clean else "_compressed.jpg"
    outputs = [folder / (source.stem + ending) for source in paths]
    if len(set(outputs)) != len(paths):
        raise ValueError("Several inputs have the same output name.")
    for target in outputs:
        _unused(target)
    for index, (source, target) in enumerate(zip(paths, outputs), 1):
        with _output(target) as tmp, Image.open(source) as image:
            if getattr(image, "n_frames", 1) > 1:
                raise ValueError("Select a still image.")
            pixels = ImageOps.exif_transpose(image)
            if clean:
                if pixels.mode not in ("RGB", "RGBA", "L", "LA", "1", "I;16") or "transparency" in pixels.info:
                    pixels = pixels.convert("RGBA")
                pixels.info.clear()
                pixels.save(tmp, optimize=True)
            else:
                rgba = pixels.convert("RGBA")
                rgb = Image.new("RGB", rgba.size, "white")
                rgb.paste(rgba, mask=rgba.getchannel("A"))
                rgb.save(tmp, optimize=True, quality=quality)
            progress(index * 100 // len(paths))
    return "\n".join(map(str, outputs))


def _wifi_escape(text):
    return re.sub(r'([\\;,:"])', r'\\\1', text)


def _qr(paths, target, opts, progress):
    if paths:
        import cv2
        import numpy as np

        with Image.open(paths[0]) as image:
            pixels = np.asarray(ImageOps.exif_transpose(image).convert("L"))
        detector = cv2.QRCodeDetector()
        data, _, _ = detector.detectAndDecode(pixels)
        if not data and min(pixels.shape) >= 100:
            smaller = cv2.resize(pixels, None, fx=0.5, fy=0.5)
            data, _, _ = detector.detectAndDecode(smaller)
        if not data:
            raise ValueError("No readable QR code found.")
        progress(100)
        return data

    import qrcode

    data = opts.get("text", "")
    if opts.get("ssid"):
        ssid = _wifi_escape(opts["ssid"])
        password = _wifi_escape(opts.get("password", ""))
        data = f"WIFI:T:WPA;S:{ssid};P:{password};;" if password else f"WIFI:T:nopass;S:{ssid};;"
    if not data or target.suffix.lower() != ".png":
        raise ValueError("Enter data and choose a PNG output.")
    with _output(target) as tmp:
        qrcode.make(data).save(tmp)
        progress(100)
    return str(target)


def _duplicates(root, progress):
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    sizes = defaultdict(list)
    for file in root.rglob("*"):
        if not file.is_symlink() and file.is_file():
            sizes[file.stat().st_size].append(file)
        progress(0)
    candidates = [file for batch in sizes.values() if len(batch) > 1 for file in batch]
    groups = defaultdict(list)
    for index, file in enumerate(candidates):
        digest = hashlib.sha256()
        with file.open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
                progress(index * 100 // len(candidates))
        groups[digest.digest()].append(str(file))
    progress(100)
    return "\n\n".join("\n".join(sorted(group)) for group in groups.values() if len(group) > 1)


class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = set()

    def handle_starttag(self, tag, attrs):
        if tag in ("head", "script", "style", "template"):
            self.hidden.add(tag)
        elif tag in ("p", "div", "br", "li", "tr", "h1", "h2", "h3"):
            self.handle_data("\n")
        elif tag in ("td", "th"):
            self.handle_data("\t")

    def handle_endtag(self, tag):
        self.hidden.discard(tag)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def _document_text(path):
    suffix = path.suffix.lower()
    if suffix == ".docx":
        from docx import Document
        from docx.table import Table

        paragraphs = []
        for item in Document(path).iter_inner_content():
            if isinstance(item, Table):
                paragraphs.extend("\t".join(c.text for c in row.cells) for row in item.rows)
            else:
                paragraphs.append(item.text)
        return "\n".join(paragraphs)
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8-sig")
    if suffix in (".html", ".htm"):
        parser = _HTMLText()
        parser.feed(path.read_text(encoding="utf-8-sig"))
        parser.close()
        return "".join(parser.parts).strip()
    raise ValueError("Choose a TXT, MD, HTML or DOCX document.")


def _save_document(text, path):
    if path.suffix.lower() == ".txt":
        path.write_text(text, encoding="utf-8")
    elif path.suffix.lower() == ".docx":
        from docx import Document
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        doc = Document()
        normal = doc.styles["Normal"]
        normal.font.name = "Segoe UI"
        normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        for line in text.split("\n"):
            doc.add_paragraph(line)
        doc.save(path)
    else:
        raise ValueError("Choose a TXT or DOCX output.")


def _rasterize(source, image):
    if source.suffix.lower() != ".pdf":
        with Image.open(source) as photo:
            ImageOps.exif_transpose(photo).convert("RGB").save(image)
        yield 1, 1
        return

    import pypdfium2 as pdfium

    with _PDF_LOCK, pdfium.PdfDocument(source) as pdf:
        for index in range(len(pdf)):
            page = pdf[index]
            try:
                width, height = page.get_size()
                scale = min(300 / 72, 6500 / max(width, height))
                bitmap = page.render(scale=scale)
                try:
                    bitmap.to_pil().save(image)
                finally:
                    bitmap.close()
            finally:
                page.close()
            yield index + 1, len(pdf)


def _ocr(paths, opts, progress):
    lang = opts.get("lang", "eng")
    if lang not in ("vie", "eng", "vie+eng"):
        raise ValueError("Choose vie, eng or vie+eng.")
    exe = opts.get("TESSERACT_EXE") or os.getenv("TESSERACT_EXE") or shutil.which("tesseract")
    if not exe:
        raise FileNotFoundError("Install Tesseract OCR and set TESSERACT_EXE or PATH.")
    pages = []
    with tempfile.TemporaryDirectory() as folder:
        image = Path(folder) / "page.png"
        for index, source in enumerate(paths):
            for number, count in _rasterize(source, image):
                result = subprocess.run(
                    [exe, str(image), "stdout", "-l", lang],
                    capture_output=True, timeout=180,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if result.returncode:
                    raise RuntimeError(result.stderr.decode("utf-8", "replace").strip() or "Tesseract failed.")
                pages.append(result.stdout.decode("utf-8").strip())
                progress(int((index + number / count) * 99 / len(paths)))
    return "\n\n".join(pages)


def run(tool: str, sources: list[str], dest: str, opts: dict, progress: Callable[[int], None]) -> str:
    progress(0)
    paths = list(map(Path, sources))
    target = Path(dest or ".")
    if tool != "qr" and not paths:
        raise ValueError("Select input files.")
    if tool in ("qr", "docconvert", "duplicates") and len(paths) > 1:
        raise ValueError("Select one input.")
    if tool == "rename":
        return _rename(paths, opts, progress)
    if tool == "duplicates":
        return _duplicates(paths[0], progress)
    if tool == "qr":
        return _qr(paths, target, opts, progress)
    if not dest:
        raise ValueError("Choose a destination.")
    if tool in ("imgcompress", "clean"):
        return _photos(paths, target, tool == "clean", opts, progress)
    if tool in ("ocr", "docconvert"):
        if tool == "ocr" and target.suffix.lower() != ".txt":
            raise ValueError("Choose a TXT output.")
        with _output(target) as tmp:
            text = _ocr(paths, opts, progress) if tool == "ocr" else _document_text(paths[0])
            _save_document(text, tmp)
            progress(100)
        return str(target)
    raise ValueError(f"Unknown tool: {tool}")
