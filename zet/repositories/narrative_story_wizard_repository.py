"""Universe-bound storage for resumable storyboard wizard sessions."""
import json
from pathlib import Path
import re

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock
from zet.services.narrative_story_wizard_contract import MAX_SESSION_BYTES


class NarrativeStoryWizardRepository:
    def __init__(self, library_root, universe_id):
        self.root = (Path(library_root).resolve() / "NarrativeStoryWizards").resolve()
        self.universe_id = str(universe_id)

    def lock(self):
        return file_lock(self.root / ".wizard.lock")

    def folder(self, session_id):
        if not isinstance(session_id, str) or not re.fullmatch(r"[a-f0-9]{32}", session_id):
            raise ValueError("Invalid story wizard session ID.")
        path = (self.root / session_id).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Story wizard path is outside this universe.")
        return path

    def path(self, session_id):
        return self.folder(session_id) / "session.json"

    def read(self, session_id):
        try:
            value = read_json(self.path(session_id))
        except FileNotFoundError as exc:
            raise KeyError("Story wizard draft not found.") from exc
        if (not isinstance(value, dict) or value.get("version") not in (1, 2)
                or value.get("id") != session_id
                or value.get("universe_id") != self.universe_id):
            raise ValueError("Story wizard draft belongs to another universe or has an unsupported version.")
        return value

    def write(self, value):
        if value.get("universe_id") != self.universe_id or value.get("version") not in (1, 2):
            raise ValueError("Story wizard owner or version does not match this universe.")
        if len(json.dumps(value, ensure_ascii=False).encode("utf-8")) > MAX_SESSION_BYTES:
            raise ValueError("Story wizard draft exceeds 2 MiB.")
        write_json_atomic(self.path(value["id"]), value)

    def list(self):
        if not self.root.is_dir():
            return []
        rows = []
        for folder in self.root.iterdir():
            if not folder.is_dir() or not re.fullmatch(r"[a-f0-9]{32}", folder.name):
                continue
            try:
                row = self.read(folder.name)
            except (KeyError, ValueError, OSError):
                continue
            summary = {key: row.get(key) for key in ("id", "title", "stage", "revision", "updated_at")}
            states = {"QUESTIONS": 0, "REVIEW": 1, "RUNNING": 2, "FAILED": 3}
            turns = list(row.get("turns", {}).values())
            pending = row.get("pending") or min(turns, key=lambda turn: states.get(turn.get("status"), 4), default={})
            summary.update(lifecycle=row.get("lifecycle", "active"),
                           pending_status=pending.get("status"),
                           question=next(iter(pending.get("questions") or []), "")[:180],
                           story_id=(row.get("publication") or {}).get("story_id"))
            rows.append(summary)
        return sorted(rows, key=lambda row: row.get("updated_at", ""), reverse=True)
