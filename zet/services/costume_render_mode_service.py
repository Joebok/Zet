"""One input contract for Costume-Dressing rendering, staging and previews."""
from __future__ import annotations

from pathlib import Path
import hashlib

from zet.services.local_image_pipeline_policy import mutate_local_run_state
from zet.services.local_view_reference_service import selected_reference
from zet.services.costume_mode_conditioning_service import MODES


def render_settings(run: dict, view: str) -> dict:
    from zet.services.local_prompt_preview_service import PREDECESSORS
    if view not in run.get("views", []):
        raise ValueError("Unknown Costume-Dressing view.")
    recipe = (run.get("view_reference_recipes") or {}).get(view) or {}
    saved = (run.get("render_settings") or {}).get(view) or {}
    default_source = recipe.get("source_view") or ((run.get("character_progression") or {}).get("back_reference", "BACK_LEFT_3_4")
                                                  if view == "BACK" else PREDECESSORS.get(view, "FRONT"))
    return {"mode": saved.get("mode", "doll-dressing-no-ref" if recipe.get("mode") == "none" and view != "FRONT" else MODES[0]),
            "costume_reference_view": "" if view == "FRONT" else saved.get("costume_reference_view", default_source),
            "revision": int(saved.get("revision", 0))}


def input_reason(run, view, settings=None, *, include_review=True):
    try:
        settings = settings or render_settings(run, view)
        CostumeRenderModeService.validate(run, view, settings)
        if include_review:
            from zet.services.local_character_progression_service import prompt_review_required
            if run.get("character_progression") and prompt_review_required(run):
                return "Analyze and accept the governing prompts first."
        assembly = ((run.get("sources") or {}).get(view) or {}).get("character_assembly") or {}
        image = Path(str(assembly.get("image_path") or ""))
        if not image.is_file() or assembly.get("sha256") and hashlib.sha256(image.read_bytes()).hexdigest() != assembly["sha256"]:
            return f"Original Character-Assembly snapshot for {view} is missing or changed."
        if view != "FRONT" and settings["mode"] != "doll-dressing-no-ref":
            selected_reference(run, view, {"mode": "selected_view", "source_view": settings["costume_reference_view"]})
    except (ValueError, KeyError, OSError) as exc:
        return str(exc)
    return ""


class CostumeRenderModeService:
    def __init__(self, workflow):
        if workflow.pipeline != "costume-dressing":
            raise ValueError("Rendering modes are available only for Costume Dressing.")
        self.workflow = workflow

    @staticmethod
    def validate(run, view, settings):
        mode = settings.get("mode")
        if mode not in MODES or view == "FRONT" and mode != MODES[0]:
            raise ValueError("FRONT supports only Doll-dressing (w/ Ref)." if view == "FRONT" else "Unknown Costume-Dressing rendering mode.")
        source = settings.get("costume_reference_view", "")
        if view != "FRONT" and mode != "doll-dressing-no-ref" and (source == view or source not in run.get("views", [])):
            raise ValueError("Choose a different view in this batch as the costume reference.")

    def reason(self, run, view, settings=None, *, include_review=True):
        return input_reason(run, view, settings, include_review=include_review)

    def save(self, run, view, payload):
        current = render_settings(run, view)
        settings = {"mode": payload.get("mode"), "costume_reference_view": "" if view == "FRONT" else str(payload.get("costume_reference_view") or "").upper(),
                    "revision": current["revision"] + 1}
        self.validate(run, view, settings)
        def update(state):
            from zet.services.local_pipeline_operation_reservation import active_preparation
            if active_preparation(state):
                from zet.services.render_slot_service import RenderSlotConflict
                raise RenderSlotConflict("Another operation is preparing this batch. Wait before changing rendering settings.")
            revision = int(((state.get("render_settings") or {}).get(view) or {}).get("revision", 0))
            if payload.get("expected_revision") != revision:
                raise ValueError("Rendering settings changed; refresh before saving.")
            state.setdefault("render_settings", {})[view] = settings
        mutate_local_run_state(Path(run["root"]), update)
        return settings

    def references(self, run, view, settings=None, *, text_preview=False):
        settings = settings or render_settings(run, view)
        self.validate(run, view, settings)
        assembly = ({"image_path": "declared:character_assembly"} if text_preview
                    else self.workflow.adapter._verify_snapshot_view(run, view)["character_assembly"])
        reference = {"role": "base_costume" if run.get("wizard_outerwear") else "character_assembly", "prompt_role": "edit_base", "path": assembly["image_path"],
                     "view": view, "body_view": view, "head_view": view, "character": run["character"], "phase": run["phase"],
                     "render_mode": assembly.get("render_mode", "draft"),
                     "label": f"Matching Character-Assembly image ({view})"}
        if view == "FRONT" or settings["mode"] == "doll-dressing-no-ref":
            return [reference]
        source_view = settings["costume_reference_view"]
        if text_preview:
            from zet.services.local_view_reference_service import batch_view_reference
            source = batch_view_reference(source_view, view, "declared:batch_view_reference", "declared")
        else:
            source = selected_reference(run, view, {"mode": "selected_view", "source_view": source_view})
        if settings["mode"] != "rotate":
            return [reference, source]
        from zet.services.costume_rotation_service import rotation_instruction
        source.update(role="costume_rotation_source", prompt_role="edit_base", source_view=source_view,
                      label=f"Dressed character to rotate ({source_view})", notes=rotation_instruction(source_view, view))
        reference.update(prompt_role="layout_reference", label=f"Target orientation only ({view})",
                         ignore=["fitment clothing", "bare feet", "rendering details"])
        return [source, reference]

    def prepare(self, run, view, directory, *, settings=None, output_dir=None, reuse_saved_prompt=False):
        from zet.services.render_slot_service import frozen_input, _rebind_mode_references
        import json
        settings = settings or render_settings(run, view)
        reason = self.reason(run, view, settings, include_review=False)
        if reason:
            raise ValueError(reason)
        references = self.references(run, view, settings)
        output = Path(output_dir or Path(directory) / "prompt")
        prompt = output / "Final_Image_Prompt.md"
        manifest = output / "dependency_manifest.json"
        revision = ""
        provenance_path = output / "Costume_Prompt_Provenance.json"
        try:
            provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            provenance = {}
        can_reuse = (reuse_saved_prompt and prompt.is_file()
                     and provenance.get("template_revision_id") == revision
                     and provenance.get("rendering_mode") == settings["mode"])
        if can_reuse:
            if not manifest.is_file():
                raise ValueError("Saved costume prompt has no reference bindings. Recompile the prompt.")
            resources = json.loads(manifest.read_text(encoding="utf-8")).get("resources")
            if not isinstance(resources, list):
                raise ValueError("Saved costume prompt has invalid reference bindings. Recompile the prompt.")
            refs = _rebind_mode_references(resources, references,
                {"character_assembly", "batch_view_reference", "costume_rotation_source"})
            compiled = {}
        else:
            compiled = self.workflow.adapter._compile(run, view, references, output_dir=output, render_mode=settings["mode"])
            prompt = Path(compiled["final_prompt"])
            refs = compiled["reference_files"]
            output.mkdir(parents=True, exist_ok=True)
            from zet.services.atomic_file_service import write_json_atomic
            write_json_atomic(provenance_path, {"version": 1, "template_revision_id": revision,
                                                "rendering_mode": settings["mode"]})
        saved = frozen_input(Path(directory) / "inputs", prompt.read_text(encoding="utf-8"), refs, self.workflow.adapter.definition["preset"])
        source_hashes = output / "Prompt_Source_Hashes.json"
        if source_hashes.is_file():
            from zet.services.library_reference_service import read_library_json, pipeline_library_root_for_path
            saved["template_sources"] = read_library_json(source_hashes, pipeline_library_root_for_path(run["root"])).get("sources", [])
        from zet.services.local_render_backend_service import LocalRenderBackendService
        saved["render_profile"] = LocalRenderBackendService(self.workflow.app.config.state_file(self.workflow.project_root, "Local_Render_Presets.json"),
            config=self.workflow.app.config).preset(saved["preset"])
        saved.update(render_settings=settings, rendering_mode=settings["mode"],
                     template_revision_id=revision, compiler_facts=compiled.get("packet_facts", {}))
        return saved
