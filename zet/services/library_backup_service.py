"""Consistent capture, manifest publication and backup verification."""
from __future__ import annotations

from contextlib import contextmanager
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile

from zet.services.library_backup_sources import (
    digest, safe_relative, source_files, source_fingerprint, stage_file,
)

FORMAT_VERSION = 1
MARKER = ".zet-library-backup.json"
MANIFEST = "manifest.json"

@contextmanager
def destination_lock(root: Path):
    lock_path = root / ".backup.lock"
    root.mkdir(parents=True, exist_ok=True)
    stream = lock_path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX)
        yield
    finally:
        if os.name == "nt":
            import msvcrt
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_UN)
        stream.close()


def validate_backup(root: Path) -> dict:
    if not (root / MARKER).is_file():
        raise ValueError(f"Backup marker not found in {root}")
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if manifest.get("format_version") != FORMAT_VERSION or not isinstance(manifest.get("files"), list):
        raise ValueError("Unsupported or malformed backup manifest")
    paths = set()
    for item in manifest["files"]:
        relative = safe_relative(item["path"])
        if relative.as_posix() in paths:
            raise ValueError(f"Duplicate path in backup manifest: {relative}")
        paths.add(relative.as_posix())
        if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) or type(item["size"]) is not int or item["size"] < 0:
            raise ValueError(f"Invalid file identity in backup manifest: {relative}")
        blob = (root / "blobs" / item["sha256"]).resolve()
        if not blob.is_relative_to((root / "blobs").resolve()) or not blob.is_file():
            raise FileNotFoundError(f"Backup blob missing for {relative}")
        actual, size = digest(blob)
        if actual != item["sha256"] or size != item["size"]:
            raise ValueError(f"Backup blob failed verification for {relative}")
    return manifest


def capture(source: Path, destination: Path) -> dict:
    source = source.resolve(strict=True)
    destination.mkdir(parents=True, exist_ok=True)
    root = (destination / "ZetLibraryBackup").resolve()
    if source == root or source in root.parents or root in source.parents:
        raise ValueError("Source and backup destination must not overlap")
    if root.exists() and not (root / MARKER).is_file():
        raise ValueError(f"Refusing to use unmarked backup directory {root}")
    root.mkdir(parents=True, exist_ok=True)
    (root / MARKER).write_text(json.dumps({"format_version": FORMAT_VERSION}), encoding="utf-8")
    with destination_lock(root):
        previous = {}
        manifest_path = root / MANIFEST
        if manifest_path.is_file():
            try:
                saved = json.loads(manifest_path.read_text(encoding="utf-8"))
                if (saved.get("format_version") == FORMAT_VERSION
                        and saved.get("source_root") == str(source)):
                    previous = {item["path"]: item for item in saved.get("files", [])}
            except (OSError, ValueError, KeyError, TypeError):
                previous = {}
        entries = []
        errors = []
        initial_fingerprints = {}
        planned_sources = source_files(source)
        planned_paths = set(planned_sources)
        for path in planned_sources:
            relative = path.relative_to(source).as_posix()
            try:
                fingerprint = source_fingerprint(path)
                initial_fingerprints[path] = fingerprint
                prior = previous.get(relative)
                if prior and prior.get("source_fingerprint") == fingerprint:
                    blob = root / "blobs" / prior["sha256"]
                    if blob.is_file() and digest(blob) == (prior["sha256"], prior["size"]):
                        entries.append({"path": relative, "sha256": prior["sha256"],
                                        "size": prior["size"], "source_fingerprint": fingerprint})
                        continue
                blob_directory = root / "blobs"
                blob_directory.mkdir(parents=True, exist_ok=True)
                with tempfile.NamedTemporaryFile(dir=blob_directory, delete=False) as staged:
                    temp = Path(staged.name)
                try:
                    sha, size = stage_file(path, temp)
                    blob = blob_directory / sha
                    if not blob.is_file() or digest(blob) != (sha, size):
                        os.replace(temp, blob)
                finally:
                    temp.unlink(missing_ok=True)
                entries.append({"path": relative, "sha256": sha, "size": size,
                                "source_fingerprint": fingerprint})
            except (OSError, ValueError, sqlite3.Error) as exc:
                errors.append(f"{relative}: {exc}")
        for path, fingerprint in initial_fingerprints.items():
            try:
                if source_fingerprint(path) != fingerprint:
                    errors.append(f"{path.relative_to(source)}: source changed during capture")
            except OSError as exc:
                errors.append(f"{path.relative_to(source)}: {exc}")
        try:
            current_paths = set(source_files(source))
            if current_paths != planned_paths:
                added = sorted(str(path.relative_to(source)) for path in current_paths - planned_paths)
                removed = sorted(str(path.relative_to(source)) for path in planned_paths - current_paths)
                errors.append(f"source eligibility changed during capture (added={added}, removed={removed})")
        except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
            errors.append(f"source eligibility could not be rechecked: {exc}")
        if errors:
            raise OSError("Backup incomplete; previous manifest retained. " + " | ".join(errors))
        manifest = {"format_version": FORMAT_VERSION,
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "source_name": source.name, "source_root": str(source), "files": entries}
        fd, temporary = tempfile.mkstemp(dir=root, prefix="manifest-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(manifest, stream, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, root / MANIFEST)
        finally:
            Path(temporary).unlink(missing_ok=True)
        retained = {item["sha256"] for item in entries}
        for blob in (root / "blobs").glob("*"):
            if blob.is_file() and blob.name not in retained:
                blob.unlink()
        return manifest
