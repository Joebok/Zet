"""Portable universe-owned question chat records."""
from pathlib import Path

from zet.services.atomic_file_service import read_json, write_json_atomic
from zet.services.workflow_storage import file_lock


class GeneralChatRepository:
    def __init__(self, root: str | Path, universe_id: str):
        self.root = Path(root).resolve()
        self.universe_id = str(universe_id)
        self.record_path = self.root / "conversation.json"

    def lock(self):
        return file_lock(self.root / ".conversation.lock")

    def read(self):
        try:
            value = read_json(self.record_path)
        except FileNotFoundError:
            value = {"version": 1, "universe_id": self.universe_id, "generation": 0,
                     "revision": 0, "messages": [], "active": None}
        if value.get("version") != 1 or value.get("universe_id") != self.universe_id:
            raise ValueError("General chat belongs to another universe or has an unsupported version.")
        return value

    def write(self, value):
        if value.get("universe_id") != self.universe_id:
            raise ValueError("General chat universe does not match its storage owner.")
        write_json_atomic(self.record_path, value)
