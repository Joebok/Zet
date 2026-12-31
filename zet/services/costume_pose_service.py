"""Pair identity, current source discovery, and Pose-local source advisories."""
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone
import random
import math
from concurrent.futures import ThreadPoolExecutor

_POSE_REVIEWS = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-pose-review")

from zet.repositories.costume_pose_repository import CostumePoseRepository
from zet.services.character_asset_container_service import CharacterAssetContainerService
from zet.services.atomic_file_service import write_json_atomic
from zet.services.image_production_service import ImageProductionService
from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER, VIEW_ORDER


class CostumePoseError(ValueError):
    pass


class CostumePoseService:
    TURN_OFFSETS = (2, 1, -1, -2)

    def __init__(self, app):
        self.app = app
        self.containers = CharacterAssetContainerService(app)
        self.repository = CostumePoseRepository(app.config.base_library_path, app.universe_id)
        self.library_root = Path(app.config.base_library_path).resolve()
        self.production = ImageProductionService(app)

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
            return {"available": True, "candidate_id": candidate_id,
                    "asset_id": candidate["inventory_asset_id"], "view": view, "pipeline": pipeline,
                    "quality": candidate.get("render_mode", "draft"), "label": asset.get("label", ""),
                    "path": str(image), "revision": value.get("revision", 0)}
        except (ValueError, OSError, KeyError) as exc:
            return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                    "pipeline": pipeline, "error": str(exc)}

    def overview(self, character, phase, costume, outerwear=""):
        try:
            costume_scope = self.containers._scope(character, phase, "costume-dressing", costume,
                                                    outerwear=outerwear)
        except ValueError as exc:
            raise CostumePoseError(str(exc)) from exc
        costume = costume_scope["costume"]
        outerwear = costume_scope["outerwear"]
        aligned = {view: self._source(character, phase, "costume-dressing", costume,
                                      outerwear, view) for view in DISPLAY_VIEW_ORDER}
        heads = {view: self._source(character, phase, "head-image-edit", "", "", view)
                 for view in DISPLAY_VIEW_ORDER}
        saved = self.repository.read(character, phase, costume, outerwear)
        groups = []
        for body_view in DISPLAY_VIEW_ORDER:
            entries = []
            for pair in self.pairs(body_view):
                key = f"{pair['body_view']}:{pair['head_view']}"
                record = saved["pairs"].get(key) or {"candidates": {}, "selected_id": ""}
                current = (aligned[body_view], heads[pair["head_view"]])
                changed = any(source.get("candidate_id") and
                              (candidate.get("source_identities") or {}).get(role) != self._identity(source)
                              for candidate in record.get("candidates", {}).values()
                              for role, source in zip(("costume", "head"), current))
                candidates = [{key_name: candidate.get(key_name) for key_name in
                               ("id", "status", "quality", "slot", "run_id", "error", "review", "locked")}
                              for candidate in record.get("candidates", {}).values()]
                entries.append({**pair, "key": key, "available": all(source["available"] for source in current),
                    "missing": [source for source in current if not source["available"]],
                    "candidates": candidates,
                    "selected_id": record.get("selected_id", ""), "reference_changed": bool(changed)})
                entries[-1]["review"] = record.get("review", {})
            groups.append({"body_view": body_view, "aligned": aligned[body_view], "pairs": entries})
        return {"pose_id": saved["pose_id"], "revision": saved["revision"], "scope": saved["scope"],
                "groups": groups}

    def pair_detail(self, character, phase, costume, outerwear, body_view, head_view):
        if head_view not in {pair["head_view"] for pair in self.pairs(body_view)}:
            raise CostumePoseError("Choose one of the supported turns for this body view.")
        overview = self.overview(character, phase, costume, outerwear)
        group = next(item for item in overview["groups"] if item["body_view"] == body_view)
        return next(item for item in group["pairs"] if item["head_view"] == head_view)

    def candidate_image(self, character, phase, costume, outerwear, body_view, head_view, candidate_id):
        record = self.repository.read(character, phase, costume, outerwear)
        board = record["pairs"].get(f"{body_view}:{head_view}") or {}
        candidate = (board.get("candidates") or {}).get(candidate_id)
        if (candidate_id not in board.get("slots", []) and candidate_id != board.get("selected_id")) or not candidate:
            raise CostumePoseError("Candidate no longer belongs to this run.")
        image = Path(candidate.get("locked_image_path") or candidate.get("image_path") or "").resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise CostumePoseError("The pose image is unavailable.")
        return image

    @staticmethod
    def _prompt(character, phase, costume, outerwear, body, head):
        outfit = costume.replace("_", " ")
        if outerwear:
            outfit += " layered with " + outerwear.replace("_", " ")
        return (f"Edit the costumed character in image 1, preserving its exact body pose, camera framing, "
                f"body orientation ({body.replace('_', ' ')}), outfit ({outfit}), lighting, and style. "
                f"Turn only the entire head to {head.replace('_', ' ')} and adapt the neck join, hair silhouette "
                "and drape, and local clothing overlap naturally. Image 2 is the identity and target head-angle "
                f"reference for {character}, {phase}. Keep the torso facing {body.replace('_', ' ')}. "
                "Reveal only facial details visible from the target angle. Do not change the body pose or outfit.")

    def prepare(self, character, phase, costume, outerwear, body_view, head_view, *, quality,
                expected_revision, approved_effects):
        if quality not in {"draft", "final"}:
            raise CostumePoseError("Choose Draft or Final quality.")
        path = self.repository.path(character, phase, costume, outerwear)
        record = self.repository.read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before running this pair.")
        pair = self.pair_detail(character, phase, costume, outerwear, body_view, head_view)
        if not pair["available"]:
            raise CostumePoseError("Both the current Dressing and Head Image Edit locks are required.")
        key = f"{body_view}:{head_view}"
        board = record["pairs"].setdefault(key, {"candidates": {}, "slots": [None] * 4, "selected_id": ""})
        if any(candidate.get("locked") for candidate in board["candidates"].values()):
            raise CostumePoseError("Unlock this pose before running a replacement.")
        effects = [f"select:{board['selected_id']}"] if board.get("selected_id") else []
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
        prompt = self._prompt(character, phase, costume, outerwear, body_view, head_view)
        captured = frozen_input(root / "inputs", prompt, [
            {**dressing, "role": "costume_canvas"}, {**head, "role": "head_reference"}], preset,
                render_sizing=sizing)
        record["revision"] += 1
        previous_selection = board.get("selected_id", "")
        board.update(run_id=run_id, run_status="RUNNING", selected_id=previous_selection,
                     previous_selection_id=previous_selection, slots=[None] * 4)
        candidates = {}
        for index in range(4):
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
                    "slot": index + 1, "run_id": run_id, "prompt": captured["prompt"], "request": request,
                    "source_identities": {"costume": self._identity(dressing), "head": self._identity(head)},
                    "image_path": "", "created_at": datetime.now(timezone.utc).isoformat()}
            candidates[candidate_id] = candidate
            board["slots"][index] = candidate_id
        board["candidates"].update(candidates)
        self.repository.save(record, expected_revision)
        for candidate in candidates.values():
            self._dispatch(record, key, candidate)
        return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)

    def _dispatch(self, record, key, candidate):
        request = candidate["request"]
        attempt = uuid4().hex
        candidate.update(status="SUBMITTING", attempt_id=attempt)
        scope = record["scope"]
        root = self.repository.path(scope["character"], scope["phase"], scope["costume"], scope["outerwear"]).parent
        record = self.repository.read(scope["character"], scope["phase"], scope["costume"], scope["outerwear"])
        record["pairs"][key]["candidates"][candidate["id"]].update(status="SUBMITTING", attempt_id=attempt)
        self.repository.save(record, record["revision"])
        candidate = record["pairs"][key]["candidates"][candidate["id"]]
        path = root / "runs" / candidate["run_id"] / "prompt.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(candidate["prompt"], encoding="utf-8")
        owner = {"consumer": "zet-costume-poses", "universe_id": self.app.universe_id,
                 "target_id": request["target_id"], "candidate_id": candidate["id"], "attempt_id": attempt,
                 "character": scope["character"], "phase": scope["phase"], "costume": scope["costume"],
                 "outerwear": scope["outerwear"], "view": f"{key}:{candidate['slot']}"}
        ask_id = f"pose_{record['pose_id']}_{candidate['id']}_{attempt}"
        manifest = {"ask_id": ask_id,
                    "transport_job_id": ask_id, "pipeline_stage": "COSTUME_POSE_RENDER",
                    "image_production": owner, "pipeline": "costume-pose"}
        try:
            result = self.production.submit(request, manifest=manifest, prompt_path=path,
                output_directory=root / "renders" / candidate["id"] / "attempts" / attempt,
                consumer="zet-costume-poses")
            candidate.update(status="QUEUED", ask_id=result["ask_id"], output_path=result["output_path"])
        except Exception as exc:
            candidate.update(status="FAILED", error=str(exc))
        current = self.repository.read(scope["character"], scope["phase"], scope["costume"], scope["outerwear"])
        current["pairs"][key]["candidates"][candidate["id"]] = candidate
        self.repository.save(current, current["revision"])

    def progress(self, character, phase, costume, outerwear, body_view, head_view):
        key = f"{body_view}:{head_view}"
        record = self.repository.read(character, phase, costume, outerwear)
        board = record["pairs"].get(key)
        if not board:
            raise CostumePoseError("This pose pair has no saved run.")
        changed = False
        workspace = self.repository.path(character, phase, costume, outerwear).parent
        for candidate_id in board.get("slots", []):
            candidate = board["candidates"].get(candidate_id or "")
            if not candidate or candidate.get("status") not in {"SUBMITTING", "QUEUED", "RUNNING"}:
                continue
            owner = {"consumer": "zet-costume-poses", "universe_id": self.app.universe_id,
                "target_id": candidate["request"]["target_id"], "candidate_id": candidate_id,
                "attempt_id": candidate["attempt_id"], "character": character, "phase": phase,
                "costume": costume, "outerwear": outerwear, "view": f"{key}:{candidate['slot']}"}
            render_root = workspace / "renders" / candidate_id / "attempts" / candidate["attempt_id"]
            update = self.production.reconcile(candidate, owner, render_root,
                f"pose_{record['pose_id']}_{candidate_id}_{candidate['attempt_id']}")
            if any(candidate.get(field) != value for field, value in update.items()):
                candidate.update(update)
                changed = True
        if changed:
            self.repository.save(record, record["revision"])
        board = record["pairs"][key]
        if all(board["candidates"].get(item or "", {}).get("status") in {"COMPLETE", "FAILED"}
               for item in board.get("slots", [])):
            if board.get("run_status") != "FINISHED":
                board["run_status"] = "FINISHED"
                self.repository.save(record, record["revision"])
        return {"status": board.get("run_status", "RUNNING"), "review": board.get("review", {}), "candidates": [
            {field: board["candidates"][item].get(field) for field in
             ("id", "status", "quality", "slot", "error")}
            for item in board.get("slots", []) if item]}

    def start_review(self, character, phase, costume, outerwear, body_view, head_view, expected_revision):
        key = f"{body_view}:{head_view}"
        record = self.repository.read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before starting Luna Review.")
        board = record["pairs"].get(key) or {}
        candidates = [board["candidates"][cid] for cid in board.get("slots", []) if cid
                      and board["candidates"].get(cid, {}).get("status") == "COMPLETE"]
        if not candidates:
            raise CostumePoseError("Finish at least one candidate before running Luna Review.")
        review_id = uuid4().hex
        prior_selection = board.get("selected_id", "")
        board["review"] = {"id": review_id, "status": "RUNNING",
                           "candidate_ids": [candidate["id"] for candidate in candidates]}
        self.repository.save(record, expected_revision)
        _POSE_REVIEWS.submit(self._review, character, phase, costume, outerwear,
                             body_view, head_view, review_id, prior_selection)
        return {"status": "RUNNING", "review_id": review_id}

    def _review(self, character, phase, costume, outerwear, body_view, head_view, review_id, prior_selection):
        key = f"{body_view}:{head_view}"
        try:
            record = self.repository.read(character, phase, costume, outerwear)
            board = record["pairs"][key]
            candidates = [board["candidates"][cid] for cid in board.get("slots", []) if cid
                          and board["candidates"].get(cid, {}).get("status") == "COMPLETE"]
            from zet.services.local_image_ranking_service import review_images_with_luna
            images = [{"candidate_id": item["id"], "image_path": item["image_path"],
                       "render_request": item["request"]} for item in candidates]
            entries, model, prompt = review_images_with_luna(
                criteria=(f"Rank finished costumed poses for Body {body_view} and Head {head_view}. "
                          "Assess head orientation, identity, fixed body and outfit, framing, and the neck, hair, and clothing transitions."),
                candidates=images, current_prompt=candidates[0]["prompt"],
                paths=self.app.ai_proxy_service.ai_proxy_path_service,
                owner={"pose_id": record["pose_id"], "pair": key, "luna_review_id": review_id})
            latest = self.repository.read(character, phase, costume, outerwear)
            latest_board = latest["pairs"][key]
            if (latest_board.get("review", {}).get("id") != review_id or
                    latest_board.get("review", {}).get("candidate_ids") != [item["id"] for item in candidates]):
                return
            ranked_ids = [entry["candidate_id"] for entry in entries]
            latest_board["review"].update(status="COMPLETE", entries=entries, model=model, prompt=prompt)
            if latest_board.get("selected_id") == prior_selection and ranked_ids:
                latest_board["selected_id"] = ranked_ids[0]
            self.repository.save(latest, latest["revision"])
        except Exception as exc:
            try:
                latest = self.repository.read(character, phase, costume, outerwear)
                review = latest["pairs"].get(key, {}).get("review", {})
                if review.get("id") == review_id:
                    review.update(status="FAILED", error=str(exc))
                    self.repository.save(latest, latest["revision"])
            except (OSError, ValueError, KeyError):
                return

    def action(self, character, phase, costume, outerwear, body_view, head_view, candidate_id,
               action, expected_revision):
        key = f"{body_view}:{head_view}"
        record = self.repository.read(character, phase, costume, outerwear)
        if record["revision"] != expected_revision:
            raise CostumePoseError("Poses changed. Refresh before changing this candidate.")
        board = record["pairs"].get(key) or {}
        candidate = (board.get("candidates") or {}).get(candidate_id)
        if (candidate_id not in board.get("slots", []) and candidate_id != board.get("selected_id")) or not candidate:
            raise CostumePoseError("Candidate no longer belongs to this run.")
        if action == "select":
            if any(item.get("locked") for item in board.get("candidates", {}).values()):
                raise CostumePoseError("Unlock the current pose before selecting another candidate.")
            if candidate.get("status") != "COMPLETE" or not candidate.get("image_path"):
                raise CostumePoseError("Only a finished pose candidate can be selected.")
            board["selected_id"] = candidate_id
            board.pop("previous_selection_id", None)
            self.repository.save(record, expected_revision)
        elif action == "lock":
            if candidate.get("status") != "COMPLETE" or not candidate.get("image_path"):
                raise CostumePoseError("Only an available finished pose can be locked.")
            image = Path(candidate["image_path"]).resolve()
            if not image.is_relative_to(self.library_root) or not image.is_file():
                raise CostumePoseError("The pose image is unavailable.")
            candidate["locked"] = True
            board["selected_id"] = candidate_id
            scope = record["scope"]
            owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
            asset_id = candidate["asset_id"]

            def publish(asset):
                candidate.update(locked_image_path=asset["image_path"], asset_id=asset["asset_id"], locked=True)
                self.repository.save(record, expected_revision)

            try:
                self.app.entity_library_service.bind_workflow_lock(owner, candidate_id, image,
                    label=f"{character} · {phase} · {costume} · Body {body_view} · Head {head_view} · {candidate['quality'].title()}",
                    prompt=candidate["prompt"], character=character, phase=phase, operation_id=uuid4().hex,
                    before_commit=publish)
            except Exception as exc:
                raise CostumePoseError(str(exc)) from exc
            self.app.request_library_index_refresh()
        elif action == "unlock":
            if not candidate.get("locked") or not candidate.get("asset_id"):
                raise CostumePoseError("Choose the locked pose to unlock.")
            owner = self.app.entity_library_service.lock_owner("costume-pose", record["pose_id"], key)
            candidate["locked"] = False
            for field in ("locked_image_path", "asset_id"):
                candidate.pop(field, None)

            def publish_unlock():
                self.repository.save(record, expected_revision)

            try:
                self.app.entity_library_service.preserve_and_unbind_workflow_locks(
                    [owner], operation_id=uuid4().hex, before_commit=publish_unlock)
            except Exception as exc:
                raise CostumePoseError(str(exc)) from exc
        else:
            raise CostumePoseError("Choose select, lock, or unlock.")
        return self.pair_detail(character, phase, costume, outerwear, body_view, head_view)

    @staticmethod
    def _identity(source):
        return {key: source.get(key, "") for key in ("pipeline", "view", "candidate_id", "asset_id")}
