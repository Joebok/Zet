"""Create isolated, agent-owned Zet development sessions from read-only sources."""
from __future__ import annotations

from datetime import datetime, timezone
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import socket
import subprocess
import signal
import tomllib
import uuid
import time
import urllib.error
import urllib.request


DEV_ROOT = Path("E:/Zet/Zet_Library_Dev")
SESSION_ROOT = DEV_ROOT / "sessions"
RUNTIME_ROOT = Path(os.environ.get("LOCALAPPDATA", "C:/Users/Joe/AppData/Local")) / "Zet" / "Dev"
# These are known derived or active machine artifacts. Other names are not excluded
# by convention; their owner must establish whether they matter to the staged job.
_EXCLUDED_DIRS = {"__pycache__", ".pytest_cache"}
_EXCLUDED_FILES = {"-shm", "-wal", ".lock", ".pid"}


class DevEnvironmentError(RuntimeError):
    pass


@contextmanager
def _session_operation_lock(session_id: str):
    if not re.fullmatch(r"[A-Za-z0-9]{1,24}", str(session_id)):
        raise DevEnvironmentError("Invalid dev session ID for a session operation.")
    from zet.services.workflow_storage import file_lock
    lock = RUNTIME_ROOT / "_session_locks" / f"{session_id}.lock"
    manager = file_lock(lock, timeout=0)
    try:
        manager.__enter__()
    except TimeoutError as exc:
        raise DevEnvironmentError(f"Another operation is already using dev session {session_id}.") from exc
    try:
        yield
    finally:
        manager.__exit__(None, None, None)


def _marked_session_id(session: Path) -> str:
    session = session.expanduser().resolve(strict=True)
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("Session operation requires a marked dev session.")
    session_id = str(_read_json(marker).get("session_id") or "")
    if session_id != session.name:
        raise DevEnvironmentError("Session marker ID does not match its directory.")
    return session_id


def _safe_universe_id(value: str) -> str:
    from zet.services.universe_service import UniverseService
    try:
        return UniverseService._safe_id(value)
    except ValueError as exc:
        raise DevEnvironmentError(str(exc)) from exc


def _reject_development_source(source_data: dict) -> None:
    from zet.services.config_service import ConfigService
    runtime = source_data.get("Runtime", {})
    platforms = source_data.get("RuntimeByPlatform", {})
    if not isinstance(runtime, dict) or not isinstance(platforms, dict):
        raise DevEnvironmentError("Source Runtime settings must be TOML tables.")
    platform = platforms.get(ConfigService._platform_name(), {})
    if not isinstance(platform, dict):
        raise DevEnvironmentError("Source platform Runtime settings must be a TOML table.")
    runtime = {**runtime, **platform}
    if runtime.get("Role") == "development":
        raise DevEnvironmentError("Select a live or test source config, not another development session.")


def _source_universe(container: Path, universe_id: str) -> Path:
    if _within(container.resolve(), DEV_ROOT.resolve()):
        raise DevEnvironmentError("A development library cannot be used as a live/test source.")
    source_path = container / universe_id
    if _is_link(source_path):
        raise DevEnvironmentError("A source universe cannot be a symbolic link or junction.")
    universe = source_path.resolve(strict=True)
    descriptor = universe / "universe.json"
    if (not _within(universe, container) or not universe.is_dir()
            or _is_link(descriptor) or not _within(descriptor.resolve(), universe)
            or not descriptor.is_file()):
        raise DevEnvironmentError(f"Universe not found as a safe descriptor-backed source: {universe_id}")
    try:
        data = json.loads(descriptor.read_text(encoding="utf-8"))
        descriptor_id = str(data.get("universe_id") or universe.name)
    except (OSError, ValueError, AttributeError) as exc:
        raise DevEnvironmentError(f"Cannot read source universe descriptor: {descriptor}") from exc
    if _safe_universe_id(descriptor_id) != universe_id:
        raise DevEnvironmentError(f"Universe descriptor identity does not match folder: {universe_id}")
    return universe


def _source_workflow_ids(source_config: Path, source_data: dict, universe_id: str) -> list[str]:
    """Inventory source-local continuations so copied-owner reads stay inert."""
    from zet.services.config_service import ConfigService
    folders = ConfigService._base_folders_for_platform(source_data)
    def configured_path(value: str) -> Path:
        path = Path(ConfigService._normalize_path_value(value)).expanduser()
        return path if path.is_absolute() else source_config.parent / path
    source_queue = configured_path(folders["BaseAIQueuePath"])
    if _within(source_queue.resolve(), DEV_ROOT.resolve()):
        raise DevEnvironmentError("A development queue cannot be used as a live/test source.")
    storage = dict(source_data.get("Storage", {}))
    storage.update(source_data.get("StorageByPlatform", {}).get(ConfigService._platform_name(), {}))
    storage_value = ConfigService._normalize_path_value(storage.get("Root") or "")
    if storage_value:
        source_storage = configured_path(storage_value)
    else:
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
        source_storage = Path(local) / "Zet" if local else Path.home() / ".local" / "share" / "Zet"
    state_value = Path(str(storage.get("QueueState", "AI_Queue"))).expanduser()
    state_root = state_value if state_value.is_absolute() else source_storage / state_value
    from zet.services.ai_queue_paths import queue_local_state_root
    producer_root = queue_local_state_root(source_queue, state_root=state_root)
    runtime = dict(source_data.get("Runtime", {}))
    runtime.update(source_data.get("RuntimeByPlatform", {}).get(ConfigService._platform_name(), {}))
    runtime_value = ConfigService._normalize_path_value(runtime.get("Root") or "")
    runtime_root = configured_path(runtime_value) if runtime_value else None
    local = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    recovery_base = runtime_root / "state" if runtime_root else local / "ZetRecovery"
    resources = {"library": str((configured_path(folders["BaseLibraryPath"]) / universe_id).resolve()),
                 "queue": str(source_queue.resolve()), "application": str(source_storage.resolve())}
    key = hashlib.sha256(json.dumps(resources, sort_keys=True).encode()).hexdigest()[:20]
    roots = (producer_root / "Workflows", recovery_base / "StorageRecovery" / key / "Workflows")
    result = set()
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.glob("*.json"):
            if _is_link(path) or not _within(path.resolve(), root.resolve()):
                continue
            try:
                before = path.stat()
                value = json.loads(path.read_text(encoding="utf-8"))
                after = path.stat()
            except (OSError, ValueError):
                continue
            if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                    or value.get("universe_id") != universe_id):
                continue
            work_id = str(value.get("id") or "")
            if work_id and value.get("status") in {"WAITING", "RUNNING", "PAUSED_STORAGE", "RECOVERING"}:
                result.add(work_id)
    return sorted(result)


def _source_pending_job_ids(source_config: Path, source_data: dict, universe_id: str) -> list[str]:
    """Hold source queue IDs referenced by copied owner records without copying the queue."""
    from zet.services.config_service import ConfigService
    folders = ConfigService._base_folders_for_platform(source_data)
    queue = Path(ConfigService._normalize_path_value(folders["BaseAIQueuePath"])).expanduser()
    if not queue.is_absolute():
        queue = source_config.parent / queue
    queue = queue.resolve()
    if _within(queue, DEV_ROOT.resolve()):
        raise DevEnvironmentError("A development queue cannot be used as a live/test source.")
    subscriber = str(source_data.get("AIProxy", {}).get("SubscriberId") or "zet")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", subscriber):
        raise DevEnvironmentError("Source AI_Proxy subscriber ID is invalid.")
    result = set()
    queue_root = queue / "File_Proxy"
    for state in ("Ask", "Running"):
        root = queue_root / state / subscriber
        if _is_link(root) or not _within(root.resolve(), queue.resolve()) or not root.is_dir():
            continue
        try:
            children = list(root.iterdir())
        except OSError:
            continue
        for task in children:
            if _is_link(task) or not _within(task.resolve(), root.resolve()) or not task.is_dir():
                continue
            manifest_path = task / "ask_manifest.json"
            if _is_link(manifest_path) or not _within(manifest_path.resolve(), task.resolve()):
                continue
            try:
                before = manifest_path.stat()
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                after = manifest_path.stat()
            except (OSError, ValueError):
                result.add(task.name)
                continue
            if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                    or not isinstance(manifest, dict)):
                result.add(task.name)
                continue
            manifest_universe = str(manifest.get("universe_id") or "")
            if manifest_universe and manifest_universe != universe_id:
                continue
            if str(manifest.get("ask_id") or task.name) != task.name:
                result.add(task.name)
                continue
            result.add(task.name)
    return sorted(result)


def _active_character_wizard_work_ids(universe: Path) -> list[str]:
    """Hold deterministic continuations named by copied running wizard sessions."""
    root = universe / "_state" / "CharacterWizard"
    if _is_link(root) or not _within(root.resolve(), universe.resolve()) or not root.is_dir():
        return []
    result = set()
    for path in root.glob("*/session.json"):
        if _is_link(path) or not _within(path.resolve(), root.resolve()):
            continue
        try:
            before = path.stat()
            session = json.loads(path.read_text(encoding="utf-8"))
            after = path.stat()
        except (OSError, ValueError):
            continue
        if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                or not isinstance(session, dict) or session.get("status") != "RUNNING"):
            continue
        attempt = session.get("attempt") or {}
        revision = attempt.get("id") if session.get("version") == 2 else session.get("revision")
        if revision:
            result.add("character_wizard_" + str(revision))
    return sorted(result)


def _active_saved_owner_work_ids(universe: Path) -> list[str]:
    """Hold continuations that active copied owner records can recreate on read."""
    result = set()
    patterns = (
        ("**/refinements/*/session.json", "refinement"),
        ("**/post_render_prompt/*/session.json", "post_render"),
        ("**/revisions/*.json", "template_revision"),
    )
    seen = set()
    for pattern, owner_kind in patterns:
        for path in universe.glob(pattern):
            try:
                resolved = path.resolve(strict=True)
                if (resolved in seen or _is_link(path) or not _within(resolved, universe.resolve())
                        or not path.is_file()):
                    continue
                seen.add(resolved)
                before = path.stat()
                record = json.loads(path.read_text(encoding="utf-8"))
                after = path.stat()
            except (OSError, ValueError):
                continue
            if ((before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns)
                    or not isinstance(record, dict)):
                continue
            if owner_kind == "template_revision":
                if (record.get("pipeline") != "character-assembly"
                        and record.get("status") == "PROPOSING" and record.get("version") == 2
                        and record.get("revision_id")):
                    result.add("template_" + str(record["revision_id"]))
                continue
            session_id = str(record.get("session_id") or "")
            if not re.fullmatch(r"[0-9a-f]{32}", session_id):
                continue
            if owner_kind == "refinement" and "attempts" in record and isinstance(record.get("analysis"), dict):
                for attempt in record.get("attempts", []):
                    if isinstance(attempt, dict) and attempt.get("status") == "QUEUED" and attempt.get("id"):
                        result.add("refinement_" + str(attempt["id"]))
                analysis = record["analysis"]
                if analysis.get("status") == "RUNNING" and analysis.get("id"):
                    result.add("refinement_" + str(analysis["id"]))
            if owner_kind != "post_render":
                continue
            status = record.get("status")
            if status == "ANALYZING":
                result.add("post_analyze_" + session_id + "_" + str(record.get("round", 0)))
            if status == "TRIAL_RUNNING":
                for attempt in (record.get("trial") or {}).get("attempts", []):
                    if isinstance(attempt, dict) and attempt.get("status") == "QUEUED":
                        identity = attempt.get("workflow_key") or attempt.get("id")
                        if identity:
                            result.add("post_render_" + str(identity))
            if (record.get("kind") == "costume" and status == "TRIAL_READY"
                    and not (record.get("trial") or {}).get("assessment")):
                trial_id = str((record.get("trial") or {}).get("id") or "")
                if trial_id:
                    result.add("costume_assess_" + trial_id)
    return sorted(result)


def _active_character_container_job_ids(container: dict) -> list[str]:
    active = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
    result = set()
    for board in (container.get("boards") or {}).values():
        if not isinstance(board, dict):
            continue
        candidates = board.get("candidates") or {}
        if not isinstance(candidates, dict):
            continue
        for candidate in candidates.values():
            if not isinstance(candidate, dict) or candidate.get("status") not in active:
                continue
            for key in ("ask_id", "reserved_ask_id"):
                if candidate.get(key):
                    result.add(str(candidate[key]))
    return sorted(result)


def _active_narrative_job_ids(universe: Path) -> list[str]:
    """Read active Narrative job IDs from owner records without opening the app."""
    root = universe / "NarrativeStories"
    if not root.is_dir():
        return []
    result = set()
    for path in root.glob("*/*/*/target.json"):
        if _is_link(path) or not _within(path.resolve(), root.resolve()):
            continue
        try:
            before = path.stat()
            record = json.loads(path.read_text(encoding="utf-8"))
            after = path.stat()
        except (OSError, ValueError):
            continue
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            continue
        for job in (record.get("jobs") or {}).values():
            if (isinstance(job, dict) and job.get("status") in
                    {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"} and job.get("id")):
                result.add(str(job["id"]))
    return sorted(result)


def _mark_incomplete(temp: Path, sid: str, universe_id: str, source_config: Path) -> None:
    """Make a failed first copy safely identifiable for agent-controlled reset."""
    if temp.is_dir():
        marker = {"version": 1, "session_id": sid, "universe_id": universe_id,
                  "source_config": str(source_config), "status": "incomplete",
                  "files": []}
        (temp / "session.json").write_text(json.dumps(marker, indent=2), encoding="utf-8")


def _toml_key(value: str) -> str:
    return value if re.fullmatch(r"[A-Za-z0-9_-]+", value) else json.dumps(value, ensure_ascii=False)


def _toml_value(value) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value == value and abs(value) != float("inf"):
        return repr(value)
    if isinstance(value, list) and all(not isinstance(item, dict) for item in value):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    raise DevEnvironmentError(f"Unsupported value in copied runtime settings: {type(value).__name__}")


def _toml_table_lines(path: tuple[str, ...], table: dict) -> list[str]:
    scalar_items = [(key, value) for key, value in table.items() if not isinstance(value, dict)]
    nested_items = [(key, value) for key, value in table.items() if isinstance(value, dict)]
    lines = ["[" + ".".join(_toml_key(item) for item in path) + "]"]
    lines.extend(f"{_toml_key(key)} = {_toml_value(value)}" for key, value in scalar_items)
    for key, value in nested_items:
        lines.extend([""] + _toml_table_lines((*path, key), value))
    return lines


def _write_dev_config(path: Path, source_data: dict, *, library: Path, queue: Path,
                      storage: Path, runtime: Path) -> list[str]:
    """Keep provider/model behavior while replacing all source-owned destinations."""
    lines = [
        "[Runtime]", 'Role = "development"', f"Root = {_toml_value(str(runtime))}",
        f"StatePath = {_toml_value(str(runtime / 'state'))}", "DevHoldCopiedJobs = true", "",
        "[BaseFolders]", f"BaseLibraryPath = {_toml_value(str(library))}",
        'BaseCharacterPath = "Characters"', 'BaseAssetPath = "Assets"',
        'BasePipelinePath = "PipelineCandidates"', f"BaseAIQueuePath = {_toml_value(str(queue))}", "",
        "[Storage]", f"Root = {_toml_value(str(storage))}", 'Indexes = "Indexes"',
        'QueueState = "QueueState"', 'MigrationState = "MigrationState"',
        'WorkflowState = "WorkflowState"', "", "[AIProxy]", 'SubscriberId = "zet"',
    ]
    settings_tables = ("PromptCondense", "AIModels", "LLMRoles", "LocalRender", "StableMatrix",
                       "ComfyUI", "Zine", "Turnaround", "AIHarvest", "Render", "AIPromptAnalysis")
    missing = []
    for name in settings_tables:
        value = source_data.get(name)
        if value is None:
            continue
        if not isinstance(value, dict):
            raise DevEnvironmentError(f"Source {name} settings must be a TOML table.")
        value = dict(value)
        if name == "AIHarvest":
            value.pop("ArchivePath", None)
        for key in (("PromptFile",) if name == "PromptCondense" else
                    ("InstructionsFile",) if name == "AIPromptAnalysis" else ()):
            setting_path = value.get(key)
            if isinstance(setting_path, str) and Path(setting_path).expanduser().is_absolute():
                missing.append(f"external config path {name}.{key} was not imported: {setting_path}")
                value.pop(key)
        if not value:
            continue
        lines.extend([""] + _toml_table_lines((name,), value))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return missing


def validate_session_config(config, session: Path | None = None) -> Path:
    """Check the complete write boundary before loading or operating a Dev session."""
    runtime = Path(config.runtime_root).expanduser().resolve()
    if runtime.parent != RUNTIME_ROOT.resolve() or not re.fullmatch(r"[A-Za-z0-9]{1,24}", runtime.name):
        raise DevEnvironmentError("Dev runtime must be a direct child of the fixed runtime root.")
    expected_session = (SESSION_ROOT / runtime.name).resolve()
    if expected_session.parent != SESSION_ROOT.resolve():
        raise DevEnvironmentError("Dev session cannot be a link outside the sessions root.")
    if session is not None and session.resolve() != expected_session:
        raise DevEnvironmentError("Dev config is outside its matching session.")
    if config.runtime_role != "development" or not config.dev_hold_copied_jobs:
        raise DevEnvironmentError("Dev sessions require development role and copied-job preparation.")
    expected = {
        "base_library_path": expected_session / "lib",
        "base_character_path": expected_session / "lib" / "Characters",
        "base_asset_path": expected_session / "lib" / "Assets",
        "base_pipeline_path": expected_session / "lib" / "PipelineCandidates",
        "base_ai_queue_path": expected_session / "q",
        "storage_root": expected_session / "app",
        "runtime_state_path": runtime / "state",
    }
    for name, destination in expected.items():
        if (destination.resolve() != destination
                or Path(getattr(config, name)).expanduser().resolve() != destination):
            raise DevEnvironmentError(f"Dev {name} must use its private session destination: {destination}")
    if config.ai_proxy_subscriber_id != "zet":
        raise DevEnvironmentError("Dev sessions require the private zet subscriber.")
    archive = Path(config.ai_harvest_archive_path)
    if archive.is_absolute() or ".." in archive.parts:
        raise DevEnvironmentError("Dev harvest archives must stay in the private queue.")
    return expected_session


def _publish_session(temp: Path, session: Path, source_data: dict) -> Path:
    """Publish final paths, then validate before granting launch readiness."""
    manifest = _read_json(temp / "session.json")
    runtime = RUNTIME_ROOT / manifest["session_id"]
    _write_dev_config(temp / "config.toml", source_data, library=session / "lib",
                      queue=session / "q", storage=session / "app", runtime=runtime)
    for item in manifest["files"]:
        # Focused staging prunes the catalog after its backup. Other copied
        # bytes already have a verified hash from _copy_file.
        if Path(item["destination"]).name == "catalog.sqlite3":
            item["size"] = os.stat(_io_path(Path(item["destination"]))).st_size
            item["sha256"] = _hash(Path(item["destination"]))
        item["destination"] = str(session / Path(item["destination"]).relative_to(temp))
    manifest["status"] = "incomplete"
    _write_json(temp / "session.json", manifest)
    session.parent.mkdir(parents=True, exist_ok=True)
    temp.rename(session)
    from zet.services.config_service import ConfigService
    ConfigService.load(session / "config.toml")
    manifest["status"] = "ready"
    _write_json(session / "session.json", manifest)
    return session


def _activation_path(config) -> Path:
    validate_session_config(config)
    root = Path(getattr(config, "runtime_root", "") or "").expanduser().resolve()
    if root.parent != RUNTIME_ROOT.resolve():
        raise DevEnvironmentError("Activation requires the fixed C: dev runtime root.")
    session = (SESSION_ROOT / root.name).resolve()
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("The active development session manifest is missing.")
    session_data = json.loads(marker.read_text(encoding="utf-8"))
    if session_data.get("session_id") != root.name or session_data.get("version") != 1:
        raise DevEnvironmentError("Development session identity does not match its runtime.")
    return root / "dev-activation.json"


def _active_ids(config, key: str) -> set[str]:
    path = _activation_path(config)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return set()
    if value.get("version") != 1 or not isinstance(value.get(key, []), list):
        raise DevEnvironmentError(f"Invalid dev activation record: {path}")
    return {str(item) for item in value.get(key, []) if str(item)}


def active_job_ids(config) -> set[str]:
    return _active_ids(config, "job_ids")


def staged_job_ids(config) -> set[str]:
    return _session_ids(config, "staged_jobs")


def held_job_ids(config) -> set[str]:
    return staged_job_ids(config) | _session_ids(config, "held_jobs")


def active_work_ids(config) -> set[str]:
    return _active_ids(config, "workflow_ids")


def staged_work_ids(config) -> set[str]:
    return _session_ids(config, "staged_workflows")


def held_work_ids(config) -> set[str]:
    return _session_ids(config, "held_workflows")


def _session_ids(config, key: str) -> set[str]:
    """Read staged source IDs from the marked session, without granting activation."""
    runtime = Path(getattr(config, "runtime_root", "") or "").expanduser().resolve()
    if runtime.parent != RUNTIME_ROOT.resolve():
        raise DevEnvironmentError("Development session runtime is outside the fixed C: root.")
    session = (SESSION_ROOT / runtime.name).resolve()
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("The active development session manifest is missing.")
    value = json.loads(marker.read_text(encoding="utf-8"))
    if (value.get("version") != 1 or value.get("session_id") != runtime.name
            or not isinstance(value.get(key, []), list)):
        raise DevEnvironmentError(f"Invalid dev session manifest: {marker}")
    return {str(item) for item in value.get(key, []) if str(item)}


def activate(config, *, job_id: str = "", workflow_id: str = "") -> Path:
    activation_path = _activation_path(config)
    with _session_operation_lock(activation_path.parent.name):
        return _activate_session(config, job_id=job_id, workflow_id=workflow_id)


def _activate_session(config, *, job_id: str = "", workflow_id: str = "") -> Path:
    if not getattr(config, "dev_hold_copied_jobs", False):
        raise DevEnvironmentError("Job activation is available only in a held dev session.")
    if not job_id and not workflow_id:
        raise DevEnvironmentError("Specify a copied job ID or workflow ID to activate.")
    path = _activation_path(config)
    session = validate_session_config(config)
    manifest = _read_json(session / "session.json")
    if (manifest.get("status") != "ready" or manifest.get("prepared_at")
            or manifest.get("zet_pid") or manifest.get("proxy_pid")):
        raise DevEnvironmentError("Activate copied work only before the first launch of a ready, stopped session.")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        value = {"version": 1, "job_ids": [], "workflow_ids": []}
    if value.get("version") != 1:
        raise DevEnvironmentError(f"Invalid dev activation record: {path}")
    value.setdefault("job_ids", [])
    value.setdefault("workflow_ids", [])
    from zet.services.atomic_file_service import write_json_atomic
    # An interrupted activation may already have installed a private Ask. It
    # must never become visible to a launched proxy without the final marker.
    manifest["status"] = "incomplete"
    write_json_atomic(session / "session.json", manifest)
    if job_id and job_id not in value["job_ids"]:
        _activate_staged_job(config, job_id)
    if workflow_id and workflow_id not in value["workflow_ids"]:
        _activate_staged_workflow(config, workflow_id)
    for key, item in (("job_ids", job_id), ("workflow_ids", workflow_id)):
        if item and item not in value[key]:
            value[key].append(item)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(path, value)
    manifest["status"] = "ready"
    write_json_atomic(session / "session.json", manifest)
    return path


def _activate_staged_job(config, job_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", job_id):
        raise DevEnvironmentError("Invalid copied job ID.")
    runtime = Path(config.runtime_root).resolve()
    if runtime.parent != RUNTIME_ROOT.resolve():
        raise DevEnvironmentError("Activation requires the fixed C: dev runtime root.")
    session = (SESSION_ROOT / runtime.name).resolve()
    if not _within(session, SESSION_ROOT.resolve()) or not (session / "session.json").is_file():
        raise DevEnvironmentError("The active development session manifest is missing.")
    session_data = json.loads((session / "session.json").read_text(encoding="utf-8"))
    if job_id not in session_data.get("staged_jobs", []):
        raise DevEnvironmentError(f"Job {job_id} has no staged source bundle in this dev session.")
    evidence = (session / "evidence" / "jobs" / job_id).resolve()
    if not _within(evidence, session) or not (evidence / "task" / "job.json").is_file():
        raise DevEnvironmentError("The staged job evidence is incomplete.")
    source_universe = Path(session_data["source_universe"]).resolve()
    destination_universe = (session / "lib" / str(session_data["universe_id"])).resolve()
    task = evidence / "task"
    manifest_path = task / "ask_manifest.json"
    ask_manifest = _read_json(manifest_path)
    if ask_manifest.get("universe_id") != session_data.get("universe_id"):
        raise DevEnvironmentError("Staged job belongs to a different universe.")
    from zet.services.dev_environment_preparation import rebase_document
    def rebase(value):
        return rebase_document(value, source_universe, destination_universe, runtime)
    queue = Path(config.base_ai_queue_path).resolve()
    ask_root = queue / "File_Proxy" / "Ask" / str(config.ai_proxy_subscriber_id)
    destination_task = ask_root / job_id
    if destination_task.exists():
        raise DevEnvironmentError(f"Dev queue already contains job {job_id}; refusing to replace it.")
    ask_root.mkdir(parents=True, exist_ok=True)
    temporary_task = ask_root / f".{job_id}.{uuid.uuid4().hex}.staging"
    for base, dirs, names in os.walk(_io_path(task), followlinks=False):
        base_path = Path(_from_io_path(base))
        for name in dirs + names:
            item = base_path / name
            if _is_link(item) or not _within(item.resolve(), task.resolve()):
                raise DevEnvironmentError(f"Staged job evidence contains a linked or escaping path: {item}")
    shutil.copytree(_io_path(task), _io_path(temporary_task))
    queue = Path(config.base_ai_queue_path).resolve()
    from zet.services.storage_path_service import StoragePathService
    from zet.services.ai_queue_paths import queue_local_state_root
    state_root = queue_local_state_root(queue, state_root=StoragePathService(config).queue_state)
    jobs_root = state_root / "Jobs"
    job_record_path = jobs_root / (hashlib.sha256(job_id.encode()).hexdigest() + ".json")
    record_file = evidence / "producer-record.json"
    record = rebase(_read_json(record_file)) if record_file.is_file() else None
    route_file = evidence / "route.json"
    route = rebase(_read_json(route_file)) if route_file.is_file() else None
    job_manifest_path = temporary_task / "job.json"
    producer_record_created = False
    try:
        for base, _, names in os.walk(_io_path(temporary_task), followlinks=False):
            base_path = Path(_from_io_path(base))
            for name in names:
                if not name.casefold().endswith(".json"):
                    continue
                path = base_path / name
                if _is_link(path) or not _within(path.resolve(), temporary_task.resolve()):
                    raise DevEnvironmentError(f"Private queue copy contains a linked or escaping path: {path}")
                _write_json(path, rebase(_read_json(path)))
        job_manifest = _read_json(job_manifest_path)
        if job_manifest.get("job_id") != job_id:
            raise DevEnvironmentError("Staged job envelope identity changed.")
        job_manifest["subscriber_id"] = str(config.ai_proxy_subscriber_id)
        job_manifest["producer_id"] = socket.gethostname()
        job_manifest["files"] = _proxy_inventory(temporary_task)
        _write_json(job_manifest_path, job_manifest)
        if job_manifest.get("route_required") and route is None:
            raise DevEnvironmentError("Staged job requires a producer route that was not copied.")
        route_root = state_root / "Routes"
        route_destination = route_root / f"{job_id}.json"
        if job_record_path.exists() or (route is not None and route_destination.exists()):
            raise DevEnvironmentError(f"Dev producer state already contains job {job_id}.")
        jobs_root.mkdir(parents=True, exist_ok=True)
        from zet.repositories.ai_job_repository import AIJobRepository
        ask_manifest = _read_json(temporary_task / "ask_manifest.json")
        if record is not None and (record.get("ask_id") != job_id
                                   or record.get("universe_id") != session_data["universe_id"]):
            raise DevEnvironmentError("Staged producer record identity changed.")
        # Reproduction is a fresh private execution, not the source's harvest or
        # recovery state. Keep its rebound request but rebuild inventory/status.
        AIJobRepository(state_root).register(job_id, ask_manifest, job_manifest,
                                            (record or {}).get("request"))
        producer_record_created = True
        if route is not None:
            route_root.mkdir(parents=True, exist_ok=True)
            _write_json(route_destination, route)
        os.replace(_io_path(temporary_task), _io_path(destination_task))
    except BaseException:
        shutil.rmtree(_io_path(temporary_task), ignore_errors=True)
        if producer_record_created:
            job_record_path.unlink(missing_ok=True)
            from zet.repositories.ai_job_repository import AIJobRepository
            AIJobRepository(state_root).metadata.invalidate(job_record_path)
        if route is not None:
            (state_root / "Routes" / f"{job_id}.json").unlink(missing_ok=True)
        raise


def _activate_staged_workflow(config, workflow_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", workflow_id):
        raise DevEnvironmentError("Invalid copied workflow ID.")
    runtime = Path(config.runtime_root).resolve()
    if runtime.parent != RUNTIME_ROOT.resolve():
        raise DevEnvironmentError("Activation requires the fixed C: dev runtime root.")
    session = (SESSION_ROOT / runtime.name).resolve()
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("The active development session manifest is missing.")
    session_data = json.loads(marker.read_text(encoding="utf-8"))
    if workflow_id not in session_data.get("staged_workflows", []):
        raise DevEnvironmentError(f"Workflow {workflow_id} has no staged continuation record.")
    evidence = (session / "evidence" / "workflows" / f"{workflow_id}.json").resolve()
    if not _within(evidence, session) or not evidence.is_file():
        raise DevEnvironmentError("The staged continuation record is missing.")
    record = json.loads(evidence.read_text(encoding="utf-8"))
    if record.get("id") != workflow_id or record.get("universe_id") != session_data.get("universe_id"):
        raise DevEnvironmentError("Staged continuation identity does not match the selected session.")
    request_ids = {str(item) for item in record.get("request_ids", []) if str(item)}
    workflow_evidence = session_data.get("workflow_evidence", {}).get(workflow_id, {})
    pending_request_ids = set(workflow_evidence.get("pending_request_ids", request_ids))
    staged_jobs = set(session_data.get("staged_jobs", []))
    activated_jobs = active_job_ids(config)
    if pending_request_ids - staged_jobs or pending_request_ids - activated_jobs:
        raise DevEnvironmentError("Continuation references pending requests that were not staged and explicitly activated.")
    from dataclasses import replace
    from zet.services.dev_environment_preparation import rebase_document
    source_universe = Path(session_data["source_universe"]).resolve()
    destination_universe = (session / "lib" / str(session_data["universe_id"])).resolve()
    record = rebase_document(record, source_universe, destination_universe, runtime)
    from zet.services.storage_health_service import recovery_root
    destination = recovery_root(replace(config, base_library_path=str(destination_universe))) / "Workflows" / f"{workflow_id}.json"
    if destination.exists():
        raise DevEnvironmentError(f"Dev continuation state already contains workflow {workflow_id}.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{workflow_id}.{uuid.uuid4().hex}.staging")
    temporary.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    temporary.replace(destination)


def _within(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with open(_io_path(path), "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _io_path(path: Path) -> str:
    """Use Win32 extended paths so deep saved asset names survive staging."""
    value = os.path.abspath(str(path))
    if os.name != "nt" or value.startswith("\\\\?\\"):
        return value
    if value.startswith("\\\\"):
        return "\\\\?\\UNC\\" + value[2:]
    return "\\\\?\\" + value


def _is_link(path: Path) -> bool:
    """Detect symbolic links and Windows junctions without following either."""
    value = _io_path(Path(path))
    is_junction = getattr(os.path, "isjunction", None)
    return os.path.islink(value) or bool(is_junction and is_junction(value))


def _from_io_path(value: str) -> str:
    if value.startswith("\\\\?\\UNC\\"):
        return "\\\\" + value[8:]
    if value.startswith("\\\\?\\"):
        return value[4:]
    return value


def _read_json(path: Path) -> dict:
    with open(_io_path(path), "r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise DevEnvironmentError(f"Expected a JSON object: {path}")
    return value


def _write_json(path: Path, value: dict) -> None:
    os.makedirs(_io_path(path.parent), exist_ok=True)
    with open(_io_path(path), "w", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")


def _copy_file(source: Path, destination: Path, *, reason: str = "required reproduction input",
               on_copy=None) -> dict:
    os.makedirs(_io_path(destination.parent), exist_ok=True)
    before = os.stat(_io_path(source))
    if source.name == "catalog.sqlite3":
        src = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
        try:
            dst = sqlite3.connect(destination)
            try:
                src.backup(dst)
                check = dst.execute("PRAGMA integrity_check").fetchone()[0]
                if check != "ok":
                    raise DevEnvironmentError(f"Copied catalog failed integrity_check: {destination}")
            finally:
                dst.close()
        finally:
            src.close()
    else:
        shutil.copy2(_io_path(source), _io_path(destination))
    after = os.stat(_io_path(source))
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        try:
            os.unlink(_io_path(destination))
        except FileNotFoundError:
            pass
        raise DevEnvironmentError(f"Source changed while staging: {source}")
    item = {"source": str(source), "destination": str(destination), "reason": reason,
            "size": os.stat(_io_path(destination)).st_size, "sha256": _hash(destination)}
    if on_copy is not None:
        on_copy(item)
    return item


def _copy_error(source: Path, destination: Path, exc: OSError) -> DevEnvironmentError:
    paths = (source, destination)
    long_component = next((part for path in paths for part in path.parts if len(part) > 255), "")
    if long_component:
        cause = f"one path component is {len(long_component)} characters (Windows limit is typically 255)"
    elif os.name == "nt" and any(len(str(path)) >= 260 for path in paths):
        cause = "the full path exceeds the legacy 260-character limit; extended-path I/O was attempted"
    else:
        cause = "the filesystem rejected the path"
    return DevEnvironmentError(f"Cannot stage source '{source}' to destination '{destination}': {cause}: {exc}")


def _proxy_inventory(folder: Path) -> list[dict[str, str | int]]:
    records = []
    for base, dirs, names in os.walk(_io_path(folder), followlinks=False):
        base_path = Path(_from_io_path(base))
        if any(_is_link(base_path / name) for name in dirs):
            raise DevEnvironmentError(f"Private queue inventory contains a linked directory: {base_path}")
        dirs[:] = sorted(dirs)
        for name in names:
            path = base_path / name
            if name == "job.json":
                continue
            if _is_link(path):
                raise DevEnvironmentError(f"Private queue inventory contains a linked file: {path}")
            records.append({"path": path.relative_to(folder).as_posix(),
                            "size": os.stat(_io_path(path)).st_size, "sha256": _hash(path)})
    return sorted(records, key=lambda item: str(item["path"]))


def _catalog_subset(path: Path, asset_ids: set[str], reference_keys: set[str]) -> dict:
    """Keep referenced assets and their relational catalog closure in a copied DB."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        present = {row[0] for row in db.execute("SELECT asset_id FROM assets")}
        asset_ids.intersection_update(present)
        set_ids = set()
        entity_ids = set()
        variant_ids = set()
        facet_ids = set()
        changed = True
        while changed:
            before = (len(asset_ids), len(reference_keys), len(set_ids), len(entity_ids), len(variant_ids), len(facet_ids))
            for row in db.execute("SELECT reference_key,asset_id,set_id FROM logical_references"):
                if row["reference_key"] in reference_keys or row["asset_id"] in asset_ids:
                    reference_keys.add(row["reference_key"])
                    if row["asset_id"]: asset_ids.add(row["asset_id"])
                    if row["set_id"]: set_ids.add(row["set_id"])
            if asset_ids:
                marks = ",".join("?" for _ in asset_ids)
                preferred = db.execute(f"SELECT preferred_reference_key FROM assets WHERE asset_id IN ({marks})",
                                       tuple(asset_ids))
                reference_keys.update(row[0] for row in preferred if row[0])
            if entity_ids:
                marks = ",".join("?" for _ in entity_ids)
                set_ids.update(row[0] for row in db.execute(
                    f"SELECT set_id FROM reference_sets WHERE entity_id IN ({marks})", tuple(entity_ids)))
                related = db.execute(
                    f"SELECT source_entity_id,target_entity_id FROM entity_relations "
                    f"WHERE source_entity_id IN ({marks}) OR target_entity_id IN ({marks})",
                    tuple(entity_ids) + tuple(entity_ids))
                for source_id, target_id in related:
                    entity_ids.update((source_id, target_id))
            if set_ids:
                marks = ",".join("?" for _ in set_ids)
                asset_ids.update(row[0] for row in db.execute(f"SELECT asset_id FROM reference_set_assets WHERE set_id IN ({marks})", tuple(set_ids)))
            if asset_ids:
                marks = ",".join("?" for _ in asset_ids)
                entity_ids.update(row[0] for row in db.execute(f"SELECT entity_id FROM asset_entities WHERE asset_id IN ({marks})", tuple(asset_ids)))
                facet_ids.update(row[0] for row in db.execute(f"SELECT facet_id FROM asset_facets WHERE asset_id IN ({marks})", tuple(asset_ids)))
                asset_refs = db.execute(f"SELECT derived_from_asset_id,replacement_for_asset_id FROM assets WHERE asset_id IN ({marks})", tuple(asset_ids))
                for source_id, replacement_id in asset_refs:
                    asset_ids.update(item for item in (source_id, replacement_id) if item)
            if entity_ids:
                marks = ",".join("?" for _ in entity_ids)
                variant_ids.update(row[0] for row in db.execute(f"SELECT variant_id FROM variants WHERE entity_id IN ({marks})", tuple(entity_ids)))
            after = (len(asset_ids), len(reference_keys), len(set_ids), len(entity_ids), len(variant_ids), len(facet_ids))
            changed = after != before
        keep = {"asset_ids": asset_ids, "entity_ids": entity_ids, "variant_ids": variant_ids,
                "set_ids": set_ids, "facet_ids": facet_ids, "reference_keys": reference_keys}
        tables = [
            ("provenance", "asset_id", "asset_ids"), ("provenance", "source_asset_id", "asset_ids"),
            ("asset_usages", "asset_id", "asset_ids"), ("asset_usages", "reference_key", "reference_keys"),
            ("asset_tags", "asset_id", "asset_ids"), ("asset_facets", "asset_id", "asset_ids"),
            ("asset_facets", "facet_id", "facet_ids"), ("asset_entities", "asset_id", "asset_ids"),
            ("asset_entities", "entity_id", "entity_ids"), ("asset_entities", "variant_id", "variant_ids"),
            ("reference_set_assets", "asset_id", "asset_ids"), ("reference_set_assets", "set_id", "set_ids"),
            ("legacy_image_references", "asset_id", "asset_ids"),
            ("variant_name_aliases", "variant_id", "variant_ids"), ("variant_name_aliases", "entity_id", "entity_ids"),
            ("entity_name_aliases", "entity_id", "entity_ids"), ("entity_relations", "source_entity_id", "entity_ids"),
            ("entity_relations", "target_entity_id", "entity_ids"), ("variants", "variant_id", "variant_ids"),
            ("variants", "entity_id", "entity_ids"),
            ("reference_sets", "set_id", "set_ids"), ("reference_sets", "entity_id", "entity_ids"),
            ("logical_references", "reference_key", "reference_keys"), ("logical_references", "asset_id", "asset_ids"),
            ("assets", "asset_id", "asset_ids"), ("entities", "entity_id", "entity_ids"), ("facets", "facet_id", "facet_ids"),
        ]
        db.execute("BEGIN")
        for table, column, key in tables:
            ids = keep[key]
            if not ids:
                db.execute(f"DELETE FROM {table}")
            else:
                marks = ",".join("?" for _ in ids)
                db.execute(f"DELETE FROM {table} WHERE {column} NOT IN ({marks})", tuple(ids))
        descriptor_owners = {"entity": entity_ids, "variant": variant_ids,
                             "set": set_ids, "asset": asset_ids}
        for owner_type, owner_ids in descriptor_owners.items():
            if owner_ids:
                marks = ",".join("?" for _ in owner_ids)
                db.execute("DELETE FROM descriptors WHERE owner_type=? AND owner_id NOT IN (" + marks + ")",
                           (owner_type, *owner_ids))
            else:
                db.execute("DELETE FROM descriptors WHERE owner_type=?", (owner_type,))
        keep_receipts = set()
        for operation_id, raw_ids in db.execute("SELECT operation_id,asset_ids_json FROM catalog_publication_receipts"):
            try:
                if asset_ids.intersection(json.loads(raw_ids)):
                    keep_receipts.add(operation_id)
            except (TypeError, ValueError):
                continue
        if keep_receipts:
            marks = ",".join("?" for _ in keep_receipts)
            db.execute(f"DELETE FROM catalog_publication_receipts WHERE operation_id NOT IN ({marks})", tuple(keep_receipts))
        else:
            db.execute("DELETE FROM catalog_publication_receipts")
        db.execute("COMMIT")
        return {key: len(value) for key, value in keep.items()}
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def _copy_catalog_images(catalog: Path, source: Path, destination: Path, missing: list,
                         *, on_copy=None) -> list[dict]:
    """Copy retained blobs and owned lock paths using the catalog's actual layout."""
    db = sqlite3.connect(catalog)
    try:
        rows = db.execute("SELECT asset_id,file_name,lock_owner,lock_path FROM assets").fetchall()
    finally:
        db.close()
    files = []
    copied = set()
    for asset_id, filename, lock_owner, lock_path in rows:
        filename = Path(filename).name
        stored_name = f"{asset_id}{filename}" if filename.startswith(".") else filename
        relative = Path(lock_path) if lock_owner and lock_path else Path("images") / stored_name
        blob = source / relative
        if (relative.is_absolute() or ".." in relative.parts or _is_link(blob)
                or not blob.resolve().is_relative_to(source) or not blob.is_file()):
            missing.append(f"catalog image {asset_id}: {relative}")
            continue
        if relative not in copied:
            files.append(_copy_file(blob, destination / relative,
                                    reason="referenced catalog image or locked candidate", on_copy=on_copy))
            copied.add(relative)
    return files


def stage_universe(source_config: Path, universe_id: str, *, session_id: str | None = None,
                   on_copy=None, exclude_deleted: bool = False) -> Path:
    session_id = session_id or uuid.uuid4().hex[:12]
    with _session_operation_lock(session_id):
        return _stage_universe(source_config, universe_id, session_id=session_id, on_copy=on_copy,
                               exclude_deleted=exclude_deleted)


def _stage_universe(source_config: Path, universe_id: str, *, session_id: str,
                    on_copy=None, exclude_deleted: bool = False) -> Path:
    """Copy one selected universe into an isolated persistent dev session.

    Source discovery reads TOML directly and never constructs ZetApp or runs a
    migration. The operation copies data and records a verified file manifest.
    """
    universe_id = _safe_universe_id(universe_id)
    source_config = source_config.expanduser().resolve(strict=True)
    source_data = tomllib.loads(source_config.read_text(encoding="utf-8"))
    _reject_development_source(source_data)
    from zet.services.config_service import ConfigService
    source_folders = ConfigService._base_folders_for_platform(source_data)
    source_base = Path(ConfigService._normalize_path_value(source_folders["BaseLibraryPath"])).expanduser()
    if not source_base.is_absolute():
        source_base = source_config.parent / source_base
    source_container = source_base.resolve(strict=True)
    candidate = _source_universe(source_container, universe_id)
    sid = session_id or uuid.uuid4().hex[:12]
    if not sid.isalnum() or len(sid) > 24:
        raise DevEnvironmentError("Session IDs must contain 1 to 24 letters or digits.")
    session = (SESSION_ROOT / sid).resolve()
    runtime = (RUNTIME_ROOT / sid).resolve()
    if _within(session, source_container) or _within(source_container, session):
        raise DevEnvironmentError("Dev destination overlaps the source library.")
    if session.exists() or runtime.exists():
        raise DevEnvironmentError(f"Dev session already exists: {sid}")
    temp = session.with_name("." + sid + ".staging")
    if temp.exists():
        raise DevEnvironmentError(f"Incomplete staging folder already exists: {temp}")
    (temp / "lib").mkdir(parents=True)
    (temp / "q").mkdir()
    (temp / "app").mkdir()
    files = []
    excluded_entries = []
    missing_dependencies = []
    try:
        def walk_error(exc: OSError) -> None:
            source = Path(_from_io_path(str(exc.filename or candidate)))
            try:
                relative = source.relative_to(candidate)
            except ValueError:
                relative = Path()
            destination = temp / "lib" / universe_id / relative
            raise _copy_error(source, destination, exc) from exc

        for base, dirs, names in os.walk(_io_path(candidate), followlinks=False, onerror=walk_error):
            base_path = Path(_from_io_path(base))
            safe_dirs = []
            for name in dirs:
                item = base_path / name
                if exclude_deleted and base_path == candidate and name.casefold() == "deleted":
                    excluded_entries.append({"path": name, "reason": "archived deletions omitted by request"})
                    continue
                if name.casefold() in _EXCLUDED_DIRS:
                    excluded_entries.append({"path": item.relative_to(candidate).as_posix(),
                                             "reason": "known derived cache directory"})
                    continue
                if _is_link(item):
                    relative = item.relative_to(candidate).as_posix()
                    excluded_entries.append({"path": relative, "reason": "symbolic link or junction not followed"})
                    missing_dependencies.append(f"linked source directory was not copied: {relative}")
                    continue
                safe_dirs.append(name)
            dirs[:] = safe_dirs
            for name in names:
                src = base_path / name
                if _is_link(src):
                    relative = src.relative_to(candidate).as_posix()
                    excluded_entries.append({"path": relative, "reason": "symbolic link or junction not followed"})
                    missing_dependencies.append(f"linked source file was not copied: {relative}")
                    continue
                if any(name.casefold().endswith(suffix) for suffix in _EXCLUDED_FILES):
                    excluded_entries.append({"path": src.relative_to(candidate).as_posix(),
                                             "reason": "runtime lock or SQLite sidecar"})
                    continue
                relative = src.relative_to(candidate)
                target = temp / "lib" / universe_id / relative
                try:
                    files.append(_copy_file(src, target, reason="selected universe fallback", on_copy=on_copy))
                except OSError as exc:
                    raise _copy_error(src, target, exc) from exc
        config = temp / "config.toml"
        library, queue, storage = (temp / x for x in ("lib", "q", "app"))
        runtime.mkdir(parents=True)
        proxy_root = runtime / "proxy"
        (proxy_root / "registry").mkdir(parents=True)
        (proxy_root / "runtime").mkdir(parents=True)
        config_missing = _write_dev_config(config, source_data, library=library, queue=queue,
                                           storage=storage, runtime=runtime)
        manifest = {"version": 1, "session_id": sid, "universe_id": universe_id,
                    "source_config": str(source_config), "source_universe": str(candidate),
                    "created_at": datetime.now(timezone.utc).isoformat(), "files": files,
                    "held_workflows": sorted(set(_source_workflow_ids(source_config, source_data, universe_id))
                                              | set(_active_character_wizard_work_ids(temp / "lib" / universe_id))
                                              | set(_active_saved_owner_work_ids(temp / "lib" / universe_id))),
                    "held_jobs": sorted(set(_active_narrative_job_ids(temp / "lib" / universe_id))
                                        | set(_source_pending_job_ids(source_config, source_data, universe_id))),
                    "excluded": {"derived_dirs": sorted(_EXCLUDED_DIRS), "active_file_suffixes": sorted(_EXCLUDED_FILES)},
                    "excluded_entries": excluded_entries,
                    "missing_dependencies": [*config_missing, *missing_dependencies],
                    "status": "ready", "worktree": "", "worktree_revision": "",
                    "proxy_root": str(proxy_root), "port": None}
        (temp / "session.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        # Load through the ordinary config validator before marking this session usable.
        return _publish_session(temp, session, source_data)
    except BaseException:
        _mark_incomplete(temp, sid, universe_id, source_config)
        raise


def stage_narrative_target(source_config: Path, universe_id: str, story_id: str,
                           scene_id: str, target_id: str, *, session_id: str | None = None,
                           on_copy=None) -> Path:
    session_id = session_id or uuid.uuid4().hex[:12]
    with _session_operation_lock(session_id):
        return _stage_narrative_target(source_config, universe_id, story_id, scene_id, target_id,
                                       session_id=session_id, on_copy=on_copy)


def _stage_narrative_target(source_config: Path, universe_id: str, story_id: str,
                            scene_id: str, target_id: str, *, session_id: str,
                            on_copy=None) -> Path:
    """Stage one Narrative target and referenced files with owner-level boundaries."""
    universe_id = _safe_universe_id(universe_id)
    from zet.repositories.narrative_repository import NarrativeRepository
    source_config = source_config.expanduser().resolve(strict=True)
    source_data = tomllib.loads(source_config.read_text(encoding="utf-8"))
    _reject_development_source(source_data)
    from zet.services.config_service import ConfigService
    folders = ConfigService._base_folders_for_platform(source_data)
    source_library = Path(ConfigService._normalize_path_value(folders["BaseLibraryPath"])).expanduser()
    if not source_library.is_absolute():
        source_library = source_config.parent / source_library
    universe = _source_universe(source_library.resolve(strict=True), universe_id)
    repository = NarrativeRepository(universe)
    records = [repository.path(story_id), repository.path(story_id, scene_id),
               repository.path(story_id, scene_id, target_id)]
    records = [path.resolve(strict=True) for path in records]
    if any(not _within(path, universe) for path in records):
        raise DevEnvironmentError("Narrative owner record resolves outside the selected universe.")
    documents = [json.loads(path.read_text(encoding="utf-8")) for path in records]
    selected = {*records, universe / "universe.json"}
    # Preserve only typed file references and catalog assets referenced by the
    # target records; opaque external paths are reported as missing dependencies.
    from zet.services.library_reference_service import _PATH_FIELDS, _OUTPUT_DESTINATION_FIELDS
    missing = []
    asset_ids: set[str] = set()
    reference_keys: set[str] = set()
    def walk(value, key=""):
        if isinstance(value, dict):
            for name, child in value.items():
                walk(child, name)
        elif isinstance(value, list):
            for child in value:
                walk(child, key)
        elif key in _PATH_FIELDS and key not in _OUTPUT_DESTINATION_FIELDS and isinstance(value, str) and value.strip():
            normalized = value.replace("\\", "/")
            dependency = Path(value).expanduser()
            if not dependency.is_absolute() and normalized.startswith(("Assets/", "Characters/", "ImageCatalog/", "NarrativeStories/", "PipelineCandidates/", "Stories/", "_state/", "images/")):
                dependency = universe / normalized
            dependency = dependency.resolve()
            if _within(dependency, universe) and dependency.is_file():
                selected.add(dependency)
            elif dependency.is_absolute():
                missing.append(value)
        elif isinstance(value, str) and key in {"asset_id", "source_asset_id", "reference_asset_id"}:
            asset_ids.add(value)
        elif isinstance(value, str) and key in {"reference_key", "preferred_reference_key"}:
            reference_keys.add(value)
    for document in documents:
        walk(document)
    catalog = universe / "catalog.sqlite3"
    if _is_link(catalog) or (catalog.exists() and not _within(catalog.resolve(), universe)):
        raise DevEnvironmentError("The source catalog resolves outside the selected universe.")
    catalog_counts = {}
    sid = session_id or uuid.uuid4().hex[:12]
    if not sid.isalnum() or len(sid) > 24:
        raise DevEnvironmentError("Session IDs must contain 1 to 24 letters or digits.")
    session = (SESSION_ROOT / sid).resolve()
    runtime = (RUNTIME_ROOT / sid).resolve()
    if (session.exists() or runtime.exists() or _within(session, source_library.resolve())
            or _within(source_library.resolve(), session)):
        raise DevEnvironmentError("Session exists or overlaps the source universe.")
    temp = session.with_name("." + sid + ".staging")
    temp.mkdir(parents=True)
    files = []
    try:
        for source in sorted(selected):
            relative = source.relative_to(universe)
            destination = temp / "lib" / universe_id / relative
            try:
                files.append(_copy_file(source, destination, reason="Narrative story/scene/target owner", on_copy=on_copy))
            except OSError as exc:
                raise _copy_error(source, destination, exc) from exc
        config, library = temp / "config.toml", temp / "lib"
        if catalog.is_file():
            db = sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)
            try:
                for asset_id in asset_ids:
                    if not db.execute("SELECT 1 FROM assets WHERE asset_id=?", (asset_id,)).fetchone():
                        missing.append(f"catalog asset {asset_id}")
                for reference_key in reference_keys:
                    if not db.execute("SELECT 1 FROM logical_references WHERE reference_key=?", (reference_key,)).fetchone():
                        missing.append(f"catalog reference {reference_key}")
                catalog_target = library / universe_id / "catalog.sqlite3"
                catalog_target.parent.mkdir(parents=True, exist_ok=True)
                files.append(_copy_file(catalog, catalog_target, reason="Narrative catalog dependency subset", on_copy=on_copy))
                catalog_counts = _catalog_subset(catalog_target, asset_ids, reference_keys)
                check_db = sqlite3.connect(catalog_target)
                try:
                    fk_errors = check_db.execute("PRAGMA foreign_key_check").fetchall()
                finally:
                    check_db.close()
                if fk_errors:
                    raise DevEnvironmentError(f"Focused catalog has foreign-key violations: {len(fk_errors)}")
                files.extend(_copy_catalog_images(catalog_target, universe, library / universe_id,
                                                   missing, on_copy=on_copy))
            finally:
                db.close()
        elif asset_ids or reference_keys:
            missing.append("catalog.sqlite3 is missing for referenced catalog records")
        queue, storage = temp / "q", temp / "app"
        queue.mkdir(); storage.mkdir(); runtime.mkdir(parents=True)
        (library / universe_id).mkdir(parents=True, exist_ok=True)
        copied_target = json.loads((library / universe_id / records[2].relative_to(universe)).read_text(encoding="utf-8"))
        missing.extend(_write_dev_config(config, source_data, library=library, queue=queue,
                                         storage=storage, runtime=runtime))
        (temp / "session.json").write_text(json.dumps({"version": 1, "session_id": sid,
            "universe_id": universe_id, "source_universe": str(universe), "source_config": str(source_config),
            "selector": {"kind": "narrative_target", "story_id": story_id, "scene_id": scene_id, "target_id": target_id},
            "files": files, "catalog_subset": catalog_counts,
            "missing_dependencies": missing,
            "held_jobs": sorted({str(job.get("id") or "") for job in copied_target.get("jobs", {}).values()
                                  if job.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
                                  and job.get("id")}),
            "status": "ready",
            "proxy_root": str(runtime / "proxy")}, indent=2), encoding="utf-8")
        return _publish_session(temp, session, source_data)
    except BaseException:
        _mark_incomplete(temp, sid, universe_id, source_config)
        raise


def stage_character_container(source_config: Path, universe_id: str, character: str,
                              phase: str, pipeline: str, costume: str = "", *,
                              session_id: str | None = None, on_copy=None) -> Path:
    session_id = session_id or uuid.uuid4().hex[:12]
    with _session_operation_lock(session_id):
        return _stage_character_container(source_config, universe_id, character, phase,
                                          pipeline, costume, session_id=session_id, on_copy=on_copy)


def _stage_character_container(source_config: Path, universe_id: str, character: str,
                               phase: str, pipeline: str, costume: str = "", *,
                               session_id: str, on_copy=None) -> Path:
    """Stage one character phase and its selected Asset Container dependencies."""
    universe_id = _safe_universe_id(universe_id)
    from urllib.parse import quote
    from zet.services.config_service import ConfigService
    from zet.services.character_asset_container_service import CharacterAssetContainerService
    if pipeline not in CharacterAssetContainerService.PIPELINES:
        raise DevEnvironmentError("Choose a supported character pipeline.")
    source_config = source_config.expanduser().resolve(strict=True)
    source_data = tomllib.loads(source_config.read_text(encoding="utf-8"))
    _reject_development_source(source_data)
    folders = ConfigService._base_folders_for_platform(source_data)
    library_text = ConfigService._normalize_path_value(folders["BaseLibraryPath"])
    source_container = Path(library_text).expanduser()
    if not source_container.is_absolute():
        source_container = source_config.parent / source_container
    source_container = source_container.resolve(strict=True)
    universe = _source_universe(source_container, universe_id)
    # Descriptor-backed universes bind character storage here in UniverseService.
    character_root = (universe / "Characters").resolve(strict=True)
    character_phase = (character_root / character / phase).resolve(strict=True)
    if not _within(character_phase, character_root) or not character_phase.is_dir():
        raise DevEnvironmentError("The selected character phase is unavailable in the source config.")
    values = [character, phase, pipeline, costume or "_"]
    encoded = [quote(str(value), safe="-_.") for value in values]
    container_file = (universe / "_state" / "CharacterAssetContainers" / encoded[0] / encoded[1]
                      / encoded[2] / encoded[3] / "container.json").resolve()
    if not _within(container_file, universe):
        raise DevEnvironmentError("Character Asset Container resolves outside the selected universe.")
    if not container_file.is_file():
        raise DevEnvironmentError("The selected Character Asset Container does not exist in the source universe.")
    container = json.loads(container_file.read_text(encoding="utf-8"))
    scope = container.get("scope") or {}
    if (scope.get("character") != character or scope.get("phase") != phase
            or scope.get("pipeline") != pipeline or str(scope.get("costume") or "") != costume):
        raise DevEnvironmentError("Character Asset Container identity does not match the selected scope.")
    selected: set[Path] = {container_file, universe / "universe.json"}
    missing: list[str] = []
    master = character_phase / "Character.md"
    if master.is_file():
        resolved_master = master.resolve()
        if _within(resolved_master, character_phase):
            selected.add(resolved_master)
        else:
            missing.append(str(master))
    asset_ids: set[str] = set()
    reference_keys: set[str] = set()
    from zet.services.library_reference_service import _PATH_FIELDS, _OUTPUT_DESTINATION_FIELDS
    library_roots = ("Assets/", "Characters/", "ImageCatalog/", "PipelineCandidates/", "_state/", "images/")
    def walk(value, key=""):
        if isinstance(value, dict):
            for name, child in value.items():
                walk(child, name)
        elif isinstance(value, list):
            for child in value:
                walk(child, key)
        elif isinstance(value, str) and key in _PATH_FIELDS and key not in _OUTPUT_DESTINATION_FIELDS and value.strip():
            path_text = value.replace("\\", "/")
            item = Path(value).expanduser()
            if not item.is_absolute() and path_text.startswith(library_roots):
                item = universe / path_text
            item = item.resolve()
            if _within(item, universe) and item.is_file():
                selected.add(item)
            elif item.is_absolute():
                missing.append(value)
        elif isinstance(value, str) and key in {"inventory_asset_id", "asset_id", "source_asset_id", "reference_asset_id"}:
            asset_ids.add(value)
        elif isinstance(value, str) and key in {"reference_key", "preferred_reference_key"}:
            reference_keys.add(value)
    walk(container)
    catalog = universe / "catalog.sqlite3"
    if _is_link(catalog) or (catalog.exists() and not _within(catalog.resolve(), universe)):
        raise DevEnvironmentError("The source catalog resolves outside the selected universe.")
    sid = session_id or uuid.uuid4().hex[:12]
    if not sid.isalnum() or len(sid) > 24:
        raise DevEnvironmentError("Session IDs must contain 1 to 24 letters or digits.")
    session = (SESSION_ROOT / sid).resolve()
    runtime = (RUNTIME_ROOT / sid).resolve()
    if (session.exists() or runtime.exists() or _within(session, source_container)
            or _within(source_container, session)):
        raise DevEnvironmentError("Dev session already exists or overlaps the source library.")
    temp = session.with_name("." + sid + ".staging")
    if temp.exists():
        raise DevEnvironmentError(f"Incomplete staging folder already exists: {temp}")
    temp.mkdir(parents=True)
    files = []
    catalog_counts = {}
    try:
        for source in sorted(selected):
            if source.is_relative_to(universe):
                destination = temp / "lib" / universe_id / source.relative_to(universe)
            else:
                destination = temp / "lib" / "Characters" / source.relative_to(character_root)
            try:
                files.append(_copy_file(source, destination, reason="Character Asset Container dependency", on_copy=on_copy))
            except OSError as exc:
                raise _copy_error(source, destination, exc) from exc
        if catalog.is_file():
            target = temp / "lib" / universe_id / "catalog.sqlite3"
            source_db = sqlite3.connect(catalog.as_uri() + "?mode=ro", uri=True)
            try:
                present = {row[0] for row in source_db.execute("SELECT asset_id FROM assets")}
                missing.extend(f"catalog asset {asset_id}" for asset_id in sorted(asset_ids - present))
                references = {row[0] for row in source_db.execute("SELECT reference_key FROM logical_references")}
                missing.extend(f"catalog reference {key}" for key in sorted(reference_keys - references))
            finally:
                source_db.close()
            files.append(_copy_file(catalog, target, reason="Character Asset Container catalog subset", on_copy=on_copy))
            catalog_counts = _catalog_subset(target, asset_ids, reference_keys)
            db = sqlite3.connect(target)
            try:
                if db.execute("PRAGMA foreign_key_check").fetchall():
                    raise DevEnvironmentError("Focused character catalog has foreign-key violations.")
            finally:
                db.close()
            files.extend(_copy_catalog_images(target, universe, temp / "lib" / universe_id,
                                               missing, on_copy=on_copy))
        elif asset_ids or reference_keys:
            missing.append("catalog.sqlite3 is missing for referenced catalog records")
        queue, storage = temp / "q", temp / "app"
        queue.mkdir(); storage.mkdir(); runtime.mkdir(parents=True)
        proxy_root = runtime / "proxy"
        proxy_root.mkdir(parents=True)
        config = temp / "config.toml"
        config_missing = _write_dev_config(config, source_data, library=temp / "lib", queue=queue,
                                           storage=storage, runtime=runtime)
        manifest = {"version": 1, "session_id": sid, "universe_id": universe_id,
                    "source_config": str(source_config), "source_universe": str(universe),
                    "selector": {"kind": "character_container", "character": character,
                                 "phase": phase, "pipeline": pipeline, "costume": costume},
                    "files": files, "catalog_subset": catalog_counts,
                    "held_jobs": _active_character_container_job_ids(container),
                    "missing_dependencies": [*missing, *config_missing],
                    "status": "ready", "proxy_root": str(proxy_root)}
        (temp / "session.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return _publish_session(temp, session, source_data)
    except BaseException:
        _mark_incomplete(temp, sid, universe_id, source_config)
        raise


def stage_job(source_config: Path, universe_id: str, job_id: str, *,
              session_id: str | None = None, session_path: Path | None = None,
              on_copy=None) -> Path:
    if session_path is None:
        session_id = session_id or uuid.uuid4().hex[:12]
        with _session_operation_lock(session_id):
            return _stage_job(source_config, universe_id, job_id, session_id=session_id,
                              on_copy=on_copy)
    session = session_path.expanduser().resolve(strict=True)
    with _session_operation_lock(_marked_session_id(session)):
        return _stage_job(source_config, universe_id, job_id, session_id=session_id,
                          session_path=session, on_copy=on_copy)


def _stage_job(source_config: Path, universe_id: str, job_id: str, *,
               session_id: str | None = None, session_path: Path | None = None,
               on_copy=None) -> Path:
    """Stage a full universe plus one inert pending proxy job bundle."""
    universe_id = _safe_universe_id(universe_id)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", job_id):
        raise DevEnvironmentError("Invalid source job ID.")
    source_config = source_config.expanduser().resolve(strict=True)
    source_data = tomllib.loads(source_config.read_text(encoding="utf-8"))
    _reject_development_source(source_data)
    from zet.services.config_service import ConfigService
    folders = ConfigService._base_folders_for_platform(source_data)
    source_queue = Path(ConfigService._normalize_path_value(folders["BaseAIQueuePath"])).expanduser()
    if not source_queue.is_absolute():
        source_queue = source_config.parent / source_queue
    source_queue = source_queue.resolve(strict=True)
    if _within(source_queue, DEV_ROOT.resolve()):
        raise DevEnvironmentError("A development queue cannot be used as a live/test source.")
    subscriber = str(source_data.get("AIProxy", {}).get("SubscriberId", "zet"))
    candidates = [(source_queue / "File_Proxy" / "Ask" / subscriber / job_id, "Ask"),
                  (source_queue / "File_Proxy" / "Running" / subscriber / job_id, "Running")]
    source_task, source_status = next(((path, status) for path, status in candidates
                                       if (path / "job.json").is_file()), (None, ""))
    if source_task is None:
        raise DevEnvironmentError("Selected job is not pending in the source Ask or Running queue.")
    if _is_link(source_task) or not _within(source_task.resolve(), source_queue.resolve()):
        raise DevEnvironmentError("Selected source queue job resolves outside its configured queue.")
    job_manifest = json.loads((source_task / "job.json").read_text(encoding="utf-8"))
    if job_manifest.get("job_id") != job_id:
        raise DevEnvironmentError("Source queue job identity does not match its directory.")
    ask_manifest = json.loads((source_task / "ask_manifest.json").read_text(encoding="utf-8"))
    if ask_manifest.get("universe_id") != universe_id:
        raise DevEnvironmentError("Selected queue job belongs to a different universe.")
    from zet.services.file_proxy_client import FileProxyClient
    if not FileProxyClient._inventory_complete(source_task, job_manifest.get("files")):
        raise DevEnvironmentError("Selected source job is changing or its saved input inventory is incomplete.")
    if session_path is not None:
        session = session_path.expanduser().resolve(strict=True)
        if not _within(session, SESSION_ROOT.resolve()) or not (session / "session.json").is_file():
            raise DevEnvironmentError("Appending a job requires a marked session beneath the dev root.")
        existing = json.loads((session / "session.json").read_text(encoding="utf-8"))
        if (existing.get("status") != "ready" or existing.get("prepared_at")
                or existing.get("zet_pid") or existing.get("proxy_pid") or existing.get("universe_id") != universe_id
                or existing.get("source_config") != str(source_config)):
            raise DevEnvironmentError("Selected job does not match the existing dev session source and universe.")
        if job_id in existing.get("staged_jobs", []):
            raise DevEnvironmentError(f"Job {job_id} is already staged in this session.")
        strategy = "existing_session"
    else:
        story_id = str(ask_manifest.get("narrative_story_id") or ask_manifest.get("story_id") or "")
        scene_id = str(ask_manifest.get("narrative_scene_id") or ask_manifest.get("scene_id") or "")
        target_id = str(ask_manifest.get("narrative_target_id") or ask_manifest.get("target_id") or "")
        if story_id and scene_id and target_id:
            strategy = "narrative_target"
            session = _stage_narrative_target(source_config, universe_id, story_id, scene_id, target_id,
                                             session_id=session_id, on_copy=on_copy)
        else:
            character = str(ask_manifest.get("character") or "")
            phase = str(ask_manifest.get("phase") or "")
            pipeline = str(ask_manifest.get("pipeline") or "")
            costume = str(ask_manifest.get("costume") or "")
            if character and phase and pipeline:
                strategy = "character_container"
                session = _stage_character_container(source_config, universe_id, character, phase,
                                                    pipeline, costume, session_id=session_id, on_copy=on_copy)
            else:
                strategy = "universe_fallback"
                session = _stage_universe(source_config, universe_id, session_id=session_id, on_copy=on_copy)
    session_manifest_path = session / "session.json"
    session_manifest = json.loads(session_manifest_path.read_text(encoding="utf-8"))
    from zet.services.atomic_file_service import write_json_atomic
    session_manifest["status"] = "incomplete"
    write_json_atomic(session_manifest_path, session_manifest)
    evidence = session / "evidence" / "jobs" / job_id
    target_task = evidence / "task"
    target_task.mkdir(parents=True)
    copied = []
    try:
        inventory_paths = [source_task.joinpath(*Path(str(item["path"])).parts)
                           for item in job_manifest.get("files", [])]
        source_files = sorted(set(inventory_paths + [source_task / "job.json"]))
        for path in source_files:
            if _is_link(path) or not path.resolve().is_relative_to(source_task.resolve()):
                raise DevEnvironmentError(f"Source job contains a linked or escaping file: {path}")
            if not path.is_file():
                raise DevEnvironmentError(f"A listed source job file is missing: {path}")
            destination = target_task / path.relative_to(source_task)
            try:
                copied.append(_copy_file(path, destination, reason="held pending proxy job bundle", on_copy=on_copy))
            except OSError as exc:
                raise _copy_error(path, destination, exc) from exc
        if not FileProxyClient._inventory_complete(target_task, job_manifest.get("files")):
            raise DevEnvironmentError("Copied source job failed its saved input inventory verification.")
        storage = source_data.get("Storage", {})
        platform_storage = source_data.get("StorageByPlatform", {}).get(ConfigService._platform_name(), {})
        storage = {**storage, **platform_storage}
        storage_text = ConfigService._normalize_path_value(storage.get("Root") or "")
        if storage_text:
            source_storage = Path(storage_text).expanduser()
            if not source_storage.is_absolute():
                source_storage = source_config.parent / source_storage
        else:
            local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
            source_storage = Path(local) / "Zet" if local else Path.home() / ".local" / "share" / "Zet"
        queue_state = Path(str(storage.get("QueueState", "AI_Queue"))).expanduser()
        state_root = queue_state if queue_state.is_absolute() else source_storage / queue_state
        from zet.services.ai_queue_paths import queue_local_state_root
        source_local = queue_local_state_root(source_queue, state_root=state_root)
        digest = hashlib.sha256(job_id.encode()).hexdigest() + ".json"
        record = source_local / "Jobs" / digest
        if record.is_file():
            if _is_link(record) or not _within(record.resolve(), source_local.resolve()):
                raise DevEnvironmentError("Source producer record resolves outside its local queue state.")
            copied.append(_copy_file(record, evidence / "producer-record.json",
                                     reason="producer-local job identity and collection state", on_copy=on_copy))
        route = source_local / "Routes" / f"{job_id}.json"
        if route.is_file():
            if _is_link(route) or not _within(route.resolve(), source_local.resolve()):
                raise DevEnvironmentError("Source producer route resolves outside its local queue state.")
            copied.append(_copy_file(route, evidence / "route.json",
                                     reason="producer-local output route for held job", on_copy=on_copy))
        session_manifest["files"].extend(copied)
        session_manifest["selector"] = {"kind": "pending_job", "job_id": job_id,
                                         "staging_strategy": strategy,
                                         "fallback_reason": ("Saved job manifest did not identify a supported focused owner."
                                                             if strategy == "universe_fallback" else "")}
        session_manifest.setdefault("staged_jobs", []).append(job_id)
        if job_id not in session_manifest.setdefault("held_jobs", []):
            session_manifest["held_jobs"].append(job_id)
        for workflow_record in session_manifest.get("workflow_evidence", {}).values():
            request_ids = [str(item) for item in workflow_record.get(
                "pending_request_ids", workflow_record.get("request_ids", []))]
            workflow_record["missing_dependencies"] = [
                f"pending workflow request {request_id} has no staged queue bundle"
                for request_id in request_ids if request_id not in session_manifest["staged_jobs"]]
        session_manifest["missing_dependencies"] = [
            item for item in session_manifest.get("missing_dependencies", [])
            if not (item.startswith("pending workflow request ")
                    and item.endswith(" has no staged queue bundle")
                    and item.removeprefix("pending workflow request ").removesuffix(" has no staged queue bundle")
                    in session_manifest["staged_jobs"])]
        missing_job = []
        if job_manifest.get("route_required") and not (evidence / "route.json").is_file():
            missing_job.append("producer route is missing")
        workflow_id = str(ask_manifest.get("workflow_id") or "")
        if workflow_id and workflow_id not in session_manifest.get("staged_workflows", []):
            missing_job.append(f"saved workflow continuation {workflow_id} was not staged")
        session_manifest.setdefault("job_evidence", {})[job_id] = {
            "status": source_status, "source_queue": str(source_queue),
            "source_task": str(source_task), "source_producer_state": str(source_local),
            "copied_files": len(copied), "held": True,
            "workflow_id": workflow_id,
            "missing_dependencies": missing_job,
        }
        session_manifest.setdefault("missing_dependencies", []).extend(
            f"job {job_id}: {item}" for item in missing_job)
        session_manifest["status"] = "ready"
        write_json_atomic(session_manifest_path, session_manifest)
        return session
    except BaseException:
        raise


def stage_workflow(source_config: Path, universe_id: str, workflow_id: str, *,
                   session_id: str | None = None, session_path: Path | None = None,
                   on_copy=None) -> Path:
    if session_path is None:
        session_id = session_id or uuid.uuid4().hex[:12]
        with _session_operation_lock(session_id):
            return _stage_workflow(source_config, universe_id, workflow_id,
                                   session_id=session_id, on_copy=on_copy)
    session = session_path.expanduser().resolve(strict=True)
    with _session_operation_lock(_marked_session_id(session)):
        return _stage_workflow(source_config, universe_id, workflow_id, session_id=session_id,
                               session_path=session, on_copy=on_copy)


def _stage_workflow(source_config: Path, universe_id: str, workflow_id: str, *,
                    session_id: str | None = None, session_path: Path | None = None,
                    on_copy=None) -> Path:
    """Stage a saved continuation record inertly with its owning universe."""
    universe_id = _safe_universe_id(universe_id)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", workflow_id):
        raise DevEnvironmentError("Invalid source workflow ID.")
    source_config = source_config.expanduser().resolve(strict=True)
    source_data = tomllib.loads(source_config.read_text(encoding="utf-8"))
    _reject_development_source(source_data)
    from zet.services.config_service import ConfigService
    folders = ConfigService._base_folders_for_platform(source_data)
    source_library = Path(ConfigService._normalize_path_value(folders["BaseLibraryPath"])).expanduser()
    if not source_library.is_absolute():
        source_library = source_config.parent / source_library
    source_queue = Path(ConfigService._normalize_path_value(folders["BaseAIQueuePath"])).expanduser()
    if not source_queue.is_absolute():
        source_queue = source_config.parent / source_queue
    source_queue = source_queue.resolve(strict=True)
    if _within(source_queue, DEV_ROOT.resolve()):
        raise DevEnvironmentError("A development queue cannot be used as a live/test source.")
    storage = dict(source_data.get("Storage", {}))
    storage.update(source_data.get("StorageByPlatform", {}).get(ConfigService._platform_name(), {}))
    storage_text = ConfigService._normalize_path_value(storage.get("Root") or "")
    if storage_text:
        source_storage = Path(storage_text).expanduser()
        if not source_storage.is_absolute():
            source_storage = source_config.parent / source_storage
    else:
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME")
        source_storage = Path(local) / "Zet" if local else Path.home() / ".local" / "share" / "Zet"
    queue_state = Path(str(storage.get("QueueState", "AI_Queue"))).expanduser()
    queue_state_root = queue_state if queue_state.is_absolute() else source_storage / queue_state
    from zet.services.ai_queue_paths import queue_local_state_root
    producer_root = queue_local_state_root(source_queue, state_root=queue_state_root)
    runtime = dict(source_data.get("Runtime", {}))
    runtime.update(source_data.get("RuntimeByPlatform", {}).get(ConfigService._platform_name(), {}))
    runtime_text = ConfigService._normalize_path_value(runtime.get("Root") or "")
    runtime_root = Path(runtime_text).expanduser() if runtime_text else None
    local = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    recovery_base = runtime_root / "state" if runtime_root else local / "ZetRecovery"
    resources = {"library": str((source_library / universe_id).resolve()), "queue": str(source_queue.resolve()),
                 "application": str(source_storage.resolve())}
    key = hashlib.sha256(json.dumps(resources, sort_keys=True).encode()).hexdigest()[:20]
    recovery_root = recovery_base / "StorageRecovery" / key
    candidates = [(producer_root / "Workflows" / f"{workflow_id}.json",
                   producer_root / "Workflows"),
                  (recovery_root / "Workflows" / f"{workflow_id}.json",
                   recovery_root / "Workflows")]
    records = []
    for path, root in candidates:
        if _is_link(path) or not _within(path.resolve(), root.resolve()):
            continue
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if value.get("id") == workflow_id and value.get("universe_id") == universe_id:
            records.append((str(value.get("updated_at") or ""), path, value))
    if not records:
        raise DevEnvironmentError("Saved continuation was not found for this universe.")
    _, source_record, record = max(records, key=lambda item: item[0])
    if record.get("status") not in {"WAITING", "RUNNING", "PAUSED_STORAGE", "RECOVERING"}:
        raise DevEnvironmentError("Only an active saved continuation can be staged for execution.")
    if session_path is not None:
        session = session_path.expanduser().resolve(strict=True)
        if not _within(session, SESSION_ROOT.resolve()) or not (session / "session.json").is_file():
            raise DevEnvironmentError("Appending a workflow requires a marked dev session.")
        existing = json.loads((session / "session.json").read_text(encoding="utf-8"))
        if (existing.get("status") != "ready" or existing.get("prepared_at")
                or existing.get("zet_pid") or existing.get("proxy_pid") or existing.get("universe_id") != universe_id
                or existing.get("source_config") != str(source_config)):
            raise DevEnvironmentError("Selected workflow does not match the existing dev session source and universe.")
        if workflow_id in existing.get("staged_workflows", []):
            raise DevEnvironmentError(f"Workflow {workflow_id} is already staged in this session.")
    else:
        session = _stage_universe(source_config, universe_id, session_id=session_id, on_copy=on_copy)
    evidence = session / "evidence" / "workflows" / f"{workflow_id}.json"
    marker = session / "session.json"
    manifest = json.loads(marker.read_text(encoding="utf-8"))
    from zet.services.atomic_file_service import write_json_atomic
    manifest["status"] = "incomplete"
    write_json_atomic(marker, manifest)
    try:
        copied = _copy_file(source_record, evidence, reason="saved continuation state", on_copy=on_copy)
        manifest["files"].append(copied)
        manifest["selector"] = {"kind": "workflow_continuation", "workflow_id": workflow_id,
                                 "staging_strategy": "universe_fallback"}
        manifest.setdefault("staged_workflows", []).append(workflow_id)
        if workflow_id not in manifest.setdefault("held_workflows", []):
            manifest["held_workflows"].append(workflow_id)
        request_ids = list(dict.fromkeys(str(item) for item in record.get("request_ids", []) if str(item)))
        subscriber = str(source_data.get("AIProxy", {}).get("SubscriberId", "zet"))
        pending_request_ids = []
        for request_id in request_ids:
            for state in ("Ask", "Running"):
                task = source_queue / "File_Proxy" / state / subscriber / request_id
                if not task.is_dir():
                    continue
                if _is_link(task) or not _within(task.resolve(), source_queue.resolve()):
                    raise DevEnvironmentError(f"Pending workflow request resolves outside its source queue: {request_id}")
                manifest_path = task / "job.json"
                if _is_link(manifest_path) or not _within(manifest_path.resolve(), source_queue.resolve()):
                    raise DevEnvironmentError(f"Pending workflow request resolves outside its source queue: {request_id}")
                try:
                    job_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    continue
                if job_manifest.get("job_id") == request_id:
                    pending_request_ids.append(request_id)
                    break
        replay_request_ids = [item for item in request_ids if item not in pending_request_ids]
        missing = [f"pending workflow request {item} has no staged queue bundle"
                   for item in pending_request_ids]
        manifest.setdefault("missing_dependencies", []).extend(missing)
        manifest.setdefault("workflow_evidence", {})[workflow_id] = {
            "source_record": str(source_record), "request_ids": request_ids,
            "pending_request_ids": pending_request_ids,
            "replay_request_ids": replay_request_ids,
            "missing_dependencies": missing, "held": True,
        }
        manifest["status"] = "ready"
        write_json_atomic(marker, manifest)
    except BaseException:
        raise
    return session


def reset_session(session: Path) -> None:
    session = session.expanduser().resolve()
    marker = session / "session.json"
    if not marker.is_file():
        raise DevEnvironmentError("Refusing to remove a directory without a dev session marker.")
    sid = str(_read_json(marker).get("session_id") or "")
    with _session_operation_lock(sid):
        _reset_session_locked(session)


def _reset_session_locked(session: Path) -> None:
    session = session.expanduser().resolve()
    runtime_base = RUNTIME_ROOT.resolve()
    if not _within(session, SESSION_ROOT.resolve()) or session == SESSION_ROOT.resolve():
        raise DevEnvironmentError("Refusing to remove a path outside the dev session root.")
    marker = session / "session.json"
    if not marker.is_file():
        raise DevEnvironmentError("Refusing to remove a directory without a dev session marker.")
    data = json.loads(marker.read_text(encoding="utf-8"))
    sid = str(data.get("session_id", ""))
    incomplete_temp = (session.name == f".{sid}.staging"
                       and data.get("status") == "incomplete")
    if sid != session.name and not incomplete_temp:
        raise DevEnvironmentError("Session marker ID does not match its directory.")
    runtime = (runtime_base / sid).resolve()
    if not _within(runtime, runtime_base) or runtime == runtime_base:
        raise DevEnvironmentError("Unsafe dev runtime path.")
    if not incomplete_temp:
        stop_session(session)
    shutil.rmtree(_io_path(session))
    shutil.rmtree(_io_path(runtime), ignore_errors=True)


def _process_command(pid: int) -> str:
    if os.name == "nt":
        query = f"$p=Get-CimInstance Win32_Process -Filter 'ProcessId={pid}'; if ($p) {{ $p.CommandLine }}"
        result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query],
                                capture_output=True, text=True, timeout=10)
        if result.returncode:
            raise DevEnvironmentError(f"Cannot inspect process {pid}: {result.stderr.strip()}")
        return result.stdout.strip()
    try:
        return Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
    except FileNotFoundError:
        return ""


def _powershell_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def stop_session(session: Path) -> None:
    session = session.expanduser().resolve(strict=True)
    marker = session / "session.json"
    if not marker.is_file():
        raise DevEnvironmentError("Stop requires a marked session beneath the dev root.")
    sid = str(_read_json(marker).get("session_id") or "")
    with _session_operation_lock(sid):
        _stop_session_locked(session)


def _stop_session_locked(session: Path) -> None:
    session = session.expanduser().resolve(strict=True)
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("Stop requires a marked session beneath the dev root.")
    manifest = json.loads(marker.read_text(encoding="utf-8"))
    sid = str(manifest.get("session_id", ""))
    if sid != session.name:
        raise DevEnvironmentError("Session marker ID does not match its directory.")
    proxy_root = (RUNTIME_ROOT / sid / "proxy").resolve()
    if Path(manifest.get("proxy_root", "")).resolve() != proxy_root:
        raise DevEnvironmentError("Recorded AI_Proxy root does not match the fixed dev runtime.")
    expected = {"zet_pid": str((session / "config.toml").resolve()),
                "proxy_pid": str((proxy_root / "runtime-config.json").resolve())}
    active = []
    for key, needle in expected.items():
        pid = manifest.get(key)
        if not pid:
            continue
        command = _process_command(int(pid))
        if not command:
            continue
        if needle.casefold() not in command.casefold():
            raise DevEnvironmentError(f"Recorded PID {pid} now belongs to another process; refusing to stop it.")
        active.append((int(pid), needle))
    for pid, needle in active:
        if os.name == "nt":
            literal = _powershell_literal(needle)
            query = (f"$p=Get-CimInstance Win32_Process -Filter 'ProcessId={pid}'; "
                     f"if (!$p -or $p.CommandLine.IndexOf({literal},[StringComparison]::OrdinalIgnoreCase) -lt 0) "
                     f"{{ exit 3 }}; & taskkill.exe /PID {pid} /T /F; exit $LASTEXITCODE")
            stopped = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query],
                                     capture_output=True, text=True, timeout=15)
            if stopped.returncode:
                raise DevEnvironmentError(f"Could not stop verified dev process {pid}: {stopped.stderr.strip()}")
        else:
            os.kill(pid, signal.SIGTERM)
    manifest.pop("zet_pid", None)
    manifest.pop("proxy_pid", None)
    manifest["stopped_at"] = datetime.now(timezone.utc).isoformat()
    manifest["status"] = "ready"
    marker.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def launch_session(session: Path, worktree: Path) -> dict:
    session = session.expanduser().resolve(strict=True)
    marker = session / "session.json"
    if not marker.is_file():
        raise DevEnvironmentError("Launch requires a marked session under the dev root.")
    sid = str(_read_json(marker).get("session_id") or "")
    with _session_operation_lock(sid):
        return _launch_session_locked(session, worktree)


def _launch_session_locked(session: Path, worktree: Path) -> dict:
    session = session.expanduser().resolve(strict=True)
    worktree = worktree.expanduser().resolve(strict=True)
    marker = session / "session.json"
    if not _within(session, SESSION_ROOT.resolve()) or not marker.is_file():
        raise DevEnvironmentError("Launch requires a marked session under the dev root.")
    manifest = json.loads(marker.read_text(encoding="utf-8"))
    if manifest.get("status") not in {"ready", "stopped"}:
        raise DevEnvironmentError("The dev session is not ready.")
    if str(manifest.get("session_id", "")) != session.name:
        raise DevEnvironmentError("Session marker ID does not match its directory.")
    if manifest.get("zet_pid") or manifest.get("proxy_pid"):
        raise DevEnvironmentError("Stop the existing dev session before launching it again.")
    if not (worktree / "zet" / "web" / "app.py").is_file():
        raise DevEnvironmentError("Selected worktree does not contain Zet's web app.")
    root_result = subprocess.run(["git", "-C", str(worktree), "rev-parse", "--show-toplevel"],
                                 capture_output=True, text=True, timeout=10)
    if root_result.returncode or Path(root_result.stdout.strip()).resolve() != worktree:
        raise DevEnvironmentError("Selected code root is not the root of a Git worktree.")
    listing = subprocess.run(["git", "-C", str(worktree), "worktree", "list", "--porcelain"],
                             capture_output=True, text=True, timeout=10)
    registered = {Path(line[9:]).resolve() for line in listing.stdout.splitlines()
                  if line.startswith("worktree ")}
    if listing.returncode or worktree not in registered:
        raise DevEnvironmentError("Selected code root is not a registered Git worktree.")
    from zet.services.config_service import ConfigService
    config_path = session / "config.toml"
    config = ConfigService.load(config_path)
    if config.runtime_role != "development" or not config.dev_hold_copied_jobs:
        raise DevEnvironmentError("Dev session config must use development role and copied-job hold.")
    validate_session_config(config, session)
    if Path(manifest["proxy_root"]).resolve() != (RUNTIME_ROOT / session.name / "proxy").resolve():
        raise DevEnvironmentError("Recorded AI_Proxy root does not match the private session.")
    from zet.services.dev_environment_preparation import prepare_copied_work
    prepare_copied_work(session, config, manifest, worktree)
    # Linked worktrees need not be siblings of the installed AI_Proxy checkout.
    common = subprocess.run(["git", "-C", str(worktree), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True, timeout=10, check=True)
    default_proxy = Path(common.stdout.strip()).parent.parent / "AI_Proxy"
    proxy_project = Path(os.environ.get("AI_PROXY_PROJECT_ROOT", str(default_proxy))).resolve(strict=True)
    proxy_revision = subprocess.run(["git", "-C", str(proxy_project), "rev-parse", "HEAD"],
                                    capture_output=True, text=True, timeout=10)
    proxy_status = subprocess.run(["git", "-C", str(proxy_project), "status", "--porcelain"],
                                  capture_output=True, text=True, timeout=10)
    if proxy_revision.returncode or proxy_status.returncode:
        raise DevEnvironmentError("Cannot record the installed AI_Proxy checkout state.")
    zet_python_default = worktree / ".venv" / "Scripts" / "python.exe" if os.name == "nt" else worktree / ".venv" / "bin" / "python"
    zet_python = Path(os.environ.get("ZET_DEV_PYTHON", str(zet_python_default))).resolve(strict=True)
    proxy_root = Path(manifest["proxy_root"]).resolve()
    proxy_python_default = proxy_project / ".venv" / "Scripts" / "python.exe" if os.name == "nt" else proxy_project / ".venv" / "bin" / "python"
    proxy_python = Path(os.environ.get("AI_PROXY_PYTHON", str(proxy_python_default))).resolve(strict=True)
    for interpreter, directory, label in ((zet_python, worktree, "worktree Zet"),
                                          (proxy_python, proxy_project, "installed AI_Proxy")):
        probe = subprocess.run([str(interpreter), "-c", "import sys; assert sys.version_info.major == 3"],
                               cwd=directory, capture_output=True, text=True, timeout=10)
        if probe.returncode:
            raise DevEnvironmentError(f"{label} interpreter is not a working Python 3 runtime: {probe.stderr.strip()}")
    registry = proxy_root / "registry"
    registry.mkdir(parents=True, exist_ok=True)
    workers = {name: {"backend": provider, "command": [str(proxy_python), "-m", "file_proxy.ai_worker", "--provider", provider],
                      "working_directory": str(proxy_project), "timeout_seconds": 7600}
               for name, provider in (("ai_ollama", "ollama"), ("ai_codex", "codex"), ("ai_comfyui", "comfyui"))}
    # Staged immutable envelopes can predate the native AI_Proxy worker IDs.
    # Keep their existing Zet adapters available inside this private session.
    workers["ollama"] = {"backend": "ollama",
                         "command": [str(zet_python), "-m", "AI_Manager.ollama_proxy_worker"],
                         "working_directory": str(worktree), "timeout_seconds": 7600}
    workers["local_image"] = {"backend": "comfyui",
                              "command": [str(zet_python), "-m", "AI_Manager.local_image_proxy_worker",
                                          "--config", str(config_path)],
                              "working_directory": str(worktree), "timeout_seconds": 7600}
    (registry / "zet.json").write_text(json.dumps({"subscriber_id": "zet", "workers": workers}, indent=2), encoding="utf-8")
    runtime_config = proxy_root / "runtime-config.json"
    runtime_config.write_text(json.dumps({"runtime_dir": str(proxy_root / "runtime"),
        "managed_comfyui": {"enabled": False, "upstream": config.comfyui_server_url}}, indent=2), encoding="utf-8")
    (proxy_root / "runtime").mkdir(parents=True, exist_ok=True)
    queue = Path(config.base_ai_queue_path)
    validation = subprocess.run([str(proxy_python), "-m", "file_proxy.cli", "--root", str(queue),
        "--registry-dir", str(registry), "--runtime-config", str(runtime_config), "validate-subscriber", "zet"],
        cwd=proxy_project, capture_output=True, text=True, timeout=20)
    if validation.returncode:
        raise DevEnvironmentError(validation.stderr.strip() or validation.stdout.strip() or "AI_Proxy registry validation failed.")
    revision_result = subprocess.run(["git", "-C", str(worktree), "rev-parse", "HEAD"],
                                     capture_output=True, text=True, timeout=10)
    if revision_result.returncode:
        raise DevEnvironmentError("Cannot identify the selected worktree revision.")
    status_result = subprocess.run(["git", "-C", str(worktree), "status", "--porcelain"],
                                   capture_output=True, text=True, timeout=10)
    if status_result.returncode:
        raise DevEnvironmentError("Cannot inspect the selected worktree's dirty state.")
    port_socket = socket.socket()
    port_socket.bind(("127.0.0.1", 0))
    port = port_socket.getsockname()[1]
    port_socket.close()
    http_socket = socket.socket()
    http_socket.bind(("127.0.0.1", 0))
    http_port = http_socket.getsockname()[1]
    http_socket.close()
    dev_config_text = config_path.read_text(encoding="utf-8")
    dev_config_text = re.sub(r'(?m)^HttpBaseURL\s*=\s*"[^"]*"\s*\r?\n', "", dev_config_text)
    dev_config_text = dev_config_text.replace('SubscriberId = "zet"',
        f'SubscriberId = "zet"\nHttpBaseURL = "http://127.0.0.1:{http_port}"')
    config_path.write_text(dev_config_text, encoding="utf-8")
    log_path = proxy_root / "ai-proxy.log"
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    proxy = None
    app = None
    env = os.environ.copy()
    env["ZET_CONFIG_PATH"] = str(config_path)
    env["ZET_WEB_PORT"] = str(port)
    env["PYTHONPATH"] = str(worktree) + os.pathsep + env.get("PYTHONPATH", "")
    try:
        with log_path.open("ab") as log:
            proxy = subprocess.Popen([str(proxy_python), "-m", "file_proxy.cli", "--root", str(queue),
                "--registry-dir", str(registry), "--runtime-config", str(runtime_config), "run", "--external-comfyui",
                "--http-listen-host", "127.0.0.1", "--http-listen-port", str(http_port)],
                cwd=proxy_project, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)
        with (proxy_root / "zet.log").open("ab") as zet_log:
            app = subprocess.Popen([str(zet_python),
                "-B", "-m", "zet.web.app", "--config", str(config_path), "--host", "127.0.0.1", "--port", str(port)],
                cwd=worktree, env=env, stdout=zet_log, stderr=subprocess.STDOUT, creationflags=flags)
        deadline = time.monotonic() + 30
        ready = False
        while time.monotonic() < deadline:
            if proxy.poll() is not None:
                raise DevEnvironmentError(f"AI_Proxy exited during Zet startup; inspect {log_path}.")
            if app.poll() is not None:
                raise DevEnvironmentError(f"Worktree Zet exited during startup; inspect {proxy_root / 'zet.log'}.")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as response:
                    ready = response.status < 500
                    if ready:
                        break
            except (urllib.error.URLError, TimeoutError, OSError):
                time.sleep(0.5)
        if not ready:
            raise DevEnvironmentError(f"Worktree Zet did not become ready; inspect {proxy_root / 'zet.log'}.")
        manifest.update(worktree=str(worktree), worktree_revision=revision_result.stdout.strip(),
                        worktree_dirty=bool(status_result.stdout.strip()), port=port,
                        proxy_project=str(proxy_project), proxy_revision=proxy_revision.stdout.strip(),
                        proxy_dirty=bool(proxy_status.stdout.strip()),
                        proxy_pid=proxy.pid, zet_pid=app.pid, status="running",
                        launched_at=datetime.now(timezone.utc).isoformat())
        from zet.services.atomic_file_service import write_json_atomic
        write_json_atomic(marker, manifest)
    except BaseException:
        for process in (app, proxy):
            if process is not None and process.poll() is None:
                if os.name == "nt":
                    subprocess.run(["taskkill.exe", "/PID", str(process.pid), "/T", "/F"],
                                   capture_output=True, timeout=15, creationflags=flags)
                else:
                    process.terminate()
        for process in (app, proxy):
            if process is not None:
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
        raise
    return {"session": str(session), "url": f"http://127.0.0.1:{port}", "zet_pid": app.pid, "proxy_pid": proxy.pid}

