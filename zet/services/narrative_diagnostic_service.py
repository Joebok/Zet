"""Bounded read-only evidence projections for Narrative prompt diagnostics."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


class NarrativeDiagnosticService:
    VERSION = 1
    SECTIONS = {"prompt", "settings", "bindings", "inputs", "guidance"}

    def __init__(self, app):
        self.app = app
        self.repository = app.narrative_scene_service.repository

    @staticmethod
    def _digest(value):
        raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
        return hashlib.sha256(raw.encode()).hexdigest()

    def preview(self, offer):
        if not isinstance(offer, dict) or offer.get("universe_id") != self.app.universe_id:
            raise ValueError("Narrative diagnostic belongs to another universe.")
        allowed = {"kind", "universe_id", "story", "scene", "target", "basis", "candidate_id", "sections", "draft", "scene_draft"}
        if set(offer) - allowed or offer.get("kind") != "narrative_diagnostic":
            raise ValueError("Narrative diagnostic contains unsupported fields.")
        story, scene, target_id = (str(offer.get(k) or "") for k in ("story", "scene", "target"))
        basis = offer.get("basis", "current")
        if basis not in {"current", "editor", "candidate"}:
            raise ValueError("Choose current inputs, editor snapshot, or a captured candidate.")
        sections = offer.get("sections", ["prompt", "settings", "bindings", "inputs", "guidance"])
        if (not isinstance(sections, list) or not sections or len(sections) != len(set(sections))
                or set(sections) - self.SECTIONS):
            raise ValueError("Choose supported diagnostic sections.")
        if not all((story, scene, target_id)):
            raise ValueError("Choose a Narrative story, scene, and target.")
        parent = self.repository.revision_read(story, scene)
        target = self.repository.revision_read(story, scene, target_id)
        result = {"version": self.VERSION, "kind": "narrative_diagnostic", "basis": basis,
                  "story": story, "scene": scene, "target": target_id,
                  "scope": f"Narrative · {parent.get('title', '')} · {target.get('title', '')}",
                  "sections": sections, "evidence": [], "limitations": []}

        def add(section, origin, label, value):
            if section in sections:
                result["evidence"].append({"id": f"e{len(result['evidence']) + 1}", "section": section,
                                           "origin": origin, "label": label, "value": value})

        if basis == "candidate":
            if set(offer) & {"draft", "scene_draft"}:
                raise ValueError("Captured candidate diagnostics cannot contain editor drafts.")
            cid = str(offer.get("candidate_id") or "")
            if not cid or cid not in target.get("slots", []) or cid not in target.get("candidates", {}):
                raise ValueError("Choose a candidate in this Narrative target.")
            candidate = target["candidates"][cid]
            output_job = target.get("jobs", {}).get(candidate.get("image_production_job_id"), {})
            request = output_job.get("captured_output_request") or output_job.get("render_request") or candidate.get("render_request") or {}
            prompt = request.get("prompt") or candidate.get("prompt") or ""
            add("prompt", "captured_candidate", "Saved render prompt", prompt or None)
            if not prompt:
                result["limitations"].append("Prompt was not retained for this candidate.")
            add("settings", "captured_render_request", "Render settings", request.get("settings") or {
                key: candidate.get(key) for key in ("render_mode", "aspect_ratio", "width", "height", "seed") if candidate.get(key) is not None})
            inputs = request.get("inputs") or []
            add("bindings", "captured_render_request", "Ordered references",
                [{**{key: item.get(key) for key in ("image_index", "label", "role", "asset_id", "sha256") if item.get(key) is not None},
                  "marker": item.get("marker") or f"<image{item.get('image_index', i + 1)}>",
                  "marker_in_prompt": bool(prompt and (item.get("marker") or f"<image{item.get('image_index', i + 1)}>") in prompt)}
                 for i, item in enumerate(inputs)])
            folder = self.repository.folder(story, scene, target_id).resolve()
            availability = []
            for i, item in enumerate(inputs):
                path = Path(item["path"]).resolve() if item.get("path") else None
                available = bool(path and path.is_relative_to(folder) and path.is_file())
                availability.append({"label": item.get("label", item.get("role", f"Input {i + 1}")),
                                     "available": available, "sha256": item.get("sha256", "")})
            add("inputs", "captured_render_request", "Captured input availability", availability)
            provenance = candidate.get("prompt_provenance") or {}
            fragments = provenance.get("prompt_fragments") or {}
            if fragments.get("prompt_sha256") == self._digest_text(prompt):
                add("prompt", "captured_prompt_assembly", "Prompt section attribution", fragments.get("fragments", []))
            elif fragments:
                result["limitations"].append("Prompt text differs from the captured section map; exact section attribution is unavailable.")
            add("guidance", "captured_prompt_provenance", "Prompt provenance", {
                key: provenance.get(key) for key in ("model", "provider", "job_id", "edited", "assembly_mode") if key in provenance})
            add("inputs", "successful_output", "Visible image production", output_job.get("output_provenance") or {
                "version": 0, "operation": "legacy_or_unrecorded", "availability": "Output provenance was not retained for this image."})
            if not output_job.get("output_provenance"):
                result["limitations"].append("Successful output identity was not recorded for this candidate.")
            if not request:
                result["limitations"].append("This candidate predates a complete captured render request.")
            if candidate.get("source_change_fyi"):
                result["limitations"].append("A saved source difference was previously observed; it does not affect candidate eligibility.")
            result["candidate_id"] = cid
        else:
            author = self.app.narrative_scene_service
            scene_draft, draft = offer.get("scene_draft") or {}, offer.get("draft") or {}
            from zet.services.narrative_scene_service import SCENE_FIELDS, TARGET_FIELDS, VISUAL_FIELDS
            target_fields = set(TARGET_FIELDS) | {*(f"override_{key}" for key in VISUAL_FIELDS), *VISUAL_FIELDS}
            if set(scene_draft) - set(SCENE_FIELDS) or set(draft) - target_fields:
                raise ValueError("Narrative diagnostic editor snapshot contains unsupported fields.")
            current_scene = {**parent, **(scene_draft if basis == "editor" else {})}
            current_target = {**target, **(draft if basis == "editor" else {})}
            if basis == "editor":
                overrides = dict(target.get("visual_overrides", {}))
                for key in VISUAL_FIELDS:
                    if key in draft:
                        overrides[key] = draft[key]
                    if f"override_{key}" in draft:
                        overrides[key] = draft[f"override_{key}"]
                current_target["visual_overrides"] = overrides
            inherited, effective, style_source, style = author._effective_ask_visuals(current_scene, current_target)
            elements_by_id = {item["id"]: item for item in parent.get("elements", [])}
            context = {"prompt": current_target.get("prompt", ""), "context": effective,
                       "inherited_context": inherited, "visual_overrides": current_target.get("visual_overrides", {}),
                       "style_source": style_source, "framing": current_target.get("framing", ""),
                       "aspect_ratio": current_target.get("aspect_ratio", ""),
                       "assembly_mode": current_target.get("assembly_mode", ""),
                       "use_transparent_background": current_target.get("use_transparent_background", False),
                       "elements": [elements_by_id[eid] for eid in current_target.get("element_ids", []) if eid in elements_by_id]}
            prompt = context.get("prompt") or target.get("prompt") or ""
            add("prompt", "saved_prompt", "Current saved prompt", prompt or None)
            add("settings", "effective_authoring", "Effective authoring inputs", {
                key: context.get(key) for key in ("context", "inherited_context", "visual_overrides", "style_source", "framing", "aspect_ratio", "assembly_mode", "use_transparent_background") if key in context})
            elements = context.get("elements", [])
            add("bindings", "current_authoring", "Current ordered bindings", [
                {key: element.get(key) for key in ("id", "name", "kind", "reference_key", "reference_role", "asset_id", "reference") if key in element}
                for element in elements])
            result["limitations"].append("Current bindings and settings do not establish which wording caused a saved prompt or image.")
            result["limitations"].append("Model-written prose has no fragment-level causal attribution.")
            if not prompt:
                result["limitations"].append("No saved prompt is available.")
            add("inputs", "current_authoring", "Reference pixels", "Not attached")
        encoded = json.dumps(result, ensure_ascii=False, sort_keys=True, default=str)
        if len(encoded.encode()) > 14 * 1024:
            raise ValueError("Diagnostic exceeds the Ask context limit. Select fewer sections.")
        result["digest"] = self._digest(result)
        return result

    @staticmethod
    def _digest_text(value):
        return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()
