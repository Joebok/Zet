"""Authoring and image ownership for narrative scenes, independent of Scene Builder."""
from zet.services.llm_role_service import resolve_role_model
from dataclasses import asdict
from copy import deepcopy
from contextlib import nullcontext
from pathlib import Path
import shutil

from PIL import Image

from zet.models.narrative import NarrativeElement, NarrativeScene, NarrativeStory, NarrativeTarget, new_id
from zet.repositories.narrative_repository import NarrativeRepository
from zet.services.entity_library_service import EntityLibraryServiceError
from zet.services.narrative_canvas_service import canvas_dimensions
from zet.services.narrative_interview_service import FIELD_PURPOSES, MOMENT_FIELDS, VISUAL_FIELDS
from zet.services.narrative_prompt_service import visual_elements
from zet.services.universe_style_service import universe_style


TARGET_FIELDS = ("title", "narrative", "staging", "physical_context", "framing",
                 "use_transparent_background", "universe_style_variant",
                 "element_ids", "visual_overrides", "prompt", "interview_model", "prompt_model", "layers", "assembly_mode",
                 "backdrop_adaptation", "backdrop_link_mode")
SCENE_FIELDS = ("title", "intent", *VISUAL_FIELDS, "canvas", "use_universe_style", "universe_style_variant", "interview_model", "prompt_model")


class ProtectedNarrativeImages(ValueError):
    def __init__(self, images: list[dict]):
        super().__init__("Confirm deletion of the selected or locked images.")
        self.images = images


class NarrativeSceneService:
    def __init__(self, zet_app):
        self.app = zet_app
        self.repository = NarrativeRepository(zet_app.config.base_library_path)
        self.repository.usage_provider = lambda: getattr(self.app, "entity_library_service", None)

    def persist(self, record, story: str, scene: str = "", target: str = "") -> dict:
        return self.repository.write(record, story, scene, target)

    @staticmethod
    def mark_prompt_change(record: dict, previous_prompt: str) -> None:
        if NarrativeSceneService._normalize_prompt(record["prompt"]) == NarrativeSceneService._normalize_prompt(previous_prompt):
            return
        NarrativeSceneService.mark_candidate_prompt_differences(record)
        review = record.get("luna_review", {})
        if review.get("status") in {"RUNNING", "COMPLETE"}:
            review.update(status="OBSOLETE", active_id="")

    @staticmethod
    def mark_candidate_prompt_differences(record: dict) -> None:
        current_prompt = NarrativeSceneService._normalize_prompt(record.get("prompt") or "")
        for candidate in record.get("candidates", {}).values():
            candidate_prompt = NarrativeSceneService._normalize_prompt(candidate.get("prompt") or "")
            if (candidate.get("image") and candidate_prompt and candidate_prompt != current_prompt):
                candidate["source_change_fyi"] = True

    @staticmethod
    def mark_outdated_luna(record: dict) -> bool:
        review = record.get("luna_review", {})
        if review.get("status") != "COMPLETE":
            return False
        ranked = review.get("candidate_ids", [entry.get("candidate_id") for entry in review.get("entries", [])])
        current = {cid for cid in record["slots"] if cid and record["candidates"].get(cid, {}).get("image")}
        if set(ranked) == current:
            return False
        review.update(status="OBSOLETE", active_id="")
        return True

    @staticmethod
    def _normalize_prompt(value: str) -> str:
        return value.replace("\r\n", "\n").replace("\r", "\n")

    def inventory_owner(self, story, scene, target):
        return self.app.entity_library_service.lock_owner("narrative", story, scene, target)

    def commit_inventory_lock(self, story, scene, target, record, candidate_id=None):
        from zet.services.narrative_scene_text_service import finished_path
        from zet.services.workflow_lock_journal import commit

        library = self.app.entity_library_service
        owner = self.inventory_owner(story, scene, target)

        def change(operation_id, stage):
            if candidate_id is None:
                library.unbind_workflow_locks([owner], operation_id=operation_id, before_commit=stage)
                return
            candidate = record["candidates"][candidate_id]
            source = finished_path(self.repository, story, scene, target, candidate_id)

            def publish(asset):
                candidate["published_asset_id"] = asset["asset_id"]
                stage()

            library.bind_workflow_lock(owner, candidate_id, source, label=record["title"],
                origin="narrative", prompt=candidate.get("prompt") or "",
                existing_id=candidate.get("published_asset_id") or "",
                operation_id=operation_id, before_commit=publish)

        commit(self.repository.path(story, scene, target), library, record,
               lambda data: self.repository.write(data, story, scene, target), change)

    def save_subscene_image_to_inventory(self, story, scene, target, candidate_id, data):
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            candidate = record["candidates"].get(candidate_id)
            if not candidate or not candidate.get("locked") or not candidate.get("published_asset_id"):
                raise ValueError("Lock this image to view it in Inventory.")
            return {"asset": self.app.entity_library_service.get_asset(candidate["published_asset_id"])}

    def stories(self) -> list[dict]:
        with self.repository.lock():
            stories = self.repository.stories()
            for story in stories:
                story["scenes"] = []
                for scene_id in story["scene_ids"]:
                    scene = self.repository.read(story["id"], scene_id)
                    story["scenes"].append(self._scene_summary(story["id"], scene_id, scene))
            return stories

    def _scene_summary(self, story: str, scene_id: str, scene: dict) -> dict:
        assembly = next((target for target in self.list_targets(story, scene_id)
                         if target["kind"] == "assembly"), None)
        selected = assembly.get("selected_id") if assembly else None
        return {"id": scene_id, "title": scene["title"],
                "final_assembly": {"target_id": assembly["id"], "candidate_id": selected}
                if selected else None}

    def create_story(self, data: dict) -> dict:
        with self.repository.lock():
            record = NarrativeStory(self._title(data), brief=str(data.get("brief") or ""))
            return self.persist(record, record.id)

    def story(self, story: str) -> dict:
        record = self.repository.read(story)
        scenes = []
        for scene_id in record["scene_ids"]:
            scene = self.repository.read(story, scene_id)
            scenes.append({**scene, **self._scene_summary(story, scene_id, scene)})
        return {**record, "scenes": scenes}

    def update_story(self, story: str, data: dict) -> dict:
        with self.repository.lock():
            record = self.repository.read(story)
            if record.get("continuity") and data.get("revision") != record.get("revision", 1):
                raise ValueError("Story changed while editing. Refresh and review before saving.")
            original = deepcopy(record)
            if "scene_text_style_override" in data:
                from zet.services.scene_text_style_service import validate_style
                record["scene_text_style_override"] = validate_style(data["scene_text_style_override"], partial=True)
            if "scene_ids" in data:
                scene_ids = data["scene_ids"]
                current = record["scene_ids"]
                if (not isinstance(scene_ids, list) or any(not isinstance(item, str) for item in scene_ids)
                        or len(scene_ids) != len(current) or set(scene_ids) != set(current)):
                    raise ValueError("Scene order must contain each current scene ID exactly once.")
                record["scene_ids"] = scene_ids
            self._patch(record, data, ("title", "brief"))
            if record != original:
                record["revision"] = record.get("revision", 1) + 1
            return self.persist(record, story)

    def create_scene(self, story: str, data: dict) -> dict:
        with self.repository.lock():
            parent = self.repository.read(story)
            record = asdict(NarrativeScene(self._title(data)))
            self._patch(record, data, SCENE_FIELDS)
            canvas_dimensions(record["canvas"])
            self.persist(record, story, record["id"])
            parent["scene_ids"].append(record["id"])
            parent["revision"] = parent.get("revision", 1) + 1
            self.persist(parent, story)
            return record

    def copy_scene(self, story: str, data: dict) -> dict:
        """Publish an independent authoring copy, without output or execution state."""
        from zet.services.narrative_reference_service import NarrativeReferenceService
        from zet.services.narrative_prompt_service import prompt_input_basis

        with self.repository.lock():
            parent = self.repository.read(story)
            source_story, source_scene = data.get("source_story_id"), data.get("source_scene_id")
            if not isinstance(source_story, str) or not source_story or not isinstance(source_scene, str) or not source_scene:
                raise ValueError("Choose a source story and scene.")
            source_parent = self.repository.read(source_story)
            if source_scene not in source_parent["scene_ids"]:
                raise ValueError("Choose a scene in the source story.")
            source = self.repository.read(source_story, source_scene)
            record = asdict(NarrativeScene(self._title({"title": data.get("title", "Copy of " + source["title"])})))
            for key in SCENE_FIELDS:
                if key != "title":
                    record[key] = deepcopy(source[key])
            mapping = {}
            for element in source["elements"]:
                copied = deepcopy(element)
                copied["id"] = mapping[element["id"]] = new_id()
                record["elements"].append(copied)
            record["source_provenance"] = {"copied_from": {"story_id": source_story, "scene_id": source_scene,
                "title": source["title"], "source_provenance": deepcopy(source.get("source_provenance", {}))}}
            targets = []
            for tid in source["target_ids"]:
                original = self.repository.read(source_story, source_scene, tid)
                if original["kind"] == "assembly":
                    continue
                target = asdict(NarrativeTarget(original["title"], original["kind"]))
                for key in (*TARGET_FIELDS, "width", "height", "aspect_ratio"):
                    if key != "layers":
                        target[key] = deepcopy(original[key])
                target["element_ids"] = [mapping[eid] for eid in original["element_ids"]]
                target["interview"] = [{key: deepcopy(entry[key]) for key in ("role", "text", "conflicts", "visual_findings") if key in entry}
                                       for entry in original["interview"]]
                snapshot = deepcopy(original["source_snapshot"])
                payload = None
                if snapshot.get("image_file"):
                    payload = NarrativeReferenceService(self)._file(source_story, source_scene, tid, snapshot["image_file"]).read_bytes()
                target["source_snapshot"] = snapshot
                record["target_ids"].append(target["id"])
                targets.append((target, payload))
            folder = self.repository.folder(story, record["id"])
            try:
                for target, payload in targets:
                    if payload is not None:
                        target["source_snapshot"] = NarrativeReferenceService(self)._store_snapshot(
                            story, record["id"], target["id"], target["source_snapshot"], payload)
                    self.persist(target, story, record["id"], target["id"])
                self.persist(record, story, record["id"])
                for target, _ in targets:
                    if target["prompt"]:
                        target["prompt_provenance"] = {"edited": True, "input_basis": prompt_input_basis(self.target(story, record["id"], target["id"]))}
                        self.persist(target, story, record["id"], target["id"])
                parent["scene_ids"].append(record["id"])
                self.persist(parent, story)
            except Exception:
                # A failed parent write may have committed. Never remove a published copy.
                if record["id"] not in self.repository.read(story)["scene_ids"]:
                    library = getattr(self.app, "entity_library_service", None)
                    with library.image_usages.mutation(folder, tree=True) if library else nullcontext():
                        if folder.is_dir():
                            shutil.rmtree(folder)
                raise
            return record

    def scene(self, story: str, scene: str) -> dict:
        record = self.repository.read(story, scene)
        record["elements"] = [self.element_detail(element) for element in record["elements"]]
        return {**record, "effective_models": self.effective_models(record), "targets": self.list_targets(story, scene), "field_purposes": FIELD_PURPOSES,
                "universe_style": universe_style(self.app.config.base_library_path, record.get("universe_style_variant") or "canonical")}

    def effective_models(self, scene, target=None):
        fields = {"interview_model": "narrative_interview", "prompt_model": "narrative_prompt"}
        inherited, effective = {}, {}
        for field, role in fields.items():
            inherited[field] = resolve_role_model(self.app.config, role, scene.get(field, ""))
            effective[field] = resolve_role_model(self.app.config, role, (target or {}).get(field, "") or scene.get(field, ""))
        return {"inherited": inherited, "effective": effective}

    def element_asset(self, element: dict) -> dict | None:
        if element.get("reference_key"):
            try:
                asset = self.app.entity_library_service.resolve_reference(element["reference_key"])
            except EntityLibraryServiceError as exc:
                raise ValueError(str(exc)) from exc
            return self.library_asset(asset["asset_id"])
        if element.get("asset_id"):
            return self.library_asset(element["asset_id"])
        return None

    def element_detail(self, value: dict) -> dict:
        element = {**value, "reference_key": value.get("reference_key", "")}
        try:
            asset = self.element_asset(element)
            if asset:
                element["reference"] = {"asset_id": asset["asset_id"], "label": asset.get("label") or element["name"]}
        except (KeyError, ValueError, FileNotFoundError) as exc:
            element["reference_error"] = str(exc)
        return element

    def list_targets(self, story: str, scene: str) -> list[dict]:
        record = self.repository.read(story, scene)
        targets = [self.repository.read(story, scene, item) for item in record["target_ids"]]
        targets.sort(key=lambda item: item["kind"] != "backdrop")
        return [{key: item[key] for key in ("id", "title", "kind", "selected_id")} for item in targets]

    def update_scene(self, story: str, scene: str, data: dict) -> dict:
        if "scene_text_style" in data or "scene_text_style_override" in data: raise ValueError("Scene text appearance belongs to the universe or story.")
        with self.repository.lock():
            record = self.repository.read(story, scene)
            self._patch(record, data, SCENE_FIELDS)
            for key in ("interview_model", "prompt_model"):
                value = record[key]
                if not isinstance(value, str) or len(value) > 200 or any(char.isspace() for char in value):
                    raise ValueError("Model identifiers must be text without whitespace.")
                if value == "codex:":
                    raise ValueError("Enter a Codex model after codex:.")
            if "canvas" in data:
                canvas_dimensions(record["canvas"])
            self.persist(record, story, scene)
            return self.scene(story, scene)

    def save_element(self, story: str, scene: str, data: dict, element_id: str = "") -> dict:
        with self.repository.lock():
            record = self.repository.read(story, scene)
            if element_id:
                element = next((item for item in record["elements"] if item["id"] == element_id), None)
                if element is None:
                    raise KeyError("Element not found.")
            else:
                element = self.new_element_record(data)
                record["elements"].append(element)
            element.setdefault("reference_key", "")
            previous_binding = (element.get("asset_id"), element.get("reference_key"))
            self._patch(element, data, ("name", "kind", "asset_id", "reference_key", "appearance", "reference_role"))
            if not element["name"].strip() or element["kind"] not in {"subject", "prop", "environment"}:
                raise ValueError("An element needs a name and subject, prop, or environment type.")
            if element["asset_id"] and element["reference_key"]:
                raise ValueError("Choose either a library asset or a logical reference.")
            # Unavailable logical bindings are retained in editable migration stubs.
            if element["asset_id"] and (not element_id or previous_binding != (element["asset_id"], element["reference_key"])):
                self.library_asset(element["asset_id"])
            self.persist(record, story, scene)
            return element

    def element_binding_basis(self, fields: dict) -> dict:
        """Resolve explicitly selected image/study bindings through their owners."""
        asset_id = str(fields.get("asset_id") or "")
        reference_key = str(fields.get("reference_key") or "")
        study_id = str(fields.get("study_id") or "")
        if asset_id and reference_key:
            raise ValueError("Choose either an Inventory asset or a logical reference.")
        basis = {}
        if asset_id:
            self.library_asset(asset_id)
            asset = self.app.entity_library_service.get_asset(asset_id)
            basis["image"] = {"asset_id": asset_id, "checksum": asset.get("checksum"),
                              "file_name": asset.get("file_name"), "status": asset.get("status")}
        if reference_key:
            try:
                asset = self.app.entity_library_service.resolve_reference(reference_key)
            except EntityLibraryServiceError as exc:
                raise ValueError(str(exc)) from exc
            self.library_asset(asset["asset_id"])
            basis["reference"] = {"reference_key": reference_key, "asset_id": asset["asset_id"],
                                  "checksum": asset.get("checksum"), "file_name": asset.get("file_name"),
                                  "status": asset.get("status")}
        if study_id:
            study = self.app.narrative_study_service.get_study(study_id)
            basis["study"] = {"study_id": study["id"], "revision": study["revision"]}
        return basis

    def apply_revision_element_fields(self, element: dict, fields: dict) -> dict:
        """Apply validated element fields and advance study-binding revision once."""
        previous_study = str(element.get("study_id") or "")
        element.update(fields)
        current_study = str(element.get("study_id") or "")
        if current_study != previous_study:
            element["study_binding_revision"] = int(element.get("study_binding_revision", 0)) + 1
        element.setdefault("reference_key", "")
        element.setdefault("asset_id", "")
        element.setdefault("study_id", "")
        element.setdefault("study_binding_revision", 0)
        return element

    @staticmethod
    def new_element_record(data: dict, element_id: str = "") -> dict:
        """Build an unbound element through the same defaults as ordinary authoring."""
        element = asdict(NarrativeElement(str(data.get("name") or "New element")))
        if element_id:
            element["id"] = element_id
        element.update({key: data[key] for key in ("name", "kind", "appearance") if key in data})
        if not isinstance(element["name"], str) or not element["name"].strip() or element["kind"] not in {"subject", "prop", "environment"}:
            raise ValueError("An element needs a name and subject, prop, or environment type.")
        if not isinstance(element.get("appearance"), str):
            raise ValueError("Element appearance must be text.")
        return element

    def set_element_study(self, story: str, scene: str, element_id: str, data: dict) -> dict:
        """Bind/unbind a saved element without changing its visual description."""
        if set(data) - {"study_id", "universe_id", "binding_revision"}:
            raise ValueError("Study binding contains unsupported fields.")
        if data.get("universe_id") != self.app.universe_id:
            raise ValueError("Study binding belongs to another universe.")
        with self.repository.lock():
            record = self.repository.read(story, scene)
            element = next((item for item in record["elements"] if item["id"] == element_id), None)
            if element is None:
                raise KeyError("Element not found.")
            element.setdefault("study_id", "")
            element.setdefault("study_binding_revision", 0)
            if data.get("binding_revision") != element["study_binding_revision"]:
                raise ValueError("Study binding changed. Reload the scene before saving.")
            study_id = str(data.get("study_id") or "")
            if study_id:
                self.app.narrative_study_service.get_study(study_id)
            if study_id != element["study_id"]:
                element["study_id"] = study_id
                element["study_binding_revision"] += 1
                self.persist(record, story, scene)
            return dict(element)

    def delete_element(self, story: str, scene: str, element_id: str) -> None:
        with self.repository.lock():
            record = self.repository.read(story, scene)
            if not any(item["id"] == element_id for item in record["elements"]):
                raise KeyError("Element not found.")
            for target_id in record["target_ids"]:
                target = self.repository.read(story, scene, target_id)
                target["element_ids"] = [item for item in target["element_ids"] if item != element_id]
                self.persist(target, story, scene, target_id)
            record["elements"] = [item for item in record["elements"] if item["id"] != element_id]
            self.persist(record, story, scene)

    def create_target(self, story: str, scene: str, data: dict) -> dict:
        if "width" in data or "height" in data or ("aspect_ratio" in data and data.get("kind", "subscene") != "subscene"):
            raise ValueError("Set a subscene aspect ratio or the scene canvas instead of image dimensions.")
        with self.repository.lock():
            parent = self.repository.read(story, scene)
            kind = data.get("kind", "subscene")
            if kind not in {"subscene", "backdrop", "assembly"}:
                raise ValueError("Choose subscene, backdrop or assembly.")
            if kind == "assembly":
                existing_id = next((target_id for target_id in parent["target_ids"]
                                    if self.repository.read(story, scene, target_id)["kind"] == "assembly"), None)
                if existing_id:
                    return self.repository.read(story, scene, existing_id)
            if kind != "assembly":
                record = self.new_subscene_record(parent, data)
            else:
                record = asdict(NarrativeTarget(self._title(data), kind))
                record["width"], record["height"] = canvas_dimensions(parent["canvas"])
                record["framing"] = "Final scene"
                record["narrative"] = parent["intent"]
                self._patch(record, data, TARGET_FIELDS)
                self._set_subscene_ratio(record, data)
                self._validate_target(record, parent)
                record["assembly_mode"] = "harmonize_composite"
            if kind == "assembly":
                record["layers"] = self.app.narrative_assembly_service.initial_layers(story, scene, record["layers"])
                record["layers"] = self.app.narrative_assembly_service.bind_layers(story, scene, record, [])
                if record["prompt"]:
                    record["prompt_provenance"] = {"assembly_mode": record["assembly_mode"], "edited": True}
            self.persist(record, story, scene, record["id"])
            parent["target_ids"].append(record["id"])
            self.persist(parent, story, scene)
            return record

    @classmethod
    def new_subscene_record(cls, parent: dict, data: dict, target_id: str = "") -> dict:
        """Build an image-free subscene/backdrop with ordinary authoring defaults."""
        kind = data.get("kind", "subscene")
        if kind not in {"subscene", "backdrop"}:
            raise ValueError("Choose subscene or backdrop.")
        record = asdict(NarrativeTarget(cls._title(data), kind))
        if target_id:
            record["id"] = target_id
        record["width"], record["height"] = canvas_dimensions(parent["canvas"])
        if kind == "subscene":
            record["aspect_ratio"] = parent["canvas"]
        else:
            record["framing"] = "Wide environment"
            record["universe_style_variant"] = "environmental"
        cls._patch(record, data, TARGET_FIELDS)
        cls._set_subscene_ratio(record, data)
        cls._validate_target(record, parent)
        return record

    def update_target(self, story: str, scene: str, target: str, data: dict) -> dict:
        if "width" in data or "height" in data:
            raise ValueError("Set a subscene aspect ratio or the scene canvas instead of image dimensions.")
        if "scene_text_style" in data or "scene_text_style_override" in data: raise ValueError("Scene text appearance belongs to the universe or story.")
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            previous_layers = record["layers"]
            previous_prompt = record["prompt"]
            self._patch(record, data, TARGET_FIELDS)
            self._set_subscene_ratio(record, data)
            self._validate_target(record, self.repository.read(story, scene))
            if record["kind"] == "assembly" and "layers" in data:
                record["layers"] = self.app.narrative_assembly_service.bind_layers(story, scene, record, previous_layers)
            if record["prompt"] != previous_prompt:
                record["prompt_provenance"] = {**record["prompt_provenance"], "edited": True}
                if record["kind"] == "assembly":
                    record["prompt_provenance"]["assembly_mode"] = record["assembly_mode"]
            history_id = data.get("use_prompt_job")
            if history_id:
                job = record["jobs"].get(history_id, {})
                if job.get("kind") not in {"synthesize", "generate"} or not isinstance(job.get("result"), str):
                    raise ValueError("Choose a completed prompt output.")
                from zet.services.narrative_prompt_service import prompt_input_basis
                current = self.target(story, scene, target)
                if not job.get("prompt_input_basis") or job["prompt_input_basis"] != prompt_input_basis(current):
                    raise ValueError("That prompt was written for different preparation. Update the prompt instead.")
                record["prompt"] = job["result"]
                record["prompt_provenance"] = {**job.get("provenance", {}), "job_id": history_id, "edited": False}
                if record["kind"] == "assembly":
                    record["assembly_mode"] = job["detail"].get("assembly_mode", "finish_composite")
                    record["prompt_provenance"]["assembly_mode"] = record["assembly_mode"]
                record["active_llm_job"] = None
            self.mark_prompt_change(record, previous_prompt)
            saved = self.persist(record, story, scene, target)
            if "prompt" in data or history_id:
                from zet.services.narrative_prompt_service import prompt_input_basis
                current = self.target(story, scene, target)
                record["prompt_provenance"]["input_basis"] = prompt_input_basis(current)
                saved = self.persist(record, story, scene, target)
            return saved

    @staticmethod
    def _set_subscene_ratio(record: dict, data: dict) -> None:
        if "aspect_ratio" in data:
            if record["kind"] != "subscene":
                raise ValueError("Only subscenes have an editable aspect ratio.")
            ratio = data["aspect_ratio"]
            width, height = canvas_dimensions(ratio)
            record["aspect_ratio"] = ratio
            record["width"], record["height"] = width, height

    @staticmethod
    def _validate_target(record, parent):
        from zet.services.narrative_reference_service import NarrativeReferenceService
        NarrativeReferenceService.validate_adaptation(record)
        if not isinstance(record["use_transparent_background"], bool):
            raise ValueError("Use transparent background must be a boolean.")
        if record.get("universe_style_variant", "") not in {"", "inherit", "canonical", "environmental"}:
            raise ValueError("Choose inherited, canonical or environmental universe style.")
        if record["assembly_mode"] not in ("finish_composite", "assemble_references", "harmonize_composite"):
            raise ValueError("Choose finish_composite, assemble_references or harmonize_composite.")
        if record["kind"] != "assembly" and record["assembly_mode"] != "finish_composite":
            raise ValueError("Only final assemblies have an assembly mode.")
        for key in ("width", "height"):
            value = record[key]
            if isinstance(value, bool) or not isinstance(value, int) or not 256 <= value <= 4096 or value % 32:
                raise ValueError("Image dimensions must be multiples of 32 between 256 and 4096.")
        available = {element["id"] for element in parent["elements"]}
        if not isinstance(record["element_ids"], list) or any(not isinstance(item, str) or item not in available for item in record["element_ids"]):
            raise ValueError("Assign elements from this scene.")
        record["element_ids"] = list(dict.fromkeys(record["element_ids"]))
        overrides = record["visual_overrides"]
        if not isinstance(overrides, dict) or any(key not in VISUAL_FIELDS or not isinstance(value, str) for key, value in overrides.items()):
            raise ValueError("Visual overrides must contain scene visual fields as text.")
        for key in ("interview_model", "prompt_model"):
            value = record[key]
            if not isinstance(value, str) or len(value) > 200 or any(char.isspace() for char in value):
                raise ValueError("Model identifiers must be text without whitespace.")
            if value == "codex:":
                raise ValueError("Enter a Codex model after codex:.")
        if not isinstance(record["layers"], list) or len(record["layers"]) > 32:
            raise ValueError("Choose up to 32 source layers.")
        if record["kind"] != "assembly" and record["layers"]:
            raise ValueError("Only final assemblies have source layers.")

    def target(self, story: str, scene: str, target: str) -> dict:
        record = self.repository.read(story, scene, target)
        locked = [cid for cid in record["slots"] if cid and record["candidates"].get(cid, {}).get("locked")]
        if len(locked) == 1 and record.get("selected_id") != locked[0]:
            record["selected_id"] = locked[0]
            self.repository.write(record, story, scene, target)
        elif len(locked) > 1:
            raise ValueError("This board has multiple locked images. Review its lock state before continuing.")
        # Recheck on detail reads so existing candidates keep showing the advisory
        # even when their prompt difference was not observed during a save.
        self.mark_candidate_prompt_differences(record)
        self.mark_outdated_luna(record)
        parent = self.repository.read(story, scene)
        by_id = {item["id"]: item for item in parent["elements"]}
        elements = []
        for element_id in record["element_ids"]:
            element = self.element_detail(by_id[element_id])
            elements.append(element)
        stored_variant = record.get("universe_style_variant") or "canonical"
        inherited, effective, style_source, style = self._effective_ask_visuals(parent, record)
        detail = {**record, "elements": elements, "inherited_context": inherited, "context": effective,
                  "style_source": style_source,
                  "universe_style": style, "universe_style_variant": stored_variant,
                  "field_purposes": FIELD_PURPOSES,
                  "scene_title": parent["title"], "effective_models": self.effective_models(parent, record)}
        continuity = self.app.narrative_continuity_service.snapshot(
            story, "target_authoring", scene_id=scene, target_id=target)
        detail["continuity_context"] = continuity["context"] if not continuity["context"]["review_needed"] else {}
        detail["continuity_digest"] = continuity["digest"]
        if record["kind"] == "subscene" and not detail["aspect_ratio"]:
            detail["aspect_ratio"] = (parent["canvas"] if canvas_dimensions(parent["canvas"]) == (record["width"], record["height"])
                                      else f"{record['width']}:{record['height']}")
        detail["scene_canvas"] = parent["canvas"]
        from zet.services.image_sizing_service import resolve_image_sizing
        ratio = detail["aspect_ratio"] if record["kind"] == "subscene" else parent["canvas"]
        sizing = resolve_image_sizing(self.app.config, "draft", ratio)
        detail["width"], detail["height"] = sizing["width"], sizing["height"]
        if record["kind"] == "assembly":
            for candidate_id, candidate in detail["candidates"].items():
                if candidate.get("image") and (record.get("scene_text") or candidate.get("scene_text_final")):
                    state = self.app.narrative_scene_text_service.state(story, scene, target, candidate_id)
                    candidate["scene_text_pending"] = candidate.get("scene_text_final", {}).get("token") != state["token"]
            detail["skipped_layer_ids"] = self.app.narrative_assembly_service.skipped_layers(story, scene, record)
            detail["assembly_sources"] = self.app.narrative_assembly_service.sources(story, scene)
            detail["assembly_element_sources"] = self.app.narrative_assembly_service.element_sources(story, scene)
            detail["source_groups"] = [{"title": layer["label"], "narrative": layer.get("narrative", ""),
                                        "role": layer["role"]} for layer in record["layers"] if layer["visible"] and layer["id"] not in detail["skipped_layer_ids"]]
        from zet.services.narrative_prompt_service import prompt_input_basis
        current_basis = prompt_input_basis(detail)
        saved_basis = record.get("prompt_provenance", {}).get("input_basis")
        detail["prompt_state"] = ("missing" if not record.get("prompt", "").strip() else
                                  "unknown" if not saved_basis else
                                  "ready" if saved_basis == current_basis else "stale")
        detail["prompt_current"] = detail["prompt_state"] == "ready"
        return detail

    def _effective_ask_visuals(self, scene: dict, target: dict):
        inherited = {key: scene[key] for key in VISUAL_FIELDS}
        stored_variant = target.get("universe_style_variant") or "canonical"
        target_variant = "" if stored_variant == "inherit" else stored_variant
        scene_variant = scene.get("universe_style_variant") or "canonical"
        variant = target_variant or scene_variant
        if variant not in {"canonical", "environmental"}:
            raise ValueError("Choose canonical or environmental universe style.")
        style = universe_style(self.app.config.base_library_path, variant) if target_variant or scene.get("use_universe_style") else None
        if style is not None:
            inherited["style"] = style["text"]
        overrides = target.get("visual_overrides", {})
        effective = {key: overrides.get(key) or value for key, value in inherited.items()}
        style_source = ("target override" if overrides.get("style") else
                        "target universe" if target_variant else
                        "universe" if style is not None else "saved scene")
        return inherited, effective, style_source, style

    def ask_context(self, story: str, scene: str, target_id: str = "", *, basis="saved", draft=None, scene_draft=None):
        """Return a read-only authoring projection without target() repairs or persistence."""
        if basis not in {"saved", "editor"}:
            raise ValueError("Choose Saved values or Editor snapshot for Narrative context.")
        parent = self.repository.read(story, scene)
        scene_draft = scene_draft or {}
        if set(scene_draft) - set(SCENE_FIELDS):
            raise ValueError("Narrative shared scene draft contains unsupported fields. Refresh the context.")
        if basis == "editor":
            parent = {**parent, **scene_draft}
        if not target_id:
            allowed = set(SCENE_FIELDS)
            draft = draft or {}
            if set(draft) - allowed:
                raise ValueError("Narrative scene draft contains unsupported fields. Refresh the context.")
            detail = {key: parent[key] for key in SCENE_FIELDS if key in parent}
            if basis == "editor":
                detail.update(draft)
            variant = detail.get("universe_style_variant") or "canonical"
            if variant not in {"canonical", "environmental"}:
                raise ValueError("Choose canonical or environmental universe style.")
            style = universe_style(self.app.config.base_library_path, variant) if detail.get("use_universe_style") else None
            inherited = {key: detail.get(key, "") for key in VISUAL_FIELDS}
            if style is not None:
                inherited["style"] = style["text"]
            return {"scope": f"Narrative scene · {detail.get('title', parent['title'])}", "basis": basis,
                    "intent": detail.get("intent", ""),
                    "inherited_context": inherited, "context": inherited,
                    "style_source": "universe" if style else "saved scene",
                    "reference_pixels_attached": False}

        record = self.repository.read(story, scene, target_id)
        allowed = {"title", "narrative", "staging", "physical_context", "framing", "prompt",
                   "use_transparent_background", "universe_style_variant", "element_ids", "aspect_ratio", "assembly_mode", *VISUAL_FIELDS,
                   *(f"override_{key}" for key in VISUAL_FIELDS)}
        draft = draft or {}
        if set(draft) - allowed:
            raise ValueError("Narrative target draft contains unsupported fields. Refresh the context.")
        if basis == "editor":
            direct = {key: value for key, value in draft.items()
                      if key in allowed - set(VISUAL_FIELDS) and not key.startswith("override_")}
            overrides = dict(record.get("visual_overrides", {}))
            for key, value in draft.items():
                if key in VISUAL_FIELDS:
                    overrides[key] = value
            for key in VISUAL_FIELDS:
                field = f"override_{key}"
                if field in draft:
                    overrides[key] = draft[field]
            if "element_ids" in direct:
                assigned = {item["id"] for item in parent["elements"]}
                ids = direct["element_ids"]
                if (not isinstance(ids, list) or any(not isinstance(item, str) for item in ids)
                        or len(ids) != len(set(ids)) or any(item not in assigned for item in ids)):
                    raise ValueError("Narrative draft participants must be assigned to this scene.")
            record = {**record, **direct, "visual_overrides": overrides}
        inherited, effective, style_source, _ = self._effective_ask_visuals(parent, record)
        by_id = {item["id"]: item for item in parent["elements"]}
        elements = [self.element_detail(by_id[item_id]) for item_id in record["element_ids"] if item_id in by_id]
        result = {"scope": f"Narrative · {parent['title']} · {record.get('title') or target_id}", "basis": basis,
                "scene_title": parent["title"], "intent": parent.get("intent", ""), "title": record.get("title", ""),
                "narrative": record.get("narrative", ""), "staging": record.get("staging", ""),
                "physical_context": record.get("physical_context", ""), "framing": record.get("framing", ""),
                "aspect_ratio": record.get("aspect_ratio", ""), "assembly_mode": record.get("assembly_mode", ""),
                "prompt": record.get("prompt", ""), "use_transparent_background": record.get("use_transparent_background", False),
                "inherited_context": inherited, "visual_overrides": record.get("visual_overrides", {}),
                "context": effective, "style_source": style_source, "elements": visual_elements(elements),
                "reference_pixels_attached": False}
        if record.get("kind") == "assembly":
            result["source_groups"] = [{"title": layer.get("label", ""), "narrative": layer.get("narrative", ""),
                                         "role": layer.get("role", "")}
                                        for layer in record.get("layers", []) if layer.get("visible")]
        return result

    def apply_interview(self, story: str, scene: str, target: str, data: dict) -> dict:
        """Apply selected server-owned replacements, preserving unrelated current fields."""
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            job = record["jobs"].get(data.get("job_id", ""), {})
            review = job.get("review", {})
            if job.get("kind") != "interview" or job.get("status") != "COMPLETE":
                raise ValueError("Choose a completed interview review.")
            if review.get("status") == "applied":
                return self.target(story, scene, target)
            if review.get("status") != "pending":
                raise ValueError("This interview has no pending review.")
            from zet.services.narrative_generation_service import NarrativeGenerationService
            if not NarrativeGenerationService._same_mode(record, job["detail"]):
                raise ValueError("Settings changed; run a new interview before applying proposals.")
            captured_continuity = job["detail"].get("continuity_digest")
            if captured_continuity and captured_continuity != self.target(story, scene, target).get("continuity_digest"):
                raise ValueError("Story continuity changed; run a new interview before applying proposals.")
            from zet.services.narrative_interview_service import proposal_choices
            choices = data.get("choices")
            decisions = list(proposal_choices(review["proposals"], choices))
            parent = self.repository.read(story, scene)
            elements = {item["id"]: item for item in parent["elements"]}
            changed = []
            for row, choice in decisions:
                if choice == "reject" or "old" not in row:
                    continue
                key = row["field"]
                if row["scope"] == "moment" and key in MOMENT_FIELDS:
                    current = record.get(key, "")
                elif row["scope"] == "appearance" and key == "appearance":
                    current = elements.get(row["element_id"], {}).get("appearance", "")
                elif row["scope"] == "visual" and key in VISUAL_FIELDS:
                    current = record["visual_overrides"].get(key) or parent.get(key, "")
                else:
                    current = row["old"]
                if current != row["old"]:
                    label = row.get("element_name") or key.replace("_", " ").title()
                    changed.append(label)
            if changed:
                labels = ", ".join(dict.fromkeys(changed))
                raise ValueError(
                    f"Current values changed after this interview for: {labels}. "
                    "Reject those proposals or rerun the interview."
                )
            scene_changed = False
            for row, choice in decisions:
                if choice == "reject":
                    continue
                key = row["field"]
                if row["scope"] == "moment" and key in MOMENT_FIELDS:
                    record[key] = row["text"]
                elif row["scope"] == "appearance" and key == "appearance":
                    if row["element_id"] not in record["element_ids"] or row["element_id"] not in elements:
                        raise ValueError("A proposed element is no longer assigned to this target.")
                    elements[row["element_id"]]["appearance"] = row["text"]
                    scene_changed = True
                elif row["scope"] == "visual" and key in VISUAL_FIELDS:
                    if choice == "shared":
                        parent[key] = row["text"]
                        if key == "style":
                            parent["use_universe_style"] = False
                        record["visual_overrides"].pop(key, None)
                        scene_changed = True
                    else:
                        record["visual_overrides"][key] = row["text"]
                else:
                    raise ValueError("The proposal is outside interview editing authority.")
            self._validate_target(record, parent)
            # Validate every choice before writing either file. If a write fails, retrying
            # applies the same replacements; per-file atomic writes are not a transaction.
            if scene_changed:
                self.persist(parent, story, scene)
            review.update(status="applied", choices=choices)
            self.persist(record, story, scene, target)
            return self.target(story, scene, target)

    def references(self, detail: dict) -> list[dict]:
        refs = []
        snapshot = detail.get("source_snapshot") or {}
        from zet.services.narrative_backdrop_policy import backdrop_reference
        if backdrop_reference(detail):
            path = self.app.narrative_reference_service.image(snapshot["destination_story_id"],
                                                             snapshot["destination_scene_id"], detail["id"])
            if detail.get("backdrop_adaptation", {}).get("crop_enabled"):
                import hashlib
                from zet.services.atomic_file_service import write_bytes_atomic
                payload = self.app.narrative_reference_service.crop(snapshot["destination_story_id"], snapshot["destination_scene_id"], detail["id"], detail)
                path = path.parent / ("crop-" + hashlib.sha256(payload).hexdigest() + ".png")
                write_bytes_atomic(path, payload)
            refs.append({"path": str(path), "label": snapshot["title"], "role": "backdrop source", "image_index": 1})
        for element in detail["elements"]:
            asset = self.element_asset(element)
            if asset:
                if backdrop_reference(detail) and asset["asset_id"] == snapshot.get("asset_id"):
                    continue
                refs.append({"path": asset["image_path"], "asset_id": asset["asset_id"],
                             "reference_key": element.get("reference_key", ""),
                             "label": element["name"], "role": element["reference_role"], "image_index": len(refs) + 1})
        if len(refs) > 10:
            raise ValueError("The renderer accepts up to ten reference images.")
        return refs

    def library_asset(self, asset_id: str) -> dict:
        try:
            asset = self.app.entity_library_service.image_binding(asset_id)
        except EntityLibraryServiceError as exc:
            raise ValueError(str(exc)) from exc
        if not Path(asset["image_path"]).is_file():
            raise FileNotFoundError("Reference image is unavailable.")
        return asset

    def library_options(self, query: str = "") -> list[dict]:
        library = self.app.entity_library_service
        assets = library.list_asset_page(status="approved", q=query, limit=10)["assets"]
        keys = {}
        for reference in library.list_logical_references():
            if reference["status"] == "active" and "costume-dressing" in reference["reference_key"]:
                keys.setdefault(reference["asset_id"], []).append(reference["reference_key"])
        return [{"asset_id": item["asset_id"], "label": item.get("label") or item["file_name"],
                 "reference_key": keys[item["asset_id"]][0] if len(keys.get(item["asset_id"], [])) == 1 else "",
                 "entities": item.get("entities", [])} for item in assets if item["image_available"]]

    def protected_images(self, story: str, scene: str = "", target: str = "") -> list[dict]:
        if not scene:
            parent = self.repository.read(story)
            return [image for item in parent["scene_ids"] for image in self.protected_images(story, item)]
        if not target:
            parent = self.repository.read(story, scene)
            return [image for item in parent["target_ids"] for image in self.protected_images(story, scene, item)]
        record = self.repository.read(story, scene, target)
        return [{"id": candidate["id"], "label": f"{record['title']} · slot {candidate['slot']}"}
                for candidate in record["candidates"].values()
                if candidate["locked"] or candidate["id"] == record["selected_id"]]

    @staticmethod
    def confirm(images: list[dict], confirmed: list[str]) -> None:
        if images and set(confirmed) != {item["id"] for item in images}:
            raise ProtectedNarrativeImages(images)

    def delete(self, story: str, scene: str = "", target: str = "", confirmed: list[str] | None = None) -> None:
        with self.repository.lock():
            self.confirm(self.protected_images(story, scene, target), confirmed or [])
            if target:
                targets = [(scene, target)]
            elif scene:
                targets = [(scene, tid) for tid in self.repository.read(story, scene)["target_ids"]]
            else:
                targets = [(sid, tid) for sid in self.repository.read(story)["scene_ids"]
                           for tid in self.repository.read(story, sid)["target_ids"]]
            for sid, tid in targets:
                self.repository.read(story, sid, tid)

            with self.app.entity_library_service.image_usages.mutation(
                    self.repository.folder(story, scene, target), tree=True):
                self.repository.delete(story, scene, target)
            self.app.entity_library_service.unbind_workflow_locks(
                [self.inventory_owner(story, sid, tid) for sid, tid in targets])
            from zet.services.todo_service import TodoService
            ledger = TodoService(self.app)
            for sid, tid in targets:
                ledger.clear_owner(f"narrative-delete:{story}:{sid}:{tid}", story=story, scene=sid, target=tid)
            if target:
                parent = self.repository.read(story, scene)
                parent["target_ids"].remove(target)
                self.persist(parent, story, scene)
            elif scene:
                parent = self.repository.read(story)
                parent["scene_ids"].remove(scene)
                self.persist(parent, story)

    def legacy_location(self, story_slug: str, scene_slug: str = "", required: bool = True) -> dict | None:
        for story in self.repository.stories():
            if story.get("source_provenance", {}).get("story_slug") != story_slug:
                continue
            if not scene_slug:
                return {"story_id": story["id"]}
            for scene_id in story["scene_ids"]:
                scene = self.repository.read(story["id"], scene_id)
                if scene.get("migration", {}).get("scene_slug") == scene_slug:
                    return {"story_id": story["id"], "scene_id": scene_id}
        if required:
            raise KeyError("This legacy story or scene has not been migrated.")
        return None

    def legacy_image(self, story: str, scene: str) -> dict:
        binding = self.repository.read(story, scene).get("legacy_image") or {}
        if not binding.get("asset_id"):
            raise KeyError("This scene has no legacy image.")
        return self.library_asset(binding["asset_id"])

    def finished_sources(self, story: str = "") -> list[dict]:
        """Selected final assemblies for discovery/print; legacy images stay separate."""
        result = []
        parents = [self.repository.read(story)] if story else self.repository.stories()
        for parent in parents:
            for scene_id in parent["scene_ids"]:
                scene = self.repository.read(parent["id"], scene_id)
                for target_id in scene["target_ids"]:
                    target = self.repository.read(parent["id"], scene_id, target_id)
                    if target["kind"] != "assembly":
                        continue
                    from zet.services.narrative_scene_text_service import finished_path
                    candidate = target.get("candidates", {}).get(target.get("selected_id"))
                    if not candidate or not candidate.get("image"):
                        continue
                    try:
                        path = finished_path(self.repository, parent["id"], scene_id, target_id, candidate["id"])
                    except FileNotFoundError:
                        continue
                    if path.is_file():
                        result.append({"story_id": parent["id"], "scene_id": scene_id, "target_id": target_id,
                            "candidate_id": candidate["id"], "title": scene["title"], "image_path": str(path),
                            "published_asset_id": candidate.get("published_asset_id", ""),
                            "locked": candidate.get("locked", False), "render_mode": candidate.get("render_mode", "draft"),
                            "tag": f"{{{{NARRATIVE:{parent['id']}:{scene_id}:{target_id}:{candidate['id']}}}}}"})
        return result

    @staticmethod
    def _title(data: dict) -> str:
        title = str(data.get("title") or "").strip()
        if not title:
            raise ValueError("A title is required.")
        return title

    @staticmethod
    def _patch(record: dict, data: dict, fields) -> None:
        for key in fields:
            if key in data:
                value = data[key]
                if isinstance(record[key], bool) and not isinstance(value, bool):
                    raise ValueError(f"{key} must be a boolean.")
                if isinstance(record[key], str) and not isinstance(value, str):
                    raise ValueError(f"{key} must be text.")
                if key == "title" and not str(value).strip():
                    raise ValueError("A title is required.")
                record[key] = value
