"""Independent, atomic storage; no legacy story templates or pipeline records."""
from dataclasses import asdict
from contextvars import ContextVar
import json
from pathlib import Path
import re
import shutil

from zet.services.workflow_storage import file_lock
from zet.services.library_reference_service import read_library_json, write_library_json

_revision_write_owner = ContextVar("narrative_revision_write_owner", default=None)


class NarrativeRepository:
    def __init__(self, library_root: str | Path):
        self.library_root = Path(library_root).resolve()
        self.root = self.library_root / "NarrativeStories"
        self.usage_provider = None

    def lock(self):
        return file_lock(self.root / ".workflow.lock")

    def folder(self, story: str, scene: str = "", target: str = "") -> Path:
        parts = []
        for value in (story, scene, target):
            if value:
                if not re.fullmatch(r"[a-f0-9]{32}", value):
                    raise ValueError("Invalid narrative record ID.")
                parts.append(value)
        return self.root.joinpath(*parts)

    def path(self, story: str, scene: str = "", target: str = "") -> Path:
        return self.folder(story, scene, target) / ("target.json" if target else "scene.json" if scene else "story.json")

    def read(self, story: str, scene: str = "", target: str = "") -> dict:
        path = self.path(story, scene, target)
        # Coordinate readers with atomic replacements, which can briefly deny reads on Windows.
        with self.lock():
            library = self.usage_provider() if self.usage_provider else None
            if library and target:
                from zet.services.workflow_lock_journal import recover
                recover(path, library, lambda data: self.write(data, story, scene, target))
            if not path.is_file():
                raise KeyError("Narrative record not found.")
            record = read_library_json(path, self.library_root)
        if target:
            if record.get("board_version") != 2:
                raise ValueError("Legacy Narrative image board requires migration; run zet.scripts.migrate_narrative_image_board.")
            from zet.models.narrative import NarrativeTarget
            from zet.services.narrative_reference_service import normalize_backdrop
            normalize_backdrop(record)
            record["universe_style_variant"] = record.get("universe_style_variant") or "canonical"
            for key, value in asdict(NarrativeTarget(record["title"], record["kind"])).items():
                if key == "assembly_mode" and record["kind"] == "assembly":
                    value = "harmonize_composite"
                record.setdefault(key, value)
            if record["kind"] == "assembly":
                for layer in record["layers"]:
                    layer.setdefault("opacity", 1)
        elif scene:
            from zet.models.narrative import NarrativeScene
            # The new-scene default must not change older implicit canvases.
            record.setdefault("canvas", "16:9")
            # Existing scenes keep their authored style until explicitly switched.
            record.setdefault("use_universe_style", False)
            record["universe_style_variant"] = record.get("universe_style_variant") or "canonical"
            for key, value in asdict(NarrativeScene(record["title"])).items():
                record.setdefault(key, value)
            for element in record["elements"]:
                element.setdefault("reference_key", "")
        else:
            record.setdefault("source_provenance", {})
            record.setdefault("scene_text_style_override", {})
            record.setdefault("revision", 1)
        return record

    def write(self, record, story: str, scene: str = "", target: str = "") -> dict:
        self._check_revision_owner(story)
        data = record if isinstance(record, dict) else asdict(record)
        path = self.path(story, scene, target)
        library = self.usage_provider() if self.usage_provider else None
        if library is None:
            write_library_json(path, data, self.library_root)
        else:
            library.image_usages.write_consumer(path, data, lambda: write_library_json(path, data, self.library_root))
        return data

    def stories(self) -> list[dict]:
        return [read_library_json(path, self.library_root) for path in sorted(self.root.glob("*/story.json"))]

    def delete(self, story: str, scene: str = "", target: str = "") -> None:
        self._check_revision_owner(story)
        self.read(story, scene, target)
        folder = self.folder(story, scene, target).resolve()
        if not folder.is_relative_to(self.root) or folder == self.root:
            raise ValueError("Deletion must stay inside narrative storage.")
        shutil.rmtree(folder)

    def revision_write(self, story: str, revision_id: str):
        """Authorize only the active revision executor to mutate a reserved story."""
        from contextlib import contextmanager

        @contextmanager
        def scope():
            token = _revision_write_owner.set((str(self.library_root), story, revision_id))
            try:
                yield
            finally:
                _revision_write_owner.reset(token)

        return scope()

    def _check_revision_owner(self, story):
        marker = self.library_root / "_state" / "NarrativeRevisions" / f"{story}.active.json"
        if not marker.is_file():
            return
        owner = _revision_write_owner.get()
        if owner and owner[:2] == (str(self.library_root), story):
            return
        try:
            active = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError("The active Narrative revision marker is unreadable; preserve the story for recovery.") from exc
        revision_id = active.get("revision_id", "") if isinstance(active, dict) else ""
        raise ValueError(f"Narrative authoring is reserved by revision {revision_id}; resume or keep its applied work first.")
