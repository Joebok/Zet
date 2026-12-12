"""Validation and stable-key helpers for accepted storyboard wizard drafts."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from uuid import uuid4

from zet.services.narrative_storyboard_format import parse_storyboard


MAX_SCENES = 24
MAX_SESSION_BYTES = 2 * 1024 * 1024
VISUAL_FIELDS = {"setting", "camera", "perspective", "lighting", "style"}


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def storyboard(session):
    return {"format": "zet-scene-storyboard", "version": 1,
            "title": session["title"], "brief": session["brief"],
            "scenes": deepcopy(session["scenes"])}


def normalize_scene_proposal(candidate, saved_scene):
    """Resolve proposal-local references while retaining accepted record keys."""
    element_aliases = {}
    for field in ("elements", "groups"):
        rows = candidate.get(field, [])
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError(f"The scene proposal must contain valid {field}.")
        saved_keys = {row["key"] for row in saved_scene.get(field, [])}
        aliases = [row.get("key", "") for row in rows]
        if any(not isinstance(alias, str) for alias in aliases):
            raise ValueError(f"The scene proposal used a non-text {field} reference.")
        counts = Counter(aliases)
        if any(counts[key] > 1 for key in saved_keys):
            raise ValueError(f"The scene proposal reused a saved key in {field}. Start a new request.")
        for row, alias in zip(rows, aliases):
            row["key"] = alias if alias in saved_keys else uuid4().hex
            if field == "elements" and counts[alias] == 1:
                element_aliases[alias] = row["key"]

    for group in candidate.get("groups", []):
        members = group.get("members")
        if not isinstance(members, list) or any(
            not isinstance(member, str) or member not in element_aliases for member in members
        ):
            raise ValueError("An interaction group in the proposal has an unknown or ambiguous element reference. Start a new request.")
        group["members"] = [element_aliases[member] for member in members]


def validate_session(session, *, complete=False):
    if not isinstance(session, dict) or session.get("version") not in (1, 2):
        raise ValueError("Unsupported story wizard draft version.")
    for key in ("title", "brief"):
        if not isinstance(session.get(key), str) or len(session[key].encode("utf-8")) > 8192:
            raise ValueError(f"Story wizard {key} must be text up to 8 KiB.")
    if not session["title"].strip():
        raise ValueError("Enter a story title.")
    constraints = session.get("constraints")
    if (not isinstance(constraints, list) or len(constraints) > 32
            or any(not isinstance(item, str) or not item.strip() or len(item.encode("utf-8")) > 8192
                   for item in constraints)):
        raise ValueError("Accepted constraints must be up to 32 nonempty text entries, each no larger than 8 KiB.")
    if not isinstance(session.get("scenes"), list) or len(session["scenes"]) > MAX_SCENES:
        raise ValueError("A wizard draft can contain at most 24 scenes.")
    if len(json.dumps(session, ensure_ascii=False).encode("utf-8")) > MAX_SESSION_BYTES:
        raise ValueError("Story wizard draft exceeds 2 MiB.")
    if session.get("scenes"):
        parsed = parse_storyboard(json.dumps(storyboard(session), ensure_ascii=False))
        for scene in parsed["scenes"]:
            if complete and (not scene.get("intent", "").strip() or not scene["elements"]):
                raise ValueError("Every developed scene needs intent and at least one element.")
            if complete and not scene["backdrop"].get("narrative", "").strip():
                raise ValueError("Every developed scene needs backdrop direction.")
            if complete and not scene["assembly"].get("staging", "").strip():
                raise ValueError("Every developed scene needs assembly staging.")
            if complete:
                grouped = {member for group in scene["groups"] for member in group["members"]}
                ungrouped = [item["name"] for item in scene["elements"]
                             if item.get("kind", "subject") != "environment" and item["key"] not in grouped]
                if ungrouped:
                    raise ValueError("Add visible subjects and props to an interaction group: " + ", ".join(ungrouped))
            for group in scene["groups"]:
                if complete and (not group.get("narrative", "").strip() or not group.get("staging", "").strip()):
                    raise ValueError(f"Interaction group '{group['key']}' needs narrative and staging.")
                if not set(group["members"]) <= {item["key"] for item in scene["elements"]}:
                    raise ValueError(f"Interaction group '{group['key']}' contains unknown members.")
            for target in [scene["backdrop"], *scene["groups"], scene["assembly"]]:
                overrides = target.get("visual_overrides", {})
                if (not isinstance(overrides, dict)
                        or any(key not in VISUAL_FIELDS or not isinstance(value, str)
                               for key, value in overrides.items())):
                    raise ValueError("Visual overrides must use Narrative scene visual fields.")
    return True
