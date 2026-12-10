"""Durable, reviewed LLM proposals for universe-owned narrative studies."""
from copy import deepcopy
from contextlib import contextmanager
import hashlib
import json
from uuid import uuid4

from zet.services.ai_workflow_service import AIWorkflowService
from zet.services.llm_role_service import resolve_role_model


class NarrativeStudyAssistanceService:
    MAX_TURNS = 8
    MAX_ANSWERS = 8
    MAX_SESSION_BYTES = 128 * 1024
    MAX_CONTEXT_BYTES = 48 * 1024
    MAX_REQUEST_BYTES = 96 * 1024
    OPTIONS = {"num_ctx": 8192, "num_predict": 2048}
    SCHEMA = {"type": "object", "properties": {
        "questions": {"type": "array", "maxItems": 3, "items": {"type": "string"}},
        "proposals": {"type": "array", "maxItems": 10, "items": {"type": "object", "properties": {
            "field": {"type": "string"}, "value": {"type": "string"}, "reason": {"type": "string"}},
            "required": ["field", "value", "reason"], "additionalProperties": False}}},
        "required": ["questions", "proposals"], "additionalProperties": False}

    def __init__(self, app):
        self.app = app
        self.studies = app.narrative_study_service
        self.repository = self.studies.repository

    def detail(self, study_id):
        study = self.studies.get_study(study_id)
        session = study.get("assistance") or {"version": 2, "status": "IDLE", "revision": 0, "turns": 0}
        if (not isinstance(session, dict) or session.get("version") not in {1, 2}
                or session.get("status") not in {"IDLE", "RUNNING", "QUESTIONS", "REVIEW", "FAILED", "STALE", "COMPLETE"}
                or type(session.get("revision")) is not int or session["revision"] < 0
                or type(session.get("turns")) is not int or not 0 <= session["turns"] <= self.MAX_TURNS
                or not isinstance(session.get("questions", []), list)
                or not isinstance(session.get("proposals", []), list)):
            raise ValueError("Saved study interview state is malformed or unsupported.")
        if session.get("status") in {"RUNNING", "QUESTIONS", "REVIEW", "FAILED", "STALE", "COMPLETE"}:
            if (not isinstance(session.get("id"), str) or len(session["id"]) != 32
                    or not isinstance(session.get("study_revision"), int)
                    or not isinstance(session.get("fields"), list)
                    or not isinstance(session.get("model"), str)):
                raise ValueError("Saved study interview identity or frozen inputs are incomplete.")
        return deepcopy(session)

    @staticmethod
    def _json_bytes(value):
        return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

    def _prepare(self, study, session):
        """Freeze the complete provider input before making a session active."""
        from zet.services.llm_skill_service import prepare_instructions

        context = {"task_profile": "study-edit-v1"}
        prompt_data = {
            "study": session["snapshot"],
            "direction": session["direction"],
            "answers": session.get("answers", []),
            "instructions": ("Ask up to three material questions when intent is unclear. "
                             "Otherwise propose complete replacements only for selected fields. "
                             "Do not infer facts from images or names. Return empty questions and "
                             "proposals when the selected fields need no changes; reasons must be concise.")}
        prompt = json.dumps(prompt_data, ensure_ascii=False, separators=(",", ":"))
        guidance = prepare_instructions("narrative_study", session["model"],
                                        "Develop the author's narrative study.", context, self.SCHEMA)
        guidance["llm_guidance"]["prompt_sha256"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        prepared = {"version": 1, "model": session["model"], "role": "narrative_study",
                    "context": context, "study_revision": study["revision"], "prompt": prompt,
                    "system": guidance["system"], "schema": deepcopy(self.SCHEMA),
                    "options": deepcopy(self.OPTIONS), "llm_guidance": guidance["llm_guidance"]}
        if self._json_bytes(prepared) > self.MAX_REQUEST_BYTES:
            raise ValueError("Prepared study request exceeds the 96 KiB limit. Select fewer fields.")
        return prepared

    def _request_path(self, study_id, session_id, attempt_id):
        return (self.repository.path(study_id).parent / "assistance" / session_id / attempt_id / "request.json")

    def start(self, study_id, data):
        allowed = {"universe_id", "study_revision", "fields", "direction", "model"}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError("Study interview contains unsupported fields.")
        if data.get("universe_id") != self.app.universe_id:
            raise ValueError("Study interview belongs to another universe.")
        study = self.studies.get_study(study_id)
        if study["revision"] != data.get("study_revision"):
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Study changed. Reload before starting.")
        fields = data.get("fields")
        snapshot = self.studies.context_snapshot(study_id, fields)
        if snapshot["revision"] != study["revision"]:
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Study changed while preparing the interview. Reload before starting.")
        if self._json_bytes(snapshot) > self.MAX_CONTEXT_BYTES:
            raise ValueError("Selected study context exceeds 48 KiB. Select fewer fields.")
        direction = data.get("direction")
        if not isinstance(direction, str) or not direction.strip() or len(direction.encode("utf-8")) > 8192:
            raise ValueError("Enter direction of up to 8 KiB.")
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        model = data.get("model") or resolve_role_model(self.app.config, "narrative_study")
        if not isinstance(model, str):
            raise ValueError("Choose an available text model.")
        AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(model, required=["text"])
        session = {"version": 2, "id": uuid4().hex, "status": "RUNNING", "revision": 1, "turns": 1,
                   "study_revision": study["revision"], "fields": list(fields), "direction": direction.strip(),
                   "model": model, "snapshot": snapshot, "attempt_id": uuid4().hex,
                   "answers": [], "questions": [], "proposals": [], "dispositions": [], "error": ""}
        prepared = self._prepare(study, session)
        self._write_attempt(study_id, session, prepared)
        previous = self._save_session(study_id, session, study["revision"], expected_session=study.get("assistance"))
        if previous and previous.get("id"):
            AIWorkflowService(self.app).cancel_matching(
                lambda row: row.get("service") == "narrative_study"
                and row.get("owner", {}).get("study_id") == study_id
                and row.get("owner", {}).get("session_id") == previous.get("id")
                and row.get("owner", {}).get("attempt_id") == previous.get("attempt_id"),
                reason="Narrative study interview was superseded.")
        self._submit(study_id, session)
        return deepcopy(session)

    def _write_attempt(self, study_id, session, prepared):
        from zet.services.atomic_file_service import write_json_atomic
        path = self._request_path(study_id, session["id"], session["attempt_id"])
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(path, prepared)

    def _save_session(self, study_id, session, expected_study_revision, *, expected_session):
        from zet.services.narrative_study_service import NarrativeStudyConflict
        with self.repository.lock():
            study = self.repository.read(study_id)
            live = study.get("assistance")
            if study["revision"] != expected_study_revision:
                raise NarrativeStudyConflict("Study changed before the interview could be saved.")
            if live != expected_session:
                raise NarrativeStudyConflict("Study interview changed. Reload before continuing.")
            if self._json_bytes(session) > self.MAX_SESSION_BYTES:
                raise ValueError("Study interview history exceeds 128 KiB. Start a new session.")
            if live and live.get("id") != session.get("id"):
                archive = list(study.get("assistance_archive", []))
                archive.append(deepcopy(live))
                study["assistance_archive"] = archive[-3:]
            study["assistance"] = session
            self.repository.write(study)
            return deepcopy(live)

    def _submit(self, study_id, session):
        workflow = AIWorkflowService(self.app)
        key = "narrative_study_" + session["attempt_id"]
        if any((root / f"{key}.json").is_file() for root in (workflow.root, workflow.local_root)):
            workflow.resume()
            return
        workflow.submit(self.run_turn, [study_id, session["id"], session["attempt_id"]], service="narrative_study",
                        key=key, owner={"study_id": study_id, "session_id": session["id"], "attempt_id": session["attempt_id"]})

    def _assert_admission(self, study_id, session_id, attempt_id):
        from zet.services.narrative_study_service import NarrativeStudyConflict
        study = self.studies.get_study(study_id)
        session = study.get("assistance") or {}
        if (study["revision"] != session.get("study_revision") or session.get("id") != session_id
                or session.get("attempt_id") != attempt_id or session.get("status") != "RUNNING"):
            raise NarrativeStudyConflict("Study interview changed before request publication.")

    @contextmanager
    def admission(self, study_id, session_id, attempt_id):
        with self.repository.lock():
            self._assert_admission(study_id, session_id, attempt_id)
            yield

    def _fail(self, study_id, session_id, attempt_id, error):
        with self.repository.lock():
            try:
                study = self.repository.read(study_id)
            except (KeyError, ValueError):
                return
            session = study.get("assistance") or {}
            if session.get("id") != session_id or session.get("attempt_id") != attempt_id or session.get("status") != "RUNNING":
                return
            session.update(status="FAILED", revision=session["revision"] + 1,
                           error=str(error)[:2048])
            self.repository.write(study)

    def run_turn(self, study_id, session_id, attempt_id):
        from zet.services.ai_workflow_service import AIPending
        from zet.services.atomic_file_service import write_json_atomic
        self._assert_admission(study_id, session_id, attempt_id)
        session = self.detail(study_id)
        request_path = self._request_path(study_id, session_id, attempt_id)
        prepared = json.loads(request_path.read_text(encoding="utf-8"))
        if (prepared.get("version") != 1 or prepared.get("model") != session.get("model")
                or prepared.get("study_revision") != session.get("study_revision")
                or prepared.get("schema") != self.SCHEMA
                or self._json_bytes(prepared) > self.MAX_REQUEST_BYTES):
            raise ValueError("Saved study request is invalid or does not match its attempt.")
        guidance = prepared["llm_guidance"]
        if (guidance.get("role") != prepared["role"] or guidance.get("context") != prepared["context"]
                or guidance.get("system_sha256") != hashlib.sha256(prepared["system"].encode("utf-8")).hexdigest()
                or guidance.get("prompt_sha256") != hashlib.sha256(prepared["prompt"].encode("utf-8")).hexdigest()):
            raise ValueError("Saved study request guidance does not match its frozen input.")
        try:
            result, _ = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                prepared["model"], prepared["system"], prepared["prompt"], prepared["schema"],
                role=prepared["role"], render_context=prepared["context"],
                prepared_guidance=prepared["llm_guidance"], owner={"study_id": study_id, "session_id": session_id,
                "attempt_id": attempt_id}, task_type="narrative_study", options=prepared["options"])
            questions, rows = self._validate_result(result, session)
            with self.repository.lock():
                current = self.repository.read(study_id)
                live = current.get("assistance") or {}
                if (current["revision"] != session["study_revision"] or live.get("id") != session_id
                        or live.get("attempt_id") != attempt_id or live.get("status") != "RUNNING"):
                    return
                status = "QUESTIONS" if questions else "REVIEW" if rows else "COMPLETE"
                live.update(status=status, revision=live["revision"] + 1, questions=questions,
                            proposals=rows, error="")
                write_json_atomic(request_path.parent / "result.json", {"questions": questions, "proposals": rows})
                self.repository.write(current)
        except AIPending:
            raise
        except Exception as exc:
            self._fail(study_id, session_id, attempt_id, exc)
            raise

    @staticmethod
    def _validate_result(result, session):
        if not isinstance(result, dict) or set(result) != {"questions", "proposals"}:
            raise ValueError("The study interview returned an invalid response object.")
        questions, proposals = result["questions"], result["proposals"]
        if (not isinstance(questions, list) or not isinstance(proposals, list)
                or len(questions) > 3 or len(proposals) > 10
                or any(not isinstance(q, str) or not q.strip() or len(q.encode("utf-8")) > 4096 for q in questions)):
            raise ValueError("The study interview returned an invalid question or proposal stage.")
        if questions and proposals:
            raise ValueError("The study interview mixed its question and proposal stages.")
        allowed, seen, rows = set(session["fields"]), set(), []
        for item in proposals:
            if not isinstance(item, dict) or set(item) != {"field", "value", "reason"}:
                raise ValueError("The study interview returned a malformed proposal.")
            field, value, reason = item["field"], item["value"], item["reason"]
            if (not isinstance(field, str) or field not in allowed or field in seen
                    or not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > 16384
                    or not isinstance(reason, str) or not reason.strip() or len(reason.encode("utf-8")) > 4096):
                raise ValueError("The study interview returned an invalid or unselected field proposal.")
            seen.add(field)
            rows.append({"id": uuid4().hex, "field": field, "value": value, "reason": reason})
        if NarrativeStudyAssistanceService._json_bytes({"questions": questions, "proposals": rows}) > 64 * 1024:
            raise ValueError("The study interview response exceeds 64 KiB.")
        return questions, rows

    def answer(self, study_id, data):
        if not isinstance(data, dict) or set(data) - {"session_revision", "answers"}:
            raise ValueError("Study answers contain unsupported fields.")
        study = self.studies.get_study(study_id)
        session = study.get("assistance") or {}
        if session.get("status") != "QUESTIONS" or data.get("session_revision") != session.get("revision"):
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Study questions changed. Reload before answering.")
        answers = data.get("answers")
        if (not isinstance(answers, list) or len(answers) != len(session["questions"])
                or any(not isinstance(x, str) or len(x.encode("utf-8")) > 8192 for x in answers)
                or sum(len(x.encode("utf-8")) for x in answers) > 16384):
            raise ValueError("Answer each question or leave it explicitly unknown; total answers are limited to 16 KiB.")
        if session.get("turns", 0) >= self.MAX_TURNS:
            raise ValueError("This study interview reached eight turns. Start a new session to continue.")
        updated = deepcopy(session)
        answers_history = list(updated.get("answers", []))
        answers_history.append({"turn": updated["turns"], "questions": list(updated["questions"]), "answers": answers})
        if len(answers_history) > self.MAX_ANSWERS:
            raise ValueError("Study interview answer history exceeded its limit. Start a new session.")
        updated.update(version=2, status="RUNNING", revision=session["revision"] + 1, turns=session["turns"] + 1,
                       answers=answers_history, questions=[], proposals=[], error="", attempt_id=uuid4().hex)
        prepared = self._prepare(study, updated)
        self._write_attempt(study_id, updated, prepared)
        self._save_session(study_id, updated, study["revision"], expected_session=session)
        self._submit(study_id, updated)
        return deepcopy(updated)

    def retry(self, study_id, data):
        if not isinstance(data, dict) or set(data) - {"session_revision", "attempt_id"}:
            raise ValueError("Study retry contains unsupported fields.")
        study = self.studies.get_study(study_id)
        session = study.get("assistance") or {}
        if (session.get("status") != "FAILED" or data.get("session_revision") != session.get("revision")
                or data.get("attempt_id") != session.get("attempt_id")):
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Failed study attempt changed. Reload before retrying.")
        old_path = self._request_path(study_id, session["id"], session["attempt_id"])
        prepared = json.loads(old_path.read_text(encoding="utf-8"))
        updated = deepcopy(session)
        updated.update(version=2, status="RUNNING", revision=session["revision"] + 1, attempt_id=uuid4().hex, error="",
                       questions=[], proposals=[])
        self._write_attempt(study_id, updated, prepared)
        self._save_session(study_id, updated, study["revision"], expected_session=session)
        self._submit(study_id, updated)
        return deepcopy(updated)

    def cancel(self, study_id, data):
        if not isinstance(data, dict) or set(data) - {"session_revision", "attempt_id", "session_id"}:
            raise ValueError("Study cancellation contains unsupported fields.")
        with self.repository.lock():
            study = self.repository.read(study_id)
            session = study.get("assistance") or {"revision": 0}
            if (data.get("session_revision") != session.get("revision")
                    or data.get("attempt_id") != session.get("attempt_id")
                    or data.get("session_id") != session.get("id")):
                from zet.services.narrative_study_service import NarrativeStudyConflict
                raise NarrativeStudyConflict("Study interview changed. Reload before cancelling.")
            old_id, old_attempt = session.get("id"), session.get("attempt_id")
            session.update(version=2, status="IDLE", revision=session.get("revision", 0) + 1, attempt_id="",
                           proposals=[], questions=[], error="")
            study["assistance"] = session
            self.repository.write(study)
        AIWorkflowService(self.app).cancel_matching(
            lambda row: row.get("service") == "narrative_study"
            and row.get("owner", {}).get("study_id") == study_id
            and row.get("owner", {}).get("session_id") == old_id
            and row.get("owner", {}).get("attempt_id") == old_attempt,
            reason="Narrative study interview was cancelled.")
        return deepcopy(session)
