from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from PIL import Image

from zet.models.asset import Asset
from zet.models.identity_key import IdentityKey
from zet.repositories.asset_repository import AssetRepository
from zet.repositories.identity_key_repository import IdentityKeyRepository
from zet.services.character_grid_service import CharacterGridOptions, CharacterGridService
from zet.services.entity_library_service import EntityLibraryService
from zet.services.path_service import PathService
from zet.services.local_asset_source_service import LocalAssetSourceService
from zet.services.workflow_storage import file_lock
from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic


@dataclass(frozen=True)
class IdentityKeyPreview:
    """Describe a generated identity key preview crop."""
    preview_path: str
    source_image_path: str
    crop_percent: float
    crop_box: list[int]
    analysis_path: str


@dataclass(frozen=True)
class IdentityCrop:
    image_path: Path
    analysis_path: Path
    crop_box: list[int]


class IdentityKeyServiceError(Exception):
    """Report identity key workflow failures."""


class IdentityKeyService:
    """Manage deterministic identity key crops derived from locked assets."""

    def __init__(
        self,
        asset_repository: AssetRepository,
        identity_key_repository: IdentityKeyRepository,
        path_service: PathService,
        entity_library: EntityLibraryService,
        local_sources: LocalAssetSourceService | None = None,
    ):
        """Create an identity key service."""
        self.asset_repository = asset_repository
        self.identity_key_repository = identity_key_repository
        self.path_service = path_service
        self.entity_library = entity_library
        self.local_sources = local_sources
        self.grid_service = CharacterGridService()

    def _timestamp(self) -> str:
        """Return an ISO timestamp for metadata updates."""
        return datetime.now().isoformat(timespec="microseconds")

    @staticmethod
    def _reference_key(key: IdentityKey) -> str:
        scope = json.dumps([key.character, key.phase, key.identity_key_id])
        return f"identity-key.{hashlib.sha256(scope.encode()).hexdigest()}"

    def _with_publication(self, key: IdentityKey) -> IdentityKey:
        key.inventory_asset_id = self.entity_library.identity_key_publication(self._reference_key(key))
        return key

    def _write_lock(self, character: str, phase: str):
        if any(not part or part in {".", ".."} or re.search(r"[/\\:]", part) for part in (character, phase)):
            raise IdentityKeyServiceError("Invalid Identity Key character or phase.")
        path = self.path_service.resolve_served_path(self.path_service.character_path(character, phase))
        if not path.is_relative_to(self.path_service.entity_library_root()):
            raise IdentityKeyServiceError("The Identity Key phase is outside this universe.")
        return file_lock(path / "IdentityKeys.lock")

    def _publish(self, key: IdentityKey) -> IdentityKey:
        operation_id = uuid4().hex
        key.inventory_asset_id = self.entity_library.publish_identity_key(
            key, self.path_service.resolve_path(key.image_path), self._reference_key(key),
            operation_id=operation_id,
            before_commit=None,
        )
        return key

    def set_locked(self, character: str, phase: str, identity_key_id: str, locked: bool) -> IdentityKey:
        with self._write_lock(character, phase):
            key = self.get_identity_key(character, phase, identity_key_id)
            if locked:
                return key if key.inventory_asset_id else self._publish(key)
            self.entity_library.unpublish_identity_key(self._reference_key(key))
            key.inventory_asset_id = None
            return key

    def _source_asset(self, character: str, phase: str, source_asset_id: int) -> Asset:
        """Return and validate a locked source asset."""
        asset = self.asset_repository.get_asset(character, phase, source_asset_id)
        if asset.asset_state != "LOCKED" or asset.pipeline_stage != "LOCKED":
            raise IdentityKeyServiceError("Identity Keys can only be created from LOCKED assets.")
        return asset

    def _source_image_path(self, asset: Asset) -> Path:
        """Return and validate the source locked image path."""
        source_path = self.path_service.locked_image_path(asset)
        if not source_path.exists():
            raise IdentityKeyServiceError(f"Locked image not found for Asset {asset.asset_id}: {source_path}")
        return source_path

    def _crop(self, source_path: Path, output_dir: Path, output_name: str, crop_percent: float):
        """Run the shared deterministic crop routine."""
        return self.grid_service.crop_identity_image(
            source_path,
            output_dir,
            output_name,
            crop_percent,
            CharacterGridOptions(
                tolerance=50.0,
                crop_width_to_character=True,
                crop_height_percent=crop_percent,
                diagnostics=True,
                debug_grid=False,
            ),
        )

    def list_identity_keys(self, character: str, phase: str) -> list[IdentityKey]:
        """List identity keys for a character phase."""
        return [
            self._with_publication(key)
            for key in self.identity_key_repository.list_identity_keys(character, phase)
        ]

    def get_identity_key(self, character: str, phase: str, identity_key_id: str) -> IdentityKey:
        """Return one identity key by id."""
        return self._with_publication(self.identity_key_repository.get_identity_key(character, phase, identity_key_id))

    def _saved_source(self, key: IdentityKey) -> dict:
        """Restore this record's source, independently of the current category lock."""
        source = {
            "source_key": key.source_local_key or f"saved:{key.identity_key_id}",
            "pipeline": key.source_pipeline, "view": key.source_body_view,
            "costume": key.source_costume or "", "render_mode": key.source_render_mode,
            "inventory_asset_id": key.source_inventory_asset_id,
        }
        path = self.path_service.resolve_served_path(key.source_image_path)
        if not path.is_relative_to(self.path_service.entity_library_root()) or not path.is_file():
            raise IdentityKeyServiceError("The saved source image is unavailable. Choose a replacement source.")
        return {**source, "image_path": str(path)}

    def _current_source(self, character: str, phase: str, source_local_key: str,
                        previous: IdentityKey | None = None) -> dict:
        if self.local_sources is None:
            raise IdentityKeyServiceError("Local Identity Key sources are unavailable.")
        if previous and source_local_key == (previous.source_local_key or f"saved:{previous.identity_key_id}"):
            return self._saved_source(previous)
        for source in self.local_sources.list_sources(character, phase):
            if source["source_key"] == source_local_key:
                return source
        category_key = source_local_key.removeprefix("final:")
        return self.local_sources.get_category_source(character, phase, category_key)

    def _source_pixels(self, source: dict):
        path = self.path_service.resolve_served_path(source["image_path"])
        if not path.is_relative_to(self.path_service.entity_library_root()) or not path.is_file():
            raise IdentityKeyServiceError("Source image is unavailable in this universe.")
        data = path.read_bytes()
        with Image.open(BytesIO(data)) as image:
            pixels = image.convert("RGBA")
        return pixels, {**source, "image_path": str(path),
                        "image_sha256": hashlib.sha256(data).hexdigest(),
                        "image_size": list(pixels.size)}

    @staticmethod
    def _validate_box(box, size) -> list[int]:
        if (not isinstance(box, (list, tuple)) or len(box) != 4
                or any(type(value) is not int for value in box)):
            raise IdentityKeyServiceError("Crop bounds must be four integer pixel coordinates.")
        left, top, right, bottom = box
        if not (0 <= left < right <= size[0] and 0 <= top < bottom <= size[1]):
            raise IdentityKeyServiceError("Choose a positive crop rectangle inside the source image.")
        return list(box)

    def _rectangle_crop(self, pixels, source: dict, output_path: Path, box) -> IdentityCrop:
        box = self._validate_box(box, pixels.size)
        output = BytesIO()
        pixels.crop(tuple(box)).save(output, format="PNG")
        write_bytes_atomic(output_path, output.getvalue())
        analysis_path = output_path.parent / "analysis.json"
        write_json_atomic(analysis_path, {
            "crop_mode": "rectangle", "crop_box": box,
            "source_image_size": source["image_size"], "source_sha256": source["image_sha256"],
        })
        return IdentityCrop(output_path, analysis_path, box)

    def _restore_box(self, key: IdentityKey, source: dict) -> list[int]:
        box = key.crop_box
        if key.crop_mode == "rectangle":
            if key.source_image_size != source["image_size"]:
                raise IdentityKeyServiceError("The saved source dimensions changed. Draw a new crop or choose a replacement source.")
        else:
            if key.source_sha256 and key.source_sha256 != source["image_sha256"]:
                raise IdentityKeyServiceError("The saved source bytes changed. Draw a new crop or choose a replacement source.")
            analysis = {}
            if key.analysis_path:
                path = self.path_service.resolve_served_path(key.analysis_path)
                if path.is_relative_to(self.path_service.entity_library_root()) and path.is_file():
                    analysis = json.loads(path.read_text(encoding="utf-8"))
            measurements = analysis.get("source", {})
            if box and measurements.get("scaled_width") and measurements.get("scaled_height"):
                width, height = source["image_size"]
                box = [round(box[0] * width / measurements["scaled_width"]),
                       round(box[1] * height / measurements["scaled_height"]),
                       round(box[2] * width / measurements["scaled_width"]),
                       round(box[3] * height / measurements["scaled_height"])]
            elif not box:
                with TemporaryDirectory(prefix="zet-identity-preview-") as folder:
                    result = self._crop(Path(source["image_path"]), Path(folder), "crop.png", key.crop_percent)
                    box = list(result.crop_box)
        return self._validate_box(box, source["image_size"])

    def editor_data(self, character: str, phase: str, identity_key_id: str) -> dict:
        with self._write_lock(character, phase):
            key = self.get_identity_key(character, phase, identity_key_id)
            source, box, notice = None, None, ""
            try:
                _, source = self._source_pixels(self._saved_source(key))
                box = self._restore_box(key, source)
                if key.source_sha256 and key.source_sha256 != source["image_sha256"]:
                    notice = "FYI: the saved source bytes differ from the original production record."
            except (OSError, ValueError, IdentityKeyServiceError) as exc:
                notice = str(exc)
            return {"identity_key": key, "source": source, "crop_box": box, "notice": notice}

    @staticmethod
    def _check_edit(previous: IdentityKey | None, expected_updated_at, rectangle: bool):
        if previous and previous.inventory_asset_id:
            raise IdentityKeyServiceError("Unlock the Identity Key before updating it.")
        if previous and (rectangle or expected_updated_at is not None) and expected_updated_at != previous.updated_at:
            raise IdentityKeyServiceError("This Identity Key changed in another editor. Reload it before updating.")

    @staticmethod
    def _check_source(source, expected_source_sha256, expected_source_size):
        if (not expected_source_sha256 or expected_source_sha256 != source["image_sha256"]
                or expected_source_size != source["image_size"]):
            raise IdentityKeyServiceError("The source image changed. Reload the source before saving its crop.")

    def preview_identity_key(
        self,
        character: str,
        phase: str,
        source_asset_id: int | None,
        label: str,
        crop_percent: float,
        identity_key_id: str | None = None,
        source_local_key: str | None = None,
        *, crop_box=None, expected_source_sha256=None, expected_source_size=None,
        expected_updated_at=None,
    ) -> IdentityKeyPreview:
        """Generate a temporary identity key preview crop."""
        if crop_box is not None:
            crop_percent = 100.0
        if not str(label or "").strip():
            raise IdentityKeyServiceError("Identity Key label is required.")
        if not source_local_key:
            raise IdentityKeyServiceError("Traditional pipeline assets are retired. Select a locked local image source.")
        with self._write_lock(character, phase):
            previous = self.get_identity_key(character, phase, identity_key_id) if identity_key_id else None
            self._check_edit(previous, expected_updated_at, crop_box is not None)
            pixels, local_source = self._source_pixels(self._current_source(character, phase, source_local_key, previous))
            source_path = Path(local_source["image_path"])
            preview_id = f"preview_{uuid4().hex}"
            output_dir = self.path_service.pipeline_base_path(character, phase) / "IdentityKeys" / preview_id
            if crop_box is not None:
                self._check_source(local_source, expected_source_sha256, expected_source_size)
                result = self._rectangle_crop(pixels, local_source, output_dir / "crop.png", crop_box)
            else:
                result = self._crop(source_path, output_dir, "crop.png", crop_percent)
        return IdentityKeyPreview(
            preview_path=str(result.image_path),
            source_image_path=str(source_path),
            crop_percent=crop_percent,
            crop_box=list(result.crop_box),
            analysis_path=str(result.analysis_path),
        )

    def save_identity_key(
        self,
        character: str,
        phase: str,
        source_asset_id: int | None,
        label: str,
        crop_percent: float,
        identity_key_id: str | None = None,
        source_local_key: str | None = None,
        *, crop_box=None, expected_source_sha256=None, expected_source_size=None,
        expected_updated_at=None,
    ) -> IdentityKey:
        """Create or update a saved identity key."""
        if crop_box is not None:
            crop_percent = 100.0
        with self._write_lock(character, phase):
            previous = self.get_identity_key(character, phase, identity_key_id) if identity_key_id else None
            self._check_edit(previous, expected_updated_at, crop_box is not None)
            return self._save_crop(character, phase, label, crop_percent, previous, source_local_key,
                                   crop_box, expected_source_sha256, expected_source_size)

    def _save_crop(
        self, character: str, phase: str, label: str, crop_percent: float,
        previous: IdentityKey | None, source_local_key: str | None,
        crop_box, expected_source_sha256, expected_source_size,
    ) -> IdentityKey:
        label = str(label or "").strip()
        if not label:
            raise IdentityKeyServiceError("Identity Key label is required.")
        if not source_local_key:
            raise IdentityKeyServiceError("Traditional pipeline assets are retired. Select a locked local image source.")
        pixels, local_source = self._source_pixels(self._current_source(character, phase, source_local_key, previous))
        if crop_box is not None:
            self._check_source(local_source, expected_source_sha256, expected_source_size)
            self._validate_box(crop_box, pixels.size)
        source_path = Path(local_source["image_path"])
        revision = uuid4().hex
        key_id = previous.identity_key_id if previous else f"IK_{revision}"
        output_path = self.path_service.identity_key_image_path(character, phase, revision)
        output_path = output_path.parent / revision / "crop.png"
        result = (self._rectangle_crop(pixels, local_source, output_path, crop_box) if crop_box is not None
                  else self._crop(source_path, output_path.parent, output_path.name, crop_percent))
        identity_key = IdentityKey(
            identity_key_id=key_id,
            character=character,
            phase=phase,
            label=label,
            crop_percent=crop_percent,
            source_asset_id=None,
            source_pipeline=local_source["pipeline"],
            source_body_view=local_source["view"],
            source_costume=local_source["costume"] or None,
            source_local_key=local_source["source_key"],
            source_render_mode=local_source["render_mode"],
            source_sha256=local_source["image_sha256"],
            source_inventory_asset_id=local_source["inventory_asset_id"],
            image_path=str(result.image_path),
            source_image_path=str(source_path),
            analysis_path=str(result.analysis_path),
            crop_box=list(result.crop_box),
            updated_at=self._timestamp(),
            crop_mode="rectangle" if crop_box is not None else "percent",
            source_image_size=local_source["image_size"],
        )
        self.identity_key_repository.save_identity_key(identity_key)
        return identity_key

    def delete_identity_key(self, character: str, phase: str, identity_key_id: str) -> IdentityKey:
        """Delete an identity key image and metadata record."""
        with self._write_lock(character, phase):
            identity_key = self.get_identity_key(character, phase, identity_key_id)
            if identity_key.inventory_asset_id:
                raise IdentityKeyServiceError("Unlock the Identity Key before deleting it.")
            self.identity_key_repository.delete_identity_key(character, phase, identity_key_id)
            if identity_key.image_path:
                self.path_service.resolve_path(identity_key.image_path).unlink(missing_ok=True)
            return identity_key
