"""Frozen, universe-owned prompt rewriting through the common AI boundary."""
from base64 import b64decode
import hashlib
import json
from pathlib import Path
from io import BytesIO
from PIL import Image

from zet.services.atomic_file_service import write_json_atomic
from zet.services.llm_role_service import resolve_role_model
from zet.services.workflow_storage import file_lock, validate_image


class PromptRewriteService:
    SCHEMA = {"type": "object", "properties": {"prompt": {"type": "string"}},
              "required": ["prompt"], "additionalProperties": False}

    def __init__(self, app):
        self.app = app
        self.root = Path(app.config.base_library_path) / "_state/PromptRewriteJobs"

    def folder(self, request_id):
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("Provide a rewrite request identity.")
        self.app.ai_proxy_service.ai_proxy_path_service.jobs.validate_id(request_id)
        return self.root / request_id

    def read(self, request_id):
        record = json.loads((self.folder(request_id) / "request.json").read_text(encoding="utf-8"))
        if record["universe_id"] != self.app.universe_id:
            raise KeyError("Rewrite not found in this universe.")
        return record

    def prepare(self, request_id, owner, context, instructions):
        folder = self.folder(request_id)
        with file_lock(folder / "request.lock"):
            if (folder / "request.json").exists():
                record = self.read(request_id)
                if record["owner"] != owner:
                    raise ValueError("Rewrite identity already belongs to another asset.")
                return record
            context = json.loads(json.dumps(context))
            images = []
            for index, ref in enumerate(context.pop("reference_images", [])):
                contents = b64decode(ref["image"].split(",", 1)[-1], validate=True)
                validate_image(contents)
                with Image.open(BytesIO(contents)) as decoded:
                    suffix = {"JPEG": ".jpg", "WEBP": ".webp"}.get(decoded.format, ".png")
                image = folder / f"reference-{index}{suffix}"
                image.parent.mkdir(parents=True, exist_ok=True)
                image.write_bytes(contents)
                images.append({"file": image.name, "label": ref.get("label", ""),
                               "sha256": hashlib.sha256(contents).hexdigest(), "image_index": index + 1})
            model = resolve_role_model(self.app.config, "prompt_rewrite")
            from zet.services.ai_model_catalog_service import AIModelCatalogService
            AIModelCatalogService(self.app.config.base_ai_queue_path, config=self.app.config).validate(
                model, required=["vision"] if images else ["text"])
            record = {"version": 1, "id": request_id, "owner": owner,
                      "universe_id": self.app.universe_id, "context": context,
                      "instructions": instructions, "images": images, "model": model,
                      "status": "RUNNING", "error": ""}
            write_json_atomic(folder / "request.json", record)
            return record

    def _run(self, request_id):
        record = self.read(request_id)
        if record["status"] != "RUNNING":
            return
        try:
            for ref in record["images"]:
                if hashlib.sha256((self.folder(request_id) / ref["file"]).read_bytes()).hexdigest() != ref["sha256"]:
                    raise ValueError("A frozen rewrite reference changed.")
            context = record["context"]
            operation = "generate" if context["mode"] == "txt2img" else "edit"
            references = [{"label": self._model_reference_label(ref, index),
                           "image_index": ref.get("image_index", index)}
                          for index, ref in enumerate(record["images"], 1)]
            rewrite_context = {key: context[key] for key in
                               ("mode", "prompt", "negative_prompt", "width", "height", "aspect_ratio")
                               if key in context}
            if context.get("render_mode"):
                rewrite_context["render_mode"] = context["render_mode"]
            instructions = (
                "Rewrite the current Qwen Image 2.1 positive prompt to apply the operator's latest instructions. "
                "Return the complete replacement prompt as JSON, without commentary. Preserve unaffected details, "
                "style, literal text, counts and exclusions. Remove contradictions introduced by the change. "
                "Operator changes take precedence over reference appearance. Preserve reference labels, roles and order; "
                "do not invent references. For one image refer to it naturally; for multiple images preserve numbered bindings. "
                "The negative prompt and render settings are context only and must not be rewritten.\n"
                + json.dumps({"context": rewrite_context, "references": references,
                              "instructions": record["instructions"]}, ensure_ascii=False))
            result, _ = self.app.ai_proxy_service.ai_proxy_path_service.jobs.generate_json(
                record["model"], "You revise image prompts according to the supplied direction.",
                instructions, self.SCHEMA,
                [str(self.folder(request_id) / ref["file"]) for ref in record["images"]],
                role="prompt_rewrite", render_context={"operation": operation, "render_references": references},
                owner={"rewrite_id": request_id, **record["owner"]}, task_type="prompt_rewrite")
            if not isinstance(result, dict) or set(result) != {"prompt"} or not isinstance(result["prompt"], str) or not result["prompt"].strip():
                raise ValueError("The model returned an invalid or empty rewritten prompt.")
            record.update(status="READY", prompt=result["prompt"].strip())
        except Exception as exc:
            record.update(status="FAILED", error=str(exc))
        write_json_atomic(self.folder(request_id) / "request.json", record)

    @staticmethod
    def _model_reference_label(reference, index):
        label = str(reference.get("label") or "").strip()
        suffix = Path(label).suffix.lower()
        if ("/" in label or "\\" in label
                or suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
                or label.startswith(("file:", "\\\\"))):
            return f"reference image {index}"
        return label or f"reference image {index}"
