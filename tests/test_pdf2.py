import pytest
from PIL import Image

from studio import documents


@pytest.fixture
def inputs(tmp_path):
    result = []
    for name, color in (("z", "red"), ("a", "blue")):
        image = tmp_path / f"{name}.png"
        Image.new("RGB", (144, 72), color).save(image)
        target = image.with_suffix(".pdf")
        documents.run("imgpdf", [str(image)], str(target), {}, print)
        result.append(str(target))
    return result


def test_merge_keeps_order_and_renders_independent_thumbnails(inputs, tmp_path):
    target = tmp_path / "merged.pdf"
    log = []
    documents.run("merge", inputs, str(target), {}, log.append)
    assert log == sorted(log) and log[0] == 0 and log[-1] == 100
    from studio.pdf import open_pdf, render

    with open_pdf(target) as doc:
        assert len(doc) == 2
        previews = [render(page, 96) for page in doc]
    assert [image.size for image in previews] == [(96, 48)] * 2
    assert [image.getpixel((10, 10)) for image in previews] == [(255, 0, 0), (0, 0, 255)]


def test_merge_rejects_invalid_inputs_and_collisions(inputs, tmp_path):
    target = tmp_path / "existing.pdf"
    target.write_bytes(b"keep")
    with pytest.raises(ValueError):
        documents.run("merge", inputs[:1], str(target), {}, print)
    with pytest.raises(ValueError):
        documents.run("merge", inputs, inputs[1], {"overwrite": True}, print)
    with pytest.raises(FileExistsError):
        documents.run("merge", inputs, str(target), {}, print)
    assert target.read_bytes() == b"keep"


def test_merge_cancel_preserves_output(inputs, tmp_path):
    target = tmp_path / "existing.pdf"
    target.write_bytes(b"keep")

    def cancel(value):
        if value:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        documents.run("merge", inputs, str(target), {"overwrite": True}, cancel)
    assert target.read_bytes() == b"keep"


def test_merge_rejects_password_protected_input(inputs, tmp_path):
    from pypdf import PdfWriter

    locked = tmp_path / "locked.pdf"
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.encrypt("test")
    writer.write(locked)
    target = tmp_path / "merged.pdf"
    with pytest.raises(ValueError, match="Password"):
        documents.run("merge", [*inputs, str(locked)], str(target), {}, print)
    assert not target.exists()
