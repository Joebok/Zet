"""Read, validate, and select versioned shared Character and wardrobe guidance."""
from __future__ import annotations

from dataclasses import dataclass
import re
from pathlib import Path

from zet.services.view_conditioning_service import VIEW_ORDER, VIEW_SHORT


KINDS = {"character", "costume", "outerwear"}
WORKSPACES = {"body-reference", "head-edit", "assembly", "dressing", "outerwear",
              "expression", "pose", "scene"}
MODES = {"doll-dressing-ref", "doll-dressing-no-ref", "rotate"}
ROLES = {"fact", "view", "preserve", "require", "avoid", "reference", "change",
         "review", "note"}
HEADINGS = {
    "character": {"Body": "body-reference", "Head": "head-edit", "Expression": "expression",
                  "Guidance": None, "Inventory Identity": "inventory"},
    "costume": {"Garments": "dressing", "Equipment": "dressing", "Inventory Identity": "inventory"},
    "outerwear": {"Garments": "outerwear", "Equipment": "outerwear", "Layer Fit": "outerwear",
                  "Inventory Identity": "inventory"},
}
_MARKER = re.compile(r"^\s*<!--\s*ZET:TEMPLATE\s+(\d+)\s+(character|costume|outerwear)\s*-->\s*$", re.I)
_TAG = re.compile(r"^\s*[-*+]\s+(.*)$")
_SELECTOR = re.compile(r"\[([a-z][a-z-]*):([^]]*)\]", re.I)
_FIELD = re.compile(r"^\s*([^:#]+?)\s*:\s*(.*?)\s*$")


class SharedTemplateError(ValueError):
    def __init__(self, code: str, message: str, line: int | None = None):
        super().__init__(message)
        self.code = code
        self.line = line


@dataclass(frozen=True)
class TemplateLine:
    path: str
    line: int
    heading: str
    prose: str
    workspaces: tuple[str, ...]
    role: str
    selectors: dict[str, tuple[str, ...]]


def _values(value: str, axis: str, line: int) -> tuple[str, ...]:
    parts = tuple(item.strip().casefold() for item in value.split(","))
    if not parts or any(not item for item in parts):
        raise SharedTemplateError("EMPTY_SELECTOR", f"{axis} selector cannot be empty.", line)
    if axis in {"body", "head"}:
        normalized = []
        for item in parts:
            exclude = item.startswith("!")
            name = item[1:] if exclude else item
            view = VIEW_SHORT.get(name) or (name.upper() if name.upper() in VIEW_ORDER else None)
            if not view:
                raise SharedTemplateError("UNKNOWN_VIEW", f"Unknown version 1 view {name!r}.", line)
            normalized.append(("!" if exclude else "") + view)
        return tuple(normalized)
    return parts


def read_shared_template(path: str | Path, text: str, expected_kind: str | None = None) -> dict:
    """Parse a v1 template while retaining physical line locations."""
    lines = text.splitlines()
    markers = [(index + 1, _MARKER.fullmatch(raw)) for index, raw in enumerate(lines)]
    found = [(number, marker) for number, marker in markers if marker]
    marker_lines = [i + 1 for i, raw in enumerate(lines) if "ZET:TEMPLATE" in raw.upper()]
    if not found:
        if marker_lines:
            raise SharedTemplateError("INVALID_MARKER", "Malformed or misplaced version 1 template marker.", marker_lines[0])
        raise SharedTemplateError("MISSING_MARKER", "Version 1 template marker is required.")
    if len(found) != 1:
        raise SharedTemplateError("DUPLICATE_MARKER", "Template must contain exactly one version marker.", found[1][0])
    marker_line, marker = found[0]
    kind = marker.group(2).casefold()
    if marker.group(1) != "1":
        raise SharedTemplateError("UNSUPPORTED_VERSION", f"Unsupported template version {marker.group(1)}.", marker_line)
    if expected_kind and kind != expected_kind:
        raise SharedTemplateError("KIND_MISMATCH", f"Expected {expected_kind}, found {kind}.", marker_line)

    fields = {}
    sections = {}
    section_lines = {}
    heading = ""
    for number, raw in enumerate(lines, 1):
        if number == marker_line or not raw.strip() or raw.lstrip().startswith("<!--"):
            continue
        matched_heading = re.fullmatch(r"\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*", raw)
        if matched_heading:
            if not heading and len(matched_heading.group(1)) == 1:
                continue
            if len(matched_heading.group(1)) != 2:
                raise SharedTemplateError("INVALID_HEADING", "Template content uses level-two headings.", number)
            heading = matched_heading.group(2)
            if heading not in HEADINGS[kind]:
                raise SharedTemplateError("UNKNOWN_HEADING", f"Unsupported {kind} heading {heading!r}.", number)
            if heading in sections:
                raise SharedTemplateError("DUPLICATE_HEADING", f"Duplicate heading {heading!r}.", number)
            sections[heading] = []
            section_lines[heading] = number
            continue
        field = _FIELD.fullmatch(raw)
        if not heading and field:
            key = field.group(1).strip().casefold()
            if key in fields:
                raise SharedTemplateError("DUPLICATE_FIELD", f"Duplicate metadata field {field.group(1).strip()!r}.", number)
            fields[key] = {"value": field.group(2).strip().strip("`"), "line": number}
            continue
        if not heading:
            if raw.lstrip().startswith(("- ", "* ", "+ ")):
                raise SharedTemplateError("BULLET_OUTSIDE_HEADING", "Guidance bullets must be under a recognized heading.", number)
            continue
        bullet = _TAG.fullmatch(raw)
        if not bullet:
            raise SharedTemplateError("INVALID_CONTENT", "Template headings contain flat bullets and comments.", number)
        prose = bullet.group(1)
        selectors = {}
        role = "fact"
        matches = list(_SELECTOR.finditer(prose))
        for match in matches:
            axis = match.group(1).casefold()
            if axis not in {"body", "head", "use", "as", "costume", "outerwear", "mode"}:
                raise SharedTemplateError("UNKNOWN_SELECTOR", f"Unknown selector axis {axis!r}.", number)
            if axis in selectors:
                raise SharedTemplateError("DUPLICATE_SELECTOR", f"Selector axis {axis!r} appears more than once.", number)
            values = _values(match.group(2), axis, number)
            if axis == "as":
                if len(values) != 1 or values[0] not in ROLES:
                    raise SharedTemplateError("INVALID_ROLE", f"Unsupported role {match.group(2)!r}.", number)
                role = values[0]
            else:
                selectors[axis] = values
        content = _SELECTOR.sub("", prose).strip()
        if not content:
            raise SharedTemplateError("EMPTY_BULLET", "Template bullets require prose.", number)
        default = HEADINGS[kind][heading]
        destinations = selectors.get("use", (default,) if default else ())
        if any(value not in WORKSPACES for value in destinations):
            raise SharedTemplateError("UNKNOWN_WORKSPACE", "Unknown workspace destination.", number)
        if role == "note" and selectors.keys() - {"as"}:
            raise SharedTemplateError("INVALID_NOTE", "Editorial notes cannot use selection tags.", number)
        if role == "change" and (kind != "character" or heading != "Head"):
            raise SharedTemplateError("INVALID_ROLE", "Change guidance is only valid under Character Head.", number)
        if role == "reference" and (kind != "character" or heading != "Head"):
            raise SharedTemplateError("INVALID_ROLE", "Reference guidance is only valid under Character Head.", number)
        if role == "require" and (kind != "character" or heading != "Guidance"):
            raise SharedTemplateError("INVALID_ROLE", "Require guidance is only valid under Character Guidance.", number)
        if "mode" in selectors and (kind == "character" or any(value not in MODES for value in selectors["mode"])):
            raise SharedTemplateError("INVALID_MODE", "Mode selectors require a supported dressing or outerwear mode.", number)
        if "costume" in selectors and kind != "character":
            raise SharedTemplateError("INVALID_WARDROBE_SELECTOR", "Costume selectors are only valid in Character templates.", number)
        if "outerwear" in selectors and kind != "character":
            raise SharedTemplateError("INVALID_WARDROBE_SELECTOR", "Outerwear selectors are only valid in Character templates.", number)
        if "scene" in destinations and "LIB:REF:" in content:
            raise SharedTemplateError("SCENE_REFERENCE", "Scene guidance cannot bind template image references.", number)
        sections[heading].append(TemplateLine(str(path), number, heading, content, tuple(destinations), role, selectors))

    settings = {key.replace(" ", "_"): value for key, value in fields.items()}
    if "costume_type" in settings and settings["costume_type"]["value"].strip("[]").casefold() != kind:
        raise SharedTemplateError("KIND_MISMATCH", "Costume Type must match the template marker.", settings["costume_type"]["line"])
    return {"kind": kind, "path": str(path), "fields": settings, "sections": sections,
            "heading_lines": section_lines}


def select_shared_lines(template: dict, context: dict, *, include_review: bool = False) -> list[dict]:
    """Select v1 bullets for one explicit workspace and render context."""
    selected = []
    for heading, bullets in template["sections"].items():
        for bullet in bullets:
            selectors = bullet.selectors
            if bullet.role == "note" or (bullet.role == "review") != include_review:
                continue
            workspace = context.get("workspace")
            if bullet.workspaces and workspace not in bullet.workspaces:
                continue
            if not bullet.workspaces and workspace not in WORKSPACES:
                continue
            matched = True
            for axis in ("body", "head", "costume", "outerwear", "mode"):
                allowed = selectors.get(axis)
                if allowed is None:
                    continue
                actual = context.get(axis)
                if actual is None:
                    matched = False
                    break
                normalized = str(actual).upper() if axis in {"body", "head"} else str(actual).casefold()
                positives = {item for item in allowed if not item.startswith("!")}
                negatives = {item[1:] for item in allowed if item.startswith("!")}
                accepted = positives or set(context.get(f"known_{axis}", VIEW_ORDER if axis in {"body", "head"} else ()))
                if normalized not in accepted or normalized in negatives:
                    matched = False
                    break
            if matched:
                selected.append({"path": bullet.path, "line": bullet.line, "heading": heading,
                                 "text": bullet.prose, "workspace": workspace,
                                 "role": bullet.role})
    return selected
