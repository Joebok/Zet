"""Compose repository-owned guidance once, before publishing a new text request."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from zet.services.atomic_file_service import write_json_atomic
from zet.services.llm_role_service import get_role, skill_modules, validate_provider
from zet.services.character_template_layout_service import authoring_contract


SKILL_ROOT = Path(__file__).resolve().parents[2] / "Config" / "LLM_Skills" / "qwen-image-2.1"

_REFERENCE_FIELDS = ("index", "role", "prompt_role", "label", "tag", "view", "source_view",
                     "body_view", "head_view", "applies_to", "preserve", "change", "ignore", "notes")


def _task_label(value: object, index: int) -> str:
    label = str(value or "").strip()
    suffix = Path(label).suffix.lower()
    if ("/" in label or "\\" in label
            or suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
            or label.startswith(("file:", "\\\\"))):
        return f"reference image {index}"
    return label


def _routing_context(context: dict) -> dict:
    """Project render routing onto semantic instructions, omitting transport identity."""
    result = {}
    for key in ("operation", "template_contract", "template_constraints"):
        value = context.get(key)
        if isinstance(value, str) and value.strip():
            result[key] = value
    if context.get("bindings_owned_by_zet") is True:
        result["bindings_owned_by_zet"] = True
    references = context.get("render_references")
    if isinstance(references, list):
        result["render_references"] = []
        for index, item in enumerate(references, 1):
            if not isinstance(item, dict):
                continue
            projected = {key: item[key] for key in _REFERENCE_FIELDS if key in item}
            for key in ("label", "tag"):
                if key in projected:
                    projected[key] = _task_label(projected[key], index)
            result["render_references"].append(projected)
    return result


def compose_request(staging: Path, config=None, *, skill_root: Path | None = None) -> None:
    path = staging / "ai_request.json"
    request = json.loads(path.read_text(encoding="utf-8"))
    if request.get("provider") not in {"codex", "ollama"}:
        return
    # Frozen requests, including recovered attempts, never pick up changed guidance.
    if request.get("llm_guidance"):
        return
    ask_path = staging / "ask_manifest.json"
    ask = json.loads(ask_path.read_text(encoding="utf-8"))
    role = get_role(ask.get("llm_role"))
    validate_provider(role, request["model"])
    context = ask.get("llm_context", {})
    if not isinstance(context, dict):
        raise ValueError("LLM render context must be an object.")
    provenance = {"version": 1, "role": role.key, "application": role.skill,
                  "context": context, "modules": [], "hashes": {}}
    if role.skill != "off" and role.status != "retired":
        modules = skill_modules(role, context.get("operation"))
        root = skill_root or SKILL_ROOT
        try:
            manifest_bytes = (root / "manifest.json").read_bytes()
            manifest = json.loads(manifest_bytes)
            if not isinstance(manifest.get("integration_version"), int):
                raise ValueError("manifest.json needs an integer integration_version")
            contents = [(name, (root / name).read_bytes()) for name in modules]
        except (OSError, ValueError) as exc:
            raise ValueError(f"Cannot prepare {role.label}: repair the Qwen skill package at {root}: {exc}") from exc
        provenance.update(skill="qwen-image-2.1", integration_version=manifest["integration_version"], modules=modules,
                          manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
                          hashes={name: hashlib.sha256(data).hexdigest() for name, data in contents})
        guidance = "\n\n".join(f"--- {name} ---\n{data.decode('utf-8-sig')}" for name, data in contents)
        guidance += ("\n\nZet task routing (authoritative application contract):\n"
                     + json.dumps({"role": role.key, "application": role.skill,
                                   "prompt_fields": role.prompt_fields,
                                   **_routing_context(context)}, ensure_ascii=False)
                     + "\nReturn the task's original response schema, not the source skill's example JSON. "
                       "Zet adapters override source presentation and routing rules only; the skill controls prompt writing.")
        request["system"] = request.get("system", "") + "\n\n" + guidance
    template_kind = role.template_contract
    if template_kind and role.status != "retired":
        requested = context.get("template_contract", template_kind)
        if requested != template_kind and not (role.key == "character_wizard" and requested == "sections"):
            raise ValueError(f"Invalid template response contract for {role.key}: {requested}")
        contract = authoring_contract(requested, request["provider"])
        request["system"] = request.get("system", "") + "\n\n" + contract
        provenance["template_authoring"] = {"version": 1, "response": requested,
            "provider": request["provider"], "sha256": hashlib.sha256(contract.encode("utf-8")).hexdigest()}
    if provenance["modules"] or "template_authoring" in provenance:
        # Inventory effective instructions for skill-free authoring calls too.
        (staging / "llm_instructions.md").write_text(request["system"], encoding="utf-8")
    provenance["system_sha256"] = hashlib.sha256(request.get("system", "").encode()).hexdigest()
    provenance["prompt_sha256"] = hashlib.sha256(request["prompt"].encode()).hexdigest()
    request["llm_guidance"] = provenance
    ask["llm_guidance"] = provenance
    write_json_atomic(path, request)
    write_json_atomic(ask_path, ask)
