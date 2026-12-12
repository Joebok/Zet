"""Preview and import portable visual storyboards into Narrative Scenes."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from zet.models.narrative import NarrativeElement, NarrativeScene, NarrativeStory, NarrativeTarget
from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.narrative_canvas_service import canvas_dimensions
from zet.services.narrative_storyboard_format import parse_storyboard
from zet.services.library_reference_service import serialize_library_document


class NarrativeStoryboardImportService:
    def __init__(self, app):
        self.app = app
        self.repository = app.narrative_scene_service.repository
        self.root = Path(app.config.base_library_path) / "_state" / "NarrativeStoryboards"

    def preview(self, raw, *, identity=""):
        data = parse_storyboard(raw)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        owner = identity or digest
        receipt = self._receipt(owner)
        story_id = receipt.get("story_id", "") if receipt else ""
        try:
            story = self.repository.read(story_id) if story_id else None
        except KeyError:
            story = None
        warnings = []
        for i, scene in enumerate(data["scenes"]):
            for element in scene["elements"]:
                warnings.append({"scene": i, "element": element["key"], "message": f"Choose an Inventory reference for {element['name']} in Zet."})
        return {"digest": digest, "identity": owner, "title": data["title"], "scene_count": len(data["scenes"]), "scenes": data["scenes"], "warnings": warnings,
                "existing_story_id": story_id if story else "", "existing_story_title": story["title"] if story else ""}

    def import_storyboard(self, raw, expected_digest, *, identity="", evidence=None):
        preview = self.preview(raw, identity=identity)
        if expected_digest != preview["digest"]: raise ValueError("Storyboard changed after preview. Review it again before importing.")
        evidence_raw = json.dumps(evidence, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") if evidence is not None else b""
        evidence_digest = hashlib.sha256(evidence_raw).hexdigest() if evidence_raw else ""
        with self.repository.lock():
            receipt = self._receipt(preview["identity"])
            if receipt:
                if receipt.get("digest") != preview["digest"] or (receipt.get("evidence_digest", "") and receipt["evidence_digest"] != evidence_digest):
                    raise ValueError("The publication source or reviewed mappings changed. Preserve the partial story and resolve it before continuing.")
                if receipt.get("status") == "kept_partial":
                    raise ValueError("This partial story was kept for manual completion and cannot resume publication.")
                try:
                    story = self.repository.read(receipt["story_id"])
                    if receipt.get("status") == "complete": return {"story_id": story["id"], "created": False}
                except KeyError:
                    pass
            data = parse_storyboard(raw)
            source_path = self.root / preview["identity"] / "source.json"
            if not source_path.exists():
                write_bytes_atomic(source_path, raw.encode("utf-8"))
            evidence_path = self.root / preview["identity"] / "publication.json"
            if evidence_raw and evidence_path.exists() and hashlib.sha256(evidence_path.read_bytes()).hexdigest() != evidence_digest:
                raise ValueError("The accepted publication evidence changed. Preserve the receipt and review this story before continuing.")
            if evidence_raw and not evidence_path.exists():
                write_bytes_atomic(evidence_path, evidence_raw)
            story_id = receipt.get("story_id") if receipt else self._id(preview["identity"], "story")
            receipt = receipt or {"digest": preview["digest"], "identity": preview["identity"], "story_id": story_id, "status": "building", "scene_ids": [], "operations": {}}
            if receipt.get("digest") != preview["digest"] or (receipt.get("evidence_digest", "") and receipt["evidence_digest"] != evidence_digest):
                raise ValueError("The publication source or reviewed mappings changed. Preserve the partial story and resolve it before continuing.")
            receipt["evidence_digest"] = evidence_digest
            receipt.setdefault("operations", {})
            receipt["status"] = "building"
            self._write_receipt(receipt)
            repo = self.repository
            was_building = bool(receipt and receipt.get("status") != "complete")
            story_path = repo.path(story_id)
            if (not story_path.exists() and receipt and
                    (receipt.get("scene_ids") or any(step.get("status") == "complete"
                     for step in receipt.get("file_operations", {}).values()) or
                     any(step.get("status") == "complete" for step in receipt.get("operations", {}).values()))):
                raise ValueError("An acknowledged Narrative story was deleted during publication recovery. Preserve the remaining records and resolve the partial story manually.")
            if not repo.path(story_id).exists():
                story = asdict(NarrativeStory(data["title"], id=story_id, brief=data.get("brief", "")))
                self._journaled_repo_write(receipt, "story:create", story_id, "", "", story)
            else:
                story = repo.read(story_id)
                self._ack_existing_repo_file(receipt, "story:create", repo.path(story_id))
                if was_building and (story.get("title") != data["title"] or story.get("brief", "") != data.get("brief", "")):
                    raise ValueError("Incomplete imported story was edited. Review it in Zet before retrying.")
            if receipt.get("status") == "building":
                self._preflight_building(repo, story, story_id, data, preview["identity"], receipt)
            for si, spec in enumerate(data["scenes"]):
                scene_id = self._id(preview["identity"], f"scene:{spec['key']}")
                operation = receipt["operations"].get(scene_id)
                if not operation:
                    receipt["operations"][scene_id] = {"status": "applying", "source_key": spec["key"]}
                    self._write_receipt(receipt)
                scene_path = repo.path(story_id, scene_id)
                if not scene_path.exists():
                    scene = asdict(NarrativeScene(spec["title"], id=scene_id))
                    for field in ("intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant"):
                        if field in spec: scene[field] = spec[field]
                    self._journaled_repo_write(receipt, f"scene:{spec['key']}:create", story_id, scene_id, "", scene)
                else:
                    scene = repo.read(story_id, scene_id)
                    self._ack_existing_repo_file(receipt, f"scene:{spec['key']}:create", scene_path)
                    expected = {"title": spec["title"], **{f: spec[f] for f in ("intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant") if f in spec}}
                    if any(scene.get(field) != value for field, value in expected.items()):
                        raise ValueError(f"Incomplete import scene '{spec['title']}' was edited. Review it in Zet before retrying.")
                element_ids = {}
                for element in spec["elements"]:
                    element_id = self._id(preview["identity"], f"scene:{spec['key']}:element:{element['key']}")
                    found = next((item for item in scene["elements"] if item["id"] == element_id), None)
                    expected = {"name": element["name"], "kind": element.get("kind", "subject"), "appearance": element.get("appearance", "")}
                    if found and any(found.get(field) != value for field, value in expected.items()):
                        raise ValueError(f"Incomplete import element '{element['name']}' was edited. Review it in Zet before retrying.")
                    if not found:
                        scene["elements"].append(asdict(NarrativeElement(element["name"], id=element_id, **{k: expected[k] for k in ("kind", "appearance")})))
                    element_ids[element["key"]] = element_id
                self._journaled_repo_write(receipt, f"scene:{spec['key']}:elements", story_id, scene_id, "", scene)
                targets = [("backdrop", spec["backdrop"], []), *[("subscene", g, [element_ids[m] for m in g["members"]]) for g in spec["groups"]], ("assembly", spec["assembly"], [])]
                target_ids=[]
                for kind, target_spec, members in targets:
                    key = target_spec.get("key", kind)
                    target_id = self._id(preview["identity"], f"scene:{spec['key']}:target:{kind}:{key}")
                    path = repo.path(story_id, scene_id, target_id)
                    if path.exists():
                        target = repo.read(story_id, scene_id, target_id)
                        if target.get("kind") != kind:
                            raise ValueError(f"Incomplete import target '{key}' changed kind. Review it in Zet before retrying.")
                        expected = {"title": target_spec.get("title", "Backdrop" if kind == "backdrop" else "Final assembly" if kind == "assembly" else key), "element_ids": members, **{field: target_spec[field] for field in ("narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio") if field in target_spec}}
                        if any(target.get(field) != value for field, value in expected.items()):
                            raise ValueError(f"Incomplete import target '{key}' was edited. Review it in Zet before retrying.")
                        if target.get("selected_id") or target.get("locked_id") or target.get("candidates") or target.get("layers"):
                            raise ValueError(f"Incomplete import target '{key}' has image work. Review it in Zet before retrying.")
                        self._ack_existing_repo_file(receipt, f"target:{spec['key']}:{kind}:{key}", path)
                    else:
                        target = asdict(NarrativeTarget(target_spec.get("title", "Backdrop" if kind == "backdrop" else "Final assembly" if kind == "assembly" else key), kind, id=target_id))
                        target["width"], target["height"] = canvas_dimensions(scene["canvas"])
                        if kind == "backdrop":
                            target["framing"] = "Wide environment"
                            target["universe_style_variant"] = "environmental"
                        elif kind == "subscene":
                            target["aspect_ratio"] = scene["canvas"]
                        elif kind == "assembly":
                            target["framing"] = "Final scene"
                            target["narrative"] = scene["intent"]
                            target["assembly_mode"] = "harmonize_composite"
                        for field in ("narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio"):
                            if field in target_spec: target[field] = target_spec[field]
                        target["element_ids"] = members
                        self._journaled_repo_write(receipt, f"target:{spec['key']}:{kind}:{key}", story_id, scene_id, target_id, target)
                    target_ids.append(target_id)
                scene = repo.read(story_id, scene_id)
                scene["target_ids"] = list(dict.fromkeys([*scene["target_ids"], *target_ids]))
                unassigned = [f"Choose an Inventory reference for {e['name']}." for e in spec["elements"]]
                scene["migration"] = {**scene.get("migration", {}), "kind": "storyboard_import", "review_issues": unassigned}
                self._journaled_repo_write(receipt, f"scene:{spec['key']}:targets", story_id, scene_id, "", scene)
                if scene_id not in story["scene_ids"]:
                    story["scene_ids"].append(scene_id)
                    story["revision"] = story.get("revision", 1) + 1
                    self._journaled_repo_write(receipt, f"story:scene-membership:{spec['key']}", story_id, "", "", story)
                else:
                    self._ack_existing_repo_file(receipt, f"story:scene-membership:{spec['key']}", repo.path(story_id))
                if scene_id not in receipt["scene_ids"]:
                    receipt["scene_ids"].append(scene_id)
                final_scene = repo.read(story_id, scene_id)
                scene_fingerprint = hashlib.sha256(json.dumps(final_scene, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                receipt["operations"][scene_id] = {"status": "complete", "source_key": spec["key"], "post_digest": scene_fingerprint}
                self._write_receipt(receipt)
            receipt["status"] = "complete"
            self._write_receipt(receipt)
            return {"story_id": story_id, "created": True}

    def _preflight_building(self, repo, story, story_id, data, identity, receipt):
        expected_scenes = {self._id(identity, f"scene:{scene['key']}") for scene in data["scenes"]}
        if set(story.get("scene_ids", [])) - expected_scenes:
            raise ValueError("Incomplete publication contains an unowned scene. Open it in Zet and keep the partial story.")
        for spec in data["scenes"]:
            scene_id = self._id(identity, f"scene:{spec['key']}")
            scene_operation = receipt.get("operations", {}).get(scene_id) or {}
            membership_operation = receipt.get("file_operations", {}).get(f"story:scene-membership:{spec['key']}") or {}
            if ((scene_operation.get("status") == "complete" or membership_operation.get("status") == "complete")
                    and scene_id not in story.get("scene_ids", [])):
                raise ValueError(f"Acknowledged publication scene '{spec['title']}' was removed from the story. Preserve it and complete the partial story manually.")
            if not repo.path(story_id, scene_id).is_file():
                scene_create = receipt.get("file_operations", {}).get(f"scene:{spec['key']}:create") or {}
                if (scene_operation.get("status") == "complete" or scene_create.get("status") == "complete"
                        or membership_operation.get("status") == "complete" or scene_id in receipt.get("scene_ids", [])):
                    raise ValueError(f"Acknowledged publication scene '{spec['title']}' was deleted. Preserve the partial story and complete it manually.")
                continue
            scene = repo.read(story_id, scene_id)
            expected_element_ids = {self._id(identity, f"scene:{spec['key']}:element:{item['key']}") for item in spec["elements"]}
            expected_target_specs = [("backdrop", spec["backdrop"]), *[("subscene", group) for group in spec["groups"]], ("assembly", spec["assembly"])]
            expected_target_ids = {self._id(identity, f"scene:{spec['key']}:target:{kind}:{target.get('key', kind)}") for kind, target in expected_target_specs}
            actual_element_ids = {item["id"] for item in scene.get("elements", [])}
            if set(scene.get("target_ids", [])) - expected_target_ids or actual_element_ids - expected_element_ids:
                raise ValueError(f"Incomplete publication scene '{spec['title']}' contains manual additions. Review it before resuming.")
            element_operation = receipt.get("file_operations", {}).get(f"scene:{spec['key']}:elements") or {}
            if (expected_element_ids - actual_element_ids
                    and (element_operation.get("status") == "complete" or scene_operation.get("status") == "complete")):
                raise ValueError(f"Acknowledged elements in publication scene '{spec['title']}' were deleted. Preserve the partial story and complete it manually.")
            membership_step = receipt.get("file_operations", {}).get(f"scene:{spec['key']}:targets") or {}
            if (expected_target_ids - set(scene.get("target_ids", []))
                    and (membership_step.get("status") == "complete" or scene_operation.get("status") == "complete")):
                raise ValueError(f"Acknowledged targets in publication scene '{spec['title']}' were removed. Preserve the partial story and complete it manually.")
            scene_expected = {"title": spec["title"], **{key: spec[key] for key in ("intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant") if key in spec}}
            if any(scene.get(key) != value for key, value in scene_expected.items()):
                raise ValueError(f"Incomplete publication scene '{spec['title']}' was edited. Review it before resuming.")
            for element in scene.get("elements", []):
                expected = next((item for item in spec["elements"] if self._id(identity, f"scene:{spec['key']}:element:{item['key']}") == element["id"]), None)
                if expected and any(element.get(key) != value for key, value in {"name": expected["name"], "kind": expected.get("kind", "subject"), "appearance": expected.get("appearance", "")}.items()):
                    raise ValueError(f"Incomplete publication element '{expected['name']}' was edited. Review it before resuming.")
            for kind, target_spec in expected_target_specs:
                target_id = self._id(identity, f"scene:{spec['key']}:target:{kind}:{target_spec.get('key', kind)}")
                if not repo.path(story_id, scene_id, target_id).is_file():
                    operation_key = f"target:{spec['key']}:{kind}:{target_spec.get('key', kind)}"
                    step = receipt.get("file_operations", {}).get(operation_key) or {}
                    if step.get("status") == "complete" or receipt.get("operations", {}).get(scene_id, {}).get("status") == "complete":
                        raise ValueError(f"Acknowledged publication target '{target_spec.get('key', kind)}' was deleted. Preserve the partial story and complete it manually.")
                    continue
                target = repo.read(story_id, scene_id, target_id)
                if target.get("selected_id") or target.get("locked_id") or target.get("candidates") or target.get("layers"):
                    raise ValueError("Incomplete publication target contains image work. Review it before resuming.")
                expected = {"kind": kind, "title": target_spec.get("title", "Backdrop" if kind == "backdrop" else "Final assembly" if kind == "assembly" else target_spec.get("key", kind)),
                    "element_ids": [self._id(identity, f"scene:{spec['key']}:element:{key}") for key in target_spec.get("members", [])],
                    **{key: target_spec[key] for key in ("narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio") if key in target_spec}}
                if any(target.get(key) != value for key, value in expected.items()):
                    raise ValueError(f"Incomplete publication target '{target_spec.get('key', kind)}' was edited. Review it before resuming.")
                operation_key = f"target:{spec['key']}:{kind}:{target_spec.get('key', kind)}"
                step = receipt.get("file_operations", {}).get(operation_key)
                if (step and step.get("status") == "complete"
                        and self._repo_file_digest(repo.path(story_id, scene_id, target_id)) != step.get("post_digest")):
                    raise ValueError(f"Incomplete publication target '{target_spec.get('key', kind)}' changed after its write was acknowledged. Review it before resuming.")

    def _id(self, digest, key): return uuid5(NAMESPACE_URL, f"zet:storyboard:{self.app.universe_id}:{digest}:{key}").hex

    @staticmethod
    def _record_digest(value):
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def _repo_file_digest(self, path):
        if not path.is_file():
            return None
        try:
            return self._record_digest(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("An interrupted Narrative write is unreadable. Preserve the publication and resolve it before continuing.") from exc

    def _journaled_repo_write(self, receipt, key, story_id, scene_id, target_id, value):
        repo = self.repository
        path = repo.path(story_id, scene_id, target_id)
        operations = receipt.setdefault("file_operations", {})
        step = operations.get(key)
        desired = self._record_digest(serialize_library_document(value, repo.library_root))
        actual = self._repo_file_digest(path)
        if step:
            if step.get("status") == "complete":
                return
            if step.get("post_digest") != desired:
                raise ValueError("A journaled Narrative write has different frozen content. Preserve the receipt and review the partial story.")
            if actual == desired:
                step["status"] = "complete"
                self._write_receipt(receipt)
                return
            if actual != step.get("pre_digest"):
                raise ValueError("A Narrative record changed during publication recovery. Review the partial story before continuing.")
        else:
            step = {"status": "applying", "pre_digest": actual, "post_digest": desired}
            operations[key] = step
            self._write_receipt(receipt)
            if actual == desired:
                step["status"] = "complete"
                self._write_receipt(receipt)
                return
        repo.write(value, story_id, scene_id, target_id)
        if self._repo_file_digest(path) != desired:
            raise ValueError("A Narrative write did not match its saved post-state. Preserve the receipt and review the partial story.")
        step["status"] = "complete"
        self._write_receipt(receipt)

    def _ack_existing_repo_file(self, receipt, key, path):
        step = receipt.get("file_operations", {}).get(key)
        if not step or step.get("status") == "complete":
            return
        if self._repo_file_digest(path) != step.get("post_digest"):
            raise ValueError("A Narrative record changed before its write acknowledgement. Review the partial story before continuing.")
        step["status"] = "complete"
        self._write_receipt(receipt)

    def _path(self, identity): return self.root / identity / "receipt.json"
    def _receipt(self, identity):
        path = self._path(identity)
        if not path.is_file(): return None
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("The saved storyboard import receipt cannot be read. Preserve it and resolve the import record before retrying.") from exc
        if (not isinstance(receipt, dict) or receipt.get("identity", receipt.get("digest")) != identity
                or not isinstance(receipt.get("story_id"), str)
                or receipt.get("status") not in {"building", "complete", "kept_partial"}
                or not isinstance(receipt.get("scene_ids"), list)
                or not isinstance(receipt.get("operations", {}), dict)
                or not isinstance(receipt.get("file_operations", {}), dict)
                or any(not isinstance(key, str) or not isinstance(step, dict)
                       or step.get("status") not in {"applying", "complete"}
                       or not isinstance(step.get("post_digest"), str) or len(step["post_digest"]) != 64
                       for key, step in receipt.get("file_operations", {}).items())):
            raise ValueError("The saved storyboard import receipt is invalid. Preserve it and resolve the import record before retrying.")
        return receipt
    def _write_receipt(self, receipt): write_json_atomic(self._path(receipt.get("identity", receipt["digest"])), receipt)
