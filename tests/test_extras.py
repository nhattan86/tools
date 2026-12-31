import subprocess

import pytest
from PIL import Image

from studio import extras


def test_photo_batch(tmp_path):
    photo = tmp_path / "source.png"
    img = Image.new("RGBA", (8, 5), (1, 2, 3, 0))
    tags = Image.Exif()
    tags[270] = "private"
    tags[274] = 6
    img.save(photo, exif=tags)
    original = photo.read_bytes()
    for tool in ("clean", "imgcompress"):
        dest = tmp_path / tool
        extras.run(tool, [str(photo)], str(dest), {"quality": 75}, int)
        result, = dest.iterdir()
        with Image.open(result) as output:
            assert output.size == (5, 8)
            assert not output.getexif()
            if tool == "clean":
                assert output.getpixel((0, 0)) == (1, 2, 3, 0)
            else:
                assert output.format == "JPEG"
                assert output.getpixel((0, 0)) == (255, 255, 255)
        with pytest.raises(FileExistsError):
            extras.run(tool, [str(photo)], str(dest), {}, int)
    assert photo.read_bytes() == original


@pytest.mark.parametrize("options,expected", [
    ({"text": "hello"}, "hello"),
    ({"ssid": "test;net", "password": "a:b"}, r"WIFI:T:WPA;S:test\;net;P:a\:b;;"),
])
def test_qr_roundtrip(tmp_path, options, expected):
    image = str(tmp_path / "code.png")
    extras.run("qr", [], image, options, int)
    assert extras.run("qr", [image], "", {}, int) == expected


def test_rename_transaction(tmp_path):
    files = [tmp_path / name for name in ("one.TXT", "two.jpg")]
    for path in files:
        path.write_text(path.name)
    opts = {"pattern": "photo_{n:03d}"}
    plan = extras.rename_plan(files, opts["pattern"])
    assert [dst.name for _, dst in plan] == ["photo_001.TXT", "photo_002.jpg"]
    with pytest.raises(ValueError):
        extras.run("rename", files, "", opts, int)
    opts["confirmed"] = True

    def cancel(percent):
        if percent >= 50:
            raise InterruptedError

    with pytest.raises(InterruptedError):
        extras.run("rename", files, "", opts, cancel)
    assert all(path.read_text() == path.name for path in files)
    extras.run("rename", files, "", opts, int)
    assert all(dst.read_text() == src.name for src, dst in plan)


@pytest.mark.parametrize("pattern", ["../x{n}", "{n.real}", "CON", "{n:099999999d}", "a:b"])
def test_invalid_name(tmp_path, pattern):
    source = tmp_path / "a.txt"
    source.touch()
    with pytest.raises(ValueError):
        extras.rename_plan([source], pattern)


def test_rename_collision(tmp_path):
    source = tmp_path / "a.txt"
    source.touch()
    (tmp_path / "file1.txt").write_text("original")
    with pytest.raises(FileExistsError):
        extras.rename_plan([source], "file{n}")


def test_duplicates(tmp_path):
    (tmp_path / "sub").mkdir()
    files = [tmp_path / "one", tmp_path / "sub/two", tmp_path / "three"]
    for path, data in zip(files, ("ab", "ab", "cd")):
        path.write_text(data)
    report = extras.run("duplicates", [tmp_path], "", {}, int)
    assert all(str(p) in report for p in files[:2])
    assert "three" not in report
    assert all(p.exists() for p in files)


@pytest.mark.parametrize("suffix", [".html", ".md", ".txt"])
def test_convert_roundtrip(tmp_path, suffix):
    source = tmp_path / ("source" + suffix)
    doc = tmp_path / "result.docx"
    out = tmp_path / "result.txt"
    content = "Đọc thử"
    if suffix == ".html":
        content = '<script>secret</script><img src="https://example.invalid/"><p>Đọc thử</p>'
    source.write_text(content, encoding="utf-8")
    extras.run("docconvert", [source], doc, {}, int)
    extras.run("docconvert", [doc], out, {}, int)
    assert out.read_text(encoding="utf-8").strip() == "Đọc thử"
    with pytest.raises(FileExistsError):
        extras.run("docconvert", [source], out, {}, int)


def test_ocr_pages(tmp_path, monkeypatch):
    picture = Image.new("RGB", (40, 40), "white")
    picture.save(tmp_path / "a.pdf", save_all=True, append_images=[picture])
    picture.save(tmp_path / "b.png")
    out = tmp_path / "ocr.txt"

    real_run = subprocess.run

    def simulate(command, **kwargs):
        if command[0] != "test.exe":
            return real_run(command, **kwargs)
        assert command[-2:] == ["-l", "vie+eng"]
        with Image.open(command[1]) as raster:
            assert raster.format == "PNG"
        return subprocess.CompletedProcess(command, 0, b"hello\n", b"")

    monkeypatch.setattr(subprocess, "run", simulate)
    opts = {"lang": "vie+eng", "TESSERACT_EXE": "test.exe"}
    extras.run("ocr", [tmp_path / "a.pdf", tmp_path / "b.png"], out, opts, int)
    assert out.read_text().count("hello") == 3
