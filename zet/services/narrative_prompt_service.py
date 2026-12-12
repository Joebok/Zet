"""Short narrative instructions and deterministic reference bindings."""
from zet.services.narrative_backdrop_policy import backdrop_reference
import json
import hashlib
import re
from copy import deepcopy

from zet.services.narrative_interview_service import FIELD_PURPOSES, MOMENT_FIELDS, VISUAL_FIELDS


def prompt_input_basis(detail: dict) -> str:
    """Stable digest of the saved, effective inputs used to author a target prompt."""
    keys = (
        "title", "kind", "narrative", "staging", "physical_context", "framing",
        "use_transparent_background", "aspect_ratio", "scene_canvas",
        "context", "inherited_context", "style_source", "universe_style",
        "universe_style_variant", "visual_overrides", "elements", "source_snapshot",
        "backdrop_link_mode", "backdrop_adaptation", "assembly_mode", "source_groups", "continuity_context",
    )
    inputs = {key: detail[key] for key in keys if key in detail}
    if "elements" in inputs:
        inputs["elements"] = visual_elements(inputs["elements"])
    if "layers" in detail:
        layer_keys = ("id", "target_id", "candidate_id", "element_id", "label", "narrative", "role",
                      "fit", "cutout", "visible", "strokes", "x", "y", "scale", "z", "opacity")
        inputs["layers"] = [{key: layer[key] for key in layer_keys if key in layer} for layer in detail["layers"] if layer["id"] not in detail.get("skipped_layer_ids", [])]
    encoded = json.dumps(inputs, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def visual_elements(elements: list[dict]) -> list[dict]:
    """Keep study ownership/presentation metadata out of visual request inputs."""
    return [{key: value for key, value in element.items()
             if key not in {"study_id", "study_binding_revision", "study"}}
            for element in elements]


def object_schema(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


TEXT = {"type": "string"}
def _backdrop_title(source: dict) -> str:
    title = str(source.get("title") or "").strip()
    suffix = title.rpartition(".")[2].lower()
    if ("/" in title or "\\" in title
            or suffix in {"png", "jpg", "jpeg", "webp", "bmp", "gif"}
            or title.startswith(("file:", "\\\\"))):
        return "backdrop source"
    return title


def proposal_labels(detail: dict) -> dict[str, str]:
    """Assign request-local element labels while keeping persistent IDs private."""
    assigned = set(detail.get("element_ids", []))
    return {f"Element {index}": item["id"]
            for index, item in enumerate((item for item in detail.get("elements", [])
                                          if item["id"] in assigned), 1)}


INTERVIEW_SCHEMA = object_schema({
    "proposals": {"type": "array", "items": object_schema({
        "scope": {"type": "string", "enum": ["moment", "appearance", "visual"]},
        "field": {"type": "string", "enum": [*MOMENT_FIELDS, "appearance", *VISUAL_FIELDS]},
        "element_label": TEXT, "text": TEXT, "reason": TEXT,
    })},
    "conflicts": {"type": "array", "items": TEXT},
    "questions": {"type": "array", "maxItems": 2, "items": TEXT},
})
PROMPT_SCHEMA = object_schema({"scene": TEXT, "rendering": TEXT})

TRANSPARENT_BACKGROUND_RULE = (
    "Generate a genuinely transparent RGBA image. Pixels outside the subjects and required props or support objects "
    "must have zero alpha. Do not depict a background, scenery, floor plane, solid-color matte, gradient, or "
    "checkerboard transparency pattern. Preserve complete required silhouettes and gestures. Preserve contact shading "
    "on the subjects and required supports without introducing an opaque floor."
)


def transparent_subscene(detail: dict) -> bool:
    # Current targets supply the default; absent flags identify historical job inputs.
    return detail["kind"] == "subscene" and detail.get("use_transparent_background", False)


def llm_request(detail: dict, kind: str, message: str = "", *, interview_evidence: dict | None = None) -> tuple[str, dict]:
    # Whole-scene intent can describe actors and events outside this target.
    # Supply only this target's direction and the inherited visual context.
    context = {key: detail[key] for key in ("title", "kind", "narrative", "staging", "physical_context", "framing", "context")}
    context["shared_visual_context"] = detail.get("inherited_context", detail["context"])
    context["style_source"] = detail.get("style_source", "saved scene")
    context["local_overrides"] = detail.get("visual_overrides", {})
    if detail.get("continuity_context"):
        context["story_continuity"] = detail["continuity_context"]
    context["visual_sources"] = {key: "override" if context["local_overrides"].get(key) else "shared" for key in VISUAL_FIELDS}
    if detail.get("style_source") == "universe":
        context["visual_sources"]["style"] = "universe"
    context["field_purposes"] = FIELD_PURPOSES
    if detail["kind"] == "subscene":
        context["use_transparent_background"] = detail.get("use_transparent_background", False)
        if transparent_subscene(detail):
            context["context"] = {**detail["context"], "setting": "Transparent background; no visible scenery."}
            context["visual_sources"]["setting"] = "transparent_background"
    context["canvas"] = {"width": detail["width"], "height": detail["height"]}
    labels = proposal_labels(detail)
    label_by_id = {element_id: label for label, element_id in labels.items()}
    context["elements"] = [{"label": label_by_id.get(item["id"], "Unassigned element"),
                            "name": item["name"], "kind": item["kind"],
                            "appearance": item.get("appearance", ""),
                            "reference_role": item.get("reference_role", ""),
                            "has_reference": bool(item.get("reference"))}
                           for item in detail["elements"]]
    backdrop_source = backdrop_reference(detail)
    source_asset_id = detail["source_snapshot"].get("asset_id") if backdrop_source else None
    context["reference_images"] = [{"image_index": index, "element_label": label_by_id.get(item["id"], ""),
                                    "role": item["reference_role"]}
                                   for index, item in enumerate((el for el in detail["elements"] if el.get("reference")
                                       and (not source_asset_id or el["reference"].get("asset_id") != source_asset_id)), 1)]
    if backdrop_source:
        source = detail["source_snapshot"]
        cropped = detail.get("backdrop_adaptation", {}).get("crop_enabled", False)
        # Full-source prose describes objects that may be outside this crop. Text-only
        # prompt writers cannot determine which of those objects remain visible.
        source_context = {"title": _backdrop_title(source)}
        if not cropped:
            source_context["prompt"] = source.get("prompt", "")
        context["source_backdrop"] = source_context
        context["backdrop_link_mode"] = "reference"
        adaptation = detail.get("backdrop_adaptation", {})
        context["adaptation"] = {key: adaptation[key] for key in
                                 ("operation", "direction", "crop_enabled", "expand_side")
                                 if key in adaptation}
        context["source_region"] = "Only the selected crop is supplied" if context["adaptation"].get("crop_enabled") else "Full source image"
        context["canvas"] = {"width": detail["width"], "height": detail["height"]}
        for ref in context["reference_images"]:
            ref["image_index"] += 1
        context["reference_images"].insert(0, {"image_index": 1, "role": "backdrop source"})
    if detail["kind"] == "assembly":
        context["elements"] = []
        context["source_groups"] = [
            {key: group[key] for key in ("name", "role", "narrative", "appearance")
             if key in group}
            for group in detail.get("source_groups", []) if isinstance(group, dict)
        ]
        context["reference_images"] = [{"image_index": 1, "name": "Placed final scene", "role": "composition"}]
        if detail.get("assembly_mode") == "assemble_references":
            context["reference_images"] = [{"image_index": index, "role": ref.get("role", "source image")}
                                           for index, ref in enumerate(detail.get("assembly_references", []), 1)]
            context["canvas"] = {"width": detail["width"], "height": detail["height"]}
    if kind == "interview":
        instructions = (
            "You are an illustrator interviewing a scene director. Write coherent, editable proposals for the requested target. "
            "For a backdrop describe the environment; do not add people. Never ask for technical fields, coordinates, or approval of your writing. "
            "Apply the user's latest direction and use interview history to avoid repeating answered questions. "
            "Return proposals, conflicts and questions as JSON."
        )
        history = [] if detail.get("continuity_context") else detail["interview"]
        context["history"] = [{key: item.get(key, "") for key in ("role", "text")}
                              for item in history]
        schema = deepcopy(INTERVIEW_SCHEMA)
        proposal_schema = schema["properties"]["proposals"]["items"]
        proposal_schema["properties"]["element_label"] = {
            "type": "string", "enum": [*labels, ""]}
        if interview_evidence:
            schema["properties"]["visual_findings"] = TEXT
            schema["required"].append("visual_findings")
    else:
        instructions = (
            "Write a Qwen Image 2.1 illustration prompt as JSON with scene and rendering fields. "
            "Use supplied images only for their stated roles. "
            "Integrate narrative, reactions, gestures, staging, important props, framing and visibility into one coherent event. "
            "Preserve named participants and essential facts. Use narrative direction over generic aesthetics. "
            "Use exact supplied element names when introducing participants and describing their actions. "
            "Repeat the actor's name for gestures, held objects, effects and interactions whenever ownership could be ambiguous. "
            "Avoid ownerless action fragments and ambiguous pronouns; clearly name whose hand holds an object or creates an effect. "
            "References preserve identity and costume, not source pose, gaze or camera. Authored equipment omissions or "
            "changes take precedence over reference gear. Do not invent extra people or significant props. "
            "Only reference_images identifies supplied images. Other elements have text directions only. Do not claim that a "
            "text-only prop or subject has a supplied image. Do not mention image numbers or describe reference bindings in your paragraphs. "
            "Preserve supplied facts, including explicit equipment "
            "and weapon exclusions, anatomy, gesture ownership and the strength of every relative-height comparison "
            "(for example 'head and shoulders taller', not just 'taller'). Explain height using supplied comparisons, "
            "ground plane and depth; never infer physical height from reference-image framing. Put action in scene and "
            "visual treatment in rendering, without repeating action in rendering. "
            "Use effective camera, perspective, lighting and style from context, which already applies local overrides. "
            "Do not reintroduce shared values replaced by an active override. For a backdrop depict the environment and only the "
            "deliberately assigned subjects. Eliminate redundant or contradictory wording. Do not write reference bindings or "
            "add master-canvas placement coordinates; these are supplied separately."
        )
        schema = PROMPT_SCHEMA
    if detail["kind"] == "assembly":
        instructions = (
            "You are finishing an already assembled illustration. Preserve the supplied complete groups, identities, "
            "poses, props, camera, scale, placement and environment. Describe the overall visible moment and coherent "
            "lighting, joins and contact shadows. Do not restage, redraw or add participants. Do not request a neutral "
            "background or describe numeric layer coordinates. The supplied image is the placed final composition. "
            + ("Return proposals, conflicts and at most two optional questions as JSON."
               if kind == "interview" else "Return scene and rendering fields as JSON. Do not write image bindings.")
        )
        if detail.get("assembly_mode") == "assemble_references":
            instructions = (
                "Assemble a coherent illustration from separate original background and subscene references. "
                "Preserve identities, clothing, poses, props and internal group arrangements. Redraw only as needed "
                "to integrate edges, lighting and contact shadows. Discard unrelated group backgrounds and floors. "
                "Follow the supplied source rectangle placement, scale, backdrop fit and back-to-front order; "
                "do not restage or add participants. Source groups without reference_images are planning context only. "
                "Do not claim a composite image is supplied. Numeric placement and image bindings are appended separately. "
                + ("Return proposals, conflicts and at most two optional questions as JSON."
                   if kind == "interview" else "Return scene and rendering fields as JSON. Do not write image bindings.")
            )
        elif detail.get("assembly_mode") == "harmonize_composite":
            context["source_groups"] = []
            instructions = (
                "Harmonize the supplied placed composite as one finished illustration. The composite is authoritative "
                "for identities, participant count, clothing, poses, props, silhouettes, relative sizes, positions, "
                "overlaps, camera and framing. Refer to the pictured subjects and groups by their existing positions; "
                "do not name individual characters, redescribe their actions, restage or add participants. Request "
                "coherent illumination, color, shading, cutout-edge and background-remnant repair, natural ground "
                "contact, contact shadows and foreground integration. Allow appearance changes needed for that "
                "integration while preserving the existing layout and setting. Do not request pixel-identical subjects "
                "or forbid relighting them. Apply the effective style from context, including its facial-plane, "
                "material-detail and edge-treatment rules, to unify the finish without changing identities or layout. "
                "Do not request a neutral background or numeric placement coordinates. "
                + ("Return proposals, conflicts and at most two optional questions as JSON."
                   if kind == "interview" else "Return scene and rendering fields as JSON. Do not write image bindings.")
            )
    if transparent_subscene(detail):
        instructions += (
            " Use transparent background is checked and is authoritative over visible-background instructions in "
            "Setting, local overrides, moment fields, appearance notes, history or latest direction. Authored shared "
            "and local settings are retained as context, not visible scenery. This is an intentional override, not "
            "a conflict. Preserve camera, perspective, subject lighting, poses, physical relationships, props and "
            "support objects required by the action; a common ground plane need not be drawn. Do not propose "
            "changing the checkbox or erasing shared Setting merely to obtain transparency. "
            + TRANSPARENT_BACKGROUND_RULE
        )
    if backdrop_source:
        instructions += (" Adapt the supplied backdrop, preserving its recognizable setting and architecture. "
                         "When crop_enabled is true, the supplied image is already cropped; do not restore excluded surroundings except for requested expansion. "
                         "Apply the adaptation direction and output dimensions. Expansion side applies only to the expand operation; change viewpoint only when requested. "
                         "Source text is historical context; current destination direction takes precedence. "
                         "Do not preserve source framing when a viewpoint or expansion change is requested. "
                         "Describe an image edit rather than creating an unrelated environment. Do not add people unless deliberately assigned.")
    if backdrop_source and detail.get("backdrop_adaptation", {}).get("crop_enabled"):
        instructions += (
            " The selected crop alone is authoritative for visible source content and composition. "
            "You receive text metadata, not the image: do not invent a description of what is visible in the crop. "
            "The source title and general scene setting do not establish which objects remain visible. "
            "Describe the requested changes to the supplied cropped image without restating the full source scene. "
            "Preserve the crop's existing content and framing unless the destination direction explicitly requests a change. "
            "Do not reconstruct excluded objects or surroundings. Expand may add surroundings only as requested."
        )
    if kind == "interview":
        instructions += (
            " Propose whole-field replacements only for moment fields (narrative, staging, physical_context, framing), "
            "assigned elements' appearance, or visual fields (setting, camera, perspective, lighting, style). "
            "For appearance use scope='appearance', field='appearance' and the assigned element_label; for moment or visual "
            "use the corresponding scope/field and an empty element_label. text is the complete replacement; reason briefly "
            "explains the change. Omit unchanged fields. Keep identity, anatomy, clothing, intrinsic size and equipment "
            "changes in shared appearance notes; propose moving poses, expressions and interactions to moment fields. "
            "When moving information, propose both affected fields and explain the relationship. Analyze all supplied "
            "text for conflicting instructions, identifying fields in conflicts. Active local overrides intentionally "
            "replace shared values, so that difference alone is not a conflict. Resolve clear conflicts using the latest "
            "explicit user direction; preserve unresolved facts and ask at most two material questions when intent is "
            "unclear. Preserve weapon exclusions and exact relative-height comparisons. Current saved inputs are "
            "authoritative: history may contain rejected or unapplied proposals. Historical visual findings describe earlier renders and may no longer apply. "
            "Reference metadata is text only. "
            + ("One rendered artwork is attached for this turn. Inspect it as evidence, distinguish it from intended inputs, and provide concise visual_findings. " if interview_evidence else "No image is attached for inspection in this turn. ") +
            "Do not change names, references, membership, dimensions, models, "
            "assembly placement or source snapshots. Return proposals, conflicts and questions as JSON."
        )
    return instructions + "\n\nCurrent inputs:\n" + json.dumps(context, ensure_ascii=False) + "\n\nLatest direction:\n" + message, schema


def _bind_reference_names(prose: dict, references: list[dict]) -> dict:
    """Bind first element mentions using the frozen order sent to the image encoder."""
    tags = {}
    names = []
    for index, reference in enumerate(references, 1):
        if reference["role"] == "backdrop source":
            continue
        name = reference["label"].strip()
        key = name.casefold()
        if key in tags:
            raise ValueError(f"Ambiguous reference label '{name}': use distinct element names for each reference image.")
        tags[key] = f"<image{index}>"
        names.append(name)
    if not names:
        return prose
    # One pass prevents shorter names from matching inside already-bound longer names.
    pattern = re.compile(
        r"(?<!\w)(?P<name>" + "|".join(re.escape(name) for name in sorted(names, key=len, reverse=True))
        + r")(?!\w)(?P<possessive>['’]s(?!\w))?(?:[ \t]*<image\d+>)*", re.IGNORECASE)

    bound = set()

    def bind(match):
        name = match.group("name")
        key = name.casefold()
        suffix = "" if key in bound else " " + tags[key]
        bound.add(key)
        return name + (match.group("possessive") or "") + suffix

    return {**prose, **{key: pattern.sub(bind, prose[key]) for key in ("scene", "rendering")}}


def assemble_prompt(detail: dict, prose: dict, references: list[dict]) -> str:
    if not all(isinstance(prose.get(key), str) and prose[key].strip() for key in ("scene", "rendering")):
        raise ValueError("The LLM returned no usable scene or rendering prose.")
    if detail["kind"] == "assembly":
        if detail.get("assembly_mode") == "assemble_references":
            bindings = []
            for reference in references:
                tag = f"<image{reference['image_index']}>"
                if reference["role"] == "base":
                    placement = ((f"Place the backdrop at ({reference['x']}, {reference['y']}) with size {reference['width']} x {reference['height']} pixels; clip to the canvas and leave uncovered areas black." if reference["fit"] == "manual" else "Use as the base background behind all groups. "
                                 + ("Fill the canvas, preserving aspect ratio and cropping centrally as needed."
                                    if reference["fit"] == "cover" else
                                    "Fit the complete background centrally, preserving aspect ratio; retain black margins where needed.")))
                else:
                    placement = (f"Place its full source-image rectangle at top-left ({reference['x']}, {reference['y']}) pixels, "
                                 f"with size {reference['width']} × {reference['height']} pixels. "
                                 "Discard unrelated source backgrounds and floors; preserve the complete group within that rectangle.")
                    opacity = reference.get("opacity", 1)
                    if opacity == 0:
                        placement = "This reference is for identification only; omit this entire group from the final image."
                    elif opacity != 1:
                        placement += f" Render this group at opacity {opacity:g}, translucent so the scene behind it shows through."
                bindings.append(f"{tag} depicts {reference['label']}. {placement}")
            groups = [f"<image{reference['image_index']}>" for reference in references if reference["role"] != "base" and reference.get("opacity", 1) != 0]
            depth = ("Back-to-front group order: " + ", ".join(groups) + ". Each later group is in front of earlier groups where they overlap.") if groups else ""
            return (f"Scene\nAssemble one coherent final illustration from the supplied sources. {prose['scene'].strip()}\n\nReferences\n"
                    + ("\n".join(bindings) or "No reference images supplied yet.")
                    + f"\n\nPlacement\nCoordinates use the canvas top-left as origin, with X rightward and Y downward. {depth} "
                    "Clip source rectangles at the canvas boundary; do not shift groups to bring off-canvas content into view.\n\n"
                    f"Rendering\n{prose['rendering'].strip()}\n\nConstraints\n"
                    + ("Preserve identities, clothing, poses, props and internal group arrangements for groups not explicitly omitted. Do not add or duplicate participants. " if any(ref.get("role") != "base" and ref.get("opacity", 1) == 0 for ref in references) else "Preserve identities, clothing, poses, props and internal group arrangements. Do not add or duplicate participants. ")
                    + "Integrate edges, lighting and contact shadows naturally. Produce a complete image, not a collage of source backgrounds. "
                    f"Canvas: {detail['width']} × {detail['height']} pixels.")
        if detail.get("assembly_mode") == "harmonize_composite":
            return (f"Scene\nHarmonize the placed composite. {prose['scene'].strip()}\n\nReferences\n"
                    "<image1> is the authoritative placed final scene. Preserve its identities, participant count, "
                    "clothing, poses, props, silhouettes, relative sizes, positions, overlaps, camera and framing.\n\n"
                    f"Rendering\n{prose['rendering'].strip()}\n\nConstraints\n"
                    "Unify illumination, color and shading across the subjects and environment. Repair cutout edges "
                    "and background remnants; integrate ground contact, contact shadows and foreground naturally. "
                    "Adjust subject appearance as needed for integration while preserving their layout and the setting. "
                    "Keep each existing participant once, with each complete group in its original arrangement. "
                    f"Canvas: {detail['width']} × {detail['height']} pixels.")
        return (f"Scene\n{prose['scene'].strip()}\n\nReferences\n"
                "<image1> is the assembled final scene. Preserve its complete groups, poses, props, scale, placement and environment.\n\n"
                f"Rendering\n{prose['rendering'].strip()}\n\nConstraints\n"
                "Blend background joins and add contact shadows. Do not add, remove, resize, move or redraw subjects. "
                f"Keep the composition unchanged. Canvas: {detail['width']} × {detail['height']} pixels.")
    prose = _bind_reference_names(prose, references)
    bindings = []
    referenced_elements = [item for item in detail["elements"]
                           if item.get("asset_id") or item.get("reference_key")]
    element_index = 0
    for index, reference in enumerate(references, 1):
        role = reference["role"]
        if role == "backdrop source":
            if detail.get("backdrop_adaptation", {}).get("crop_enabled"):
                bindings.append(f"<image{index}> is only the selected cropped backdrop region. Its visible content and composition are authoritative; apply the requested changes without reconstructing excluded source objects or surroundings, except for explicitly requested additions or expansion.")
            else:
                bindings.append(f"<image{index}> is the original backdrop. Preserve its recognizable setting and architecture; apply the requested changes.")
            continue
        if role == "appearance":
            purpose = ("Preserve recognizable identity and clothing; source pose, gaze and camera are not authoritative."
                       if referenced_elements[element_index]["kind"] == "subject" else
                       "Preserve defining physical appearance; source placement and composition are not authoritative.")
        else:
            purpose = f"Use for {role}; do not copy unrelated subjects or composition."
        bindings.append(f"<image{index}> depicts {reference['label']}. {purpose}")
        element_index += 1
    subjects = [item["name"] for item in detail["elements"] if item["kind"] == "subject"]
    constraints = [f"Exactly {len(subjects)} named subjects: {', '.join(subjects)}. Each appears once; no extra people."
                   if subjects else "No people or additional characters."]
    constraints.append(f"Framing: {detail['framing']}. Canvas: {detail['width']} × {detail['height']} pixels.")
    if detail["kind"] == "subscene":
        if transparent_subscene(detail):
            constraints.append(TRANSPARENT_BACKGROUND_RULE)
        constraints.append("Keep required silhouettes and gestures visible; do not crop required body parts.")
    if backdrop_reference(detail):
        adaptation = detail.get("backdrop_adaptation", {})
        constraints.append(f"Backdrop operation: {adaptation.get('operation', 'edit')}. {adaptation.get('direction', '')}")
        if adaptation.get("operation") == "expand":
            constraints.append(f"Expand the original environment toward {adaptation.get('expand_side', 'right')}; maintain visual continuity.")
    operation = "Create an environment-only illustration with no people or characters.\n" if detail["kind"] == "backdrop" and not subjects else ""
    if operation and backdrop_reference(detail):
        operation = "Adapt the supplied environment-only backdrop with no people or characters.\n"
    return (f"Scene\n{operation}{prose['scene'].strip()}\n\nReferences\n" + ("\n".join(bindings) or "No reference images.")
            + f"\n\nRendering\n{prose['rendering'].strip()}\n\nConstraints\n" + "\n".join(constraints))


def prompt_fragments(detail: dict, prose: dict, references: list[dict]) -> dict:
    """Describe section boundaries supported by the actual prompt assembler."""
    prompt = assemble_prompt(detail, prose, references)
    import re
    headings = list(re.finditer(r"(?m)^(Scene|References|Rendering|Constraints|Placement)\n", prompt))
    expected = 5 if detail.get("kind") == "assembly" and detail.get("assembly_mode") == "assemble_references" else 4
    if len(headings) != expected or [item.group(1) for item in headings] not in (
            ["Scene", "References", "Rendering", "Constraints"],
            ["Scene", "References", "Placement", "Rendering", "Constraints"]):
        return {"version": 1, "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "fragments": [], "availability": "ambiguous_section_boundaries"}
    fragments = []
    origins = {"Scene": "mixed_scene_section", "References": "deterministic_bindings",
               "Rendering": "model_written", "Constraints": "deterministic_constraints",
               "Placement": "deterministic_placement"}
    for index, match in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(prompt)
        fragments.append({"start": match.start(), "end": end, "section": match.group(1),
                          "origin": origins[match.group(1)]})
    return {"version": 1, "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "fragments": fragments}
