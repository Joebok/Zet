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
        return self._normalize(record, scene, target)

    def revision_read(self, story: str, scene: str = "", target: str = "") -> dict:
        """Read normalized authoring state without recovering or writing journals."""
        path = self.path(story, scene, target)
        with self.lock():
            if not path.is_file():
                raise KeyError("Narrative record not found.")
            record = read_library_json(path, self.library_root)
        return self._normalize(record, scene, target)

    def _normalize(self, record: dict, scene: str, target: str) -> dict:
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
                element.setdefault("asset_id", "")
                element.setdefault("study_id", "")
                element.setdefault("study_binding_revision", 0)
                element.setdefault("reference_role", "appearance")
        else:
            record.setdefault("source_provenance", {})
            record.setdefault("scene_text_style_override", {})
            record.setdefault("revision", 1)
        return record

    def revision_projection(self, story: str, scene: str, target: str) -> dict:
        """Read saved authoring fields for revision preview without target recovery side effects."""
        return self.revision_read(story, scene, target)

    def write(self, record, story: str, scene: str = "", target: str = "") -> dict:
        data = record if isinstance(record, dict) else asdict(record)
        path = self.path(story, scene, target)
        # Serialize the reservation check with marker publication and all other
        # Narrative mutations. A check outside this lock could race an apply.
        with self.lock():
            self._check_revision_owner(story)
            library = self.usage_provider() if self.usage_provider else None
            if library is None:
                write_library_json(path, data, self.library_root)
            else:
                library.image_usages.write_consumer(path, data, lambda: write_library_json(path, data, self.library_root))
        return data

    def stories(self) -> list[dict]:
        return [read_library_json(path, self.library_root) for path in sorted(self.root.glob("*/story.json"))]

    def delete(self, story: str, scene: str = "", target: str = "") -> None:
        with self.lock():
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

    def ensure_writable(self, story: str) -> None:
        """Reject work reserved by an interrupted revision before side effects."""
        with self.lock():
            self._check_revision_owner(story)

    def _check_revision_owner(self, story):
        marker = self.library_root / "_state" / "NarrativeRevisions" / f"{story}.active.json"
        owner = _revision_write_owner.get()
        revision_id = ""
        if marker.is_file():
            try:
                active = json.loads(marker.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise ValueError("The active Narrative revision marker is unreadable; preserve the story for recovery.") from exc
            revision_id = active.get("revision_id", "") if isinstance(active, dict) else ""
            if (not isinstance(active, dict) or active.get("story_id") != story
                    or not isinstance(revision_id, str) or not re.fullmatch(r"[a-f0-9]{32}", revision_id)):
                raise ValueError("The active Narrative revision marker is invalid; preserve the story for recovery.")
        else:
            from zet.repositories.narrative_revision_repository import NarrativeRevisionRepository
            pending = NarrativeRevisionRepository(self.library_root).read_pending_apply(story)
            revision_id = pending.get("revision_id", "") if pending else ""
        if not revision_id:
            return
        if owner and owner == (str(self.library_root), story, revision_id):
            return
        raise ValueError(f"Narrative authoring is reserved by revision {revision_id}; resume or keep its applied work first.")
