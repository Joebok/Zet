"""Shared AI_Proxy transport for frozen image render requests."""
from __future__ import annotations

import json
import math
from pathlib import Path
import shutil
from typing import Any

from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.image_render_request import ImageRenderRequest


class RenderAlreadyStarted(ValueError):
    pass


class ImageProductionService:
    """Queue and collect image requests while callers retain candidate state."""

    def __init__(self, app):
        self.app = app

    def was_withdrawn(self, ask_id):
        client = self.app.ai_proxy_service.ai_proxy_path_service.file_proxy_client
        jobs = self.app.ai_proxy_service.ai_proxy_path_service.jobs
        return bool(ask_id and not jobs.repository.is_deleted(ask_id)
                    and client.withdrawn_path(ask_id).is_dir())

    def cancel_queued(self, ask_id: str, expected: dict, commit) -> None:
        """Withdraw the published Ask before committing its owner's slot change."""
        import socket
        from zet.services.workflow_storage import file_lock

        paths = self.app.ai_proxy_service.ai_proxy_path_service
        jobs, client = paths.jobs, paths.file_proxy_client
        jobs.validate_id(ask_id)
        ready, withdrawn = client.ready_path(ask_id), client.withdrawn_path(ask_id)
        with file_lock(paths.lifecycle.lock_path(ask_id)):
            started = (client.running_root / ask_id, client.answer_root / ask_id,
                       paths.lifecycle.inbox_root / ask_id)
            def already_started():
                return any(path.is_dir() for path in started) or paths.lifecycle.read_receipt(ask_id)

            if already_started():
                raise RenderAlreadyStarted("Render already started.")
            bundle = withdrawn if withdrawn.is_dir() else ready
            manifest = self._manifest(bundle)
            try:
                envelope = json.loads((bundle / "job.json").read_text(encoding="utf-8"))
            except FileNotFoundError:
                if already_started():
                    raise RenderAlreadyStarted("Render already started.") from None
                raise ValueError("Could not verify that this render is still queued.") from None
            if (envelope.get("job_id") != ask_id
                    or envelope.get("producer_id", "").casefold() != socket.gethostname().casefold()
                    or manifest.get("worker_type") != "local_image_render"
                    or any(manifest.get(key) != value for key, value in expected.items())):
                raise ValueError("Queued render ownership does not match this slot.")
            if bundle == ready:
                try:
                    if not client.withdraw_queued(ask_id):
                        raise RenderAlreadyStarted("Render already started.")
                except OSError:
                    if already_started():
                        raise RenderAlreadyStarted("Render already started.") from None
                    raise
            commit(ask_id)
            self.finish_withdrawal(ask_id)

    def finish_withdrawal(self, ask_id):
        import hashlib

        from zet.services.ai_queue_query_service import AIQueueQueryService
        from zet.services.storage_health_service import request_journal_root
        from zet.services.workflow_storage import file_lock

        paths = self.app.ai_proxy_service.ai_proxy_path_service
        jobs, client = paths.jobs, paths.file_proxy_client
        jobs.validate_id(ask_id)
        with file_lock(paths.lifecycle.lock_path(ask_id)):
            withdrawn = client.withdrawn_path(ask_id)
            if not withdrawn.is_dir():
                return
            jobs.repository.path(ask_id).unlink(missing_ok=True)
            for root in (client.route_root, client.legacy_route_root):
                (root / f"{ask_id}.json").unlink(missing_ok=True)
            journal = request_journal_root(paths.config)
            (journal / (hashlib.sha256(ask_id.encode()).hexdigest() + ".json")).unlink(missing_ok=True)
            jobs.repository.metadata.invalidate()
            AIQueueQueryService.mark_deleted(paths, ask_id)
            shutil.rmtree(withdrawn)

    def finish_board_withdrawals(self, record):
        pending = record.get("queue_cleanup_pending")
        if not pending:
            return False
        for ask_id in pending:
            self.finish_withdrawal(ask_id)
        del record["queue_cleanup_pending"]
        return True

    def supersede_candidate(self, candidate: dict, owner: dict) -> None:
        ask_id = candidate.get("ask_id")
        reserved_id = candidate.get("reserved_ask_id")
        if not (ask_id or reserved_id):
            raise ValueError("The active Draft has no recorded render attempt.")
        self.supersede(ask_id or reserved_id, {"image_production": owner}, reserved=not ask_id)

    def supersede(self, ask_id: str, expected: dict, *, reserved: bool = False) -> None:
        """Withdraw an owned queued ask and fence its logical and recovery answers."""
        from zet.services.ai_attempt_recovery_service import AIAttemptRecoveryService
        from zet.services.workflow_storage import file_lock, supersede_task

        paths = self.app.ai_proxy_service.ai_proxy_path_service
        jobs, client = paths.jobs, paths.file_proxy_client
        jobs.validate_id(ask_id)
        with file_lock(paths.lifecycle.lock_path(ask_id)):
            record = jobs.repository.get(ask_id)
            queued = client.ready_path(ask_id)
            running = client.running_root / ask_id
            evidence = [folder for folder in (queued, running, client.answer_root / ask_id,
                        paths.lifecycle.inbox_root / ask_id, client.staging_path(ask_id)) if folder.is_dir()]
            manifests = [record["manifest"]] if record else []
            manifests.extend(self._manifest(folder) for folder in evidence)
            if (not manifests and not reserved) or any(
                    any(manifest.get(key) != value for key, value in expected.items())
                    for manifest in manifests):
                raise ValueError("Could not verify ownership of the Draft render to cancel.")
            recovery = AIAttemptRecoveryService(jobs).read(ask_id)
            current = recovery.get("current_attempt_id")
            if current:
                jobs.validate_id(current)
                if recovery.get("logical_job_id") != ask_id:
                    raise ValueError("Draft recovery attempt does not belong to this render.")
                recovery_path = client.ready_path(current)
                for folder in (recovery_path, client.running_root / current, client.answer_root / current,
                               paths.lifecycle.inbox_root / current, client.staging_path(current)):
                    if folder.is_dir():
                        manifest = self._manifest(folder)
                        if manifest.get("logical_job_id") != ask_id or any(
                                manifest.get(key) != value for key, value in expected.items()):
                            raise ValueError("Draft recovery attempt does not belong to this render.")
            reason = "The owning Draft image was deleted."
            supersede_task(paths.lifecycle.queue_root, queued, reason, state_root=paths.lifecycle.storage_root)
            if current and current != ask_id:
                supersede_task(paths.lifecycle.queue_root, recovery_path, reason, state_root=paths.lifecycle.storage_root)

    @staticmethod
    def _manifest(ask_path: Path) -> dict:
        try:
            value = json.loads((ask_path / "ask_manifest.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        return value if isinstance(value, dict) else {}

    def submit(self, request: dict, *, manifest: dict, prompt_path: Path,
               output_directory: Path, consumer: str) -> dict:
        render = ImageRenderRequest.from_dict(request)
        owner = manifest.get("image_production")
        if not isinstance(owner, dict):
            raise ValueError("Image render ownership is required.")
        if (owner.get("universe_id") != render.universe_id
                or owner.get("target_id") != render.target_id
                or owner.get("candidate_id") != render.candidate_id
                or render.universe_id != self.app.universe_id):
            raise ValueError("Frozen image request does not match its render owner.")
        settings = render.settings
        sizing = {key: settings[key] for key in
                  ("render_mode", "aspect_ratio", "target_pixels", "width", "height") if key in settings}
        render_manifest = dict(manifest)
        if sizing:
            captured_sizing = render_manifest.get("render_sizing")
            if captured_sizing and captured_sizing != sizing:
                raise ValueError("Image production owner sizing conflicts with its frozen render request.")
            render_manifest["render_sizing"] = sizing
        ask = self.app.ai_proxy_service.render_task_local_render_api_params(
            render_manifest, prompt_path, output_directory, seed=render.seed, checkpoint=settings.get("checkpoint", ""),
            render_overrides={key: value for key, value in settings.items()
                if key not in {"profile", "checkpoint", "render_mode", "aspect_ratio", "target_pixels", "width", "height",
                               "profile_snapshot"}},
            render_preset=settings["profile"], image_generation="comfyui",
            reference_files=list(render.inputs), consumer=consumer, profile_snapshot=settings.get("profile_snapshot"))
        ask_id = manifest["transport_job_id"]
        ask.update(ask_id=ask_id, universe_id=render.universe_id, ollama_attempt_id=ask_id,
                   image_production=owner, workflow=manifest["pipeline"])
        if settings.get("profile_snapshot"):
            ask["profile_snapshot"] = settings["profile_snapshot"]
        self.publish_bundle(ask_id, ask, "local_image_render", {prompt_path.name: render.prompt.encode("utf-8")})
        return {"ask_id": ask_id, "expected_output": ask["expected_output"],
                "output_path": str(output_directory / "Local_Test_Renders" / ask["expected_output"]),
                "render_sizing": sizing}

    @staticmethod
    def place(output: Path, contents: bytes, finish=None) -> None:
        from zet.services.workflow_storage import validate_image
        validate_image(contents)
        write_bytes_atomic(output, finish(contents) if finish else contents)

    def publish_bundle(self, ask_id: str, manifest: dict, worker_type: str,
                       files: dict[str, bytes]) -> None:
        if worker_type == "local_image_render" and "image_production" not in manifest:
            prompt_file = str(manifest.get("prompt_file") or "prompt.md")
            frozen = manifest.get("render_request")
            if frozen:
                request = ImageRenderRequest.from_dict(frozen)
                if (request.universe_id != self.app.config.universe_id
                        or request.candidate_id != manifest.get("narrative_candidate_id")
                        or files.get(prompt_file) != request.prompt.encode("utf-8")):
                    raise ValueError("Narrative image bundle does not match its frozen render request.")
                universe_id, target_id, candidate_id = request.universe_id, request.target_id, request.candidate_id
            else:
                # Older persisted Narrative jobs may be recovered from a parent
                # request before they have a frozen candidate-level request.
                universe_id = self.app.config.universe_id
                target_id = str(manifest.get("narrative_target_id") or "")
                candidate_id = str(manifest.get("narrative_candidate_id") or "")
            if not target_id or not candidate_id:
                raise ValueError("Narrative image target and candidate identities are required.")
            owner = {"consumer": manifest.get("consumer"), "universe_id": universe_id,
                     "target_id": target_id, "candidate_id": candidate_id, "attempt_id": ask_id}
            if "candidate_slot" in manifest:
                owner["slot"] = manifest["candidate_slot"]
            manifest["image_production"] = owner
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        if paths.jobs.repository.get(ask_id) or paths.lifecycle.read_receipt(ask_id):
            return
        client = paths.file_proxy_client
        staging = client.staging_path(ask_id)
        client.ensure_layout()
        staging.mkdir(exist_ok=True)
        try:
            for name, contents in files.items():
                if Path(name).name != name or not isinstance(contents, bytes):
                    raise ValueError("Image production bundle members must be named byte files.")
                write_bytes_atomic(staging / name, contents)
            write_json_atomic(staging / "ask_manifest.json", manifest)
            client.publish(staging, ask_id, worker_type)
        except Exception:
            if staging.is_dir():
                shutil.rmtree(staging)
            raise

    def collect_bytes(self, ask_id: str, expected: dict[str, Any], *, allow_legacy_owner: bool = True) -> tuple[str, bytes | str | None]:
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        if paths.jobs.repository.is_deleted(ask_id):
            return "FAILED", "AI job cancelled; its output was discarded."
        answer = paths.answer_path(ask_id)
        if answer.is_dir():
            blocked = paths.file_proxy_client.answer_blocked_reason(answer)
            if blocked:
                return "RUNNING", None
            ask = self._manifest(answer)
            if not ask:
                return "RUNNING", None
            expected_owner = expected.get("image_production")
            fields = {key: value for key, value in expected.items() if key != "image_production"}
            if (any(ask.get(key) != value for key, value in {"ask_id": ask_id, **fields}.items())
                    or (expected_owner and ask.get("image_production") != expected_owner
                        and not (allow_legacy_owner and ask.get("image_production") is None))):
                return "FAILED", "Answer ownership did not match this image production target."
            try:
                result = json.loads((answer / "answer_manifest.json").read_text(encoding="utf-8"))
                if result.get("ask_id") != ask_id or result.get("expected_output") != ask.get("expected_output"):
                    return "FAILED", "AI_Proxy answer did not match the requested image output."
                if result.get("status") != "SUCCESS":
                    return "FAILED", str(result.get("error_message") or "AI_Proxy image render failed.")
                filename = str(result.get("expected_output") or "")
                if not filename or Path(filename).name != filename:
                    return "FAILED", "AI_Proxy returned an invalid output filename."
                verified = paths.jobs.result(ask_id)
                return ("COMPLETE", verified[0]) if verified is not None else ("RUNNING", None)
            except Exception as exc:
                from zet.services.ai_job_service import AIExecutionError
                if isinstance(exc, AIExecutionError):
                    return "FAILED", f"Unable to collect AI_Proxy image result: {exc}"
                if isinstance(exc, (OSError, ValueError, KeyError)):
                    paths.jobs.repository.collection_failed(
                        ask_id, exc, stage="image_production_collection", path=answer)
                    return "RUNNING", None
                raise
        if (paths.file_proxy_client.running_root / ask_id).is_dir():
            return "RUNNING", None
        return "QUEUED", None

    def find_attempt(self, source_ask_id: str, owner: dict[str, Any], reserved_id: str = "") -> dict | None:
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        if reserved_id:
            record = paths.jobs.repository.get(reserved_id)
            ask = (record or {}).get("manifest", {})
            if ask.get("source_ask_id") == source_ask_id and ask.get("image_production") == owner:
                return ask
            return None
        for ask_path in paths.task_paths("ask", "running", "answer"):
            ask = self._manifest(ask_path)
            if (ask.get("source_ask_id") == source_ask_id
                    and ask.get("consumer") == owner.get("consumer")
                    and ask.get("image_production") == owner):
                return ask
        return None

    def reconcile(self, candidate, owner, root: Path, source_id: str) -> dict:
        ask_id = candidate.get("ask_id")
        output = candidate.get("output_path")
        if not ask_id:
            ask = self.find_attempt(source_id, owner, candidate.get("reserved_ask_id", ""))
            if not ask:
                return {"status": "FAILED", "error": "Submission was interrupted. Retry this render."}
            ask_id = ask["ask_id"]
            paths = self.app.ai_proxy_service.ai_proxy_path_service
            if (candidate.get("reserved_ask_id") and paths.file_proxy_client.staging_path(ask_id).is_dir()
                    and not paths.jobs.inspect(ask_id).get("location")):
                return {"status": "FAILED", "error": "Submission stopped before publication. Retry this render."}
            filename = ask.get("target_output_file") or ask.get("expected_output")
            if not filename or Path(filename).name != filename:
                return {"status": "FAILED", "error": "The recovered render has an invalid output file."}
            output = str(root / "Local_Test_Renders" / filename)
        state, error = self.collect(ask_id, owner, Path(output))
        updates = {"ask_id": ask_id, "output_path": output, "status": state, "error": error}
        if state == "COMPLETE":
            updates["image_path"] = output
            duration = (self.app.ai_proxy_service.ai_proxy_path_service.jobs.repository.get(ask_id)
                        .get("render_duration_seconds"))
            if isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration >= 0:
                updates["render_duration_seconds"] = round(duration, 2)
        return updates

    def render_duration_seconds(self, ask_id: str) -> float | None:
        """Read AI_Proxy's worker duration from a verified, ready answer."""
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        answer = paths.jobs.ready_answer(ask_id)
        if not answer:
            duration = (paths.jobs.repository.get(ask_id) or {}).get("render_duration_seconds")
            return duration if isinstance(duration, (int, float)) and not isinstance(duration, bool) else None
        try:
            outcome = json.loads((answer / "proxy_result.json").read_text(encoding="utf-8"))
            duration = float(outcome.get("duration_seconds"))
            return duration if math.isfinite(duration) and duration >= 0 else None
        except (OSError, TypeError, ValueError):
            return None

    def collect(self, ask_id: str, owner: dict[str, Any], output: Path) -> tuple[str, str]:
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        state, evidence = paths.jobs.execution_status(ask_id)
        if state == "HARVESTED":
            import hashlib
            record = paths.jobs.repository.get(ask_id) or {}
            artifact = evidence.get("applied_artifact") or {}
            if (record.get("manifest", {}).get("image_production") == owner
                    and artifact.get("path") == str(output.resolve()) and output.is_file()
                    and hashlib.sha256(output.read_bytes()).hexdigest() == artifact.get("sha256")):
                return "COMPLETE", ""
            return "FAILED", "The harvested image could not be recovered. Retry this render."
        if state in {"FAILED", "INVALID", "CANCELLED", "DELETED", "HARVEST_FAILED", "SUPERSEDED", "RECOVERY_REQUIRED"}:
            return "FAILED", f"AI_Proxy render ended with {state}."
        state, result = self.collect_bytes(ask_id, {"consumer": owner["consumer"], "image_production": owner},
                                          allow_legacy_owner=False)
        if state == "COMPLETE":
            import hashlib
            try:
                duration = self.render_duration_seconds(ask_id)
                if duration is not None:
                    paths.jobs.repository.update(ask_id, render_duration_seconds=duration)
                self.place(output, result)
                paths.jobs.finish(ask_id, applied_artifact={"path": str(output.resolve()),
                    "sha256": hashlib.sha256(result).hexdigest(), "image": True})
            except (OSError, ValueError) as exc:
                return "FAILED", str(exc)
        elif state == "FAILED":
            return state, str(result)
        return state, ""
