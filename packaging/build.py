"""Build, verify, and archive the Windows desktop release."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from notices import collect
from smoke import TOOLS, verify

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
CSC = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def freeze(work: Path) -> Path:
    args = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onedir",
        "--windowed",
        "--noupx",
        "--log-level",
        "WARN",
        "--name",
        "ToolsStudio",
        "--specpath",
        str(work),
        "--workpath",
        str(work / "analysis"),
        "--distpath",
        str(work / "output"),
        "--collect-data",
        "docx",
        "--collect-all",
        "pypdfium2_raw",
        "--collect-binaries",
        "onnxruntime",
        "--copy-metadata",
        "tuf",
        "--copy-metadata",
        "securesystemslib",
        "--hidden-import",
        "qrcode.image.pil",
        "--hidden-import",
        "cryptography.hazmat.primitives.asymmetric.ed25519",
    ]
    for module in (
        "imageio_ffmpeg",
        "yt_dlp",
        "pymupdf",
        "fitz",
        "rembg",
        "scipy",
        "skimage",
        "numba",
        "matplotlib",
        "pandas",
        "pytest",
        "tkinter",
        "IPython",
        "torch",
        "tensorflow",
    ):
        args.extend(["--exclude-module", module])
    trust = ROOT / "studio/root.json"
    if trust.is_file():
        args.extend(["--add-data", f"{trust};studio"])
    subprocess.run([*args, str(ROOT / "launch.py")], cwd=ROOT, check=True)
    return work / "output/ToolsStudio"


def launchers(folder: Path, version: str) -> None:
    exe = folder / "Studio.exe"
    subprocess.run(
        [
            str(CSC),
            "/nologo",
            "/target:winexe",
            "/optimize+",
            "/debug-",
            f"/out:{exe}",
            str(HERE / "Launcher.cs"),
        ],
        check=True,
    )
    for name in ["Install", *TOOLS]:
        shutil.copyfile(exe, folder / f"{name}.exe")
    (folder / "version.txt").write_text(version, encoding="ascii")


def main() -> None:
    text = (ROOT / "studio/updates.py").read_text(encoding="utf-8")
    version = re.search(r'^CURRENT = "(\d+\.\d+\.\d+)"$', text, re.MULTILINE)[1]
    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)
    dest = DIST / f"ToolsStudio-{version}-windows-x64.zip"
    if dest.exists():
        raise FileExistsError(
            f"Move the existing archive before rebuilding: {dest.name}"
        )
    if not (ROOT / "launch.py").exists():
        raise FileNotFoundError("launch.py")
    with tempfile.TemporaryDirectory(dir=BUILD) as temp:
        work = Path(temp)
        folder = freeze(work)
        launchers(folder, version)
        collect(folder)
        verify(folder, version)
        archive = work / dest.name
        with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=3) as bundle:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    bundle.write(path, path.relative_to(folder).as_posix())
        archive.rename(dest)
        print(f"Built {dest.name} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
