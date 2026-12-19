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

    def _limits(self, value, draft="", image_count=0, model=None, context_bytes=0, prepared=None):
        messages = value.get("messages", [])
        done = sum(item.get("role") == "assistant" for item in messages)
        chars = sum(len(item.get("content", "")) for item in messages) + len(draft)
        images = sum(len(item.get("images", [])) for item in messages) + image_count
        model = model or self.settings(value)["model"]
        local = not model.startswith("codex:")
        context_total = sum(len(json.dumps(item.get("authoring_context", {}).get("context", {}), ensure_ascii=False).encode()) for item in messages) + context_bytes
        if prepared:
            context_total = prepared["workspace_context_bytes"]
            instruction_bytes = prepared["instruction_bytes"]
            message_bytes = prepared["message_bytes"]
            overhead = prepared["message_overhead"]
            image_reserve = prepared["image_reserve"]
            local_reserve = prepared["local_reserve"]
            estimate = prepared["estimated_context"]
        else:
            instruction_bytes = 0
            message_bytes = sum(len(item.get("content", "").encode("utf-8")) for item in messages) + len(draft.encode("utf-8")) + context_total
            image_reserve = images * self.IMAGE_ESTIMATE
            overhead = (images + len(messages) + 1) * 8
            local_reserve = 512 if local else 0
            estimate = message_bytes + image_reserve + self.OUTPUT + self.SAFETY + overhead + local_reserve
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
                "estimate_basis": "Prepared system and serialized provider messages + image, output, safety and framing allowances",
                "reason": reason, "warning": done >= 5 or chars >= 6000 or (local and estimate >= 6144),
                "near_limit": chars >= 7200 or (local and estimate >= 7373)}

    def _prepare_attempt(self, value, active):
        from zet.services.llm_skill_service import prepare_instructions
        messages = value.get("messages", [])
        index = next((i for i, item in enumerate(messages) if item.get("id") == active.get("turn_id")), -1)
        if index < 0:
            raise ValueError("The question to prepare is no longer in this chat.")
        prefix = messages[:index + 1]
        active_context = (prefix[-1].get("authoring_context") or {}).get("context") or {}
        snapshot = prefix[-1].get("authoring_context") or {}
        strict = (active_context.get("purpose") in {"story_discussion", "scene_planning", "target_authoring"}
                  or active_context.get("kind") == "narrative_diagnostic")
        key = "digest" if strict else "scope_key"
        # A retried older turn can finish after a later question. Pair answers by
        # turn ID; records from before reply_to use their original adjacency.
        replies = {}
        last_question = None
        for item in messages:
            if item["role"] == "user":
                last_question = item["id"]
            elif item["role"] == "assistant":
                replies[item.get("reply_to", last_question)] = item
        preceding = []
        for previous in reversed([item for item in prefix[:-1] if item["role"] == "user"]):
            if not snapshot.get(key) or (previous.get("authoring_context") or {}).get(key) != snapshot[key]:
                break
            preceding.append(previous)
        scoped_messages = []
        for question in reversed(preceding):
            scoped_messages.append(question)
            if question["id"] in replies:
                scoped_messages.append(replies[question["id"]])
        prefix = scoped_messages + [prefix[-1]]
        provider_messages, image_refs = [], []
        workspace_bytes = 0
        for item in prefix:
            content = item.get("content", "")
            scoped = item.get("authoring_context") or {}
            context = scoped.get("context") or {}
            if context:
                serialized = json.dumps(context, ensure_ascii=False, sort_keys=True)
                workspace_bytes += len(serialized.encode("utf-8"))
                content += f"\n\nZet authoring context ({scoped.get('summary', {}).get('basis', 'saved')}): {serialized}"
            message = {"role": item["role"], "content": content}
            for image in item.get("images", []):
                image_refs.append({"id": image["id"], "path": image["path"],
                                   "sha256": image.get("prepared_sha256", image["sha256"]),
                                   "source_sha256": image["sha256"], "message_index": len(provider_messages)})
            provider_messages.append(message)
        contexts = [((item.get("authoring_context") or {}).get("context") or {}) for item in prefix]
        study_context = any(context.get("kind") == "narrative_study" for context in contexts)
        diagnostic_context = any(context.get("kind") == "narrative_diagnostic" for context in contexts)
        scoped = any(bool(context) for context in contexts)
        profile = {}
        if scoped:
            profile["task_profile"] = ("narrative-diagnostic-consultation-v1" if diagnostic_context else
                                       "study-consultation-v1" if study_context else "scoped-consultation-v1")
        if active_context.get("template_kind"):
            profile["template_kind"] = active_context["template_kind"]
        guidance = prepare_instructions("general_chat", active["model"],
                                        "Answer the user's question concisely.", profile)
        prompt = "Conversation:\n" + "\n".join(f"{item['role']}: {item['content']}" for item in provider_messages)
        guidance["llm_guidance"]["prompt_sha256"] = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        image_count = len(image_refs)
        local = not active["model"].startswith("codex:")
        if local:
            wire_messages = ([{"role": "system", "content": guidance["system"]}] if guidance["system"] else []) + provider_messages
            payload = {"model": active["model"].removeprefix("ollama:"), "messages": wire_messages, "stream": False,
                       "options": {"num_ctx": self.CONTEXT, "num_predict": self.OUTPUT}}
            message_bytes = len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        else:
            message_bytes = len(prompt.encode("utf-8"))
        instruction_bytes = len(guidance["system"].encode("utf-8"))
        overhead = (len(provider_messages) + image_count + 1) * 8
        image_reserve = image_count * self.IMAGE_ESTIMATE
        local_reserve = 512 if local else 0
        estimate = instruction_bytes + message_bytes + image_reserve + self.OUTPUT + self.SAFETY + overhead + local_reserve
        return {"model": active["model"], "system": guidance["system"], "llm_guidance": guidance["llm_guidance"],
                "messages": provider_messages, "prompt": prompt, "images": image_refs,
                "exchanges": sum(item.get("role") == "assistant" for item in prefix),
                "characters": sum(len(item.get("content", "")) for item in prefix),
                "workspace_context_bytes": workspace_bytes, "instruction_bytes": instruction_bytes,
                "message_bytes": message_bytes, "message_overhead": overhead, "image_reserve": image_reserve,
                "local_reserve": local_reserve, "estimated_context": estimate, "created_at": self._now()}

    def _save_prepared_attempt(self, active, prepared):
        evidence_root = self.root / "attempts"
        evidence_root.mkdir(parents=True, exist_ok=True)
        path = evidence_root / f"{active['turn_id']}-{active['attempt_id']}.json"
        write_json_atomic(path, prepared)
        return path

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
                     "context_summary": item.get("authoring_context", {}).get("summary"),
                     "images": [{"id": image["id"], "name": image["name"]} for image in item.get("images", [])]}
                    for item in value["messages"]]
        active_limits = (value.get("active") or {}).get("limits")
        if (value.get("active") or {}).get("model") != settings["model"]:
            active_limits = None
        last_limits = value.get("last_attempt_limits") if value.get("last_attempt_limits_model") == settings["model"] else None
        limits = self._limits(value, draft, image_count, model=settings["model"])
        measured = active_limits or last_limits
        if measured:
            for key in ("estimated_context", "workspace_context_bytes", "estimate_breakdown"):
                limits[key] = measured[key]
        return {"universe_id": self.universe_id, "generation": value["generation"],
                "revision": value["revision"], "model": settings["model"], "messages": messages,
                "active": value.get("active"), "local_chat_configured": bool(self.app.config.ai_proxy_http_base_url),
                "limits": limits}

    def set_model(self, model):
        model = str(model or "").strip()
        if not model:
            raise ValueError("Choose a model.")
        from zet.services.ai_model_catalog_service import AIModelCatalogService
        AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
            model, required=["text"])
        settings = {"version": 1, "universe_id": self.universe_id, "model": model}
        with file_lock(self.root / ".settings.lock"):
            from zet.services.atomic_file_service import write_json_atomic
            write_json_atomic(self.root / "settings.json", settings)
        return self.detail()

    def _prepare_image(self, image_bytes, image_name):
        if len(image_bytes) > self.MAX_IMAGE_BYTES:
            raise ValueError("Images must be 8 MiB or smaller.")
        validate_image(image_bytes)
        from io import BytesIO
        buffer = BytesIO()
        with Image.open(BytesIO(image_bytes)) as source:
            source.load()
            source.thumbnail((1024, 1024))
            source.convert("RGB").save(buffer, format="PNG", optimize=True)
        image_id = uuid4().hex
        prepared = buffer.getvalue()
        image = {"id": image_id, "name": Path(image_name or "image.png").name,
                 "path": f"attachments/{image_id}.png", "source": f"attachments/{image_id}.source",
                 "sha256": hashlib.sha256(image_bytes).hexdigest(),
                 "prepared_sha256": hashlib.sha256(prepared).hexdigest()}
        return image, prepared, image_bytes

    def send(self, text, *, image_bytes=b"", image_name="", operation_id="", context=None, context_images=None):
        text = str(text or "").strip()
        if not text:
            raise ValueError("Enter a question.")
        if context is not None and not isinstance(context, dict):
            raise ValueError("Workspace context preview is invalid. Refresh the context before sending.")
        if not self.settings()["model"].startswith("codex:") and not self.app.config.ai_proxy_http_base_url:
            raise ValueError("Configure the AI_Proxy HTTP address in Config before using a local chat model.")
        with self.repo.lock():
            value = self.repo.read()
            if operation_id and any(item.get("operation_id") == operation_id for item in value["messages"]):
                return self.detail()
            if value.get("active"):
                raise ValueError("Wait for the current reply before sending another question.")
            offer = (context or {}).get("offer") if isinstance(context, dict) else None
            if offer is None:
                offer = {"kind": "none", "universe_id": self.universe_id}
            context_data = self.app.ask_context_service.preview(offer)
            supplied_digest = (context or {}).get("digest") if isinstance(context, dict) else None
            if context is not None and supplied_digest != context_data["digest"]:
                raise ValueError("Workspace context changed after preview. Refresh the context before sending.")
            references = [] if context_images is None else context_images
            if not isinstance(references, list) or len(references) > self.MAX_IMAGES or (references and image_bytes):
                raise ValueError("Choose up to two workspace images or one uploaded image.")
            if offer.get("kind") == "source_document" and image_bytes:
                raise ValueError("Choose images from the originating template workspace.")
            inputs = [(image_bytes, image_name)] if image_bytes else []
            seen = set()
            for reference in references:
                if not isinstance(reference, dict) or not isinstance(reference.get("asset_id"), str):
                    raise ValueError("Invalid workspace image.")
                asset_id = reference["asset_id"]
                if asset_id in seen:
                    raise ValueError("Choose each workspace image once.")
                seen.add(asset_id)
                inputs.append(self.app.ask_context_service.context_image(
                    offer, supplied_digest, asset_id, reference.get("checksum")))
            snapshots = [self._prepare_image(data, name) for data, name in inputs]
            model = self.settings(value)["model"]
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            context_data.pop("image_choices", None)
            context_data.pop("sections", None)
            turn = {"id": uuid4().hex, "role": "user", "content": text, "images": [item[0] for item in snapshots], "authoring_context": context_data,
                    "created_at": self._now(), "status": "QUEUED", "operation_id": operation_id}
            value["messages"].append(turn)
            active = {"turn_id": turn["id"], "generation": value["generation"], "attempt_id": uuid4().hex,
                      "job_id": "CHAT_" + uuid4().hex, "model": model,
                               "status": "SUBMITTING", "created_at": self._now()}
            value["active"] = active
            prepared = self._prepare_attempt(value, active)
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
                model, required=["vision"] if prepared["images"] else ["text"])
            limits = self._limits(value, model=model, prepared=prepared)
            if limits["reason"]:
                raise ValueError(limits["reason"])
            active["limits"] = limits
            value["last_attempt_limits"] = limits
            value["last_attempt_limits_model"] = model
            written = []
            try:
                for image, pixels, original in snapshots:
                    for key, data in (("path", pixels), ("source", original)):
                        path = self.root / image[key]
                        path.parent.mkdir(parents=True, exist_ok=True)
                        write_bytes_atomic(path, data)
                        written.append(path)
                written.append(self._save_prepared_attempt(active, prepared))
                value["revision"] += 1
                self.repo.write(value)
            except Exception:
                for path in written:
                    path.unlink(missing_ok=True)
                raise
        self.dispatch(value["active"])
        return self.detail()

    def dispatch(self, active):
        _CHAT_POOL.submit(self._run, active)

    def _run(self, active):
        try:
            app = self.app
            value = self.repo.read()
            if not self._is_current(value, active):
                return
            attempt_path = self.root / "attempts" / f"{active['turn_id']}-{active['attempt_id']}.json"
            prepared = json.loads(attempt_path.read_text(encoding="utf-8"))
            model = prepared["model"]
            image_paths = []
            for image in prepared["images"]:
                path = (self.root / image["path"]).resolve()
                if not path.is_relative_to(self.root.resolve()) or not path.is_file():
                    raise ValueError("A prepared chat image is no longer available.")
                if hashlib.sha256(path.read_bytes()).hexdigest() != image["sha256"]:
                    raise ValueError("A prepared chat image changed after Send. Retry the question.")
                image_paths.append(path)
            if model.startswith("codex:"):
                paths = app.ai_proxy_service.ai_proxy_path_service
                job_id = active["job_id"]
                prompt_hash = hashlib.sha256(prepared["prompt"].encode("utf-8")).hexdigest()
                paths.jobs.submit_text(model, prepared["system"], prepared["prompt"], images=image_paths,
                    job_id=job_id, consumer="zet-general-chat", task_type="general_chat",
                    owner={"chat_turn_id": active["turn_id"], "chat_generation": active["generation"], "chat_attempt_id": active.get("attempt_id"),
                           "chat_system_sha256": prepared["llm_guidance"]["system_sha256"], "chat_prompt_sha256": prompt_hash},
                    role="general_chat", render_context=prepared["llm_guidance"].get("context", {}),
                    prepared_guidance=prepared["llm_guidance"])
                self._mark_job_queued(active, active["job_id"])
                return
            from zet.services.ai_proxy_http_service import AIProxyHttpService
            if not self._set_active_status(active, "RUNNING"):
                return
            service = AIProxyHttpService(app.config.ai_proxy_http_base_url)
            messages = [dict(message) for message in prepared["messages"]]
            for image in prepared["images"]:
                messages[image["message_index"]].setdefault("images", []).append(base64.b64encode((self.root / image["path"]).read_bytes()).decode("ascii"))
            wire = service.prepare_chat(model, messages, prepared_instructions={"system": prepared["system"],
                                                   "llm_guidance": prepared["llm_guidance"]})
            prepared = {**wire, "images": prepared["images"]}
            prepared["model"] = model
            attempt_evidence = json.loads(attempt_path.read_text(encoding="utf-8"))
            attempt_evidence["provider_wire_sha256"] = wire["llm_guidance"]["messages_sha256"]
            attempt_evidence["request_sha256"] = hashlib.sha256(service.request_body(model, wire)).hexdigest()
            write_json_atomic(attempt_path, attempt_evidence)
            answer, evidence = service.chat(model, messages, prepared=wire)
            self.apply(active, answer, {**evidence, "llm_guidance": prepared["llm_guidance"]})
        except Exception as exc:
            self.fail(active, str(exc))

    @staticmethod
    def _is_current(value, active):
        current = value.get("active") or {}
        return (value.get("generation") == active.get("generation")
                and current.get("turn_id") == active.get("turn_id")
                and current.get("attempt_id") == active.get("attempt_id"))

    def _mark_job_queued(self, active, job_id):
        return self._set_active_status(active, "QUEUED", job_id=job_id)

    def _set_active_status(self, active, status, *, job_id=None):
        with self.repo.lock():
            value = self.repo.read()
            if not self._is_current(value, active):
                return False
            value["active"].update(status=status)
            if job_id:
                value["active"]["job_id"] = job_id
            value["revision"] += 1
            self.repo.write(value)
        return True

    def apply(self, active, answer, evidence=None):
        from zet.services.atomic_file_service import write_json_atomic
        with self.repo.lock():
            value = self.repo.read()
            if not self._is_current(value, active):
                return False
            user = next(item for item in value["messages"] if item["id"] == active["turn_id"])
            user["status"] = "COMPLETE"
            assistant = {"id": uuid4().hex, "role": "assistant", "content": answer, "reply_to": user["id"],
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
            if not self._is_current(value, active):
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
            value.pop("last_attempt_limits", None)
            value.pop("last_attempt_limits_model", None)
            self.repo.write(value)
        return self.detail()

    def retry(self, turn_id):
        if not self.settings()["model"].startswith("codex:") and not self.app.config.ai_proxy_http_base_url:
            raise ValueError("Configure the AI_Proxy HTTP address in Config before using a local chat model.")
        with self.repo.lock():
            value = self.repo.read()
            if value.get("active"):
                raise ValueError("Wait for the current reply before retrying another question.")
            turn = next((item for item in value["messages"] if item["id"] == turn_id and item["role"] == "user"), None)
            if not turn or turn.get("status") != "FAILED":
                raise ValueError("Only a failed question can be retried.")
            active = {"turn_id": turn_id, "generation": value["generation"], "attempt_id": uuid4().hex,
                      "job_id": "CHAT_" + uuid4().hex, "model": self.settings(value)["model"], "status": "SUBMITTING"}
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            turn.update(status="QUEUED", error="")
            value["active"] = active
            prepared = self._prepare_attempt(value, active)
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
                active["model"], required=["vision"] if prepared["images"] else ["text"])
            limits = self._limits(value, model=active["model"], prepared=prepared)
            if limits["reason"]:
                raise ValueError(limits["reason"])
            active["limits"] = limits
            value["last_attempt_limits"] = limits
            value["last_attempt_limits_model"] = active["model"]
            self._save_prepared_attempt(active, prepared)
            value["revision"] += 1
            self.repo.write(value)
        self.dispatch(active)
        return self.detail()
