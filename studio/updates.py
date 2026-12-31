"""Signed whole-suite updates. Call check and install from a worker thread."""
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from tuf.api.exceptions import DownloadHTTPError
from tuf.ngclient import Updater
from tuf.ngclient.fetcher import FetcherInterface

BASE = "https://github.com/nhattan86/tools/releases/latest/download/"
ROOT = Path(__file__).with_name("root.json")
CURRENT = "0.1.0"
MAX_SIZE = 2 * 1024**3


class UpdateError(RuntimeError):
    """The update could not be safely applied."""


@dataclass(frozen=True)
class Release:
    version: str
    size: int
    notes: str
    sha256: str


def validate_url(url):
    parsed = urlsplit(url)
    if parsed.scheme == "https":
        if parsed.netloc == "release-assets.githubusercontent.com":
            return
        if parsed.netloc == "github.com" and re.fullmatch(
            r"/nhattan86/tools/releases/(?:latest/download|download/v?[0-9]+\.[0-9]+\.[0-9]+)/[a-zA-Z0-9_.-]+",
            parsed.path,
        ) and not parsed.path.endswith(("/.", "/..")):
            return
    raise UpdateError("Unapproved release URL")


class ReleaseRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class ReleaseFetcher(FetcherInterface):
    def _fetch(self, url):
        validate_url(url)
        try:
            response = build_opener(ReleaseRedirect()).open(
                Request(url, headers={"User-Agent": "ToolsStudio"}), timeout=20
            )
        except HTTPError as exc:
            exc.close()
            raise DownloadHTTPError("Release unavailable", exc.code) from exc
        return self._chunks(response)

    @staticmethod
    def _chunks(response):
        with response:
            while chunk := response.read(256 * 1024):
                yield chunk


def _version(value):
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}", value
    ):
        raise UpdateError("Invalid stable version")
    return tuple(map(int, value.split(".")))


@contextmanager
def _session():
    if not ROOT.is_file():
        raise UpdateError("Trusted root.json is not configured")
    try:
        home = Path(os.environ["LOCALAPPDATA"]) / "ToolsStudio"
        cache = home / "metadata"
        cache.mkdir(parents=True, exist_ok=True)
        with (home / "update.lock").open("a+b") as lock:
            lock.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with tempfile.TemporaryDirectory(dir=home) as directory:
                client = Updater(
                    str(cache), BASE, directory, BASE, ReleaseFetcher(), bootstrap=ROOT.read_bytes()
                )
                client.refresh()
                yield home, Path(directory), client
    except UpdateError:
        raise
    except Exception as exc:
        raise UpdateError(f"Update failed ({type(exc).__name__})") from exc


def _target(client, name, limit):
    target = client.get_targetinfo(name)
    if not target or "sha256" not in target.hashes or not 0 < target.length <= limit:
        raise UpdateError("Missing or invalid signed target")
    return target


def _resolve(home, directory, client):
    manifest = _target(client, "stable.json", 65536)
    path = client.download_target(manifest, str(directory / "stable.json"))
    info = json.loads(Path(path).read_bytes())
    version = info["version"]
    number = _version(version)
    pointer = home / "current.txt"
    current = _version(CURRENT)
    if pointer.exists():
        current = max(current, _version(pointer.read_text(encoding="utf-8-sig").strip()))
    if number < current:
        raise UpdateError("Release rollback rejected")
    if number == current:
        return None, None
    if not isinstance(info["notes"], str):
        raise UpdateError("Invalid release notes")
    package = _target(client, f"ToolsStudio-{version}-windows-x64.zip", MAX_SIZE)
    return Release(version, package.length, info["notes"], package.hashes["sha256"]), package


def check() -> Release | None:
    """Resolve the latest signed stable release without downloading its ZIP."""
    with _session() as args:
        return _resolve(*args)[0]


def _check_space(directory, required):
    if shutil.disk_usage(directory).free < required + 64 * 1024**2:
        raise UpdateError("Insufficient disk space")


def _unpack(archive, destination):
    destination.mkdir()
    with zipfile.ZipFile(archive) as bundle:
        entries = bundle.infolist()
        size = sum(item.file_size for item in entries)
        if len(entries) > 50000 or size > 4 * MAX_SIZE:
            raise UpdateError("Archive exceeds installation limits")
        _check_space(destination, size)
        for item in entries:
            name = item.orig_filename
            parts = name.removesuffix("/").split("/")
            if (
                stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFDIR, stat.S_IFREG)
                or re.search(r'[\x00-\x1f\\:*?"<>|]', name)
                or any(not p or p.endswith((" ", ".")) or PureWindowsPath(p).is_reserved()
                       for p in parts)
            ):
                raise UpdateError("Unsafe archive entry")
            path = destination.joinpath(*parts)
            if item.is_dir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(item) as source, path.open("xb") as output:
                    shutil.copyfileobj(source, output)


def install(release: Release) -> None:
    """Revalidate the exact approved release and switch the launcher after smoke testing."""
    with _session() as (home, directory, client):
        confirmed, package = _resolve(home, directory, client)
        if confirmed is None or confirmed != release:
            raise UpdateError("Release changed. Check for updates again.")
        versions = home / "versions"
        versions.mkdir(exist_ok=True)
        destination = versions / confirmed.version
        if destination.exists():
            raise UpdateError("Version directory already exists")
        _check_space(directory, confirmed.size)
        archive = client.download_target(package, str(directory / "package.zip"))
        staged = directory / "app"
        _unpack(archive, staged)
        exe = staged / "ToolsStudio.exe"
        if not exe.is_file():
            raise UpdateError("Missing ToolsStudio.exe")
        subprocess.run(
            [str(exe), "--smoke-test"], cwd=staged, check=True, timeout=90,
            env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"},
        )
        pointer = directory / "current.txt"
        pointer.write_text(confirmed.version, encoding="ascii")
        staged.rename(destination)
        try:
            pointer.replace(home / "current.txt")
        except OSError:
            destination.rename(staged)
            raise
