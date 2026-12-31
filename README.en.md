<p align="center"><a href="README.md"><img src="docs/media/vi.svg" alt="Tiếng Việt" height="40"></a> <img src="docs/media/en-active.svg" alt="English" height="40"></p>

[![Tools Studio · Watch the 30-second demo](docs/media/cover.svg)](docs/media/demo.mp4)

<p align="center"><a href="docs/media/demo.mp4">Watch the demo</a></p>

# Tools Studio

Launch **Studio.exe** to browse 13 Windows utilities or open any one directly. For example, drop a document into **split.exe**, enter `4,1-2` and save. The new PDF contains pages 4, 1 and 2 in that order.

<p align="center"><img width="880" src="docs/media/pages.png" alt="Six PDF page previews with pages 1, 3, 4 and 5 selected"></p>

## Getting started

Version 0.1.0 is a preview for Windows 10 and 11 x64. This branch includes the source and demo. There is no signed public release yet.

**From a built ZIP** — Extract the entire archive into a new folder. Run `Install.exe` for per-user Start menu shortcuts or open an EXE directly. Keep `_internal` and the other files together.

**From source** — Use Python 3.11 x64 in PowerShell at the repository root.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launch.py
```

For one tool, append its filename without the extension, as in `launch.py split`. The original standalone scripts remain at the root for reference.

## Launcher guide

| Executable | Task |
| --- | --- |
| `pdfimages.exe` | Render selected pages at a chosen DPI as PNG or JPEG. Leave the range blank for all pages. |
| `imgpdf.exe` | Drag images into order and combine them into one PDF. |
| `split.exe` | Select thumbnails or enter page ranges. An empty selection exports all pages. |
| `compress.exe` | Optimize a PDF and compare sizes. Already optimized files may stay the same size. |
| `convert.exe` | Convert to PNG, JPEG, WebP, BMP or TIFF. |
| `blur.exe` | Draw multiple regions and apply blur or a solid color. |
| `cutout.exe` | Export a transparent PNG. The first use prompts for a 4.6 MB U²-Net model download. |
| `mask.exe` | Cover stationary areas throughout a video while retaining audio. |
| `frames.exe` | Save JPEGs at an interval in seconds from a video or webcam. |
| `camera.exe` | Choose a camera index and frame rate. Stop to finalize the MP4. |
| `screen.exe` | Select an area of the primary display or explicitly select the full display. Mic and system audio are optional. |
| `download.exe` | Save authorized YouTube or Facebook videos over HTTPS. Playlists are opt-in. |
| `password.exe` | Generate passwords with selected character groups. Clipboard history may retain copied values. |

<p align="center"><img width="49%" src="docs/media/studio.png" alt="Dark theme"> <img width="49%" src="docs/media/light.png" alt="Light theme"></p>

Select light, dark or system appearance and choose from 12 interface languages. Settings include transparency and motion controls. Some technical messages are in English.

## Privacy and limitations

Processing runs locally. Network features include the optional model download, video retrieval and release checks. Optional local download history records a domain and date. Use a solid fill for sensitive details and inspect every frame and the audio before sharing. Static regions do not follow moving objects.

Check Windows device permissions and the default audio device if recording fails. System sound requires WASAPI loopback. Sign-in challenges, service changes and streams available only through HLS/DASH may prevent downloads.

The updater rejects requests without a trusted root. This preview ships without a production root. See the [signed update guide in Vietnamese](docs/updates.md).

## Verify and build

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe launch.py --smoke-test
.\packaging\build.ps1
```

The build uses PyInstaller and the Windows .NET Framework C# compiler. It produces `dist/ToolsStudio-0.1.0-windows-x64.zip` and refuses to overwrite an earlier archive. Automated tests use generated fixtures and simulated devices. Check real devices and a clean Windows installation, review third-party licenses and sign the binaries before distribution.
