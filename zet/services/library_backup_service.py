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
import sys
import time

from zet.services.library_backup_sources import (
    digest, safe_relative, source_files, source_fingerprint, stage_file,
)

FORMAT_VERSION = 1
MARKER = ".zet-library-backup.json"
MANIFEST = "manifest.json"
PROGRESS = "progress.jsonl"
SHARING_RETRIES = 3
SHARING_RETRY_DELAY_SECONDS = 0.2


def retry_sharing_violation(operation, action):
    for attempt in range(SHARING_RETRIES + 1):
        try:
            return action()
        except OSError as exc:
            if getattr(exc, "winerror", None) != 32 or attempt == SHARING_RETRIES:
                if getattr(exc, "winerror", None) == 32:
                    exc.backup_operation = operation
                raise
            time.sleep(SHARING_RETRY_DELAY_SECONDS * (attempt + 1))


def _create_stage_file(directory: Path) -> Path:
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as staged:
        return Path(staged.name)


def progress_manifest(root: Path) -> dict:
    if not (root / MARKER).is_file():
        raise ValueError(f"Backup marker not found in {root}")
    path = root / PROGRESS
    with path.open("r", encoding="utf-8") as stream:
        header = json.loads(stream.readline())
        if header.get("format_version") != FORMAT_VERSION or not header.get("source_root"):
            raise ValueError("Invalid backup progress header")
        entries = {}
        for line in stream:
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                break
            relative = safe_relative(item["path"])
            if not re.fullmatch(r"[0-9a-f]{64}", item["sha256"]):
                raise ValueError(f"Invalid progress blob identity: {relative}")
            entries[item["path"]] = item
    return {**header, "files": list(entries.values()), "complete": False}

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
    root = (destination / "ZetLibraryBackup").resolve()
    if source == root or source in root.parents or root in source.parents:
        raise ValueError("Source and backup destination must not overlap")
    destination.mkdir(parents=True, exist_ok=True)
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
        counts = {"copied": 0, "reused": 0, "retained": 0}
        def report(scope, reason, *, operation="discovery", saved=False,
                   affects_manifest=True):
            issue = f"{scope}: operation={operation} saved_bytes={str(saved).lower()}: {reason}"
            if affects_manifest:
                errors.append(issue)
            try:
                with (destination / "backup-errors.log").open("a", encoding="utf-8") as log:
                    log.write(f"{datetime.now(timezone.utc).isoformat()} {issue}\n")
            except OSError as log_error:
                print(f"Could not write backup issue log: {log_error}", file=sys.stderr)
        def verify_prior(relative, prior):
            blob = root / "blobs" / prior["sha256"]
            try:
                if blob.is_file() and digest(blob) == (prior["sha256"], prior["size"]):
                    return True
            except OSError as exc:
                report(relative, str(exc), operation="prior-blob-read",
                       saved=False, affects_manifest=False)
                return False
            return False
        progress_path = root / PROGRESS
        if progress_path.is_file():
            data = progress_path.read_bytes()
            if not data.endswith(b"\n"):
                progress_path.write_bytes(data[:data.rfind(b"\n") + 1])
            with progress_path.open("r", encoding="utf-8") as stream:
                header = json.loads(stream.readline())
            if header.get("source_root") != str(source):
                raise ValueError("Progress manifest belongs to another source library")
        else:
            with progress_path.open("w", encoding="utf-8") as stream:
                stream.write(json.dumps({"format_version": FORMAT_VERSION, "source_root": str(source)}) + "\n")
                stream.flush()
                os.fsync(stream.fileno())
        def copy_path(path: Path) -> None:
            relative = path.relative_to(source).as_posix()
            entry = None
            outcome = None
            try:
                fingerprint = source_fingerprint(path)
                prior = previous.get(relative)
                if prior and prior.get("source_fingerprint") == fingerprint:
                    if verify_prior(relative, prior):
                        entry = prior
                        outcome = "reused"
                if entry is None:
                    blob_directory = root / "blobs"
                    blob_directory.mkdir(parents=True, exist_ok=True)
                    temp = retry_sharing_violation(
                        "temporary-create",
                        lambda: _create_stage_file(blob_directory),
                    )
                    try:
                        sha, size = stage_file(path, temp)
                        blob = blob_directory / sha
                        installed_over_unreadable_blob = False
                        try:
                            existing_matches = blob.is_file() and digest(blob) == (sha, size)
                        except OSError:
                            existing_matches = False
                            installed_over_unreadable_blob = True
                            report(relative, "Unreadable existing blob replaced from source",
                                   operation="prior-blob-read", saved=True,
                                   affects_manifest=False)
                        if not existing_matches:
                            retry_sharing_violation(
                                "blob-install", lambda: os.replace(temp, blob),
                            )
                        if installed_over_unreadable_blob and digest(blob) != (sha, size):
                            raise OSError(f"Installed backup blob failed verification: {relative}")
                    finally:
                        try:
                            retry_sharing_violation(
                                "temporary-cleanup", lambda: temp.unlink(missing_ok=True),
                            )
                        except OSError as exc:
                            report(relative, str(exc), operation="temporary-cleanup", saved=True)
                    entry = {"path": relative, "sha256": sha, "size": size,
                             "source_fingerprint": fingerprint}
                    outcome = "copied"
            except (OSError, ValueError, sqlite3.Error) as exc:
                operation = getattr(exc, "backup_operation", "stage-or-install")
                report(relative, str(exc), operation=operation, saved=False)
                prior = previous.get(relative)
                if prior:
                    if verify_prior(relative, prior):
                        entry = prior
                        outcome = "retained"
                    else:
                        report(relative, "Prior blob unavailable or failed verification",
                               operation="prior-blob-read", saved=False)
            if entry is not None:
                entries.append(entry)
                counts[outcome] += 1
                def append_progress():
                    with progress_path.open("a", encoding="utf-8", newline="\n") as stream:
                        stream.write(json.dumps(entry) + "\n")
                        stream.flush()
                        os.fsync(stream.fileno())
                try:
                    retry_sharing_violation("progress-append", append_progress)
                except OSError as exc:
                    report(relative, str(exc),
                           operation=getattr(exc, "backup_operation", "progress-append"),
                           saved=True)
        source_files(source, report, copy_path)
        if errors:
            captured_paths = {item["path"] for item in entries}
            for relative, prior in previous.items():
                if relative in captured_paths:
                    continue
                if verify_prior(relative, prior):
                    entries.append(prior)
                    counts["retained"] += 1
                else:
                    report(relative, "Prior blob unavailable or failed verification",
                           operation="prior-blob-read", saved=False)
        if not entries:
            raise OSError("Backup captured no usable files: " + " | ".join(errors))
        manifest = {"format_version": FORMAT_VERSION,
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "source_name": source.name, "source_root": str(source), "files": entries,
                    "issues": errors, "complete": not errors, "counts": counts}
        fd, temporary = tempfile.mkstemp(dir=root, prefix="manifest-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                json.dump(manifest, stream, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            retry_sharing_violation(
                "manifest-publish", lambda: os.replace(temporary, root / MANIFEST),
            )
        finally:
            try:
                retry_sharing_violation(
                    "manifest-temp-cleanup",
                    lambda: Path(temporary).unlink(missing_ok=True),
                )
            except OSError as exc:
                report("manifest temporary", str(exc),
                       operation=getattr(exc, "backup_operation", "manifest-temp-cleanup"),
                       saved=(root / MANIFEST).is_file(), affects_manifest=False)
        try:
            retry_sharing_violation(
                "progress-cleanup", lambda: progress_path.unlink(missing_ok=True),
            )
        except OSError as exc:
            report("progress manifest", str(exc),
                   operation=getattr(exc, "backup_operation", "progress-cleanup"),
                   saved=True, affects_manifest=False)
        if not errors:
            retained = {item["sha256"] for item in entries}
            for blob in (root / "blobs").glob("*"):
                if blob.is_file() and blob.name not in retained:
                    try:
                        retry_sharing_violation(
                            "blob-garbage-collection", lambda: blob.unlink(),
                        )
                    except OSError as exc:
                        report(blob.name, str(exc),
                               operation=getattr(exc, "backup_operation", "blob-garbage-collection"),
                               saved=False, affects_manifest=False)
        return manifest
