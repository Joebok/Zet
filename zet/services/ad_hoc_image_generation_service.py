from __future__ import annotations

import base64
import binascii
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
import random
import shutil
import tempfile
import threading
import time
from typing import Any
from uuid import uuid4

from PIL import Image

from zet.services.local_render_backend_service import LocalRenderBackendService
from zet.services.local_render_policy import require_qwen_profile
from zet.services.workflow_storage import validate_image
from zet.services.workflow_storage import file_lock
from zet.services.image_candidate_board_service import record_harvests
from zet.services.image_generation_workspace_service import ImageGenerationWorkspace
from zet.services.library_reference_service import read_library_json, serialize_library_document
from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.ai_job_service import AIExecutionError
from zet.services.image_render_request import verify_upscale_output
from zet.services.image_sizing_service import resolve_image_sizing


IMAGE_GENERATION_CONSUMER = "zet-image-generation"
IMAGE_GENERATION_DEFAULT_COUNT = 4
IMAGE_GENERATION_MAX_COUNT = 16
IMAGE_GENERATION_MAX_REFERENCE_BYTES = 20 * 1024 * 1024
IMAGE_GENERATION_MAX_REFERENCES = 10
IMAGE_GENERATION_DEFAULT_WIDTH = 1024
IMAGE_GENERATION_DEFAULT_HEIGHT = 1024
IMAGE_GENERATION_MIN_DIMENSION = 256
IMAGE_GENERATION_MAX_DIMENSION = 4096


class AdHocImageGenerationError(ValueError):
    pass


class AdHocImageGenerationService:
    """Stage ComfyUI candidates through AI_Proxy without harvesting library work."""

    def __init__(self, zet_app, project_root: str | Path):
        self.zet_app = zet_app
        self.project_root = Path(project_root)
        self.presets_path = zet_app.config.state_file(self.project_root, "Local_Render_Presets.json")
        self.proxy_paths = zet_app.ai_proxy_service.ai_proxy_path_service
        self.proxy_client = self.proxy_paths.file_proxy_client
        self.workspace_root = (Path(zet_app.config.runtime_root) / "image-workspaces"
                               if getattr(zet_app.config, "dev_hold_copied_jobs", False) else
                               Path(tempfile.gettempdir()) / "zet-ad-hoc-image-generation")
        self.results_root = Path(zet_app.config.base_library_path) / "_state" / "ImageGeneration"
        self._lock = threading.RLock()
        self._jobs: dict[str, dict[str, Any]] = {}
        self.results_root.mkdir(parents=True, exist_ok=True)
        self._load_jobs()
        self.cleanup_abandoned()
        self.slot_workspace = ImageGenerationWorkspace(self)
        from zet.services.image_reconstruction_service import ImageReconstructionService
        self.reconstruction = ImageReconstructionService(self)

    def start(self) -> None:
        return None

    def rebind_app(self, zet_app) -> None:
        """Keep in-flight analyses and renders alive across a settings reload."""
        if self.results_root != Path(zet_app.config.base_library_path) / "_state" / "ImageGeneration":
            raise ValueError("A generation service cannot be rebound to another universe root.")
        with self._lock:
            self.zet_app = zet_app
            self.reconstruction.app = zet_app
            self.reconstruction.analyzer.zet_app = zet_app

    def stop(self) -> None:
        return None

    def options(self) -> dict[str, Any]:
        presets = json.loads(self.presets_path.read_text(encoding="utf-8"))
        configured = str(self.zet_app.config.comfyui_checkpoint or "").strip()
        return {
            "model": "Qwen Image 2.1",
            "checkpoint": configured or presets["comfyui-qwen-head-image-text"]["diffusion_model"],
            "default_count": IMAGE_GENERATION_DEFAULT_COUNT,
            "max_count": IMAGE_GENERATION_MAX_COUNT,
            "draft_target_pixels": self.zet_app.config.draft_target_pixels,
            "final_target_pixels": self.zet_app.config.final_target_pixels,
            "max_references": IMAGE_GENERATION_MAX_REFERENCES,
        }

    def sizing(self, render_mode: str, aspect_ratio: str) -> dict[str, Any]:
        try:
            return resolve_image_sizing(self.zet_app.config, render_mode, aspect_ratio)
        except ValueError as exc:
            raise AdHocImageGenerationError(str(exc)) from exc

    def submit(self, payload: dict[str, Any], *, request_id: str | None = None, seeds: list[int] | None = None,
               frozen_sizing: dict | None = None, legacy_dimensions: bool = False,
               candidate_board: dict | None = None, upscale_source: dict | None = None) -> dict[str, Any]:
        request_id = request_id or uuid4().hex
        self.proxy_paths.jobs.validate_id(request_id)
        with self._lock, file_lock(self.results_root / request_id / ".collect.lock"):
            return self._submit(payload, request_id=request_id, seeds=seeds, frozen_sizing=frozen_sizing,
                                legacy_dimensions=legacy_dimensions, candidate_board=candidate_board,
                                upscale_source=upscale_source)

    def render_configuration(self, payload: dict[str, Any], mode: str) -> dict[str, Any]:
        """Resolve optional character settings while keeping ordinary ad hoc defaults."""
        default_preset = (("comfyui-qwen-local-character-edit" if payload.get("reference_images") is not None
                           else "comfyui-qwen-head-image-edit") if mode == "img2img"
                          else "comfyui-qwen-head-image-text")
        supplied = payload.get("render_config")
        if supplied is not None and not isinstance(supplied, dict):
            raise AdHocImageGenerationError("Invalid image render configuration.")
        supplied = supplied or {}
        for key in ("disable_prompt_globals", "append_reference_labels"):
            if key in supplied and type(supplied[key]) is not bool:
                raise AdHocImageGenerationError(f"Invalid {key} render setting.")
        preset = str(supplied.get("preset") or default_preset)
        checkpoint = str(supplied.get("checkpoint") or "")
        profile = require_qwen_profile(self.project_root, preset, checkpoint=checkpoint, presets_path=self.presets_path)
        if mode == "img2img" and not profile.get("supports_reference_images"):
            raise AdHocImageGenerationError("The chosen render profile does not support reference images.")
        if not checkpoint:
            checkpoint = (str(self.zet_app.config.comfyui_checkpoint or "").strip()
                          or str(profile.get("diffusion_model") or ""))
        overrides = supplied.get("overrides", {})
        allowed = {"steps", "cfg", "sampler_name", "scheduler", "denoise", "text_encoder", "vae"}
        if not isinstance(overrides, dict) or set(overrides) - allowed:
            raise AdHocImageGenerationError("Invalid frozen render overrides.")
        for key, value in overrides.items():
            if key in {"steps", "cfg", "denoise"}:
                if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                    raise AdHocImageGenerationError(f"Invalid frozen {key} render setting.")
            elif not isinstance(value, str) or not value.strip():
                raise AdHocImageGenerationError(f"Invalid frozen {key} render setting.")
        return {"preset": preset, "checkpoint": checkpoint,
                **({"overrides": dict(overrides)} if overrides else {}),
                "disable_prompt_globals": supplied.get("disable_prompt_globals", True),
                "append_reference_labels": supplied.get("append_reference_labels", True)}

    def _submit(self, payload: dict[str, Any], *, request_id: str | None = None, seeds: list[int] | None = None,
                frozen_sizing: dict | None = None, legacy_dimensions: bool = False,
                candidate_board: dict | None = None, upscale_source: dict | None = None) -> dict[str, Any]:
        mode = str(payload.get("mode") or "txt2img").strip().lower()
        if mode not in {"txt2img", "img2img"}:
            raise AdHocImageGenerationError("Choose txt2img or img2img.")
        user_prompt = str(payload.get("prompt") or "")
        if payload.get("render_config") is None and not (payload.get("ai_owner") or {}).get("image_generation_asset_id"):
            user_prompt = user_prompt.strip()
        if not user_prompt.strip():
            raise AdHocImageGenerationError("Enter a prompt before generating.")
        source_asset_id = str(payload.get("source_asset_id") or "").strip()
        source_checksum = str(payload.get("source_checksum") or "").strip()
        if source_asset_id:
            try:
                source = self.zet_app.entity_library_asset(source_asset_id)
            except Exception as exc:
                raise AdHocImageGenerationError(f"Source image is unavailable: {exc}") from exc
            if source.get("origin") == "pipeline" or source.get("status") == "archived":
                raise AdHocImageGenerationError("Only available, non-pipeline images can be modified.")
            if source_checksum and source.get("checksum") != source_checksum:
                raise AdHocImageGenerationError("The source image changed. Reopen Image Generation from the current image.")
            source_checksum = str(source.get("checksum") or "")
        elif source_checksum:
            raise AdHocImageGenerationError("A source checksum requires a source image.")
        count_value = payload.get("count", IMAGE_GENERATION_DEFAULT_COUNT)
        if isinstance(count_value, bool):
            raise AdHocImageGenerationError("Image count must be between 1 and 16.")
        if isinstance(count_value, float) and not count_value.is_integer():
            raise AdHocImageGenerationError("Image count must be between 1 and 16.")
        try:
            count = int(count_value)
        except (TypeError, ValueError) as exc:
            raise AdHocImageGenerationError("Image count must be between 1 and 16.") from exc
        if not 1 <= count <= IMAGE_GENERATION_MAX_COUNT:
            raise AdHocImageGenerationError("Image count must be between 1 and 16.")
        if frozen_sizing is None and not legacy_dimensions and ("width" in payload or "height" in payload):
            raise AdHocImageGenerationError("Set aspect_ratio and render_mode instead of image dimensions.")
        if frozen_sizing is None and not legacy_dimensions and ("render_mode" not in payload or "aspect_ratio" not in payload):
            raise AdHocImageGenerationError("Choose an aspect ratio and Draft or Final render mode.")
        sizing = frozen_sizing or (None if legacy_dimensions else self.sizing(payload["render_mode"], payload["aspect_ratio"]))
        width = self._dimension(sizing["width"] if sizing else payload.get("width"), "Width")
        height = self._dimension(sizing["height"] if sizing else payload.get("height"), "Height")

        reference_images: list[dict[str, Any]] = []
        if mode == "img2img":
            supplied_references = payload.get("reference_images")
            if supplied_references is None and payload.get("reference_image"):
                supplied_references = [{"label": "source image", "image": payload["reference_image"]}]
            if not isinstance(supplied_references, list) or not supplied_references:
                raise AdHocImageGenerationError("Choose at least one reference image for img2img.")
            if len(supplied_references) > IMAGE_GENERATION_MAX_REFERENCES:
                raise AdHocImageGenerationError("Choose no more than 10 reference images for img2img.")
            for index, item in enumerate(supplied_references, start=1):
                if not isinstance(item, dict):
                    raise AdHocImageGenerationError(f"Reference image {index} is invalid.")
                label = str(item.get("label") or "").strip()
                if not label:
                    raise AdHocImageGenerationError(f"Enter a prompt label for reference image {index}.")
                encoded = str(item.get("image") or "")
                if not encoded:
                    raise AdHocImageGenerationError(f"Reference image {index} has no image data.")
                if "," in encoded and encoded.lstrip().startswith("data:"):
                    encoded = encoded.split(",", 1)[1]
                if len(encoded) > (IMAGE_GENERATION_MAX_REFERENCE_BYTES * 4 // 3 + 8):
                    raise AdHocImageGenerationError("Reference images must be 20 MiB or smaller.")
                try:
                    reference_bytes = base64.b64decode(encoded, validate=True)
                except (ValueError, binascii.Error) as exc:
                    raise AdHocImageGenerationError(f"Reference image {index} data is invalid.") from exc
                if len(reference_bytes) > IMAGE_GENERATION_MAX_REFERENCE_BYTES:
                    raise AdHocImageGenerationError("Reference images must be 20 MiB or smaller.")
                try:
                    validate_image(reference_bytes)
                    with Image.open(BytesIO(reference_bytes)) as image:
                        extension = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}[image.format]
                except (ValueError, KeyError) as exc:
                    raise AdHocImageGenerationError(str(exc)) from exc
                metadata = item.get("metadata") or {}
                if not isinstance(metadata, dict):
                    raise AdHocImageGenerationError(f"Reference image {index} metadata is invalid.")
                if "render_mode" in metadata and metadata["render_mode"] not in ("draft", "final"):
                    raise AdHocImageGenerationError(f"Reference image {index} render mode is invalid.")
                metadata = {key: metadata[key] for key in
                            ("role", "prompt_role", "image_index", "view", "source_view", "render_mode") if key in metadata}
                reference_images.append({"label": label, "bytes": reference_bytes, "extension": extension,
                                         "metadata": metadata})
            if source_asset_id:
                source_path = Path(str(source.get("image_path") or ""))
                if not source_path.is_file():
                    raise AdHocImageGenerationError("The selected inventory image is unavailable.")
                # Bind the chosen inventory image at this handoff, even when the
                # browser preview or historical checksum predates a manual edit.
                contents = source_path.read_bytes()
                validate_image(contents)
                with Image.open(BytesIO(contents)) as image:
                    extension = {"PNG": "png", "JPEG": "jpg", "WEBP": "webp"}[image.format]
                reference_images[0].update(bytes=contents, extension=extension)
        if "universe_style_variant" in payload and "universe_style" not in payload:
            from zet.services.universe_style_service import universe_style
            payload = {**payload, "universe_style": universe_style(self.zet_app.config.base_library_path, payload.get("universe_style_variant") or "canonical")}
            if not payload["universe_style"]["text"]:
                raise ValueError("Set the selected universe style before generating an image.")
        render_config = self.render_configuration(payload, mode)
        preset_name = render_config["preset"]
        if payload.get("model_family") and payload["model_family"] != "qwen-image-2.1":
            raise AdHocImageGenerationError("Local rendering supports only Qwen Image 2.1.")
        require_qwen_profile(self.project_root, str(payload.get("render_preset") or payload.get("profile") or preset_name),
                             str(payload.get("backend") or payload.get("image_generation") or "comfyui"),
                             str(payload.get("checkpoint") or ""), presets_path=self.presets_path)
        checkpoint = render_config["checkpoint"]

        request_id = request_id or uuid4().hex
        self.proxy_paths.jobs.validate_id(request_id)
        if request_id in self._jobs or (self.results_root / request_id / "job.json").is_file():
            return self.status(request_id)
        workspace = self.workspace_root / request_id
        workspace.mkdir(parents=True, exist_ok=False)
        prompt_path = workspace / "Final_Image_Prompt.md"
        references = []
        render_prompt = user_prompt
        try:
            if reference_images:
                label_lines = ["Reference image labels (images are supplied in this order):"]
                for index, reference in enumerate(reference_images, start=1):
                    reference_path = workspace / f"reference_{index:02d}.{reference['extension']}"
                    reference_path.write_bytes(reference["bytes"])
                    label_lines.append(f"Image {index}: {self._prompt_reference_label(reference, index)}")
                    references.append({
                        "version": 1, "type": "reference_file", "role": reference["label"],
                        "label": reference["label"], "path": str(reference_path), "image_index": index,
                        **reference["metadata"],
                    })
                if render_config["append_reference_labels"]:
                    render_prompt += "\n\n" + "\n".join(label_lines)
            negative = str(payload.get("negative_prompt") or "").strip()
            prompt_document = (f"Positive Prompt:\n{render_prompt}\n\nNegative Prompt:\n{negative}"
                               if payload.get("render_config") is not None
                               else f"Prompt: {render_prompt}\nNegative: {negative}\n")
            prompt_path.write_text(prompt_document, encoding="utf-8")
        except Exception:
            shutil.rmtree(workspace, ignore_errors=True)
            raise

        children = []
        used_seeds: set[int] = set()
        for index in range(count):
            seed = seeds[index] if seeds is not None else random.SystemRandom().randrange(0, 2**63 - 1)
            while seed in used_seeds:
                seed = random.SystemRandom().randrange(0, 2**63 - 1)
            used_seeds.add(seed)
            children.append({"ask_id": "", "reserved_ask_id": "Image_" + uuid4().hex, "index": index, "seed": seed, "status": "QUEUED"})
        job = self._new_job(request_id, mode, count, workspace, children, prompt_path, "QUEUED", "")
        job.update(self._request_details(payload, width, height, user_prompt))
        if upscale_source:
            # Keep the Inventory association as provenance. The edit input is
            # the captured Draft, which must not be substituted with Inventory.
            job.update(upscale_source=upscale_source, source_asset_id=upscale_source["source_asset_id"],
                       source_checksum=upscale_source["source_checksum"])
        if candidate_board:
            job["candidate_board"] = candidate_board
        if sizing:
            job["render_sizing"] = dict(sizing)
            job["render_payload"].update(render_mode=sizing["render_mode"], aspect_ratio=sizing["aspect_ratio"])
        job["submission"] = {"checkpoint": checkpoint, "preset_name": preset_name, "references": references,
                             **({"overrides": render_config["overrides"]} if render_config.get("overrides") else {}),
                             "disable_prompt_globals": render_config["disable_prompt_globals"],
                             "width": width, "height": height, "workflow": payload.get("ai_workflow", "Image Generation"),
                             "owner": payload.get("ai_owner", {})}
        self._jobs[request_id] = job
        self._save_job(job)
        try:
            for child in children:
                self._dispatch_child(job, child)
        except Exception as exc:
            from zet.services.storage_health_service import storage_health
            if storage_health(self.zet_app.config).check_error(exc):
                return self._paused_submission(job)
            queued = sum(bool(child["ask_id"]) for child in children)
            job["error"] = f"Only {queued} of {count} images could be queued: {exc}"
            for child in children:
                if not child["ask_id"]:
                    child.update(done=True, status="FAILED", error=str(exc))
                    job["failures"] += 1
            if not queued:
                job.update(status="ERROR", finished_at=time.time())
                shutil.rmtree(workspace, ignore_errors=True)
        self._save_job(job)
        return self.status(request_id)

    @staticmethod
    def _prompt_reference_label(reference: dict[str, Any], index: int) -> str:
        label = str(reference.get("label") or "").strip()
        metadata = reference.get("metadata") or {}
        role = str(metadata.get("prompt_role") or metadata.get("role") or "").strip()
        suffix = Path(label).suffix.lower()
        if ("/" in label or "\\" in label or suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
                or label.startswith(("file:", "\\\\"))):
            return role or f"reference image {index}"
        return label or role or f"reference image {index}"

    def _paused_submission(self, job):
        job.update(status="PAUSED_STORAGE", error="Storage unavailable; submission will resume automatically")
        from zet.services.storage_health_service import storage_health
        if storage_health(self.zet_app.config).status()["available"]:
            self._save_job(job)
        return {"request_id": job["request_id"], "status": "PAUSED_STORAGE", "error": job["error"], "images": []}

    def _dispatch_child(self, job, child):
        if child.get("ask_id"):
            return
        reserved = child.get("reserved_ask_id")
        # Adopt a published envelope if the process died before saving its child ID.
        matches = [record for record in self.proxy_paths.jobs.repository.all()
                   if not record.get("logical_job_id")
                   and record.get("manifest", {}).get("ad_hoc_request_id") == job["request_id"]
                   and (record["ask_id"] == reserved or record.get("manifest", {}).get("seed") == child["seed"])]
        if len(matches) == 1:
            child.update(ask_id=matches[0]["ask_id"], status="QUEUED", done=False, error="")
            self._save_job(job)
            return
        if len(matches) > 1:
            raise AdHocImageGenerationError("Multiple envelopes match this child; preserve them for recovery")
        intent = job.get("submission")
        if not intent:
            raise AdHocImageGenerationError("Frozen submission intent is unavailable; explicit recovery is required")
        child.setdefault("reserved_ask_id", "Image_" + uuid4().hex)
        self._save_job(job)
        staged = self.zet_app.ai_proxy_service.stage_render_task_local_render_ask(
            {"ask_id": "adhoc_" + job["request_id"], "transport_job_id": child["reserved_ask_id"],
             "ad_hoc_request_id": job["request_id"], "ad_hoc_child_index": child["index"],
             "workflow": intent["workflow"], "ai_owner": intent["owner"],
             "render_sizing": job.get("render_sizing")},
            job["prompt_path"], job["workspace"], allow_parallel=True, seed=child["seed"],
            checkpoint=intent["checkpoint"], render_preset=intent["preset_name"], image_generation="comfyui",
            render_overrides={"width": intent["width"], "height": intent["height"],
                              "disable_prompt_globals": intent.get("disable_prompt_globals", True),
                              **intent.get("overrides", {})},
            reference_files=intent["references"], consumer=IMAGE_GENERATION_CONSUMER)
        child.update(ask_id=staged.name, status="QUEUED", done=False, error="")
        self._save_job(job)

    def _new_job(self, request_id, mode, count, workspace, children, prompt_path, status, error):
        return {
            "request_id": request_id,
            "mode": mode,
            "prompt": "",
            "negative_prompt": "",
            "width": IMAGE_GENERATION_DEFAULT_WIDTH,
            "height": IMAGE_GENERATION_DEFAULT_HEIGHT,
            "count": count,
            "workspace": workspace,
            "children": children,
            "prompt_path": prompt_path,
            "status": status,
            "error": error,
            "images": [None] * count,
            "image_slots_version": 1,
            "failures": 0,
            "created_at": time.time(),
            "finished_at": time.time() if status == "ERROR" else None,
        }

    @staticmethod
    def _request_details(payload, width, height, prompt):
        return {
            "render_payload": {key: payload[key] for key in ("mode", "prompt", "negative_prompt", "width", "height", "render_mode", "aspect_ratio", "reference_images", "reference_image", "source_asset_id", "source_checksum", "reconstruction", "render_config", "universe_style_variant", "universe_style") if key in payload},
            "reconstruction": payload.get("reconstruction", {}),
            "prompt": prompt,
            "negative_prompt": str(payload.get("negative_prompt") or "").strip(),
            "width": width,
            "height": height,
            "source_asset_id": str(payload.get("source_asset_id") or "").strip(),
            "source_checksum": str(payload.get("source_checksum") or "").strip(),
        }

    def _preset(self, name: str) -> dict[str, Any]:
        return LocalRenderBackendService(self.presets_path, config=self.zet_app.config).preset(name)

    @staticmethod
    def _dimension(value: Any, label: str) -> int:
        if isinstance(value, bool):
            raise AdHocImageGenerationError(f"{label} must be between 256 and 4096 and divisible by 32.")
        if isinstance(value, float) and not value.is_integer():
            raise AdHocImageGenerationError(f"{label} must be between 256 and 4096 and divisible by 32.")
        try:
            result = int(value)
        except (TypeError, ValueError) as exc:
            raise AdHocImageGenerationError(f"{label} must be between 256 and 4096 and divisible by 32.") from exc
        if (result < IMAGE_GENERATION_MIN_DIMENSION or result > IMAGE_GENERATION_MAX_DIMENSION
                or result % 32 != 0):
            raise AdHocImageGenerationError(f"{label} must be between 256 and 4096 and divisible by 32.")
        return result

    def status(self, request_id: str) -> dict[str, Any]:
        self.proxy_paths.jobs.validate_id(request_id)
        with self._lock, file_lock(self.results_root / request_id / ".collect.lock"):
            saved = self._read_saved_job(request_id)
            if saved is not None:
                self._jobs[request_id] = saved
            return self._status(request_id)

    def _status(self, request_id: str) -> dict[str, Any]:
        with self._lock:
            job = self._jobs.get(request_id)
            if job is None:
                raise KeyError("Image generation request not found.")
            self._refresh(job)
            self._save_job(job)
            return self._job_summary(job)

    @staticmethod
    def _job_summary(job):
        request_id = job["request_id"]
        return {
            "request_id": request_id,
            "retryable": bool(job.get("render_payload")),
            "upscale_source": job.get("upscale_source"),
            "reference_labels": [ref.get("label", "") for ref in (job.get("render_payload") or {}).get("reference_images", [])],
            "mode": job["mode"],
            "status": job["status"],
            "requested": len(job["children"]),
            "completed": sum(image is not None for image in job["images"]),
            "failed": job["failures"],
            "error": job["error"],
            "prompt": job.get("prompt", ""),
            "negative_prompt": job.get("negative_prompt", ""),
            "render_sizing": job.get("render_sizing"),
            "width": job.get("width"), "height": job.get("height"),
            "source_asset_id": job.get("source_asset_id", ""),
            "source_checksum": job.get("source_checksum", ""),
            "reconstruction": job.get("reconstruction", {}),
            "results": [{"index": index, "status": "COMPLETE" if index < len(job["images"]) and job["images"][index] is not None else next((child.get("status", "QUEUED") for child in job["children"] if child["index"] == index), "FAILED"),
                         "error": next((child.get("error", "") for child in job["children"] if child["index"] == index), job.get("error", ""))}
                        for index in sorted(child["index"] for child in job["children"])],
            "images": [
                {"index": index, "url": f"/api/image-generation/jobs/{request_id}/images/{index}"}
                for index, image in enumerate(job["images"]) if image is not None
            ],
        }

    def workspace_status(self, request_id):
        """Read completed job metadata without loading candidate image bytes."""
        self.proxy_paths.jobs.validate_id(request_id)
        record = self._read_job_metadata(request_id)
        if record is None:
            raise KeyError("Image generation request not found.")
        if record["status"] in {"QUEUED", "RUNNING", "DISPATCHING", "PAUSED_STORAGE"}:
            return self.status(request_id)
        return self._job_summary(record)

    def captured_reference(self, request_id, index):
        from io import BytesIO
        from PIL import Image

        self.proxy_paths.jobs.validate_id(request_id)
        record = self._read_job_metadata(request_id)
        refs = ((record or {}).get("render_payload") or {}).get("reference_images") or []
        if not 0 <= index < len(refs):
            raise KeyError("Captured reference not found.")
        encoded = refs[index]["image"]
        contents = base64.b64decode(encoded.split(",", 1)[-1])
        with Image.open(BytesIO(contents)) as image:
            return contents, Image.MIME[image.format]

    def image(self, request_id: str, index: int) -> tuple[bytes, str]:
        self.proxy_paths.jobs.validate_id(request_id)
        record = self._read_job_metadata(request_id)
        images = (record or {}).get("images", [])
        if not 0 <= index < len(images) or not images[index]:
            raise KeyError("Image not found.")
        item = images[index]
        try:
            return (self.results_root / request_id / item["filename"]).read_bytes(), item["content_type"]
        except FileNotFoundError as exc:
            raise KeyError("Image not found.") from exc

    def image_path(self, request_id: str, index: int) -> Path:
        self.proxy_paths.jobs.validate_id(request_id)
        images = (self._read_job_metadata(request_id) or {}).get("images", [])
        if not 0 <= index < len(images) or not images[index]:
            raise KeyError("Image not found.")
        directory = (self.results_root / request_id).resolve()
        source = (directory / images[index]["filename"]).resolve()
        if not source.is_relative_to(directory) or not source.is_file():
            raise KeyError("Image not found.")
        return source

    def library_result(self, request_id: str, index: int):
        with self._lock:
            job = self._jobs.get(request_id)
            if job is None or index < 0 or index >= len(job["images"]) or job["images"][index] is None:
                raise KeyError("Generated image not found.")
            image = job["images"][index]
            if isinstance(image, dict):
                image_bytes, mime_type = self.image(request_id, index)
            else:
                image_bytes, mime_type = image
            return image_bytes, mime_type, {
                "prompt": job.get("prompt", ""), "negative_prompt": job.get("negative_prompt", ""),
                "source_asset_id": job.get("source_asset_id", ""),
                "source_checksum": job.get("source_checksum", ""),
                "reconstruction": job.get("reconstruction", {}),
                "render_payload": deepcopy(job.get("render_payload", {})),
                "seed": next((child.get("seed") for child in job["children"] if child["index"] == index), None),
            }

    def inventory_prompts(self, request_id, seen=None):
        """Resolve Inventory descriptions without changing captured render evidence."""
        self.proxy_paths.jobs.validate_id(request_id)
        seen = set() if seen is None else seen
        missing = {"prompt": "", "negative_prompt": "", "notice": "The original generation prompt is unavailable. Enter it manually if needed."}
        if request_id in seen:
            return missing
        seen.add(request_id)
        record = self._read_job_metadata(request_id)
        if record is None:
            return missing
        source = record.get("upscale_source")
        if source:
            if "inventory_prompts" in source:
                return deepcopy(source["inventory_prompts"])
            return self.inventory_prompts(source["requestId"], seen)
        return {"prompt": record.get("prompt", ""), "negative_prompt": record.get("negative_prompt", ""), "notice": ""}

    def staged_inventory_prompts(self, request_id, data):
        defaults = self.inventory_prompts(request_id)
        return {key: str(data.get(key, defaults[key])) for key in ("prompt", "negative_prompt")}

    def import_into_library(self, request_id: str, index: int, data: dict[str, Any]) -> dict[str, Any]:
        label = str(data.get("label") or "").strip()
        if not label:
            raise AdHocImageGenerationError("Image name is required.")
        provenance = str(data.get("provenance") or f"Image Generation job {request_id}, result {index + 1}")
        result = self.zet_app.entity_library_import_generation_result(
            self, request_id, index, label=label, entity_id=str(data.get("entity_id") or "").strip(),
            reference_role=str(data.get("reference_role") or "primary_subject"), provenance=provenance,
            inventory_prompts=self.staged_inventory_prompts(request_id, data),
        )
        return result if isinstance(result, dict) and "asset" in result else {"asset": result, "duplicate": False}

    def apply_to_source(self, request_id: str, index: int, *, target_asset_id: str,
                        expected_version: str, operation_id: str, inventory_prompts: dict | None = None) -> dict[str, Any]:
        image_bytes, mime_type, generation = self.library_result(request_id, index)
        if not target_asset_id:
            raise AdHocImageGenerationError("Choose an Inventory image to replace.")
        generation["inventory_prompts"] = self.staged_inventory_prompts(request_id, inventory_prompts or {})
        return self.zet_app.entity_library_apply_generated_image(
            target_asset_id, expected_version, mime_type, image_bytes,
            generation["prompt"], generation["negative_prompt"], request_id, index,
            operation_id=operation_id, production=generation)

    def clear(self, request_id: str) -> None:
        with self._lock:
            job = self._jobs.get(request_id)
            if job is None:
                raise KeyError("Image generation request not found or expired.")
            if job["status"] in {"QUEUED", "RUNNING"}:
                raise AdHocImageGenerationError("Wait for queued images to finish before clearing results.")
            self._release(job)
            del self._jobs[request_id]
            shutil.rmtree(self.results_root / request_id, ignore_errors=True)

    def cancel_queued_child(self, request_id, index, asset_id, commit, *, withdrawn_id=None):
        from zet.services.image_production_service import ImageProductionService

        self.proxy_paths.jobs.validate_id(request_id)
        directory = self.results_root / request_id
        with self._lock, file_lock(directory / ".collect.lock"):
            job = self._read_saved_job(request_id)
            child = next((item for item in job["children"] if item["index"] == index), None) if job else None
            production = ImageProductionService(self.zet_app)
            if withdrawn_id and child is None:
                production.finish_withdrawal(withdrawn_id)
                return
            if not child or not child.get("ask_id") or (withdrawn_id and child["ask_id"] != withdrawn_id):
                raise AdHocImageGenerationError("Could not verify that this render is still queued.")
            if (job.get("submission") or {}).get("owner", {}).get("image_generation_asset_id") != asset_id:
                raise AdHocImageGenerationError("This image request belongs to another workflow.")
            expected = {"consumer": IMAGE_GENERATION_CONSUMER, "universe_id": self.zet_app.universe_id,
                        "ad_hoc_request_id": request_id,
                        "ad_hoc_child_index": index}

            def remove_child(ask_id):
                commit(ask_id)
                job["children"].remove(child)
                if job["children"]:
                    self._save_job_locked(job)
                    self._jobs[request_id] = job
                else:
                    workspace = self.workspace_root / request_id
                    if workspace.is_dir():
                        shutil.rmtree(workspace)
                    (directory / "job.json").unlink(missing_ok=True)
                    self._jobs.pop(request_id, None)

            production.cancel_queued(child["ask_id"], expected, remove_child)

    def cancel_owned_request(self, request_id: str, owner: dict[str, str]) -> None:
        """Fence a workflow-owned request and remove its generated image bytes."""
        from zet.services.workflow_storage import supersede_task
        self.proxy_paths.jobs.validate_id(request_id)
        with self._lock, file_lock(self.results_root / request_id / ".collect.lock"):
            job = self._read_saved_job(request_id)
            if job is None:
                return
            recorded = (job.get("submission") or {}).get("owner") or {}
            if recorded and recorded != owner:
                raise AdHocImageGenerationError("This image request belongs to another workflow.")
            for child in job["children"]:
                ask_id = child.get("ask_id") or child.get("reserved_ask_id")
                if ask_id and not child.get("done"):
                    self.proxy_paths.jobs.validate_id(ask_id)
                    task = self.proxy_client.ask_root / ask_id
                    if not task.exists():
                        task = self.proxy_client.running_root / ask_id
                    supersede_task(Path(self.proxy_paths.config.base_ai_queue_path), task,
                                   "The owning Draft image was deleted.",
                                   state_root=self.proxy_paths.lifecycle.storage_root)
                if not child.get("done"):
                    child.update(status="CANCELLED", done=True, error="Deleted with Draft images.")
            job.update(status="CANCELLED", error="Deleted with Draft images.", finished_at=time.time(),
                       images=[None] * len(job["images"]))
            self._jobs[request_id] = job
            self._save_job_locked(job)
            for index in range(job["count"]):
                (self.results_root / request_id / f"image-{index}.bin").unlink(missing_ok=True)

    def clear_image(self, request_id: str, index: int) -> dict[str, Any]:
        with self._lock:
            job = self._jobs.get(request_id)
            if job is None or index < 0 or index >= len(job["images"]) or job["images"][index] is None:
                raise KeyError("Generated image not found.")
            if job["status"] in {"QUEUED", "RUNNING"}:
                raise AdHocImageGenerationError("Wait for queued images to finish before clearing a slot.")
            job["images"][index] = None
            (self.results_root / request_id / f"image-{index}.bin").unlink(missing_ok=True)
            self._save_job(job)
            return self.status(request_id)

    def _refresh(self, job: dict[str, Any]) -> None:
        if job["status"] == "CANCELLED":
            return
        # A crash after the saved child commit but before the receipt is safe to finish.
        for child in job["children"]:
            if child.get("done") and child.get("ask_id") and not self.proxy_paths.lifecycle.read_receipt(child["ask_id"]):
                self._finish_child(job, child)
        if job["status"] in {"COMPLETE", "PARTIAL", "FAILED", "ERROR"}:
            return
        running = 0
        transfer_message = ""
        for child in job["children"]:
            if child.get("done"):
                continue
            ask_id = child["ask_id"]
            if not ask_id:
                self._dispatch_child(job, child)
                ask_id = child["ask_id"]
            if self.proxy_paths.jobs.repository.is_deleted(ask_id):
                child.update(status="FAILED", done=True, error="AI job cancelled; its output was discarded.")
                job["failures"] += 1
                job["error"] = child["error"]
                self._save_job(job)
                continue
            if self.proxy_client.withdrawn_path(ask_id).is_dir():
                child["status"] = "WITHDRAWING"
                continue
            inspection = self.proxy_paths.jobs.inspect(ask_id)
            if inspection["status"] in {"PAUSED_STORAGE", "RECOVERING", "HELD"}:
                child.update(status=inspection["status"], error="", done=False)
                running += 1
                continue
            if inspection["status"] in {"HARVEST_FAILED", "RECOVERY_REQUIRED", "TRANSFERRING"}:
                child.update(status=inspection["status"], error=inspection["blocking_reason"])
                job["error"] = inspection["blocking_reason"]
                continue
            answer_path = self.proxy_paths.answer_path(ask_id)
            running_path = self.proxy_paths.running_root() / ask_id
            ask_path = self.proxy_paths.ask_root() / ask_id
            if answer_path.is_dir():
                blocked = self.proxy_client.answer_blocked_reason(answer_path)
                if blocked:
                    running += 1
                    transfer_message = f"Waiting for AI_Proxy to finish transferring an image: {blocked}"
                    continue
                owned_answer = False
                execution_failed = False
                try:
                    ask = self.proxy_paths.read_ask_manifest(answer_path).to_dict()
                    if (ask.get("ask_id") != ask_id
                            or ask.get("consumer") != IMAGE_GENERATION_CONSUMER
                            or ask.get("ad_hoc_request_id") != job["request_id"]):
                        raise AdHocImageGenerationError("Proxy answer ownership could not be verified.")
                    owned_answer = True
                    answer = self.proxy_paths.read_answer_manifest(answer_path).to_dict()
                    if (answer.get("ask_id") != ask_id
                            or answer.get("expected_output") != ask.get("expected_output")):
                        raise AdHocImageGenerationError("AI_Proxy returned an answer for another job.")
                    if answer.get("status") != "SUCCESS":
                        execution_failed = True
                        raise AdHocImageGenerationError(str(answer.get("error_message") or "AI_Proxy render failed."))
                    filename = str(answer.get("expected_output") or "")
                    if not filename or Path(filename).name != filename:
                        raise AdHocImageGenerationError("AI_Proxy returned an invalid image filename.")
                    result = self.proxy_paths.jobs.result(ask_id)
                    if result is None:
                        continue
                    image_bytes, _ = result
                    validate_image(image_bytes)
                    child["image_sha256"] = hashlib.sha256(image_bytes).hexdigest()
                    with Image.open(BytesIO(image_bytes)) as image:
                        if job.get("upscale_source"):
                            try:
                                verify_upscale_output(image, {"settings": job["render_sizing"]})
                            except ValueError as exc:
                                raise AIExecutionError(str(exc)) from exc
                        content_type = Image.MIME.get(image.format or "", "application/octet-stream")
                    if job.get("image_slots_version") == 1:
                        job["images"][child["index"]] = (image_bytes, content_type)
                    else:
                        job["images"].append((image_bytes, content_type))
                    child["status"] = "COMPLETE"
                    child["harvested_at"] = time.time()
                    child.pop("error", None)
                except Exception as exc:
                    execution_failed = execution_failed or isinstance(exc, AIExecutionError)
                    child.update(status="FAILED" if execution_failed else "HARVEST_FAILED", error=str(exc))
                    if execution_failed:
                        job["failures"] += 1
                    else:
                        self.proxy_paths.jobs.repository.collection_failed(ask_id, exc, stage="image_application", path=answer_path)
                    if not job["error"]:
                        job["error"] = str(exc)
                finally:
                    child["done"] = child["status"] in {"COMPLETE", "FAILED"}
                    self._save_job(job)
                    if owned_answer and child["done"]:
                        self._finish_child(job, child)
            elif running_path.is_dir():
                child["status"] = "RUNNING"
                running += 1
            elif ask_path.is_dir():
                child["status"] = "QUEUED"
            else:
                child.update(status=inspection["status"], error=inspection["blocking_reason"] or "Waiting for a complete AI_Proxy state transition.")

        if running or any(not child.get("done") for child in job["children"]):
            job["status"] = "RUNNING" if running else "QUEUED"
            if transfer_message:
                job["error"] = transfer_message
            return
        completed = sum(image is not None for image in job["images"])
        if job["failures"] and completed:
            job["status"] = "PARTIAL"
        elif job["failures"]:
            job["status"] = "FAILED"
        else:
            job["status"] = "COMPLETE"
            job["error"] = ""
        job["finished_at"] = time.time()
        shutil.rmtree(job["workspace"], ignore_errors=True)
        self._save_job(job)

    def _finish_child(self, job, child):
        evidence = {}
        if child["status"] == "COMPLETE":
            board = job.get("candidate_board")
            if child.get("harvested_at") and not board:
                board = self._existing_board_reservation(job, child)
            if board and child.get("harvested_at"):
                image_path = self.results_root / job["request_id"] / f"image-{child['index']}.bin"
                record_harvests(
                    self.zet_app, [f"image-generation:{child['ask_id']}"],
                    {"page": "image-generation", "generation_asset": board["asset_id"]},
                    board["label"], harvested_at=datetime.fromtimestamp(child["harvested_at"], timezone.utc),
                    thumbnail_paths={f"image-generation:{child['ask_id']}": image_path},
                )
                from zet.services.todo_service import TodoService
                workspace = self.slot_workspace.asset(board["asset_id"])
                assigned = workspace._load()["slots"]
                candidates = []
                for assignment in assigned:
                    if assignment:
                        saved_job = self._read_job_metadata(assignment["requestId"])
                        images = (saved_job or {}).get("images", [])
                        result = (images[assignment["index"]] if 0 <= assignment["index"] < len(images) else None)
                        if result:
                            candidates.append({"status": "COMPLETE", "image_path": True,
                                               "quality": assignment.get("quality", "draft")})
                owner = {"asset_id": board["asset_id"]}
                route = {"page": "image-generation", "generation_asset": board["asset_id"]}
                TodoService(self.zet_app).record_full_board(
                    f"board-full:image-generation:{board['asset_id']}:{child['ask_id']}", owner, route,
                    f"Workspace board filled · {board['label']}", candidates)
            path = self.results_root / job["request_id"] / f"image-{child['index']}.bin"
            evidence["applied_artifact"] = {"path": str(path), "sha256": child.get("image_sha256", ""), "image": True}
        self.proxy_paths.jobs.finish(child["ask_id"], status="FAILED" if child["status"] == "FAILED" else "APPLIED",
                                     message=child.get("error", ""), **evidence)

    def _release(self, job: dict[str, Any]) -> None:
        shutil.rmtree(job["workspace"], ignore_errors=True)
        job["images"].clear()

    def _existing_board_reservation(self, job, child):
        """Resolve a named board for jobs already in flight when tracking is enabled."""
        owner = (job.get("submission") or {}).get("owner")
        asset_id = owner.get("image_generation_asset_id") if isinstance(owner, dict) else None
        if not asset_id:
            return None
        try:
            board = self.slot_workspace.asset(asset_id)._load()
            if any(slot and slot["requestId"] == job["request_id"] and slot["index"] == child["index"]
                   for slot in board["slots"]):
                return {"asset_id": asset_id, "label": board["name"]}
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return None

    def _save_job(self, job: dict[str, Any]) -> None:
        with file_lock(self.results_root / job["request_id"] / ".collect.lock"):
            self._save_job_locked(job)

    def _save_job_locked(self, job: dict[str, Any]) -> None:
        directory = self.results_root / job["request_id"]
        directory.mkdir(parents=True, exist_ok=True)
        image_records = []
        for index, image in enumerate(job["images"]):
            if image is None:
                image_records.append(None)
                continue
            if isinstance(image, dict):
                image_records.append(image)
                continue
            image_bytes, content_type = image
            filename = f"image-{index}.bin"
            image_path = directory / filename
            if not image_path.exists():
                write_bytes_atomic(image_path, image_bytes)
            image_records.append({"filename": filename, "content_type": content_type})
        record = {key: job[key] for key in (
            "request_id", "mode", "prompt", "negative_prompt", "width", "height", "count",
            "children", "status", "error", "failures", "created_at", "finished_at",
        )}
        record["submission"] = job.get("submission")
        if job.get("candidate_board"):
            record["candidate_board"] = job["candidate_board"]
        if job.get("upscale_source"):
            record["upscale_source"] = job["upscale_source"]
        record["render_payload"] = job.get("render_payload")
        record["render_sizing"] = job.get("render_sizing")
        record["image_slots_version"] = job.get("image_slots_version", 0)
        record["source_asset_id"] = job.get("source_asset_id", "")
        record["source_checksum"] = job.get("source_checksum", "")
        record["reconstruction"] = job.get("reconstruction", {})
        record.update({"workspace": str(job["workspace"]), "prompt_path": str(job["prompt_path"]),
                       "images": image_records})
        write_json_atomic(directory / "job.json", serialize_library_document(record, self.zet_app.config.base_library_path))

    def _load_jobs(self) -> None:
        for directory in self.results_root.iterdir():
            if not directory.is_dir() or not (directory / "job.json").is_file():
                continue
            try:
                record = self._read_job_metadata(directory.name)
                if record and record["status"] in {"COMPLETE", "PARTIAL", "FAILED", "ERROR", "CANCELLED"}:
                    job = {**record, "workspace": Path(record["workspace"]), "prompt_path": Path(record["prompt_path"])}
                else:
                    job = self._read_saved_job(directory.name)
                if job is not None:
                    self._jobs[str(job["request_id"])] = job
            except (OSError, ValueError, KeyError, TypeError):
                continue

    def _read_job_metadata(self, request_id):
        directory = self.results_root / request_id
        path = directory / "job.json"
        try:
            return read_library_json(path, self.zet_app.config.base_library_path)
        except FileNotFoundError:
            # A temporarily unavailable volume is not proof that a request is orphaned.
            self.results_root.stat()
            return None
    def _read_saved_job(self, request_id):
        directory = self.results_root / request_id
        record = self._read_job_metadata(request_id)
        if record is None:
            return None
        images = [((directory / item["filename"]).read_bytes(), str(item["content_type"])) if item else None
                  for item in record.get("images", [])]
        return {**record, "workspace": Path(record["workspace"]), "prompt_path": Path(record["prompt_path"]), "images": images}

    def cleanup_abandoned(self) -> None:
        for answer_path in self.proxy_paths.task_paths("answer"):
            try:
                ask = self.proxy_paths.read_ask_manifest(answer_path).to_dict()
            except (OSError, ValueError, json.JSONDecodeError):
                continue
            if ask.get("consumer") == IMAGE_GENERATION_CONSUMER:
                owner = str(ask.get("universe_id") or "Moonsea")
                if owner != self.zet_app.universe_id:
                    continue
                request_id = str(ask.get("ad_hoc_request_id") or "")
                # A long-lived collector's cache cannot prove that another host lost a request.
                if request_id:
                    self.proxy_paths.jobs.validate_id(request_id)
                if request_id and self._read_job_metadata(request_id) is not None:
                    continue
                self.proxy_paths.jobs.repository.collection_failed(answer_path.name,
                    ValueError("Image result has no matching saved request; retained for recovery."),
                    stage="image_request_lookup", path=self.results_root / request_id)
        self.workspace_root.mkdir(parents=True, exist_ok=True)
        for workspace in self.workspace_root.iterdir():
            try:
                stale = time.time() - workspace.stat().st_mtime >= 24 * 3600
            except OSError:
                continue
            active = any(Path(job["workspace"]).resolve() == workspace.resolve()
                         and job["status"] not in {"COMPLETE", "FAILED", "ERROR", "PARTIAL"} for job in self._jobs.values())
            if workspace.is_dir() and len(workspace.name) == 32 and stale and not active:
                shutil.rmtree(workspace, ignore_errors=True)
