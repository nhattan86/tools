import string

import pypdfium2 as pdfium
import pytest
from PIL import Image

from studio import documents


def test_page_numbers():
    assert documents.page_numbers("", 3) == [1, 2, 3]
    assert documents.page_numbers("3, 1 - 2, 1", 3) == [3, 1, 2]
    for text in ("0", "4", "2-1", "1,,2", "-1", "2-x"):
        with pytest.raises(ValueError):
            documents.page_numbers(text, 3)


def test_password():
    value = documents.password(20, True, True, True, True)
    assert len(value) == 20
    for group in (string.ascii_uppercase, string.ascii_lowercase, string.digits, string.punctuation):
        assert set(value).intersection(group)
    assert documents.password(12, False, False, True, False).isdigit()
    with pytest.raises(ValueError):
        documents.password(12, False, False, False, False)
    with pytest.raises(ValueError):
        documents.password(3, True, True, True, True)


@pytest.fixture
def photo(tmp_path):
    path = tmp_path / "input.png"
    img = Image.new("RGBA", (72, 72), "white")
    img.putpixel((20, 20), (0, 0, 0, 255))
    img.putpixel((60, 60), (0, 0, 0, 0))
    img.save(path)
    return str(path)


def test_image_edits(tmp_path, photo):
    target = tmp_path / "out.png"
    opts = {"regions": [(0, 0, .5, .5)], "color": "#ff0000"}
    documents.run("blur", [photo], str(target), opts, print)
    with Image.open(target) as img:
        assert img.getpixel((20, 20))[:3] == (255, 0, 0)
        assert img.getpixel((60, 60))[-1] == 0
    opts["color"] = ""
    opts["overwrite"] = True
    documents.run("blur", [photo], str(target), opts, print)
    with Image.open(target) as img:
        assert img.getpixel((20, 20))[0] > 0
    jpg = tmp_path / "out.jpg"
    documents.run("convert", [photo], str(jpg), {}, print)
    with Image.open(jpg) as img:
        assert img.format == "JPEG"
        assert img.getpixel((60, 60))[0] > 240


def test_pdf_roundtrip(tmp_path, photo):
    source = tmp_path / "source.pdf"
    second = tmp_path / "second.png"
    Image.new("RGB", (80, 40), "red").save(second)
    log = []
    documents.run("imgpdf", [photo, str(second)], str(source), {}, log.append)
    assert log == sorted(log) and log[-1] == 100
    compressed = tmp_path / "compressed.pdf"
    documents.run("compress", [str(source)], str(compressed), {}, print)
    with pdfium.PdfDocument(compressed) as doc:
        assert len(doc) == 2
    split = tmp_path / "split.pdf"
    documents.run("split", [str(compressed)], str(split), {"pages": "2"}, print)
    with pdfium.PdfDocument(split) as doc:
        assert len(doc) == 1
    folder = tmp_path / "pages"
    opts = {"pages": "2", "dpi": 144, "format": "JPEG"}
    documents.run("pdfimages", [str(source)], str(folder), opts, print)
    with Image.open(folder / "source_0002.jpg") as img:
        assert img.format == "JPEG"
        assert img.getpixel((10, 10))[0] > 240
    with pytest.raises(FileExistsError):
        documents.run("pdfimages", [str(source)], str(folder), {"format": "JPEG"}, print)
    assert len(list(folder.iterdir())) == 1


def test_cancel_preserves_output(tmp_path, photo):
    out = tmp_path / "out.png"
    out.write_bytes(b"keep")

    def cancel(value):
        if value >= 90:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        documents.run("convert", [photo], str(out), {}, cancel)
    assert out.read_bytes() == b"keep"
    assert len(list(tmp_path.iterdir())) == 2
    with pytest.raises(ValueError):
        documents.run("convert", [photo], photo, {}, print)


def test_cutout_needs_valid_model(tmp_path, photo):
    model = tmp_path / "model.onnx"
    out = tmp_path / "out.png"
    opts = {"model": str(model)}
    with pytest.raises(FileNotFoundError):
        documents.run("cutout", [photo], str(out), opts, print)
    model.write_bytes(b"invalid")
    with pytest.raises(ValueError):
        documents.run("cutout", [photo], str(out), opts, print)
    assert not out.exists()


def test_unapproved_overwrite_is_rejected(tmp_path, photo):
    dest = tmp_path / "old.png"
    dest.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        documents.run("convert", [photo], str(dest), {}, print)
    assert dest.read_bytes() == b"keep"


def test_pdf_access_serialized(tmp_path, photo, monkeypatch):
    original = pdfium.PdfDocument.new

    def checked(*args, **kwargs):
        assert documents.PDF_LOCK._is_owned()
        return original(*args, **kwargs)

    monkeypatch.setattr(pdfium.PdfDocument, "new", checked)
    documents.run("imgpdf", [photo], str(tmp_path / "test.pdf"), {}, print)


@pytest.mark.parametrize("url", ["http://release-assets.githubusercontent.com/a", "https://example.org/a"])
def test_reject_model_redirect(url):
    with pytest.raises(ValueError):
        documents.ModelRedirect().redirect_request(None, None, 302, "", {}, url)
