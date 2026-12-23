"""Plain costume facts and their mapping to the existing template."""

import json
import re


def section_schema(section):
    return {"type": "object", "properties": {"facts": {"type": "array",
            "maxItems": 3 if section == "overview" else 12,
            "items": {"type": "string", "maxLength": 240}}},
            "required": ["facts"], "additionalProperties": False}


def normalize_ai_facts(facts, section):
    if not isinstance(facts, list) or any(not isinstance(line, str) for line in facts):
        raise ValueError("The interview did not return costume bullets.")
    limit = section_schema(section)["properties"]["facts"]["maxItems"]
    if len(facts) > limit or any(
            len(line) > 240 or len(line.splitlines()) > 1 for line in facts):
        raise ValueError(f"Return at most {limit} short costume facts, each on one line with at most 240 characters.")
    return normalize_lines("\n".join(facts), section)


SECTIONS = {
    "outerwear": ("Outerwear", "Describe only added outer garments and reusable fitting instructions: layering, openings, closures, drape, and permitted adjustments. Preserve an unspecified underlying outfit and footwear."),
    "overview": ("Costume at a glance", "Start with one sentence on silhouette, main layers and dominant colors. Follow with at most two signature garment traits."),
    "upper": ("Upper body and waist", "Describe neckline, sleeves, layer order, fit, waist, closures, materials and trim."),
    "lower": ("Lower body and footwear", "Describe lower garment shape, length, drape, legwear and footwear. Label the footwear bullet Footwear: and use Footwear Contact: only for unusual ground contact."),
    "equipment": ("Equipment, jewelry, and props", "Describe one item per bullet, with attachment point, scale, material and anatomical side when supported. Begin each bullet with Jewelry:, Equipment:, Containers:, Primary weapon/tool:, or Secondary weapon/tool:."),
}


def review_targets(session):
    """Describe editable inputs and their generated fields to the reviewer."""
    enabled = {key: entry for key, entry in session.get("sections", {}).items()
               if key in SECTIONS and entry.get("status") != "SKIPPED"}
    context = "\n".join(f"{key} ({SECTIONS[key][0]}): {entry['text']}" for key, entry in enabled.items())
    return enabled, (
        "\nReturn section_refinements with plain revision instructions for these enabled interview keys. "
        "Address every affected input separately, with direction tailored to that input. "
        "Do not prefix instructions with Suggested refinement. Use empty arrays when no change is needed. "
        "Overview supplies Scene Costume Identity, Scene Costume Anchors and Costume Identity Rules. "
        "Outerwear supplies the reusable added garments and fitting instructions. "
        "Overview, upper and lower combine into general garment facts. The lower Footwear bullet also "
        "supplies the separate Footwear field. Equipment supplies removable equipment facts. "
        "Correct shared facts in every input where needed; do not request edits to generated sections.\n" + context
    )


def normalize_review_targets(value, enabled):
    """Ignore malformed targets while preserving the usable review and image."""
    if not isinstance(value, dict):
        return {}
    result = {}
    for key, instructions in value.items():
        if key not in enabled or not isinstance(instructions, list):
            continue
        lines = [re.sub(r"^Suggested refinements?:\s*", "", item.strip(), flags=re.I)
                 for item in instructions if isinstance(item, str)]
        result[key] = list(dict.fromkeys(line for line in lines if line))
    return result


CONTROL = re.compile(r"<!--|-->|ZET\s*:|\{\{|\}\}|^\s*\[|^\s*#|\x60", re.I)
PREFIX = re.compile(r"^(?:[-*+•]|\d+[.)])\s+")
EQUIPMENT_LABEL = re.compile(r"^(?:Jewelry|Equipment|Containers|Primary weapon/tool|Secondary weapon/tool):\s*\S", re.I)


def normalize_lines(text, section):
    lines = [PREFIX.sub("", line.strip()).strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        if CONTROL.search(line):
            raise ValueError("Use plain bullets without view tags or template controls.")
        if section == "equipment" and not EQUIPMENT_LABEL.match(line):
            raise ValueError("Start each item with Jewelry:, Equipment:, Containers:, Primary weapon/tool:, or Secondary weapon/tool:.")
    return "\n".join("* " + line for line in lines if line)


def section_prompt(session, section, current="", direction="", render_feedback=False):
    label, guide = SECTIONS[section]
    scope = (
        "Exclude jewelry, removable equipment, and props, including details mentioned in the summary or shown in images. "
        "Keep closures, sewn trim and other integral garment features."
        if section != "equipment" else "Describe removable equipment, jewelry and props only. Exclude garments, footwear and integral garment parts. "
        "Shoes and slippers belong only in Lower body and footwear. If no items are supported, return {\"facts\":[]}; never list None placeholders."
    )
    if session.get("costume_type") == "outerwear":
        scope += " Describe only the added outerwear. Do not invent an underlying outfit or replacement footwear. Fitting instructions must work over different base costumes."
    captions = "\n".join(f"Image {item['index']}: {item['caption']}" for item in session["images"])
    prompt = (
        f"Draft only the {label} section of a costume template. {guide}\n"
        f"{scope}\n"
        "Use explicit operator direction for intended changes. Use the images only for supported facts. "
        "Omit hidden or uncertain details and incidental styling, wearer traits, pose and background. "
        "Describe stable design facts without camera angles, view-specific visibility, view tags or template controls. "
        "Identify which garment owns each sleeve, opening and hem. Preserve supported length and fit targets, "
        "using a familiar garment term when it clarifies the facts. Do not invent measurements or resolve "
        "contradictory source details without explicit operator direction. "
        "Use the wearer's anatomical side where known. Return one short visual fact per array item, or an empty list if none.\n"
        f"Costume summary: {session['extra_info']}\n{captions}"
    )
    prompt += (
        "\nImage numbers match attachment order. Captions identify each reference's contribution; combine only relevant evidence. "
        "Explicit costume summary and revision direction override incidental reference styling. "
        "Named attributes are a checklist, not required fields: omit unseen attributes. "
        "Return only a JSON object with facts as short strings. "
        "Use one line per item, without nested fields or explanations. Response schema: " + json.dumps(section_schema(section))
    )
    if section != "equipment":
        prompt += '\nFormat example only, not evidence: {"facts":["The garment has a loose fit."]}'
    if direction:
        prompt += f"\nCurrent section:\n{current}\nRevision direction: {direction}\nReturn the complete replacement, preserving unrelated facts."
    if render_feedback:
        prompt += "\nThe last attachment is a private test render for comparison, not a design reference."
    return prompt


def template_design(sections):
    lines = {key: value["text"].splitlines() for key, value in sections.items()}
    lower, contact, footwear = [], "", ""
    for line in lines.get("lower", []):
        key, _, value = line.removeprefix("* ").partition(":")
        if key.casefold() == "footwear contact":
            contact = value.strip()
            continue
        if key.casefold() == "footwear":
            footwear = value.strip()
        lower.append(line)
    summary = lines["overview"]
    facts = list(dict.fromkeys([*summary, *lines["upper"], *lower]))
    signatures = summary[:3] or facts[:1]
    identity = " ".join(line.removeprefix("* ") for line in signatures)
    return {
        "outerwear": lines.get("outerwear", []), "facts": facts, "equipment_facts": lines["equipment"],
        "footwear": footwear, "footwear_contact": contact,
        "identity_rules": ["* Preserve " + line.removeprefix("* ") for line in signatures[1:]] or signatures,
        "scene_identity": identity, "scene_anchors": signatures[1:],
    }
