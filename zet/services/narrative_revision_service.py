"""Bounded, explicitly reviewed authoring changes for existing Narrative stories."""
from copy import deepcopy
import hashlib
import json
from uuid import uuid4
from datetime import datetime, timezone
from uuid import uuid5, NAMESPACE_URL
import re

from zet.repositories.narrative_revision_repository import NarrativeRevisionRepository


FIELDS = {
    "story": {"title", "brief"},
    "scene": {"title", "intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant"},
    "target": {"title", "narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio", "element_ids", "element_keys"},
    # Study and image bindings are reviewed through their owning source flows.
    "element": {"name", "kind", "appearance", "asset_id", "reference_key", "reference_role", "study_id"},
    "create_scene": {"title", "intent", "setting", "camera", "perspective", "lighting", "style", "canvas",
                     "use_universe_style", "universe_style_variant", "after_scene_id"},
    "create_element": {"name", "kind", "appearance", "asset_id", "reference_key", "reference_role", "study_id"},
    "create_subscene": {"title", "narrative", "staging", "physical_context", "framing",
                        "use_transparent_background", "universe_style_variant", "visual_overrides",
                        "aspect_ratio", "element_ids", "element_keys"},
    "create_fact": {"key", "subjects", "status", "text", "anchor", "audience", "visible"},
}


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


class NarrativeRevisionConflict(ValueError):
    def __init__(self, message, conflicts=(), recovery_id=None):
        super().__init__(message)
        self.conflicts = sorted(set(conflicts))
        self.recovery_id = recovery_id


class NarrativeRevisionService:
    def __init__(self, app):
        self.app = app
        self.scene = app.narrative_scene_service
        self.repository = self.scene.repository
        self.store = NarrativeRevisionRepository(app.config.base_library_path)

    def _check(self, story_id):
        self.repository.revision_read(story_id)
        active = self.store.read_active(story_id) or self.store.read_pending_apply(story_id)
        if active:
            raise NarrativeRevisionConflict("A Narrative revision is applying or needs recovery. Resume or keep its applied work before editing.", recovery_id=active["revision_id"])

    def _session(self, story_id, revision_id):
        session = self.store.read(story_id, revision_id)
        if session.get("universe_id") != self.app.universe_id:
            raise ValueError("Narrative revision belongs to another universe.")
        return session

    def _capture_basis(self, story_id, scope, scene_id, target_id):
        story = self.repository.revision_read(story_id)
        # Fence only the authoring needed by this scope. In particular, an edit
        # to another scene must not invalidate a focused scene or target review.
        basis = {"story": {k: story.get(k) for k in (("title", "brief", "scene_ids") if scope == "story" else ("title", "brief"))}}
        if scope == "story":
            basis["continuity_digest"] = digest(story.get("continuity") or {})
        if scope != "story":
            if scene_id not in story["scene_ids"]:
                raise ValueError("Choose a scene in this story.")
            scene = self.repository.revision_read(story_id, scene_id)
            basis["scene"] = {k: scene.get(k) for k in ("title", "intent", "elements", "target_ids", "setting", "camera", "perspective", "lighting", "style")}
        if scope == "target":
            if target_id not in scene["target_ids"]:
                raise ValueError("Choose a target in this scene.")
            target = self.repository.revision_read(story_id, scene_id, target_id)
            if target.get("kind") != "subscene":
                raise ValueError("Focused interaction revisions require a subscene target.")
            basis["target"] = {k: target.get(k) for k in FIELDS["target"] if k in target}
        studies = self._reviewed_study_context(story_id, scope, scene_id, target_id)
        if studies:
            basis["study_context_digest"] = digest(studies)
        return basis

    def _reviewed_study_context(self, story_id, scope, scene_id, target_id):
        if scope == "target":
            return []
        purpose = "story_discussion" if scope == "story" else "scene_planning"
        packet = self.app.narrative_continuity_service.snapshot(
            story_id, purpose, scene_id=scene_id or "", target_id=target_id or "")["context"]
        return [*packet.get("studies", []), *[row["study"] for row in packet.get("participants", []) if "study" in row]]

    def admission(self, story_id, revision_id, attempt_id):
        """Recheck durable attempt ownership immediately before proxy dispatch."""
        session = self._session(story_id, revision_id)
        pending = session.get("pending") or {}
        if (session.get("universe_id") != self.app.universe_id
                or session.get("status") != "running"
                or pending.get("attempt_id") != attempt_id):
            raise ValueError("Narrative revision attempt is no longer active.")
        return True

    def _authoring_context(self, story_id, session):
        story = self.repository.revision_read(story_id)
        context = {"story": {"id": story_id, "title": story.get("title", ""),
                              "brief": story.get("brief", "")}}
        if session["scope"] == "story":
            context["story"]["scenes"] = []
            for scene_id in story["scene_ids"]:
                scene = self.repository.revision_read(story_id, scene_id)
                context["story"]["scenes"].append({"id": scene_id, "title": scene.get("title", ""),
                    "intent": scene.get("intent", ""), "target_count": len(scene.get("target_ids", []))})
            continuity = self.app.narrative_continuity_service._continuity(story)
            context["story"]["continuity"] = {"participants": [{key: row.get(key) for key in ("id", "name", "interpretation")}
                for row in continuity["participants"]], "scenes": continuity["scenes"],
                "facts": continuity["facts"]}
        else:
            scene = self.repository.revision_read(story_id, session["scene_id"])
            context["scene"] = {key: scene.get(key) for key in
                ("id", "title", "intent", "setting", "camera", "perspective", "lighting", "style", "canvas")}
            context["scene"]["elements"] = [{key: element.get(key) for key in ("id", "name", "kind", "appearance")}
                for element in scene.get("elements", [])]
            context["scene"]["targets"] = []
            for target_id in scene.get("target_ids", []):
                target = self.repository.revision_read(story_id, session["scene_id"], target_id)
                context["scene"]["targets"].append({"id": target_id, "title": target.get("title", ""),
                    "kind": target.get("kind", ""), "element_ids": target.get("element_ids", [])})
            if session["scope"] == "target":
                target = self.repository.revision_read(story_id, session["scene_id"], session["target_id"])
                context["target"] = {key: target.get(key) for key in FIELDS["target"] | {"id", "kind", "element_ids"}
                    if key in target}
        studies = self._reviewed_study_context(story_id, session["scope"], session.get("scene_id"), session.get("target_id"))
        if studies:
            context["accepted_studies"] = studies
        return context

    @staticmethod
    def _revision_scene_id(story_id, revision_id, local_key):
        return uuid5(NAMESPACE_URL, f"zet:narrative-revision:{story_id}:{revision_id}:{local_key}").hex

    @staticmethod
    def _revision_record_id(story_id, revision_id, kind, local_key):
        return uuid5(NAMESPACE_URL, f"zet:narrative-revision:{story_id}:{revision_id}:{kind}:{local_key}").hex

    def _resolved_subscene_fields(self, story_id, revision_id, fields, base_element_ids=None):
        resolved = deepcopy(fields)
        keys = resolved.pop("element_keys", [])
        element_ids = resolved.get("element_ids", base_element_ids or [])
        resolved["element_ids"] = list(dict.fromkeys([*element_ids, *(
            self._revision_record_id(story_id, revision_id, "create_element", key) for key in keys)]))
        return resolved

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
        with self.store.lock(), self.repository.lock():
            self._check(story_id)
            scene_id, target_id = data["scene_id"], data["target_id"]
            basis = self._capture_basis(story_id, scope, scene_id, target_id)
            revision_id = uuid4().hex
            value = {"version": 1, "id": revision_id, "story_id": story_id, "universe_id": self.app.universe_id,
                     "scope": scope, "scene_id": scene_id, "target_id": target_id, "direction": direction,
                     "basis": basis, "status": "draft", "revision": 1, "proposal": None, "pending": None,
                     "created_at": datetime.now(timezone.utc).isoformat()}
            self.store.write(value)
            return value

    def generate(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) - {"revision", "model", "answer"}:
            raise ValueError("Revision request contains unsupported fields.")
        with self.store.lock(), self.repository.lock():
            self._check(story_id)
            session = self._session(story_id, revision_id)
            if data.get("revision") != session["revision"] or session["status"] not in {"draft", "questions", "failed"}:
                raise NarrativeRevisionConflict("Revision changed or is already active. Refresh before requesting a proposal.")
            answer = data.get("answer", "")
            if not isinstance(answer, str) or len(answer.encode()) > 8192:
                raise ValueError("Answer must contain up to 8 KiB of text.")
            if self._capture_basis(story_id, session["scope"], session["scene_id"], session["target_id"]) != session["basis"]:
                raise NarrativeRevisionConflict("Captured Narrative fields changed. Start a fresh revision and review the current values.", conflicts=["captured_basis"])
            model = data.get("model") or __import__("zet.services.llm_role_service", fromlist=["resolve_role_model"]).resolve_role_model(self.app.config, "narrative_revision")
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(model, required=["text"])
            from zet.services.llm_skill_service import prepare_instructions
            attempt_id = uuid4().hex
            schema = {"type": "object", "properties": {
                "questions": {"type": "array", "maxItems": 3, "items": {"type": "string", "maxLength": 2048}},
                "operations": {"type": "array", "maxItems": 32, "items": {"type": "object", "properties": {
                    "kind": {"type": "string", "enum": ["story", "scene", "target", "element", "create_scene", "create_element", "create_subscene", "create_fact"]},
                    "record_id": {"type": "string", "maxLength": 64},
                    "fields": {"type": "object", "maxProperties": 12},
                    "group": {"type": "string", "maxLength": 80}},
                    "required": ["kind", "record_id", "fields", "group"], "additionalProperties": False}},
                "additionalProperties": False}, "required": ["questions", "operations"], "additionalProperties": False}
            scope = self._authoring_context(story_id, session)
            prompt = json.dumps({"direction": session["direction"], "answer": answer,
                "scope": session["scope"], "captured": scope,
                "authority": "Return only reviewed field changes for captured records, or create_scene, create_element, create_subscene, or create_fact for requested additions. For each addition use a short local record_id; the service assigns persistent IDs. create_scene may use after_scene_id from captured story order. create_subscene element_ids must be captured IDs from this scene; element_keys may refer only to a create_element in this proposal. create_fact subjects/audience/anchor must use captured continuity IDs and scenes. Do not create or invent bindings. Group additions as one review group. Put questions in questions and then return no operations."}, ensure_ascii=False, separators=(",", ":"))
            context = {"task_profile": "narrative-revision-v1", "scope": session["scope"]}
            guidance = prepare_instructions("narrative_revision", model, "Prepare a scoped Narrative revision for review.", context, schema)
            request = {"version": 1, "attempt_id": attempt_id, "model": model, "role": "narrative_revision", "context": context,
                "prompt": prompt, "system": guidance["system"], "schema": schema, "llm_guidance": guidance["llm_guidance"],
                "options": {"num_ctx": 8192, "num_predict": 4096}, "base_revision": session["revision"]}
            if len(json.dumps(request, ensure_ascii=False).encode()) > 96 * 1024:
                raise ValueError("Captured revision request exceeds 96 KiB. Choose a narrower scope.")
            from zet.services.atomic_file_service import write_json_atomic
            path = self.store.folder(story_id, revision_id) / "attempts" / attempt_id
            path.mkdir(parents=True, exist_ok=True); write_json_atomic(path / "request.json", request)
            session["pending"] = {"attempt_id": attempt_id, "status": "RUNNING", "base_revision": session["revision"]}
            session["status"] = "running"; session["revision"] += 1
            self.store.write(session)
        from zet.services.ai_workflow_service import AIWorkflowService
        try:
            AIWorkflowService(self.app).submit(self.run_turn, [story_id, revision_id, attempt_id], service="narrative_revision",
                key="narrative_revision_" + attempt_id, owner={"story_id": story_id, "revision_id": revision_id, "attempt_id": attempt_id})
        except Exception as exc:
            self.fail(story_id, revision_id, attempt_id, exc)
            raise
        return self._session(story_id, revision_id)

    def retry(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision"}:
            raise ValueError("Confirm the current revision before retrying.")
        from zet.services.atomic_file_service import read_json, write_json_atomic
        with self.store.lock(), self.repository.lock():
            self._check(story_id)
            session = self._session(story_id, revision_id)
            if session.get("revision") != data["revision"] or session.get("status") != "failed":
                raise NarrativeRevisionConflict("Only the current failed attempt can be retried.")
            old_attempt = session.get("last_attempt")
            if not old_attempt:
                raise ValueError("No frozen request is available for retry.")
            old_path = self.store.folder(story_id, revision_id) / "attempts" / old_attempt / "request.json"
            frozen = read_json(old_path)
            attempt_id = uuid4().hex
            frozen["attempt_id"] = attempt_id
            frozen["base_revision"] = session["revision"]
            path = self.store.folder(story_id, revision_id) / "attempts" / attempt_id
            path.mkdir(parents=True, exist_ok=True)
            write_json_atomic(path / "request.json", frozen)
            session["pending"] = {"attempt_id": attempt_id, "status": "RUNNING", "base_revision": session["revision"]}
            session["status"] = "running"
            session["revision"] += 1
            self.store.write(session)
        from zet.services.ai_workflow_service import AIWorkflowService
        try:
            AIWorkflowService(self.app).submit(self.run_turn, [story_id, revision_id, attempt_id], service="narrative_revision",
                key="narrative_revision_" + attempt_id, owner={"story_id": story_id, "revision_id": revision_id, "attempt_id": attempt_id})
        except Exception as exc:
            self.fail(story_id, revision_id, attempt_id, exc)
            raise
        return self._session(story_id, revision_id)

    def cancel(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "attempt_id"}:
            raise ValueError("Confirm the active revision attempt before cancelling it.")
        with self.store.lock(), self.repository.lock():
            session = self._session(story_id, revision_id)
            pending = session.get("pending") or {}
            if (session.get("revision") != data["revision"] or session.get("status") != "running"
                    or pending.get("attempt_id") != data["attempt_id"]):
                raise NarrativeRevisionConflict("Revision attempt changed; refresh before cancelling.")
            session["pending"] = None
            session["status"] = "cancelled"
            session["revision"] += 1
            self.store.write(session)
        from zet.services.ai_workflow_service import AIWorkflowService
        AIWorkflowService(self.app).cancel_matching(lambda record: record.get("service") == "narrative_revision"
            and record.get("owner", {}).get("story_id") == story_id
            and record.get("owner", {}).get("revision_id") == revision_id
            and record.get("owner", {}).get("attempt_id") == data["attempt_id"], reason="Narrative revision was cancelled.")
        return self._session(story_id, revision_id)

    def run_turn(self, story_id, revision_id, attempt_id):
        from zet.services.atomic_file_service import read_json, write_json_atomic
        path = self.store.folder(story_id, revision_id) / "attempts" / attempt_id
        request = read_json(path / "request.json")
        session = self._session(story_id, revision_id)
        if (session.get("pending") or {}).get("attempt_id") != attempt_id or session["status"] != "running":
            return
        result, _ = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(request["model"], request["system"], request["prompt"], request["schema"],
            role=request["role"], render_context=request["context"], prepared_guidance=request["llm_guidance"],
            owner={"story_id": story_id, "revision_id": revision_id, "attempt_id": attempt_id}, task_type="narrative_revision", options=request["options"])
        if not isinstance(result, dict) or set(result) != {"questions", "operations"} or not isinstance(result["questions"], list) or not isinstance(result["operations"], list):
            raise ValueError("Narrative revision response has an invalid shape.")
        if (len(result["questions"]) > 3 or any(not isinstance(question, str) or len(question) > 2048 for question in result["questions"])
                or len(result["operations"]) > 32 or not (result["questions"] or result["operations"])):
            raise ValueError("Narrative revision response is empty or exceeds its question/operation bounds.")
        if result["questions"] and result["operations"]:
            raise ValueError("Answer revision questions before proposing changes.")
        if len(json.dumps(result, ensure_ascii=False).encode()) > 64 * 1024:
            raise ValueError("Narrative revision response exceeds 64 KiB.")
        write_json_atomic(path / "result.json", result)
        with self.store.lock(), self.repository.lock():
            session = self._session(story_id, revision_id)
            if (session.get("pending") or {}).get("attempt_id") != attempt_id:
                return
            session["status"] = "questions" if result["questions"] else "draft"
            session["questions"] = result["questions"]
            session["pending"] = None
            session["last_attempt"] = attempt_id
            session["revision"] += 1
            self.store.write(session)
        if result["operations"]:
            session = self._session(story_id, revision_id)
            self.propose(story_id, revision_id, {"revision": session["revision"], "operations": result["operations"]})

    def fail(self, story_id, revision_id, attempt_id, error):
        with self.store.lock():
            session = self._session(story_id, revision_id)
            pending = session.get("pending") or {}
            if (pending.get("attempt_id") != attempt_id
                    and not (session.get("last_attempt") == attempt_id and session.get("status") == "draft")):
                return
            session["pending"] = None; session["status"] = "failed"
            session["last_attempt"] = attempt_id
            session["error"] = str(error)[:1000]; session["revision"] += 1
            self.store.write(session)

    def propose(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "operations"} or not isinstance(data["operations"], list) or not 1 <= len(data["operations"]) <= 32:
            raise ValueError("Provide 1 to 32 bounded revision operations.")
        with self.store.lock(), self.repository.lock():
            self._check(story_id)
            session = self._session(story_id, revision_id)
            if data["revision"] != session["revision"] or session["status"] not in {"review", "draft"}:
                raise NarrativeRevisionConflict("Revision changed; refresh before proposing changes.")
            if self._capture_basis(story_id, session["scope"], session["scene_id"], session["target_id"]) != session["basis"]:
                raise NarrativeRevisionConflict("Captured Narrative context changed during generation. Start a fresh revision.", conflicts=["captured_basis"])
            operations = []
            destinations = set()
            for index, op in enumerate(data["operations"]):
                if not isinstance(op, dict) or set(op) != {"kind", "record_id", "fields", "group"} or op["kind"] not in FIELDS:
                    raise ValueError("Revision operation is outside its supported authority.")
                if not isinstance(op["record_id"], str) or len(op["record_id"]) > 64 or not isinstance(op["group"], str) or not op["group"].strip() or len(op["group"]) > 80:
                    raise ValueError("Revision record identity or review group is invalid.")
                if session["scope"] == "story" and op["kind"] not in {"story", "create_scene", "create_fact"}:
                    raise ValueError("Operation is outside the captured story scope.")
                if session["scope"] == "scene" and op["kind"] not in {"scene", "element", "create_element", "create_subscene"}:
                    raise ValueError("Operation is outside the captured scene scope.")
                if session["scope"] == "target" and op["kind"] not in {"target", "element", "create_element"}:
                    raise ValueError("Operation is outside the captured target scope.")
                if not isinstance(op["fields"], dict) or not op["fields"] or set(op["fields"]) - FIELDS[op["kind"]]:
                    raise ValueError("Revision operation contains unsupported fields.")
                if op["kind"] == "create_scene":
                    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", op["record_id"]):
                        raise ValueError("New scene key must be a short local identifier.")
                    if ("create_scene", op["record_id"]) in destinations:
                        raise ValueError("New scene keys must be unique.")
                    destinations.add(("create_scene", op["record_id"]))
                    record = None
                elif op["kind"] in {"create_element", "create_subscene", "create_fact"}:
                    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", op["record_id"]):
                        raise ValueError("New record key must be a short local identifier.")
                    if (op["kind"], op["record_id"]) in destinations:
                        raise ValueError("New record keys must be unique within their type.")
                    destinations.add((op["kind"], op["record_id"]))
                    record = None
                elif op["kind"] == "story":
                    record = self.repository.revision_read(story_id)
                elif op["kind"] == "scene":
                    if op["record_id"] != session["scene_id"]: raise ValueError("Operation is outside the captured scene.")
                    record = self.repository.revision_read(story_id, op["record_id"])
                elif op["kind"] == "target":
                    if op["record_id"] != session["target_id"]: raise ValueError("Operation is outside the captured target.")
                    record = self.repository.revision_read(story_id, session["scene_id"], op["record_id"])
                else:
                    record = self.repository.revision_read(story_id, session["scene_id"])
                    element = next((x for x in record["elements"] if x["id"] == op["record_id"]), None)
                    if not element: raise ValueError("Element is outside the captured scene.")
                    if session["scope"] == "target":
                        target = self.repository.revision_read(story_id, session["scene_id"], session["target_id"])
                        if element["id"] not in target["element_ids"]:
                            raise ValueError("Element is not assigned to the captured target.")
                    record = element
                self._validate_fields(op["kind"], record, op["fields"], story_id, session["scene_id"])
                source_basis = {}
                binding_fields = {"asset_id", "reference_key", "reference_role", "study_id"}
                if op["kind"] in {"element", "create_element"} and binding_fields.intersection(op["fields"]):
                    binding_values = deepcopy(record or {})
                    binding_values.update(op["fields"])
                    changed_binding = op["kind"] == "create_element" or any(
                        str(op["fields"].get(key) or "") != str((record or {}).get(key) or "")
                        for key in binding_fields.intersection(op["fields"]))
                    if changed_binding:
                        source_basis = self.scene.element_binding_basis(binding_values)
                old = ({k: None for k in op["fields"]} if op["kind"] in {"create_scene", "create_element", "create_subscene", "create_fact"}
                       else {k: deepcopy(record.get(k)) for k in op["fields"]})
                for field in op["fields"]:
                    destination = (op["kind"], op["record_id"], field)
                    if destination in destinations:
                        raise ValueError("A reviewed field can be changed by only one operation.")
                    destinations.add(destination)
                for key, value in op["fields"].items():
                    if ((op["kind"] == "create_subscene" and key in {"element_ids", "element_keys"})
                            or (op["kind"] == "create_fact" and key == "subjects")
                            or (op["kind"] == "target" and key in {"element_ids", "element_keys"})):
                        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
                            raise ValueError("Subscene element_ids must be captured IDs from this scene.")
                    elif not isinstance(value, (str, bool, dict)):
                        raise ValueError("Revision values must be bounded text, flags, or maps.")
                if len(json.dumps(op["fields"], ensure_ascii=False).encode()) > 8192:
                    raise ValueError("Revision field values exceed 8 KiB.")
                operations.append({**op, "id": f"op-{index}", "old": old, "new": deepcopy(op["fields"]),
                                   "choice": "pending", **({"source_basis": source_basis} if source_basis else {})})
            if len({op["group"] for op in operations}) > 8:
                raise ValueError("A revision can contain up to 8 review groups.")
            for created_kind in ("create_scene", "create_element", "create_subscene", "create_fact"):
                additions = [op for op in operations if op["kind"] == created_kind]
                if len(additions) > 1:
                    raise ValueError(f"Add one {created_kind.removeprefix('create_')} per revision.")
            created_element_keys = {op["record_id"] for op in operations if op["kind"] == "create_element"}
            for op in operations:
                if op["kind"] == "create_subscene" or "element_keys" in op["fields"]:
                    keys = op["fields"].get("element_keys", [])
                    if (not isinstance(keys, list) or any(not isinstance(key, str) for key in keys)
                            or len(keys) != len(set(keys)) or not set(keys) <= created_element_keys):
                        raise ValueError("Subscene element_keys must reference unique create_element operations in this proposal.")
            for op in operations:
                if (op["kind"] in {"create_scene", "create_element", "create_subscene", "create_fact"}
                        or "element_keys" in op["fields"]):
                    op["group"] = "New authoring"
            session.update(status="review", proposal=operations, revision=session["revision"] + 1)
            self.store.write(session)
            return session

    def preview(self, story_id, revision_id, data):
        session = self._session(story_id, revision_id)
        if not session.get("proposal") or data.get("revision") != session["revision"]:
            raise NarrativeRevisionConflict("Refresh the current revision proposal.")
        choices = data.get("choices")
        groups = {x["group"] for x in session["proposal"]}
        if not isinstance(choices, dict) or set(choices) != groups or any(v not in {"accept", "reject"} for v in choices.values()):
            raise ValueError("Choose accept or reject for each dependent review group.")
        selected, conflicts = [], []
        with self.repository.lock():
            for op in session["proposal"]:
                if choices[op["group"]] == "reject": continue
                if op["kind"] == "create_scene":
                    current = self.repository.revision_read(story_id)
                    scene_id = self._revision_scene_id(story_id, revision_id, op["record_id"])
                    original = session["basis"]["story"]["scene_ids"]
                    expected = list(original)
                    after = op["new"].get("after_scene_id", "")
                    insert_at = expected.index(after) + 1 if after else len(expected)
                    expected.insert(insert_at, scene_id)
                    if current["scene_ids"] not in (original, expected):
                        conflicts.append("scene_ids")
                    scene_path = self.repository.path(story_id, scene_id)
                    if scene_id in current["scene_ids"] and not scene_path.is_file():
                        conflicts.append("new_scene_file")
                    if scene_path.is_file():
                        created = self.repository.revision_read(story_id, scene_id)
                        if (created.get("id") != scene_id or created.get("elements") or created.get("target_ids")
                                or any(created.get(key) != value for key, value in op["new"].items() if key != "after_scene_id")):
                            conflicts.append("new_scene_fields")
                    elif current["scene_ids"] != original:
                        conflicts.append("new_scene_file")
                    selected.append({**op, "choice": choices[op["group"]], "scene_id": scene_id})
                    continue
                elif op["kind"] in {"create_element", "create_subscene"}:
                    parent = self.repository.revision_read(story_id, session["scene_id"])
                    record_id = self._revision_record_id(story_id, revision_id, op["kind"], op["record_id"])
                    if op["kind"] == "create_element":
                        existing = next((item for item in parent["elements"] if item["id"] == record_id), None)
                        if existing and any(existing.get(key) != value for key, value in op["new"].items()):
                            conflicts.append("new_element_fields")
                        if op.get("source_basis"):
                            try:
                                current_sources = self.scene.element_binding_basis(op["new"])
                            except (ValueError, FileNotFoundError, KeyError):
                                current_sources = None
                            if current_sources != op["source_basis"]:
                                conflicts.append("source_binding")
                        selected.append({**op, "choice": choices[op["group"]], "new_id": record_id})
                    else:
                        target_path = self.repository.path(story_id, session["scene_id"], record_id)
                        member = record_id in parent["target_ids"]
                        if member and not target_path.is_file():
                            conflicts.append("new_subscene_record")
                        if target_path.is_file():
                            target = self.repository.revision_read(story_id, session["scene_id"], record_id)
                            expected_fields = self._resolved_subscene_fields(story_id, revision_id, op["new"])
                            if (target.get("id") != record_id or target.get("kind") != "subscene"
                                    or target.get("candidates") or any(target.get(key) != value for key, value in expected_fields.items())):
                                conflicts.append("new_subscene_fields")
                        selected.append({**op, "choice": choices[op["group"]], "new_id": record_id})
                    continue
                elif op["kind"] == "create_fact":
                    story = self.repository.revision_read(story_id)
                    continuity = self.app.narrative_continuity_service._continuity(story)
                    record_id = self._revision_record_id(story_id, revision_id, "create_fact", op["record_id"])
                    existing = next((row for row in continuity["facts"] if row["id"] == record_id), None)
                    if existing and any(existing.get(key) != value for key, value in op["new"].items()):
                        conflicts.append("continuity_fact")
                    if not existing:
                        candidate = deepcopy(continuity)
                        candidate["facts"].append({"id": record_id, **op["new"]})
                        self.app.narrative_continuity_service._validate(story, candidate)
                    selected.append({**op, "choice": choices[op["group"]], "new_id": record_id})
                    continue
                elif op["kind"] == "story": current = self.repository.revision_read(story_id)
                elif op["kind"] == "scene": current = self.repository.revision_read(story_id, op["record_id"])
                elif op["kind"] == "target": current = self.repository.revision_read(story_id, session["scene_id"], op["record_id"])
                else: current = next(x for x in self.repository.revision_read(story_id, session["scene_id"])["elements"] if x["id"] == op["record_id"])
                if op["kind"] == "element" and op.get("source_basis"):
                    try:
                        current_sources = self.scene.element_binding_basis({**current, **op["new"]})
                    except (ValueError, FileNotFoundError, KeyError):
                        current_sources = None
                    if current_sources != op["source_basis"]:
                        conflicts.append("source_binding")
                resolved_new = op["new"]
                if op["kind"] == "target" and "element_keys" in op["new"]:
                    resolved_new = self._resolved_subscene_fields(story_id, revision_id, op["new"], current.get("element_ids", []))
                    parent = self.repository.revision_read(story_id, session["scene_id"])
                    virtual_parent = deepcopy(parent)
                    for creation in session["proposal"]:
                        if creation["kind"] == "create_element" and creation["record_id"] in op["new"]["element_keys"]:
                            virtual_parent["elements"].append(self.scene.new_element_record(
                                creation["new"], self._revision_record_id(story_id, revision_id, "create_element", creation["record_id"])))
                    candidate = deepcopy(current)
                    candidate.update(resolved_new)
                    self.scene._validate_target(candidate, virtual_parent)
                changed = [k for k,v in op["old"].items() if current.get(k) != v and current.get(k) != resolved_new.get(k)]
                if changed: conflicts.extend(changed)
                selected.append({**op, "choice": choices[op["group"]],
                                 **({"resolved_new": resolved_new} if resolved_new is not op["new"] else {})})
        selected.sort(key=lambda op: {"create_scene": 0, "create_fact": 1, "create_element": 0, "create_subscene": 1}.get(op["kind"], 2))
        return {"operations": selected, "conflicts": sorted(set(conflicts)), "digest": digest(selected),
                "effects": self._preview_effects(story_id, session, selected)}

    def _preview_effects(self, story_id, session, operations):
        """Project only authored target consumers; never scan candidates or images."""
        affected = {}

        def mark(target_id, title, reason):
            row = affected.setdefault(target_id, {"target_id": target_id, "title": title, "reasons": []})
            if reason not in row["reasons"]:
                row["reasons"].append(reason)

        continuity_scenes = set()
        binding_changes = []
        if session["scope"] == "story":
            story = self.repository.revision_read(story_id)
            for op in operations:
                if op["kind"] == "create_fact" and op["new"].get("status") == "accepted" and op["new"].get("visible"):
                    order = story["scene_ids"]
                    anchor = op["new"].get("anchor", "start")
                    cutoff = -1 if anchor == "start" else order.index(anchor) if anchor in order else len(order)
                    continuity_scenes.update(order[cutoff:])
        else:
            scene_id = session["scene_id"]
            scene = self.repository.revision_read(story_id, scene_id)
            visual_fields = {"setting", "camera", "perspective", "lighting", "style", "use_universe_style", "universe_style_variant"}
            for op in operations:
                if op["kind"] == "target":
                    raw = self.repository.revision_projection(story_id, scene_id, op["record_id"])
                    mark(op["record_id"], raw.get("title", op["record_id"]), "Interaction authoring changed")
                elif op["kind"] == "create_subscene":
                    mark(op["new_id"], op["new"].get("title", "New interaction"), "New interaction needs prompt review")
                elif op["kind"] == "scene" and visual_fields.intersection(op["new"]):
                    changed = visual_fields.intersection(op["new"])
                    for target_id in scene.get("target_ids", []):
                        raw = self.repository.revision_projection(story_id, scene_id, target_id)
                        overrides = raw.get("visual_overrides", {})
                        if changed - set(overrides):
                            mark(target_id, raw.get("title", target_id), "Shared visual context changed")
                elif op["kind"] == "element" and "appearance" in op["new"]:
                    for target_id in scene.get("target_ids", []):
                        raw = self.repository.revision_projection(story_id, scene_id, target_id)
                        if op["record_id"] in raw.get("element_ids", []):
                            mark(target_id, raw.get("title", target_id), "Assigned element appearance changed")
                if op["kind"] in {"element", "create_element"} and {"asset_id", "reference_key", "reference_role", "study_id"}.intersection(op["new"]):
                    element_id = op.get("new_id") or op["record_id"]
                    binding_changes.append({"element_id": element_id,
                        "old": {key: op["old"].get(key) for key in ("asset_id", "reference_key", "reference_role", "study_id") if key in op["old"]},
                        "new": {key: op["new"].get(key) for key in ("asset_id", "reference_key", "reference_role", "study_id") if key in op["new"]}})
                    for target_id in scene.get("target_ids", []):
                        raw = self.repository.revision_projection(story_id, scene_id, target_id)
                        if (op["kind"] == "element" and element_id in raw.get("element_ids", [])):
                            mark(target_id, raw.get("title", target_id), "Assigned element source or study binding changed")
                        elif op["kind"] == "create_element":
                            assigned_to = {target_op.get("new_id") if target_op["kind"] == "create_subscene" else target_op["record_id"]
                                for target_op in operations if target_op["kind"] in {"target", "create_subscene"}
                                and op["record_id"] in target_op["new"].get("element_keys", [])}
                            if target_id in assigned_to:
                                mark(target_id, raw.get("title", target_id), "New assigned element has an explicit source or study")
                elif op["kind"] == "create_element":
                    for target_op in operations:
                        if target_op["kind"] == "target" and op["record_id"] in target_op["new"].get("element_keys", []):
                            raw = self.repository.revision_projection(story_id, scene_id, target_op["record_id"])
                            mark(target_op["record_id"], raw.get("title", target_op["record_id"]), "Assigned element added")
        target_effects = sorted(affected.values(), key=lambda row: row["target_id"])
        for row in target_effects:
            row["new_work_prompt_review_required"] = True
        return {"targets": target_effects,
                "continuity_review_scenes": sorted(continuity_scenes),
                "element_bindings": binding_changes}

    def _validate_fields(self, kind, record, fields, story_id, scene_id):
        if kind == "create_fact":
            required = FIELDS["create_fact"]
            if set(fields) != required or type(fields.get("visible")) is not bool:
                raise ValueError("A continuity fact needs its full supported text, anchor, subjects, audience and visibility fields.")
            if not isinstance(fields.get("subjects"), list) or any(not isinstance(pid, str) for pid in fields["subjects"]):
                raise ValueError("Continuity fact subjects must use saved participant IDs.")
            if not all(isinstance(fields.get(key), str) for key in ("key", "status", "text", "anchor", "audience")):
                raise ValueError("Continuity fact text and identities must be text.")
            story = self.repository.revision_read(story_id)
            continuity = self.app.narrative_continuity_service._continuity(story)
            fact = {"id": uuid4().hex, **fields}
            candidate = deepcopy(continuity)
            candidate["facts"].append(fact)
            self.app.narrative_continuity_service._validate(story, candidate)
            return
        if kind == "create_element":
            self.scene.new_element_record(fields)
            if {"asset_id", "reference_key", "reference_role", "study_id"}.intersection(fields):
                candidate = {"asset_id": "", "reference_key": "", "study_id": "", **fields}
                self.scene.element_binding_basis(candidate)
            if fields.get("reference_role", "appearance") not in {"appearance", "costume", "object shape", "environment", "style"}:
                raise ValueError("Choose a supported element reference role.")
            return
        if kind == "create_subscene":
            parent = self.repository.revision_read(story_id, scene_id)
            if "element_keys" in fields and (not isinstance(fields["element_keys"], list)
                    or any(not isinstance(key, str) for key in fields["element_keys"])):
                raise ValueError("Subscene element_keys must be a list of local keys.")
            self.scene.new_subscene_record(parent, {"kind": "subscene", **{key: value for key, value in fields.items() if key != "element_keys"}})
            return
        if kind == "target" and ({"element_ids", "element_keys"} & set(fields)):
            if ("element_ids" in fields and (not isinstance(fields["element_ids"], list)
                    or any(not isinstance(item, str) for item in fields["element_ids"]))
                    or "element_keys" in fields and (not isinstance(fields["element_keys"], list)
                    or any(not isinstance(item, str) for item in fields["element_keys"]))):
                raise ValueError("Interaction membership must use captured element IDs and local keys.")
            for key, value in fields.items():
                if key in {"element_ids", "element_keys"}:
                    continue
                if key in {"use_transparent_background"} and not isinstance(value, bool):
                    raise ValueError(f"{key} must be a boolean.")
                if key == "visual_overrides" and not isinstance(value, dict):
                    raise ValueError("visual_overrides must be an object.")
                if key not in {"use_transparent_background", "visual_overrides"} and not isinstance(value, str):
                    raise ValueError(f"{key} must be text.")
            parent = self.repository.revision_read(story_id, scene_id)
            candidate = deepcopy(record)
            candidate.update({key: value for key, value in fields.items() if key != "element_keys"})
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("An interaction title is required.")
            if "aspect_ratio" in fields:
                self.scene._set_subscene_ratio(candidate, fields)
            self.scene._validate_target(candidate, parent)
            return
        if kind == "create_scene":
            from dataclasses import asdict
            from zet.models.narrative import NarrativeScene
            from zet.services.narrative_canvas_service import canvas_dimensions
            candidate = asdict(NarrativeScene("New scene"))
            candidate.update({key: value for key, value in fields.items() if key != "after_scene_id"})
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("A new scene title is required.")
            canvas_dimensions(candidate["canvas"])
            after = fields.get("after_scene_id", "")
            if not isinstance(after, str):
                raise ValueError("after_scene_id must be a captured scene ID.")
            if after and after not in self.repository.revision_read(story_id)["scene_ids"]:
                raise ValueError("Insert the new scene after an existing scene in this story.")
            if any(not isinstance(value, bool if key == "use_universe_style" else str)
                   for key, value in fields.items() if key != "after_scene_id"):
                raise ValueError("New scene fields must use their supported text and flag types.")
            return
        flag_fields = {"use_universe_style", "use_transparent_background"}
        map_fields = {"visual_overrides"}
        for key, value in fields.items():
            if key in flag_fields and not isinstance(value, bool):
                raise ValueError(f"{key} must be a boolean.")
            if key in map_fields and not isinstance(value, dict):
                raise ValueError(f"{key} must be an object.")
            if key not in flag_fields | map_fields and not isinstance(value, str):
                raise ValueError(f"{key} must be text.")
        candidate = deepcopy(record)
        candidate.update(fields)
        if kind == "story":
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("A story title is required.")
        elif kind == "scene":
            if not isinstance(candidate.get("title"), str) or not candidate["title"].strip():
                raise ValueError("A scene title is required.")
            if candidate.get("universe_style_variant", "canonical") not in {"canonical", "environmental"}:
                raise ValueError("Choose canonical or environmental universe style.")
            if "canvas" in fields:
                from zet.services.narrative_canvas_service import canvas_dimensions
                canvas_dimensions(candidate["canvas"])
        elif kind == "target":
            parent = self.repository.revision_read(story_id, scene_id)
            if "aspect_ratio" in fields:
                self.scene._set_subscene_ratio(candidate, fields)
            self.scene._validate_target(candidate, parent)
        elif kind == "element":
            if (not isinstance(candidate.get("name"), str) or not candidate["name"].strip()
                    or candidate.get("kind") not in {"subject", "prop", "environment"}):
                raise ValueError("An element needs a name and supported Narrative type.")
            if fields.get("reference_role", candidate.get("reference_role", "appearance")) not in {
                    "appearance", "costume", "object shape", "environment", "style"}:
                raise ValueError("Choose a supported element reference role.")
            binding_fields = {"asset_id", "reference_key", "reference_role", "study_id"}
            if binding_fields.intersection(fields):
                changed_binding = any(str(fields.get(key) or "") != str(record.get(key) or "")
                                      for key in binding_fields.intersection(fields))
                if changed_binding:
                    self.scene.element_binding_basis(candidate)

    def apply(self, story_id, revision_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "digest", "choices"}:
            raise ValueError("Confirm the current revision, review digest, and choices.")
        with self.store.lock(), self.repository.lock():
            session = self._session(story_id, revision_id)
            if data["revision"] != session["revision"]: raise NarrativeRevisionConflict("Revision changed; refresh review.")
            receipt = self.store.read_apply(story_id, revision_id)
            if receipt and receipt["status"] == "complete":
                self.store.clear_active(story_id, revision_id)
                return receipt
            preview = self.preview(story_id, revision_id, {"revision": data["revision"], "choices": data["choices"]})
            if preview["conflicts"]: raise NarrativeRevisionConflict("Reviewed fields changed: " + ", ".join(preview["conflicts"]), conflicts=preview["conflicts"])
            if receipt:
                if receipt.get("digest") != data["digest"] or receipt.get("choices") != data["choices"]:
                    raise NarrativeRevisionConflict("Recovery must use the original accepted revision and choices.", recovery_id=revision_id)
            elif preview["digest"] != data["digest"]:
                raise NarrativeRevisionConflict("Review changed; preview again.")
            if not any(op["choice"] == "accept" for op in preview["operations"]):
                receipt = receipt or {"story_id": story_id, "revision_id": revision_id, "status": "rejected",
                    "operations": preview["operations"], "digest": data["digest"], "choices": data["choices"]}
                receipt["status"] = "rejected"
                self.store.write_apply(receipt)
                session["status"] = "rejected"
                self.store.write(session)
                return receipt
            receipt = receipt or {"story_id": story_id, "revision_id": revision_id, "status": "applying", "operations": preview["operations"], "digest": data["digest"], "choices": data["choices"]}
            self.store.write_apply(receipt)
            self.store.write_active(story_id, revision_id)
            try:
                with self.repository.revision_write(story_id, revision_id):
                    for op in receipt["operations"]:
                        if op["choice"] != "accept" or op.get("status") == "complete": continue
                        if op["kind"] == "create_scene":
                            parent = self.repository.revision_read(story_id)
                            scene_id = op.get("scene_id") or self._revision_scene_id(story_id, revision_id, op["record_id"])
                            scene_path = self.repository.path(story_id, scene_id)
                            if scene_id in parent["scene_ids"] and not scene_path.is_file():
                                raise ValueError("A revision-created scene is listed but its file is missing; preserve for recovery.")
                            if scene_path.is_file():
                                created = self.repository.revision_read(story_id, scene_id)
                                expected_fields = {key: value for key, value in op["new"].items() if key != "after_scene_id"}
                                if any(created.get(key) != value for key, value in expected_fields.items()):
                                    raise ValueError("A revision-created scene changed during recovery; preserve for review.")
                            elif scene_id not in parent["scene_ids"]:
                                from dataclasses import asdict
                                from zet.models.narrative import NarrativeScene
                                created = asdict(NarrativeScene(op["new"]["title"]))
                                created["id"] = scene_id
                                created.update({key: value for key, value in op["new"].items() if key != "after_scene_id"})
                                self.repository.write(created, story_id, scene_id)
                                op["scene_id"] = scene_id
                                op["status"] = "scene_written"
                                self.store.write_apply(receipt)
                            parent = self.repository.revision_read(story_id)
                            if scene_id not in parent["scene_ids"]:
                                original = session["basis"]["story"]["scene_ids"]
                                if parent["scene_ids"] != original:
                                    raise ValueError("Story scene order changed during revision apply; preserve for recovery.")
                                after = op["new"].get("after_scene_id", "")
                                index = parent["scene_ids"].index(after) + 1 if after else len(parent["scene_ids"])
                                parent["scene_ids"].insert(index, scene_id)
                                parent["revision"] = parent.get("revision", 1) + 1
                                self.repository.write(parent, story_id)
                            op["scene_id"] = scene_id
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        if op["kind"] == "create_element":
                            parent = self.repository.revision_read(story_id, session["scene_id"])
                            record_id = op.get("new_id") or self._revision_record_id(story_id, revision_id, "create_element", op["record_id"])
                            element = next((item for item in parent["elements"] if item["id"] == record_id), None)
                            if element:
                                if any(element.get(key) != value for key, value in op["new"].items()):
                                    raise ValueError("A revision-created element changed during recovery; preserve for review.")
                            else:
                                element = self.scene.new_element_record(op["new"], record_id)
                                self.scene.apply_revision_element_fields(element, op["new"])
                                parent["elements"].append(element)
                                self.repository.write(parent, story_id, session["scene_id"])
                            op["new_id"] = record_id
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        if op["kind"] == "create_subscene":
                            parent = self.repository.revision_read(story_id, session["scene_id"])
                            record_id = op.get("new_id") or self._revision_record_id(story_id, revision_id, "create_subscene", op["record_id"])
                            target_path = self.repository.path(story_id, session["scene_id"], record_id)
                            if record_id in parent["target_ids"] and not target_path.is_file():
                                raise ValueError("A revision-created subscene is listed but its file is missing; preserve for recovery.")
                            if target_path.is_file():
                                target = self.repository.revision_read(story_id, session["scene_id"], record_id)
                                expected_fields = self._resolved_subscene_fields(story_id, revision_id, op["new"])
                                if (target.get("kind") != "subscene" or target.get("candidates")
                                        or any(target.get(key) != value for key, value in expected_fields.items())):
                                    raise ValueError("A revision-created subscene changed during recovery; preserve for review.")
                            elif record_id not in parent["target_ids"]:
                                fields = self._resolved_subscene_fields(story_id, revision_id, op["new"])
                                target = self.scene.new_subscene_record(parent, {"kind": "subscene", **fields}, record_id)
                                self.repository.write(target, story_id, session["scene_id"], record_id)
                                op["new_id"] = record_id
                                op["status"] = "target_written"
                                self.store.write_apply(receipt)
                            parent = self.repository.revision_read(story_id, session["scene_id"])
                            if record_id not in parent["target_ids"]:
                                parent["target_ids"].append(record_id)
                                self.repository.write(parent, story_id, session["scene_id"])
                            op["new_id"] = record_id
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        if op["kind"] == "create_fact":
                            story = self.repository.revision_read(story_id)
                            continuity = self.app.narrative_continuity_service._continuity(story)
                            record_id = op.get("new_id") or self._revision_record_id(story_id, revision_id, "create_fact", op["record_id"])
                            existing = next((row for row in continuity["facts"] if row["id"] == record_id), None)
                            if existing:
                                if any(existing.get(key) != value for key, value in op["new"].items()):
                                    raise ValueError("A revision-created continuity fact changed during recovery.")
                            else:
                                continuity["facts"].append({"id": record_id, **op["new"]})
                                self.app.narrative_continuity_service._validate(story, continuity)
                                story["continuity"] = continuity
                                story["revision"] = story.get("revision", 1) + 1
                                self.repository.write(story, story_id)
                            op["new_id"] = record_id
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        if op["kind"] == "story": record = self.repository.revision_read(story_id); path = (story_id, "", "")
                        elif op["kind"] == "scene": record = self.repository.revision_read(story_id, session["scene_id"]); path = (story_id, session["scene_id"], "")
                        elif op["kind"] == "target": record = self.repository.revision_read(story_id, session["scene_id"], op["record_id"]); path = (story_id, session["scene_id"], op["record_id"])
                        else:
                            record = self.repository.revision_read(story_id, session["scene_id"]); element = next(x for x in record["elements"] if x["id"] == op["record_id"]); path = (story_id, session["scene_id"], "")
                        target = element if op["kind"] == "element" else record
                        new_values = op.get("resolved_new", op["new"])
                        if any(target.get(k) != v and target.get(k) != new_values.get(k) for k, v in op["old"].items()):
                            raise NarrativeRevisionConflict(
                                "Apply stopped at a changed field; preserve this revision for recovery.",
                                recovery_id=revision_id,
                            )
                        if all(target.get(k) == v for k,v in new_values.items()):
                            op["status"] = "complete"
                            self.store.write_apply(receipt)
                            continue
                        if op["kind"] == "element":
                            self.scene.apply_revision_element_fields(target, new_values)
                        else:
                            target.update(new_values)
                        if op["kind"] == "target" and "aspect_ratio" in new_values:
                            self.scene._set_subscene_ratio(target, new_values)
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
        with self.store.lock():
            session = self._session(story_id, revision_id)
            receipt = self.store.read_apply(story_id, revision_id)
            active = self.store.read_active(story_id)
            if (not active and receipt
                    and receipt.get("status") in {"applying", "recovery_required"}):
                active = {"story_id": story_id, "revision_id": revision_id, "status": receipt["status"]}
            if receipt and receipt.get("status") in {"complete", "rejected", "kept_partial"}:
                self.store.clear_active(story_id, revision_id)
                if active and active.get("revision_id") == revision_id:
                    active = None
            return {"session": session, "apply": receipt, "active": active}

    def list(self, story_id):
        self.repository.revision_read(story_id)
        return self.store.list(story_id)

    def keep_applied(self, story_id, revision_id):
        with self.store.lock(), self.repository.lock():
            session = self._session(story_id, revision_id)
            receipt = self.store.read_apply(story_id, revision_id)
            if not receipt or receipt.get("status") == "complete":
                raise ValueError("There is no incomplete revision to keep.")
            group_progress = {}
            for op in receipt["operations"]:
                if op["choice"] == "accept":
                    group_progress.setdefault(op["group"], set()).add(op.get("status") == "complete")
            if any(len(states) > 1 for states in group_progress.values()):
                raise NarrativeRevisionConflict("Finish the interrupted review group before keeping partial work.", recovery_id=revision_id)
            if any(op["choice"] == "accept" and op["kind"] in {"create_scene", "create_element", "create_subscene", "create_fact"}
                   and op.get("status") != "complete" for op in receipt["operations"]):
                raise NarrativeRevisionConflict("Finish the interrupted authoring group before keeping partial work.", recovery_id=revision_id)
            for op in receipt["operations"]:
                if op["choice"] != "accept" or op.get("status") == "complete": continue
                if op["kind"] == "story": current = self.repository.revision_read(story_id)
                elif op["kind"] == "scene": current = self.repository.revision_read(story_id, self._session(story_id, revision_id)["scene_id"])
                elif op["kind"] == "target": current = self.repository.revision_read(story_id, self._session(story_id, revision_id)["scene_id"], op["record_id"])
                else: current = next(x for x in self.repository.revision_read(story_id, self._session(story_id, revision_id)["scene_id"])["elements"] if x["id"] == op["record_id"])
                if any(current.get(k) != v for k,v in op["old"].items()) and any(current.get(k) != v for k,v in op["new"].items()):
                    raise ValueError("Keep applied work only after resolving changed fields and restoring a valid story.")
            receipt["status"] = "kept_partial"
            self.store.write_apply(receipt)
            session["status"] = "kept_partial"; self.store.write(session)
            self.store.clear_active(story_id, revision_id)
            return receipt
