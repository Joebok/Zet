"""Versioned portable storyboard file validation."""
import json

from zet.services.narrative_canvas_service import canvas_dimensions

MAX_BYTES = 2_000_000
MAX_SCENES = 100
MAX_ELEMENTS = 100
MAX_GROUPS = 100
TEXT_LIMIT = 20_000
SCENE_FIELDS = {"key", "title", "intent", "setting", "camera", "perspective", "lighting", "style", "canvas", "use_universe_style", "universe_style_variant", "elements", "backdrop", "groups", "assembly"}
ELEMENT_FIELDS = {"key", "name", "kind", "appearance"}
TARGET_FIELDS = {"title", "narrative", "staging", "physical_context", "framing", "use_transparent_background", "universe_style_variant", "visual_overrides", "aspect_ratio"}


def parse_storyboard(raw):
    if not isinstance(raw, str):
        raise ValueError("Storyboard file must be UTF-8 text smaller than 2 MB.")
    try:
        raw_bytes = raw.encode("utf-8", errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError("Storyboard contains invalid Unicode text.") from exc
    if len(raw_bytes) > MAX_BYTES:
        raise ValueError("Storyboard file must be UTF-8 text smaller than 2 MB.")
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_invalid_constant)
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise ValueError(f"Invalid JSON: {exc}") from exc
    except ValueError as exc:
        raise ValueError(str(exc)) from exc
    _keys(value, {"format", "version", "title", "brief", "scenes"}, "storyboard")
    if value.get("format") != "zet-scene-storyboard" or type(value.get("version")) is not int or value.get("version") != 1:
        raise ValueError("storyboard.format/version must be zet-scene-storyboard / 1.")
    _text(value, "title", "storyboard", required=True)
    _text(value, "brief", "storyboard")
    scenes = value.get("scenes")
    if not isinstance(scenes, list) or not 1 <= len(scenes) <= MAX_SCENES:
        raise ValueError("storyboard.scenes must contain 1 to 100 scenes.")
    scene_keys, normalized = set(), []
    for i, scene in enumerate(scenes):
        path = f"scenes[{i}]"
        _keys(scene, SCENE_FIELDS, path)
        key = _text(scene, "key", path, required=True)
        if key in scene_keys: raise ValueError(f"{path}.key is duplicated.")
        scene_keys.add(key)
        _text(scene, "title", path, required=True)
        for field in ("intent", "setting", "camera", "perspective", "lighting", "style", "universe_style_variant"):
            _text(scene, field, path)
        canvas = scene.get("canvas", "16:9")
        for field in ("use_universe_style",):
            if field in scene and not isinstance(scene[field], bool): raise ValueError(f"{path}.{field} must be boolean.")
        try: canvas_dimensions(canvas)
        except (ValueError, AttributeError): raise ValueError(f"{path}.canvas is invalid.") from None
        elements = scene.get("elements", [])
        if not isinstance(elements, list) or len(elements) > MAX_ELEMENTS: raise ValueError(f"{path}.elements must be a list of at most 100 items.")
        element_keys, clean_elements = set(), []
        for j, element in enumerate(elements):
            ep = f"{path}.elements[{j}]"
            _keys(element, ELEMENT_FIELDS, ep)
            ek = _text(element, "key", ep, required=True)
            if ek in element_keys: raise ValueError(f"{ep}.key is duplicated.")
            element_keys.add(ek)
            _text(element, "name", ep, required=True)
            if not isinstance(element.get("kind", "subject"), str) or element.get("kind", "subject") not in {"subject", "prop", "environment"}: raise ValueError(f"{ep}.kind must be subject, prop, or environment.")
            _text(element, "appearance", ep)
            clean_elements.append({**element, "kind": element.get("kind", "subject")})
        backdrop = scene.get("backdrop", {})
        groups = scene.get("groups", [])
        if not isinstance(groups, list) or len(groups) > MAX_GROUPS: raise ValueError(f"{path}.groups must be a list of at most 100 items.")
        _validate_target(backdrop, f"{path}.backdrop", element_keys, group=False)
        clean_groups = []
        for j, group in enumerate(groups):
            gp = f"{path}.groups[{j}]"
            if not isinstance(group, dict): raise ValueError(f"{gp} must be an object.")
            _keys(group, TARGET_FIELDS | {"key", "members"}, gp)
            gk = _text(group, "key", gp, required=True)
            if gk in {x["key"] for x in clean_groups}: raise ValueError(f"{gp}.key is duplicated.")
            members = group.get("members")
            if not isinstance(members, list) or not members: raise ValueError(f"{gp}.members must list at least one element key.")
            if any(not isinstance(m, str) for m in members) or len(set(members)) != len(members) or any(m not in element_keys for m in members): raise ValueError(f"{gp}.members contains duplicate or unknown element keys.")
            _validate_target(group, gp, element_keys, group=True)
            clean_groups.append(group)
        assembly = scene.get("assembly", {})
        _validate_target(assembly, f"{path}.assembly", element_keys, group=False)
        normalized.append({**scene, "canvas": canvas, "elements": clean_elements, "backdrop": backdrop, "groups": clean_groups, "assembly": assembly})
    return {**value, "scenes": normalized}


def _keys(value, allowed, path):
    if not isinstance(value, dict): raise ValueError(f"{path} must be an object.")
    unknown = set(value) - allowed
    if unknown: raise ValueError(f"{path} has unsupported fields: {', '.join(sorted(unknown))}.")


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON property: {key}.")
        result[key] = value
    return result


def _invalid_constant(value):
    raise ValueError(f"Invalid JSON number: {value}.")


def _text(obj, field, path, required=False):
    value = obj.get(field, "")
    if not isinstance(value, str) or len(value) > TEXT_LIMIT or (required and not value.strip()): raise ValueError(f"{path}.{field} must be {'non-empty ' if required else ''}text up to 20000 characters.")
    return value


def _validate_target(target, path, element_keys, group):
    _keys(target, TARGET_FIELDS | ({"members", "key"} if group else set()), path)
    for field in ("title", "narrative", "staging", "physical_context", "framing", "universe_style_variant"):
        _text(target, field, path, required=(field == "title" and group))
    if "use_transparent_background" in target and not isinstance(target["use_transparent_background"], bool): raise ValueError(f"{path}.use_transparent_background must be boolean.")
    if "visual_overrides" in target and not isinstance(target["visual_overrides"], dict): raise ValueError(f"{path}.visual_overrides must be an object.")
    if "aspect_ratio" in target:
        if not isinstance(target["aspect_ratio"], str): raise ValueError(f"{path}.aspect_ratio must be text.")
        try: canvas_dimensions(target["aspect_ratio"])
        except (ValueError, AttributeError): raise ValueError(f"{path}.aspect_ratio is invalid.") from None
