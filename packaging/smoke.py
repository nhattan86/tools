"""Exercise a disposable per-user installation without touching the real Start menu."""

import msvcrt
import os
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = [
    "pdfimages",
    "imgpdf",
    "split",
    "compress",
    "convert",
    "blur",
    "cutout",
    "mask",
    "frames",
    "camera",
    "screen",
    "download",
    "password",
]


def verify(folder: Path, version: str) -> None:
    with tempfile.TemporaryDirectory(prefix="Studio test ") as temp:
        base = Path(temp)
        env = dict(
            os.environ,
            LOCALAPPDATA=temp,
            APPDATA=temp,
            PYINSTALLER_RESET_ENVIRONMENT="1",
        )
        home = base / "ToolsStudio"

        def check(path):
            subprocess.run(
                [path, "--smoke-test"], check=True, timeout=120, env=env, cwd=base
            )

        for name in ["ToolsStudio", "Studio", "Install", *TOOLS]:
            if not (folder / f"{name}.exe").is_file():
                raise FileNotFoundError(name)

        def reject_setup():
            result = subprocess.run(
                [folder / "Install.exe", "--smoke-test"],
                check=False,
                timeout=120,
                env=env,
                cwd=base,
            )
            if not result.returncode or (home / "current.txt").exists():
                raise RuntimeError("Installer isolation failed")

        env.pop("TOOLS_STUDIO_TEST_DIR", None)
        reject_setup()
        env["TOOLS_STUDIO_TEST_DIR"] = temp
        home.mkdir()
        with (home / "update.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            reject_setup()
        check(folder / "Install.exe")
        if (home / "current.txt").read_text().strip() != version:
            raise RuntimeError("Incorrect installed version")
        if len(list((base / "Menu").glob("*.lnk"))) != len(TOOLS) + 1:
            raise RuntimeError("Missing shortcut")
        check(home / "Studio.exe")
        check(home / "password.exe")
        print("Per-user setup, version pointer, shortcuts and launchers passed.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve(), sys.argv[2])
