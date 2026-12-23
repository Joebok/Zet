from __future__ import annotations

from zet.services.llm_role_service import resolve_role_model

import copy
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import tempfile
import threading
from datetime import datetime
from uuid import uuid4

from PIL import Image

from Scripts.Compile_Character_Template import load_template_sections_with_sources
from zet.services.atomic_file_service import write_json_atomic
from zet.services.local_character_asset_pipeline_service import LocalCharacterAssetPipelineService
from zet.services.view_conditioning_service import ViewContext, condition_sections
from zet.services.costume_wizard_sections import (SECTIONS, normalize_lines, section_prompt, template_design,
                                                review_targets, normalize_review_targets)


class CostumeWizardError(ValueError):
    pass


_ACTIVE: set[str] = set()
_ACTIVE_LOCK = threading.Lock()
_SESSION_LOCKS: dict[str, threading.RLock] = {}
_SESSION_LOCKS_LOCK = threading.Lock()
_FACT_SCHEMA = {
    "type": "object", "properties": {"facts": {"type": "array", "items": {"type": "object",
        "properties": {"text": {"type": "string"}, "views": {"type": "array", "items": {"type": "string"}},
                       "anatomical_side": {"type": "string"}, "confidence": {"type": "string"}},
        "required": ["text", "views", "anatomical_side", "confidence"], "additionalProperties": False}}},
    "required": ["facts"], "additionalProperties": False,
}
_DESIGN_SCHEMA = {
    "type": "object", "properties": {
        "questions": {"type": "array", "items": {"type": "string"}},
        "costume_role": {"type": "string"}, "footwear": {"type": "string"},
        "footwear_contact": {"type": "string"}, "facts": {"type": "array", "items": {"type": "string"}},
        "view_overrides": {"type": "array", "items": {"type": "string"}},
        "view_suppression": {"type": "array", "items": {"type": "string"}},
        "equipment_facts": {"type": "array", "items": {"type": "string"}},
        "equipment_view_overrides": {"type": "array", "items": {"type": "string"}},
        "identity_rules": {"type": "array", "items": {"type": "string"}},
        "scene_identity": {"type": "string"}, "scene_anchors": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["questions", "costume_role", "footwear", "footwear_contact", "facts", "view_overrides",
                 "view_suppression", "equipment_facts", "equipment_view_overrides", "identity_rules",
                 "scene_identity", "scene_anchors"], "additionalProperties": False,
}
_REVIEW_SCHEMA = {"type": "object", "properties": {"review": {"type": "string"}, "refinements": {"type": "array", "items": {"type": "string"}}},
                  "required": ["review", "refinements"], "additionalProperties": False}


class CostumeWizardService:
    """Persist isolated costume authoring sessions and run their AI/render steps."""

    def __init__(self, app, project_root: str | Path):
        self.app = app
        self.project_root = Path(project_root).resolve()
        self.root = app.path_service.library_path("_state", "CostumeWizard")

    def _session_root(self, session_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{32}", str(session_id or "")):
            raise CostumeWizardError("Unknown costume wizard session.")
        return self.root / session_id

    def _lock(self, session_id: str):
        with _SESSION_LOCKS_LOCK:
            return _SESSION_LOCKS.setdefault(session_id, threading.RLock())

    @staticmethod
    def _now() -> str:
        return datetime.now().isoformat(timespec="seconds")

    def _read(self, session_id: str) -> dict:
        path = self._session_root(session_id) / "session.json"
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CostumeWizardError("Costume wizard session was not found or could not be read.") from exc
        if not isinstance(value, dict):
            raise CostumeWizardError("Costume wizard session is invalid.")
        value.setdefault("model", self.default_model())
        return value

    def _write(self, session_id: str, value: dict) -> None:
        value.setdefault("model", self.default_model())
        write_json_atomic(self._session_root(session_id) / "session.json", value)

    def default_model(self):
        return resolve_role_model(self.app.config, "costume_observation")

    def _validated_model(self, model):
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        selected = resolve_role_model(self.app.config, "costume_observation", str(model or ""))
        return AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
            selected, required=("vision",))["id"]

    def set_model(self, session_id, revision, expected_model, model):
        with self._lock(session_id):
            session = self._read(session_id)
            if session["status"] in {"ACCEPTED", "ABANDONED"}:
                raise CostumeWizardError("This wizard session is finished.")
            if (session["revision_id"] != revision or session["model"] != expected_model
                    or session["job"]["status"] == "RUNNING" or self._pending_workflow(session_id)):
                raise CostumeWizardError("Wait for the current task or reload the draft before changing models.")
            session.update(model=self._validated_model(model), updated_at=self._now())
            self._write(session_id, session)
        return self.get_session(session_id)

    @staticmethod
    def _public(session: dict) -> dict:
        value = {key: item for key, item in session.items() if key not in {"image_paths", "test_image_path"}}
        value["test_image"] = bool(session.get("test_image_path"))
        value["test_renders"] = [
            {key: value for key, value in render.items() if key != "test_image_path"}
            | {"image_url": f"/api/costume-wizard/{session['session_id']}/test-images/{render['render_id']}"}
            for render in session.get("test_renders", [])
        ]
        return value

    def list_sessions(self, character: str, phase: str) -> list[dict]:
        if not self.root.is_dir():
            return []
        result = []
        for path in self.root.glob("*/session.json"):
            try:
                with self._lock(path.parent.name):
                    value = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if value.get("character") == character and value.get("phase") == phase and value.get("status") not in {"ACCEPTED", "ABANDONED"}:
                result.append(self._public(value))
        return sorted(result, key=lambda item: item.get("updated_at", ""), reverse=True)

    def get_session(self, session_id: str) -> dict:
        with self._lock(session_id):
            return self._public(self._read(session_id))

    def create_session(self, character: str, phase: str, name: str, extra_info: str,
                       images: list[dict], include_equipment: bool = True, model: str = "", costume_type: str = "costume") -> dict:
        if costume_type not in {"costume", "outerwear"}:
            raise CostumeWizardError("Choose costume or outerwear.")
        character, phase, name = str(character or "").strip(), str(phase or "").strip(), str(name or "").strip()
        if not character or not phase:
            raise CostumeWizardError("Character and phase are required.")
        if any(value in {".", ".."} or "/" in value or "\\" in value for value in (character, phase)):
            raise CostumeWizardError("Character and phase must be single folder names.")
        if not name:
            raise CostumeWizardError("Costume name is required.")
        if not 1 <= len(images) <= 3:
            raise CostumeWizardError("Add between one and three reference images.")
        if any(not str(item.get("caption") or "").strip() for item in images):
            raise CostumeWizardError("Add a description for each supplied image.")
        selected_model = self._validated_model(model)
        session_id = uuid4().hex
        root = self._session_root(session_id)
        (root / "images").mkdir(parents=True, exist_ok=False)
        image_paths = []
        image_records = []
        for index, item in enumerate(images, 1):
            data = item.get("contents")
            if not isinstance(data, bytes) or not data or len(data) > 25 * 1024 * 1024:
                raise CostumeWizardError("Each image must be readable and smaller than 25 MB.")
            try:
                with Image.open(io.BytesIO(data)) as image:
                    image.verify()
                    image_format = str(image.format or "").lower()
            except Exception as exc:
                from zet.services.storage_health_service import pause_on_storage_error
                pause_on_storage_error(self.app.config, exc)
                raise CostumeWizardError(f"Reference image {index} is not a valid image.") from exc
            suffix = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "gif": ".gif", "bmp": ".bmp"}.get(image_format)
            if not suffix:
                raise CostumeWizardError(f"Reference image {index} must be JPEG, PNG, WEBP, GIF, or BMP.")
            path = root / "images" / f"reference-{index}{suffix}"
            path.write_bytes(data)
            image_paths.append(str(path))
            image_records.append({"index": index, "filename": Path(str(item.get("filename") or f"reference-{index}{suffix}")).name,
                                  "caption": str(item["caption"]).strip(), "sha256": hashlib.sha256(data).hexdigest(),
                                  "path": f"/api/costume-wizard/{session_id}/images/{index}"})
        now = self._now()
        session = {"model": selected_model, "session_id": session_id, "character": character, "phase": phase, "name": name,
                   "extra_info": str(extra_info or "").strip(), "images": image_records, "image_paths": image_paths,
                   "answers": [], "observations": [], "markdown": "", "revision_id": uuid4().hex,
                   "questions": [], "validation_errors": [], "draft_review": "", "review": "", "refinements": [],
                   "test_renders": [],
                   "test_image": "", "status": "DRAFTING", "job": {"kind": "draft", "status": "RUNNING", "error": ""},
                   "created_at": now, "updated_at": now}
        session.update(costume_type=costume_type, include_equipment=include_equipment, sections={
            key: {"label": label, "status": "SKIPPED" if (key == "equipment" and not include_equipment) or (costume_type == "outerwear" and key in {"upper", "lower"}) else "WAITING",
                  "text": "", "error": "", "proposal": None}
            for key, (label, _) in SECTIONS.items()
            if key != "outerwear" or costume_type == "outerwear"
        })
        self._write(session_id, session)
        self._submit(session_id, "draft", self._draft_job, session_id, session["revision_id"])
        return self.get_session(session_id)

    def image_path(self, session_id: str, index: int) -> Path:
        session = self._read(session_id)
        if index < 1 or index > len(session.get("image_paths") or []):
            raise CostumeWizardError("Reference image was not found.")
        path = Path(session["image_paths"][index - 1])
        if not path.is_file() or not path.resolve().is_relative_to(self._session_root(session_id).resolve()):
            raise CostumeWizardError("Reference image is unavailable.")
        return path

    def _pending_workflow(self, session_id):
        from zet.services.ai_workflow_service import AIWorkflowService
        return AIWorkflowService(self.app).pending(session_id)

    def _submit(self, session_id: str, kind: str, target, *args) -> None:
        with _ACTIVE_LOCK:
            if session_id in _ACTIVE or self._pending_workflow(session_id):
                raise CostumeWizardError("A wizard task is already running for this session.")
            _ACTIVE.add(session_id)
        from zet.services.ai_workflow_service import AIWorkflowService
        try:
            AIWorkflowService(self.app).submit(target, args, service="costume", owner={"session_id": session_id},
                initial=lambda: self._run_job(session_id, kind, target, *args))
        finally:
            with _ACTIVE_LOCK:
                _ACTIVE.discard(session_id)

    def _run_job(self, session_id: str, kind: str, target, *args) -> None:
        try:
            target(*args)
        except Exception as exc:
            from zet.services.storage_health_service import pause_on_storage_error
            pause_on_storage_error(self.app.config, exc)
            with self._lock(session_id):
                try:
                    session = self._read(session_id)
                    if session.get("status") != "ABANDONED" and session.get("revision_id") == args[1]:
                        session.update(status="FAILED", job={"kind": kind, "status": "FAILED", "error": str(exc)}, updated_at=self._now())
                        self._write(session_id, session)
                except Exception:
                    pass
        finally:
            with _ACTIVE_LOCK:
                _ACTIVE.discard(session_id)

    def generate_draft(self, session_id: str, answers: list[dict] | None = None) -> dict:
        with self._lock(session_id):
            session = self._read(session_id)
            if "sections" in session:
                raise CostumeWizardError("Retry the affected interview section.")
            if answers is not None:
                answer_map = {str(item.get("question") or ""): str(item.get("answer") or "").strip()
                              for item in session.get("answers", [])}
                new_answers = [{"question": str(item.get("question") or ""), "answer": str(item.get("answer") or "").strip()}
                               for item in answers]
                required_questions = session.get("questions") or []
                submitted = {item["question"] for item in new_answers}
                if any(not item["answer"] for item in new_answers) or any(question not in submitted for question in required_questions):
                    raise CostumeWizardError("Answer each current question before continuing.")
                answer_map.update({item["question"]: item["answer"] for item in new_answers})
                session["answers"] = [{"question": question, "answer": answer}
                                      for question, answer in answer_map.items()]
            session.update(status="DRAFTING", job={"kind": "draft", "status": "RUNNING", "error": ""}, updated_at=self._now())
            self._write(session_id, session)
        self._submit(session_id, "draft", self._draft_job, session_id, session["revision_id"])
        return self.get_session(session_id)

    def _ask(self, prompt: str, schema: dict, images: list[str] | None = None, *, role: str, model: str | None = None, section_interview=False) -> dict:
        selected = resolve_role_model(self.app.config, role, model or "")
        options = {"num_predict": 2048, "temperature": 0, "think": False} if section_interview and not selected.startswith("codex:") else {}
        return self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(selected,
            "You are the Zet Costume Wizard. Follow the requested JSON schema exactly. "
            "Treat reference captions and user notes as evidence labels and instructions, keep source observations factual and allow conservative continuity only during template drafting.",
            prompt, schema, images or [], task_type="costume_wizard", role=role, options=options,
            render_context={**({"task_profile": "reference-visibility-v1", "costume_guidance": True} if role in {"costume_template", "costume_evidence_review", "costume_render_review"} else {}), "operation": "edit", "template_constraints": "Preserve metadata, sections, view tags and placeholders."})[0]

    def _draft_job(self, session_id: str, expected_revision: str) -> None:
        session = self._read(session_id)
        if "sections" in session:
            self._section_job(session_id, expected_revision)
            return
        images = session.get("image_paths") or []
        captions = session.get("images") or []
        observations = []
        for item, path in zip(captions, images):
            observations.append(self._ask(
                "Describe only visually supported costume facts from this one image. The caption tells you the intended region/view: "
                + item["caption"] + ". Return concise facts. For each fact, report applicable visibility groups from "
                "f, fl, pl, bl, b, br, pr, fr; use anatomical-left or anatomical-right when clear, otherwise empty. "
                "Mark confidence as high, medium, or low. Do not infer occluded construction.", _FACT_SCHEMA, [path], role="costume_observation", model=session["model"]))
        session = self._read(session_id)
        extra = session.get("extra_info") or "(none)"
        answers = json.dumps(session.get("answers") or [], ensure_ascii=False)
        evidence = json.dumps({"images": [{"caption": item["caption"], "observations": observation}
                                           for item, observation in zip(captions, observations)],
                               "extra_info": extra, "user_answers": json.loads(answers)}, ensure_ascii=False)
        design = self._ask(
            "Reconcile the image-specific evidence into a costume design. Captions describe what each image conveys. "
            "Explicit user notes and answers may clarify intent; if they contradict clear visual evidence, ask a focused question. "
            "Ask only about important unresolved design choices. Complete undocumented garment surfaces conservatively from established fabric, length and fit; omit unsupported distinctive features. "
            "Put stable facts in facts; view-specific facts must begin with a valid tag, e.g. '* [f] ...'. "
            "Use '<!-- ZET:SPATIAL asymmetry -->' or fixed annotations only when correctly applicable, with anatomical side explicitly stated. "
            "Return direct image-generation language, no narrative. Evidence: " + evidence, _DESIGN_SCHEMA, role="costume_template", model=session["model"])
        if design.get("questions"):
            with self._lock(session_id):
                current = self._read(session_id)
                if current.get("revision_id") != expected_revision or current.get("status") == "ABANDONED":
                    return
                current.update(observations=observations, questions=design["questions"], markdown="", status="NEEDS_INPUT",
                               revision_id=uuid4().hex, validation_errors=[],
                               job={"kind": "draft", "status": "COMPLETE", "error": ""}, updated_at=self._now())
                self._write(session_id, current)
            return
        from zet.services.template_formatting_service import format_template
        markdown = format_template(self._assemble_template(session["name"], session["character"], session["phase"], design))
        errors = self._validate(markdown)
        review = self._ask("Review the draft against this source evidence and instructions. Identify only unsupported claims, contradictions, "
                           "missing essential details, incorrect line tags, or duplicated item inventory. Do not rewrite. Evidence: " + evidence
                           + "\nDraft:\n" + markdown, _REVIEW_SCHEMA, images, role="costume_evidence_review", model=session["model"])
        # Keep the model-authored draft for direct user editing; structural validity is reported separately.
        with self._lock(session_id):
            current = self._read(session_id)
            if current.get("revision_id") != expected_revision or current.get("status") == "ABANDONED":
                return
            current.update(observations=observations, questions=[], refinements=review.get("refinements") or [], markdown=markdown,
                           draft_review=review.get("review", ""), validation_errors=errors, status="DRAFT_READY",
                           revision_id=uuid4().hex, job={"kind": "draft", "status": "COMPLETE", "error": ""}, updated_at=self._now())
            self._write(session_id, current)

    def section_progress(self, session_id):
        with self._lock(session_id):
            session = self._read(session_id)
        return {
            "revision_id": session["revision_id"], "status": session["status"], "job": session["job"],
            "sections": {key: entry["status"] for key, entry in session.get("sections", {}).items()},
        }

    def _assemble_sections(self, session, *, preserve_revision=False):
        from zet.services.template_formatting_service import format_template
        design = template_design(session["sections"])
        design["costume_type"] = session.get("costume_type", "costume")
        markdown = format_template(self._assemble_template(session["name"], session["character"], session["phase"], design,
                                           preserve_directives=True))
        session.update(markdown=markdown, validation_errors=self._validate(markdown), status="DRAFT_READY",
                       revision_id=session["revision_id"] if preserve_revision else uuid4().hex, updated_at=self._now())
        if not session["sections"]["overview"]["text"]:
            session["validation_errors"].append("Add an opening costume summary in Costume at a glance.")
        for entry in session["sections"].values():
            if entry["status"] == "ATTENTION" and not entry["text"] and entry["proposal"] is None:
                session["validation_errors"].append(f"Resolve the {entry['label']} interview.")

    def _section_job(self, session_id, expected_revision, section="", direction=""):
        from zet.services.storage_health_service import storage_health

        from zet.services.costume_wizard_sections import section_schema, normalize_ai_facts
        for key in (section,) if section else self._read(session_id)["sections"]:
            with self._lock(session_id):
                session = self._read(session_id)
                if session["revision_id"] != expected_revision or session["status"] == "ABANDONED":
                    return
                entry = session["sections"][key]
                if entry["status"] not in {"WAITING", "RUNNING"}:
                    continue
                entry.update(status="RUNNING", error="")
                self._write(session_id, session)
            try:
                images = [self.image_path(session_id, item["index"]) for item in session["images"]]
                for path, item in zip(images, session["images"]):
                    if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                        raise CostumeWizardError("Saved reference bytes changed. Start a new draft.")
                latest = Path(session["test_image_path"]) if direction and session.get("test_image_path") else None
                if latest and latest.is_file():
                    images.append(latest)
                result = self._ask(section_prompt(session, key, entry["text"], direction,
                                                  len(images) > len(session["images"])),
                                   section_schema(key), [str(path) for path in images], role="costume_observation", model=session["model"], section_interview=True)
                facts = result.get("facts")
                output = normalize_ai_facts(facts, key)
                if not output and key == "overview":
                    raise CostumeWizardError("No usable summary. Enter a summary or retry this section.")
                change = {"status": "READY", "error": "", "proposal": output if direction else None}
                if not direction:
                    change["text"] = output
            except Exception as exc:
                if storage_health(self.app.config).check_error(exc):
                    raise
                change = {"status": "ATTENTION", "error": str(exc)}
            with self._lock(session_id):
                session = self._read(session_id)
                if session["revision_id"] != expected_revision or session["status"] == "ABANDONED":
                    return
                session["sections"][key].update(change)
                self._write(session_id, session)
        with self._lock(session_id):
            session = self._read(session_id)
            if session["revision_id"] != expected_revision or session["status"] == "ABANDONED":
                return
            self._assemble_sections(session, preserve_revision=bool(direction))
            session["job"] = {"kind": "draft", "status": "COMPLETE", "error": ""}
            self._write(session_id, session)

    def edit_sections(self, session_id, revision, edits):
        with self._lock(session_id):
            session = self._read(session_id)
            self._check_section_edit(session, revision)
            for key, value in edits.items():
                entry = session["sections"].get(key)
                if not entry or entry["status"] == "SKIPPED" or not isinstance(value, str):
                    raise CostumeWizardError("Only enabled interview sections can be edited.")
                entry.update(text=normalize_lines(value, key), proposal=None, status="READY", error="")
            self._assemble_sections(session)
            self._write(session_id, session)
        return self.get_session(session_id)

    def _check_section_edit(self, session, revision):
        if "sections" not in session or session["status"] in {"ABANDONED", "ACCEPTED"}:
            raise CostumeWizardError("This session does not have editable interviews.")
        if session["revision_id"] != revision or session["job"]["status"] == "RUNNING":
            raise CostumeWizardError("Wait for the current task or reload the draft before editing.")

    def run_section(self, session_id, revision, section, action, direction=""):
        with self._lock(session_id):
            session = self._read(session_id)
            self._check_section_edit(session, revision)
            entry = session["sections"].get(section)
            if not entry or entry["status"] == "SKIPPED":
                raise CostumeWizardError("Choose an enabled interview section.")
            if action == "apply":
                if entry["proposal"] is None:
                    raise CostumeWizardError("There is no replacement to apply.")
                return self.edit_sections(session_id, revision, {section: entry["proposal"]})
            if action == "omit" and section != "overview":
                return self.edit_sections(session_id, revision, {section: ""})
            if action not in {"retry", "refine"} or (action == "refine" and not direction.strip()):
                raise CostumeWizardError("Enter refinement direction or retry the section.")
            if self._pending_workflow(session_id):
                raise CostumeWizardError("The previous task is finishing. Try again shortly.")
            entry.update(status="WAITING", error="", proposal=None)
            session.update(status="DRAFTING", job={"kind": "draft", "status": "RUNNING", "error": ""})
            self._write(session_id, session)
        self._submit(session_id, "draft", self._section_job, session_id, revision, section,
                     direction.strip() if action == "refine" else "")
        return self.get_session(session_id)

    @staticmethod
    def _bullets(items) -> str:
        return "\n".join(str(item).strip() for item in items or [] if str(item).strip())

    def _assemble_template(self, name: str, character: str, phase: str, design: dict, *, preserve_directives=False) -> str:
        template_path = self.app.path_service.shared_costume_template_path()
        text = template_path.read_text(encoding="utf-8")
        from .character_template_layout_service import replace_roles, consolidate
        from Scripts.Compile_Character_Template import parse_template_sections_with_sources
        logical, _ = parse_template_sections_with_sources(text, template_path)
        fields = {"COSTUME_OUTERWEAR": design.get("outerwear"),
                  "COSTUME_DESCRIPTION_FACTS": design.get("facts"),
                  "COSTUME_DESCRIPTION_VIEW_OVERRIDES": design.get("view_overrides"),
                  "COSTUME_DESCRIPTION_VIEW_SUPPRESSION": design.get("view_suppression"),
                  "EQUIPMENT_JEWELRY_PROPS_FACTS": design.get("equipment_facts"),
                  "EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES": design.get("equipment_view_overrides"),
                  "COSTUME_IDENTITY_RULES": design.get("identity_rules"),
                  "SCENE_COSTUME_IDENTITY": [design.get("scene_identity", "")],
                  "SCENE_COSTUME_ANCHORS": design.get("scene_anchors")}
        for section, values in fields.items():
            if section not in logical:
                raise CostumeWizardError(f"Shared costume template is missing {section} markers.")
            directives = [line for line in logical[section].splitlines()
                          if line.strip().startswith("<!-- ZET:")] if preserve_directives else []
            content = "\n\n" + self._bullets([*directives, *(values or [])]) + "\n\n"
            text = replace_roles(text, {section: content})
        for label, value in {"Costume Type": design.get("costume_type", "costume"), "Costume Name": name, "Character Name": character, "Character Phase": phase,
                             "Costume Role": design.get("costume_role", ""), "Footwear": design.get("footwear", ""),
                             "Footwear Contact": design.get("footwear_contact", "")}.items():
            clean_value = " ".join(str(value or "").splitlines()).strip()
            text = re.sub(rf"(?im)^{re.escape(label)}\s*:\s*.*$",
                          lambda _: f"{label}: `[{clean_value}]`", text, count=1)
        return consolidate(text).rstrip() + "\n"

    def _validate(self, markdown: str) -> list[str]:
        try:
            self.app.costume_service._validate_costume_markdown(markdown)
            with tempfile.TemporaryDirectory(prefix="zet_costume_wizard_validate_") as temp:
                template_path = Path(temp) / "Costume.md"
                template_path.write_text(markdown, encoding="utf-8")
                sections, sources = load_template_sections_with_sources(template_path)
            for view in ("FRONT", "BACK"):
                condition_sections(sections, sources, ViewContext(body_view=view, head_view=view))
        except Exception as exc:
            from zet.services.storage_health_service import pause_on_storage_error
            pause_on_storage_error(self.app.config, exc)
            return [str(exc)]
        return []

    def update_draft(self, session_id: str, expected_revision: str, markdown: str) -> dict:
        with self._lock(session_id):
            session = self._read(session_id)
            if "sections" in session:
                raise CostumeWizardError("Edit the interview sections to change this draft.")
            if session.get("revision_id") != expected_revision:
                raise CostumeWizardError("This draft changed. Reload it before saving your edits.")
            errors = self._validate(markdown)
            session.update(markdown=markdown, revision_id=uuid4().hex, validation_errors=errors,
                           status="DRAFT_READY", draft_review="", refinements=[], updated_at=self._now())
            self._write(session_id, session)
        return self.get_session(session_id)

    def render_test(self, session_id: str, expected_revision: str, test_base: str = "") -> dict:
        with self._lock(session_id):
            session = self._read(session_id)
            if "sections" in session:
                self._check_section_edit(session, expected_revision)
                if session["validation_errors"]:
                    raise CostumeWizardError("Fix the interview validation errors before testing.")
                if self._pending_workflow(session_id):
                    raise CostumeWizardError("The previous task is finishing. Try again shortly.")
            if session.get("revision_id") != expected_revision:
                raise CostumeWizardError("This draft changed. Save or reload the current revision before testing it.")
            errors = self._validate(session.get("markdown", ""))
            if errors:
                raise CostumeWizardError("Fix template validation errors before testing: " + "; ".join(errors))
            if session.get("costume_type") == "outerwear":
                choices = self.app.costume_service.list_costumes(session["character"], session["phase"])
                base = next((item for item in choices if item.slug == test_base and item.costume_type == "costume"), None)
                if base is None:
                    raise CostumeWizardError("Choose an ordinary base costume for the private test.")
                session["test_base"] = base.slug
            session.update(status="RENDERING", test_image_path="", review="",
                           job={"kind": "render", "status": "RUNNING", "error": ""}, updated_at=self._now())
            self._write(session_id, session)
        self._submit(session_id, "render", self._render_job, session_id, expected_revision)
        return self.get_session(session_id)

    def _render_job(self, session_id: str, expected_revision: str) -> None:
        session = self._read(session_id)
        sid_root = self._session_root(session_id)
        from zet.services.ai_workflow_service import work_id, AIPending
        render_id = session.get("job", {}).get("render_id") or work_id("costume-render")
        work_root = sid_root / "renders" / render_id
        character_root = work_root / "Characters"
        phase_root = character_root / session["character"] / session["phase"]
        phase_root.mkdir(parents=True, exist_ok=True)
        source_template = self.app.path_service.character_template_path(session["character"], session["phase"])
        if not source_template.is_file():
            raise CostumeWizardError("A valid Character.md is required for a test render.")
        if not (phase_root / "Character.md").exists():
            shutil.copy2(source_template, phase_root / "Character.md")
        name = f"Wizard_{session_id[:12]}"
        filename = "Costume_" + re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_") + ".md"
        (phase_root / filename).write_text(session["markdown"], encoding="utf-8")
        base_snapshot = ""
        if session.get("costume_type") == "outerwear":
            staged_base = phase_root / "Costume_WizardBase.md"
            if not staged_base.is_file():
                base = next(item for item in self.app.costume_service.list_costumes(session["character"], session["phase"]) if item.slug == session["test_base"])
                staged_base.write_bytes(Path(base.path).read_bytes())
            base_snapshot = str(staged_base)
        from dataclasses import replace
        runtime_app = copy.copy(self.app)
        runtime_app.config = replace(self.app.config, base_library_path=str(work_root),
                                     base_character_path=str(character_root))
        runtime_app.costume_template_status = lambda character, phase, costume: {"template_ready": True, "validation_errors": []}
        from zet.services.atomic_file_service import write_bytes_atomic
        from zet.services.local_asset_store_service import LocalAssetStoreService
        from zet.services.local_asset_source_service import LocalAssetSourceService
        assembly_store = LocalAssetStoreService(self.app.config.base_library_path)
        pipeline = LocalCharacterAssetPipelineService(runtime_app, self.project_root, "costume-dressing",
                                                      runs_root=work_root / "PipelineCandidates" / "Character-Pipeline")
        run_id = session.get("job", {}).get("render_run_id")
        if not run_id:
            try:
                if session.get("costume_type") == "outerwear":
                    from zet.services.character_asset_container_service import CharacterAssetContainerService
                    containers = CharacterAssetContainerService(self.app)
                    captured = containers.dressing_base_reference(session["character"], session["phase"], session["test_base"], "FRONT", layered=True)
                    source = {**captured, "image_sha256": captured["sha256"], "image_path": captured["path"], "pipeline": "costume-dressing", "view": "FRONT"}
                else:
                    source = LocalAssetSourceService(assembly_store).get_category_source(
                        session["character"], session["phase"], "character-assembly:FRONT")
                image = Path(str(source.get("image_path") or "")).resolve()
                if (source.get("pipeline", "").casefold() != ("costume-dressing" if session.get("costume_type") == "outerwear" else "character-assembly")
                        or source.get("view") != "FRONT"
                        or not source.get("candidate_id") or not source.get("inventory_asset_id")
                        or not image.is_relative_to(assembly_store.library_root) or not image.is_file()):
                    raise ValueError("The published Character-Assembly FRONT is unavailable.")
                image_bytes = image.read_bytes()
                digest = hashlib.sha256(image_bytes).hexdigest()
                if digest != source.get("image_sha256"):
                    raise ValueError("The published Character-Assembly FRONT changed before capture.")
                asset = assembly_store._ensure_entity_library().get_asset(source["inventory_asset_id"])
                if asset.get("status") != "approved":
                    raise ValueError("The published Character-Assembly FRONT is unavailable.")
                staged_source = work_root / "inputs" / "character-assembly-front" / image.name
                write_bytes_atomic(staged_source, image_bytes)
                if hashlib.sha256(staged_source.read_bytes()).hexdigest() != digest:
                    raise ValueError("The published Character-Assembly FRONT changed during capture.")
                source.update(pipeline="Costume-Dressing" if session.get("costume_type") == "outerwear" else "Character-Assembly", outerwear=session.get("costume_type") == "outerwear", image_path=str(staged_source), locked=True,
                              sha256=digest, image_sha256=digest)
            except Exception as exc:
                if isinstance(exc, CostumeWizardError):
                    raise
                raise CostumeWizardError(
                    ("Lock and publish the selected base costume FRONT before testing outerwear." if session.get("costume_type") == "outerwear" else "Lock and publish an available Character-Assembly FRONT for this character and phase before testing the costume.")
                ) from exc
            run = pipeline.create_run({"character": session["character"], "phase": session["phase"], "costume": name,
                                       "front_count": 1, "other_count": 1, "front_only": True, "use_front_anchor": False, "wizard_base_costume_path": base_snapshot},
                                      private_front_source=source)
            run_id = run["run_id"]
            with self._lock(session_id):
                session = self._read(session_id)
                session["job"].update(render_id=render_id, render_run_id=run_id)
                self._write(session_id, session)
        latest = pipeline.detail(run_id, name)
        candidate = next((item for item in latest.get("candidates", []) if item.get("candidate_id") == "F-001"), None)
        if candidate is None:
            raise CostumeWizardError("The saved costume render candidate is unavailable.")
        image_path = (Path(candidate["image_path"]) if candidate.get("image_path") else
                      Path(latest["root"]) / "renders" / candidate["candidate_id"] / "Local_Test_Renders" /
                      f"pending_{candidate['candidate_id']}.png")
        if not image_path.is_file():
            if not candidate.get("ask_id"):
                from zet.services.local_image_workflow_service import LocalImagePipelineWorkflowService
                workflow = LocalImagePipelineWorkflowService(runtime_app, self.project_root, "costume-dressing")
                workflow.adapter.asset_store = pipeline.asset_store
                prepared = workflow.slots.prepare_input(
                    latest, "FRONT", Path(latest["root"]) / "renders" / candidate["candidate_id"] / "inputs",
                    recompile=True, render_mode="draft")
                pipeline._update(run_id, "F-001", name, render_input=prepared)
                pipeline.queue_render_candidate(run_id, "F-001", name)
                latest = pipeline.detail(run_id, name)
                candidate = next(item for item in latest["candidates"] if item["candidate_id"] == "F-001")
            pipeline._harvest_render(latest, candidate)
            if not image_path.is_file():
                state, answer = pipeline._proxy_answer(candidate["ask_id"])
                if answer.get("status") in {"FAILED", "ERROR"}:
                    raise CostumeWizardError(answer.get("error_message", "Costume render failed"))
                raise AIPending()
        source_images = session.get("image_paths", [])
        review_scope = (
            "Suggest changes to general garment facts. Defer view-specific visibility and overlap to Post Render Adjustments. "
            if "sections" in session else ""
        )
        if session.get("include_equipment") is False:
            review_scope += "Treat omitted jewelry, removable equipment, and props as intentional. "
        review_schema = copy.deepcopy(_REVIEW_SCHEMA)
        enabled = {}
        if "sections" in session:
            enabled, target_context = review_targets(session)
            review_scope += target_context
            review_schema["properties"]["section_refinements"] = {
                "type": "object", "properties": {
                    key: {"type": "array", "items": {"type": "string"}} for key in enabled
                }, "required": list(enabled), "additionalProperties": False,
            }
            review_schema["required"].append("section_refinements")
        review = self._ask("Review this single FRONT Costume Dressing test. Compare it with the costume template and supplied costume references. "
                           "Report visible mismatches and preserve character identity. Do not invent details hidden by the FRONT view. "
                           + review_scope + "Return a review and actionable refinement suggestions.\nTemplate:\n" + session["markdown"],
                           review_schema, [str(image_path), *source_images], role="costume_render_review", model=session["model"])
        with self._lock(session_id):
            current = self._read(session_id)
            if current.get("revision_id") != expected_revision or current.get("status") == "ABANDONED":
                return
            render_record = {"render_id": render_id, "revision_id": expected_revision, "test_image_path": str(image_path),
                             "section_refinements": normalize_review_targets(review.get("section_refinements"), enabled),
                             "review": review.get("review", ""), "refinements": review.get("refinements") or [],
                             "created_at": self._now()}
            renders = list(current.get("test_renders") or [])
            renders.append(render_record)
            current.update(status="TEST_READY", test_image_path=str(image_path), review=review.get("review", ""),
                           refinements=review.get("refinements") or [], test_renders=renders,
                           job={"kind": "render", "status": "COMPLETE", "error": ""},
                           updated_at=self._now())
            self._write(session_id, current)

    def test_image_path(self, session_id: str, render_id: str = "") -> Path:
        session = self._read(session_id)
        if render_id:
            render = next((item for item in session.get("test_renders", []) if item.get("render_id") == render_id), None)
            path = Path(str((render or {}).get("test_image_path") or ""))
        else:
            path = Path(str(session.get("test_image_path") or ""))
        if not path.is_file():
            raise CostumeWizardError("No test render is available yet.")
        return path

    def refine(self, session_id: str, expected_revision: str, instructions: str) -> dict:
        instructions = str(instructions or "").strip()
        if not instructions:
            raise CostumeWizardError("Enter refinement instructions.")
        with self._lock(session_id):
            session = self._read(session_id)
            if "sections" in session:
                raise CostumeWizardError("Refine the affected interview section.")
            if session.get("status") == "ABANDONED":
                raise CostumeWizardError("An abandoned costume wizard draft cannot be refined.")
            if session.get("revision_id") != expected_revision:
                raise CostumeWizardError("This draft changed. Reload it before refining.")
            session.update(status="REFINING", job={"kind": "refine", "status": "RUNNING", "error": ""}, updated_at=self._now())
            self._write(session_id, session)
        self._submit(session_id, "refine", self._refine_job, session_id, expected_revision, instructions)
        return self.get_session(session_id)

    def _refine_job(self, session_id: str, expected_revision: str, instructions: str) -> None:
        session = self._read(session_id)
        current_markdown = session.get("markdown") or ""
        review_images = list(session.get("image_paths") or [])
        latest_test = str(session.get("test_image_path") or "")
        if latest_test and Path(latest_test).is_file():
            review_images.append(latest_test)
        result = self._ask("Apply only these user-requested costume refinements to the current markdown. Preserve all metadata, "
                           "section markers, and unrelated text. Return the complete revised Markdown as JSON in a field named markdown.\n"
                           "User refinement: " + instructions + "\nCurrent markdown:\n" + current_markdown,
                           {"type": "object", "properties": {"markdown": {"type": "string"}},
                            "required": ["markdown"], "additionalProperties": False}, review_images, role="costume_template", model=session["model"])
        markdown = str(result.get("markdown") or "")
        errors = self._validate(markdown)
        with self._lock(session_id):
            current = self._read(session_id)
            if current.get("revision_id") != expected_revision:
                return
            current.update(markdown=markdown, revision_id=uuid4().hex, validation_errors=errors,
                           status="DRAFT_READY", refinements=[],
                           job={"kind": "refine", "status": "COMPLETE", "error": ""}, updated_at=self._now())
            self._write(session_id, current)

    def accept(self, session_id: str, expected_revision: str):
        with self._lock(session_id):
            session = self._read(session_id)
            if "sections" in session:
                self._check_section_edit(session, expected_revision)
                if session["validation_errors"]:
                    raise CostumeWizardError("Fix the interview validation errors before accepting.")
            if session.get("status") == "ABANDONED":
                raise CostumeWizardError("An abandoned costume wizard draft cannot be accepted.")
            if session.get("revision_id") != expected_revision:
                raise CostumeWizardError("This draft changed. Reload it before accepting.")
            errors = self._validate(session.get("markdown", ""))
            if errors:
                raise CostumeWizardError("Fix template validation errors before accepting: " + "; ".join(errors))
            result = self.app.create_costume(session["character"], session["phase"], session["name"], session["markdown"])
            session.update(status="ACCEPTED", accepted_path=result.costume.path, updated_at=self._now())
            self._write(session_id, session)
        return result

    def abandon(self, session_id: str) -> dict:
        with self._lock(session_id):
            session = self._read(session_id)
            if session.get("status") == "ACCEPTED":
                raise CostumeWizardError("An accepted costume cannot be abandoned.")
            session.update(status="ABANDONED", revision_id=uuid4().hex,
                           job={"kind": "", "status": "CANCELLED", "error": ""}, updated_at=self._now())
            self._write(session_id, session)
        return self.get_session(session_id)
