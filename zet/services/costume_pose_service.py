"""Pair identity, current source discovery, and Pose-local source advisories."""
from pathlib import Path

from zet.repositories.costume_pose_repository import CostumePoseRepository
from zet.services.character_asset_container_service import CharacterAssetContainerService
from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER, VIEW_ORDER


class CostumePoseError(ValueError):
    pass


class CostumePoseService:
    TURN_OFFSETS = (2, 1, -1, -2)

    def __init__(self, app):
        self.app = app
        self.containers = CharacterAssetContainerService(app)
        self.repository = CostumePoseRepository(app.config.base_library_path, app.universe_id)
        self.library_root = Path(app.config.base_library_path).resolve()

    @classmethod
    def pairs(cls, body_view):
        if body_view not in VIEW_ORDER:
            raise CostumePoseError("Choose a valid body view.")
        index = VIEW_ORDER.index(body_view)
        return [{"body_view": body_view, "head_view": VIEW_ORDER[(index + offset) % len(VIEW_ORDER)],
                 "turn": "Left" if offset > 0 else "Right", "steps": abs(offset)}
                for offset in cls.TURN_OFFSETS]

    def _source(self, character, phase, pipeline, costume, outerwear, view):
        try:
            scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
            value = self.containers.read_saved_board(scope, allow_missing=True)
            board = value["boards"].get(view) or {}
            candidate_id = board.get("selected_id") or ""
            candidate = (board.get("candidates") or {}).get(candidate_id) or {}
            if not candidate.get("locked") or not candidate.get("inventory_asset_id"):
                return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                        "pipeline": pipeline, "error": "Lock and publish this source view first."}
            asset = self.app.entity_library_service.get_asset(candidate["inventory_asset_id"])
            image = Path(str(asset.get("image_path") or "")).resolve()
            if (asset.get("status") != "approved" or not image.is_relative_to(self.library_root)
                    or not image.is_file()):
                return {"available": False, "candidate_id": candidate_id, "asset_id": candidate["inventory_asset_id"],
                        "view": view, "pipeline": pipeline, "error": "The published source image is unavailable."}
            return {"available": True, "candidate_id": candidate_id,
                    "asset_id": candidate["inventory_asset_id"], "view": view, "pipeline": pipeline,
                    "quality": candidate.get("render_mode", "draft"), "label": asset.get("label", ""),
                    "path": str(image), "revision": value.get("revision", 0)}
        except (ValueError, OSError, KeyError) as exc:
            return {"available": False, "candidate_id": "", "asset_id": "", "view": view,
                    "pipeline": pipeline, "error": str(exc)}

    def overview(self, character, phase, costume, outerwear=""):
        try:
            costume_scope = self.containers._scope(character, phase, "costume-dressing", costume,
                                                    outerwear=outerwear)
        except ValueError as exc:
            raise CostumePoseError(str(exc)) from exc
        costume = costume_scope["costume"]
        outerwear = costume_scope["outerwear"]
        aligned = {view: self._source(character, phase, "costume-dressing", costume,
                                      outerwear, view) for view in DISPLAY_VIEW_ORDER}
        heads = {view: self._source(character, phase, "head-image-edit", "", "", view)
                 for view in DISPLAY_VIEW_ORDER}
        saved = self.repository.read(character, phase, costume, outerwear)
        groups = []
        for body_view in DISPLAY_VIEW_ORDER:
            entries = []
            for pair in self.pairs(body_view):
                key = f"{pair['body_view']}:{pair['head_view']}"
                record = saved["pairs"].get(key) or {"candidates": {}, "selected_id": ""}
                current = (aligned[body_view], heads[pair["head_view"]])
                changed = any(source.get("candidate_id") and
                              (candidate.get("source_identities") or {}).get(role) != self._identity(source)
                              for candidate in record.get("candidates", {}).values()
                              for role, source in zip(("costume", "head"), current))
                entries.append({**pair, "key": key, "available": all(source["available"] for source in current),
                    "missing": [source for source in current if not source["available"]],
                    "candidates": list(record.get("candidates", {}).values()),
                    "selected_id": record.get("selected_id", ""), "reference_changed": bool(changed)})
            groups.append({"body_view": body_view, "aligned": aligned[body_view], "pairs": entries})
        return {"pose_id": saved["pose_id"], "revision": saved["revision"], "scope": saved["scope"],
                "groups": groups}

    @staticmethod
    def _identity(source):
        return {key: source.get(key, "") for key in ("pipeline", "view", "candidate_id", "asset_id")}
