import subprocess
import threading

import cv2
from studio.media import ffmpeg
import numpy as np
import pytest


@pytest.fixture
def clip(tmp_path):
    source = tmp_path / "input.mp4"
    subprocess.run([
        ffmpeg(), "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc2=s=160x120:r=10:d=1",
        "-f", "lavfi", "-i", "anullsrc=d=1", "-metadata", "title=PrivateMetadata", str(source),
    ], check=True)
    return str(source)


def first_frame(path):
    reader = cv2.VideoCapture(str(path))
    try:
        ok, frame = reader.read()
        assert ok
        return frame
    finally:
        reader.release()


@pytest.mark.parametrize("color", ["#ff0000", ""])
def test_masks_inside_rectangle_and_retains_audio(clip, tmp_path, color):
    from studio.media import run
    target = tmp_path / "out.mp4"
    values = []
    run("mask", [clip], str(target), {
        "regions": [(0, 0, 0.5, 1)], "color": color,
    }, values.append)
    original = first_frame(clip)
    result = first_frame(target)
    if color:
        assert result[40, 40, 2] > 240 and result[40, 40, 1] < 10
    else:
        assert result[:, :75].std() < original[:, :75].std()
    assert cv2.absdiff(original[:, 90:], result[:, 90:]).mean() < 8
    subprocess.run([ffmpeg(), "-loglevel", "error",
                    "-i", str(target), "-map", "0:a", "-f", "null", "-"], check=True)
    assert values[-1] == 100
    assert b"PrivateMetadata" not in target.read_bytes()


def test_overwrite_requires_approval(clip, tmp_path):
    from studio.media import run
    path = tmp_path / "existing.mp4"
    path.write_bytes(b"private")
    options = {"regions": [(0, 0, 1, 1)]}
    with pytest.raises(FileExistsError):
        run("mask", [clip], str(path), options, print)
    assert path.read_bytes() == b"private"
    run("mask", [clip], str(path), {**options, "overwrite": True}, print)
    assert first_frame(path).size > 0


def test_cancel_mid_capture_removes_only_staged_images(tmp_path, monkeypatch):
    from studio import media
    old = tmp_path / "old.jpg"
    old.write_bytes(b"keep")
    frames = iter([np.zeros((64, 64, 3), np.uint8)])
    monkeypatch.setattr(media, "_live_source", lambda *args: lambda: next(frames))
    with pytest.raises(StopIteration):
        media.run("frames", [], str(tmp_path), {"interval": 0.001, "stop": threading.Event()}, print)
    assert list(tmp_path.iterdir()) == [old]
    assert old.read_bytes() == b"keep"


def test_extract_intervals_without_replacing_existing_images(clip, tmp_path):
    from studio.media import run
    for _ in range(2):
        run("frames", [clip], str(tmp_path), {"interval": 0.25}, lambda _: None)
    assert len(list(tmp_path.glob("*.jpg"))) == 8


def test_cancel_preserves_old_file(clip, tmp_path):
    from studio.media import run
    output = tmp_path / "existing.mp4"
    output.write_bytes(b"original")

    def cancel(_):
        raise InterruptedError

    with pytest.raises(InterruptedError):
        run("mask", [clip], str(output), {"regions": [(0, 0, 1, 1)]}, cancel)
    assert output.read_bytes() == b"original"


@pytest.mark.parametrize("tool", ["camera", "screen", "frames"])
def test_record_generated_frames_only(monkeypatch, tmp_path, tool):
    from studio import media
    stop = threading.Event()

    def fake_source(*args):
        def capture():
            stop.set()
            return np.full((121, 161, 3), 128, np.uint8)
        return capture

    monkeypatch.setattr(media, "_live_source", fake_source)
    target = tmp_path if tool == "frames" else tmp_path / "record.mp4"
    media.run(tool, [], str(target), {"stop": stop}, lambda _: None)
    if tool == "frames":
        target = next(tmp_path.glob("*.jpg"))
    assert first_frame(target).mean() == pytest.approx(128, abs=5)


def test_size_limited_video(clip, tmp_path):
    from studio.media import run
    out = tmp_path / "short.mp4"
    run("videocompress", [clip], str(out), {"mb": 1}, lambda _: None)
    assert out.stat().st_size <= 1_000_000
    assert first_frame(out).size > 0
    assert b"PrivateMetadata" not in out.read_bytes()
    with pytest.raises(ValueError):
        run("videocompress", [clip], str(out), {"mb": 0}, lambda _: None)
