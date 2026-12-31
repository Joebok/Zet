"""Safe staging and owner-specific projection for library backup restore."""
from __future__ import annotations

from contextlib import closing
from dataclasses import fields
from pathlib import Path
import json
import os
import shutil
import sqlite3
import tempfile
import sys

from zet.services.library_backup_service import destination_lock, validate_backup, progress_manifest, digest
from zet.services.library_backup_sources import safe_relative, universes
from zet.services.library_reference_service import migrate_library_document
from zet.models.narrative import NarrativeElement, NarrativeScene, NarrativeStory, NarrativeTarget
from zet.models.narrative_study import NarrativeStudy


def project_fields(value: dict, allowed: tuple[str, ...] | set[str]) -> dict:
    """Keep only fields owned by the current persisted record contract."""
    return {key: item for key, item in value.items() if key in allowed}


def project_narrative(path: Path, value: dict) -> dict:
    if path.name == "story.json":
        return project_fields(value, {item.name for item in fields(NarrativeStory)} | {"library_path_format_version"})
    if path.name == "scene.json":
        result = project_fields(value, {item.name for item in fields(NarrativeScene)} | {"library_path_format_version"})
        result["elements"] = [project_fields(item, {field.name for field in fields(NarrativeElement)})
                              for item in result.get("elements", []) if isinstance(item, dict)]
        return result
    result = project_fields(value, {item.name for item in fields(NarrativeTarget)} | {"library_path_format_version"})
    candidate_fields = {"id", "target_id", "slot", "seed", "status", "image", "error", "locked", "prompt",
        "render_request", "render_mode", "width", "height", "aspect_ratio", "target_pixels", "assembly_mode",
        "assembly_snapshot", "prompt_provenance", "source_snapshot", "backdrop_adaptation", "published_asset_id",
        "scene_text_final"}
    for candidate in (result.get("candidates") or {}).values():
        project_fields_in_place(candidate, candidate_fields)
    return result


def project_character_container(value: dict) -> dict:
    value = project_fields(value, {"schema_version", "container_id", "scope", "revision", "sources",
                                   "boards", "render_settings", "library_path_format_version"})
    if isinstance(value.get("render_settings"), dict):
        project_fields_in_place(value["render_settings"], {"aspect_ratio"})
    for board in (value.get("boards") or {}).values():
        project_fields_in_place(board, {"slots", "candidates", "selected_id", "revision"})
        for candidate in (board.get("candidates") or {}).values():
            project_fields_in_place(candidate, {
                "id", "candidate_id", "slot", "render_mode", "status", "prompt", "render_request", "image_path",
                "locked", "seed", "prepared_at", "template_revision_id", "locked_image_path", "inventory_asset_id",
                "image_sha256", "source_change_fyi", "earlier_prompt", "error",
            })
    return value


def project_fields_in_place(value: dict, allowed: set[str]) -> None:
    for key in tuple(value):
        if key not in allowed:
            value.pop(key, None)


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


def sanitize_pose_record(value: dict) -> dict:
    """Retain selected and locked finished Pose evidence in a portable backup."""
    value = project_fields(value, {"schema_version", "pose_id", "revision", "scope", "pairs",
                                   "library_path_format_version"})
    for board in (value.get("pairs") or {}).values():
        candidates = board.get("candidates") or {}
        selected = board.get("selected_id")
        keep = {candidate_id for candidate_id, item in candidates.items()
                if ((candidate_id == selected or item.get("locked"))
                    and item.get("status") == "COMPLETE" and item.get("image_path"))}
        board["candidates"] = {candidate_id: item for candidate_id, item in candidates.items()
                               if candidate_id in keep}
        allowed = {"id", "status", "quality", "slot", "run_id", "prompt", "request",
                   "template_revisions", "source_identities", "image_path", "created_at", "locked",
                   "locked_image_path", "asset_id"}
        for item in board["candidates"].values():
            project_fields_in_place(item, allowed)
            item["status"] = "COMPLETE"
        board["slots"] = [candidate_id if candidate_id in keep else None
                          for candidate_id in (board.get("slots") or [])]
        board["selected_id"] = selected if selected in keep else None
        for field in ("run_status", "review", "previous_selection_id", "selection_revision",
                      "stop_requested", "luna_review", "text_job", "queue_cleanup_pending"):
            board.pop(field, None)
    return value


def sanitize_restored_workspaces(root: Path) -> None:
    for universe in universes(root):
        poses = universe / "_state" / "CostumePoses"
        for path in poses.rglob("poses.json") if poses.is_dir() else ():
            value = sanitize_pose_record(json.loads(path.read_text(encoding="utf-8")))
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    for path in root.rglob("container.json"):
        if "FittingRooms" in path.parts:
            value = project_character_container(json.loads(path.read_text(encoding="utf-8")))
            for board in (value.get("boards") or {}).values():
                board.pop("history", None)
                board["slots"] = [None] * len(board.get("slots") or [])
                board["candidates"] = {}
                board["selected_id"] = None
                board.pop("upscales", None)
                board.pop("queue_cleanup_pending", None)
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        elif "CharacterAssetContainers" in path.parts:
            value = project_character_container(json.loads(path.read_text(encoding="utf-8")))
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
            value = project_fields(value, {"session_id", "name", "notes", "version", "style_mode", "preserve",
                "changes", "model", "model_explicit", "framing", "side", "references", "description", "identity",
                "observations", "proposals", "proposals_approved", "questions", "answers", "revision_id", "candidates",
                "selected", "status", "job", "created_at", "updated_at", "publication", "primary_reference_id",
                "universe_style_variant", "minor_character", "final_locked", "library_path_format_version"})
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
            value = project_fields(value, {"session_id", "character_id", "version", "workflow_version", "revision",
                                           "boards", "library_path_format_version"})
            value.pop("history", None)
            value.pop("intake_job", None)
            value.pop("cleanup_pending", None)
            value.pop("queue_cleanup_pending", None)
            for board in (value.get("boards") or {}).values():
                keep_board_items(board)
                board.pop("text_job", None)
                board.pop("luna_review", None)
                board.pop("upscales", None)
                project_fields_in_place(board, {"id", "label", "prompt", "aspect_ratio", "slots", "candidates",
                                                "selected_id", "prompt_basis", "revision", "fields"})
                for candidate in (board.get("candidates") or {}).values():
                    project_fields_in_place(candidate, {"id", "candidate_id", "slot", "locked", "render_mode", "prompt",
                        "render_request", "image_path", "image", "status", "error", "seed", "prepared_at",
                        "template_revision_id", "inventory_asset_id", "source_change_fyi", "earlier_prompt"})
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        narrative = universe / "NarrativeStories"
        for path in (*narrative.glob("*/story.json"), *narrative.glob("*/*/scene.json")) if narrative.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            path.write_text(json.dumps(project_narrative(path, value), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        for path in narrative.glob("*/*/*/target.json") if narrative.is_dir() else ():
            value = project_narrative(path, json.loads(path.read_text(encoding="utf-8")))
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
            value = project_fields(value, {"revision", "spec", "assets", "audio_assets", "library_path_format_version"})
            value["interviews"] = []
            for asset in (value.get("assets") or {}).values():
                project_fields_in_place(asset, {"id", "source_id", "title", "render_mode", "artwork", "text_layers",
                                                "text_entries", "text_style", "width", "height", "sha256", "lettering_separable"})
            audio_id = ((value.get("spec") or {}).get("audio") or {}).get("asset_id")
            audio_assets = value.get("audio_assets") or {}
            if audio_id and audio_id not in audio_assets:
                raise ValueError(f"Animation soundtrack is missing from its asset index: {path}")
            value["audio_assets"] = (
                {audio_id: project_fields(audio_assets[audio_id], {"file", "mime", "name", "size"})}
                if audio_id else {}
            )
            path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        studies = universe / "NarrativeStudies"
        for path in studies.glob("*/study.json") if studies.is_dir() else ():
            value = json.loads(path.read_text(encoding="utf-8"))
            value = project_fields(value, {item.name for item in fields(NarrativeStudy)} | {"library_path_format_version"})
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
                for assignment in board["slots"]:
                    if isinstance(assignment, dict):
                        project_fields_in_place(assignment, {"requestId", "index", "quality"})
                board.pop("upscales", None)
                board.pop("queue_cleanup_pending", None)
                board.pop("earlier_prompts", None)
                allowed = ({"version", "slots", "selected_slot", "imported_browser_state"} if board.get("version") == 1
                           else {"version", "asset_id", "revision", "name", "inputs", "slots", "selected_slot",
                                 "authoring", "refinement", "library_path_format_version"})
                project_fields_in_place(board, allowed)
            if path.name == "workspace.json":
                project_fields_in_place(value, {"version", "slots", "selected_slot", "imported_browser_state", "final_board",
                                                "library_path_format_version"})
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
            for image in job["images"]:
                if isinstance(image, dict):
                    project_fields_in_place(image, {"filename", "content_type"})
            job["children"] = children
            job["status"] = "COMPLETE"
            job["error"] = ""
            job["failures"] = 0
            job["count"] = len(children)
            job["render_payload"] = None
            project_fields_in_place(job, {"request_id", "mode", "prompt", "negative_prompt", "width", "height", "count",
                "children", "status", "error", "failures", "created_at", "finished_at", "image_slots_version",
                "source_asset_id", "source_checksum", "render_sizing", "workspace", "prompt_path", "images", "render_payload"})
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
        value = project_fields(value, {"schema_version", "fit_id", "scope", "name", "status", "stage", "created_at",
                                       "updated_at", "attempt", "promotion", "promotion_history"})
        value["status"] = "NOT_STARTED"
        value["stage"] = ""
        value["attempt"] = None
        path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    for path in root.rglob("references.json"):
        if "FittingRooms" in path.parts:
            path.write_text(json.dumps({"schema_version": 1, "revision": "", "references": []}, indent=2) + "\n",
                            encoding="utf-8")


def restore(backup: Path, destination: Path, *, files_only: bool = False,
            checkpoint: bool = False) -> int | None:
    if checkpoint and not files_only:
        raise ValueError("Checkpoint recovery requires files-only restore")
    backup = backup.resolve(strict=True)
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("Restore destination must be empty")
    with destination_lock(backup):
        manifest = progress_manifest(backup) if checkpoint else validate_backup(backup)
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=f".{destination.name}-restore-", dir=destination.parent))
        try:
            skipped = []
            for item in manifest["files"]:
                relative = safe_relative(item["path"])
                target = (staging / relative).resolve()
                if not target.is_relative_to(staging.resolve()):
                    raise ValueError(f"Restore path escapes destination: {relative}")
                target.parent.mkdir(parents=True, exist_ok=True)
                blob = backup / "blobs" / item["sha256"]
                if checkpoint and (not blob.is_file() or digest(blob) != (item["sha256"], item["size"])):
                    print(f"Skipped unavailable checkpoint blob for {relative}", file=sys.stderr)
                    skipped.append(relative)
                    continue
                shutil.copyfile(blob, target)
            if files_only:
                if destination.exists():
                    destination.rmdir()
                os.replace(staging, destination)
                return len(skipped)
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
