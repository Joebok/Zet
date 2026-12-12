"""Selected-character overview and actions backed by current published images."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote
from typing import Any

from zet.services.local_asset_store_service import LocalAssetStoreService
from zet.services.local_asset_source_service import LocalAssetSourceService
from zet.services.image_thumbnail_service import ImageThumbnailService


class LocalCharacterOverviewError(ValueError):
    pass


class LocalCharacterOverviewService:
    PIPELINES = (
        ("body-reference", "Body-Reference"),
        ("head-image-edit", "Head-Image (Edit)"),
        ("character-assembly", "Character Assembly"),
    )

    def __init__(self, app: Any, project_root: str | Path | None = None):
        self.app = app
        self.library_root = Path(app.config.base_library_path).resolve()
        self.sources = LocalAssetSourceService(LocalAssetStoreService(self.library_root))
        runtime = str(getattr(app.config, "runtime_root", "") or "")
        if not runtime:
            import os
            runtime = str(Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "Zet")
        self.thumbnail_cache = Path(runtime).resolve() / "cache" / "character-overview-thumbnails"
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        self.views = list(DISPLAY_VIEW_ORDER)

    @staticmethod
    def _image_key(scope: dict[str, Any], view: str = "") -> tuple[str, str, str, str]:
        """Match published images by scope identifiers, independent of labels."""
        return (str(scope.get("pipeline") or "").casefold(),
                str(scope.get("base_costume", scope.get("costume")) or "").casefold(),
                str(scope.get("outerwear") or ""),
                str(view or scope.get("view") or "").upper())

    def overview(self, character: str, phase: str, universe_id: str = "") -> dict[str, Any]:
        if universe_id and universe_id != str(self.app.universe_id):
            raise LocalCharacterOverviewError("The requested universe is not active.")
        character, phase = str(character).strip(), str(phase).strip()
        if not character or not phase:
            raise LocalCharacterOverviewError("Choose a character and phase.")
        source_rows = self.sources.list_sources(character, phase)
        costumes = self.app.list_costumes(character, phase)
        groups = [{"pipeline": pipeline, "label": label, "costume": "", "views": []}
                  for pipeline, label in self.PIPELINES]
        for costume in costumes:
            if costume.costume_type == "outerwear":
                continue
            groups.append({"pipeline": "costume-dressing", "label": costume.name,
                           "costume": costume.slug, "template_path": costume.path, "views": []})
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        costumes_by_slug = {item.slug: item for item in costumes}
        for scope in CharacterAssetContainerService(self.app).saved_scopes(character, phase):
            base = costumes_by_slug.get(scope["costume"])
            layer = costumes_by_slug.get(scope["outerwear"])
            groups.append({"pipeline": "costume-dressing",
                           "label": f"{base.name if base else scope['costume'].replace('_', ' ')} + {layer.name if layer else scope['outerwear'].replace('_', ' ')}",
                           "costume": scope["costume"], "outerwear": scope["outerwear"],
                           "template_path": layer.path if layer else "",
                           "template_label": f"Outerwear template: {layer.name}" if layer else "",
                           "views": []})
        lookup = {self._image_key(row): row for row in source_rows}
        for group in groups:
            for view in self.views:
                row = lookup.get(self._image_key(group, view))
                thumb = ""
                version = ""
                if row:
                    image = Path(row["image_path"]).resolve()
                    if image.is_relative_to(self.library_root) and image.is_file():
                        stat = image.stat()
                        version = f"{stat.st_size}-{stat.st_mtime_ns}"
                        params = f"character={quote(character)}&phase={quote(phase)}&view={quote(view)}&universe_id={quote(str(self.app.universe_id))}"
                        if group["costume"]:
                            params += f"&costume={quote(group['costume'])}"
                        if group.get("outerwear"):
                            params += f"&outerwear={quote(group['outerwear'])}"
                        thumb = (f"/api/local/character-overview/thumbnail/{group['pipeline']}?{params}&v={version}"
                                 f"&thumbnail_revision={ImageThumbnailService.REVISION}")
                group["views"].append({"view": view, "thumbnail_url": thumb,
                                       "locked": bool(thumb), "render_mode": row.get("render_mode", "") if row and thumb else ""})
        status = self.app.character_onboarding_status(character, phase)
        return {"character": character, "phase": phase, "ready": bool(status.template_ready),
                "character_template_path": status.template_path,
                "groups": groups, "views": self.views}

    def enable_downtime(self, character: str, phase: str, pipeline: str,
                        costume: str = "", universe_id: str = "", outerwear: str = "") -> dict[str, Any]:
        """Enroll every currently unlocked view in one overview container."""
        if universe_id != str(self.app.universe_id):
            raise LocalCharacterOverviewError("The requested universe is not active.")
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        from zet.services.downtime_render_service import DowntimeRenderService

        downtime = DowntimeRenderService(self.app)
        if not downtime.enabled_for_app(self.app):
            raise LocalCharacterOverviewError("Downtime scheduling is disabled in a development session.")

        containers = CharacterAssetContainerService(self.app)
        detail = containers.detail(character, phase, pipeline, costume, outerwear=outerwear)
        scope = detail["scope"]
        data = self.overview(scope["character"], scope["phase"], universe_id)
        group = next((item for item in data["groups"]
                      if item["pipeline"] == scope["pipeline"]
                      and item.get("costume", "") == scope["costume"] and item.get("outerwear", "") == scope.get("outerwear", "")), None)
        if group is None:
            raise LocalCharacterOverviewError("The selected overview container is unavailable.")
        views = [item["view"] for item in group["views"] if not item["locked"]]
        enabled = []
        for view in views:
            identity = {"kind": "character", "character": scope["character"],
                        "phase": scope["phase"], "pipeline": scope["pipeline"],
                        "costume": scope["costume"], "outerwear": scope.get("outerwear", ""), "view": view}
            label = f"{scope['character']} · {scope['phase']} · {scope['pipeline']} · {view}"
            if scope["costume"]:
                label = f"{scope['character']} · {scope['phase']} · {scope['pipeline']} · {scope['costume']} · {view}"
            try:
                enrollment = downtime.set(identity, True, label)
            except Exception as exc:
                if enabled:
                    raise LocalCharacterOverviewError(
                        f"Enabled {len(enabled)} of {len(views)} views before a save failed. "
                        "Retry safely to finish enabling this container.") from exc
                raise LocalCharacterOverviewError(str(exc)) from exc
            if enrollment["enabled"]:
                enabled.append(view)
        return {"character": scope["character"], "phase": scope["phase"],
                "pipeline": scope["pipeline"], "costume": scope["costume"],
                "enabled_views": enabled}

    def thumbnail(self, character: str, phase: str, pipeline: str, view: str,
                  costume: str = "", universe_id: str = "", version: str = "", outerwear: str = "") -> Path:
        if universe_id and universe_id != str(self.app.universe_id):
            raise LocalCharacterOverviewError("The requested universe is not active.")
        key = self._image_key({"pipeline": pipeline, "costume": costume, "outerwear": outerwear, "view": view})
        row = next((item for item in self.sources.list_sources(character, phase, pipeline=pipeline)
                    if self._image_key(item) == key), None)
        if not row:
            raise LocalCharacterOverviewError("No locked image exists for this view.")
        image = Path(row["image_path"]).resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise LocalCharacterOverviewError("The locked image is unavailable.")
        return _thumbnail(image, self.thumbnail_cache, version)

    def image(self, character: str, phase: str, pipeline: str, view: str,
              costume: str = "", universe_id: str = "", outerwear: str = "") -> Path:
        if universe_id and universe_id != str(self.app.universe_id):
            raise LocalCharacterOverviewError("The requested universe is not active.")
        key = self._image_key({"pipeline": pipeline, "costume": costume, "outerwear": outerwear, "view": view})
        row = next((item for item in self.sources.list_sources(character, phase, pipeline=pipeline)
                    if self._image_key(item) == key), None)
        if not row:
            raise LocalCharacterOverviewError("No locked image exists for this view.")
        image = Path(row["image_path"]).resolve()
        if not image.is_relative_to(self.library_root) or not image.is_file():
            raise LocalCharacterOverviewError("The locked image is unavailable.")
        return image


def _thumbnail(source: Path, cache: Path, version: str) -> Path:
    return ImageThumbnailService(cache, max_side=480).create(source, version)
