<p align="center"><a href="README.md"><img src="docs/media/vi.svg" alt="Tiếng Việt" height="40"></a> <img src="docs/media/en-active.svg" alt="English" height="40"></p>

[![Tools Studio · Watch the 30-second demo](docs/media/cover.svg)](docs/media/demo.mp4)

<p align="center"><a href="docs/media/demo.mp4">Watch the demo</a></p>

# Tools Studio 2.0

**24 Windows x64 utilities in one installation.** Open `Studio.exe` to search, or launch any tool directly. To send three PDFs as one attachment, open `merge.exe`, drop the documents into the window, drag them into order and select **Start**.

<p align="center"><img width="860" src="docs/media/pages.png" alt="Three PDFs in the merge queue"></p>

## Get started

**From a built ZIP** — Extract the full archive to a new folder. Run `Install.exe` to create per-user Start menu shortcuts, or run any launcher directly from the extracted directory. Keep `_internal` and its companion files together. Version 2.0 removes the online video downloader. The installer disables its former launcher and shortcut during upgrades.

**From source** — Use Python 3.11 x64 on Windows 10 or 11. Open PowerShell at the project root.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe launch.py
```

Append a tool name without the extension to run it directly, for example `.\.venv\Scripts\python.exe launch.py qr`. Earlier standalone scripts at the root are retained for reference.

### Optional dependencies

- **OCR** needs [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) with the `vie` and `eng` language data. Add it to PATH or set `TESSERACT_EXE` to the absolute path of `tesseract.exe`. Verify with `tesseract --list-langs`.
- **MP4 export** for compression, masking, webcam or screen recording needs [FFmpeg](https://ffmpeg.org/download.html) with libx264 and AAC. Add it to PATH or set `FFMPEG_EXE` to the absolute path of `ffmpeg.exe`. Check with `ffmpeg -version`.
- **Recording** requires the relevant device permissions. System sound needs WASAPI loopback. Obtain permission and any necessary consent before recording.

## Launcher guide

<p align="center"><img width="49%" src="docs/media/qr.png" alt="Create a QR code"> <img width="49%" src="docs/media/clean.png" alt="Remove image metadata"></p>

### PDF & OCR

| EXE | Task | How to use |
| --- | --- | --- |
| `merge.exe` | Merge PDFs | Add at least two PDFs, drag them into order and choose a new filename. |
| `split.exe` | Extract pages | Select thumbnails or type `4,1-2` to export pages 4, 1 and 2 in that order. Blank means all. |
| `pdfimages.exe` | PDF to images | Select pages, DPI and PNG or JPEG. |
| `imgpdf.exe` | Images to PDF | Drag the images into order before saving. |
| `compress.exe` | Compress PDF | Compare sizes after optimization. Already optimized files may stay the same size. |
| `ocr.exe` | OCR | Extract text from PDFs or photos into TXT. Choose Vietnamese, English or both. Requires Tesseract. |

### Images

| EXE | Task | How to use |
| --- | --- | --- |
| `imgcompress.exe` | Batch image compression | Choose JPEG quality. Transparent areas use a white background. |
| `clean.exe` | Strip image metadata | Write PNG copies without EXIF or GPS and preserve the originals. |
| `convert.exe` | Convert images | Choose PNG, JPEG, WebP, BMP or TIFF. |
| `blur.exe` | Mask images | Select multiple areas. Use a solid fill for full coverage. |
| `cutout.exe` | Remove background | Export a transparent PNG. First use asks to download a 4.6 MB U²-Net model. |
| `picker.exe` | Pick colors | Click a pixel in an image or use the color dialog to get HEX and RGB. |

### Video & capture

| EXE | Task | How to use |
| --- | --- | --- |
| `videocompress.exe` | Compress video | Set a size cap in MB. Increase it if the encoder cannot meet the target. |
| `mask.exe` | Mask video | Blur or fill fixed regions and retain audio. Masks do not track moving subjects. |
| `frames.exe` | Extract frames | Save JPEGs at a chosen interval from a file or webcam. |
| `camera.exe` | Record webcam | Choose a camera and frame rate. Stop to finalize the MP4. |
| `screen.exe` | Screen recorder | Select a region or the entire primary screen. Mic and system audio are separate options. |
| `capture.exe` | Screenshot | Capture the primary screen, type a caption and click to add numbered labels. Save as PNG. |

### Utilities

| EXE | Task | How to use |
| --- | --- | --- |
| `qr.exe` | QR Studio | Create text or Wi-Fi QR codes. Decode an image without opening a link. |
| `rename.exe` | Batch rename | Try `Photo_{n:03d}`. Review and confirm before renaming the original files. |
| `duplicates.exe` | Find duplicate files | Compare content with SHA-256. Results are read-only. |
| `docconvert.exe` | Document conversion | Extract text from TXT, Markdown, HTML or DOCX into TXT or DOCX. Complex formatting is not preserved. |
| `clipboard.exe` | Clipboard | Add up to 20 text snippets manually. Closing the window clears the in-memory list. |
| `password.exe` | Password generator | Choose length and character groups. System clipboard history may retain copied values. |

## Appearance and privacy

<p align="center"><img width="49%" src="docs/media/studio.png" alt="Dark theme"> <img width="49%" src="docs/media/light.png" alt="Light theme"></p>

Choose from 12 interface languages and light, dark or system appearance. Settings include motion and transparency controls. Some technical errors appear in English.

Files are processed locally. Background removal downloads a model with permission. This build has no production OTA trust root, so live updates remain disabled. See the [signed update guide in Vietnamese](docs/updates.md).

**Before sharing**, review visible text and audio. Removing EXIF does not hide details in the image itself. Anyone scanning a Wi-Fi QR code can read its credentials. Keep secrets out of clipboard lists.

## Verify and build

Install FFmpeg before running video tests. Build in a fresh Python environment to avoid packaging unrelated libraries. The installer uses the Windows .NET Framework C# compiler.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe launch.py --smoke-test
.\packaging\build.ps1
```

Output goes to `dist/ToolsStudio-2.0.0-windows-x64.zip`. The build tests installation in a temporary directory and refuses to overwrite an existing ZIP. Automated tests use generated fixtures and simulated devices.

## License

Original project code uses [Apache-2.0](LICENSE). See [NOTICE](NOTICE) and [third-party terms](docs/third-party.md). The Windows package is unsigned. Before public binary distribution, provide corresponding source access for LGPL components and check applicable codec rights.
