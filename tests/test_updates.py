"""Exercise python-tuf end to end with ephemeral keys. No network or real EXEs."""
import io
import json
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from securesystemslib.signer import CryptoSigner
from tuf.api.exceptions import DownloadHTTPError
from tuf.api.metadata import Metadata, MetaFile, Root, Snapshot, TargetFile, Targets, Timestamp

from studio import updates


@pytest.fixture
def repo(tmp_path, monkeypatch):
    home = tmp_path / "ToolsStudio"
    home.mkdir()
    (home / "current.txt").write_text("0.1.0\n")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    root = tmp_path / "root.json"
    monkeypatch.setattr(updates, "ROOT", root)
    files = {}

    def fetch(self, url):
        assert url.startswith(updates.BASE)
        name = url.split("/")[-1]
        if name not in files:
            raise DownloadHTTPError("Missing", 404)
        return iter([files[name]])

    monkeypatch.setattr(updates.ReleaseFetcher, "_fetch", fetch)
    return home, root, files


def publish(repo, version="0.2.0", member="_internal/core.dll", expired=False):
    _, root, files = repo
    expiry = datetime.now(timezone.utc) + timedelta(days=1)
    trust = Metadata(Root(expires=expiry, consistent_snapshot=False))
    keys = {}
    for role in trust.signed.roles:
        keys[role] = CryptoSigner.generate_ed25519()
        trust.signed.add_key(keys[role].public_key, role)
    trust.sign(keys["root"])
    root.write_bytes(trust.to_bytes())
    name = f"ToolsStudio-{version}-windows-x64.zip"
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as bundle:
        bundle.writestr("ToolsStudio.exe", b"dummy")
        bundle.writestr(member, b"library")
    files[name] = stream.getvalue()
    files["stable.json"] = json.dumps({"version": version, "notes": "Changes"}).encode()
    targets = Metadata(Targets(expires=expiry))
    for path, data in files.items():
        targets.signed.targets[path] = TargetFile.from_data(path, data, ["sha256"])
    targets.sign(keys["targets"])
    files["targets.json"] = targets.to_bytes()
    snapshot = Metadata(Snapshot(expires=expiry))
    snapshot.signed.meta["targets.json"] = MetaFile.from_data(1, targets.to_bytes(), ["sha256"])
    snapshot.sign(keys["snapshot"])
    files["snapshot.json"] = snapshot.to_bytes()
    timestamp = Metadata(Timestamp(expires=expiry - timedelta(days=2) if expired else expiry))
    timestamp.signed.snapshot_meta = MetaFile.from_data(1, snapshot.to_bytes(), ["sha256"])
    timestamp.sign(keys["timestamp"])
    files["timestamp.json"] = timestamp.to_bytes()
    return name


def test_missing_root(repo):
    with pytest.raises(updates.UpdateError, match="root"):
        updates.check()


def test_install_after_smoke(repo, monkeypatch):
    home, _, files = repo
    name = publish(repo)
    release = updates.check()
    assert (release.version, release.notes, release.size) == ("0.2.0", "Changes", len(files[name]))
    observed = []

    def smoke(args, **kwargs):
        assert (home / "current.txt").read_text().strip() == "0.1.0"
        assert args[1:] == ["--smoke-test"]
        observed.append(Path(args[0]).read_bytes())

    monkeypatch.setattr(updates.subprocess, "run", smoke)
    updates.install(release)
    assert observed == [b"dummy"]
    assert (home / "versions/0.2.0/_internal/core.dll").read_bytes() == b"library"
    assert (home / "current.txt").read_text().strip() == "0.2.0"
    assert updates.check() is None


@pytest.mark.parametrize("failure", ["signature", "expired", "rollback", "prerelease"])
def test_bad_metadata(repo, failure):
    version = {"rollback": "0.0.1", "prerelease": "1.0.0-rc1"}.get(failure, "0.2.0")
    publish(repo, version=version, expired=failure == "expired")
    if failure == "signature":
        files = repo[2]
        data = json.loads(files["timestamp.json"])
        data["signed"]["version"] += 1
        files["timestamp.json"] = json.dumps(data).encode()
    with pytest.raises(updates.UpdateError):
        updates.check()


@pytest.mark.parametrize("failure", ["tampering", "smoke", "disk", "../out", "A:stream", "NUL.txt", r"..\out"])
def test_failure_preserves_current(repo, failure, monkeypatch):
    home, _, files = repo
    name = publish(repo, member=failure)
    release = updates.check()
    if failure == "tampering":
        files[name] = b"x" + files[name][1:]
    if failure == "disk":
        monkeypatch.setattr(updates.shutil, "disk_usage", lambda _: type("Space", (), {"free": 0}))
    attempted = []

    def fail(*args, **kwargs):
        attempted.append(True)
        raise OSError("startup failed")

    monkeypatch.setattr(updates.subprocess, "run", fail)
    with pytest.raises(updates.UpdateError):
        updates.install(release)
    assert bool(attempted) == (failure == "smoke")
    assert (home / "current.txt").read_text().strip() == "0.1.0"
    assert not (home / "versions/0.2.0").exists()


@pytest.mark.parametrize("url", [
    "https://github.com/another/tools/releases/latest/download/root.json",
    "http://release-assets.githubusercontent.com/file",
    "https://release-assets.githubusercontent.com.evil.invalid/file",
])
def test_redirect_policy(url):
    with pytest.raises(updates.UpdateError):
        updates.validate_url(url)


def test_offline_never_uses_stale_result(repo):
    publish(repo)
    assert updates.check().version == "0.2.0"
    repo[2].clear()
    with pytest.raises(updates.UpdateError):
        updates.check()
    assert (repo[0] / "current.txt").read_text().strip() == "0.1.0"


def test_concurrent_update_fails_closed(repo):
    publish(repo)
    with updates._session():
        with pytest.raises(updates.UpdateError):
            updates.check()
    assert updates.check().version == "0.2.0"


def test_approval_is_bound_to_digest(repo):
    publish(repo)
    release = updates.check()
    stale = updates.Release(release.version, release.size, release.notes, "0" * 64)
    with pytest.raises(updates.UpdateError, match="changed"):
        updates.install(stale)


def test_failed_pointer_switch_preserves_old_version(repo, monkeypatch):
    home, _, _ = repo
    publish(repo)
    release = updates.check()
    monkeypatch.setattr(updates.subprocess, "run", lambda *args, **kw: None)
    original = Path.replace

    def reject(path, target):
        if target == home / "current.txt":
            raise PermissionError("locked")
        return original(path, target)

    monkeypatch.setattr(Path, "replace", reject)
    with pytest.raises(updates.UpdateError, match="PermissionError"):
        updates.install(release)
    assert (home / "current.txt").read_text().strip() == "0.1.0"
    assert not (home / "versions/0.2.0").exists()
