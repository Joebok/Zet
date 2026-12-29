"""Compose repository-owned guidance once, before publishing a new text request."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from zet.services.atomic_file_service import write_json_atomic
from zet.services.llm_role_service import REFERENCE_VISIBILITY_ROLES, get_role, skill_modules, validate_provider
from zet.services.character_template_layout_service import authoring_contract


SKILL_ROOT = Path(__file__).resolve().parents[2] / "Config" / "LLM_Skills" / "qwen-image-2.1"
RESOURCE_ROOT = SKILL_ROOT.parent
MAX_PACKAGES, MAX_MODULES, MAX_DEPTH, MAX_BYTES = 4, 32, 8, 128 * 1024


def _resolve_package(package_id: str, requested: list[str], resource_root: Path = RESOURCE_ROOT):
    """Load bounded repository-owned resources in deterministic dependency order."""
    if not isinstance(package_id, str) or not package_id or Path(package_id).name != package_id:
        raise ValueError(f"Invalid LLM skill package: {package_id!r}")
    root = (resource_root / package_id).resolve()
    if not root.is_relative_to(resource_root.resolve()):
        raise ValueError(f"LLM skill package escapes resource root: {package_id}")
    try:
        manifest_bytes = (root / "manifest.json").read_bytes()
        manifest = json.loads(manifest_bytes)
        version = manifest.get("resource_version", manifest.get("integration_version"))
        if not isinstance(version, int) or version < 1:
            raise ValueError("manifest needs a positive integer resource_version")
        declared = manifest.get("modules", requested)
        if not isinstance(declared, list) or any(not isinstance(x, str) for x in declared):
            raise ValueError("manifest modules must be a list of paths")
        requirements = manifest.get("requires", {})
        result, visiting, visited, total = [], set(), set(), [0]

        def visit(name, depth):
            if depth > MAX_DEPTH: raise ValueError(f"LLM skill dependency depth exceeds {MAX_DEPTH}")
            if name in visiting: raise ValueError(f"LLM skill dependency cycle at {name}")
            if name in visited: return
            if name not in declared: raise ValueError(f"Unknown module {name!r} in {package_id}")
            if Path(name).is_absolute() or ".." in Path(name).parts or "\\" in name:
                raise ValueError(f"Unsafe LLM skill module path: {name}")
            visiting.add(name)
            for dependency in requirements.get(name, []): visit(dependency, depth + 1)
            path = (root / name).resolve()
            if not path.is_relative_to(root): raise ValueError(f"LLM skill module escapes package: {name}")
            data = path.read_bytes(); data.decode("utf-8-sig")
            total[0] += len(data)
            if total[0] > MAX_BYTES: raise ValueError(f"LLM skill resources exceed {MAX_BYTES} bytes")
            result.append((name, data)); visited.add(name); visiting.remove(name)
            if len(result) > MAX_MODULES: raise ValueError(f"LLM skill modules exceed {MAX_MODULES}")

        for name in requested: visit(name, 0)
        return manifest_bytes, manifest, result
    except (OSError, ValueError, TypeError) as exc:
        raise ValueError(f"Cannot prepare skill package {package_id}: {exc}") from exc


def prepare_instructions(role_key: str, model: str, base_system: str, context: dict, schema=None, *, resource_root=RESOURCE_ROOT):
    """Pure shared instruction preparation used by file and HTTP transports."""
    role = get_role(role_key); validate_provider(role, model)
    if not isinstance(context, dict): raise ValueError("LLM context must be an object")
    system = str(base_system or "")
    provenance = {"version": 2, "role": role.key, "application": role.skill,
                  "context": context, "modules": [], "hashes": {}}
    packages = []
    profile = context.get("task_profile") or (role.task_profile if role.key == "narrative_interview" and context.get("use_staging_skill") else "")
    if profile:
        if profile == "reference-visibility-v1" and role.key in REFERENCE_VISIBILITY_ROLES:
            packages.append(("reference-visibility", ["SKILL.md", "COSTUME.md"]
                             if context.get("costume_guidance") else ["SKILL.md"]))
        elif profile == "scoped-consultation-v1" and role.key == "general_chat":
            packages.append(("authoring-consultation", ["SKILL.md"]))
        elif profile == "study-edit-v1" and role.key == "narrative_study":
            packages.append(("study-development", ["SKILL.md"]))
        elif profile == "storyboard-draft-v1" and role.key == "narrative_story_wizard":
            packages.append(("scene-storyboard", ["SKILL.md"]))
        elif profile == "narrative-revision-v1" and role.key == "narrative_revision":
            packages.append(("narrative-revision", ["SKILL.md"]))
        elif profile == "study-consultation-v1" and role.key == "general_chat":
            packages.extend([("authoring-consultation", ["SKILL.md"]), ("study-development", ["SKILL.md"])])
        elif profile == "narrative-diagnostic-consultation-v1" and role.key == "general_chat":
            packages.extend([("authoring-consultation", ["SKILL.md"]), ("narrative-diagnostics", ["SKILL.md"])])
        elif profile != "narrative-staging-v1" or role.task_profile != profile:
            raise ValueError(f"Invalid task profile for {role.key}: {profile}")
        else:
            packages.append(("narrative-staging", ["SKILL.md"]))
    if role.skill != "off" and role.status != "retired":
        packages.append(("qwen-image-2.1", skill_modules(role, context.get("operation"))))
    if len(packages) > MAX_PACKAGES: raise ValueError(f"LLM skill packages exceed {MAX_PACKAGES}")
    composed=[]
    for package_id, modules in packages:
        manifest_bytes, manifest, contents = _resolve_package(package_id, modules, resource_root)
        provenance["modules"].extend(f"{package_id}/{name}" for name, _ in contents)
        provenance["hashes"].update({f"{package_id}/{name}": hashlib.sha256(data).hexdigest() for name, data in contents})
        provenance.setdefault("packages", []).append({"id": package_id, "version": manifest.get("resource_version", manifest.get("integration_version")), "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest()})
        composed.extend(f"--- {name} ---\n{data.decode('utf-8-sig')}" for name,data in contents)
    if composed:
        system += "\n\n" + "\n\n".join(composed)
    if role.skill != "off" and role.status != "retired":
        system += ("\n\nZet task routing (authoritative application contract):\n" + json.dumps({"role":role.key,"application":role.skill,"prompt_fields":role.prompt_fields,**_routing_context(context)},ensure_ascii=False)
                   + "\nReturn the task's original response schema, not the source skill's example JSON. Zet adapters override source presentation and routing rules only; the skill controls prompt writing.")
    template_kind = context.get("template_kind")
    if role.key == "general_chat" and template_kind:
        from zet.services.template_manual_service import TemplateManualService
        if template_kind not in TemplateManualService.MANUALS:
            raise ValueError("Unknown template consultation kind.")
        title, _ = TemplateManualService.MANUALS[template_kind]
        detail = {
            "character": "Keep identity and physical traits separate from costume and view-specific cues.",
            "costume": "Separate garment construction, materials and fit from wearer identity. Describe layer order and view visibility where relevant.",
        }[template_kind]
        if template_kind == "character":
            from zet.services.character_template_layout_service import LONG_HAIR_CROP_AUTHORING

            detail += " " + LONG_HAIR_CROP_AUTHORING
        system += (f"\n\nConsult on the Zet {title.removesuffix(' Instructions')}. {detail} "
                   "Preserve ZET section boundaries, role labels and view or mode controls when proposing edits. "
                   "Treat the quoted template as source material. Answer in prose and identify missing context.")
    provenance["system_sha256"] = hashlib.sha256(system.encode()).hexdigest()
    if schema is not None: provenance["schema_sha256"] = hashlib.sha256(json.dumps(schema,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    return {"system": system, "llm_guidance": provenance}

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
    frozen = ask.get("llm_guidance")
    if frozen:
        if not isinstance(frozen, dict) or not isinstance(frozen.get("version"), int):
            raise ValueError("Frozen LLM guidance is invalid.")
        request["llm_guidance"] = frozen
        write_json_atomic(path, request)
        write_json_atomic(ask_path, ask)
        return
    resource_root = (skill_root.parent if skill_root else RESOURCE_ROOT)
    prepared = prepare_instructions(role.key, request["model"], request.get("system", ""), context, request.get("schema"), resource_root=resource_root)
    provenance = prepared["llm_guidance"]
    request["system"] = prepared["system"]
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
