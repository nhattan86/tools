"""Release checks use the actual Windows launchers and installed wheel metadata."""

import runpy
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "packaging"
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows release")


def test_launchers_match_release(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    build = runpy.run_path(str(SCRIPTS / "build.py"))
    build["launchers"](tmp_path, "2.0.0")
    from studio.catalog import TOOLS

    expected = {*TOOLS, "Install", "Studio"}
    assert {p.stem for p in tmp_path.glob("*.exe")} == expected


def test_release_notices(tmp_path):
    notices = runpy.run_path(str(SCRIPTS / "notices.py"))
    notices["collect"](tmp_path)
    text = (tmp_path / "THIRD_PARTY_NOTICES.txt").read_text(encoding="utf-8")
    for item in ("pypdfium2", "PySide6", "shiboken6", "LGPL", "FFmpeg", "debug"):
        assert item in text
    names = {p.name for p in (tmp_path / "licenses").rglob("*")}
    assert {
        "LGPL-3.0.txt",
        "GPL-3.0.txt",
        "LGPL-2.1.txt",
        "pdfium.txt",
        "ThirdPartyNotices.txt",
        "LICENSE-3RD-PARTY.txt",
    } <= names
