from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import re

from zet.repositories.asset_repository import AssetRepository, AssetRepositoryError
from zet.repositories.pipeline_repository import PipelineRepository, MissingPipelinesError
from zet.services.local_render_policy import SCENE_PROFILE, require_qwen_profile
from zet.services.config_service import Config, ConfigService


class PipelineControlServiceError(Exception):
    pass


@dataclass(frozen=True)
class AutomationSettings:
    local_render_preset: str
    local_render_positive_prompt_globals: str
    local_render_negative_prompt_globals: str
    local_render_use_forge_couple: bool
    local_render_checkpoint: str
    ai_harvest_auto_enabled: bool
    ai_harvest_interval_seconds: int
    render_backend: str
    ai_proxy_http_base_url: str = ""
    downtime_morning: str = "05:00"
    downtime_bedtime: str = "21:00"
    downtime_final_render_runtime_minutes: float = 6
    downtime_draft_render_runtime_minutes: float = 1
    downtime_waking_max_minutes: float = 60
    downtime_enabled: bool = False
    downtime_quality: str = "final"
    ai_harvest_downtime_idle_minutes: int = 30
    draft_target_pixels: int = 1048576
    final_target_pixels: int = 4194304
    local_render_backend: str = "comfyui"
    stable_matrix_profile: str = ""
    stable_matrix_positive_prompt_globals: str = ""
    stable_matrix_negative_prompt_globals: str = ""
    stable_matrix_use_forge_couple: bool | None = None
    stable_matrix_checkpoint: str = ""
    comfyui_profile: str = SCENE_PROFILE
    comfyui_server_url: str = "http://127.0.0.1:8188"
    comfyui_checkpoint: str = ""
    comfyui_positive_prompt_globals: str = ""
    comfyui_negative_prompt_globals: str = ""
    comfyui_poll_seconds: float = 1.0
    comfyui_timeout_seconds: float = 300.0
    ai_asset_workflow_model: str = "general:latest"
    codex_default_model: str = "gpt-6-luna"
    ai_narrative_scene_model: str = "codex:gpt-6-luna"
    llm_role_models: dict[str, str] = field(default_factory=dict)
    prompt_condense_model: str = "general:latest"
    ai_prompt_analysis_model: str = "general:latest"
    ai_image_description_model: str = "image-analysis:latest"
    ai_image_prompt_generation_model: str = "image-analysis:latest"
    ai_costume_wizard_model: str = "codex:gpt-6-luna"
    ai_quick_character_wizard_model: str = "codex:gpt-6-luna"
    ai_scene_builder_model: str = "general:latest"
    local_body_reference_review_model: str = "image-analysis:latest"
    ai_prompt_analysis_instructions_file: str = "Config/AI_Prompt_Analysis_Instructions.md"
    ai_prompt_analysis_auto_queue_on_render: bool = False
    zine_print_scale: float = 0.978
    zine_page_margin: int = 4
    zine_width: int = 3300
    turnaround_width: int = 3960


@dataclass(frozen=True)
class PipelineStageControlRow:
    pipeline: str
    step: int
    stage: str
    actor: str
    worker: str
    asset_count: int


@dataclass(frozen=True)
class PipelineControlSnapshot:
    config_path: Path
    pipelines_path: Path
    automation: AutomationSettings
    pipeline_rows: list[PipelineStageControlRow]
    project_config_rows: list[dict]
    render_profiles: dict[str, list[str]]
    managed_llm_roles: list[dict]
    pipelines_message: str = ""


class PipelineControlService:
    SAFE_RENDER_BACKENDS = {"local_image", "manual_chatgpt"}
    SAFE_LOCAL_RENDER_BACKENDS = {"comfyui"}

    def __init__(
        self,
        config_path: str | Path,
        config: Config,
        asset_repository: AssetRepository,
        pipeline_repository: PipelineRepository,
    ):
        self.config_path = Path(config_path)
        self.config = config
        self.asset_repository = asset_repository
        self.pipeline_repository = pipeline_repository

    def snapshot(self, character: str, phase: str) -> PipelineControlSnapshot:
        pipelines_message = ""
        try:
            pipelines = self.pipeline_repository.list_pipelines(character, phase)
        except MissingPipelinesError as exc:
            pipelines = []
            pipelines_message = f"Legacy pipeline controls unavailable: {exc}. Global settings remain available."
        try:
            assets = self.asset_repository.list_assets(character, phase)
        except AssetRepositoryError:
            assets = []
        asset_counts: dict[tuple[str, str], int] = {}
        for asset in assets:
            key = (asset.pipeline, asset.pipeline_stage)
            asset_counts[key] = asset_counts.get(key, 0) + 1

        pipeline_rows: list[PipelineStageControlRow] = []
        for pipeline in pipelines:
            for index, stage in enumerate(pipeline.stages, start=1):
                pipeline_rows.append(
                    PipelineStageControlRow(
                        pipeline=pipeline.name,
                        step=index,
                        stage=stage,
                        actor=str(pipeline.actor_by_stage.get(stage) or ""),
                        worker=str(pipeline.worker_by_stage.get(stage) or ""),
                        asset_count=asset_counts.get((pipeline.name, stage), 0),
                    )
                )

        return PipelineControlSnapshot(
            config_path=self.config_path,
            pipelines_path=Path(self.config.base_character_path) / character / phase / "Pipelines.json",
            automation=self.automation_settings(),
            pipeline_rows=pipeline_rows,
            project_config_rows=self.project_config_rows(),
            render_profiles=self.render_profiles(),
            managed_llm_roles=self.managed_llm_roles(),
            pipelines_message=pipelines_message,
        )

    def managed_llm_roles(self) -> list[dict]:
        """Use the same inventory as request composition; no handwritten role list."""
        from zet.services.llm_role_service import REFERENCE_VISIBILITY_ROLES, ROLES, role_models, skill_modules
        from zet.services.llm_skill_service import SKILL_ROOT, RESOURCE_ROOT
        result = []
        for role in role_models(self.config, scope="global"):
            role_def = next(item for item in ROLES if item.key == role["key"])
            modules = skill_modules(role_def)
            package = ("qwen-image-2.1" if role_def.skill != "off" else
                       "study-development" if role_def.key == "narrative_study" else
                       "scene-storyboard" if role_def.key == "narrative_story_wizard" else
                       "narrative-staging" if role_def.task_profile == "narrative-staging-v1" else
                       "authoring-consultation" if role_def.key == "general_chat" else "")
            module_names = modules or (["SKILL.md"] if package else [])
            templates = [self._llm_template(name, str(RESOURCE_ROOT / package / name)) for name in module_names]
            if role_def.key in REFERENCE_VISIBILITY_ROLES:
                templates.append(self._llm_template("Reference visibility (task scoped)",
                    str(RESOURCE_ROOT / "reference-visibility" / "SKILL.md")))
            if role_def.key == "general_chat":
                templates.append(self._llm_template("Narrative diagnostic consultation", str(RESOURCE_ROOT / "narrative-diagnostics" / "SKILL.md")))
            if role["key"] == "prompt_condense":
                templates.append(self._llm_template("Legacy condensation task", self.config.prompt_condense_file))
            elif role["key"] == "prompt_analysis":
                templates.append(self._llm_template("Legacy analysis instructions", self.config.ai_prompt_analysis_instructions_file))
            role["templates"] = templates
            result.append(role)
        return result

    def _llm_template(self, label: str, path_value: str) -> dict:
        path = Path(path_value)
        if not path.is_absolute():
            path = self.config_path.resolve().parent / path
        return {"label": label, "path": str(path.resolve()), "display_path": str(path_value)}

    def automation_settings(self) -> AutomationSettings:
        return AutomationSettings(
            ai_proxy_http_base_url=str(self.config.ai_proxy_http_base_url),
            local_render_preset=str(self.config.local_render_preset),
            local_render_positive_prompt_globals=str(self.config.local_render_positive_prompt_globals),
            local_render_negative_prompt_globals=str(self.config.local_render_negative_prompt_globals),
            local_render_use_forge_couple=str(self.config.local_render_layout_backend) == "forge_couple_basic",
            local_render_checkpoint=str(self.config.local_render_checkpoint),
            ai_harvest_auto_enabled=bool(self.config.ai_harvest_auto_enabled),
            ai_harvest_interval_seconds=int(self.config.ai_harvest_interval_seconds),
            downtime_morning=self.config.downtime_morning,
            downtime_bedtime=self.config.downtime_bedtime,
            downtime_final_render_runtime_minutes=self.config.downtime_final_render_runtime_minutes,
            downtime_draft_render_runtime_minutes=self.config.downtime_draft_render_runtime_minutes,
            downtime_waking_max_minutes=self.config.downtime_waking_max_minutes,
            downtime_enabled=self.config.downtime_enabled,
            downtime_quality=self.config.downtime_quality,
            ai_harvest_downtime_idle_minutes=self.config.ai_harvest_downtime_idle_minutes,
            render_backend=str(self.config.render_backend),
            draft_target_pixels=self.config.draft_target_pixels,
            final_target_pixels=self.config.final_target_pixels,
            local_render_backend=str(self.config.local_render_backend),
            stable_matrix_profile=str(self.config.local_render_preset),
            stable_matrix_positive_prompt_globals=str(self.config.local_render_positive_prompt_globals),
            stable_matrix_negative_prompt_globals=str(self.config.local_render_negative_prompt_globals),
            stable_matrix_use_forge_couple=str(self.config.local_render_layout_backend) == "forge_couple_basic",
            stable_matrix_checkpoint=str(self.config.local_render_checkpoint),
            comfyui_profile=str(self.config.comfyui_profile),
            comfyui_server_url=str(self.config.comfyui_server_url),
            comfyui_checkpoint=str(self.config.comfyui_checkpoint),
            comfyui_positive_prompt_globals=str(self.config.comfyui_positive_prompt_globals),
            comfyui_negative_prompt_globals=str(self.config.comfyui_negative_prompt_globals),
            comfyui_poll_seconds=float(self.config.comfyui_poll_seconds),
            comfyui_timeout_seconds=float(self.config.comfyui_timeout_seconds),
            ai_asset_workflow_model=str(self.config.ai_asset_workflow_model),
            codex_default_model=str(self.config.codex_default_model),
            ai_narrative_scene_model=str(self.config.ai_narrative_scene_model),
            llm_role_models=dict(self.config.llm_role_models),
            prompt_condense_model=str(self.config.prompt_condense_model),
            ai_prompt_analysis_model=str(self.config.ai_prompt_analysis_model),
            ai_prompt_analysis_auto_queue_on_render=bool(self.config.ai_prompt_analysis_auto_queue_on_render),
            ai_image_description_model=str(self.config.ai_image_description_model),
            ai_image_prompt_generation_model=str(getattr(self.config, "ai_image_prompt_generation_model", "image-analysis:latest")),
            ai_costume_wizard_model=str(getattr(self.config, "ai_costume_wizard_model", "codex:gpt-6-luna")),
            ai_quick_character_wizard_model=str(getattr(self.config, "ai_quick_character_wizard_model", "codex:gpt-6-luna")),
            ai_scene_builder_model=str(self.config.ai_scene_builder_model),
            local_body_reference_review_model=str(self.config.local_body_reference_review_model),
            ai_prompt_analysis_instructions_file=str(self.config.ai_prompt_analysis_instructions_file),
            zine_print_scale=float(self.config.zine_print_scale),
            zine_page_margin=int(self.config.zine_page_margin),
            zine_width=int(self.config.zine_width),
            turnaround_width=int(self.config.turnaround_width),
        )

    def render_profiles(self) -> dict[str, list[str]]:
        path = self.config.state_file(self.config_path.resolve().parent, "Local_Render_Presets.json")
        try:
            profiles = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            profiles = {}
        result = {"comfyui": []}
        for name, profile in profiles.items() if isinstance(profiles, dict) else []:
            backend = str(profile.get("backend") or "") if isinstance(profile, dict) else ""
            if backend in result and profile.get("enabled", True) and profile.get("model_family") == "qwen-image-2.1":
                result[backend].append(str(name))
        return {backend: sorted(names) for backend, names in result.items()}

    def project_config_rows(self) -> list[dict]:
        return [
            {"Scope": "Project config", "Setting": "LocalRender.Backend", "Value": self.config.local_render_backend},
            {"Scope": "Project config", "Setting": "ComfyUI.Profile", "Value": self.config.comfyui_profile},
            {"Scope": "Project config", "Setting": "ComfyUI.ServerURL", "Value": self.config.comfyui_server_url},
            {"Scope": "Project config", "Setting": "ComfyUI.Checkpoint", "Value": self.config.comfyui_checkpoint},
            {"Scope": "Project config", "Setting": "Zine.PrintScale", "Value": self.config.zine_print_scale},
            {"Scope": "Project config", "Setting": "Zine.PageMargin", "Value": self.config.zine_page_margin},
            {"Scope": "Project config", "Setting": "Zine.Width", "Value": self.config.zine_width},
            {"Scope": "Project config", "Setting": "Turnaround.Width", "Value": self.config.turnaround_width},
            {"Scope": "Project config", "Setting": "AIHarvest.AutoEnabled", "Value": self.config.ai_harvest_auto_enabled},
            {"Scope": "Project config", "Setting": "AIHarvest.IntervalSeconds", "Value": self.config.ai_harvest_interval_seconds},
            {"Scope": "Project config", "Setting": "Render.Backend", "Value": self.config.render_backend},
            {"Scope": "Project config", "Setting": "Render.DraftTargetPixels", "Value": self.config.draft_target_pixels},
            {"Scope": "Project config", "Setting": "Render.FinalTargetPixels", "Value": self.config.final_target_pixels},
            {"Scope": "Project config", "Setting": "AIModels.AssetWorkflow", "Value": self.config.ai_asset_workflow_model},
            {"Scope": "Project config", "Setting": "AIModels.CodexDefault", "Value": self.config.codex_default_model},
            {"Scope": "Project config", "Setting": "AIModels.PromptCondense", "Value": self.config.prompt_condense_model},
            {"Scope": "Project config", "Setting": "AIModels.PromptAnalysis", "Value": self.config.ai_prompt_analysis_model},
            {"Scope": "Project config", "Setting": "AIPromptAnalysis.AutoQueueOnRender", "Value": self.config.ai_prompt_analysis_auto_queue_on_render},
            {"Scope": "Project config", "Setting": "AIModels.ImageDescription", "Value": self.config.ai_image_description_model},
            {"Scope": "Project config", "Setting": "AIModels.ImagePromptGeneration", "Value": getattr(self.config, "ai_image_prompt_generation_model", "image-analysis:latest")},
            {"Scope": "Project config", "Setting": "AIModels.CostumeWizard", "Value": getattr(self.config, "ai_costume_wizard_model", "codex:gpt-6-luna")},
            {"Scope": "Project config", "Setting": "AIModels.QuickCharacterWizard", "Value": getattr(self.config, "ai_quick_character_wizard_model", "codex:gpt-6-luna")},
            {"Scope": "Project config", "Setting": "AIModels.SceneBuilder", "Value": self.config.ai_scene_builder_model},
            {"Scope": "Project config", "Setting": "AIModels.LocalBodyReferenceReview", "Value": self.config.local_body_reference_review_model},
            {"Scope": "Project config", "Setting": "AIPromptAnalysis.InstructionsFile", "Value": self.config.ai_prompt_analysis_instructions_file},
        ]

    def save_automation_settings(self, settings: AutomationSettings) -> None:
        """Persist project-level automation settings."""
        self._validate_settings(settings)
        updates = {
            ("AIProxy", "HttpBaseURL"): settings.ai_proxy_http_base_url,
            ("LocalRender", "Backend"): "comfyui",
            ("ComfyUI", "Profile"): settings.comfyui_profile,
            ("ComfyUI", "ServerURL"): settings.comfyui_server_url,
            ("ComfyUI", "Checkpoint"): settings.comfyui_checkpoint,
            ("ComfyUI", "PositivePromptGlobals"): settings.comfyui_positive_prompt_globals,
            ("ComfyUI", "NegativePromptGlobals"): settings.comfyui_negative_prompt_globals,
            ("ComfyUI", "PollSeconds"): settings.comfyui_poll_seconds,
            ("ComfyUI", "TimeoutSeconds"): settings.comfyui_timeout_seconds,
            ("Zine", "PrintScale"): settings.zine_print_scale,
            ("Zine", "PageMargin"): settings.zine_page_margin,
            ("Zine", "Width"): settings.zine_width,
            ("Turnaround", "Width"): settings.turnaround_width,
            ("AIHarvest", "AutoEnabled"): settings.ai_harvest_auto_enabled,
            ("AIHarvest", "IntervalSeconds"): settings.ai_harvest_interval_seconds,
            ("AIHarvest", "Morning"): settings.downtime_morning,
            ("AIHarvest", "Bedtime"): settings.downtime_bedtime,
            ("AIHarvest", "FinalRenderRuntimeMinutes"): settings.downtime_final_render_runtime_minutes,
            ("AIHarvest", "DraftRenderRuntimeMinutes"): settings.downtime_draft_render_runtime_minutes,
            ("AIHarvest", "WakingMaxDowntimeMinutes"): settings.downtime_waking_max_minutes,
            ("AIHarvest", "DowntimeFillEnabled"): settings.downtime_enabled,
            ("AIHarvest", "DowntimeFillQuality"): settings.downtime_quality,
            ("AIHarvest", "DowntimeIdleMinutes"): settings.ai_harvest_downtime_idle_minutes,
            ("Render", "Backend"): settings.render_backend,
            ("Render", "DraftTargetPixels"): settings.draft_target_pixels,
            ("Render", "FinalTargetPixels"): settings.final_target_pixels,
            ("AIModels", "AssetWorkflow"): settings.ai_asset_workflow_model,
            ("AIModels", "CodexDefault"): settings.codex_default_model,
            ("AIModels", "PromptCondense"): settings.prompt_condense_model,
            ("AIModels", "PromptAnalysis"): settings.ai_prompt_analysis_model,
            ("AIPromptAnalysis", "AutoQueueOnRender"): settings.ai_prompt_analysis_auto_queue_on_render,
            ("AIModels", "ImageDescription"): settings.ai_image_description_model,
            ("AIModels", "ImagePromptGeneration"): settings.ai_image_prompt_generation_model,
            ("AIModels", "CostumeWizard"): settings.ai_costume_wizard_model,
            ("AIModels", "QuickCharacterWizard"): settings.ai_quick_character_wizard_model,
            ("AIModels", "SceneBuilder"): settings.ai_scene_builder_model,
            ("AIModels", "LocalBodyReferenceReview"): settings.local_body_reference_review_model,
            ("AIPromptAnalysis", "InstructionsFile"): settings.ai_prompt_analysis_instructions_file,
        }
        from zet.services.llm_role_service import ROLES
        updates[("AIModels", "NarrativeScene")] = settings.ai_narrative_scene_model
        for role in ROLES:
            updates[("LLMRoles.Models", role.key)] = settings.llm_role_models.get(role.key, "")
        self._update_config_values(updates)
        ConfigService.load(self.config_path)

    def _validate_settings(self, settings: AutomationSettings) -> None:
        ConfigService.downtime_settings({
            "Morning": settings.downtime_morning, "Bedtime": settings.downtime_bedtime,
            "FinalRenderRuntimeMinutes": settings.downtime_final_render_runtime_minutes,
            "DraftRenderRuntimeMinutes": settings.downtime_draft_render_runtime_minutes,
            "WakingMaxDowntimeMinutes": settings.downtime_waking_max_minutes,
            "DowntimeFillEnabled": settings.downtime_enabled,
            "DowntimeFillQuality": settings.downtime_quality,
            "DowntimeIdleMinutes": settings.ai_harvest_downtime_idle_minutes,
        })
        from zet.services.llm_role_service import validate_overrides, validate_catalog_changes
        values = validate_overrides(settings.llm_role_models)
        validate_catalog_changes(self.config, values, self.config.llm_role_models)
        for value in (settings.draft_target_pixels, settings.final_target_pixels):
            if isinstance(value, bool) or not isinstance(value, int) or not 65536 <= value <= 16777216:
                raise PipelineControlServiceError("Target pixels must be integers between 65536 and 16777216.")
        render_backend = settings.render_backend.strip()
        if render_backend not in self.SAFE_RENDER_BACKENDS:
            choices = ", ".join(sorted(self.SAFE_RENDER_BACKENDS))
            raise PipelineControlServiceError(f"Render backend must be one of: {choices}.")
        local_backend = settings.local_render_backend.strip()
        if local_backend not in self.SAFE_LOCAL_RENDER_BACKENDS:
            choices = ", ".join(sorted(self.SAFE_LOCAL_RENDER_BACKENDS))
            raise PipelineControlServiceError(f"Local render backend must be one of: {choices}.")
        if not settings.comfyui_profile.strip():
            raise PipelineControlServiceError("ComfyUI profile cannot be blank.")
        require_qwen_profile(Path(__file__).resolve().parents[2], settings.comfyui_profile, checkpoint=settings.comfyui_checkpoint,
                             presets_path=self.config.state_file(self.config_path.resolve().parent, "Local_Render_Presets.json"))
        if not settings.comfyui_server_url.strip():
            raise PipelineControlServiceError("ComfyUI server URL cannot be blank.")
        if settings.comfyui_poll_seconds < 0 or settings.comfyui_timeout_seconds <= 0:
            raise PipelineControlServiceError("ComfyUI polling must be non-negative and timeout must be positive.")
        if settings.ai_harvest_interval_seconds < 0:
            raise PipelineControlServiceError("Auto harvest interval cannot be negative.")
        if settings.ai_harvest_interval_seconds > 86400:
            raise PipelineControlServiceError("Auto harvest interval must be 86400 seconds or less.")
        if settings.zine_print_scale <= 0 or settings.zine_print_scale > 1:
            raise PipelineControlServiceError("Zine print scale must be greater than 0 and no greater than 1.")
        if settings.zine_width <= 0 or settings.zine_width % 44:
            raise PipelineControlServiceError("Zine width must be a positive multiple of 44 pixels.")
        if settings.turnaround_width <= 0 or settings.turnaround_width % 44:
            raise PipelineControlServiceError("Turnaround width must be a positive multiple of 44 pixels.")
        max_page_margin = (settings.zine_width // 4 - 1) // 2
        if settings.zine_page_margin < 0 or settings.zine_page_margin > max_page_margin:
            raise PipelineControlServiceError(
                f"Zine page margin must be between 0 and {max_page_margin} pixels."
            )
        model_settings = (
            ("Asset workflow", settings.ai_asset_workflow_model),
            ("Codex default", settings.codex_default_model),
            ("Narrative default", settings.ai_narrative_scene_model),
            ("Prompt condensation", settings.prompt_condense_model),
            ("AI prompt analysis", settings.ai_prompt_analysis_model),
            ("Image description", settings.ai_image_description_model),
            ("Scene Builder", settings.ai_scene_builder_model),
            ("Local Body-Reference review", settings.local_body_reference_review_model),
            ("Costume Wizard", settings.ai_costume_wizard_model),
            ("Quick Character Wizard", settings.ai_quick_character_wizard_model),
        )
        for label, model in model_settings:
            if not model.strip():
                raise PipelineControlServiceError(f"{label} model cannot be blank.")
        if not settings.ai_prompt_analysis_instructions_file.strip():
            raise PipelineControlServiceError("AI prompt analysis instructions file cannot be blank.")

    def _update_config_values(self, updates: dict[tuple[str, str], object]) -> None:
        if not self.config_path.exists():
            raise PipelineControlServiceError(f"Config file not found: {self.config_path}")
        original = self.config_path.read_text(encoding="utf-8")
        updated = re.sub(r"(?ms)^\[StableMatrix\].*?(?=^\[|\Z)", "", original)
        updated = re.sub(r"(?ms)(^\[LocalRender\]\s*\n)(.*?)(?=^\[|\Z)",
                         lambda match: match[1] + "".join(line for line in match[2].splitlines(keepends=True)
                             if not re.match(r"\s*(Preset|LayoutBackend|Checkpoint|UseForgeCouple|ForgeCouple\w*|StrictPrimarySubjectCount|PositivePromptGlobals|NegativePromptGlobals)\s*=", line)), updated)
        for (section, key), value in updates.items():
            updated = self._set_section_value(updated, section, key, value)

        if updated == original:
            return

        backup_path = self.config_path.with_name(
            f"{self.config_path.stem}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}{self.config_path.suffix}"
        )
        temp_path = self.config_path.with_name(f"{self.config_path.name}.tmp")
        backup_path.write_text(original, encoding="utf-8")
        try:
            temp_path.write_text(updated, encoding="utf-8")
            ConfigService.load(temp_path)
            temp_path.replace(self.config_path)
        finally:
            if temp_path.exists():
                temp_path.unlink()

    def _set_section_value(self, text: str, section: str, key: str, value: object) -> str:
        rendered_value = self._render_toml_value(value)
        section_pattern = re.compile(rf"(?ms)^(\[{re.escape(section)}\]\s*$)(.*?)(?=^\[|\Z)")
        match = section_pattern.search(text)
        if not match:
            suffix = "" if text.endswith("\n") else "\n"
            return f"{text}{suffix}\n[{section}]\n{key} = {rendered_value}\n"

        section_body = match.group(2)
        key_pattern = re.compile(rf"(?m)^({re.escape(key)}\s*=\s*).*$")
        if key_pattern.search(section_body):
            new_body = key_pattern.sub(lambda match: f"{match.group(1)}{rendered_value}", section_body, count=1)
        else:
            body_suffix = "" if section_body.endswith("\n") or not section_body else "\n"
            new_body = f"{section_body}{body_suffix}{key} = {rendered_value}\n"
        return text[: match.start(2)] + new_body + text[match.end(2) :]

    def _render_toml_value(self, value: object) -> str:
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return str(value)
        if isinstance(value, float):
            return str(value)
        return json.dumps(str(value))
