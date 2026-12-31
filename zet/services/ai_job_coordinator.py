"""One page-independent collection host with universe-bound domain handlers."""
from __future__ import annotations

import json
import logging
from pathlib import Path
import socket
import threading
import time
from datetime import datetime, timedelta, timezone

from zet.repositories.ai_job_repository import AIJobRepository, timestamp
from zet.services.ai_workflow_service import AIWorkflowService
from zet.services.atomic_file_service import write_json_atomic
from zet.services.image_service_runtime import image_services
from zet.services.workflow_storage import file_lock


class AIJobCoordinator:
    _instances = {}
    _instances_lock = threading.RLock()

    def __init__(self, app, resolve_app=None, interval=2, idle_interval=300):
        self.app = app
        self.resolve_app = resolve_app or (lambda universe: app if universe == app.universe_id else self._load(universe))
        self.interval = interval
        self.idle_interval = idle_interval
        self.root = app.ai_proxy_service.ai_proxy_path_service.lifecycle.root
        with self._instances_lock:
            self._instances[str(self.root.resolve()).casefold()] = self
        self.repository = AIJobRepository(self.root)
        self._apps = {app.universe_id: app}
        self._stop = threading.Event()
        self._wake = threading.Event()
        self._thread = None
        self._discovered = set()
        self._costume_pose_resumed = set()
        self._image_poll_at = {}
        self._has_pending_work = True
        self._next_retry_due_at = None
        self._next_full_discovery_at = 0.0
        from zet.services.storage_recovery_service import StorageRecoveryService
        self.recovery = StorageRecoveryService(app)
        self.handlers = {
            "zet-minor-collections": self._minor_collection,
            "zet-narrative-scenes": self._narrative,
            "zet-character-containers": self._character_container,
            "zet-costume-poses": self._costume_pose,
            "zet-image-generation": self._images,
            "zet-character-wizard": self._wizard,
            "zet-general-chat": self._general_chat,
            "zet-structured": self._structured,
            "zet_ollama_model_service": self._structured,
        }

    @classmethod
    def wake_for_root(cls, root):
        with cls._instances_lock:
            coordinator = cls._instances.get(str(Path(root).resolve()).casefold())
        if coordinator is not None:
            coordinator._wake.set()

    def register_handler(self, consumer, handler):
        self.handlers[consumer] = handler

    def _settle_deleted(self, record):
        """Let domain collectors observe the fence before discarding request metadata."""
        if record.get("logical_job_id"):
            return True  # Its logical request owns domain state.
        universe = record.get("universe_id")
        if not universe:
            return True  # Retained orphan payloads have no resolvable owner.
        app = self.resolve_app(universe)
        if app is None:
            raise ValueError("The cancelled job's universe is unavailable.")
        ask = record.get("manifest", {})
        consumer = record.get("consumer")
        jobs = app.ai_proxy_service.ai_proxy_path_service.jobs
        if consumer == "zet-character-containers" and ask.get("image_production"):
            return self._character_container(app, record, jobs)
        if consumer == "zet-minor-collections" and ask.get("image_production"):
            return self._minor_collection(app, record, jobs)
        if consumer == "zet-image-generation":
            self._images(app, record, jobs)
        elif consumer == "zet-narrative-scenes":
            self._narrative(app, record, jobs)
        elif consumer == "zet-general-chat":
            app.general_chat_service.fail({"turn_id": ask.get("chat_turn_id"),
                "generation": ask.get("chat_generation"), "attempt_id": ask.get("chat_attempt_id")},
                "AI job cancelled; its output was discarded.")
        # Registered continuations observe AIExecutionError from the durable fence
        # on resume; retired legacy consumers have no active owner to mutate.
        return True

    @staticmethod
    def _costume_pose(app, record, jobs):
        from zet.services.costume_pose_service import CostumePoseService
        ask_id = record["ask_id"]
        if (not jobs.repository.is_deleted(ask_id)
                and not jobs.lifecycle.read_receipt(ask_id) and not jobs.ready_answer(ask_id)):
            return False
        jobs.repository.update(ask_id, board_application_state="PENDING")
        owner = (record.get("manifest") or {}).get("image_production") or {}
        if owner.get("universe_id") != app.universe_id:
            return True
        service = CostumePoseService(app)
        try:
            key, slot = owner["view"].rsplit(":", 1)
            body, head = key.split(":", 1)
            service.progress(owner["character"], owner["phase"], owner["costume"],
                             owner.get("outerwear", ""), body, head)
        except (KeyError, ValueError):
            return True
        jobs.repository.update(ask_id, board_application_state="SETTLED")
        return True

    @staticmethod
    def _wizard(app, record, jobs):
        ask = record["manifest"]
        wizard = app.character_wizard_service
        session = wizard._read(ask["session_id"])
        if session["status"] == "ABANDONED":
            jobs.finish(record["ask_id"], status="SUPERSEDED", message="Wizard draft was abandoned.")
        # The workflow continuation, resumed after this sweep, applies active answers.

    @staticmethod
    def _narrative(app, record, jobs):
        ask = record["manifest"]
        app.narrative_generation_service.detail(ask["narrative_story_id"], ask["narrative_scene_id"], ask["narrative_target_id"])

    @staticmethod
    def _minor_collection(app, record, jobs):
        ask_id = record["ask_id"]
        if not jobs.repository.is_deleted(ask_id) and not jobs.lifecycle.read_receipt(ask_id) and not jobs.ready_answer(ask_id):
            return False
        jobs.repository.update(ask_id, board_application_state="PENDING")
        if app.minor_character_service.collect_background(ask_id, record["manifest"]):
            jobs.repository.update(ask_id, board_application_state="SETTLED")
            return True
        return False

    @staticmethod
    def _character_container(app, record, jobs):
        from zet.services.character_asset_container_service import CharacterAssetContainerService
        ask = record.get("manifest", {})
        if (not jobs.repository.is_deleted(record["ask_id"])
                and not jobs.lifecycle.read_receipt(record["ask_id"]) and not jobs.ready_answer(record["ask_id"])):
            return False
        jobs.repository.update(record["ask_id"], board_application_state="PENDING")
        owner = ask.get("image_production") or {}
        fitting_room_id = owner.get("fitting_room_id")
        if fitting_room_id:
            from zet.services.fitting_room_service import FittingRoomService
            fitting = FittingRoomService(app, Path(__file__).resolve().parents[2])
            try:
                service = fitting.board_service(owner["character"], owner["phase"], owner["costume"],
                    fitting_room_id, outerwear=owner.get("outerwear", ""))
            except ValueError:
                return True
            if not service.collect_background_job(record["ask_id"], ask):
                return False
            jobs.repository.update(record["ask_id"], board_application_state="SETTLED")
            return True
        service = getattr(app, "_character_asset_container_service", None)
        if service is None:
            service = app._character_asset_container_service = CharacterAssetContainerService(app)
        if not service.collect_background_job(record["ask_id"], ask):
            return False
        jobs.repository.update(record["ask_id"], board_application_state="SETTLED")
        return True

    @staticmethod
    def _images(app, record, jobs):
        generation = image_services(app)[0]
        request_id = record["manifest"]["ad_hoc_request_id"]
        generation.status(request_id)

    @staticmethod
    def _structured(app, record, jobs):
        job_id = record["ask_id"]
        result = jobs.result(job_id)
        if result is not None:
            contents, answer = result
            value = jobs._decode_structured_output(contents, answer)
            write_json_atomic(jobs.lifecycle.root / "StructuredResults" / f"{job_id}.json",
                              {"result": value, "runtime": answer.get("runtime", answer.get("ollama_runtime", {}))})
            jobs.finish(job_id)

    @staticmethod
    def _general_chat(app, record, jobs):
        ask = record.get("manifest", {})
        service = app.general_chat_service
        active = {"turn_id": ask.get("chat_turn_id"), "generation": ask.get("chat_generation"),
                  "attempt_id": ask.get("chat_attempt_id")}
        try:
            result = jobs.result(record["ask_id"])
        except Exception as exc:
            service.fail(active, str(exc))
            jobs.finish(record["ask_id"], status="FAILED", message=str(exc))
            return
        if result:
            applied = service.apply(active, result[0].decode("utf-8"))
            jobs.finish(record["ask_id"], status="APPLIED" if applied else "SUPERSEDED",
                        message="" if applied else "The chat attempt is no longer active.")

    def _load(self, universe):
        from zet.app import ZetApp
        if universe not in self._apps:
            self._apps[universe] = ZetApp.from_config(self.app.config_path, universe_id=universe, validate_catalog=False)
        return self._apps[universe]

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        with self._instances_lock:
            self._instances[str(self.root.resolve()).casefold()] = self
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="zet-ai-collection", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout=5)
        with self._instances_lock:
            key = str(self.root.resolve()).casefold()
            if self._instances.get(key) is self:
                self._instances.pop(key, None)

    def _loop(self):
        while not self._stop.is_set():
            try:
                full_discovery = time.monotonic() >= self._next_full_discovery_at
                self.sweep(full_discovery=full_discovery)
            except TimeoutError:
                pass
            except Exception:
                logging.getLogger(__name__).exception("AI background collection failed")
            delay = self.interval if self._has_pending_work else self.idle_interval
            if not self._has_pending_work and self._next_retry_due_at is not None:
                retry_delay = (self._next_retry_due_at - datetime.now(timezone.utc)).total_seconds()
                delay = min(delay, max(0.0, retry_delay))
            self._wake.wait(delay)
            self._wake.clear()

    def adopt(self):
        client = self.app.ai_proxy_service.ai_proxy_path_service.file_proxy_client
        for root in (client.ask_root, client.running_root, client.answer_root):
            if not root.is_dir():
                continue
            for path in root.iterdir():
                if not path.is_dir():
                    continue
                if path.name.startswith("."):
                    # Recover publication only when its complete immutable envelope was persisted.
                    if root == client.ask_root and path.name.endswith(".staging"):
                        try:
                            if not (path / "job.json").is_file():
                                pending_id = path.name[1:-len(".staging")]
                                pending = self.repository.get(pending_id)
                                envelope = pending.get("envelope")
                                if not envelope or not client._inventory_complete(path, envelope.get("files")):
                                    continue
                                write_json_atomic(path / "job.json", envelope)
                            envelope = json.loads((path / "job.json").read_text(encoding="utf-8"))
                            job_id = envelope["job_id"]
                            if (str(envelope.get("producer_id", "")).casefold() == socket.gethostname().casefold()
                                    and self.repository.get(job_id) and client._inventory_complete(path, envelope["files"])):
                                with file_lock(self.app.ai_proxy_service.ai_proxy_path_service.lifecycle.lock_path(job_id)):
                                    if path.is_dir() and not (client.ask_root / job_id).exists():
                                        client._replace_with_retry(path, client.ask_root / job_id)
                        except (OSError, ValueError, KeyError):
                            pass
                    continue
                try:
                    envelope = json.loads((path / "job.json").read_text(encoding="utf-8"))
                    if str(envelope.get("producer_id", "")).casefold() != socket.gethostname().casefold():
                        continue
                    ask = json.loads((path / "ask_manifest.json").read_text(encoding="utf-8"))
                    self.repository.register(path.name, ask, envelope)
                except (OSError, ValueError, KeyError):
                    continue

    def _refresh_pending_schedule(self, records, *, retry_failed=False):
        retry_due_times = []
        for record in records:
            retry_at = record.get("collection_retry_at")
            if record.get("harvest_state") != "HARVEST_FAILED" or not retry_at:
                continue
            try:
                due = datetime.fromisoformat(str(retry_at).replace("Z", "+00:00"))
                if due.tzinfo is None:
                    due = due.replace(tzinfo=timezone.utc)
                else:
                    due = due.astimezone(timezone.utc)
            except (ValueError, OverflowError):
                continue
            if due <= datetime.now(timezone.utc):
                self.repository.update(record["ask_id"], harvest_state="AWAITING_HARVEST", collection_retry_at="")
                record.update(harvest_state="AWAITING_HARVEST", collection_retry_at="")
            else:
                retry_due_times.append(due)
        if retry_failed:
            for record in records:
                if record.get("harvest_state") == "HARVEST_FAILED":
                    self.repository.update(record["ask_id"], harvest_state="AWAITING_HARVEST", error="",
                                           collection_retry_at="")
                    record.update(harvest_state="AWAITING_HARVEST", error="", collection_retry_at="")
        self._has_pending_work = any(
            row.get("harvest_state") not in {"APPLIED", "FAILED", "SUPERSEDED", "HARVEST_FAILED"}
            for row in records
        )
        self._next_retry_due_at = min(retry_due_times) if retry_due_times and not retry_failed else None

    def sweep(self, *, retry_failed=False, full_discovery=True):
        from zet.services.storage_health_service import StorageUnavailable
        self._refresh_host_app()
        try:
            self.recovery.health.require("queue", "application")
        except StorageUnavailable:
            return []
        try:
            with file_lock(self.root / "Locks/coordinator.lock", timeout=0.05):
                return self._sweep(retry_failed=retry_failed, full_discovery=full_discovery)
        except TimeoutError:
            return []

    def _refresh_host_app(self):
        app = self.resolve_app(self.app.universe_id)
        if app is self.app:
            return
        self.app = app
        self.root = app.ai_proxy_service.ai_proxy_path_service.lifecycle.root
        self.repository = AIJobRepository(self.root)
        from zet.services.storage_recovery_service import StorageRecoveryService
        self.recovery = StorageRecoveryService(app)

    def run_downtime_now(self, payload):
        """Page action waits for routine collection, then rechecks under its lease."""
        from zet.services.downtime_render_service import DowntimeRenderService
        self._refresh_host_app()
        try:
            lease = file_lock(self.root / "Locks/coordinator.lock")
            lease.__enter__()
        except TimeoutError:
            return {"outcome": "rejected", "reason": "coordinator_busy"}
        try:
            self.recovery.health.require("queue", "application", "library")
            return DowntimeRenderService.run_now(self, payload)
        finally:
            lease.__exit__(None, None, None)

    def _sweep(self, *, retry_failed=False, full_discovery=True):
        from zet.services.storage_health_service import StorageUnavailable
        from zet.services.ai_job_cleanup_service import AIJobCleanupService
        cutoff = time.monotonic() - 300
        self._image_poll_at = {key: due for key, due in self._image_poll_at.items() if due >= cutoff}
        AIJobCleanupService(self.app.ai_proxy_service.ai_proxy_path_service).cleanup_pending(self._settle_deleted)
        lifecycle = self.app.ai_proxy_service.ai_proxy_path_service.lifecycle
        before = {row.get("ask_id") for _, row in lifecycle.iter_receipts() or ()} if full_discovery else set()
        if full_discovery:
            self.import_legacy_history()
            self.adopt()
            self._next_full_discovery_at = time.monotonic() + self.idle_interval
        records = list(self.repository.summaries())
        self._refresh_pending_schedule(records, retry_failed=retry_failed)
        universes = {self.app.universe_id}
        if full_discovery:
            universes.update(item["universe_id"] for item in self.app.universe_service.list_universes())
        universes.update(row.get("universe_id") for row in records
                         if row.get("harvest_state") not in {"APPLIED", "FAILED", "SUPERSEDED"}
                         or row.get("board_application_state") == "PENDING")
        workflow_root = self.root / "Workflows"
        if full_discovery and workflow_root.is_dir():
            for path in workflow_root.glob("*.json"):
                try:
                    task = json.loads(path.read_text(encoding="utf-8"))
                    if task.get("status") in {"WAITING", "RUNNING"}:
                        universes.add(task["universe_id"])
                        self._has_pending_work = True
                except (OSError, ValueError, KeyError):
                    continue
        for universe in universes - {"", None}:
            try:
                app = self.resolve_app(universe)
                if full_discovery:
                    if not hasattr(app, "_storage_recovery"):
                        from zet.services.storage_recovery_service import StorageRecoveryService
                        app._storage_recovery = StorageRecoveryService(app)
                    try:
                        app._storage_recovery.recover()
                    except StorageUnavailable:
                        continue
                    except Exception:
                        logging.getLogger(__name__).exception("Unable to recover local batches for %s; continuing AI collection", universe)
                    try:
                        from zet.services.fitting_room_service import FittingRoomService
                        FittingRoomService(app, Path(__file__).resolve().parents[2]).resume()
                    except Exception:
                        logging.getLogger(__name__).exception("Unable to resume Fitting Room runs for %s", universe)
                    if universe not in self._costume_pose_resumed:
                        try:
                            from zet.services.costume_pose_service import CostumePoseService
                            CostumePoseService(app).resume()
                            self._costume_pose_resumed.add(universe)
                        except Exception:
                            logging.getLogger(__name__).exception("Unable to resume Costume Pose renders for %s", universe)
                if full_discovery and universe not in self._discovered:
                    self._adopt_narrative(app)
                    self._discovered.add(universe)
                universe_records = [row for row in records if row.get("universe_id") == universe]
                eligible_records = [row for row in universe_records
                                    if row.get("harvest_state") not in {"APPLIED", "FAILED", "SUPERSEDED"}
                                    or row.get("board_application_state") == "PENDING"]
                candidates = [
                    row for row in eligible_records
                    if (not lifecycle.read_receipt(row.get("ask_id", "")) or
                        (row.get("consumer") in {"zet-character-containers", "zet-minor-collections"}
                         and row.get("board_application_state") == "PENDING"))
                    and row.get("harvest_state") not in {"SUPERSEDED", "HARVEST_FAILED"}
                    and not self.repository.is_deleted(row.get("ask_id", ""))
                ]
                self._collect_app(app, [self.repository.get(row["ask_id"]) for row in candidates],
                                  discover=full_discovery, workflow_records=eligible_records)
            except StorageUnavailable:
                continue
            except Exception:
                logging.getLogger(__name__).exception("Unable to collect AI work for %s", universe)
        try:
            from zet.services.storage_maintenance_service import StorageMaintenanceService
            StorageMaintenanceService(self.app.config).run_if_due()
        except Exception:
            logging.getLogger(__name__).exception("Zet local storage maintenance failed")
        try:
            from zet.services.downtime_render_service import DowntimeRenderService
            DowntimeRenderService.sweep(self)
        except Exception:
            logging.getLogger(__name__).exception("Downtime admission failed; collection remains active")
        if not full_discovery:
            return []
        return [row for _, row in lifecycle.iter_receipts() or () if row.get("ask_id") not in before]

    def import_legacy_history(self, batch_size=200):
        """Bounded metadata-only adoption; archived payloads remain untouched."""
        paths = self.app.ai_proxy_service.ai_proxy_path_service
        marker = self.root / "history-import.json"
        try:
            progress = json.loads(marker.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            progress = {}
        if progress.get("complete"):
            return
        archive = paths.harvested_archive_root()
        candidates = sorted(path for path in archive.glob("*/*/harvest_manifest.json")
                            if str(path) > progress.get("cursor", "")) if archive.is_dir() else []
        for path in candidates[:batch_size]:
            try:
                harvest = json.loads(path.read_text(encoding="utf-8"))
                ask = json.loads((path.parent / "ask_manifest.json").read_text(encoding="utf-8"))
                envelope_path = path.parent / "job.json"
                envelope = json.loads(envelope_path.read_text(encoding="utf-8")) if envelope_path.is_file() else {}
                producer = str(envelope.get("producer_id") or "")
                if producer and producer.casefold() != socket.gethostname().casefold():
                    continue
                job_id = ask.get("ask_id") or harvest.get("ask_id")
                if not job_id or self.repository.is_deleted(job_id) or paths.lifecycle.read_receipt(job_id) or harvest.get("status") == "HARVESTED_FOR_EXTERNAL_CONSUMER":
                    continue
                answer_path = path.parent / "answer_manifest.json"
                answer = json.loads(answer_path.read_text(encoding="utf-8")) if answer_path.is_file() else {}
                completion_stamp = str(harvest.get("harvested_at") or answer.get("completed_at") or "")
                if completion_stamp:
                    try:
                        completed = datetime.fromisoformat(completion_stamp.replace("Z", "+00:00"))
                        completed = completed.replace(tzinfo=timezone.utc) if completed.tzinfo is None else completed
                        if completed.astimezone(timezone.utc) < datetime.now(timezone.utc) - timedelta(
                            days=max(1, int(self.app.config.storage_completed_retention_days))
                        ):
                            continue
                    except (ValueError, OverflowError):
                        pass
                self.repository.register(job_id, ask, {"created_at": envelope.get("created_at", ""), "producer_id": producer, "files": []})
                record = self.repository.get(job_id)
                paths.lifecycle.write_receipt(job_id, {"ask_id": job_id, "universe_id": ask.get("universe_id", ""),
                    "provider": record.get("provider", ""), "model": record.get("model", ""), "owner": record.get("owner", {}),
                    "task_type": ask.get("task_type", ""), "asset_id": ask.get("asset_id"),
                    "status": harvest.get("status", "COMPLETE"), "answer_status": answer.get("status", ""),
                    "message": harvest.get("message", ""), "error_message": answer.get("error_message", ""),
                    "harvested_at": harvest.get("harvested_at") or answer.get("completed_at", ""),
                    "recorded_at": harvest.get("harvested_at") or answer.get("completed_at", ""),
                    "imported_at": timestamp(), "legacy_source": str(path)})
            except (OSError, ValueError, KeyError):
                continue
        write_json_atomic(marker, {"cursor": str(candidates[min(batch_size, len(candidates)) - 1]) if candidates else progress.get("cursor", ""),
                                   "complete": len(candidates) <= batch_size})

    @staticmethod
    def _adopt_narrative(app):
        repository = app.narrative_scene_service.repository
        for story in repository.stories():
            for scene in story["scene_ids"]:
                try:
                    for target in repository.read(story["id"], scene)["target_ids"]:
                        record = repository.read(story["id"], scene, target)
                        if any(job.get("status") in {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"} for job in record["jobs"].values()):
                            app.narrative_generation_service.detail(story["id"], scene, target)
                except KeyError:
                    continue

    def _collect_app(self, app, records, *, discover=True, workflow_records=None):
        paths = app.ai_proxy_service.ai_proxy_path_service
        jobs = paths.jobs
        if discover:
            try:
                app._harvest_current_universe()
            except Exception:
                logging.getLogger(__name__).exception("Legacy collection failed for %s; continuing other consumers", app.universe_id)
        for record in records:
            job_id = record["ask_id"]
            if record.get("logical_job_id"):
                continue
            if record.get("harvest_state") == "SUPERSEDED":
                continue
            if self.repository.is_deleted(job_id):
                continue
            receipt = paths.lifecycle.read_receipt(job_id)
            if receipt and not (record.get("consumer") in {"zet-character-containers", "zet-minor-collections"}
                                and record.get("board_application_state") == "PENDING"):
                continue
            if record.get("harvest_state") == "HARVEST_FAILED":
                continue
            ask = record.get("manifest", {})
            consumer = record.get("consumer", "zet")
            if consumer == "zet-image-generation":
                key = (app.universe_id, ask.get("ad_hoc_request_id") or job_id)
                now = time.monotonic()
                if now < self._image_poll_at.get(key, 0):
                    continue
                self._image_poll_at[key] = now + 30
            try:
                handler = self.handlers.get(consumer)
                if handler is not None:
                    if not receipt and jobs.ready_answer(job_id):
                        jobs.repository.update(job_id, harvest_state="HARVESTING")
                    handler(app, record, jobs)
                elif consumer != "zet" and jobs.ready_answer(job_id):
                    raise ValueError(f"No registered result handler for {consumer}; result retained")
            except Exception as exc:
                from zet.services.ai_job_service import AIExecutionError
                if consumer in {"zet-structured", "zet_ollama_model_service"} and isinstance(exc, AIExecutionError):
                    write_json_atomic(paths.lifecycle.root / "StructuredResults" / f"{job_id}.json", {"error": str(exc)})
                    jobs.finish(job_id, status="FAILED", message=str(exc))
                else:
                    jobs.repository.collection_failed(job_id, exc, stage="consumer_application")
        # These handlers apply render/review transitions; they never run provider calls.
        if discover:
            try:
                minor = app.quick_character_wizard_service
                for session in minor.pending_collection_records():
                    try:
                        minor.get_character(session["session_id"])
                    except Exception:
                        logging.getLogger(__name__).exception("Minor Character result application failed")
            except Exception:
                logging.getLogger(__name__).exception("Unable to discover Minor Character work")
            AIWorkflowService(app).resume()
        else:
            workflow_ids = {
                (record.get("manifest") or {}).get("workflow_id")
                or (record.get("owner") or {}).get("workflow_id")
                for record in (workflow_records if workflow_records is not None else records)
            }
            workflow_ids.discard(None)
            if workflow_ids:
                workflows = AIWorkflowService(app)
                for workflow_id in workflow_ids:
                    workflows.resume_task(workflow_id)
