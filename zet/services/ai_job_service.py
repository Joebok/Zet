"""Common producer-side submission, verified collection and durable AI results."""
from __future__ import annotations

import json
import hashlib
import re
from pathlib import Path
import socket
import time
from uuid import uuid4
from contextlib import nullcontext

from zet.repositories.ai_job_repository import AIJobRepository, timestamp
from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock


class AIExecutionError(RuntimeError):
    """A terminal provider/transport failure, distinct from collection failure."""


class AIJobService:
    _missing_evidence_lock = __import__("threading").RLock()
    _missing_evidence_observations: dict[tuple[str, str], int] = {}
    @staticmethod
    def validate_id(job_id):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,239}", str(job_id)):
            raise ValueError("Invalid AI job identifier")
    def __init__(self, paths):
        self.paths = paths
        self.client = paths.file_proxy_client
        self.lifecycle = paths.lifecycle
        self.repository = AIJobRepository(self.lifecycle.root)

    def inspect(self, job_id):
        """Inspect durable state without collecting, registering, or modifying a job."""
        self.validate_id(job_id)
        from zet.services.storage_health_service import storage_health
        health = storage_health(self.paths.config)
        if not health.poll()["available"]:
            return {"ask_id": job_id, "logical_job_id": job_id, "status": "PAUSED_STORAGE", "location": "", "path": "",
                    "blocking_reason": "Storage unavailable; recovery is automatic", "storage": health.status()}
        if self.repository.is_deleted(job_id):
            return {"ask_id": job_id, "status": "DELETED", "location": "", "path": "",
                    "blocking_reason": "Job was explicitly deleted."}
        from zet.services.workflow_storage import task_state_path
        marker = task_state_path(self.lifecycle.queue_root, "Superseded", job_id,
                                 state_root=self.lifecycle.storage_root)
        if marker.is_file() and not self.lifecycle.read_receipt(job_id):
            return {"ask_id": job_id, "status": "SUPERSEDED", "location": "", "path": "",
                    "blocking_reason": "The owning operation was superseded."}
        record = self.repository.get(job_id)
        receipt = self.lifecycle.read_receipt(job_id)
        info = {"ask_id": job_id, "status": "RECONCILING", "location": "", "path": "",
                "harvest_state": record.get("harvest_state", ""), "blocking_reason": record.get("error", ""),
                **{key: record.get(key, "") for key in ("failure_stage", "exception_type", "affected_path", "failed_at")}}
        from zet.services.ai_attempt_recovery_service import AIAttemptRecoveryService
        recovery = AIAttemptRecoveryService(self).read(job_id)
        info.update(logical_job_id=job_id, current_attempt_id=recovery.get("current_attempt_id", job_id),
                    recovery_stage=recovery.get("status", ""), last_recovered_at=recovery.get("recovered_at", ""))
        if recovery and recovery.get("status") != "COMPLETE" and not receipt:
            if record.get("provider") in {"ollama", "comfyui"}:
                try:
                    execution = json.loads((self.client.root / "Control/execution_status.json").read_text(encoding="utf-8"))
                except FileNotFoundError:
                    execution = {}
                if execution.get("local_execution_blocked") and execution.get("health") != "busy":
                    return {**info, "status": "HELD", "blocking_reason": execution.get("reason", "Backend reconciliation requires attention"), "location": "recovery"}
            return {**info, "status": "SUPERSEDED" if recovery["status"] == "SUPERSEDED" else "RECOVERING",
                    "blocking_reason": recovery.get("reason", ""), "location": "recovery"}
        if receipt:
            return {**info, "status": str(receipt.get("status") or "APPLIED"), "location": "receipt",
                    "execution_status": receipt.get("execution_status", ""), "answer_status": receipt.get("answer_status", ""),
                    "blocking_reason": receipt.get("error_message") or receipt.get("message", "")}
        for root, location, state in ((self.lifecycle.inbox_root, "inbox", "ANSWERED"),
                                     (self.client.answer_root, "answer", "ANSWERED"),
                                     (self.client.running_root, "running", "RUNNING"),
                                     (self.client.ask_root, "ask", "QUEUED")):
            path = root / job_id
            if not path.is_dir():
                continue
            info.update(status=state, location=location, path=str(path))
            if location in {"answer", "inbox"}:
                info.update(self.client.answer_block(path))
                for name, field in (("proxy_result.json", "execution_status"), ("answer_manifest.json", "answer_status")):
                    try:
                        info[field] = json.loads((path / name).read_text(encoding="utf-8")).get("status", "")
                    except (OSError, ValueError):
                        pass
            break
        if record.get("harvest_state") == "HARVEST_FAILED":
            info.update(status="HARVEST_FAILED", blocking_reason=record.get("error", ""))
        elif not info.get("location") and record and not recovery:
            roots = (self.client.ask_root, self.client.running_root, self.client.answer_root, self.lifecycle.inbox_root)
            evidence = any((root / job_id).exists() for root in roots) or self.client.staging_path(job_id).exists()
            if not evidence and self.observe_missing_evidence(self.lifecycle.root, job_id):
                info.update(status="RECOVERY_REQUIRED", reason_code="MISSING_JOB_EVIDENCE",
                            blocking_reason="No receipt, transport folder, staging publication, or replacement attempt was found after two available-storage observations.")
        return info

    @classmethod
    def observe_missing_evidence(cls, root, job_id):
        key = (str(Path(root).resolve()), str(job_id))
        with cls._missing_evidence_lock:
            count = cls._missing_evidence_observations.get(key, 0) + 1
            cls._missing_evidence_observations[key] = count
            return count >= 2

    @classmethod
    def clear_missing_evidence(cls, root, job_id):
        key = (str(Path(root).resolve()), str(job_id))
        with cls._missing_evidence_lock:
            cls._missing_evidence_observations.pop(key, None)

    def is_pending(self, job_id):
        """Known unfinished requests do not expire while queued or being collected."""
        return self.inspect(job_id)["status"] in {
            "QUEUED", "RUNNING", "ANSWERED", "HARVESTING", "HARVEST_FAILED", "TRANSFERRING", "RECOVERY_REQUIRED", "PAUSED_STORAGE", "RECOVERING", "RECONCILING", "HELD"}

    def assert_image_harvest(self, job_id, image_path, expected_hash=""):
        """Check a current domain-owned file; callers fence candidate/attempt identity."""
        if job_id:
            self.validate_id(job_id)
        path = Path(image_path).resolve()
        root = Path(self.paths.config.base_library_path).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Image is unavailable in the owning universe")
        return {"ask_id": job_id, "sha256": expected_hash, "path": str(path)}

    def followup_stamp(self, parent_id, kind, inputs):
        """Reserve one publication identity before creating an analysis envelope."""
        from datetime import datetime, timezone
        key = hashlib.sha256(json.dumps([parent_id, kind, inputs], sort_keys=True).encode()).hexdigest()
        path = self.lifecycle.root / "Followups" / (key + ".json")
        with file_lock(self.lifecycle.lock_path(key)):
            if path.is_file():
                return json.loads(path.read_text(encoding="utf-8"))["stamp"]
            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
            write_json_atomic(path, {"parent_id": parent_id, "kind": kind, "stamp": stamp})
            return stamp

    def image_harvest_ready(self, job_id, image_path):
        try:
            self.assert_image_harvest(job_id, image_path)
            return True
        except (OSError, ValueError):
            return False

    def reuse_followup(self, job_id, output, hashes, prompt_hash):
        if self.inspect(job_id)["location"]:
            return {"status": "QUEUED", "ask_id": job_id, "output_path": str(output),
                    "input_hashes": hashes, "prompt_sha256": prompt_hash}
        return None

    def submit_text(self, model, system, prompt, schema=None, images=None, *, job_id=None,
                    consumer="zet-structured", owner=None, task_type="structured_inference", options=None, workflow=None, admission=None,
                    role=None, render_context=None, prepared_guidance=None):
        from zet.services.storage_health_service import storage_health, StorageUnavailable
        if not storage_health(self.paths.config).poll()["available"]:
            from zet.services.ai_workflow_service import current_workflow, AIPending
            if current_workflow.get() is not None:
                raise AIPending()
            raise StorageUnavailable("AI submission paused until storage returns")
        model = str(model).strip()
        provider = "codex" if model.startswith("codex:") else "ollama"
        output = "answer.txt" if schema is None else "answer.json"
        job_id = job_id or "AI_" + uuid4().hex
        self.validate_id(job_id)
        if prepared_guidance is not None:
            prompt_sha256 = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            if (not isinstance(prepared_guidance, dict) or not isinstance(prepared_guidance.get("version"), int)
                    or prepared_guidance.get("role") != role
                    or prepared_guidance.get("context", {}) != (render_context or {})
                    or prepared_guidance.get("system_sha256") != hashlib.sha256(system.encode("utf-8")).hexdigest()
                    or prepared_guidance.get("prompt_sha256") != prompt_sha256):
                raise ValueError("Prepared LLM guidance does not match the submitted role, context, system and prompt.")
        with (admission() if admission else nullcontext()), file_lock(self.lifecycle.lock_path(job_id)):
            if self.repository.is_deleted(job_id):
                raise AIExecutionError("This AI job was deleted. Start a new attempt to retry.")
            if self.lifecycle.read_receipt(job_id):
                return job_id
            if self.repository.get(job_id) or (self.client.ask_root / job_id).exists() or (self.client.running_root / job_id).exists():
                return job_id
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            AIModelCatalogService(self.paths.config.base_ai_queue_path, config=self.paths.config).validate(model, required=["vision"] if images else ["text"])
            staging = self.client.create_staging(job_id)
            files = []
            for index, image in enumerate(images or []):
                source = Path(image)
                name = f"image-{index:03d}{source.suffix or '.png'}"
                (staging / name).write_bytes(source.read_bytes())
                files.append(name)
            worker = "codex_generate" if provider == "codex" else "ollama_generate"
            ask = {"version": 1, "ask_id": job_id, "consumer": consumer, "worker_type": worker,
                   "universe_id": self.paths.config.universe_id, "model": model, "provider": provider,
                   "ollama_model": model, "ollama_attempt_id": job_id, "prompt_file": "prompt.md",
                   "image_files": files, "response_schema": schema, "expected_output": output,
                   "task_type": task_type, **(owner or {})}
            ask["llm_role"] = role
            ask["llm_context"] = render_context or {}
            if prepared_guidance is not None:
                ask["llm_guidance"] = prepared_guidance
            ask["workflow"] = workflow or (owner or {}).get("pipeline") or task_type
            request = {"version": 1, "provider": provider, "model": model, "system": system,
                       "prompt": prompt, "images": files, "schema": schema, "output": output,
                       "options": options or {}, "owner": {"universe_id": self.paths.config.universe_id, **(owner or {})}}
            if prepared_guidance is not None:
                request["llm_guidance"] = prepared_guidance
            (staging / "prompt.md").write_text(prompt, encoding="utf-8")
            write_json_atomic(staging / "ai_request.json", request)
            write_json_atomic(staging / "ask_manifest.json", ask)
            self.client.publish(staging, job_id, worker)
        return job_id

    def ready_answer(self, job_id):
        self.validate_id(job_id)
        from zet.services.storage_health_service import storage_health, StorageUnavailable
        from zet.services.ai_attempt_recovery_service import AIAttemptRecoveryService
        if not storage_health(self.paths.config).poll()["available"]:
            return None
        try:
            with file_lock(self.lifecycle.lock_path(job_id)):
                if self.repository.is_deleted(job_id) or self.lifecycle.read_receipt(job_id):
                    return None
                return AIAttemptRecoveryService(self).ready(job_id)
        except StorageUnavailable:
            return None
        except FileNotFoundError:
            # Another collector may have committed its receipt between discovery
            # and opening an envelope. Absence alone never admits a new execution.
            if self.lifecycle.read_receipt(job_id) or not any((root / job_id).is_dir() for root in
                    (self.lifecycle.inbox_root, self.client.answer_root)):
                return None
            raise

    def _ready_answer_physical(self, job_id):
        """Only verified, matching, durably copied answers reach a workflow handler."""
        self.validate_id(job_id)
        with file_lock(self.lifecycle.lock_path(job_id)):
            if self.repository.is_deleted(job_id):
                return None
            inbox = self.lifecycle.inbox_root / job_id
            source = self.client.answer_root / job_id
            if self.lifecycle.read_receipt(job_id):
                return None
            candidate = inbox if inbox.is_dir() else source
            if not candidate.is_dir() or self.client.answer_blocked_reason(candidate):
                return None
            ask = json.loads((candidate / "ask_manifest.json").read_text(encoding="utf-8"))
            envelope = json.loads((candidate / "job.json").read_text(encoding="utf-8"))
            if (ask.get("ask_id") != job_id or envelope.get("job_id") != job_id
                    or str(envelope.get("producer_id", "")).casefold() != socket.gethostname().casefold()
                    or ask.get("universe_id") != self.paths.config.universe_id):
                return None
            record = self.repository.get(job_id)
            if record.get("harvest_state") == "HARVEST_FAILED":
                return None
            if not record:
                self.repository.register(job_id, ask, envelope)
                record = self.repository.get(job_id)
            expected = record.get("manifest", {})
            if any(ask.get(key) != value for key, value in expected.items()):
                self.repository.collection_failed(job_id, ValueError("Answer request identity changed"),
                                                  stage="identity", path=candidate)
                return None
            if candidate == source:
                try:
                    candidate = self.lifecycle.drain_answer(source, self.client)
                except Exception as exc:
                    self.repository.collection_failed(job_id, exc, stage="answer_transfer", path=source)
                    raise
            else:
                try:
                    self.lifecycle.admit_local_answer(candidate, self.client)
                except Exception as exc:
                    self.repository.collection_failed(job_id, exc, stage="answer_transfer", path=candidate)
                    raise
            if not (candidate / "answer_manifest.json").is_file():
                outcome = json.loads((candidate / "proxy_result.json").read_text(encoding="utf-8"))
                if outcome.get("status") in {"FAILED", "INVALID"}:
                    write_json_atomic(candidate / "answer_manifest.json", {"version": 1, "ask_id": job_id,
                        "asset_id": ask.get("asset_id"), "status": "FAILED", "expected_output": ask.get("expected_output"),
                        "error_type": outcome.get("error_type", "PROXY_EXECUTION_FAILED"),
                        "error_message": outcome.get("error_message") or "AI_Proxy execution failed before producing an answer",
                        "worker_id": outcome.get("worker", ""), "completed_at": outcome.get("completed_at", "")})
            if record.get("harvest_state") not in {"HARVESTING", "HARVEST_FAILED"}:
                self.repository.update(job_id, harvest_state="AWAITING_HARVEST")
            return candidate

    def state(self, job_id):
        return self.inspect(job_id)["status"]

    def execution_status(self, job_id):
        if self.repository.is_deleted(job_id):
            return "DELETED", {}
        receipt = self.lifecycle.read_receipt(job_id)
        if receipt:
            return "HARVESTED", {**receipt, "ask_id": job_id, "status": receipt.get("answer_status", "SUCCESS")}
        path = self.ready_answer(job_id)
        if path:
            answer = json.loads((path / "answer_manifest.json").read_text(encoding="utf-8"))
            outcome = json.loads((path / "proxy_result.json").read_text(encoding="utf-8"))
            if outcome.get("status") != "SUCCEEDED":
                answer = {**answer, "status": "FAILED", "error_message": outcome.get("error_message") or "AI_Proxy execution failed"}
            return "ANSWERED", answer
        return self.state(job_id), {}

    def copy_result(self, job_id, target, *, image=False):
        from zet.services.atomic_file_service import write_bytes_atomic
        from zet.services.workflow_storage import validate_image
        with file_lock(self.lifecycle.lock_path(job_id)):
            result = self.result(job_id)
            if result is None:
                return False
            contents, _ = result
            if image:
                validate_image(contents)
            write_bytes_atomic(Path(target), contents)
            self.finish(job_id, applied_artifact={"path": str(Path(target).resolve()),
                        "sha256": hashlib.sha256(contents).hexdigest(), "image": image})
            return True

    def adopt_legacy_text(self, job_id, ask, result=None, error="", created_at=""):
        """Import a fenced old Codex outcome locally, without dispatching it again."""
        envelope = {"protocol_version": 1, "job_id": job_id, "subscriber_id": "zet", "worker": "legacy-codex",
                    "producer_id": socket.gethostname(), "created_at": created_at, "files": [], "route_required": False}
        with file_lock(self.lifecycle.lock_path(job_id)):
            if self.repository.is_deleted(job_id):
                return
            self.repository.register(job_id, ask, envelope)
            if result is None and not error:
                return
            folder = self.lifecycle.inbox_root / job_id
            if folder.exists() or self.lifecycle.read_receipt(job_id):
                return
            temporary = self.lifecycle.inbox_root / ("." + job_id + ".legacy")
            temporary.mkdir(parents=True, exist_ok=True)
            write_json_atomic(temporary / "ask_manifest.json", ask)
            write_json_atomic(temporary / "job.json", envelope)
            write_json_atomic(temporary / "answer.json", result or {})
            write_json_atomic(temporary / "answer_manifest.json", {"version": 1, "ask_id": job_id,
                "status": "FAILED" if error else "SUCCESS", "expected_output": "answer.json",
                "error_message": error, "imported_at": timestamp(), "worker_id": "legacy-codex"})
            inventory = self.client._file_inventory(temporary)
            write_json_atomic(temporary / "proxy_result.json", {"status": "SUCCEEDED", "output_files": inventory})
            self.client._replace_with_retry(temporary, folder)

    def finish(self, job_id, *, status="APPLIED", message="", **evidence):
        with file_lock(self.lifecycle.lock_path(job_id)):
            path = self.lifecycle.inbox_root / job_id
            if not path.is_dir():
                path = self.client.answer_root / job_id
            if path.is_dir():
                self.lifecycle.finish_answer(path, {"status": status, "message": message, **evidence})

    def result(self, job_id):
        with file_lock(self.lifecycle.lock_path(job_id)):
            return self._result(job_id)

    @staticmethod
    def _structured_error(message, answer):
        runtime = answer.get("runtime") or answer.get("ollama_runtime") or {}
        if isinstance(runtime, dict) and runtime.get("done_reason") == "length":
            count = runtime.get("eval_count")
            detail = f" after generating {count} tokens" if isinstance(count, (int, float)) else ""
            return f"Structured AI output was truncated at the model output limit{detail}."
        return message

    @staticmethod
    def _decode_structured_output(contents, answer):
        try:
            return json.loads(contents)
        except json.JSONDecodeError as exc:
            message = AIJobService._structured_error(str(exc), answer)
            if message != str(exc):
                raise ValueError(message) from exc
            raise

    def _result(self, job_id):
        from zet.services.storage_health_service import storage_health
        if not storage_health(self.paths.config).poll()["available"]:
            return None
        if self.repository.is_deleted(job_id):
            raise AIExecutionError("This AI job was deleted. Start a new attempt to retry.")
        receipt = self.lifecycle.read_receipt(job_id)
        if receipt.get("ask_id") == job_id and receipt.get("universe_id") == self.paths.config.universe_id:
            status = str(receipt.get("status") or "")
            if "FAIL" in status or receipt.get("execution_status") == "FAILED" or receipt.get("answer_status") == "FAILED":
                message = str(receipt.get("error_message") or receipt.get("message") or "AI execution failed")
                raise AIExecutionError(self._structured_error(message, receipt))
        path = self.ready_answer(job_id)
        if path is None:
            return None
        answer = json.loads((path / "answer_manifest.json").read_text(encoding="utf-8"))
        ask = json.loads((path / "ask_manifest.json").read_text(encoding="utf-8"))
        outcome = json.loads((path / "proxy_result.json").read_text(encoding="utf-8"))
        if answer.get("ask_id") != job_id or answer.get("expected_output") != ask.get("expected_output"):
            raise ValueError("AI answer does not match the requested output")
        if outcome.get("status") != "SUCCEEDED" or answer.get("status") != "SUCCESS":
            message = str(answer.get("error_message") or outcome.get("error_message") or "AI execution failed")
            raise AIExecutionError(self._structured_error(message, answer))
        filename = str(answer["expected_output"])
        if Path(filename).name != filename:
            raise ValueError("AI output filename must be a direct child")
        return (path / filename).read_bytes(), answer

    def generate_json(self, model, system, prompt, schema, images=None, *, timeout=1800, **metadata):
        """Compatibility callers share transport/collection; durable continuations use submit_text/result."""
        from zet.services.ai_workflow_service import current_workflow, work_id, AIPending
        context = current_workflow.get()
        if context is not None:
            # Keep existing continuation identities: guidance is frozen at publication,
            # and changing the installed skill must not create another provider call.
            signature = json.dumps([system, prompt, schema,
                                   [hashlib.sha256(Path(image).read_bytes()).hexdigest() for image in images or []]], sort_keys=True)
            metadata.setdefault("job_id", "AI_" + hashlib.sha256((context["id"] + signature).encode()).hexdigest()[:32])
            metadata["owner"] = {**(metadata.get("owner") or context["owner"]), "workflow_id": context["id"]}
            metadata.setdefault("workflow", context["service"])
            metadata.setdefault("admission", context.get("admission"))
        elif (metadata.get("owner") or {}).get("evaluation_id"):
            signature = json.dumps([metadata["owner"], system, prompt, schema,
                [hashlib.sha256(Path(image).read_bytes()).hexdigest() for image in images or []]], sort_keys=True)
            metadata.setdefault("job_id", "AI_" + hashlib.sha256((self.paths.config.universe_id + signature).encode()).hexdigest()[:32])
        if context is not None:
            from zet.services.storage_health_service import recovery_root
            marker = recovery_root(self.paths.config) / "Workflows" / "Cancelled" / (context["id"] + ".json")
            with file_lock(marker.with_suffix(".lock")):
                if marker.is_file():
                    raise RuntimeError("The owning Draft work was cancelled.")
                job_id = self.submit_text(model, system, prompt, schema, images, **metadata)
        else:
            job_id = self.submit_text(model, system, prompt, schema, images, **metadata)
        if context is not None:
            context.setdefault("request_ids", []).append(job_id)
        cache = self.lifecycle.root / "StructuredResults" / f"{job_id}.json"
        if cache.is_file():
            saved = json.loads(cache.read_text(encoding="utf-8"))
            if saved.get("error"):
                raise RuntimeError(saved["error"])
            return saved["result"], saved.get("runtime", {})
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline or self.is_pending(job_id):
            if cache.is_file():
                saved = json.loads(cache.read_text(encoding="utf-8"))
                if saved.get("error"):
                    raise RuntimeError(saved["error"])
                return saved["result"], saved.get("runtime", {})
            try:
                result = self.result(job_id)
            except AIExecutionError as exc:
                self.finish(job_id, status="FAILED", message=str(exc))
                raise
            except Exception as exc:
                self.repository.collection_failed(job_id, exc, stage="structured_result")
                if context is not None:
                    raise AIPending()
                raise
            if result is not None:
                contents, answer = result
                value = self._decode_structured_output(contents, answer)
                if not isinstance(value, dict):
                    raise ValueError("Structured AI output must be an object")
                # Keep a compact durable response for resumable domain continuation.
                write_json_atomic(self.lifecycle.root / "StructuredResults" / f"{job_id}.json", {"result": value, "runtime": answer.get("runtime", answer.get("ollama_runtime", {}))})
                self.finish(job_id)
                return value, answer.get("runtime", answer.get("ollama_runtime", {}))
            if context is not None:
                raise AIPending()
            time.sleep(0.2)
        self.repository.update(job_id, error="Caller stopped waiting; background collection remains active")
        raise TimeoutError(f"AI job {job_id} is still pending")
