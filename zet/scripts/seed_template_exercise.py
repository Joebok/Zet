"""Seed the fixed Zet Test Template Exercise universe without loading runtime config."""
from __future__ import annotations

import argparse
import hashlib
import json
import mimetypes
from pathlib import Path
import shutil
import sqlite3
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


UNIVERSE_ID = "Template Exercise"
OWNER = {"seed_owner": "zet-350-template-exercise", "seed_version": 1}
CASES = (
    ("Moonsea", "Tsaeytte", ("Character.md", "Costume_Canonical_Adventure_Gear.md")),
    ("Space", "Syn", ("Character.md", "Costume_Crop_Top_and_Skirt.md", "Costume_Space_Coat.md")),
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
                    """SELECT lr.reference_key,lr.label,a.asset_id,a.file_name,a.mime_type,a.checksum,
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
                records.append({**dict(row), "source_universe": universe, "image": image,
                                "tags": sorted(set(tags + [key]))})
    return records


def stage_templates(source_library: Path, target_root: Path, fixture_root: Path) -> list[str]:
    changed = []
    manifest_path = target_root / "_state" / "template-exercise-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {"files": {}}
    owned = manifest.get("files", {})

    def publish(source: Path, target: Path) -> None:
        relative = target.relative_to(target_root).as_posix()
        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        if target.exists():
            current_hash = hashlib.sha256(target.read_bytes()).hexdigest()
            if current_hash != source_hash and owned.get(relative) != current_hash:
                raise ValueError(f"Refusing to overwrite changed Test master: {target}")
            if current_hash == source_hash:
                owned[relative] = current_hash
                return
        shutil.copy2(source, target)
        owned[relative] = source_hash
        changed.append(str(target))

    for universe, character, filenames in CASES:
        source_dir = source_library / universe / "Characters" / character / "Adult"
        target_dir = target_root / "Characters" / character / "Adult"
        target_dir.mkdir(parents=True, exist_ok=True)
        for filename in filenames:
            source = source_dir / filename
            target = target_dir / filename
            if not source.is_file():
                raise ValueError(f"Source master is missing: {source}")
            publish(source, target)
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


def seed(source_library: Path, test_library: Path, base_url: str, dry_run: bool = False) -> dict:
    source_library = source_library.resolve(strict=True)
    test_library = test_library.resolve(strict=True)
    records = read_sources(source_library)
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
            "name": UNIVERSE_ID, "canonical_art_style": "Graphic novel illustration",
            "environmental_art_style": "", "nsfw": False,
        })
        root = Path(result["universe"]["storage_path"]).resolve()
        if not root.is_relative_to(test_library):
            raise ValueError("Test API created the universe outside the fixed Test library.")
        marker = root / "_state" / "template-exercise-seed.json"
        marker.write_text(json.dumps(OWNER, indent=2) + "\n", encoding="utf-8")

    refs = api_json(base_url, "/api/entity-library/logical-references?universe_id=Template%20Exercise")["references"] if existing else []
    current = {item["reference_key"]: item for item in refs}
    for item in records:
        prior = current.get(item["reference_key"])
        if prior:
            if prior["status"] != "active":
                raise ValueError(f"Test reference is inactive: {item['reference_key']}")
            asset = api_json(base_url, f"/api/entity-library/assets/{prior['asset_id']}?universe_id=Template%20Exercise")["asset"]
            if asset["checksum"] != item["checksum"] or not set(item["tags"]).issubset(asset.get("tags", [])):
                raise ValueError(f"Test reference conflicts with the source bytes or tags: {item['reference_key']}")
            continue
        if dry_run:
            continue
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
        if asset["checksum"] != item["checksum"]:
            raise ValueError(f"Test image bytes changed during import: {item['reference_key']}")
        api_json(base_url, f"/api/entity-library/assets/{asset['asset_id']}?universe_id=Template%20Exercise", "PATCH", {
            "label": item["label"], "tags": item["tags"], "notes": item["notes"],
            "prompt": item["prompt"], "negative_prompt": item["negative_prompt"], "status": "approved",
        })
        api_json(base_url, "/api/entity-library/logical-references?universe_id=Template%20Exercise", "POST", {
            "reference_key": item["reference_key"], "label": item["label"],
            "asset_id": asset["asset_id"], "status": "active",
        })

    if dry_run:
        return {"universe_id": UNIVERSE_ID, "dry_run": True, "masters": 5,
                "references": [item["reference_key"] for item in records]}
    fixture_root = Path(__file__).resolve().parents[2] / "fixtures" / "template-exercise"
    changed = stage_templates(source_library, root, fixture_root)
    return {"universe_id": UNIVERSE_ID, "root": str(root), "new_masters": changed,
            "references": [item["reference_key"] for item in records]}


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
