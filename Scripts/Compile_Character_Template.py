#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path
import re


class TemplateCompileError(Exception):
    def __init__(self, code: str, message: str, *, line: int | None = None, section: str | None = None):
        super().__init__(message)
        self.code = code
        self.line = line
        self.section = section


@dataclass
class CompiledSelection:
    included_required: list[str]
    included_optional: list[str]
    missing_required: list[str]
    missing_optional: list[str]
    forbidden_matches: list[str]
    sections: dict[str, str]
    section_sources: dict[str, dict] = field(default_factory=dict)
    conditioned_out_sections: list[str] = field(default_factory=list)


MARKER_RE = re.compile(
    r"<!--\s*ZET:(BEGIN|END)\s+([A-Z0-9_]+)\s*-->",
    flags=re.MULTILINE,
)
PLACEHOLDER_RE = re.compile(r"\{\{([A-Za-z0-9_{}]+)\}\}")


def resolve_section_name(section_name: str, view_token: str) -> str:
    return str(section_name).replace("{VIEW}", view_token)


def _trim_section_text(text: str) -> str:
    return text.strip("\n")


def load_template_sections(template_path: str | Path) -> dict[str, str]:
    return load_template_sections_with_sources(template_path)[0]


def _line_number_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def load_template_sections_with_sources(
    template_path: str | Path,
    *,
    source_kind: str = "character_template_section",
    source_label: str = "",
) -> tuple[dict[str, str], dict[str, dict]]:
    path = Path(template_path)
    if not path.exists():
        raise TemplateCompileError("MISSING_TEMPLATE", f"Template file not found: {path}")
    from zet.services.template_source_service import read_template_text
    text = read_template_text(path)
    return parse_template_sections_with_sources(text, path, source_kind=source_kind, source_label=source_label)


def parse_template_sections_with_sources(
    text: str, template_path: str | Path, *,
    source_kind: str = "character_template_section", source_label: str = "",
) -> tuple[dict[str, str], dict[str, dict]]:
    """Parse unsaved source with the same section contract as file compilation."""
    path = Path(template_path)
    if "ZET:TEMPLATE" in text.upper():
        raise TemplateCompileError(
            "VERSIONED_TEMPLATE_REQUIRES_SHARED_READER",
            f"Versioned template requires shared selection before legacy compilation: {path}",
        )
    markers = list(MARKER_RE.finditer(text))
    sections: dict[str, str] = {}
    sources: dict[str, dict] = {}
    open_name: str | None = None
    content_start = 0

    for marker in markers:
        kind, name = marker.group(1), marker.group(2)
        if kind == "BEGIN":
            if open_name is not None:
                raise TemplateCompileError("MALFORMED_TEMPLATE_MARKERS", f"Nested ZET marker before closing {open_name}.", line=_line_number_at(text, marker.start()), section=open_name)
            if name in sections:
                raise TemplateCompileError("DUPLICATE_SECTION", f"Duplicate ZET section: {name}", line=_line_number_at(text, marker.start()), section=name)
            open_name = name
            content_start = marker.end()
            continue
        if open_name is None:
            raise TemplateCompileError("MALFORMED_TEMPLATE_MARKERS", f"ZET end marker without begin: {name}", line=_line_number_at(text, marker.start()), section=name)
        if name != open_name:
            raise TemplateCompileError("MALFORMED_TEMPLATE_MARKERS", f"ZET marker mismatch: began {open_name}, ended {name}", line=_line_number_at(text, marker.start()), section=open_name)
        raw_section = text[content_start:marker.start()]
        leading_newlines = len(raw_section) - len(raw_section.lstrip("\n"))
        sections[name] = _trim_section_text(raw_section)
        sources[name] = {
            "source_kind": source_kind,
            "source_path": str(path),
            "source_label": source_label or f"{source_kind}: {name}",
            "section_name": name,
            "start_line": _line_number_at(text, content_start) + leading_newlines,
            "end_line": _line_number_at(text, marker.start()),
            "editable": True,
        }
        open_name = None

    if open_name is not None:
        raise TemplateCompileError("MALFORMED_TEMPLATE_MARKERS", f"ZET section missing end marker: {open_name}", line=_line_number_at(text, content_start), section=open_name)
    from zet.services.character_template_layout_service import logical_sections
    return logical_sections(sections, sources)


def select_sections(
    all_sections: dict[str, str],
    bundle: dict,
    view_token: str,
    section_sources: dict[str, dict] | None = None,
    conditioned_out_sections: list[str] | None = None,
) -> CompiledSelection:
    required = [resolve_section_name(name, view_token) for name in bundle.get("required_sections", [])]
    optional = [resolve_section_name(name, view_token) for name in bundle.get("optional_sections", [])]
    forbidden_patterns = list(bundle.get("forbidden_sections", []))

    included_required: list[str] = []
    included_optional: list[str] = []
    missing_required: list[str] = []
    missing_optional: list[str] = []
    forbidden_matches: list[str] = []
    selected: dict[str, str] = {}
    selected_sources: dict[str, dict] = {}
    source_lookup = section_sources or {}
    conditioned_out = set(conditioned_out_sections or [])

    for name in required:
        text = all_sections.get(name, "")
        if not text.strip():
            if name in conditioned_out:
                continue
            missing_required.append(name)
            continue
        included_required.append(name)
        selected[name] = text
        if name in source_lookup:
            selected_sources[name] = source_lookup[name]

    for name in optional:
        text = all_sections.get(name, "")
        if not text.strip():
            if name in conditioned_out:
                continue
            missing_optional.append(name)
            continue
        included_optional.append(name)
        selected[name] = text
        if name in source_lookup:
            selected_sources[name] = source_lookup[name]

    for name in selected:
        if any(fnmatchcase(name, pattern) for pattern in forbidden_patterns):
            forbidden_matches.append(name)

    return CompiledSelection(
        included_required=included_required,
        included_optional=included_optional,
        missing_required=missing_required,
        missing_optional=missing_optional,
        forbidden_matches=forbidden_matches,
        sections=selected,
        section_sources=selected_sources,
        conditioned_out_sections=sorted(conditioned_out),
    )


def select_sections_for_prompt(
    all_sections: dict[str, str],
    template_text: str,
    view_token: str,
    section_sources: dict[str, dict] | None = None,
    known_section_names: set[str] | None = None,
    conditioned_out_sections: list[str] | None = None,
) -> CompiledSelection:
    """Select only marked sections referenced by one direct-token prompt template."""
    selected: dict[str, str] = {}
    selected_sources: dict[str, dict] = {}
    included: list[str] = []
    missing: list[str] = []
    filtered: list[str] = []
    source_lookup = section_sources or {}
    known_names = known_section_names or set()
    conditioned_out = set(conditioned_out_sections or [])

    for match in PLACEHOLDER_RE.finditer(template_text):
        name = resolve_section_name(match.group(1), view_token)
        if name in selected or name in missing:
            continue
        if name not in all_sections:
            if name in known_names:
                missing.append(name)
            continue
        if name in conditioned_out:
            filtered.append(name)
            continue
        value = str(all_sections.get(name) or "")
        if value.strip():
            included.append(name)
            selected[name] = value
            if name in source_lookup:
                selected_sources[name] = source_lookup[name]
        else:
            missing.append(name)

    return CompiledSelection(
        included_required=[],
        included_optional=included,
        missing_required=[],
        missing_optional=missing,
        forbidden_matches=[],
        sections=selected,
        section_sources=selected_sources,
        conditioned_out_sections=filtered,
    )

