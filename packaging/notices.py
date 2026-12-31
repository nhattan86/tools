"""Collect upstream notices from a clean, pinned Windows build environment."""

import re
import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEPENDENCIES = [
    "PySide6-Essentials",
    "shiboken6",
    "pypdf",
    "pypdfium2",
    "qrcode",
    "python-docx",
    "pillow",
    "numpy",
    "onnxruntime",
    "opencv-python-headless",
    "mss",
    "PyAudioWPatch",
    "tuf",
    "securesystemslib",
    "cryptography",
    "certifi",
    "pyinstaller",
    "cffi",
    "colorama",
    "flatbuffers",
    "lxml",
    "packaging",
    "protobuf",
    "pycparser",
    "typing-extensions",
    "urllib3",
    "setuptools",
]


def collect(folder: Path) -> None:
    for name in ("LICENSE", "NOTICE"):
        shutil.copyfile(ROOT / name, folder / name)
    licenses = folder / "licenses"
    shutil.copytree(
        HERE / "licenses", licenses, ignore=shutil.ignore_patterns("*.backup.*")
    )
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", licenses / "CPython.txt")
    text = (ROOT / "docs/third-party.md").read_text(encoding="utf-8")
    text += f"\n## Build inventory\n\n- https://github.com/python/cpython/tree/v{sys.version.split()[0]}\n"
    for project in DEPENDENCIES:
        dist = distribution(project)
        if (
            project
            in {
                "PySide6-Essentials",
                "shiboken6",
                "opencv-python-headless",
                "pypdfium2",
            }
            and dist.version not in text
        ):
            raise ValueError(f"Review source references for {project} {dist.version}")
        text += f"- https://pypi.org/project/{project}/{dist.version}/\n"
        dest = licenses / project
        for file in dist.files or ():
            if ".." in file.parts or ".backup." in file.name:
                continue
            if not re.search(
                r"license|copying|copyright|notice|/sboms/|pypdfium2_raw/version.json",
                str(file),
                re.IGNORECASE,
            ):
                continue
            if file.suffix.lower() not in (
                "",
                ".txt",
                ".md",
                ".ijg",
                ".json",
                ".apache",
                ".bsd",
            ):
                continue
            target = dest.joinpath(*file.parts[1:])
            target.parent.mkdir(exist_ok=True, parents=True)
            if target.exists() and target.read_bytes() != file.locate().read_bytes():
                target = dest / file
                target.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(file.locate(), target)
        if not dest.is_dir():
            raise ValueError(f"Missing notices for {project}")
    (folder / "THIRD_PARTY_NOTICES.txt").write_text(text, encoding="utf-8")
