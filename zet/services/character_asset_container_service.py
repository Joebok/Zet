"""Persistent character Asset Containers with one mixed-quality board per view."""
from __future__ import annotations

from pathlib import Path
from uuid import uuid4
import hashlib
import json
import os
import copy
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
import threading

_LUNA_REVIEW_WORKERS = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-luna-review")
_LUNA_REVIEW_ACTIVE = set()
_LUNA_REVIEW_ACTIVE_LOCK = threading.Lock()

from zet.services.character_container_identity import normalized, container_path, container_paths

from zet.services.atomic_file_service import write_json_atomic
from zet.services.local_image_pipeline_policy import local_image_pipeline_config
from zet.services.workflow_storage import file_lock
from zet.services.image_candidate_board_service import (
    lock as lock_candidate,
    select as select_candidate,
    unselect as unselect_candidate,
    unlock as unlock_candidate,
)
from zet.services.image_candidate_board_service import allocate as allocate_candidates, cleanup, remove, retry_request
from zet.services.image_candidate_board_service import record_harvests, record_render_start, record_render_completion
from zet.services.image_production_service import ImageProductionService
from zet.services.image_render_request import draft_upscale_request, verify_upscale_output


class CharacterAssetContainerError(ValueError):
    pass


class CharacterAssetContainerService:
    PIPELINES = ("body-reference", "head-image-edit",
                 "character-assembly", "costume-dressing")

    def __init__(self, app):
        self.app = app
        self.library_root = Path(app.config.base_library_path).resolve()
        self.character_root = Path(app.config.base_character_path).resolve()
        self._publishing_board = False
        self.image_production = ImageProductionService(app)

    def _scope(self, character: str, phase: str, pipeline: str, costume: str = "", *, outerwear: str = "") -> dict:
        pipeline = str(pipeline).strip().lower()
        if pipeline not in self.PIPELINES:
            raise CharacterAssetContainerError("Choose a supported character pipeline.")
        try:
            local_image_pipeline_config(pipeline)
        except ValueError as exc:
            raise CharacterAssetContainerError(str(exc)) from exc
        character, phase = str(character).strip(), str(phase).strip()
        if not character or not phase:
            raise CharacterAssetContainerError("Choose a character and phase.")
        root = self.character_root
        character_path = (root / character).resolve()
        phase_path = (character_path / phase).resolve()
        if (character_path.parent != root or phase_path.parent != character_path
                or not phase_path.is_dir()):
            raise CharacterAssetContainerError("The selected character phase is unavailable.")
        costume = str(costume).strip()
        outerwear = str(outerwear).strip()
        if pipeline == "costume-dressing":
            if not costume:
                raise CharacterAssetContainerError("Choose a costume for this Dressing container.")
            from zet.services.costume_service import CostumeService
            costumes = CostumeService(self.app.asset_repository, self.app.path_service)
            # Existing boards are production records. Master eligibility belongs
            # to new prompt admission, not selection/publication of finished images.
            existing_scope = {"universe_id": str(self.app.universe_id), "character": character,
                              "phase": phase, "pipeline": pipeline,
                              "costume": costumes.safe_costume_slug(costume),
                              "outerwear": costumes.safe_costume_slug(outerwear) if outerwear else "",
                              "views": self._views(pipeline)}
            if self._path(existing_scope).is_file():
                return existing_scope
            available = costumes.list_costumes(character, phase)
            match = next((item for item in available if costume in {item.slug, item.name}), None)
            if not match:
                raise CharacterAssetContainerError("The selected costume is unavailable in this phase.")
            costume = match.slug
            if match.costume_type != "costume":
                raise CharacterAssetContainerError("Choose an ordinary base costume.")
            if outerwear:
                layer = next((item for item in available if outerwear in {item.slug, item.name}), None)
                if not layer or layer.costume_type != "outerwear":
                    raise CharacterAssetContainerError("Choose an outerwear template in this phase.")
                outerwear = layer.slug
        elif costume or outerwear:
            raise CharacterAssetContainerError("Only Costume Dressing containers have a costume.")
        return {"universe_id": str(self.app.universe_id), "character": character,
                "phase": phase, "pipeline": pipeline, "costume": costume, "outerwear": outerwear,
                "views": self._views(pipeline)}

    @staticmethod
    def _views(pipeline: str) -> list[str]:
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        return list(DISPLAY_VIEW_ORDER)

    @staticmethod
    def _same_scope(saved: object, expected: dict) -> bool:
        """Compare container identity while treating view order as presentation."""
        if not isinstance(saved, dict):
            return False
        saved_identity = {key: value for key, value in normalized(saved).items() if key != "views"}
        expected_identity = {key: value for key, value in normalized(expected).items() if key != "views"}
        saved_views = saved.get("views")
        expected_views = expected.get("views")
        return (saved_identity == expected_identity
                and isinstance(saved_views, list) and isinstance(expected_views, list)
                and all(isinstance(view, str) for view in saved_views + expected_views)
                and len(saved_views) == len(set(saved_views))
                and set(saved_views) == set(expected_views))

    def _path(self, scope: dict) -> Path:
        return container_path(self.library_root, scope)

    def saved_scopes(self, character: str, phase: str) -> list[dict]:
        """List existing Dressing identities without creating/recovering boards."""
        root = self.library_root / "_state" / "CharacterAssetContainers"
        pipeline_dir = root / quote(character, safe="-_.") / quote(phase, safe="-_.") / "costume-dressing"
        if not pipeline_dir.is_dir() or pipeline_dir.resolve().parent != (root / quote(character, safe="-_.") / quote(phase, safe="-_.")).resolve():
            return []
        import json
        found = {}
        for path in container_paths(pipeline_dir):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                scope = record.get("scope")
                if (record.get("schema_version") not in {1, 2} or not isinstance(scope, dict)
                        or scope.get("universe_id") != str(self.app.universe_id)
                        or scope.get("character") != character or scope.get("phase") != phase
                        or scope.get("pipeline") != "costume-dressing"
                        or not scope.get("costume") or not scope.get("outerwear")
                        or not self._same_scope(scope, self._scope(character, phase, "costume-dressing", scope["costume"], outerwear=scope["outerwear"]))
                        or self._path(scope).resolve() != path.resolve()):
                    continue
                key = (scope["costume"], scope["outerwear"])
                found[key] = {"pipeline": "costume-dressing", "costume": scope["costume"], "outerwear": scope["outerwear"]}
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                continue
        return list(found.values())

    def detail(self, character: str, phase: str, pipeline: str, costume: str = "", *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = self._path(scope)
        with file_lock(path.with_suffix(".lock")):
            if not self._publishing_board:
                self._recover_publications(path, scope)
            try:
                import json
                if path.is_file():
                    value = json.loads(path.read_text(encoding="utf-8"))
                else:
                    value = self._empty(scope)
                    write_json_atomic(path, value)
            except (OSError, ValueError) as exc:
                raise CharacterAssetContainerError("The Asset Container is unreadable.") from exc
            if value.get("schema_version") not in {1, 2}:
                raise CharacterAssetContainerError("Unsupported container version.")
            if not self._same_scope(value.get("scope"), scope):
                raise CharacterAssetContainerError("The Asset Container scope does not match its location.")
            # The persisted view order is presentation metadata. Return the current
            # order so old containers render consistently after an ordering change.
            value["scope"] = scope
            from zet.services.view_conditioning_service import mirrored_view
            for view, board in value["boards"].items():
                partner = mirrored_view(view)
                board["mirror_view"] = partner if partner in value["boards"] else ""
            default_ratio = "1:1" if pipeline == "head-image-edit" else "2:3"
            value.setdefault("render_settings", {}).setdefault("aspect_ratio", default_ratio)
            if self.image_production.finish_board_withdrawals(value):
                write_json_atomic(path, value)
            pending = value.get("cleanup_pending")
            if pending:
                try:
                    cleanup(path.parent, pending)
                except OSError:
                    pass  # Keep the durable intent for the next read.
                else:
                    del value["cleanup_pending"]
                    write_json_atomic(path, value)
            return copy.deepcopy(value)

    def prompt_freshness(self, character, phase, pipeline, costume, view, *, outerwear: str = ""):
        import json
        from tempfile import TemporaryDirectory

        from zet.services.image_candidate_board_service import prompt_differs

        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            board = value["boards"].get(view)
            if board is None:
                return value
            compiled = {}
            changed = False
            for candidate in board["candidates"].values():
                if not candidate.get("image_path"):
                    continue
                request = candidate.get("render_request") or {}
                provenance = request.get("provenance") or {}
                captured = request.get("prompt") or candidate.get("prompt")
                if not captured:
                    continue
                options = {
                    "render_mode": request.get("settings", {}).get("render_mode", candidate.get("render_mode", "draft")),
                    "apply_phase_change": provenance.get("apply_phase_change", False),
                    "assembly_style_mode": provenance.get("assembly_style_mode", ""),
                    "costume_settings": provenance.get("costume_settings") or
                        value["sources"].get("dressing_settings", {}).get(view),
                }
                key = json.dumps(options, sort_keys=True)
                if key not in compiled:
                    try:
                        with TemporaryDirectory(prefix=".prompt-freshness-", dir=path.parent) as directory:
                            compiled[key] = self.compile_prompt(character, phase, pipeline, costume, view,
                                output_directory=Path(directory), **options, outerwear=outerwear)["prompt"]
                    except (OSError, ValueError):
                        compiled[key] = None
                if compiled[key] is not None:
                    earlier_prompt = prompt_differs(captured, compiled[key])
                    if candidate.get("earlier_prompt", False) != earlier_prompt:
                        if earlier_prompt:
                            candidate["earlier_prompt"] = True
                        else:
                            candidate.pop("earlier_prompt", None)
                        changed = True
            if changed:
                write_json_atomic(path, value)
            return value

    def governing_template(self, character: str, phase: str, pipeline: str, costume: str = "", *, outerwear: str = "") -> Path:
        scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = (self.character_root / scope["character"] / scope["phase"] / "Character.md").resolve()
        if not path.is_relative_to(self.character_root) or not path.is_file():
            raise CharacterAssetContainerError("The current character master template is unavailable.")
        return path

    def _recover_publications(self, container_path: Path, scope: dict) -> None:
        journal_root = container_path.parent / "publications"
        if not journal_root.is_dir():
            return
        for journal_path in sorted(journal_root.glob("*.json")):
            try:
                import json
                with file_lock(container_path.with_suffix(".lock")):
                    if not journal_path.is_file():
                        continue
                    journal = json.loads(journal_path.read_text(encoding="utf-8"))
                    operation_id = str(journal.get("operation_id") or journal_path.stem)
                    if (len(operation_id) != 32 or any(char not in "0123456789abcdef" for char in operation_id)
                            or not self._same_scope(journal.get("scope"), scope)
                            or Path(str(journal.get("container_path") or "")).resolve() != container_path.resolve()):
                        raise ValueError("Publication journal identity does not match its Asset Container.")
                    committed = self.app.entity_library_service.publication_receipt(operation_id) is not None
                    current = json.loads(container_path.read_text(encoding="utf-8")) if container_path.is_file() else None
                    if committed:
                        recovered = journal.get("next")
                        if not isinstance(recovered, dict) or not self._same_scope(recovered.get("scope"), scope):
                            raise ValueError("Committed publication journal is missing its next container state.")
                        if current is not None and (not isinstance(current, dict) or not self._same_scope(current.get("scope"), scope)):
                            raise ValueError("Current container scope does not match its committed publication.")
                        recovered["scope"] = scope
                        next_revision = int(recovered.get("revision", -1))
                        current_revision = int(current.get("revision", -1)) if isinstance(current, dict) else -1
                        same_committed_state = current == recovered
                        if (current is None or (current.get("_pending_publication_id") == operation_id
                                and current_revision <= next_revision)
                                or current_revision < next_revision):
                            write_json_atomic(container_path, recovered)
                        elif current_revision == next_revision and not same_committed_state:
                            # A later board write can share the publication's revision if it
                            # raced with recovery after the in-flight marker was cleared.
                            # Preserve that state instead of replaying an older snapshot.
                            pass
                    elif isinstance(current, dict) and current.get("_pending_publication_id") == operation_id:
                        recovered = journal.get("previous")
                        if not isinstance(recovered, dict) or not self._same_scope(recovered.get("scope"), scope):
                            raise ValueError("Uncommitted publication journal is missing its previous container state.")
                        recovered["scope"] = scope
                        write_json_atomic(container_path, recovered)
                    journal_path.unlink(missing_ok=True)
            except (OSError, ValueError, TypeError) as exc:
                raise CharacterAssetContainerError(f"Could not recover Inventory publication: {exc}") from exc

    def progress(self, character: str, phase: str, pipeline: str, costume: str,
                 view: str, *, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        board = value["boards"].get(view)
        if board is None:
            raise CharacterAssetContainerError("Choose a view in this container.")
        active = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
        slots = [{"candidate_id": candidate_id, "slot": index + 1,
                  "status": candidate["status"], "image": bool(candidate.get("image_path")),
                  "error": candidate.get("error", ""), "locked": bool(candidate.get("locked"))}
                 for index, candidate_id in enumerate(board["slots"]) if candidate_id
                 for candidate in (board["candidates"][candidate_id],)]
        return {"container_id": value["container_id"], "revision": value["revision"],
                "view": view, "slots": slots, "selected_id": board["selected_id"],
                "active": [slot for slot in slots if slot["status"] in active],
                "luna_review": board.get("luna_review", {})}

    def luna_review(self, character: str, phase: str, pipeline: str, costume: str, view: str,
                    *, _review_id: str = "", prompt_options: dict | None = None, outerwear: str = "") -> dict:
        """Rank the current completed mixed-quality board and retain full reviews."""
        import hashlib
        from datetime import datetime, timezone
        from zet.services.local_image_ranking_service import review_images_with_luna

        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            board = value["boards"].get(view)
            if board is None:
                raise CharacterAssetContainerError("Choose a view in this container.")
            candidates = [board["candidates"][cid] for cid in board["slots"] if cid
                          and board["candidates"].get(cid, {}).get("status") == "COMPLETE"
                          and board["candidates"][cid].get("image_path")]
            if not candidates:
                raise CharacterAssetContainerError("Generate at least one image before running Luna Review.")
            review_id = _review_id or uuid4().hex
            images = [Path(item["image_path"]).resolve() for item in candidates]
            ids = [str(item["candidate_id"]) for item in candidates]
            hashes = [hashlib.sha256(image.read_bytes()).hexdigest() for image in images]
            previous = board.get("luna_review", {})
            if not _review_id:
                if previous.get("status") == "RUNNING":
                    with _LUNA_REVIEW_ACTIVE_LOCK:
                        if previous.get("active_id") in _LUNA_REVIEW_ACTIVE:
                            return previous
                    previous = {**previous, "status": "INTERRUPTED", "active_id": ""}
                board["luna_review"] = {**previous, "status": "RUNNING", "active_id": review_id,
                                        "started_at": datetime.now(timezone.utc).isoformat()}
                board["revision"] += 1
                self.save(character, phase, pipeline, costume, value, expected_revision=value["revision"], outerwear=outerwear)
            elif previous.get("active_id") != review_id:
                return previous
            if not _review_id:
                board["luna_review"]["prompt_options"] = prompt_options or {}

        if not _review_id:
            with _LUNA_REVIEW_ACTIVE_LOCK:
                _LUNA_REVIEW_ACTIVE.add(review_id)
            _LUNA_REVIEW_WORKERS.submit(self._run_luna_review_worker, character, phase, pipeline, costume,
                                        view, review_id, prompt_options or {}, outerwear=outerwear)
            if not value["scope"].get("fitting_room_id"):
                from zet.services.todo_service import TodoService
                TodoService(self.app).apply(f"luna-start:{value['container_id']}:{view}:{review_id}",
                    clear=[("board-filled", {"container_id": value["container_id"], "view": view,
                        "character": character, "phase": phase, "pipeline": pipeline,
                        "costume": costume, "outerwear": outerwear})])
            return {"status": "RUNNING", "active_id": review_id}

        criteria = (f"Compare all completed {pipeline.replace('-', ' ')} images for {view}. Rank Draft and Final images together. "
                    "Assess requested view accuracy, source preservation, identity, anatomy, visible detail, and usefulness as a reference. "
                    "Give each image a concise but informative full assessment, noting visible strengths and defects.")
        candidate_requirements = {}
        if pipeline == "head-image-edit":
            from zet.services.character_template_layout_service import captured_head_hair_requirement

            for candidate in candidates:
                requirement = captured_head_hair_requirement(candidate.get("prompt") or "", view)
                if requirement:
                    candidate_requirements[candidate["candidate_id"]] = requirement
            if candidate_requirements:
                criteria += " Apply each captured hair requirement only to its labeled output."
        if pipeline == "body-reference":
            for candidate in candidates:
                captured_prompt = str((candidate.get("render_request") or {}).get("prompt") or "")
                if captured_prompt:
                    candidate_requirements[candidate["candidate_id"]] = (
                        "Evaluate fitment clothing only against this candidate’s captured prompt. " + captured_prompt
                    )
            criteria += (
                " Check the stance of each finished image: both heels and both forefeet should rest on the same floor plane."
                " Treat any raised heel, tiptoe stance, or lifted foot as a material pose defect."
                " Rank otherwise suitable flat-footed images ahead of those with this defect, even if the latter show a clearer angle."
                " In each review, describe visible heel and forefoot contact. Toe contact or a contact shadow alone"
                " is insufficient evidence of a flat-footed stance. If a heel or forefoot is hidden, report the uncertainty."
            )
        elif pipeline == "costume-dressing":
            criteria += (
                " Judge the visible costume against the resolved costume requirements and attached design references. "
                "The matching assembled character guides identity, proportions, pose, and framing; its generic fitment "
                "clothing and bare feet are not the target costume. A selected costume image guides only the visible "
                "garment, jewelry, and equipment details it contains. For a rotated source, judge costume continuity "
                "from the dressed image and target orientation, stance, and framing from the matching assembled character."
            ) if not outerwear else (
                " Assess added outerwear against the captured requirements. Preserve the underlying costume, footwear and equipment except natural occlusion and explicit fitting adjustments. Judge identity, anatomy, pose and framing against the captured base costume image. For rotation preserve the full combined outfit. "
            )
        comparisons = ()
        current_prompt = ""
        current_references = []
        try:
            from tempfile import TemporaryDirectory
            sources = value.get("sources", {})
            prompt_options = prompt_options or board.get("luna_review", {}).get("prompt_options", {})
            phase_change = sources.get("phase_change") or {}
            if "phase_change_by_mode" in sources:
                phase_change = (sources.get("phase_change_by_mode") or {}).get(
                    "final" if candidates[0].get("render_mode") == "final" else "draft", {})
            with TemporaryDirectory(prefix=".luna-current-prompt-", dir=path.parent) as directory:
                compiled = self.compile_prompt(character, phase, pipeline, costume, view,
                    apply_phase_change=prompt_options.get("apply_phase_change", bool(phase_change)),
                    assembly_style_mode=str(prompt_options.get("assembly_style_mode") or sources.get("assembly_style_mode") or ""),
                    render_mode=candidates[0].get("render_mode", "draft"),
                    costume_settings=prompt_options.get("costume_settings") or sources.get("dressing_settings", {}).get(view),
                    output_directory=Path(directory), outerwear=outerwear)
            current_prompt = (compiled.get("review_requirements", "")
                              if pipeline in {"character-assembly", "costume-dressing"}
                              else compiled.get("prompt", ""))
            current_references = compiled.get("reference_inputs", [])
        except (OSError, ValueError, KeyError):
            current_prompt = ""
            current_references = []
        if candidate_requirements:
            current_prompt = ""
            current_references = []
        if pipeline == "character-assembly" and view != "FRONT":
            front_board = value["boards"].get("FRONT", {})
            front = front_board.get("candidates", {}).get(front_board.get("selected_id") or "")
            if front and front.get("image_path"):
                comparisons = ({"path": front["image_path"],
                                "label": "Selected FRONT Assembly. Compare identity and head-to-body "
                                         f"proportions while judging the requested {view} view."},)
        if (pipeline in {"character-assembly", "costume-dressing"}
                and candidates and all((item.get("render_request") or {}).get("inputs") for item in candidates)):
            # Each output already brings its own frozen reference roles into the review.
            # Do not attach a second copy of the current compilation's references.
            current_references = []
        if pipeline == "costume-dressing":
            criteria += (
                " After orientation and identity, prioritize visible layer coverage, wearer-side placement, "
                "independent garment edges, ease and outfit continuity before aesthetic tie-breaks. "
                "Assess only visible, specified traits. In the existing review text identify the decisive "
                "visible miss even for the best available candidate when every candidate misses the target. "
                "Do not claim prompt fidelity when resolved requirements are unavailable."
            )
        try:
            entries, model, prompt = review_images_with_luna(criteria=criteria, candidates=candidates,
                current_prompt=current_prompt, current_references=current_references,
                candidate_requirements=candidate_requirements,
                comparisons=comparisons, paths=self.app.ai_proxy_service.ai_proxy_path_service,
                visible_labels=pipeline in {"character-assembly", "costume-dressing"},
                owner={"container_id": value["container_id"], "pipeline": pipeline, "view": view,
                       "luna_review_id": review_id})
            result = {"status": "COMPLETE", "active_id": "", "review_id": review_id,
                      "candidate_ids": ids, "image_hashes": dict(zip(ids, hashes)),
                      "entries": entries, "prompt": prompt, "model": model,
                      "recorded_at": datetime.now(timezone.utc).isoformat()}
        except Exception as exc:
            result = {**previous, "status": "FAILED", "active_id": "", "error": str(exc)}
        with file_lock(path.with_suffix(".lock")):
            latest = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            current = latest["boards"].get(view, {})
            if (current.get("luna_review", {}).get("active_id") == review_id
                    and current.get("luna_review", {}).get("status") == "RUNNING"):
                if result.get("status") == "COMPLETE":
                    current_ids = [cid for cid in current["slots"] if cid and current["candidates"].get(cid, {}).get("image_path")]
                    if set(current_ids) != set(ids) or any(cid not in current_ids or hashlib.sha256(Path(current["candidates"][cid]["image_path"]).read_bytes()).hexdigest() != result["image_hashes"].get(cid) for cid in ids):
                        result = {**previous, "status": "FAILED", "active_id": "", "error": "Board images changed while Luna Review was running."}
                current["luna_review"] = result
                current["revision"] += 1
                self.save(character, phase, pipeline, costume, latest, expected_revision=latest["revision"], outerwear=outerwear)
                if result.get("status") == "COMPLETE" and not latest["scope"].get("fitting_room_id"):
                    from zet.services.todo_service import TodoService
                    owner = {"container_id": latest["container_id"], "view": view,
                        "character": character, "phase": phase, "pipeline": pipeline,
                        "costume": costume, "outerwear": outerwear}
                    route = {"page": "character-asset-container", "character": character, "phase": phase,
                        "pipeline": pipeline, "view": view}
                    if costume:
                        route["costume"] = costume
                    if outerwear:
                        route["outerwear"] = outerwear
                    TodoService(self.app).apply(f"luna:{latest['container_id']}:{view}:{review_id}",
                        add=[("luna-review-completed", owner, route,
                            f"Luna review completed · {character} / {view}")])
        return result

    def _run_luna_review_worker(self, character, phase, pipeline, costume, view, review_id, prompt_options, *, outerwear: str = ""):
        try:
            self.luna_review(character, phase, pipeline, costume, view, _review_id=review_id,
                             prompt_options=prompt_options, outerwear=outerwear)
        finally:
            with _LUNA_REVIEW_ACTIVE_LOCK:
                _LUNA_REVIEW_ACTIVE.discard(review_id)

    def read_saved_board(self, scope: dict, *, allow_missing=False) -> dict:
        """Read a board for evidence without creating it or recovering publications."""
        path = self._path(scope)
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            if allow_missing:
                return self._empty(scope)
            raise CharacterAssetContainerError("The Asset Container is unavailable.") from exc
        except (OSError, ValueError) as exc:
            raise CharacterAssetContainerError("The Asset Container is unavailable.") from exc
        if value.get("schema_version") not in {1, 2} or not self._same_scope(value.get("scope"), scope):
            raise CharacterAssetContainerError("The Asset Container scope does not match its location.")
        return value

    def candidate_image(self, character: str, phase: str, pipeline: str, costume: str,
                        view: str, candidate_id: str, *, outerwear: str = "") -> Path:
        scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
        value = self.read_saved_board(scope)
        board = value["boards"].get(view) or {}
        candidate = (board.get("candidates") or {}).get(candidate_id)
        if not candidate or candidate_id not in board.get("slots", []):
            raise CharacterAssetContainerError("Candidate is no longer in this view's board.")
        image = Path(str(candidate.get("image_path") or "")).resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise CharacterAssetContainerError("The candidate image is unavailable.")
        return image

    def _selected_reference(self, value: dict, view: str, role: str, *, published: bool) -> dict:
        board = value["boards"].get(view)
        candidate_id = (board or {}).get("selected_id")
        candidate = (board or {}).get("candidates", {}).get(candidate_id or "")
        if not candidate or not candidate.get("image_path"):
            raise CharacterAssetContainerError(f"Choose an available {view} image for {role} first.")
        if published and (not candidate.get("locked") or not candidate.get("inventory_asset_id")):
            raise CharacterAssetContainerError(f"Lock and publish the {role} {view} image first.")
        image = Path(candidate.get("locked_image_path") if published else candidate["image_path"]).resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise CharacterAssetContainerError(f"The selected {role} image is unavailable.")
        return {"role": role, "label": role.replace("_", " ").title(), "view": view, "path": str(image),
                "candidate_id": candidate_id, "inventory_asset_id": candidate.get("inventory_asset_id", ""), "render_mode": candidate.get("render_mode", "draft"),
                "sha256": hashlib.sha256(image.read_bytes()).hexdigest()}

    def dressing_base_reference(self, character, phase, costume, view, *, layered=False):
        pipeline = "costume-dressing" if layered else "character-assembly"
        value = self.detail(character, phase, pipeline, costume if layered else "")
        reference = self._selected_reference(value, view, "base_costume" if layered else "character_assembly", published=True)
        asset = self.app.entity_library_service.get_asset(reference["inventory_asset_id"])
        if asset.get("status") != "approved":
            raise CharacterAssetContainerError("Publish an approved matching base image first.")
        reference.update(body_view=view, head_view=view)
        return reference

    def resolve_references(self, character: str, phase: str, pipeline: str, costume: str,
                           view: str, *, render_mode: str = "draft",
                           costume_settings: dict | None = None, outerwear: str = "") -> list[dict]:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if view not in value["boards"]:
            raise CharacterAssetContainerError("Choose a view in this container.")
        if pipeline in {"body-reference", "head-image-edit"}:
            if view == "FRONT":
                if pipeline == "head-image-edit":
                    sources = value["sources"]
                    if "phase_change" in sources:
                        source = sources.get("phase_change") or {}
                    else:
                        by_mode = sources.get("phase_change_by_mode") or {}
                        source = by_mode.get("final", by_mode.get("draft", {}))
                        if source is None:
                            source = by_mode.get("draft", {})
                    source_phase = str(source.get("phase") or "")
                    if source.get("kind") == "upload":
                        source_path = Path(str(source.get("path") or "")).resolve()
                        managed_root = self._path(value["scope"]).parent / "inputs" / "phase-change"
                        if (not source_path.is_relative_to(managed_root.resolve())
                                or not source_path.is_file()
                                or hashlib.sha256(source_path.read_bytes()).hexdigest() != source.get("sha256")):
                            raise CharacterAssetContainerError("The managed phase-change upload is unavailable. Upload it again.")
                        return [{"role": "head_image_source", "label": source.get("filename") or "Uploaded phase-change FRONT",
                            "path": str(source_path), "sha256": source["sha256"], "source_kind": "upload"}]
                    if source_phase and source_phase != phase:
                        source_pipeline = "head-image-edit"
                        source_value = self.detail(character, source_phase, source_pipeline, outerwear=outerwear)
                        candidate_ref = self._selected_reference(source_value, "FRONT", "head_image_source", published=True)
                        return [candidate_ref]
                return []
            source_view = (value["sources"].get("views") or {}).get(view)
            if not source_view:
                if pipeline != "head-image-edit":
                    return []
                source_view = "FRONT"
            role = "body_reference_front_anchor" if pipeline == "body-reference" else "head_image_source"
            return [self._selected_reference(value, source_view, role, published=False)]
        if pipeline == "character-assembly":
            references = []
            for source_pipeline, role in (("body-reference", "body_reference"), ("head-image-edit", "head_image")):
                source_value = self.detail(character, phase, source_pipeline, outerwear=outerwear)
                reference = self._selected_reference(source_value, view,
                    "head_image_edit" if role == "head_image" else role, published=True)
                reference.update(role=role)
                reference.update(body_view=view, head_view=view)
                references.append(reference)
            return references
        if pipeline == "costume-dressing":
            reference = self.dressing_base_reference(character, phase, costume, view, layered=bool(outerwear))
            if view == "FRONT":
                return [reference]
            from zet.services.costume_mode_conditioning_service import MODES
            saved = (value.get("sources", {}).get("dressing_settings") or {}).get(view) or {}
            settings = costume_settings or saved
            mode = settings.get("mode", "doll-dressing-ref")
            source_view = str(settings.get("costume_reference_view") or "FRONT").upper()
            if mode not in MODES:
                raise CharacterAssetContainerError("Choose a supported Costume Dressing mode.")
            if mode == "doll-dressing-no-ref":
                return [reference]
            if source_view not in value["boards"] or source_view == view:
                raise CharacterAssetContainerError("Choose a different view in this costume container as the costume reference.")
            dressed = self._selected_reference(value, source_view, "batch_view_reference", published=False)
            dressed.update(body_view=source_view, head_view=source_view,
                           prompt_role="edit_base" if mode == "rotate" else "subject_reference")
            if mode == "rotate":
                from zet.services.costume_rotation_service import rotation_references
                return rotation_references(dressed, reference)
            dressed.update(notes=f"Design reference from {source_view}; output must show {view}.")
            return [reference, dressed]
        raise CharacterAssetContainerError("This pipeline does not support image references.")

    def compile_prompt(self, character: str, phase: str, pipeline: str, costume: str,
                       view: str, *, apply_phase_change: bool = False,
                       assembly_style_mode: str = "", render_mode: str = "draft",
                       costume_settings: dict | None = None, output_directory: Path | None = None, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
        if apply_phase_change and pipeline == "head-image-edit" and view != "FRONT":
            raise CharacterAssetContainerError("Phase Change applies only to FRONT renders.")
        if pipeline == "costume-dressing" and not costume_settings:
            sources = self.detail(character, phase, pipeline, scope["costume"], outerwear=outerwear)["sources"]
            costume_settings = (sources.get("dressing_settings") or {}).get(view)
        references = self.resolve_references(character, phase, pipeline, scope["costume"], view,
                                             render_mode=render_mode, costume_settings=costume_settings, outerwear=outerwear)
        if apply_phase_change and pipeline == "head-image-edit" and not references:
            raise CharacterAssetContainerError(
                "Phase Change requires an uploaded FRONT reference or a selected locked FRONT source.")
        target = output_directory or self._path(scope).parent / "prompt-previews" / quote(view, safe="-_.")
        from zet.services.character_container_prompt_service import CharacterContainerPromptService
        project_root = Path(__file__).resolve().parents[2]
        try:
            if scope.get("fitting_room_id"):
                from zet.services.fitting_room_service import FittingRoomService
                from zet.services.template_source_service import template_sources
                fitting = FittingRoomService(self.app, project_root)
                source = fitting.source_for_run(character, phase, costume, scope["fitting_room_id"], outerwear=outerwear)
                with template_sources([source]):
                    result = CharacterContainerPromptService(self.app, project_root).compile(
                        scope, view, target, references, apply_phase_change=apply_phase_change,
                        assembly_style_mode=assembly_style_mode, render_mode=render_mode,
                        costume_settings=costume_settings)
                for template in result["template_sources"]:
                    if Path(template["source_path"]).resolve() == Path(source["source_path"]):
                        template["sha256"] = source["sha256"]
                        return result
                raise CharacterAssetContainerError("The private template did not match a Dressing prompt source.")
            return CharacterContainerPromptService(self.app, project_root).compile(
                scope, view, target, references, apply_phase_change=apply_phase_change,
                assembly_style_mode=assembly_style_mode, render_mode=render_mode,
                costume_settings=costume_settings)
        except Exception as exc:
            raise CharacterAssetContainerError(f"Could not compile this view's prompt: {exc}") from exc

    def prepare_candidates(self, character: str, phase: str, pipeline: str, costume: str,
                           view: str, *, count: int, render_mode: str,
            aspect_ratio: str = "", expected_revision: int,
                           apply_phase_change: bool = False,
                           assembly_style_mode: str = "", costume_settings: dict | None = None,
                           slot: int | None = None,
                           expected_candidate_id: str | None = None, outerwear: str = "") -> dict:
        if type(count) is not int or not 1 <= count <= 8:
            raise CharacterAssetContainerError("Generate between one and eight images.")
        if render_mode not in {"draft", "final"}:
            raise CharacterAssetContainerError("Choose Draft or Final quality.")
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        aspect_ratio = str(aspect_ratio or value["render_settings"]["aspect_ratio"])
        if value["revision"] != expected_revision:
            raise CharacterAssetContainerError("The container changed. Refresh before preparing renders.")
        board = value["boards"].get(view)
        if board is None:
            raise CharacterAssetContainerError("Choose a view in this container.")
        try:
            if slot is not None and (type(slot) is not int or not 1 <= slot <= 8
                    or board["slots"][slot - 1] != expected_candidate_id):
                raise ValueError("This slot changed. Refresh before replacing it.")
            positions = allocate_candidates(board["slots"], board["candidates"],
                board["selected_id"], count, slot, active={"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"})
            compiled = self.compile_prompt(character, phase, pipeline, costume, view,
                apply_phase_change=apply_phase_change,
                assembly_style_mode=assembly_style_mode, render_mode=render_mode,
                costume_settings=costume_settings, outerwear=outerwear)
            preset_name = self._preset(pipeline, bool(compiled["reference_inputs"]),
                                       view, assembly_style_mode)
            preset_path = self.app.config.state_file(Path(__file__).resolve().parents[2], "Local_Render_Presets.json")
            from zet.services.local_render_backend_service import LocalRenderBackendService
            profile = LocalRenderBackendService(preset_path, config=self.app.config).preset(preset_name)
            if not profile:
                raise ValueError(f"Render profile is unavailable: {preset_name}")
            from zet.services.image_sizing_service import resolve_image_sizing
            sizing = resolve_image_sizing(self.app.config, render_mode, aspect_ratio)
            from zet.services.render_slot_service import frozen_input
            from zet.services.image_render_request import ImageRenderRequest
            from datetime import datetime, timezone
            import random
            candidates = []
            for slot in positions:
                candidate_id = uuid4().hex
                seed = random.SystemRandom().randrange(0, 2**63 - 1)
                candidate_root = self._path(value["scope"]).parent / "renders" / candidate_id
                frozen = frozen_input(candidate_root / "inputs", compiled["prompt"],
                    compiled["reference_inputs"], preset_name, render_sizing=sizing)
                settings = {key: profile[key] for key in (
                    "diffusion_model", "text_encoder", "vae", "steps", "cfg", "sampler_name",
                    "scheduler", "denoise", "disable_prompt_globals", "reference_max_pixels",
                    "reference_total_max_pixels") if key in profile}
                settings.update(sizing)
                settings.update(profile=preset_name, profile_snapshot=profile,
                    checkpoint=str(profile.get("diffusion_model") or self.app.config.comfyui_checkpoint or ""))
                request = ImageRenderRequest(self.app.universe_id,
                    f"{value['container_id']}:{view}", candidate_id, frozen["prompt"],
                    tuple(frozen["references"]), settings, seed,
                    {"pipeline": pipeline, "character": character, "phase": phase,
                     "costume": value["scope"]["costume"], "outerwear": value["scope"].get("outerwear", ""), "view": view,
                     "template_revision_id": compiled.get("template_revision_id", ""),
                     "template_sources": compiled.get("template_sources", []),
                     "apply_phase_change": bool(apply_phase_change),
                     "costume_settings": costume_settings or value["sources"].get("dressing_settings", {}).get(view, {"mode": "doll-dressing-ref", "costume_reference_view": "FRONT"}) if pipeline == "costume-dressing" else {},
                     "assembly_style_mode": assembly_style_mode}).to_dict()
                candidate = {"id": candidate_id, "candidate_id": candidate_id,
                    "slot": slot + 1, "render_mode": render_mode, "status": "PREPARED",
                    "prompt": frozen["prompt"], "render_request": request,
                    "image_path": "", "locked": False, "seed": seed,
                    "prepared_at": datetime.now(timezone.utc).isoformat(),
                    "template_revision_id": compiled.get("template_revision_id", "")}
                previous = board["slots"][slot]
                if previous:
                    self._remove_candidate(value, board, previous)
                board["slots"][slot] = candidate_id
                board["candidates"][candidate_id] = candidate
                candidates.append(candidate)
            board["revision"] += 1
            return {"container": self.save(character, phase, pipeline, costume, value,
                expected_revision=expected_revision, outerwear=outerwear), "candidates": candidates}
        except CharacterAssetContainerError:
            raise
        except Exception as exc:
            raise CharacterAssetContainerError(f"Could not prepare candidate renders: {exc}") from exc

    def _remove_candidate(self, value: dict, board: dict, candidate_id: str) -> None:
        candidate = remove(board, candidate_id)
        root = self._path(value["scope"]).parent
        pending = value.setdefault("cleanup_pending", [])
        pending.append(f"renders/{candidate_id}")
        image = Path(candidate.get("image_path") or "").resolve()
        if image.parent == root / "images" and image.stem == candidate_id:
            pending.append(str(image.relative_to(root)))

    def fill_downtime(self, character, phase, pipeline, costume, view, *, limit, render_mode="final", outerwear: str = ""):
        from zet.services.downtime_render_service import fill_downtime_slots
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            if not path.is_file():
                raise CharacterAssetContainerError("This Candidate Board is unavailable.")
            value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            return fill_downtime_slots(limit, value["boards"][view]["slots"],
                lambda: self.detail(character, phase, pipeline, costume, outerwear=outerwear)["boards"][view]["slots"],
                lambda count: self.generate(character, phase, pipeline, costume, view,
                    count=count, render_mode=render_mode, expected_revision=value["revision"], outerwear=outerwear),
                candidates=value["boards"][view]["candidates"])

    def generate(self, character: str, phase: str, pipeline: str, costume: str, view: str, outerwear: str = "", **options) -> dict:
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            prepared = self.prepare_candidates(character, phase, pipeline, costume, view, **options, outerwear=outerwear)
            current = prepared["container"]
            for candidate in prepared["candidates"]:
                try:
                    current = self._dispatch_candidate(character, phase, pipeline, costume, view,
                        candidate["candidate_id"], expected_revision=current["revision"], outerwear=outerwear)
                except CharacterAssetContainerError:
                    current = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            return current

    def candidate_input(self, character: str, phase: str, pipeline: str, costume: str,
                        view: str, candidate_id: str, index: int, *, outerwear: str = "") -> Path:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        return self.captured_candidate_input(value, view, candidate_id, index)

    def captured_candidate_input(self, value: dict, view: str, candidate_id: str, index: int) -> Path:
        board = value["boards"].get(view, {})
        inputs = (board.get("candidates", {}).get(candidate_id, {}).get("render_request") or {}).get("inputs", [])
        if candidate_id not in board.get("slots", []) or not 1 <= index <= len(inputs):
            raise CharacterAssetContainerError("Captured input is unavailable.")
        root = (self._path(value["scope"]).parent / "renders" / candidate_id / "inputs").resolve()
        path = Path(inputs[index - 1]["path"]).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise CharacterAssetContainerError("Captured input is unavailable.")
        return path

    def dispatch_candidate(self, character: str, phase: str, pipeline: str, costume: str,
                           view: str, candidate_id: str, *, expected_revision: int, outerwear: str = "") -> dict:
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            return self._dispatch_candidate(character, phase, pipeline, costume, view, candidate_id,
                                            expected_revision=expected_revision, outerwear=outerwear)

    def _dispatch_candidate(self, character: str, phase: str, pipeline: str, costume: str,
                           view: str, candidate_id: str, *, expected_revision: int,
                           upscale_request: dict | None = None, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        board = value["boards"].get(view)
        candidate = (board or {}).get("candidates", {}).get(candidate_id)
        if value["revision"] != expected_revision:
            raise CharacterAssetContainerError("The container changed. Refresh before submitting this render.")
        if not candidate or candidate_id not in board["slots"]:
            raise CharacterAssetContainerError("Candidate is no longer in this view's board.")
        if candidate.get("status") != ("COMPLETE" if upscale_request else "PREPARED"):
            raise CharacterAssetContainerError("Only a prepared candidate can be submitted.")
        request = upscale_request or candidate.get("render_request") or {}
        if (request.get("universe_id") != value["scope"]["universe_id"]
                or request.get("target_id") != f"{value['container_id']}:{view}"
                or request.get("candidate_id") != candidate_id):
            raise CharacterAssetContainerError("The frozen render request does not belong to this candidate.")
        from zet.services.render_slot_service import verify_input
        frozen = {"references": request.get("inputs", [])}
        try:
            verify_input(frozen)
        except (ValueError, OSError) as exc:
            raise CharacterAssetContainerError(str(exc)) from exc
        attempt_id = uuid4().hex
        if upscale_request:
            candidate["upscale_request"] = upscale_request
            candidate.update(ask_id="", output_path="", error="")
        if not upscale_request:
            record_render_start(candidate)
        candidate.update(status="SUBMITTING", attempt_id=attempt_id, reserved_ask_id=attempt_id,
                         attempt_number=int(candidate.get("attempt_number") or 0) + 1)
        board["revision"] += 1
        self.save(character, phase, pipeline, costume, value, expected_revision=expected_revision, outerwear=outerwear)
        candidate_root = self._path(value["scope"]).parent / "renders" / candidate_id / "attempts" / attempt_id
        prompt_path = candidate_root / "prompt.md"
        owner = self._render_owner(value, candidate_id, view, attempt_id)
        owner["slot"] = candidate["slot"]
        settings = request["settings"]
        sizing = {key: settings[key] for key in
            ("render_mode", "aspect_ratio", "target_pixels", "width", "height") if key in settings}
        manifest = {"ask_id": f"container_{value['container_id']}_{candidate_id}_{attempt_id}",
                    "character": character, "phase": phase, "pipeline": pipeline,
                    "transport_job_id": attempt_id, "pipeline_stage": "ASSET_CONTAINER_RENDER", "render_sizing": sizing,
                    "image_production": owner,
                    "ai_owner": {"candidate_id": candidate_id, "view": view,
                                 "character": character, "phase": phase,
                                 "costume": value["scope"]["costume"]}}
        try:
            prompt_path.parent.mkdir(parents=True, exist_ok=True)
            saved_prompt = candidate.get("prompt", "") if upscale_request else request["prompt"]
            prompt_path.write_text(saved_prompt, encoding="utf-8", newline="")
            staged = self.image_production.submit(request, manifest=manifest,
                prompt_path=prompt_path, output_directory=candidate_root,
                consumer="zet-character-containers")
            current = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            live = current["boards"][view]["candidates"].get(candidate_id)
            if not live or live.get("attempt_id") != attempt_id:
                raise CharacterAssetContainerError("This render attempt was superseded before dispatch completed.")
            live.update(status="QUEUED", ask_id=staged["ask_id"], output_path=staged["output_path"], error="")
            current["boards"][view]["revision"] += 1
            saved = self.save(character, phase, pipeline, costume, current,
                              expected_revision=current["revision"], outerwear=outerwear)
            if pipeline == "costume-dressing" and not value["scope"].get("fitting_room_id"):
                from zet.services.todo_service import TodoService
                owner = {"universe_id": self.app.universe_id, "character": character, "phase": phase,
                    "costume": costume, "outerwear": outerwear}
                TodoService(self.app).apply(f"dressing-render:{value['container_id']}:{attempt_id}",
                    clear=[("fitting-room-template-promoted", owner)])
            return saved
        except Exception as exc:
            current = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            live = current["boards"][view]["candidates"].get(candidate_id)
            if (live and live.get("attempt_id") == attempt_id
                    and not self.image_production.find_attempt(manifest["ask_id"], owner, attempt_id)):
                updates = {"status": "FAILED", "error": str(exc)}
                self._settle_upscale(current, live, updates)
                live.update(updates)
                current["boards"][view]["revision"] += 1
                self.save(character, phase, pipeline, costume, current,
                          expected_revision=current["revision"], outerwear=outerwear)
            if isinstance(exc, CharacterAssetContainerError):
                raise
            raise CharacterAssetContainerError(f"Could not submit candidate render: {exc}") from exc

    def retry_candidate(self, character: str, phase: str, pipeline: str, costume: str,
                        view: str, candidate_id: str, *, expected_revision: int, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        board = value["boards"].get(view)
        candidate = (board or {}).get("candidates", {}).get(candidate_id)
        if value["revision"] != expected_revision:
            raise CharacterAssetContainerError("The container changed. Refresh before retrying this render.")
        if not candidate or candidate_id not in board["slots"]:
            raise CharacterAssetContainerError("Candidate is no longer in this view's board.")
        try:
            retry_request(board, candidate_id)
        except ValueError as exc:
            raise CharacterAssetContainerError(str(exc)) from exc
        candidate.update(status="PREPARED", error="", ask_id="", output_path="")
        board["revision"] += 1
        saved = self.save(character, phase, pipeline, costume, value,
                          expected_revision=expected_revision, outerwear=outerwear)
        return self.dispatch_candidate(character, phase, pipeline, costume, view,
            candidate_id, expected_revision=saved["revision"], outerwear=outerwear)

    def refresh_view(self, character: str, phase: str, pipeline: str, costume: str, view: str, *, outerwear: str = "") -> dict:
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            return self._refresh_view(character, phase, pipeline, costume, view, outerwear=outerwear)

    def collect_background_job(self, ask_id: str, manifest: dict) -> bool:
        owner = manifest.get("image_production") or {}
        character, phase = owner.get("character"), owner.get("phase")
        pipeline, costume, view = owner.get("pipeline"), owner.get("costume", ""), owner.get("view", "")
        outerwear = owner.get("outerwear", "")
        try:
            scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
            path = self._path(scope)
            with file_lock(path.with_suffix(".lock"), timeout=0):
                value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
                if (scope["universe_id"] != self.app.universe_id
                        or owner.get("universe_id") != self.app.universe_id):
                    return False
                board = value["boards"].get(view)
                candidate = (board or {}).get("candidates", {}).get(owner.get("candidate_id"))
                if (not candidate or candidate.get("attempt_id") != owner.get("attempt_id")
                        or candidate.get("ask_id") != ask_id or candidate.get("slot") != owner.get("slot")
                        or candidate.get("id") not in board["slots"]):
                    return True  # No current pending owner remains for this attempt.
                self._refresh_view(character, phase, pipeline, costume, view, outerwear=outerwear)
                return True
        except TimeoutError:
            return False

    def _refresh_view(self, character: str, phase: str, pipeline: str, costume: str,
                     view: str, *, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if view not in value["boards"]:
            raise CharacterAssetContainerError("Choose a view in this container.")
        board = value["boards"][view]
        changed = False
        board_applications = []
        harvested = []
        harvested_thumbnails = {}
        for candidate_id in board["slots"]:
            if not candidate_id:
                continue
            candidate = board["candidates"][candidate_id]
            if candidate["status"] not in {"SUBMITTING", "QUEUED", "RUNNING"}:
                continue
            attempt_id = candidate.get("attempt_id")
            owner = self._render_owner(value, candidate_id, view, attempt_id)
            if candidate.get("reserved_ask_id"):
                owner["slot"] = candidate["slot"]
            root = self._path(value["scope"]).parent / "renders" / candidate_id / "attempts" / str(attempt_id)
            ask_id = candidate.get("ask_id")
            if self.image_production.was_withdrawn(ask_id):
                self._board_action(character, phase, pipeline, costume, view, candidate_id, "cancel",
                    expected_revision=value["revision"], expected_candidate_id=candidate_id,
                    expected_attempt_id=attempt_id, outerwear=outerwear)
                return self._refresh_view(character, phase, pipeline, costume, view, outerwear=outerwear)
            if ask_id:
                jobs = self.app.ai_proxy_service.ai_proxy_path_service.jobs
                if jobs.lifecycle.read_receipt(ask_id) or jobs.ready_answer(ask_id):
                    jobs.repository.update(ask_id, board_application_state="PENDING")
                    board_applications.append(ask_id)
            updates = self.image_production.reconcile(candidate, owner, root,
                f"container_{value['container_id']}_{candidate_id}_{attempt_id}")
            previous_image_path = candidate.get("image_path")
            if (self._settle_upscale(value, candidate, updates)
                    or any(candidate.get(key) != item for key, item in updates.items())):
                candidate.update(updates)
                if candidate.get("status") == "COMPLETE":
                    record_render_completion(candidate, duration_seconds=updates.get("render_duration_seconds"))
                    if candidate.get("image_path") and candidate["image_path"] != previous_image_path:
                        attempt = f"character:{value['container_id']}:{candidate_id}:{attempt_id}"
                        harvested.append(attempt)
                        harvested_thumbnails[attempt] = candidate["image_path"]
                    if candidate.get("image_path") != previous_image_path and board.get("luna_review", {}).get("status") in {"COMPLETE", "RUNNING"}:
                        board["luna_review"]["status"] = "OBSOLETE"
                        board["luna_review"]["active_id"] = ""
                changed = True
        if changed:
            board["revision"] += 1
            self.save(character, phase, pipeline, costume, value, expected_revision=value["revision"], outerwear=outerwear)
            route = {"page": "character-asset-container", "character": character, "phase": phase,
                     "pipeline": pipeline, "view": view}
            if costume:
                route["costume"] = costume
            if outerwear:
                route["outerwear"] = outerwear
            if fit_id := value["scope"].get("fitting_room_id"):
                route.update(page="fitting-room-board", fit_id=fit_id)
                route.pop("pipeline")
            label = " / ".join(part for part in (
                character, phase, pipeline.replace("-", " ").title(), costume, outerwear, view.replace("_", " ")
            ) if part)
            record_harvests(self.app, harvested, route, label, board_id=f"character:{value['container_id']}:{view}",
                            thumbnail_paths=harvested_thumbnails)
            if not fit_id:
                from zet.services.todo_service import TodoService
                owner = {"container_id": value["container_id"], "view": view,
                    "character": character, "phase": phase, "pipeline": pipeline,
                    "costume": costume, "outerwear": outerwear}
                TodoService(self.app).record_full_board(
                    f"board-full:{value['container_id']}:{view}:{','.join(sorted(harvested))}", owner, route,
                    f"Workspace board filled · {label}",
                    [board["candidates"].get(cid) for cid in board["slots"] if cid])
        for ask_id in board_applications:
            self.app.ai_proxy_service.ai_proxy_path_service.jobs.repository.update(
                ask_id, board_application_state="SETTLED")
        return self.progress(character, phase, pipeline, costume, view, outerwear=outerwear)

    def _settle_upscale(self, value: dict, candidate: dict, updates: dict) -> bool:
        request = candidate.get("upscale_request")
        if not request or updates["status"] not in {"COMPLETE", "FAILED"}:
            return False
        from PIL import Image

        root = self._path(value["scope"]).parent.resolve()
        pending = value.setdefault("cleanup_pending", [])
        if updates["status"] == "COMPLETE":
            try:
                with Image.open(updates["image_path"]) as image:
                    verify_upscale_output(image, request)
            except (OSError, ValueError) as exc:
                updates.update(status="FAILED", error=str(exc))
                rejected = Path(updates.pop("image_path")).resolve()
                if rejected.is_relative_to(root):
                    pending.append(str(rejected.relative_to(root)))
            else:
                updates["render_mode"] = "final"
                for key in ("locked_image_path", "inventory_asset_id", "image_sha256"):
                    candidate.pop(key, None)
                old_image = Path(candidate["image_path"]).resolve()
                candidate_id = request["candidate_id"]
                if (old_image.is_relative_to(root / "renders" / candidate_id / "attempts")
                        or (old_image.parent == root / "images" and old_image.stem == candidate_id)):
                    pending.append(str(old_image.relative_to(root)))
        pending.append(str(Path(request["inputs"][0]["path"]).parent.relative_to(root)))
        candidate.pop("upscale_request")
        if updates["status"] == "FAILED":
            updates.update(status="COMPLETE", error=f"Upscale failed. {updates['error']}")
        return True

    @staticmethod
    def _render_owner(value: dict, candidate_id: str, view: str, attempt_id: str) -> dict:
        scope = value["scope"]
        return {"consumer": "zet-character-containers", "universe_id": scope["universe_id"],
                "target_id": f"{value['container_id']}:{view}", "candidate_id": candidate_id,
                "attempt_id": attempt_id, "character": scope["character"], "phase": scope["phase"],
                "pipeline": scope["pipeline"], "costume": scope["costume"], **({"outerwear": scope["outerwear"]} if scope.get("outerwear") else {}),
                **({"fitting_room_id": scope["fitting_room_id"]} if scope.get("fitting_room_id") else {}), "view": view}

    @staticmethod
    def _preset(pipeline: str, has_references: bool, view: str, assembly_style_mode: str) -> str:
        if pipeline == "body-reference":
            return "comfyui-qwen-body-reference-edit" if has_references else "comfyui-qwen-body-reference-text"
        if pipeline == "head-image-edit":
            return ("comfyui-qwen-head-image-edit-v1" if has_references
                    else "comfyui-qwen-head-image-edit-front-v1") if view == "FRONT" else "comfyui-qwen-head-image-edit-v1"
        return "comfyui-qwen-local-character-edit"

    @staticmethod
    def _empty(scope: dict) -> dict:
        return {"schema_version": 2, "container_id": str(uuid4()), "scope": scope,
                "revision": 0, "sources": {}, "boards": {
                    view: {"slots": [None] * 8, "candidates": {}, "selected_id": None,
                           "revision": 0}
                    for view in scope["views"]}}

    def save(self, character: str, phase: str, pipeline: str, costume: str, value: dict,
             *, expected_revision: int, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = self._path(scope)
        with file_lock(path.with_suffix(".lock")):
            current = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            if current["revision"] != expected_revision:
                raise CharacterAssetContainerError("The container changed. Refresh before saving.")
            if (value.get("container_id") != current["container_id"]
                    or not self._same_scope(value.get("scope"), scope)):
                raise CharacterAssetContainerError("The container identity cannot be changed.")
            value["scope"] = scope
            value["schema_version"] = 2
            value["revision"] = expected_revision + 1
            write_json_atomic(path, value)
            return copy.deepcopy(value)

    def save_source(self, character: str, phase: str, pipeline: str, costume: str,
                    source_name: str, source: dict, *, expected_revision: int,
                    render_mode: str = "", outerwear: str = "") -> dict:
        if source_name not in {"phase_change", "phase_change_by_mode", "views", "dressing_settings"}:
            if source_name == "render_settings":
                value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
                if value["revision"] != expected_revision:
                    raise CharacterAssetContainerError("The container changed. Refresh before saving.")
                from zet.services.image_sizing_service import resolve_image_sizing
                try:
                    resolve_image_sizing(self.app.config, "draft", str(source.get("aspect_ratio") or ""))
                except ValueError as exc:
                    raise CharacterAssetContainerError(str(exc)) from exc
                value["render_settings"] = {"aspect_ratio": str(source["aspect_ratio"]).strip()}
                return self.save(character, phase, pipeline, costume, value,
                                 expected_revision=expected_revision, outerwear=outerwear)
            raise CharacterAssetContainerError("Choose a supported container source setting.")
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if source_name == "phase_change_by_mode":
            raise CharacterAssetContainerError("Phase-change sources are shared across qualities. Refresh the container and choose one source.")
        if not isinstance(source, dict):
            raise CharacterAssetContainerError("Reference settings must be an object.")
        if isinstance(source, dict):
            source = copy.deepcopy(source)
        if source_name in {"phase_change", "phase_change_by_mode"} and source:
            if pipeline != "head-image-edit":
                raise CharacterAssetContainerError("Phase-change sources belong to a Head container.")
            if source.get("kind") == "upload":
                source_path = Path(str(source.get("path") or "")).resolve()
                managed_root = self._path(value["scope"]).parent / "inputs" / "phase-change"
                if not source_path.is_relative_to(managed_root.resolve()) or not source_path.is_file():
                    raise CharacterAssetContainerError("The phase-change upload must be a verified image managed by this container.")
                digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
                if digest != str(source.get("sha256") or ""):
                    raise CharacterAssetContainerError("The phase-change upload must be a verified image managed by this container.")
            else:
                source_phase = str(source.get("phase") or "").strip()
                if not source_phase or source_phase == phase:
                    raise CharacterAssetContainerError("Choose a Head FRONT from another phase of this character.")
                source = {"phase": source_phase}
        if source_name == "dressing_settings":
            if pipeline != "costume-dressing" or not isinstance(source, dict):
                raise CharacterAssetContainerError("Dressing settings belong to a Costume Dressing container.")
            view = str(source.get("view") or "").upper()
            mode = source.get("mode")
            source_view = str(source.get("costume_reference_view") or "").upper()
            from zet.services.costume_mode_conditioning_service import MODES
            if view == "FRONT" or view not in value["boards"] or mode not in MODES:
                raise CharacterAssetContainerError("Choose a supported Costume Dressing view and mode.")
            if mode != "doll-dressing-no-ref" and (source_view not in value["boards"] or source_view == view):
                raise CharacterAssetContainerError("Choose a different view in this costume container as the costume reference.")
            value["sources"].setdefault("dressing_settings", {})[view] = {
                "mode": mode,
                "costume_reference_view": source_view if mode != "doll-dressing-no-ref" else "",
            }
            return self.save(character, phase, pipeline, costume, value,
                             expected_revision=expected_revision, outerwear=outerwear)
        if source_name == "views":
            allowed = set(value["boards"])
            if not isinstance(source, dict) or any(view not in allowed or source_view not in (allowed | {""}) or view == source_view
                                                   for view, source_view in source.items()):
                raise CharacterAssetContainerError("Choose a different view in this container for each reference.")
        value["sources"][source_name] = copy.deepcopy(source)
        if source_name == "phase_change":
            value["sources"].pop("phase_change_by_mode", None)
        return self.save(character, phase, pipeline, costume, value,
                         expected_revision=expected_revision, outerwear=outerwear)

    def upload_phase_source(self, character: str, phase: str, pipeline: str, costume: str,
                            filename: str, contents: bytes,
                            *, expected_revision: int, outerwear: str = "") -> dict:
        if pipeline != "head-image-edit":
            raise CharacterAssetContainerError("Managed phase-change uploads belong to a Head container.")
        if not contents or len(contents) > 32 * 1024 * 1024:
            raise CharacterAssetContainerError("The source must be a nonempty image under 32 MB.")
        suffix = Path(filename or "").suffix.lower()
        if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise CharacterAssetContainerError("The source must be a PNG, JPEG, or WebP image.")
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if value["revision"] != expected_revision:
            raise CharacterAssetContainerError("The container changed. Refresh before uploading a source.")
        from PIL import Image
        try:
            import io
            with Image.open(io.BytesIO(contents)) as image:
                image.verify()
        except Exception as exc:
            raise CharacterAssetContainerError("The uploaded phase-change source is not a valid image.") from exc
        digest = hashlib.sha256(contents).hexdigest()
        input_root = self._path(value["scope"]).parent / "inputs" / "phase-change"
        input_root.mkdir(parents=True, exist_ok=True)
        destination = input_root / f"{digest}{suffix}"
        if destination.exists():
            if hashlib.sha256(destination.read_bytes()).hexdigest() != digest:
                raise CharacterAssetContainerError("A managed phase-change file conflicts with this upload.")
        else:
            temporary = destination.with_name(f".{destination.name}.{uuid4().hex}.tmp")
            try:
                temporary.write_bytes(contents)
                os.replace(temporary, destination)
            finally:
                temporary.unlink(missing_ok=True)
        clean_name = Path(filename or "phase-change-source").name
        return self.save_source(character, phase, pipeline, costume, "phase_change",
            {"kind": "upload", "path": str(destination), "sha256": digest, "filename": clean_name},
            expected_revision=expected_revision, outerwear=outerwear)

    def board_action(self, character: str, phase: str, pipeline: str, costume: str,
                     view: str, candidate_id: str, action: str, outerwear: str = "", **options) -> dict:
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            return self._board_action(character, phase, pipeline, costume, view, candidate_id, action, **options, outerwear=outerwear)

    @staticmethod
    def _bulk_clear_preview(value: dict, view: str, mode: str) -> dict:
        import json
        board = value["boards"].get(view)
        if board is None:
            raise CharacterAssetContainerError("Choose a view in this container.")
        keep = set() if mode == "drafts" else ({board.get("selected_id")} |
            {cid for cid, item in board["candidates"].items() if item.get("locked")})
        if mode != "drafts" and not any(cid and cid in keep and cid in board["candidates"]
                                        for cid in board["slots"]):
            raise CharacterAssetContainerError("Select or lock an image to keep first.")
        candidates = [{"candidate_id": cid, "slot": index + 1}
                      for index, cid in enumerate(board["slots"]) if cid and cid not in keep
                      and (mode != "drafts" or board["candidates"][cid].get("render_mode", "draft") == "draft")]
        active = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
        active_slots = [item["slot"] for item in candidates
                        if board["candidates"][item["candidate_id"]].get("status") in active]
        if mode != "drafts" and active_slots:
            raise CharacterAssetContainerError("Wait for active renders to finish before deleting these candidates.")
        effects = []
        for item in candidates:
            candidate_id = item["candidate_id"]
            if board.get("selected_id") == candidate_id:
                effects.append({"id": f"select:{candidate_id}", "candidate_id": candidate_id,
                                "label": f"Clear selected candidate in slot {item['slot']}"})
            if board["candidates"][candidate_id].get("locked"):
                effects.append({"id": f"lock:{candidate_id}", "candidate_id": candidate_id,
                                "label": f"Clear locked candidate in slot {item['slot']}"})
        token = hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()
        return {"candidates": candidates, "active_slots": active_slots,
                "protected_effects": effects, "confirmation_token": token,
                "revision": value["revision"]}

    def preview_delete_non_selected(self, character: str, phase: str, pipeline: str,
                                    costume: str, view: str, *, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        return self._bulk_clear_preview(value, view, "non-selected")

    def preview_delete_drafts(self, character: str, phase: str, pipeline: str,
                              costume: str, view: str, *, outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        return self._bulk_clear_preview(value, view, "drafts")

    def delete_candidates(self, character: str, phase: str, pipeline: str,
                          costume: str, view: str, mode: str, data: dict, *, outerwear: str = "") -> dict:
        path = self._path(self._scope(character, phase, pipeline, costume, outerwear=outerwear))
        with file_lock(path.with_suffix(".lock")):
            value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
            preview = self._bulk_clear_preview(value, view, mode)
            if (data.get("confirmation_token") != preview["confirmation_token"] or
                    data.get("expected_revision") != preview["revision"]):
                raise CharacterAssetContainerError("The board changed. Refresh and review the deletion before confirming.")
            approved = data.get("approved_effects")
            if not isinstance(approved, list) or set(approved) != {effect["id"] for effect in preview["protected_effects"]}:
                raise CharacterAssetContainerError("Approve each selected or locked candidate affected by deletion.")
            board = value["boards"][view]
            previous = copy.deepcopy(value)
            removes_lock = any(board["candidates"][item["candidate_id"]].get("locked")
                               for item in preview["candidates"])
            for slot in preview["active_slots"]:
                candidate_id = board["slots"][slot - 1]
                candidate = board["candidates"][candidate_id]
                owner = self._render_owner(value, candidate_id, view, candidate.get("attempt_id", ""))
                owner["slot"] = slot
                try:
                    self.image_production.supersede_candidate(candidate, owner)
                except (ValueError, OSError) as exc:
                    raise CharacterAssetContainerError(f"Could not cancel Draft slot {slot}: {exc}") from exc
            for item in preview["candidates"]:
                self._remove_candidate(value, board, item["candidate_id"])
            if preview["candidates"]:
                board["revision"] += 1
                if removes_lock:
                    self._unbind_board(previous, value, view, preview["revision"])
                else:
                    self.save(character, phase, pipeline, costume, value,
                              expected_revision=preview["revision"], outerwear=outerwear)
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)

    def delete_non_selected(self, character: str, phase: str, pipeline: str,
                            costume: str, view: str, data: dict, *, outerwear: str = "") -> dict:
        return self.delete_candidates(character, phase, pipeline, costume, view, "non-selected", data, outerwear=outerwear)

    def delete_drafts(self, character: str, phase: str, pipeline: str,
                      costume: str, view: str, data: dict, *, outerwear: str = "") -> dict:
        return self.delete_candidates(character, phase, pipeline, costume, view, "drafts", data, outerwear=outerwear)

    def _board_action(self, character: str, phase: str, pipeline: str, costume: str,
                     view: str, candidate_id: str, action: str, *, expected_revision: int,
                     expected_candidate_id: str = "", confirm_selected: bool = False,
                     confirm_locked: bool = False, expected_attempt_id: str = "", outerwear: str = "") -> dict:
        value = self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if value["revision"] != expected_revision:
            raise CharacterAssetContainerError("The container changed. Refresh before acting.")
        board = value["boards"].get(view)
        if board is None:
            raise CharacterAssetContainerError("Choose a view in this container.")
        candidate = board["candidates"].get(candidate_id)
        if candidate is None or candidate_id not in board["slots"]:
            raise CharacterAssetContainerError("Candidate is no longer in this view's board.")
        if action == "mirror-lock":
            if not candidate.get("locked") or not candidate.get("image_path"):
                raise CharacterAssetContainerError("Lock a completed source image before mirroring it.")
            if value["scope"].get("fitting_room_id"):
                raise CharacterAssetContainerError("Mirroring is unavailable in private Fitting Room boards.")
            from zet.services.view_conditioning_service import mirrored_view
            target_view = mirrored_view(view)
            if not target_view or target_view not in value["boards"]:
                raise CharacterAssetContainerError("This view has no mirrored partner.")
            target = value["boards"][target_view]
            previous = copy.deepcopy(value)
            if any(cid and target["candidates"][cid].get("locked") for cid in target["slots"]):
                raise CharacterAssetContainerError(f"Unlock the current {target_view.replace('_', ' ')} image first.")
            try:
                positions = allocate_candidates(target["slots"], target["candidates"], target["selected_id"], 1)
            except ValueError as exc:
                raise CharacterAssetContainerError(f"No empty slot in {target_view.replace('_', ' ')}. Clear a slot there, then try again.") from exc
            source = Path(candidate.get("locked_image_path") or candidate["image_path"]).resolve()
            if not source.is_relative_to(self.library_root) or not source.is_file():
                raise CharacterAssetContainerError("The locked source image is unavailable.")
            from zet.services.image_candidate_board_service import mirror_png
            from zet.services.atomic_file_service import write_bytes_atomic
            new_id = uuid4().hex
            root = self._path(value["scope"]).parent
            image_path = root / "images" / f"{new_id}.png"
            payload = mirror_png(source.read_bytes())
            write_bytes_atomic(image_path, payload)
            mirrored = {"id": new_id, "candidate_id": new_id, "slot": positions[0] + 1,
                        "render_mode": candidate.get("render_mode", "draft"), "status": "COMPLETE",
                        "prompt": "", "image_path": str(image_path), "locked": False}
            target["slots"][positions[0]] = new_id
            target["candidates"][new_id] = mirrored
            target["selected_id"] = new_id
            target["revision"] += 1
            target.pop("luna_review", None)
            library = self.app.entity_library_service
            def bind(operation_id, commit):
                def publish(asset):
                    mirrored.update(locked_image_path=asset["image_path"],
                                    inventory_asset_id=asset["asset_id"], image_sha256=asset["checksum"],
                                    locked=True)
                    commit()
                library.bind_workflow_lock(library.lock_owner("character", value["container_id"], target_view),
                    new_id, image_path, prompt="", label=f"{character} · {target_view.replace('_', ' ').title()}",
                    character=character, phase=phase, costume=value["scope"]["costume"],
                    outerwear=value["scope"].get("outerwear", ""), view=target_view,
                    operation_id=operation_id, before_commit=publish)
            self._commit_lock_change(previous, value, expected_revision, bind)
            self._clear_todo_board(value, target_view, f"mirror:{new_id}:{target['revision']}")
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if action == "cancel":
            ask_id = candidate.get("ask_id")
            if (not ask_id or expected_candidate_id != candidate_id
                    or candidate.get("attempt_id") != expected_attempt_id):
                raise CharacterAssetContainerError("This render attempt changed.")
            owner = self._render_owner(value, candidate_id, view, expected_attempt_id)
            if candidate.get("reserved_ask_id"):
                owner["slot"] = candidate["slot"]

            def commit(withdrawn_id):
                value.setdefault("queue_cleanup_pending", []).append(withdrawn_id)
                from zet.services.image_candidate_board_service import restore_draft
                if request := candidate.get("upscale_request"):
                    root = self._path(value["scope"]).parent.resolve()
                    value.setdefault("cleanup_pending", []).extend([
                        str(Path(request["inputs"][0]["path"]).resolve().parent.relative_to(root)),
                        f"renders/{candidate_id}/attempts/{expected_attempt_id}",
                    ])
                    restore_draft(candidate)
                else:
                    self._remove_candidate(value, board, candidate_id)
                board["revision"] += 1
                self.save(character, phase, pipeline, costume, value, expected_revision=expected_revision, outerwear=outerwear)

            try:
                self.image_production.cancel_queued(ask_id, {"image_production": owner}, commit)
            except (OSError, ValueError) as exc:
                raise CharacterAssetContainerError(str(exc)) from exc
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if action == "upscale":
            try:
                source = self.candidate_image(character, phase, pipeline, costume, view, candidate_id, outerwear=outerwear)
                root = self._path(value["scope"]).parent.resolve()
                directory = root / "renders" / candidate_id / f"upscale-{uuid4().hex}"
                request = draft_upscale_request(self.app.config, f"{value['container_id']}:{view}",
                                                candidate_id, candidate, source, directory)
            except (ValueError, OSError) as exc:
                raise CharacterAssetContainerError(str(exc)) from exc
            return self._dispatch_candidate(character, phase, pipeline, costume, view, candidate_id,
                expected_revision=expected_revision, upscale_request=request, outerwear=outerwear)
        if candidate.get("upscale_request") and action in {"select", "lock"}:
            raise CharacterAssetContainerError("Wait for the upscale to finish.")
        if action == "clear":
            if expected_candidate_id != candidate_id:
                raise CharacterAssetContainerError("This slot changed. Refresh and review it before clearing.")
            if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                raise CharacterAssetContainerError("Wait for this candidate's render to settle before clearing it.")
            if board.get("selected_id") == candidate_id and not confirm_selected:
                raise CharacterAssetContainerError("Confirm clearing the selected candidate.")
            if candidate.get("locked") and not confirm_locked:
                raise CharacterAssetContainerError("Confirm clearing the locked candidate.")
            if candidate.get("locked"):
                raise CharacterAssetContainerError("Unlock the candidate before clearing its slot.")
            self._remove_candidate(value, board, candidate_id)
            board["revision"] += 1
            self.save(character, phase, pipeline, costume, value, expected_revision=expected_revision, outerwear=outerwear)
            self._clear_todo_board(value, view, f"clear:{candidate_id}:{board['revision']}")
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if action == "select":
            if not candidate.get("image_path") or not Path(candidate["image_path"]).is_file():
                raise CharacterAssetContainerError("The candidate image is unavailable.")
            try:
                select_candidate(board, candidate_id)
            except ValueError as exc:
                raise CharacterAssetContainerError(str(exc)) from exc
            self._clear_todo_board(value, view, f"select:{candidate_id}:{board['revision']}")
        elif action == "unselect":
            try:
                unselect_candidate(board, candidate_id)
            except ValueError as exc:
                raise CharacterAssetContainerError(str(exc)) from exc
        elif action == "lock":
            if not candidate.get("image_path") or not Path(candidate["image_path"]).is_file():
                raise CharacterAssetContainerError("The candidate image is unavailable.")
            previous = copy.deepcopy(value)
            try:
                lock_candidate(board, candidate_id)
            except ValueError as exc:
                raise CharacterAssetContainerError(str(exc)) from exc
            image = Path(candidate["image_path"]).resolve()
            if not image.is_relative_to(self.library_root):
                raise CharacterAssetContainerError("Candidate image is outside this universe's library.")
            board["revision"] += 1
            library = self.app.entity_library_service

            def bind(operation_id, commit):
                def publish(asset):
                    candidate.update(locked_image_path=asset["image_path"],
                                     inventory_asset_id=asset["asset_id"], image_sha256=asset["checksum"])
                    commit()

                library.bind_workflow_lock(
                    library.lock_owner("character", value["container_id"], view), candidate_id, image,
                    existing_id=candidate.get("inventory_asset_id", ""), prompt=candidate.get("prompt", ""),
                    label=" · ".join(part for part in
                        (character, phase, costume, outerwear, pipeline.replace("-", " ").title(), view.replace("_", " ").title()) if part),
                    character=character, phase=phase, costume=value["scope"]["costume"], outerwear=value["scope"].get("outerwear", ""), view=view,
                    operation_id=operation_id, before_commit=publish)

            self._commit_lock_change(previous, value, expected_revision, bind)
            self._clear_todo_board(value, view, f"lock:{candidate_id}:{board['revision']}")
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        elif action == "unlock":
            locked_id = next((item for item in board["slots"] if item and board["candidates"][item].get("locked")), None)
            if locked_id != candidate_id or board.get("selected_id") != candidate_id:
                raise CharacterAssetContainerError("Unlock the current locked candidate on this board.")
            previous = copy.deepcopy(value)
            unlock_candidate(board, candidate_id)
            board["revision"] += 1
            self._unbind_board(previous, value, view, expected_revision)
            self._clear_todo_board(value, view, f"unlock:{candidate_id}:{board['revision']}")
            return self.detail(character, phase, pipeline, costume, outerwear=outerwear)
        else:
            raise CharacterAssetContainerError("Choose select, unselect, lock, or unlock.")
        board["revision"] += 1
        return self.save(character, phase, pipeline, costume, value,
                         expected_revision=expected_revision, outerwear=outerwear)

    def _clear_todo_board(self, value, view, event_id):
        from zet.services.todo_service import TodoService
        scope = value["scope"]
        owner = {"container_id": value["container_id"], "view": view,
            "character": scope.get("character"), "phase": scope.get("phase"),
            "pipeline": scope.get("pipeline"), "costume": scope.get("costume", ""),
            "outerwear": scope.get("outerwear", "")}
        TodoService(self.app).apply(f"board-action:{value['container_id']}:{event_id}",
            clear=[("board-filled", owner), ("luna-review-completed", owner)])

    def _commit_lock_change(self, previous, value, expected_revision, change):
        scope = value["scope"]
        path = self._path(scope)
        operation_id = uuid4().hex
        journal_path = path.parent / "publications" / f"{operation_id}.json"

        def commit():
            next_value = copy.deepcopy(value)
            next_value["revision"] = expected_revision + 1
            pending_value = {**next_value, "_pending_publication_id": operation_id}
            write_json_atomic(journal_path, {"operation_id": operation_id,
                "container_path": str(path), "scope": scope, "previous": previous, "next": next_value})
            self._publishing_board = True
            try:
                self.save(scope["character"], scope["phase"], scope["pipeline"], scope["costume"],
                          pending_value, expected_revision=expected_revision, outerwear=scope.get("outerwear", ""))
            finally:
                self._publishing_board = False

        try:
            change(operation_id, commit)
        finally:
            self._recover_publications(path, scope)
        self.app.request_library_index_refresh()

    def _unbind_board(self, previous, value, view, expected_revision):
        library = self.app.entity_library_service
        owner = library.lock_owner("character", value["container_id"], view)
        self._commit_lock_change(previous, value, expected_revision,
            lambda operation_id, commit: library.unbind_workflow_locks(
                [owner], operation_id=operation_id, before_commit=commit))
