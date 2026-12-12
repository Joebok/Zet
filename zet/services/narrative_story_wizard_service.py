"""Resumable, reviewed storyboard drafts with portable version-1 export."""
from copy import deepcopy
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from uuid import uuid4

from zet.repositories.narrative_story_wizard_repository import NarrativeStoryWizardRepository
from zet.services.narrative_story_wizard_contract import (
    VISUAL_FIELDS, digest, normalize_scene_proposal, storyboard, validate_session,
)
from zet.services.ai_workflow_service import AIWorkflowService, AIPending
from zet.services.llm_role_service import resolve_role_model


class NarrativeStoryWizardService:
    MAX_REQUEST_BYTES = 96 * 1024
    SCHEMA = {"type": "object", "properties": {
        "questions": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
        "proposal": {"type": "object"}}, "required": ["questions", "proposal"], "additionalProperties": False}

    @staticmethod
    def _target_schema(*, group=False):
        from zet.services.narrative_storyboard_format import TARGET_FIELDS
        fields = set(TARGET_FIELDS) | ({"key", "members"} if group else set())
        properties = {key: {"type": "string"} for key in sorted(fields)
                      if key not in {"use_transparent_background", "visual_overrides", "members"}}
        if "title" in properties:
            properties["title"]["minLength"] = 1
        if "key" in properties:
            properties["key"]["minLength"] = 1
        properties["aspect_ratio"] = {"type": "string", "enum": ["1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16"]}
        properties["use_transparent_background"] = {"type": "boolean"}
        properties["visual_overrides"] = {
            "type": "object",
            "properties": {key: {"type": "string"} for key in sorted(VISUAL_FIELDS)},
            "required": sorted(VISUAL_FIELDS), "additionalProperties": False,
        }
        if group:
            properties["members"] = {"type": "array", "minItems": 1, "items": {"type": "string"}}
        return {"type": "object", "properties": properties,
                "required": sorted(fields), "additionalProperties": False}

    @classmethod
    def _scene_schema(cls):
        from zet.services.narrative_storyboard_format import ELEMENT_FIELDS, SCENE_FIELDS
        element_properties = {key: {"type": "string", "minLength": 1}
                              for key in sorted(ELEMENT_FIELDS) if key != "kind"}
        element_properties["kind"] = {"type": "string", "enum": ["subject", "prop", "environment"]}
        element = {"type": "object", "properties": element_properties,
                   "required": sorted(ELEMENT_FIELDS), "additionalProperties": False}
        scene = {"type": "object", "properties": {
            key: {"type": "string"} for key in sorted(SCENE_FIELDS)
            if key not in {"elements", "backdrop", "groups", "assembly", "use_universe_style"}}}
        scene["properties"].update({
            "key": {"type": "string", "minLength": 1},
            "title": {"type": "string", "minLength": 1},
            "canvas": {"type": "string", "enum": ["1:1", "4:3", "3:4", "3:2", "2:3", "16:9", "9:16"]},
            "use_universe_style": {"type": "boolean"},
            "elements": {"type": "array", "items": element},
            "backdrop": cls._target_schema(),
            "groups": {"type": "array", "items": cls._target_schema(group=True)},
            "assembly": cls._target_schema(),
        })
        scene.update(required=sorted(SCENE_FIELDS), additionalProperties=False)
        return {"scene": scene}
    def __init__(self, app):
        self.app = app
        self.repository = NarrativeStoryWizardRepository(app.config.base_library_path, app.universe_id)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def list(self):
        return self.repository.list()

    def sources(self):
        from zet.models.narrative_study import ESTABLISHED_FIELDS
        store = self.app.narrative_study_service
        return {"studies": [{**row, "populated": [key for key, value in store.get_study(row["id"])["established"].items() if value.strip()]}
                            for row in store.list_studies(limit=100)["studies"]],
                "study_fields": list(ESTABLISHED_FIELDS)}

    def create(self, data):
        if not isinstance(data, dict) or set(data) - {"title", "brief"}:
            raise ValueError("Story wizard draft contains unsupported fields.")
        now = self._now()
        value = {"version": 2, "lifecycle": "active", "id": uuid4().hex, "universe_id": self.app.universe_id,
                 "revision": 1, "stage": "brief", "title": data.get("title", "Untitled story"),
                 "brief": data.get("brief", ""), "constraints": [], "questions": [],
                 "scenes": [], "sources": {"studies": [], "story": "", "scene_mappings": {}},
                 "pending": None, "receipts": {}, "created_at": now, "updated_at": now}
        validate_session(value)
        self.repository.write(value)
        return self.detail(value["id"])

    @staticmethod
    def _editable(session):
        if session.get("publication") or session.get("lifecycle", "active") != "active":
            raise ValueError("Restore the draft to Active before editing, or open its published story.")

    @staticmethod
    def _scope_key(scope, scene_key):
        return scene_key if scope == "scene" else "sequence"

    def _turns(self, session):
        turns = session.setdefault("turns", {})
        legacy = session.pop("pending", None)
        if legacy:
            key = self._scope_key(legacy["scope"], legacy["scene_key"])
            turns.setdefault(key, legacy)
            if session.get("answers"):
                session.setdefault("interviews", {}).setdefault(key, deepcopy(session["answers"]))
        return turns

    def _find_turn(self, session, attempt_id):
        return next((row for row in self._turns(session).values() if row["attempt_id"] == attempt_id), {})

    def _check_turn_bases(self, session):
        for pending in self._turns(session).values():
            if pending.get("status") in {"RUNNING", "REVIEW", "QUESTIONS"} and (
                    pending.get("basis") and pending["basis"] !=
                    self._scope_basis(session, pending["scope"], pending["scene_key"])):
                pending["status"] = "STALE"

    def _scope_basis(self, session, scope, scene_key):
        scenes = session["scenes"]
        sources = session["sources"]
        if scope == "scene":
            scenes = [row for row in scenes if row["key"] == scene_key]
            sources = {**sources, "scene_mappings": {
                key: value for key, value in sources["scene_mappings"].items() if key == scene_key}}
        else:
            scenes = [{key: row.get(key, "") for key in ("key", "title", "intent")} for row in scenes]
        study_values = session.get("study_values", {})
        selected = {row["id"]: {field: study_values.get(row["id"], {}).get("accepted", {}).get(field)
                                for field in row["fields"]} for row in sources["studies"]}
        return digest([session["title"], session["brief"], session["constraints"], scenes, sources, selected])

    def _delete_scene(self, session, key):
        rows = session["scenes"]
        index = next((i for i, row in enumerate(rows) if row["key"] == key), None)
        if index is None:
            raise ValueError("Choose an active scene.")
        entry = {"scene": rows.pop(index), "index": index,
                 "mapping": session["sources"]["scene_mappings"].pop(key, None)}
        review = session.get("publication_review") or {}
        continuity = review.get("continuity") or {}
        if continuity:
            entry["continuity"] = continuity["scenes"].pop(key, None)
            entry["facts"] = [row for row in continuity["facts"] if row["anchor"] == key]
            continuity["facts"] = [row for row in continuity["facts"] if row["anchor"] != key]
        if review.get("elements"):
            entry["elements"] = [row for row in review["elements"] if row["scene_key"] == key]
            review["elements"] = [row for row in review["elements"] if row["scene_key"] != key]
        session.setdefault("deleted_scenes", {})[key] = entry

    def manage_scene(self, session_id, data):
        if set(data) - {"revision", "action", "scene_key", "index"}:
            raise ValueError("Choose a scene and action.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            if data.get("revision") != session["revision"]:
                raise ValueError("Draft changed. Refresh before moving a scene.")
            key = data.get("scene_key")
            if not isinstance(key, str):
                raise ValueError("Choose a scene.")
            if data.get("action") == "delete":
                self._delete_scene(session, key)
            elif data.get("action") == "restore":
                entry = session.get("deleted_scenes", {}).pop(key, None)
                if entry is None:
                    raise ValueError("Choose a deleted scene.")
                index = data.get("index", min(entry["index"], len(session["scenes"])))
                if type(index) is not int or not 0 <= index <= len(session["scenes"]):
                    raise ValueError("Choose the position to restore this scene.")
                session["scenes"].insert(index, entry["scene"])
                if entry["mapping"]:
                    session["sources"]["scene_mappings"][key] = entry["mapping"]
                review = session.get("publication_review") or {}
                continuity = review.get("continuity") or {}
                if continuity:
                    if entry.get("continuity"):
                        continuity["scenes"][key] = entry["continuity"]
                    continuity["facts"].extend(entry.get("facts", []))
                if "elements" in review:
                    review["elements"].extend(entry.get("elements", []))
            else:
                raise ValueError("Choose Delete or Restore.")
            self._update_draft(session)
        return self.detail(session_id)

    def _update_draft(self, session):
        session.update(version=2, revision=session["revision"] + 1, updated_at=self._now(),
                       stage="draft" if session["scenes"] else "brief")
        self._check_turn_bases(session)
        validate_session(session)
        self.repository.write(session)

    def manage(self, session_id, data):
        if set(data) not in ({"revision", "title"}, {"revision", "lifecycle"}):
            raise ValueError("Choose a title or draft state.")
        with self.repository.lock():
            value = self.repository.read(session_id)
            if data["revision"] != value["revision"]:
                raise ValueError("Draft changed. Refresh the list and try again.")
            if "title" in data:
                if value.get("publication"):
                    raise ValueError("Rename this story in Narrative Scenes after publication.")
                value["title"] = data["title"]
                self._update_draft(value)
                return {**value, "validation": self.validate(session_id)}
            else:
                if data["lifecycle"] not in ("active", "archived", "deleted"):
                    raise ValueError("Choose an available draft state.")
                if any(row["status"] == "RUNNING" for row in self._turns(value).values()):
                    raise ValueError("Wait for the current request or cancel it before moving this draft.")
                if self.publication_status(session_id)["status"] in ("reserved", "building"):
                    raise ValueError("Finish or recover publication before moving this draft.")
                value["lifecycle"] = data["lifecycle"]
            value.update(version=2, revision=value["revision"] + 1, updated_at=self._now())
            validate_session(value)
            self.repository.write(value)
        return self.detail(session_id)

    def progress(self, session_id):
        value = self.repository.read(session_id)
        return {"revision": value["revision"], "lifecycle": value.get("lifecycle", "active"), "turns": {
            key: {"status": row["status"], "attempt_id": row["attempt_id"]}
            for key, row in self._turns(value).items()}}

    def detail(self, session_id):
        value = self.repository.read(session_id)
        for pending in self._turns(value).values():
            if pending.get("status") == "RUNNING" and pending.get("attempt_id"):
                AIWorkflowService(self.app).submit(self.run_turn, [session_id, pending["attempt_id"]],
                    service="narrative_story_wizard", key="narrative_story_wizard_" + pending["attempt_id"],
                    owner={"session_id": session_id, "attempt_id": pending["attempt_id"]})
        return {**value, "export_digest": digest(storyboard(value)),
                "validation": self.validate(value["id"])}

    def save(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "title", "brief", "constraints", "scenes", "sources"}:
            raise ValueError("Save the current story wizard fields and revision.")
        with self.repository.lock():
            value = self.repository.read(session_id)
            self._editable(value)
            if data["revision"] != value["revision"]:
                raise ValueError("Story wizard changed. Reload and reconcile your edits before saving.")
            draft = deepcopy(value)
            for key in ("title", "brief", "constraints", "scenes", "sources"):
                draft[key] = deepcopy(data[key])
            self._validate_sources(draft["sources"], draft["scenes"], previous=value["sources"])
            if "study_values" not in draft:
                draft["study_values"] = self._legacy_study_records(value)
            records = draft["study_values"]
            before = {row["id"]: set(row["fields"]) for row in value["sources"]["studies"]}
            for row in draft["sources"]["studies"]:
                added = [key for key in row["fields"] if key not in before.get(row["id"], set())]
                if added:
                    store = self.app.narrative_study_service
                    current = store.context_snapshot(row["id"], added)
                    record = records.setdefault(row["id"], {"accepted": {}, "seen": {},
                        "title": current["title"], "study_kind": current["study_kind"]})
                    record["accepted"].update(current["fields"])
                    record["seen"].update(current["fields"])
            validate_session(draft)
            if {row["key"] for row in value["scenes"]} - {row.get("key") for row in draft["scenes"] if isinstance(row, dict)}:
                raise ValueError("Move removed scenes to Deleted scenes.")
            if set(draft.get("deleted_scenes", {})) & {row.get("key") for row in draft["scenes"] if isinstance(row, dict)}:
                raise ValueError("Restore deleted scenes before using them.")
            for pending in self._turns(draft).values():
                if not pending.get("basis"):
                    pending["basis"] = self._scope_basis(draft, pending["scope"], pending["scene_key"])
                    pending["legacy_context"] = True
                    if any(value[field] != draft[field] for field in ("title", "brief", "constraints", "scenes", "sources")):
                        if self._scope_basis({**value, "study_values": draft["study_values"]}, pending["scope"], pending["scene_key"]) != pending["basis"]:
                            pending["status"] = "STALE"
            self._update_draft(draft)
        return self.detail(session_id)

    def study_updates(self, session_id):
        session = self.repository.read(session_id)
        return self._study_updates(session)

    def _legacy_study_records(self, session):
        records = {}
        pending = session.get("pending") or next(iter(session.get("turns", {}).values()), {})
        if not pending.get("attempt_id"):
            return records
        try:
            prepared = json.loads((self._attempt_path(session["id"], pending["attempt_id"]) / "request.json").read_text(encoding="utf-8"))
            captured = json.loads(prepared["prompt"])["selected_sources"]
            if captured.get("digest") != pending.get("source_digest"):
                return records
            snapshots = captured["studies"]
        except (OSError, KeyError, ValueError, TypeError):
            return records
        for row in session["sources"]["studies"]:
            for snapshot in snapshots:
                if snapshot.get("study_id") == row["id"] and set(snapshot.get("fields", {})) == set(row["fields"]):
                    records[row["id"]] = {"accepted": snapshot["fields"], "seen": snapshot["fields"],
                                          "title": snapshot["title"], "study_kind": snapshot["study_kind"]}
        return records

    def _study_updates(self, session):
        store = self.app.narrative_study_service
        snapshots = session["study_values"] if "study_values" in session else self._legacy_study_records(session)
        return [store.review_fields(row["id"], row["fields"], snapshots.get(row["id"]))
                for row in session["sources"]["studies"]]

    def apply_study_updates(self, session_id, data):
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            if session["revision"] != data.get("revision"):
                raise ValueError("Draft changed. Refresh before applying study values.")
            row = next((row for row in session["sources"]["studies"] if row["id"] == data.get("study_id")), None)
            if row is None:
                raise ValueError("Choose a study linked to this draft.")
            if "study_values" not in session:
                session["study_values"] = self._legacy_study_records(session)
            records = session["study_values"]
            store = self.app.narrative_study_service
            records[row["id"]] = store.apply_field_review(row["id"], row["fields"], records.get(row["id"]),
                                                           data.get("study_revision"), data.get("choices"))
            self._update_draft(session)
        return self.detail(session_id)

    def _validate_sources(self, sources, scenes=None, previous=None):
        if not isinstance(sources, dict) or set(sources) != {"studies", "story", "scene_mappings"}:
            raise ValueError("Choose explicit story and study context sources.")
        rows = sources["studies"]
        if not isinstance(rows, list) or len(rows) > 8:
            raise ValueError("Select up to eight studies.")
        ids = set()
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"id", "fields"} or not isinstance(row["id"], str):
                raise ValueError("Study selections need an ID and selected fields.")
            if row["id"] in ids:
                raise ValueError("Choose each study once.")
            ids.add(row["id"])
            if not previous or row not in previous["studies"]:
                self.app.narrative_study_service.context_snapshot(row["id"], row["fields"])
        if sources["story"]:
            source = self.app.narrative_continuity_service.workspace(sources["story"])
            scene_keys = {scene["key"] for scene in (scenes or [])}
            if not isinstance(sources["scene_mappings"], dict) or not set(sources["scene_mappings"]) <= scene_keys:
                raise ValueError("Continuity mappings must reference scenes in this draft.")
            for mapping in sources["scene_mappings"].values():
                if (not isinstance(mapping, dict) or set(mapping) - {"scene_id", "participant_ids"}
                        or mapping.get("scene_id") not in source["scene_ids"]):
                    raise ValueError("Continuity mappings must reference a saved scene in the selected source story.")
                self.app.narrative_continuity_service.snapshot(sources["story"], "scene_planning",
                    scene_id=mapping["scene_id"], participant_ids=mapping.get("participant_ids"))
        elif sources["scene_mappings"]:
            raise ValueError("Choose a source story before mapping scene continuity.")
        if not isinstance(sources["scene_mappings"], dict):
            raise ValueError("Scene mappings must be an object.")

    def context_preview(self, session_id, scene_key=None):
        session = self.repository.read(session_id)
        self._validate_sources(session["sources"], session["scenes"], previous=session["sources"])
        snapshots = session["study_values"] if "study_values" in session else self._legacy_study_records(session)
        studies = [self.app.narrative_study_service.accepted_snapshot(row["id"], row["fields"], snapshots.get(row["id"]))
                   for row in session["sources"]["studies"]]
        continuity = None
        if session["sources"]["story"]:
            if scene_key:
                mapping = session["sources"]["scene_mappings"].get(scene_key)
                if mapping:
                    continuity = self.app.narrative_continuity_service.snapshot(
                        session["sources"]["story"], "scene_planning", scene_id=mapping["scene_id"],
                        participant_ids=mapping.get("participant_ids"))
            else:
                continuity = self.app.narrative_continuity_service.snapshot(
                    session["sources"]["story"], "story_discussion")
            if scene_key and continuity is None:
                continuity = {"unresolved": "No source scene is mapped; no temporal continuity was resolved."}
            elif not scene_key:
                scene_context = {}
                for local_key, mapping in session["sources"]["scene_mappings"].items():
                    scene_context[local_key] = self.app.narrative_continuity_service.snapshot(
                        session["sources"]["story"], "scene_planning", scene_id=mapping["scene_id"],
                        participant_ids=mapping.get("participant_ids"))
                continuity = {"story": continuity, "mapped_scenes": scene_context}
        packet = {"studies": studies, "continuity": continuity}
        if len(json.dumps(packet, ensure_ascii=False).encode("utf-8")) > 48 * 1024:
            raise ValueError("Selected story context exceeds 48 KiB. Select fewer sources.")
        return {**packet, "digest": digest(packet)}

    def validate(self, session_id):
        value = self.repository.read(session_id)
        issues = []
        findings = []
        if not value["title"].strip():
            issues.append("Enter a story title.")
        if not value["scenes"]:
            issues.append("Add and develop at least one scene.")
        else:
            try:
                validate_session(value)
            except ValueError as exc:
                issues.append(str(exc))
            else:
                for scene in value["scenes"]:
                    scene_key = scene["key"]
                    scene_title = scene.get("title") or "Untitled scene"
                    def finding(section, field, message):
                        findings.append({"scene_key":scene_key,"scene_title":scene_title,
                                         "section":section,"field":field,"message":message})
                    if not scene.get("intent", "").strip():
                        finding("development", "intent", "Add intent and action.")
                    if not scene.get("elements"):
                        finding("development", "elements", "Add at least one visual element.")
                    if not scene.get("backdrop", {}).get("narrative", "").strip():
                        finding("development", "backdrop", "Add backdrop direction.")
                    if not scene.get("assembly", {}).get("staging", "").strip():
                        finding("development", "assembly", "Add final assembly staging.")
                    grouped = {member for group in scene.get("groups", []) for member in group.get("members", [])}
                    for element in scene.get("elements", []):
                        if element.get("kind", "subject") != "environment" and element["key"] not in grouped:
                            finding("development", "groups", f"Add {element['name']} to an interaction group.")
                    for group in scene.get("groups", []):
                        if not group.get("narrative", "").strip():
                            finding("development", "groups", f"Add narrative to {group.get('title') or 'the interaction group'}.")
                        if not group.get("staging", "").strip():
                            finding("development", "groups", f"Add staging to {group.get('title') or 'the interaction group'}.")
        keys = {scene["key"] for scene in value["scenes"]}
        for key, source in value["sources"].get("scene_mappings", {}).items():
            if key not in keys or not isinstance(source, dict):
                issues.append("Source continuity mappings must refer to saved wizard scenes.")
        return {"valid": not issues and not findings, "issues": issues + [row["message"] for row in findings],
                "findings":findings}

    def preview(self, session_id, revision):
        value = self.repository.read(session_id)
        if revision != value["revision"]:
            raise ValueError("Story wizard changed. Refresh the preview.")
        validation = self.validate(session_id)
        if not validation["valid"]:
            return {"valid": False, **validation}
        raw = json.dumps(storyboard(value), ensure_ascii=False, indent=2) + "\n"
        preview = self.app.narrative_storyboard_import_service.preview(raw, identity=self._publication_identity(session_id))
        review = value.get("publication_review", {"version": 1, "elements": []})
        preview["digest"] = digest({"storyboard": preview["digest"], "review": review})
        preview["reviewed_elements"] = review["elements"]
        return preview

    def _publication_source_evidence(self, review):
        evidence = {}

        def asset_evidence(asset_id, reference_key=""):
            asset = (self.app.entity_library_service.resolve_reference(reference_key)
                     if reference_key else self.app.narrative_scene_service.library_asset(asset_id))
            hasher = hashlib.sha256()
            with open(asset["image_path"], "rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    hasher.update(chunk)
            catalog_asset = self.app.entity_library_service.get_asset(asset["asset_id"])
            return {"asset_id": asset["asset_id"], "image_sha256": hasher.hexdigest(),
                    "reference_key": reference_key,
                    "reference_set_id": asset.get("reference_set_id", ""),
                    "catalog_asset_digest": digest(catalog_asset)}

        for row in review.get("elements", []):
            key = "element:" + row["scene_key"] + ":" + row["element_key"]
            if row.get("asset_id") or row.get("reference_key"):
                evidence[key] = asset_evidence(row.get("asset_id", ""), row.get("reference_key", ""))
            if row.get("study_id"):
                study = self.app.narrative_study_service.get_study(row["study_id"])
                evidence["study:" + row["scene_key"] + ":" + row["element_key"]] = {
                    "study_id": study["id"], "revision": study["revision"], "digest": digest(study)}
        continuity = review.get("continuity") or {}
        participant_evidence = {}
        for person in continuity.get("participants", []):
            study_id = person.get("study_id", "")
            if study_id:
                participant_evidence[person["key"]] = self.app.narrative_study_service.context_snapshot(
                    study_id, person.get("study_fields", []))
        if participant_evidence:
            evidence["continuity"] = participant_evidence
        return evidence

    def _validate_publication_sources(self, session_id, review):
        expected = review.get("source_evidence", {})
        current = self._publication_source_evidence(review)
        receipt = self.app.narrative_storyboard_import_service._receipt(self._publication_identity(session_id)) or {}
        completed = {key for key, operation in receipt.get("binding_operations", {}).items()
                     if operation.get("status") == "complete"}
        for key, snapshot in expected.items():
            if key not in completed and current.get(key) != snapshot:
                raise ValueError("A selected Inventory image or study changed after review. Review the mappings and preview again before publishing.")

    def publication_review(self, session_id, data):
        if not isinstance(data, dict) or set(data) - {"revision", "elements", "continuity"} or set(data) < {"revision", "elements"} or not isinstance(data["elements"], list) or len(data["elements"]) > 240:
            raise ValueError("Save the current revision and up to 240 reviewed element mappings.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            if data["revision"] != session["revision"]:
                raise ValueError("Draft changed. Reload before saving mappings.")
            allowed = {(scene["key"], element["key"]): element for scene in session["scenes"] for element in scene["elements"]}
            seen = set()
            reviewed = []
            for row in data["elements"]:
                if not isinstance(row, dict) or set(row) - {"scene_key", "element_key", "asset_id", "reference_key", "study_id"}:
                    raise ValueError("Element mapping contains unsupported fields.")
                scene_key, element_key = row.get("scene_key"), row.get("element_key")
                if not isinstance(scene_key, str) or not isinstance(element_key, str):
                    raise ValueError("Element mapping must identify one unique draft scene and element.")
                key = (scene_key, element_key)
                if key not in allowed or key in seen:
                    raise ValueError("Element mapping must identify one unique draft scene and element.")
                seen.add(key)
                asset_id = row.get("asset_id", "")
                reference_key = row.get("reference_key", "")
                study_id = row.get("study_id", "")
                if not all(isinstance(value, str) for value in (asset_id, reference_key, study_id)) or (asset_id and reference_key):
                    raise ValueError("Choose one Inventory asset or logical reference and an optional study ID.")
                if asset_id:
                    self.app.narrative_scene_service.library_asset(asset_id)
                if reference_key:
                    resolved = self.app.entity_library_service.resolve_reference(reference_key)
                    if not resolved:
                        raise ValueError("That logical Inventory reference is unavailable.")
                if study_id:
                    self.app.narrative_study_service.get_study(study_id)
                reviewed.append({"scene_key": key[0], "element_key": key[1], "asset_id": asset_id,
                                 "reference_key": reference_key, "study_id": study_id})
            session["publication_review"] = {"version": 1, "elements": reviewed}
            continuity = data.get("continuity", {"participants": [], "scenes": {}, "facts": []})
            if (not isinstance(continuity, dict) or set(continuity) != {"participants", "scenes", "facts"}
                    or not isinstance(continuity["participants"], list) or len(continuity["participants"]) > 64
                    or not isinstance(continuity["scenes"], dict) or not isinstance(continuity["facts"], list)
                    or len(continuity["facts"]) > 512 or len(json.dumps(continuity, ensure_ascii=False).encode()) > 256 * 1024):
                raise ValueError("Reviewed continuity must contain bounded participants, scenes and facts.")
            scene_keys = {row["key"] for row in session["scenes"]}
            element_keys = {(scene["key"], element["key"]) for scene in session["scenes"] for element in scene["elements"]}
            if any(not isinstance(row, dict) or not isinstance(row.get("key"), str) or not row["key"]
                   or not isinstance(row.get("name"), str) or not row["name"].strip()
                   or not isinstance(row.get("study_id", ""), str)
                   or not isinstance(row.get("study_fields", []), list)
                   or not all(isinstance(field, str) for field in row.get("study_fields", []))
                   or len(set(row.get("study_fields", []))) != len(row.get("study_fields", []))
                   or not isinstance(row.get("interpretation", ""), str)
                   for row in continuity["participants"]):
                raise ValueError("Continuity participant keys must be unique and explicit.")
            participant_keys = {row["key"] for row in continuity["participants"]}
            if len(participant_keys) != len(continuity["participants"]):
                raise ValueError("Continuity participant keys must be unique and explicit.")
            for person in continuity["participants"]:
                if person.get("study_id"):
                    self.app.narrative_study_service.context_snapshot(person["study_id"], person.get("study_fields", []))
            for scene_key, mapping in continuity["scenes"].items():
                if scene_key not in scene_keys or not isinstance(mapping, dict) or set(mapping) != {"bindings", "viewpoint"}:
                    raise ValueError("Continuity scene mappings must use saved wizard scene keys.")
                if (not isinstance(mapping["bindings"], dict) or not isinstance(mapping["viewpoint"], str)
                        or set(mapping["bindings"]) - participant_keys
                        or any(not isinstance(key, str) or (scene_key, key) not in element_keys for key in mapping["bindings"].values())
                        or mapping["viewpoint"] not in {"", *mapping["bindings"]}):
                    raise ValueError("Continuity bindings and viewpoint must use participants and elements in this scene.")
            for fact in continuity["facts"]:
                if (not isinstance(fact, dict) or set(fact) != {"key", "subjects", "status", "text", "anchor", "audience", "visible"}
                        or not all(isinstance(fact.get(key), str) for key in ("key", "status", "text", "anchor", "audience"))
                        or not isinstance(fact.get("subjects"), list) or not all(isinstance(item, str) for item in fact["subjects"])
                        or type(fact.get("visible")) is not bool
                        or not isinstance(fact["anchor"], str) or not isinstance(fact["audience"], str)
                        or fact["anchor"] not in {"start", *scene_keys}
                        or fact["audience"] not in {"all", *participant_keys}
                        or set(fact["subjects"]) - participant_keys):
                    raise ValueError("Continuity facts must refer to reviewed participants and wizard scene keys.")
            session["publication_review"]["continuity"] = deepcopy(continuity)
            candidate = self._publication_continuity_candidate(session_id, session, continuity=continuity)
            if candidate:
                self.app.narrative_continuity_service.validate_publication(*candidate)
            session["publication_review"]["source_evidence"] = self._publication_source_evidence(session["publication_review"])
            session["publication_review"]["study_values"] = self._publication_study_values(session, continuity)
            self._update_draft(session)
        return {**self.preview(session_id, session["revision"]), "revision": session["revision"],
                "publication_review": session["publication_review"]}

    @staticmethod
    def _publication_identity(session_id):
        return "wizard-" + session_id

    def publication_status(self, session_id):
        session = self.repository.read(session_id)
        if not session.get("publication"):
            return {"status": "not_started", "session_revision": session["revision"]}
        identity = self._publication_identity(session_id)
        receipt = self.app.narrative_storyboard_import_service._receipt(identity)
        if not receipt:
            publication = session["publication"]
            return {"status": "reserved", "identity": identity, "digest": publication.get("digest", ""),
                    "accepted_revision": publication.get("accepted_revision"),
                    "session_revision": session["revision"]}
        return {**receipt, "status": session["publication"].get("status", receipt.get("status")),
                "digest": session["publication"].get("digest", receipt.get("digest")),
                "session_revision": session["revision"]}

    def publish(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "digest"}:
            raise ValueError("Confirm the current wizard revision and preview digest.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            publication = session.get("publication")
            if publication:
                if publication.get("digest") != data["digest"]:
                    raise ValueError("This wizard publication has a different saved preview. Review its current status.")
                if publication.get("status") == "complete":
                    receipt = self.publication_status(session_id)
                    return {"story_id": receipt["story_id"], "created": False, "status": "complete"}
                if publication.get("status") == "kept_partial":
                    raise ValueError("This partial story was kept for manual completion; publication cannot resume.")
            elif session.get("lifecycle", "active") != "active":
                raise ValueError("Restore the draft to Active before publishing.")
            elif data["revision"] != session["revision"]:
                raise ValueError("Story wizard changed. Refresh the publication preview.")
            elif any(row["status"] in {"RUNNING", "QUESTIONS", "REVIEW"} for row in self._turns(session).values()):
                raise ValueError("Resolve or cancel the pending wizard proposal before publishing.")
            validation = self.validate(session_id)
            if not validation["valid"]:
                raise ValueError("Complete the storyboard before publishing: " + " ".join(validation["issues"]))
            raw = json.dumps(storyboard(session), ensure_ascii=False, indent=2) + "\n"
            preview = self.app.narrative_storyboard_import_service.preview(raw, identity=self._publication_identity(session_id))
            review = session.get("publication_review", {"version": 1, "elements": []})
            if not publication and session["sources"]["studies"]:
                expected_studies = self._publication_study_values(session, review.get("continuity") or {"participants": []})
                if expected_studies != review.get("study_values"):
                    raise ValueError("Save publication review for the current study selections before publishing.")
            self._validate_publication_sources(session_id, review)
            request_digest = digest({"storyboard": preview["digest"], "review": review})
            if request_digest != data["digest"]:
                raise ValueError("Storyboard changed after preview. Review it again before publishing.")
            if not publication:
                session["publication"] = {"version": 1, "digest": request_digest, "storyboard_digest": preview["digest"],
                    "accepted_revision": session["revision"], "status": "building"}
                session["revision"] += 1
                session["updated_at"] = self._now()
                self.repository.write(session)
        result = self.app.narrative_storyboard_import_service.import_storyboard(
            raw, preview["digest"], identity=self._publication_identity(session_id),
            evidence={"session_id": session_id, "universe_id": self.app.universe_id,
                "revision": (session.get("publication") or {}).get("accepted_revision", session["revision"]),
                "accepted": storyboard(session),
                "review": review})
        self._apply_publication_elements(session_id, result["story_id"], review)
        self._apply_publication_continuity(session_id, result["story_id"], review)
        with self.repository.lock():
            session = self.repository.read(session_id)
            session["publication"]["status"] = "complete"
            session["publication"]["story_id"] = result["story_id"]
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)
        return {**result, "status": "complete", "url": f"/?page=narrative&workspace=story&story={result['story_id']}"}

    def _apply_publication_elements(self, session_id, story_id, review):
        importer = self.app.narrative_storyboard_import_service
        identity = self._publication_identity(session_id)
        session = self.repository.read(session_id)
        receipt = importer._receipt(identity) or {}
        scene_ids = receipt.get("scene_ids", [])
        scene_by_key = dict(zip((row["key"] for row in session["scenes"]), scene_ids))
        for row in review.get("elements", []):
            scene_id = scene_by_key[row["scene_key"]]
            scene = self.app.narrative_scene_service.repository.read(story_id, scene_id)
            element = next(item for item in scene["elements"] if item["id"] == importer._id(
                identity, f"scene:{row['scene_key']}:element:{row['element_key']}"))
            desired = {"asset_id": row["asset_id"], "reference_key": row["reference_key"]}
            self._apply_binding_step(receipt, "element:" + row["scene_key"] + ":" + row["element_key"],
                {"asset_id": element.get("asset_id", ""), "reference_key": element.get("reference_key", "")}, desired,
                lambda: self.app.narrative_scene_service.save_element(story_id, scene_id, desired | {"name": element["name"]}, element["id"]))
            if row["study_id"]:
                element = next(item for item in self.app.narrative_scene_service.repository.read(story_id, scene_id)["elements"] if item["id"] == element["id"])
                self._apply_binding_step(receipt, "study:" + row["scene_key"] + ":" + row["element_key"],
                    {"study_id": element.get("study_id", "")}, {"study_id": row["study_id"]},
                    lambda: self.app.narrative_scene_service.set_element_study(story_id, scene_id, element["id"], {
                        "study_id": row["study_id"], "universe_id": self.app.universe_id,
                        "binding_revision": element.get("study_binding_revision", 0)}))

    def _apply_binding_step(self, receipt, key, before, expected, apply):
        steps = receipt.setdefault("binding_operations", {})
        step = steps.get(key)
        before_digest = digest(before)
        expected_digest = digest(expected)
        if step and step.get("status") == "complete":
            if step.get("post_digest") != expected_digest or before_digest != expected_digest:
                raise ValueError("A reviewed publication binding changed after it was applied. Open the partial story and keep it for manual completion.")
            return
        if step and before_digest != step.get("pre_digest") and before_digest != expected_digest:
            raise ValueError("A publication binding changed during recovery. Review the partial story before continuing.")
        if not step:
            step = {"status": "applying", "pre_digest": before_digest, "post_digest": expected_digest}
            steps[key] = step
            self.app.narrative_storyboard_import_service._write_receipt(receipt)
        if before_digest != expected_digest:
            apply()
        step["status"] = "complete"
        self.app.narrative_storyboard_import_service._write_receipt(receipt)

    def _publication_continuity_candidate(self, session_id, session, *, continuity=None, scene_ids=None):
        source = continuity if continuity is not None else (session.get("publication_review") or {}).get("continuity")
        source = source or {"participants": [], "scenes": {}, "facts": []}
        if not source["participants"] and not source["scenes"] and not source["facts"]:
            return None
        importer = self.app.narrative_storyboard_import_service
        identity = self._publication_identity(session_id)
        scene_ids = scene_ids or {row["key"]: importer._id(identity, f"scene:{row['key']}") for row in session["scenes"]}
        scene_keys = {row["key"] for row in session["scenes"]}
        if set(scene_ids) != scene_keys:
            raise ValueError("Publication scene identity map does not match the saved wizard scenes.")
        scene_records = {}
        for scene in session["scenes"]:
            scene_records[scene_ids[scene["key"]]] = {"elements": [
                {"id": importer._id(identity, f"scene:{scene['key']}:element:{element['key']}")}
                for element in scene["elements"]]}
        participant_ids = {row["key"]: importer._id(identity, "participant:" + row["key"])
                           for row in source["participants"]}
        participants = []
        for row in source["participants"]:
            study_id = row.get("study_id", "")
            fields = row.get("study_fields", [])
            snapshot = self.app.narrative_study_service.context_snapshot(study_id, fields) if study_id else None
            participants.append({"id": participant_ids[row["key"]], "name": row["name"], "study_id": study_id,
                "study_fields": fields, "study_revision": snapshot["revision"] if snapshot else "",
                "interpretation": row.get("interpretation", "")})
        scenes = {}
        for local_scene, value in source["scenes"].items():
            element_ids = {element["key"]: importer._id(identity, f"scene:{local_scene}:element:{element['key']}")
                           for scene in session["scenes"] if scene["key"] == local_scene for element in scene["elements"]}
            scenes[scene_ids[local_scene]] = {"bindings": {
                participant_ids[pid]: element_ids[element_key] for pid, element_key in value["bindings"].items()},
                "viewpoint": participant_ids.get(value["viewpoint"], "")}
        facts = [{"id": importer._id(identity, "fact:" + row["key"]), "key": row["key"],
            "subjects": [participant_ids[item] for item in row["subjects"]], "status": row["status"],
            "text": row["text"], "anchor": scene_ids.get(row["anchor"], row["anchor"]),
            "audience": participant_ids.get(row["audience"], row["audience"]), "visible": row["visible"]}
            for row in source["facts"]]
        story = {"id": importer._id(identity, "story"), "scene_ids": list(scene_ids.values())}
        continuity_value = {"version": 1, "participants": participants, "scenes": scenes, "facts": facts, "reviews": {}}
        return story, continuity_value, scene_records

    def _publication_study_values(self, session, continuity):
        store = self.app.narrative_study_service
        records = session["study_values"] if "study_values" in session else self._legacy_study_records(session)
        values = {}
        selections = {row["id"]: set(row["fields"]) for row in session["sources"]["studies"]}
        for person in continuity["participants"]:
            if person.get("study_id"):
                selections.setdefault(person["study_id"], set()).update(person["study_fields"])
        for key, fields in selections.items():
            record = records.get(key)
            wizard_fields = next((row["fields"] for row in session["sources"]["studies"] if row["id"] == key), [])
            if wizard_fields:
                store.accepted_snapshot(key, wizard_fields, record)
            missing = fields - (record or {}).get("accepted", {}).keys()
            if missing:
                current = store.context_snapshot(key, sorted(missing))
                record = deepcopy(record) if record else {"title": current["title"], "study_kind": current["study_kind"],
                    "accepted": {}, "seen": {}}
                record["accepted"].update(current["fields"])
                record["seen"].update(current["fields"])
            values[key] = {**record, "accepted": {field: record["accepted"][field] for field in sorted(fields)},
                           "seen": {field: record["seen"][field] for field in sorted(fields)}}
        return values

    def _apply_publication_continuity(self, session_id, story_id, review):
        source = review.get("continuity") or {"participants": [], "scenes": {}, "facts": []}
        receipt = self.app.narrative_storyboard_import_service._receipt(self._publication_identity(session_id))
        session = self.repository.read(session_id)
        stored = review.get("study_values", {})
        if stored:
            story = self.app.narrative_scene_service.repository.read(story_id)
            self._apply_binding_step(receipt, "story_studies", story.get("study_values", {}), stored,
                lambda: self.app.narrative_continuity_service.install_study_values(story_id, stored))
        if not source["participants"] and not source["scenes"] and not source["facts"]:
            return
        scene_ids = dict(zip((row["key"] for row in session["scenes"]), receipt["scene_ids"]))
        candidate = self._publication_continuity_candidate(session_id, session, continuity=source, scene_ids=scene_ids)
        if not candidate:
            return
        _, continuity, _ = candidate
        story = self.app.narrative_scene_service.repository.read(story_id)
        self._apply_binding_step(receipt, "continuity", story.get("continuity") or {
            "version": 1, "participants": [], "scenes": {}, "facts": [], "reviews": {}}, continuity,
            lambda: self.app.narrative_continuity_service.save(story_id, {"revision": story.get("revision", 1), "continuity": continuity}))

    def keep_partial(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"digest"}:
            raise ValueError("Confirm the current publication receipt before keeping its partial story.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            publication = session.get("publication") or {}
            if publication.get("digest") != data["digest"]:
                raise ValueError("Wizard publication changed. Refresh its recovery status.")
            identity = self._publication_identity(session_id)
            importer = self.app.narrative_storyboard_import_service
            receipt = importer._receipt(identity)
            if publication.get("status") == "complete" or (receipt and receipt.get("status") == "complete"):
                raise ValueError("The published story is complete and already available in Narrative.")
            if publication.get("status") == "kept_partial":
                if receipt and receipt.get("status") != "kept_partial":
                    receipt["status"] = "kept_partial"
                    importer._write_receipt(receipt)
                return self.publication_status(session_id)
            if not receipt or not self.app.narrative_scene_service.repository.path(receipt["story_id"]).is_file():
                raise ValueError("No partial Narrative story exists yet. Resume publication before keeping partial work.")
            publication["status"] = "kept_partial"
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)
        receipt["status"] = "kept_partial"
        importer._write_receipt(receipt)
        return self.publication_status(session_id)

    def export(self, session_id, revision):
        value = self.repository.read(session_id)
        if revision != value["revision"]:
            raise ValueError("Story wizard changed. Refresh and review before exporting.")
        validation = self.validate(session_id)
        if not validation["valid"]:
            raise ValueError("Complete the storyboard before exporting: " + " ".join(validation["issues"]))
        return json.dumps(storyboard(value), ensure_ascii=False, indent=2) + "\n"

    def _attempt_path(self, session_id, attempt_id):
        return self.repository.folder(session_id) / "attempts" / attempt_id

    def generate(self, session_id, data):
        if not isinstance(data, dict) or set(data) - {"revision", "scope", "scene_key", "direction", "model", "mode"}:
            raise ValueError("Storyboard request contains unsupported fields.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            if data.get("revision") != session["revision"]:
                raise ValueError("Draft changed. Reload before requesting a proposal.")
            scope = data.get("scope")
            scene_key = data.get("scene_key", "")
            if scope not in ("sequence", "scene") or not isinstance(scene_key, str):
                raise ValueError("Choose the scene sequence or one scene to draft.")
            scope_key = self._scope_key(scope, data.get("scene_key"))
            previous = self._turns(session).get(scope_key, {})
            if previous.get("status") in {"RUNNING", "QUESTIONS", "REVIEW"}:
                raise ValueError("Complete or cancel the current request before starting another.")
            mode = data.get("mode", "interview")
            if mode not in {"interview", "generate"}:
                raise ValueError("Choose Generate now or Interview me first.")
            direction = data.get("direction", "")
            if not isinstance(direction, str) or len(direction.encode("utf-8")) > 8192:
                raise ValueError("Direction must be text up to 8 KiB.")
            scene = None
            if scope == "scene":
                scene = next((row for row in session["scenes"] if row["key"] == data.get("scene_key")), None)
                if scene is None:
                    raise ValueError("Choose a scene in this draft.")
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            model = data.get("model") or resolve_role_model(self.app.config, "narrative_story_wizard")
            if not isinstance(model, str):
                raise ValueError("Choose an available text model.")
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(model, required=["text"])
            attempt_id = uuid4().hex
            schema = deepcopy(self.SCHEMA)
            if scope == "sequence":
                proposal_schema = {"type": "object", "properties": {
                    "title": {"type": "string"}, "brief": {"type": "string"},
                    "scenes": {"type": "array", "maxItems": 24, "items": {"type": "object", "properties": {
                        "key": {"type": "string"}, "title": {"type": "string"}, "intent": {"type": "string"}},
                        "required": ["key", "title", "intent"], "additionalProperties": False}}},
                    "required": ["title", "brief", "scenes"], "additionalProperties": False}
            else:
                proposal_schema = {"type": "object", "properties": self._scene_schema(),
                                   "required": ["scene"], "additionalProperties": False}
            schema["properties"]["proposal"] = {"anyOf": [proposal_schema, {"type": "null"}]}
            if mode == "generate":
                schema["properties"]["questions"]["maxItems"] = 0
                schema["properties"]["proposal"] = proposal_schema
            from zet.services.llm_skill_service import prepare_instructions
            sources = self.context_preview(session_id, data.get("scene_key") if scope == "scene" else None)
            context = {"task_profile": "storyboard-draft-v1", "scope": scope}
            if scope == "sequence":
                identity_instructions = (
                    "Preserve existing scene keys. Use an empty key for each new scene. "
                    "Omit a scene only to propose removing it. Use one beat per visual moment."
                )
            else:
                identity_instructions = (
                    "Keep the selected scene key. Preserve the key of each retained element and interaction group. "
                    "Give each new element and group a distinct temporary key, such as new-element-1 or new-group-1. "
                    "Use those exact element keys in group members and include every referenced element."
                )
            prompt = json.dumps({"title": session["title"], "brief": session["brief"],
                                 "accepted_constraints": session["constraints"], "accepted_scenes": [] if scope == "scene" else [
                                     {key: row.get(key, "") for key in ("key", "title", "intent")} for row in session["scenes"]],
                                 "selected_scene": scene, "selected_sources": sources,
                                 "answers": session.get("interviews", {}).get(self._scope_key(scope, data.get("scene_key")), []),
                                 "direction": direction, "mode": mode,
                                 "instructions": ("Return a proposal with no questions." if mode == "generate" else
                                     "Start with focused clarification questions about plot and pacing for an outline, or framing and light for a scene.")
                                 + " Preserve accepted constraints. " + identity_instructions}, ensure_ascii=False, separators=(",", ":"))
            guidance = prepare_instructions("narrative_story_wizard", model, "Draft a reviewable visual storyboard.", context, schema)
            guidance["llm_guidance"]["prompt_sha256"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            prepared = {"version": 1, "model": model, "role": "narrative_story_wizard", "context": context,
                        "prompt": prompt, "system": guidance["system"], "schema": schema,
                        "options": {"num_ctx": 8192, "num_predict": 2048}, "llm_guidance": guidance["llm_guidance"],
                        "base_revision": session["revision"], "scope": scope, "scene_key": data.get("scene_key", ""),
                        "mode": mode, "scene_keys": [row["key"] for row in session["scenes"]]}
            if len(json.dumps(prepared, ensure_ascii=False).encode("utf-8")) > self.MAX_REQUEST_BYTES:
                raise ValueError("Prepared request exceeds 96 KiB. Select a smaller scope.")
            path = self._attempt_path(session_id, attempt_id)
            from zet.services.atomic_file_service import write_json_atomic
            path.mkdir(parents=True, exist_ok=True)
            write_json_atomic(path / "request.json", prepared)
            self._turns(session)[scope_key] = {"attempt_id": attempt_id, "scope": scope, "scene_key": data.get("scene_key", ""),
                                  "base_revision": session["revision"], "source_digest": sources["digest"],
                                  "status": "RUNNING", "questions": [], "proposal": {}, "retry_count": 0,
                                  "basis": self._scope_basis(session, scope, data.get("scene_key")),
                                  "model": model, "started_at": self._now()}
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)
        AIWorkflowService(self.app).submit(self.run_turn, [session_id, attempt_id], service="narrative_story_wizard",
                                           key="narrative_story_wizard_" + attempt_id,
                                           owner={"session_id": session_id, "attempt_id": attempt_id})
        return self.detail(session_id)

    @contextmanager
    def admission(self, session_id, attempt_id):
        session = self.repository.read(session_id)
        pending = self._find_turn(session, attempt_id)
        if pending.get("attempt_id") != attempt_id or pending.get("status") != "RUNNING":
            raise ValueError("Storyboard proposal is no longer active.")
        yield

    def run_turn(self, session_id, attempt_id):
        path = self._attempt_path(session_id, attempt_id)
        prepared = json.loads((path / "request.json").read_text(encoding="utf-8"))
        with self.admission(session_id, attempt_id):
            result, _ = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                prepared["model"], prepared["system"], prepared["prompt"], prepared["schema"],
                role=prepared["role"], render_context=prepared["context"],
                prepared_guidance=prepared["llm_guidance"], owner={"session_id": session_id, "attempt_id": attempt_id},
                task_type="narrative_story_wizard", options=prepared["options"])
        if (not isinstance(result, dict) or set(result) != {"questions", "proposal"}
                or not isinstance(result["questions"], list)
                or (result["proposal"] is not None and not isinstance(result["proposal"], dict))):
            raise ValueError("Storyboard model returned an invalid proposal envelope.")
        if prepared.get("mode") == "generate" and result["questions"]:
            raise ValueError("The model returned questions for a generation-only request. Try again or choose Interview me first.")
        if result["questions"] and result["proposal"] is not None:
            raise ValueError("Storyboard response mixed questions and a proposal.")
        if not result["questions"] and result["proposal"] is None:
            raise ValueError("Storyboard response needs a question or a proposal.")
        if len(result["questions"]) > 3 or any(not isinstance(q, str) or len(q.encode("utf-8")) > 4096 for q in result["questions"]):
            raise ValueError("Storyboard questions exceed the supported bounds.")
        if len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > 64 * 1024:
            raise ValueError("Storyboard response exceeds 64 KiB.")
        if result["proposal"]:
            if prepared["scope"] == "sequence":
                rows = result["proposal"].get("scenes", [])
                if not 1 <= len(rows) <= 24:
                    raise ValueError("Sequence proposal needs 1 to 24 scenes.")
                known = set(prepared.get("scene_keys", []))
                used = set()
                for row in rows:
                    key = row.get("key")
                    if not known or not key:
                        key = uuid4().hex
                    elif key not in known or key in used:
                        raise ValueError("Outline response used an unknown or repeated scene key.")
                    row["key"] = key
                    used.add(key)
            else:
                candidate = result["proposal"].get("scene")
                if not isinstance(candidate, dict):
                    raise ValueError("Scene proposal is missing its scene.")
                candidate["key"] = prepared["scene_key"]
                saved_scene = json.loads(prepared["prompt"])["selected_scene"]
                normalize_scene_proposal(candidate, saved_scene)
                from zet.services.narrative_storyboard_format import parse_storyboard
                parse_storyboard(json.dumps({"format":"zet-scene-storyboard","version":1,
                    "title":"Draft","brief":"","scenes":[candidate]},ensure_ascii=False))
        from zet.services.atomic_file_service import write_json_atomic
        write_json_atomic(path / "result.json", result)
        with self.repository.lock():
            session = self.repository.read(session_id)
            pending = self._find_turn(session, attempt_id)
            if pending.get("attempt_id") != attempt_id or pending.get("status") != "RUNNING":
                return
            pending.update(status="QUESTIONS" if result["questions"] else "REVIEW",
                           questions=result["questions"], proposal=result["proposal"])
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)

    def fail(self, session_id, attempt_id, error):
        with self.repository.lock():
            session = self.repository.read(session_id)
            pending = self._find_turn(session, attempt_id)
            if pending.get("attempt_id") != attempt_id or pending.get("status") != "RUNNING":
                return
            pending.update(status="FAILED", error=str(error)[:2048])
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)

    def retry(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "attempt_id"}:
            raise ValueError("Retry the failed storyboard attempt and revision.")
        from zet.services.atomic_file_service import write_json_atomic
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            pending = self._find_turn(session, data["attempt_id"])
            if data["revision"] != session["revision"] or data["attempt_id"] != pending.get("attempt_id") or pending.get("status") != "FAILED":
                raise ValueError("Only the current failed request can be retried.")
            if pending.get("retry_count", 0) >= 2:
                raise ValueError("This proposal reached its two-retry limit.")
            old_id = pending["attempt_id"]
            new_id = uuid4().hex
            old_path = self._attempt_path(session_id, old_id) / "request.json"
            request = json.loads(old_path.read_text(encoding="utf-8"))
            request["base_revision"] = session["revision"]
            new_path = self._attempt_path(session_id, new_id)
            new_path.mkdir(parents=True, exist_ok=True)
            write_json_atomic(new_path / "request.json", request)
            self._turns(session)[self._scope_key(pending["scope"],pending["scene_key"])] = {**pending, "attempt_id": new_id, "base_revision": session["revision"],
                                  "status": "RUNNING", "questions": [], "proposal": {}, "error": "",
                                  "retry_count": pending.get("retry_count", 0) + 1, "started_at": self._now()}
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)
        AIWorkflowService(self.app).submit(self.run_turn, [session_id, new_id], service="narrative_story_wizard",
            key="narrative_story_wizard_" + new_id, owner={"session_id": session_id, "attempt_id": new_id})
        return self.detail(session_id)

    def cancel(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "attempt_id"}:
            raise ValueError("Cancel the current storyboard request and revision.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            pending = self._find_turn(session, data["attempt_id"])
            if data["revision"] != session["revision"] or data["attempt_id"] != pending.get("attempt_id") or pending.get("status") not in {"RUNNING", "QUESTIONS"}:
                raise ValueError("Storyboard request changed before cancellation.")
            pending["status"] = "CANCELLED"
            session["revision"] += 1
            session["updated_at"] = self._now()
            self.repository.write(session)
        AIWorkflowService(self.app).cancel_matching(lambda row: row.get("service") == "narrative_story_wizard"
            and row.get("owner", {}).get("session_id") == session_id
            and row.get("owner", {}).get("attempt_id") == data["attempt_id"], reason="Storyboard proposal cancelled.")
        return self.detail(session_id)

    def resolve(self, session_id, data):
        if not isinstance(data, dict) or not {"revision", "attempt_id", "accept"} <= set(data) or set(data) - {"revision", "attempt_id", "accept", "changes"} or not isinstance(data["accept"], bool):
            raise ValueError("Resolve the current proposal and draft revision.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            pending = self._find_turn(session, data["attempt_id"])
            receipt = session.get("receipts", {}).get(data["attempt_id"])
            if receipt is not None:
                if receipt != data["accept"]:
                    raise ValueError("This proposal was already resolved differently.")
                return self.detail(session_id)
            if data["revision"] != session["revision"] or data["attempt_id"] != pending.get("attempt_id") or pending.get("status") != "REVIEW":
                raise ValueError("Proposal or draft changed. Refresh before resolving.")
            proposal = pending["proposal"]
            if data["accept"]:
                current_sources = self.context_preview(session_id, pending["scene_key"] if pending["scope"] == "scene" else None)
                if pending.get("basis") and not pending.get("legacy_context") and current_sources["digest"] != pending.get("source_digest"):
                    raise ValueError("Selected study or continuity context changed. Refresh context and request a new proposal.")
                if pending["scope"] == "sequence":
                    old = {row["key"]: row for row in session["scenes"]}
                    proposed = proposal.get("scenes")
                    if not isinstance(proposed, list) or not proposed:
                        raise ValueError("Sequence proposal needs at least one scene.")
                    keys = [row.get("key") for row in proposed if isinstance(row, dict)]
                    if len(keys) != len(proposed) or len(set(keys)) != len(keys):
                        raise ValueError("Sequence proposal has invalid or duplicate scene keys.")
                    changes = data.get("changes")
                    if changes is None:
                        if set(old) - set(keys):
                            raise ValueError("Review scene removals individually before applying this outline.")
                        changes = [f"move:{key}" if key in old else f"add:{key}" for key in keys]
                        session["title"] = proposal.get("title", session["title"])
                        session["brief"] = proposal.get("brief", session["brief"])
                    allowed = {f"{kind}:{key}" for kind, pool in
                               (("add", set(keys) - set(old)), ("edit", set(keys) & set(old)),
                                ("move", set(keys) & set(old)), ("remove", set(old) - set(keys))) for key in pool}
                    if not isinstance(changes, list) or any(not isinstance(item, str) or item not in allowed for item in changes):
                        raise ValueError("Choose individual changes from the current outline.")
                    chosen = set(changes)
                    for key in list(old):
                        if f"remove:{key}" in chosen:
                            self._delete_scene(session, key)
                    order = [row["key"] for row in session["scenes"]]
                    available = {row["key"]: row for row in session["scenes"]}
                    proposed_positions = {key: index for index, key in enumerate(keys)}
                    for row in proposed:
                        key = row["key"]
                        if f"edit:{key}" in chosen:
                            available[key].update(title=row["title"], intent=row.get("intent", ""))
                        if f"add:{key}" in chosen:
                            available[key] = {**row, "elements": [], "backdrop": {}, "groups": [], "assembly": {}}
                        if f"move:{key}" in chosen or f"add:{key}" in chosen:
                            if key in order:
                                order.remove(key)
                            order.insert(min(proposed_positions[key], len(order)), key)
                    session["scenes"] = [available[key] for key in order]
                else:
                    candidate = proposal.get("scene")
                    if not isinstance(candidate, dict) or candidate.get("key") != pending["scene_key"]:
                        raise ValueError("Scene proposal must retain the selected local scene key.")
                    from zet.services.narrative_storyboard_format import parse_storyboard
                    parse_storyboard(json.dumps({"format":"zet-scene-storyboard","version":1,"title":session["title"],"brief":session["brief"],"scenes":[candidate]},ensure_ascii=False))
                    index = next(i for i,row in enumerate(session["scenes"]) if row["key"]==pending["scene_key"])
                    changes = data.get("changes")
                    if changes is None:
                        session["scenes"][index] = candidate
                    else:
                        current = session["scenes"][index]
                        if not isinstance(changes, list) or any(not isinstance(item, str) or item == "key" or item not in current.keys() | candidate.keys() for item in changes):
                            raise ValueError("Choose individual scene fields from the current proposal.")
                        for field in changes:
                            if field in candidate:
                                current[field] = candidate[field]
                            else:
                                current.pop(field, None)
                    current = session["scenes"][index]
                    review = session.get("publication_review", {})
                    element_keys = {element["key"] for element in current.get("elements", [])}
                    linked_keys = {row["element_key"] for row in review.get("elements", [])
                                   if row["scene_key"] == current["key"]}
                    binding = review.get("continuity", {}).get("scenes", {}).get(current["key"], {})
                    linked_keys.update(binding.get("bindings", {}).values())
                    if linked_keys - element_keys:
                        raise ValueError("These changes would remove elements with saved study links, visual references or continuity bindings. Keep the elements or clear their mappings first.")
                    if any(set(group["members"]) - element_keys for group in current.get("groups", [])):
                        raise ValueError("The chosen elements and interaction groups do not fit together. Select both changes or keep their existing combination.")
            pending["status"] = "ACCEPTED" if data["accept"] else "REJECTED"
            pending["proposal"] = {}
            session.setdefault("receipts", {})[data["attempt_id"]] = data["accept"]
            self._update_draft(session)
        return self.detail(session_id)

    def answer(self, session_id, data):
        if not isinstance(data, dict) or not {"revision", "attempt_id", "answer"} <= set(data) or set(data) - {"revision", "attempt_id", "answer", "share"}:
            raise ValueError("Answer the current storyboard questions and revision.")
        answer = data["answer"]
        if not isinstance(answer, str) or not answer.strip() or len(answer.encode("utf-8")) > 8192:
            raise ValueError("Enter an answer up to 8 KiB.")
        with self.repository.lock():
            session = self.repository.read(session_id)
            self._editable(session)
            pending = self._find_turn(session, data["attempt_id"])
            if data["revision"] != session["revision"] or data["attempt_id"] != pending.get("attempt_id") or pending.get("status") != "QUESTIONS":
                raise ValueError("Questions or draft changed. Refresh before answering.")
            scope_key = self._scope_key(pending["scope"], pending["scene_key"])
            history = session.setdefault("interviews", {}).setdefault(scope_key, [])
            if len(history) >= 8:
                raise ValueError("This drafting conversation reached its eight-answer limit. Start a fresh proposal.")
            scope, scene_key = pending["scope"], pending["scene_key"]
            questions = list(pending["questions"])
            pending["status"] = "ANSWERED"
            history.append({"questions": questions, "answer": answer.strip()})
            if data.get("share") is True and answer.strip() not in session["constraints"]:
                session["constraints"].append(answer.strip())
            model = pending.get("model")
            self._update_draft(session)
            revision = session["revision"]
        return self.generate(session_id, {"revision": revision, "scope": scope, "scene_key": scene_key,
            "model": model, "mode": "generate",
            "direction": "Questions: " + json.dumps(questions, ensure_ascii=False) + "\nAnswers to your questions: " + answer.strip()})
