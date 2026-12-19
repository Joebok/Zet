"""Pending exports use current saved inputs, dispatched only by their web host."""
from datetime import datetime, timezone
import json
import logging
import threading
from pathlib import Path
from urllib.parse import urlencode
from uuid import uuid4

from zet.repositories.story_animation_video_schedule_repository import StoryAnimationVideoScheduleRepository
from zet.services.downtime_render_service import DowntimeRenderService


class StoryAnimationVideoScheduleService:
    def __init__(self, app):
        self.app = app
        self.repository = StoryAnimationVideoScheduleRepository(app)

    @staticmethod
    def key(story, animation):
        return json.dumps([story, animation])

    def status(self, story, animation):
        with self.repository.locked():
            return self.repository.read().get(self.key(story, animation))

    def consume(self, story, animation):
        with self.repository.locked():
            rows = self.repository.read()
            if rows.pop(self.key(story, animation), None) is not None:
                self.repository.write(rows)

    def set(self, story, animation, enabled, expected_token=None, enrollment_id=None):
        if type(enabled) is not bool:
            raise ValueError("Choose whether to schedule the export.")
        if enabled and not DowntimeRenderService.session_allows_downtime(self.app):
            raise ValueError("Downtime video scheduling is disabled in a development session.")
        video = self.app.story_animation_video_service
        # Same ordering as immediate admission; do not invert repository locks.
        with type(video)._admission, self.repository.locked():
            rows = self.repository.read()
            key = self.key(story, animation)
            if not enabled:
                row = rows.get(key)
                if row and row["id"] != enrollment_id:
                    raise ValueError("The scheduled export changed. Reload before cancelling.")
                rows.pop(key, None)
            else:
                folder, _, state_path = video._paths(story, animation)
                with self.app.story_animation_service.repository.lock():
                    doc = self.app.story_animation_service.read(story, animation)
                    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}
                    if (state.get("completed") or {}).get("token") != expected_token:
                        raise ValueError("The stored video changed. Reload before confirming replacement.")
                    if not doc["spec"].get("shots"):
                        raise ValueError("Add at least one scene before scheduling.")
                    if key not in rows:
                        rows[key] = {"id": uuid4().hex, "story": story, "animation": animation,
                                     "expected_token": expected_token, "label": doc["spec"]["name"], "error": None}
                    elif rows[key]["expected_token"] != expected_token:
                        rows[key].update(id=uuid4().hex, expected_token=expected_token, error=None)
            self.repository.write(rows)
            return rows.get(key)

    def listing(self):
        with self.repository.locked():
            return [{**row, "universe_id": self.app.universe_id,
                     "url": "/?" + urlencode({"page": "narrative", "universe_id": self.app.universe_id,
                                               "story": row["story"], "animation": row["animation"]})}
                    for row in self.repository.read().values()]

    @classmethod
    def pending_services(cls, app, resolve_app, show_nsfw=None):
        hidden = app.universe_service.hidden_universe_ids(show_nsfw) if show_nsfw is not None else set()
        for descriptor in app.universe_service.list_universes():
            if descriptor["universe_id"] in hidden:
                continue
            if (Path(descriptor["root"]) / "_state/DowntimeVideo/exports.json").is_file():
                yield resolve_app(descriptor["universe_id"]).story_animation_video_schedule_service

    def list_all(self, resolve_app, show_nsfw=True):
        return [row for service in self.pending_services(self.app, resolve_app, show_nsfw) for row in service.listing()]

    def admit_one(self):
        if not DowntimeRenderService.session_allows_downtime(self.app):
            return False
        video = self.app.story_animation_video_service
        with type(video)._admission, self.repository.locked():
            if type(video)._active is not None:
                return False
            rows = self.repository.read()
            for key, row in list(rows.items()):
                try:
                    state = video.status(row["story"], row["animation"])
                    if (state.get("attempt") or {}).get("request_id") == row["id"]:
                        rows.pop(key)
                        self.repository.write(rows)
                        continue
                    with self.app.story_animation_service.repository.lock():
                        doc = self.app.story_animation_service.read(row["story"], row["animation"])
                        video.start(row["story"], row["animation"], doc["revision"], row["expected_token"], row["id"])
                    return True
                except (ValueError, FileNotFoundError, KeyError) as exc:
                    row["error"] = str(exc)
                    self.repository.write(rows)
            return False


class VideoDowntimeDispatcher:
    """A bounded web-lifecycle thread; never launched by the standalone collector."""
    def __init__(self, app, resolve_app):
        self.app, self.resolve_app = app, resolve_app
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        if not DowntimeRenderService.session_allows_downtime(self.app):
            return
        self.thread = threading.Thread(target=self._loop, name="zet-video-downtime", daemon=True)
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=5)

    def _loop(self):
        while not self.stop_event.is_set():
            try:
                self.sweep()
            except Exception:
                logging.getLogger(__name__).exception("Downtime video admission failed")
            self.stop_event.wait(60)

    def sweep(self):
        if not DowntimeRenderService.session_allows_downtime(self.app):
            return
        services = [service for service in StoryAnimationVideoScheduleService.pending_services(self.app, self.resolve_app)
                    if service.listing()]
        if not services:
            return
        path = self.app.ai_proxy_service.ai_proxy_path_service.file_proxy_client.root / "Control/execution_status.json"
        try:
            status = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if not DowntimeRenderService.idle(status, self.app.config.ai_harvest_downtime_idle_minutes, datetime.now(timezone.utc)):
            return
        for service in services:
            if service.admit_one():
                break
