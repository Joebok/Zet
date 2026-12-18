from __future__ import annotations

from datetime import datetime
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
from typing import Any


class SourceEditorService:
    def __init__(self, zet_app: Any, project_root: str | Path):
        self.zet_app = zet_app
        self.project_root = Path(project_root).resolve()

    def _editor_tools(self):
        from Scripts.Compile_Character_Template import MARKER_RE
        from Scripts.Template_Section_Editor import save_template_sections

        return MARKER_RE, save_template_sections

    def template_kind(self, path: Path) -> str | None:
        """Recognize canonical phase templates by ownership, never client editor type."""
        name = path.name.casefold()
        kind = "character" if name == "character.md" else "costume" if name.startswith("costume_") and path.suffix.casefold() == ".md" else None
        if name == "template.md":
            library = Path(self.zet_app.config.base_library_path).resolve()
            try:
                relative = path.resolve().relative_to(library / "_state" / "FittingRooms")
                room_universe, *_rest, fits, fit_id, filename = relative.parts
                from urllib.parse import unquote
                room_universe = unquote(room_universe)
                record_path = path.resolve().parent / "fit.json"
                record = json.loads(record_path.read_text(encoding="utf-8"))
                if (fits == "fits" and filename.casefold() == "template.md"
                        and record.get("fit_id") == fit_id
                        and record.get("scope", {}).get("universe_id") == room_universe
                        and record.get("scope", {}).get("universe_id") == self.zet_app.universe_id):
                    return "costume"
            except (ValueError, OSError, json.JSONDecodeError):
                pass
        if kind:
            root = Path(self.zet_app.config.base_character_path).resolve()
            if not path.is_relative_to(root) or len(path.relative_to(root).parts) != 3:
                raise ValueError("Template must belong to a character phase in the selected universe.")
            # Reapply the common browser confinement rule, including nested universes.
            self.zet_app.path_service.resolve_served_path(str(path))
        return kind

    @staticmethod
    def _master(path: Path) -> tuple[bytes, str, str]:
        raw = path.read_bytes()
        return raw, raw.decode("utf-8").replace("\r\n", "\n"), hashlib.sha256(raw).hexdigest()

    def inspect(self, payload: dict[str, Any], *, diff: bool = False) -> dict[str, Any]:
        path = self.resolve_path(str(payload.get("path") or ""))
        kind = self.template_kind(path)
        if not kind:
            raise ValueError("Analysis is available for character and costume templates only.")
        from zet.services.template_formatting_service import normalize_newlines
        text = normalize_newlines(str(payload.get("text") or ""))
        from zet.services.template_validation_service import TemplateValidationService
        result = {"path": str(path), "draft_revision": payload.get("draft_revision"),
                  **TemplateValidationService(self.zet_app).analyze(path, text, kind)}
        if diff:
            from zet.services.local_template_revision_service import template_diff_rows
            _, master, revision = self._master(path)
            result.update(master_revision=revision, rows=template_diff_rows(master, text),
                          conflict=revision != payload.get("master_revision"),
                          final_newline_change=("added" if text.endswith("\n") else "removed")
                          if master.endswith("\n") != text.endswith("\n") else None)
        return result

    def resolve_path(self, path: str) -> Path:
        requested = self.zet_app.path_service.resolve_path(path)
        if not requested.is_absolute():
            requested = self.project_root / requested
        resolved = requested.resolve()
        library_root = Path(self.zet_app.config.base_library_path).resolve()
        try:
            if not resolved.is_relative_to(library_root):
                resolved.relative_to(self.project_root)
        except ValueError as exc:
            raise ValueError("Source path must be inside the Zet project or configured library.") from exc
        if not resolved.is_file():
            raise FileNotFoundError(f"Source file not found: {path}")
        return resolved

    @staticmethod
    def _pointer_parts(pointer: str) -> list[str]:
        raw = str(pointer or "").strip()
        if not raw.startswith("/"):
            raise ValueError("JSON pointer must start with '/'.")
        return [part.replace("~1", "/").replace("~0", "~") for part in raw.split("/")[1:]]

    def _get_pointer(self, data: Any, pointer: str) -> Any:
        item = data
        for part in self._pointer_parts(pointer):
            item = item[int(part)] if isinstance(item, list) else item[part]
        return item

    def _set_pointer(self, data: Any, pointer: str, value: Any) -> None:
        parts = self._pointer_parts(pointer)
        if not parts:
            raise ValueError("Cannot replace the whole JSON document here.")
        item = data
        for part in parts[:-1]:
            item = item[int(part)] if isinstance(item, list) else item[part]
        last = parts[-1]
        if isinstance(item, list):
            item[int(last)] = value
        elif isinstance(item, dict):
            item[last] = value
        else:
            raise ValueError("JSON pointer does not reference an editable field.")

    def _extract_section(self, path: Path, section_name: str) -> tuple[str, int | None, int | None]:
        marker_re, _ = self._editor_tools()
        text = path.read_text(encoding="utf-8")
        from Scripts.Compile_Character_Template import parse_template_sections_with_sources
        sections, sources = parse_template_sections_with_sources(text, path)
        if sources.get(section_name, {}).get("physical_section"):
            source = sources[section_name]
            return sections[section_name], source["start_line"], source["end_line"]
        open_name = None
        content_start = 0
        start_line = None
        for marker in marker_re.finditer(text):
            kind, name = marker.group(1), marker.group(2)
            if kind == "BEGIN":
                open_name = name
                content_start = marker.end()
                start_line = text.count("\n", 0, content_start) + 1
                continue
            if open_name == section_name and kind == "END" and name == section_name:
                end_line = text.count("\n", 0, marker.start()) + 1
                return text[content_start:marker.start()].strip("\n"), start_line, end_line
            open_name = None
        raise FileNotFoundError(f"Section not found: {section_name}")

    def load(self, source: dict[str, Any]) -> dict[str, Any]:
        kind = str(source.get("source_kind") or "")
        path = self.resolve_path(str(source.get("source_path") or ""))
        section = str(source.get("section_name") or "")
        pointer = str(source.get("json_pointer") or "")
        template_kind = self.template_kind(path)
        template_detail = {}
        if template_kind:
            _, text, revision = self._master(path)
            from zet.services.template_validation_service import TemplateValidationService
            template_detail = {"template_kind": template_kind, "master_revision": revision,
                               **TemplateValidationService(self.zet_app).analyze(path, text, template_kind)}
            start_line = next((i for i, line in enumerate(text.splitlines(), 1)
                               if section and f"ZET:BEGIN {section}" in line), None)
            if section and not template_detail["diagnostics"]:
                from Scripts.Compile_Character_Template import parse_template_sections_with_sources
                _, sources = parse_template_sections_with_sources(text, path)
                start_line = sources.get(section, {}).get("start_line", start_line)
            end_line = None
            section = pointer = ""
            editor_type = "markdown_file"
        warning = "Shared template edits can affect multiple characters and phases." if kind == "shared_template_section" else ""
        if template_kind:
            pass
        elif section:
            text, start_line, end_line = self._extract_section(path, section)
            editor_type = "markdown_section"
        elif pointer:
            data = json.loads(path.read_text(encoding="utf-8"))
            text = self._get_pointer(data, pointer)
            if isinstance(text, (list, dict)):
                text = json.dumps(text, indent=2, ensure_ascii=False)
            editor_type = "json_field"
            start_line = end_line = None
        else:
            text = path.read_text(encoding="utf-8")
            editor_type = "markdown_file"
            start_line = end_line = None
        return {
            "source": source,
            "editor_type": editor_type,
            "path": str(path),
            "section_name": section or None,
            "json_pointer": pointer or None,
            "text": str(text),
            "start_line": start_line,
            "end_line": end_line,
            "warning": warning,
            **template_detail,
        }

    def save(self, payload: dict[str, Any]) -> dict[str, Any]:
        from zet.services.image_usage_service import usage_mutation
        path = self.resolve_path(str(payload.get("path") or ""))
        if self.template_kind(path):
            return self._save_template(path, payload)
        with usage_mutation(self.zet_app.path_service, path):
            return self._save(payload)

    def _save_template(self, path: Path, payload: dict[str, Any]) -> dict[str, Any]:
        from zet.services.atomic_file_service import write_bytes_atomic
        from zet.services.template_formatting_service import format_template, template_bytes
        from zet.services.image_usage_service import usage_mutation
        from zet.services.template_publication_core import change_lock
        from zet.services.workflow_storage import file_lock
        from zet.services.template_validation_service import TemplateValidationService

        runtime = self.zet_app.config.runtime_root
        fence = change_lock(Path(runtime) / "state") if runtime else nullcontext()
        from zet.services.character_template_layout_service import consolidate
        from Scripts.Compile_Character_Template import TemplateCompileError
        text = format_template(str(payload.get("text") or ""))
        with fence, file_lock(Path(self.zet_app.config.base_ai_queue_path) / "template_promotion.lock"):
            kind = self.template_kind(self.resolve_path(str(path)))
            raw, master, revision = self._master(path)
            if payload.get("master_revision") != revision:
                return {"status": "CONFLICT", "message": "Master changed on disk. Your edits are retained. Review the diff or reload the master before saving."}
            analysis = TemplateValidationService(self.zet_app).analyze(path, text, kind)
            if analysis["diagnostics"]:
                return {"status": "INVALID", **analysis}
            try:
                text = consolidate(text)
            except (ValueError, TemplateCompileError) as exc:
                return {"status": "INVALID", "diagnostics": [{"code": "INVALID_TEMPLATE_LAYOUT", "message": str(exc)}]}
            analysis = TemplateValidationService(self.zet_app).analyze(path, text, kind)
            if analysis["diagnostics"]:
                return {"status": "INVALID", **analysis}
            # Validate before usage bookkeeping; failed validation must not mutate sources.
            with usage_mutation(self.zet_app.path_service, path):
                if self._master(path)[2] != revision:
                    return {"status": "CONFLICT", "message": "Master changed while validating. Your edits are retained."}
                changed = text != master or raw != template_bytes(text)
                if changed:
                    write_bytes_atomic(path, template_bytes(text))
                result = {"status": "SAVED", "path": str(path), "editor_type": "markdown_file",
                          "master_revision": self._master(path)[2], "text": text}
            self._record(payload, result)
            if changed and kind == "costume":
                library = Path(self.zet_app.config.base_library_path).resolve()
                try:
                    relative = path.resolve().relative_to(library / "_state" / "FittingRooms")
                    room_universe, *_rest, fits, fit_id, filename = relative.parts
                    fit_record = json.loads((path.parent / "fit.json").read_text(encoding="utf-8"))
                    if fits == "fits" and filename.casefold() == "template.md" and fit_record.get("fit_id") == fit_id:
                        from zet.services.todo_service import TodoService
                        scope = fit_record.get("scope", {})
                        TodoService(self.zet_app).clear_owner(f"fit-template-edit:{fit_id}:{result['master_revision']}",
                            universe_id=self.zet_app.universe_id, character=scope.get("character"),
                            phase=scope.get("phase"), costume=scope.get("costume"),
                            outerwear=scope.get("outerwear", ""), fit_id=fit_id)
                        return result
                except (ValueError, OSError, json.JSONDecodeError):
                    pass
                try:
                    character, phase = path.resolve().relative_to(
                        Path(self.zet_app.config.base_character_path).resolve()).parts[:2]
                    costume = path.stem.removeprefix("Costume_")
                    from zet.services.todo_service import TodoService
                    TodoService(self.zet_app).clear_owner(
                        f"template-edit:{path}:{result['master_revision']}",
                        character=character, phase=phase, costume=costume)
                except (ValueError, IndexError):
                    pass
            return result

    def _save(self, payload: dict[str, Any]) -> dict[str, Any]:
        path = self.resolve_path(str(payload.get("path") or ""))
        editor_type = str(payload.get("editor_type") or "")
        text = str(payload.get("text") or "")
        if editor_type == "markdown_section":
            section = str(payload.get("section_name") or "")
            if not section:
                raise ValueError("Missing section name.")
            _, save_template_sections = self._editor_tools()
            save_template_sections(path, {section: text}, [section])
        elif editor_type == "json_field":
            pointer = str(payload.get("json_pointer") or "")
            data = json.loads(path.read_text(encoding="utf-8"))
            current = self._get_pointer(data, pointer)
            value: Any = text
            if isinstance(current, list):
                value = [line.strip() for line in text.splitlines() if line.strip()]
            elif isinstance(current, (int, float, bool, dict)):
                value = json.loads(text)
            self._set_pointer(data, pointer, value)
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        elif editor_type == "markdown_file":
            path.write_text(text, encoding="utf-8")
        else:
            raise ValueError(f"Unsupported editor type: {editor_type}")
        result = {"status": "SAVED", "path": str(path), "editor_type": editor_type}
        self._record(payload, result)
        return result

    def _record(self, payload: dict[str, Any], result: dict[str, Any]) -> None:
        log_dir = self.project_root / "Logs"
        log_dir.mkdir(exist_ok=True)
        entry = {
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "path": result.get("path"),
            "editor_type": result.get("editor_type"),
            "section_name": payload.get("section_name"),
            "json_pointer": payload.get("json_pointer"),
            "text_length": len(str(payload.get("text") or "")),
        }
        with (log_dir / "Source_Edits.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
