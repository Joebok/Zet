"""One-time settlement of copied execution state before a Dev process starts."""
from __future__ import annotations

from pathlib import Path
import json
import tempfile
import re
import sys

from zet.services.library_reference_service import _PATH_FIELDS


_ACTIVE = {"SUBMITTING", "QUEUING", "QUEUED", "RUNNING", "DISPATCHING",
           "WAITING", "PAUSED_STORAGE", "RECOVERING", "REVIEWING", "ANALYZING",
           "TRIAL_RUNNING", "PROPOSING", "DRAFTING", "RENDERING", "REFINING"}
_IDENTITIES = {"id", "ask_id", "reserved_ask_id", "request_id", "render_request_id",
               "attempt_id", "session_id", "revision", "revision_id", "workflow_key", "job_id"}
# These contain frozen inputs or production evidence, not executable owner state.
_EVIDENCE = {"request", "render_request", "upscale_request", "completed_upscale_request",
             "submission", "render_payload", "inputs", "references", "result", "schema",
             "assembly_snapshot", "generation", "provenance"}
_REASON = "Cancelled copied work before Dev launch. Source work was not changed."
_STATE_OWNERS = {"CharacterWizard", "CostumeWizard", "QuickCharacterWizard",
                 "MinorCharacterCollections", "CharacterAssetContainers", "ImageGeneration",
                 "CostumePoses", "CostumePoseTemplates", "ImageReconstruction", "ImagePromptJobs",
                 "PromptRewriteJobs", "GeneralChat", "LocalAssets"}
_COMPILER_SOURCES = {"static_prompt_template", "global_prompt_section",
                     "config_view_instruction", "config_rule",
                     "config_background_instruction", "task_template_section"}


def rebase_document(value, source: Path, destination: Path, runtime: Path, *, key="", worktree: Path | None = None,
                    owner_path: Path | None = None):
    """Rebind typed paths, including missing output files, without touching prose."""
    from zet.services.dev_environment_service import DevEnvironmentError
    if isinstance(value, dict):
        # Historical compiler source maps/hashes identify inputs, not output
        # destinations. Keep unavailable external sources as inert evidence;
        # fresh compilation uses the selected worktree's current templates.
        project_config_source = (isinstance(value.get("source_id"), str)
                                 and value["source_id"].startswith("project/Config/"))
        field = ("source_path" if value.get("source_kind") in _COMPILER_SOURCES or project_config_source else
                 "path" if set(value) == {"path", "sha256"} or value.get("kind") == "entity-library" else
                 "original_path" if isinstance(value.get("original_path"), str) else None)
        reference = value.get(field) if field else None
        original_path = value.get("original_path")
        if isinstance(original_path, str) and Path(original_path).is_absolute():
            resolved_original = Path(original_path).resolve()
            if not any(resolved_original.is_relative_to(root) for root in (source, destination, runtime)):
                value = {**value, "original_path": "", "dev_source_reference": original_path}
                reference = value.get(field) if field else None
        retired_local_batch = (owner_path is not None and
                               {"pipelinecandidates", "stories", "local_batches"} <=
                               {part.casefold() for part in owner_path.parts})
        if retired_local_batch:
            for path_field in _PATH_FIELDS:
                raw_path = value.get(path_field)
                if not isinstance(raw_path, str) or not Path(raw_path).is_absolute():
                    continue
                resolved_path = Path(raw_path).resolve()
                if not any(resolved_path.is_relative_to(root) for root in (source, destination, runtime)):
                    value = {**value, path_field: "", "dev_source_reference": raw_path}
        for path_field in _PATH_FIELDS:
            raw_path = value.get(path_field)
            if not isinstance(raw_path, str) or not Path(raw_path).is_absolute():
                continue
            path_parts = {part.casefold() for part in Path(raw_path).parts}
            if {"pipelinecandidates", "stories", "local_batches"} <= path_parts:
                value = {**value, path_field: "", "dev_source_reference": raw_path}
                continue
            parts = Path(raw_path).parts
            anchors = [index for index, part in enumerate(parts[:-1])
                       if part.casefold() == "zet_library_v5"]
            if "images" in path_parts and anchors:
                candidate = destination.parent.joinpath(*parts[anchors[-1] + 1:]).resolve()
                if not candidate.is_file():
                    value = {**value, path_field: "", "dev_source_reference": raw_path}
        if isinstance(reference, str) and Path(reference).is_absolute():
            if ".." in Path(reference).parts:
                raise DevEnvironmentError(f"Copied {field} contains path traversal: {reference}")
            resolved = Path(reference).resolve()
            if not any(resolved.is_relative_to(root) for root in (source, destination, runtime)):
                value = {**value, field: "", "dev_source_reference": reference}
                if "editable" in value:
                    value["editable"] = False
        return {name: rebase_document(child, source, destination, runtime, key=name, worktree=worktree,
                                      owner_path=owner_path)
                for name, child in value.items()}
    if isinstance(value, list):
        return [rebase_document(child, source, destination, runtime, key=key, worktree=worktree,
                                owner_path=owner_path) for child in value]
    if not isinstance(value, str) or key not in _PATH_FIELDS or not value.strip():
        return value
    if key == "path" and re.fullmatch(r"/api/costume-wizard/[a-zA-Z0-9_-]+/images/[1-3]", value):
        return value
    path = Path(value).expanduser()
    if ".." in path.parts or (path.anchor and not path.is_absolute()):
        raise DevEnvironmentError(f"Copied {key} contains path traversal: {value}")
    if not path.is_absolute():
        return value
    resolved = path.resolve()
    if resolved.is_relative_to(source):
        return str(destination / resolved.relative_to(source))
    # Saved owner records can outlive the checkout location that created them.
    # Rebind only when a known project/library root name matches and the
    # corresponding destination exists inside the selected isolated roots.
    roots = [(Path(worktree).name, Path(worktree))] if worktree else []
    roots.append((source.parent.name, destination.parent))
    for anchor, target in roots:
        parts = resolved.parts
        matches = [index for index, part in enumerate(parts[:-1]) if part.casefold() == anchor.casefold()]
        if not matches:
            continue
        candidate = (target.joinpath(*parts[matches[-1] + 1:])).resolve()
        try:
            candidate.relative_to(target.resolve())
        except ValueError:
            continue
        if candidate.exists():
            return str(candidate)
    workspace = Path(tempfile.gettempdir()) / "zet-ad-hoc-image-generation"
    if resolved.is_relative_to(workspace):
        return str(runtime / "image-workspaces" / resolved.relative_to(workspace))
    if resolved.is_relative_to(destination) or resolved.is_relative_to(runtime):
        return str(resolved)
    raise DevEnvironmentError(f"Copied {key} retains an external absolute path: {value}")


def prepare_copied_work(session: Path, config, manifest: dict, worktree: Path | None = None) -> None:
    """Cancel unselected copied owners once; leave new Dev work to normal recovery.

    There are no source transport bundles in this session. The queued-slot cancel
    API cannot verify ownership without one, so this offline operation settles
    only the copied owner state. Originals remain in session evidence.
    """
    from zet.services.dev_environment_service import (
        _read_json, _write_json, _is_link, _io_path, DevEnvironmentError, active_job_ids, active_work_ids,
    )
    from zet.services.storage_health_service import recovery_root
    from zet.services.atomic_file_service import write_json_atomic
    from datetime import datetime, timezone

    if manifest.get("prepared_at"):
        return
    source = Path(manifest["source_universe"]).resolve()
    universe = (session / "lib" / manifest["universe_id"]).resolve()
    runtime = Path(config.runtime_root).resolve()
    allowed = active_job_ids(config) | active_work_ids(config)
    # A selected child transport request also identifies its saved parent owner.
    for job_id in active_job_ids(config):
        ask = _read_json(session / "evidence" / "jobs" / job_id / "task" / "ask_manifest.json")
        for key in ("ad_hoc_request_id", "narrative_candidate_id"):
            if ask.get(key):
                allowed.add(str(ask[key]))
    for workflow_id in active_work_ids(config):
        record = _read_json(session / "evidence" / "workflows" / f"{workflow_id}.json")
        allowed.update(str(item) for item in record.get("request_ids", []))
        allowed.update(str(item) for item in record.get("args", []) if isinstance(item, str) and len(item) >= 32)

    def selected(record):
        identities = {str(record[key]) for key in _IDENTITIES if record.get(key)}
        # Deterministic workflow names embed the owning attempt/session ID.
        return any(identity in allowed or any(item.endswith("_" + identity) for item in allowed)
                   for identity in identities)

    cancelled = []
    def settle(value, location=(), inherited=False):
        if isinstance(value, list):
            return any([settle(child, (*location, index)) for index, child in enumerate(value)])
        if not isinstance(value, dict):
            return False
        chosen = selected(value) or inherited
        has_selected = chosen
        for key, child in value.items():
            if key not in _EVIDENCE:
                has_selected |= settle(child, (*location, key), chosen and key in {"job", "analysis"})
        auto_assessment = (value.get("kind") == "costume" and value.get("status") == "TRIAL_READY"
                           and not (value.get("trial") or {}).get("assessment"))
        if (value.get("status") in _ACTIVE or auto_assessment) and not has_selected:
            value.update(status="CANCELLED", error=_REASON)
            cancelled.append(list(location))
        return has_selected

    # Inspect only copied documents, never files created by a later Dev run.
    # JSON path rebasing is needed even for completed records: a missing former
    # output must not fall back to an absolute source-library destination.
    changes = []
    print("Validating copied JSON paths and execution state...", file=sys.stderr, flush=True)
    for item in manifest["files"]:
        path = Path(item["destination"])
        if path.suffix.lower() != ".json" or not path.is_relative_to(universe):
            continue
        if _is_link(path) or not path.resolve().is_relative_to(universe):
            raise DevEnvironmentError(f"Copied owner escapes the Dev universe: {path}")
        with open(_io_path(path), encoding="utf-8") as stream:
            original = json.load(stream)
        relative = path.relative_to(universe)
        value = rebase_document(original, source, universe, runtime, worktree=worktree,
                                owner_path=relative)
        # These are executable owner stores. Other JSON files are path-rebased
        # only; frozen prompts, manifests and catalogs keep their saved state.
        if ((len(relative.parts) > 1 and relative.parts[0] == "_state" and relative.parts[1] in _STATE_OWNERS)
                or relative.name in {"target.json", "session.json"}
                or relative.parent.name == "revisions"):
            settle(value)
            if relative.parts[:2] == ("_state", "ImageGeneration"):
                for child in value.get("children", []):
                    if child.get("status") == "CANCELLED":
                        child["done"] = True
        if value != original:
            changes.append((path, original, value))

    # Validate everything before publishing any changed owner. A failed write
    # leaves an incomplete session, never a partially prepared launch candidate.
    manifest["status"] = "incomplete"
    write_json_atomic(session / "session.json", manifest)
    print(f"Preparing {len(changes)} copied documents; originals retained in session evidence...",
          file=sys.stderr, flush=True)
    for index, (path, original, value) in enumerate(changes, 1):
        _write_json(session / "evidence" / "owners" / path.relative_to(universe), original)
        _write_json(path, value)
        if index % 250 == 0 or index == len(changes):
            print(f"Prepared {index}/{len(changes)} copied documents", file=sys.stderr, flush=True)
    from dataclasses import replace
    cancelled_root = recovery_root(replace(config, base_library_path=str(universe))) / "Workflows" / "Cancelled"
    for workflow_id in set(manifest.get("held_workflows", [])) - active_work_ids(config):
        if not workflow_id or Path(workflow_id).name != workflow_id:
            raise DevEnvironmentError("Invalid copied continuation identity.")
        write_json_atomic(cancelled_root / f"{workflow_id}.json", {"id": workflow_id, "reason": _REASON})
    manifest.update(prepared_at=datetime.now(timezone.utc).isoformat(),
                    cancelled_state_count=len(cancelled), prepared_owner_count=len(changes), status="ready")
    write_json_atomic(session / "session.json", manifest)
