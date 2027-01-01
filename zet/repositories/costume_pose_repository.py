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
            exists = path.is_file()
            current = read_json(path) if exists else self.empty(scope)
            if current.get("revision") != expected_revision or (exists and current.get("pose_id") != record.get("pose_id")):
                raise ValueError("Poses changed. Refresh and try again.")
            record["revision"] = expected_revision + 1
            write_json_atomic(path, record)
            return record

    def rename_outfit(self, character, phase, old_costume, new_costume, *, old_outerwear="", new_outerwear=""):
        """Move saved pose work with a renamed costume or outerwear identity."""
        old_path, new_path = self.validate_rename_outfit(
            character, phase, old_costume, new_costume,
            old_outerwear=old_outerwear, new_outerwear=new_outerwear)
        if not old_path.exists() or old_path == new_path:
            return
        from json import loads
        from zet.services.atomic_file_service import write_json_atomic
        old_path.rename(new_path)
        old_text, new_text = str(old_path.resolve()), str(new_path.resolve())
        catalog = self.library_root / "catalog.sqlite3"
        if catalog.is_file():
            from zet.repositories.entity_library_repository import EntityLibraryRepository
            old_prefix = old_path.resolve().relative_to(self.library_root).as_posix() + "/"
            new_prefix = new_path.resolve().relative_to(self.library_root).as_posix() + "/"
            with EntityLibraryRepository(catalog).transaction() as connection:
                connection.execute(
                    "UPDATE assets SET lock_path=? || substr(lock_path,length(?)+1) "
                    "WHERE lock_owner LIKE ? AND substr(lock_path,1,length(?))=?",
                    (new_prefix, old_prefix, '%costume-pose%', old_prefix, old_prefix),
                )
        for pose_path in new_path.rglob("poses.json"):
            record = loads(pose_path.read_text(encoding="utf-8"))
            if old_costume != new_costume:
                record["scope"]["costume"] = new_costume
            if old_outerwear != new_outerwear:
                record["scope"]["outerwear"] = new_outerwear

            def update(value):
                if isinstance(value, dict):
                    return {key: update(item) for key, item in value.items()}
                if isinstance(value, list):
                    return [update(item) for item in value]
                if isinstance(value, str):
                    return value.replace(old_text, new_text)
                return value

            write_json_atomic(pose_path, update(record))

    def validate_rename_outfit(self, character, phase, old_costume, new_costume, *,
                               old_outerwear="", new_outerwear=""):
        """Validate a costume or outerwear Pose move without changing saved state."""
        from json import loads
        old_path = self.path(character, phase, old_costume, old_outerwear).parent
        new_path = self.path(character, phase, new_costume, new_outerwear).parent
        if not old_outerwear:
            old_path, new_path = old_path.parent, new_path.parent
        if not old_path.exists() or old_path == new_path:
            return old_path, new_path
        if new_path.exists():
            raise ValueError("A Costume Pose workspace already exists at the rename destination.")
        for pose_path in old_path.rglob("poses.json"):
            if pose_path.with_suffix(".inventory-journal").is_file():
                raise ValueError("Recover pending Costume Pose publications before renaming.")
            try:
                record = loads(pose_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ValueError(f"Cannot read Costume Pose state: {pose_path}") from exc
            for pair in (record.get("pairs") or {}).values():
                if (any(candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
                        for candidate in (pair.get("candidates") or {}).values())
                        or (pair.get("review") or {}).get("status") == "RUNNING"):
                    raise ValueError("Wait for Costume Pose renders and reviews to finish before renaming.")
        return old_path, new_path
