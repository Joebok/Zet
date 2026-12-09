"""Short, universe-owned question conversations with bounded provider context."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from PIL import Image

from zet.repositories.general_chat_repository import GeneralChatRepository
from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.workflow_storage import file_lock, validate_image

_CHAT_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-general-chat")


class GeneralChatService:
    MAX_EXCHANGES = 6
    MAX_TEXT = 8000
    MAX_IMAGES = 2
    MAX_IMAGE_BYTES = 8 * 1024 * 1024
    CONTEXT = 8192
    OUTPUT = 1024
    IMAGE_ESTIMATE = 2048
    SAFETY = 512

    def __init__(self, app, *, recover_active=True):
        self.app = app
        self.universe_id = app.universe_id
        self.root = app.path_service.state_path("GeneralChat")
        self.repo = GeneralChatRepository(self.root, self.universe_id)
        if recover_active:
            self._recover_active_turn()

    def _recover_active_turn(self):
        with self.repo.lock():
            value = self.repo.read()
            if value.get("active"):
                turn = next((item for item in value["messages"] if item.get("id") == value["active"].get("turn_id")), None)
                if turn:
                    turn.update(status="FAILED", error="The Zet process stopped before saving the answer. Review the result before retrying.")
                value["active"] = None
                value["revision"] += 1
                self.repo.write(value)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _limits(self, value, draft="", image_count=0, model=None, context_bytes=0):
        messages = value.get("messages", [])
        done = sum(item.get("role") == "assistant" for item in messages)
        chars = sum(len(item.get("content", "")) for item in messages) + len(draft)
        images = sum(len(item.get("images", [])) for item in messages) + image_count
        model = model or self.settings(value)["model"]
        local = not model.startswith("codex:")
        text = "\n".join(item.get("content", "") for item in messages) + "\n" + draft
        context_total = sum(len(json.dumps(item.get("authoring_context", {}).get("context", {}), ensure_ascii=False).encode()) for item in messages) + context_bytes
        instructions = self._instructions(model, any(item.get("authoring_context", {}).get("context") for item in messages) or context_bytes > 2)
        message_bytes = sum(len(item.get("content", "").encode("utf-8")) for item in messages) + len(draft.encode("utf-8")) + context_total
        instruction_bytes = len(instructions.encode("utf-8"))
        image_reserve = images * self.IMAGE_ESTIMATE
        overhead = (images + len(messages) + 1) * 8
        local_reserve = 512 if local else 0
        estimate = instruction_bytes + message_bytes + image_reserve + self.OUTPUT + self.SAFETY + overhead + local_reserve
        reason = ("This chat has six replies. Clear chat to start fresh." if done >= self.MAX_EXCHANGES else
                  "Chat text exceeds 8,000 characters. Shorten the question or clear chat." if chars > self.MAX_TEXT else
                  "This chat already has two images. Remove the new attachment." if images > self.MAX_IMAGES else
                  "Estimated local context exceeds 8,192 tokens. Clear chat to start fresh." if local and estimate > self.CONTEXT else "")
        return {"exchanges": done, "max_exchanges": self.MAX_EXCHANGES,
                "characters": chars, "max_characters": self.MAX_TEXT,
                "images": images, "max_images": self.MAX_IMAGES,
                "estimated_context": estimate if local else None, "workspace_context_bytes": context_total,
                "estimate_breakdown": {"instructions": instruction_bytes, "messages_and_workspace": message_bytes,
                                       "images": image_reserve, "output": self.OUTPUT,
                                       "safety": self.SAFETY, "message_overhead": overhead,
                                       "local_reserve": local_reserve},
                "max_context": self.CONTEXT if local else None,
                "estimate_basis": "Prepared system and message UTF-8 bytes + 2,048/image + 8/message + 1,024 reply + 512 safety",
                "reason": reason, "warning": done >= 5 or chars >= 6000 or (local and estimate >= 6144),
                "near_limit": chars >= 7200 or (local and estimate >= 7373)}

    @staticmethod
    def _instructions(model, scoped):
        from zet.services.llm_skill_service import prepare_instructions
        context = {"task_profile": "scoped-consultation-v1"} if scoped else {}
        return prepare_instructions("general_chat", model, "Answer the user's question concisely.", context)["system"]

    def settings(self, value=None):
        value = value or self.repo.read()
        settings_path = self.root / "settings.json"
        try:
            settings = json.loads(settings_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            settings = {"version": 1, "universe_id": self.universe_id, "model": "codex:gpt-6-luna"}
        if settings.get("universe_id") != self.universe_id:
            raise ValueError("Chat settings belong to another universe.")
        return settings

    def detail(self, draft="", image_count=0):
        value = self.repo.read()
        settings = self.settings(value)
        messages = [{**{key: item[key] for key in ("id", "role", "content", "created_at", "status", "error") if key in item},
                     "images": [{"id": image["id"], "name": image["name"]} for image in item.get("images", [])]}
                    for item in value["messages"]]
        return {"universe_id": self.universe_id, "generation": value["generation"],
                "revision": value["revision"], "model": settings["model"], "messages": messages,
                "active": value.get("active"), "local_chat_configured": bool(self.app.config.ai_proxy_http_base_url),
                "limits": self._limits(value, draft, image_count)}

    def set_model(self, model):
        model = str(model or "").strip()
        if not model:
            raise ValueError("Choose a model.")
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
            model, required=["vision"] if self.repo.read().get("messages") and any(x.get("images") for x in self.repo.read()["messages"]) else ["text"])
        settings = {"version": 1, "universe_id": self.universe_id, "model": model}
        with file_lock(self.root / ".settings.lock"):
            from zet.services.atomic_file_service import write_json_atomic
            write_json_atomic(self.root / "settings.json", settings)
        return self.detail()

    def send(self, text, *, image_bytes=b"", image_name="", operation_id="", context=None):
        text = str(text or "").strip()
        if not text:
            raise ValueError("Enter a question.")
        if not self.settings()["model"].startswith("codex:") and not self.app.config.ai_proxy_http_base_url:
            raise ValueError("Configure the AI_Proxy HTTP address in Config before using a local chat model.")
        if len(image_bytes) > self.MAX_IMAGE_BYTES:
            raise ValueError("Images must be 8 MiB or smaller.")
        image = None
        if image_bytes:
            validate_image(image_bytes)
            folder = self.root / "attachments"
            folder.mkdir(parents=True, exist_ok=True)
            image_id = uuid4().hex
            path = folder / f"{image_id}.png"
            from io import BytesIO
            with Image.open(BytesIO(image_bytes)) as source:
                source.load()
                source.thumbnail((1024, 1024))
                source.convert("RGB").save(path, format="PNG", optimize=True)
            original = folder / f"{image_id}.source"
            write_bytes_atomic(original, image_bytes)
            image = {"id": image_id, "name": Path(image_name or "image.png").name,
                     "path": path.relative_to(self.root).as_posix(),
                     "source": original.relative_to(self.root).as_posix(),
                     "sha256": hashlib.sha256(image_bytes).hexdigest()}
        with self.repo.lock():
            value = self.repo.read()
            if operation_id and any(item.get("operation_id") == operation_id for item in value["messages"]):
                return self.detail()
            if value.get("active"):
                raise ValueError("Wait for the current reply before sending another question.")
            context_data = context or {"context": {}, "summary": {"scope": "No workspace context", "basis": "none"}, "digest": ""}
            context_bytes = len(json.dumps(context_data.get("context", {}), ensure_ascii=False).encode())
            limits = self._limits(value, text, int(bool(image)), context_bytes=context_bytes)
            if limits["reason"]:
                raise ValueError(limits["reason"])
            model = self.settings(value)["model"]
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
                model, required=["vision"] if image or any(x.get("images") for x in value["messages"]) else ["text"])
            turn = {"id": uuid4().hex, "role": "user", "content": text, "images": [image] if image else [], "authoring_context": context_data,
                    "created_at": self._now(), "status": "QUEUED", "operation_id": operation_id}
            value["messages"].append(turn)
            value["active"] = {"turn_id": turn["id"], "generation": value["generation"], "attempt_id": uuid4().hex,
                               "model": model, "status": "QUEUED", "created_at": self._now()}
            value["revision"] += 1
            self.repo.write(value)
        self.dispatch(value["active"])
        return self.detail()

    def dispatch(self, active):
        _CHAT_POOL.submit(self._run, active)

    def _run(self, active):
        try:
            app = self.app
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            from zet.services.ai_job_service import AIExecutionError
            value = self.repo.read()
            user = next(item for item in value["messages"] if item["id"] == active["turn_id"])
            context = [item for item in value["messages"] if item.get("status") == "COMPLETE" or item["id"] == active["turn_id"]]
            images = [self.root / image["path"] for item in context for image in item.get("images", [])]
            model = active["model"]
            if model.startswith("codex:"):
                paths = app.ai_proxy_service.ai_proxy_path_service
                job_id = "CHAT_" + uuid4().hex
                messages = []
                for item in context:
                    scoped = item.get("authoring_context")
                    body = item["content"] + ("\n\nZet authoring context (" + scoped.get("summary", {}).get("basis", "") + "): " + json.dumps(scoped.get("context", {}), ensure_ascii=False) if scoped and scoped.get("context") else "")
                    messages.append({"role": item["role"], "content": body})
                prepared = __import__("zet.services.llm_skill_service", fromlist=["prepare_instructions"]).prepare_instructions(
                    "general_chat", model, "Answer the user's question concisely.",
                    {"task_profile": "scoped-consultation-v1"} if user.get("authoring_context", {}).get("context") else {})
                prompt = "Conversation:\n" + "\n".join(f"{x['role']}: {x['content']}" for x in messages)
                paths.jobs.submit_text(model, prepared["system"], prompt, images=images,
                    job_id=job_id, consumer="zet-general-chat", task_type="general_chat",
                    owner={"chat_turn_id": active["turn_id"], "chat_generation": active["generation"], "chat_attempt_id": active.get("attempt_id")},
                    role="general_chat", render_context={"task_profile": "scoped-consultation-v1"} if user.get("authoring_context", {}).get("context") else {})
                deadline = __import__("time").monotonic() + 7500
                while __import__("time").monotonic() < deadline:
                    result = paths.jobs.result(job_id)
                    if result:
                        self.apply(active, result[0].decode("utf-8"))
                        paths.jobs.finish(job_id)
                        return
                    __import__("time").sleep(2)
                raise TimeoutError("The AI answer is still pending. Reopen Chat to check again.")
            from zet.services.ai_proxy_http_service import AIProxyHttpService
            service = AIProxyHttpService(app.config.ai_proxy_http_base_url)
            settings = self.settings(value)
            messages = []
            for item in context:
                message = {"role": item["role"], "content": item["content"]}
                if item.get("images"):
                    message["images"] = [base64.b64encode((self.root / image["path"]).read_bytes()).decode("ascii") for image in item["images"]]
                messages.append(message)
            for item, message in zip(context, messages):
                scoped = item.get("authoring_context")
                if scoped and scoped.get("context"):
                    message["content"] += "\n\nZet authoring context (" + scoped.get("summary", {}).get("basis", "") + "): " + json.dumps(scoped["context"], ensure_ascii=False)
            prepared = service.prepare_chat(model, messages, role="general_chat",
                context={"task_profile": "scoped-consultation-v1"} if user.get("authoring_context", {}).get("context") else {},
                base_system="Answer the user's question concisely.")
            prepared["model"] = model
            prepared["created_at"] = self._now()
            prepared["images"] = [{"id": image["id"], "sha256": image["sha256"]}
                                   for item in context for image in item.get("images", [])]
            evidence_root = self.root / "attempts"
            evidence_root.mkdir(parents=True, exist_ok=True)
            evidence = {key: value for key, value in prepared.items() if key != "messages"}
            evidence["messages"] = [{key: value for key, value in message.items() if key != "images"}
                                    for message in prepared["messages"]]
            write_json_atomic(evidence_root / f"{active['turn_id']}-{active.get('attempt_id','legacy')}.json", evidence)
            answer, evidence = service.chat(model, messages, prepared=prepared)
            evidence["llm_guidance"] = prepared["llm_guidance"]
            self.apply(active, answer, evidence)
        except Exception as exc:
            self.fail(active, str(exc))

    def apply(self, active, answer, evidence=None):
        from zet.services.atomic_file_service import write_json_atomic
        with self.repo.lock():
            value = self.repo.read()
            if value["generation"] != active["generation"] or not value.get("active") or value["active"]["turn_id"] != active["turn_id"] or (active.get("attempt_id") and value["active"].get("attempt_id") != active["attempt_id"]):
                return False
            user = next(item for item in value["messages"] if item["id"] == active["turn_id"])
            user["status"] = "COMPLETE"
            assistant = {"id": uuid4().hex, "role": "assistant", "content": answer,
                         "images": [], "created_at": self._now(), "status": "COMPLETE"}
            value["messages"].append(assistant)
            value["active"] = None
            value["revision"] += 1
            self.repo.write(value)
            if evidence:
                write_json_atomic(self.root / "evidence" / f"{active['turn_id']}.json", evidence)
        return True

    def fail(self, active, error):
        with self.repo.lock():
            value = self.repo.read()
            if value["generation"] != active["generation"] or not value.get("active") or value["active"]["turn_id"] != active["turn_id"] or (active.get("attempt_id") and value["active"].get("attempt_id") != active["attempt_id"]):
                return
            user = next(item for item in value["messages"] if item["id"] == active["turn_id"])
            user.update(status="FAILED", error=str(error)[:1000])
            value["active"] = None
            value["revision"] += 1
            self.repo.write(value)

    def clear(self):
        with self.repo.lock():
            value = self.repo.read()
            value.update(generation=value["generation"] + 1, messages=[], active=None, revision=value["revision"] + 1)
            self.repo.write(value)
        return self.detail()

    def retry(self, turn_id):
        if not self.settings()["model"].startswith("codex:") and not self.app.config.ai_proxy_http_base_url:
            raise ValueError("Configure the AI_Proxy HTTP address in Config before using a local chat model.")
        with self.repo.lock():
            value = self.repo.read()
            turn = next((item for item in value["messages"] if item["id"] == turn_id and item["role"] == "user"), None)
            if not turn or turn.get("status") != "FAILED":
                raise ValueError("Only a failed question can be retried.")
            if self._limits(value)["reason"]:
                raise ValueError(self._limits(value)["reason"])
            active = {"turn_id": turn_id, "generation": value["generation"], "attempt_id": uuid4().hex, "model": self.settings(value)["model"]}
            turn.update(status="QUEUED", error="")
            value["active"] = active
            value["revision"] += 1
            self.repo.write(value)
        self.dispatch(active)
        return self.detail()
