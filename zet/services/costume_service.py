from __future__ import annotations

import hashlib
import json
from contextlib import ExitStack
import re
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from zet.models.asset import Asset
from zet.models.costume import Costume
from zet.repositories.asset_repository import AssetRepository
from zet.services.path_service import PathService
from zet.services.turnaround_views import TURNAROUND_VIEW_ORDER
from Scripts.Compile_Character_Template import TemplateCompileError, load_template_sections, parse_template_sections_with_sources
from zet.services.character_container_identity import template_containers, container_path as identity_path

from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock
from zet.services.local_asset_source_service import LocalAssetSourceService
from zet.services.view_conditioning_service import ViewConditioningError


@dataclass(frozen=True)
class CostumeCreateResult:
    """Describe a newly saved costume and its generated assets."""
    costume: Costume
    assets: list[Asset]


@dataclass(frozen=True)
class CostumeUpdateResult:
    """Describe an updated costume and affected Costume-Dressing assets."""
    costume: Costume
    assets: list[Asset]


class CostumeServiceError(Exception):
    """Report costume workflow failures."""


class CostumeService:
    """Manage costume templates and related Costume-Dressing assets."""

    def __init__(self, asset_repository: AssetRepository, path_service: PathService,
                 local_sources: LocalAssetSourceService | None = None):
        """Create a costume service."""
        self.asset_repository = asset_repository
        self.path_service = path_service
        self.local_sources = local_sources

    def _timestamp(self) -> str:
        """Return an ISO timestamp for generated assets."""
        return datetime.now().isoformat(timespec="seconds")

    def _write_text_atomic(self, path: Path, contents: str) -> None:
        """Replace a text file without exposing a partial write."""
        from zet.services.image_usage_service import usage_mutation
        from zet.services.atomic_file_service import write_text_atomic
        with usage_mutation(self.path_service, path):
            write_text_atomic(path, contents)

    @staticmethod
    def _replace_costume_paths(value: Any, old_path: str, new_path: str, old_name: str, new_name: str) -> Any:
        """Update costume identity and moved workspace paths in structured metadata."""
        if isinstance(value, dict):
            return {
                key: CostumeService._replace_costume_paths(item, old_path, new_path, old_name, new_name)
                for key, item in value.items()
            }
        if isinstance(value, list):
            return [CostumeService._replace_costume_paths(item, old_path, new_path, old_name, new_name) for item in value]
        if isinstance(value, str):
            if value == old_name:
                return new_name
            return value.replace(old_path, new_path)
        return value

    def _rename_local_costume_data(self, character: str, phase: str, old_name: str, new_name: str) -> None:
        """Move costume-scoped local runs and update their path-bearing metadata."""
        if old_name == new_name:
            return
        old_folder = re.sub(r"[^A-Za-z0-9_-]+", "_", old_name).strip("_") or "Costume"
        new_folder = re.sub(r"[^A-Za-z0-9_-]+", "_", new_name).strip("_") or "Costume"
        experiment_root = self.path_service.pipeline_candidates_path("Character-Pipeline", character, phase)
        old_workspace = experiment_root / "Costume-Dressing" / old_folder
        new_workspace = experiment_root / "Costume-Dressing" / new_folder
        old_locked = experiment_root / "locked" / "Costume-Dressing" / old_folder
        new_locked = experiment_root / "locked" / "Costume-Dressing" / new_folder
        if new_workspace.exists() and new_workspace != old_workspace:
            raise CostumeServiceError(f"Local Costume-Dressing workspace already exists: {new_workspace}")
        if old_locked.exists() and new_locked.exists():
            raise CostumeServiceError(f"Local locked Costume-Dressing assets already exist: {new_locked}")
        if old_workspace.exists() and old_workspace != new_workspace:
            old_template = f"Costume_{old_folder}.md"
            new_template = f"Costume_{new_folder}.md"
            if any(path.with_name(new_template).exists() for path in old_workspace.rglob(old_template)):
                raise CostumeServiceError(f"Local costume template snapshot already exists under {new_workspace}")
            old_workspace.rename(new_workspace)
            old_root_text, new_root_text = str(old_workspace), str(new_workspace)
            for metadata_path in new_workspace.rglob("*.json"):
                if metadata_path.name not in {"spec.json", "state.json", "ask_manifest.json", "answer_manifest.json"}:
                    continue
                try:
                    data = json.loads(metadata_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                updated = self._replace_costume_paths(data, old_root_text, new_root_text, old_name, new_name)
                updated = self._replace_costume_paths(updated, old_template, new_template, "", "")
                if updated != data:
                    write_json_atomic(metadata_path, updated)
            for snapshot in new_workspace.rglob(old_template):
                target = snapshot.with_name(new_template)
                text = snapshot.read_text(encoding="utf-8")
                text = re.sub(r"^(\s*Costume Name\s*:\s*`?\[?)" + re.escape(old_name) + r"(\]?`?\s*)$",
                              rf"\g<1>{new_name}\g<2>", text, count=1, flags=re.IGNORECASE | re.MULTILINE)
                self._write_text_atomic(snapshot, text)
                snapshot.rename(target)

        store_path = (self.local_sources.store.workspace_path(character, phase)
                      if self.local_sources else experiment_root / "local_assets.json")
        if not store_path.is_file():
            return
        with file_lock(store_path.with_suffix(".lock")):
            store = json.loads(store_path.read_text(encoding="utf-8"))
            assets = store.get("assets", {})
            old_qualifier = re.sub(r"[^a-z0-9_-]+", "_", old_name.strip().lower()).strip("_")
            new_qualifier = re.sub(r"[^a-z0-9_-]+", "_", new_name.strip().lower()).strip("_")
            for key, record in list(assets.items()):
                if str(record.get("pipeline", "")).lower() != "costume-dressing" or str(record.get("qualifier") or "").lower() != old_name.lower():
                    continue
                new_key = key.replace(f":{old_qualifier}:", f":{new_qualifier}:")
                if new_key != key and new_key in assets:
                    raise CostumeServiceError(f"Local costume asset already exists for {new_name}: {new_key}")
                updated = self._replace_costume_paths(record, str(old_workspace), str(new_workspace), old_name, new_name)
                updated = self._replace_costume_paths(updated, str(old_locked), str(new_locked), old_name, new_name)
                updated["qualifier"] = new_name
                assets.pop(key)
                assets[new_key] = updated
            for item in assets.values():
                for dependency in item.get("dependencies", []):
                    if isinstance(dependency, dict) and dependency.get("key"):
                        dependency["key"] = str(dependency["key"]).replace(
                            f"costume-dressing:{old_qualifier}:", f"costume-dressing:{new_qualifier}:")
            write_json_atomic(store_path, store)
        if old_locked.exists() and old_locked != new_locked:
            old_locked.rename(new_locked)

    def _container_costume_dir(self, character: str, phase: str, costume_slug: str) -> Path:
        return identity_path(self.path_service.config.base_library_path,
                             {"character": character, "phase": phase,
                              "pipeline": "costume-dressing", "costume": costume_slug}).parent

    def _check_character_container_rename(self, character: str, phase: str,
                                          old_slug: str, new_slug: str, rename_kind: str) -> None:
        for path, record in template_containers(self.path_service.config.base_library_path, character, phase, old_slug):
            if rename_kind == "outerwear" and record["scope"].get("outerwear") != old_slug:
                continue
            if rename_kind != "outerwear" and record["scope"].get("costume") != old_slug:
                continue
            if record["scope"].get("universe_id") != self.path_service.config.universe_id:
                raise CostumeServiceError("Container belongs to another universe.")
            scope = dict(record["scope"])
            identity_field = "outerwear" if rename_kind == "outerwear" else "costume"
            if scope.get(identity_field) == old_slug:
                scope[identity_field] = new_slug
            destination = identity_path(self.path_service.config.base_library_path, scope)
            if destination != path and destination.exists():
                raise CostumeServiceError("A destination Dressing combination already exists.")
            if any(c.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"} for board in record.get("boards", {}).values() for c in board.get("candidates", {}).values()):
                raise CostumeServiceError("Wait for all affected Dressing renders to settle.")
            for proposal in (path.parent / "template-proposals").glob("*.json"):
                if json.loads(proposal.read_text(encoding="utf-8")).get("status") == "PROPOSING":
                    raise CostumeServiceError("Wait for affected template reviews to settle.")
            if any((path.parent / "publications").glob("*.json")):
                raise CostumeServiceError("Recover affected publications before renaming.")
        old_dir = self._container_costume_dir(character, phase, old_slug)
        new_dir = self._container_costume_dir(character, phase, new_slug)
        from zet.repositories.costume_pose_repository import CostumePoseRepository
        pose_repository = CostumePoseRepository(
            self.path_service.config.base_library_path, self.path_service.config.universe_id)
        from types import SimpleNamespace
        from zet.services.costume_pose_template_service import CostumePoseTemplateService
        pose_templates = CostumePoseTemplateService(SimpleNamespace(
            config=self.path_service.config, universe_id=self.path_service.config.universe_id))
        if rename_kind == "outerwear":
            pose_templates.validate_outerwear_rename(character, phase, old_slug, new_slug)
            for path, record in template_containers(
                    self.path_service.config.base_library_path, character, phase, old_slug):
                if record["scope"].get("outerwear") == old_slug:
                    pose_repository.validate_rename_outfit(
                        character, phase, record["scope"]["costume"], record["scope"]["costume"],
                        old_outerwear=old_slug, new_outerwear=new_slug)
            return
        else:
            pose_templates.validate_costume_rename(character, phase, old_slug, new_slug)
            pose_repository.validate_rename_outfit(character, phase, old_slug, new_slug)
        if old_dir == new_dir or not old_dir.exists():
            return
        if new_dir.exists():
            raise CostumeServiceError(f"Character Asset Container already exists for the renamed costume: {new_slug}")
        container_path = old_dir / "container.json"
        if not container_path.is_file():
            raise CostumeServiceError("The Costume Dressing Asset Container is incomplete; resolve it before renaming.")
        try:
            container = json.loads(container_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CostumeServiceError("The Costume Dressing Asset Container is unreadable; resolve it before renaming.") from exc
        scope = container.get("scope") or {}
        if (scope.get("universe_id") != self.path_service.config.universe_id
                or scope.get("character") != character or scope.get("phase") != phase
                or scope.get("pipeline") != "costume-dressing" or scope.get("costume") != old_slug):
            raise CostumeServiceError("The Costume Dressing Asset Container scope does not match its path.")
        active_states = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
        boards = container.get("boards")
        if not isinstance(boards, dict):
            raise CostumeServiceError("The Costume Dressing Asset Container has invalid board state.")
        for board in boards.values():
            candidates = board.get("candidates") if isinstance(board, dict) else None
            if not isinstance(candidates, dict) or any(not isinstance(candidate, dict) for candidate in candidates.values()):
                raise CostumeServiceError("The Costume Dressing Asset Container has invalid candidate state.")
            if any(candidate.get("status") in active_states for candidate in candidates.values()):
                raise CostumeServiceError("Wait for Costume Dressing renders to settle before renaming the costume.")
        journal_root = old_dir / "publications"
        if journal_root.is_dir() and any(journal_root.glob("*.json")):
            raise CostumeServiceError("Recover the Costume Dressing publication before renaming the costume.")
        for metadata_path in old_dir.rglob("*.json"):
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                if ("template-proposals" in metadata_path.parts and isinstance(metadata, dict)
                        and metadata.get("status") == "PROPOSING"):
                    raise CostumeServiceError("Wait for Costume Dressing template analysis to finish before renaming.")
            except (OSError, json.JSONDecodeError) as exc:
                raise CostumeServiceError(f"Costume Dressing metadata is unreadable: {metadata_path}") from exc

    def _rename_character_container(self, character: str, phase: str,
                                    old_slug: str, new_slug: str, rename_kind: str) -> None:
        from zet.repositories.costume_pose_repository import CostumePoseRepository
        pose_repository = CostumePoseRepository(
            self.path_service.config.base_library_path, self.path_service.config.universe_id)
        from types import SimpleNamespace
        from zet.services.costume_pose_template_service import CostumePoseTemplateService
        pose_templates = CostumePoseTemplateService(SimpleNamespace(
            config=self.path_service.config, universe_id=self.path_service.config.universe_id))
        if rename_kind == "outerwear":
            for path, record in template_containers(self.path_service.config.base_library_path, character, phase, old_slug):
                if record["scope"].get("outerwear") != old_slug:
                    continue
                pose_repository.rename_outfit(
                    character, phase, record["scope"]["costume"], record["scope"]["costume"],
                    old_outerwear=old_slug, new_outerwear=new_slug)
                scope = dict(record["scope"], outerwear=new_slug)
                destination = identity_path(self.path_service.config.base_library_path, scope)
                old_parent, new_parent = str(path.parent), str(destination.parent)
                destination.parent.parent.mkdir(parents=True, exist_ok=True)
                path.parent.rename(destination.parent)
                for metadata_path in destination.parent.rglob("*.json"):
                    data = json.loads(metadata_path.read_text(encoding="utf-8"))
                    def update_layer(value):
                        if isinstance(value, dict):
                            return {k: (dict(v, outerwear=new_slug) if k == "scope" and isinstance(v, dict) and v.get("outerwear") == old_slug else update_layer(v)) for k, v in value.items()}
                        if isinstance(value, list):
                            return [update_layer(v) for v in value]
                        if isinstance(value, str):
                            return value.replace(old_parent, new_parent)
                        return value
                    write_json_atomic(metadata_path, update_layer(data))
            pose_templates.rename_outerwear(character, phase, old_slug, new_slug)
            return
        else:
            pose_repository.rename_outfit(character, phase, old_slug, new_slug)
            pose_templates.rename_costume(character, phase, old_slug, new_slug)
        old_dir = self._container_costume_dir(character, phase, old_slug)
        new_dir = self._container_costume_dir(character, phase, new_slug)
        if old_dir == new_dir or not old_dir.exists():
            return
        if new_dir.exists():
            raise CostumeServiceError(f"Character Asset Container already exists for the renamed costume: {new_slug}")
        old_text, new_text = str(old_dir.resolve()), str(new_dir.resolve())
        old_posix, new_posix = old_dir.resolve().as_posix(), new_dir.resolve().as_posix()
        old_dir.rename(new_dir)

        def update(value):
            if isinstance(value, dict):
                for key, item in list(value.items()):
                    if key == "scope" and isinstance(item, dict) and item.get("costume") == old_slug:
                        item["costume"] = new_slug
                    else:
                        value[key] = update(item)
                return value
            if isinstance(value, list):
                return [update(item) for item in value]
            if isinstance(value, str):
                return value.replace(old_text, new_text).replace(old_posix, new_posix)
            return value

        for metadata_path in new_dir.rglob("*.json"):
            try:
                payload = json.loads(metadata_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise CostumeServiceError(f"Cannot update Costume Dressing metadata after rename: {metadata_path}") from exc
            updated = update(payload)
            if ("template-proposals" in metadata_path.parts and isinstance(updated, dict)
                    and updated.get("schema_version") == 2
                    and any(source.get("kind") == "costume" for source in updated.get("sources", []))
                    and updated.get("status") == "REVIEW_READY"):
                updated.update(status="STALE", error="Costume master was renamed; analyze again from current masters.")
            write_json_atomic(metadata_path, updated)

        from zet.repositories.entity_library_repository import EntityLibraryRepository
        root = Path(self.path_service.config.base_library_path).resolve()
        catalog = root / "catalog.sqlite3"
        if catalog.is_file():
            old_prefix = old_dir.resolve().relative_to(root).as_posix() + "/"
            new_prefix = new_dir.resolve().relative_to(root).as_posix() + "/"
            with EntityLibraryRepository(catalog).transaction() as connection:
                connection.execute(
                    """UPDATE assets SET lock_path=? || substr(lock_path,length(?)+1)
                       WHERE substr(lock_path,1,length(?))=?""",
                    (new_prefix, old_prefix, old_prefix, old_prefix),
                )

    def _rename_turnaround_data(self, character: str, phase: str, old_name: str, new_name: str) -> None:
        """Keep tracked Costume-Dressing turnaround metadata and files aligned."""
        if old_name == new_name:
            return
        path = self.path_service.character_path(character, phase) / "TurnaroundSheets.json"
        if not path.is_file():
            return
        payload = json.loads(path.read_text(encoding="utf-8"))
        records = payload.get("turnarounds", [])
        old_slug = re.sub(r"[^A-Za-z0-9]+", "-", old_name).strip("-") or "default"
        new_slug = re.sub(r"[^A-Za-z0-9]+", "-", new_name).strip("-") or "default"
        old_id = f"Local-Costume-Dressing_{old_slug}"
        new_id = f"Local-Costume-Dressing_{new_slug}"
        old_records = [record for record in records if isinstance(record, dict)
                       and record.get("turnaround_id") == old_id]
        if not old_records:
            return
        has_new = any(isinstance(record, dict) and record.get("turnaround_id") == new_id for record in records)
        pipeline_root = self.path_service.pipeline_base_path(character, phase) / "Turnaround"
        old_pipeline = pipeline_root / old_id
        new_pipeline = pipeline_root / new_id
        locked_root = self.path_service.character_asset_path(character, phase) / "Turnarounds"
        old_locked = locked_root / f"{old_id}.png"
        new_locked = locked_root / f"{new_id}.png"
        if not has_new and old_pipeline.exists():
            if new_pipeline.exists():
                raise CostumeServiceError(f"Turnaround pipeline directory already exists: {new_pipeline}")
            for old_file in old_pipeline.rglob("*"):
                if old_file.is_file() and old_id in old_file.name:
                    new_file = old_file.with_name(old_file.name.replace(old_id, new_id))
                    if new_file.exists():
                        raise CostumeServiceError(f"Turnaround file already exists: {new_file}")
        if not has_new and old_locked.exists() and new_locked.exists():
            raise CostumeServiceError(f"Turnaround image already exists: {new_locked}")
        if old_pipeline.exists() and not has_new:
            old_pipeline.rename(new_pipeline)
            for old_file in list(new_pipeline.rglob("*")):
                if not old_file.is_file() or old_id not in old_file.name:
                    continue
                new_file = old_file.with_name(old_file.name.replace(old_id, new_id))
                old_file.rename(new_file)
            for metadata_path in new_pipeline.rglob("*.json"):
                try:
                    data = json.loads(metadata_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                updated = self._replace_costume_paths(data, old_id, new_id, old_name, new_name)
                if updated != data:
                    write_json_atomic(metadata_path, updated)
        if old_locked.exists() and not has_new:
            old_locked.rename(new_locked)
        updated_records = []
        for record in records:
            if not isinstance(record, dict) or record.get("turnaround_id") != old_id:
                updated_records.append(record)
                continue
            if has_new:
                continue
            updated = dict(record)
            updated["turnaround_id"] = new_id
            updated["costume"] = new_name
            old_qualifier = re.sub(r"[^a-z0-9_-]+", "_", old_name.strip().lower()).strip("_")
            new_qualifier = re.sub(r"[^a-z0-9_-]+", "_", new_name.strip().lower()).strip("_")
            updated["source_local_keys"] = [
                str(key).replace(f"costume-dressing:{old_qualifier}:", f"costume-dressing:{new_qualifier}:")
                for key in updated.get("source_local_keys", [])
            ]
            updated["label"] = str(updated.get("label") or "").replace(old_name, new_name)
            for field in ("candidate_image_path", "locked_image_path", "analysis_path", "diagnostics_path"):
                if updated.get(field):
                    updated[field] = str(updated[field]).replace(old_id, new_id)
            updated_records.append(updated)
        payload["turnarounds"] = updated_records
        write_json_atomic(path, payload)

    def _check_local_rename(self, character: str, phase: str, old_name: str, new_name: str,
                            rename_kind: str = "costume") -> None:
        """Reject a rename before edits when its local target is busy or occupied."""
        if old_name == new_name:
            return
        self._check_character_container_rename(
            character, phase, self.safe_costume_slug(old_name), self.safe_costume_slug(new_name), rename_kind)
        experiment_root = self.path_service.pipeline_candidates_path("Character-Pipeline", character, phase)
        old_folder = re.sub(r"[^A-Za-z0-9_-]+", "_", old_name).strip("_") or "Costume"
        new_folder = re.sub(r"[^A-Za-z0-9_-]+", "_", new_name).strip("_") or "Costume"
        old_workspace = experiment_root / "Costume-Dressing" / old_folder
        new_workspace = experiment_root / "Costume-Dressing" / new_folder
        new_locked = experiment_root / "locked" / "Costume-Dressing" / new_folder
        if old_workspace.exists() and new_workspace.exists():
            raise CostumeServiceError(f"Local Costume-Dressing workspace already exists: {new_workspace}")
        if new_locked.exists() and new_locked != (experiment_root / "locked" / "Costume-Dressing" / old_folder):
            raise CostumeServiceError(f"Local locked Costume-Dressing assets already exist: {new_locked}")
        if self.local_sources is not None:
            store = self.local_sources.store.detail(character, phase).get("assets", {})
            old_qualifier = re.sub(r"[^a-z0-9_-]+", "_", old_name.strip().lower()).strip("_")
            new_qualifier = re.sub(r"[^a-z0-9_-]+", "_", new_name.strip().lower()).strip("_")
            for key, record in store.items():
                if (str(record.get("pipeline", "")).lower() == "costume-dressing"
                        and str(record.get("qualifier") or "").lower() == old_name.lower()):
                    target_key = str(key).replace(f":{old_qualifier}:", f":{new_qualifier}:")
                    if target_key != key and target_key in store:
                        raise CostumeServiceError(f"Local costume asset already exists for {new_name}: {target_key}")
        for state_path in old_workspace.rglob("state.json") if old_workspace.exists() else []:
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if str(state.get("status", "")).upper() in {"QUEUED", "PREFLIGHT", "RUNNING", "STOPPING", "REEVALUATING"}:
                raise CostumeServiceError("Cannot rename a costume while local generation is active.")
        turnaround_path = self.path_service.character_path(character, phase) / "TurnaroundSheets.json"
        if turnaround_path.is_file():
            try:
                records = json.loads(turnaround_path.read_text(encoding="utf-8")).get("turnarounds", [])
            except (OSError, json.JSONDecodeError):
                records = []
            old_slug = re.sub(r"[^A-Za-z0-9]+", "-", old_name).strip("-") or "default"
            new_slug = re.sub(r"[^A-Za-z0-9]+", "-", new_name).strip("-") or "default"
            old_id = f"Local-Costume-Dressing_{old_slug}"
            new_id = f"Local-Costume-Dressing_{new_slug}"
            old_exists = any(isinstance(row, dict) and row.get("turnaround_id") == old_id for row in records)
            new_exists = any(isinstance(row, dict) and row.get("turnaround_id") == new_id for row in records)
            if old_exists and new_exists:
                raise CostumeServiceError(f"Local turnaround already exists for {new_name}: {new_id}")
            if old_exists:
                pipeline_root = self.path_service.pipeline_base_path(character, phase) / "Turnaround"
                if (pipeline_root / new_id).exists():
                    raise CostumeServiceError(f"Local turnaround workspace already exists: {pipeline_root / new_id}")
                locked_root = self.path_service.character_asset_path(character, phase) / "Turnarounds"
                new_locked_sheet = locked_root / f"{new_id}.png"
                old_locked_sheet = locked_root / f"{old_id}.png"
                if new_locked_sheet.exists() and not old_locked_sheet.exists():
                    raise CostumeServiceError(f"Local turnaround image already exists: {new_locked_sheet}")

    def _rename_asset_images(self, assets: list[Asset], old_names: dict[int, str]) -> None:
        """Rename traditional pipeline and locked images without overwriting files."""
        moves: list[tuple[Path, Path]] = []
        for asset in assets:
            old_output = old_names.get(asset.asset_id)
            new_output = asset.final_image_output
            if not old_output or not new_output or old_output == new_output:
                continue
            moves.extend((
                (self.path_service.character_asset_path(asset.character, asset.phase) / old_output,
                 self.path_service.character_asset_path(asset.character, asset.phase) / new_output),
                (self.path_service.pipeline_path(asset) / old_output, self.path_service.pipeline_path(asset) / new_output),
            ))
        for source, destination in moves:
            if source.exists() and destination.exists():
                raise CostumeServiceError(f"Cannot rename costume image because the destination already exists: {destination}")
        for source, destination in moves:
            if source.exists():
                destination.parent.mkdir(parents=True, exist_ok=True)
                source.rename(destination)
        for asset in assets:
            old_output = old_names.get(asset.asset_id)
            new_output = asset.final_image_output
            if not old_output or not new_output or old_output == new_output:
                continue
            asset_root = self.path_service.pipeline_path(asset)
            if not asset_root.is_dir():
                continue
            for metadata_path in asset_root.rglob("*.json"):
                try:
                    data = json.loads(metadata_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                updated = self._replace_costume_paths(data, old_output, new_output, "", "")
                if updated != data:
                    write_json_atomic(metadata_path, updated)

    @staticmethod
    def safe_costume_slug(costume_name: str) -> str:
        """Return the canonical costume filename slug."""
        text = str(costume_name or "").strip()
        safe = "".join(char if char.isalnum() or char in {"-", "_"} else "_" for char in text)
        safe = "_".join(part for part in safe.replace("-", "_").split("_") if part)
        return safe or "Costume"

    def costume_name_from_slug(self, slug: str) -> str:
        """Return a display costume name from a canonical filename slug."""
        return " ".join(part for part in str(slug or "").replace("-", "_").split("_") if part)

    def _extract_template_field(self, contents: str, labels: list[str]) -> str:
        """Extract a bracketed or plain metadata field from markdown."""
        for label in labels:
            pattern = re.compile(rf"^\s*{re.escape(label)}\s*:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
            match = pattern.search(contents)
            if match:
                value = match.group(1).strip().strip("` ").strip()
                bracketed = re.match(r"^\[(.*)\]$", value)
                return (bracketed.group(1) if bracketed else value).strip("` ").strip()
        return ""

    def _costume_from_path(self, character: str, phase: str, path: Path, *, include_asset_counts: bool = True) -> Costume:
        """Create a costume summary from a markdown path."""
        contents = path.read_text(encoding="utf-8")
        name = self.costume_name_from_slug(path.stem.removeprefix("Costume_"))
        role = self._extract_template_field(contents, ["Costume Role", "Role"]) or None
        costume_type = self.costume_type(contents)
        slug = self.safe_costume_slug(name)
        assets = [item for item in self.local_sources.list_sources(character, phase, pipeline="costume-dressing")
                  if (item.get("outerwear") == slug if costume_type == "outerwear" else
                      not item.get("outerwear") and str(item.get("base_costume", item.get("costume")) or "").replace("_", " ").casefold() == slug.replace("_", " ").casefold())] if include_asset_counts and self.local_sources else []
        return Costume(
            name=name,
            slug=slug,
            path=str(path),
            role=role,
            costume_type=costume_type,
            asset_count=len({(asset.get("base_costume"), asset.get("outerwear"), asset.get("view")) for asset in assets}),
        )

    def _sync_costume_name(self, markdown: str, costume_name: str) -> str:
        """Return markdown with the Costume Name field set to the dashboard name."""
        replacement = f"Costume Name: `[{costume_name}]`"
        pattern = re.compile(r"^\s*Costume Name\s*:\s*.+?\s*$", re.IGNORECASE | re.MULTILINE)
        if pattern.search(markdown):
            return pattern.sub(replacement, markdown, count=1)
        lines = markdown.splitlines()
        if lines and lines[0].startswith("#"):
            lines.insert(1, "")
            lines.insert(2, replacement)
            return "\n".join(lines) + ("\n" if markdown.endswith("\n") else "")
        return f"{replacement}\n\n{markdown}"

    def _sync_costume_metadata(self, markdown: str, costume_name: str, character: str, phase: str) -> str:
        """Return costume markdown with canonical identifying metadata."""
        text = self._sync_costume_name(markdown, costume_name)
        for label, value in {"Character Name": character, "Character Phase": phase}.items():
            pattern = re.compile(rf"^\s*{re.escape(label)}\s*:\s*.+?\s*$", re.IGNORECASE | re.MULTILINE)
            if pattern.search(text):
                text = pattern.sub(f"{label}: `[{value}]`", text, count=1)
        return text

    def costume_type(self, markdown: str) -> str:
        marker = re.search(r"(?im)^\s*<!--\s*ZET:TEMPLATE\s+\d+\s+(costume|outerwear)\s*-->\s*$", markdown)
        if marker:
            return marker.group(1).casefold()
        value = self._extract_template_field(markdown, ["Costume Type"]).strip().lower() or "costume"
        if value not in {"costume", "outerwear"}:
            raise CostumeServiceError("Costume Type must be costume or outerwear.")
        return value

    def _validate_costume_markdown(self, markdown: str) -> None:
        """Require uploaded costume markdown to follow the shared template structure."""
        if "ZET:TEMPLATE" in markdown.upper():
            from zet.services.shared_template_service import SharedTemplateError, read_shared_template
            marker = re.search(r"(?im)^\s*<!--\s*ZET:TEMPLATE\s+\d+\s+(costume|outerwear)\s*-->\s*$", markdown)
            try:
                read_shared_template("Costume.md", markdown, marker.group(1).casefold() if marker else None)
                return
            except SharedTemplateError as exc:
                raise CostumeServiceError(f"Costume.md:{exc.line or 1}: {exc}") from exc
        template_path = self.path_service.shared_costume_template_path()
        try:
            shared_sections = load_template_sections(template_path)
            expected = set(shared_sections)
            uploaded_sections, sources = parse_template_sections_with_sources(markdown, "Costume.md")
            actual = set(uploaded_sections)
            from zet.services.view_conditioning_service import condition_sections, ViewContext
            condition_sections(uploaded_sections, sources, ViewContext())
        except TemplateCompileError as exc:
            raise CostumeServiceError(str(exc)) from exc
        except ViewConditioningError as exc:
            raise CostumeServiceError(str(exc)) from exc
        kind = self.costume_type(markdown)
        missing = sorted(expected - actual - {"COSTUME_OUTERWEAR", "COSTUME_OUTERWEAR_FITMENT"})
        if kind == "costume" and uploaded_sections.get("COSTUME_OUTERWEAR", "").strip():
            raise CostumeServiceError("Choose Costume Type outerwear for Outerwear instructions.")
        if kind == "outerwear":
            body = uploaded_sections.get("COSTUME_OUTERWEAR", "").strip()
            if not body or body == shared_sections.get("COSTUME_OUTERWEAR", "").strip():
                raise CostumeServiceError("Fill in the Outerwear garments and fitting instructions.")
        if kind == "costume" and uploaded_sections.get("COSTUME_OUTERWEAR_FITMENT", "").strip():
            raise CostumeServiceError("Outerwear Fitment is only valid for Costume Type outerwear.")
        extra = sorted(actual - expected)
        legacy = sorted(name for name in extra if re.match(r"^(?:(?:BODY|HEAD|HAIR)_DESCRIPTION|COSTUME|EQUIPMENT_JEWELRY_PROPS)_VIEW_(?:FRONT|BACK|LEFT_PROFILE|RIGHT_PROFILE|.*_3_4)$", name))
        if legacy:
            raise CostumeServiceError("Legacy per-view sections are unsupported; move their content into tagged VIEW_OVERRIDES: " + ", ".join(legacy))
        if missing:
            raise CostumeServiceError(f"Costume template missing sections: {', '.join(missing)}")
        if extra:
            raise CostumeServiceError(f"Costume template has unsupported sections: {', '.join(extra)}")
        metadata_path = self.path_service.project_root / "Config" / "Prompt_Section_Metadata.json"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8")).get("sections", {})
        for name, record in metadata.items():
            if not isinstance(record, dict) or not record.get("required_content") or not name.startswith("COSTUME_"):
                continue
            if kind == "outerwear" and name == "COSTUME_DESCRIPTION_FACTS":
                continue
            names = [name.replace("{VIEW}", view) for view in TURNAROUND_VIEW_ORDER] if "{VIEW}" in name else [name]
            for canonical_name in names:
                if canonical_name not in expected:
                    continue
                value = str(uploaded_sections.get(canonical_name) or "").strip()
                if not value:
                    raise CostumeServiceError(f"{canonical_name} must be filled in.")
                if value == str(shared_sections.get(canonical_name) or "").strip():
                    raise CostumeServiceError(f"{canonical_name} still contains shared template placeholder text.")

    def validate_template_file(self, template_path: Path) -> None:
        """Validate an existing costume template against the active contract."""
        if not template_path.is_file():
            raise CostumeServiceError(f"Costume template not found: {template_path}")
        self._validate_costume_markdown(template_path.read_text(encoding="utf-8"))

    def validate_template_text(self, text: str) -> None:
        """Validate unsaved costume source without writing a temporary master."""
        self._validate_costume_markdown(text)

    def _default_costume_markdown(self) -> str:
        """Return the shared costume template contents."""
        template_path = self.path_service.shared_costume_template_path()
        if not template_path.exists():
            raise CostumeServiceError(f"Shared costume template is missing: {template_path}")
        return template_path.read_text(encoding="utf-8")

    def list_costumes(self, character: str, phase: str, *, include_asset_counts: bool = True) -> list[Costume]:
        """List costume templates for a character phase."""
        root = self.path_service.character_path(character, phase)
        costumes = [
            self._costume_from_path(character, phase, path, include_asset_counts=include_asset_counts)
            for path in sorted(root.glob("Costume_*.md"))
        ]
        return sorted(costumes, key=lambda costume: costume.name.lower())

    def list_closet(self, character: str, phase: str) -> list[dict[str, str]]:
        """List templates stored in the universe Closet and other character phases."""
        import hashlib
        from zet.services.character_phase_discovery_service import CharacterPhaseDiscoveryService
        root = Path(self.path_service.config.base_character_path).resolve()
        current = self.path_service.character_path(character, phase).resolve()
        if current.parent.parent != root or not current.is_dir():
            raise CostumeServiceError("Choose an available character phase.")
        candidates = []
        closet = self.path_service.costume_closet_path()
        closet_root = closet.resolve()
        candidates.extend((path.resolve(), "Closet") for path in closet_root.glob("Costume_*.md")
                          if path.is_file() and path.resolve().parent == closet_root)
        for name in CharacterPhaseDiscoveryService(root).list_characters():
            for stage in CharacterPhaseDiscoveryService(root).list_phases(name):
                folder = (root / name / stage).resolve()
                if folder == current or not folder.is_relative_to(root):
                    continue
                candidates.extend((path.resolve(), f"{name} · {stage}") for path in folder.glob("Costume_*.md")
                                  if path.is_file() and path.resolve().parent == folder)
        records = []
        for path, location in candidates:
            contents = path.read_bytes()
            name = self._extract_template_field(contents.decode("utf-8"), ["Costume Name"])
            name = name.strip("[] `") or self.costume_name_from_slug(path.stem.removeprefix("Costume_"))
            records.append({"id": str(path.resolve()), "name": name, "location": location,
                            "revision": hashlib.sha256(contents).hexdigest()})
        return sorted(records, key=lambda row: (row["name"].casefold(), row["location"].casefold()))

    def copy_from_closet(self, character: str, phase: str, source_id: str, name: str, revision: str) -> CostumeCreateResult:
        source = Path(source_id).resolve()
        if source.parent != self.path_service.costume_closet_path().resolve() and source.parent.parent.parent != Path(self.path_service.config.base_character_path).resolve():
            raise CostumeServiceError("Choose a costume from this universe's Closet.")
        eligible = {row["id"]: row["revision"] for row in self.list_closet(character, phase)}
        if eligible.get(str(source)) != revision or not source.is_file():
            raise CostumeServiceError("The selected Closet entry is no longer available.")
        requested = str(name or "").strip()
        if not requested:
            raise CostumeServiceError("Costume name is required.")
        markdown = source.read_text(encoding="utf-8")
        slug = self.safe_costume_slug(requested)
        display_name = self.costume_name_from_slug(slug)
        destination = self.path_service.costume_template_path(character, phase, display_name)
        from zet.services.workflow_storage import file_lock
        lock = self.path_service.character_path(character, phase) / ".costume-create.lock"
        with file_lock(lock):
            suffix = 2
            while destination.exists():
                display_name = f"{self.costume_name_from_slug(slug)} {suffix}"
                destination = self.path_service.costume_template_path(character, phase, display_name)
                suffix += 1
            contents = self._sync_costume_metadata(markdown, display_name, character, phase).rstrip() + "\n"
            self._write_text_atomic(destination, contents)
        return CostumeCreateResult(self._costume_from_path(character, phase, destination), [])

    def create_costume(self, character: str, phase: str, costume_name: str, markdown: str) -> CostumeCreateResult:
        """Save a costume template for local Costume-Dressing."""
        costume_name = str(costume_name or "").strip()
        if not costume_name:
            raise CostumeServiceError("Costume name is required.")
        costume_slug = self.safe_costume_slug(costume_name)
        display_name = self.costume_name_from_slug(costume_slug)
        costume_path = self.path_service.costume_template_path(character, phase, display_name)
        if costume_path.exists():
            raise CostumeServiceError(f"Costume template already exists: {costume_path.name}")
        from zet.services.template_formatting_service import format_template
        uploaded_markdown = format_template(str(markdown or "")).strip()
        source_markdown = uploaded_markdown or self._default_costume_markdown()
        if uploaded_markdown:
            self._validate_costume_markdown(source_markdown)
        contents = self._sync_costume_metadata(source_markdown, display_name, character, phase).rstrip() + "\n"
        lock = self.path_service.character_path(character, phase) / ".costume-create.lock"
        with file_lock(lock):
            if costume_path.exists():
                raise CostumeServiceError(f"Costume template already exists: {costume_path.name}")
            self._write_text_atomic(costume_path, contents)
        return CostumeCreateResult(
            costume=self._costume_from_path(character, phase, costume_path),
            assets=[],
        )

    def update_costume(self, character: str, phase: str, costume_slug: str, costume_name: str) -> CostumeUpdateResult:
        """Rename a costume template and update related Costume-Dressing assets."""
        cleaned_name = str(costume_name or "").strip()
        if not cleaned_name:
            raise CostumeServiceError("Costume name is required.")
        existing = None
        for costume in self.list_costumes(character, phase):
            if costume.slug == costume_slug or costume.name == costume_slug:
                existing = costume
                break
        if existing is None:
            raise CostumeServiceError(f"Costume not found: {costume_slug}")

        new_slug = self.safe_costume_slug(cleaned_name)
        display_name = self.costume_name_from_slug(new_slug)
        from zet.repositories.downtime_render_repository import DowntimeRenderRepository

        config = self.path_service.config
        downtime = DowntimeRenderRepository.for_library(config.universe_id, config.base_library_path)
        promotion_lock = Path(config.base_ai_queue_path) / "template_promotion.lock"
        with file_lock(promotion_lock), downtime.locked():
            character_template = self.path_service.character_path(character, phase) / "Character.md"
            original_character_text = character_template.read_text(encoding="utf-8") if character_template.is_file() else ""
            updated_character_text = original_character_text
            if "ZET:TEMPLATE" in original_character_text.upper():
                from zet.services.shared_template_service import rename_wardrobe_selector_keys
                axis = "outerwear" if str(existing.costume_type or "").casefold() == "outerwear" else "costume"
                try:
                    updated_character_text = rename_wardrobe_selector_keys(
                        original_character_text, axis, existing.slug, new_slug)
                except ValueError as exc:
                    raise CostumeServiceError(f"Cannot rename v1 Character wardrobe selectors: {exc}") from exc
            original_character_hash = hashlib.sha256(original_character_text.encode("utf-8")).hexdigest()
            boards = downtime.read()
            try:
                updated_boards = downtime.renamed_template_identities(
                    boards, character, phase, existing.slug, new_slug)
            except ValueError as exc:
                raise CostumeServiceError(str(exc)) from exc

            with ExitStack() as locks:
                paths = {path for path, _ in template_containers(
                    config.base_library_path, character, phase, existing.slug)}
                for path in sorted(paths):
                    locks.enter_context(file_lock(path.with_suffix(".lock")))
                old_path = self.path_service.resolve_path(existing.path)
                new_path = self.path_service.costume_template_path(character, phase, display_name)
                if old_path != new_path and new_path.exists():
                    raise CostumeServiceError(f"Costume template already exists: {new_path.name}")

                old_path_existed = old_path.exists()
                contents = old_path.read_text(encoding="utf-8") if old_path_existed else self._default_costume_markdown()
                updated_contents = self._sync_costume_name(contents, display_name)
                self._check_local_rename(character, phase, existing.name, display_name, existing.costume_type)

                from zet.services.image_usage_service import usage_mutation
                with usage_mutation(self.path_service, old_path):
                    if old_path != new_path:
                        self._write_text_atomic(new_path, updated_contents)
                        try:
                            old_path.unlink(missing_ok=True)
                        except Exception:
                            new_path.unlink(missing_ok=True)
                            raise
                    else:
                        self._write_text_atomic(old_path, updated_contents)
                self._rename_local_costume_data(character, phase, existing.name, display_name)
                self._rename_character_container(character, phase, existing.slug, new_slug, existing.costume_type)
                self._rename_turnaround_data(character, phase, existing.name, display_name)
                if updated_character_text != original_character_text:
                    current_character_text = character_template.read_text(encoding="utf-8")
                    current_character_hash = hashlib.sha256(current_character_text.encode("utf-8")).hexdigest()
                    if current_character_hash != original_character_hash:
                        raise CostumeServiceError("Character template changed during wardrobe rename; review it before retrying.")
                    self._write_text_atomic(character_template, updated_character_text)

            if updated_boards != boards:
                downtime.write(updated_boards)

        return CostumeUpdateResult(
            costume=self._costume_from_path(character, phase, new_path),
            assets=[],
        )
