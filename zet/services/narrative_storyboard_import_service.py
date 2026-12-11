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
            if not repo.path(story_id).exists():
                story = asdict(NarrativeStory(data["title"], id=story_id, brief=data.get("brief", "")))
                repo.write(story, story_id)
            else:
                story = repo.read(story_id)
                if was_building and (story.get("title") != data["title"] or story.get("brief", "") != data.get("brief", "")):
                    raise ValueError("Incomplete imported story was edited. Review it in Zet before retrying.")
            if receipt.get("status") == "building":
                self._preflight_building(repo, story, story_id, data, preview["identity"])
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
                    repo.write(scene, story_id, scene_id)
                else:
                    scene = repo.read(story_id, scene_id)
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
                repo.write(scene, story_id, scene_id)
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
                        repo.write(target, story_id, scene_id, target_id)
                    target_ids.append(target_id)
                scene = repo.read(story_id, scene_id)
                scene["target_ids"] = list(dict.fromkeys([*scene["target_ids"], *target_ids]))
                unassigned = [f"Choose an Inventory reference for {e['name']}." for e in spec["elements"]]
                scene["migration"] = {**scene.get("migration", {}), "kind": "storyboard_import", "review_issues": unassigned}
                repo.write(scene, story_id, scene_id)
                if scene_id not in story["scene_ids"]:
                    story["scene_ids"].append(scene_id)
                    story["revision"] = story.get("revision", 1) + 1
                    repo.write(story, story_id)
                if scene_id not in receipt["scene_ids"]:
                    receipt["scene_ids"].append(scene_id)
                final_scene = repo.read(story_id, scene_id)
                scene_fingerprint = hashlib.sha256(json.dumps(final_scene, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                receipt["operations"][scene_id] = {"status": "complete", "source_key": spec["key"], "post_digest": scene_fingerprint}
                self._write_receipt(receipt)
            receipt["status"] = "complete"
            self._write_receipt(receipt)
            return {"story_id": story_id, "created": True}

    def _preflight_building(self, repo, story, story_id, data, identity):
        expected_scenes = {self._id(identity, f"scene:{scene['key']}") for scene in data["scenes"]}
        if set(story.get("scene_ids", [])) - expected_scenes:
            raise ValueError("Incomplete publication contains an unowned scene. Open it in Zet and keep the partial story.")
        for spec in data["scenes"]:
            scene_id = self._id(identity, f"scene:{spec['key']}")
            if not repo.path(story_id, scene_id).is_file():
                continue
            scene = repo.read(story_id, scene_id)
            expected_element_ids = {self._id(identity, f"scene:{spec['key']}:element:{item['key']}") for item in spec["elements"]}
            expected_target_specs = [("backdrop", spec["backdrop"]), *[("subscene", group) for group in spec["groups"]], ("assembly", spec["assembly"])]
            expected_target_ids = {self._id(identity, f"scene:{spec['key']}:target:{kind}:{target.get('key', kind)}") for kind, target in expected_target_specs}
            if set(scene.get("target_ids", [])) - expected_target_ids or {item["id"] for item in scene.get("elements", [])} - expected_element_ids:
                raise ValueError(f"Incomplete publication scene '{spec['title']}' contains manual additions. Review it before resuming.")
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
                    continue
                target = repo.read(story_id, scene_id, target_id)
                if target.get("selected_id") or target.get("locked_id") or target.get("candidates") or target.get("layers"):
                    raise ValueError("Incomplete publication target contains image work. Review it before resuming.")
                expected = {"kind": kind, "title": target_spec.get("title", "Backdrop" if kind == "backdrop" else "Final assembly" if kind == "assembly" else target_spec.get("key", kind)),
                    "element_ids": [self._id(identity, f"scene:{spec['key']}:element:{key}") for key in target_spec.get("members", [])],
                    **{key: target_spec[key] for key in ("narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio") if key in target_spec}}
                if any(target.get(key) != value for key, value in expected.items()):
                    raise ValueError(f"Incomplete publication target '{target_spec.get('key', kind)}' was edited. Review it before resuming.")

    def _id(self, digest, key): return uuid5(NAMESPACE_URL, f"zet:storyboard:{self.app.universe_id}:{digest}:{key}").hex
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
                or not isinstance(receipt.get("scene_ids"), list)):
            raise ValueError("The saved storyboard import receipt is invalid. Preserve it and resolve the import record before retrying.")
        return receipt
    def _write_receipt(self, receipt): write_json_atomic(self._path(receipt.get("identity", receipt["digest"])), receipt)
