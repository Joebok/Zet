"""Seed the fixed Zet Test Template Exercise universe without loading runtime config."""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
from pathlib import Path
import sqlite3
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


UNIVERSE_ID = "Template Exercise"
OWNER = {"seed_owner": "zet-350-template-exercise", "seed_version": 1}
NARRATIVE_OWNER = "zet-350-narrative-reference-control-v1"
CASES = (
    ("Moonsea", "Tsaeytte", "Elphy", ("Character.md", "Costume_Canonical_Adventure_Gear.md")),
    ("Space", "Syn", "Pinky", ("Character.md", "Costume_Crop_Top_and_Skirt.md", "Costume_Space_Coat.md")),
)
REFERENCE_KEYS = {
    "Moonsea": (
        "elf-ears-back", "tsaeytte.overskirt",
        "tsaeytte.canonical_adventure_gear.jewelry.front_side",
        "tsaeytte.canonical_adventure_gear.jewelry.rear",
        "tsaeytte.canonical_adventure_gear.jewelry.rear.necklace-only",
    ),
    "Space": ("boots.syn", "syn.symbol"),
}
ENTITY_NAME_REWRITES = {"Tsaeytte": "Elphy", "Syn": "Pinky"}


def api_json(base_url: str, route: str, method: str = "GET", data: dict | None = None) -> dict:
    body = None if data is None else json.dumps(data).encode("utf-8")
    request = Request(base_url.rstrip("/") + route, data=body, method=method,
                      headers={"Content-Type": "application/json"} if body is not None else {})
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError) as exc:
        detail = exc.read().decode("utf-8", errors="replace") if isinstance(exc, HTTPError) else str(exc)
        raise RuntimeError(f"Test API {method} {route} failed: {detail}") from exc


def read_sources(source_library: Path) -> list[dict]:
    records = []
    for universe, keys in REFERENCE_KEYS.items():
        database = source_library / universe / "catalog.sqlite3"
        with sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True) as connection:
            connection.row_factory = sqlite3.Row
            for key in keys:
                row = connection.execute(
                    """SELECT lr.reference_key,lr.label,lr.set_id,a.asset_id,a.file_name,a.mime_type,a.checksum,
                              a.notes,a.prompt,a.negative_prompt,a.status,lr.status AS reference_status
                       FROM logical_references lr JOIN assets a USING(asset_id)
                       WHERE lr.reference_key=?""", (key,),
                ).fetchone()
                if row is None or row["reference_status"] != "active" or row["status"] != "approved":
                    raise ValueError(f"Source reference must be active and approved: {universe}/{key}")
                image = source_library / universe / "images" / row["file_name"]
                if not image.is_file() or hashlib.sha256(image.read_bytes()).hexdigest() != row["checksum"]:
                    raise ValueError(f"Source reference image is missing or changed: {universe}/{key}")
                tags = [item[0] for item in connection.execute(
                    "SELECT tag FROM asset_tags WHERE asset_id=? ORDER BY tag", (row["asset_id"],)
                )]
                entity_links = [dict(item) for item in connection.execute(
                    """SELECT e.name,e.entity_type,e.description,ae.role,v.name AS variant_name,
                              v.variant_type,v.description AS variant_description
                       FROM asset_entities ae JOIN entities e USING(entity_id)
                       LEFT JOIN variants v USING(variant_id) WHERE ae.asset_id=?
                       ORDER BY e.entity_type,e.name,ae.role""", (row["asset_id"],)
                )]
                memberships = [dict(item) for item in connection.execute(
                    """SELECT s.set_id,s.name,s.set_type,s.description,s.entity_id,
                              e.name AS entity_name,e.entity_type AS entity_type,
                              e.description AS entity_description,
                              sa.role,sa.sort_order
                       FROM reference_set_assets sa JOIN reference_sets s USING(set_id)
                       LEFT JOIN entities e ON e.entity_id=s.entity_id
                       WHERE sa.asset_id=? ORDER BY s.name""", (row["asset_id"],)
                )]
                if row["set_id"]:
                    selected_set = connection.execute(
                        """SELECT s.set_id,s.name,s.set_type,s.description,s.entity_id,
                                  e.name AS entity_name,e.entity_type AS entity_type,
                                  e.description AS entity_description
                           FROM reference_sets s LEFT JOIN entities e ON e.entity_id=s.entity_id
                           WHERE s.set_id=?""", (row["set_id"],),
                    ).fetchone()
                    if selected_set and not any(item["set_id"] == row["set_id"] for item in memberships):
                        memberships.append({**dict(selected_set), "role": "member", "sort_order": 0})
                records.append({**dict(row), "source_universe": universe, "image": image,
                                "tags": sorted(set(tags + [key])), "entity_links": entity_links,
                                "memberships": memberships})
    return records


def stage_templates(source_library: Path, target_root: Path, fixture_root: Path) -> list[str]:
    changed = []
    manifest_path = target_root / "_state" / "template-exercise-manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {"files": {}}
    owned = manifest.get("files", {})

    def publish(source: Path, target: Path, content: bytes | None = None) -> None:
        relative = target.relative_to(target_root).as_posix()
        original = source.read_bytes()
        content = original if content is None else content
        source_hash = hashlib.sha256(original).hexdigest()
        content_hash = hashlib.sha256(content).hexdigest()
        if target.exists():
            current_hash = hashlib.sha256(target.read_bytes()).hexdigest()
            if current_hash != content_hash and current_hash != source_hash and owned.get(relative) != current_hash:
                raise ValueError(f"Refusing to overwrite changed Test master: {target}")
            if current_hash == content_hash:
                owned[relative] = current_hash
                return
        target.write_bytes(content)
        owned[relative] = content_hash
        changed.append(str(target))

    for universe, source_character, target_character, filenames in CASES:
        source_dir = source_library / universe / "Characters" / source_character / "Adult"
        target_dir = target_root / "Characters" / target_character / "Adult"
        target_dir.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            source = source_dir / filename
            target = target_dir / filename
            if not source.is_file():
                raise ValueError(f"Source master is missing: {source}")
            content = source.read_bytes().replace(source_character.encode(), target_character.encode())
            publish(source, target, content)
    fixture_characters = fixture_root / "Characters"
    for source in sorted(fixture_characters.rglob("*.md")):
        target = target_root / "Characters" / source.relative_to(fixture_root / "Characters")
        target.parent.mkdir(parents=True, exist_ok=True)
        publish(source, target)
    species_source = fixture_root / "Species.json"
    species_target = target_root / "_state" / "Species.json"
    if species_source.is_file():
        publish(species_source, species_target)
    manifest_path.write_text(json.dumps({"schema_version": 1, "files": owned}, indent=2) + "\n", encoding="utf-8")
    return changed


def stage_narrative(base_url: str, target_root: Path) -> dict:
    """Create or verify a small unlinked-subject reference-order story in Test."""
    query = urlencode({"universe_id": UNIVERSE_ID})
    state_path = target_root / "_state" / "template-exercise-narrative.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {
        "owner": NARRATIVE_OWNER, "subjects": {}, "targets": {},
    }
    if state.get("owner") != NARRATIVE_OWNER:
        raise ValueError("Refusing to modify an unowned Narrative fixture manifest.")
    title = "Zet 350 Template Exercise Reference Order"
    marker = f"[{NARRATIVE_OWNER}]"
    stories = api_json(base_url, f"/api/narrative/stories?{query}")
    matches = [item for item in stories if item.get("title") == title]
    if len(matches) > 1:
        raise ValueError("Test has multiple Narrative stories with the exercise title.")
    story_brief = marker + " Seeded unlinked Character subjects and Inventory reference controls."
    if matches:
        story = api_json(base_url, f"/api/narrative/stories/{matches[0]['id']}?{query}")
        if story.get("brief") != story_brief:
            raise ValueError("Narrative story title is already used by an unowned story.")
    else:
        story = api_json(base_url, f"/api/narrative/stories?{query}", "POST", {
            "title": title, "brief": story_brief,
        })
    state["story_id"] = story["id"]
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    scene_title = "Unlinked subjects and Inventory references"
    scene_marker = marker + " scene"
    scene_matches = [item for item in story.get("scenes", []) if item.get("title") == scene_title]
    if len(scene_matches) > 1:
        raise ValueError("Test Narrative fixture has duplicate reference-control scenes.")
    if scene_matches:
        scene = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes/{scene_matches[0]['id']}?{query}")
        if scene.get("intent") != scene_marker:
            raise ValueError("Narrative reference-control scene was edited or is not owned by this seed.")
        if scene.get("setting") != "A clear neutral studio backdrop.":
            raise ValueError("Narrative reference-control scene was edited after seeding.")
    else:
        scene = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes?{query}", "POST", {
            "title": scene_title, "intent": scene_marker, "setting": "A clear neutral studio backdrop.",
        })
    state["scene_id"] = scene["id"]
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    element_specs = {
        "tsaeytte": {"name": "Zet 350 unlinked Elphy", "kind": "subject",
                     "appearance": "Adult Elphy as described by her staged Character master."},
        "syn": {"name": "Zet 350 unlinked Pinky", "kind": "subject",
                "appearance": "Adult Pinky as described by her staged Character master."},
        "tsaeytte_overskirt": {"name": "Zet 350 Tsaeytte overskirt reference", "kind": "prop",
                                "reference_key": "tsaeytte.overskirt", "reference_role": "prop"},
        "tsaeytte_jewelry_front": {"name": "Zet 350 Tsaeytte front jewelry reference", "kind": "prop",
                                    "reference_key": "tsaeytte.canonical_adventure_gear.jewelry.front_side",
                                    "reference_role": "prop"},
        "tsaeytte_jewelry_rear": {"name": "Zet 350 Tsaeytte rear jewelry reference", "kind": "prop",
                                   "reference_key": "tsaeytte.canonical_adventure_gear.jewelry.rear",
                                   "reference_role": "prop"},
        "tsaeytte_necklace_only": {"name": "Zet 350 Tsaeytte rear necklace-only reference", "kind": "prop",
                                    "reference_key": "tsaeytte.canonical_adventure_gear.jewelry.rear.necklace-only",
                                    "reference_role": "prop"},
        "tsaeytte_ears": {"name": "Zet 350 Tsaeytte rear ears reference", "kind": "prop",
                          "reference_key": "elf-ears-back", "reference_role": "prop"},
        "syn_boots": {"name": "Zet 350 Syn boots reference", "kind": "prop",
                      "reference_key": "boots.syn", "reference_role": "prop"},
        "syn_symbol": {"name": "Zet 350 Space Coat symbol reference", "kind": "prop",
                       "reference_key": "syn.symbol", "reference_role": "prop"},
    }
    previous_subjects = {
        "tsaeytte": {"name": "Zet 350 unlinked Tsaeytte", "kind": "subject",
                     "appearance": "Adult Tsaeytte as described by her staged Character master."},
        "syn": {"name": "Zet 350 unlinked Syn", "kind": "subject",
                "appearance": "Adult Syn as described by his staged Character master."},
    }
    element_ids = {}
    for key, spec in element_specs.items():
        matches = [item for item in scene.get("elements", []) if item.get("name") == spec["name"]]
        if len(matches) > 1:
            raise ValueError(f"Duplicate Narrative seed element: {spec['name']}")
        if matches:
            element = matches[0]
            if (element.get("kind") != spec["kind"]
                    or element.get("reference_key", "") != spec.get("reference_key", "")
                    or element.get("appearance", "") != spec.get("appearance", "")
                    or element.get("reference_role", "appearance") != spec.get("reference_role", "appearance")):
                raise ValueError(f"Narrative seed element was edited: {spec['name']}")
            if key in {"tsaeytte", "syn"} and (element.get("asset_id") or element.get("reference_key")):
                raise ValueError(f"Narrative subject must remain unlinked: {spec['name']}")
        else:
            previous_id = state.get("element_ids", {}).get(key)
            previous = next((item for item in scene.get("elements", []) if item.get("id") == previous_id), None)
            if previous and key in previous_subjects and all(
                    previous.get(field, "") == value for field, value in previous_subjects[key].items()):
                if previous.get("asset_id") or previous.get("reference_key"):
                    raise ValueError(f"Narrative subject must remain unlinked before rename: {previous['name']}")
                element = api_json(base_url,
                    f"/api/narrative/stories/{story['id']}/scenes/{scene['id']}/elements/{previous_id}?{query}",
                    "PATCH", spec)
                scene.setdefault("elements", []).append(element)
            elif previous:
                raise ValueError(f"Narrative seed element was edited: {previous.get('name', key)}")
            else:
                element = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes/{scene['id']}/elements?{query}", "POST", spec)
                scene.setdefault("elements", []).append(element)
        element_ids[key] = element["id"]
    state["element_ids"] = element_ids
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    target_specs = {
        "tsaeytte_front": {"title": "Zet 350 Tsaeytte front reference order", "element_ids":
                           [element_ids["tsaeytte"], element_ids["tsaeytte_overskirt"], element_ids["tsaeytte_jewelry_front"]]},
        "tsaeytte_rear": {"title": "Zet 350 Tsaeytte rear reference order", "element_ids":
                          [element_ids["tsaeytte"], element_ids["tsaeytte_jewelry_rear"]]},
        "tsaeytte_necklace_only": {"title": "Zet 350 Tsaeytte rear necklace-only order", "element_ids":
                                    [element_ids["tsaeytte"], element_ids["tsaeytte_necklace_only"]]},
        "tsaeytte_back_head": {"title": "Zet 350 Tsaeytte direct-back Head Edit order", "element_ids":
                               [element_ids["tsaeytte"], element_ids["tsaeytte_ears"]]},
        "syn_front": {"title": "Zet 350 Syn front reference order", "element_ids":
                      [element_ids["syn"], element_ids["syn_boots"]]},
        "syn_rear": {"title": "Zet 350 Syn rear reference order", "element_ids":
                     [element_ids["syn"], element_ids["syn_symbol"]]},
    }
    target_ids = {}
    for key, spec in target_specs.items():
        existing_targets = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes/{scene['id']}/targets?{query}")
        matches = [item for item in existing_targets if item.get("title") == spec["title"]]
        if len(matches) > 1:
            raise ValueError(f"Duplicate Narrative seed target: {spec['title']}")
        if matches:
            target = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes/{scene['id']}/targets/{matches[0]['id']}?{query}")
            expected_narrative = "Exercise template and Inventory reference order without a persisted Character link."
            if (target.get("kind") != "subscene" or target.get("element_ids") != spec["element_ids"]
                    or target.get("narrative") != expected_narrative):
                raise ValueError(f"Narrative reference-order target was edited: {spec['title']}")
        else:
            target = api_json(base_url, f"/api/narrative/stories/{story['id']}/scenes/{scene['id']}/targets?{query}", "POST", {
                "kind": "subscene", **spec,
                "narrative": "Exercise template and Inventory reference order without a persisted Character link.",
            })
        target_ids[key] = target["id"]
    state["targets"] = {
        key: {"target_id": target_ids[key], "workspace": workspace,
              "body_view": body, "head_view": head,
              "costume": costume, "outerwear": outerwear}
        for key, workspace, body, head, costume, outerwear in (
            ("tsaeytte_front", "dressing", "FRONT", "FRONT", "canonical_adventure_gear", "@none"),
            ("tsaeytte_rear", "dressing", "BACK", "BACK", "canonical_adventure_gear", "@none"),
            ("tsaeytte_necklace_only", "dressing", "BACK", "BACK", "canonical_adventure_gear", "@none"),
            ("tsaeytte_back_head", "head-edit", "BACK", "BACK", "@none", "@none"),
            ("syn_front", "dressing", "FRONT", "FRONT", "crop_top_and_skirt", "@none"),
            ("syn_rear", "dressing", "BACK", "BACK", "crop_top_and_skirt", "space_coat"),
        )
    }
    state["subject_links"] = {"tsaeytte": None, "syn": None}
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return {"story_id": story["id"], "scene_id": scene["id"], "targets": list(target_ids)}


def seed(source_library: Path, test_library: Path, base_url: str, dry_run: bool = False) -> dict:
    source_library = source_library.resolve(strict=True)
    test_library = test_library.resolve(strict=True)
    fixture_root = Path(__file__).resolve().parents[2] / "fixtures" / "template-exercise"
    settings = json.loads((fixture_root / "universe-settings.json").read_text(encoding="utf-8"))
    records = read_sources(source_library)
    for item in records:
        for link in item["entity_links"]:
            link["name"] = ENTITY_NAME_REWRITES.get(link["name"], link["name"])
        for membership in item["memberships"]:
            if membership.get("entity_name"):
                membership["entity_name"] = ENTITY_NAME_REWRITES.get(
                    membership["entity_name"], membership["entity_name"]
                )
    listing = api_json(base_url, "/api/universes?show_nsfw=true")
    universes = {item["universe_id"]: item for item in listing["universes"]}
    existing = universes.get(UNIVERSE_ID)
    if existing:
        root = Path(existing.get("storage_path") or (test_library / UNIVERSE_ID)).resolve()
        if not root.is_relative_to(test_library):
            raise ValueError("Test API returned a universe outside the fixed Test library.")
        marker = root / "_state" / "template-exercise-seed.json"
        if not marker.is_file() or json.loads(marker.read_text(encoding="utf-8")) != OWNER:
            raise ValueError(f"Refusing to modify unowned Test universe {UNIVERSE_ID}.")
    elif dry_run:
        root = test_library / UNIVERSE_ID
    else:
        result = api_json(base_url, "/api/universes", "POST", {
            "name": UNIVERSE_ID, "canonical_art_style": settings["canonical_art_style"],
            "environmental_art_style": settings["environmental_art_style"], "nsfw": settings.get("nsfw", False),
        })
        root = Path(result["universe"]["storage_path"]).resolve()
        if not root.is_relative_to(test_library):
            raise ValueError("Test API created the universe outside the fixed Test library.")
        marker = root / "_state" / "template-exercise-seed.json"
        marker.write_text(json.dumps(OWNER, indent=2) + "\n", encoding="utf-8")

    refs = api_json(base_url, "/api/entity-library/logical-references?universe_id=Template%20Exercise")["references"] if existing else []
    current = {item["reference_key"]: item for item in refs}
    entity_records = {}
    for item in records:
        for link in item["entity_links"]:
            key = (link["entity_type"], link["name"])
            entity_records[key] = {"entity_type": key[0], "name": key[1],
                                   "description": link["description"]}
        for member in item["memberships"]:
            if member.get("entity_name") and member.get("entity_type"):
                key = (member["entity_type"], member["entity_name"])
                entity_records[key] = {"entity_type": key[0], "name": key[1],
                                       "description": member.get("entity_description") or ""}
    entity_url = "/api/entity-library/entities?universe_id=Template%20Exercise"
    entity_map = {}
    if not dry_run:
        target_entities = api_json(base_url, entity_url)["entities"]
        for key, definition in sorted(entity_records.items()):
            matches = [entity for entity in target_entities
                       if entity["entity_type"] == key[0] and entity["name"].casefold() == key[1].casefold()]
            if len(matches) > 1:
                raise ValueError(f"Test contains ambiguous source entity: {key[0]}/{key[1]}")
            if matches:
                if matches[0]["description"] != definition["description"]:
                    raise ValueError(f"Test entity conflicts with source metadata: {key[0]}/{key[1]}")
                entity_map[key] = matches[0]["entity_id"]
            else:
                created = api_json(base_url, entity_url, "POST", definition)["entity"]
                entity_map[key] = created["entity_id"]
                target_entities.append(created)
    set_records = {}
    for item in records:
        for membership in item["memberships"]:
            set_records[membership["set_id"]] = membership
    set_map = {}
    if not dry_run:
        target_sets = api_json(base_url, "/api/entity-library/sets?universe_id=Template%20Exercise")["sets"]
        for source_id, definition in sorted(set_records.items()):
            entity_id = entity_map.get((definition.get("entity_type"), definition.get("entity_name"))) if definition.get("entity_name") else ""
            matches = [value for value in target_sets
                       if value["name"].casefold() == definition["name"].casefold()]
            if len(matches) > 1:
                raise ValueError(f"Test contains ambiguous source reference set: {definition['name']}")
            expected = (definition["set_type"], definition["description"], entity_id or None)
            if matches:
                actual = (matches[0]["set_type"], matches[0]["description"], matches[0].get("entity_id") or None)
                if actual != expected:
                    raise ValueError(f"Test reference set conflicts with source metadata: {definition['name']}")
                set_map[source_id] = matches[0]["set_id"]
            else:
                created = api_json(base_url, "/api/entity-library/sets?universe_id=Template%20Exercise", "POST", {
                    "name": definition["name"], "set_type": definition["set_type"],
                    "description": definition["description"], "entity_id": entity_id,
                    "asset_ids": [],
                })["set"]
                set_map[source_id] = created["set_id"]
                target_sets.append(created)
    for item in records:
        prior = current.get(item["reference_key"])
        if prior:
            if prior["status"] != "active":
                raise ValueError(f"Test reference is inactive: {item['reference_key']}")
            asset = api_json(base_url, f"/api/entity-library/assets/{prior['asset_id']}?universe_id=Template%20Exercise")["asset"]
            if asset["checksum"] != item["checksum"] or not set(item["tags"]).issubset(asset.get("tags", [])):
                raise ValueError(f"Test reference conflicts with the source bytes or tags: {item['reference_key']}")
            asset_id = prior["asset_id"]
        else:
            asset_id = ""
        if dry_run:
            continue
        if not asset_id:
            query = urlencode({"universe_id": UNIVERSE_ID, "label": item["label"]})
            request = Request(base_url.rstrip("/") + "/api/entity-library/assets?" + query,
                              data=item["image"].read_bytes(), method="POST",
                              headers={"Content-Type": item["mime_type"] or mimetypes.guess_type(item["image"])[0] or "image/png"})
            try:
                with urlopen(request, timeout=60) as response:
                    asset = json.loads(response.read().decode("utf-8"))["asset"]
            except (HTTPError, URLError) as exc:
                detail = exc.read().decode("utf-8", errors="replace") if isinstance(exc, HTTPError) else str(exc)
                raise RuntimeError(f"Test image import failed for {item['reference_key']}: {detail}") from exc
            asset_id = asset["asset_id"]
            if asset["checksum"] != item["checksum"]:
                raise ValueError(f"Test image bytes changed during import: {item['reference_key']}")
        asset = api_json(base_url, f"/api/entity-library/assets/{asset_id}?universe_id=Template%20Exercise")["asset"]
        entity_links = list(asset.get("entities", []))
        for source_link in item["entity_links"]:
            key = (source_link["entity_type"], source_link["name"])
            entity_id = entity_map[key]
            if source_link.get("variant_name"):
                variants = api_json(base_url, f"/api/entity-library/variants?{urlencode({'universe_id': UNIVERSE_ID, 'entity_id': entity_id})}")["variants"]
                variant_name = source_link["variant_name"]
                variant_type = source_link.get("variant_type") or "version"
                matches = [variant for variant in variants
                           if variant["name"].casefold() == variant_name.casefold()
                           and variant["variant_type"] == variant_type]
                if len(matches) > 1:
                    raise ValueError(f"Test contains ambiguous source variant: {key[1]}/{variant_name}")
                if matches:
                    variant_id = matches[0]["variant_id"]
                else:
                    variant = api_json(base_url, f"/api/entity-library/entities/{entity_id}/variants?universe_id=Template%20Exercise", "POST", {
                        "name": variant_name, "variant_type": variant_type,
                        "description": source_link.get("variant_description") or "",
                    })["variant"]
                    variant_id = variant["variant_id"]
                existing_link = next((value for value in entity_links
                                      if value["entity_id"] == entity_id and value.get("role") == source_link["role"]), {})
                entity_links = [value for value in entity_links
                                if not (value["entity_id"] == entity_id and value.get("role") == source_link["role"])]
                entity_links.append({"entity_id": entity_id, "variant_id": variant_id, "role": source_link["role"]})
            else:
                existing_link = next((value for value in entity_links
                                      if value["entity_id"] == entity_id and value.get("role") == source_link["role"]), {})
                entity_links = [value for value in entity_links
                                if not (value["entity_id"] == entity_id and value.get("role") == source_link["role"])]
                entity_links.append({"entity_id": entity_id, "variant_id": existing_link.get("variant_id"), "role": source_link["role"]})
        set_ids = list(dict.fromkeys([value["set_id"] for value in asset.get("sets", [])]
                                     + [set_map[value["set_id"]] for value in item["memberships"]]))
        api_json(base_url, f"/api/entity-library/assets/{asset_id}?universe_id=Template%20Exercise", "PATCH", {
            "label": item["label"], "tags": item["tags"], "notes": item["notes"],
            "prompt": item["prompt"], "negative_prompt": item["negative_prompt"], "status": "approved",
            "entity_links": entity_links, "set_ids": set_ids,
        })
        for member in item["memberships"]:
            target_set_id = set_map[member["set_id"]]
            query = urlencode({"universe_id": UNIVERSE_ID, "role": member["role"],
                               "sort_order": member["sort_order"]})
            api_json(base_url, f"/api/entity-library/sets/{target_set_id}/assets/{asset_id}?{query}", "POST", {})
        logical = {"reference_key": item["reference_key"], "label": item["label"],
                   "asset_id": asset_id, "status": "active",
                   "set_id": set_map.get(item.get("set_id"))}
        route = ("/api/entity-library/logical-references/" + item["reference_key"]
                 if prior else "/api/entity-library/logical-references")
        method = "PUT" if prior else "POST"
        api_json(base_url, route + "?universe_id=Template%20Exercise", method, logical)

    if dry_run:
        return {"universe_id": UNIVERSE_ID, "dry_run": True, "masters": 5,
                "references": [item["reference_key"] for item in records],
                "narrative_targets": 4}
    changed = stage_templates(source_library, root, fixture_root)
    narrative = stage_narrative(base_url, root)
    universe_route = f"/api/universes/{quote(UNIVERSE_ID, safe='')}"
    universe_detail = api_json(base_url, universe_route)
    role_keys = [str(item.get("key") or "") for item in universe_detail.get("managed_llm_roles", [])]
    role_keys = [key for key in role_keys if key]
    if not role_keys:
        raise ValueError("Test API returned no managed LLM roles for Template Exercise.")
    role_model = str(settings["managed_llm_role_model"])
    api_json(base_url, universe_route, "PATCH", {
        "canonical_art_style": settings["canonical_art_style"],
        "environmental_art_style": settings["environmental_art_style"],
        "nsfw": settings.get("nsfw", False),
        "llm_role_models": {key: role_model for key in role_keys},
    })
    managed_role_count = len(role_keys)
    return {"universe_id": UNIVERSE_ID, "root": str(root), "new_masters": changed,
            "settings": {"canonical_art_style": settings["canonical_art_style"],
                         "environmental_art_style": settings["environmental_art_style"],
                         "managed_llm_role_model": settings["managed_llm_role_model"],
                         "managed_llm_role_count": managed_role_count},
            "references": [item["reference_key"] for item in records], "narrative": narrative}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-library", type=Path, default=Path("E:/Zet/Zet_Library_v5"))
    parser.add_argument("--test-library", type=Path, default=Path("E:/Zet/Zet_Library_Test"))
    parser.add_argument("--api", default="http://127.0.0.1:8082")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    print(json.dumps(seed(args.source_library, args.test_library, args.api, args.dry_run), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
