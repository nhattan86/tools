"""Exercise the desktop workflow using generated files, with no live devices."""
import os
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from PySide6.QtCore import QSettings, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog

from studio.ui import Window

app = QApplication.instance() or QApplication([])


@pytest.fixture
def desktop(tmp_path):
    prefs = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    prefs.setValue("auto", False)
    prefs.setValue("motion", False)
    prefs.setValue("lang", 1)
    windows = []
    errors = []

    def open_window(tool=None):
        window = Window(tool, prefs)
        window.setAttribute(Qt.WA_DontShowOnScreen)
        window.problem = errors.append
        window.show()
        app.processEvents()
        windows.append(window)
        return window

    yield open_window
    for window in windows:
        window.close()
    assert not errors


def run_to(window, target, monkeypatch):
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    window.run_button.click()
    deadline = time.monotonic() + 20
    while window.busy() and time.monotonic() < deadline:
        QTest.qWait(15)
    assert not window.busy()
    assert target.is_file()
    assert window.run_button.isEnabled()


def test_hub_and_password(desktop):
    home = desktop()
    home.search.setText("khẩu")
    assert sum(b.isVisible() for b in home.tiles) == 1
    home.tiles[-1].click()
    child = home.children_open[-1]
    child.run_button.click()
    assert len(child.secret.text()) == 24
    assert child.secret.text() not in Path(home.prefs.fileName()).read_text(encoding="utf8") if Path(home.prefs.fileName()).exists() else True
    child.close()


def test_split_ui(desktop, tmp_path, monkeypatch):
    source = tmp_path / "Tài liệu.pdf"
    doc = PdfWriter()
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    for n in range(4):
        page = doc.add_blank_page(width=400, height=500)
        page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F1"): font})
        content = DecodedStreamObject()
        content.set_data(f"BT /F1 12 Tf 40 450 Td ({n + 1}) Tj ET".encode())
        page.replace_contents(content)
    doc.write(source)
    original = source.read_bytes()
    window = desktop("split")
    window.load([str(source)])
    QTest.qWait(100)
    assert not window.list.item(1).icon().isNull()
    QTest.keyClicks(window.pages, "4,1-2")
    assert len(window.list.selectedItems()) == 3
    target = tmp_path / "Kết quả.pdf"
    run_to(window, target, monkeypatch)
    assert [page.extract_text().strip() for page in PdfReader(target).pages] == ["4", "1", "2"]
    assert source.read_bytes() == original


def test_region_ui(desktop, tmp_path, monkeypatch):
    source = tmp_path / "Ảnh màu.png"
    Image.new("RGB", (300, 200), "white").save(source)
    window = desktop("blur")
    window.load([str(source)])
    QTest.qWait(50)
    window.color = "#ff0000"
    canvas = window.canvas
    rect = canvas.rect_image
    start = rect.center().toPoint()
    end = (rect.center() + (rect.bottomRight() - rect.center()) * .6).toPoint()
    QTest.mousePress(canvas, Qt.LeftButton, pos=start)
    QTest.mouseRelease(canvas, Qt.LeftButton, pos=end)
    assert len(canvas.regions) == 1
    target = tmp_path / "Đã che.png"
    run_to(window, target, monkeypatch)
    with Image.open(target) as result:
        assert result.getpixel((180, 130))[:3] == (255, 0, 0)
        assert result.getpixel((10, 10))[:3] == (255, 255, 255)


def test_language_keeps_editor(desktop):
    window = desktop("screen")
    window.canvas.regions = [(.2, .3, .4, .5)]
    window.fields["fps"].setValue(18)
    window.language.setCurrentIndex(0)
    assert window.canvas.regions == [(.2, .3, .4, .5)]
    assert window.fields["fps"].value() == 18


def test_screen_requires_selection(desktop, monkeypatch):
    window = desktop("screen")
    called = []
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: called.append(1) or ("", ""))
    errors = []
    window.problem = errors.append
    window.execute()
    assert not called and errors
