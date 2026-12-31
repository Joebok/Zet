"""Versioned Poses records owned by one universe library."""
from pathlib import Path
from urllib.parse import quote

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock


class CostumePoseRepository:
    def __init__(self, library_root, universe_id):
        self.library_root = Path(library_root).resolve()
        self.universe_id = str(universe_id)
        self.root = self.library_root / "_state" / "CostumePoses"

    def path(self, character, phase, costume, outerwear=""):
        root = self.root.resolve()
        parts = (character, phase, costume, outerwear or "_")
        path = root.joinpath(*(quote(str(part), safe="-_.") for part in parts))
        if not path.resolve().is_relative_to(root):
            raise ValueError("Pose workspace escapes its universe.")
        return path / "poses.json"

    @staticmethod
    def empty(scope):
        from uuid import uuid4
        return {"schema_version": 1, "pose_id": uuid4().hex, "revision": 0,
                "scope": dict(scope), "pairs": {}}

    def read(self, character, phase, costume, outerwear=""):
        path = self.path(character, phase, costume, outerwear)
        with file_lock(path.with_suffix(".lock")):
            if not path.is_file():
                return self.empty({"universe_id": self.universe_id, "character": character,
                    "phase": phase, "costume": costume, "outerwear": outerwear})
            value = read_json(path)
            expected = {"universe_id": self.universe_id, "character": character,
                "phase": phase, "costume": costume, "outerwear": outerwear}
            if value.get("schema_version") != 1 or value.get("scope") != expected:
                raise ValueError("Pose workspace scope does not match its location.")
            return value

    def save(self, record, expected_revision):
        scope = record["scope"]
        path = self.path(scope["character"], scope["phase"], scope["costume"], scope.get("outerwear", ""))
        with file_lock(path.with_suffix(".lock")):
            current = read_json(path) if path.is_file() else self.empty(scope)
            if current.get("revision") != expected_revision or current.get("pose_id") != record.get("pose_id"):
                raise ValueError("Poses changed. Refresh and try again.")
            record["revision"] = expected_revision + 1
            write_json_atomic(path, record)
            return record
