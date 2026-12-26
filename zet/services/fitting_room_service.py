"""Universe-scoped named costume test fits and their private source templates."""
from __future__ import annotations

import hashlib
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import time
from urllib.parse import quote
from uuid import uuid4
from functools import wraps

from zet.services.atomic_file_service import read_json, write_bytes_atomic, write_json_atomic, write_text_atomic
from zet.services.workflow_storage import file_lock
from zet.services.character_asset_container_service import CharacterAssetContainerService


class FittingRoomError(ValueError):
    pass


class FittingRoomPromotionConflict(FittingRoomError):
    pass


def fitting_phase_lock(library_root, universe, character, phase):
    """Use a stable lock outside the room tree that removal can move."""
    parts = [quote(str(part), safe="-_.") for part in (universe, character, phase)]
    identity = hashlib.sha256(json.dumps(parts).encode()).hexdigest()
    return file_lock(Path(library_root) / "_state" / "FittingRoomLocks" / (identity + ".lock"))


def serialize_fitting_change(method):
    @wraps(method)
    def wrapped(self, character, phase, *args, **kwargs):
        with fitting_phase_lock(self.library_root, self.app.universe_id, character, phase):
            return method(self, character, phase, *args, **kwargs)
    return wrapped


class FittingRoomBoardService(CharacterAssetContainerService):
    """Constrain Character Asset Container behavior to one fit-owned board."""

    def __init__(self, app, scope: dict, board_path: Path):
        super().__init__(app)
        self._scope_value = scope
        self._board_path = board_path

    def _scope(self, character, phase, pipeline, costume="", *, outerwear=""):
        expected = self._scope_value
        if (character != expected["character"] or phase != expected["phase"]
                or pipeline != "costume-dressing" or costume != expected["costume"]
                or outerwear != expected.get("outerwear", "")):
            raise FittingRoomError("The requested board is outside this test fit.")
        return expected.copy()

    def _path(self, scope):
        if scope != self._scope_value:
            raise FittingRoomError("The test fit board identity is invalid.")
        return self._board_path

    def save(self, character, phase, pipeline, costume, value, *args, **kwargs):
        with fitting_phase_lock(self.library_root, self.app.universe_id, character, phase):
            if not self._board_path.parent.is_dir() or not (self._board_path.parent / "fit.json").is_file():
                raise FittingRoomError("The test fit was removed.")
            return super().save(character, phase, pipeline, costume, value, *args, **kwargs)

    def dressing_base_reference(self, character, phase, costume, view, *, layered=False):
        return CharacterAssetContainerService.dressing_base_reference(
            CharacterAssetContainerService(self.app), character, phase, costume, view, layered=layered)


class FittingRoomService:
    _runs = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-fitting-room")
    _active_runs: set[tuple[str, str]] = set()
    _active_lock = __import__("threading").Lock()

    def __init__(self, app, project_root: str | Path):
        self.app = app
        self.project_root = Path(project_root).resolve()
        self.library_root = Path(app.config.base_library_path).resolve()
        self.character_root = Path(app.config.base_character_path).resolve()

    def _scope(self, character: str, phase: str, costume: str, outerwear: str = "") -> dict:
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        return CharacterAssetContainerService(self.app)._scope(
            character, phase, "costume-dressing", costume, outerwear=outerwear)

    def _room(self, scope: dict) -> Path:
        root = self.library_root / "_state" / "FittingRooms"
        parts = [scope["universe_id"], scope["character"], scope["phase"], scope["costume"], scope.get("outerwear", "") or "_"]
        path = root.joinpath(*(quote(str(part), safe="-_.") for part in parts)).resolve()
        if not path.is_relative_to(root.resolve()):
            raise FittingRoomError("Fitting Room path is outside this universe.")
        return path

    def removal_rooms(self, character: str, phase: str, costume: str) -> list[Path]:
        """Find rooms using this template as a base or outerwear in this universe."""
        root = self.library_root / "_state" / "FittingRooms"
        parts = (self.app.universe_id, character, phase)
        if any(not part or part in {".", ".."} or "/" in part or "\\" in part for part in parts):
            raise FittingRoomError("Invalid Fitting Room scope.")
        phase_dir = root.joinpath(*(quote(str(part), safe="-_.") for part in parts))
        if phase_dir.resolve() != phase_dir or not phase_dir.is_relative_to(root):
            raise FittingRoomError("Invalid Fitting Room location.")
        if not phase_dir.is_dir():
            return []
        target = quote(costume, safe="-_.")
        rooms = []
        for base in phase_dir.iterdir():
            if not base.is_dir():
                continue
            for room in base.iterdir():
                if not room.is_dir() or (base.name != target and room.name != target):
                    continue
                if room.resolve() != room:
                    raise FittingRoomError("Invalid Fitting Room location.")
                fits = room / "fits"
                if fits.is_dir():
                    for directory in fits.iterdir():
                        if not directory.is_dir():
                            continue
                        if directory.resolve() != directory:
                            raise FittingRoomError("Invalid test fit location.")
                        record = json.loads((directory / "fit.json").read_text(encoding="utf-8"))
                        scope = record.get("scope") or {}
                        if (scope.get("universe_id") != self.app.universe_id
                                or scope.get("character") != character or scope.get("phase") != phase
                                or quote(scope.get("costume", ""), safe="-_.") != base.name
                                or quote(scope.get("outerwear") or "_", safe="-_.") != room.name
                                or record.get("fit_id") != directory.name):
                            raise FittingRoomError("Test fit scope does not match its location.")
                        if record.get("status") == "RUNNING":
                            raise FittingRoomError("Stop affected Fitting Room runs before removing this costume.")
                        board_path = directory / "container.json"
                        if board_path.is_file():
                            board = self._read_container(scope, directory.name, directory)
                            for view in board.get("boards", {}).values():
                                if view.get("luna_review", {}).get("status") == "RUNNING":
                                    raise FittingRoomError("Wait for affected Fitting Room reviews to finish.")
                                if any(candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
                                       for candidate in view.get("candidates", {}).values()):
                                    raise FittingRoomError("Wait for affected Fitting Room renders to finish.")
                        if any((directory / "publications").glob("*.json")):
                            raise FittingRoomError("Recover affected publications before removing this costume.")
                rooms.append(room)
        return sorted(rooms)

    def removal_effects(self, rooms: list[Path]) -> list[dict]:
        """Describe private fits for the costume removal confirmation."""
        effects = []
        for room in rooms:
            digest = hashlib.sha256()
            names = []
            for path in sorted(room.glob("fits/*/fit.json")):
                record = json.loads(path.read_text(encoding="utf-8"))
                name = record.get("name") or path.parent.name
                board_path = path.parent / "container.json"
                if board_path.is_file():
                    board = json.loads(board_path.read_text(encoding="utf-8"))
                    selected = [view for view, value in board.get("boards", {}).items()
                                if value.get("selected_id")]
                    if selected:
                        name += " (selected: " + ", ".join(selected) + ")"
                names.append(name)
                for name in ("fit.json", "container.json", "template.md"):
                    source = path.parent / name
                    if source.is_file():
                        digest.update(str(source.relative_to(room)).encode())
                        digest.update(source.read_bytes())
            identity = str(room.relative_to(self.library_root))
            digest.update(identity.encode())
            effects.append({"id": "fitting-room:" + identity, "version": digest.hexdigest(),
                            "label": "Fitting Room " + str(room.parent.name) + " / " + room.name
                                     + (" - " + ", ".join(names) if names else ""),
                            "usages": []})
        return effects

    def _template(self, scope: dict) -> Path:
        costumes = self.app.costume_service.list_costumes(
            scope["character"], scope["phase"], include_asset_counts=False)
        slug = scope.get("outerwear") or scope["costume"]
        source = next((Path(item.path).resolve() for item in costumes if item.slug == slug), None)
        if not source or not source.is_relative_to(self.character_root) or not source.is_file():
            raise FittingRoomError("The costume template is unavailable.")
        return source

    @staticmethod
    def _records(room: Path) -> list[dict]:
        root = room / "fits"
        if not root.is_dir():
            return []
        records = []
        for path in root.glob("*/fit.json"):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                if record.get("fit_id") == path.parent.name:
                    records.append(record)
            except (OSError, ValueError):
                continue
        return sorted(records, key=lambda item: item.get("created_at", ""))

    def list(self, character: str, phase: str, costume: str, *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        return {"scope": scope, "fits": self._records(self._room(scope))}

    def original_detail(self, character: str, phase: str, costume: str, *, outerwear: str = "") -> dict:
        production = CharacterAssetContainerService(self.app)
        scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
        return production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(scope).is_file() else production._empty(scope)

    def _read(self, scope: dict, fit_id: str) -> tuple[Path, dict]:
        if len(fit_id) != 32 or any(char not in "0123456789abcdef" for char in fit_id):
            raise FittingRoomError("The test fit is unavailable.")
        directory = self._room(scope) / "fits" / fit_id
        path = directory / "fit.json"
        try:
            record = read_json(path)
        except (OSError, ValueError) as exc:
            raise FittingRoomError("The test fit is unavailable.") from exc
        if record.get("scope") != scope or record.get("fit_id") != fit_id:
            raise FittingRoomError("The test fit belongs to a different Fitting Room.")
        return directory, record

    def _reference_state(self, character, phase, costume, fit_id, outerwear):
        directory, _ = self._read(self._scope(character, phase, costume, outerwear), fit_id)
        manifest = directory / "references.json"
        try:
            state = read_json(manifest)
        except FileNotFoundError:
            state = {"schema_version": 1, "revision": "", "references": []}
        if not isinstance(state, dict) or state.get("schema_version") != 1:
            raise FittingRoomError("The saved design reference format is unavailable.")
        return directory, state

    @staticmethod
    def _public_references(state):
        return {"revision": state["revision"], "references": [
            {key: item[key] for key in ("id", "filename", "caption")}
            for item in state["references"]
        ]}

    @staticmethod
    def _reference_file(directory, item):
        root = (directory / "references").resolve()
        path = (root / (item["id"] + item["suffix"])).resolve()
        if not root.is_relative_to(directory.resolve()) or path.parent != root or not path.is_file():
            raise FittingRoomError("A saved design reference is unavailable. Replace or remove it.")
        return path

    def references(self, character, phase, costume, fit_id, *, outerwear=""):
        _, state = self._reference_state(character, phase, costume, fit_id, outerwear)
        return self._public_references(state)

    def reference_image(self, character, phase, costume, fit_id, reference_id, *, outerwear=""):
        directory, state = self._reference_state(character, phase, costume, fit_id, outerwear)
        item = next((item for item in state["references"] if item["id"] == reference_id), None)
        if item is None:
            raise FittingRoomError("The design reference is unavailable in this fit.")
        return self._reference_file(directory, item)

    @serialize_fitting_change
    def save_references(self, character, phase, costume, fit_id, references, expected_revision, *, outerwear=""):
        from zet.services.costume_reference_image import costume_reference_suffix

        directory, state = self._reference_state(character, phase, costume, fit_id, outerwear)
        if expected_revision != state["revision"]:
            raise FittingRoomError("The saved design references changed. Reopen the review before saving.")
        if not isinstance(references, list) or len(references) > 3:
            raise FittingRoomError("Choose up to three design references.")
        root = directory / "references"
        if root.resolve() != directory.resolve() / "references":
            raise FittingRoomError("The fit reference directory is invalid.")
        current = {item["id"]: item for item in state["references"]}
        updated, uploads, retained = [], [], set()
        for index, item in enumerate(references, 1):
            if not isinstance(item, dict):
                raise FittingRoomError("Invalid design reference.")
            caption = item.get("caption")
            if not isinstance(caption, str) or not 1 <= len(caption.strip()) <= 500:
                raise FittingRoomError(f"Add a caption of up to 500 characters for reference {index}.")
            if "contents" in item:
                data = item["contents"]
                suffix = costume_reference_suffix(data, index)
                ref_id = uuid4().hex
                filename = str(item.get("filename") or "").replace("\\", "/").rsplit("/", 1)[-1]
                reference = {"id": ref_id, "suffix": suffix, "filename": filename[:200] or f"reference{suffix}",
                             "sha256": hashlib.sha256(data).hexdigest()}
                uploads.append((root / (ref_id + suffix), data))
            else:
                ref_id = item.get("id")
                if not isinstance(ref_id, str) or ref_id not in current or ref_id in retained:
                    raise FittingRoomError("Choose unique saved design references from this fit.")
                retained.add(ref_id)
                reference = current[ref_id]
                self._reference_file(directory, reference)
            updated.append({**reference, "caption": caption.strip()})
        replacement = {**state, "revision": uuid4().hex, "references": updated}
        try:
            for path, data in uploads:
                write_bytes_atomic(path, data)
            write_json_atomic(directory / "references.json", replacement)
        except Exception:
            self._clean_reference_files(path for path, _ in uploads)
            raise
        self._clean_reference_files(root / (item["id"] + item["suffix"])
                                    for key, item in current.items() if key not in retained)
        return self._public_references(replacement)

    @staticmethod
    def _clean_reference_files(paths):
        for path in paths:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                logging.getLogger(__name__).warning("Could not clean up a fit design reference: %s", path)

    def detail(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        container = self._read_container(scope, fit_id, directory)
        template = directory / "template.md"
        production = CharacterAssetContainerService(self.app)
        production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
        original = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(production_scope).is_file() else None
        from zet.services.fitting_room_recipe_service import effective_recipe
        recipe = container.get("sources", {}).get("dressing_settings")
        if not recipe:
            recipe = (record.get("attempt") or {}).get("modes") or (original or {}).get("sources", {}).get("dressing_settings", {})
        recipe = effective_recipe(recipe)
        attempt = record.get("attempt") or {}
        active_statuses = {"QUEUED", "RUNNING", "DISPATCHING"}
        active_leftovers = any(
            candidate.get("status") in active_statuses
            for view in attempt.get("views", [])
            for candidate_id in container["boards"].get(view, {}).get("slots", []) if candidate_id
            for candidate in [container["boards"][view]["candidates"].get(candidate_id, {})])
        front_board = container["boards"].get("FRONT", {})
        front_candidate = front_board.get("candidates", {}).get(front_board.get("selected_id") or "", {})
        front_path = Path(str(front_candidate.get("image_path") or ""))
        front_available = bool(front_path.is_relative_to(self.library_root) and front_path.is_file())
        try:
            template_mtime = template.stat().st_mtime_ns
            history = [{**item, "outdated": template_mtime > item.get("template_mtime_ns", template_mtime)}
                       for item in record.get("promotion_history", [])]
        except OSError:
            history = [{**item, "outdated": False} for item in record.get("promotion_history", [])]
        resume_unavailable = (self._resume_unavailable(directory, record, container)
                              if record.get("status") in {"INTERRUPTED", "FAILED"} else "")
        return {**record, "template_path": str(template), "template_revision": hashlib.sha256(template.read_bytes()).hexdigest(),
                "front_available": front_available, "promotion_history": history,
                "stop_available": record.get("status") == "RUNNING" or (active_leftovers and bool(resume_unavailable)),
                "resume_unavailable": resume_unavailable,
                "original_recipe": {"aspect_ratio": (original or {}).get("render_settings", {}).get("aspect_ratio", "2:3"),
                    "dressing_settings": (original or {}).get("sources", {}).get("dressing_settings", {})},
                "dressing_settings": recipe,
                "container": container}

    def _read_container(self, scope, fit_id, directory):
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        container_scope = {**scope, "pipeline": "costume-dressing", "views": list(DISPLAY_VIEW_ORDER),
                           "fitting_room_id": fit_id}
        container = CharacterAssetContainerService(self.app)._empty(container_scope)
        board_path = directory / "container.json"
        if board_path.is_file():
            value = json.loads(board_path.read_text(encoding="utf-8"))
            if value.get("scope") != container_scope:
                raise FittingRoomError("The test fit board identity is invalid.")
            container = value
        return container

    def candidate_input(self, character, phase, costume, fit_id, view, candidate_id, index, *, outerwear=""):
        scope = self._scope(character, phase, costume, outerwear)
        directory, _ = self._read(scope, fit_id)
        container = self._read_container(scope, fit_id, directory)
        return self.board_service(character, phase, costume, fit_id, outerwear=outerwear).captured_candidate_input(
            container, view, candidate_id, index)

    def board_service(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = ""):
        """Bind the existing candidate board implementation to one private fit."""
        scope = self._scope(character, phase, costume, outerwear)
        directory, _ = self._read(scope, fit_id)
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER

        private_scope = {**scope, "pipeline": "costume-dressing", "views": list(DISPLAY_VIEW_ORDER),
                         "fitting_room_id": fit_id}
        return FittingRoomBoardService(self.app, private_scope, directory / "container.json")

    @serialize_fitting_change
    def save_view_settings(self, character, phase, costume, fit_id, view, settings, *,
                           outerwear="", expected_revision=-1, approved_effects=None):
        from zet.services.fitting_room_recipe_service import effective_recipe
        from zet.services.workflow_storage import file_lock
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        if view not in DISPLAY_VIEW_ORDER or view == "FRONT" or not isinstance(settings, dict):
            raise FittingRoomError("Choose a supported non-FRONT Dressing view.")
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        if record.get("status") == "RUNNING":
            raise FittingRoomError("Wait for the Try it on run to finish before changing settings.")
        attempt = record.get("attempt") or {}
        if record.get("status") == "INTERRUPTED" and not attempt.get("reset_done"):
            raise FittingRoomError("Resume or restart the interrupted run before changing Dressing settings.")
        board_service = self.board_service(character, phase, costume, fit_id, outerwear=outerwear)
        path = directory / "container.json"
        with file_lock(path.with_suffix(".lock")):
            container = board_service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            if container["revision"] != expected_revision:
                raise FittingRoomError("The fit changed. Refresh before saving Dressing settings.")
            current = effective_recipe(container.get("sources", {}).get("dressing_settings", {}))
            current[view] = settings
            recipe = effective_recipe(current)
            updated_plan = None
            if record.get("status") == "INTERRUPTED" and attempt.get("status") == "INTERRUPTED":
                from zet.services.fitting_room_recipe_service import plan_views
                front = container["boards"]["FRONT"]
                selected_front = front["candidates"].get(front.get("selected_id") or "", {})
                front_image = Path(str(selected_front.get("image_path") or ""))
                front_available = bool(front_image.is_relative_to(self.library_root) and front_image.is_file())
                updated_plan = plan_views(attempt.get("views", []), recipe,
                    front_available=front_available and attempt.get("front_candidate_id") == front.get("selected_id"))
            if recipe == effective_recipe(container.get("sources", {}).get("dressing_settings", {})):
                return container
            board = container["boards"][view]
            selected = board.get("selected_id")
            approved_effects = approved_effects or []
            effects = [f"select:{selected}"] if selected else []
            if any(item.get("locked") for item in board["candidates"].values()):
                raise FittingRoomError(f"Unlock {view} before changing its Dressing settings.")
            if set(approved_effects) != set(effects):
                raise FittingRoomError("Approve the selected image that will be cleared before changing settings.")
            for candidate_id in list(board["slots"]):
                if candidate_id:
                    candidate = board["candidates"][candidate_id]
                    if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                        owner = board_service._render_owner(container, candidate_id, view, candidate.get("attempt_id", ""))
                        owner["slot"] = candidate["slot"]
                        board_service.image_production.supersede_candidate(candidate, owner)
                    board_service._remove_candidate(container, board, candidate_id)
            board["selected_id"] = None
            board["luna_review"] = {}
            board["revision"] += 1
            container.setdefault("sources", {})["dressing_settings"] = recipe
            container["revision"] += 1
            saved = board_service.save(character, phase, "costume-dressing", costume, container,
                                       expected_revision=expected_revision, outerwear=outerwear)
            if record.get("status") == "INTERRUPTED" and attempt.get("status") == "INTERRUPTED":
                attempt["modes"] = recipe
                attempt["views"] = updated_plan
                attempt["completed_views"] = [completed for completed in attempt.get("completed_views", [])
                                              if completed != view]
                write_json_atomic(directory / "fit.json", record)
            return saved

    @staticmethod
    def _name(value: str) -> str:
        name = " ".join(str(value).split())
        if not name or len(name) > 100:
            raise FittingRoomError("Enter a test fit name up to 100 characters.")
        return name

    @serialize_fitting_change
    def create(self, character: str, phase: str, costume: str, name: str, *, outerwear: str = "", parent_id: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        name = self._name(name)
        if not isinstance(parent_id, str):
            raise FittingRoomError("Choose Original or a saved test fit as the template source.")
        template = self._template(scope)
        source_text = template.read_text(encoding="utf-8")
        parent_recipe = {}
        if parent_id:
            parent_dir, parent = self._read(scope, parent_id)
            source_text = (parent_dir / "template.md").read_text(encoding="utf-8")
            parent_recipe = self.detail(character, phase, costume, parent_id, outerwear=outerwear)["dressing_settings"]
        fit_id = uuid4().hex
        room = self._room(scope)
        directory = room / "fits" / fit_id
        directory.mkdir(parents=True, exist_ok=False)
        created = datetime.now().astimezone().isoformat()
        record = {"schema_version": 1, "fit_id": fit_id, "scope": scope,
                  "name": name, "status": "NOT_STARTED", "stage": "",
                  "created_at": created, "updated_at": created, "attempt": None}
        text = self._set_note(source_text, record["name"])
        write_text_atomic(directory / "template.md", text)
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        board_scope = {**scope, "pipeline": "costume-dressing", "views": list(DISPLAY_VIEW_ORDER),
                       "fitting_room_id": fit_id}
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        board = CharacterAssetContainerService(self.app)._empty(board_scope)
        if not parent_recipe:
            production = CharacterAssetContainerService(self.app)
            production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
            original = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(production_scope).is_file() else {}
            parent_recipe = original.get("sources", {}).get("dressing_settings", {})
        from zet.services.fitting_room_recipe_service import effective_recipe
        board["sources"]["dressing_settings"] = effective_recipe(parent_recipe)
        write_json_atomic(directory / "container.json", board)
        write_json_atomic(directory / "fit.json", record)
        return self.detail(character, phase, costume, fit_id, outerwear=outerwear)

    @staticmethod
    def _set_note(text: str, name: str) -> str:
        import re
        line = f"Test Fit: [{name}]"
        pattern = re.compile(r"^\s*Test Fit\s*:\s*.*$", re.IGNORECASE | re.MULTILINE)
        if pattern.search(text):
            return pattern.sub(line, text, count=1)
        lines = text.splitlines()
        position = next((i + 1 for i, value in enumerate(lines) if value.casefold().startswith("costume name:")), 1)
        lines.insert(position, line)
        return "\n".join(lines) + ("\n" if text.endswith("\n") else "")

    @serialize_fitting_change
    def rename(self, character: str, phase: str, costume: str, fit_id: str, name: str, *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        with file_lock(self._room(scope) / "room.lock"):
            directory, record = self._read(scope, fit_id)
            record["name"] = self._name(name)
            record["updated_at"] = datetime.now().astimezone().isoformat()
            template = directory / "template.md"
            template_mtime = template.stat().st_mtime_ns
            write_text_atomic(template, self._set_note(template.read_text(encoding="utf-8"), record["name"]))
            import os
            os.utime(template, ns=(template.stat().st_atime_ns, template_mtime))
            write_json_atomic(directory / "fit.json", record)
        return self.detail(character, phase, costume, fit_id, outerwear=outerwear)

    def source(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        path = directory / "template.md"
        return {"source_path": str(path), "source_label": f"{record['name']} template",
                "master_revision": hashlib.sha256(path.read_bytes()).hexdigest(), "text": path.read_text(encoding="utf-8")}

    def source_for_run(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = "") -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        attempt = record.get("attempt") or {}
        raw = (self._attempt_template(directory, attempt) if attempt.get("status") == "RUNNING"
               else (directory / "template.md").read_bytes())
        return {"source_path": str(self._template(scope)), "text": raw.decode("utf-8"),
                "sha256": hashlib.sha256(raw).hexdigest()}

    def _resume_unavailable(self, directory, record, container):
        attempt = record.get("attempt") or {}
        if record.get("status") not in {"INTERRUPTED", "FAILED"}:
            return "This Try it on run is not available to resume."
        if not attempt.get("private_source_bound"):
            return "This attempt predates private template verification. Use Try it on to start again."
        try:
            self._attempt_template(directory, attempt)
            canonical = str(self._template(record["scope"]))
        except FittingRoomError as exc:
            return str(exc)
        front_id = attempt.get("front_candidate_id")
        if front_id and container["boards"]["FRONT"].get("selected_id") != front_id:
            return "The selected FRONT changed. Use Try it on to start again."
        if not attempt.get("reset_done"):
            return ""
        for view in attempt["views"]:
            board = container["boards"][view]
            for candidate_id in filter(None, board["slots"]):
                candidate = board["candidates"][candidate_id]
                sources = (candidate.get("render_request") or {}).get("provenance", {}).get("template_sources", [])
                if not any(source["source_path"] == canonical and source["sha256"] == attempt["template_revision"]
                           for source in sources):
                    return "A candidate used a different template. Use Try it on to start again."
        if record.get("status") == "FAILED":
            errors = attempt.get("errors") or {}
            if not errors:
                return "This run has no saved recovery reason. Start a new Try it on run."
            recoverable = ("AI submission paused until storage returns",
                           "Storage probe has not completed; waiting for the device",
                           "Storage unavailable; saved work will resume automatically")
            for view, error in errors.items():
                message = str(error)
                if any(reason in message for reason in recoverable):
                    continue
                if "did not finish, so" in message:
                    continue
                return f"{view.replace('_', ' ')} needs attention before this run can resume: {message}"
        return ""

    @serialize_fitting_change
    def resume_attempt(self, character, phase, costume, fit_id, *, outerwear="", expected_attempt_id=""):
        scope = self._scope(character, phase, costume, outerwear)
        with file_lock(self._room(scope) / "room.lock"):
            directory, record = self._read(scope, fit_id)
            attempt = record.get("attempt") or {}
            if record["status"] not in {"INTERRUPTED", "FAILED"} or attempt.get("id") != expected_attempt_id:
                raise FittingRoomError("This attempt changed. Reload the test fit.")
            with self._active_lock:
                if (fit_id, expected_attempt_id) in self._active_runs:
                    raise FittingRoomError("The interrupted attempt is still settling. Try Resume again shortly.")
            board_service = self.board_service(character, phase, costume, fit_id, outerwear=outerwear)
            container = board_service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            if reason := self._resume_unavailable(directory, record, container):
                raise FittingRoomError(reason)
            if "FRONT" not in attempt["views"]:
                front = container["boards"]["FRONT"]
                selected = front["candidates"].get(front.get("selected_id") or "", {})
                if not selected.get("image_path") or not Path(selected["image_path"]).is_file():
                    raise FittingRoomError("The selected FRONT is unavailable. Use Try it on for all views.")
            attempt.update(status="RUNNING", stop_requested=False)
            record.update(status="RUNNING", stage="Resuming", error="")
            write_json_atomic(directory / "fit.json", record)
        self._schedule_attempt(scope, fit_id, expected_attempt_id)
        return self.detail(character, phase, costume, fit_id, outerwear=outerwear)

    @staticmethod
    def _attempt_template(directory, attempt):
        run_id = attempt.get("id", "")
        if not isinstance(run_id, str) or len(run_id) != 32 or any(c not in "0123456789abcdef" for c in run_id):
            raise FittingRoomError("The saved run identity is invalid. Start a new Try it on.")
        try:
            raw = (directory / "attempts" / run_id / "template.md").read_bytes()
            raw.decode("utf-8")
        except (OSError, UnicodeError) as exc:
            raise FittingRoomError("The saved run template is unavailable. Start a new Try it on.") from exc
        if hashlib.sha256(raw).hexdigest() != attempt.get("template_revision"):
            raise FittingRoomError("The saved run template has changed. Start a new Try it on.")
        return raw

    @serialize_fitting_change
    def start_run(self, character: str, phase: str, costume: str, fit_id: str, views: list[str], *,
                  outerwear: str = "", modes: dict | None = None, aspect_ratio: str = "",
                  expected_revision: int = -1, approved_effects: list[str] | None = None) -> dict:
        from zet.services.fitting_room_recipe_service import effective_recipe, plan_views
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        if (not isinstance(views, list) or any(not isinstance(view, str) for view in views)
                or len(set(views)) != len(views)):
            raise FittingRoomError("Select one or more valid views to regenerate.")
        modes = modes or {}
        allowed_modes = {"doll-dressing-ref", "doll-dressing-no-ref", "rotate"}
        if not isinstance(modes, dict) or any(view not in DISPLAY_VIEW_ORDER or not isinstance(settings, dict)
                or not isinstance(settings.get("mode", "doll-dressing-ref"), str)
                or settings.get("mode", "doll-dressing-ref") not in allowed_modes for view, settings in modes.items()):
            raise FittingRoomError("Choose a supported Dressing mode for each view.")
        scope = self._scope(character, phase, costume, outerwear)
        with self._active_lock:
            if any(active_fit == fit_id for active_fit, _ in self._active_runs):
                raise FittingRoomError("The previous run is still settling. Wait before starting another Try it on run.")
        board_service = self.board_service(character, phase, costume, fit_id, outerwear=outerwear)
        room = self._room(scope)
        with file_lock(room / "room.lock"):
            directory, record = self._read(scope, fit_id)
            if record.get("status") == "RUNNING":
                raise FittingRoomError("This test fit already has a Try it on run in progress.")
            container = board_service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            if container["revision"] != expected_revision:
                raise FittingRoomError("The test fit changed. Refresh and review the selected views again.")
            production = CharacterAssetContainerService(self.app)
            production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
            original = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(production_scope).is_file() else None
            aspect_ratio = str(aspect_ratio or (original or {}).get("render_settings", {}).get("aspect_ratio", "2:3"))
            from zet.services.image_sizing_service import resolve_image_sizing
            try:
                resolve_image_sizing(self.app.config, "draft", aspect_ratio)
            except ValueError as exc:
                raise FittingRoomError(str(exc)) from exc
            saved_modes = container.get("sources", {}).get("dressing_settings", {})
            effective_modes = effective_recipe({**saved_modes, **modes})
            front_board = container["boards"]["FRONT"]
            front_candidate = front_board["candidates"].get(front_board.get("selected_id") or "", {})
            front_path = Path(str(front_candidate.get("image_path") or ""))
            front_available = bool(front_path.is_relative_to(self.library_root) and front_path.is_file())
            try:
                planned_views = plan_views(views, effective_modes, front_available=front_available)
            except ValueError as exc:
                raise FittingRoomError(str(exc)) from exc
            for view in planned_views:
                board = container["boards"][view]
                if any(board["candidates"].get(candidate_id or "", {}).get("locked") for candidate_id in board["slots"]):
                    raise FittingRoomError(f"Unlock {view} before replacing its images.")
                if view == "FRONT" or effective_modes[view]["mode"] == "doll-dressing-no-ref":
                    continue
                reference = effective_modes[view]["costume_reference_view"]
                board = container["boards"][reference]
                candidate = board["candidates"].get(board.get("selected_id") or "")
                # A prerequisite rendered earlier in this same run will supply its winner.
                if reference in planned_views[:planned_views.index(view)]:
                    continue
                if not candidate or not candidate.get("image_path") or not Path(candidate["image_path"]).is_file():
                    raise FittingRoomError(f"Select an available {reference} image before running {view}.")
            effects = [f"select:{container['boards'][view]['selected_id']}" for view in planned_views
                       if container["boards"][view].get("selected_id")]
            if set(approved_effects or []) != set(effects):
                raise FittingRoomError("Approve each selected image that will be replaced.")
            if saved_modes != effective_modes:
                container.setdefault("sources", {})["dressing_settings"] = effective_modes
                container["revision"] += 1
                container = board_service.save(character, phase, "costume-dressing", costume, container,
                    expected_revision=container["revision"] - 1, outerwear=outerwear)
            front_id = container["boards"]["FRONT"].get("selected_id") if "FRONT" not in planned_views else None
            run_id = uuid4().hex
            raw = (directory / "template.md").read_bytes()
            raw.decode("utf-8")
            record.update(status="RUNNING", stage="Preparing", error="", attempt={
                "id": run_id, "views": planned_views,
                "modes": effective_modes,
                "status": "RUNNING", "stop_requested": False, "reset_done": False, "completed_views": [],
                "aspect_ratio": aspect_ratio,
                "template_revision": hashlib.sha256(raw).hexdigest(),
                "private_source_bound": True,
                "front_candidate_id": front_id,
                "approved_effects": effects,
            }, updated_at=datetime.now().astimezone().isoformat())
            snapshot = directory / "attempts" / run_id / "template.md"
            snapshot.parent.mkdir(parents=True, exist_ok=False)
            snapshot.write_bytes(raw)
            write_json_atomic(directory / "fit.json", record)
        self._schedule_attempt(scope, fit_id, run_id)
        return self.detail(character, phase, costume, fit_id, outerwear=outerwear)

    def _schedule_attempt(self, scope, fit_id, run_id):
        identity = (fit_id, run_id)
        with self._active_lock:
            if identity in self._active_runs:
                return False
            self._active_runs.add(identity)
        try:
            self._runs.submit(self._run_attempt, scope, fit_id, run_id)
        except Exception:
            with self._active_lock:
                self._active_runs.discard(identity)
            raise
        return True

    def _run_attempt(self, scope: dict, fit_id: str, run_id: str) -> None:
        from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER
        character, phase, costume, outerwear = (scope[key] for key in ("character", "phase", "costume", "outerwear"))
        identity = (fit_id, run_id)
        with self._active_lock:
            if identity not in self._active_runs:
                return
        try:
            directory, record = self._read(scope, fit_id)
            service = self.board_service(character, phase, costume, fit_id, outerwear=outerwear)
            requested = record["attempt"]["views"]
        except (FittingRoomError, OSError, KeyError):
            with self._active_lock:
                self._active_runs.discard(identity)
            return
        try:
            attempt = record["attempt"]
            if (attempt["id"] != run_id or attempt.get("status") != "RUNNING"
                    or record.get("status") != "RUNNING"):
                return
            self._attempt_template(directory, attempt)
            if attempt.get("stop_requested"):
                return
            if not attempt.get("private_source_bound"):
                raise FittingRoomError("This attempt predates private template verification. Use Try it on to start again.")
            if not attempt.get("reset_done"):
                value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
                effects = [f"select:{value['boards'][view]['selected_id']}" for view in requested
                           if value["boards"][view].get("selected_id")]
                if any(value["boards"][view]["candidates"].get(candidate_id or "", {}).get("locked")
                       for view in requested for candidate_id in value["boards"][view]["slots"]):
                    raise FittingRoomError("Unlock every affected view before starting this run.")
                if set(effects) != set(attempt.get("approved_effects", effects)):
                    raise FittingRoomError("A selected image changed after confirmation. Review the run again.")
                for view in requested:
                    board = value["boards"][view]
                    for candidate_id in list(board["slots"]):
                        if candidate_id:
                            candidate = board["candidates"][candidate_id]
                            if candidate.get("locked"):
                                raise FittingRoomError(f"Unlock {view} before replacing its selected image.")
                            if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                                owner = service._render_owner(value, candidate_id, view, candidate.get("attempt_id", ""))
                                owner["slot"] = candidate["slot"]
                                service.image_production.supersede_candidate(candidate, owner)
                            service._remove_candidate(value, board, candidate_id)
                    board["selected_id"] = None
                    board["luna_review"] = {}
                    board["revision"] += 1
                value["revision"] += 1
                service.save(character, phase, "costume-dressing", costume, value,
                             expected_revision=value["revision"] - 1, outerwear=outerwear)
                self._mark_reset_done(scope, fit_id, run_id)

            views = requested
            errors = {}
            for view in views:
                current = self._read(scope, fit_id)[1]
                if current.get("attempt", {}).get("id") != run_id or current["attempt"].get("stop_requested"):
                    return
                try:
                    if view in current["attempt"].get("completed_views", []):
                        continue
                    reference = current["attempt"].get("modes", {}).get(view, {}).get("costume_reference_view", "")
                    if reference in errors:
                        raise FittingRoomError(f"{reference} did not finish, so {view} cannot use it as a reference.")
                    self._stage(scope, fit_id, service, view, run_id, current["attempt"].get("modes", {}).get(view, {}),
                                current["attempt"].get("aspect_ratio", "2:3"))
                    if self._read(scope, fit_id)[1]["attempt"].get("stop_requested"):
                        return
                    selected_front = None
                    if view == "FRONT":
                        selected_front = service.detail(character, phase, "costume-dressing", costume,
                            outerwear=outerwear)["boards"]["FRONT"]["selected_id"]
                    self._mark_view_complete(scope, fit_id, run_id, view, selected_front)
                    self._clear_view_error(scope, fit_id, run_id, view)
                except Exception as exc:
                    errors[view] = str(exc)
                    self._record_view_error(scope, fit_id, run_id, view, str(exc))
                    if view == "FRONT":
                        break
            self._finish_attempt(scope, fit_id, run_id, "FAILED" if errors else "FINISHED",
                                 "; ".join(f"{view}: {error}" for view, error in errors.items()))
        except Exception as exc:
            self._finish_attempt(scope, fit_id, run_id, "FAILED", str(exc))
        finally:
            try:
                _, current = self._read(scope, fit_id)
                if current["attempt"]["id"] == run_id and current["attempt"].get("stop_requested"):
                    if current["attempt"].get("reset_done"):
                        self._cancel_attempt(service, scope, fit_id, views=current["attempt"]["views"])
                    self._finish_attempt(scope, fit_id, run_id, "INTERRUPTED", "")
            finally:
                with self._active_lock:
                    self._active_runs.discard(identity)

    def _save_attempt_change(self, scope, fit_id, run_id, change):
        with file_lock(self._room(scope) / "room.lock"):
            directory, record = self._read(scope, fit_id)
            attempt = record.get("attempt") or {}
            if attempt.get("id") == run_id:
                change(record, attempt)
                write_json_atomic(directory / "fit.json", record)

    def _mark_reset_done(self, scope, fit_id, run_id):
        self._save_attempt_change(scope, fit_id, run_id, lambda record, attempt: attempt.update(reset_done=True))

    def _mark_view_complete(self, scope, fit_id, run_id, view, selected_front=None):
        def mark(record, attempt):
            completed = attempt.setdefault("completed_views", [])
            if not attempt.get("stop_requested") and view not in completed:
                completed.append(view)
                if selected_front:
                    attempt["front_candidate_id"] = selected_front
        self._save_attempt_change(scope, fit_id, run_id, mark)

    def _stage(self, scope, fit_id, service, view, run_id, settings, aspect_ratio):
        character, phase, costume, outerwear = (scope[key] for key in ("character", "phase", "costume", "outerwear"))
        self._update_stage(scope, fit_id, run_id, f"Rendering {view}")
        value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        board = value["boards"][view]
        review = board.get("luna_review", {})
        entries = review.get("entries") or []
        if review.get("status") == "COMPLETE" and entries and board.get("selected_id") == entries[0]["candidate_id"]:
            return
        service.refresh_view(character, phase, "costume-dressing", costume, view, outerwear=outerwear)
        value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        board = value["boards"][view]
        candidates = [board["candidates"][cid] for cid in board["slots"] if cid]
        from zet.services.character_asset_container_service import CharacterAssetContainerError
        for candidate in candidates:
            if candidate["status"] == "PREPARED":
                if self._read(scope, fit_id)[1]["attempt"].get("stop_requested"):
                    return
                current = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
                service.dispatch_candidate(character, phase, "costume-dressing", costume, view, candidate["candidate_id"],
                    expected_revision=current["revision"], outerwear=outerwear)
            elif candidate["status"] == "FAILED" and self._candidate_failure_recoverable(candidate):
                current = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
                service.retry_candidate(character, phase, "costume-dressing", costume, view,
                    candidate["candidate_id"], expected_revision=current["revision"], outerwear=outerwear)
        for retry in range(5):
            value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            count = 4 - sum(bool(cid) for cid in value["boards"][view]["slots"])
            if count <= 0:
                break
            if self._read(scope, fit_id)[1]["attempt"].get("stop_requested"):
                return
            try:
                service.generate(character, phase, "costume-dressing", costume, view,
                    count=count, render_mode="draft", expected_revision=value["revision"],
                    costume_settings=settings, aspect_ratio=aspect_ratio, outerwear=outerwear)
                break
            except CharacterAssetContainerError as exc:
                if "container changed. refresh before preparing renders." not in str(exc).lower() or retry == 4:
                    raise
                time.sleep(.1)
        while True:
            record = self._read(scope, fit_id)[1]
            if record.get("attempt", {}).get("id") != run_id or record["attempt"].get("stop_requested"):
                return
            value = service.refresh_view(character, phase, "costume-dressing", costume, view, outerwear=outerwear)
            slots = value.get("slots", [])
            if not slots:
                raise FittingRoomError(f"No {view} Drafts remain in this view.")
            if slots and all(candidate.get("status") in {"COMPLETE", "FAILED", "CANCELLED"} for candidate in slots):
                if not any(candidate.get("status") == "COMPLETE" and candidate.get("image") for candidate in slots):
                    raise FittingRoomError(f"No {view} Drafts completed.")
                break
            time.sleep(1)
        self._update_stage(scope, fit_id, run_id, f"Reviewing {view}")
        value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        review = value["boards"][view].get("luna_review", {})
        if review.get("status") != "COMPLETE":
            review = service.luna_review(character, phase, "costume-dressing", costume, view,
                prompt_options={"costume_settings": settings}, outerwear=outerwear)
        while review.get("status") == "RUNNING":
            time.sleep(.5)
            value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            review = value["boards"][view].get("luna_review", {})
            record = self._read(scope, fit_id)[1]
            if record.get("attempt", {}).get("id") != run_id or record["attempt"].get("stop_requested"):
                return
        if review.get("status") != "COMPLETE" or not review.get("entries"):
            raise FittingRoomError(review.get("error") or f"Luna Review did not rank {view}.")
        record = self._read(scope, fit_id)[1]
        if record["attempt"]["id"] != run_id or record["attempt"].get("stop_requested"):
            return
        value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        winner = review["entries"][0]["candidate_id"]
        service.board_action(character, phase, "costume-dressing", costume, view, winner, "select",
            expected_revision=value["revision"], outerwear=outerwear)

    @staticmethod
    def _candidate_failure_recoverable(candidate):
        error = str(candidate.get("error") or "")
        return any(reason in error for reason in (
            "Storage unavailable", "Storage probe has not completed", "submission was interrupted",
            "Submission was interrupted", "Submission stopped before publication"))

    def _update_stage(self, scope, fit_id, run_id, stage):
        def update(record, attempt):
            if not attempt.get("stop_requested"):
                record.update(stage=stage, updated_at=datetime.now().astimezone().isoformat())
        self._save_attempt_change(scope, fit_id, run_id, update)

    def _record_view_error(self, scope, fit_id, run_id, view, error):
        def update(record, attempt):
            attempt.setdefault("errors", {})[view] = error
        self._save_attempt_change(scope, fit_id, run_id, update)

    def _clear_view_error(self, scope, fit_id, run_id, view):
        def update(record, attempt):
            attempt.get("errors", {}).pop(view, None)
            record["error"] = "; ".join(
                f"{name}: {message}" for name, message in attempt.get("errors", {}).items())
        self._save_attempt_change(scope, fit_id, run_id, update)

    def _finish_attempt(self, scope, fit_id, run_id, status, error):
        finished = {}
        def finish(record, attempt):
            if attempt.get("stop_requested") and status != "INTERRUPTED":
                return
            record.update(status=status, stage="", error=error,
                          updated_at=datetime.now().astimezone().isoformat())
            attempt["status"] = status
            finished.update(record)
        self._save_attempt_change(scope, fit_id, run_id, finish)
        attempt = finished.get("attempt", {})
        if status == "FINISHED" and attempt.get("id") == run_id and not error:
            from zet.services.todo_service import TodoService
            owner = {key: scope[key] for key in ("universe_id", "character", "phase", "costume", "outerwear")}
            route = {key: scope[key] for key in ("character", "phase", "costume", "outerwear") if scope.get(key)}
            route.update(page="fitting-room", fit_id=fit_id)
            TodoService(self.app).apply(f"fit-finished:{fit_id}:{run_id}",
                add=[("try-on-finished", owner | {"fit_id": fit_id}, route,
                    f"Try it on finished · {finished.get('name', 'Fitting Room')}")])

    @serialize_fitting_change
    def stop(self, character, phase, costume, fit_id, *, outerwear="", expected_attempt_id=""):
        scope = self._scope(character, phase, costume, outerwear)
        terminal_cleanup = False
        attempt = {}
        with file_lock(self._room(scope) / "room.lock"):
            directory, record = self._read(scope, fit_id)
            attempt = record.get("attempt") or {}
            if expected_attempt_id and attempt.get("id") != expected_attempt_id:
                raise FittingRoomError("This Try it on attempt changed. Refresh before stopping it.")
            if record.get("status") == "RUNNING":
                record["attempt"]["stop_requested"] = True
                record["stage"] = "Stopping"
                write_json_atomic(directory / "fit.json", record)
                return {"fit_id": fit_id, "status": "RUNNING", "stage": "Stopping",
                        "attempt": record["attempt"], "stop_available": True}
            terminal_cleanup = record.get("status") in {"FAILED", "FINISHED"}
        if terminal_cleanup:
            self._cancel_attempt(self.board_service(character, phase, costume, fit_id, outerwear=outerwear),
                                 scope, fit_id, views=attempt.get("views", []))
        return self.run_status(character, phase, costume, fit_id, outerwear=outerwear)

    def run_status(self, character, phase, costume, fit_id, *, outerwear=""):
        scope = self._scope(character, phase, costume, outerwear)
        _, record = self._read(scope, fit_id)
        attempt = record.get("attempt") or {}
        container = self._read_container(scope, fit_id, self._room(scope) / "fits" / fit_id)
        active_statuses = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
        active_leftovers = any(
            candidate.get("status") in active_statuses
            for view in attempt.get("views", [])
            for candidate_id in container["boards"].get(view, {}).get("slots", []) if candidate_id
            for candidate in [container["boards"][view]["candidates"].get(candidate_id, {})])
        return {"fit_id": fit_id, "status": record.get("status", "NOT_STARTED"),
                "stage": record.get("stage", ""), "error": record.get("error", ""),
                "attempt": attempt, "stop_available": record.get("status") == "RUNNING" or active_leftovers}

    @staticmethod
    def _cancel_attempt(service, scope, fit_id, *, views=None):
        character, phase, costume, outerwear = (scope[key] for key in ("character", "phase", "costume", "outerwear"))
        value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        for view, board in value["boards"].items():
            if views is not None and view not in views:
                continue
            for candidate_id in list(board["slots"]):
                candidate = board["candidates"].get(candidate_id or "")
                if candidate and candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                    try:
                        service.board_action(character, phase, "costume-dressing", costume, view, candidate_id,
                            "cancel", expected_revision=value["revision"], expected_candidate_id=candidate_id,
                            expected_attempt_id=candidate.get("attempt_id", ""), outerwear=outerwear)
                    except Exception:
                        continue
                    value = service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)

    @serialize_fitting_change
    def delete(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = "") -> None:
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        run_id = str((record.get("attempt") or {}).get("id") or "")
        if record.get("status") == "RUNNING":
            record["attempt"]["stop_requested"] = True
            record["status"] = "INTERRUPTED"
            record["attempt"]["status"] = "INTERRUPTED"
            write_json_atomic(directory / "fit.json", record)
            self._cancel_attempt(self.board_service(character, phase, costume, fit_id, outerwear=outerwear), scope, fit_id)
            deadline = time.monotonic() + 30
            active = False
            while run_id and time.monotonic() < deadline:
                with self._active_lock:
                    active = (fit_id, run_id) in self._active_runs
                if not active:
                    break
                time.sleep(.05)
            if active:
                raise FittingRoomError("The run is still settling. Wait for Stop to finish before deleting this fit.")
        from zet.services.ai_workflow_service import AIWorkflowService
        AIWorkflowService(self.app).cancel_matching(
            lambda task: bool((task.get("args") or [{}])[0].get("fitting_room_id") == fit_id),
            reason="Owning test fit was deleted.")
        room = self._room(scope)
        with file_lock(room / "room.lock"):
            directory, _ = self._read(scope, fit_id)
            root = room.resolve()
            target = directory.resolve()
            if not target.is_relative_to(root / "fits"):
                raise FittingRoomError("The test fit path is invalid.")
            shutil.rmtree(target)
        from zet.services.todo_service import TodoService
        TodoService(self.app).clear_owner(f"fit-delete:{fit_id}", fit_id=fit_id)

    def resume(self) -> None:
        """Requeue unfinished private sequences after process recovery."""
        universe_dir = self.library_root / "_state" / "FittingRooms" / quote(self.app.universe_id, safe="-_.")
        if not universe_dir.is_dir():
            return
        for path in universe_dir.glob("**/fits/*/fit.json"):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                if record.get("status") != "RUNNING" or not record.get("attempt", {}).get("id"):
                    continue
                scope = record.get("scope") or {}
                if scope.get("universe_id") != self.app.universe_id:
                    continue
                self._schedule_attempt(scope, record["fit_id"], record["attempt"]["id"])
            except (OSError, ValueError, KeyError):
                continue

    @staticmethod
    def _promotion_clear_plan(container, clear, preserve):
        removals = []
        effects = []
        active = 0
        if clear:
            for view, board in container["boards"].items():
                for slot, candidate_id in enumerate(board["slots"], 1):
                    if not candidate_id:
                        continue
                    candidate = board["candidates"].get(candidate_id, {})
                    locked = bool(candidate.get("locked"))
                    if preserve and locked:
                        continue
                    selected = board.get("selected_id") == candidate_id
                    item = {"id": f"{view}:{candidate_id}", "view": view, "candidate_id": candidate_id,
                            "slot": slot, "selected": selected, "locked": locked}
                    removals.append(item)
                    if selected or locked:
                        effects.append(item)
                    if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                        active += 1
        return {"removals": removals, "effects": effects, "active_count": active}

    def promotion_preview(self, character: str, phase: str, costume: str, fit_id: str, *, outerwear: str = "",
                          clear_original: bool = True, preserve_locked: bool = True) -> dict:
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        production = CharacterAssetContainerService(self.app)
        target = self._template(scope)
        production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
        container = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(production_scope).is_file() else production._empty({**production_scope, "pipeline": "costume-dressing"})
        preserve_locked = preserve_locked if clear_original else True
        clear_plan = self._promotion_clear_plan(container, clear_original, preserve_locked)
        effects = clear_plan["effects"]
        for effect in effects:
            try:
                production.candidate_image(character, phase, "costume-dressing", costume,
                    effect["view"], effect["candidate_id"], outerwear=outerwear)
            except ValueError as exc:
                raise FittingRoomError(
                    f"The {effect['view']} image affected by promotion cannot be previewed. Refresh the original workspace."
                ) from exc
        private_revision = hashlib.sha256((directory / "template.md").read_bytes()).hexdigest()
        recipe = self.detail(character, phase, costume, fit_id, outerwear=outerwear)["dressing_settings"]
        token_data = {"scope": scope, "fit_id": fit_id, "private_revision": private_revision,
            "master_revision": hashlib.sha256(target.read_bytes()).hexdigest(),
            "container_revision": container["revision"], "clear_plan": clear_plan,
            "clear_original": clear_original, "preserve_locked": preserve_locked, "dressing_settings": recipe}
        token = hashlib.sha256(json.dumps(token_data, sort_keys=True).encode()).hexdigest()
        return {"fit_name": record["name"], "target": str(target), "shared_outerwear": bool(outerwear),
            "template_revision": private_revision, "master_revision": token_data["master_revision"],
            "container_revision": container["revision"], "effects": effects, "clear_plan": clear_plan,
            "clear_original": clear_original, "preserve_locked": preserve_locked, "dressing_settings": recipe,
            "confirmation_token": token}

    @serialize_fitting_change
    def promote(self, character: str, phase: str, costume: str, fit_id: str, data: dict, *, outerwear: str = "") -> dict:
        from zet.services.atomic_file_service import write_bytes_atomic
        from zet.services.image_usage_service import usage_mutation
        from zet.services.template_publication_core import change_lock
        from zet.services.workflow_storage import file_lock
        scope = self._scope(character, phase, costume, outerwear)
        directory, record = self._read(scope, fit_id)
        if type(data.get("clear_original", True)) is not bool or type(data.get("preserve_locked", True)) is not bool:
            raise FittingRoomError("Choose valid original-workspace promotion options.")
        preview = self.promotion_preview(character, phase, costume, fit_id, outerwear=outerwear,
            clear_original=data.get("clear_original", True), preserve_locked=data.get("preserve_locked", True))
        if data.get("confirmation_token") != preview["confirmation_token"]:
            raise FittingRoomPromotionConflict("The workspace changed. Review promotion effects again.")
        approved = data.get("approved_effects", [])
        required = {item["id"] for item in preview["effects"]}
        if not isinstance(approved, list) or any(not isinstance(effect, str) for effect in approved):
            raise FittingRoomError("Approve each selected or locked image affected by promotion.")
        if type(data.get("clear_original", True)) is not bool or type(data.get("preserve_locked", True)) is not bool:
            raise FittingRoomError("Choose valid original-workspace promotion options.")
        if set(approved) != (required if data.get("clear_original", True) else set()):
            raise FittingRoomError("Approve each selected or locked image affected by promotion.")
        clear = bool(data.get("clear_original", True))
        preserve = bool(data.get("preserve_locked", True))
        if clear:
            production = CharacterAssetContainerService(self.app)
            production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
            current_container = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear) if production._path(production_scope).is_file() else production._empty({**production_scope, "pipeline": "costume-dressing"})
            if current_container["revision"] != preview["container_revision"]:
                raise FittingRoomError("The original workspace changed after promotion preview. Review its clear effects again.")
        target = self._template(scope)
        raw = (directory / "template.md").read_bytes()
        if hashlib.sha256(raw).hexdigest() != preview["template_revision"]:
            raise FittingRoomError("The test fit template changed. Review promotion again.")
        self.app.costume_service.validate_template_text(raw.decode("utf-8"))
        record["promotion"] = {"status": "APPLYING", "target": str(target), "clear_original": clear,
            "preserve_locked": preserve, "confirmation_token": preview["confirmation_token"]}
        write_json_atomic(directory / "fit.json", record)
        runtime = Path(self.app.config.runtime_root) / "state" if self.app.config.runtime_root else self.library_root / "_state"
        destination_lock = Path(self.app.config.base_ai_queue_path) / "template_promotion.lock"
        with file_lock(self._room(scope) / "promotion.lock"), change_lock(runtime), file_lock(destination_lock):
            with usage_mutation(self.app.path_service, target):
                if hashlib.sha256(target.read_bytes()).hexdigest() != preview["master_revision"]:
                    raise FittingRoomError("The governing template changed. Review promotion again.")
                write_bytes_atomic(target, raw)
        with file_lock(self._room(scope) / "room.lock"):
            _, record = self._read(scope, fit_id)
            promoted_at = datetime.now().astimezone().isoformat()
            record["promotion"].update(status="TEMPLATE_SAVED", template_saved_at=promoted_at)
            record.setdefault("promotion_history", []).append({
                "promotion_id": uuid4().hex,
                "fit_name": record["name"],
                "promoted_at": promoted_at,
                "template_mtime_ns": (directory / "template.md").stat().st_mtime_ns,
            })
            write_json_atomic(directory / "fit.json", record)
        try:
            production = CharacterAssetContainerService(self.app)
            current = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            if current["revision"] != preview["container_revision"]:
                raise FittingRoomError("The original workspace changed after promotion preview.")
            current.setdefault("sources", {})["dressing_settings"] = preview["dressing_settings"]
            saved_container = production.save(character, phase, "costume-dressing", costume, current,
                expected_revision=current["revision"], outerwear=outerwear)
        except Exception as exc:
            record["promotion"].update(status="RECIPE_INCOMPLETE", error=str(exc))
            write_json_atomic(directory / "fit.json", record)
            raise FittingRoomError(f"The template was promoted, but Dressing settings were not saved: {exc}") from exc
        record["promotion"].update(status="RECIPE_SAVED", recipe_saved_at=datetime.now().astimezone().isoformat())
        write_json_atomic(directory / "fit.json", record)
        preview["container_revision"] = saved_container["revision"]
        cleared = []
        if clear:
            try:
                cleared = self._clear_promoted_workspace(character, phase, costume, preview, preserve, outerwear)
            except Exception as exc:
                record["promotion"].update(status="CLEAR_INCOMPLETE", error=str(exc))
                write_json_atomic(directory / "fit.json", record)
                raise FittingRoomError(f"The template was promoted, but clearing the original workspace did not finish: {exc}") from exc
        record["promotion"].update(status="COMPLETE", cleared=cleared,
            completed_at=datetime.now().astimezone().isoformat())
        write_json_atomic(directory / "fit.json", record)
        from zet.services.todo_service import TodoService
        ledger = TodoService(self.app)
        fit_owner = {"universe_id": self.app.universe_id, "character": character, "phase": phase,
            "costume": costume, "outerwear": outerwear, "fit_id": fit_id}
        production_owner = {"universe_id": self.app.universe_id, "character": character,
            "phase": phase, "costume": costume, "outerwear": outerwear}
        production_route = {key: value for key, value in production_owner.items() if key != "universe_id"}
        production_route.update(page="character-asset-container", pipeline="costume-dressing", view="FRONT")
        ledger.apply(f"fit-promotion:{fit_id}:{record['promotion_history'][-1]['promotion_id']}",
            clear=[("try-on-finished", fit_owner)],
            add=[("fitting-room-template-promoted", production_owner, production_route,
                f"Fitting Room template promoted · {character} / {costume}")])
        return {"promoted": True, "template_path": str(target), "cleared": cleared,
            "preserved_locked": preserve}

    def _clear_promoted_workspace(self, character, phase, costume, preview, preserve, outerwear):
        from zet.services.workflow_storage import file_lock
        production = CharacterAssetContainerService(self.app)
        scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
        with file_lock(production._path(scope).with_suffix(".lock")):
            return self._clear_promoted_workspace_locked(character, phase, costume, preview, preserve, outerwear)

    def _clear_promoted_workspace_locked(self, character, phase, costume, preview, preserve, outerwear):
        production = CharacterAssetContainerService(self.app)
        production_scope = production._scope(character, phase, "costume-dressing", costume, outerwear=outerwear)
        if not production._path(production_scope).is_file():
            return []
        container = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        if container["revision"] != preview["container_revision"]:
            raise FittingRoomError("The original workspace changed after promotion preview; review its clear effects again.")
        if self._promotion_clear_plan(container, True, preserve) != preview["clear_plan"]:
            raise FittingRoomError("The original workspace effects changed. Review promotion again.")
        if not preserve:
            for view, board in list(container["boards"].items()):
                for candidate_id in list(board["slots"]):
                    candidate = board["candidates"].get(candidate_id or "")
                    if candidate and candidate.get("locked"):
                        container = production.board_action(character, phase, "costume-dressing", costume,
                            view, candidate_id, "unlock", expected_revision=container["revision"],
                            expected_candidate_id=candidate_id, outerwear=outerwear)
        value = production.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
        cleared = []
        for view, board in value["boards"].items():
            for candidate_id in list(board["slots"]):
                if not candidate_id:
                    continue
                candidate = board["candidates"].get(candidate_id, {})
                if preserve and candidate.get("locked"):
                    continue
                if candidate.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}:
                    owner = production._render_owner(value, candidate_id, view, candidate.get("attempt_id", ""))
                    owner["slot"] = candidate["slot"]
                    production.image_production.supersede_candidate(candidate, owner)
                production._remove_candidate(value, board, candidate_id)
                cleared.append(f"{view}:{candidate_id}")
            if not preserve or not any(cid and board["candidates"].get(cid, {}).get("locked") for cid in board["slots"]):
                board["selected_id"] = next((cid for cid in board["slots"] if cid and board["candidates"].get(cid, {}).get("locked")), None)
            board["revision"] += 1
        value["revision"] += 1
        production.save(character, phase, "costume-dressing", costume, value,
            expected_revision=value["revision"] - 1, outerwear=outerwear)
        return cleared


class FittingRoomTemplateService:
    """Reuse Character Template Improvement against one fit-owned source and board."""

    def __new__(cls, app, project_root, fitting_room, character, phase, costume, fit_id, outerwear=""):
        from zet.services.character_container_template_service import CharacterContainerTemplateService

        class PrivateTemplateService(CharacterContainerTemplateService):
            def __init__(self):
                self.app = app
                self.project_root = Path(project_root).resolve()
                self.containers = fitting_room.board_service(character, phase, costume, fit_id, outerwear=outerwear)

            def start_review(self, character, phase, pipeline, costume, payload, *, outerwear=""):
                with fitting_phase_lock(fitting_room.library_root, app.universe_id, character, phase):
                    return super().start_review(character, phase, pipeline, costume, payload, outerwear=outerwear)

            def _design_references(self, scope, payload):
                directory, state = fitting_room._reference_state(character, phase, costume, fit_id, outerwear)
                if payload.get("expected_reference_revision", "") != state["revision"]:
                    raise FittingRoomError("The saved design references changed. Reopen the review before analyzing.")
                return [{**item, "source": fitting_room._reference_file(directory, item)}
                        for item in state["references"]]

            def _prepare_review_inputs(self, scope, proposal_id, record):
                with fitting_phase_lock(fitting_room.library_root, app.universe_id, character, phase):
                    self._read(scope, proposal_id)
                    return super()._prepare_review_inputs(scope, proposal_id, record)

            def _save_review_result(self, scope, proposal_id, record):
                with fitting_phase_lock(fitting_room.library_root, app.universe_id, character, phase):
                    try:
                        self._read(scope, proposal_id)
                    except ValueError:
                        return
                    super()._save_review_result(scope, proposal_id, record)

            def _sources(self, scope):
                source = fitting_room.source(character, phase, costume, fit_id, outerwear=outerwear)
                private_path = Path(source["source_path"])
                canonical_path = fitting_room._template(scope)
                raw = private_path.read_bytes()
                return [{"source_id": "private-template.md", "source_path": str(canonical_path),
                    "write_path": str(private_path), "kind": "costume",
                    "text": raw.decode("utf-8"), "sha256": hashlib.sha256(raw).hexdigest()}]

        return PrivateTemplateService()
