"""Universe-scoped session and receipt files for reviewed Narrative revisions."""
from pathlib import Path
import re

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock


class NarrativeRevisionRepository:
    def __init__(self, library_root):
        self.root = Path(library_root).resolve() / "_state" / "NarrativeRevisions"

    def lock(self):
        return file_lock(self.root / ".workflow.lock")

    @staticmethod
    def _id(value):
        if not isinstance(value, str) or not re.fullmatch(r"[a-f0-9]{32}", value):
            raise ValueError("Invalid Narrative revision identity.")
        return value

    def folder(self, story_id, revision_id):
        story_id, revision_id = self._id(story_id), self._id(revision_id)
        root = (self.root / story_id).resolve()
        path = (root / revision_id).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Revision path is outside its story.")
        return path

    def active_path(self, story_id):
        return self.root / (self._id(story_id) + ".active.json")

    def read_active(self, story_id):
        try:
            value = read_json(self.active_path(story_id))
        except FileNotFoundError:
            return None
        if not isinstance(value, dict) or value.get("story_id") != story_id or not isinstance(value.get("revision_id"), str):
            raise ValueError("The active Narrative revision marker is invalid; preserve it for recovery.")
        self._id(value["revision_id"])
        return value

    def read_pending_apply(self, story_id):
        """Find an apply whose intent was saved before a crash lost its marker."""
        root = self.root / self._id(story_id)
        if not root.is_dir():
            return None
        for folder in root.iterdir():
            if not folder.is_dir() or not re.fullmatch(r"[a-f0-9]{32}", folder.name):
                continue
            receipt = self.read_apply(story_id, folder.name)
            if receipt and receipt.get("status") in {"applying", "recovery_required"}:
                return {"story_id": story_id, "revision_id": folder.name, "status": receipt["status"]}
        return None

    def write_active(self, story_id, revision_id):
        write_json_atomic(self.active_path(story_id), {"story_id": story_id, "revision_id": revision_id})

    def clear_active(self, story_id, revision_id):
        marker = self.read_active(story_id)
        if marker and marker["revision_id"] == revision_id:
            self.active_path(story_id).unlink(missing_ok=True)

    def read(self, story_id, revision_id):
        path = self.folder(story_id, revision_id) / "session.json"
        try:
            value = read_json(path)
        except FileNotFoundError as exc:
            raise KeyError("Narrative revision not found.") from exc
        if (not isinstance(value, dict) or value.get("version") != 1 or value.get("id") != revision_id
                or value.get("story_id") != story_id):
            raise ValueError("Narrative revision owner or version is invalid.")
        return value

    def write(self, value):
        if value.get("version") != 1:
            raise ValueError("Unsupported Narrative revision version.")
        write_json_atomic(self.folder(value["story_id"], value["id"]) / "session.json", value)

    def list(self, story_id):
        root = self.root / self._id(story_id)
        if not root.is_dir():
            return []
        rows = []
        for folder in root.iterdir():
            if not folder.is_dir() or not re.fullmatch(r"[a-f0-9]{32}", folder.name):
                continue
            try:
                value = self.read(story_id, folder.name)
            except (KeyError, ValueError, OSError):
                continue
            row = {k: value.get(k) for k in ("id", "scope", "scene_id", "target_id", "status", "revision", "created_at")}
            receipt = self.read_apply(story_id, folder.name)
            row["apply_status"] = receipt.get("status") if receipt else None
            active = self.read_active(story_id)
            row["active"] = bool((active and active["revision_id"] == folder.name)
                                  or row["apply_status"] in {"applying", "recovery_required"})
            rows.append(row)
        return sorted(rows, key=lambda row: row.get("created_at", ""), reverse=True)

    def read_apply(self, story_id, revision_id):
        path = self.folder(story_id, revision_id) / "apply.json"
        try:
            value = read_json(path)
        except FileNotFoundError:
            return None
        if not isinstance(value, dict) or value.get("revision_id") != revision_id or value.get("story_id") != story_id:
            raise ValueError("Narrative revision receipt is invalid; preserve it for recovery.")
        return value

    def write_apply(self, value):
        write_json_atomic(self.folder(value["story_id"], value["revision_id"]) / "apply.json", value)
