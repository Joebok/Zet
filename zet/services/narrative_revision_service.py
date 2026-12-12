"""Bounded, explicitly reviewed authoring changes for existing Narrative stories."""
from copy import deepcopy
import hashlib
import json
from uuid import uuid4

from zet.repositories.narrative_revision_repository import NarrativeRevisionRepository


FIELDS = {
    "story": {"title", "brief"},
    "scene": {"title", "intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant"},
    "target": {"title", "narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio"},
    "element": {"name", "kind", "appearance", "reference_role"},
}


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class NarrativeRevisionService:
    def __init__(self, app):
        self.app = app
        self.scene = app.narrative_scene_service
        self.repository = self.scene.repository
        self.store = NarrativeRevisionRepository(app.config.base_library_path)

    def _check(self, story_id):
        self.repository.read(story_id)
        active = self.store.read_active(story_id)
        if active:
            raise ValueError("A Narrative revision is applying or needs recovery. Resume or keep its applied work before editing.")

    def create(self, story_id, data):
        if not isinstance(data, dict) or set(data) != {"universe_id", "scope", "scene_id", "target_id", "direction"}:
            raise ValueError("Provide the universe, scope, optional scene/target, and revision direction.")
        if data["universe_id"] != self.app.universe_id:
            raise ValueError("Revision belongs to another universe.")
        scope = data["scope"]
        if scope not in {"story", "scene", "target"}:
            raise ValueError("Choose story, scene, or target scope.")
        direction = data["direction"]
        if not isinstance(direction, str) or not direction.strip() or len(direction.encode()) > 8192:
            raise ValueError("Direction must contain up to 8 KiB of text.")
        with self.repository.lock(), self.store.lock():
            self._check(story_id)
            story = self.repository.read(story_id)
            scene_id, target_id = data["scene_id"], data["target_id"]
            basis = {"story": {k: story.get(k) for k in ("title", "brief", "scene_ids", "revision")}}
            if scope != "story":
                if scene_id not in story["scene_ids"]:
                    raise ValueError("Choose a scene in this story.")
                scene = self.repository.read(story_id, scene_id)
                basis["scene"] = {k: scene.get(k) for k in ("title", "intent", "elements", "target_ids", "setting", "camera", "perspective", "lighting", "style")}
            if scope == "target":
                if target_id not in scene["target_ids"]:
                    raise ValueError("Choose a target in this scene.")
                target = self.repository.read(story_id, scene_id, target_id)
                basis["target"] = {k: target.get(k) for k in FIELDS["target"] if k in target}
            revision_id = uuid4().hex
            value = {"version": 1, "id": revision_id, "story_id": story_id, "universe_id": self.app.universe_id,
                     "scope": scope, "scene_id": scene_id, "target_id": target_id, "direction": direction,
                     "basis": basis, "status": "review", "revision": 1, "proposal": None}
            self.store.write(value)
            return value

    def propose(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "operations"} or not isinstance(data["operations"], list) or not 1 <= len(data["operations"]) <= 32:
            raise ValueError("Provide 1 to 32 bounded revision operations.")
        with self.repository.lock(), self.store.lock():
            self._check(story_id)
            session = self.store.read(story_id, revision_id)
            if data["revision"] != session["revision"] or session["status"] not in {"review", "draft"}:
                raise ValueError("Revision changed; refresh before proposing changes.")
            operations = []
            destinations = set()
            for index, op in enumerate(data["operations"]):
                if not isinstance(op, dict) or set(op) != {"kind", "record_id", "fields", "group"} or op["kind"] not in FIELDS:
                    raise ValueError("Revision operation is outside its supported authority.")
                if not isinstance(op["record_id"], str) or not isinstance(op["group"], str) or not op["group"].strip() or len(op["group"]) > 80:
                    raise ValueError("Revision record identity or review group is invalid.")
                if session["scope"] == "story" and op["kind"] != "story":
                    raise ValueError("Operation is outside the captured story scope.")
                if session["scope"] == "scene" and op["kind"] not in {"scene", "element"}:
                    raise ValueError("Operation is outside the captured scene scope.")
                if session["scope"] == "target" and op["kind"] not in {"target", "element"}:
                    raise ValueError("Operation is outside the captured target scope.")
                if not isinstance(op["fields"], dict) or not op["fields"] or set(op["fields"]) - FIELDS[op["kind"]]:
                    raise ValueError("Revision operation contains unsupported fields.")
                if op["kind"] == "story":
                    record = self.repository.read(story_id)
                elif op["kind"] == "scene":
                    if op["record_id"] != session["scene_id"]: raise ValueError("Operation is outside the captured scene.")
                    record = self.repository.read(story_id, op["record_id"])
                elif op["kind"] == "target":
                    if op["record_id"] != session["target_id"]: raise ValueError("Operation is outside the captured target.")
                    record = self.repository.read(story_id, session["scene_id"], op["record_id"])
                else:
                    record = self.repository.read(story_id, session["scene_id"])
                    element = next((x for x in record["elements"] if x["id"] == op["record_id"]), None)
                    if not element: raise ValueError("Element is outside the captured scene.")
                    if session["scope"] == "target":
                        target = self.repository.read(story_id, session["scene_id"], session["target_id"])
                        if element["id"] not in target["element_ids"]:
                            raise ValueError("Element is not assigned to the captured target.")
                    record = element
                self._validate_fields(op["kind"], record, op["fields"], story_id, session["scene_id"])
                old = {k: deepcopy(record.get(k)) for k in op["fields"]}
                for field in op["fields"]:
                    destination = (op["kind"], op["record_id"], field)
                    if destination in destinations:
                        raise ValueError("A reviewed field can be changed by only one operation.")
                    destinations.add(destination)
                if any(not isinstance(v, (str, bool, dict)) for v in op["fields"].values()):
                    raise ValueError("Revision values must be bounded text, flags, or maps.")
                if len(json.dumps(op["fields"], ensure_ascii=False).encode()) > 8192:
                    raise ValueError("Revision field values exceed 8 KiB.")
                operations.append({**op, "id": f"op-{index}", "old": old, "new": deepcopy(op["fields"]), "choice": "pending"})
            session.update(status="review", proposal=operations, revision=session["revision"] + 1)
            self.store.write(session)
            return session

    def preview(self, story_id, revision_id, data):
        session = self.store.read(story_id, revision_id)
        if not session.get("proposal") or data.get("revision") != session["revision"]:
            raise ValueError("Refresh the current revision proposal.")
        choices = data.get("choices")
        groups = {x["group"] for x in session["proposal"]}
        if not isinstance(choices, dict) or set(choices) != groups or any(v not in {"accept", "reject"} for v in choices.values()):
            raise ValueError("Choose accept or reject for each dependent review group.")
        selected, conflicts = [], []
        with self.repository.lock():
            for op in session["proposal"]:
                if choices[op["group"]] == "reject": continue
                if op["kind"] == "story": current = self.repository.read(story_id)
                elif op["kind"] == "scene": current = self.repository.read(story_id, op["record_id"])
                elif op["kind"] == "target": current = self.repository.read(story_id, session["scene_id"], op["record_id"])
                else: current = next(x for x in self.repository.read(story_id, session["scene_id"])["elements"] if x["id"] == op["record_id"])
                changed = [k for k,v in op["old"].items() if current.get(k) != v and current.get(k) != op["new"].get(k)]
                if changed: conflicts.extend(changed)
                selected.append({**op, "choice": choices[op["group"]]})
        return {"operations": selected, "conflicts": sorted(set(conflicts)), "digest": digest(selected)}

    def _validate_fields(self, kind, record, fields, story_id, scene_id):
        candidate = deepcopy(record)
        candidate.update(fields)
        if kind == "story":
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("A story title is required.")
        elif kind == "scene":
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("A scene title is required.")
            if "canvas" in fields:
                from zet.services.narrative_canvas_service import canvas_dimensions
                canvas_dimensions(candidate["canvas"])
        elif kind == "target":
            parent = self.repository.read(story_id, scene_id)
            self.scene._validate_target(candidate, parent)
        elif kind == "element":
            if (not isinstance(candidate.get("name"), str) or not candidate["name"].strip()
                    or candidate.get("kind") not in {"subject", "prop", "environment"}):
                raise ValueError("An element needs a name and supported Narrative type.")

    def apply(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "digest", "choices"}:
            raise ValueError("Confirm the current revision, review digest, and choices.")
        with self.repository.lock(), self.store.lock():
            session = self.store.read(story_id, revision_id)
            if data["revision"] != session["revision"]: raise ValueError("Revision changed; refresh review.")
            receipt = self.store.read_apply(story_id, revision_id)
            if receipt and receipt["status"] == "complete": return receipt
            preview = self.preview(story_id, revision_id, {"revision": data["revision"], "choices": data["choices"]})
            if preview["conflicts"]: raise ValueError("Reviewed fields changed: " + ", ".join(preview["conflicts"]))
            if receipt:
                if receipt.get("digest") != data["digest"] or receipt.get("choices") != data["choices"]:
                    raise ValueError("Recovery must use the original accepted revision and choices.")
            elif preview["digest"] != data["digest"]:
                raise ValueError("Review changed; preview again.")
            receipt = receipt or {"story_id": story_id, "revision_id": revision_id, "status": "applying", "operations": preview["operations"], "digest": data["digest"], "choices": data["choices"]}
            self.store.write_apply(receipt)
            self.store.write_active(story_id, revision_id)
            try:
                with self.repository.revision_write(story_id, revision_id):
                    for op in receipt["operations"]:
                        if op["choice"] != "accept" or op.get("status") == "complete": continue
                        if op["kind"] == "story": record = self.repository.read(story_id); path = (story_id, "", "")
                        elif op["kind"] == "scene": record = self.repository.read(story_id, session["scene_id"]); path = (story_id, session["scene_id"], "")
                        elif op["kind"] == "target": record = self.repository.read(story_id, session["scene_id"], op["record_id"]); path = (story_id, session["scene_id"], op["record_id"])
                        else:
                            record = self.repository.read(story_id, session["scene_id"]); element = next(x for x in record["elements"] if x["id"] == op["record_id"]); path = (story_id, session["scene_id"], "")
                        target = element if op["kind"] == "element" else record
                        if any(target.get(k) != v and target.get(k) != op["new"].get(k) for k,v in op["old"].items()): raise ValueError("Apply stopped at a changed field; preserve this revision for recovery.")
                        if all(target.get(k) == v for k,v in op["new"].items()):
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        target.update(op["new"])
                        if op["kind"] == "story": record["revision"] = record.get("revision", 1) + 1
                        self.repository.write(record, *path)
                        op["status"] = "complete"
                        self.store.write_apply(receipt)
                receipt["status"] = "complete"
                self.store.write_apply(receipt)
                session["status"] = "complete"; self.store.write(session)
                self.store.clear_active(story_id, revision_id)
                return receipt
            except Exception:
                receipt["status"] = "recovery_required"; self.store.write_apply(receipt)
                raise

    def status(self, story_id, revision_id):
        session = self.store.read(story_id, revision_id)
        return {"session": session, "apply": self.store.read_apply(story_id, revision_id),
                "active": self.store.read_active(story_id)}

    def keep_applied(self, story_id, revision_id):
        with self.repository.lock(), self.store.lock():
            receipt = self.store.read_apply(story_id, revision_id)
            if not receipt or receipt.get("status") == "complete":
                raise ValueError("There is no incomplete revision to keep.")
            for op in receipt["operations"]:
                if op["choice"] != "accept" or op.get("status") == "complete": continue
                if op["kind"] == "story": current = self.repository.read(story_id)
                elif op["kind"] == "scene": current = self.repository.read(story_id, self.store.read(story_id, revision_id)["scene_id"])
                elif op["kind"] == "target": current = self.repository.read(story_id, self.store.read(story_id, revision_id)["scene_id"], op["record_id"])
                else: current = next(x for x in self.repository.read(story_id, self.store.read(story_id, revision_id)["scene_id"])["elements"] if x["id"] == op["record_id"])
                if any(current.get(k) != v for k,v in op["old"].items()) and any(current.get(k) != v for k,v in op["new"].items()):
                    raise ValueError("Keep applied work only after resolving changed fields and restoring a valid story.")
            receipt["status"] = "kept_partial"
            self.store.write_apply(receipt)
            session = self.store.read(story_id, revision_id); session["status"] = "kept_partial"; self.store.write(session)
            self.store.clear_active(story_id, revision_id)
            return receipt
