"""Explicit, candidate-backed Character.md proposals for Asset Containers."""
from __future__ import annotations

import difflib
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
from uuid import uuid4

from zet.services.atomic_file_service import write_json_atomic
from zet.services.character_asset_container_service import CharacterAssetContainerService
from zet.services.local_template_revision_service import LocalTemplateRevisionService, template_diff_rows
from zet.services.template_source_service import template_sources
from zet.services.workflow_storage import file_lock


class CharacterContainerTemplateError(ValueError):
    pass


class CharacterContainerTemplateService:
    PIPELINES = {"body-reference", "head-image-edit", "character-assembly", "costume-dressing"}
    HEAD_EDIT_LINE_REVIEW_VERSION = 3

    def __init__(self, app, project_root: str | Path):
        self.app = app
        self.project_root = Path(project_root).resolve()
        self.containers = CharacterAssetContainerService(app)

    @staticmethod
    def _hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _proposal_path(self, scope: dict, proposal_id: str) -> Path:
        if len(proposal_id) != 32 or any(char not in "0123456789abcdef" for char in proposal_id):
            raise CharacterContainerTemplateError("Invalid template proposal identity.")
        root = self.containers._path(scope).parent / "template-proposals"
        return root / f"{proposal_id}.json"

    def _read(self, scope: dict, proposal_id: str) -> dict:
        path = self._proposal_path(scope, proposal_id)
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CharacterContainerTemplateError("Template proposal is unavailable.") from exc
        if value.get("scope") != scope or value.get("proposal_id") != proposal_id:
            raise CharacterContainerTemplateError("Template proposal belongs to another Asset Container.")
        return value

    @staticmethod
    def _public(record: dict) -> dict:
        public = {key: value for key, value in record.items()
                  if key not in {"master_text", "proposed_text", "sources", "answer", "design_references"}}
        if record.get("design_references"):
            public["design_references"] = [
                {key: item[key] for key in ("id", "filename", "caption")}
                for item in record["design_references"]
            ]
        if record.get("schema_version") == 2:
            public["sources"] = [{k: v for k, v in source.items() if k not in {"text", "write_path"}}
                                 for source in record["sources"]]
            status = record.get("status")
            promotion = record.get("promotion") or {}
            if status == "ACCEPTED":
                outcome = "saved" if promotion.get("status") == "COMPLETE" and promotion.get("source_ids") else "no_changes"
            elif promotion.get("status") in {"FAILED", "APPLYING"}:
                outcome = "save_incomplete"
            elif status == "FAILED":
                outcome = "failed"
            elif status == "REVIEW_READY":
                if record.get("findings"):
                    outcome = "review"
                elif record.get("rejected_findings") or record.get("direction", "").strip():
                    outcome = "unusable"
                else:
                    outcome = "no_changes"
            else:
                outcome = "pending"
            messages = {
                "saved": "Selected corrections were saved.",
                "save_incomplete": "The save did not finish. Some corrections may already be saved. Reload the review before retrying.",
                "review": "Corrections are ready to review. No changes saved yet.",
                "unusable": "No usable corrections were produced. No changes saved.",
                "no_changes": "No corrections suggested. No changes saved.",
                "failed": "Template analysis failed. No changes saved.",
                "pending": "Review in progress.",
            }
            public["outcome"] = outcome
            public["summary"] = messages[outcome]
            return public
        public["diff_rows"] = template_diff_rows(record["master_text"], record["proposed_text"])
        public["diff"] = "".join(difflib.unified_diff(
            record["master_text"].splitlines(True), record["proposed_text"].splitlines(True),
            fromfile="Character.md (current master)", tofile="Character.md (proposal)"))
        return public

    def _sources(self, scope: dict) -> list[dict]:
        character = self.containers.governing_template(scope["character"], scope["phase"],
                                                        scope["pipeline"], scope["costume"], outerwear=scope.get("outerwear", ""))
        paths = [character]
        if scope["pipeline"] == "costume-dressing":
            costume = next(item for item in self.app.costume_service.list_costumes(
                scope["character"], scope["phase"]) if item.slug == scope["costume"])
            if scope.get("outerwear"):
                layer = next(item for item in self.app.costume_service.list_costumes(
                    scope["character"], scope["phase"]) if item.slug == scope["outerwear"])
                paths.append(Path(layer.path).resolve())
            else:
                paths.append(Path(costume.path).resolve())
        root = Path(self.app.config.base_character_path).resolve()
        if any(not path.is_relative_to(root) or not path.is_file() for path in paths):
            raise CharacterContainerTemplateError("A governing template is unavailable in this universe.")
        return [{"source_id": path.name, "source_path": str(path), "kind":
                 "character" if path.name == "Character.md" else "costume",
                 "text": path.read_text(encoding="utf-8"),
                 "sha256": self._hash(path.read_bytes())} for path in paths]

    @staticmethod
    def _finding_views(values: object, scope: dict) -> list[str]:
        from zet.services.view_conditioning_service import VIEW_ORDER, ViewConditioningError, _expand
        if not isinstance(values, list) or not values or any(not isinstance(value, str) for value in values):
            raise ValueError("views must be a nonempty list of view names.")
        result = set()
        expected_domain = "head" if scope["pipeline"].startswith("head-image") else "body"
        for value in values:
            if value in VIEW_ORDER:
                result.add(value)
                continue
            try:
                domain, expanded = _expand(value, path="<review>", section="views", line=1)
            except ViewConditioningError as exc:
                raise ValueError(f"Unknown affected view {value!r}.") from exc
            if domain and domain != expected_domain:
                raise ValueError(f"Affected view {value!r} belongs to the {domain} domain.")
            result.update(expanded)
        return [view for view in VIEW_ORDER if view in result]

    @classmethod
    def _review_findings(cls, answer: dict, record: dict) -> tuple[list[dict], list[dict]]:
        sources = {source["source_id"]: source for source in record["sources"]}
        accepted, rejected = [], []
        line_version = record.get("line_review_version", 0)
        line_findings = line_version in {1, 2, cls.HEAD_EDIT_LINE_REVIEW_VERSION}
        seen_line_ids = set()
        for index, finding in enumerate(answer["findings"], 1):
            source_id = finding.get("source_id") if isinstance(finding, dict) else None
            reasons = []
            source = sources.get(source_id) if isinstance(source_id, str) else None
            if not source or source_id not in record["source_ids"]:
                reasons.append("Source is not selected for this review.")
            line_id = finding.get("line_id") if isinstance(finding, dict) else None
            before = finding.get("before") if isinstance(finding, dict) else None
            after = finding.get("after") if isinstance(finding, dict) else None
            rationale = finding.get("rationale") if isinstance(finding, dict) else None
            if line_findings:
                candidates = cls._head_edit_line_candidates(source, record["pipeline"]) if source else []
                if line_version == 1:
                    candidates = [{**item, "line_id": f"L{index:02d}"} for index, item in enumerate(
                        (item for item in candidates if source["text"].count(item["text"]) == 1), 1)]
                candidate = next((item for item in candidates
                                  if item["line_id"] == line_id), None) if source else None
                duplicate_key = (line_id, str(finding.get("after", ""))) if line_version == 3 else line_id
                if candidate is None or duplicate_key in seen_line_ids:
                    reasons.append("Correction must name a unique editable line ID.")
                else:
                    seen_line_ids.add(duplicate_key)
                    before = candidate["text"]
                    if candidate["section"] != finding.get("section"):
                        reasons.append("Correction section does not match its line ID.")
            if not isinstance(before, str) or not before or not isinstance(after, str) or before == after or not isinstance(rationale, str):
                reasons.append("Correction needs distinct nonempty before/after text and a rationale.")
            elif source and not line_findings:
                if source["text"].count(before) != 1:
                    reasons.append("Before text must match exactly one location in the selected source.")
                else:
                    replacement = source["text"].replace(before, after, 1)
                    try:
                        cls._validate_inline_view_tags(after)
                        from Scripts.Compile_Character_Template import parse_template_sections_with_sources
                        from zet.services.view_conditioning_service import condition_sections, ViewContext, VIEW_ORDER
                        sections, metadata = parse_template_sections_with_sources(replacement, source["source_path"])
                        for view in (None, *VIEW_ORDER):
                            condition_sections(sections, metadata, ViewContext(view, view))
                        LocalTemplateRevisionService._validate_text(source["text"], replacement)
                        LocalTemplateRevisionService._validate_owned(record["pipeline"], source, source["text"], replacement)
                    except ValueError as exc:
                        reasons.append(str(exc))
            raw_views = finding.get("views") if isinstance(finding, dict) else None
            try:
                views = cls._finding_views(raw_views, record["scope"])
            except ValueError as exc:
                views = []
                reasons.append(str(exc))
            if reasons:
                rejected.append({"number": index, "source_id": str(source_id or "")[:100],
                                 "reported_views": [str(item)[:80] for item in raw_views[:16]] if isinstance(raw_views, list) else [],
                                 "before": before[:20000] if isinstance(before, str) else "",
                                 "after": after[:20000] if isinstance(after, str) else "",
                                 "reasons": [reason[:300] for reason in reasons]})
            else:
                accepted.append({**finding, "before": before, "id": str(index), "views": views})
                if re.findall(r"\[[^]\n]+\]", before) != re.findall(r"\[[^]\n]+\]", after):
                    accepted[-1]["review_note"] = "View applicability changed. Review the affected views and compiled previews."
                if str(finding.get("section", "")).endswith("REVIEW_CRITERIA"):
                    accepted[-1]["effect"] = "review_criteria"
                else:
                    accepted[-1]["effect"] = "render_prompt"
        return accepted, rejected

    @staticmethod
    def _head_edit_line_candidates(source: dict, pipeline: str = "head-image-edit") -> list[dict]:
        from Scripts.Compile_Character_Template import parse_template_sections_with_sources
        sections, metadata = parse_template_sections_with_sources(source["text"], source["source_path"])
        candidates = []
        offsets = []
        offset = 0
        for value in source["text"].splitlines(keepends=True):
            offsets.append(offset)
            offset += len(value)
        for section, body in sections.items():
            editable = (section.startswith("HEAD_EDIT_") and section not in {"HEAD_EDIT_HAIR_ENDPOINT", "HEAD_EDIT_LONG_HAIR_CROP"} if pipeline == "head-image-edit" else
                section in {"BODY_DESCRIPTION_FACTS", "BODY_DESCRIPTION_VIEW_OVERRIDES"})
            if not editable:
                continue
            line_number = metadata[section]["start_line"]
            for line in body.splitlines():
                if line.strip():
                    source_line = line_number
                    candidates.append({"line_id": f"L{len(candidates) + 1:03d}",
                                       "section": section, "text": line,
                                       "start": offsets[source_line - 1],
                                       "line_number": source_line})
                line_number += 1
        if pipeline == "head-image-edit" and source["source_id"] == "Character.md":
            from zet.services.character_template_layout_service import (
                HEAD_EDIT_LONG_HAIR_CROP, head_edit_long_hair_crop_span,
            )

            span = head_edit_long_hair_crop_span(source["text"])
            if span is not None:
                candidates.append({
                    "line_id": "LONG_HAIR_CROP", "section": HEAD_EDIT_LONG_HAIR_CROP,
                    "text": span[0], "start": span.start(),
                    "line_number": source["text"].count("\n", 0, span.start()) + 1,
                })
        return candidates

    @staticmethod
    def _prepare_line_replacement(candidate, replacement, section):
        from zet.services.view_conditioning_service import _TAG, _expand
        if section is not None and section != candidate["section"]:
            raise ValueError("Correction section does not match its line ID.")
        if candidate["line_id"] == "LONG_HAIR_CROP":
            from zet.services.character_template_layout_service import head_edit_long_hair_crop_replacement

            if not isinstance(replacement, str):
                raise ValueError("Return yes or an empty string for the crop setting.")
            return head_edit_long_hair_crop_replacement(candidate["text"], replacement)
        prefix = re.match(r"^(\s*[-*+]\s+)", candidate["text"])
        if not prefix:
            raise ValueError("Only prose bullets may be replaced; compiler controls are protected.")
        if not isinstance(replacement, str) or not replacement.strip() or len(replacement) > 20000:
            raise ValueError("Replacement must contain nonempty bullets of at most 20,000 characters.")
        lines = replacement.splitlines()
        if len(lines) > 16:
            raise ValueError("Use at most sixteen replacement bullets per source line.")
        # Some responses place the view annotation immediately before the bullet.
        # Move only that annotation, keeping the original bullet prefix and prose.
        misplaced_tag = re.compile(r"^(\s*)(\[[^]\n]+\])[ \t]+([-*+][ \t]+)(.+)$")
        for index, line in enumerate(lines):
            match = misplaced_tag.fullmatch(line)
            if match and match[1] + match[3] == prefix[1]:
                _expand(match[2][1:-1], path="<review>", section=candidate["section"], line=index + 1)
                lines[index] = f"{prefix[1]}{match[2]} {match[4]}"
        replacement = "\n".join(lines)
        if replacement == candidate["text"]:
            raise ValueError("Replacement is unchanged; no correction is needed.")
        if re.findall(r"<!--.*?-->", replacement) != re.findall(r"<!--.*?-->", candidate["text"]):
            raise ValueError("Preserve existing compiler annotations without adding or duplicating controls.")
        for line in lines:
            if not line.startswith(prefix[1]) or not line[len(prefix[1]):].strip():
                raise ValueError("Each replacement line must preserve the source bullet prefix.")
            clean = re.sub(r"<!--.*?-->", "", line)
            if "ZET:" in clean or "<!--" in clean:
                raise ValueError("Replacement bullets cannot add compiler controls or markers.")
            tag = _TAG.match(clean)
            body = tag[3] if tag else clean[len(prefix[1]):]
            CharacterContainerTemplateService._validate_inline_view_tags(body)
        return replacement

    @staticmethod
    def _validate_inline_view_tags(text):
        from zet.services.view_conditioning_service import _TAG, _expand
        for line in text.splitlines():
            tag = _TAG.match(line)
            body = tag[3] if tag else line
            for expression in re.findall(r"\[([^]\n]+)\]", body):
                try:
                    _expand(expression, path="<review>", section="replacement", line=1)
                except ValueError:
                    continue
                raise ValueError("Use separate tagged bullets for different view scopes; inline view tags do not control visibility.")

    @classmethod
    def _head_edit_line_finding(cls, answer: dict, record: dict, prompts: list[dict]) -> dict:
        source = next((item for item in record["sources"]
                       if item["source_id"] == "Character.md" and item["source_id"] in record["source_ids"]), None)
        if source is None:
            raise ValueError("Head-Image Edit text review requires the selected Character.md source.")
        edits = answer.get("edits")
        if not isinstance(edits, list):
            raise ValueError("Head-Image Edit review must return a list of line edits.")
        if not edits:
            return {"summary": answer.get("summary", ""), "findings": []}
        candidate_lines = cls._head_edit_line_candidates(source, record["pipeline"])
        if record.get("line_review_version") == 1:
            candidate_lines = [{**item, "line_id": f"L{index:02d}"} for index, item in enumerate(
                (item for item in candidate_lines if source["text"].count(item["text"]) == 1), 1)]
        candidates = {item["line_id"]: item for item in candidate_lines}
        replacements = []
        rejected = []
        seen = set()
        for index, edit in enumerate(edits, 1):
            if not isinstance(edit, dict) or edit.get("line_id") not in candidates:
                rejected.append({"number": index, "source_id": source["source_id"],
                    "reasons": ["Template review returned an unknown line ID."]})
                continue
            candidate = candidates[edit["line_id"]]
            replacement = edit.get("replacement")
            try:
                replacement = cls._prepare_line_replacement(candidate, replacement, edit.get("section"))
            except ValueError as exc:
                rejected.append({"number": index, "source_id": source["source_id"],
                    "line_id": candidate["line_id"], "before": candidate["text"],
                    "after": replacement[:20000] if isinstance(replacement, str) else "",
                    "reasons": [str(exc)]})
                continue
            duplicate_key = (edit["line_id"], replacement)
            if duplicate_key in seen:
                continue
            seen.add(duplicate_key)
            replacements.append((index, candidate, replacement))
        from zet.services.character_container_text_preview_service import CharacterContainerTextPreviewService
        previewer = CharacterContainerTextPreviewService(record["app"], record["project_root"])
        before_by_view = {item["view"]: (item["prompt"], item.get("review_criteria", ""))
                          for item in prompts}
        findings = []
        for index, candidate, replacement in replacements:
            try:
                start = candidate["start"]
                edited = source["text"][:start] + replacement + source["text"][start + len(candidate["text"]):]
                LocalTemplateRevisionService._validate_text(source["text"], edited)
                LocalTemplateRevisionService._validate_owned(record["pipeline"], source, source["text"], edited)
                updated = previewer.compile(record["scope"], Path(record["preview_directory"]) / "edited" / candidate["line_id"],
                                            [dict(source, text=edited)])
                views = [item["view"] for item in updated if before_by_view.get(item["view"]) !=
                         (item["prompt"], item.get("review_criteria", ""))]
                if not views:
                    raise ValueError("Replacement does not change a compiled prompt.")
                findings.append({"source_id": source["source_id"], "line_id": candidate["line_id"],
             "section": candidate["section"], "before": candidate["text"], "after": replacement,
             "rationale": "Focused line update for the requested template improvement.",
             "views": views,
             "effect": "review_criteria" if candidate["section"].endswith("REVIEW_CRITERIA") else "render_prompt"})
            except (OSError, ValueError) as exc:
                rejected.append({"number": index, "source_id": source["source_id"], "reported_views": [],
                    "line_id": candidate["line_id"], "before": candidate["text"], "after": replacement,
                    "reasons": [str(exc)[:300]]})
        alternatives = {}
        for finding in findings:
            alternatives.setdefault(finding["line_id"], []).append(finding)
        for line_id, options in alternatives.items():
            if len(options) > 1:
                for index, finding in enumerate(options, 1):
                    finding["alternative_group"] = line_id
                    finding["alternative_label"] = f"Alternative {index} of {len(options)}"
        return {"summary": answer.get("summary", ""), "findings": findings, "rejected_findings": rejected}

    def _design_references(self, scope, payload):
        return []

    def start_review(self, character: str, phase: str, pipeline: str, costume: str,
                     payload: dict, *, outerwear: str = "") -> dict:
        container = self.containers.detail(character, phase, pipeline, costume, outerwear=outerwear)
        scope = container["scope"]
        mode = payload.get("mode", "text")
        direction = payload.get("direction", "")
        if mode not in {"text", "candidate"} or not isinstance(direction, str) or len(direction) > 20000:
            raise CharacterContainerTemplateError("Choose text or candidate analysis and a valid direction.")
        if payload.get("expected_revision") != container["revision"]:
            raise CharacterContainerTemplateError("The container changed. Refresh before analyzing templates.")
        sources = self._sources(scope)
        selected = payload.get("source_ids", [source["source_id"] for source in sources])
        if (not isinstance(selected, list) or not selected or len(set(selected)) != len(selected)
                or set(selected) - {source["source_id"] for source in sources}):
            raise CharacterContainerTemplateError("Choose governing templates in this container.")
        candidate = None
        evidence_path = ""
        view = str(payload.get("view") or "")
        candidate_id = str(payload.get("candidate_id") or "")
        if mode == "candidate":
            board = container["boards"].get(view) or {}
            candidate = (board.get("candidates") or {}).get(candidate_id)
            if (not candidate or candidate_id not in board.get("slots", [])
                    or candidate.get("status") != "COMPLETE"):
                raise CharacterContainerTemplateError("Choose a finished candidate from this container.")
            evidence = Path(str(candidate.get("image_path") or "")).resolve()
            if not evidence.is_relative_to(self.containers._path(scope).parent) or not evidence.is_file():
                raise CharacterContainerTemplateError("The candidate image is unavailable.")
            request = candidate.get("render_request") or {}
            if (request.get("universe_id") != scope["universe_id"]
                    or request.get("target_id") != f"{container['container_id']}:{view}"
                    or request.get("candidate_id") != candidate_id):
                raise CharacterContainerTemplateError("Candidate production evidence does not match this view.")
            from zet.services.render_slot_service import verify_input
            verify_input({"references": request.get("inputs", [])})
        elif view or candidate_id:
            raise CharacterContainerTemplateError("Text analysis does not use candidate evidence.")
        design_references = self._design_references(scope, payload)
        from zet.services.llm_role_service import resolve_role_model
        model = str(resolve_role_model(self.app.config, "character_template_line_review",
                                       str(payload.get("model") or "")))
        if design_references:
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            catalog = AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config)
            catalog.validate(model, required=["vision"])
        proposal_id = uuid4().hex
        directory = self._proposal_path(scope, proposal_id).parent / proposal_id
        directory.mkdir(parents=True, exist_ok=False)
        frozen_references = []
        try:
            if candidate:
                evidence_copy = directory / f"evidence{evidence.suffix.lower()}"
                shutil.copy2(evidence, evidence_copy)
                evidence_path = str(evidence_copy)
            for index, item in enumerate(design_references, 1):
                filename = f"design-{index}{item['suffix']}"
                snapshot = directory / filename
                shutil.copy2(item["source"], snapshot)
                if self._hash(snapshot.read_bytes()) != item["sha256"]:
                    raise CharacterContainerTemplateError("A saved design reference changed. Replace it before analyzing.")
                frozen_references.append({**{key: item[key] for key in ("id", "filename", "caption", "sha256")},
                                          "snapshot": filename})
        except (OSError, ValueError):
            shutil.rmtree(directory, ignore_errors=True)
            raise
        line_review = (mode == "text" and pipeline in {"head-image-edit", "body-reference"} and bool(direction.strip())
                       and not model.startswith("codex:"))
        record = {"schema_version": 2, "proposal_id": proposal_id, "container_id": container["container_id"],
                  "scope": scope, "pipeline": pipeline, "mode": mode, "direction": direction,
                  "model": model, "source_ids": selected, "sources": sources,
                  "line_review_version": (self.HEAD_EDIT_LINE_REVIEW_VERSION if line_review else
                      self.HEAD_EDIT_LINE_REVIEW_VERSION if mode == "text" and pipeline == "head-image-edit"
                      and bool(direction.strip()) and model.startswith("codex:") else 0),
                  "view": view, "candidate_id": candidate_id, "candidate_request": candidate.get("render_request") if candidate else None,
                  "render_mode": candidate.get("render_mode", "draft") if candidate else "draft",
                  "evidence_path": evidence_path,
                  "evidence_sha256": self._hash(Path(evidence_path).read_bytes()) if evidence_path else "",
                  "status": "PROPOSING", "findings": [], "selected_ids": [], "created_at": datetime.now().astimezone().isoformat()}
        if frozen_references:
            record["design_references"] = frozen_references
        write_json_atomic(self._proposal_path(scope, proposal_id), record)
        from zet.services.ai_workflow_service import AIWorkflowService
        AIWorkflowService(self.app).submit(self._review_job, [scope, proposal_id], service="container_template_revision",
            key="container_template_" + proposal_id, owner={"container_id": container["container_id"], "proposal_id": proposal_id})
        return self._public(record)

    def _prepare_review_inputs(self, scope, proposal_id, record):
        path = self._proposal_path(scope, proposal_id)
        if record["mode"] == "text":
            from zet.services.character_container_text_preview_service import CharacterContainerTextPreviewService
            preview = CharacterContainerTextPreviewService(self.app, self.project_root)
            return preview.compile(scope, path.parent / proposal_id / "current", record["sources"]), []
        request = record["candidate_request"]
        prompts = [{"view": record["view"], "prompt": request.get("prompt", ""),
                    "reference_inputs": request.get("inputs", [])}]
        return prompts, [Path(record["evidence_path"])]

    def _review_job(self, scope: dict, proposal_id: str) -> None:
        path = self._proposal_path(scope, proposal_id)
        record = self._read(scope, proposal_id)
        if record["status"] != "PROPOSING":
            return
        stage = "compile prompts"
        try:
            from zet.services.llm_role_service import resolve_role_model
            prompts, images = self._prepare_review_inputs(scope, proposal_id, record)
            design_references = record.get("design_references", [])
            design_context = []
            if design_references:
                stage = "verify design evidence"
                if images and self._hash(images[0].read_bytes()) != record["evidence_sha256"]:
                    raise CharacterContainerTemplateError("The captured fit candidate changed. Analyze again.")
                snapshot_root = (path.parent / proposal_id).resolve()
                if snapshot_root.parent != path.parent.resolve():
                    raise CharacterContainerTemplateError("The design reference snapshot directory is invalid.")
                for index, item in enumerate(design_references, 1):
                    image = (snapshot_root / item["snapshot"]).resolve()
                    if (image.parent != snapshot_root or not image.is_file()
                            or self._hash(image.read_bytes()) != item["sha256"]):
                        raise CharacterContainerTemplateError("A captured design reference is missing or changed. Analyze again.")
                    images.append(image)
                    design_context.append({"reference": index, "attachment": len(images), "caption": item["caption"]})
            line_review = record.get("line_review_version") in {1, 2, self.HEAD_EDIT_LINE_REVIEW_VERSION}
            layered_dressing = scope["pipeline"] == "costume-dressing" and bool(scope.get("outerwear"))
            source_labels = {f"Source {index}": source_id
                             for index, source_id in enumerate(record["source_ids"], 1)}
            prompt_views = [{"view": item.get("view", ""),
                             "prompt": item.get("prompt", ""),
                             "reference_roles": [{"role": str(ref.get("role", "")).replace("_", " "),
                                                  "view": ref.get("view", ""),
                                                  **({"tag": ref["tag"]} if layered_dressing and ref.get("tag") else {})}
                                                 for ref in item.get("reference_inputs", [])
                                                 if isinstance(ref, dict)]}
                            for item in prompts]
            schema = ({"type": "object", "properties": {"summary": {"type": "string"},
                "edits": {"type": "array", "maxItems": 12, "items": {"type": "object", "properties": {
                    "line_id": {"type": "string"}, "section": {"type": "string"},
                    "replacement": {"type": "string"}},
                    "required": (["line_id", "replacement"] if record.get("line_review_version") == 1
                                 else ["line_id", "section", "replacement"]),
                    "additionalProperties": False}}},
                "required": ["summary", "edits"], "additionalProperties": False} if line_review else
                {"type": "object", "properties": {"summary": {"type": "string"},
                "findings": {"type": "array", "items": {"type": "object", "properties": {
                    "source_label": {"type": "string", "enum": list(source_labels)}, "before": {"type": "string"},
                    "after": {"type": "string"}, "rationale": {"type": "string"},
                    "views": {"type": "array", "items": {"type": "string", "enum": scope["views"]}}},
                    "required": ["source_label", "before", "after", "rationale", "views"],
                    "additionalProperties": False}}}, "required": ["summary", "findings"],
                    "additionalProperties": False})
            if line_review:
                source = next(item for item in record["sources"] if item["source_id"] == "Character.md")
                lines = self._head_edit_line_candidates(source, scope["pipeline"])
                if record.get("line_review_version") == 1:
                    lines = [{**item, "line_id": f"L{index:02d}"} for index, item in enumerate(
                        (item for item in lines if source["text"].count(item["text"]) == 1), 1)]
                if record.get("line_review_version") == 3:
                    crop_line = next((line for line in lines if line["line_id"] == "LONG_HAIR_CROP"), None)
                    lines = [line for line in lines if re.match(r"^\s*[-*+]\s+", line["text"])]
                    if scope["pipeline"] == "head-image-edit":
                        from zet.services.character_template_layout_service import HEAD_EDIT_DESCRIPTION_KEYS
                        present = {line["section"] for line in lines}
                        sections = tuple(name for name in HEAD_EDIT_DESCRIPTION_KEYS + ("HEAD_EDIT_PRESERVE",)
                                         if name in present)
                    else:
                        sections = ("BODY_DESCRIPTION_FACTS", "BODY_DESCRIPTION_VIEW_OVERRIDES")
                    section_requests = [(section, [line for line in lines if line["section"] == section])
                        for section in sections]
                    section_requests = [(section, section_lines) for section, section_lines in section_requests if section_lines]
                    if crop_line:
                        if section_requests:
                            section_requests[0][1].append(crop_line)
                        else:
                            section_requests.append((crop_line["section"], [crop_line]))
                    prompt = ""
                else:
                    section_requests = []
                    prompt = ("Return one JSON object with summary and edits. Return up to twelve independent edits using listed line IDs, their section names, and complete replacement lines. "
                        "Preserve Markdown bullet structure. View tags may change to implement the direction; use separate tagged bullets for different scopes. Return an empty edits array when no edit is warranted. "
                        + ("Use one edit per changed line. Keep age, face shape and eye color when the direction asks to preserve them. "
                           if record.get("line_review_version") == 2 else "")
                        + f"Direction: {record['direction']}\nEditable HEAD_EDIT lines: {json.dumps(lines, ensure_ascii=False)}\nCompiled prompts: {prompts}")
            else:
                direction = record["direction"]
                if layered_dressing and record["mode"] == "text" and not direction.strip():
                    direction = ("Check the compiled views against the authored Outerwear template for placement, "
                                 "equipment visibility and design-reference bindings. Suggest corrections when the "
                                 "source text explains the mismatch.")
                prompt = ("Suggest focused, independent exact-text corrections to selected governing templates. "
                "Return no findings when no justified edit exists. Preserve identity, markers, placeholders, "
                "valid view annotations and reference order. View applicability may change when justified by the direction; use separate tagged bullets for different scopes. Do not edit unselected sources. "
                + f"View tag syntax: {_view_tag_guidance()}\n"
                + "Write the summary as one sentence and keep each finding rationale brief. "
                "Use the shortest exact before excerpt that matches once in its source, adding enough surrounding "
                "text to disambiguate repeated wording. Keep each after replacement focused on the correction, "
                "update every conflicting editable occurrence relevant to the request, and group views that share "
                "the same edit. Omit unchanged text and full-section rewrites. "
                "Report affected views using only these "
                f"full names: {', '.join(scope['views'])}; do not put domain prefixes or group expressions in the views array. "
                + ("Use the editable sources and compiled prompts as evidence. No baseline image is supplied. "
                   if record["mode"] == "text" else "Use the attached candidate image as additional evidence. ")
                + ("For Head Image Edit, change only text inside HEAD_EDIT_* sections of Character.md. "
                   "Other Character.md sections are read-only context. "
                   if scope["pipeline"] == "head-image-edit" else "") + "\n"
                + ("Layered Dressing adds garments from Outerwear and equipment from Equipment, Jewelry, and Props. "
                   "Keep attached items on their authored anatomical side. Use a fixed spatial annotation with "
                   "a view tag or role default for an attached item, and asymmetry for side-dependent shape. "
                   "Check for untranslated anatomical sides and prose that contradicts its view tag. "
                   "Reference tags bind in the views where their source lines apply. Check them against each "
                   "compiled view and its reference tags. Keep intentional occlusion and report only source edits.\n"
                   if layered_dressing else "")
                + f"Task: {scope['pipeline'].replace('-', ' ').title()}; mode: {record['mode']}; direction: {direction}\n"
                f"Editable sources: {list(source_labels)}\n"
                f"Sources: {[(label, next(s['text'] for s in record['sources'] if s['source_id'] == source_id)) for label, source_id in source_labels.items()]}\n"
                f"Compiled prompts: {prompt_views}")
            if design_context:
                prompt += (
                    "\nCostume design evidence: " + json.dumps(design_context, ensure_ascii=False) + "\n"
                    + ("Attachment 1 is the finished fit candidate and shows the actual result. "
                       if record["mode"] == "candidate" else "No finished fit candidate is attached. ")
                    + "Numbered design references show intended garments. Use each caption to identify relevant details. "
                    "Explicit improvement direction resolves conflicts. Report uncertain or occluded details without guessing. "
                    "For each edit, cite the supporting reference number or visible candidate discrepancy in the rationale. "
                    "Distinguish a clear target missed by the render from wording that needs correction. "
                    "In layered fits, revise only the supplied outerwear source for changes supported by its evidence."
                )
            role_key = "character_template_line_review" if line_review else "character_prompt_review"
            model = str(resolve_role_model(self.app.config, role_key, record["model"]))
            stage = "model response"
            request_options = ({"num_predict": 1536} if line_review and not model.startswith("codex:") else
                {"num_predict": 12288} if scope["pipeline"] == "head-image-edit" and not model.startswith("codex:") else None)
            if line_review and record.get("line_review_version") == 3:
                collected_edits, runtimes, summaries, section_errors = [], [], [], []
                for section, section_lines in section_requests:
                    crop_guidance = ""
                    if any(line["line_id"] == "LONG_HAIR_CROP" for line in section_lines):
                        from zet.services.character_template_layout_service import LONG_HAIR_CROP_AUTHORING

                        crop_guidance = (LONG_HAIR_CROP_AUTHORING + " For line ID LONG_HAIR_CROP, "
                                         "return section HEAD_EDIT_LONG_HAIR_CROP and replacement yes or the empty string. "
                                         "Zet preserves or adds the markers. Omit the edit if the setting should stay as it is.\n")
                    section_prompt = ("Return one JSON object with a brief summary and edits. Use only listed line IDs. "
                        "Return complete replacement bullets, preserving bullet prefixes. Put the Markdown bullet marker first, then the view tag and prose, for example '* [rearish] Describe the waves from behind.' "
                        "Valid view tags may be added, removed or changed to implement the direction. A replacement may contain multiple newline-separated bullets in the same section; never put a second view scope inside a bullet. Use an empty edits array when no edit is warranted. "
                        + (f"View context: {json.dumps(prompt_views, ensure_ascii=False)}\n"
                           if scope["pipeline"] == "head-image-edit" else "") +
                        + crop_guidance
                        + f"View tag syntax: {_view_tag_guidance()}\nSection: {section}\nDirection: {record['direction']}\nEditable lines: {json.dumps(section_lines, ensure_ascii=False)}")
                    try:
                        section_answer, section_runtime = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                            model, "", section_prompt, schema, images, task_type="character_template_revision",
                            role="character_template_line_review", render_context={"operation": "mixed", "bindings_owned_by_zet": True,
                                **({"task_profile": "reference-visibility-v1", "costume_guidance": scope["pipeline"] == "costume-dressing"} if scope["pipeline"] in {"head-image-edit", "costume-dressing"} else {})},
                            workflow=scope["pipeline"], owner={"container_id": record["container_id"], "proposal_id": proposal_id},
                            options={"num_predict": 1536})
                        if not isinstance(section_answer, dict) or not isinstance(section_answer.get("edits"), list):
                            raise ValueError("The model response did not contain an edits list.")
                        collected_edits.extend(section_answer["edits"])
                        summaries.append(str(section_answer.get("summary") or ""))
                        runtimes.append(section_runtime)
                    except Exception as exc:
                        from zet.services.ai_workflow_service import AIPending
                        if isinstance(exc, AIPending):
                            raise
                        section_errors.append({"section": section, "error": str(exc)[:300]})
                answer, runtime = {"summary": "; ".join(filter(None, summaries)), "edits": collected_edits}, {"sections": runtimes}
            else:
                answer, runtime = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                model, "", prompt, schema, images, task_type="character_template_revision",
                role="character_template_line_review" if line_review else "template_revision",
                render_context={"operation": "mixed", "bindings_owned_by_zet": True,
                    **({"task_profile": "reference-visibility-v1", "costume_guidance": scope["pipeline"] == "costume-dressing"} if scope["pipeline"] in {"head-image-edit", "costume-dressing"} else {})},
                workflow=scope["pipeline"], owner={"container_id": record["container_id"], "proposal_id": proposal_id},
                **({"options": request_options} if request_options else {}))
            if line_review:
                answer = self._head_edit_line_finding(answer, {**record, "app": self.app,
                    "project_root": self.project_root, "preview_directory": path.parent / proposal_id}, prompts)
            elif isinstance(answer, dict) and isinstance(answer.get("findings"), list):
                source_ids = set(record["source_ids"])
                for finding in answer["findings"]:
                    label = finding.pop("source_label", None) if isinstance(finding, dict) else None
                    if label in source_labels:
                        finding["source_id"] = source_labels[label]
                    elif label not in source_ids:
                        raise ValueError("Template review returned an unknown source label.")
            line_rejections = answer.get("rejected_findings", []) if line_review else []
            if not isinstance(answer, dict) or not isinstance(answer.get("summary"), str) or not isinstance(answer.get("findings"), list):
                raise ValueError("Template analysis returned an invalid response.")
            stage = "validate findings"
            findings, rejected = self._review_findings(answer, record)
            rejected.extend(line_rejections)
            rejected.extend({"number": len(rejected) + index + 1, "source_id": "Character.md",
                "reasons": [f"{item['section']} review failed: {item['error']}"]}
                for index, item in enumerate(locals().get("section_errors", [])))
            section_errors = locals().get("section_errors", [])
            review_status = "FAILED" if section_errors and not findings else "REVIEW_READY"
            record.update(status=review_status,
                          findings=findings, rejected_findings=rejected, summary=answer["summary"],
                          runtime=runtime, current_prompts=prompts, model=model)
            if record["status"] == "FAILED":
                record.update(error="; ".join(f"{item['section']}: {item['error']}" for item in section_errors)
                    if section_errors else "All proposed corrections were rejected.", failure_stage=stage)
        except Exception as exc:
            record.update(status="FAILED", error=str(exc), failure_stage=stage)
        self._save_review_result(scope, proposal_id, record)

    def _save_review_result(self, scope, proposal_id, record):
        write_json_atomic(self._proposal_path(scope, proposal_id), record)

    def propose(self, character: str, phase: str, pipeline: str, costume: str,
                view: str, candidate_id: str, *, direction: str = "", model: str = "",
                expected_revision: int, outerwear: str = "") -> dict:
        if pipeline not in self.PIPELINES:
            raise CharacterContainerTemplateError("Choose a character Asset Container.")
        if not isinstance(direction, str) or len(direction) > 20000:
            raise CharacterContainerTemplateError("Improvement direction must be text of at most 20,000 characters.")
        container = self.containers.detail(character, phase, pipeline, costume, outerwear=outerwear)
        if container["revision"] != expected_revision:
            raise CharacterContainerTemplateError("The container changed. Refresh before proposing a template edit.")
        board = container["boards"].get(view)
        candidate = (board or {}).get("candidates", {}).get(candidate_id)
        if not candidate or candidate_id not in board["slots"] or candidate.get("status") != "COMPLETE":
            raise CharacterContainerTemplateError("Choose a finished candidate from this view as evidence.")
        evidence = Path(str(candidate.get("image_path") or "")).resolve()
        if not evidence.is_relative_to(self.containers._path(container["scope"]).parent) or not evidence.is_file():
            raise CharacterContainerTemplateError("The candidate image is unavailable in this Asset Container.")
        request = candidate.get("render_request") or {}
        if (request.get("universe_id") != container["scope"]["universe_id"]
                or request.get("target_id") != f"{container['container_id']}:{view}"
                or request.get("candidate_id") != candidate_id):
            raise CharacterContainerTemplateError("Candidate production evidence does not match this view.")
        from zet.services.render_slot_service import verify_input
        try:
            verify_input({"references": request.get("inputs", [])})
        except (OSError, ValueError, KeyError) as exc:
            raise CharacterContainerTemplateError(f"Candidate input snapshots are unavailable: {exc}") from exc

        source = self.containers.governing_template(character, phase, pipeline, costume, outerwear=outerwear)
        raw = source.read_bytes()
        before = raw.decode("utf-8")
        source_hash = self._hash(raw)
        proposal_id = uuid4().hex
        directory = self._proposal_path(container["scope"], proposal_id).parent / proposal_id
        directory.mkdir(parents=True, exist_ok=False)
        evidence_copy = directory / f"evidence{evidence.suffix.lower()}"
        shutil.copy2(evidence, evidence_copy)
        evidence_hash = self._hash(evidence_copy.read_bytes())
        prompt = ("Review this finished character candidate and its exact submitted prompt. Suggest a focused revision to "
            "the editable Character.md source that could improve future renders. The image is evidence, not a target to "
            "recreate. Preserve intentional design, markers, placeholders, reference order, and all unrelated source text. "
            "Do not change character identity or add unsupported design facts. Return the complete replacement Character.md "
            "text only in the replacement field. If no justified edit exists, return the original text unchanged and explain.\n\n"
            f"Pipeline: {pipeline}; view: {view}; candidate: {candidate_id}; quality: {candidate.get('render_mode', 'draft')}\n"
            f"Operator direction: {direction}\nSubmitted prompt:\n{request.get('prompt') or candidate.get('prompt') or ''}\n\n"
            f"Current complete Character.md:\n{before}")
        schema = {"type": "object", "properties": {"summary": {"type": "string"},
            "rationale": {"type": "string"}, "replacement": {"type": "string"}},
            "required": ["summary", "rationale", "replacement"], "additionalProperties": False}
        from zet.services.llm_role_service import resolve_role_model
        selected_model = str(resolve_role_model(self.app.config, "character_prompt_review", model))
        try:
            answer, runtime = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                selected_model, "", prompt, schema, [evidence_copy],
                task_type="character_template_revision", role="template_revision",
                render_context={"operation": "mixed", "bindings_owned_by_zet": True,
                    **({"task_profile": "reference-visibility-v1", "costume_guidance": pipeline == "costume-dressing"} if pipeline in {"head-image-edit", "costume-dressing"} else {})},
                workflow=pipeline, owner={"container_id": container["container_id"],
                    "candidate_id": candidate_id, "view": view, "proposal_id": proposal_id})
        except Exception:
            shutil.rmtree(directory, ignore_errors=True)
            raise
        try:
            if not isinstance(answer, dict) or any(not isinstance(answer.get(key), str)
                    for key in ("summary", "rationale", "replacement")):
                raise ValueError("Template review returned an invalid proposal.")
            replacement = answer["replacement"]
            from zet.services.template_formatting_service import format_template
            replacement = format_template(replacement)
            LocalTemplateRevisionService._validate_text(before, replacement)
            LocalTemplateRevisionService._validate_owned(pipeline,
                {"source_path": str(source)}, before, replacement)
            from zet.services.template_validation_service import TemplateValidationService
            analysis = TemplateValidationService(self.app).analyze(source, replacement, "character")
            if analysis["diagnostics"]:
                errors = "; ".join(item["message"] for item in analysis["diagnostics"][:5])
                raise ValueError(f"Proposed template does not validate: {errors}")
            from zet.services.character_container_prompt_service import CharacterContainerPromptService
            provenance = request.get("provenance") or {}
            preview_dir = directory / "compiled" / view
            with template_sources([{"source_path": str(source), "text": replacement}]):
                preview = CharacterContainerPromptService(self.app, self.project_root).compile(
                    container["scope"], view, preview_dir, request.get("inputs", []),
                    apply_phase_change=provenance.get("apply_phase_change") is True,
                    assembly_style_mode=str(provenance.get("assembly_style_mode") or ""),
                    render_mode=str(candidate.get("render_mode") or "draft"),
                    costume_settings=provenance.get("costume_settings"))
        except Exception as exc:
            shutil.rmtree(directory, ignore_errors=True)
            raise CharacterContainerTemplateError(str(exc)) from exc
        record = {"schema_version": 1, "proposal_id": proposal_id,
            "container_id": container["container_id"], "scope": container["scope"],
            "pipeline": pipeline, "view": view, "candidate_id": candidate_id,
            "render_mode": candidate.get("render_mode", "draft"),
            "created_at": datetime.now().astimezone().isoformat(timespec="microseconds"),
            "status": "PROPOSED", "model": selected_model,
            "summary": answer["summary"], "rationale": answer["rationale"],
            "direction": direction, "evidence_path": str(evidence_copy),
            "evidence_sha256": evidence_hash, "submitted_prompt": str(request.get("prompt") or candidate.get("prompt") or ""),
            "master_path": str(source), "master_sha256": source_hash, "master_text": before,
            "proposed_text": replacement, "compiled_prompt": preview["prompt"],
            "compiled_references": preview["reference_inputs"], "template_revision_id": preview.get("template_revision_id", ""),
            "runtime": runtime}
        write_json_atomic(self._proposal_path(container["scope"], proposal_id), record)
        return self._public(record)

    def _with_progress(self, scope: dict, record: dict) -> dict:
        public = self._public(record)
        if record.get("schema_version") == 2 and record.get("status") == "PROPOSING":
            from zet.services.ai_workflow_service import AIWorkflowService
            workflows = AIWorkflowService(self.app)
            workflow_id = "container_template_" + record["proposal_id"]
            workflow_path = workflows.root / (workflow_id + ".json")
            local_path = workflows.local_root / workflow_path.name
            workflow = None
            for path in (local_path, workflow_path):
                try:
                    saved = workflows._read(path)
                    if workflow is None or saved.get("updated_at", "") > workflow.get("updated_at", ""):
                        workflow = saved
                except (OSError, ValueError):
                    continue
            if workflow:
                progress = {"workflow_id": workflow_id, "status": workflow.get("status", "WAITING")}
                if workflow.get("status") in {"FAILED", "CANCELLED"}:
                    progress["message"] = workflow.get("error") or "Review stopped before saving a result. Reload saved results or start a new analysis."
                elif workflow.get("status") == "COMPLETE":
                    progress["status"] = "FAILED"
                    progress["message"] = "Review ended without saving its result. Reload saved results or start a new analysis."
                ask_ids = workflow.get("request_ids") or []
                progress["requests"] = []
                for ask_id in ask_ids:
                    try:
                        request = self.app.ai_proxy_service.ai_proxy_path_service.jobs.inspect(ask_id)
                    except (OSError, ValueError, KeyError):
                        request = {"status": "UNKNOWN"}
                    progress["requests"].append({"ask_id": ask_id, "status": request["status"],
                        "blocking_reason": request.get("blocking_reason", "")})
                if progress["requests"]:
                    progress.update(ask_id=progress["requests"][-1]["ask_id"],
                                    request_status=progress["requests"][-1]["status"])
                public["progress"] = progress
                if progress["status"] == "FAILED":
                    public["outcome"] = "failed"
                    public["summary"] = "Template review stopped before saving any corrections."
            else:
                from zet.services.storage_health_service import storage_health
                available = storage_health(self.app.config).status()["available"]
                public["progress"] = {
                    "workflow_id": workflow_id,
                    "status": "FAILED" if available else "PAUSED_STORAGE",
                    "message": (
                        "Review was acknowledged, but its continuation could not be recovered. Reload saved results or start a new analysis."
                        if available else "Storage is unavailable; review progress will be checked again after it reconnects."
                    ),
                }
                if available:
                    public["outcome"] = "failed"
                    public["summary"] = "Template review stopped before saving any corrections."
        return public

    def detail(self, character: str, phase: str, pipeline: str, costume: str,
               proposal_id: str, *, outerwear: str = "") -> dict:
        scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
        return self._with_progress(scope, self._read(scope, proposal_id))

    def latest(self, character: str, phase: str, pipeline: str, costume: str, *, outerwear: str = "") -> dict:
        scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
        root = self.containers._path(scope).parent / "template-proposals"
        records = []
        for path in root.glob("*.json") if root.is_dir() else ():
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if value.get("scope") == scope and value.get("proposal_id") == path.stem:
                records.append(value)
        records.sort(key=lambda value: value.get("created_at") or "", reverse=True)
        return {"proposal": self._with_progress(scope, records[0]) if records else None}

    def _selected(self, record: dict, ids: list[str]) -> list[dict]:
        if record.get("schema_version") != 2 or record["status"] not in {"REVIEW_READY", "ACCEPTED"}:
            raise CharacterContainerTemplateError("Wait for template suggestions before selecting edits.")
        if (not isinstance(ids, list) or len(set(ids)) != len(ids)
                or set(ids) - {finding["id"] for finding in record["findings"]}):
            raise CharacterContainerTemplateError("Choose findings from this review.")
        sources = [dict(source) for source in record["sources"]]
        by_id = {source["source_id"]: source for source in sources}
        edits = {}
        for finding in record["findings"]:
            if finding["id"] not in ids:
                continue
            source = by_id[finding["source_id"]]
            before = finding["before"]
            if record.get("line_review_version") in {2, 3} and finding.get("line_id"):
                candidate = next((item for item in self._head_edit_line_candidates(source, record["pipeline"])
                                  if item["line_id"] == finding["line_id"]), None)
                if not candidate or candidate["text"] != before or candidate["section"] != finding.get("section"):
                    raise CharacterContainerTemplateError("A selected Head Image Edit line changed in the saved review.")
                start = candidate["start"]
            else:
                if source["text"].count(before) != 1:
                    raise CharacterContainerTemplateError("A selected correction is no longer unique.")
                start = source["text"].index(before)
            edits.setdefault(source["source_id"], []).append((start, start + len(before), finding["after"]))
        selected_findings = [finding for finding in record["findings"] if finding["id"] in ids]
        alternative_groups = {}
        for finding in selected_findings:
            group = finding.get("alternative_group")
            if group:
                alternative_groups[group] = alternative_groups.get(group, 0) + 1
        if any(count > 1 for count in alternative_groups.values()):
            raise CharacterContainerTemplateError("Choose one alternative for each source line.")
        from zet.services.template_validation_service import TemplateValidationService
        for source in sources:
            ranges = sorted(edits.get(source["source_id"], []))
            if any(left[1] > right[0] for left, right in zip(ranges, ranges[1:])):
                raise CharacterContainerTemplateError("Selected corrections overlap.")
            replacement = source["text"]
            for start, end, after in reversed(ranges):
                replacement = replacement[:start] + after + replacement[end:]
            if replacement != source["text"]:
                from zet.services.template_formatting_service import format_template
                replacement = format_template(replacement)
                LocalTemplateRevisionService._validate_text(source["text"], replacement)
                LocalTemplateRevisionService._validate_owned(record["pipeline"], source, source["text"], replacement)
                if (record["pipeline"] == "head-image-edit" and
                        Path(source["source_path"]).name == "Character.md"):
                    from zet.services.character_template_layout_service import migrate_head_edit_description
                    try:
                        replacement = migrate_head_edit_description(replacement)
                    except ValueError as exc:
                        raise CharacterContainerTemplateError(str(exc)) from exc
                diagnostics = TemplateValidationService(self.app).analyze(
                    Path(source["source_path"]), replacement, source["kind"])["diagnostics"]
                if diagnostics:
                    raise CharacterContainerTemplateError(diagnostics[0]["message"])
            source["replacement"] = replacement
        return sources

    def decide(self, character: str, phase: str, pipeline: str, costume: str,
               proposal_id: str, ids: list[str], *, outerwear: str = "") -> dict:
        scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = self._proposal_path(scope, proposal_id)
        with file_lock(path.with_suffix(".lock")):
            record = self._read(scope, proposal_id)
            sources = self._selected(record, ids)
            if record["status"] == "ACCEPTED" and ids != record["selected_ids"]:
                raise CharacterContainerTemplateError("This review was accepted with different choices.")
            from zet.services.character_container_text_preview_service import CharacterContainerTextPreviewService
            previewer = CharacterContainerTextPreviewService(self.app, self.project_root)
            overlays = [{"source_path": source["source_path"], "text": source["replacement"]}
                        for source in sources]
            if record["mode"] == "text":
                previews = previewer.compile(scope, path.parent / proposal_id / "selected", overlays)
            else:
                from zet.services.character_container_prompt_service import CharacterContainerPromptService
                request = record["candidate_request"]
                with template_sources(overlays):
                    compiled = CharacterContainerPromptService(self.app, self.project_root).compile(
                        scope, record["view"], path.parent / proposal_id / "selected" / record["view"],
                        request.get("inputs", []), render_mode=record["render_mode"],
                        apply_phase_change=(request.get("provenance") or {}).get("apply_phase_change") is True,
                        assembly_style_mode=str((request.get("provenance") or {}).get("assembly_style_mode") or ""),
                        costume_settings=(request.get("provenance") or {}).get("costume_settings"))
                previews = [compiled]
            record["selected_ids"] = ids
            record["previews"] = previews
            record["diffs"] = [{"source_id": source["source_id"], "rows": template_diff_rows(
                source["text"], source["replacement"])} for source in sources]
            write_json_atomic(path, record)
            return self._public(record)

    def accept_review(self, character: str, phase: str, pipeline: str, costume: str,
                      proposal_id: str, *, confirm: bool, outerwear: str = "") -> dict:
        if not confirm:
            raise CharacterContainerTemplateError("Confirm the reviewed edits before updating masters.")
        scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = self._proposal_path(scope, proposal_id)
        from zet.services.source_editor_service import SourceEditorService
        editor = SourceEditorService(self.app, self.project_root)
        with file_lock(path.with_suffix(".lock")):
            record = self._read(scope, proposal_id)
            if record.get("status") == "ACCEPTED":
                if not record.get("promotion", {}).get("source_ids"):
                    raise CharacterContainerTemplateError("This review has no saved corrections to accept.")
                return self._public(record)
            if "previews" not in record:
                raise CharacterContainerTemplateError("Review selected edits and prompt previews before accepting.")
            sources = self._selected(record, record["selected_ids"])
            current = {source["source_id"]: source for source in self._sources(scope)}
            changed = [source for source in sources if source["replacement"] != source["text"]]
            if not changed:
                raise CharacterContainerTemplateError("Select and preview at least one correction that changes a governing master before saving.")
            for source in sources:
                live = current.get(source["source_id"])
                if (not live or live["source_path"] != source["source_path"]
                        or (live["sha256"] != source["sha256"]
                            and live["text"].replace("\r\n", "\n") != source["replacement"])):
                    raise CharacterContainerTemplateError("A governing master changed. Analyze again from current masters.")
            record["promotion"] = {"status": "APPLYING", "source_ids": [s["source_id"] for s in changed]}
            write_json_atomic(path, record)
            try:
                for source in changed:
                    write_path = source.get("write_path") or source["source_path"]
                    if Path(write_path).read_text(encoding="utf-8").replace("\r\n", "\n") == source["replacement"]:
                        continue  # A prior partial promotion already saved this exact source.
                    result = editor.save({"path": write_path, "editor_type": "markdown_file",
                        "text": source["replacement"], "master_revision": source["sha256"]})
                    if result.get("status") != "SAVED":
                        raise CharacterContainerTemplateError(result.get("message") or "Master save failed.")
            except Exception as exc:
                record["promotion"] = {"status": "FAILED", "error": str(exc),
                                       "source_ids": [s["source_id"] for s in changed]}
                write_json_atomic(path, record)
                raise
            record.update(status="ACCEPTED", accepted_at=datetime.now().astimezone().isoformat(),
                          promotion={"status": "COMPLETE", "source_ids": [s["source_id"] for s in changed]})
            write_json_atomic(path, record)
            return self._public(record)

    def accept(self, character: str, phase: str, pipeline: str, costume: str,
               proposal_id: str, *, confirm: bool, outerwear: str = "") -> dict:
        if confirm is not True:
            raise CharacterContainerTemplateError("Confirm the reviewed Character.md proposal before saving it.")
        scope = self.containers._scope(character, phase, pipeline, costume, outerwear=outerwear)
        path = self._proposal_path(scope, proposal_id)
        record = self._read(scope, proposal_id)
        if record.get("status") == "ACCEPTED":
            return self._public(record)
        if record.get("status") != "PROPOSED":
            raise CharacterContainerTemplateError("This template proposal is no longer available for acceptance.")
        evidence = Path(record["evidence_path"]).resolve()
        if (not evidence.is_relative_to(path.parent / proposal_id)
                or not evidence.is_file()
                or self._hash(evidence.read_bytes()) != record.get("evidence_sha256")):
            raise CharacterContainerTemplateError("The saved candidate evidence changed; create a new proposal.")
        current = Path(record["master_path"]).resolve()
        if not current.is_file():
            raise CharacterContainerTemplateError("The governing Character.md is unavailable.")
        current_hash = self._hash(current.read_bytes())
        if current_hash == self._hash(record["proposed_text"].encode("utf-8")):
            record.update(status="ACCEPTED", accepted_at=datetime.now().astimezone().isoformat(timespec="microseconds"))
            write_json_atomic(path, record)
            return self._public(record)
        if current_hash != record.get("master_sha256"):
            raise CharacterContainerTemplateError("Character.md changed since this proposal. Review the current master and create a new proposal.")
        from zet.services.source_editor_service import SourceEditorService
        result = SourceEditorService(self.app, self.project_root).save({
            "path": str(current), "editor_type": "markdown_file", "text": record["proposed_text"],
            "master_revision": current_hash})
        if result.get("status") != "SAVED":
            raise CharacterContainerTemplateError(result.get("message") or "The proposed Character.md could not be saved.")
        record.update(status="ACCEPTED", accepted_at=datetime.now().astimezone().isoformat(timespec="microseconds"),
                      accepted_master_sha256=result.get("master_revision", ""))
        write_json_atomic(path, record)
        return self._public(record)


def _view_tag_guidance():
    from zet.services.view_conditioning_service import VIEW_ORDER, VIEW_SHORT, _sets
    return "Leading [view,view] tags accept " + ", ".join(VIEW_ORDER) + "; short tokens " + ", ".join(VIEW_SHORT) + "; groups " + ", ".join(_sets) + ". Optional head: or body: domain; ! excludes a view."
