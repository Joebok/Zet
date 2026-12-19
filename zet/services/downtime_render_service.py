"""Low-frequency admission of ordinary Final renders for enrolled boards."""
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
import json
import logging
import math
from pathlib import Path
from urllib.parse import urlencode

from zet.repositories.downtime_render_repository import DowntimeRenderRepository
from zet.services.atomic_file_service import write_json_atomic
from zet.services.config_service import ConfigService, ConfigServiceError
from zet.services.storage_health_service import storage_health


@dataclass(frozen=True)
class DowntimeFillResult:
    full: bool
    reserved: int
    locked: bool = False


class DowntimeAdmissionError(Exception):
    """A failed fill may have reserved work; stop further admission this pass."""


def fill_downtime_slots(limit, slots, read_slots, stage, candidates=None):
    """Called under the domain lock; account for durable image-slot reservations."""
    if type(limit) is not int or limit < 0:
        raise ValueError("Downtime slot limit must be a non-negative integer.")
    if candidates is not None and any(
            candidates.get(candidate_id, {}).get("locked")
            for candidate_id in slots if candidate_id):
        return DowntimeFillResult(slots.count(None) == 0, 0, locked=True)
    empty = slots.count(None)
    count = min(empty, limit)
    if count:
        try:
            stage(count)
        except (ValueError, KeyError, FileNotFoundError) as exc:
            try:
                unchanged = read_slots().count(None) == empty
            except Exception as read_error:
                raise DowntimeAdmissionError("Could not reconcile downtime reservations.") from read_error
            if not unchanged:
                raise DowntimeAdmissionError("Downtime admission failed after reserving slots.") from exc
            raise
    try:
        remaining = read_slots().count(None) if count else empty
    except Exception as exc:
        raise DowntimeAdmissionError("Could not reconcile downtime reservations.") from exc
    reserved = empty - remaining
    if not 0 <= reserved <= count:
        raise DowntimeAdmissionError("Downtime reservation count changed unexpectedly.")
    return DowntimeFillResult(remaining == 0, reserved)


@dataclass
class DowntimeAllowance:
    slots: int
    runtime_seconds: float
    morning_timestamp: float | None = None
    reserved: int = 0

    @classmethod
    def at(cls, settings, now, quality="final", local_zone=None):
        """Use OS local calendar rules by default, including future DST offsets."""
        local = datetime.fromtimestamp(now.timestamp(), local_zone)
        morning = time.fromisoformat(settings["downtime_morning"])
        bedtime = time.fromisoformat(settings["downtime_bedtime"])
        clock = local.time().replace(tzinfo=None)
        waking = (morning <= clock < bedtime if morning < bedtime
                  else clock >= morning or clock < bedtime)
        runtime_minutes = (settings["downtime_draft_render_runtime_minutes"] if quality == "draft"
                           else settings["downtime_final_render_runtime_minutes"])
        runtime = runtime_minutes * 60
        deadline = None
        seconds = settings["downtime_waking_max_minutes"] * 60
        if not waking:
            day = local.date() + timedelta(days=clock >= morning)
            # A naive timestamp uses the OS timezone for that date, rather than
            # carrying today's fixed UTC offset across a daylight saving change.
            deadline = datetime.combine(day, morning, tzinfo=local_zone).timestamp()
            seconds = max(0, deadline - now.timestamp())
        return cls(math.floor(seconds / runtime), runtime, deadline)

    def remaining(self, now):
        slots = self.slots
        if self.morning_timestamp is not None:
            slots = min(slots, math.floor(max(0, self.morning_timestamp - now.timestamp()) / self.runtime_seconds))
        return max(0, slots - self.reserved)


class DowntimeRenderService:
    FIELDS = {
        "character": ("character", "phase", "pipeline", "costume", "view"),
        "minor": ("session_id", "view"),
        "narrative": ("story", "scene", "target"),
        "image": ("asset_id",),
    }

    @staticmethod
    def session_allows_downtime(app) -> bool:
        config = app.config
        return (getattr(config, "runtime_role", "local") != "development"
                and not getattr(config, "dev_hold_copied_jobs", False))

    @staticmethod
    def enabled_for_app(app) -> bool:
        return (DowntimeRenderService.session_allows_downtime(app)
                and bool(getattr(app.config, "downtime_enabled", False)))

    def __init__(self, app):
        self.app = app
        self.repository = DowntimeRenderRepository(app)

    @classmethod
    def identity(cls, value):
        if not isinstance(value, dict) or value.get("kind") not in cls.FIELDS:
            raise ValueError("Choose a supported Candidate Board.")
        keys = ("kind", *cls.FIELDS[value["kind"]])
        if value["kind"] == "character" and value.get("outerwear"):
            keys += ("outerwear",)
        elif value.get("kind") == "character" and "outerwear" in value:
            value = {k: v for k, v in value.items() if k != "outerwear"}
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
        if enabled and not self.enabled_for_app(self.app):
            raise ValueError("Downtime scheduling is disabled in a development session.")
        identity = self.identity(identity)
        if enabled and self.fill(identity, 0).locked:
            enabled = False
        return self.repository.set(identity, enabled, label)

    def listing(self):
        with self.repository.locked():
            rows = list(self.repository.read().values())
        costume_service = None
        result = []
        for row in rows:
            identity = row["identity"]
            display_label = row.get("label") or ""
            if (identity.get("kind") == "character"
                    and identity.get("pipeline") == "costume-dressing"):
                if costume_service is None:
                    from zet.services.costume_service import CostumeService
                    costume_service = CostumeService(self.app.asset_repository, self.app.path_service)
                costume_name = costume_service.costume_name_from_slug(identity.get("costume", ""))
                parts = [identity.get("character"), identity.get("phase"), "Costume Dressing",
                         f"Costume: {costume_name}"]
                outerwear = identity.get("outerwear")
                if outerwear:
                    outerwear_name = costume_service.costume_name_from_slug(outerwear)
                    parts.append(f"Outerwear: {outerwear_name}")
                parts.append(identity.get("view"))
                display_label = " · ".join(str(part) for part in parts if part)
            result.append({**row, "display_label": display_label,
                           "universe_id": self.app.universe_id, "url": self.board_url(identity)})
        return result

    def list_all(self, resolve_app, show_nsfw=True):
        rows = []
        hidden = self.app.universe_service.hidden_universe_ids(show_nsfw)
        for descriptor in self.app.universe_service.list_universes():
            if descriptor["universe_id"] in hidden:
                continue
            if (Path(descriptor["root"]) / "_state/DowntimeRendering/boards.json").is_file():
                rows.extend(type(self)(resolve_app(descriptor["universe_id"])).listing())
        return rows

    def snapshot(self, payload):
        """Validate all requested owners before any page action mutates state."""
        if (not isinstance(payload, dict) or type(payload.get("show_nsfw")) is not bool
                or not isinstance(payload.get("boards"), list)):
            raise ValueError("Reload the listed boards before acting.")
        hidden = self.app.universe_service.hidden_universe_ids(payload["show_nsfw"])
        descriptors = self.app.universe_service.list_universes()
        visible = {row["universe_id"] for row in descriptors} - hidden
        requested = {}
        for row in payload["boards"]:
            if (not isinstance(row, dict) or not isinstance(row.get("universe_id"), str)
                    or row["universe_id"] not in visible
                    or not isinstance(row.get("enrollment_id"), str)
                    or not 0 < len(row["enrollment_id"]) <= 128):
                raise ValueError("A listed board is no longer available in this view. Refresh before acting.")
            key = self.repository.key(self.identity(row.get("identity")))
            boards = requested.setdefault(row["universe_id"], {})
            if key in boards:
                raise ValueError("A listed board was supplied more than once.")
            boards[key] = row["enrollment_id"]
        # Keep the scheduler's universe order, regardless of request ordering.
        return {row["universe_id"]: requested[row["universe_id"]]
                for row in descriptors if row["universe_id"] in requested}

    def turn_all_off(self, resolve_app, payload):
        requested = self.snapshot(payload)
        result = {"outcome": "completed", "disabled": 0, "absent": 0, "changed": 0, "failed": 0}
        for universe, entries in requested.items():
            try:
                target = resolve_app(universe)
                storage_health(target.config).require("library")
                counts = type(self)(target).repository.disable_snapshot(entries)
                for key, count in counts.items():
                    result[key] += count
            except Exception:
                logging.getLogger(__name__).exception("Could not disable downtime boards in %s", universe)
                result.update(outcome="partial", failed=result["failed"] + len(entries))
        return result

    def board_url(self, identity):
        kind = identity["kind"]
        params = {"universe_id": self.app.universe_id}
        if kind == "character":
            if identity.get("outerwear"):
                params["outerwear"] = identity["outerwear"]
            params.update(page="character-asset-container", **{k: identity[k] for k in self.FIELDS[kind]})
        elif kind == "minor":
            params.update(page="minor-characters", minor_character=identity["session_id"], view=identity["view"])
        elif kind == "image":
            params.update(page="image-generation", generation_asset=identity["asset_id"])
        else:
            params.update(page="narrative", story=identity["story"], scene=identity["scene"], target=identity["target"])
        return "/?" + urlencode(params)

    @staticmethod
    def activity(status, minutes, now):
        if isinstance(status, dict) and status.get("jobs_busy") is True:
            return {"state": "busy", "idle_since": None, "ready_at": None}
        try:
            if not isinstance(status, dict) or status.get("jobs_busy") is not False:
                return {"state": "unavailable", "idle_since": None, "ready_at": None}
            if status.get("local_execution_blocked"):
                return {"state": "blocked", "idle_since": None, "ready_at": None}
            observed = datetime.fromisoformat(status["observed_at"].replace("Z", "+00:00"))
            since = datetime.fromisoformat(status["idle_since"].replace("Z", "+00:00"))
            if observed.tzinfo is None or since.tzinfo is None:
                raise ValueError("Proxy timestamps require a timezone.")
            if not (0 <= (now - observed).total_seconds() <= 90 and since <= observed):
                return {"state": "unavailable", "idle_since": None, "ready_at": None}
            ready_at = since + timedelta(minutes=minutes)
            return {"state": "eligible" if now >= ready_at else "waiting",
                    "idle_since": since, "ready_at": ready_at}
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
            return {"state": "unavailable", "idle_since": None, "ready_at": None}

    @staticmethod
    def idle(status, minutes, now):
        return DowntimeRenderService.activity(status, minutes, now)["state"] == "eligible"

    def _read_activity(self, now):
        path = self.app.ai_proxy_service.ai_proxy_path_service.file_proxy_client.root / "Control/execution_status.json"
        status = json.loads(path.read_text(encoding="utf-8"))
        return self.activity(status, self.app.config.ai_harvest_downtime_idle_minutes, now)

    def _context(self, has_images):
        now = datetime.now(timezone.utc)
        activity = self._read_activity(now)
        previous = {}
        if has_images:
            marker = self.app.ai_proxy_service.ai_proxy_path_service.lifecycle.root / "downtime-check.json"
            try:
                previous = json.loads(marker.read_text(encoding="utf-8"))
            except FileNotFoundError:
                pass
            if not isinstance(previous, dict):
                raise ValueError("Invalid downtime cadence marker.")
        return now, activity, previous

    def next_run(self, has_images, has_exports):
        """Read current activity and estimate the next eligible admission check."""
        if not has_images and not has_exports:
            return {"state": "empty", "at": None}
        if not self.enabled_for_app(self.app):
            return {"state": "disabled", "at": None}
        try:
            return self._project_next_run(has_images, has_exports, *self._context(has_images))
        except (OSError, ValueError, TypeError, KeyError, OverflowError, ConfigServiceError):
            return {"state": "unavailable", "at": None}

    def _project_next_run(self, has_images, has_exports, now, activity, previous, settings=None):
        if activity["state"] in {"busy", "blocked", "unavailable"}:
            return {"state": activity["state"], "at": None}
        estimate = activity["ready_at"]
        if has_images and previous:
            checked_at = datetime.fromtimestamp(float(previous["checked_at"]), timezone.utc)
            estimate = max(estimate, checked_at + timedelta(seconds=60))
            if previous.get("admitted_idle_since") == activity["idle_since"].timestamp():
                estimate = activity["ready_at"]
                if has_exports:
                    has_images = False
                else:
                    return {"state": "episode_claimed", "at": None}
        if has_images and not has_exports:
            if settings is None:
                settings = ConfigService.load_downtime_settings(self.app.config_path)
            allowance = DowntimeAllowance.at(settings, max(now, estimate), self.app.config.downtime_quality)
            if allowance.remaining(max(now, estimate)) <= 0:
                return {"state": "outside_budget", "at": None}
        if estimate <= now:
            return {"state": "eligible", "at": None}
        return {"state": "waiting", "at": estimate.isoformat()}

    def _manual_context(self, has_images):
        if not self.enabled_for_app(self.app):
            return "disabled", None
        if not has_images:
            return "empty", None
        try:
            now, activity, previous = self._context(True)
            settings = (ConfigService.load_downtime_settings(self.app.config_path)
                        if activity["state"] in {"waiting", "eligible"} else None)
            estimate = self._project_next_run(True, False, now, activity, previous, settings)
            if estimate["state"] not in {"waiting", "eligible"}:
                return estimate["state"], None
            allowance = DowntimeAllowance.at(settings, now, self.app.config.downtime_quality)
            if allowance.remaining(now) <= 0:
                return "outside_budget", None
            return None, (now, activity, previous, allowance)
        except (OSError, ValueError, TypeError, KeyError, OverflowError, ConfigServiceError):
            return "unavailable", None

    def manual_availability(self, has_images):
        reason, _ = self._manual_context(has_images)
        return {"enabled": reason is None, "reason": reason}

    @classmethod
    def run_now(cls, coordinator, payload):
        """Called under the same lease as automatic admission; never collect here."""
        service = cls(coordinator.app)
        requested = service.snapshot(payload)
        reason, context = service._manual_context(bool(requested))
        if reason:
            return {"outcome": "rejected", "reason": reason}
        now, activity, previous, allowance = context
        previous["checked_at"] = now.timestamp()
        marker = coordinator.root / "downtime-check.json"
        write_json_atomic(marker, previous)
        enrolled = ((cls(coordinator.resolve_app(universe)), entries) for universe, entries in requested.items())
        return cls._admit(enrolled, marker, previous, activity["idle_since"].timestamp(), allowance)

    def fill(self, identity, limit):
        if not self.enabled_for_app(self.app):
            raise ValueError("Downtime processing is disabled in a development session.")
        kind = identity["kind"]
        args = {k: identity[k] for k in self.FIELDS[kind]}
        if kind == "character":
            from zet.services.character_asset_container_service import CharacterAssetContainerService
            return CharacterAssetContainerService(self.app).fill_downtime(**args, outerwear=identity.get("outerwear", ""), limit=limit, render_mode=self.app.config.downtime_quality)
        if kind == "minor":
            return self.app.minor_character_service.fill_downtime(**args, limit=limit, render_mode=self.app.config.downtime_quality)
        if kind == "narrative":
            return self.app.narrative_generation_service.fill_downtime(**args, limit=limit, render_mode=self.app.config.downtime_quality)
        from zet.services.image_service_runtime import image_services
        from zet.services.image_generation_workspace_service import ImageGenerationWorkspace
        return ImageGenerationWorkspace(image_services(self.app)[0]).asset(args["asset_id"]).fill_downtime(limit=limit, render_mode=self.app.config.downtime_quality)

    @classmethod
    def sweep(cls, coordinator):
        """Called only with the common coordinator lease held."""
        app = coordinator.app
        if not cls.enabled_for_app(app):
            return
        marker = coordinator.root / "downtime-check.json"
        now = datetime.now(timezone.utc)
        previous = {}
        try:
            previous = json.loads(marker.read_text(encoding="utf-8"))
            if not isinstance(previous, dict):
                previous = {}
            elapsed = now.timestamp() - float(previous["checked_at"])
            if 0 <= elapsed < 60:
                return
        except (OSError, ValueError, KeyError, TypeError):
            pass
        previous["checked_at"] = now.timestamp()
        write_json_atomic(marker, previous)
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
                        enrolled.append((service, None))
            except (OSError, ValueError, KeyError):
                continue
        if not enrolled:
            return
        try:
            activity = cls(app)._read_activity(now)
        except (OSError, ValueError):
            return
        if activity["state"] != "eligible":
            return
        try:
            settings = ConfigService.load_downtime_settings(app.config_path)
            allowance = DowntimeAllowance.at(settings, now, app.config.downtime_quality)
        except (OSError, ValueError, OverflowError, ConfigServiceError):
            logging.getLogger(__name__).exception("Invalid downtime configuration; image admission deferred")
            return
        episode = activity["idle_since"].timestamp()
        claimed = previous.get("admitted_idle_since") == episode
        if claimed:
            allowance.slots = 0
        return cls._admit(enrolled, marker, previous, episode, allowance)

    @classmethod
    def _admit(cls, enrolled, marker, previous, episode, allowance):
        """Shared admission, including partial reservations and episode fencing."""
        claimed = previous.get("admitted_idle_since") == episode
        attempted = False
        summary = {"outcome": "completed", "reserved": 0, "full": 0, "locked": 0,
                   "skipped": 0, "changed": 0, "failed": 0, "boards": []}
        try:
            for service, requested in enrolled:
                if requested is not None:
                    storage_health(service.app.config).require("library")
                repository = service.repository
                with repository.locked():
                    boards = repository.read()
                    entries = [(key, row["enrollment_id"]) for key, row in boards.items()
                               if requested is None or requested.get(key) == row["enrollment_id"]]
                    if requested is not None:
                        summary["changed"] += len(requested) - len(entries)
                for key, enrollment_id in entries:
                    with repository.locked():
                        boards = repository.read()
                        if boards.get(key, {}).get("enrollment_id") != enrollment_id:
                            summary["changed"] += 1
                            continue
                        identity = cls.identity(boards[key]["identity"])
                        label = boards[key].get("label") or key
                        try:
                            probe = service.fill(identity, 0)
                        except (ValueError, KeyError, FileNotFoundError) as exc:
                            probe = None
                            summary["skipped"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label,
                                "outcome": "blocked", "reason": str(exc)[:240]})
                            continue
                        if probe and probe.locked:
                            boards.pop(key)
                            repository.write(boards)
                            summary["locked"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "locked"})
                            continue
                        if probe and probe.full:
                            boards.pop(key)
                            repository.write(boards)
                            summary["full"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "full"})
                            continue
                        limit = allowance.remaining(datetime.now(timezone.utc))
                        if not limit:
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "deferred",
                                "reason": "No render slots fit the remaining downtime budget."})
                            continue
                        if limit and not claimed:
                            # Persist before any durable reservation, including on failure.
                            previous["admitted_idle_since"] = episode
                            write_json_atomic(marker, previous)
                            claimed = True
                        attempted = attempted or limit > 0
                        try:
                            result = service.fill(identity, limit)
                        except (ValueError, KeyError, FileNotFoundError) as exc:
                            # Only domain prerequisite failures are safe to skip.
                            summary["skipped"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label,
                                "outcome": "blocked", "reason": str(exc)[:240]})
                            continue
                        allowance.reserved += result.reserved
                        summary["reserved"] += result.reserved
                        if result.locked:
                            current = repository.read()
                            if current.get(key, {}).get("enrollment_id") == enrollment_id:
                                current.pop(key)
                                repository.write(current)
                            summary["locked"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "locked"})
                        elif result.full:
                            boards.pop(key)
                            repository.write(boards)
                            summary["full"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "full"})
                        elif result.reserved:
                            summary["boards"].append({"identity": identity,
                                "label": label, "outcome": "reserved",
                                "reserved": result.reserved})
                        elif not result.reserved:
                            summary["skipped"] += 1
                            summary["boards"].append({"identity": identity,
                                "label": label,
                                "outcome": "skipped", "reason": "No empty render slots were available."})
            if attempted and not allowance.reserved:
                # A successful empty pass may retry prerequisites in this idle episode.
                previous.pop("admitted_idle_since", None)
                write_json_atomic(marker, previous)
        except Exception:
            logging.getLogger(__name__).exception("Downtime fill interrupted; reservations may already exist")
            summary.update(outcome="partial", failed=1)
        return summary
