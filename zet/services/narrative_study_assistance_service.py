"""Durable, reviewed LLM proposals for universe-owned narrative studies."""
from copy import deepcopy
import hashlib
import json
from uuid import uuid4

from zet.services.ai_workflow_service import AIWorkflowService
from zet.services.llm_role_service import resolve_role_model


class NarrativeStudyAssistanceService:
    MAX_TURNS = 8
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
        return deepcopy(study.get("assistance") or {"status": "IDLE", "revision": 0, "turns": 0})

    def start(self, study_id, data):
        if not isinstance(data, dict) or set(data) - {"universe_id", "study_revision", "fields", "direction", "model"}:
            raise ValueError("Study interview contains unsupported fields.")
        if data.get("universe_id") != self.app.universe_id:
            raise ValueError("Study interview belongs to another universe.")
        fields = data.get("fields")
        snapshot = self.studies.context_snapshot(study_id, fields)
        study = self.studies.get_study(study_id)
        if study["revision"] != data.get("study_revision"):
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Study changed. Reload before starting.")
        direction = str(data.get("direction") or "").strip()
        if not direction or len(direction.encode()) > 8192:
            raise ValueError("Enter direction of up to 8 KiB.")
        model = str(data.get("model") or resolve_role_model(self.app.config, "narrative_study"))
        session = {"version": 1, "id": uuid4().hex, "status": "RUNNING", "revision": 1, "turns": 1,
                   "study_revision": study["revision"], "fields": fields, "direction": direction,
                   "model": model, "snapshot": snapshot, "attempt_id": uuid4().hex,
                   "questions": [], "proposals": [], "dispositions": []}
        self._save_session(study_id, session, study["revision"])
        self._submit(study_id, session)
        return deepcopy(session)

    def _save_session(self, study_id, session, expected):
        with self.repository.lock():
            study = self.repository.read(study_id)
            if study["revision"] != expected:
                from zet.services.narrative_study_service import NarrativeStudyConflict
                raise NarrativeStudyConflict("Study changed before the interview could be saved.")
            study["assistance"] = session
            self.repository.write(study)

    def _submit(self, study_id, session):
        workflow = AIWorkflowService(self.app)
        key = "narrative_study_" + session["attempt_id"]
        if any((root / f"{key}.json").is_file() for root in (workflow.root, workflow.local_root)):
            return
        workflow.submit(self.run_turn, [study_id, session["id"], session["attempt_id"]], service="narrative_study",
                        key=key, owner={"study_id": study_id, "session_id": session["id"], "attempt_id": session["attempt_id"]})

    def run_turn(self, study_id, session_id, attempt_id):
        from zet.services.ai_workflow_service import AIPending
        from zet.services.llm_skill_service import prepare_instructions
        study = self.studies.get_study(study_id)
        session = study.get("assistance") or {}
        if (study["revision"] != session.get("study_revision") or session.get("id") != session_id
                or session.get("attempt_id") != attempt_id or session.get("status") != "RUNNING"):
            return
        prompt = json.dumps({"study": session["snapshot"], "direction": session["direction"],
                             "answers": session.get("answers", []), "instructions":
                             "Ask up to three material questions when intent is unclear. Otherwise propose complete replacements only for selected fields. Do not infer facts from images or names. Return empty questions when proposing; reasons must be concise."}, ensure_ascii=False)
        guidance = prepare_instructions("narrative_study", session["model"], "Develop the author's narrative study.",
                                        {"task_profile": "study-edit-v1"}, self.SCHEMA)
        guidance["llm_guidance"]["prompt_sha256"] = hashlib.sha256(prompt.encode()).hexdigest()
        session_root = self.repository.path(study_id).parent / "assistance" / session_id / attempt_id
        session_root.mkdir(parents=True, exist_ok=True)
        prepared = {"model": session["model"], "role": "narrative_study", "context": {"task_profile": "study-edit-v1"},
                    "study_revision": session["study_revision"], "prompt": prompt, "system": guidance["system"],
                    "schema": self.SCHEMA, "llm_guidance": guidance["llm_guidance"]}
        request_path = session_root / "request.json"
        if request_path.exists():
            prepared = json.loads(request_path.read_text(encoding="utf-8"))
            prompt, guidance["system"] = prepared["prompt"], prepared["system"]
            guidance["llm_guidance"] = prepared["llm_guidance"]
        else:
            from zet.services.atomic_file_service import write_json_atomic
            write_json_atomic(request_path, prepared)
        try:
            result, _ = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                session["model"], guidance["system"], prompt, self.SCHEMA,
                role="narrative_study", render_context={"task_profile": "study-edit-v1"},
                prepared_guidance=guidance["llm_guidance"], owner={"study_id": study_id, "session_id": session_id,
                "attempt_id": attempt_id}, task_type="narrative_study", options={"num_ctx": 8192, "num_predict": 2048})
        except AIPending:
            raise
        questions, proposals = result.get("questions"), result.get("proposals")
        allowed = set(session["fields"])
        if (not isinstance(questions, list) or not isinstance(proposals, list) or bool(questions) == bool(proposals)
                or len(questions) > 3 or len(proposals) > 10
                or any(not isinstance(q, str) or not q.strip() for q in questions)):
            raise ValueError("The study interview returned an invalid question or proposal stage.")
        rows, seen = [], set()
        for item in proposals:
            field, value, reason = item.get("field"), item.get("value"), item.get("reason")
            if field not in allowed or field in seen or not all(isinstance(x, str) and x.strip() for x in (value, reason)) or len(value.encode()) > 16384:
                raise ValueError("The study interview returned an invalid or unselected field proposal.")
            seen.add(field)
            rows.append({"id": uuid4().hex, "field": field, "value": value, "reason": reason})
        if not questions and not rows:
            raise ValueError("The study interview returned no questions or proposals.")
        with self.repository.lock():
            current = self.repository.read(study_id)
            live = current.get("assistance") or {}
            if current["revision"] != session["study_revision"] or live.get("attempt_id") != attempt_id or live.get("status") != "RUNNING":
                return
            live.update(status="QUESTIONS" if questions else "REVIEW", revision=live["revision"] + 1,
                        questions=questions, proposals=rows)
            from zet.services.atomic_file_service import write_json_atomic
            write_json_atomic(session_root / "result.json", {"questions": questions, "proposals": rows})
            self.repository.write(current)

    def answer(self, study_id, data):
        session = self.detail(study_id)
        if session.get("status") != "QUESTIONS" or data.get("session_revision") != session.get("revision"):
            from zet.services.narrative_study_service import NarrativeStudyConflict
            raise NarrativeStudyConflict("Study questions changed. Reload before answering.")
        answers = data.get("answers") if isinstance(data, dict) else None
        if not isinstance(answers, list) or len(answers) != len(session["questions"]) or any(not isinstance(x, str) or len(x.encode()) > 8192 for x in answers):
            raise ValueError("Answer each question or leave it explicitly unknown.")
        study = self.studies.get_study(study_id)
        if session.get("turns", 0) >= self.MAX_TURNS:
            raise ValueError("This study interview reached eight turns. Start a new session to continue.")
        session.update(status="RUNNING", revision=session["revision"] + 1, turns=session.get("turns", 0) + 1,
                        answers=answers, attempt_id=uuid4().hex)
        self._save_session(study_id, session, study["revision"])
        self._submit(study_id, session)
        return session

    def cancel(self, study_id):
        with self.repository.lock():
            study = self.repository.read(study_id)
            session = study.get("assistance") or {"revision": 0}
            session.update(status="IDLE", revision=session.get("revision", 0) + 1, attempt_id="", proposals=[], questions=[])
            study["assistance"] = session
            self.repository.write(study)
        AIWorkflowService(self.app).cancel_matching(lambda row: row.get("service") == "narrative_study" and row.get("owner", {}).get("study_id") == study_id)
        return deepcopy(session)
