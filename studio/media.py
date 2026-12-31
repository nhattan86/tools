"""Local video processing, capture and restricted public video downloads."""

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
from urllib.parse import urlsplit
from urllib.request import BaseHandler
from uuid import uuid4

import cv2
import imageio_ffmpeg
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
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-loglevel", "error",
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


class VideoRequestGuard(BaseHandler):
    """urllib processes these checks on every request, including redirects."""
    handler_order = 100
    domains = ("youtube.com", "youtu.be", "googlevideo.com", "ytimg.com",
               "youtubei.googleapis.com", "youtube-nocookie.com",
               "facebook.com", "fb.watch", "fbcdn.net", "fbsbx.com")

    def https_request(self, request):
        parts = urlsplit(request.full_url)
        host = parts.netloc.lower()
        if (parts.scheme != "https" or not re.fullmatch(r"[a-z0-9.-]+", host)
                or not any(host == d or host.endswith("." + d) for d in self.domains)):
            raise ValueError("Unexpected video download URL.")
        return request

    http_request = ftp_request = https_request


def _video_client(settings):
    from yt_dlp import YoutubeDL
    from yt_dlp.networking._urllib import UrllibRH

    class RestrictedRH(UrllibRH):
        _SUPPORTED_URL_SCHEMES = ("https",)

        def _create_instance(self, *args, **kwargs):
            opener = super()._create_instance(*args, **kwargs)
            opener.add_handler(VideoRequestGuard())
            return opener

    class RestrictedClient(YoutubeDL):
        def build_request_director(self, handlers, preferences=None):
            return super().build_request_director([RestrictedRH])

    return RestrictedClient(settings)


def _download(url, folder, opts, progress):
    parts = urlsplit(url)
    playlist = opts.get("playlist") is True
    hosts = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be",
             "facebook.com", "www.facebook.com", "m.facebook.com", "fb.watch"}
    if (parts.scheme != "https" or parts.netloc.lower() not in hosts or
            any(c.isspace() or c == chr(92) or ord(c) < 32 for c in url)):
        raise ValueError("Provide a YouTube or Facebook HTTPS link.")
    if not playlist and parts.path.rstrip("/").lower() == "/playlist":
        raise ValueError("Enable playlist download first.")

    def hook(state):
        total = state.get("total_bytes") or state.get("total_bytes_estimate")
        progress(min(99, int(100 * state.get("downloaded_bytes", 0) / total)) if total else 0)

    settings = {
        "paths": {"home": str(folder.resolve())},
        "outtmpl": "%(title).100s [%(id)s].%(ext)s",
        "restrictfilenames": True, "windowsfilenames": True, "overwrites": False,
        "continuedl": False, "noplaylist": not playlist,
        "playlist_items": None if playlist else "1",
        "allowed_extractors": ["Youtube.*", "Facebook.*"],
        "progress_hooks": [hook], "socket_timeout": 15,
        "quiet": True, "cachedir": False,
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        # Keep network I/O in the guarded client. FFmpeg only merges local files.
        "format": ("bestvideo[protocol=https][ext=mp4]+bestaudio[protocol=https][ext=m4a]"
                   "/best[protocol=https][ext=mp4]/best[protocol=https]"),
    }
    with _video_client(settings) as downloader:
        if downloader.download([url]):
            raise RuntimeError("Video download failed.")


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
    if tool in ("frames", "download"):
        output.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=output) as temp:
            folder = Path(temp)
            if tool == "download":
                _download(sources[0], folder, opts, progress)
            elif sources:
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
    elif tool in ("mask", "camera", "screen"):
        if sources and Path(sources[0]).resolve() == output.resolve():
            raise ValueError("Choose an output different from the source.")
        output.parent.mkdir(exist_ok=True, parents=True)
        with TemporaryDirectory(dir=output.parent) as temp:
            staged = Path(temp) / "result.mp4"
            if tool == "mask":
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
