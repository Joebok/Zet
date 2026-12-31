"""Read-only discovery and file primitives for selective library backups."""
from __future__ import annotations

from contextlib import closing
import hashlib
import json
import sqlite3
from pathlib import Path
import shutil
import time

from zet.scripts.backup_image_manifest import eligible_images

OMIT_DIRS = {"Archived", "Archive", "ArchivedImages", "OrphanedImages", "Trash",
             "AI_Queue", "Zet_File_Proxy_State", "__pycache__", "attempts",
             "history", "exports", "video-export-work", "refinements",
             "PipelineCandidates", "_backup", "backups", "Locked_Backups",
             "CharacterWizard", "CostumeWizard", "RecentRenders",
             "interviews",
             "NarrativeRevisions", "NarrativeStoryboards", "NarrativeBoardBackups", "NarrativeStoryWizards",
             "ImageReconstruction", "PromptRewriteJobs",
             "ImagePromptJobs", "GeneralChat"}
OMIT_DIR_NAMES = {name.casefold() for name in OMIT_DIRS}
KEEP_SUFFIXES = {".json", ".md", ".txt", ".sqlite3", ".db"}

def digest(path: Path) -> tuple[str, int]:
    sha = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            sha.update(chunk)
            size += len(chunk)
    return sha.hexdigest(), size


def source_fingerprint(path: Path) -> dict:
    stat = path.stat()
    result = {"size": stat.st_size, "mtime_ns": stat.st_mtime_ns,
              "device": stat.st_dev, "file_id": stat.st_ino}
    if path.name == "catalog.sqlite3":
        wal = path.with_name(path.name + "-wal")
        if wal.exists():
            wal_stat = wal.stat()
            result["wal"] = [wal_stat.st_size, wal_stat.st_mtime_ns,
                             wal_stat.st_dev, wal_stat.st_ino]
    return result


def stage_file(source: Path, target: Path) -> tuple[str, int]:
    before = source.stat()
    if source.name != "catalog.sqlite3":
        shutil.copyfile(source, target)
        after = source.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise OSError(f"Source changed while copying: {source}")
        return digest(target)
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True,
                                 timeout=2)) as original:
        with closing(sqlite3.connect(target)) as snapshot:
            deadline = time.monotonic() + 30
            def check_deadline(_status, _remaining, _total):
                if time.monotonic() > deadline:
                    raise TimeoutError(f"Catalog snapshot timed out: {source}")
            original.backup(snapshot, pages=100, sleep=0.05, progress=check_deadline)
            result = snapshot.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise sqlite3.DatabaseError(f"Catalog snapshot failed integrity_check: {result}")
    return digest(target)


def universes(source: Path) -> list[Path]:
    if (source / "universe.json").is_file():
        return [source]
    found = sorted((path for path in source.iterdir()
                    if path.is_dir() and (path / "universe.json").is_file()),
                   key=lambda path: path.name.casefold())
    if not found and any((source / name).is_dir()
                         for name in ("Characters", "Assets", "Stories", "images")):
        return [source]
    if not found:
        raise ValueError(f"No Zet universe found under {source}")
    return found


def ensure_no_pending_publications(source: Path) -> None:
    for universe in universes(source):
        for journal in universe.rglob("*.inventory-journal"):
            if journal.is_file():
                raise ValueError(f"Inventory publication is pending recovery: {journal}")


def selected_image_generation_outputs(universe: Path) -> dict[str, set[Path]]:
    """Resolve completed selected Image Generation children owned by a request."""
    image_generation = universe / "_state" / "ImageGeneration"
    boards = [image_generation / "workspace.json",
              *(image_generation.glob("assets/*.json") if image_generation.is_dir() else ())]
    outputs = {}
    for record_path in boards:
        if not record_path.is_file():
            continue
        value = json.loads(record_path.read_text(encoding="utf-8"))
        for board in (value, value.get("final_board")):
            if not isinstance(board, dict):
                continue
            selected = board.get("selected_slot")
            slots = board.get("slots") or []
            if not isinstance(selected, int) or not 0 <= selected < len(slots) or not slots[selected]:
                continue
            assignment = slots[selected]
            request_id = assignment.get("requestId")
            index = assignment.get("index")
            if not isinstance(request_id, str) or not request_id or type(index) is not int or index < 0:
                continue
            request_root = (image_generation / request_id).resolve()
            if request_root.parent != image_generation.resolve():
                raise ValueError(f"Selected Image Generation request escapes its workspace: {request_id}")
            job_path = request_root / "job.json"
            if not job_path.is_file():
                continue
            job = json.loads(job_path.read_text(encoding="utf-8"))
            images = job.get("images") or []
            if index >= len(images) or not isinstance(images[index], dict):
                continue
            filename = images[index].get("filename")
            if not isinstance(filename, str) or not filename:
                continue
            request_root = job_path.parent.resolve()
            output = (request_root / filename).resolve()
            if not output.is_relative_to(request_root):
                raise ValueError(f"Selected Image Generation output escapes its request: {output}")
            if not output.is_file():
                raise FileNotFoundError(f"Selected Image Generation output is missing: {output}")
            outputs.setdefault(request_id, set()).add(output)
    return outputs


def selected_workspace_images(source: Path, report=None) -> set[Path]:
    """Resolve completed selected and locked images from current workspace records."""
    images = set()
    report = report or (lambda _scope, _error: None)

    def read_record(record_path: Path) -> dict:
        try:
            value = json.loads(record_path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                raise ValueError("Expected an object")
            return value
        except (OSError, ValueError, UnicodeError) as exc:
            report(str(record_path), str(exc))
            return {}

    def add(raw, base: Path) -> None:
        if not isinstance(raw, str) or not raw:
            return
        try:
            candidate = Path(raw)
            path = (candidate if candidate.is_absolute() else base / candidate).resolve()
            if not path.is_relative_to(source):
                raise ValueError(f"Selected workspace image is outside the source library: {path}")
            if not path.is_file():
                raise FileNotFoundError(f"Selected workspace image is missing: {path}")
            if path.suffix.casefold() not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp",
                                             ".flac", ".mp3", ".wav"}:
                with path.open("rb") as stream:
                    signature = stream.read(12)
                if not (signature.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"BM", b"fLaC", b"ID3", b"RIFF"))
                        or signature[:4] == b"RIFF" or signature[4:8] == b"ftyp"
                        or signature[:4] == b"OggS"):
                    raise ValueError(f"Unsupported selected workspace image type: {path}")
            images.add(path)
        except (OSError, ValueError) as exc:
            report(str(raw), str(exc))

    def add_render_inputs(candidate: dict, base: Path, universe: Path) -> None:
        for key in ("render_request", "completed_upscale_request"):
            request = candidate.get(key) or {}
            for reference in request.get("inputs", []):
                if isinstance(reference, dict):
                    raw = reference.get("path")
                    if isinstance(raw, str) and raw:
                        candidate_path = Path(raw)
                        if not candidate_path.is_absolute():
                            preferred = (base / candidate_path).resolve()
                            if not preferred.is_file():
                                fallback = (universe / candidate_path).resolve()
                                if fallback.is_file():
                                    raw = str(fallback)
                        add(raw, base)

    for universe in universes(source):
        auxiliary = universe / "_state" / "AuxiliaryResourceIndex.json"
        if auxiliary.is_file():
            value = read_record(auxiliary)
            for resource in value.get("resources", []):
                if not isinstance(resource, dict):
                    continue
                for item in resource.get("images", []):
                    if isinstance(item, dict):
                        add(item.get("image_path"), universe)
        quick_root = universe / "_state" / "QuickCharacterWizard"
        for record_path in quick_root.glob("*/session.json") if quick_root.is_dir() else ():
            value = read_record(record_path)
            selected_ids = set((value.get("selected") or {}).values())
            candidates = {item.get("candidate_id"): item for item in value.get("candidates", [])
                          if isinstance(item, dict)}
            for candidate_id in selected_ids:
                candidate = candidates.get(candidate_id)
                if not candidate:
                    report(str(record_path), f"Selected Quick Character candidate is missing: {candidate_id}")
                    continue
                if not candidate.get("filename"):
                    report(str(record_path), f"Selected Quick Character candidate has no image: {candidate_id}")
                    continue
                add(candidate["filename"], record_path.parent)
            if selected_ids:
                for item in value.get("references", []):
                    if isinstance(item, dict):
                        if not item.get("filename"):
                            report(str(record_path), "Quick Character reference has no image")
                            continue
                        add(item["filename"], record_path.parent)
            for item in (value.get("final_locked") or {}).values():
                if isinstance(item, dict):
                    add(item.get("snapshot"), record_path.parent)
        for record_path in universe.rglob("IdentityKeys.json"):
            if any(part.casefold() in OMIT_DIR_NAMES for part in record_path.relative_to(universe).parts):
                continue
            value = read_record(record_path)
            for item in value.get("identity_keys", []):
                add(item.get("image_path"), universe)
        for record_path in universe.rglob("TurnaroundSheets.json"):
            if any(part.casefold() in OMIT_DIR_NAMES for part in record_path.relative_to(universe).parts):
                continue
            value = read_record(record_path)
            for item in value.get("turnarounds", []):
                if item.get("status") == "LOCKED":
                    add(item.get("locked_image_path"), universe)
        containers = universe / "_state" / "CharacterAssetContainers"
        for record_path in containers.rglob("container.json") if containers.is_dir() else ():
            value = read_record(record_path)
            for board in (value.get("boards") or {}).values():
                selected = board.get("selected_id")
                for candidate_id in set(board.get("slots") or ()) | {
                        item_id for item_id, candidate in (board.get("candidates") or {}).items()
                        if candidate.get("locked")}:
                    if not candidate_id:
                        continue
                    item = (board.get("candidates") or {}).get(candidate_id) or {}
                    if candidate_id == selected or item.get("locked"):
                        add(item.get("image_path"), universe)
                        if item.get("locked"):
                            add(item.get("locked_image_path"), universe)
                        add_render_inputs(item, universe, universe)
        poses = universe / "_state" / "CostumePoses"
        for record_path in poses.rglob("poses.json") if poses.is_dir() else ():
            value = read_record(record_path)
            for board in (value.get("pairs") or {}).values():
                selected = board.get("selected_id")
                for candidate_id, item in (board.get("candidates") or {}).items():
                    if candidate_id != selected and not item.get("locked"):
                        continue
                    add(item.get("image_path"), universe)
                    add(item.get("locked_image_path"), universe)
                    request = item.get("request") or {}
                    for reference in request.get("inputs", []):
                        if isinstance(reference, dict):
                            add(reference.get("path"), universe)
                    add_render_inputs(item, record_path.parent, universe)
        pose_templates = universe / "_state" / "CostumePoseTemplates"
        for rule_path in pose_templates.rglob("rules.json") if pose_templates.is_dir() else ():
            add(rule_path, universe)
        minor = universe / "_state" / "MinorCharacterCollections"
        for record_path in minor.glob("*/session.json") if minor.is_dir() else ():
            value = read_record(record_path)
            for board in (value.get("boards") or {}).values():
                selected = board.get("selected_id")
                for candidate_id, item in (board.get("candidates") or {}).items():
                    if candidate_id == selected or item.get("locked"):
                        # Minor Character candidate paths are owned by the session
                        # directory. Runtime resolves relative image paths there.
                        add(item.get("image_path") or item.get("image"), record_path.parent)
                        add_render_inputs(item, record_path.parent, universe)
        narrative = universe / "NarrativeStories"
        for record_path in narrative.glob("*/*/*/target.json") if narrative.is_dir() else ():
            value = read_record(record_path)
            selected = value.get("selected_id")
            for candidate_id, item in (value.get("candidates") or {}).items():
                if candidate_id == selected or item.get("locked"):
                    add(item.get("image"), record_path.parent)
                    final = item.get("scene_text_final") or {}
                    add(final.get("image"), record_path.parent)
                    add_render_inputs(item, record_path.parent, universe)
        for spec_path in narrative.glob("*/animations/*/spec.json") if narrative.is_dir() else ():
            value = read_record(spec_path)
            for asset in (value.get("assets") or {}).values():
                add(asset.get("artwork"), spec_path.parent)
                for image in (asset.get("text_layers") or {}).values():
                    add(image, spec_path.parent)
            audio_id = ((value.get("spec") or {}).get("audio") or {}).get("asset_id")
            if audio_id:
                audio_asset = (value.get("audio_assets") or {}).get(audio_id)
                if not audio_asset:
                    report(str(spec_path), "Animation soundtrack is missing from its asset index")
                    continue
                audio_file = audio_asset.get("file")
                if not isinstance(audio_file, str) or not audio_file:
                    report(str(spec_path), "Animation soundtrack has no file path")
                    continue
                audio_path = (spec_path.parent / audio_file).resolve()
                if not audio_path.is_relative_to(spec_path.parent.resolve()):
                    report(str(spec_path), f"Animation soundtrack escapes its workspace: {audio_path}")
                    continue
                add(audio_file, spec_path.parent)
        jobs = universe / "_state" / "ImageGeneration"
        image_boards = [jobs / "workspace.json", *(jobs.glob("assets/*.json") if jobs.is_dir() else ())]
        for record_path in image_boards:
            if not record_path.is_file():
                continue
            value = read_record(record_path)
            for board in (value, value.get("final_board")):
                if not isinstance(board, dict):
                    continue
                index = board.get("selected_slot")
                slots = board.get("slots") or []
                if isinstance(index, int) and 0 <= index < len(slots):
                    item = slots[index] or {}
                    add(item.get("image_path") or item.get("image"), record_path.parent)
        for outputs in selected_image_generation_outputs(universe).values():
            images.update(outputs)
    return images


def source_files(source: Path, report=None, on_file=None) -> list[Path]:
    roots = universes(source)
    report = report or (lambda _scope, _error: None)
    on_file = on_file or (lambda _path: None)

    def read_record(path: Path) -> dict:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(value, dict):
                raise ValueError("Expected an object")
            return value
        except (OSError, ValueError, UnicodeError) as exc:
            report(str(path), str(exc))
            return {}
    try:
        ensure_no_pending_publications(source)
    except ValueError as exc:
        report(str(source), str(exc))
    selected_requests = set()
    retained_quick_sessions = set()
    for root in roots:
        try:
            selected_requests.update((root, request_id)
                                     for request_id in selected_image_generation_outputs(root))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            report(str(root), f"Image Generation discovery: {exc}")
        quick_root = root / "_state" / "QuickCharacterWizard"
        for path in quick_root.glob("*/session.json") if quick_root.is_dir() else ():
            value = read_record(path)
            if (value.get("selected") or value.get("final_locked")):
                retained_quick_sessions.add((root, path.parent.name))
    files = set()
    def emit(path: Path) -> None:
        path = path.resolve()
        if not path.is_relative_to(source):
            report(str(path), "Source path escapes library")
            return
        if path not in files:
            files.add(path)
            on_file(path)

    try:
        for path in eligible_images(source, report):
            emit(path)
    except (OSError, ValueError, sqlite3.Error) as exc:
        report(str(source), f"Inventory discovery: {exc}")
    try:
        for path in selected_workspace_images(source, report):
            emit(path)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        report(str(source), f"Workspace discovery: {exc}")
    for root in roots:
        for path in root.rglob("*"):
            relative_parts = path.relative_to(root).parts
            if not path.is_file() or any(part.casefold() in OMIT_DIR_NAMES
                                          for part in relative_parts):
                continue
            folded_parts = tuple(part.casefold() for part in relative_parts)
            if any(folded_parts[index:index + 3] ==
                   ("_state", "costumeposetemplates", "proposals")
                   for index in range(len(folded_parts) - 2)):
                continue
            study_index = next((index for index, part in enumerate(folded_parts)
                                if part == "narrativestudies"), None)
            if (study_index is not None and study_index + 2 < len(folded_parts)
                    and folded_parts[study_index + 2] == "assistance"):
                continue
            if any(folded_parts[index:index + 2] == ("imagecatalog", "drafts")
                   for index in range(len(folded_parts) - 1)):
                continue
            image_generation_index = next((index for index, part in enumerate(relative_parts)
                                           if part.casefold() == "imagegeneration"), None)
            if (image_generation_index is not None
                    and image_generation_index + 1 < len(relative_parts)):
                request_or_asset = relative_parts[image_generation_index + 1]
                is_workspace_record = request_or_asset.casefold() == "workspace.json"
                is_asset_record = request_or_asset.casefold() == "assets"
                if (not is_workspace_record and not is_asset_record
                        and (root, request_or_asset) not in selected_requests):
                    continue
            quick_index = next((index for index, part in enumerate(relative_parts)
                                if part.casefold() == "quickcharacterwizard"), None)
            if quick_index is not None and quick_index + 1 < len(relative_parts):
                session_id = relative_parts[quick_index + 1]
                if (root, session_id) not in retained_quick_sessions:
                    continue
                if len(relative_parts) > quick_index + 3 or relative_parts[-1] != "session.json":
                    continue
            if path.suffix.casefold() in KEEP_SUFFIXES:
                emit(path)
    if not files:
        raise ValueError("No library files were eligible for backup")
    return sorted(files, key=lambda path: path.relative_to(source).as_posix().casefold())


def safe_relative(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or path.anchor or path.drive or not path.parts or ".." in path.parts:
        raise ValueError(f"Unsafe relative backup path: {value}")
    return path
