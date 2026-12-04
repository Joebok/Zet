"""Universe-owned, single-use requests to fill Candidate Boards."""
import json
from pathlib import Path
from uuid import uuid4

from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock


class DowntimeRenderRepository:
    def __init__(self, app):
        self.universe = app.universe_id
        self.path = Path(app.config.base_library_path) / "_state/DowntimeRendering/boards.json"

    def locked(self):
        return file_lock(self.path.with_suffix(".lock"))

    def read(self):
        try:
            value = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        if value.get("version") != 1 or value.get("universe_id") != self.universe:
            raise ValueError("Downtime enrollment does not belong to this universe.")
        return value["boards"]

    def write(self, boards):
        write_json_atomic(self.path, {"version": 1, "universe_id": self.universe, "boards": boards})

    @staticmethod
    def key(identity):
        return json.dumps(identity, sort_keys=True, separators=(",", ":"))

    def set(self, identity, enabled, label=""):
        key = self.key(identity)
        with self.locked():
            boards = self.read()
            if enabled and key not in boards:
                boards[key] = {"identity": identity, "label": label, "enrollment_id": uuid4().hex}
            elif not enabled:
                boards.pop(key, None)
            self.write(boards)
        return {"enabled": enabled}
