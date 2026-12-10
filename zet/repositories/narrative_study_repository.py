"""Atomic, universe-bound storage for narrative study records."""
from pathlib import Path
import re

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock


class NarrativeStudyRepository:
    def __init__(self, library_root, universe_id):
        self.library_root = Path(library_root).resolve()
        self.root = self.library_root / "NarrativeStudies"
        self.universe_id = str(universe_id)

    def lock(self):
        return file_lock(self.root / ".studies.lock")

    def path(self, study_id):
        if not isinstance(study_id, str) or not re.fullmatch(r"[a-f0-9]{32}", study_id):
            raise ValueError("Invalid narrative study ID.")
        path = self.root / study_id / "study.json"
        if not path.resolve().is_relative_to(self.root.resolve()):
            raise ValueError("Study path is outside this universe.")
        return path

    def read(self, study_id):
        try:
            record = read_json(self.path(study_id))
        except FileNotFoundError as exc:
            raise KeyError("Narrative study not found.") from exc
        if (not isinstance(record, dict) or record.get("version") != 1
                or record.get("id") != study_id or record.get("universe_id") != self.universe_id):
            raise ValueError("Narrative study belongs to another universe or has an unsupported record version.")
        return record

    def write(self, record):
        if record.get("universe_id") != self.universe_id or record.get("version") != 1:
            raise ValueError("Narrative study owner or version does not match this repository.")
        write_json_atomic(self.path(record["id"]), record)
