"""Universe-owned, single-use pending video exports."""
import json
from pathlib import Path

from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock


class StoryAnimationVideoScheduleRepository:
    def __init__(self, app):
        self.app = app
        self.path = Path(app.config.base_library_path) / "_state/DowntimeVideo/exports.json"

    @property
    def universe(self):
        return self.app.universe_id

    def locked(self):
        return file_lock(self.path.with_suffix(".lock"))

    def read(self):
        if not self.path.exists():
            return {}
        value = json.loads(self.path.read_text(encoding="utf-8"))
        if value.get("version") != 1 or value.get("universe_id") != self.universe:
            raise ValueError("Video schedules do not belong to this universe.")
        return value["exports"]

    def write(self, rows):
        write_json_atomic(self.path, {"version": 1, "universe_id": self.universe, "exports": rows})
