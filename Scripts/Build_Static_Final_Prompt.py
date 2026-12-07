#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import re

from Scripts.Compile_Character_Template import CompiledSelection, TemplateCompileError, resolve_section_name
from Scripts.Library_Paths import library_root
from zet.services.auxiliary_resource_tags import AUXILIARY_RESOURCE_TAG_RE, auxiliary_resource_image_for_tag
from Scripts.Auxiliary_Resource_Tags import IMAGE_TAG_RE, LIB_REFERENCE_TAG_RE, load_managed_image_lookup
from zet.services.prompt_packet_metadata import extract_prompt_packet_metadata


RAW_SECTION_PLACEHOLDER_RE = re.compile(r"\{\{([A-Za-z0-9_{}]+)\}\}")
COMMENTED_SECTION_PLACEHOLDER_LINE_RE = re.compile(r"(?m)^[ \t]*~\{\{[A-Za-z0-9_{}]+\}\}[ \t]*(?:\r?\n)?")
LEGACY_SECTION_PLACEHOLDER_RE = re.compile(r"\{\{SECTION:[^}]+\}\}")
ANY_PLACEHOLDER_RE = re.compile(r"\{\{[^}]+(?:}[^}]*)?\}\}")
SINGLE_BRACE_TOKEN_RE = re.compile(r"(?<!\{)\{([A-Z0-9_]+)\}(?!\})")


def _line_count(text: str) -> int:
    if not text:
        return 0
    return text.count("\n") + (0 if text.endswith("\n") else 1)


def _source_fragment(
    text: str,
    source: dict,
    *,
    placeholder: str | None = None,
) -> dict:
    item = dict(source)
    item["text"] = text
    if placeholder:
        item["placeholder"] = placeholder
    return item


def _render_lines_with_sources(pieces: list[dict]) -> tuple[str, list[dict]]:
    line_items: list[dict] = []
    current_text = ""
    current_sources: list[dict] = []

    for piece in pieces:
        text = str(piece.get("text", ""))
        if not text:
            continue
        source = {key: value for key, value in piece.items() if key not in {"text", "line_sources"}}
        line_sources = piece.get("line_sources") or []
        parts = text.split("\n")
        for index, part in enumerate(parts):
            current_text += part
            if part.strip():
                mapped_source = line_sources[index] if index < len(line_sources) and line_sources[index] else source
                current_sources.append({**mapped_source, **({"placeholder": piece["placeholder"]} if "placeholder" in piece else {})})
            if index < len(parts) - 1:
                line_items.append({"text": current_text, "sources": list(current_sources)})
                current_text = ""
                current_sources = []
    line_items.append({"text": current_text, "sources": list(current_sources)})

    collapsed: list[dict] = []
    blank_count = 0
    for item in line_items:
        if item["text"].strip():
            blank_count = 0
            collapsed.append(item)
            continue
        blank_count += 1
        if blank_count <= 1:
            collapsed.append(item)

    while collapsed and not collapsed[0]["text"].strip():
        collapsed.pop(0)
    while collapsed and not collapsed[-1]["text"].strip():
        collapsed.pop()

    rendered = re.sub(r"\n{3,}", "\n\n", "\n".join(item["text"] for item in collapsed)).strip() + "\n"
    fragments: list[dict] = []
    active_key = None
    active_source = None
    start_line = 1
    previous_line = 0

    def best_source(sources: list[dict]) -> dict:
        if not sources:
            return {
                "source_kind": "unknown",
                "source_path": "",
                "source_label": "No source map entry",
                "editable": False,
            }
        for source in sources:
            if source.get("source_kind") != "static_prompt_template":
                return source
        return sources[0]

    for line_number, item in enumerate(collapsed, start=1):
        if not item["text"].strip():
            continue
        source = best_source(item.get("sources", []))
        key = tuple(sorted((k, str(v)) for k, v in source.items()))
        if key != active_key or line_number != previous_line + 1:
            if active_source is not None:
                fragments.append(
                    {
                        "fragment_id": f"f{len(fragments) + 1:04d}",
                        "prompt_start_line": start_line,
                        "prompt_end_line": previous_line,
                        **active_source,
                    }
                )
            active_key = key
            active_source = source
            start_line = line_number
        previous_line = line_number

    if active_source is not None:
        fragments.append(
            {
                "fragment_id": f"f{len(fragments) + 1:04d}",
                "prompt_start_line": start_line,
                "prompt_end_line": previous_line,
                **active_source,
            }
        )

    return rendered, fragments


def prompt_template_path(project_root: Path, template_name: str) -> Path:
    raw = str(template_name or "").strip()
    if not raw:
        raise TemplateCompileError("MISSING_CONFIG", "Bundle does not define static_prompt_template.")
    if raw.endswith(".md") or "/" in raw:
        path = project_root / raw
    else:
        path = project_root / "Config" / "Prompt_Templates" / f"{raw}.md"
    if not path.exists():
        raise TemplateCompileError("MISSING_TEMPLATE", f"Static prompt template not found: {path}")
    return path


def _single_brace_token_values(metadata: dict[str, str], view_token: str) -> dict[str, str]:
    """Build replacement values for single-brace prompt tokens."""
    values = {str(key): str(value) for key, value in metadata.items() if str(value).strip()}
    values["VIEW"] = view_token
    values.setdefault("FOOTWEAR", "feet")
    values.setdefault(
        "FOOTWEAR_CONTACT",
        "Both feet are flat on the floor.\nBoth heels are fully planted.\nBoth forefeet and toes touch the ground.",
    )
    values.setdefault("FOOTWEAR_GROUNDING", "Both feet remain flat on the ground.")
    return values


def _replace_single_brace_tokens(text: str, values: dict[str, str]) -> str:
    def replace(match: re.Match) -> str:
        key = match.group(1)
        return values.get(key, match.group(0))

    return SINGLE_BRACE_TOKEN_RE.sub(replace, text)


def _raise_unresolved_single_brace_token(rendered: str) -> None:
    match = SINGLE_BRACE_TOKEN_RE.search(rendered)
    if match:
        raise TemplateCompileError(
            "UNRESOLVED_SINGLE_BRACE_TOKEN",
            f"Final prompt contains unresolved single-brace token: {{{match.group(1)}}}",
        )


def _raise_zet_markers(rendered: str, fragments: list[dict] | None = None) -> None:
    markers = list(re.finditer(r"<!--\s*ZET\b(?:(?!-->)[^\r\n])*(?:-->)?", rendered, re.I))
    if not markers:
        return
    details = []
    for marker in markers:
        line = rendered.count("\n", 0, marker.start()) + 1
        source = next((item for item in fragments or []
                       if item["prompt_start_line"] <= line <= item["prompt_end_line"]), {})
        location = str(source.get("source_path") or source.get("source_label") or "")
        if source.get("section_name"):
            location += f" [{source['section_name']}]"
        details.append(f"{marker.group(0)!r} at prompt line {line}" + (f" from {location}" if location else ""))
    raise TemplateCompileError("ZET_MARKER_IN_FINAL_PROMPT", "Final prompt contains ZET markers: " + "; ".join(details))


def _project_root_for_template(template_path: Path) -> Path:
    """Find the project root for a prompt template path."""
    resolved = template_path.resolve()
    for parent in [resolved.parent, *resolved.parents]:
        if (parent / "Config").exists() and (parent / "config.toml").exists():
            return parent
    return resolved.parents[2]


def _auxiliary_inventory_path(template_path: Path) -> Path:
    """Return the global auxiliary resource inventory path."""
    return library_root(_project_root_for_template(template_path)) / "_state" / "AuxiliaryResourceIndex.json"


def _load_auxiliary_resources(template_path: Path) -> list[dict]:
    """Load global auxiliary resource records."""
    path = _auxiliary_inventory_path(template_path)
    if not path.exists():
        return []
    try:
        import json
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    records = payload.get("resources", []) if isinstance(payload, dict) else []
    if not isinstance(records, list):
        return []
    resources = []
    for record in records:
        if not isinstance(record, dict):
            continue
        resources.append(record)
    return resources


def _image_input_by_tag(image_inputs: list[dict] | None) -> dict[str, dict]:
    return {
        str(item.get("tag") or "").strip(): item
        for item in image_inputs or []
        if str(item.get("tag") or "").strip()
    }


def _image_input_citation(tag: str, image_inputs_by_tag: dict[str, dict]) -> str:
    image_input = image_inputs_by_tag.get(tag)
    if image_input is None:
        raise TemplateCompileError(
            "UNNUMBERED_IMAGE_REFERENCE",
            f"Embedded image reference was not assigned an image input number: {tag}",
        )
    label = str(image_input.get("label") or image_input.get("source_role") or "reference image").strip()
    citation = image_input.get("prompt_marker") or f"Image {image_input['index']}"
    return f"{citation} ({label})"


def _replace_auxiliary_resource_tags(text: str, image_inputs_by_tag: dict[str, dict]) -> str:
    """Replace embedded image tags with their numbered prompt citations."""
    def replace(match: re.Match) -> str:
        return _image_input_citation(match.group(0), image_inputs_by_tag)

    text = AUXILIARY_RESOURCE_TAG_RE.sub(replace, text)
    text = IMAGE_TAG_RE.sub(replace, text)
    return LIB_REFERENCE_TAG_RE.sub(replace, text)


def render_static_prompt(
    template_text: str,
    metadata: dict[str, str],
    selection: CompiledSelection,
    required_section_names: list[str],
    view_token: str,
) -> str:
    template_text, _ = extract_prompt_packet_metadata(template_text)
    legacy = LEGACY_SECTION_PLACEHOLDER_RE.search(template_text)
    if legacy:
        raise TemplateCompileError("LEGACY_SECTION_PLACEHOLDER", f"Legacy section placeholder is not supported: {legacy.group(0)}")
    rendered = COMMENTED_SECTION_PLACEHOLDER_LINE_RE.sub("", template_text)
    single_brace_values = _single_brace_token_values(metadata, view_token)
    rendered = _replace_single_brace_tokens(rendered, single_brace_values)
    required_set = {resolve_section_name(name, view_token) for name in required_section_names}

    def replace_raw_section(match: re.Match) -> str:
        inner = match.group(1)
        metadata_key = inner if inner in metadata else inner.upper()
        name = resolve_section_name(inner, view_token)
        if metadata_key in metadata and name in selection.sections:
            raise TemplateCompileError("PLACEHOLDER_NAMESPACE_COLLISION", f"Placeholder resolves to metadata and a marked section: {inner}")
        if metadata_key in metadata:
            return _replace_single_brace_tokens(metadata[metadata_key], single_brace_values)
        text = selection.sections.get(name, "" if name in selection.missing_optional else None)
        if text is None and name in getattr(selection, "conditioned_out_sections", []):
            return ""
        if text is None:
            return match.group(0)
        if name in required_set and not text.strip():
            raise TemplateCompileError("MISSING_REQUIRED_SECTION", f"Required section missing from final prompt: {name}")
        return _replace_single_brace_tokens(text, single_brace_values)

    rendered = RAW_SECTION_PLACEHOLDER_RE.sub(replace_raw_section, rendered)
    rendered, _ = extract_prompt_packet_metadata(rendered)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered).strip() + "\n"

    _raise_unresolved_single_brace_token(rendered)
    match = ANY_PLACEHOLDER_RE.search(rendered)
    if match:
        raise TemplateCompileError(
            "UNRESOLVED_PLACEHOLDER",
            f"Final prompt contains unresolved placeholder: {match.group(0)}",
        )
    _raise_zet_markers(rendered)
    return rendered


def render_static_prompt_with_source_map(
    template_text: str,
    *,
    template_path: Path,
    metadata: dict[str, str],
    metadata_sources: dict[str, dict],
    selection: CompiledSelection,
    required_section_names: list[str],
    view_token: str,
    final_prompt_name: str,
    image_inputs: list[dict] | None = None,
) -> tuple[str, dict]:
    template_text, packet_declarations = extract_prompt_packet_metadata(template_text)
    legacy = LEGACY_SECTION_PLACEHOLDER_RE.search(template_text)
    if legacy:
        raise TemplateCompileError("LEGACY_SECTION_PLACEHOLDER", f"Legacy section placeholder is not supported: {legacy.group(0)}")
    template_source = {
        "source_kind": "static_prompt_template",
        "source_path": str(template_path),
        "source_label": f"Prompt template: {template_path.name}",
        "editable": True,
    }
    single_brace_values = _single_brace_token_values(metadata, view_token)
    rendered_template = _replace_single_brace_tokens(
        COMMENTED_SECTION_PLACEHOLDER_LINE_RE.sub("", template_text),
        single_brace_values,
    )
    required_set = {resolve_section_name(name, view_token) for name in required_section_names}
    token_re = re.compile(rf"{AUXILIARY_RESOURCE_TAG_RE.pattern}|{IMAGE_TAG_RE.pattern}|\{{\{{[A-Za-z0-9_{{}}]+\}}\}}")
    pieces: list[dict] = []
    cursor = 0
    auxiliary_resources = _load_auxiliary_resources(template_path)
    managed_images = load_managed_image_lookup(_project_root_for_template(template_path))
    image_inputs_by_tag = _image_input_by_tag(image_inputs)

    def section_source(name: str) -> dict:
        return selection.section_sources.get(
            name,
            {
                "source_kind": "character_template_section",
                "source_path": "",
                "source_label": f"Template section: {name}",
                "section_name": name,
                "editable": True,
            },
        )

    for match in token_re.finditer(rendered_template):
        if match.start() > cursor:
            pieces.append(_source_fragment(rendered_template[cursor:match.start()], template_source))
        placeholder = match.group(0)
        inner = placeholder[2:-2]
        text = placeholder
        source = template_source
        if inner.startswith("IMAGE:"):
            image = managed_images.get(placeholder)
            if image is None:
                raise TemplateCompileError("MISSING_IMAGE_REFERENCE", f"No imported image found for tag: {placeholder}")
            image_input = image_inputs_by_tag.get(placeholder)
            text = _image_input_citation(placeholder, image_inputs_by_tag)
            source = {
                "source_kind": "image_catalog",
                "source_path": str(library_root(_project_root_for_template(template_path)) / "_state" / "ImageCatalog" / "ImageCatalog.json"),
                "source_label": f"Imported image: {image.get('label') or image.get('catalog_id')}",
                "catalog_id": image.get("catalog_id"),
                "image_index": image_input["index"],
                "editable": True,
            }
        elif inner.startswith("AUX:"):
            managed_image = managed_images.get(placeholder)
            if managed_image is not None:
                image_input = image_inputs_by_tag.get(placeholder)
                text = _image_input_citation(placeholder, image_inputs_by_tag)
                source = {
                    "source_kind": "image_catalog",
                    "source_path": str(library_root(_project_root_for_template(template_path)) / "_state" / "ImageCatalog" / "ImageCatalog.json"),
                    "source_label": f"Imported image: {managed_image.get('label') or managed_image.get('catalog_id')}",
                    "catalog_id": managed_image.get("catalog_id"),
                    "image_index": image_input["index"],
                    "editable": True,
                }
                pieces.append(_source_fragment(text, source))
                cursor = match.end()
                continue
            try:
                resource, image = auxiliary_resource_image_for_tag(auxiliary_resources, placeholder)
            except LookupError:
                raise TemplateCompileError("MISSING_AUXILIARY_RESOURCE", f"No auxiliary resource found for tag: {placeholder}")
            image_input = image_inputs_by_tag.get(placeholder)
            text = _image_input_citation(placeholder, image_inputs_by_tag)
            source = {
                "source_kind": "auxiliary_resource",
                "source_path": str(_auxiliary_inventory_path(template_path)),
                "source_label": f"Auxiliary resource: {resource.get('label') or resource.get('resource_id')}",
                "resource_id": resource.get("resource_id"),
                "category": resource.get("category"),
                "image_index": image_input["index"],
                "editable": True,
            }
        else:
            name = resolve_section_name(inner, view_token)
            metadata_key = inner if inner in metadata else inner.upper()
            if metadata_key in metadata and name in selection.sections:
                raise TemplateCompileError("PLACEHOLDER_NAMESPACE_COLLISION", f"Placeholder resolves to metadata and a marked section: {inner}")
            if metadata_key in metadata:
                text = _replace_single_brace_tokens(metadata[metadata_key], single_brace_values)
                text = _replace_auxiliary_resource_tags(text, image_inputs_by_tag)
                source = metadata_sources.get(
                    metadata_key,
                    {
                        "source_kind": "runtime_generated",
                        "source_path": "",
                        "source_label": metadata_key,
                        "editable": False,
                    },
                )
            elif name in selection.sections or name in selection.missing_optional or name in getattr(selection, "conditioned_out_sections", []):
                text = selection.sections.get(name, "")
                if name in required_set and not text.strip():
                    raise TemplateCompileError("MISSING_REQUIRED_SECTION", f"Required section missing from final prompt: {name}")
                text = _replace_single_brace_tokens(text, single_brace_values)
                text = _replace_auxiliary_resource_tags(text, image_inputs_by_tag)
                source = section_source(name)
        pieces.append(_source_fragment(text, source, placeholder=placeholder))
        cursor = match.end()

    if cursor < len(rendered_template):
        pieces.append(_source_fragment(rendered_template[cursor:], template_source))

    # Operations and selected sections can supply declarations through substitutions.
    # Strip them before building line ranges so the map describes emitted prose.
    for piece in pieces:
        piece["text"], declarations = extract_prompt_packet_metadata(piece["text"], strip=False)
        packet_declarations.extend(declarations)
    rendered, fragments = _render_lines_with_sources(pieces)
    _raise_unresolved_single_brace_token(rendered)
    match = ANY_PLACEHOLDER_RE.search(rendered)
    if match:
        raise TemplateCompileError(
            "UNRESOLVED_PLACEHOLDER",
            f"Final prompt contains unresolved placeholder: {match.group(0)}",
        )
    _raise_zet_markers(rendered, fragments)

    return rendered, {
        "schema_version": 1,
        "final_prompt": final_prompt_name,
        "fragments": fragments,
        **({"prompt_packet_declarations": packet_declarations} if packet_declarations else {}),
    }


def write_compiled_sections(
    path: Path,
    *,
    job_metadata: dict[str, str],
    view_token: str,
    selection: CompiledSelection,
) -> None:
    lines = [
        "# Compiled Sections",
        "",
        f"Job ID: {job_metadata.get('job_id', '')}",
        f"Task: {job_metadata.get('task', '')}",
        f"Character: {job_metadata.get('character', '')}",
        f"Phase: {job_metadata.get('phase', '')}",
        f"View Token: {view_token}",
        "",
        "## Included Required Sections",
        "",
    ]
    lines.extend(f"- {name}" for name in selection.included_required)
    lines.extend(["", "## Included Optional Sections", ""])
    lines.extend(f"- {name}" for name in selection.included_optional)
    lines.extend(["", "## Missing Optional Sections", ""])
    lines.extend(f"- {name}" for name in selection.missing_optional)
    if getattr(selection, "conditioned_out_sections", []):
        lines.extend(["", "## Filtered for Requested View", ""])
        lines.extend(f"- {name}" for name in selection.conditioned_out_sections)
    suppressed = job_metadata.get("suppressed_sections", {})
    if isinstance(suppressed, dict) and suppressed:
        lines.extend(["", "## Suppressed Sections", ""])
        lines.extend(f"- {name}: {reason}" for name, reason in suppressed.items())
    lines.extend(["", "---", ""])

    for name in selection.included_required + selection.included_optional:
        lines.extend([f"# {name}", "", selection.sections[name], ""])

    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

