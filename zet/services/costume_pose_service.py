"""Pair identity, current source discovery, and Pose-local source advisories."""
import json
import hashlib
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from functools import wraps


def locked_pose(method):
    @wraps(method)
    def locked(self, character, phase, costume, outerwear="", *args, **kwargs):
        from zet.services.workflow_storage import file_lock
        path = self.repository.path(character, phase, costume, outerwear)
        with file_lock(path.with_suffix(".lock")):
            return method(self, character, phase, costume, outerwear, *args, **kwargs)
    return locked

_POSE_REVIEWS = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-pose-review")
_ACTIVE_POSE_REVIEW_IDS = set()
_POSE_REVIEW_LOCK = Lock()

from zet.repositories.costume_pose_repository import CostumePoseRepository
from zet.services.character_asset_container_service import CharacterAssetContainerService
from zet.services.image_production_service import ImageProductionService, RenderAlreadyStarted
from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER, VIEW_ORDER
from zet.services.costume_pose_view_service import SUPPORTED_TURN_STEPS
from zet.services.costume_pose_template_service import CostumePoseTemplateService


class CostumePoseError(ValueError):
    pass


class CostumePoseService:
    TURN_OFFSETS = SUPPORTED_TURN_STEPS

    def __init__(self, app):
        self.app = app
        self.containers = CharacterAssetContainerService(app)
        self.repository = CostumePoseRepository(app.config.base_library_path, app.universe_id)
        self.library_root = Path(app.config.base_library_path).resolve()
        self.production = ImageProductionService(app)
        self.templates = CostumePoseTemplateService(app)

    @locked_pose
    def _read(self, character, phase, costume, outerwear=""):
        path = self.repository.path(character, phase, costume, outerwear)
        from zet.services.workflow_lock_journal import recover
        recover(path, self.app.entity_library_service, self._write_journal_record)
        return self.repository.read(character, phase, costume, outerwear)

    def _write_journal_record(self, record):
        scope = record["scope"]
        current = self.repository.read(scope["character"], scope["phase"],
                                       scope["costume"], scope.get("outerwear", ""))
        if current["revision"] == record["revision"]:
            if current != record:
                raise CostumePoseError("Pose publication recovery found a revision conflict.")
            return current
        return self.repository.save(record, record["revision"] - 1)

    @classmethod
    def pairs(cls, body_view):
        if body_view not in VIEW_ORDER:
            raise CostumePoseError("Choose a valid body view.")
        index = VIEW_ORDER.index(body_view)
        return [{"body_view": body_view, "head_view": VIEW_ORDER[(index + offset) % len(VIEW_ORDER)],
                 "turn": "Left" if offset > 0 else "Right", "steps": abs(offset)}
                for offset in cls.TURN_OFFSETS]

    def _source(self, character, phase, pipeline, costume, outerwear, view):
        try:
            scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
            value = self.containers.read_saved_board(scope, allow_missing=True)
            return self._source_from_record(value, pipeline, view)
        except (ValueError, OSError, KeyError) as exc:
            return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                    "pipeline": pipeline, "error": str(exc)}

    def _source_from_record(self, value, pipeline, view):
        try:
            board = value["boards"].get(view) or {}
            candidate_id = board.get("selected_id") or ""
            candidate = (board.get("candidates") or {}).get(candidate_id) or {}
            if not candidate.get("locked") or not candidate.get("inventory_asset_id"):
                return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                        "pipeline": pipeline, "error": "Lock and publish this source view first."}
            asset = self.app.entity_library_service.get_asset(candidate["inventory_asset_id"])
            image = Path(str(asset.get("image_path") or "")).resolve()
            if (asset.get("status") != "approved" or not image.is_relative_to(self.library_root)
                    or not image.is_file()):
                return {"available": False, "candidate_id": candidate_id, "asset_id": candidate["inventory_asset_id"],
                        "view": view, "pipeline": pipeline, "error": "The published source image is unavailable."}
            output_key = ""
            try:
                output_key = Path(str(candidate.get("image_path") or "")).resolve().relative_to(
                    self.containers._path(value["scope"]).parent.resolve()).as_posix()
            except (ValueError, OSError, KeyError):
                pass
            return {"available": True, "candidate_id": candidate_id,
                    "asset_id": candidate["inventory_asset_id"], "view": view, "pipeline": pipeline,
                    "attempt_id": candidate.get("attempt_id", ""), "output_key": output_key,
                    "quality": candidate.get("render_mode", "draft"), "label": asset.get("label", ""),
                    "path": str(image), "revision": value.get("revision", 0)}
        except (ValueError, OSError, KeyError) as exc:
            return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                    "pipeline": pipeline, "error": str(exc)}

    def overview(self, character, phase, costume, outerwear="", *, body_views=None):
        try:
            costume_scope = self.containers._scope(character, phase, "costume-dressing", costume,
                                                    outerwear=outerwear)
        except ValueError as exc:
            raise CostumePoseError(str(exc)) from exc
        costume = costume_scope["costume"]
        outerwear = costume_scope["outerwear"]
        dressing_record = self.containers.read_saved_board(costume_scope, allow_missing=True)
        head_scope = self.containers._scope(character, phase, "head-image-edit", "")
        head_record = self.containers.read_saved_board(head_scope, allow_missing=True)
        aligned = {view: self._source_from_record(dressing_record, "costume-dressing", view)
                   for view in DISPLAY_VIEW_ORDER}
        heads = {view: self._source_from_record(head_record, "head-image-edit", view)
                 for view in DISPLAY_VIEW_ORDER}
        saved = self._read(character, phase, costume, outerwear)
        groups = []
        for body_view in DISPLAY_VIEW_ORDER:
            if body_views is not None and body_view not in body_views:
                continue
            entries = []
            for pair in self.pairs(body_view):
                key = f"{pair['body_view']}:{pair['head_view']}"
                record = saved["pairs"].get(key) or {"candidates": {}, "selected_id": ""}
                current = (aligned[body_view], heads[pair["head_view"]])
                slot_ids = record.get("slots") or []
                visible_ids = list(dict.fromkeys([*slot_ids, record.get("selected_id")]))
                def candidate_projection(candidate):
                    changed = candidate.get("status") == "COMPLETE" and any(
                        (candidate.get("source_identities") or {}).get(role) and
                        (not source.get("available") or
                         (candidate.get("source_identities") or {}).get(role) != self._identity(source))
                        for role, source in zip(("costume", "head"), current))
                    candidate_id = candidate.get("id")
                    slot = next((index + 1 for index, item in enumerate(slot_ids)
                                 if item == candidate_id), candidate.get("slot"))
                    current_slot = candidate_id in slot_ids
                    return {**{key_name: candidate.get(key_name) for key_name in
                               ("id", "status", "quality", "slot", "run_id", "error", "review", "locked")},
                               "slot": slot,
                               "current_slot": current_slot,
                               "reference_changed": bool(changed)}
                candidates = [candidate_projection((record.get("candidates") or {}).get(candidate_id or ""))
                              for candidate_id in visible_ids
                              if (record.get("candidates") or {}).get(candidate_id or "")]
                visible_set = set(visible_ids)
                history = [candidate_projection(candidate) for candidate_id, candidate
                           in (record.get("candidates") or {}).items()
                           if candidate_id not in visible_set and candidate.get("status") == "COMPLETE"]
                entries.append({**pair, "key": key, "available": all(source["available"] for source in current),
                    "missing": [source for source in current if not source["available"]],
                    "head_source": {field: heads[pair["head_view"]].get(field)
                                    for field in ("quality", "label", "view")},
                    "candidates": candidates,
                    "history": history,
                    "selected_id": record.get("selected_id", ""),
                    "previous_selection_id": record.get("previous_selection_id", ""),
                    "reference_changed": any(candidate["reference_changed"] for candidate in [*candidates, *history])})
                review = record.get("review", {})
                entries[-1]["review"] = {field: review.get(field) for field in
                    ("id", "status", "entries", "model", "prompt", "error", "missing_slots") if field in review}
            groups.append({"body_view": body_view, "aligned": aligned[body_view], "pairs": entries})
        return {"pose_id": saved["pose_id"], "revision": saved["revision"], "scope": saved["scope"],
                "groups": groups}

    @locked_pose
    def pair_detail(self, character, phase, costume, outerwear, body_view, head_view, *, sync_todo=True):
        if head_view not in {pair["head_view"] for pair in self.pairs(body_view)}:
            raise CostumePoseError("Choose one of the supported turns for this body view.")
        overview = self.overview(character, phase, costume, outerwear, body_views=[body_view])
        group = next(item for item in overview["groups"] if item["body_view"] == body_view)
        pair = next(item for item in group["pairs"] if item["head_view"] == head_view)
        pair["revision"] = overview["revision"]
        record = self._read(character, phase, costume, outerwear)
        saved = (record.get("pairs", {}).get(pair["key"]) or {}).get("candidates", {})
        for candidate in pair["candidates"]:
            evidence = saved.get(candidate["id"], {})
            request = evidence.get("request") or {}
            bindings = request.get("inputs") or []
            image_path = Path(evidence.get("locked_image_path") or evidence.get("image_path") or "")
            candidate["image_available"] = image_path.is_file() and image_path.resolve().is_relative_to(self.library_root)
            candidate["prompt"] = evidence.get("prompt", "")
            candidate["negative_prompt"] = request.get("negative_prompt", "")
            candidate["inputs"] = [{
                "index": index,
                "role": binding.get("role", ""),
                "label": binding.get("label", binding.get("role", f"Reference {index}")),
                "view": binding.get("view", binding.get("source_view", "")),
                "quality": binding.get("render_mode", binding.get("quality", "")),
            } for index, binding in enumerate(bindings, start=1)]
        if sync_todo:
            self._sync_selected_todo(character, phase, costume, outerwear, pair)
        return pair

    @staticmethod
    def _todo_parent(record, key):
        return f"{record['pose_id']}:{key}"

    def _clear_todo(self, record, key, event):
        from zet.services.todo_service import TodoService
        TodoService(self.app).apply(
            f"pose-{event}:{record['pose_id']}:{key}:{record['revision']}",
            owner_prefix=("pose-selected", self._todo_parent(record, key)))

    def _sync_selected_todo(self, character, phase, costume, outerwear, pair):
        key = pair["key"]
        record = self._read(character, phase, costume, outerwear)
        board = record.get("pairs", {}).get(key) or {}
        if board.get("run_status") != "FINISHED":
            return
        candidate_id = board.get("selected_id")
        if not candidate_id or candidate_id not in (board.get("slots") or []):
            return
        candidate = (board.get("candidates") or {}).get(candidate_id) or {}
        image_path = Path(candidate.get("locked_image_path") or candidate.get("image_path") or "")
        if candidate.get("locked") or candidate.get("status") != "COMPLETE" or not image_path.is_file():
            return
        from zet.services.todo_service import TodoService
        owner = {"parent": self._todo_parent(record, key), "pose_id": record["pose_id"],
                 "candidate_id": candidate_id, "character": character, "phase": phase,
                 "costume": costume, "outerwear": outerwear, "body_view": pair["body_view"],
                 "head_view": pair["head_view"]}
        route = {"page": "costume-poses-board", "character": character, "phase": phase,
                 "costume": costume, "outerwear": outerwear or "", "body_view": pair["body_view"],
                 "head_view": pair["head_view"]}
        event_id = (f"pose-selected:{record['pose_id']}:{key}:{board.get('run_id', '')}:"
                    f"{record['revision']}:{candidate_id}")
        label = f"Pose ready · {character} / {phase} / {costume} / Body {pair['body_view']} / Head {pair['head_view']}"
        TodoService(self.app).apply(event_id,
            add=[("pose-selected", owner, route, label)],
            owner_prefix=("pose-selected", self._todo_parent(record, key)))

    def candidate_input(self, character, phase, costume, outerwear, body_view, head_view, candidate_id, index):
        from zet.services.render_slot_service import verify_input
        record = self._read(character, phase, costume, outerwear)
        key = f"{body_view}:{head_view}"
        board = record.get("pairs", {}).get(key) or {}
        if candidate_id not in (board.get("slots") or []):
            raise CostumePoseError("Captured input is unavailable.")
        candidate = (board.get("candidates") or {}).get(candidate_id) or {}
        inputs = (candidate.get("request") or {}).get("inputs") or []
        if not 1 <= index <= len(inputs):
            raise CostumePoseError("Captured input is unavailable.")
        workspace = self.repository.path(character, phase, costume, outerwear).parent.resolve()
        runs_root = (workspace / "runs").resolve()
        root = (runs_root / str(candidate.get("run_id") or "") / "inputs").resolve()
        path = Path(inputs[index - 1].get("path", "")).resolve()
        if not root.is_relative_to(runs_root) or not path.is_relative_to(root) or not path.is_file():
            raise CostumePoseError("Captured input is unavailable.")
        try:
            verify_input({"references": [inputs[index - 1]]})
        except (ValueError, OSError) as exc:
            raise CostumePoseError(str(exc)) from exc
        return path

    def candidate_image(self, character, phase, costume, outerwear, body_view, head_view, candidate_id):
        record = self._read(character, phase, costume, outerwear)
        board = record["pairs"].get(f"{body_view}:{head_view}") or {}
        candidate = (board.get("candidates") or {}).get(candidate_id)
        if not candidate:
            raise CostumePoseError("Candidate no longer belongs to this run.")
        image = Path(candidate.get("locked_image_path") or candidate.get("image_path") or "").resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise CostumePoseError("The pose image is unavailable.")
        return image

    def source_image(self, character, phase, costume, outerwear, pipeline, view):
        if pipeline == "costume-dressing":
            source = self._source(character, phase, pipeline, costume, outerwear, view)
        elif pipeline == "head-image-edit":
            source = self._source(character, phase, pipeline, "", "", view)
        else:
            raise CostumePoseError("Choose a Costume Dressing or Head Image Edit source.")
        if not source.get("available"):
            raise CostumePoseError(source.get("error") or "The current locked source is unavailable.")
        image = Path(source["path"]).resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise CostumePoseError("The current locked source is unavailable.")
        return image

    @locked_pose
    def prepare(self, character, phase, costume, outerwear, body_view, head_view, *, quality,
                expected_revision, approved_effects, clear_locked=False, replace=False, dispatch=True,
                slot=None, expected_candidate_id=None):
        if quality not in {"draft", "final"}:
            raise CostumePoseError("Choose Draft or Final quality.")
        path = self.repository.path(character, phase, costume, outerwear)
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before running this pair.")
        pair = self.pair_detail(character, phase, costume, outerwear, body_view, head_view)
        if not pair["available"]:
            raise CostumePoseError("Both the current Dressing and Head Image Edit locks are required.")
        key = f"{body_view}:{head_view}"
        board = record["pairs"].setdefault(key, {"candidates": {}, "slots": [None] * 4, "selected_id": ""})
        if board.get("run_status") in {"RUNNING", "STOPPING"} or board.get("review", {}).get("status") == "RUNNING":
            raise CostumePoseError("Wait for this pair's current work to settle.")
        locked = [candidate for candidate in board["candidates"].values() if candidate.get("locked")]
        if slot is not None:
            if not isinstance(slot, int) or slot not in range(1, 5):
                raise CostumePoseError("Choose a Pose slot from 1 to 4.")
            occupant = board["slots"][slot - 1]
            if occupant != expected_candidate_id:
                raise CostumePoseError("This Pose slot changed. Refresh before generating.")
            current_candidate = board["candidates"].get(occupant or "")
            if current_candidate and current_candidate.get("locked"):
                raise CostumePoseError("Unlock this pose before replacing its slot.")
            if current_candidate and current_candidate.get("status") in {"PREPARED", "SUBMITTING", "QUEUED", "RUNNING"}:
                raise CostumePoseError("Wait for the active slot render to settle.")
            if any(item.get("locked") for item in locked):
                raise CostumePoseError("Unlock the current pose before replacing a slot.")
            if board.get("selected_id") and board.get("selected_id") == occupant:
                if f"select:{occupant}" not in (approved_effects or []):
                    raise CostumePoseError("Approve clearing the selected pose before replacing its slot.")
            elif approved_effects:
                raise CostumePoseError("The requested slot replacement has no matching approval effect.")
            displaced = [occupant] if occupant else []
        else:
            if not replace and any(board.get("slots", [])):
                raise CostumePoseError("Four empty Pose slots are required for this run.")
            displaced = list(board.get("candidates", {})) if replace else []
        if locked and not clear_locked:
            raise CostumePoseError("Unlock this pose before running a replacement.")
        effects = [f"select:{board['selected_id']}"] if board.get("selected_id") else []
        effects += [f"lock:{candidate['id']}" for candidate in locked]
        if slot is not None:
            effects = ([f"select:{occupant}"] if occupant and board.get("selected_id") == occupant else [])
        if set(approved_effects or []) != set(effects):
            raise CostumePoseError("Review and approve each selected pose that the new run will replace.")
        dressing = self._source(character, phase, "costume-dressing", costume, outerwear, body_view)
        head = self._source(character, phase, "head-image-edit", "", "", head_view)
        if not dressing["available"] or not head["available"]:
            raise CostumePoseError("A current published source changed or is unavailable. Refresh the pair.")
        from zet.services.local_render_backend_service import LocalRenderBackendService
        from zet.services.image_sizing_service import resolve_image_sizing
        from zet.services.render_slot_service import frozen_input
        from zet.services.image_render_request import ImageRenderRequest
        preset = "comfyui-qwen-head-image-edit-v1"
        preset_path = self.app.config.state_file(Path(__file__).resolve().parents[2], "Local_Render_Presets.json")
        profile = LocalRenderBackendService(preset_path, config=self.app.config).preset(preset)
        if not profile:
            raise CostumePoseError("The Qwen edit profile is unavailable.")
        from PIL import Image
        with Image.open(dressing["path"]) as image:
            width, height = image.size
        divisor = math.gcd(width, height)
        ratio = f"{width // divisor}:{height // divisor}"
        sizing = resolve_image_sizing(self.app.config, quality, ratio)
        run_id = uuid4().hex
        root = path.parent / "runs" / run_id
        prompt, template_revisions = self.templates.compile(
            character, phase, costume, outerwear, body_view, head_view)
        captured = frozen_input(root / "inputs", prompt, [
            {**dressing, "role": "costume_canvas"}, {**head, "role": "head_reference"}], preset,
                render_sizing=sizing)
        record["revision"] += 1
        previous_selection = "" if replace else board.get("selected_id", "")
        if slot is not None and previous_selection in displaced:
            previous_selection = ""
        if replace:
            board["selection_revision"] = board.get("selection_revision", 0) + 1
        board.pop("stop_requested", None)
        if slot is None or replace:
            board.update(run_id=run_id, run_status="RUNNING", selected_id=previous_selection,
                         previous_selection_id=previous_selection, slots=[None] * 4,
                         review={"status": "READY"})
        else:
            if displaced:
                if board.get("selected_id") == displaced[0]:
                    board["selected_id"] = ""
                board["candidates"].pop(displaced[0], None)
            board.update(run_id=run_id, run_status="RUNNING", review={"status": "READY"})
        if displaced:
            for old_id in displaced:
                board.get("candidates", {}).pop(old_id, None)
            pending = record.setdefault("cleanup_pending", [])
            pending.extend(relative for relative in (f"renders/{old_id}" for old_id in displaced)
                           if relative not in pending)
        candidates = {}
        target_slots = range(1, 5) if slot is None or replace else [slot]
        for index in target_slots:
            candidate_id = uuid4().hex
            request = ImageRenderRequest(self.app.universe_id, f"{record['pose_id']}:{key}", candidate_id,
                captured["prompt"], tuple(captured["references"]),
                {**{item: profile[item] for item in ("diffusion_model", "text_encoder", "vae", "steps", "cfg", "sampler_name", "scheduler", "denoise", "reference_max_pixels", "reference_total_max_pixels") if item in profile},
                 **sizing, "profile": preset, "profile_snapshot": profile, "checkpoint": profile.get("diffusion_model", "")},
                random.SystemRandom().randrange(2**63 - 1), {"body_view": body_view, "head_view": head_view}).to_dict()
            candidate_root = path.parent / "renders" / candidate_id
            frozen_input(candidate_root / "inputs", captured["prompt"], captured["references"], preset,
                         render_sizing=sizing)
            candidate = {"id": candidate_id, "status": "PREPARED", "quality": quality,
                    "slot": index, "run_id": run_id, "prompt": captured["prompt"], "request": request,
                    "template_revisions": template_revisions,
                    "source_identities": {"costume": self._identity(dressing), "head": self._identity(head)},
                    "image_path": "", "created_at": datetime.now(timezone.utc).isoformat()}
            candidates[candidate_id] = candidate
            board["slots"][index - 1] = candidate_id
        board["candidates"].update(candidates)
        current_dressing = self._source(character, phase, "costume-dressing", costume, outerwear, body_view)
        current_head = self._source(character, phase, "head-image-edit", "", "", head_view)
        if (not current_dressing.get("available") or not current_head.get("available")
                or self._identity(current_dressing) != self._identity(dressing)
                or self._identity(current_head) != self._identity(head)):
            raise CostumePoseError("Source locks changed during preparation. Refresh before running again.")
        if locked:
            from zet.services.workflow_lock_journal import commit
            owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
            for candidate in locked:
                candidate["locked"] = False
                candidate.pop("locked_image_path", None)
                candidate.pop("asset_id", None)
            def change(operation_id, stage):
                self.app.entity_library_service.preserve_and_unbind_workflow_locks(
                    [owner], operation_id=operation_id, archive=True, before_commit=stage)
            commit(path, self.app.entity_library_service, record, self._write_journal_record, change)
        else:
            self.repository.save(record, expected_revision)
        if displaced:
            from zet.services.recent_render_service import RecentRenderStore
            recent = RecentRenderStore(self.app)
            for old_id in displaced:
                recent.remove_candidate(old_id, f"pose:{record['pose_id']}:{key}")
            self._finish_candidate_cleanup(character, phase, costume, outerwear, displaced)
        self._clear_todo(record, key, "regenerated")
        if dispatch:
            for candidate in candidates.values():
                self._dispatch(record, key, candidate)
        return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)

    def _finish_candidate_cleanup(self, character, phase, costume, outerwear, candidate_ids):
        from zet.services.image_candidate_board_service import cleanup
        workspace = self.repository.path(character, phase, costume, outerwear).parent
        relative = [f"renders/{candidate_id}" for candidate_id in candidate_ids]
        try:
            cleanup(workspace, relative)
        except (OSError, ValueError):
            return
        record = self._read(character, phase, costume, outerwear)
        record["cleanup_pending"] = [item for item in record.get("cleanup_pending", []) if item not in relative]
        self.repository.save(record, record["revision"])

    @locked_pose
    def dispatch_prepared(self, character, phase, costume, outerwear, pairs):
        """Dispatch the prepared slots accepted by a body-view run."""
        for pair in pairs:
            key = f"{pair['body_view']}:{pair['head_view']}"
            for candidate_id in pair.get("candidate_ids", []):
                latest = self._read(character, phase, costume, outerwear)
                candidate = (latest.get("pairs", {}).get(key, {}).get("candidates", {}).get(candidate_id) or {})
                if candidate.get("status") != "PREPARED":
                    continue
                self._dispatch(latest, key, candidate)

    def _dispatch(self, record, key, candidate, request=None):
        request = request or candidate["request"]
        if request is not candidate.get("request"):
            candidate["upscale_request"] = request
        attempt = uuid4().hex
        reserved_ask_id = f"pose_{record['pose_id']}_{candidate['id']}_{attempt}"
        candidate.update(status="SUBMITTING", attempt_id=attempt, ask_id="", output_path="",
                         reserved_ask_id=reserved_ask_id)
        scope = record["scope"]
        root = self.repository.path(scope["character"], scope["phase"], scope["costume"], scope["outerwear"]).parent
        record = self._read(scope["character"], scope["phase"], scope["costume"], scope["outerwear"])
        if record["pairs"][key].get("stop_requested"):
            live = record["pairs"][key]["candidates"][candidate["id"]]
            if live.get("upscale_request"):
                live.pop("upscale_request", None)
                live.update(status="COMPLETE", error="Upscale stopped before submission.")
            else:
                live.update(status="FAILED", error="Stopped before submission.")
            self.repository.save(record, record["revision"])
            return
        record["pairs"][key]["candidates"][candidate["id"]].update(status="SUBMITTING", attempt_id=attempt)
        if candidate.get("upscale_request"):
            record["pairs"][key]["run_status"] = "RUNNING"
        self.repository.save(record, record["revision"])
        candidate = record["pairs"][key]["candidates"][candidate["id"]]
        path = (root / "renders" / candidate["id"] / "attempts" / attempt / "prompt.md"
                if candidate.get("upscale_request") else root / "runs" / candidate["run_id"] / "prompt.md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(request["prompt"] if candidate.get("upscale_request") else candidate["prompt"], encoding="utf-8")
        owner = {"consumer": "zet-costume-poses", "universe_id": self.app.universe_id,
                 "target_id": request["target_id"], "candidate_id": candidate["id"], "attempt_id": attempt,
                 "character": scope["character"], "phase": scope["phase"], "costume": scope["costume"],
                 "outerwear": scope["outerwear"], "view": f"{key}:{candidate['slot']}"}
        ask_id = reserved_ask_id
        manifest = {"ask_id": ask_id,
                    "transport_job_id": ask_id, "pipeline_stage": "COSTUME_POSE_RENDER",
                    "image_production": owner, "pipeline": "costume-pose"}
        try:
            result = self.production.submit(request, manifest=manifest, prompt_path=path,
                output_directory=root / "renders" / candidate["id"] / "attempts" / attempt,
                consumer="zet-costume-poses")
            candidate.update(status="QUEUED", ask_id=result["ask_id"], output_path=result["output_path"])
            candidate.pop("reserved_ask_id", None)
        except Exception as exc:
            if candidate.get("upscale_request"):
                candidate.pop("upscale_request", None)
                candidate.update(status="COMPLETE", error=f"Upscale failed. {exc}")
            else:
                candidate.update(status="FAILED", error=str(exc))
        current = self._read(scope["character"], scope["phase"], scope["costume"], scope["outerwear"])
        current["pairs"][key]["candidates"][candidate["id"]] = candidate
        self.repository.save(current, current["revision"])

    @locked_pose
    def run_preview(self, character, phase, costume, outerwear, body_views, quality, clear_locked=False):
        if quality not in {"draft", "final"} or not isinstance(body_views, list):
            raise CostumePoseError("Choose body views and Draft or Final quality.")
        overview = self.overview(character, phase, costume, outerwear)
        saved = self._read(character, phase, costume, outerwear)
        requested = {pair["body_view"] for view in body_views for pair in self.pairs(view)}
        pairs, effects, skipped = [], [], []
        for group in overview["groups"]:
            if group["body_view"] not in requested:
                continue
            for pair in group["pairs"]:
                board = saved.get("pairs", {}).get(pair["key"]) or {}
                candidates = list((board.get("candidates") or {}).values())
                locked = [item for item in candidates if item.get("locked")]
                active = pair.get("review", {}).get("status") == "RUNNING" or any(
                    item.get("status") in {"PREPARED", "SUBMITTING", "QUEUED", "RUNNING"}
                    for item in candidates)
                if not pair["available"] or active or (locked and not clear_locked):
                    reason = ("Missing current source locks." if not pair["available"] else
                              "Pair work is already active." if active else "Pose is locked.")
                    skipped.append({"key": pair["key"], "status": "SKIPPED", "reason": reason})
                    continue
                pairs.append({"body_view": pair["body_view"], "head_view": pair["head_view"]})
                protected = [item for item in candidates
                             if item["id"] == board.get("selected_id") or item.get("locked")]
                if protected:
                    selected = next((item for item in protected if item["id"] == board.get("selected_id")), None)
                    effects.append({"id": f"{pair['key']}:replace", "candidate_id": (selected or protected[0])["id"],
                                    "candidate_ids": [item["id"] for item in protected],
                                    "body_view": pair["body_view"], "head_view": pair["head_view"],
                                    "kind": "lock" if any(item.get("locked") for item in protected) else "selected"})
        return {"revision": overview["revision"], "pairs": pairs, "effects": effects, "skipped": skipped}

    def run_views(self, character, phase, costume, outerwear, body_views, *, quality,
                  clear_locked, expected_revision, approved_effects):
        from zet.services.workflow_storage import file_lock
        path = self.repository.path(character, phase, costume, outerwear)
        with file_lock(path.with_suffix(".lock")):
            plan = self.run_preview(character, phase, costume, outerwear, body_views, quality, clear_locked)
            allowed_effects = {effect["id"] for effect in plan["effects"]}
            approved_effects = approved_effects or []
            if (plan["revision"] != expected_revision or not isinstance(approved_effects, list)
                    or any(not isinstance(effect_id, str) for effect_id in approved_effects)
                    or not set(approved_effects).issubset(allowed_effects)):
                raise CostumePoseError("Poses changed. Review the affected images again.")
            results = []
            for pair in plan["pairs"]:
                key = f"{pair['body_view']}:{pair['head_view']}"
                effect = next((item for item in plan["effects"] if item["id"] == f"{key}:replace"), None)
                if effect and effect["id"] not in approved_effects:
                    results.append({"key": key, "status": "SKIPPED", "reason": "Selected Pose was not approved for clearing."})
                    continue
                current = self._read(character, phase, costume, outerwear)
                board = current.get("pairs", {}).get(key) or {}
                candidates = board.get("candidates", {})
                locked = [candidate for candidate in candidates.values() if candidate.get("locked")]
                approved = ([f"select:{board['selected_id']}"] if board.get("selected_id") else [])
                approved.extend(f"lock:{candidate['id']}" for candidate in locked)
                try:
                    detail = self.prepare(character, phase, costume, outerwear, **pair, quality=quality,
                                          expected_revision=current["revision"], approved_effects=approved,
                                          clear_locked=bool(locked), replace=True, dispatch=False)
                    results.append({"key": key, "status": "ACCEPTED",
                                    "candidate_ids": [item["id"] for item in detail["candidates"]
                                                      if item.get("status") == "PREPARED"]})
                except (ValueError, OSError) as exc:
                    results.append({"key": key, "status": "FAILED", "error": str(exc)})
            results.extend(plan.get("skipped", []))
            return {"results": results, "revision": self._read(character, phase, costume, outerwear)["revision"]}

    def prepare_many(self, character, phase, costume, outerwear, pairs, *, quality,
                     expected_revision, approved_effects):
        if quality not in {"draft", "final"}:
            raise CostumePoseError("Choose Draft or Final quality.")
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before running these pairs.")
        normalized = []
        seen = set()
        approvals = approved_effects or {}
        overview_pairs = {pair["key"]: pair for group in self.overview(character, phase, costume, outerwear)["groups"]
                          for pair in group["pairs"]}
        for item in pairs or []:
            body_view, head_view = item.get("body_view"), item.get("head_view")
            if head_view not in {pair["head_view"] for pair in self.pairs(body_view)}:
                raise CostumePoseError("Choose a supported body and head view pair.")
            key = f"{body_view}:{head_view}"
            if key in seen:
                continue
            seen.add(key)
            board = record["pairs"].get(key) or {"candidates": {}, "selected_id": ""}
            if not (overview_pairs.get(key) or {}).get("available"):
                raise CostumePoseError(f"Current source locks are missing for {key}.")
            if any(candidate.get("locked") for candidate in board.get("candidates", {}).values()):
                raise CostumePoseError(f"Unlock the selected pose before running {key}.")
            expected = [f"select:{board['selected_id']}"] if board.get("selected_id") else []
            if set(approvals.get(key, [])) != set(expected):
                raise CostumePoseError(f"Review and approve the replacement effect for {key}.")
            normalized.append((body_view, head_view, expected))
        if not normalized:
            raise CostumePoseError("Select at least one eligible pose pair.")
        results = []
        for body_view, head_view, approved in normalized:
            current = self._read(character, phase, costume, outerwear)
            try:
                result = self.prepare(character, phase, costume, outerwear, body_view, head_view,
                    quality=quality, expected_revision=current["revision"], approved_effects=approved)
                results.append({"key": f"{body_view}:{head_view}", "status": "SUBMITTED", "pair": result})
            except (CostumePoseError, ValueError, OSError) as exc:
                results.append({"key": f"{body_view}:{head_view}", "status": "FAILED", "error": str(exc)})
        return {"results": results, "revision": self._read(character, phase, costume, outerwear)["revision"]}

    @locked_pose
    def progress(self, character, phase, costume, outerwear, body_view, head_view):
        key = f"{body_view}:{head_view}"
        record = self._read(character, phase, costume, outerwear)
        board = record["pairs"].get(key)
        if not board:
            raise CostumePoseError("This pose pair has no saved run.")
        prepared = [candidate_id for candidate_id in board.get("slots", [])
                    if candidate_id and (board.get("candidates", {}).get(candidate_id) or {}).get("status") == "PREPARED"]
        if prepared:
            self.dispatch_prepared(character, phase, costume, outerwear,
                                   [{"body_view": body_view, "head_view": head_view,
                                     "candidate_ids": prepared}])
            record = self._read(character, phase, costume, outerwear)
            board = record["pairs"][key]
        changed = False
        harvested = []
        harvested_thumbnails = {}
        workspace = self.repository.path(character, phase, costume, outerwear).parent
        for physical_slot, candidate_id in enumerate(board.get("slots", []), start=1):
            candidate = board["candidates"].get(candidate_id or "")
            if not candidate or candidate.get("status") not in {"SUBMITTING", "QUEUED", "RUNNING", "COMPLETE"}:
                continue
            render_request = candidate.get("upscale_request") or candidate["request"]
            owner = {"consumer": "zet-costume-poses", "universe_id": self.app.universe_id,
                "target_id": render_request["target_id"], "candidate_id": candidate_id,
                "attempt_id": candidate["attempt_id"], "character": character, "phase": phase,
                "costume": costume, "outerwear": outerwear, "view": f"{key}:{candidate['slot']}"}
            render_root = workspace / "renders" / candidate_id / "attempts" / candidate["attempt_id"]
            update = {} if candidate.get("status") == "COMPLETE" else self.production.reconcile(
                candidate, owner, render_root, f"pose_{record['pose_id']}_{candidate_id}_{candidate['attempt_id']}")
            if candidate.get("upscale_request") and update.get("status") in {"COMPLETE", "FAILED"}:
                update = self._settle_upscale(candidate, update)
            if any(candidate.get(field) != value for field, value in update.items()):
                candidate.update(update)
                changed = True
            if candidate.get("status") == "COMPLETE" and candidate.get("image_path"):
                attempt_key = f"pose:{record['pose_id']}:{key}:{candidate_id}:{candidate.get('attempt_id', '')}"
                harvested.append(attempt_key)
                harvested_thumbnails[attempt_key] = candidate["image_path"]
        if changed:
            self.repository.save(record, record["revision"])
        if harvested:
            from zet.services.image_candidate_board_service import record_harvests
            route = {"page": "costume-poses-board", "character": character, "phase": phase,
                     "costume": costume, "outerwear": outerwear or "",
                     "body_view": body_view, "head_view": head_view}
            label = f"{character} / {phase} / {costume} / Body {body_view} / Head {head_view}"
            record_harvests(self.app, harvested, route, label,
                            board_id=f"pose:{record['pose_id']}:{key}", thumbnail_paths=harvested_thumbnails)
        board = record["pairs"][key]
        occupied = [item for item in board.get("slots", []) if item]
        if all(board["candidates"].get(item, {}).get("status") in {"COMPLETE", "FAILED"}
               for item in occupied):
            terminal_status = "STOPPED" if board.get("stop_requested") else "FINISHED"
            if board.get("run_status") != terminal_status:
                board["run_status"] = terminal_status
                self.repository.save(record, record["revision"])
            if (board.get("review", {}).get("status") == "READY"
                    and any((board.get("candidates", {}).get(candidate_id or "") or {}).get("status") == "COMPLETE"
                            for candidate_id in board.get("slots", []))):
                try:
                    self.start_review(character, phase, costume, outerwear, body_view, head_view,
                                      self._read(character, phase, costume, outerwear)["revision"])
                except CostumePoseError:
                    # Keep settled render results usable when Review cannot be admitted.
                    pass
            board = self._read(character, phase, costume, outerwear)["pairs"][key]
        self._sync_selected_todo(character, phase, costume, outerwear,
                                 {**board, "key": key, "body_view": body_view, "head_view": head_view})
        return {"status": board.get("run_status", "RUNNING"), "review": board.get("review", {}), "candidates": [
            {**{field: board["candidates"][item].get(field) for field in
             ("id", "status", "quality", "error")}, "slot": physical_slot}
            for physical_slot, item in enumerate(board.get("slots", []), start=1) if item]}

    @staticmethod
    def _settle_upscale(candidate, update):
        if update["status"] == "COMPLETE":
            from PIL import Image
            from zet.services.image_render_request import verify_upscale_output
            try:
                with Image.open(update["image_path"]) as image:
                    verify_upscale_output(image, candidate["upscale_request"])
            except (OSError, ValueError) as exc:
                update.pop("image_path", None)
                update.update(status="COMPLETE", error=f"Upscale failed. {exc}")
            else:
                candidate["draft_image_path"] = candidate.get("image_path", "")
                candidate["quality"] = "final"
        else:
            update.update(status="COMPLETE", error=f"Upscale failed. {update.get('error', '')}")
        candidate.pop("upscale_request", None)
        return update

    def resume(self):
        root = self.repository.root.resolve()
        for path in root.glob("**/poses.json"):
            try:
                if not path.resolve().is_relative_to(root):
                    continue
                raw = json.loads(path.read_text(encoding="utf-8"))
                scope = raw.get("scope") or {}
                if scope.get("universe_id") != self.app.universe_id:
                    continue
                record = self._read(scope["character"], scope["phase"],
                                              scope["costume"], scope.get("outerwear", ""))
                pending_cleanup = list(record.get("cleanup_pending", []))
                if pending_cleanup:
                    from zet.services.image_candidate_board_service import cleanup
                    from zet.services.recent_render_service import RecentRenderStore
                    recent = RecentRenderStore(self.app)
                    for relative in pending_cleanup:
                        candidate_id = Path(relative).name
                        if relative.startswith("renders/"):
                            for key in record.get("pairs", {}):
                                recent.remove_candidate(candidate_id, f"pose:{record['pose_id']}:{key}")
                    cleanup(path.parent, pending_cleanup)
                    record["cleanup_pending"] = []
                    self.repository.save(record, record["revision"])
                    record = self._read(scope["character"], scope["phase"],
                                        scope["costume"], scope.get("outerwear", ""))
                interrupted_review = False
                for key, board in record.get("pairs", {}).items():
                    review = board.get("review") or {}
                    with _POSE_REVIEW_LOCK:
                        active_review = review.get("id") in _ACTIVE_POSE_REVIEW_IDS
                    if review.get("status") == "RUNNING" and not active_review:
                        review.update(status="FAILED", error="Luna Review was interrupted. Retry review when ready.")
                        interrupted_review = True
                if interrupted_review:
                    self.repository.save(record, record["revision"])
                    record = self._read(scope["character"], scope["phase"],
                                        scope["costume"], scope.get("outerwear", ""))
                for key, board in record.get("pairs", {}).items():
                    recovered_preparation = []
                    for candidate_id in board.get("slots", []):
                        candidate = board.get("candidates", {}).get(candidate_id or "") or {}
                        if candidate.get("status") == "PREPARED":
                            recovered_preparation.append(candidate_id)
                    if recovered_preparation:
                        self.dispatch_prepared(scope["character"], scope["phase"], scope["costume"],
                                               scope.get("outerwear", ""),
                                               [{"body_view": key.split(":", 1)[0],
                                                 "head_view": key.split(":", 1)[1],
                                                 "candidate_ids": recovered_preparation}])
                    if not recovered_preparation and not any((board.get("candidates", {}).get(candidate_id or "") or {}).get("status")
                               in {"SUBMITTING", "QUEUED", "RUNNING"} for candidate_id in board.get("slots", [])):
                        continue
                    body_view, head_view = key.split(":", 1)
                    self.progress(scope["character"], scope["phase"], scope["costume"],
                                  scope.get("outerwear", ""), body_view, head_view)
            except (OSError, ValueError, KeyError, TypeError):
                continue

    @locked_pose
    def stop(self, character, phase, costume, outerwear, body_view, head_view, expected_revision):
        key = f"{body_view}:{head_view}"
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before stopping this run.")
        board = record["pairs"].get(key) or {}
        if board.get("run_status") not in {"RUNNING", "STOPPING"}:
            raise CostumePoseError("This pair has no active run to stop.")
        board["stop_requested"] = True
        board["run_status"] = "STOPPING"
        self.repository.save(record, expected_revision)
        for candidate_id in list(board.get("slots", [])):
            if not candidate_id:
                continue
            current = self._read(character, phase, costume, outerwear)
            current_candidate = current["pairs"][key]["candidates"].get(candidate_id) or {}
            if current_candidate.get("status") == "SUBMITTING":
                latest = self._read(character, phase, costume, outerwear)
                candidate = latest["pairs"][key]["candidates"][candidate_id]
                if candidate.get("upscale_request"):
                    candidate.pop("upscale_request", None)
                    candidate.update(status="COMPLETE", error="Upscale stopped before submission.")
                else:
                    candidate.update(status="FAILED", error="Stopped before submission.")
                self.repository.save(latest, latest["revision"])
            elif current_candidate.get("status") == "QUEUED" and current_candidate.get("ask_id"):
                owner = {"consumer": "zet-costume-poses", "universe_id": self.app.universe_id,
                    "target_id": current_candidate["request"]["target_id"], "candidate_id": candidate_id,
                    "attempt_id": current_candidate["attempt_id"], "character": character, "phase": phase,
                    "costume": costume, "outerwear": outerwear, "view": f"{key}:{current_candidate['slot']}"}
                def commit(_ask_id):
                    latest = self._read(character, phase, costume, outerwear)
                    candidate = latest["pairs"][key]["candidates"].get(candidate_id)
                    if candidate and candidate.get("attempt_id") == current_candidate.get("attempt_id"):
                        if candidate.get("upscale_request"):
                            candidate.pop("upscale_request", None)
                            candidate.update(status="COMPLETE", error="Upscale stopped while queued.")
                        else:
                            candidate.update(status="FAILED", error="Stopped while queued.")
                        self.repository.save(latest, latest["revision"])
                try:
                    self.production.cancel_queued(current_candidate["ask_id"], {"image_production": owner}, commit)
                except RenderAlreadyStarted:
                    # A render that crossed the queue boundary remains valid work and settles normally.
                    pass
        latest = self._read(character, phase, costume, outerwear)
        latest_board = latest["pairs"][key]
        if all((latest_board["candidates"].get(item or "") or {}).get("status") not in
               {"SUBMITTING", "QUEUED", "RUNNING"} for item in latest_board.get("slots", [])):
            latest_board["run_status"] = "STOPPED"
            self.repository.save(latest, latest["revision"])
        return self.progress(character, phase, costume, outerwear, body_view, head_view)

    @locked_pose
    def retry(self, character, phase, costume, outerwear, body_view, head_view, *,
              expected_revision, approved_effects):
        key = f"{body_view}:{head_view}"
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before retrying this pair.")
        board = record["pairs"].get(key) or {}
        if board.get("run_status") in {"RUNNING", "STOPPING"}:
            raise CostumePoseError("Wait for the active pair run to settle before retrying it.")
        failed = [board["candidates"][candidate_id] for candidate_id in board.get("slots", [])
                  if candidate_id and (board["candidates"].get(candidate_id) or {}).get("status") == "FAILED"]
        if not failed:
            raise CostumePoseError("This pair has no failed candidates to retry.")
        dressing = self._source(character, phase, "costume-dressing", costume, outerwear, body_view)
        head = self._source(character, phase, "head-image-edit", "", "", head_view)
        if not dressing["available"] or not head["available"]:
            raise CostumePoseError("Both current source locks are required to retry this pair.")
        changed = any((candidate.get("source_identities") or {}).get(role) != self._identity(source)
                      for candidate in board["candidates"].values()
                      if candidate.get("run_id") == board.get("run_id")
                      for role, source in (("costume", dressing), ("head", head)))
        if changed:
            return self.prepare(character, phase, costume, outerwear, body_view, head_view,
                quality=failed[0].get("quality", "draft"), expected_revision=expected_revision,
                approved_effects=approved_effects)
        for candidate in failed:
            candidate.update(status="PREPARED", error="")
            for field in ("attempt_id", "ask_id", "output_path"):
                candidate.pop(field, None)
        board.pop("stop_requested", None)
        board["run_status"] = "RUNNING"
        board["review"] = {"status": "READY"}
        self.repository.save(record, expected_revision)
        self._clear_todo(record, key, "retried")
        latest = self._read(character, phase, costume, outerwear)
        for candidate_id in board.get("slots", []):
            candidate = latest["pairs"][key]["candidates"].get(candidate_id or "")
            if candidate and candidate.get("status") == "PREPARED":
                self._dispatch(latest, key, candidate)
                latest = self._read(character, phase, costume, outerwear)
        return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)

    @locked_pose
    def start_review(self, character, phase, costume, outerwear, body_view, head_view, expected_revision):
        key = f"{body_view}:{head_view}"
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before starting Luna Review.")
        board = record["pairs"].get(key) or {}
        if board.get("review", {}).get("status") == "RUNNING":
            raise CostumePoseError("Wait for the current Luna Review to finish.")
        if board.get("run_status") in {"RUNNING", "STOPPING"}:
            raise CostumePoseError("Wait for this pose run to settle before reviewing its finished candidates.")
        candidates = [board["candidates"][cid] for cid in board.get("slots", []) if cid
                      and board["candidates"].get(cid, {}).get("status") == "COMPLETE"]
        if not candidates:
            raise CostumePoseError("Finish at least one candidate before running Luna Review.")
        review_id = uuid4().hex
        prior_selection = board.get("selected_id", "")
        cohort = [{"candidate_id": candidate["id"], "run_id": candidate.get("run_id", ""),
                   "image_path": candidate["image_path"], "prompt": candidate["prompt"],
                   "render_request": candidate["request"]}
                  for candidate in candidates]
        cohort_signature = hashlib.sha256(json.dumps(
            cohort, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        prior_review = board.get("review") or {}
        if (prior_review.get("status") == "COMPLETE"
                and prior_review.get("cohort_signature") == cohort_signature):
            return {"status": "COMPLETE", "review_id": prior_review.get("id", ""), "reused": True}
        board["review"] = {"id": review_id, "status": "RUNNING",
                           "run_id": board.get("run_id", ""),
                           "candidate_ids": [item["candidate_id"] for item in cohort],
                           "cohort_signature": cohort_signature,
                           "missing_slots": [{"slot": index + 1,
                                              "status": candidate.get("status", "MISSING")}
                                             for index, candidate_id in enumerate(board.get("slots", []))
                                             for candidate in [board.get("candidates", {}).get(candidate_id or "") or {}]
                                             if candidate.get("status") != "COMPLETE"],
                           "cohort": cohort,
                           "selection_revision": board.get("selection_revision", 0)}
        self.repository.save(record, expected_revision)
        with _POSE_REVIEW_LOCK:
            _ACTIVE_POSE_REVIEW_IDS.add(review_id)
        try:
            _POSE_REVIEWS.submit(self._review, character, phase, costume, outerwear,
                                 body_view, head_view, review_id, prior_selection,
                                 board.get("selection_revision", 0), cohort,
                                 board.get("run_id", ""))
        except Exception as exc:
            with _POSE_REVIEW_LOCK:
                _ACTIVE_POSE_REVIEW_IDS.discard(review_id)
            latest = self._read(character, phase, costume, outerwear)
            latest["pairs"][key]["review"].update(status="FAILED", error=str(exc))
            self.repository.save(latest, latest["revision"])
            raise CostumePoseError(str(exc)) from exc
        return {"status": "RUNNING", "review_id": review_id}

    def _review(self, character, phase, costume, outerwear, body_view, head_view, review_id,
                prior_selection, prior_selection_revision, cohort, reviewed_run_id):
        key = f"{body_view}:{head_view}"
        try:
            record = self._read(character, phase, costume, outerwear)
            if not cohort:
                raise CostumePoseError("The Luna Review cohort is empty.")
            from zet.services.local_image_ranking_service import review_images_with_luna
            images = [{"candidate_id": item["candidate_id"], "image_path": item["image_path"],
                       "render_request": item["render_request"]} for item in cohort]
            entries, model, prompt = review_images_with_luna(
                criteria=(f"Rank finished costumed poses for Body {body_view} and Head {head_view}. "
                          "Assess head orientation, identity, fixed body and outfit, framing, and the neck, hair, and clothing transitions."),
                candidates=images, current_prompt=cohort[0]["prompt"],
                paths=self.app.ai_proxy_service.ai_proxy_path_service,
                owner={"pose_id": record["pose_id"], "pair": key, "luna_review_id": review_id})
            latest = self._read(character, phase, costume, outerwear)
            latest_board = latest["pairs"][key]
            if (latest_board.get("review", {}).get("id") != review_id or
                    latest_board.get("review", {}).get("run_id") != reviewed_run_id or
                    latest_board.get("review", {}).get("candidate_ids") !=
                    [item["candidate_id"] for item in cohort] or
                    latest_board.get("review", {}).get("cohort_signature") != hashlib.sha256(
                        json.dumps(cohort, sort_keys=True, separators=(",", ":"),
                                   ensure_ascii=False).encode("utf-8")).hexdigest()):
                return
            cohort_ids = {item["candidate_id"] for item in cohort}
            ranked_ids = [entry.get("candidate_id") for entry in entries
                          if isinstance(entry, dict) and entry.get("candidate_id") in cohort_ids]
            entries = [entry for entry in entries if isinstance(entry, dict)
                       and entry.get("candidate_id") in cohort_ids]
            if not ranked_ids:
                raise CostumePoseError("Luna Review returned no candidates from its saved cohort.")
            latest_board["review"].update(status="COMPLETE", entries=entries, model=model, prompt=prompt)
            if (latest_board.get("run_id", "") == reviewed_run_id
                    and latest_board.get("selected_id") == prior_selection
                    and latest_board.get("selection_revision", 0) == prior_selection_revision
                    and not any(item.get("locked") for item in latest_board.get("candidates", {}).values())
                    and ranked_ids):
                latest_board["selected_id"] = ranked_ids[0]
                latest_board.pop("previous_selection_id", None)
                latest_board["selection_revision"] = prior_selection_revision + 1
            self.repository.save(latest, latest["revision"])
            self._sync_selected_todo(character, phase, costume, outerwear,
                {**latest_board, "key": key, "body_view": body_view, "head_view": head_view})
        except Exception as exc:
            try:
                latest = self._read(character, phase, costume, outerwear)
                review = latest["pairs"].get(key, {}).get("review", {})
                if review.get("id") == review_id:
                    review.update(status="FAILED", error=str(exc))
                    self.repository.save(latest, latest["revision"])
            except (OSError, ValueError, KeyError):
                return
        finally:
            with _POSE_REVIEW_LOCK:
                _ACTIVE_POSE_REVIEW_IDS.discard(review_id)

    @locked_pose
    def action(self, character, phase, costume, outerwear, body_view, head_view, candidate_id,
               action, expected_revision, confirm_selected=False):
        key = f"{body_view}:{head_view}"
        record = self._read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before changing this candidate.")
        board = record["pairs"].get(key) or {}
        candidate = (board.get("candidates") or {}).get(candidate_id)
        if not candidate:
            raise CostumePoseError("Candidate no longer belongs to this run.")
        if action in {"select", "unselect", "lock"} and candidate_id not in board.get("slots", []):
            raise CostumePoseError("Choose a candidate from the current board.")
        if action == "upscale":
            if board.get("review", {}).get("status") == "RUNNING":
                raise CostumePoseError("Wait for Luna Review to finish before upscaling.")
            if (candidate.get("status") != "COMPLETE" or candidate.get("quality") != "draft"
                    or candidate.get("locked") or board.get("selected_id") == candidate_id):
                raise CostumePoseError("Upscaling requires an unlocked, unselected, completed Draft pose.")
            source = Path(candidate.get("image_path") or "").resolve()
            if not source.is_file() or not source.is_relative_to(self.library_root):
                raise CostumePoseError("The Draft pose image is unavailable.")
            from zet.services.image_render_request import draft_upscale_request
            directory = self.repository.path(character, phase, costume, outerwear).parent / "renders" / candidate_id / f"upscale-{uuid4().hex}"
            try:
                request = draft_upscale_request(self.app.config, candidate["request"]["target_id"],
                                                candidate_id, {**candidate, "render_mode": "draft"}, source, directory)
            except (OSError, ValueError) as exc:
                raise CostumePoseError(str(exc)) from exc
            self._dispatch(record, key, candidate, request)
        elif action == "select":
            if any(item.get("locked") for item in board.get("candidates", {}).values()):
                raise CostumePoseError("Unlock the current pose before selecting another candidate.")
            if candidate.get("status") != "COMPLETE" or not candidate.get("image_path"):
                raise CostumePoseError("Only a finished pose candidate can be selected.")
            board["selected_id"] = candidate_id
            board.pop("previous_selection_id", None)
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            self.repository.save(record, expected_revision)
            self._clear_todo(record, key, "unselected")
        elif action == "unselect":
            if board.get("selected_id") != candidate_id:
                raise CostumePoseError("Choose the selected Pose candidate to unselect it.")
            if candidate.get("locked"):
                raise CostumePoseError("Unlock the Pose before unselecting it.")
            board["selected_id"] = ""
            board.pop("previous_selection_id", None)
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            self.repository.save(record, expected_revision)
        elif action == "lock":
            if any(item.get("locked") and item.get("id") != candidate_id
                   for item in board.get("candidates", {}).values()):
                raise CostumePoseError("Unlock the current pose before locking another candidate.")
            if candidate.get("status") != "COMPLETE" or not candidate.get("image_path"):
                raise CostumePoseError("Only an available finished pose can be locked.")
            image = Path(candidate["image_path"]).resolve()
            if not image.is_relative_to(self.library_root) or not image.is_file():
                raise CostumePoseError("The pose image is unavailable.")
            candidate["locked"] = True
            board["selected_id"] = candidate_id
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
            record["revision"] += 1
            from zet.services.workflow_lock_journal import commit
            def change(operation_id, stage):
                def publish(asset):
                    candidate.update(locked_image_path=asset["image_path"], asset_id=asset["asset_id"], locked=True)
                    stage()
                self.app.entity_library_service.bind_workflow_lock(owner, candidate_id, image,
                    label=f"{character} · {phase} · {costume} · Body {body_view} · Head {head_view} · {candidate['quality'].title()}",
                    prompt=candidate["prompt"], character=character, phase=phase, operation_id=operation_id,
                    facets=[{"namespace": "workflow", "value": "costume-pose"},
                            {"namespace": "body_view", "value": body_view},
                            {"namespace": "head_view", "value": head_view},
                            {"namespace": "quality", "value": candidate["quality"]},
                            {"namespace": "costume", "value": costume},
                            *([{"namespace": "outerwear", "value": outerwear}] if outerwear else [])],
                    tags=["COSTUME_POSE"],
                    before_commit=publish)

            try:
                commit(self.repository.path(character, phase, costume, outerwear),
                       self.app.entity_library_service, record, self._write_journal_record, change)
            except Exception as exc:
                raise CostumePoseError(str(exc)) from exc
            self.app.request_library_index_refresh()
            record = self._read(character, phase, costume, outerwear)
            self._clear_todo(record, key, f"locked:{candidate_id}")
        elif action == "unlock":
            if not candidate.get("locked") or not candidate.get("asset_id"):
                raise CostumePoseError("Choose the locked pose to unlock.")
            owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
            candidate["locked"] = False
            for field in ("locked_image_path", "asset_id"):
                candidate.pop(field, None)
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            record["revision"] += 1
            from zet.services.workflow_lock_journal import commit
            def change(operation_id, stage):
                self.app.entity_library_service.preserve_and_unbind_workflow_locks(
                    [owner], operation_id=operation_id, archive=True, before_commit=stage)

            try:
                commit(self.repository.path(character, phase, costume, outerwear),
                       self.app.entity_library_service, record, self._write_journal_record, change)
            except Exception as exc:
                raise CostumePoseError(str(exc)) from exc
        elif action == "clear":
            if candidate_id not in (board.get("slots") or []):
                raise CostumePoseError("Candidate no longer belongs to this slot.")
            if candidate.get("status") in {"PREPARED", "SUBMITTING", "QUEUED", "RUNNING"}:
                raise CostumePoseError("Wait for this candidate's render to settle before deleting it.")
            if candidate.get("locked"):
                raise CostumePoseError("Unlock the Pose before deleting it.")
            if board.get("selected_id") == candidate_id and not confirm_selected:
                raise CostumePoseError("Confirm deleting the selected Pose candidate.")
            was_selected = board.get("selected_id") == candidate_id
            slot_index = board["slots"].index(candidate_id)
            board["slots"][slot_index] = None
            del board["candidates"][candidate_id]
            if board.get("review", {}).get("status") in {"COMPLETE", "RUNNING"}:
                board["review"]["status"] = "OBSOLETE"
                board["review"]["obsolete_reason"] = "The candidate set changed."
            if was_selected:
                board["selected_id"] = ""
                board.pop("previous_selection_id", None)
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            workspace = self.repository.path(character, phase, costume, outerwear).parent
            relative = (Path("renders") / candidate_id).as_posix()
            pending = record.setdefault("cleanup_pending", [])
            if relative not in pending:
                pending.append(relative)
            self.repository.save(record, expected_revision)
            if was_selected:
                self._clear_todo(record, key, f"deleted:{candidate_id}")
            from zet.services.recent_render_service import RecentRenderStore
            RecentRenderStore(self.app).remove_candidate(candidate_id, f"pose:{record['pose_id']}:{key}")
            try:
                from zet.services.image_candidate_board_service import cleanup
                cleanup(workspace, [relative])
                latest = self._read(character, phase, costume, outerwear)
                latest["cleanup_pending"] = [item for item in latest.get("cleanup_pending", []) if item != relative]
                self.repository.save(latest, latest["revision"])
            except (OSError, ValueError):
                pass
        else:
            raise CostumePoseError("Choose select, unselect, lock, unlock, or clear.")
        return self.pair_detail(character, phase, costume, outerwear, body_view, head_view,
                                sync_todo=action not in {"lock", "unlock"})

    def bulk_delete_preview(self, character, phase, costume, outerwear, body_view, head_view, mode):
        if mode not in {"delete-drafts", "delete-non-selected"}:
            raise CostumePoseError("Choose Delete Drafts or Delete Non-Selected.")
        record = self._read(character, phase, costume, outerwear)
        key = f"{body_view}:{head_view}"
        board = record.get("pairs", {}).get(key) or {}
        candidates = board.get("candidates", {})
        slots = board.get("slots", [])
        keep = set() if mode == "delete-drafts" else ({board.get("selected_id")} |
            {candidate_id for candidate_id, item in candidates.items() if item.get("locked")})
        if mode == "delete-non-selected" and not any(candidate_id and candidate_id in keep for candidate_id in slots):
            raise CostumePoseError("Select or lock an image to keep first.")
        targets = [{"candidate_id": candidate_id, "slot": index + 1}
                   for index, candidate_id in enumerate(slots) if candidate_id and candidate_id in candidates
                   and candidate_id not in keep
                   and (mode != "delete-drafts" or candidates[candidate_id].get("quality", "draft") == "draft")]
        active_statuses = {"PREPARED", "SUBMITTING", "QUEUED", "RUNNING"}
        active_slots = [item["slot"] for item in targets
                        if candidates[item["candidate_id"]].get("status") in active_statuses]
        if active_slots:
            raise CostumePoseError("Wait for active Pose renders to settle before deleting these candidates.")
        effects = []
        for target in targets:
            candidate_id = target["candidate_id"]
            if board.get("selected_id") == candidate_id:
                effects.append({"id": f"select:{candidate_id}", "candidate_id": candidate_id,
                                "label": f"Clear selected Pose in slot {target['slot']}"})
            if candidates[candidate_id].get("locked"):
                effects.append({"id": f"lock:{candidate_id}", "candidate_id": candidate_id,
                                "label": f"Archive locked Pose in slot {target['slot']}"})
        return {"targets": targets, "active_slots": active_slots, "protected_effects": effects,
                "revision": record["revision"]}

    def bulk_delete(self, character, phase, costume, outerwear, body_view, head_view, mode,
                    expected_revision, approved_effects):
        from zet.services.workflow_storage import file_lock
        path = self.repository.path(character, phase, costume, outerwear)
        with file_lock(path.with_suffix(".lock")):
            preview = self.bulk_delete_preview(character, phase, costume, outerwear, body_view, head_view, mode)
            if preview["revision"] != expected_revision:
                raise CostumePoseError("Poses changed. Refresh the board and review the deletion again.")
            required = {effect["id"] for effect in preview["protected_effects"]}
            if not isinstance(approved_effects, list) or set(approved_effects) != required:
                raise CostumePoseError("Approve each selected or locked Pose affected by deletion.")
            if not preview["targets"]:
                return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)
            record = self._read(character, phase, costume, outerwear)
            key = f"{body_view}:{head_view}"
            board = record["pairs"][key]
            targets = [item["candidate_id"] for item in preview["targets"]]
            locked = [candidate_id for candidate_id in targets if board["candidates"][candidate_id].get("locked")]
            workspace = path.parent
            relative = [f"renders/{candidate_id}" for candidate_id in targets]
            was_selected = board.get("selected_id") in targets
            for candidate_id in targets:
                board["slots"][board["slots"].index(candidate_id)] = None
                del board["candidates"][candidate_id]
            if board.get("review", {}).get("status") in {"COMPLETE", "RUNNING"}:
                board["review"]["status"] = "OBSOLETE"
                board["review"]["obsolete_reason"] = "The candidate set changed."
            if was_selected:
                board["selected_id"] = ""
                board.pop("previous_selection_id", None)
            board["selection_revision"] = board.get("selection_revision", 0) + 1
            record.setdefault("cleanup_pending", []).extend(item for item in relative
                                                              if item not in record.get("cleanup_pending", []))
            record["revision"] += 1
            if locked:
                from zet.services.workflow_lock_journal import commit
                owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
                def change(operation_id, stage):
                    self.app.entity_library_service.preserve_and_unbind_workflow_locks(
                        [owner], operation_id=operation_id, archive=True, before_commit=stage)
                commit(path, self.app.entity_library_service, record, self._write_journal_record, change)
            else:
                self.repository.save(record, expected_revision)
            from zet.services.recent_render_service import RecentRenderStore
            recent = RecentRenderStore(self.app)
            for candidate_id in targets:
                recent.remove_candidate(candidate_id, f"pose:{record['pose_id']}:{key}")
            if was_selected:
                self._clear_todo(record, key, "bulk-deleted")
            try:
                from zet.services.image_candidate_board_service import cleanup
                cleanup(workspace, relative)
                latest = self._read(character, phase, costume, outerwear)
                latest["cleanup_pending"] = [item for item in latest.get("cleanup_pending", []) if item not in relative]
                self.repository.save(latest, latest["revision"])
            except (OSError, ValueError):
                pass
            return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)

    @staticmethod
    def _identity(source):
        return {key: source.get(key, "") for key in
                ("pipeline", "view", "candidate_id", "attempt_id", "output_key")}
