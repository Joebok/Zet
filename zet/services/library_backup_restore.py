"""Safe staging and owner-specific projection for library backup restore."""
from __future__ import annotations

from contextlib import closing
from pathlib import Path
import json
import os
import shutil
import sqlite3
import tempfile

from zet.services.library_backup_service import destination_lock, validate_backup
from zet.services.library_backup_sources import safe_relative, universes
from zet.services.library_reference_service import migrate_library_document

def keep_board_items(board: dict) -> None:
    board.pop("history", None)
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
            value.pop("history", None)
            for board in (value.get("boards") or {}).values():
                board.pop("history", None)
                board["slots"] = [None] * len(board.get("slots") or [])
                board["candidates"] = {}
                board["selected_id"] = None
                board.pop("upscales", None)
                board.pop("queue_cleanup_pending", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        elif "CharacterAssetContainers" in path.parts:
            value = json.loads(path.read_text(encoding="utf-8"))
            value.pop("history", None)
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
            value.pop("history", None)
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
            value.pop("history", None)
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
            value.pop("history", None)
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
            value.pop("history", None)
            value["interviews"] = []
            audio_id = ((value.get("spec") or {}).get("audio") or {}).get("asset_id")
            audio_assets = value.get("audio_assets") or {}
            if audio_id and audio_id not in audio_assets:
                raise ValueError(f"Animation soundtrack is missing from its asset index: {path}")
            value["audio_assets"] = {audio_id: audio_assets[audio_id]} if audio_id else {}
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
            value.pop("history", None)
            for board in (value, value.get("final_board")):
                if not isinstance(board, dict):
                    continue
                board.pop("history", None)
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
            job.pop("history", None)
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
        value.pop("history", None)
        value["stage"] = ""
        value["attempt"] = None
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    for path in root.rglob("references.json"):
        if "FittingRooms" in path.parts:
            path.write_text(json.dumps({"schema_version": 1, "revision": "", "references": []}, indent=2) + "\n",
                            encoding="utf-8")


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
