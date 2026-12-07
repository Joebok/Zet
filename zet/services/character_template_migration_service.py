"""Reviewed, recoverable migration of current character/costume masters only."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from Scripts.Compile_Character_Template import TemplateCompileError
from zet.services.atomic_file_service import write_bytes_atomic, write_json_atomic
from zet.services.character_template_layout_service import consolidate
from zet.services.workflow_storage import file_lock


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def masters(root):
    root = Path(root).resolve(strict=True)
    for universe in sorted(root.iterdir()):
        characters = universe / "Characters"
        if not characters.is_dir():
            continue
        for character in sorted(characters.iterdir()):
            if not character.is_dir():
                continue
            for phase in sorted(character.iterdir()):
                if not phase.is_dir():
                    continue
                for path in sorted(phase.iterdir()):
                    if path.is_file() and (path.name == "Character.md" or path.match("Costume_*.md")):
                        if not path.resolve().is_relative_to(root) or any(p.is_symlink() for p in (universe, characters, character, phase, path)):
                            raise ValueError(f"Linked/foreign master needs manual review: {path}")
                        yield path


def proposed_bytes(raw, migration="grouped-roles"):
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n")
    if migration == "head-edit-description":
        from zet.services.character_template_layout_service import migrate_head_edit_description
        updated = migrate_head_edit_description(text)
    elif migration == "grouped-roles":
        updated = consolidate(text)
    else:
        raise ValueError(f"Unsupported character-template migration: {migration}")
    newline = "\r\n" if b"\r\n" in raw else "\n"
    result = updated.replace("\n", newline).encode("utf-8")
    return (b"\xef\xbb\xbf" if bom else b"") + result


def compare_roles(before, after):
    from Scripts.Compile_Character_Template import parse_template_sections_with_sources
    from zet.services.view_conditioning_service import condition_sections, ViewContext, VIEW_ORDER
    original, sources = parse_template_sections_with_sources(before, "before.md")
    updated, mapped = parse_template_sections_with_sources(after, "after.md")
    # Optional missing roles may become explicitly empty, but no existing role may disappear.
    if any(updated.get(k) != v for k, v in original.items()) or any(v for k, v in updated.items() if k not in original):
        raise ValueError("Logical instruction content changed")
    for view in VIEW_ORDER:
        for mode in (None, "doll-dressing-ref", "doll-dressing-no-ref", "rotate"):
            a = condition_sections(original, sources, ViewContext(view, view, render_mode=mode))[0]
            b = condition_sections(updated, mapped, ViewContext(view, view, render_mode=mode))[0]
            if {k: v for k, v in a.items() if v.strip()} != {k: v for k, v in b.items() if v.strip()}:
                raise ValueError(f"Instruction applicability changed for {view}/{mode}")


def report(root, directory, migration="grouped-roles"):
    root, directory = Path(root).resolve(strict=True), Path(directory).resolve()
    if directory.is_relative_to(root):
        raise ValueError("Store migration evidence outside the target library")
    directory.mkdir(parents=True, exist_ok=False)
    rows = []
    targets = (path for path in masters(root) if migration == "grouped-roles" or path.name == "Character.md")
    for path in targets:
        raw = path.read_bytes()
        relative = path.relative_to(root).as_posix()
        row = {"path": relative, "before": digest(raw)}
        try:
            proposed = proposed_bytes(raw, migration)
            if migration == "grouped-roles":
                compare_roles(raw.decode("utf-8-sig").replace("\r\n", "\n"), proposed.decode("utf-8-sig").replace("\r\n", "\n"))
            row.update(after=digest(proposed), status="unchanged" if raw == proposed else "ready")
            for folder, contents in (("backup", raw), ("proposed", proposed)):
                destination = directory / folder / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                write_bytes_atomic(destination, contents)
            import difflib
            diff = "".join(difflib.unified_diff(raw.decode("utf-8-sig").splitlines(True), proposed.decode("utf-8-sig").splitlines(True), fromfile=relative, tofile=relative))
            diff_path = directory / "diffs" / (relative + ".diff")
            diff_path.parent.mkdir(parents=True, exist_ok=True)
            write_bytes_atomic(diff_path, diff.encode("utf-8"))
        except (ValueError, OSError, TemplateCompileError) as exc:
            row.update(status="blocked", error=str(exc))
        rows.append(row)
    record = {"version": 1, "migration": migration, "migration_version": 1,
              "root": str(root), "files": rows}
    write_json_atomic(directory / "manifest.json", record)
    return record


def apply(directory, *, root, approved_hash, runtime_state, queue_root, compatible_runtime, writers_quiesced=False, restore=False):
    directory, root = Path(directory).resolve(strict=True), Path(root).resolve(strict=True)
    manifest_path = directory / "manifest.json"
    raw = manifest_path.read_bytes()
    if digest(raw) != approved_hash:
        raise ValueError("Reviewed manifest digest does not match")
    record = json.loads(raw)
    if record.get("version") != 1 or record["root"] != str(root) or not compatible_runtime or not writers_quiesced or not runtime_state or not queue_root:
        raise ValueError("Confirm the target root, compatible runtime, quiesced writers and template writer lock paths")
    migration = record.get("migration", "grouped-roles")
    if migration not in {"grouped-roles", "head-edit-description"} or record.get("migration_version", 1) != 1:
        raise ValueError("Unsupported or mismatched character-template migration version")
    if any(row["status"] == "blocked" for row in record["files"]):
        raise ValueError("Resolve all blocked masters before applying")
    from contextlib import ExitStack
    with ExitStack() as stack:
        from zet.services.template_publication_core import change_lock
        stack.enter_context(change_lock(Path(runtime_state)))
        stack.enter_context(file_lock(Path(queue_root) / "template_promotion.lock"))
        rows = record["files"]
        current = {p.relative_to(root).as_posix() for p in masters(root)
                   if record.get("migration", "grouped-roles") == "grouped-roles" or p.name == "Character.md"}
        if current != {r["path"] for r in rows}:
            raise ValueError("Current-master inventory changed; prepare a new report")
        staged = []
        for row in rows:
            relative = Path(row["path"])
            target = (root / relative).resolve()
            if relative.is_absolute() or not target.is_relative_to(root):
                raise ValueError("Manifest path leaves target library")
            backup = (directory / "backup" / relative).read_bytes()
            proposed = (directory / "proposed" / relative).read_bytes()
            if digest(backup) != row["before"] or digest(proposed) != row["after"]:
                raise ValueError(f"Backup/proposed verification failed: {relative}")
            if digest(target.read_bytes()) not in {row["before"], row["after"]}:
                raise ValueError(f"Master changed after review: {relative}")
            staged.append((target, backup if restore else proposed))
        journal_path = directory / "journal.json"
        journal = {"manifest": approved_hash, "action": "restore" if restore else "apply", "completed": []}
        write_json_atomic(journal_path, journal)
        for target, contents in staged:
            # Recheck at the write boundary even while the cooperating writers are locked.
            row = next(r for r in rows if r["path"] == target.relative_to(root).as_posix())
            if digest(target.read_bytes()) not in {row["before"], row["after"]}:
                raise ValueError(f"Master changed during migration: {target}")
            if target.read_bytes() != contents:
                write_bytes_atomic(target, contents)
            if target.read_bytes() != contents:
                raise ValueError(f"Write verification failed: {target}")
            journal["completed"].append(row["path"])
            write_json_atomic(journal_path, journal)
        return journal
