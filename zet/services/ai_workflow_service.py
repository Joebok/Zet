"""Durable, resumable Zet continuations. Pending AI yields instead of occupying a worker."""
from __future__ import annotations

from contextvars import ContextVar
from concurrent.futures import ThreadPoolExecutor
import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4, uuid5, NAMESPACE_URL

from zet.services.atomic_file_service import write_json_atomic
from zet.services.workflow_storage import file_lock


class AIPending(BaseException):
    """Internal suspension, deliberately outside workflow error handlers."""


current_workflow = ContextVar("zet_ai_workflow", default=None)
_POOL = ThreadPoolExecutor(max_workers=4, thread_name_prefix="zet-ai-continuation")
_ACTIVE_LOCK = threading.Lock()
_ACTIVE: set[tuple[str, str, str]] = set()


def work_id(label="item"):
    context = current_workflow.get()
    if context is None:
        return uuid4().hex
    index = context["counts"].get(label, 0)
    context["counts"][label] = index + 1
    return uuid5(NAMESPACE_URL, f"{context['id']}:{label}:{index}").hex


class AIWorkflowService:
    METHODS = {
        "prompt_rewrite": {"_run"},
        "minor_collection": {"run_authoring_job"},
        "minor": {"_draft_job", "_render_job", "_review_job", "_dispatch_candidate", "_analyze_then_render"},
        "character_wizard": {"run_turn"},
        "narrative_study": {"run_turn"},
        "narrative_story_wizard": {"run_turn"},
        "narrative_revision": {"run_turn"},
        "costume": {"_draft_job", "_section_job", "_render_job", "_refine_job"},
        "reconstruction": {"_run", "_comparison_task", "_correction_task", "_analyze_asset_prompt"},
        "image_prompt": {"_run"},
        "template_revision": {"_propose_job", "_review_job"},
        "container_template_revision": {"_review_job"},
        "costume_pose_template_revision": {"_proposal_job"},
        "character_refinement": {"_analysis_job", "_render_job"},
        "post_render_prompt": {"_analysis_job", "_render_job"},
        "post_render_costume": {"_analysis_job", "_render_job", "_evaluation_job"},
    }

    def __init__(self, app):
        self.app = app
        self.root = app.ai_proxy_service.ai_proxy_path_service.lifecycle.root / "Workflows"
        from zet.services.storage_health_service import recovery_root
        self.local_root = recovery_root(app.config) / "Workflows"

    def _read(self, path):
        local = self.local_root / path.name
        saved = json.loads(local.read_text(encoding="utf-8")) if local.is_file() else None
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            if saved is None:
                raise
            return saved
        return saved if saved and saved.get("updated_at", "") >= record.get("updated_at", "") else record

    def _save(self, path, record):
        from zet.services.storage_health_service import storage_health
        write_json_atomic(self.local_root / path.name, record)
        if storage_health(self.app.config).status()["available"]:
            write_json_atomic(path, record)

    def _paths(self):
        paths = {path.name: self.root / path.name for path in self.local_root.glob("*.json")}
        if self.root.is_dir():
            paths.update({path.name: path for path in self.root.glob("*.json")})
        return list(paths.values())

    def _cancelled(self, task_id):
        return (self.local_root / "Cancelled" / (task_id + ".json")).is_file()

    def cancel_matching(self, predicate, *, reason="Owning Draft images were deleted."):
        """Fence matching continuations and their attributed queued AI requests."""
        from pathlib import Path
        from zet.services.workflow_storage import supersede_task
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        cancelled = set()
        for path in self._paths():
            record = self._read(path)
            if (record.get("universe_id") != self.app.universe_id
                    or record.get("status") not in {"WAITING", "RUNNING", "PAUSED_STORAGE", "RECOVERING"}
                    or not predicate(record)):
                continue
            task_id = str(record["id"])
            paths.jobs.validate_id(task_id)
            marker = self.local_root / "Cancelled" / (task_id + ".json")
            with file_lock(marker.with_suffix(".lock")):
                write_json_atomic(marker, {"id": task_id, "reason": reason})
            cancelled.add(task_id)
        if cancelled:
            for job in paths.jobs.repository.all():
                manifest = job.get("manifest") or {}
                if (manifest.get("workflow_id") not in cancelled
                        or job.get("harvest_state") in {"APPLIED", "FAILED", "SUPERSEDED"}):
                    continue
                ask_id = str(job["ask_id"])
                paths.jobs.validate_id(ask_id)
                task = paths.file_proxy_client.ask_root / ask_id
                if not task.exists():
                    task = paths.file_proxy_client.running_root / ask_id
                supersede_task(Path(paths.config.base_ai_queue_path), task,
                               reason, state_root=paths.lifecycle.storage_root)
        return cancelled

    def submit(self, target, args, *, service, owner=None, key=None, initial=None):
        if target.__name__ not in self.METHODS[service]:
            raise ValueError("Unregistered AI workflow continuation")
        task_id = key or work_id("workflow")
        if self._cancelled(task_id):
            return task_id
        path = self.root / (task_id + ".json")
        owner = owner or {"session_id": str(args[0]) if args else ""}
        with file_lock(path.with_suffix(".lock")):
            if not path.exists() and not (self.local_root / path.name).exists():
                now = datetime.now(timezone.utc).isoformat()
                self._save(path, {"version": 1, "id": task_id, "universe_id": self.app.universe_id,
                    "service": service, "method": target.__name__, "args": list(args), "owner": owner,
                    "status": "WAITING", "created_at": now, "updated_at": now})
        self._enqueue(task_id, initial)
        return task_id

    def _enqueue(self, task_id, initial=None):
        identity = (str(self.root.resolve()), self.app.universe_id, str(task_id))
        with _ACTIVE_LOCK:
            if identity in _ACTIVE:
                return False
            _ACTIVE.add(identity)
        try:
            _POOL.submit(self._run_enqueued, task_id, initial, identity)
        except BaseException:
            with _ACTIVE_LOCK:
                _ACTIVE.discard(identity)
            raise
        return True

    def _run_enqueued(self, task_id, initial, identity):
        try:
            self.run(task_id, initial)
        finally:
            with _ACTIVE_LOCK:
                _ACTIVE.discard(identity)

    def _service(self, name):
        if name == "prompt_rewrite":
            from zet.services.prompt_rewrite_service import PromptRewriteService
            return PromptRewriteService(self.app)
        if name == "post_render_costume":
            from pathlib import Path
            from zet.services.local_costume_post_render_service import LocalCostumePostRenderService
            return LocalCostumePostRenderService(self.app, Path(__file__).resolve().parents[2])
        if name == "post_render_prompt":
            from pathlib import Path
            from zet.services.local_post_render_prompt_service import LocalPostRenderPromptService
            return LocalPostRenderPromptService(self.app, Path(__file__).resolve().parents[2])
        if name == "character_refinement":
            from pathlib import Path
            from zet.services.local_character_refinement_service import LocalCharacterRefinementService
            return LocalCharacterRefinementService(self.app, Path(__file__).resolve().parents[2])
        if name == "template_revision":
            from pathlib import Path
            from zet.services.local_template_revision_service import LocalTemplateRevisionService
            return LocalTemplateRevisionService(self.app, Path(__file__).resolve().parents[2])
        if name == "container_template_revision":
            from pathlib import Path
            from zet.services.character_container_template_service import CharacterContainerTemplateService
            return CharacterContainerTemplateService(self.app, Path(__file__).resolve().parents[2])
        if name == "costume_pose_template_revision":
            from zet.services.costume_pose_template_service import CostumePoseTemplateService
            return CostumePoseTemplateService(self.app)
        if name == "minor_collection":
            return self.app.minor_character_service
        if name == "minor":
            return self.app.quick_character_wizard_service
        if name == "character_wizard":
            return self.app.character_wizard_service
        if name == "narrative_study":
            return self.app.narrative_study_assistance_service
        if name == "narrative_story_wizard":
            return self.app.narrative_story_wizard_service
        if name == "narrative_revision":
            return self.app.narrative_revision_service
        if name == "costume":
            return self.app.costume_wizard_service
        if name in {"reconstruction", "image_prompt"}:
            from zet.services.image_service_runtime import image_services
            generation, prompt = image_services(self.app)
            return generation.reconstruction if name == "reconstruction" else prompt
        raise ValueError("Unknown AI workflow owner")

    def run(self, task_id, initial=None):
        from zet.services.storage_health_service import storage_health
        health = storage_health(self.app.config)
        if not health.poll()["available"]:
            return
        path = self.root / (task_id + ".json")
        try:
            with file_lock(path.with_suffix(".lock"), timeout=0.05):
                record = self._read(path)
                if record["universe_id"] != self.app.universe_id or record["status"] in {"COMPLETE", "FAILED", "CANCELLED"}:
                    return
                if self._cancelled(task_id):
                    record.update(status="CANCELLED", updated_at=datetime.now(timezone.utc).isoformat())
                    self._save(path, record)
                    return
                if record["service"] == "prompt_generator" or (record["service"] == "post_render_prompt" and (record.get("args") or [None])[0] == "costume-dressing"):
                    record.update(status="FAILED", error="Workflow retired; use Costume Post Render Adjustments for costume template changes.",
                                  updated_at=datetime.now(timezone.utc).isoformat())
                    self._save(path, record)
                    return
                if record["method"] not in self.METHODS.get(record["service"], set()):
                    raise ValueError("Unregistered persisted workflow")
                if record.get("error"):
                    record["last_recovery_error"] = {"message": record["error"], "recorded_at": record.get("updated_at", "")}
                record.update(status="RUNNING", error="")
                record["updated_at"] = datetime.now(timezone.utc).isoformat()
                self._save(path, record)
                service_obj = self._service(record["service"])
                if record["service"] == "container_template_revision" and (record.get("args") or [{}])[0].get("fitting_room_id"):
                    from pathlib import Path
                    from zet.services.fitting_room_service import FittingRoomService, FittingRoomTemplateService
                    scope = record["args"][0]
                    fitting = FittingRoomService(self.app, Path(__file__).resolve().parents[2])
                    service_obj = FittingRoomTemplateService(self.app, Path(__file__).resolve().parents[2], fitting,
                        scope["character"], scope["phase"], scope["costume"], scope["fitting_room_id"],
                        outerwear=scope.get("outerwear", ""))
                admission = None
                if record["service"] in {"narrative_study", "narrative_story_wizard", "narrative_revision"}:
                    admission = lambda: service_obj.admission(*record["args"])
                token = current_workflow.set({"id": task_id, "counts": {}, "request_ids": record.get("request_ids", []), "owner": record["owner"], "service": record["service"], "admission": admission})
                try:
                    target = getattr(service_obj, record["method"])
                    if initial:
                        initial()
                    else:
                        target(*record["args"])
                    record["status"] = "CANCELLED" if self._cancelled(task_id) else "COMPLETE"
                except AIPending:
                    record["status"] = "CANCELLED" if self._cancelled(task_id) else "WAITING"
                except Exception as exc:
                    if record["service"] == "narrative_study":
                        try:
                            service_obj._fail(*record["args"], exc)
                        except Exception:
                            pass
                    elif record["service"] == "narrative_story_wizard":
                        try:
                            service_obj.fail(*record["args"], exc)
                        except Exception:
                            pass
                    elif record["service"] == "narrative_revision":
                        try:
                            service_obj.fail(*record["args"], exc)
                        except Exception:
                            pass
                    if self._cancelled(task_id):
                        marker = self.local_root / "Cancelled" / (task_id + ".json")
                        try:
                            reason = json.loads(marker.read_text(encoding="utf-8")).get("reason", "Workflow was cancelled.")
                        except (OSError, ValueError):
                            reason = "Workflow was cancelled."
                        record.update(status="CANCELLED", error=reason)
                    elif health.check_error(exc):
                        record.update(status="PAUSED_STORAGE", error="Storage unavailable; resumption is automatic")
                    else:
                        record.update(status="FAILED", error=str(exc))
                finally:
                    workflow_context = current_workflow.get()
                    if workflow_context:
                        record["request_ids"] = list(dict.fromkeys(workflow_context.get("request_ids", [])))
                    current_workflow.reset(token)
                    record["updated_at"] = datetime.now(timezone.utc).isoformat()
                    if record["status"] == "COMPLETE":
                        record["completed_at"] = record["updated_at"]
                    self._save(path, record)
        except (TimeoutError, OSError):
            return

    def resume_task(self, task_id):
        """Resume one known continuation without enumerating workflow history."""
        task_id = str(task_id or "")
        if not task_id or Path(task_id).name != task_id or task_id in {".", ".."}:
            return False
        path = self.root / (task_id + ".json")
        local = self.local_root / path.name
        if not path.is_file() and not local.is_file():
            return False
        try:
            record = self._read(path)
            if (record["id"] != task_id or record["universe_id"] != self.app.universe_id
                    or self._cancelled(task_id)
                    or record["status"] not in {"WAITING", "RUNNING", "PAUSED_STORAGE", "RECOVERING"}):
                return False
            return self._enqueue(task_id)
        except (OSError, ValueError, KeyError):
            import logging
            logging.getLogger(__name__).exception("Unable to resume AI workflow %s", path)
            return False

    def resume(self):
        if self.root.is_dir() or self.local_root.is_dir():
            for path in self._paths():
                self.resume_task(path.stem)

    def pending(self, session_id):
        if self.root.is_dir() or self.local_root.is_dir():
            for path in self._paths():
                try:
                    record = self._read(path)
                    if (record["universe_id"] == self.app.universe_id
                            and str(session_id) in {str(value) for value in record.get("owner", {}).values()}
                            and not self._cancelled(record["id"])
                            and record["status"] in {"WAITING", "RUNNING", "PAUSED_STORAGE", "RECOVERING"}):
                        return True
                except (OSError, ValueError, KeyError):
                    continue
        return False
