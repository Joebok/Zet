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
DESTINATIONS = {
    ("character", "Body"): {"body-reference", "assembly", "dressing", "outerwear", "expression", "pose", "scene"},
    ("character", "Head"): {"head-edit", "assembly", "dressing", "outerwear", "expression", "pose", "scene"},
    ("character", "Expression"): {"head-edit", "expression", "pose", "scene"},
    ("character", "Guidance"): WORKSPACES,
    ("costume", "Garments"): {"dressing", "scene"},
    ("costume", "Equipment"): {"dressing", "scene"},
    ("outerwear", "Garments"): {"outerwear", "scene"},
    ("outerwear", "Equipment"): {"outerwear", "scene"},
    ("outerwear", "Layer Fit"): {"outerwear", "scene"},
}
_MARKER = re.compile(r"^\s*<!--\s*ZET:TEMPLATE\s+(\d+)\s+(character|costume|outerwear)\s*-->\s*$", re.I)
_TAG = re.compile(r"^\s*[-*+]\s+(.*)$")
_SELECTOR = re.compile(r"\[([a-z][a-z-]*):([^]]*)\]", re.I)
_FIELD = re.compile(r"^\s*([^:#]+?)\s*:\s*(.*?)\s*$")
_FIELD_ALIASES = {
    "character name": ("character_name", "text"),
    "phase": ("phase", "text"),
    "character phase": ("phase", "text"),
    "species": ("species", "text"),
    "character species": ("species", "text"),
    "presentation": ("presentation", "text"),
    "character gender": ("presentation", "text"),
    "gender presentation": ("presentation", "text"),
    "gender": ("presentation", "text"),
    "canonical art style": ("canonical_art_style", "text"),
    "height": ("height", "text"),
    "weight": ("weight", "text"),
    "dimensions": ("dimensions", "text"),
    "fitment": ("fitment", "fitment"),
    "body reference fitment": ("fitment", "fitment"),
    "body reference fitment override": ("fitment", "fitment"),
    "hair crop": ("head_edit_hair_crop", "boolean"),
    "head hair crop": ("head_edit_hair_crop", "boolean"),
    "long hair crop": ("head_edit_hair_crop", "boolean"),
    "standing barefoot height": ("standing_barefoot_height", "text"),
    "eye height": ("eye_height", "text"),
    "shoulder width": ("shoulder_width", "text"),
    "body depth": ("body_depth", "text"),
    "costume name": ("costume_name", "text"),
    "costume type": ("costume_type", "enum"),
    "costume role": ("costume_role", "text"),
    "footwear": ("footwear", "text"),
    "footwear contact": ("footwear_contact", "text"),
    "footwear contact rule": ("footwear_contact", "text"),
    "footwear grounding": ("footwear_grounding", "text"),
    "footwear grounding rule": ("footwear_grounding", "text"),
    "contact": ("contact", "text"),
}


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
    source_text: str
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
    title = ""
    sections = {}
    section_lines = {}
    heading = ""
    for number, raw in enumerate(lines, 1):
        if number == marker_line or not raw.strip() or raw.lstrip().startswith("<!--"):
            continue
        matched_heading = re.fullmatch(r"\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*", raw)
        if matched_heading:
            if not heading and len(matched_heading.group(1)) == 1:
                title = matched_heading.group(2).strip()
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
        if heading == "Inventory Identity":
            if _SELECTOR.search(prose):
                raise SharedTemplateError("INVALID_INVENTORY_IDENTITY", "Inventory Identity prose does not use routing or selector tags.", number)
            sections[heading].append(TemplateLine(str(path), number, heading, prose, raw, (), "inventory", {}))
            continue
        selectors = {}
        role = "fact"
        matches = list(_SELECTOR.finditer(prose))
        for match in matches:
            axis = match.group(1).casefold()
            if axis not in {"body", "head", "use", "as", "costume", "outerwear", "mode", "slot"}:
                raise SharedTemplateError("UNKNOWN_SELECTOR", f"Unknown selector axis {axis!r}.", number)
            if axis in selectors:
                raise SharedTemplateError("DUPLICATE_SELECTOR", f"Selector axis {axis!r} appears more than once.", number)
            values = _values(match.group(2), axis, number)
            if axis == "as":
                if len(values) != 1 or values[0] not in ROLES:
                    raise SharedTemplateError("INVALID_ROLE", f"Unsupported role {match.group(2)!r}.", number)
                role = values[0]
            elif axis == "slot":
                if len(values) != 1 or not re.fullmatch(r"expression/[a-z][a-z0-9_]*", values[0]):
                    raise SharedTemplateError("INVALID_SLOT", "Expression slots use expression/IDENTITY_NAME.", number)
                selectors[axis] = values
            else:
                selectors[axis] = values
        content = _SELECTOR.sub("", prose).strip()
        if not content:
            raise SharedTemplateError("EMPTY_BULLET", "Template bullets require prose.", number)
        default = HEADINGS[kind][heading]
        destinations = selectors.get("use", (default,) if default else ())
        if any(value not in WORKSPACES for value in destinations):
            raise SharedTemplateError("UNKNOWN_WORKSPACE", "Unknown workspace destination.", number)
        allowed_destinations = DESTINATIONS[(kind, heading)]
        if any(value not in allowed_destinations for value in destinations):
            raise SharedTemplateError("INVALID_WORKSPACE", f"{kind.title()} {heading} cannot target that workspace.", number)
        if role == "note" and selectors.keys() - {"as"}:
            raise SharedTemplateError("INVALID_NOTE", "Editorial notes cannot use selection tags.", number)
        if role == "change" and (kind != "character" or heading != "Head"):
            raise SharedTemplateError("INVALID_ROLE", "Change guidance is only valid under Character Head.", number)
        if role == "reference" and (kind != "character" or heading != "Head"):
            raise SharedTemplateError("INVALID_ROLE", "Reference guidance is only valid under Character Head.", number)
        if role == "change" and selectors.get("use", destinations) != ("head-edit",):
            raise SharedTemplateError("INVALID_ROLE", "Change guidance must target Head Edit only.", number)
        if role == "change" and selectors.get("head") != ("FRONT",):
            raise SharedTemplateError("INVALID_ROLE", "Change guidance requires an explicit FRONT head view.", number)
        if role == "reference" and any(value not in {"head-edit"} for value in destinations):
            raise SharedTemplateError("INVALID_ROLE", "Reference guidance must target Head Edit only.", number)
        if "slot" in selectors and (kind != "character" or role != "preserve"
                                      or "expression" not in destinations):
            raise SharedTemplateError("INVALID_SLOT", "Expression slots require Character preserve guidance routed to Expression.", number)
        if role == "require" and (kind != "character" or heading != "Guidance"):
            raise SharedTemplateError("INVALID_ROLE", "Require guidance is only valid under Character Guidance.", number)
        if "mode" in selectors and (kind == "character" or any(value not in MODES for value in selectors["mode"])):
            raise SharedTemplateError("INVALID_MODE", "Mode selectors require a supported dressing or outerwear mode.", number)
        if "mode" in selectors and any(value not in {"dressing" if kind == "costume" else "outerwear"} for value in destinations):
            raise SharedTemplateError("INVALID_MODE", "Mode selectors must target their wardrobe workspace.", number)
        if role == "require" and any(value != "assembly" for value in destinations):
            raise SharedTemplateError("INVALID_ROLE", "Require guidance must target Assembly.", number)
        if "costume" in selectors and kind != "character":
            raise SharedTemplateError("INVALID_WARDROBE_SELECTOR", "Costume selectors are only valid in Character templates.", number)
        if "outerwear" in selectors and kind != "character":
            raise SharedTemplateError("INVALID_WARDROBE_SELECTOR", "Outerwear selectors are only valid in Character templates.", number)
        if "scene" in destinations and "LIB:REF:" in content:
            raise SharedTemplateError("SCENE_REFERENCE", "Scene guidance cannot bind template image references.", number)
        sections[heading].append(TemplateLine(str(path), number, heading, content, raw, tuple(destinations), role, selectors))

    settings = {key.replace(" ", "_"): value for key, value in fields.items()}
    typed_settings = {}
    for key, record in fields.items():
        setting_name, value_type = _FIELD_ALIASES.get(key, (key.replace(" ", "_"), "text"))
        if setting_name in typed_settings:
            raise SharedTemplateError("DUPLICATE_FIELD", f"Metadata aliases map to duplicate setting {setting_name!r}.", record["line"])
        value = record["value"]
        if value_type == "fitment":
            normalized = value.strip().strip("[]").strip()
            value = {"state": "none", "text": ""} if normalized.casefold() == "none" else {
                "state": "text" if normalized else "unset", "text": normalized,
            }
        elif value_type == "boolean":
            normalized = value.strip().strip("[]").strip().casefold()
            if normalized not in {"yes", "no"}:
                raise SharedTemplateError("INVALID_SETTING", f"{key} must be yes or no.", record["line"])
            value = normalized == "yes"
        elif value_type == "enum":
            value = value.strip().strip("[]").strip().casefold()
        typed_settings[setting_name] = {"value": value, "type": value_type, "line": record["line"]}
    if "costume_type" in settings and settings["costume_type"]["value"].strip("[]").casefold() != kind:
        raise SharedTemplateError("KIND_MISMATCH", "Costume Type must match the template marker.", settings["costume_type"]["line"])
    return {"kind": kind, "path": str(path), "title": title, "fields": settings,
            "typed_settings": typed_settings, "sections": sections,
            "heading_lines": section_lines}


def explain_shared_lines(template: dict, context: dict, *, include_review: bool = False) -> list[dict]:
    """Return source-ordered inclusion decisions for one workspace context."""
    decisions = []
    for heading, bullets in template["sections"].items():
        for bullet in bullets:
            selectors = bullet.selectors
            workspace = context.get("workspace")
            reason = "matched"
            if bullet.role in {"note", "inventory"}:
                reason = f"{bullet.role} material is not routed to generation or review"
            elif (bullet.role == "review") != include_review:
                reason = "review-only role" if bullet.role == "review" else "generation role"
            elif not bullet.workspaces:
                reason = "no workspace destination"
            elif workspace not in bullet.workspaces:
                reason = "workspace does not match"
            else:
                for axis in ("body", "head", "costume", "outerwear", "mode"):
                    allowed = selectors.get(axis)
                    if allowed is None:
                        continue
                    if axis not in context:
                        reason = f"{axis} context is unavailable"
                        break
                    actual = context[axis]
                    normalized = ("@none" if actual is None and axis in {"costume", "outerwear"}
                                  else str(actual).upper() if axis in {"body", "head"}
                                  else str(actual).casefold())
                    positives = {item for item in allowed if not item.startswith("!")}
                    negatives = {item[1:] for item in allowed if item.startswith("!")}
                    accepted = positives or set(context.get(f"known_{axis}", VIEW_ORDER if axis in {"body", "head"} else ()))
                    if normalized not in accepted:
                        reason = f"{axis} value is not included"
                        break
                    if normalized in negatives:
                        reason = f"{axis} value is excluded"
                        break
            decisions.append({"path": bullet.path, "line": bullet.line, "heading": heading,
                              "text": bullet.prose, "workspace": workspace,
                              "source_text": bullet.source_text, "selectors": bullet.selectors,
                              "role": bullet.role, "included": reason == "matched", "reason": reason})
    return decisions


def select_shared_lines(template: dict, context: dict, *, include_review: bool = False) -> list[dict]:
    """Select v1 bullets for one explicit workspace and render context."""
    return [item for item in explain_shared_lines(template, context, include_review=include_review)
            if item["included"]]


def rename_wardrobe_selector_keys(text: str, axis: str, old_key: str, new_key: str) -> str:
    """Rename exact Character wardrobe selector values while preserving other source text."""
    axis = str(axis or "").casefold()
    old_key = str(old_key or "").strip()
    new_key = str(new_key or "").strip()
    if axis not in {"costume", "outerwear"} or not old_key or not new_key:
        raise SharedTemplateError("INVALID_WARDROBE_RENAME", "A Character wardrobe axis and both keys are required.")
    if any(char in new_key for char in ",[]"):
        raise SharedTemplateError("INVALID_WARDROBE_RENAME", "A wardrobe selector key cannot contain commas or brackets.")
    template = read_shared_template("Character.md", text, "character")
    affected_lines = set()
    for bullets in template["sections"].values():
        for bullet in bullets:
            values = bullet.selectors.get(axis, ())
            if any(value.lstrip("!").casefold() == old_key.casefold() for value in values):
                affected_lines.add(bullet.line)
    if not affected_lines:
        return text
    lines = text.splitlines(keepends=True)
    for line_number in affected_lines:
        line = lines[line_number - 1]

        def replace_selector(match: re.Match) -> str:
            if match.group(1).casefold() != axis:
                return match.group(0)
            replaced = []
            for raw_value in match.group(2).split(","):
                leading = re.match(r"\s*", raw_value).group(0)
                trailing = re.search(r"\s*$", raw_value).group(0)
                value = raw_value[len(leading):len(raw_value) - len(trailing) if trailing else None]
                exclusion = value.startswith("!")
                key = value[1:] if exclusion else value
                if key.casefold() == old_key.casefold():
                    value = ("!" if exclusion else "") + new_key
                replaced.append(leading + value + trailing)
            return f"[{match.group(1)}:{','.join(replaced)}]"

        lines[line_number - 1] = _SELECTOR.sub(replace_selector, line)
    return "".join(lines)
