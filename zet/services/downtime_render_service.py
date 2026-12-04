"""Low-frequency admission of ordinary Final renders for enrolled boards."""
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from urllib.parse import urlencode

from zet.repositories.downtime_render_repository import DowntimeRenderRepository
from zet.services.atomic_file_service import write_json_atomic


class DowntimeRenderService:
    FIELDS = {
        "character": ("character", "phase", "pipeline", "costume", "view"),
        "minor": ("session_id", "view"),
        "narrative": ("story", "scene", "target"),
        "image": ("asset_id",),
    }

    def __init__(self, app):
        self.app = app
        self.repository = DowntimeRenderRepository(app)

    @classmethod
    def identity(cls, value):
        if not isinstance(value, dict) or value.get("kind") not in cls.FIELDS:
            raise ValueError("Choose a supported Candidate Board.")
        keys = ("kind", *cls.FIELDS[value["kind"]])
        if set(value) != set(keys) or any(not isinstance(value[k], str) or len(value[k]) > 300
                                         or (not value[k] and k != "costume") for k in keys):
            raise ValueError("Invalid Candidate Board identity.")
        return {k: value[k] for k in keys}

    def status(self, identity):
        identity = self.identity(identity)
        with self.repository.locked():
            return {"enabled": self.repository.key(identity) in self.repository.read()}

    def set(self, identity, enabled, label=""):
        if type(enabled) is not bool or not isinstance(label, str) or len(label) > 500:
            raise ValueError("Choose whether to fill this board in downtime.")
        return self.repository.set(self.identity(identity), enabled, label)

    def listing(self):
        with self.repository.locked():
            rows = list(self.repository.read().values())
        return [{**row, "universe_id": self.app.universe_id, "url": self.board_url(row["identity"])} for row in rows]

    def list_all(self, resolve_app, show_nsfw=True):
        rows = []
        hidden = self.app.universe_service.hidden_universe_ids(show_nsfw)
        for descriptor in self.app.universe_service.list_universes():
            if descriptor["universe_id"] in hidden:
                continue
            if (Path(descriptor["root"]) / "_state/DowntimeRendering/boards.json").is_file():
                rows.extend(type(self)(resolve_app(descriptor["universe_id"])).listing())
        return rows

    def board_url(self, identity):
        kind = identity["kind"]
        params = {"universe_id": self.app.universe_id}
        if kind == "character":
            params.update(page="character-asset-container", **{k: identity[k] for k in self.FIELDS[kind]})
        elif kind == "minor":
            params.update(page="minor-characters", minor_character=identity["session_id"], view=identity["view"])
        elif kind == "image":
            params.update(page="image-generation", generation_asset=identity["asset_id"])
        else:
            params.update(page="narrative", story=identity["story"], scene=identity["scene"], target=identity["target"])
        return "/?" + urlencode(params)

    @staticmethod
    def idle(status, minutes, now):
        try:
            if status.get("jobs_busy") is not False or status.get("local_execution_blocked"):
                return False
            observed = datetime.fromisoformat(status["observed_at"].replace("Z", "+00:00"))
            since = datetime.fromisoformat(status["idle_since"].replace("Z", "+00:00"))
            return (0 <= (now - observed).total_seconds() <= 90 and since <= observed
                    and (now - since).total_seconds() >= minutes * 60)
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
            return False

    def fill(self, identity):
        kind = identity["kind"]
        args = {k: identity[k] for k in self.FIELDS[kind]}
        if kind == "character":
            from zet.services.character_asset_container_service import CharacterAssetContainerService
            return CharacterAssetContainerService(self.app).fill_downtime(**args)
        if kind == "minor":
            return self.app.minor_character_service.fill_downtime(**args)
        if kind == "narrative":
            return self.app.narrative_generation_service.fill_downtime(**args)
        from zet.services.image_service_runtime import image_services
        from zet.services.image_generation_workspace_service import ImageGenerationWorkspace
        return ImageGenerationWorkspace(image_services(self.app)[0]).asset(args["asset_id"]).fill_downtime()

    @classmethod
    def sweep(cls, coordinator):
        """Called only with the common coordinator lease held."""
        app = coordinator.app
        marker = coordinator.root / "downtime-check.json"
        now = datetime.now(timezone.utc)
        try:
            previous = json.loads(marker.read_text(encoding="utf-8"))
            elapsed = now.timestamp() - float(previous["checked_at"])
            if 0 <= elapsed < 60:
                return
        except (OSError, ValueError, KeyError, TypeError):
            pass
        write_json_atomic(marker, {"checked_at": now.timestamp()})
        enrolled = []
        for descriptor in app.universe_service.list_universes():
            root = Path(descriptor["root"]) / "_state/DowntimeRendering/boards.json"
            if not root.is_file():
                continue
            try:
                target = coordinator.resolve_app(descriptor["universe_id"])
                service = cls(target)
                with service.repository.locked():
                    if service.repository.read():
                        enrolled.append(service)
            except (OSError, ValueError, KeyError):
                continue
        if not enrolled:
            return
        try:
            path = app.ai_proxy_service.ai_proxy_path_service.file_proxy_client.root / "Control/execution_status.json"
            status = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not cls.idle(status, app.config.ai_harvest_downtime_idle_minutes, now):
            return
        for service in enrolled:
            repository = service.repository
            with repository.locked():
                entries = [(key, row["enrollment_id"]) for key, row in repository.read().items()]
            for key, enrollment_id in entries:
                try:
                    with repository.locked():
                        boards = repository.read()
                        if boards.get(key, {}).get("enrollment_id") != enrollment_id:
                            continue
                        identity = cls.identity(boards[key]["identity"])
                        if service.fill(identity):
                            boards.pop(key)
                            repository.write(boards)
                except (ValueError, KeyError, FileNotFoundError):
                    # Expected domain prerequisites and concurrent state changes are silent skips.
                    continue
                except Exception:
                    logging.getLogger(__name__).exception("Downtime fill failed for %s", service.app.universe_id)
