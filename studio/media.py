"""Local capture, video editing and size-limited compression."""

import math
import os
import re
import subprocess
import time
import wave
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from uuid import uuid4

import cv2
import numpy as np


def _rect(region, width, height):
    x, y, w, h = map(float, region)
    if not (x >= 0 and y >= 0 and w > 0 and h > 0 and
            x + w <= 1.000001 and y + h <= 1.000001):
        raise ValueError("Select a region inside the image.")
    left, top = int(x * width), int(y * height)
    right = min(width, math.ceil((x + w) * width))
    bottom = min(height, math.ceil((y + h) * height))
    return left, top, right - left, bottom - top


def _encode(args, output, progress, frames=0):
    cmd = [ffmpeg(), "-nostdin", "-loglevel", "error",
           "-progress", "pipe:1", *args, "-movflags", "+faststart", str(output)]
    with (output.parent / "encode.log").open("w+b") as log:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=log,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
            try:
                for line in proc.stdout:
                    if line.startswith(b"frame="):
                        count = int(line.split(b"=")[1])
                        progress(min(99, int(count * 100 / frames)) if frames else 95)
                if proc.wait():
                    log.seek(0)
                    raise RuntimeError(log.read().decode(errors="replace")[-800:])
            finally:
                if proc.poll() is None:
                    proc.kill()


def _open_video(stack, source):
    video = cv2.VideoCapture(source)
    stack.callback(video.release)
    if not video.isOpened():
        raise ValueError("Cannot open video or camera.")
    return video


def _mask(source, output, opts, progress):
    regions = opts.get("regions")
    if not regions:
        raise ValueError("Select at least one region.")
    color = opts.get("color")
    if color and not re.fullmatch("#[a-fA-F0-9]{6}", color):
        raise ValueError("Choose a valid color.")
    with ExitStack() as stack:
        video = _open_video(stack, source)
        width = int(video.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(video.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frames = video.get(cv2.CAP_PROP_FRAME_COUNT)
    filters = ["[0:v:0]format=yuv444p[v0]"]
    for i, region in enumerate(regions):
        x, y, w, h = _rect(region, width, height)
        if color:
            filters.append(f"[v{i}]drawbox={x}:{y}:{w}:{h}:0x{color[1:]}:fill[v{i+1}]")
        else:
            filters.extend([
                f"[v{i}]split[base{i}][src{i}]",
                f"[src{i}]crop={w}:{h}:{x}:{y},gblur=sigma=18[blur{i}]",
                f"[base{i}][blur{i}]overlay={x}:{y}:format=yuv444[v{i+1}]",
            ])
    filters.append(f"[v{len(regions)}]pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p[out]")
    _encode(["-i", source, "-filter_complex", ";".join(filters), "-map", "[out]",
             "-map", "0:a?", "-map_metadata", "-1", "-map_chapters", "-1",
             "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac"],
            output, progress, frames)


def _live_source(stack, tool, opts):
    if tool == "screen":
        import mss

        if not opts.get("regions"):
            raise ValueError("Select a recording region first.")
        screen = stack.enter_context(mss.MSS())
        monitor = screen.primary_monitor
        region = opts["regions"][0]
        x, y, w, h = _rect(region, monitor["width"], monitor["height"])
        area = dict(left=monitor["left"] + x, top=monitor["top"] + y, width=w, height=h)
        return lambda: cv2.cvtColor(np.asarray(screen.grab(area)), cv2.COLOR_BGRA2BGR)
    camera = _open_video(stack, int(opts.get("device", 0)))

    def capture():
        ok, frame = camera.read()
        if not ok:
            raise RuntimeError("Camera stopped supplying frames.")
        return frame

    return capture


def _save_frame(folder, prefix, number, frame):
    ok, encoded = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        raise RuntimeError("Unable to encode frame.")
    with (folder / f"{prefix}_{number:06d}.jpg").open("xb") as stream:
        stream.write(encoded)


def _frames(source, folder, interval, progress):
    with ExitStack() as stack:
        video = _open_video(stack, source)
        fps = video.get(cv2.CAP_PROP_FPS)
        total = video.get(cv2.CAP_PROP_FRAME_COUNT)
        if not fps > 0:
            raise ValueError("Missing video frame rate.")
        prefix = uuid4().hex[:10]
        index = saved = 0
        next_time = 0
        while video.grab():
            if index % 10 == 0:
                progress(min(99, int(index * 100 / max(total, 1))))
            stamp = video.get(cv2.CAP_PROP_POS_MSEC) / 1000 or index / fps
            if stamp + 1e-6 >= next_time:
                ok, frame = video.retrieve()
                if not ok:
                    raise RuntimeError("Cannot decode video frame.")
                _save_frame(folder, prefix, saved, frame)
                saved += 1
                next_time = (math.floor((stamp + 1e-6) / interval) + 1) * interval
            index += 1
        if not saved:
            raise ValueError("Video has no readable frames.")


def _audio(stack, folder, opts, pause):
    import pyaudiowpatch as pa

    engine = stack.enter_context(pa.PyAudio())
    paths = []
    for key in ("mic", "system"):
        if not opts.get(key):
            continue
        device = (engine.get_default_input_device_info() if key == "mic"
                  else engine.get_default_wasapi_loopback())
        path = folder / f"{key}.wav"
        paths.append(path)
        track = stack.enter_context(wave.open(str(path), "wb"))
        rate = int(device["defaultSampleRate"])
        channels = min(2, int(device["maxInputChannels"]))
        track.setparams((channels, 2, rate, 0, "NONE", "not compressed"))

        def write(data, count, timing, status, sink=track):
            if not pause.is_set():
                sink.writeframesraw(data)
            return None, pa.paContinue

        stream = engine.open(input=True, input_device_index=device["index"],
                             channels=channels, format=pa.paInt16, rate=rate,
                             frames_per_buffer=1024, stream_callback=write)
        stack.callback(stream.close)
    return paths


def _record(tool, output, opts, progress, interval):
    pause = opts.get("pause") or Event()
    stop = opts["stop"]
    fps = float(opts.get("fps", 25))
    if not 1 <= fps <= 120:
        raise ValueError("Choose a frame rate from 1 to 120.")
    images = tool == "frames"
    prefix = uuid4().hex[:10]
    count = 0
    raw = output.parent / "video.mp4"
    with ExitStack() as stack:
        capture = _live_source(stack, tool, opts)
        tracks = []
        start = time.monotonic()
        while not stop.is_set():
            progress(0)
            if pause.is_set():
                before = time.monotonic()
                stop.wait(0.05)
                start += time.monotonic() - before
                continue
            due = start + (count * interval if images else count / fps)
            delay = due - time.monotonic()
            if delay > 0:
                stop.wait(min(0.1, delay))
                continue
            frame = capture()
            if images:
                _save_frame(output, prefix, count, frame)
                count += 1
                continue
            if not count:
                height, width = (d - d % 2 for d in frame.shape[:2])
                writer = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"mp4v"),
                                         fps, (width, height))
                stack.callback(writer.release)
                if not writer.isOpened():
                    raise RuntimeError("Unable to create recording.")
                if opts.get("mic") or opts.get("system"):
                    tracks = _audio(stack, output.parent, opts, pause)
                start = time.monotonic()
            target = int((time.monotonic() - start) * fps) + 1
            while count < target:
                writer.write(frame[:height, :width])
                count += 1
    if not count:
        raise ValueError("No frames captured.")
    if images:
        return
    args = ["-i", str(raw)]
    for path in tracks:
        args.extend(["-i", str(path)])
    if len(tracks) == 2:
        args.extend(["-filter_complex", "[1:a][2:a]amix=inputs=2[a]", "-map", "0:v",
                     "-map", "[a]"])
    _encode([*args, "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac"],
            output, progress)


def ffmpeg():
    """Resolve an external installation, never a program beside an input file."""
    custom = os.environ.get("FFMPEG_EXE")
    if custom:
        if Path(custom).is_absolute() and Path(custom).is_file():
            return custom
        raise FileNotFoundError("FFMPEG_EXE must point to an installed FFmpeg executable.")
    for directory in os.get_exec_path():
        if not Path(directory).is_absolute():
            continue
        exe = Path(directory) / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
        if exe.is_file() and os.access(exe, os.X_OK):
            return str(exe)
    raise FileNotFoundError("Install FFmpeg and add it to PATH, or set FFMPEG_EXE.")


def _compress_video(source, output, opts, progress):
    limit = int(float(opts["mb"]) * 1_000_000)
    with ExitStack() as stack:
        video = _open_video(stack, source)
        fps = video.get(cv2.CAP_PROP_FPS)
        frames = video.get(cv2.CAP_PROP_FRAME_COUNT)
    if not (fps > 0 and frames > 0 and limit > 0):
        raise ValueError("Invalid duration or size limit.")
    duration = frames / fps
    # Budget for audio and container overhead. Verify the actual file before publishing.
    bitrate = min(30_000_000, int(limit * 7.55 / duration) - 100_000)
    for attempt in range(3):
        if bitrate < 32000:
            break
        candidate = output.with_name(f"encode-{attempt}.mp4")
        args = ["-i", source, "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1",
                "-map_chapters", "-1", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
                "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-maxrate", str(bitrate),
                "-bufsize", str(bitrate), "-c:a", "aac", "-b:a", "96k"]
        _encode(args, candidate, progress, frames)
        actual = candidate.stat().st_size
        if actual <= limit:
            candidate.replace(output)
            return
        bitrate = int(bitrate * .8 * limit / actual)
    raise ValueError("Cannot fit this video within the limit. Choose a larger size.")


def _publish_new(path, target):
    if os.name == "nt":
        path.rename(target)
    else:
        target.hardlink_to(path)


def run(tool, sources, dest, opts, progress):
    output = Path(dest)
    progress(0)
    interval = float(opts.get("interval", 1)) if tool == "frames" else 1
    if not math.isfinite(interval) or interval <= 0:
        raise ValueError("Choose a positive interval.")
    if tool == "frames":
        output.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=output) as temp:
            folder = Path(temp)
            if sources:
                _frames(sources[0], folder, interval, progress)
            else:
                _record(tool, folder, opts, progress, interval)
            progress(99)
            files = list(folder.iterdir())
            for path in files:
                if (output / path.name).exists():
                    raise FileExistsError(path.name)
            for path in files:
                _publish_new(path, output / path.name)
    elif tool in ("mask", "camera", "screen", "videocompress"):
        if sources and Path(sources[0]).resolve() == output.resolve():
            raise ValueError("Choose an output different from the source.")
        output.parent.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / "result.mp4"
            if tool == "videocompress":
                _compress_video(sources[0], staged, opts, progress)
            elif tool == "mask":
                _mask(sources[0], staged, opts, progress)
            else:
                _record(tool, staged, opts, progress, interval)
            progress(99)
            if opts.get("overwrite") is True:
                staged.replace(output)
            else:
                _publish_new(staged, output)
    else:
        raise ValueError("Unsupported video tool.")
    progress(100)
    return str(output)
