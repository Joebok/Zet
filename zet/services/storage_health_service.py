"""Small local journal for removable storage; never create a monitored root."""
from __future__ import annotations

from contextlib import closing
from datetime import datetime, timezone
import hashlib
import errno
import json
import os
import sqlite3
from pathlib import Path
import threading
import time
from uuid import uuid4


class StorageUnavailable(OSError):
    """A configured resource is temporarily unavailable, not empty."""


_RESOURCE_PROBE_GUARD = threading.RLock()
_RESOURCE_PROBE_LOCKS = {}
_RESOURCE_PROBE_RESULTS = {}
_RESOURCE_PROBE_TTL = 0.25


def stamp():
    return datetime.now(timezone.utc).isoformat()


class StorageHealth:
    def __init__(self, journal: Path, resources: dict[str, Path]):
        self.journal = Path(journal).resolve()
        self.resources = {key: Path(path).resolve() for key, path in resources.items()}
        for path in self.resources.values():
            if self.journal == path or path in self.journal.parents:
                raise ValueError("Recovery journal must be outside monitored storage")
            if os.name == "nt" and path.drive and path.drive.casefold() == self.journal.drive.casefold():
                # Fixed local resources may share C:, but recovery cannot depend on E:.
                system_drive = os.environ.get("SystemDrive", "C:")
                if path.drive.casefold() != system_drive.casefold():
                    raise ValueError("Recovery journal must be on the local system volume")
        self._lock = threading.RLock()
        self._last_probe = 0.0
        self._successes = {}
        self._last_success = {}
        self._probe_thread = None
        self._probe_event = None
        self._probing_name = None
        self._probing_since = 0.0
        self._probe_timed_out = False
        self._rows = {}
        try:
            self._rows = json.loads(self.journal.read_text(encoding="utf-8")).get("resources", {})
        except FileNotFoundError:
            pass
        for name, row in self._rows.items():
            if name.startswith("catalog:") and Path(row["path"]).parent == self.resources.get("library"):
                self.resources[name] = Path(row["path"])

    def _save(self):
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.journal.with_name("." + self.journal.name + "." + uuid4().hex)
        try:
            with temporary.open("w", encoding="utf-8") as handle:
                json.dump({"version": 1, "resources": self._rows}, handle)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.journal)
        finally:
            temporary.unlink(missing_ok=True)

    def poll(self, *, force=False):
        # A stalled Windows device call must not hold the status lock or spawn
        # another probe thread on every dashboard request.
        with self._lock:
            if not force and all(self._rows.get(name, {}).get("status") == "AVAILABLE"
                                 for name in self.resources):
                return self.status()
            if self._probe_thread and self._probe_thread.is_alive():
                if self._probe_timed_out:
                    return self.status()
                event = self._probe_event
            elif not force and time.monotonic() - self._last_probe < 30:
                return self.status()
            else:
                self._last_probe = time.monotonic()
                self._probe_timed_out = False
                event = self._probe_event = threading.Event()
                self._probe_thread = threading.Thread(target=self._probe_cycle, args=(event,),
                                                       name="storage-health", daemon=True)
                self._probe_thread.start()
        while not event.wait(.1):
            with self._lock:
                if self._probe_timed_out:
                    return self.status()
                name = self._probing_name or next(iter(self.resources))
                since = self._probing_since or self._last_probe
                if time.monotonic() - since >= 5 and not event.is_set():
                    self._probe_timed_out = True
                    self._mark_paused(name, "Storage probe has not completed; waiting for the device")
                    return self.status()
        return self.status()

    def _mark_paused(self, name, message):
        with self._lock:
            row = self._rows.setdefault(name, {"path": str(self.resources[name])})
            if row.get("status") != "PAUSED_STORAGE":
                row.update(paused_at=stamp(), outage_id=uuid4().hex)
            row.update(status="PAUSED_STORAGE", error=message)
            self._successes[name] = 0
            self._last_success[name] = 0
            self._save()

    def _probe_cycle(self, event):
        try:
            with self._lock:
                resources = list(self.resources.items())
                before = json.dumps(self._rows, sort_keys=True)
            for name, path in resources:
                with self._lock:
                    self._probing_name = name
                    self._probing_since = time.monotonic()
                    row = dict(self._rows.get(name, {"path": str(path), "status": "AVAILABLE"}))
                failure = None
                corrupt = False
                try:
                    self._probe_resource(name, path, row)
                except (OSError, sqlite3.DatabaseError) as exc:
                    corrupt = ((getattr(exc, "sqlite_errorcode", 0) or 0) & 0xff) in {sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB}
                    detail = getattr(exc, "strerror", None) or str(exc)
                    failure = f"{path}: {detail}"
                with self._lock:
                    current = self._rows.get(name, row)
                    if failure:
                        self._successes[name] = 0
                        self._last_success[name] = 0
                        if current.get("status") not in {"PAUSED_STORAGE", "RECOVERY_REQUIRED"}:
                            row.update(paused_at=stamp(), outage_id=uuid4().hex)
                        else:
                            row.update({key: current.get(key, "") for key in ("paused_at", "outage_id")})
                        row.update(status="RECOVERY_REQUIRED" if corrupt else "PAUSED_STORAGE", error=failure)
                    elif current.get("status") != "AVAILABLE":
                        now = time.monotonic()
                        if now - self._last_success.get(name, 0) >= 5:
                            self._successes[name] = self._successes.get(name, 0) + 1
                            self._last_success[name] = now
                        row.update({key: current.get(key, "") for key in ("paused_at", "outage_id", "error")})
                        if self._successes.get(name, 0) < 2:
                            row["status"] = "RECOVERING"
                        else:
                            recovered = stamp()
                            history = list(current.get("outages", []))
                            if current.get("outage_id") and (not history or history[-1]["outage_id"] != current["outage_id"]):
                                history.append({"outage_id": current["outage_id"], "paused_at": current.get("paused_at", ""),
                                                "recovered_at": recovered, "error": current.get("error", "")})
                            row.update(status="AVAILABLE", error="", recovered_at=recovered, outages=history[-10:])
                    self._rows[name] = row
            with self._lock:
                if json.dumps(self._rows, sort_keys=True) != before:
                    self._save()
        finally:
            with self._lock:
                self._probing_name = None
                self._probing_since = 0.0
                self._probe_timed_out = False
            event.set()

    def _probe_resource(self, name, path, row):
        """Share a fresh result with another monitor checking the same root."""
        key = os.path.normcase(str(Path(path).resolve()))
        with _RESOURCE_PROBE_GUARD:
            lock = _RESOURCE_PROBE_LOCKS.setdefault(key, threading.Lock())
        with lock:
            now = time.monotonic()
            with _RESOURCE_PROBE_GUARD:
                result = _RESOURCE_PROBE_RESULTS.get(key)
            if result is not None and now - result[0] <= _RESOURCE_PROBE_TTL:
                _, failure, signature, identity = result
                try:
                    target = self._probe_target(name, path, row) if not name.startswith("catalog:") else path
                    current = target.stat()
                    current_signature = (os.path.normcase(str(target)), current.st_dev, current.st_ino,
                                         current.st_size, current.st_mtime_ns)
                except OSError:
                    current_signature = None
                if current_signature == signature:
                    if failure is not None:
                        raise failure
                    if identity is not None:
                        if row.get("identity") and row["identity"] != identity:
                            raise OSError(f"Storage identity changed: {path}")
                        self._learn_identity(name, identity)
                        row["identity"] = identity
                    return

            failure = None
            signature = None
            try:
                target = self._probe_target(name, path, row) if not name.startswith("catalog:") else path
                current = target.stat()
                signature = (os.path.normcase(str(target)), current.st_dev, current.st_ino,
                             current.st_size, current.st_mtime_ns)
                if name.startswith("catalog:"):
                    self._probe_catalog(path)
                else:
                    self._probe_directory(name, path, row)
                target = self._probe_target(name, path, row) if not name.startswith("catalog:") else path
                current = target.stat()
                signature = (os.path.normcase(str(target)), current.st_dev, current.st_ino,
                             current.st_size, current.st_mtime_ns)
                identity = row.get("identity")
            except (OSError, sqlite3.DatabaseError) as exc:
                failure = exc
                identity = None
            with _RESOURCE_PROBE_GUARD:
                _RESOURCE_PROBE_RESULTS[key] = (time.monotonic(), failure, signature, identity)
            if failure is not None:
                raise failure

    def _probe_catalog(self, path):
        for mode in ("ro", "rw"):
            try:
                with closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True, timeout=1)) as connection:
                    connection.execute("SELECT name FROM sqlite_master LIMIT 1").fetchone()
                return
            except sqlite3.OperationalError as exc:
                if mode != "ro" or getattr(exc, "sqlite_errorcode", None) != sqlite3.SQLITE_READONLY_ROLLBACK:
                    raise
                # A hot journal needs SQLite's locked recovery before any read.
                # Read/write-existing permits recovery without creating a catalog.

    def _probe_directory(self, name, path, row):
        # A not-yet-created application/queue root can be initialized only
        # before its first successful observation, on an accessible volume.
        target = self._probe_target(name, path, row)
        stat = target.stat()
        if not target.is_dir():
            raise OSError(f"Storage root is not a directory: {path}")
        identity = [stat.st_dev, stat.st_ino]
        if row.get("identity") and identity != row["identity"]:
            raise OSError(f"Storage identity changed: {path}")
        next(target.iterdir(), None)
        probe = target / (".storage-probe-" + uuid4().hex)
        try:
            with probe.open("xb") as handle:
                handle.write(b"ready")
                handle.flush()
                os.fsync(handle.fileno())
            if probe.read_bytes() != b"ready":
                raise OSError(f"Storage probe could not be read: {path}")
        finally:
            probe.unlink(missing_ok=True)
        if target == path:
            self._learn_identity(name, identity)
            row["identity"] = identity

    @staticmethod
    def _probe_target(name, path, row):
        target = path
        while name != "library" and not target.exists() and target.parent != target and not row.get("identity"):
            target = target.parent
        return target

    def _learn_identity(self, name, identity):
        # First observation is exclusive across dashboard/harvester processes.
        # A stale health snapshot cannot replace an already learned volume/root.
        key = hashlib.sha256((self.journal.name + ":" + name).encode()).hexdigest()
        marker = self.journal.parent / "Identities" / (key + ".json")
        marker.parent.mkdir(parents=True, exist_ok=True)
        try:
            with marker.open("x", encoding="utf-8") as handle:
                json.dump(identity, handle)
                handle.flush()
                os.fsync(handle.fileno())
        except FileExistsError:
            for attempt in range(3):
                try:
                    saved = json.loads(marker.read_text(encoding="utf-8"))
                    break
                except (json.JSONDecodeError, PermissionError):
                    if attempt == 2:
                        raise StorageUnavailable("Root identity evidence is temporarily unreadable") from None
                    time.sleep(.025)
            if saved != identity:
                raise StorageUnavailable(f"Storage identity changed: {self.resources[name]}")

    def status(self):
        with self._lock:
            return {"available": all(self._rows.get(name, {}).get("status") == "AVAILABLE"
                                     for name in self.resources),
                    "resources": {name: dict(self._rows.get(name, {"status": "UNKNOWN", "path": str(path)}))
                                  for name, path in self.resources.items()}}

    def require(self, *names):
        self.poll()
        with self._lock:
            requested = [(name, self.resources[name], dict(self._rows.get(name, {})))
                         for name in names or self.resources]
        for name, root, row in requested:
            if row.get("status") != "AVAILABLE":
                raise StorageUnavailable(row.get("error") or f"Storage is recovering: {root}")
            try:
                current = root.stat()
            except FileNotFoundError:
                # A removable-volume path can briefly report ENOENT even while
                # the device is reachable. Confirm through the full directory
                # probe before turning one metadata lookup into an outage.
                self.poll(force=True)
                with self._lock:
                    row = dict(self._rows.get(name, row))
                if row.get("status") != "AVAILABLE":
                    raise StorageUnavailable(row.get("error") or f"Storage is recovering: {root}") from None
                try:
                    current = root.stat()
                except FileNotFoundError:
                    if not row.get("identity") and not name.startswith("catalog:"):
                        continue
                    self._mark_paused(name, f"Configured storage disappeared: {root}")
                    raise StorageUnavailable(f"Configured storage disappeared: {root}") from None
                except OSError as exc:
                    self._mark_paused(name, f"Configured storage cannot be accessed: {root}")
                    raise StorageUnavailable(f"Configured storage cannot be accessed: {root}") from exc
            except OSError as exc:
                self._mark_paused(name, f"Configured storage cannot be accessed: {root}")
                raise StorageUnavailable(f"Configured storage cannot be accessed: {root}") from exc
            if not name.startswith("catalog:"):
                identity = [current.st_dev, current.st_ino]
                if row.get("identity") and row["identity"] != identity:
                    self._mark_paused(name, f"Storage identity changed: {root}")
                    raise StorageUnavailable(f"Storage identity changed: {root}")
                if not row.get("identity"):
                    self._learn_identity(name, identity)
                    with self._lock:
                        self._rows[name]["identity"] = identity
                        self._save()

    def check_error(self, exc):
        """Return storage attribution only with a failed resource probe."""
        cause = exc
        seen = set()
        while cause is not None:
            if id(cause) in seen:
                break
            seen.add(id(cause))
            if isinstance(cause, StorageUnavailable):
                return True
            if isinstance(cause, sqlite3.Error) and ((getattr(cause, "sqlite_errorcode", 0) or 0) & 0xff) in {sqlite3.SQLITE_IOERR, sqlite3.SQLITE_CANTOPEN}:
                name = "library" if "library" in self.resources else "queue"
                self._mark_paused(name, f"SQLite storage I/O failed; retrying with fresh connections: {cause}")
                return True
            filename = getattr(cause, "filename", None)
            hardware = getattr(cause, "winerror", None) in {21, 55, 64, 67, 1117, 1167} or getattr(cause, "errno", None) in {errno.EIO, errno.ENODEV, errno.ENXIO}
            if isinstance(cause, OSError) and filename and (hardware or (isinstance(cause, FileNotFoundError) and Path(filename).exists())):
                path = Path(filename).resolve()
                with self._lock:
                    for name, root in list(self.resources.items()):
                        if path == root or root in path.parents:
                            self._rows.setdefault(name, {"path": str(root)}).update(
                                status="PAUSED_STORAGE", error=str(cause), paused_at=stamp(), outage_id=uuid4().hex)
                            self._successes[name] = 0
                            self._last_success[name] = 0
                            self._save()
                            return True
            cause = cause.__cause__ or cause.__context__
        if isinstance(exc, (OSError,)) or "database" in type(exc).__name__.lower() or "error" in type(exc).__name__.lower():
            return not self.poll(force=True)["available"]
        return False


_HEALTH = {}
_GUARD = threading.RLock()


def storage_health(config):
    """Reuse process-local monitors; cross-process recovery is serialized locally."""
    resources = {"library": Path(config.base_library_path), "queue": Path(config.base_ai_queue_path),
                 "application": Path(config.storage_root)}
    local = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    base = Path(config.runtime_root) / "state" if getattr(config, "runtime_root", "") else local / "ZetRecovery"
    key = hashlib.sha256(json.dumps({name: str(path.resolve()) for name, path in resources.items()}, sort_keys=True).encode()).hexdigest()[:20]
    journal = base / "StorageRecovery" / key / "health.json"
    with _GUARD:
        if journal not in _HEALTH:
            _HEALTH[journal] = StorageHealth(journal, resources)
        return _HEALTH[journal]


def recovery_root(config):
    return storage_health(config).journal.parent


def request_journal_root(config):
    key = hashlib.sha256(os.path.normcase(str(Path(config.base_ai_queue_path).resolve())).encode()).hexdigest()[:20]
    return recovery_root(config).parent / "Requests" / key


def remember_request(config, job_id, manifest=None, envelope=None, **changes):
    """Persist only activity/identity metadata locally, never prompts or input bytes."""
    from zet.services.atomic_file_service import write_json_atomic
    path = request_journal_root(config) / (hashlib.sha256(job_id.encode()).hexdigest() + ".json")
    try:
        row = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        row = {"ask_id": job_id, "status": "QUEUED"}
    if manifest:
        row.update({key: manifest.get(key, "") for key in ("universe_id", "workflow", "task_type", "consumer", "model", "provider", "logical_job_id")})
        row["model"] = manifest.get("model") or manifest.get("ollama_model") or manifest.get("checkpoint", "")
        row["provider"] = manifest.get("provider") or ("codex" if str(row["model"]).startswith("codex:") else
                          "comfyui" if manifest.get("worker_type") == "local_image_render" else "ollama")
        row["owner"] = {key: value for key, value in manifest.items() if key.endswith("_id") or key in {"character", "phase", "view", "costume"}}
        from zet.services.ai_queue_metadata_service import AIQueueMetadataService
        row.update(AIQueueMetadataService.display_metadata(manifest))
    if envelope:
        row["created_at"] = envelope.get("created_at", "")
    row.update(changes, updated_at=stamp())
    write_json_atomic(path, row)


def pause_on_storage_error(config, exc):
    if storage_health(config).check_error(exc):
        from zet.services.ai_workflow_service import current_workflow, AIPending
        if current_workflow.get() is not None:
            raise AIPending() from exc
        raise StorageUnavailable("Storage unavailable; saved work will resume automatically") from exc


def guard_path(path, *, force=False):
    """Protect existing repository helpers without treating every absent file as an outage."""
    path = Path(path).resolve()
    for health in list(_HEALTH.values()):
        names = [name for name, root in list(health.resources.items()) if path == root or root in path.parents]
        if names:
            if force:
                health.poll(force=True)
            health.require(*names)


def local_lock_path(path):
    path = Path(path).resolve()
    for health in list(_HEALTH.values()):
        if any(path == root or root in path.parents for root in list(health.resources.values())):
            key = hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()
            # Shared queue/library locks must match across bound-universe monitors.
            return health.journal.parent.parent / "Locks" / (key + ".lock")
    return path


def protect_catalog(path):
    """An observed authoritative database may never be silently recreated."""
    path = Path(path).resolve()
    guard_path(path)
    observed = path.is_file()
    for health in list(_HEALTH.values()):
        if any(root in path.parents for root in list(health.resources.values())):
            key = hashlib.sha256(os.path.normcase(str(path)).encode()).hexdigest()
            marker = health.journal.parent / "Catalogs" / (key + ".json")
            if marker.is_file() and not path.is_file():
                raise StorageUnavailable(f"Authoritative catalog is missing; restore it before continuing: {path}")
            if path.is_file() and not marker.is_file():
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.write_text(json.dumps({"path": str(path), "observed_at": stamp()}), encoding="utf-8")
            if path.is_file() and path.parent == health.resources.get("library"):
                with health._lock:
                    if "catalog:" + key not in health.resources:
                        health.resources["catalog:" + key] = path
                        health._last_probe = 0
    return observed
