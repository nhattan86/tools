"""UI checks using mock inputs, without reading a real clipboard or display."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtCore import QSettings
from PySide6.QtGui import QPixmap, QColor
from studio.ui import Window
from studio.panels import mark_image
import time

app = QApplication.instance() or QApplication([])


def window(tool, tmp_path):
    prefs = QSettings(str(tmp_path / "panel.ini"), QSettings.IniFormat)
    prefs.setValue("auto", False)
    prefs.setValue("motion", False)
    prefs.setValue("lang", 1)
    return Window(tool, prefs)


def test_mark():
    pix = QPixmap(500, 300)
    pix.fill(QColor("white"))
    out = mark_image(pix, [(0.5, 0.5, "Label")])
    assert out.toImage() != pix.toImage()


def test_clip_is_manual(tmp_path, monkeypatch):
    calls = []

    class Clipboard:
        def text(self):
            calls.append(1)
            return "sample text"

    monkeypatch.setattr(QApplication, "clipboard", lambda: Clipboard())
    w = window("clipboard", tmp_path)
    assert not calls
    w.run_button.click()
    assert calls == [1]
    assert w.panel.items.count() == 1
    w.language.setCurrentIndex(0)
    assert w.panel.items.count() == 1
    w.close()
    assert w.panel.items.count() == 0


def test_qr_ui(tmp_path, monkeypatch):
    w = window("qr", tmp_path)
    target = tmp_path / "code.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    errors = []
    w.problem = errors.append
    w.panel.text.setText("sample text")
    w.run_button.click()
    end = time.monotonic() + 15
    while w.busy() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)
    assert not w.busy()
    assert not errors and target.exists()
    w.close()


def test_picker_samples_input(tmp_path):
    w = window("picker", tmp_path)
    w.panel.original = QPixmap(120, 100)
    w.panel.original.fill(QColor("#1122cc"))
    w.panel.sample(0.3, 0.4)
    assert w.panel.swatch.text() == "#1122CC"
    w.close()


def test_capture_denied_never_reads_screen(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    w = window("capture", tmp_path)
    calls = []
    monkeypatch.setattr(QMessageBox, "question", lambda *_: QMessageBox.No)
    monkeypatch.setattr(w.panel, "snapshot", lambda: calls.append(True))
    w.run_button.click()
    assert not calls and w.panel.original.isNull()
    w.close()


def test_merge_from_window(tmp_path, monkeypatch):
    from pypdf import PdfWriter, PdfReader

    paths = []
    for width in (410, 540):
        path = tmp_path / f"Trang {width}.pdf"
        pdf = PdfWriter()
        pdf.add_blank_page(width, 600)
        pdf.write(path)
        paths.append(str(path))
    target = tmp_path / "Đã ghép.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *_: (str(target), ""))
    w = window("merge", tmp_path)
    errors = []
    w.problem = errors.append
    w.panel.load(paths[::-1])
    w.language.setCurrentIndex(11)
    assert w.panel.paths() == paths[::-1]
    w.run_button.click()
    end = time.monotonic() + 20
    while w.busy() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)
    assert not errors and target.is_file()
    assert [p.mediabox.width for p in PdfReader(target).pages] == [540, 410]
    w.close()


def test_menu_is_documented():
    from pathlib import Path
    from studio.catalog import TOOLS
    import re

    root = Path(__file__).resolve().parents[1]
    for filename, target in [
        ("README.md", "README.en.md"),
        ("README.en.md", "README.md"),
    ]:
        guide = (root / filename).read_text(encoding="utf8")
        assert f'href="{target}"' in guide.splitlines()[0]
        assert sorted(re.findall(r"^\| `([a-z]+)\.exe`", guide, re.M)) == sorted(TOOLS)
        for src in re.findall(r'src="([^"]+)"', guide):
            assert (root / src).is_file()
