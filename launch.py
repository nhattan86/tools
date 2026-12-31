"""Start the desktop suite or an individual tool."""

import argparse
import multiprocessing
import sys


def main():
    from PySide6.QtWidgets import QApplication
    from studio.ui import Window, TOOLS

    parser = argparse.ArgumentParser()
    parser.add_argument("tool", nargs="?", choices=TOOLS)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
    app = QApplication([sys.argv[0]])
    if args.smoke_test:
        from PySide6.QtCore import QSettings, QTemporaryDir

        temp = QTemporaryDir()
        if not temp.isValid():
            return 1
        prefs = QSettings(temp.filePath("smoke.ini"), QSettings.IniFormat)
        prefs.setValue("motion", False)
        prefs.setValue("auto", False)
        window = Window(args.tool, prefs)
    else:
        window = Window(args.tool)
    if args.smoke_test:
        import studio.documents  # noqa: F401
        import studio.media  # noqa: F401
        import studio.updates  # noqa: F401
        import onnxruntime  # noqa: F401
        import yt_dlp  # noqa: F401
        import pyaudiowpatch  # noqa: F401
        import imageio_ffmpeg
        import subprocess

        subprocess.run(
            [imageio_ffmpeg.get_ffmpeg_exe(), "-version"],
            capture_output=True,
            check=True,
            creationflags=0x08000000,
        )
        window.grab()
        window.close()
        return 0
    window.show()
    return app.exec()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
