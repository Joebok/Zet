"""Harvest-driven snapshots for the shared Candidate Board."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from threading import Lock
from urllib.parse import quote

from zet.services.atomic_file_service import write_json_atomic
from zet.services.runtime_state_service import workflow_root
from zet.services.workflow_storage import file_lock


_subscriber_lock = Lock()
_subscribers = {}


class RecentRenderStore:
    def __init__(self, app):
        self.universe = app.universe_id
        self.fitting_root = (Path(app.config.base_library_path) / "_state" / "FittingRooms").resolve()
        self.path = (workflow_root(app.config) / "RecentRenders" / self.universe / "renders.json").resolve()

    def _read(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"revision": 0, "images": []}

    def _snapshot(self, state):
        boards = {}
        for row in state["images"]:
            board = boards.get(row["board"])
            if board is None:
                route, fit_name = self._board_destination(row)
                board = boards[row["board"]] = {
                    "label": row["label"], "route": route, "count": 0,
                }
                if fit_name:
                    board["fit_name"] = fit_name
                board["latest_rendered_at"] = row.get("harvested_at", "")
                if row.get("thumbnail_path"):
                    board["thumbnail_path"] = row["thumbnail_path"]
            board["count"] += 1
        return {"universe_id": self.universe, "revision": state["revision"], "boards": list(boards.values())}

    def _board_destination(self, row):
        route = row["route"]
        private = route.get("page") == "fitting-room-board"
        if not private and (route.get("page") != "character-asset-container"
                            or route.get("pipeline") != "costume-dressing" or not row.get("thumbnail_path")):
            return route, ""
        scope = {"universe_id": self.universe, **{key: route.get(key, "") for key in
                 ("character", "phase", "costume", "outerwear")}}
        room = self.fitting_root.joinpath(*(quote(scope[key] or "_", safe="-_.") for key in
                  ("universe_id", "character", "phase", "costume", "outerwear")), "fits").resolve()
        if not room.is_relative_to(self.fitting_root):
            return None, ""
        fit_id = route.get("fit_id") if private else None
        if not private:
            image = Path(row["thumbnail_path"]).resolve()
            if not image.is_relative_to(self.fitting_root):
                return route, ""
            if not image.is_relative_to(room):
                return None, ""
            parts = image.relative_to(room).parts
            if len(parts) != 3 or parts[1] != "images":
                return None, ""
            fit_id = parts[0]
        if not isinstance(fit_id, str) or not re.fullmatch(r"[0-9a-f]{32}", fit_id):
            return None, ""
        try:
            path = (room / fit_id / "container.json").resolve()
            if not path.is_relative_to(room / fit_id):
                return None, ""
            board = json.loads(path.read_text(encoding="utf-8"))
            view = route.get("view")
            if (any(board["scope"].get(key) != value for key, value in scope.items())
                    or board["scope"].get("fitting_room_id") != fit_id
                    or view not in board["boards"] or row["board"] != f"character:{board['container_id']}:{view}"):
                return None, ""
        except (OSError, ValueError, KeyError, TypeError):
            return None, ""
        route = {**scope, "page": "fitting-room-board", "fit_id": fit_id, "view": view}
        fit_name = ""
        try:
            fit_path = path.with_name("fit.json").resolve()
            if fit_path.parent == path.parent:
                fit = json.loads(fit_path.read_text(encoding="utf-8"))
                fit_scope = fit.get("scope") if isinstance(fit, dict) else None
                if (isinstance(fit_scope, dict) and fit.get("fit_id") == fit_id
                        and all(fit_scope.get(key) == value for key, value in scope.items())
                        and isinstance(fit.get("name"), str)):
                    fit_name = fit["name"].strip()
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return route, fit_name

    def snapshot(self):
        with file_lock(self.path.with_suffix(".lock"), shared=True):
            return self._snapshot(self._read())

    @contextmanager
    def subscribe(self, callback):
        with _subscriber_lock:
            _subscribers.setdefault(self.path, set()).add(callback)
        try:
            yield
        finally:
            with _subscriber_lock:
                callbacks = _subscribers[self.path]
                callbacks.remove(callback)
                if not callbacks:
                    del _subscribers[self.path]

    def record(self, attempts, route, label, *, board_id=None, now=None, thumbnail_paths=None):
        now = now or datetime.now(timezone.utc)
        timestamp = now.astimezone(timezone.utc).isoformat(timespec="microseconds")
        board = board_id or json.dumps(route, sort_keys=True)
        thumbnail_paths = thumbnail_paths or {}
        with file_lock(self.path.with_suffix(".lock"), shared=True):
            state = self._read()
            images = {row["id"]: row for row in state["images"]}
            additions = {
                attempt: {"id": attempt, "board": board, "route": route, "label": label,
                          "harvested_at": timestamp,
                          **({"thumbnail_path": str(thumbnail_paths[attempt])} if thumbnail_paths.get(attempt) else {})}
                for attempt in attempts if attempt not in images
            }
            if not additions:
                return
            images.update(additions)
            ordered = sorted(images.values(), key=lambda row: (row["harvested_at"], row["id"]), reverse=True)
            latest = datetime.fromisoformat(ordered[0]["harvested_at"])
            cutoff = (latest - timedelta(hours=24)).isoformat(timespec="microseconds")
            retained = [
                row for index, row in enumerate(ordered) if index < 8 or row["harvested_at"] > cutoff
            ]
            if retained == state["images"]:
                return
            state = {"revision": state["revision"] + 1, "images": retained}
            write_json_atomic(self.path, state)
            snapshot = self._snapshot(state)
            with _subscriber_lock:
                for callback in _subscribers.get(self.path, ()):
                    callback(snapshot)

    def remove_candidate(self, candidate_id, board_id):
        """Remove harvested previews whose owned board candidate was discarded."""
        marker = f":{candidate_id}:"
        with file_lock(self.path.with_suffix(".lock"), shared=True):
            state = self._read()
            retained = [row for row in state["images"]
                        if not (row.get("board") == board_id and marker in row.get("id", ""))]
            if len(retained) == len(state["images"]):
                return
            state = {"revision": state["revision"] + 1, "images": retained}
            write_json_atomic(self.path, state)
            snapshot = self._snapshot(state)
            with _subscriber_lock:
                for callback in _subscribers.get(self.path, ()):
                    callback(snapshot)
