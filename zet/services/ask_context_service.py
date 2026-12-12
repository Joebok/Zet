"""Bounded, read-only projections for the short Ask conversation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import hashlib


class AskContextService:
    MAX_DRAFT_BYTES = 64 * 1024
    MAX_CONTEXT_BYTES = 16 * 1024

    def __init__(self, app):
        self.app = app

    def preview(self, offer: dict) -> dict:
        if not isinstance(offer, dict) or offer.get("universe_id") != self.app.universe_id:
            raise ValueError("Ask context belongs to another universe.")
        allowed_bases = {"none", "saved", "editor", "current", "candidate"} if offer.get("kind") == "narrative_diagnostic" else {"none", "saved", "editor"}
        if offer.get("basis", "none") not in allowed_bases:
            raise ValueError("Choose Saved values, Editor snapshot, or no workspace context.")
        if offer.get("kind") != "none" and offer.get("basis", "saved") == "none":
            raise ValueError("Select Saved values or Editor snapshot for workspace context.")
        raw = json.dumps(offer, ensure_ascii=False, sort_keys=True).encode()
        if len(raw) > self.MAX_DRAFT_BYTES:
            raise ValueError("Editor snapshot exceeds 64 KiB. Select a smaller source range.")
        kind = offer.get("kind", "none")
        if kind == "none":
            if set(offer) - {"kind", "universe_id"}:
                raise ValueError("No workspace context cannot include authoring fields.")
            context = {}
        elif kind == "narrative_diagnostic":
            context = self.app.narrative_diagnostic_service.preview(offer)
        elif kind == "source_document":
            from zet.services.source_editor_service import SourceEditorService
            if set(offer) - {"kind", "universe_id", "basis", "source", "text", "lines"}:
                raise ValueError("Source context contains unsupported fields. Refresh the context.")
            source = offer.get("source") or {}
            if set(source) - {"source_kind", "source_path"}:
                raise ValueError("Ask can only read a canonical Character or Costume template.")
            if source.get("source_kind") != "character_template":
                raise ValueError("Ask can only read a canonical Character or Costume template.")
            editor = SourceEditorService(self.app, self.app.config_path.resolve().parent)
            path = editor.resolve_path(str(source.get("source_path") or ""))
            if not editor.template_kind(path):
                raise ValueError("Ask can only read a canonical Character or Costume template in this universe.")
            detail = editor.load({"source_kind": "character_template", "source_path": str(path)})
            basis = offer.get("basis", "saved")
            if basis == "editor":
                text = offer.get("text")
                if not isinstance(text, str):
                    raise ValueError("Editor snapshot text is missing.")
            else:
                text = detail["text"]
            if len(text.encode("utf-8")) > self.MAX_DRAFT_BYTES:
                raise ValueError("Editor snapshot exceeds 64 KiB. Select a smaller source range.")
            lines = offer.get("lines")
            if "lines" in offer:
                if (not isinstance(lines, (list, tuple)) or len(lines) != 2
                        or any(type(value) is not int for value in lines)):
                    raise ValueError("Choose a valid one-based source line range.")
                start, end = map(int, lines)
                if start < 1 or end < start or end > len(text.splitlines()):
                    raise ValueError("Choose a valid one-based source line range.")
                text = "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines()[start-1:end], start))
            relative = path.relative_to(Path(self.app.config.base_character_path).resolve())
            context = {"scope": " · ".join((*relative.parts[:2], relative.name)),
                       "basis": basis, "partial": bool(lines), "text": text,
                       "source_revision": detail.get("master_revision", ""),
                       "reference_pixels_attached": False}
        elif kind in {"narrative_scene", "narrative_target"}:
            if set(offer) - {"kind", "universe_id", "basis", "story", "scene", "target", "draft", "scene_draft"}:
                raise ValueError("Narrative context contains unsupported fields. Refresh the context.")
            draft = offer.get("draft") or {}
            scene_draft = offer.get("scene_draft") or {}
            if not isinstance(draft, dict) or not isinstance(scene_draft, dict):
                raise ValueError("Narrative editor snapshot must be an object.")
            context = self.app.narrative_scene_service.ask_context(
                str(offer.get("story") or ""), str(offer.get("scene") or ""),
                str(offer.get("target") or "") if kind == "narrative_target" else "",
                basis=offer.get("basis", "saved"), draft=draft, scene_draft=scene_draft)
        elif kind == "narrative_study":
            if set(offer) - {"kind", "universe_id", "study_id", "fields"}:
                raise ValueError("Study context contains unsupported fields.")
            context = self.app.narrative_study_service.context_snapshot(str(offer.get("study_id") or ""), offer.get("fields"))
        elif kind == "narrative_story":
            if set(offer) - {"kind", "universe_id", "story", "purpose", "scene", "target", "participant_ids"}:
                raise ValueError("Story context contains unsupported fields.")
            if offer.get("universe_id") != self.app.universe_id:
                raise ValueError("Story context belongs to another universe.")
            context = self.app.narrative_continuity_service.snapshot(
                str(offer.get("story") or ""), offer.get("purpose", "story_discussion"),
                scene_id=str(offer.get("scene") or ""), target_id=str(offer.get("target") or ""),
                participant_ids=offer.get("participant_ids"))["context"]
        else:
            raise ValueError("Unsupported Ask context scope.")
        encoded = json.dumps(context, ensure_ascii=False, sort_keys=True, default=str)
        if len(encoded.encode()) > self.MAX_CONTEXT_BYTES:
            raise ValueError("Workspace context exceeds 16 KiB. Select a narrower scope.")
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        basis = context.get("basis", "saved")
        scope = context.get("title", context.get("scope", ""))
        if kind == "narrative_story":
            basis = "story"
            scope = f"Whole story · {context.get('story_title', '')}".rstrip(" ·")
        elif kind == "narrative_study":
            basis = "study"
        summary = ({"scope": scope, "basis": basis,
                    "partial": context.get("partial", False), "reference_pixels_attached": False}
                   if context else {"scope": "No workspace context selected", "basis": "none",
                                   "partial": False, "reference_pixels_attached": False})
        choices = self._image_choices(kind, offer, context)
        return {"context": context, "digest": digest, "summary": summary, "image_choices": choices}

    def _image_choices(self, kind, offer, context):
        ids = []
        if kind == "narrative_diagnostic" and offer.get("basis") == "candidate":
            service = self.app.narrative_scene_service
            target = service.repository.revision_read(str(offer.get("story") or ""), str(offer.get("scene") or ""), str(offer.get("target") or ""))
            candidate = target.get("candidates", {}).get(str(offer.get("candidate_id") or ""), {})
            folder = service.repository.folder(str(offer["story"]), str(offer["scene"]), str(offer["target"])).resolve()
            candidate_path = (folder / candidate.get("image", "")).resolve()
            if not candidate_path.is_relative_to(folder):
                raise ValueError("Candidate image path is outside its Narrative target.")
            if candidate.get("image") and candidate_path.is_file():
                ids.append(("candidate", str(offer["candidate_id"]), candidate_path))
        elif kind in {"narrative_scene", "narrative_target"}:
            story, scene, target_id = str(offer.get("story") or ""), str(offer.get("scene") or ""), str(offer.get("target") or "")
            service = self.app.narrative_scene_service
            if kind == "narrative_target" and offer.get("basis", "saved") == "editor":
                parent = service.repository.read(story, scene)
                draft = offer.get("draft") or {}
                if "element_ids" in draft:
                    eligible = set(draft["element_ids"])
                    target = service.repository.read(story, scene, target_id)
                    ids.extend(service.element_asset(element).get("asset_id") for element in service.repository.read(story, scene)["elements"]
                               if element["id"] in eligible and service.element_asset(element))
            elif kind == "narrative_target":
                target = service.repository.read(story, scene, target_id)
                ids.extend(service.element_asset(element).get("asset_id") for element_id in target.get("element_ids", [])
                           for element in service.repository.read(story, scene)["elements"] if element["id"] == element_id and service.element_asset(element))
            else:
                ids.extend(service.element_asset(element).get("asset_id") for element in service.repository.read(story, scene)["elements"] if service.element_asset(element))
        elif kind == "narrative_study":
            ids.extend(self.app.narrative_study_service.get_study(str(offer.get("study_id") or "")).get("supporting_asset_ids", []))
        assets = self.app.entity_library_service
        result, seen = [], set()
        for asset_id in ids:
            if isinstance(asset_id, tuple):
                _kind, candidate_id, path = asset_id
                result.append({"asset_id": f"candidate:{candidate_id}", "label": f"Candidate {candidate_id[:8]}",
                               "checksum": hashlib.sha256(path.read_bytes()).hexdigest()})
                continue
            if not asset_id or asset_id in seen:
                continue
            seen.add(asset_id)
            try:
                asset = assets.get_asset(asset_id)
                path = Path(asset["image_path"]).resolve()
                result.append({"asset_id": asset_id, "label": asset.get("label") or asset.get("file_name") or asset_id,
                               "checksum": asset.get("checksum") or hashlib.sha256(path.read_bytes()).hexdigest()})
            except (KeyError, OSError, ValueError):
                continue
        return result

    def context_image(self, offer, digest, asset_id, checksum):
        current = self.preview(offer)
        if current["digest"] != digest:
            raise ValueError("Workspace context changed. Refresh before attaching an image.")
        choice = next((item for item in current["image_choices"] if item["asset_id"] == asset_id), None)
        if not choice or choice["checksum"] != checksum:
            raise ValueError("This image is no longer available in the selected context.")
        if str(asset_id).startswith("candidate:"):
            candidate_id = str(asset_id).split(":", 1)[1]
            if offer.get("kind") != "narrative_diagnostic" or offer.get("basis") != "candidate" or candidate_id != offer.get("candidate_id"):
                raise ValueError("Candidate image is outside the selected diagnostic context.")
            target = self.app.narrative_scene_service.repository.revision_read(offer["story"], offer["scene"], offer["target"])
            candidate = target.get("candidates", {}).get(candidate_id, {})
            if candidate_id not in target.get("slots", []) or not candidate.get("image"):
                raise ValueError("This candidate image is no longer available.")
            folder = self.app.narrative_scene_service.repository.folder(offer["story"], offer["scene"], offer["target"]).resolve()
            path = (folder / candidate["image"]).resolve()
            if not path.is_relative_to(folder):
                raise ValueError("Candidate image path is outside its Narrative target.")
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError("This candidate image changed. Refresh the context before attaching it.")
            return data, f"Narrative candidate {candidate_id[:8]}"
        asset = self.app.entity_library_service.get_asset(asset_id)
        path = Path(asset["image_path"])
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError("This image changed. Refresh the context before attaching it.")
        return data, choice["label"]
