# Third-party software in Tools Studio for Windows 2.0.0

The Apache-2.0 grant in LICENSE applies to original Tools Studio code. Third-party
components retain their own terms. The portable archive and each installed
version include LICENSE, NOTICE, THIRD_PARTY_NOTICES.txt and licenses/. The
generated inventory at the end of the notices lists the exact Python packages
and source distribution pages for the build. Some wheel notices cover optional
components and build tools that do not ship as executables.

## Qt and Qt for Python

Tools Studio uses unmodified shared libraries from Qt 6.12.1, PySide6 Essentials
6.12.1 and shiboken6 6.12.1 under LGPL version 3. Copyright belongs to The Qt
Company Ltd. and the respective contributors. See licenses/LGPL-3.0.txt and
licenses/GPL-3.0.txt. Corresponding upstream sources and build files are available at

- https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtbase-everywhere-src-6.12.1.tar.xz
- https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtimageformats-everywhere-src-6.12.1.tar.xz
- https://download.qt.io/archive/qt/6.12/6.12.1/submodules/qtsvg-everywhere-src-6.12.1.tar.xz
- https://download.qt.io/archive/qt/6.12/6.12.1/submodules/
- https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz (PySide6 and Shiboken)

You may modify, replace and relink LGPL libraries and reverse-engineer the
application to debug those modifications. Close all Tools Studio processes.
Make a working copy of the extracted application or the installed version
under %LOCALAPPDATA%\ToolsStudio\versions. Replace the relevant DLLs, PYDs
and matching plugins within _internal (including PySide6 and shiboken6)
with ABI-compatible Windows x64 builds, preserving relative paths and names.
Run ToolsStudio.exe directly in that copy. Rebuild the application from the
project source with compatible wheels to change Python glue code. Keep your
copy separate because new releases install into new version directories.

## OpenCV video backend

OpenCV 5.1.0 uses an optional runtime-loaded FFmpeg DLL under LGPL version
2.1 or later. See licenses/LGPL-2.1.txt and the OpenCV third-party notices.
The same rights and replacement procedure apply to opencv_videoio_ffmpeg510_64.dll
under _internal. No standalone FFmpeg executable or Cisco OpenH264 binary is
supplied. The build uses OpenH264 headers and a runtime wrapper. The following
links identify the plugin sources, build scripts and included codecs.

- https://github.com/opencv/opencv-python/tree/95 (opencv-python-headless 5.1.0.95)
- https://github.com/opencv/opencv/blob/5.1.0/3rdparty/ffmpeg/ffmpeg.cmake
- https://github.com/opencv/opencv_3rdparty/tree/11bef4e1575a7f3c1577e726c1d7845ea02bce45/ffmpeg
- https://github.com/opencv/opencv/tree/f7ca3a382a311db3a14f956698bb2520bd2d96de
- https://github.com/FFmpeg/FFmpeg/tree/n9.0.2
- https://chromium.googlesource.com/webm/libvpx/+/refs/tags/v1.17.0/
- https://aomedia.googlesource.com/aom/+/refs/tags/v3.15.0/
- https://github.com/cisco/openh264/tree/v2.7.0

## PDF, audio, runtime and optional tools

PDFium is distributed via pypdfium2 5.16.1. The wheel's BUILD_LICENSES directory
contains PDFium and third-party data notices, including ICU and fonts where
applicable. The build metadata accompanies the notices.

- https://pdfium.googlesource.com/pdfium/+/5f9b5daac01fad24c0d6604d120922ce10a7b910/
- https://github.com/PortAudio/portaudio/tree/v19.7.0 (PortAudio family used by PyAudioWPatch)
- https://github.com/pyinstaller/pyinstaller/tree/v6.22.3 (bootloader with distribution exception)

Optional external programs, models and system components have separate terms.
Review the licenses of independently installed codecs and downloaded model
weights before redistributing them.

## Release preparation

The generated archive contains notices and upstream links. It does not host
the corresponding source archives. Before public distribution, verify source
availability and arrange durable, equivalent access to the matching sources,
patches and build instructions alongside the binary release. Recheck plugin
versions, third-party attributions and applicable codec rights when dependencies
change. This build performs no legal review or code signing.
