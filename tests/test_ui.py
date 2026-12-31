import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
from studio.ui import Window, TOOLS
from studio.words import LANGS, data

app = QApplication.instance() or QApplication([])


def test_languages():
    assert len(LANGS) == 12
    assert len(set(TOOLS)) == len(TOOLS) == 24
    assert set(TOOLS) <= set(data)
    for row in data.values():
        assert len(row) == 12 and all(row)


def test_windows(tmp_path):
    prefs = QSettings(str(tmp_path / "test.ini"), QSettings.IniFormat)
    prefs.setValue("auto", False)
    home = Window(None, prefs)
    home.show()
    for lang in range(12):
        home.language.setCurrentIndex(lang)
        home.theme.setCurrentIndex(lang % 3)
        app.processEvents()
        assert home.grab().width() >= 900
    for tool in TOOLS:
        w = Window(tool, prefs)
        w.show()
        app.processEvents()
        assert w.run_button.isEnabled()
        assert w.grab().width() > 600
        w.close()
    home.close()
