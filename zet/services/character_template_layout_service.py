"""Physical template groups with stable logical roles for existing consumers."""
from __future__ import annotations

import re


GROUPS = {
    "BODY_DESCRIPTION": (("General", "BODY_DESCRIPTION_FACTS"), ("View notes", "BODY_DESCRIPTION_VIEW_OVERRIDES"), ("Avoid", "BODY_DESCRIPTION_VIEW_SUPPRESSION")),
    "COSTUME_DESCRIPTION": (("General", "COSTUME_DESCRIPTION_FACTS"), ("View notes", "COSTUME_DESCRIPTION_VIEW_OVERRIDES"), ("Avoid", "COSTUME_DESCRIPTION_VIEW_SUPPRESSION")),
    "EQUIPMENT_JEWELRY_PROPS": (("General", "EQUIPMENT_JEWELRY_PROPS_FACTS"), ("View notes", "EQUIPMENT_JEWELRY_PROPS_VIEW_OVERRIDES")),
    "CHARACTER_ASSEMBLY_INSTRUCTIONS": (("Requirements", "CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS"), ("General", "CHARACTER_ASSEMBLY_GENERAL_INSTRUCTIONS"), ("View notes", "CHARACTER_ASSEMBLY_VIEW_INSTRUCTIONS")),
}

HEAD_EDIT_DESCRIPTION_KEYS = ("HEAD_EDIT_DESCRIPTION", "HEAD_EDIT_FRONT_DESCRIPTION", "HEAD_EDIT_VIEW_OVERRIDES")

HEAD_EDIT_LONG_HAIR_CROP = "HEAD_EDIT_LONG_HAIR_CROP"
LONG_HAIR_CROP_INSTRUCTION = "Long hair continues past the shoulders."
LONG_HAIR_CROP_AUTHORING = (
    "HEAD_EDIT_LONG_HAIR_CROP is a character setting with one plain line, yes, "
    "or an empty section to turn it off. A missing section defaults to off. Set it to yes when hair continues below the shoulders. "
    "Use no bullets, view tags or endpoint prose in this field. Preserve the visible hairstyle "
    "in Head and author the final endpoint, shape and placement in Assembly Requirements. "
    "For a Character.md missing this section, add it immediately after the HEAD_EDIT_PRESERVE end marker "
    "under the heading 'Crop Hair That Continues Past the Shoulders'."
)
_HAIR_CROP_BLOCK = re.compile(
    rf"(<!--[ \t]*ZET:BEGIN[ \t]+{HEAD_EDIT_LONG_HAIR_CROP}[ \t]*-->)(.*?)(<!--[ \t]*ZET:END[ \t]+{HEAD_EDIT_LONG_HAIR_CROP}[ \t]*-->)",
    re.S,
)
_HAIR_CROP_ANCHOR = re.compile(r"<!--[ \t]*ZET:END[ \t]+HEAD_EDIT_PRESERVE[ \t]*-->")
_HAIR_CROP_HEADING = "\n\n## Crop Hair That Continues Past the Shoulders\n\n"



def normalize_head_edit_long_hair_crop(value):
    text = str(value or "").strip().casefold()
    if text not in {"", "yes"}:
        raise ValueError("Enter yes to crop hair that continues past the shoulders, or leave the field empty.")
    return text


def head_edit_long_hair_crop_span(text):
    """Locate the scalar block or its insertion anchor on older Character templates."""
    return _HAIR_CROP_BLOCK.search(text) or _HAIR_CROP_ANCHOR.search(text)


def head_edit_long_hair_crop_replacement(before, value):
    value = normalize_head_edit_long_hair_crop(value)
    body = f"\n{value}\n" if value else "\n"
    existing = _HAIR_CROP_BLOCK.fullmatch(before)
    if existing:
        return existing[1] + body + existing[3]
    if not _HAIR_CROP_ANCHOR.fullmatch(before):
        raise ValueError("The Head template is missing the crop section and its preservation anchor.")
    section = HEAD_EDIT_LONG_HAIR_CROP
    return before + _HAIR_CROP_HEADING + f"<!-- ZET:BEGIN {section} -->{body}<!-- ZET:END {section} -->"


def set_head_edit_long_hair_crop(text, value):
    span = head_edit_long_hair_crop_span(text)
    if span is None:
        raise ValueError("The Head template is missing the crop section and its preservation anchor.")
    return text[:span.start()] + head_edit_long_hair_crop_replacement(span[0], value) + text[span.end():]


def validate_head_hair_crop_revision(before, after):
    """Validate the scalar and peel off a canonical addition for structural checks."""
    match = _HAIR_CROP_BLOCK.search(after)
    if match is None:
        return after
    value = normalize_head_edit_long_hair_crop(match[2])
    if _HAIR_CROP_BLOCK.search(before):
        return after
    anchor = _HAIR_CROP_ANCHOR.search(after)
    if anchor and after[anchor.start():match.end()] == head_edit_long_hair_crop_replacement(anchor[0], value):
        return after[:anchor.end()] + after[match.end():]
    raise ValueError("Add the crop section immediately after the Head preservation section using the template help format.")


def captured_head_hair_requirement(prompt, view):
    if LONG_HAIR_CROP_INSTRUCTION in prompt:
        return (
            "Check that the full head and only the shoulder tops are visible and share the requested view. "
            "Visible long hair should continue through the bottom crop without a finished hem. "
            "Allow hair naturally hidden behind the shoulders. Preserve natural ear occlusion."
        )
    endpoint = captured_head_hair_endpoint(prompt)
    return f"Hair endpoint: {endpoint}. {head_hair_review_guidance(view)}" if endpoint else ""


def head_hair_review_guidance(view):
    evidence = (
        "Allow natural occlusion behind the shoulders."
        if view.startswith("FRONT") else
        "Prefer enough oriented shoulder or back context to verify the endpoint."
    )
    return (
        f"{evidence} Describe visible landmark evidence and report the endpoint as matching, "
        "short, long, or unverifiable. Preserve natural ear occlusion."
    )


def captured_head_hair_endpoint(prompt):
    match = re.search(r"Authored hair endpoint: (shoulder blades|mid-back)\.", prompt)
    return match[1] if match else ""


def head_edit_description_sections(sections, sources):
    """Expose one logical description while retaining every physical legacy span."""
    description = [name for name in HEAD_EDIT_DESCRIPTION_KEYS if sections.get(name, "").strip()]
    if len(description) > 1 and sections.get("HEAD_EDIT_DESCRIPTION", "").strip():
        raise ValueError("Canonical and legacy Head Edit description sections conflict.")
    if not description:
        return "", {}
    fragments = [{"text": sections[name], **sources.get(name, {"section_name": name})}
                 for name in HEAD_EDIT_DESCRIPTION_KEYS if sections.get(name, "").strip()]
    return "\n\n".join(item["text"] for item in fragments), {
        "source_kind": "character_template_section",
        "source_path": next((item.get("source_path") for item in fragments if item.get("source_path")), ""),
        "source_label": "Head Edit description sections",
        "section_name": "HEAD_EDIT_DESCRIPTION",
        "editable": True,
        "source_fragments": fragments,
    }


def migrate_head_edit_description(text: str) -> str:
    """Rename and merge legacy Head Edit sections while retaining authored text."""
    from Scripts.Compile_Character_Template import parse_template_sections_with_sources
    sections, sources = parse_template_sections_with_sources(text, "Character.md")
    canonical = sections.get("HEAD_EDIT_DESCRIPTION", "")
    has_canonical = "HEAD_EDIT_DESCRIPTION" in sections
    legacy_description = sections.get("HEAD_EDIT_FRONT_DESCRIPTION", "")
    overrides = sections.get("HEAD_EDIT_VIEW_OVERRIDES", "")
    has_front = "HEAD_EDIT_FRONT_DESCRIPTION" in sections
    has_overrides = "HEAD_EDIT_VIEW_OVERRIDES" in sections
    renamed_override = False
    if not has_front and not has_overrides:
        return text
    if canonical.strip() and (legacy_description.strip() or overrides.strip()):
        raise ValueError("Canonical and legacy Head Edit description sections conflict.")
    legacy = "\n".join((legacy_description, overrides))
    if re.search(r"ZET:(?:VIEW_DEFAULT|CANON_ONLY)\b", legacy):
        raise ValueError("Head description default or canonical-only scope requires manual migration review.")
    merged = "\n\n".join(value.strip() for value in (legacy_description, overrides) if value.strip())
    def wrapped_description(value):
        return f"<!-- ZET:BEGIN HEAD_EDIT_DESCRIPTION -->\n{value}\n<!-- ZET:END HEAD_EDIT_DESCRIPTION -->"

    description_pattern = re.compile(
        r"<!--\s*ZET:BEGIN HEAD_EDIT_FRONT_DESCRIPTION\s*-->(.*?)<!--\s*ZET:END HEAD_EDIT_FRONT_DESCRIPTION\s*-->",
        re.S,
    )
    match = description_pattern.search(text)
    if match and not has_canonical:
        replacement = wrapped_description(merged)
        text = text[:match.start()] + replacement + text[match.end():]
        text = re.sub(r"(?m)^## Front Description\s*$", "## Description", text, count=1)
    elif match and has_canonical:
        if canonical.strip():
            text = text[:match.start()] + text[match.end():]
        else:
            canonical_pattern = re.compile(
                r"<!--\s*ZET:BEGIN HEAD_EDIT_DESCRIPTION\s*-->(.*?)<!--\s*ZET:END HEAD_EDIT_DESCRIPTION\s*-->", re.S)
            canonical_match = canonical_pattern.search(text)
            if not canonical_match:
                raise ValueError("Canonical Head Edit description markers cannot be located safely.")
            text = text[:canonical_match.start()] + wrapped_description(merged) + text[canonical_match.end():]
            match = re.search(r"<!--\s*ZET:BEGIN HEAD_EDIT_FRONT_DESCRIPTION\s*-->.*?<!--\s*ZET:END HEAD_EDIT_FRONT_DESCRIPTION\s*-->", text, re.S)
            if match:
                text = text[:match.start()] + text[match.end():]
        text = re.sub(r"(?m)^## Front Description\s*\n", "", text, count=1)
    elif not has_canonical and has_overrides:
        override_pattern = re.compile(
            r"<!--\s*ZET:BEGIN HEAD_EDIT_VIEW_OVERRIDES\s*-->(.*?)<!--\s*ZET:END HEAD_EDIT_VIEW_OVERRIDES\s*-->", re.S)
        override_match = override_pattern.search(text)
        if not override_match:
            raise ValueError("Legacy Head Edit view notes have no source marker span.")
        replacement = wrapped_description(merged)
        text = text[:override_match.start()] + replacement + text[override_match.end():]
        text = re.sub(r"(?m)^## View Overrides\s*$", "## Description", text, count=1)
        renamed_override = True
    elif has_canonical and not canonical.strip() and has_overrides:
        canonical_pattern = re.compile(
            r"<!--\s*ZET:BEGIN HEAD_EDIT_DESCRIPTION\s*-->(.*?)<!--\s*ZET:END HEAD_EDIT_DESCRIPTION\s*-->", re.S)
        canonical_match = canonical_pattern.search(text)
        if not canonical_match:
            raise ValueError("Canonical Head Edit description markers cannot be located safely.")
        text = text[:canonical_match.start()] + wrapped_description(merged) + text[canonical_match.end():]
    elif has_front:
        raise ValueError("Legacy Head Edit description markers cannot be located safely.")
    if has_overrides and not renamed_override:
        view_pattern = re.compile(
            r"(?m)^## View Overrides\s*\n\s*<!--\s*ZET:BEGIN HEAD_EDIT_VIEW_OVERRIDES\s*-->.*?<!--\s*ZET:END HEAD_EDIT_VIEW_OVERRIDES\s*-->\s*",
            re.S,
        )
        text, removed = view_pattern.subn("", text, count=1)
        if not removed:
            raise ValueError("Could not locate the Head Edit view-override heading safely.")
    updated, updated_sources = parse_template_sections_with_sources(text, "Character.md")
    affected = set(HEAD_EDIT_DESCRIPTION_KEYS)
    if ({key: value for key, value in sections.items() if key not in affected}
            != {key: value for key, value in updated.items() if key not in affected}):
        raise ValueError("Head Edit migration changed an unrelated template section.")
    from zet.services.view_conditioning_service import VIEW_ORDER, ViewContext, condition_section
    normalize = lambda value: re.sub(r"\n{3,}", "\n\n", value.replace("\r\n", "\n")).strip()
    for view in VIEW_ORDER:
        old = []
        for key in ("HEAD_EDIT_FRONT_DESCRIPTION", "HEAD_EDIT_VIEW_OVERRIDES"):
            value, _, _ = condition_section(sections.get(key, ""), key, sources.get(key, {}), ViewContext(head_view=view))
            if value.strip():
                old.append(value.strip())
        current, _, _ = condition_section(updated.get("HEAD_EDIT_DESCRIPTION", ""), "HEAD_EDIT_DESCRIPTION",
                                          updated_sources.get("HEAD_EDIT_DESCRIPTION", {}), ViewContext(head_view=view))
        if normalize("\n\n".join(old)) != normalize(current):
            raise ValueError(f"Head description applicability changed for {view}.")
    return text
GUIDE = """## Editing this template

Keep section boundary comments and role subheadings unchanged. Inside a grouped
section, General contains stable facts, View notes contains visibility or overlap
details, and Avoid contains prohibitions. Each role has independent view defaults.
Write one visual fact or instruction per bullet. Untagged bullets use that role's
default; a leading tag such as [f], [rearish], or [all] limits or restores views.
Use head/body domains for the intended orientation, and anatomical-left/right for
side-dependent facts. Preserve spatial annotations, image references, and costume
render-mode annotations. Leave unsupported details empty. Camera, alignment, pose,
and reference-binding rules come from shared configuration and compiler services.
See the full Character Template Instructions and Costume Template Instructions in
Shared_Library/Characters/_Shared for tag groups, domains, spatial syntax and modes.

"""


def authoring_contract(kind: str, provider: str) -> str:
    """AI source-authoring rules, shared by providers and derived from the parser layout."""
    if kind not in {"facts", "sections", "structured", "edits", "lines", "review"}:
        raise ValueError(f"Unknown template response contract: {kind}")
    if provider not in {"codex", "ollama"}:
        raise ValueError(f"Unknown template authoring provider: {provider}")
    common = (
        "Zet template authoring contract (application rules):\n"
        "Follow the task's requested response schema or plain-text format exactly. "
        "Return only that payload, without a preamble or Markdown fences. "
        "Use supplied evidence and operator direction; do not invent hidden design facts. "
    )
    if kind == "facts":
        common += (
            "This call supplies observations/facts only. Zet places them into the template. "
            "Do not embed a complete template, template metadata lines, section markers, role headings, "
            "inline view tags, resource declarations or compiler instructions in observation prose. "
            "Separate visibility/evidence metadata requested by the task remains valid. If the task requests a separate long-hair crop decision line, keep it out of the observation prose. "
            "Keep one supported fact per requested item/line and respect the named subject boundary.\n"
        )
    else:
        mapping = "\n".join(
            f"{group}: " + "; ".join(f"{label} = {logical}" for label, logical in roles)
            for group, roles in GROUPS.items()
        )
        common += (
            "For supplied Character.md and Costume_*.md sources, preserve the existing physical "
            "boundary comments and exact level-three role headings, including their order. "
            "The logical section IDs below identify role bodies, not additional physical markers "
            "to insert into grouped files. Keep older supplied layouts intact; Zet owns conversion.\n"
            + mapping + "\n"
            "General holds stable facts, View notes holds visibility/overlap refinements, and Avoid "
            "holds prohibitions; Assembly Requirements keeps its separate join requirements. "
            "Defaults and body/head domains are independent in each role. Preserve effective view, "
            "mode, spatial and canonical-only scopes; do not move text between roles to broaden it. "
            "Use level-four headings for additional content headings. Preserve Head Edit's separate "
            "description, preserve, phase-change, reference, expression and review responsibilities. "
            "Preserve metadata, placeholders, resource tokens, ordered image meanings and unrelated "
            "source text. Camera, pose, alignment and reference binding remain compiler-owned. "
            "The editing guide and role headings are authoring controls, not render instructions. "
            "Other supplied task/configuration sources keep their own structure.\n"
            + LONG_HAIR_CROP_AUTHORING + "\n"
        )
        if kind == "sections":
            common += "Return only requested metadata values or logical section bodies in the interview fields; omit outer markers and role headings from section bodies.\n"
        elif kind == "lines":
            common += "Edit only listed line IDs in their listed logical sections; never return a whole role or file. For complete-line fields retain bullet prefixes and view annotations. For prose-only fields omit prefixes/control annotations and use the task's view/mode fields; Zet rebuilds those controls.\n"
        elif kind == "review":
            common += "Return the requested findings/observations only. Do not rewrite a template or treat a recommendation as an accepted edit. No findings is valid.\n"
        else:
            common += "Honor each response field: before spans must match supplied source literally; after fields contain only replacement spans; fact/section fields contain bodies only; a field explicitly requesting complete Markdown must contain the complete source with its structure preserved. When no change is justified, return unchanged text or empty findings as the schema permits.\n"
    if provider == "codex":
        common += "Codex: propose changes only in the response payload. Do not edit workspace files, execute commands, migrate sources or publish changes. Use the provided source/evidence; Zet validates and applies accepted proposals."
    else:
        common += "Ollama: copy structural tokens and exact before spans literally. Keep output within the requested fields/items; do not add a separate explanation, tool calls or an invented file path."
    return common


def logical_sections(sections, sources):
    """Expose roles with physical line provenance, without emitting role headings."""
    from Scripts.Compile_Character_Template import TemplateCompileError
    result, mapped = {}, {}
    for name, body in sections.items():
        source = sources[name]
        if name not in GROUPS:
            if name in result:
                raise TemplateCompileError("DUPLICATE_SECTION", f"Duplicate logical section: {name}")
            result[name], mapped[name] = body, source
            continue
        roles = dict(GROUPS[name])
        headings = list(re.finditer(r"(?m)^### ([^\n]+?)\s*$", body))
        if [m[1].strip() for m in headings] != list(roles) or body[:headings[0].start()].strip():
            raise TemplateCompileError("INVALID_TEMPLATE_ROLES", f"{name} requires role subheadings in order: {', '.join(roles)}", section=name, line=source["start_line"])
        for i, heading in enumerate(headings):
            key = roles[heading[1].strip()]
            if key in sections or key in result:
                raise TemplateCompileError("DUPLICATE_SECTION", f"Duplicate logical section: {key}", section=key)
            end = headings[i + 1].start() if i + 1 < len(headings) else len(body)
            raw = body[heading.end():end]
            leading = len(raw) - len(raw.lstrip("\n"))
            value = raw.strip("\n")
            start = source["start_line"] + body.count("\n", 0, heading.end()) + leading
            result[key] = value
            mapped[key] = dict(source, section_name=key, physical_section=name,
                               role=heading[1].strip(), start_line=start,
                               end_line=start + len(value.splitlines()))
    return result, mapped


def replace_roles(text, updates):
    """Replace logical role bodies using actual physical spans."""
    from Scripts.Compile_Character_Template import parse_template_sections_with_sources
    sections, sources = parse_template_sections_with_sources(text, "template.md")
    lines = text.splitlines(keepends=True)
    replacements = []
    for name, value in updates.items():
        if name not in sections:
            raise ValueError(f"Missing template role: {name}")
        if re.search(r"<!--\s*ZET:(?:BEGIN|END)\b", value):
            raise ValueError("Role text cannot contain section boundary markers.")
        source = sources[name]
        if source.get("physical_section"):
            if re.search(r"(?m)^### ", value):
                raise ValueError("Role text cannot contain level-three headings; use level four for content headings.")
        start = sum(map(len, lines[:source["start_line"] - 1]))
        end = start + sum(map(len, lines[source["start_line"] - 1:source["start_line"] - 1 + len(sections[name].splitlines())]))
        replacements.append((start, end, value.strip("\n") + "\n"))
    for start, end, value in sorted(replacements, reverse=True):
        text = text[:start] + value + text[end:]
    return text


def consolidate(text, *, guide=True):
    """Losslessly group existing marked roles; unknown interstitial prose blocks conversion."""
    from Scripts.Compile_Character_Template import MARKER_RE, parse_template_sections_with_sources
    parse_template_sections_with_sources(text, "template.md")
    for group, roles in GROUPS.items():
        markers = list(MARKER_RE.finditer(text))
        spans = {a[2]: (a, b) for a, b in zip(markers[::2], markers[1::2])}
        if group in spans:
            continue
        present = [(label, key, spans[key]) for label, key in roles if key in spans]
        if not present:
            continue
        ordered = sorted(present, key=lambda item: item[2][0].start())
        first, last = ordered[0][2][0], ordered[-1][2][1]
        for (_, _, (_, before)), (_, _, (after, _)) in zip(ordered, ordered[1:]):
            between = text[before.end():after.start()]
            if any(line.strip() and not line.lstrip().startswith("#") and line.strip() != "---" for line in between.splitlines()):
                raise ValueError(f"Unmarked notes between {group} roles need review.")
        if any(a.start() > first.start() and a.start() < last.start() and a[2] not in {key for _, key in roles} for a in markers if a[1] == "BEGIN"):
            raise ValueError(f"Interleaved sections in {group} need review.")
        parts = []
        for label, key in roles:
            body = text[spans[key][0].end():spans[key][1].start()].strip("\n") if key in spans else ""
            parts.append(f"### {label}\n\n{body}\n")
        block = f"<!-- ZET:BEGIN {group} -->\n\n" + "\n".join(parts) + f"\n<!-- ZET:END {group} -->"
        prefix = text[:first.start()]
        prefix = re.sub(r"(?m)^## [^\n]*\n\s*\Z", "", prefix)
        text = prefix + block + text[last.end():]
    # Present active Head and Assembly authoring before supporting identity material.
    moved = []
    for title in (r"Head-Image Edit[^\n]*", r"Character Assembly"):
        match = re.search(rf"(?ms)^# {title}\n.*?(?=^# |\Z)", text)
        if match:
            moved.append(match[0].rstrip() + "\n\n")
            text = text[:match.start()] + text[match.end():]
    if moved:
        anchor = re.search(r"(?m)^# (?:Expression|Identity Preservation)\b", text)
        position = anchor.start() if anchor else len(text)
        text = text[:position] + "".join(moved) + text[position:]
    if guide and "## Editing this template\n" not in text:
        # The guide lives outside all executable sections and contains no reserved marker literals.
        position = text.find("\n# ", text.find("\n") + 1)
        if position < 0:
            position = len(text)
        text = text[:position] + "\n\n" + GUIDE + text[position:]
    parse_template_sections_with_sources(text, "template.md")
    return text.rstrip() + "\n"
