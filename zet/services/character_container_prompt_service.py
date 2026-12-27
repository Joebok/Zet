"""Compile one character Asset view without creating or reading a legacy run."""
from pathlib import Path
import re
from uuid import uuid4


class CharacterContainerPromptService:
    COMPILERS = {
        "body-reference": ("Scripts.Run_Body_Reference_Jobs", "compile_body_reference_job"),
        "head-image-edit": ("Scripts.Run_Head_Image_Edit_Jobs", "compile_head_image_edit_job"),
        "character-assembly": ("Scripts.Run_Character_Assembly_Jobs", "compile_character_assembly_job"),
        "costume-dressing": ("Scripts.Run_Costume_Dressing_Jobs", "compile_costume_dressing_job"),
    }

    def __init__(self, app, project_root: str | Path):
        self.app = app
        self.project_root = Path(project_root).resolve()

    @staticmethod
    def _review_requirements(compiled_sections: str) -> str:
        header, separator, body = compiled_sections.partition("\n---\n")
        if not separator:
            return ""
        included_header = header.split("## Missing Optional Sections", 1)[0]
        included = set(re.findall(r"(?m)^- ([A-Z][A-Z0-9_]*)\s*$", included_header))
        blocks = list(re.finditer(r"(?m)^# ([A-Z][A-Z0-9_]*)\s*$", body))
        excluded = {"LOCAL_CHARACTER_ASSEMBLY_REFERENCE_GUIDANCE", "LOCAL_COSTUME_REFERENCE_GUIDANCE"}
        requirements = []
        for index, match in enumerate(blocks):
            name = match.group(1)
            if name not in included or name in excluded:
                continue
            end = blocks[index + 1].start() if index + 1 < len(blocks) else len(body)
            text = body[match.end():end].strip()
            if text:
                requirements.append(f"# {name}\n\n{text}")
        return "\n\n".join(requirements)

    def compile(self, scope: dict, view: str, output_dir: str | Path,
                references: list[dict], *, apply_phase_change: bool = False,
                assembly_style_mode: str = "", render_mode: str = "draft",
                costume_settings: dict | None = None) -> dict:
        pipeline = scope["pipeline"]
        if view not in scope["views"]:
            raise ValueError("Choose a view in this Asset Container.")
        try:
            module_name, compiler_name = self.COMPILERS[pipeline]
        except KeyError as exc:
            raise ValueError("Unsupported character Asset pipeline.") from exc
        from importlib import import_module
        compiler = getattr(import_module(module_name), compiler_name)
        library_root = Path(self.app.config.base_library_path).resolve()
        normalized_references = []
        for index, reference in enumerate(references):
            source = Path(str(reference.get("path") or "")).resolve()
            if not source.is_relative_to(library_root) or not source.is_file():
                raise ValueError("A selected prompt reference is unavailable in this universe.")
            normalized_references.append({**reference, "path": str(source),
                                          "image_index": index + 1})
        character_template = (Path(self.app.config.base_character_path) /
                              scope["character"] / scope["phase"] / "Character.md")
        if not character_template.is_file():
            raise ValueError("The current character master is unavailable for a new prompt.")
        directory = Path(output_dir).resolve()
        if not directory.is_relative_to(library_root):
            raise ValueError("Prompt compilation must stay inside the selected universe library.")
        directory.mkdir(parents=True, exist_ok=True)
        job = {
            "Job": f"Container_{uuid4().hex}", "Task": pipeline,
            "Character": scope["character"], "Phase": scope["phase"],
            "Body View": view, "Head View": view,
            "Template Path": str(character_template), "Output Directory": str(directory),
            "Reference Files": normalized_references,
            "Apply Phase Change": apply_phase_change,
            "Assembly Style Mode": assembly_style_mode,
        }
        if pipeline == "costume-dressing":
            settings = costume_settings or {}
            job["Rendering Mode"] = settings.get("mode", "doll-dressing-ref")
            if job["Rendering Mode"] == "rotate":
                job["Rotation"] = True
            templates = self.app.costume_service.list_costumes(
                scope["character"], scope["phase"], include_asset_counts=False)
            costume = next(item for item in templates if item.slug == scope["costume"])
            job.update(Costume=costume.name, **{"Costume Path": costume.path})
            if scope.get("outerwear"):
                layer = next(item for item in templates if item.slug == scope["outerwear"])
                job["Outerwear Path"] = layer.path
                job["Outerwear"] = layer.name
        if pipeline == "body-reference":
            from Scripts.Run_Body_Reference_Jobs import compile_body_reference_job
            compiled = compile_body_reference_job(job, self.project_root, pipeline_mode="local",
                universe_root=self.app.config.base_library_path)
            from zet.services.local_body_reference_service import LocalBodyReferenceService
            prompt = Path(compiled["final_prompt"]).read_text(encoding="utf-8")
            prompt = LocalBodyReferenceService._qwen_prompt(prompt, view, anchor=bool(normalized_references),
                anchor_view=normalized_references[0]["view"] if normalized_references else "FRONT")
        else:
            compile_options = {"pipeline_mode": "local", "universe_root": self.app.config.base_library_path}
            if pipeline == "character-assembly":
                compile_options["resolve_local_inventory_references"] = True
            if pipeline == "costume-dressing":
                compile_options["render_mode"] = job["Rendering Mode"]
                compile_options["rotation"] = job["Rendering Mode"] == "rotate"
            compiled = compiler(job, self.project_root, **compile_options)
            prompt = Path(compiled["final_prompt"]).read_text(encoding="utf-8")
        compiled_references = [dict(item) for item in compiled.get("reference_files", normalized_references)]
        compiled_sections_path = Path(compiled.get("compiled_sections") or "")
        review_requirements = ""
        if compiled_sections_path.is_file():
            compiled_sections = compiled_sections_path.read_text(encoding="utf-8")
            review_requirements = self._review_requirements(compiled_sections)
        from zet.services.template_source_service import template_source_hash
        template_paths = [character_template]
        if pipeline == "costume-dressing":
            template_paths.append(Path(job["Outerwear Path"] if job.get("Outerwear Path") else job["Costume Path"]))
        template_sources = [{"source_path": str(path), "sha256": template_source_hash(path)} for path in template_paths]
        return {"view": view, "prompt": prompt, "template_sources": template_sources,
                "review_requirements": review_requirements,
                "reference_inputs": compiled_references,
                "template_revision_id": compiled.get("template_revision_id", ""),
                "source_map_path": str(Path(compiled["final_prompt"]).with_name("Prompt_Source_Map.json"))}
