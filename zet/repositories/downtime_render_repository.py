"""Universe-owned, single-use requests to fill Candidate Boards."""
import json
from pathlib import Path
from uuid import uuid4

from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock


class DowntimeRenderRepository:
    def __init__(self, app):
        self._bind(app.universe_id, app.config.base_library_path)

    @classmethod
    def for_library(cls, universe_id, base_library_path):
        """Bind the repository to an explicit universe and library root."""
        repository = cls.__new__(cls)
        repository._bind(universe_id, base_library_path)
        return repository

    def _bind(self, universe_id, base_library_path):
        self.universe = str(universe_id)
        self.path = Path(base_library_path) / "_state/DowntimeRendering/boards.json"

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

    def renamed_template_identities(self, boards, character, phase, old_slug, new_slug):
        """Return enrollment rows rebound to a renamed base or outerwear template."""
        moves = {}
        destinations = set()
        for old_key, row in boards.items():
            identity = row.get("identity") if isinstance(row, dict) else None
            if (not isinstance(identity, dict) or identity.get("kind") != "character"
                    or identity.get("pipeline") != "costume-dressing"
                    or identity.get("character") != character or identity.get("phase") != phase):
                continue
            updated = dict(identity)
            changed = False
            for field in ("costume", "outerwear"):
                if updated.get(field) == old_slug:
                    updated[field] = new_slug
                    changed = True
            if changed:
                new_key = self.key(updated)
                if new_key != old_key:
                    moves[old_key] = (new_key, {**row, "identity": updated})
                    destinations.add(new_key)

        if len(destinations) != len(moves):
            raise ValueError("The rename would combine Downtime enrollments for different Dressing boards.")
        sources = set(moves)
        if any(key in boards and key not in sources for key in destinations):
            raise ValueError("A conflicting Downtime enrollment already exists for the renamed Dressing board.")

        updated_boards = dict(boards)
        for old_key in moves:
            updated_boards.pop(old_key)
        for new_key, row in moves.values():
            updated_boards[new_key] = row
        return updated_boards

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

    def disable_snapshot(self, entries):
        """Remove only the enrollments the user actually saw, atomically per universe."""
        counts = {"disabled": 0, "absent": 0, "changed": 0}
        with self.locked():
            boards = self.read()
            for key, enrollment_id in entries.items():
                row = boards.get(key)
                if row is None:
                    counts["absent"] += 1
                elif row["enrollment_id"] != enrollment_id:
                    counts["changed"] += 1
                else:
                    boards.pop(key)
                    counts["disabled"] += 1
            if counts["disabled"]:
                self.write(boards)
        return counts
