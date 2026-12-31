"""The desktop and command-line launcher share this ordered catalog."""
CATEGORIES = {
    "PDF": "merge split pdfimages imgpdf compress ocr",
    "images": "imgcompress clean convert blur cutout picker",
    "video": "videocompress mask frames camera screen capture",
    "utilities": "qr rename duplicates docconvert clipboard password",
}
GROUPS = list(CATEGORIES)
TOOLS = " ".join(CATEGORIES.values()).split()
NEW = set("merge ocr imgcompress videocompress qr clean rename capture duplicates docconvert picker clipboard".split())
TAGS = (
    "PDF + PDF|PDF / 01|PDF → PNG|JPG → PDF|PDF ↓|OCR / TXT|"
    "JPEG ↓|EXIF · GPS|PNG · WEBP|FX / IMG|PNG α|HEX · RGB|"
    "MP4 ↓|FX / MP4|MP4 → JPG|CAM|REC|PNG / 01|"
    "QR · WI-FI|ABC → 01|SHA-256|DOCX · TXT|CTRL + V|A–Z  0–9"
).split("|")


def group(tool):
    return next(i for i, names in enumerate(CATEGORIES.values()) if tool in names.split())
