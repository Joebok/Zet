from __future__ import annotations

import json
import re
import shutil
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from zet.services.character_container_identity import template_containers, container_path as identity_path

from zet.services.atomic_file_service import write_json_atomic


class LibraryDeletionServiceError(ValueError):
    """Report an invalid or incomplete library deletion."""


class NarrativeUsageBlockedError(LibraryDeletionServiceError):
    """Report every current Narrative consumer that prevents deletion."""

    def __init__(self, message: str, references: list[dict]):
        super().__init__(message)
        self.references = references


class LibraryDeletionService:
    """Move character phases and costumes into the library deleted folder."""

    def __init__(self, path_service, local_sources, entity_repository):
        self.paths = path_service
        self.local_sources = local_sources
        self.entity_repository = entity_repository

    def _pose_templates(self):
        from types import SimpleNamespace
        from zet.services.costume_pose_template_service import CostumePoseTemplateService
        return CostumePoseTemplateService(SimpleNamespace(
            config=self.paths.config, universe_id=self.paths.config.universe_id))

    @staticmethod
    def _name(value: str, label: str) -> str:
        value = str(value or "").strip()
        if not value or value in {".", ".."} or Path(value).name != value or "/" in value or "\\" in value:
            raise LibraryDeletionServiceError(f"Invalid {label}.")
        return value

    def _archive(self, character: str, phase: str, kind: str) -> Path:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe = re.sub(r"[^A-Za-z0-9_-]+", "_", f"{character}_{phase}_{kind}").strip("_")
        destination = self.paths.library_path("deleted", f"{stamp}_{safe}")
        destination.mkdir(parents=True, exist_ok=False)
        return destination

    @staticmethod
    def _move(source: Path, destination: Path) -> None:
        if not source.exists():
            return
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            raise LibraryDeletionServiceError(f"Deleted-folder destination already exists: {destination}")
        shutil.move(str(source), str(destination))

    def _purge_assets(self, ids: list[str], archive: Path, connection) -> None:
        if not ids:
            return
        placeholders = ",".join("?" for _ in ids)
        rows = self.entity_repository.fetchall(
            f"SELECT asset_id,file_name FROM assets WHERE lock_owner IS NULL AND asset_id IN ({placeholders})", tuple(ids)
        )
        for row in rows:
            source = self.paths.entity_library_images_path() / row["file_name"]
            self._move(source, archive / "entity-library-images" / row["file_name"])
        connection.execute(
            f"DELETE FROM asset_usages WHERE asset_id IS NULL AND reference_key IN (SELECT reference_key FROM logical_references WHERE asset_id IN ({placeholders}))",
            tuple(ids),
        )
        connection.execute(
            f"UPDATE asset_usages SET reference_key=NULL WHERE asset_id IS NOT NULL AND reference_key IN "
            f"(SELECT reference_key FROM logical_references WHERE asset_id IN ({placeholders}))", tuple(ids),
        )
        connection.execute(f"DELETE FROM asset_usages WHERE asset_id IN ({placeholders})", tuple(ids))
        connection.execute(f"DELETE FROM logical_references WHERE asset_id IN ({placeholders})", tuple(ids))
        connection.execute(f"DELETE FROM provenance WHERE source_asset_id IN ({placeholders})", tuple(ids))
        connection.execute(f"UPDATE assets SET derived_from_asset_id=NULL WHERE derived_from_asset_id IN ({placeholders})", tuple(ids))
        connection.execute(f"UPDATE assets SET replacement_for_asset_id=NULL WHERE replacement_for_asset_id IN ({placeholders})", tuple(ids))
        connection.execute(f"DELETE FROM assets WHERE asset_id IN ({placeholders})", tuple(ids))

    def _costume_container_dir(self, character: str, phase: str, costume_slug: str) -> Path:
        return identity_path(self.paths.config.base_library_path,
                             {"character": character, "phase": phase,
                              "pipeline": "costume-dressing", "costume": costume_slug}).parent

    def _costume_container_inventory_ids(self, character: str, phase: str,
                                         costume_slug: str) -> tuple[Path, set[str]]:
        container_dir = self._costume_container_dir(character, phase, costume_slug)
        inventory_ids = set()
        for path, container in template_containers(self.paths.config.base_library_path, character, phase, costume_slug):
            if container.get("scope", {}).get("universe_id") != self.paths.config.universe_id:
                raise LibraryDeletionServiceError("Container belongs to another universe.")
            for board in container.get("boards", {}).values():
                selected = board.get("candidates", {}).get(board.get("selected_id"))
                if selected and selected.get("image_path") and not selected.get("inventory_asset_id"):
                    raise LibraryDeletionServiceError("Unselect unpublished images in the affected Dressing boards before deleting this template.")
                for candidate in board.get("candidates", {}).values():
                    if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                        raise LibraryDeletionServiceError("Wait for affected Dressing renders to settle.")
                    if candidate.get("inventory_asset_id"):
                        inventory_ids.add(candidate["inventory_asset_id"])
            for proposal in (path.parent / "template-proposals").glob("*.json"):
                if json.loads(proposal.read_text(encoding="utf-8")).get("status") == "PROPOSING":
                    raise LibraryDeletionServiceError("Wait for affected template reviews to settle.")
            if any((path.parent / "publications").glob("*.json")):
                raise LibraryDeletionServiceError("Recover affected publications before deletion.")
        return container_dir, inventory_ids

    def delete_phase(self, character, phase, *, confirm_ids=None, expected_versions=None):
        from zet.services.image_usage_service import usage_mutation
        with usage_mutation(self.paths, self.paths.character_path(self._name(character, "character"), self._name(phase, "phase")), tree=True):
            with self.entity_repository.transaction() as connection:
                return self._delete_phase(character, phase, connection, confirm_ids, expected_versions)

    def delete_character(self, character, *, confirm_ids=None, expected_versions=None, expected_phases=None):
        from zet.services.image_usage_service import usage_mutation
        character = self._name(character, "character")
        root = Path(self.paths.config.base_character_path)
        character_path = root / character
        if not character_path.is_dir():
            raise LibraryDeletionServiceError(f"Character not found: {character}")
        actual_phases = sorted(path.name for path in character_path.iterdir() if path.is_dir())
        if expected_phases is not None and sorted(map(str, expected_phases)) != actual_phases:
            raise LibraryDeletionServiceError("The character's phases changed during review. Refresh and review deletion again.")
        self._assert_character_idle(character)
        pose_templates = self._pose_templates()
        pose_templates.validate_removal(character)
        with usage_mutation(self.paths, character_path, tree=True):
            actual_phases = sorted(path.name for path in character_path.iterdir() if path.is_dir())
            if expected_phases is not None and sorted(map(str, expected_phases)) != actual_phases:
                raise LibraryDeletionServiceError("The character's phases changed during review. Refresh and review deletion again.")
            with self.entity_repository.transaction() as connection:
                entity = self.entity_repository.fetchone(
                    "SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type='character'", (character,))
                variant_ids = [row["variant_id"] for row in self.entity_repository.fetchall(
                    "SELECT variant_id FROM variants WHERE entity_id=?", (entity["entity_id"],))] if entity else []
                ids = []
                if variant_ids:
                    marks = ",".join("?" for _ in variant_ids)
                    ids = [row["asset_id"] for row in self.entity_repository.fetchall(
                        f"SELECT DISTINCT asset_id FROM asset_entities WHERE variant_id IN ({marks})", tuple(variant_ids))]
                ids = sorted(set(ids) | self._pose_inventory_ids(character))
                from zet.services.image_deletion_service import confirm_image_deletion
                confirm_image_deletion(connection, ids, confirm_ids, expected_versions)
                archive = self._archive(character, "all", "character")
                moves = [
                    (character_path, archive / "Characters" / character),
                    (Path(self.paths.config.base_asset_path) / character, archive / "Assets" / character),
                    (Path(self.paths.config.base_pipeline_path) / character, archive / "Pipelines" / character),
                    (self.paths.pipeline_candidates_path("Character-Pipeline", character), archive / "PipelineCandidates" / character),
                    (self.paths.state_path("LocalAssets", quote(character, safe="-_.")), archive / "LocalAssets" / character),
                    (self.paths.state_path("CharacterAssetContainers", quote(character, safe="-_.")), archive / "CharacterAssetContainers" / character),
                    (self.paths.state_path("CostumePoses", quote(character, safe="-_.")), archive / "CostumePoses" / character),
                    (self.paths.state_path("CostumePoseTemplates", "character", quote(character, safe="-_.")), archive / "CostumePoseTemplates" / "character" / character),
                    (self.paths.state_path("CostumePoseTemplates", "phase", quote(character, safe="-_.")), archive / "CostumePoseTemplates" / "phase" / character),
                    (self.paths.state_path("CostumePoseTemplates", "outfit", quote(character, safe="-_.")), archive / "CostumePoseTemplates" / "outfit" / character),
                    (self.paths.state_path("CostumePoseTemplates", "pair", quote(character, safe="-_.")), archive / "CostumePoseTemplates" / "pair" / character),
                ]
                moved = []
                try:
                    for source, destination in moves:
                        if source.exists():
                            self._move(source, destination)
                            moved.append((source, destination))
                    self._purge_assets(ids, archive, connection)
                    pose_templates.invalidate_proposals(
                        lambda item: (item.get("scope") or {}).get("character") == character,
                        "The character was removed after this proposal.")
                    if entity:
                        connection.execute("DELETE FROM variants WHERE entity_id=?", (entity["entity_id"],))
                        connection.execute("DELETE FROM entities WHERE entity_id=?", (entity["entity_id"],))
                except Exception:
                    for source, destination in reversed(moved):
                        if destination.exists() and not source.exists():
                            source.parent.mkdir(parents=True, exist_ok=True)
                            shutil.move(str(destination), str(source))
                    raise
                return str(archive)

    def _assert_character_idle(self, character):
        self._assert_pose_idle(character)
        root = self.paths.state_path("CharacterAssetContainers", quote(character, safe="-_."))
        if not root.is_dir():
            return
        active = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
        for path in root.rglob("container.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise LibraryDeletionServiceError(f"Cannot verify workflow state before deletion: {path}") from exc
            if any(journal.is_file() for journal in (path.parent / "publications").glob("*.json")):
                raise LibraryDeletionServiceError("Recover pending image publications before deleting the character.")
            for board in (data.get("boards") or {}).values():
                candidates = (board.get("candidates") or {}) if isinstance(board, dict) else {}
                if any(candidate.get("status") in active for candidate in candidates.values() if isinstance(candidate, dict)):
                    raise LibraryDeletionServiceError("Wait for active image work to finish before deleting the character.")

    def _assert_pose_idle(self, character, phase=""):
        root = self.paths.state_path("CostumePoses", quote(character, safe="-_."))
        if phase:
            root = root / quote(phase, safe="-_.")
        if not root.is_dir():
            return
        for pose_path in root.rglob("poses.json"):
            if pose_path.with_suffix(".inventory-journal").is_file():
                raise LibraryDeletionServiceError("Recover pending Costume Pose publications before deletion.")
            try:
                value = json.loads(pose_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise LibraryDeletionServiceError(f"Cannot verify Costume Pose state before deletion: {pose_path}") from exc
            for pair in (value.get("pairs") or {}).values():
                if (any(candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
                        for candidate in (pair.get("candidates") or {}).values())
                        or (pair.get("review") or {}).get("status") == "RUNNING"):
                    raise LibraryDeletionServiceError("Wait for active Costume Pose work and publications before deletion.")

    def _pose_inventory_ids(self, character, phase="", costume=""):
        root = self.paths.state_path("CostumePoses", quote(character, safe="-_."))
        if phase:
            root = root / quote(phase, safe="-_.")
        result = set()
        for pose_path in root.rglob("poses.json") if root.is_dir() else ():
            try:
                record = json.loads(pose_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise LibraryDeletionServiceError(f"Cannot read Costume Pose state: {pose_path}") from exc
            scope = record.get("scope") or {}
            if costume and scope.get("costume") != costume and scope.get("outerwear") != costume:
                continue
            for pair in (record.get("pairs") or {}).values():
                for candidate in (pair.get("candidates") or {}).values():
                    asset_id = candidate.get("asset_id")
                    if candidate.get("locked") and isinstance(asset_id, str) and asset_id:
                        result.add(asset_id)
        return result

    def delete_costume(self, character, phase, costume_slug, *, confirm_ids=None, expected_versions=None):
        from zet.services.fitting_room_service import fitting_phase_lock
        with fitting_phase_lock(self.paths.config.base_library_path, self.paths.config.universe_id, character, phase):
            return self._delete_costume_locked(character, phase, costume_slug, confirm_ids=confirm_ids,
                                               expected_versions=expected_versions)

    def _delete_costume_locked(self, character, phase, costume_slug, *, confirm_ids=None, expected_versions=None):
        from zet.services.image_usage_service import usage_mutation
        from zet.services.workflow_storage import file_lock
        character, phase = self._name(character, "character"), self._name(phase, "phase")
        costume_slug = self._name(costume_slug, "costume")
        container = self._costume_container_dir(character, phase, costume_slug)
        with usage_mutation(self.paths, self.paths.character_path(character, phase), tree=True):
            with ExitStack() as locks:
                paths = {container / "container.json"} | {path for path, _ in template_containers(self.paths.config.base_library_path, character, phase, costume_slug)}
                for path in sorted(paths):
                    locks.enter_context(file_lock(path.with_suffix(".lock")))
                with self.entity_repository.transaction() as connection:
                    return self._delete_costume(character, phase, costume_slug, connection, confirm_ids, expected_versions)

    def _delete_phase(self, character: str, phase: str, connection, confirm_ids, expected_versions) -> str:
        character, phase = self._name(character, "character"), self._name(phase, "phase")
        phase_path = self.paths.character_path(character, phase)
        if not phase_path.is_dir():
            raise LibraryDeletionServiceError(f"Character phase not found: {character} / {phase}")
        self._assert_pose_idle(character, phase)
        pose_templates = self._pose_templates()
        pose_templates.validate_removal(character, phase)
        character_entity = self.entity_repository.fetchone(
            "SELECT entity_id FROM entities WHERE lower(name)=lower(?) AND entity_type='character'", (character,)
        )
        variant = self.entity_repository.fetchone(
            "SELECT variant_id FROM variants WHERE entity_id=? AND lower(name)=lower(?) AND variant_type='life_stage'",
            (character_entity["entity_id"], phase),
        ) if character_entity else None
        ids = [row["asset_id"] for row in self.entity_repository.fetchall(
            "SELECT DISTINCT a.asset_id FROM assets a JOIN asset_entities ae ON ae.asset_id=a.asset_id WHERE ae.variant_id=?",
            (variant["variant_id"],),
        )] if variant else []
        ids = sorted(set(ids) | self._pose_inventory_ids(character, phase))
        from zet.services.image_deletion_service import confirm_image_deletion
        confirm_image_deletion(connection, ids, confirm_ids, expected_versions)
        archive = self._archive(character, phase, "phase")
        self._move(phase_path, archive / "Characters" / character / phase)
        container_phase = self.paths.state_path(
            "CharacterAssetContainers", quote(character, safe="-_."), quote(phase, safe="-_."))
        self._move(container_phase, archive / "CharacterAssetContainers" / character / phase)
        self._move(self.paths.character_asset_path(character, phase), archive / "Assets" / character / phase)
        self._move(self.paths.pipeline_base_path(character, phase), archive / "Pipelines" / character / phase)
        self._move(self.paths.pipeline_candidates_path("Character-Pipeline", character, phase), archive / "PipelineCandidates" / character / phase)
        self._move(self.local_sources.store.workspace_path(character, phase).parent, archive / "LocalAssets" / character / phase)
        self._move(self.paths.state_path("CostumePoses", quote(character, safe="-_."), quote(phase, safe="-_.")),
                   archive / "CostumePoses" / character / phase)
        for scope in ("phase", "outfit", "pair"):
            self._move(self.paths.state_path("CostumePoseTemplates", scope, quote(character, safe="-_."),
                                              quote(phase, safe="-_.")),
                       archive / "CostumePoseTemplates" / scope / character / phase)

        self._purge_assets(ids, archive, connection)
        pose_templates.invalidate_proposals(
            lambda item: (item.get("scope") or {}).get("character") == character
                and (item.get("scope") or {}).get("phase") == phase,
            "The character phase was removed after this proposal.")
        if variant:
            connection.execute("DELETE FROM variants WHERE variant_id=?", (variant["variant_id"],))
        return str(archive)

    def _delete_costume(self, character: str, phase: str, costume_slug: str, connection, confirm_ids, expected_versions) -> str:
        character, phase = self._name(character, "character"), self._name(phase, "phase")
        costume_slug = self._name(costume_slug, "costume")
        pose_templates = self._pose_templates()
        pose_templates.validate_removal(character, phase, costume_slug)
        costumes = self.paths.character_path(character, phase).glob("Costume_*.md")
        # Resolve only against canonical template filenames, never an arbitrary request path.
        match = next((path for path in costumes if path.stem.removeprefix("Costume_") == costume_slug), None)
        if match is None:
            raise LibraryDeletionServiceError(f"Costume not found: {costume_slug}")
        costume_name = self.paths_costume_name(costume_slug)
        container_dir, container_asset_ids = self._costume_container_inventory_ids(character, phase, costume_slug)
        # Modern origins identify the costume; legacy checksum-only origins must
        # be attributed by their exact catalog classification below.
        origin_prefix = f"local:Costume-Dressing:{character}:{phase}:"
        slug_prefix = origin_prefix + costume_slug.casefold() + ":"
        name_prefix = origin_prefix + costume_name.casefold() + ":"
        entity_assets = self.entity_repository.fetchall(
            """SELECT DISTINCT a.asset_id FROM assets a
               LEFT JOIN asset_entities ae ON ae.asset_id=a.asset_id
               LEFT JOIN entities e ON e.entity_id=ae.entity_id
               WHERE lower(substr(a.origin_key,1,length(?)))=lower(?)
                  OR lower(substr(a.origin_key,1,length(?)))=lower(?)
                  OR (e.entity_type='costume' AND lower(e.name)=lower(?) AND EXISTS (
                      SELECT 1 FROM asset_entities subject
                      JOIN entities character_entity ON character_entity.entity_id=subject.entity_id
                      JOIN variants phase_variant ON phase_variant.variant_id=subject.variant_id
                      WHERE subject.asset_id=a.asset_id AND character_entity.entity_type='character'
                        AND lower(character_entity.name)=lower(?) AND phase_variant.variant_type='life_stage'
                        AND lower(phase_variant.name)=lower(?)
                  ))""",
            (slug_prefix, slug_prefix, name_prefix, name_prefix, costume_name, character, phase),
        )
        asset_ids = {row["asset_id"] for row in entity_assets}
        asset_ids.update(self._pose_inventory_ids(character, phase, costume_slug))
        if container_asset_ids:
            placeholders = ",".join("?" for _ in container_asset_ids)
            asset_ids.update(row["asset_id"] for row in self.entity_repository.fetchall(
                f"SELECT asset_id FROM assets WHERE asset_id IN ({placeholders})", tuple(container_asset_ids)))
        from zet.services.image_deletion_service import confirm_image_deletion
        from zet.services.fitting_room_service import FittingRoomService
        fitting = FittingRoomService(self.app, Path(__file__).resolve().parents[2])
        rooms = fitting.removal_rooms(character, phase, costume_slug)
        confirm_image_deletion(connection, sorted(asset_ids), confirm_ids, expected_versions,
                               extra_images=fitting.removal_effects(rooms))
        pose_root = self.paths.state_path("CostumePoses")
        pose_phase_root = pose_root / quote(character, safe="-_.") / quote(phase, safe="-_.")
        pose_costume_root = pose_phase_root / quote(costume_slug, safe="-_.")
        outerwear_pose_roots = [(base_root.name, base_root / "outerwear" / quote(costume_slug, safe="-_."))
                                for base_root in (pose_phase_root.iterdir() if pose_phase_root.is_dir() else ()) if base_root.is_dir()
                                and (base_root / "outerwear" / quote(costume_slug, safe="-_.")).is_dir()
                                and base_root != pose_costume_root]
        for pose_path in pose_costume_root.rglob("poses.json") if pose_costume_root.is_dir() else []:
            if pose_path.with_suffix(".inventory-journal").is_file():
                raise LibraryDeletionServiceError("Recover pending Costume Pose publications before removing the costume.")
            try:
                pose = json.loads(pose_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise LibraryDeletionServiceError(f"Cannot read Costume Pose state: {pose_path}") from exc
            for pair in (pose.get("pairs") or {}).values():
                if (any(candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
                        for candidate in (pair.get("candidates") or {}).values())
                        or (pair.get("review") or {}).get("status") == "RUNNING"):
                    raise LibraryDeletionServiceError("Wait for Costume Pose renders and reviews to finish before removing the costume.")
        archive = self._archive(character, phase, f"costume_{costume_slug}")
        for room in rooms:
            self._move(room, archive / "FittingRooms" / room.relative_to(fitting.library_root / "_state" / "FittingRooms"))
        self._move(match, archive / "Templates" / match.name)
        for path, record in template_containers(self.paths.config.base_library_path, character, phase, costume_slug):
            if record["scope"].get("outerwear") == costume_slug:
                self._move(path.parent, archive / "CharacterAssetContainers" / character / phase / record["scope"]["costume"] / "outerwear" / costume_slug)
        self._move(container_dir, archive / "CharacterAssetContainers" / character / phase / costume_slug)
        self._move(pose_costume_root, archive / "CostumePoses" / character / phase / costume_slug)
        for base_costume, path in outerwear_pose_roots:
            self._move(path, archive / "CostumePoses" / "outerwear" / base_costume / costume_slug)
        for scope in ("outfit", "pair"):
            self._move(self.paths.state_path("CostumePoseTemplates", scope, quote(character, safe="-_."),
                quote(phase, safe="-_."), quote(costume_slug, safe="-_.")),
                archive / "CostumePoseTemplates" / scope / character / phase / costume_slug)
            template_root = self.paths.state_path("CostumePoseTemplates", scope, quote(character, safe="-_."),
                                                  quote(phase, safe="-_."))
            for base_root in template_root.iterdir() if template_root.is_dir() else ():
                outerwear_path = base_root / quote(costume_slug, safe="-_.")
                if base_root.name != quote(costume_slug, safe="-_.") and outerwear_path.is_dir():
                    self._move(outerwear_path, archive / "CostumePoseTemplates" / "outerwear" /
                               scope / base_root.name / quote(costume_slug, safe="-_."))

        slug_dir = re.sub(r"[^A-Za-z0-9_-]+", "_", costume_name).strip("_") or "Costume"
        candidate_root = self.paths.pipeline_candidates_path("Character-Pipeline", character, phase)
        self._move(candidate_root / "Costume-Dressing" / slug_dir, archive / "PipelineCandidates" / "Costume-Dressing" / slug_dir)
        self._move(candidate_root / "locked" / "Costume-Dressing" / slug_dir, archive / "PipelineCandidates" / "locked" / "Costume-Dressing" / slug_dir)

        turnaround_path = self.paths.character_path(character, phase) / "TurnaroundSheets.json"
        old_turnaround = f"Local-Costume-Dressing_{re.sub(r'[^A-Za-z0-9]+', '-', costume_name).strip('-') or 'default'}"
        if turnaround_path.is_file():
            data = json.loads(turnaround_path.read_text(encoding="utf-8"))
            rows = data.get("turnarounds", [])
            removed = [row for row in rows if isinstance(row, dict) and row.get("turnaround_id") == old_turnaround]
            data["turnarounds"] = [row for row in rows if row not in removed]
            if removed:
                write_json_atomic(turnaround_path, data)
        self._move(self.paths.pipeline_base_path(character, phase) / "Turnaround" / old_turnaround,
                   archive / "Pipelines" / "Turnaround" / old_turnaround)
        self._move(self.paths.character_asset_path(character, phase) / "Turnarounds" / f"{old_turnaround}.png",
                   archive / "Assets" / "Turnarounds" / f"{old_turnaround}.png")

        store_path = self.local_sources.store.workspace_path(character, phase)
        if store_path.is_file():
            data = json.loads(store_path.read_text(encoding="utf-8"))
            records = data.get("assets", {})
            qualifier = costume_name.casefold()
            removed_keys = [key for key, row in records.items() if str(row.get("pipeline", "")).casefold() == "costume-dressing"
                            and str(row.get("qualifier") or "").casefold() == qualifier]
            for key in removed_keys:
                record = records.pop(key)
                for field in ("image_path", "locked_image_path"):
                    source = Path(str(record.get(field) or ""))
                    if source.is_file():
                        self._move(source, archive / "LocalAssets" / source.name)
            # Remove dangling lineage edges from any remaining local asset records.
            removed_set = set(removed_keys)
            for row in records.values():
                row["dependencies"] = [dep for dep in row.get("dependencies", [])
                                       if not isinstance(dep, dict) or dep.get("key") not in removed_set]
            write_json_atomic(store_path, data)

        self._purge_assets(sorted(asset_ids), archive, connection)
        pose_templates.invalidate_proposals(
            lambda item: (item.get("scope") or {}).get("character") == character
                and (item.get("scope") or {}).get("phase") == phase
                and ((item.get("scope") or {}).get("costume") == costume_slug
                     or (item.get("scope") or {}).get("outerwear") == costume_slug),
            "The costume was removed after this proposal.")
        return str(archive)

    @staticmethod
    def paths_costume_name(slug: str) -> str:
        return " ".join(part for part in slug.replace("-", "_").split("_") if part)
