"""Resumable, reviewed storyboard drafts with portable version-1 export."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from uuid import uuid4

from zet.repositories.narrative_story_wizard_repository import NarrativeStoryWizardRepository
from zet.services.narrative_story_wizard_contract import digest, storyboard, validate_session


class NarrativeStoryWizardService:
    def __init__(self, app):
        self.app = app
        self.repository = NarrativeStoryWizardRepository(app.config.base_library_path, app.universe_id)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def list(self):
        return self.repository.list()

    def create(self, data):
        if not isinstance(data, dict) or set(data) - {"title", "brief"}:
            raise ValueError("Story wizard draft contains unsupported fields.")
        now = self._now()
        value = {"version": 1, "id": uuid4().hex, "universe_id": self.app.universe_id,
                 "revision": 1, "stage": "brief", "title": data.get("title", "Untitled story"),
                 "brief": data.get("brief", ""), "constraints": [], "questions": [],
                 "scenes": [], "sources": {"studies": [], "story": "", "scene_mappings": {}},
                 "pending": None, "receipts": {}, "created_at": now, "updated_at": now}
        validate_session(value)
        self.repository.write(value)
        return self.detail(value["id"])

    def detail(self, session_id):
        value = self.repository.read(session_id)
        return {**value, "export_digest": digest(storyboard(value)),
                "validation": self.validate(value["id"])}

    def save(self, session_id, data):
        if not isinstance(data, dict) or set(data) != {"revision", "title", "brief", "constraints", "scenes", "sources"}:
            raise ValueError("Save the current story wizard fields and revision.")
        with self.repository.lock():
            value = self.repository.read(session_id)
            if data["revision"] != value["revision"]:
                raise ValueError("Story wizard changed. Reload and reconcile your edits before saving.")
            draft = deepcopy(value)
            for key in ("title", "brief", "constraints", "scenes", "sources"):
                draft[key] = deepcopy(data[key])
            validate_session(draft)
            draft["revision"] += 1
            draft["stage"] = "draft" if draft["scenes"] else "brief"
            draft["updated_at"] = self._now()
            if draft.get("pending"):
                draft["pending"] = {**draft["pending"], "status": "STALE"}
            self.repository.write(draft)
        return self.detail(session_id)

    def validate(self, session_id):
        value = self.repository.read(session_id)
        issues = []
        if not value["title"].strip():
            issues.append("Enter a story title.")
        if not value["scenes"]:
            issues.append("Add and develop at least one scene.")
        else:
            try:
                validate_session(value, complete=True)
            except ValueError as exc:
                issues.append(str(exc))
        keys = {scene["key"] for scene in value["scenes"]}
        for key, source in value["sources"].get("scene_mappings", {}).items():
            if key not in keys or not isinstance(source, dict):
                issues.append("Source continuity mappings must refer to saved wizard scenes.")
        return {"valid": not issues, "issues": issues}

    def preview(self, session_id, revision):
        value = self.repository.read(session_id)
        if revision != value["revision"]:
            raise ValueError("Story wizard changed. Refresh the preview.")
        validation = self.validate(session_id)
        if not validation["valid"]:
            return {"valid": False, **validation}
        raw = json.dumps(storyboard(value), ensure_ascii=False, indent=2) + "\n"
        return self.app.narrative_storyboard_import_service.preview(raw)

    def export(self, session_id, revision):
        value = self.repository.read(session_id)
        if revision != value["revision"]:
            raise ValueError("Story wizard changed. Refresh and review before exporting.")
        validation = self.validate(session_id)
        if not validation["valid"]:
            raise ValueError("Complete the storyboard before exporting: " + " ".join(validation["issues"]))
        return json.dumps(storyboard(value), ensure_ascii=False, indent=2) + "\n"
