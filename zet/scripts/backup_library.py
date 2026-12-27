"""Create, verify, or restore one selective Zet library snapshot."""
from __future__ import annotations

import argparse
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
import sys
import tempfile

from zet.scripts.backup_image_manifest import eligible_images
from zet.services.library_reference_service import migrate_library_document


FORMAT_VERSION = 1
MARKER = ".zet-library-backup.json"
MANIFEST = "manifest.json"
OMIT_DIRS = {"Archived", "Archive", "ArchivedImages", "OrphanedImages", "Trash",
             "AI_Queue", "Zet_File_Proxy_State", "__pycache__", "attempts",
             "history", "exports", "video-export-work", "refinements",
             "PipelineCandidates", "_backup", "backups", "Locked_Backups",
             "CharacterWizard", "CostumeWizard", "RecentRenders",
             "NarrativeRevisions", "NarrativeStoryboards", "NarrativeStoryWizards",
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
    with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
        version = original.execute("PRAGMA data_version").fetchone()[0]
        with closing(sqlite3.connect(target)) as snapshot:
            original.backup(snapshot)
            result = snapshot.execute("PRAGMA integrity_check").fetchone()[0]
            if result != "ok":
                raise sqlite3.DatabaseError(f"Catalog snapshot failed integrity_check: {result}")
            if snapshot.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise sqlite3.DatabaseError("Catalog snapshot contains foreign-key violations")
        if original.execute("PRAGMA data_version").fetchone()[0] != version:
            raise OSError(f"Catalog changed while capturing: {source}")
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


def selected_workspace_images(source: Path) -> set[Path]:
    """Resolve completed selected and locked images from current workspace records."""
    images = set()

    def add(raw, base: Path) -> None:
        if not isinstance(raw, str) or not raw:
            return
        candidate = Path(raw)
        path = (candidate if candidate.is_absolute() else base / candidate).resolve()
        if not path.is_relative_to(source):
            raise ValueError(f"Selected workspace image is outside the source library: {path}")
        if not path.is_file():
            raise FileNotFoundError(f"Selected workspace image is missing: {path}")
        if path.suffix.casefold() not in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp",
                                         ".flac", ".mp3", ".wav"}:
            raise ValueError(f"Unsupported selected workspace image type: {path}")
        images.add(path)

    def add_render_inputs(candidate: dict, base: Path) -> None:
        for key in ("render_request", "completed_upscale_request"):
            request = candidate.get(key) or {}
            for reference in request.get("inputs", []):
                if isinstance(reference, dict):
                    add(reference.get("path"), base)

    for universe in universes(source):
        auxiliary = universe / "_state" / "AuxiliaryResourceIndex.json"
        if auxiliary.is_file():
            value = json.loads(auxiliary.read_text(encoding="utf-8"))
            for resource in value.get("resources", []):
                if not isinstance(resource, dict):
                    continue
                for item in resource.get("images", []):
                    if isinstance(item, dict):
                        add(item.get("image_path"), universe)
        quick_root = universe / "_state" / "QuickCharacterWizard"
        for record_path in quick_root.glob("*/session.json") if quick_root.is_dir() else ():
            value = json.loads(record_path.read_text(encoding="utf-8"))
            selected_ids = set((value.get("selected") or {}).values())
            candidates = {item.get("candidate_id"): item for item in value.get("candidates", [])
                          if isinstance(item, dict)}
            for candidate_id in selected_ids:
                candidate = candidates.get(candidate_id)
                if not candidate:
                    raise ValueError(f"Selected Quick Character candidate is missing: {record_path}")
                if not candidate.get("filename"):
                    raise FileNotFoundError(f"Selected Quick Character candidate has no image: {record_path}")
                add(candidate["filename"], record_path.parent)
            if selected_ids:
                for item in value.get("references", []):
                    if isinstance(item, dict):
                        if not item.get("filename"):
                            raise FileNotFoundError(f"Quick Character reference has no image: {record_path}")
                        add(item["filename"], record_path.parent)
            for item in (value.get("final_locked") or {}).values():
                if isinstance(item, dict):
                    add(item.get("snapshot"), record_path.parent)
        for record_path in universe.rglob("IdentityKeys.json"):
            if any(part.casefold() in OMIT_DIR_NAMES for part in record_path.relative_to(universe).parts):
                continue
            value = json.loads(record_path.read_text(encoding="utf-8"))
            for item in value.get("identity_keys", []):
                add(item.get("image_path"), universe)
        for record_path in universe.rglob("TurnaroundSheets.json"):
            if any(part.casefold() in OMIT_DIR_NAMES for part in record_path.relative_to(universe).parts):
                continue
            value = json.loads(record_path.read_text(encoding="utf-8"))
            for item in value.get("turnarounds", []):
                if item.get("status") == "LOCKED":
                    add(item.get("locked_image_path"), universe)
        containers = universe / "_state" / "CharacterAssetContainers"
        for record_path in containers.rglob("container.json") if containers.is_dir() else ():
            value = json.loads(record_path.read_text(encoding="utf-8"))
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
                        add_render_inputs(item, universe)
        minor = universe / "_state" / "MinorCharacterCollections"
        for record_path in minor.glob("*/session.json") if minor.is_dir() else ():
            value = json.loads(record_path.read_text(encoding="utf-8"))
            for board in (value.get("boards") or {}).values():
                selected = board.get("selected_id")
                for candidate_id, item in (board.get("candidates") or {}).items():
                    if candidate_id == selected or item.get("locked"):
                        add(item.get("image_path") or item.get("image"), universe)
                        add_render_inputs(item, universe)
        narrative = universe / "NarrativeStories"
        for record_path in narrative.glob("*/*/*/target.json") if narrative.is_dir() else ():
            value = json.loads(record_path.read_text(encoding="utf-8"))
            selected = value.get("selected_id")
            for candidate_id, item in (value.get("candidates") or {}).items():
                if candidate_id == selected or item.get("locked"):
                    add(item.get("image"), record_path.parent)
                    final = item.get("scene_text_final") or {}
                    add(final.get("image"), record_path.parent)
                    add_render_inputs(item, record_path.parent)
        for spec_path in narrative.glob("*/animations/*/spec.json") if narrative.is_dir() else ():
            value = json.loads(spec_path.read_text(encoding="utf-8"))
            for asset in (value.get("assets") or {}).values():
                add(asset.get("artwork"), spec_path.parent)
                for image in (asset.get("text_layers") or {}).values():
                    add(image, spec_path.parent)
            for asset in (value.get("audio_assets") or {}).values():
                add(asset.get("file"), spec_path.parent)
        jobs = universe / "_state" / "ImageGeneration"
        image_boards = [jobs / "workspace.json", *(jobs.glob("assets/*.json") if jobs.is_dir() else ())]
        for record_path in image_boards:
            if not record_path.is_file():
                continue
            value = json.loads(record_path.read_text(encoding="utf-8"))
            for board in (value, value.get("final_board")):
                if not isinstance(board, dict):
                    continue
                index = board.get("selected_slot")
                slots = board.get("slots") or []
                if isinstance(index, int) and 0 <= index < len(slots):
                    item = slots[index] or {}
                    add(item.get("image_path") or item.get("image"), record_path.parent)
                    request_id = item.get("requestId")
                    job_path = jobs / str(request_id) / "job.json"
                    if request_id and job_path.is_file():
                        job = json.loads(job_path.read_text(encoding="utf-8"))
                        job_images = job.get("images") or []
                        result_index = item.get("index")
                        if isinstance(result_index, int) and 0 <= result_index < len(job_images):
                            image = job_images[result_index]
                            if image:
                                add(image.get("filename"), job_path.parent)
    return images


def source_files(source: Path) -> list[Path]:
    roots = universes(source)
    selected_requests = set()
    retained_quick_sessions = set()
    for root in roots:
        image_generation = root / "_state" / "ImageGeneration"
        assets = [image_generation / "workspace.json",
                  *(image_generation.glob("assets/*.json") if image_generation.is_dir() else ())]
        for path in assets:
            if not path.is_file():
                continue
            value = json.loads(path.read_text(encoding="utf-8"))
            for board in (value, value.get("final_board")):
                if not isinstance(board, dict):
                    continue
                index = board.get("selected_slot")
                slots = board.get("slots") or []
                if isinstance(index, int) and 0 <= index < len(slots) and slots[index]:
                    selected_requests.add(slots[index].get("requestId"))
        quick_root = root / "_state" / "QuickCharacterWizard"
        for path in quick_root.glob("*/session.json") if quick_root.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            if (value.get("selected") or value.get("final_locked")):
                retained_quick_sessions.add((root, path.parent.name))
    files = set()
    for root in roots:
        for path in root.rglob("*"):
            relative_parts = path.relative_to(root).parts
            if not path.is_file() or any(part.casefold() in OMIT_DIR_NAMES
                                          for part in relative_parts):
                continue
            folded_parts = tuple(part.casefold() for part in relative_parts)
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
                        and request_or_asset not in selected_requests):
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
                files.add(path.resolve())
    try:
        files.update(path.resolve() for path in eligible_images(source))
        files.update(selected_workspace_images(source))
    except sqlite3.Error as exc:
        raise ValueError(f"Cannot read authoritative Inventory catalog: {exc}") from exc
    if not files:
        raise ValueError("No library files were eligible for backup")
    return sorted(files, key=lambda path: path.relative_to(source).as_posix().casefold())


def safe_relative(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or path.anchor or path.drive or not path.parts or ".." in path.parts:
        raise ValueError(f"Unsafe relative backup path: {value}")
    return path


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


def keep_board_items(board: dict) -> None:
    selected = board.get("selected_id")
    candidates = board.get("candidates") or {}
    keep = {candidate_id for candidate_id, item in candidates.items()
            if (candidate_id == selected and item.get("image_path")) or item.get("locked")}
    board["candidates"] = {candidate_id: item for candidate_id, item in candidates.items()
                           if candidate_id in keep}
    for item in board["candidates"].values():
        for key in ("attempt_id", "ask_id", "reserved_ask_id", "output_path", "attempt_number",
                    "upscale_request", "retry", "retries", "attempts", "history", "review",
                    "refinements", "analysis", "evaluations", "earlier_prompt"):
            item.pop(key, None)
        item["status"] = "COMPLETE"
        item["error"] = ""
    board["slots"] = [candidate_id if candidate_id in keep else None
                      for candidate_id in (board.get("slots") or [])]
    if selected not in keep:
        board["selected_id"] = None


def sanitize_restored_workspaces(root: Path) -> None:
    for path in root.rglob("container.json"):
        if "FittingRooms" in path.parts:
            value = json.loads(path.read_text(encoding="utf-8"))
            for board in (value.get("boards") or {}).values():
                board["slots"] = [None] * len(board.get("slots") or [])
                board["candidates"] = {}
                board["selected_id"] = None
                board.pop("upscales", None)
                board.pop("queue_cleanup_pending", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        elif "CharacterAssetContainers" in path.parts:
            value = json.loads(path.read_text(encoding="utf-8"))
            for board in (value.get("boards") or {}).values():
                keep_board_items(board)
                board.pop("luna_review", None)
                board.pop("text_job", None)
                board.pop("review", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    for universe in universes(root):
        quick_root = universe / "_state" / "QuickCharacterWizard"
        for path in quick_root.glob("*/session.json") if quick_root.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            selected = value.get("selected") or {}
            selected_ids = set(selected.values())
            candidates = {item.get("candidate_id"): item for item in value.get("candidates", [])
                          if isinstance(item, dict)}
            missing = selected_ids - candidates.keys()
            if missing:
                raise ValueError(f"Selected Quick Character candidates are missing from {path}: {sorted(missing)}")
            retained = []
            fields = ("candidate_id", "view", "filename", "revision_id", "stale", "anchor_id",
                      "prompt", "seed", "render_mode", "quality", "created_at")
            for candidate_id in sorted(selected_ids):
                candidate = {key: candidates[candidate_id][key] for key in fields
                             if key in candidates[candidate_id]}
                candidate["status"] = "READY"
                candidate["error"] = ""
                retained.append(candidate)
            value["candidates"] = retained
            value["references"] = [item for item in (value.get("references") or [])
                                    if isinstance(item, dict)] if selected_ids else []
            for key in ("questions", "answers", "observations"):
                value[key] = []
            value.pop("analysis_inputs", None)
            value.pop("reconstruction_id", None)
            value["job"] = {"kind": "restore", "status": "COMPLETE", "error": ""}
            if value.get("status") not in {"ACCEPTED", "ABANDONED"}:
                value["status"] = "READY_TO_SAVE" if len(selected_ids) >= 3 else "REVIEW_READY"
            for item in (value.get("final_locked") or {}).values():
                if isinstance(item, dict) and isinstance(item.get("snapshot"), str):
                    snapshot = Path(item["snapshot"])
                    if snapshot.is_absolute():
                        try:
                            item["snapshot"] = snapshot.resolve().relative_to(path.parent.resolve()).as_posix()
                        except (OSError, ValueError):
                            raise ValueError(f"Quick Character lock escapes its session in {path}")
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        minor = universe / "_state" / "MinorCharacterCollections"
        for path in minor.glob("*/session.json") if minor.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            value.pop("intake_job", None)
            value.pop("cleanup_pending", None)
            value.pop("queue_cleanup_pending", None)
            for board in (value.get("boards") or {}).values():
                keep_board_items(board)
                board.pop("text_job", None)
                board.pop("luna_review", None)
                board.pop("upscales", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        narrative = universe / "NarrativeStories"
        for path in narrative.glob("*/*/*/target.json") if narrative.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            candidates = value.get("candidates") or {}
            selected = value.get("selected_id")
            keep = {candidate_id for candidate_id, item in candidates.items()
                    if (candidate_id == selected and item.get("image")) or item.get("locked")}
            value["candidates"] = {candidate_id: item for candidate_id, item in candidates.items()
                                   if candidate_id in keep}
            value["slots"] = [candidate_id if candidate_id in keep else None
                              for candidate_id in (value.get("slots") or [])]
            for item in value["candidates"].values():
                item.pop("job_id", None)
                item.pop("image_production_job_id", None)
                item.pop("render_started_at", None)
                item.pop("render_duration_seconds", None)
                item["status"] = "COMPLETE"
                item["error"] = ""
            value["jobs"] = {}
            value["interview"] = []
            value["active_llm_job"] = None
            value.pop("luna_review", None)
            value.pop("queue_cleanup_pending", None)
            if selected not in keep:
                value["selected_id"] = None
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        for path in narrative.glob("*/animations/*/spec.json") if narrative.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            value["interviews"] = []
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        studies = universe / "NarrativeStudies"
        for path in studies.glob("*/study.json") if studies.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            value.pop("assistance", None)
            value.pop("assistance_archive", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        image_generation = universe / "_state" / "ImageGeneration"
        boards = [image_generation / "workspace.json",
                  *(image_generation.glob("assets/*.json") if image_generation.is_dir() else ())]
        retained_results = {}
        for path in boards:
            if not path.is_file():
                continue
            value = json.loads(path.read_text(encoding="utf-8"))
            for board in (value, value.get("final_board")):
                if not isinstance(board, dict):
                    continue
                selected = board.get("selected_slot")
                slots = board.get("slots") or []
                if isinstance(selected, int) and 0 <= selected < len(slots) and slots[selected]:
                    assignment = slots[selected]
                    request_id = assignment.get("requestId")
                    result_index = assignment.get("index")
                    if request_id and isinstance(result_index, int) and result_index >= 0:
                        retained_results.setdefault(str(request_id), set()).add(result_index)
                if isinstance(selected, int) and 0 <= selected < len(slots) and slots[selected]:
                    assignment = slots[selected]
                    request_id = assignment.get("requestId")
                    result_index = assignment.get("index")
                    job_path = universe / "_state" / "ImageGeneration" / str(request_id) / "job.json"
                    images = json.loads(job_path.read_text(encoding="utf-8")).get("images", []) if job_path.is_file() else []
                    valid = (isinstance(result_index, int) and 0 <= result_index < len(images)
                             and images[result_index] is not None)
                    if valid:
                        filename = images[result_index].get("filename")
                        output = (job_path.parent / filename).resolve() if isinstance(filename, str) else Path()
                        valid = output.is_relative_to(job_path.parent.resolve()) and output.is_file()
                    if not valid:
                        slots[selected] = None
                        board["selected_slot"] = None
                board["slots"] = [item if index == selected else None for index, item in enumerate(slots)]
                board.pop("upscales", None)
                board.pop("queue_cleanup_pending", None)
                board.pop("earlier_prompts", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        for request_id, indexes in retained_results.items():
            job_path = image_generation / request_id / "job.json"
            if not job_path.is_file():
                continue
            job = json.loads(job_path.read_text(encoding="utf-8"))
            original_images = job.get("images") or []
            valid_indexes = {index for index in indexes
                             if index < len(original_images) and original_images[index] is not None}
            if not valid_indexes:
                continue
            images = [None] * (max(valid_indexes) + 1)
            children = []
            for index in sorted(valid_indexes):
                images[index] = original_images[index]
                old_child = next((child for child in job.get("children", [])
                                  if child.get("index") == index), {})
                children.append({"index": index, "seed": old_child.get("seed"),
                                 "status": "COMPLETE", "done": True, "error": ""})
            job["images"] = images
            job["children"] = children
            job["status"] = "COMPLETE"
            job["error"] = ""
            job["failures"] = 0
            job["count"] = len(children)
            job["render_payload"] = None
            job.pop("submission", None)
            job.pop("candidate_board", None)
            job.pop("upscale_source", None)
            job.pop("reconstruction", None)
            job.pop("earlier_prompts", None)
            job_relative = job_path.relative_to(root).as_posix()
            job["workspace"] = Path(job_relative).parent.as_posix()
            job["prompt_path"] = job_relative
            job_path.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    for path in root.rglob("fit.json"):
        if "FittingRooms" not in path.parts:
            continue
        value = json.loads(path.read_text(encoding="utf-8"))
        value["status"] = "NOT_STARTED"
        value["stage"] = ""
        value["attempt"] = None
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    for path in root.rglob("references.json"):
        if "FittingRooms" in path.parts:
            path.write_text(json.dumps({"schema_version": 1, "revision": "", "references": []}, indent=2) + "\n",
                            encoding="utf-8")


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


def restore(backup: Path, destination: Path) -> None:
    backup = backup.resolve(strict=True)
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Restore destination must be empty")
    with destination_lock(backup):
        manifest = validate_backup(backup)
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}-restore-", dir=destination.parent))
        try:
            for item in manifest["files"]:
                relative = safe_relative(item["path"])
                target = (staging / relative).resolve()
                if not target.is_relative_to(staging.resolve()):
                    raise ValueError(f"Restore path escapes destination: {relative}")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(backup / "blobs" / item["sha256"], target)
            sanitize_restored_workspaces(staging)
            source_root = Path(manifest["source_root"])
            restored_universes = universes(staging)
            for path in staging.rglob("*.json"):
                try:
                    document = json.loads(path.read_text(encoding="utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValueError(f"Restored metadata is invalid in {path}: {exc}") from exc
                if isinstance(document, dict):
                    payload = document
                    wrapped = False
                else:
                    payload = {"_backup_payload": document}
                    wrapped = True
                owner = next((universe for universe in restored_universes
                              if path.is_relative_to(universe)), staging)
                payload, _, unresolved = migrate_library_document(payload, owner, (source_root,))
                if unresolved:
                    details = "; ".join(unresolved[:5])
                    raise ValueError(f"Restored path validation failed in {path}: {details}")
                document = payload["_backup_payload"] if wrapped else payload
                path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            for catalog in staging.rglob("catalog.sqlite3"):
                with closing(sqlite3.connect(catalog)) as db:
                    if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                        raise ValueError(f"Restored catalog failed integrity check: {catalog}")
            if destination.exists():
                destination.rmdir()
            os.replace(staging, destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    take = sub.add_parser("capture")
    take.add_argument("--source", type=Path, required=True)
    take.add_argument("--destination", type=Path, required=True)
    check = sub.add_parser("verify")
    check.add_argument("--backup", type=Path, required=True)
    put_back = sub.add_parser("restore")
    put_back.add_argument("--backup", type=Path, required=True)
    put_back.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "capture":
            result = capture(args.source, args.destination)
            print(f"Captured {len(result['files'])} files")
        elif args.command == "verify":
            with destination_lock(args.backup):
                result = validate_backup(args.backup)
            print(f"Verified {len(result['files'])} files")
        else:
            restore(args.backup, args.destination)
            print(f"Restored library to {args.destination}")
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        message = f"{datetime.now(timezone.utc).isoformat()} Library backup failed: {exc}"
        log_root = args.destination if args.command == "capture" else args.backup
        try:
            log_root.mkdir(parents=True, exist_ok=True)
            log_path = log_root / "backup-errors.log"
            previous = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
            log_path.write_text((previous + message + "\n")[-65536:], encoding="utf-8")
        except OSError as log_error:
            print(f"Could not write backup log: {log_error}", file=sys.stderr)
        print(message, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
