"""Durable interview, synthesis and candidate lifecycle; no legacy scene orchestration."""
from zet.services.image_candidate_board_service import cleanup, remove, retry_request
from zet.services.image_candidate_board_service import record_harvests, record_render_start, record_render_completion
from zet.services.llm_role_service import resolve_role_model
from dataclasses import asdict
from copy import deepcopy
from io import BytesIO
import json
import hashlib
from concurrent.futures import ThreadPoolExecutor
import threading
from pathlib import Path
import random
from PIL import Image

from zet.models.narrative import NarrativeCandidate, new_id
from zet.services.atomic_file_service import write_bytes_atomic
from zet.services.narrative_prompt_service import assemble_prompt, llm_request, prompt_fragments, prompt_input_basis, visual_elements
from zet.services.narrative_interview_service import interview_review
from zet.services.narrative_proxy_service import CONSUMER, NarrativeProxyService
from zet.services.image_render_request import draft_upscale_request, verify_upscale_output
from zet.services.render_slot_service import verify_input
from zet.services.image_candidate_board_service import allocate, lock as lock_candidate, select as select_candidate, unlock as unlock_candidate, validate_membership


ACTIVE = {"SUBMITTING", "QUEUED", "RUNNING", "DISPATCHING"}
_LUNA_REVIEW_WORKERS = ThreadPoolExecutor(max_workers=2, thread_name_prefix="zet-narrative-luna-review")
_LUNA_REVIEW_ACTIVE = set()
_LUNA_REVIEW_ACTIVE_LOCK = threading.Lock()


class NarrativeGenerationService:
    def __init__(self, author):
        self.author = author
        self.repository = author.repository
        self.proxy = NarrativeProxyService(author.app)
        self.assembly = author.app.narrative_assembly_service
    def detail(self, story: str, scene: str, target: str) -> dict:
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            self._refresh(story, scene, target, record)
            self._reconcile_luna(story, scene, target, record)
            return self.author.target(story, scene, target)

    def progress(self, story: str, scene: str, target: str) -> dict:
        """Refresh queue state while returning only the fields needed for polling."""
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            self._refresh(story, scene, target, record)
            self._reconcile_luna(story, scene, target, record)
            jobs = [{"id": job["id"], "status": job["status"], "candidate_id": job.get("candidate_id"),
                     "candidate_ids": job.get("candidate_ids", [])}
                    for job in record["jobs"].values()]
            slots = [{"slot": index, "candidate_id": cid, "job_id": item.get("job_id"),
                      "status": item["status"]}
                     for index, cid in enumerate(record["slots"], 1)
                     if cid and (item := record["candidates"].get(cid))]
            review = record.get("luna_review", {})
            return {"jobs": jobs, "slots": slots,
                    "luna_review": {key: review[key] for key in ("status", "active_id") if key in review}}

    def _reconcile_luna(self, story, scene, target, record):
        review = record.get("luna_review", {})
        if review.get("status") == "RUNNING":
            with _LUNA_REVIEW_ACTIVE_LOCK:
                if review.get("active_id") in _LUNA_REVIEW_ACTIVE:
                    return
            review.update(status="INTERRUPTED", active_id="")
        elif not self.author.mark_outdated_luna(record):
            return
        self.repository.write(record, story, scene, target)

    @staticmethod
    def _invalidate_luna_for_harvest(record):
        review = record.get("luna_review", {})
        if review.get("status") in {"COMPLETE", "RUNNING"}:
            review.update(status="OBSOLETE", active_id="")

    def luna_review(self, story: str, scene: str, target: str, *, _review_id: str = "") -> dict:
        """Review and rank completed target images using their frozen render inputs."""
        import hashlib
        from datetime import datetime, timezone
        from pathlib import Path
        from uuid import uuid4
        from zet.services.local_image_ranking_service import review_images_with_luna

        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            self._refresh(story, scene, target, record)
            candidates = [record["candidates"][cid] for cid in record["slots"] if cid
                          and record["candidates"].get(cid, {}).get("status") == "COMPLETE"
                          and record["candidates"][cid].get("image")]
            if not candidates:
                raise ValueError("Generate at least one image before running Luna Review.")
            review_id = _review_id or uuid4().hex
            ids = [candidate["id"] for candidate in candidates]
            folder = self.repository.folder(story, scene, target)
            images = [(folder / candidate["image"]).resolve() for candidate in candidates]
            hashes = {cid: hashlib.sha256(image.read_bytes()).hexdigest() for cid, image in zip(ids, images)}
            previous = record.get("luna_review", {})
            if not _review_id:
                if previous.get("status") == "RUNNING":
                    with _LUNA_REVIEW_ACTIVE_LOCK:
                        if previous.get("active_id") in _LUNA_REVIEW_ACTIVE:
                            return previous
                    previous = {**previous, "status": "INTERRUPTED", "active_id": ""}
                record["luna_review"] = {**previous, "status": "RUNNING", "active_id": review_id}
                self.repository.write(record, story, scene, target)
                from zet.services.todo_service import TodoService
                TodoService(self.author.app).apply(f"luna-start:{story}:{scene}:{target}:{review_id}",
                    clear=[("board-filled", {"story": story, "scene": scene, "target": target})])
                with _LUNA_REVIEW_ACTIVE_LOCK:
                    _LUNA_REVIEW_ACTIVE.add(review_id)
            elif previous.get("active_id") != review_id:
                return previous
        if not _review_id:
            _LUNA_REVIEW_WORKERS.submit(self._run_luna_review_worker, story, scene, target, review_id)
            return {"status": "RUNNING", "active_id": review_id}
        criteria = (f"Rank all completed Narrative {record.get('kind', 'scene')} images together. Assess fidelity to the current prompt, "
                    "story and source continuity, composition, subject readability, and visible image artifacts. "
                    "Give every image a specific full assessment and rank the set from strongest to weakest.")
        review_candidates = [{**candidate, "candidate_id": cid, "image_path": image}
                             for candidate, cid, image in zip(candidates, ids, images)]
        current_prompt = record.get("prompt", "")
        if (record.get("kind") == "assembly" and record.get("prompt_provenance", {}).get("assembly_mode", "finish_composite")
                != record.get("assembly_mode", "finish_composite")):
            current_prompt = ""
        try:
            current_detail = self.author.target(story, scene, target)
            if current_detail.get("kind") == "assembly":
                current_references = []
                if current_detail.get("assembly_mode") == "assemble_references":
                    manifest = self.assembly.reference_manifest(story, scene, current_detail)
                    folder = self.repository.folder(story, scene, target)
                    layer_files = {layer["id"]: layer["source_file"] for layer in current_detail["layers"]}
                    current_references = [{**item, "path": str(folder / layer_files[item["layer_id"]]),
                                           "label": item.get("label", ""),
                                           "sha256": hashlib.sha256((folder / layer_files[item["layer_id"]]).read_bytes()).hexdigest()}
                                          for item in manifest]
            else:
                current_references = self.author.references(current_detail)
        except (ValueError, OSError, KeyError):
            current_references = []
        try:
            entries, model, prompt = review_images_with_luna(criteria=criteria, candidates=review_candidates,
                current_prompt=current_prompt, current_references=current_references,
                paths=self.author.app.ai_proxy_service.ai_proxy_path_service,
                owner={"story": story, "scene": scene, "target": target, "luna_review_id": review_id})
            result = {"status": "COMPLETE", "active_id": "", "candidate_ids": ids,
                      "image_hashes": hashes, "entries": entries, "prompt": prompt, "model": model,
                      "recorded_at": datetime.now(timezone.utc).isoformat()}
        except Exception as exc:
            result = {**previous, "status": "FAILED", "active_id": "", "error": str(exc)}
        with self.repository.lock():
            current = self.repository.read(story, scene, target)
            if (current.get("luna_review", {}).get("active_id") == review_id
                    and current.get("luna_review", {}).get("status") == "RUNNING"):
                if result.get("status") == "COMPLETE":
                    current_ids = [cid for cid in current["slots"] if cid and current["candidates"].get(cid, {}).get("image")]
                    if set(current_ids) != set(ids):
                        result = {**previous, "status": "FAILED", "active_id": "", "error": "Target candidate set changed while Luna Review was running."}
                    for cid, digest in hashes.items():
                        candidate = current["candidates"].get(cid)
                        image = (folder / candidate["image"]).resolve() if candidate and candidate.get("image") else None
                        if not image or not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != digest:
                            result = {**previous, "status": "FAILED", "active_id": "", "error": "Target images changed while Luna Review was running."}
                            break
                current["luna_review"] = result
                self.repository.write(current, story, scene, target)
                if result.get("status") == "COMPLETE":
                    from zet.services.todo_service import TodoService
                    owner = {"story": story, "scene": scene, "target": target}
                    route = {"page": "narrative", "workspace": "story", **owner}
                    TodoService(self.author.app).apply(f"luna:{story}:{scene}:{target}:{review_id}",
                        add=[("luna-review-completed", owner, route,
                            f"Luna review completed · {self._queue_titles(story, scene, target).get('target', target)}")])
        return result

    def _run_luna_review_worker(self, story, scene, target, review_id):
        try:
            self.luna_review(story, scene, target, _review_id=review_id)
        finally:
            with _LUNA_REVIEW_ACTIVE_LOCK:
                _LUNA_REVIEW_ACTIVE.discard(review_id)

    def fill_downtime(self, story, scene, target, *, limit, render_mode="final"):
        from zet.services.downtime_render_service import fill_downtime_slots
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            return fill_downtime_slots(limit, record["slots"],
                lambda: self.repository.read(story, scene, target)["slots"],
                lambda count: self.start(story, scene, target,
                    {"action": "render", "render_mode": render_mode, "count": count}),
                candidates=record["candidates"])

    def start(self, story: str, scene: str, target: str, data: dict) -> dict:
        with self.repository.lock():
            self.repository.ensure_writable(story)
            record = self.repository.read(story, scene, target)
            self._refresh(story, scene, target, record)
            kind = data.get("action", "generate")
            restart_interview = kind == "restart_interview"
            if restart_interview:
                if data.get("retry_job_id"):
                    raise ValueError("Restart an interview from current inputs, without a retry job.")
                kind = "interview"
            replay = None
            if data.get("retry_job_id"):
                previous = record["jobs"].get(data["retry_job_id"], {})
                if previous.get("interview_history_cleared"):
                    raise ValueError("This interview was cleared. Continue the current interview instead.")
                if (previous.get("status") != "FAILED" or previous.get("kind") not in {"interview", "synthesize", "generate"}
                        or not (previous.get("detail", {}).get("kind") == "assembly"
                                or previous.get("detail", {}).get("source_snapshot", {}).get("image_file"))):
                    raise ValueError("Choose a failed assembly or backdrop adaptation job to retry.")
                replay = previous
                kind = previous["kind"]
            if kind in {"rerun_interview", "rerun_prompt"}:
                previous = record["jobs"].get(data.get("job_id"), {})
                if previous.get("interview_history_cleared"):
                    raise ValueError("This interview was cleared. Continue the current interview instead.")
                expected = {"interview"} if kind == "rerun_interview" else {"synthesize", "generate"}
                if previous.get("kind") not in expected:
                    raise ValueError("Choose a previous interview or prompt job.")
                replay = previous
                kind = "interview" if kind == "rerun_interview" else "synthesize"
            if kind not in {"interview", "synthesize", "generate", "render"}:
                raise ValueError("Unknown narrative generation action.")
            detail = self.author.target(story, scene, target)
            candidate_id = data.get("interview_candidate_id")
            if candidate_id and (data.get("action") not in {"interview", "restart_interview"} or detail["kind"] != "subscene"):
                raise ValueError("Images can only be attached to a new subscene interview.")
            model_field = "interview_model" if kind == "interview" else "prompt_model"
            scene_record = self.repository.read(story, scene)
            model = (replay["model"] if replay and replay.get("model") else resolve_role_model(
                self.author.app.config, "narrative_interview" if kind == "interview" else "narrative_prompt",
                record[model_field] or scene_record.get(model_field, "")))
            evidence = deepcopy(replay.get("interview_evidence")) if replay else None
            payload = None
            if candidate_id:
                candidate = record["candidates"].get(candidate_id)
                if not candidate or candidate.get("status") != "COMPLETE" or not candidate.get("image"):
                    raise ValueError("The chosen rendered image is no longer available. Choose another image.")
                folder = self.repository.folder(story, scene, target).resolve()
                source = (folder / candidate["image"]).resolve()
                if not source.is_relative_to(folder) or not source.is_file():
                    raise ValueError("The chosen rendered image is unavailable.")
                payload = source.read_bytes()
                evidence = {"candidate_id": candidate_id, "slot": candidate["slot"], "sha256": hashlib.sha256(payload).hexdigest(), "suffix": source.suffix}
            elif evidence:
                folder = self.repository.folder(story, scene, target).resolve()
                source = (folder / evidence["file"]).resolve()
                if not source.is_relative_to(folder) or not source.is_file():
                    raise ValueError("The saved interview image is unavailable.")
                payload = source.read_bytes()
                if hashlib.sha256(payload).hexdigest() != evidence["sha256"]:
                    raise ValueError("The saved interview image has changed.")
            if evidence:
                from zet.services.ai_model_catalog_service import AIModelCatalogService
                AIModelCatalogService(self.author.app.config.base_ai_queue_path, config=self.author.app.config).validate(model, required=["vision"])
            if not replay and kind != "render" and detail.get("universe_style") and detail.get("style_source") != "target override" and not detail["universe_style"]["text"]:
                raise ValueError("Set the selected universe style before generating a prompt.")
            if restart_interview:
                record["interview"] = []
                detail["interview"] = []
                for previous in record["jobs"].values():
                    if previous["kind"] == "interview":
                        previous["interview_history_cleared"] = True
                        if previous.get("review", {}).get("status") == "pending":
                            previous["review"]["status"] = "superseded"
            baseline = detail_without_jobs(detail)
            if replay:
                detail = deepcopy(replay["detail"])
            if detail["kind"] == "backdrop" and detail.get("source_snapshot", {}).get("image_file"):
                if kind in {"generate", "render", "interview", "synthesize"} and detail.get("backdrop_link_mode") == "unmodified":
                    raise ValueError("Use the local reuse action for this backdrop mode.")
            if kind == "render" and detail["kind"] == "assembly" and record["prompt_provenance"].get("assembly_mode", "finish_composite") != detail.get("assembly_mode", "finish_composite"):
                raise ValueError("The prompt belongs to another assembly mode. Write or edit the prompt before rendering.")
            if kind == "render" and detail.get("prompt_state") != "ready":
                reason = {"stale": "Preparation changed. Update the prompt, then render.",
                          "unknown": "Prompt readiness is unknown. Update or save the prompt before rendering."}
                raise ValueError(reason.get(detail.get("prompt_state"), "Write or save a prompt before rendering."))
            refs = [] if detail["kind"] == "assembly" else (deepcopy(replay["references"]) if replay else self.author.references(detail))
            job = {"id": new_id(), "kind": kind, "status": "SUBMITTING", "error": "", "detail": detail_without_jobs(detail),
                   "references": refs, "candidate_ids": [], "result": None, "baseline": baseline,
                   "queue_titles": self._queue_titles(story, scene, target, detail),
                   "model": model, "provider": "codex" if model.startswith("codex:") else "ollama",
                   "provenance": {"model": model, "provider": "codex" if model.startswith("codex:") else "ollama"}}
            if kind in {"generate", "render"}:
                sizing = deepcopy(replay.get("render_sizing")) if replay else None
                if sizing is None and not replay:
                    from zet.services.image_sizing_service import resolve_image_sizing
                    ratio = detail["aspect_ratio"] if detail["kind"] == "subscene" else detail["scene_canvas"]
                    if "aspect_ratio" in data and data["aspect_ratio"] != ratio:
                        raise ValueError("Render aspect ratio must match the target canvas.")
                    sizing = resolve_image_sizing(self.author.app.config, data.get("render_mode", "draft"), ratio)
                if sizing:
                    job["render_sizing"] = sizing
                    job["detail"].update(width=sizing["width"], height=sizing["height"])
            if evidence:
                evidence["file"] = f"snapshots/{job['id']}/interview-image{evidence.get('suffix', '.png')}"
                write_bytes_atomic(self.repository.folder(story, scene, target) / evidence["file"], payload)
                job["interview_evidence"] = evidence
            job["provenance"]["visual_style"] = {"source": detail.get("style_source", "saved scene"),
                                                  "text": detail["context"].get("style", ""),
                                                  "universe": detail.get("universe_style")}
            if kind == "render":
                job["provenance"]["visual_style"] = deepcopy(detail.get("prompt_provenance", {}).get(
                    "visual_style", {"source": "saved prompt; style metadata unavailable", "text": ""}))
            if detail["kind"] == "assembly":
                mode = detail.get("assembly_mode", "finish_composite")
                job["assembly_mode"] = job["provenance"]["assembly_mode"] = mode
                snapshot, refs = self.assembly.snapshot(story, scene, job["detail"], job["id"],
                                                        include_composite=kind in {"generate", "render"})
                job["assembly_snapshot"], job["references"] = snapshot, refs
                job["detail"]["layers"] = snapshot["layers"]
                job["detail"]["assembly_references"] = refs
                detail = job["detail"]
            else:
                # Freeze reference bytes as well as their ordered bindings before dispatch.
                if replay:
                    refs = deepcopy(replay["references"])
                frozen = []
                for index, reference in enumerate(refs):
                    source = Path(reference["path"])
                    path = self.repository.folder(story, scene, target) / "snapshots" / job["id"] / f"reference-{index}{source.suffix}"
                    write_bytes_atomic(path, source.read_bytes())
                    frozen.append({**reference, "path": str(path)})
                job["references"] = frozen
            if kind in {"synthesize", "generate", "render"}:
                job["prompt_input_basis"] = prompt_input_basis(job["detail"])
            if kind in {"generate", "render"}:
                mode = (job.get("render_sizing") or {}).get("render_mode", "draft")
                board = record["slots"]
                count = data.get("count", 1)
                if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= len(board):
                    raise ValueError("Generate between one and eight images.")
                if data.get("seed_candidate_id"):
                    raise ValueError("Seed selection is no longer available.")
                replay_seeds = {}
                if replay and replay.get("candidate_ids"):
                    originals = [record["candidates"].get(cid) for cid in replay["candidate_ids"]]
                    if (len(originals) != count or any(not item or type(item.get("seed")) is not int
                            or type(item.get("slot")) is not int
                            or not 1 <= item["slot"] <= len(board) or board[item["slot"] - 1] != item["id"]
                            for item in originals)):
                        raise ValueError("The saved retry candidates or their seeds are unavailable.")
                    replay_seeds = {item["slot"] - 1: item["seed"] for item in originals}
                slot = data.get("slot")
                if replay_seeds:
                    slots = list(replay_seeds)
                elif slot is not None:
                    if isinstance(slot, bool) or not isinstance(slot, int) or not 1 <= slot <= 8:
                        raise ValueError("Choose a slot from 1 to 8.")
                    if "expected_candidate_id" in data and board[slot - 1] != data.get("expected_candidate_id"):
                        raise ValueError("This slot changed. Refresh the board and choose the replacement again.")
                    slots = allocate(board, record["candidates"], record["selected_id"], count, slot, ACTIVE)
                else:
                    slots = allocate(board, record["candidates"], record["selected_id"], count, active=ACTIVE)
                if kind == "render" and not record["prompt"].strip():
                    raise ValueError("Enter a prompt before rendering.")
                for index in slots:
                    previous = board[index]
                    if previous:
                        old = record["candidates"][previous]
                        if old["status"] in ACTIVE:
                            raise ValueError("Wait for this image to finish before replacing it.")
                        if old["locked"] or record["selected_id"] == previous:
                            raise ValueError("Clear the protected image with confirmation before replacing it.")
                        self._remove_candidate(story, scene, target, record, previous)
                    seed = replay_seeds[index] if index in replay_seeds else random.SystemRandom().randrange(0, 2**63 - 1)
                    candidate = asdict(NarrativeCandidate(target, index + 1, seed))
                    if job.get("render_sizing"):
                        candidate.update(job["render_sizing"])
                    if detail["kind"] == "assembly":
                        candidate["assembly_mode"] = job["assembly_mode"]
                    record["candidates"][candidate["id"]] = candidate
                    board[index] = candidate["id"]
                    job["candidate_ids"].append(candidate["id"])
            record["jobs"][job["id"]] = job
            if kind != "render":
                record["active_llm_job"] = job["id"]
            self.repository.write(record, story, scene, target)
            self._cleanup_pending(story, scene, target, record)
            try:
                if kind == "render":
                    job["result"] = record["prompt"]
                    job["status"] = "DISPATCHING"
                    self.repository.write(record, story, scene, target)
                    self._stage_renders(story, scene, target, record, job, record["prompt"])
                    job["status"] = "COMPLETE"
                else:
                    message = replay.get("message", "") if replay else str(data.get("message") or "")
                    job["message"] = message
                    if kind == "interview":
                        record["interview"].append({"role": "user", "text": message})
                    request, schema = llm_request(detail, kind, message, interview_evidence=evidence)
                    job["request"], job["schema"] = request, schema
                    # Exact replay also retains original request wording and interview history.
                    if replay and replay.get("request"):
                        job["request"] = replay["request"]
                        schema = deepcopy(replay.get("schema", schema))
                        job["schema"] = schema
                        job["prepared_request"] = deepcopy(replay.get("prepared_request") or {})
                    self.repository.write(record, story, scene, target)
                    self.proxy.publish(story, scene, target, job, job["request"], schema=schema)
                    job["status"] = "QUEUED"
            except Exception as exc:
                from zet.services.storage_health_service import pause_on_storage_error
                pause_on_storage_error(self.author.app.config, exc)
                self._fail(record, job, str(exc))
            self.repository.write(record, story, scene, target)
            return self.author.target(story, scene, target)

    def _stage_renders(self, story, scene, target, record, parent, prompt):
        for candidate_id in parent["candidate_ids"]:
            candidate = record["candidates"].get(candidate_id)
            if candidate is None:
                continue
            if candidate["job_id"]:
                continue
            job = {"id": new_id(), "kind": "image", "status": "SUBMITTING", "error": "",
                   "candidate_id": candidate_id, "slot": candidate["slot"], "result": None,
                   "queue_titles": deepcopy(parent.get("queue_titles") or self._queue_titles(story, scene, target))}
            if parent.get("render_sizing"):
                job["render_sizing"] = deepcopy(parent["render_sizing"])
            record["jobs"][job["id"]] = job
            candidate["job_id"] = job["id"]
            candidate["prompt"] = prompt
            if parent["detail"].get("source_snapshot", {}).get("image_file"):
                candidate["source_snapshot"] = deepcopy(parent["detail"]["source_snapshot"])
                candidate["backdrop_adaptation"] = deepcopy(parent["detail"].get("backdrop_adaptation", {}))
            candidate["prompt_provenance"] = deepcopy(parent["detail"].get("prompt_provenance", {}) if parent["kind"] == "render" else
                                                        {**parent.get("provenance", {}), "job_id": parent["id"], "edited": False,
                                                         "prompt_fragments": parent.get("prompt_fragments")})
            request = candidate.get("render_request")
            if not request:
                request = self._render_request(target, candidate, parent, prompt)
                candidate["render_request"] = request
            job["render_request"] = deepcopy(request)
            if parent.get("assembly_snapshot"):
                candidate["assembly_snapshot"] = parent["assembly_snapshot"]
                candidate["assembly_mode"] = job["assembly_mode"] = parent.get("assembly_mode", "finish_composite")
            record_render_start(candidate)
            self.repository.write(record, story, scene, target)
            try:
                self.proxy.publish(story, scene, target, job, prompt, references=parent["references"],
                                   width=parent["detail"]["width"], height=parent["detail"]["height"], seed=candidate["seed"])
                job["status"] = candidate["status"] = "QUEUED"
            except Exception as exc:
                from zet.services.storage_health_service import pause_on_storage_error
                pause_on_storage_error(self.author.app.config, exc)
                job["status"] = candidate["status"] = "FAILED"
                job["error"] = candidate["error"] = str(exc)
            self.repository.write(record, story, scene, target)

    def _render_request(self, target, candidate, parent, prompt):
        from zet.services.image_render_request import ImageRenderRequest

        project = Path(__file__).resolve().parents[2]
        profiles = json.loads(self.author.app.config.state_file(project, "Local_Render_Presets.json").read_text(encoding="utf-8"))
        profile = profiles.get("comfyui-qwen-narrative")
        if not isinstance(profile, dict):
            raise ValueError("The Narrative render profile is unavailable.")
        settings = {key: profile[key] for key in (
            "diffusion_model", "text_encoder", "vae", "steps", "cfg", "sampler_name",
            "scheduler", "denoise", "disable_prompt_globals", "reference_max_pixels",
            "reference_total_max_pixels") if key in profile}
        settings.update(deepcopy(parent.get("render_sizing", {})))
        settings["profile"] = "comfyui-qwen-narrative"
        settings["profile_snapshot"] = profile
        settings["checkpoint"] = self.author.app.config.comfyui_checkpoint or profile.get("diffusion_model", "")
        request = ImageRenderRequest(self.author.app.config.universe_id, target, candidate["id"], prompt,
            tuple(deepcopy(parent.get("references", []))), settings, candidate["seed"],
            deepcopy(candidate.get("prompt_provenance", {})))
        return request.to_dict()

    def _refresh(self, story, scene, target, record):
        release = []
        harvested = []
        for job in list(record["jobs"].values()):
            if job["kind"] == "image" and job["status"] in ACTIVE:
                candidate = record["candidates"].get(job.get("candidate_id"))
                slot = (candidate or {}).get("slot", 0)
                if (not candidate or candidate.get("job_id") != job["id"]
                        or job.get("slot", slot) != slot or not 1 <= slot <= len(record["slots"])
                        or record["slots"][slot - 1] != job["candidate_id"]):
                    job.update(status="SUPERSEDED", error="")
                    self._cleanup_upscale(record, job)
                    continue
                if self.proxy.image_production.was_withdrawn(job["id"]):
                    self._cancel_render(story, scene, target, record, candidate, job["id"])
                    continue
                if job.get("upscale"):
                    if self._refresh_upscale(story, scene, target, record, candidate, job):
                        harvested.append(job)
                    if job["status"] not in ACTIVE:
                        release.append(job)
                    continue
            if job["status"] == "SUBMITTING":
                if job["kind"] == "image":
                    candidate = record["candidates"].get(job.get("candidate_id"))
                    parent = next((item for item in record["jobs"].values()
                                   if candidate["id"] in item.get("candidate_ids", [])), None)
                    request = job.get("render_request") or candidate.get("render_request")
                    if not parent and not request:
                        self._fail(record, job, "Recovery requires the saved parent request and frozen references.")
                        continue
                    if request:
                        job["render_request"] = deepcopy(request)
                        settings = request.get("settings", {})
                        self.proxy.publish(story, scene, target, job, request["prompt"],
                            references=request.get("inputs", []), width=settings.get("width", 1216),
                            height=settings.get("height", 832), seed=request["seed"])
                    else:
                        self.proxy.publish(story, scene, target, job, candidate["prompt"],
                            references=parent["references"], width=parent["detail"]["width"],
                            height=parent["detail"]["height"], seed=candidate["seed"])
                elif job.get("request") and job.get("schema") is not None:
                    self.proxy.publish(story, scene, target, job, job["request"], schema=job["schema"])
                else:
                    self._fail(record, job, "Recovery requires the saved request and schema; restore them or explicitly retry this task.")
                    continue
                job["status"] = "QUEUED"
            if job["status"] == "DISPATCHING":
                self._stage_renders(story, scene, target, record, job, job["result"])
                job["status"] = "COMPLETE"
                release.append(job)
                continue
            if job["status"] not in ACTIVE:
                release.append(job)
                continue
            state, result = self.proxy.poll(story, scene, target, job)
            job["status"] = state
            candidate = record["candidates"].get(job.get("candidate_id"))
            if candidate and candidate["job_id"] == job["id"]:
                candidate["status"] = state
            if state == "FAILED":
                self._fail(record, job, str(result))
            elif state == "COMPLETE":
                try:
                    if job["kind"] == "image":
                        if candidate and candidate["job_id"] == job["id"]:
                            prefix = f"{candidate['render_mode']}_" if candidate.get("render_mode") in ("draft", "final") else ""
                            relative = f"images/{prefix}{candidate['id']}.png"
                            snapshot = candidate.get("assembly_snapshot")
                            self.proxy.image_production.place(
                                self.repository.folder(story, scene, target) / relative, result,
                                finish=(lambda contents: self.assembly.finish(story, scene, target, snapshot, contents))
                                if snapshot else None)
                            candidate["image"] = relative
                            candidate["image_production_job_id"] = job["id"]
                            job["output_provenance"] = {"version": 1, "operation": "render",
                                "image": relative, "sha256": hashlib.sha256(result).hexdigest()}
                            record_render_completion(candidate, duration_seconds=job.get("proxy_duration_seconds"))
                            self._invalidate_luna_for_harvest(record)
                            harvested.append(job)
                    else:
                        value = json.loads(result.decode("utf-8"))
                        if job["kind"] == "interview":
                            self._store_interview_review(record, job, value)
                            job["result"] = value
                        else:
                            prompt = assemble_prompt(job["detail"], value, job["references"])
                            job["prompt_fragments"] = prompt_fragments(job["detail"], value, job["references"])
                            job["result"] = prompt
                            current_detail = self.author.target(story, scene, target)
                            still_current = (record["active_llm_job"] == job["id"]
                                             and record["prompt"] == job.get("baseline", job["detail"])["prompt"]
                                             and self._same_mode(record, job["detail"])
                                             and prompt_input_basis(current_detail) == job.get("prompt_input_basis"))
                            if still_current:
                                previous_prompt = record["prompt"]
                                record["prompt"] = prompt
                                record["prompt_provenance"] = {**job.get("provenance", {}), "job_id": job["id"],
                                                                "edited": False, "input_basis": job["prompt_input_basis"],
                                                                "prompt_fragments": job["prompt_fragments"]}
                                self.author.mark_prompt_change(record, previous_prompt)
                            else:
                                job["prompt_stale"] = True
                            if job["kind"] == "generate":
                                if still_current:
                                    job["status"] = "DISPATCHING"
                                    self.repository.write(record, story, scene, target)
                                    self._stage_renders(story, scene, target, record, job, prompt)
                                    job["status"] = "COMPLETE"
                                else:
                                    job["status"] = "COMPLETE"
                except (ValueError, KeyError, TypeError, OSError) as exc:
                    self._fail(record, job, str(exc))
                    if job["kind"] == "image" and candidate:
                        candidate.update(status="FAILED", error=str(exc))
            if state in {"COMPLETE", "FAILED"}:
                release.append(job)
        self.repository.write(record, story, scene, target)
        if harvested:
            titles = harvested[-1].get("queue_titles") or {}
            label = " / ".join(part for part in (
                titles.get("story"), titles.get("scene"), record["title"]
            ) if part)
            attempts = [f"narrative:{job['id']}" for job in harvested]
            thumbnails = {}
            for job in harvested:
                candidate = record["candidates"].get(job.get("candidate_id"))
                if candidate and candidate.get("image"):
                    thumbnails[f"narrative:{job['id']}"] = self.repository.folder(story, scene, target) / candidate["image"]
            record_harvests(
                self.author.app, attempts,
                {"page": "narrative", "workspace": "story", "story": story, "scene": scene, "target": target},
                label, thumbnail_paths=thumbnails,
            )
            from zet.services.todo_service import TodoService
            route = {"page": "narrative", "workspace": "story", "story": story, "scene": scene, "target": target}
            owner = {"story": story, "scene": scene, "target": target}
            TodoService(self.author.app).record_full_board(
                f"board-full:{story}:{scene}:{target}:{','.join(sorted(attempts))}", owner, route,
                f"Workspace board filled · {label}",
                [record["candidates"].get(cid) for cid in record["slots"] if cid])
        self._cleanup_pending(story, scene, target, record)
        for job in release:
            self.proxy.release(story, scene, target, job)

    def _refresh_upscale(self, story, scene, target, record, candidate, job):
        request = job["render_request"]
        folder = self.repository.folder(story, scene, target).resolve()
        try:
            if job["status"] == "SUBMITTING":
                verify_input({"references": request["inputs"]})
                self.proxy.publish(story, scene, target, job, request["prompt"])
            status, result = self.proxy.poll(story, scene, target, job)
            job["status"] = status
            candidate["status"] = status
            if status in ACTIVE:
                return
            if status == "FAILED":
                raise ValueError(str(result))
            with Image.open(BytesIO(result)) as image:
                verify_upscale_output(image, request)
            relative = f"images/final_{job['id']}.png"
            self.proxy.image_production.place(folder / relative, result)
        except (ValueError, OSError) as exc:
            job.update(status="FAILED", error=str(exc))
            candidate.update(status="COMPLETE", error=f"Upscale failed. {exc}")
        else:
            job["captured_output_request"] = deepcopy(request)
            job["output_provenance"] = {"version": 1, "operation": "upscale", "image": relative,
                "sha256": hashlib.sha256(result).hexdigest(),
                "input_sha256": request.get("inputs", [{}])[0].get("sha256", "")}
            candidate["image_production_job_id"] = job["id"]
            pending = record.setdefault("cleanup_pending", [])
            pending.append(candidate["image"])
            finished = candidate.pop("scene_text_final", {}).get("image")
            if finished:
                pending.append(finished)
            candidate.pop("published_asset_id", None)
            candidate.update(image=relative, render_mode="final", error="")
            self._invalidate_luna_for_harvest(record)
            if record.get("scene_text") and record["selected_id"] == candidate["id"]:
                record["selected_id"] = None
        self._cleanup_upscale(record, job)
        return job["status"] == "COMPLETE"

    @staticmethod
    def _cleanup_upscale(record, job):
        if job.pop("upscale", False):
            record.setdefault("cleanup_pending", []).append(f"upscale/{job['id']}")
            job.pop("render_request", None)

    @staticmethod
    def _same_mode(record, frozen):
        return (record.get("backdrop_link_mode", "reference") == frozen.get("backdrop_link_mode", "reference")
                and record.get("assembly_mode", "finish_composite") == frozen.get("assembly_mode", "finish_composite")
                and (record.get("kind") != "subscene"
                     or record.get("use_transparent_background", True) == frozen.get("use_transparent_background"))
                and record.get("backdrop_adaptation", {}) == frozen.get("backdrop_adaptation", {})
                and record.get("source_snapshot", {}).get("snapshot_id") == frozen.get("source_snapshot", {}).get("snapshot_id"))

    @staticmethod
    def _store_interview_review(record, job, result):
        proposal_fields = ((job.get("schema") or {}).get("properties", {})
                           .get("proposals", {}).get("items", {}).get("properties", {}))
        if "element_label" in proposal_fields:
            from zet.services.narrative_prompt_service import proposal_labels
            ids_by_label = proposal_labels(job["detail"])
            for proposal in result.get("proposals", []):
                label = proposal.pop("element_label", "")
                if label and label not in ids_by_label:
                    raise ValueError("Interview returned an unknown element label.")
                proposal["element_id"] = ids_by_label.get(label, "")
        review = interview_review(result, job["detail"], job["id"])
        findings = result.get("visual_findings", "")
        if job.get("interview_evidence") and not isinstance(findings, str):
            raise ValueError("The interview returned invalid visual findings.")
        if (record["active_llm_job"] != job["id"]
                or job.get("interview_history_cleared")
                or not NarrativeGenerationService._same_mode(record, job["detail"])):
            review["status"] = "superseded"
        job["review"] = review
        if job.get("interview_history_cleared"):
            return
        record["interview"].append({"role": "assistant", "text": "\n".join(review["questions"]),
                                    "job_id": job["id"], "provenance": job.get("provenance", {}),
                                    "conflicts": review["conflicts"],
                                    **({"visual_findings": findings, "image_slot": job["interview_evidence"]["slot"]} if job.get("interview_evidence") else {})})

    @staticmethod
    def _fail(record, job, error):
        job.update(status="FAILED", error=error)
        for candidate_id in job.get("candidate_ids", [job.get("candidate_id")]):
            candidate = record["candidates"].get(candidate_id)
            if candidate and candidate["status"] in ACTIVE:
                candidate.update(status="FAILED", error=error)

    @staticmethod
    def _draft_delete_preview(record):
        ids = {cid for cid, candidate in record["candidates"].items()
               if candidate.get("render_mode", "draft") == "draft"}
        effects = []
        selected = record.get("selected_id")
        if selected in ids:
            effects.append({"id": f"unselect:draft:{selected}", "candidate_id": selected,
                            "label": f"Unselect Draft image in slot {record['candidates'][selected]['slot']}"})
        for candidate_id in sorted(ids):
            if record["candidates"][candidate_id].get("locked"):
                effects.append({"id": f"unlock:draft:{candidate_id}", "candidate_id": candidate_id,
                                "label": f"Unlock Draft image in slot {record['candidates'][candidate_id]['slot']}"})
        token = hashlib.sha256(json.dumps(record, sort_keys=True, default=str).encode()).hexdigest()
        slots = [index for index, cid in enumerate(record["slots"], 1) if cid in ids]
        active_slots = [index for index, cid in enumerate(record["slots"], 1)
                        if cid in ids and record["candidates"][cid]["status"] in ACTIVE]
        return {"slots": slots, "active_slots": active_slots,
                "protected_effects": effects, "confirmation_token": token}

    def preview_draft_delete(self, story, scene, target):
        with self.repository.lock():
            return self._draft_delete_preview(self.repository.read(story, scene, target))

    def delete_draft_images(self, story, scene, target, data=None):
        """Cancel and remove this target's Draft candidates, including locks."""
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            preview = self._draft_delete_preview(record)
            data = data or {}
            if data.get("confirmation_token") != preview["confirmation_token"]:
                from zet.services.protected_effect_preview import ProtectedEffectsChanged
                raise ProtectedEffectsChanged(preview)
            approved = data.get("approved_effects")
            if not isinstance(approved, list) or set(approved) != {effect["id"] for effect in preview["protected_effects"]}:
                raise ValueError("Approve each selected or locked Draft image affected by deletion.")
            ids = {cid for cid, candidate in record["candidates"].items()
                   if candidate.get("render_mode", "draft") == "draft"}
            for job in record["jobs"].values():
                children = set(job.get("candidate_ids") or [])
                owned = job.get("candidate_id") in ids or bool(children and children <= ids)
                if not owned or job.get("status") not in ACTIVE:
                    continue
                expected = {"consumer": CONSUMER, "universe_id": self.author.app.universe_id,
                            "narrative_story_id": story, "narrative_scene_id": scene,
                            "narrative_target_id": target}
                if job.get("candidate_id"):
                    expected["narrative_candidate_id"] = job["candidate_id"]
                try:
                    self.proxy.image_production.supersede(job["id"], expected, reserved=True)
                except (ValueError, OSError) as exc:
                    raise ValueError(f"Could not cancel active Draft work: {exc}") from exc
                job.update(status="CANCELLED", error="Deleted with Draft images.")
                self._cleanup_upscale(record, job)
                if record.get("active_llm_job") == job["id"]:
                    record["active_llm_job"] = None
            removes_lock = any(record["candidates"][cid].get("locked") for cid in ids)
            for candidate_id in ids:
                self._remove_candidate(story, scene, target, record, candidate_id)
            if removes_lock:
                self.author.commit_inventory_lock(story, scene, target, record)
            else:
                self.repository.write(record, story, scene, target)
            self._cleanup_pending(story, scene, target, record)
            if action in {"select", "lock", "clear"}:
                from zet.services.todo_service import TodoService
                owner = {"story": story, "scene": scene, "target": target}
                TodoService(self.author.app).apply(
                    f"board-action:{story}:{scene}:{target}:{action}:{candidate_id}:{record.get('revision', 0)}",
                    clear=[("board-filled", owner), ("luna-review-completed", owner)])
            return self.author.target(story, scene, target)

    @staticmethod
    def _non_selected_delete_preview(record):
        selected = record.get("selected_id")
        if not any(cid and cid in record["candidates"] and
                   (cid == selected or record["candidates"][cid].get("locked"))
                   for cid in record["slots"]):
            raise ValueError("Select or lock an image to keep first.")
        ids = {cid for cid, candidate in record["candidates"].items()
               if cid != selected and not candidate.get("locked")}
        candidates = [{"candidate_id": cid, "slot": record["candidates"][cid]["slot"]}
                      for cid in sorted(ids)]
        if any(record["candidates"][cid].get("status") in ACTIVE for cid in ids):
            raise ValueError("Wait for active renders to finish before deleting non-selected candidates.")
        token = hashlib.sha256(json.dumps(record, sort_keys=True, default=str).encode()).hexdigest()
        return {"candidates": candidates, "confirmation_token": token}

    def preview_delete_non_selected(self, story, scene, target):
        with self.repository.lock():
            return self._non_selected_delete_preview(self.repository.read(story, scene, target))

    def delete_non_selected(self, story, scene, target, data=None):
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            preview = self._non_selected_delete_preview(record)
            if (data or {}).get("confirmation_token") != preview["confirmation_token"]:
                from zet.services.protected_effect_preview import ProtectedEffectsChanged
                raise ProtectedEffectsChanged(preview)
            for item in preview["candidates"]:
                self._remove_candidate(story, scene, target, record, item["candidate_id"])
            self.repository.write(record, story, scene, target)
            self._cleanup_pending(story, scene, target, record)
            return self.author.target(story, scene, target)

    def _cancel_render(self, story, scene, target, record, candidate, expected_attempt):
        candidate_id = candidate["id"]
        job = record["jobs"].get(candidate.get("job_id"))
        if not job or job["kind"] != "image" or job["id"] != expected_attempt:
            raise ValueError("This render attempt changed.")
        expected = {"consumer": CONSUMER, "universe_id": self.author.app.universe_id,
                    "narrative_story_id": story, "narrative_scene_id": scene,
                    "narrative_target_id": target, "narrative_candidate_id": candidate_id}

        def commit(withdrawn_id):
            record.setdefault("queue_cleanup_pending", []).append(withdrawn_id)
            del record["jobs"][job["id"]]
            if job.get("upscale"):
                self._cleanup_upscale(record, job)
                candidate.update(status="COMPLETE", error="", job_id=None)
            else:
                self._remove_candidate(story, scene, target, record, candidate_id)
                for parent in list(record["jobs"].values()):
                    children = parent.get("candidate_ids", [])
                    if candidate_id in children:
                        children.remove(candidate_id)
                        if not children and parent["kind"] == "render":
                            record.setdefault("cleanup_pending", []).append(f"snapshots/{parent['id']}")
                            del record["jobs"][parent["id"]]
            self.repository.write(record, story, scene, target)

        try:
            self.proxy.image_production.cancel_queued(job["id"], expected, commit)
        except OSError as exc:
            raise ValueError(str(exc)) from exc
        self._cleanup_pending(story, scene, target, record)

    def candidate_action(self, story, scene, target, candidate_id, data):
        with self.repository.lock():
            record = self.repository.read(story, scene, target)
            candidate = record["candidates"].get(candidate_id)
            if candidate is None:
                raise KeyError("Candidate not found.")
            candidate = validate_membership(record["slots"], record["candidates"], candidate_id)
            action = data.get("action")
            mode = candidate.get("render_mode", "draft")
            if "render_mode" in data and data["render_mode"] != mode:
                raise ValueError("Candidate belongs to a different render mode.")
            if action == "cancel":
                self._cancel_render(story, scene, target, record, candidate, data.get("expected_attempt_id"))
                return self.author.target(story, scene, target)
            if action == "upscale":
                folder = self.repository.folder(story, scene, target).resolve()
                source = (folder / candidate["image"]).resolve()
                if not source.is_relative_to(folder) or not source.is_file():
                    raise ValueError("The candidate image is unavailable.")
                job_id = new_id()
                request = draft_upscale_request(self.author.app.config, target, candidate_id, candidate,
                                                source, folder / "upscale" / job_id)
                job = {"id": job_id, "kind": "image", "candidate_id": candidate_id,
                       "slot": candidate["slot"], "status": "SUBMITTING", "error": "",
                       "upscale": True, "render_request": request,
                       "queue_titles": self._queue_titles(story, scene, target)}
                record["jobs"][job_id] = job
                candidate.update(job_id=job_id, status="SUBMITTING", error="")
                self.repository.write(record, story, scene, target)
                self._refresh(story, scene, target, record)
                return self.author.target(story, scene, target)
            if action in {"select", "lock"} and record["jobs"].get(candidate.get("job_id"), {}).get("upscale"):
                raise ValueError("Wait for the upscale to finish.")
            selection_key = "selected_id"
            if action in {"select", "lock"} and not candidate["image"]:
                raise ValueError("Wait for an image before selecting or locking it.")
            if action in {"select", "lock"} and (record.get("scene_text") or candidate.get("scene_text_final")):
                state = self.author.app.narrative_scene_text_service.state(story, scene, target, candidate_id)
                if candidate.get("scene_text_final", {}).get("token") != state["token"]:
                    raise ValueError("Confirm scene text on this image before selecting or locking.")
            removes_lock = False
            if action == "select":
                select_candidate(record, candidate_id)
            elif action == "lock":
                lock_candidate(record, candidate_id)
            elif action == "unlock":
                if not candidate.get("locked"):
                    raise ValueError("Unlock the current locked candidate.")
                unlock_candidate(record, candidate_id)
                removes_lock = True
            elif action == "retry":
                retry_request(record, candidate_id, allow_legacy=True)
                parent = next((job for job in record["jobs"].values() if candidate_id in job.get("candidate_ids", [])), None)
                if parent is None or not candidate.get("prompt"):
                    raise ValueError("This candidate has no frozen render request. Generate from inputs again.")
                candidate.update(job_id=None, status="SUBMITTING", error="")
                self._stage_renders(story, scene, target, record, {**parent, "candidate_ids": [candidate_id]}, candidate["prompt"])
            elif action == "clear":
                if candidate["status"] in ACTIVE:
                    raise ValueError("Wait for this image to finish before clearing it.")
                images = [{"id": candidate_id, "label": f"{record['title']} · slot {candidate['slot']}"}]
                if candidate["locked"] or record[selection_key] == candidate_id:
                    self.author.confirm(images, data.get("confirm_ids") or [])
                removes_lock = candidate["locked"]
                self._remove_candidate(story, scene, target, record, candidate_id)
            else:
                raise ValueError("Unknown candidate action.")
            if action == "lock" or removes_lock:
                self.author.commit_inventory_lock(story, scene, target, record,
                                                  candidate_id if action == "lock" else None)
            else:
                self.repository.write(record, story, scene, target)
            self._cleanup_pending(story, scene, target, record)
            return self.author.target(story, scene, target)

    def _remove_candidate(self, story, scene, target, record, candidate_id):
        candidate = remove(record, candidate_id)
        pending = record.setdefault("cleanup_pending", [])
        if candidate["image"]:
            pending.append(candidate["image"])
        finished = candidate.get("scene_text_final", {}).get("image")
        if finished:
            pending.append(finished)
        pending.append(f"lettering/{candidate_id}")
    def _cleanup_pending(self, story, scene, target, record):
        if self.proxy.image_production.finish_board_withdrawals(record):
            self.repository.write(record, story, scene, target)
        pending = record.get("cleanup_pending", [])
        if pending:
            cleanup(self.repository.folder(story, scene, target), pending)
            record["cleanup_pending"] = []
            self.repository.write(record, story, scene, target)

    def _queue_titles(self, story, scene, target, detail=None):
        if detail is None:
            detail = self.repository.read(story, scene, target)
            detail["scene_title"] = self.repository.read(story, scene).get("title", "")
            scene_title = detail["scene_title"]
            story_title = self.repository.read(story).get("title", "")
        else:
            scene_title = detail.get("scene_title", "")
            story_title = self.repository.read(story).get("title", "")
        return {"story": story_title, "scene": scene_title, "target": detail.get("title", "")}

    def candidate_input(self, story, scene, target, candidate_id, index) -> Path:
        record = self.repository.read(story, scene, target)
        candidate = validate_membership(record["slots"], record["candidates"], candidate_id)
        inputs = (candidate.get("render_request") or {}).get("inputs", [])
        if not 1 <= index <= len(inputs):
            raise KeyError("Captured input is unavailable.")
        path = Path(inputs[index - 1]["path"]).resolve()
        root = self.repository.folder(story, scene, target).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise KeyError("Captured input is unavailable.")
        return path

    def image(self, story, scene, target, candidate_id) -> Path:
        record = self.repository.read(story, scene, target)
        candidate = record["candidates"].get(candidate_id)
        if not candidate or not candidate["image"]:
            raise KeyError("Image not found.")
        return self.repository.folder(story, scene, target) / candidate["image"]


def detail_without_jobs(detail):
    value = {key: deepcopy(item) for key, item in detail.items() if key not in {"jobs", "candidates", "slots", "assembly_sources"}}
    if "elements" in value:
        value["elements"] = visual_elements(value["elements"])
    return value
