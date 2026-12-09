"""Bounded, read-only projections for the short Ask conversation."""
from __future__ import annotations

import hashlib
import json


class AskContextService:
    MAX_DRAFT_BYTES = 64 * 1024
    MAX_CONTEXT_BYTES = 16 * 1024

    def __init__(self, app):
        self.app = app

    def preview(self, offer: dict) -> dict:
        if not isinstance(offer, dict) or offer.get("universe_id") != self.app.universe_id:
            raise ValueError("Ask context belongs to another universe.")
        raw = json.dumps(offer, ensure_ascii=False, sort_keys=True).encode()
        if len(raw) > self.MAX_DRAFT_BYTES:
            raise ValueError("Editor snapshot exceeds 64 KiB. Select a smaller source range.")
        kind = offer.get("kind", "none")
        if kind == "none":
            context = {"scope": "No workspace context selected.", "basis": "none"}
        elif kind == "source_document":
            from zet.services.source_editor_service import SourceEditorService
            source = offer.get("source") or {}
            detail = SourceEditorService(self.app, self.app.config_path.resolve().parent).load(source)
            text = str(offer.get("text", "")) if offer.get("basis") == "editor" else detail["text"]
            lines = offer.get("lines")
            if lines:
                start, end = map(int, lines)
                if start < 1 or end < start or end > len(text.splitlines()):
                    raise ValueError("Choose a valid one-based source line range.")
                text = "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines()[start-1:end], start))
            context = {"scope": detail.get("source", {}).get("source_label", detail["path"]),
                       "basis": offer.get("basis", "saved"), "partial": bool(lines), "text": text,
                       "reference_pixels_attached": False}
        elif kind in {"narrative_scene", "narrative_target"}:
            story, scene, target = offer.get("story"), offer.get("scene"), offer.get("target", "")
            service = self.app.narrative_scene_service
            if kind == "narrative_scene":
                detail = service.scene(story, scene)
            else:
                # Read records directly: target() repairs candidate selection and
                # advisories, which are outside this consultation's authority.
                detail = service.repository.read(story, scene, target)
                parent = service.repository.read(story, scene)
                by_id = {item["id"]: item for item in parent["elements"]}
                detail["elements"] = [service.element_detail(by_id[item_id]) for item_id in detail["element_ids"] if item_id in by_id]
                from zet.services.narrative_interview_service import VISUAL_FIELDS
                from zet.services.universe_style_service import universe_style
                inherited = {key: parent[key] for key in VISUAL_FIELDS}
                variant = detail.get("universe_style_variant") or parent.get("universe_style_variant") or "canonical"
                style = universe_style(self.app.config.base_library_path, variant) if detail.get("universe_style_variant") or parent.get("use_universe_style") else None
                if style:
                    inherited["style"] = style["text"]
                detail["inherited_context"] = inherited
                detail["context"] = {key: detail.get("visual_overrides", {}).get(key) or value for key, value in inherited.items()}
                detail["scene_title"] = parent["title"]
                detail["style_source"] = "target override" if detail.get("visual_overrides", {}).get("style") else "universe" if style else "saved scene"
                if detail.get("kind") == "assembly":
                    detail["source_groups"] = [{"title": layer.get("label", ""), "narrative": layer.get("narrative", ""), "role": layer.get("role", "")} for layer in detail.get("layers", []) if layer.get("visible")]
            if offer.get("basis") == "editor" and isinstance(offer.get("draft"), dict):
                allowed = {"title", "narrative", "staging", "physical_context", "framing", "prompt", "setting", "camera", "perspective", "lighting", "style"}
                detail = {**detail, **{key: value for key, value in offer["draft"].items() if key in allowed}}
            fields = ("title", "narrative", "staging", "physical_context", "framing", "context", "inherited_context", "visual_overrides", "style_source", "scene_title", "elements", "prompt")
            context = {"scope": f"Narrative · {detail.get('scene_title') or detail.get('title')}",
                       "basis": offer.get("basis", "saved"), "reference_pixels_attached": False,
                       **{key: detail[key] for key in fields if key in detail}}
        else:
            raise ValueError("Unsupported Ask context scope.")
        encoded = json.dumps(context, ensure_ascii=False, sort_keys=True, default=str)
        if len(encoded.encode()) > self.MAX_CONTEXT_BYTES:
            raise ValueError("Workspace context exceeds 16 KiB. Select a narrower scope.")
        return {"context": context, "digest": hashlib.sha256(encoded.encode()).hexdigest(),
                "summary": {"scope": context["scope"], "basis": context["basis"], "partial": context.get("partial", False),
                            "reference_pixels_attached": False}}
