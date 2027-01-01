"""Universe-scoped, workflow-produced reminders for the dashboard."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from zet.services.runtime_state_service import workflow_root
from zet.services.workflow_storage import file_lock


class TodoService:
    def __init__(self, app):
        self.app = app
        self.universe_id = app.universe_id
        self.path = (workflow_root(app.config) / "ToDo" / app.universe_id / "reminders.sqlite3").resolve()

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("""CREATE TABLE IF NOT EXISTS reminders (
            id TEXT PRIMARY KEY, event_id TEXT NOT NULL, kind TEXT NOT NULL,
            owner TEXT NOT NULL, route TEXT NOT NULL, label TEXT NOT NULL,
            created_at TEXT NOT NULL)""")
        connection.execute("CREATE TABLE IF NOT EXISTS events (event_id TEXT PRIMARY KEY, applied_at TEXT NOT NULL)")
        connection.execute("CREATE INDEX IF NOT EXISTS reminders_order ON reminders(created_at DESC, id)")
        return connection

    @contextmanager
    def _connection(self):
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def _json(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"))

    def apply(self, event_id: str, *, add=(), clear=(), owner_prefix=None):
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError("A stable event ID is required.")
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM events WHERE event_id=?", (event_id,)).fetchone():
                return False
            db.execute("INSERT INTO events VALUES (?, ?)", (event_id, now))
            for kind, owner in clear:
                db.execute("DELETE FROM reminders WHERE kind=? AND owner=?", (kind, self._json(owner)))
            if owner_prefix is not None:
                kind, prefix = owner_prefix
                rows = db.execute("SELECT id, owner FROM reminders WHERE kind=?", (kind,)).fetchall()
                for row in rows:
                    if json.loads(row["owner"]).get("parent") == prefix:
                        db.execute("DELETE FROM reminders WHERE id=?", (row["id"],))
            for item in add:
                kind, owner, route, label = item
                if kind not in {"try-on-finished", "fitting-room-template-promoted", "board-filled", "luna-review-completed", "pose-selected"}:
                    raise ValueError("Unsupported reminder kind.")
                if route.get("page") not in {"fitting-room", "fitting-room-board", "character-asset-container", "costume-poses-board", "minor-characters", "narrative", "image-generation"}:
                    raise ValueError("Unsupported reminder destination.")
                owner_text = self._json(owner)
                db.execute("DELETE FROM reminders WHERE kind=? AND owner=?", (kind, owner_text))
                db.execute("INSERT INTO reminders VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (uuid4().hex, event_id, kind, owner_text, self._json(route), str(label), now))
        return True

    def record_full_board(self, event_id, owner, route, label, candidates):
        quality = getattr(self.app.config, "downtime_quality", "final")
        usable = [item for item in candidates if item and item.get("image_path", item.get("image"))
                  and item.get("status", "COMPLETE") == "COMPLETE"
                  and (quality == "draft" or item.get("render_mode", item.get("quality", "draft")) == "final")]
        if len(candidates) != 8 or len(usable) != 8:
            return False
        return self.apply(event_id, add=[("board-filled", owner, route, label)])

    def list(self):
        with self._connection() as db:
            rows = db.execute("SELECT id, kind, owner, route, label, created_at FROM reminders ORDER BY created_at ASC, id ASC").fetchall()
        items = [{**dict(row), "owner": json.loads(row["owner"]), "route": json.loads(row["route"])}
                 for row in rows]
        narrative_cache = {}
        for item in items:
            item["display"] = self._display(item, narrative_cache)
        return {"universe_id": self.universe_id, "items": items}

    def _display(self, item, narrative_cache):
        kind = item["kind"]
        owner = item["owner"]
        route = item["route"]
        job = "Workspace"
        workspace = []
        state = {
            "board-filled": "Board filled",
            "luna-review-completed": "Luna review completed",
            "try-on-finished": "Fit finished",
            "fitting-room-template-promoted": "Template promoted",
            "pose-selected": "Pose ready",
        }.get(kind, "Reminder")

        if kind == "pose-selected":
            job = "Pose"
            workspace.extend(owner.get(key, "") for key in ("character", "phase", "costume", "outerwear"))
            workspace.extend((f"Body {owner.get('body_view', '')}", f"Head {owner.get('head_view', '')}"))
        elif kind == "try-on-finished":
            job = "Fit"
            workspace.extend(owner.get(key, "") for key in ("character", "phase"))
            workspace.extend(self._outfit_names(owner))
            workspace.append(self._label_value(item["label"], "Try it on finished · "))
        elif "container_id" in owner or kind == "fitting-room-template-promoted":
            pipeline = owner.get("pipeline", route.get("pipeline", ""))
            job = {"body-reference": "Body", "head-image-edit": "Head",
                   "character-assembly": "Character", "costume-dressing": "Costume"}.get(pipeline, "Character")
            workspace.extend(owner.get(key, "") for key in ("character", "phase"))
            if pipeline == "costume-dressing":
                workspace.extend(self._outfit_names(owner))
            workspace.append(owner.get("view", route.get("view", "FRONT" if kind == "fitting-room-template-promoted" else "")))
        elif "session_id" in owner:
            job = "Minor Character"
            workspace.append(self._label_value(item["label"], "Workspace board filled · "))
        elif "asset_id" in owner:
            job = "Image Generation"
            workspace.append(self._label_value(item["label"], "Workspace board filled · "))
        elif {"story", "scene", "target"} <= owner.keys():
            job, titles = self._narrative_display(owner, item["label"], narrative_cache)
            workspace.extend(titles)
        return {"job": job, "workspace": " / ".join(str(part) for part in workspace if part), "state": state}

    def _outfit_names(self, owner):
        names = []
        for key in ("costume", "outerwear"):
            slug = owner.get(key, "")
            if slug:
                names.append(self.app.costume_service.costume_name_from_slug(slug))
        return names

    @staticmethod
    def _label_value(label, prefix):
        return label[len(prefix):] if label.startswith(prefix) else label

    def _narrative_display(self, owner, label, cache):
        story_id, scene_id, target_id = owner["story"], owner["scene"], owner["target"]
        keys = ((story_id, "", ""), (story_id, scene_id, ""), (story_id, scene_id, target_id))
        for key in keys:
            if key not in cache:
                try:
                    cache[key] = self.app.narrative_scene_service.repository.revision_read(*key)
                except (KeyError, ValueError, FileNotFoundError, OSError):
                    cache[key] = None
        story, scene, target = (cache[key] for key in keys)
        fallback = label
        if label.startswith("Luna review completed · "):
            fallback = self._label_value(label, "Luna review completed · ")
        elif " / " in label:
            fallback = label.rsplit(" / ", 1)[-1]
        job = {"subscene": "Sub-scene", "backdrop": "Backdrop", "assembly": "Scene"}.get(
            (target or {}).get("kind"), "Narrative")
        titles = [(story or {}).get("title") or story_id,
                  (scene or {}).get("title") or scene_id,
                  (target or {}).get("title") or fallback]
        return job, titles

    def dismiss(self, reminder_id: str):
        with self._connection() as db:
            return db.execute("DELETE FROM reminders WHERE id=?", (reminder_id,)).rowcount == 1

    def get_board_reminder(self, reminder_id):
        with self._connection() as db:
            row = db.execute("SELECT kind, owner FROM reminders WHERE id=?", (reminder_id,)).fetchone()
        if not row or row["kind"] != "board-filled":
            return None
        owner = json.loads(row["owner"])
        if "container_id" in owner or {"story", "scene", "target"} <= owner.keys() or {"session_id", "view"} <= owner.keys():
            return owner
        return None

    def start_luna_review(self, reminder_id):
        with file_lock(self.path.with_suffix(".review.lock")):
            owner = self.get_board_reminder(reminder_id)
            if not owner:
                return False
            try:
                if "container_id" in owner:
                    from zet.services.character_asset_container_service import CharacterAssetContainerService
                    result = CharacterAssetContainerService(self.app).luna_review(
                        owner["character"], owner["phase"], owner["pipeline"], owner.get("costume", ""),
                        owner["view"], outerwear=owner.get("outerwear", ""))
                elif {"story", "scene", "target"} <= owner.keys():
                    result = self.app.narrative_generation_service.luna_review(
                        owner["story"], owner["scene"], owner["target"])
                else:
                    value = self.app.minor_character_service._read(owner["session_id"])
                    result = self.app.minor_character_service.text_action(
                        owner["session_id"], owner["view"], "luna-review", {"revision": value["revision"]})
                    status = result.get("boards", {}).get(owner["view"], {}).get("luna_review", {}).get("status")
                    if status != "RUNNING":
                        error = result.get("boards", {}).get(owner["view"], {}).get("luna_review", {}).get("error")
                        raise ValueError(error or "Luna Review could not be queued.")
            except (ValueError, KeyError, FileNotFoundError):
                raise
            self.dismiss(reminder_id)
            return True

    def clear_owner(self, event_id, **scope):
        if not scope:
            return False
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM events WHERE event_id=?", (event_id,)).fetchone():
                return False
            db.execute("INSERT INTO events VALUES (?, ?)",
                (event_id, datetime.now(timezone.utc).isoformat(timespec="microseconds")))
            rows = db.execute("SELECT id, owner FROM reminders").fetchall()
            for row in rows:
                owner = json.loads(row["owner"])
                if all(owner.get(key) == value for key, value in scope.items()):
                    db.execute("DELETE FROM reminders WHERE id=?", (row["id"],))
        return True
