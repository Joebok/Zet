#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""} and str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Scripts.Compile_Character_Template import TemplateCompileError
from Scripts.Auxiliary_Resource_Tags import LIB_REFERENCE_TAG_RE, auxiliary_references_for_texts
from Scripts.Job_File_Utils import (
    bundle_output_paths,
    finalize_chatgpt_prompt,
    prepare_chatgpt_prompt_contract,
    render_static_prompt_artifacts,
    safe_filename_fragment,
    select_prompt_sections,
    write_json_file,
)
from zet.services.prompt_template_service import PromptTemplateService
from zet.services.view_conditioning_service import _SPATIAL
from Scripts.Library_Paths import character_root, pipeline_root
from zet.services.pipeline_compiler_support import (
    prompt_preview_compiler,
    expected_output_for_job,
    extract_template_field,
    job_get,
    load_bundle,
    load_body_reference_section_data,
    background_treatment_source_map,
    load_background_treatment,
    load_view_data,
    metadata_source_map,
    normalize_view,
    output_files,
    require_job_field,
    resolve_project_path,
    template_path_for_job,
    template_metadata,
    view_instruction,
    reference_by_role,
    reference_files_for_job,
    validate_reference,
    universe_art_style,
)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def safe_name(value: str) -> str:
    return safe_filename_fragment(value, "Costume")


def costume_path_for_job(
    project_root: Path, job: dict, character: str, phase: str,
    *, universe_root: str | Path | None = None,
) -> Path:
    explicit = job_get(job, "Costume Path", "costume_path")
    if universe_root is not None:
        if explicit:
            filename = Path(explicit).name
        else:
            costume = job_get(job, "Costume", "costume") or "Canonical Adventure Gear"
            filename = f"Costume_{safe_name(costume).replace('-', '_')}.md"
        return Path(universe_root).expanduser().resolve() / "Characters" / character / phase / filename
    if explicit:
        return resolve_project_path(project_root, explicit)
    costume = job_get(job, "Costume", "costume") or "Canonical Adventure Gear"
    filename = f"Costume_{safe_name(costume).replace('-', '_')}.md"
    return character_root(project_root) / character / phase / filename


def output_dir_for_job(project_root: Path, job: dict, character: str, phase: str, body_view_token: str, head_view_token: str) -> Path:
    explicit = job_get(job, "Output Directory", "output_directory", "Folder", "folder")
    if explicit:
        return resolve_project_path(project_root, explicit)
    return (
        pipeline_root(project_root)
        / character
        / phase
        / "Costume-Dressing"
        / body_view_token
        / head_view_token
    )


def costume_metadata(costume_path: Path) -> dict[str, str]:
    footwear = extract_template_field(costume_path, ["Footwear"])
    if not footwear:
        footwear = "footwear"
    footwear_contact = extract_template_field(costume_path, ["Footwear Contact", "Footwear Contact Rule"])
    if not footwear_contact:
        footwear_contact = f"Both {footwear} maintain stable ground contact. Do not turn the stance into tiptoe, a raised-foot pose, or a walking step."
    return {
        "COSTUME_NAME": extract_template_field(costume_path, ["Costume Name", "Name"]),
        "COSTUME_ROLE": extract_template_field(costume_path, ["Costume Role", "Role"]),
        "FOOTWEAR": footwear,
        "footwear": footwear,
        "FOOTWEAR_CONTACT": footwear_contact,
        "FOOTWEAR_GROUNDING": f"Both {footwear} remain grounded in a stable standing position.",
    }


def costume_metadata_sources(costume_path: Path) -> dict[str, dict]:
    return {
        "COSTUME_NAME": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Costume Name",
            "metadata_key": "COSTUME_NAME",
            "editable": True,
        },
        "COSTUME_ROLE": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Costume Role",
            "metadata_key": "COSTUME_ROLE",
            "editable": True,
        },
        "FOOTWEAR": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Footwear",
            "metadata_key": "FOOTWEAR",
            "editable": True,
        },
        "footwear": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Footwear",
            "metadata_key": "FOOTWEAR",
            "editable": True,
        },
        "FOOTWEAR_CONTACT": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Footwear Contact",
            "metadata_key": "FOOTWEAR_CONTACT",
            "editable": True,
        },
        "FOOTWEAR_GROUNDING": {
            "source_kind": "template_metadata_field",
            "source_path": str(costume_path),
            "source_label": "Footwear",
            "metadata_key": "FOOTWEAR",
            "editable": True,
        },
    }


_EMPTY_SECTION_VALUES = {"", "none", "n/a", "not applicable"}


def _labeled_match(line: str):
    prefix_match = re.match(r"^(\s*[-*+]\s+)(\[[^]]+\]\s*)?", line)
    if not prefix_match:
        return None
    prefix, tag_prefix = prefix_match.groups()
    content = line[prefix_match.end():]
    protected = [match.span() for match in LIB_REFERENCE_TAG_RE.finditer(content)]
    protected_index = 0
    for index, character in enumerate(content):
        while protected_index < len(protected) and index >= protected[protected_index][1]:
            protected_index += 1
        if character != ":" or (protected_index < len(protected)
                and protected[protected_index][0] <= index < protected[protected_index][1]):
            continue
        label = content[:index].strip()
        if label:
            return prefix, tag_prefix or "", label, content[index + 1:].strip()
    return None


def _semantic_value(value: str) -> str:
    normalized = str(value or "").strip()
    for _ in range(2):
        normalized = normalized.strip("`").strip().rstrip(".").strip()
    return normalized.strip("`").strip().casefold()


def _clean_section_line(line: str) -> str | None:
    if "<!-- ZET:" in line:
        return re.sub(r"\.{2,}$", ".", line.replace("`", "").rstrip())
    match = _labeled_match(line)
    if not match:
        stripped = re.sub(r"^\s*[-*]\s+", "", line).strip()
        if _semantic_value(stripped) in _EMPTY_SECTION_VALUES:
            return None
        return re.sub(r"\.{2,}$", ".", line.replace("`", "").rstrip())
    prefix, tag_prefix, label, raw_value = match
    if _semantic_value(raw_value) in _EMPTY_SECTION_VALUES:
        return None
    value = raw_value.strip().replace("`", "")
    value = re.sub(r"\.{2,}$", ".", value)
    return f"{prefix}{tag_prefix}{label.strip()}: {value}"


def _normalize_section_text(text: str) -> str:
    lines = [_clean_section_line(line) for line in str(text or "").splitlines()]
    return "\n".join(line for line in lines if line is not None).strip()


def _labeled_values(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in str(text or "").splitlines():
        match = _labeled_match(_SPATIAL.sub("", line, count=1))
        if match:
            values[match[2].strip().casefold()] = match[3].strip()
    return values


def _filter_section_lines(text: str, keep) -> str:
    return "\n".join(line for line in text.splitlines() if keep(line)).strip()


def _is_generic_no_equipment_view_line(line: str) -> bool:
    match = _labeled_match(line)
    value = _semantic_value(match[3]) if match else _semantic_value(line)
    return "no equipment" in value and ("jewelry only" in value or "no jewelry" in value)


def normalize_costume_dressing_sections(
    sections: dict[str, str],
    sources: dict[str, dict],
    body_view_token: str,
) -> tuple[dict[str, str], dict[str, dict], dict[str, str]]:
    """Compact costume prompt sections without modifying their source files."""
    normalized = dict(sections)
    normalized_sources = dict(sources)
    suppressed: dict[str, str] = {}

    for name, text in list(normalized.items()):
        if name.startswith("COSTUME_") or name.startswith("EQUIPMENT_"):
            compacted = _normalize_section_text(text)
            if compacted:
                normalized[name] = compacted
            else:
                normalized.pop(name, None)
                normalized_sources.pop(name, None)
                suppressed[name] = "normalized to empty"

    costume_facts = normalized.get("COSTUME_DESCRIPTION_FACTS", "")
    costume_values = _labeled_values(costume_facts)
    costume_facts = _filter_section_lines(
        costume_facts,
        lambda line: not (
            (match := _labeled_match(line))
            and match[2].strip().casefold() == "costume name"
        ),
    )
    normalized["COSTUME_DESCRIPTION_FACTS"] = costume_facts

    equipment_facts_name = "EQUIPMENT_JEWELRY_PROPS_FACTS"
    equipment_facts = normalized.get(equipment_facts_name, "")
    equipment_values = _labeled_values(equipment_facts)
    equipment_labels = {
        "equipment",
        "primary weapon/tool",
        "secondary weapon/tool",
        "containers",
        "magical objects",
    }
    has_sided_equipment = any(
        (label.startswith("right side") or label.startswith("left side")) and _semantic_value(value) not in _EMPTY_SECTION_VALUES
        for label, value in equipment_values.items()
    )
    combined_values = [*costume_values.items(), *equipment_values.items()]
    has_equipment = has_sided_equipment or any(
        _semantic_value(value) not in _EMPTY_SECTION_VALUES
        for label, value in combined_values
        if label in equipment_labels
    )
    has_jewelry = any(
        _semantic_value(value) not in _EMPTY_SECTION_VALUES
        for label, value in combined_values
        if label in {"jewelry", "necklace", "earrings", "earring", "rings", "ring", "pendant"}
    )

    if not has_equipment and not has_jewelry:
        for name in list(normalized):
            if name.startswith("EQUIPMENT_JEWELRY_PROPS_"):
                normalized.pop(name, None)
                normalized_sources.pop(name, None)
                suppressed[name] = "no jewelry or equipment"
    elif equipment_facts:
        if not has_sided_equipment:
            equipment_facts = re.sub(r",?\s*swapped left/right placement,?", ",", equipment_facts, flags=re.IGNORECASE)
            equipment_facts = equipment_facts.replace("drift: no ,", "drift: no").replace(",,", ",")

        def keep_equipment_line(line: str) -> bool:
            match = _labeled_match(line)
            lower = line.casefold()
            if not has_sided_equipment and (
                "use anatomical left and right" in lower
                or "anatomical right appears" in lower
                or "anatomical left appears" in lower
                or (match and (match[2].strip().casefold().startswith("right side") or match[2].strip().casefold().startswith("left side")))
            ):
                return False
            if body_view_token != "FRONT" and "front-view reminder" in lower:
                return False
            return True

        equipment_facts = _filter_section_lines(equipment_facts, keep_equipment_line)
        normalized[equipment_facts_name] = equipment_facts

    general_values = {
        _semantic_value(value)
        for value in [*_labeled_values(normalized.get("COSTUME_DESCRIPTION_FACTS", "")).values(), *_labeled_values(normalized.get(equipment_facts_name, "")).values()]
        if _semantic_value(value)
    }
    selected_view_names = {
        "COSTUME_DESCRIPTION_VIEW_OVERRIDES",
        "COSTUME_DESCRIPTION_VIEW_SUPPRESSION",
        "EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES",
    }
    for name in selected_view_names:
        text = normalized.get(name, "")
        if not text:
            continue

        def keep_view_line(line: str) -> bool:
            lower = line.casefold()
            if not has_sided_equipment and ("anatomical right" in lower or "anatomical left" in lower):
                return False
            if _is_generic_no_equipment_view_line(line):
                return False
            match = _labeled_match(line)
            return not (match and _semantic_value(match[3]) in general_values)

        compacted = _filter_section_lines(text, keep_view_line)
        if compacted:
            normalized[name] = compacted
        else:
            normalized.pop(name, None)
            normalized_sources.pop(name, None)
            suppressed[name] = "empty or redundant view stub"

    return normalized, normalized_sources, suppressed


def costume_dressing_orientation_metadata(
    body_view_token: str,
    head_view_token: str,
    body_view_data: dict,
    head_view_data: dict,
) -> dict[str, str]:
    body_lock = str(body_view_data.get("costume_dressing_orientation_lock") or "").strip()
    head_lock = str(head_view_data.get("costume_dressing_orientation_lock") or "").strip()
    if not body_lock or not head_lock:
        raise TemplateCompileError("MISSING_VIEW_INSTRUCTION", "Missing configured costume-dressing orientation lock.")
    if body_view_token == head_view_token:
        alignment = (
            "Head, neck, shoulders, torso, hips, knees, and feet remain aligned to the same requested direction.\n"
            "Do not introduce a separate head turn or sidelong eye contact."
        )
        head_lock = ""
    else:
        alignment = (
            "Preserve the supplied relationship between body orientation and head orientation exactly.\n"
            "Do not increase, reduce, reverse, or otherwise reinterpret the existing head turn."
        )
        head_lock = f"For the head: {head_lock}"
        body_lock = f"For the body: {body_lock}"
    return {
        "BODY_ORIENTATION_LOCK": body_lock,
        "HEAD_ORIENTATION_LOCK": head_lock,
        "BODY_HEAD_ALIGNMENT_LOCK": alignment,
    }


_OUTERWEAR_EQUIPMENT_ROLES = {
    "EQUIPMENT_JEWELRY_PROPS_FACTS": "COSTUME_OUTERWEAR_EQUIPMENT_FACTS",
    "EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES": "COSTUME_OUTERWEAR_EQUIPMENT_VIEW_OVERRIDES",
}


def load_costume_dressing_section_data(
    project_root: Path,
    character_template_path: Path,
    costume_path: Path,
    *, layered: bool = False,
) -> tuple[dict[str, str], dict[str, dict]]:
    sections, sources = load_body_reference_section_data(project_root, character_template_path)
    for name in list(sections):
        if name.startswith("COSTUME_") or name.startswith("EQUIPMENT_JEWELRY_PROPS_"):
            sections.pop(name, None)
            sources.pop(name, None)
    costume_sections, costume_sources = PromptTemplateService(project_root).load_marked_sections([
        (costume_path, "costume_template_section", f"{'Outerwear' if layered else 'Costume'} template: {costume_path.name}"),
    ])
    for name, text in costume_sections.items():
        if name.startswith("COSTUME_") or name.startswith("EQUIPMENT_JEWELRY_PROPS_"):
            role = _OUTERWEAR_EQUIPMENT_ROLES.get(name, name) if layered else name
            if role != name and role in costume_sections:
                role = name
            sections[role] = text
            sources[role] = costume_sources[name]
    return sections, sources


def write_dependency_manifest(
    path: Path,
    job_id: str,
    character: str,
    phase: str,
    body_view_token: str,
    head_view_token: str,
    costume_name: str,
    costume_path: Path,
    reference_files: list[dict],
    contract: dict,
) -> None:
    manifest = {
        "job_id": job_id,
        "task": "costume-dressing",
        "character": character,
        "phase": phase,
        "body_view_token": body_view_token,
        "head_view_token": head_view_token,
        "costume_name": costume_name,
        "costume_path": str(costume_path),
        "resources_allowed": True,
        "resources": reference_files,
        "required_reference_roles": ["character_assembly"],
        **contract,
        "notes": [
            "Costume-Dressing uses the selected Character-Assembly image for the matching body/head view.",
            "Costume and equipment sections are loaded from the selected costume markdown file.",
        ],
    }
    write_json_file(path, manifest)


def write_prompt_review(path: Path, metadata: dict[str, str]) -> None:
    path.write_text(
        f"""# Prompt Review

Job ID: {metadata['job_id']}
Task: {metadata['task']}
Character: {metadata['character']}
Phase: {metadata['phase']}
Body View: {metadata['body_view_token']}
Head View: {metadata['head_view_token']}
Costume: {metadata['costume_name']}

Review Status: PENDING
Reviewer: HUMAN
Reviewed At:

## Checklist

- [ ] The opening identifies one full-body technical costume-dressing image.
- [ ] The Character-Assembly source is explicitly locked.
- [ ] Body and head orientation are stated early and match the requested views.
- [ ] The prompt forbids independent head turn, body twist, mirroring, and camera change.
- [ ] Pose, stance, and full-body framing are preserved.
- [ ] Costume, jewelry, and equipment details come from the costume file.
- [ ] Empty `None` equipment fields and redundant sections are suppressed.
- [ ] Sided equipment rules appear only when needed and use anatomical left/right.
- [ ] The prompt contains no duplicated Good Output/Bad Output boilerplate.

## Notes
""",
        encoding="utf-8",
    )


def write_image_review(path: Path, metadata: dict[str, str], expected_output: str) -> None:
    path.write_text(
        f"""# Image Review

Job ID: {metadata['job_id']}
Task: {metadata['task']}
Character: {metadata['character']}
Phase: {metadata['phase']}
Body View: {metadata['body_view_token']}
Head View: {metadata['head_view_token']}
Costume: {metadata['costume_name']}
Image File: {expected_output}

Review Status: PENDING
Reviewer: HUMAN
Reviewed At:

## Checklist

- [ ] Character identity matches the assembled character source.
- [ ] Body view matches the Character-Assembly source exactly.
- [ ] Head view and relative head-to-body angle match the Character-Assembly source exactly.
- [ ] The character did not turn toward the viewer.
- [ ] Pose, stance, weight distribution, camera, and framing are unchanged.
- [ ] Only costume-related elements changed.
- [ ] Full body is visible, including feet.
- [ ] Costume design matches the costume file.
- [ ] Jewelry and equipment match the costume file.
- [ ] Left/right equipment placement is correct.
- [ ] Fitment clothing is gone.
- [ ] No narrative scene, prop drift, or dramatic lighting was introduced.

## Notes
""",
        encoding="utf-8",
    )


_DRESSING_DESIGN_ROLES = {"batch_view_reference", "front_costume"}


def _dressing_edit_task(
    image_inputs: list[dict], costume_name: str, body_view: str, head_view: str, detail_guidance: str, *, layered: bool = False,
) -> str:
    edit_base = next(item for item in image_inputs if item["role"] == "edit_base")
    canvas = edit_base["prompt_marker"]
    instructions = [
        f"Dress the single person in {canvas} in place. Use {canvas} as the sole canvas and "
        "preserve the person's identity, age, anatomy, proportions, stance, camera, and framing. Preserve the "
        f"{body_view.lower()} body view and the {head_view.lower()} head view. Replace the fitment clothing "
        f"with {costume_name}, including only the garments, jewelry, equipment, and footwear specified below.",
    ]
    if layered:
        instructions = [f"Add the authored outerwear described below to the dressed person in {canvas}. Use {canvas} as the canvas. Preserve the person's identity, anatomy, underlying outfit, footwear, equipment, pose, {body_view.lower()} body view, {head_view.lower()} head view, camera, framing, background and rendering style, except where the outerwear naturally occludes them or Outerwear Fitment instructions explicitly adjust garment placement. Fit the added garments to the existing body and clothing with the specified cut, ease and drape."]
    for item in image_inputs:
        if item["source_role"] in _DRESSING_DESIGN_ROLES:
            instructions.append(
                f"Use {item['prompt_marker']} only for garment construction, colors, materials, and trim. "
                f"Fit those details to the person in {canvas} and show only the surfaces visible from that angle."
            )
    if detail_guidance:
        instructions.append(detail_guidance)
    instructions.append(
        "Return exactly one finished studio frame with one dressed figure, fully visible from the top of the hair "
        "through both soles, with clear space around the silhouette."
    )
    return " ".join(instructions)


@prompt_preview_compiler
def compile_costume_dressing_job(
    job: dict, project_root: Path = PROJECT_ROOT, *, prompt_variant: str = "generation",
    pipeline_mode: str = "traditional", universe_root: str | Path | None = None,
    rotation: bool = False,
    render_mode: str | None = None,
) -> dict:
    job_id = require_job_field(job, "Job", "job_id", "Job ID")
    task = require_job_field(job, "Task", "task")
    character = require_job_field(job, "Character", "character")
    phase = require_job_field(job, "Phase", "phase")
    raw_body_view = require_job_field(job, "Body View", "body_view", "View", "view")
    raw_head_view = require_job_field(job, "Head View", "head_view")
    costume_name = job_get(job, "Costume", "costume") or "Canonical Adventure Gear"

    if task != "costume-dressing":
        raise TemplateCompileError("MISSING_JOB_FIELD", f"Unsupported task for costume-dressing runner: {task}")

    if pipeline_mode not in {"traditional", "local"}:
        raise TemplateCompileError("INVALID_PIPELINE_MODE", f"Unsupported Costume-Dressing pipeline mode: {pipeline_mode}")

    bundle = load_bundle(project_root, "costume-dressing")
    if prompt_variant == "analysis" or pipeline_mode == "local":
        bundle = {**bundle, "legacy_static_prompt_template": ""}
    if rotation:
        if pipeline_mode != "local" or prompt_variant != "generation":
            raise ValueError("Costume rotation is a local generation alternative only.")
        bundle = {**bundle, "static_prompt_template": "costume_rotation_v1"}
    body_view_token = normalize_view(project_root, raw_body_view)
    head_view_token = normalize_view(project_root, raw_head_view)
    body_view_data = load_view_data(project_root, body_view_token)
    head_view_data = load_view_data(project_root, head_view_token)
    character_template_path = template_path_for_job(
        project_root, job, character, phase,
        universe_root=universe_root if pipeline_mode == "local" else None,
    )
    costume_path = costume_path_for_job(
        project_root, job, character, phase,
        universe_root=universe_root if pipeline_mode == "local" else None,
    )
    if not costume_path.exists():
        raise TemplateCompileError("MISSING_TEMPLATE", f"Costume template not found: {costume_path}")
    output_dir = output_dir_for_job(project_root, job, character, phase, body_view_token, head_view_token)
    expected_output = job_get(job, "Expected Output", "expected_output") or expected_output_for_job(job, body_view_data)

    references = reference_files_for_job(job)
    render_mode = render_mode or ("rotate" if rotation else "doll-dressing-ref" if any(r.get("role") in {"batch_view_reference", "front_costume"} for r in references) or body_view_token == "FRONT" else "doll-dressing-no-ref")
    from zet.services.costume_mode_conditioning_service import MODES
    if render_mode not in MODES or rotation != (render_mode == "rotate"):
        raise ValueError("Conflicting Costume-Dressing rendering mode.")
    outerwear_path = job_get(job, "Outerwear Path", "outerwear_path")
    layered = bool(outerwear_path)
    if (extract_template_field(costume_path, ["Costume Type"]) or "costume").casefold() != "costume":
        raise ValueError("Choose an ordinary base costume.")
    base_role = "base_costume" if layered else "character_assembly"
    character_assembly = reference_by_role(references, base_role)
    validate_reference(character_assembly, base_role)
    if rotation:
        source = reference_by_role(references, "costume_rotation_source")
        validate_reference(source, "costume_rotation_source")
        if (len(references) < 2 or references[0] is not character_assembly or references[1] is not source
                or character_assembly.get("prompt_role") != "edit_base" or source.get("prompt_role") != "subject_reference"):
            raise ValueError("Rotation requires the target canvas followed by the dressed appearance reference.")
    for reference in references:
        if reference.get("role") == "batch_view_reference":
            validate_reference(reference, "batch_view_reference", project_root)
    has_front_costume_reference = any(item.get("role") == "front_costume" for item in references)

    layer_path = Path(outerwear_path).resolve() if layered else None
    if layered:
        if extract_template_field(layer_path, ["Costume Type"]).casefold() != "outerwear":
            raise ValueError("Choose an outerwear template for the added layer.")
        if universe_root is None or not layer_path.is_relative_to(Path(universe_root).resolve()):
            raise ValueError("Outerwear template is outside this universe.")
        effective_path = layer_path
    else:
        effective_path = costume_path
    all_sections, section_sources = load_costume_dressing_section_data(
        project_root, character_template_path, effective_path, layered=layered)
    if not layered:
        all_sections.pop("COSTUME_OUTERWEAR", None)
        section_sources.pop("COSTUME_OUTERWEAR", None)
    if layered:
        fitment = all_sections.pop("COSTUME_OUTERWEAR_FITMENT", "")
        fitment_source = section_sources.pop("COSTUME_OUTERWEAR_FITMENT", {})
        all_sections["COSTUME_OUTERWEAR_FITMENT"] = fitment
        section_sources["COSTUME_OUTERWEAR_FITMENT"] = fitment_source
        if not all_sections["COSTUME_OUTERWEAR"].strip():
            raise ValueError("Outerwear instructions are required.")
    from zet.services.costume_mode_conditioning_service import condition_mode_sections
    try:
        all_sections, section_sources = condition_mode_sections(all_sections, section_sources, render_mode)
    except ValueError as exc:
        raise TemplateCompileError("INVALID_RENDER_MODES", str(exc)) from exc
    all_sections, section_sources, suppressed_sections = normalize_costume_dressing_sections(
        all_sections,
        section_sources,
        body_view_token,
    )
    selection = select_prompt_sections(
        project_root, bundle, all_sections, section_sources, body_view_token,
        prompt_variant=prompt_variant, pipeline_mode=pipeline_mode,
        body_view=body_view_token, head_view=head_view_token,
        render_mode=render_mode,
    )
    references = auxiliary_references_for_texts(
        project_root, ["\n".join(selection.sections.values())], references,
        universe_root=universe_root,
    )
    qwen_edit = pipeline_mode == "local" and prompt_variant == "generation"
    if qwen_edit and not rotation:
        references = [
            {**reference, "prompt_role": "costume_reference"}
            if reference.get("role") in _DRESSING_DESIGN_ROLES else reference
            for reference in references
        ]
    references, image_inputs, contract_values, contract_manifest = prepare_chatgpt_prompt_contract(
        references, render_mode="edit"
    )
    if qwen_edit:
        image_inputs = [
            {**item, "prompt_marker": f"<image{item['index']}>" if len(image_inputs) > 1 else "the supplied image"}
            for item in image_inputs
        ]

    paths = bundle_output_paths(output_dir, output_files(bundle), {
        "final_prompt": "Final_Image_Prompt.md",
        "compiled_sections": "Compiled_Sections.md",
        "source_map": "Prompt_Source_Map.json",
        "dependency_manifest": "dependency_manifest.json",
        "prompt_review": "Prompt_Review.md",
        "image_review": "Image_Review.md",
        "diagnostics": "Prompt_Compile_Diagnostics.json",
    })
    final_prompt_path = paths["final_prompt"]
    compiled_sections_path = paths["compiled_sections"]
    source_map_path = paths["source_map"]
    manifest_path = paths["dependency_manifest"]
    prompt_review_path = paths["prompt_review"]
    image_review_path = paths["image_review"]

    metadata = {
        "job_id": job_id,
        "task": task,
        "character": character,
        "phase": phase,
        "body_view_token": body_view_token,
        "head_view_token": head_view_token,
        "costume_name": (extract_template_field(layer_path, ["Costume Name", "Name"]) if layered else costume_name),
        "suppressed_sections": suppressed_sections,
    }
    orientation_metadata = costume_dressing_orientation_metadata(
        body_view_token,
        head_view_token,
        body_view_data,
        head_view_data,
    )
    body_view_display = re.sub(r"\s+VIEW$", "", str(body_view_data["label"]).upper())
    head_view_display = re.sub(r"\s+VIEW$", "", str(head_view_data["label"]).upper())
    equipment_facts_selected = "EQUIPMENT_JEWELRY_PROPS_FACTS" in selection.sections
    equipment_view_selected = "EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES" in selection.sections
    equipment_heading = ""
    if equipment_facts_selected:
        equipment_heading = "# Equipment and Jewelry" if any(
            label != "jewelry" and _semantic_value(value) not in _EMPTY_SECTION_VALUES
            for label, value in _labeled_values(selection.sections["EQUIPMENT_JEWELRY_PROPS_FACTS"]).items()
            if label in {"primary weapon/tool", "secondary weapon/tool", "containers", "magical objects"}
            or label.startswith("right side")
            or label.startswith("left side")
        ) else "# Jewelry"
    universe_style, universe_sources = universe_art_style(universe_root, job=job) if pipeline_mode == "local" else ("", {})
    metadata_values = {
        "DRESSING_OPENING": ("Add the authored outerwear to the dressed person in the supplied image. Use the image as the canvas and preserve identity, anatomy, underlying outfit, footwear, equipment, pose, camera, framing, background and rendering style, allowing only natural occlusion and explicit Outerwear Fitment adjustments." if layered else f"Edit the supplied assembled character into one finished full-body costume reference of {character}, {phase}, wearing {costume_name}."),
        "DRESSING_FINISH_GUIDANCE": ("Preserve the supplied image's visual treatment. Apply authored outerwear construction to the existing outfit." if layered else "Preserve the assembled character's dimensional facial planes, skin variation and hair detail at the output scale. Render the new costume in the same visual treatment, distinguishing woven cloth and seams, weighted folds, leather grain and creases, metal highlights and gemstone reflections. Do not simplify the face or exposed body while adding the costume. Supporting design images control their assigned visible details."),
        "CHARACTER_NAME": character,
        "CHARACTER_PHASE": phase,
        "BODY_VIEW_TOKEN": body_view_token,
        "BODY_VIEW_LABEL": str(body_view_data["label"]),
        "BODY_VIEW_DISPLAY": body_view_display,
        "BODY_VIEW_INSTRUCTION": view_instruction(body_view_data, "body", task, include_intro=True),
        "HEAD_VIEW_TOKEN": head_view_token,
        "HEAD_VIEW_LABEL": str(head_view_data["label"]),
        "HEAD_VIEW_DISPLAY": head_view_display,
        "HEAD_VIEW_INSTRUCTION": view_instruction(head_view_data, "head", task),
        "VIEW_TOKEN": body_view_token,
        "VIEW_LABEL": str(body_view_data["label"]),
        "VIEW_INSTRUCTION": view_instruction(body_view_data, "body", task, include_intro=True),
        "BACKGROUND_TREATMENT": load_background_treatment(project_root),
        "LOCAL_COSTUME_REFERENCE_GUIDANCE": (
            "Image 1 is the matching assembled character for this view. "
            + ("Image 2 is the selected FRONT costume image and guides costume appearance only. "
               if has_front_costume_reference else "")
            + "Preserve the requested view and the Image 1 pose, body, and framing."
            if pipeline_mode == "local" and not qwen_edit and body_view_token != "FRONT" else ""
        ),
        "LOCAL_CANONICAL_ART_STYLE": (
            f"Apply the universe's Canonical Art Style: {universe_style}."
            if universe_style else "Preserve the supplied rendering style."
        ),
        "COSTUME_VIEW_HEADING": "# View-Specific Costume Details" if "COSTUME_DESCRIPTION_VIEW_OVERRIDES" in selection.sections else "",
        "EQUIPMENT_HEADING": equipment_heading,
        "EQUIPMENT_VIEW_HEADING": "# View-Specific Equipment Details" if equipment_view_selected else "",
        **contract_values,
        **orientation_metadata,
        **template_metadata(character_template_path),
        **costume_metadata(effective_path),
    }
    if rotation:
        metadata_values["ROTATION_SOURCE_VIEW"] = normalize_view(project_root, source["view"])
        metadata_values["ROTATION_TARGET_VIEW"] = body_view_token
        target_cues = body_view_data.get("costume_rotation_target_cues", body_view_data["orientation_sentence"])
        metadata_values["ROTATION_TARGET_CUES"] = f"Target: {body_view_display}. {target_cues}"
    metadata_sources = {
        **({"LOCAL_CANONICAL_ART_STYLE": universe_sources["CANONICAL_ART_STYLE"]}
           if universe_style else {}),
        **metadata_source_map(project_root, character_template_path, body_view_token, task, "body"),
        **background_treatment_source_map(project_root),
        **costume_metadata_sources(effective_path),
        "BODY_VIEW_TOKEN": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Body view token", "editable": False},
        "BODY_VIEW_LABEL": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "Body view label", "json_pointer": f"/views/{body_view_token}/label", "editable": True},
        "BODY_VIEW_DISPLAY": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Normalized body view display", "editable": False},
        "BODY_VIEW_INSTRUCTION": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "costume-dressing body view instruction", "json_pointer": f"/views/{body_view_token}/body_instructions/{task}", "editable": True},
        "HEAD_VIEW_TOKEN": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Head view token", "editable": False},
        "HEAD_VIEW_LABEL": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "Head view label", "json_pointer": f"/views/{head_view_token}/label", "editable": True},
        "HEAD_VIEW_DISPLAY": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Normalized head view display", "editable": False},
        "HEAD_VIEW_INSTRUCTION": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "costume-dressing head view instruction", "json_pointer": f"/views/{head_view_token}/head_instructions/{task}", "editable": True},
        "BODY_ORIENTATION_LOCK": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "Costume-dressing body orientation lock", "json_pointer": f"/views/{body_view_token}/costume_dressing_orientation_lock", "editable": True},
        "HEAD_ORIENTATION_LOCK": {"source_kind": "config_view_instruction", "source_path": str(project_root / "Config" / "Prompt_View_Text.json"), "source_label": "Costume-dressing head orientation lock", "json_pointer": f"/views/{head_view_token}/costume_dressing_orientation_lock", "editable": True},
        "BODY_HEAD_ALIGNMENT_LOCK": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Body/head alignment lock", "editable": False},
        "COSTUME_VIEW_HEADING": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Optional costume view heading", "editable": False},
        "EQUIPMENT_HEADING": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Optional equipment heading", "editable": False},
        "EQUIPMENT_VIEW_HEADING": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Optional equipment view heading", "editable": False},
        "LOCAL_COSTUME_REFERENCE_GUIDANCE": {"source_kind": "runtime_generated", "source_path": "", "source_label": "Local costume reference guidance", "editable": False},
    }
    if qwen_edit:
        detail_guidance = " ".join(
            f"Use {item['prompt_marker']} as {item['role']} only for the specific design detail assigned to it below."
            for item in image_inputs
            if item["source_role"] not in _DRESSING_DESIGN_ROLES | {"costume_rotation_source"}
            and item["role"] not in {"edit_base", "layout_reference"}
        )
        if rotation:
            metadata_values["DRESSING_DETAIL_REFERENCES"] = detail_guidance
        else:
            metadata_values["DRESSING_EDIT_TASK"] = _dressing_edit_task(
                image_inputs, metadata_values["COSTUME_NAME"] or costume_name,
                body_view_display, head_view_display, detail_guidance, layered=layered,
            )
    elif pipeline_mode == "local":
        from zet.services.local_view_reference_service import batch_reference_guidance
        metadata_values["LOCAL_COSTUME_REFERENCE_GUIDANCE"] += "\n" + batch_reference_guidance(references, body_view_token)
    metadata_values["DRESSING_WARDROBE_CONTRACT"] = (
        "Add only the authored outerwear over the existing base costume. Preserve all underlying garments, "
        "footwear and equipment except natural occlusion and explicitly specified fitting adjustments. "
        "Do not replace the outfit or expose hidden details. Preserve identity, anatomy, pose and framing."
        if layered else "Replace only the generic fitment clothing, jewelry, equipment, and footwear controlled by the costume. Preserve the assembled character's identity, anatomy, body proportions, pose, body and head orientation, camera, and crop. Fit the costume to the existing body without altering the underlying anatomy or proportions. The garment's external silhouette is determined by its specified cut, construction, fit, and fabric drape rather than by the contours of the underlying body. Preserve the specified garment ease and the separation between fabric and body wherever the garment is loose-fitting.")
    metadata_values["DRESSING_FITMENT_CONSTRAINT"] = "" if layered else "Do not leave generic fitment clothing visible."
    metadata_sources["DRESSING_WARDROBE_CONTRACT"] = {"source_kind": "runtime_generated", "editable": False}
    metadata_sources["DRESSING_FITMENT_CONSTRAINT"] = {"source_kind": "runtime_generated", "editable": False}
    prompt_text = render_static_prompt_artifacts(
        project_root=project_root,
        bundle=bundle,
        final_prompt_path=final_prompt_path,
        source_map_path=source_map_path,
        compiled_sections_path=compiled_sections_path,
        metadata=metadata,
        metadata_values=metadata_values,
        metadata_sources=metadata_sources,
        selection=selection,
        required_section_names=[],
        view_token=body_view_token,
        prompt_variant=prompt_variant,
        pipeline_mode=pipeline_mode,
        image_inputs=image_inputs,
    )
    if prompt_variant == "generation":
        finalize_chatgpt_prompt(paths["diagnostics"], prompt_text, image_inputs, "edit")
    write_dependency_manifest(
        manifest_path,
        job_id,
        character,
        phase,
        body_view_token,
        head_view_token,
        costume_name,
        costume_path,
        references,
        contract_manifest,
    )
    if layered:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.update(required_reference_roles=([base_role, "costume_rotation_source"] if rotation else [base_role]), outerwear_path=str(outerwear_path))
        write_json_file(manifest_path, manifest)
    if rotation:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.update(compiler_alternative="rotation", required_reference_roles=[base_role, "costume_rotation_source"],
                        notes=["The dressed source controls appearance; the target reference controls geometry."])
        write_json_file(manifest_path, manifest)
    write_prompt_review(prompt_review_path, metadata)
    write_image_review(image_review_path, metadata, expected_output)

    return {
        "status": str(bundle.get("next_status", "READY_FOR_RENDER")),
        "next_actor": str(bundle.get("next_actor", "AI_AGENT")),
        "final_prompt": str(final_prompt_path),
        "compiled_sections": str(compiled_sections_path),
        "dependency_manifest": str(manifest_path),
        "prompt_review": str(prompt_review_path),
        "image_review": str(image_review_path),
        "diagnostics": str(paths["diagnostics"]) if prompt_variant == "generation" else "",
        "expected_output": str(output_dir / expected_output),
        "output_dir": str(output_dir),
        "body_view_token": body_view_token,
        "head_view_token": head_view_token,
        "reference_files": references,
        "packet_facts": {"selected_sections": dict(selection.sections),
                         "orientation": orientation_metadata,
                         "universe_style": universe_style,
                         "suppressed_sections": suppressed_sections},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile a costume-dressing job without AI prompt finalization.")
    parser.add_argument("--job", required=True, help="Path to a single costume-dressing job JSON file.")
    args = parser.parse_args(argv)
    job_path = Path(args.job).expanduser()
    result = compile_costume_dressing_job(json.loads(job_path.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
