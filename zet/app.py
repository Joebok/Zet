from pathlib import Path
from datetime import datetime
from dataclasses import asdict
import hashlib
import json
from typing import Any

from zet.models.asset import Asset
from zet.repositories.auxiliary_resource_repository import AuxiliaryResourceRepository
from zet.repositories.asset_repository import AssetRepository
from zet.repositories.identity_key_repository import IdentityKeyRepository
from zet.repositories.image_catalog_repository import ImageCatalogRepository
from zet.repositories.entity_library_repository import EntityLibraryRepository
from zet.repositories.pipeline_repository import PipelineRepository
from zet.repositories.turnaround_repository import TurnaroundRepository
from zet.services.asset_service import (
    AssetService,
    BatchRenderResetPreviewResult,
    BatchRenderResetResult,
    asset_sort_key,
)
from zet.services.ai_proxy_path_service import AIProxyPathService
from zet.services.ai_proxy_service import AIProxyService
from zet.services.ai_answer_harvester import AIAnswerHarvester
from zet.services.character_onboarding_service import CharacterOnboardingService
from zet.services.character_source_service import CharacterSourceService
from zet.services.config_service import ConfigService
from zet.services.task_service import TaskService
from zet.services.costume_service import CostumeCreateResult, CostumeService, CostumeServiceError, CostumeUpdateResult
from zet.services.character_wizard_service import CharacterWizardService
from zet.services.costume_wizard_service import CostumeWizardService
from zet.services.minor_character_service import MinorCharacterService
from zet.services.expression_service import ExpressionCreateResult, ExpressionService, ExpressionUpdateResult
from zet.services.housekeeping_service import HousekeepingService
from zet.services.identity_key_service import IdentityKeyPreview, IdentityKeyService
from zet.services.image_catalog_service import ImageCatalogService
from zet.services.entity_library_service import EntityLibraryService
from zet.services.manual_render_publication_service import ManualRenderPublicationService
from zet.services.path_service import PathService
from zet.services.local_asset_store_service import LocalAssetStoreService
from zet.services.local_asset_source_service import LocalAssetSourceService
from zet.services.phase_comparison_service import PhaseComparisonResult, PhaseComparisonService
from zet.services.process_service import ProcessService
from zet.services.pipeline_control_service import AutomationSettings, PipelineControlService, PipelineControlSnapshot
from zet.services.pipeline_inspection_service import PipelineInspectionService
from zet.services.prompt_review_service import PromptReviewContext, PromptReviewService
from zet.services.prompt_artifact_service import PromptArtifactService
from zet.services.production_work_summary_service import ProductionWorkSummaryService
from zet.services.discovery_context import DiscoveryContext
from zet.services.scene_appearance_service import (
    SceneAppearanceCreateResult,
    SceneAppearanceService,
    SceneAppearanceUpdateResult,
)
from zet.services.story_service import ImageReferenceRow, SceneBuilderDocument, SceneDocument, SceneRecord, StoryDocument, StoryRecord, StoryRenderTask, StoryService
from zet.services.state_machine import StateMachine
from zet.services.turnaround_service import TurnaroundRow, TurnaroundService
from zet.services.template_manual_service import TemplateManualService
from zet.services.worker_service import WorkerService
from zet.services.workspace_summary_service import WorkspaceSummaryService
from zet.services.zine_service import ZineService
from zet.services.library_index_service import LibraryIndexReconciler, LibraryIndexService
from zet.services.library_deletion_service import LibraryDeletionService
from zet.services.universe_service import UniverseService


class AssetRef:
    def __init__(self, app: "ZetApp", character: str, phase: str, asset_id: int):
        self._app = app
        self._character = character
        self._phase = phase
        self._asset_id = asset_id

    def get(self) -> Asset:
        return self._app.asset_repository.get_asset(self._character, self._phase, self._asset_id)

    def show(self) -> None:
        asset = self.get()
        for field_name, value in asset.__dict__.items():
            print(f"{field_name}: {value}")

    def pipeline_path(self) -> Path:
        return self._app.path_service.pipeline_path(self.get())

    def candidate_image_path(self) -> Path:
        return self._app.path_service.candidate_image_path(self.get())

    def locked_image_path(self) -> Path:
        return self._app.path_service.locked_image_path(self.get())

    def move_next(self) -> Asset:
        return self._app.asset_service.move_next(self._character, self._phase, self._asset_id)

    def prompt_review_context(self) -> PromptReviewContext:
        return self._app.prompt_review_service.get_context(self._character, self._phase, self._asset_id)

    def generate_local_test_render(self):
        return self._app.prompt_review_service.generate_local_test_render(self._character, self._phase, self._asset_id)

    def recompile_prompt_review(self, invalidate_review_artifacts: bool = False) -> PromptReviewContext:
        return self._app.prompt_review_service.recompile(
            self._character,
            self._phase,
            self._asset_id,
            invalidate_review_artifacts,
        )

    def run_housekeeping(self) -> Path:
        return self._app.asset_service.run_housekeeping(self._character, self._phase, self._asset_id)

    def regenerate(self) -> Asset:
        return self._app.asset_service.regenerate(self._character, self._phase, self._asset_id)

    def regenerate_and_advance(self):
        return self._app.asset_service.regenerate_and_advance(self._character, self._phase, self._asset_id)

    def regenerate_and_clear_references(self) -> Asset:
        return self._app.asset_service.regenerate_and_clear_references(self._character, self._phase, self._asset_id)

    def promote_to_locked(self, replace_existing: bool = False) -> Asset:
        return self._app.asset_service.promote_to_locked(self._character, self._phase, self._asset_id, replace_existing)

    def discard_candidate(self) -> Asset:
        return self._app.asset_service.discard_candidate(self._character, self._phase, self._asset_id)

    def keep_locked(self) -> Asset:
        return self._app.asset_service.keep_locked(self._character, self._phase, self._asset_id)

    def render_review_comment(self) -> str:
        """Read the render-review comment for this asset."""
        return self._app.asset_service.get_render_review_comment(self._character, self._phase, self._asset_id)

    def save_render_review_comment(self, comment: str) -> str:
        """Save the render-review comment for this asset."""
        return self._app.asset_service.save_render_review_comment(self._character, self._phase, self._asset_id, comment)

    def fail_render_review_to_render(self, reason: str = "") -> Asset:
        return self._app.asset_service.fail_render_review_to_render(
            self._character,
            self._phase,
            self._asset_id,
            reason,
        )

    def run_current_worker(self) -> Asset:
        return self._app.asset_service.run_current_worker(self._character, self._phase, self._asset_id)

    def run_current_worker_chain(self):
        return self._app.asset_service.run_current_worker_chain(self._character, self._phase, self._asset_id)

    def stage_ai_ask(self) -> Path:
        return self._app.asset_service.stage_ai_ask(self._character, self._phase, self._asset_id)


class ZetApp:
    def __init__(
        self,
        config,
        asset_repository: AssetRepository,
        pipeline_repository: PipelineRepository,
        asset_service: AssetService,
        prompt_review_service: PromptReviewService,
        housekeeping_service: HousekeepingService,
        path_service: PathService,
        turnaround_service: TurnaroundService,
        identity_key_service: IdentityKeyService,
        costume_service: CostumeService,
        scene_appearance_service: SceneAppearanceService,
        expression_service: ExpressionService,
        character_onboarding_service: CharacterOnboardingService,
        phase_comparison_service: PhaseComparisonService,
        story_service: StoryService,
        config_path: str | Path = "config.toml",
        recover_general_chat: bool = True,
    ):
        self.config = config
        self.universe_id = config.universe_id
        self.config_path = Path(config_path)
        from zet.services.runtime_state_service import workflow_root
        self.task_service = TaskService(config.github_repository, config.github_timeout_seconds,
                                        state_root=workflow_root(config))
        from zet.services.runtime_identity_service import RuntimeIdentityService
        self.runtime_identity_service = RuntimeIdentityService(Path(__file__).resolve().parents[1])
        from zet.services.codex_usage_service import CodexUsageService
        self.codex_usage_service = CodexUsageService(self.task_service.store, config.codex_usage_reserve_percent)
        from zet.services.worker_bridge_service import WorkerBridgeService
        self.worker_bridge_service = WorkerBridgeService(self.task_service, self.codex_usage_service)
        self.asset_repository = asset_repository
        self.pipeline_repository = pipeline_repository
        self.asset_service = asset_service
        self.ai_proxy_service = asset_service.ai_proxy_service
        self.ai_queue_lifecycle_service = asset_service.ai_answer_harvester.ai_proxy_path_service.lifecycle
        self.prompt_review_service = prompt_review_service
        self.housekeeping_service = housekeeping_service
        self.path_service = path_service
        self.local_asset_source_service = LocalAssetSourceService(
            LocalAssetStoreService(config.base_library_path)
        )
        self.turnaround_service = turnaround_service
        self.identity_key_service = identity_key_service
        self.costume_service = costume_service
        self.costume_wizard_service = CostumeWizardService(self, Path(__file__).resolve().parents[1])
        self.minor_character_service = MinorCharacterService(self, Path(__file__).resolve().parents[1])
        from zet.services.legacy_minor_character_service import MinorCharacterService as LegacyMinorCharacterService
        self.quick_character_wizard_service = LegacyMinorCharacterService(self, Path(__file__).resolve().parents[1])
        self.scene_appearance_service = scene_appearance_service
        self.expression_service = expression_service
        self.character_onboarding_service = character_onboarding_service
        self.character_wizard_service = CharacterWizardService(self)
        from zet.services.general_chat_service import GeneralChatService
        self.general_chat_service = GeneralChatService(self, recover_active=recover_general_chat)
        self.phase_comparison_service = phase_comparison_service
        self.story_service = story_service
        self.library_index_service = LibraryIndexService(
            config,
            project_root=self.config_path.resolve().parent,
        )
        self.library_index_reconciler = LibraryIndexReconciler(self.library_index_service)
        self.story_service.library_index_service = self.library_index_service
        self.manual_render_publication_service = ManualRenderPublicationService(config)
        self.image_catalog_service = None
        self.entity_library_service = None
        self.library_deletion_service = None
        self.template_manual_service = TemplateManualService(Path(__file__).resolve().parents[1])
        from zet.services.narrative_scene_service import NarrativeSceneService
        from zet.services.narrative_generation_service import NarrativeGenerationService
        self.narrative_scene_service = NarrativeSceneService(self)
        from zet.services.narrative_continuity_service import NarrativeContinuityService
        self.narrative_continuity_service = NarrativeContinuityService(self)
        from zet.services.narrative_study_service import NarrativeStudyService
        self.narrative_study_service = NarrativeStudyService(self)
        from zet.services.narrative_study_assistance_service import NarrativeStudyAssistanceService
        self.narrative_study_assistance_service = NarrativeStudyAssistanceService(self)
        from zet.services.ask_context_service import AskContextService
        self.ask_context_service = AskContextService(self)
        from zet.services.narrative_diagnostic_service import NarrativeDiagnosticService
        self.narrative_diagnostic_service = NarrativeDiagnosticService(self)
        from zet.services.narrative_reference_service import NarrativeReferenceService
        self.narrative_reference_service = NarrativeReferenceService(self.narrative_scene_service)
        from zet.services.narrative_assembly_service import NarrativeAssemblyService
        self.narrative_assembly_service = NarrativeAssemblyService(self.narrative_scene_service)
        from zet.services.narrative_scene_text_service import NarrativeSceneTextService
        self.narrative_scene_text_service = NarrativeSceneTextService(self.narrative_scene_service)
        self.narrative_generation_service = NarrativeGenerationService(self.narrative_scene_service)
        from zet.services.story_animation_service import StoryAnimationService
        self.story_animation_service = StoryAnimationService(self.narrative_scene_service)
        from zet.services.story_animation_video_service import StoryAnimationVideoService
        self.story_animation_video_service = StoryAnimationVideoService(self.story_animation_service)
        from zet.services.story_animation_video_schedule_service import StoryAnimationVideoScheduleService
        self.story_animation_video_schedule_service = StoryAnimationVideoScheduleService(self)
        self.story_animation_video_service.schedules = self.story_animation_video_schedule_service
        self.workspace_summary_service = WorkspaceSummaryService(
            character_onboarding_service,
            asset_repository,
            identity_key_service,
            turnaround_service,
            costume_service,
            expression_service,
            story_service,
            path_service,
        )
        self.character_source_service = CharacterSourceService(
            path_service,
            costume_service,
            story_service,
            Path(__file__).resolve().parents[1],
        )
        self.zine_service = ZineService(path_service, story_service)
        self.production_work_summary_service = ProductionWorkSummaryService(config, asset_repository, story_service)
        from zet.services.narrative_candidate_import_service import NarrativeCandidateImportService
        self.narrative_candidate_import_service = NarrativeCandidateImportService(self)
        from zet.services.narrative_storyboard_import_service import NarrativeStoryboardImportService
        self.narrative_storyboard_import_service = NarrativeStoryboardImportService(self)
        from zet.services.narrative_story_wizard_service import NarrativeStoryWizardService
        self.narrative_story_wizard_service = NarrativeStoryWizardService(self)
        from zet.services.narrative_revision_service import NarrativeRevisionService
        self.narrative_revision_service = NarrativeRevisionService(self)
        self.workspace_summary_service.narrative = self.narrative_scene_service
        self.zine_service.narrative = self.narrative_scene_service
        self.process_service = ProcessService(Path(__file__).resolve().parents[1], config_path=self.config_path)
        from zet.services.deployment_service import DeploymentService
        self.deployment_service = DeploymentService(self)
        self.pipeline_control_service = PipelineControlService(
            self.config_path,
            config,
            asset_repository,
            pipeline_repository,
        )
        self.pipeline_inspection_service = PipelineInspectionService(
            config.base_pipeline_path,
            asset_repository,
            path_service,
            library_root=config.base_library_path,
        )

    def list_pipeline_inspections(self) -> list[dict]:
        return self.pipeline_inspection_service.list_pipelines()

    def list_pipeline_files(self, pipeline_id: str) -> list[dict[str, str]]:
        return self.pipeline_inspection_service.list_files(pipeline_id)

    def read_pipeline_file(self, pipeline_id: str, file_id: str) -> str:
        return self.pipeline_inspection_service.read_text(pipeline_id, file_id)

    def pipeline_file_path(self, pipeline_id: str, file_id: str) -> Path:
        return self.pipeline_inspection_service.file_path(pipeline_id, file_id)

    def open_pipeline_folder(self, pipeline_id: str, file_id: str) -> Path:
        return self.pipeline_inspection_service.open_folder(pipeline_id, file_id)

    @classmethod
    def from_config(cls, config_path: str | Path, *, validate_catalog: bool = True, universe_id: str | None = None,
                    recover_general_chat: bool = True) -> "ZetApp":
        container_config = ConfigService.load(config_path)
        if container_config.dev_hold_copied_jobs:
            from zet.services.dev_environment_service import DevEnvironmentError, _read_json
            session = Path(config_path).resolve().parent
            manifest = _read_json(session / "session.json")
            if not manifest.get("prepared_at") or manifest.get("status") not in {"ready", "running"}:
                raise DevEnvironmentError("Launch this Dev session through zet.scripts.dev_environment before opening Zet.")
        from zet.services.storage_health_service import storage_health
        storage_health(container_config).require()
        universe_service = UniverseService(container_config.base_library_path, container_config.state_file(Path(config_path).resolve().parent, "universe-selection.json"))
        selected_id = universe_id or universe_service.selection()
        config = universe_service.bind_config(container_config, selected_id)
        path_service = PathService(config, Path(config_path).resolve().parent)
        asset_repository = AssetRepository(path_service)
        auxiliary_resource_repository = AuxiliaryResourceRepository(path_service)
        pipeline_repository = PipelineRepository(path_service)
        turnaround_repository = TurnaroundRepository(path_service)
        identity_key_repository = IdentityKeyRepository(path_service)
        state_machine = StateMachine()
        housekeeping_service = HousekeepingService(path_service)
        worker_service = WorkerService(asset_repository, pipeline_repository, path_service)
        prompt_artifact_service = PromptArtifactService(asset_repository, path_service)
        ai_proxy_path_service = AIProxyPathService(config)
        ai_proxy_service = AIProxyService(
            asset_repository,
            pipeline_repository,
            path_service,
            prompt_artifact_service,
            ai_proxy_path_service,
            housekeeping_service,
        )
        worker_service.ai_proxy_service = ai_proxy_service
        ai_answer_harvester = AIAnswerHarvester(
            asset_repository,
            pipeline_repository,
            ai_proxy_path_service,
            path_service,
            housekeeping_service,
            state_machine,
            timestamp_provider=lambda: datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
            ai_proxy_service=ai_proxy_service,
        )
        asset_service = AssetService(
            asset_repository,
            pipeline_repository,
            state_machine,
            housekeeping_service,
            path_service,
            prompt_artifact_service,
            worker_service,
            ai_proxy_service,
            ai_answer_harvester,
        )
        prompt_review_service = PromptReviewService(
            asset_repository,
            pipeline_repository,
            prompt_artifact_service,
            worker_service,
            path_service,
        )
        local_asset_sources = LocalAssetSourceService(LocalAssetStoreService(config.base_library_path))
        turnaround_service = TurnaroundService(
            asset_repository,
            pipeline_repository,
            turnaround_repository,
            path_service,
            local_sources=local_asset_sources,
        )
        entity_library_repository = EntityLibraryRepository(path_service.entity_library_database_path())
        entity_library_repository.initialize()
        entity_library_service = EntityLibraryService(path_service, entity_library_repository)
        identity_key_service = IdentityKeyService(
            asset_repository,
            identity_key_repository,
            path_service,
            entity_library_service,
            local_asset_sources,
        )
        costume_service = CostumeService(asset_repository, path_service, local_asset_sources)
        scene_appearance_service = SceneAppearanceService(asset_repository, path_service)
        expression_service = ExpressionService(asset_repository, identity_key_repository, path_service)
        character_onboarding_service = CharacterOnboardingService(path_service)
        phase_comparison_service = PhaseComparisonService(
            asset_repository,
            pipeline_repository,
            path_service,
            Path(__file__).resolve().parents[1],
            local_asset_sources,
        )
        story_service = StoryService(
            path_service,
            asset_repository,
            auxiliary_resource_repository,
            identity_key_repository,
            turnaround_repository,
        )
        image_catalog_repository = ImageCatalogRepository(path_service)
        if validate_catalog:
            image_catalog_repository.load()
        image_catalog_service = ImageCatalogService(
            config,
            path_service,
            image_catalog_repository,
            asset_repository,
            identity_key_repository,
            turnaround_repository,
            story_service,
        )
        story_service.image_catalog_service = image_catalog_service
        story_service.story_reference_service.image_catalog_service = image_catalog_service
        app = cls(
            config,
            asset_repository,
            pipeline_repository,
            asset_service,
            prompt_review_service,
            housekeeping_service,
            path_service,
            turnaround_service,
            identity_key_service,
            costume_service,
            scene_appearance_service,
            expression_service,
            character_onboarding_service,
            phase_comparison_service,
            story_service,
            config_path,
            recover_general_chat,
        )
        app.universe_service = universe_service
        app.universe_id = selected_id
        app.ai_proxy_service.manual_render_publication_service = app.manual_render_publication_service
        app.image_catalog_service = image_catalog_service
        image_catalog_service.narrative = app.narrative_scene_service
        entity_library_service.pipeline_provider = lambda: image_catalog_service.list_items(include_base=True)
        app.entity_library_service = entity_library_service
        from zet.services.image_edit_service import ImageEditService
        app.image_edit_service = ImageEditService(app)
        app.library_deletion_service = LibraryDeletionService(
            path_service, local_asset_sources, entity_library_repository
        )
        app.library_deletion_service.app = app
        story_service.story_reference_service.entity_library_service = entity_library_service
        app.library_index_service.usage_maintenance = entity_library_service.image_usages.drain
        app.library_index_service.list_items_provider = app._indexed_list_rows
        image_catalog_repository.after_write = app.request_library_index_refresh
        app.ai_proxy_service.ai_proxy_path_service.app = app
        return app

    @staticmethod
    def _indexed_row(kind: str, key: str, sort_key: str, payload: dict, **scope) -> dict:
        return {
            "list_kind": kind,
            "item_key": key,
            "sort_key": sort_key,
            "character_name": str(scope.get("character") or ""),
            "phase": str(scope.get("phase") or ""),
            "story_slug": str(scope.get("story_slug") or ""),
            "scene_slug": str(scope.get("scene_slug") or ""),
            "source_key": str(scope.get("source_key") or ""),
            "status": str(scope.get("status") or ""),
            "source_type": str(scope.get("source_type") or ""),
            "semantic_category": str(scope.get("semantic_category") or ""),
            "costume": str(scope.get("costume") or ""),
            "pipeline": str(scope.get("pipeline") or ""),
            "subscene_id": str(scope.get("subscene_id") or ""),
            "collections_text": "|" + "|".join(str(item) for item in scope.get("collections") or []) + "|",
            "keywords_text": "|" + "|".join(str(item) for item in scope.get("keywords") or []) + "|",
            "search_text": str(scope.get("search_text") or "").casefold(),
            "is_base": int(bool(scope.get("is_base"))),
            "payload_json": json.dumps(payload, separators=(",", ":"), ensure_ascii=False, default=str),
        }

    def _indexed_list_rows(self) -> list[dict]:
        """Build dashboard list rows during reconciliation, never during list requests."""
        rows: list[dict] = []
        context = self.discovery_context()
        try:
            inventory_items = self.image_catalog_service.list_items(
                discovery_context=context, include_base=True
            )
        except Exception as exc:
            self.library_index_service._record_error(
                "project/.indexed-dashboard/inventory", "indexed_dashboard", "provider", str(exc)
            )
            inventory_items = []
        for item in inventory_items:
            payload = asdict(item)
            rows.append(self._indexed_row(
                "inventory", item.catalog_id, f"{item.semantic_category.casefold()}\0{item.label.casefold()}",
                payload, character=item.character, phase=item.phase, story_slug=item.story_slug,
                scene_slug=item.scene_slug, status=item.description_status,
                source_type=item.source_type, semantic_category=item.semantic_category,
                costume=item.costume, pipeline=item.pipeline, subscene_id=item.subscene_id,
                collections=item.collections, keywords=item.keywords, is_base=item.is_base_pipeline,
                search_text=" ".join(str(value) for value in (
                    item.tag, item.label, item.source_type, item.semantic_category, item.character,
                    item.phase, item.costume, item.pipeline, item.view, item.story_slug,
                    item.scene_slug, item.subscene_id, *item.collections, *item.keywords,
                )),
            ))
        if self.entity_library_service is not None:
            try:
                for asset in self.entity_library_service.list_assets():
                    entity_names = [entity["name"] for entity in asset.get("entities", [])]
                    set_names = [reference_set["name"] for reference_set in asset.get("sets", [])]
                    facet_values = [f"{facet['namespace']}:{facet['value']}" for facet in asset.get("facets", [])]
                    entities = asset.get("entities", [])
                    rows.append(self._indexed_row(
                        "inventory", asset["asset_id"], f"{asset['origin']}\0{asset['label'].casefold()}", asset,
                        source_key=asset.get("origin_key"), status=asset["status"], source_type=asset["origin"],
                        semantic_category=entities[0]["entity_type"] if entities else "",
                        collections=set_names, keywords=facet_values,
                        search_text=" ".join([asset["asset_id"], asset["label"], asset["origin"], asset["status"], *entity_names, *set_names, *facet_values, *asset.get("tags", [])]),
                    ))
            except Exception as exc:
                self.library_index_service._record_error(
                    "project/.indexed-dashboard/entity-library", "indexed_dashboard", "provider", str(exc)
                )
        for source in self.narrative_candidate_import_service.list_sources():
            if not source["exists"]:
                continue
            for item in self.narrative_candidate_import_service.list_candidates(source["key"]):
                rows.append(self._indexed_row("scene_candidate", source["key"] + ":" + item["candidate_id"],
                    item["title"].casefold(), item, source_key=source["key"], status=item["import_state"]))
        for asset in self.production_work_summary_service.list_asset_reviews():
            candidate = self.path_service.candidate_image_path(asset)
            locked = self.path_service.locked_image_path(asset)
            payload = {
                **asdict(asset),
                "review_kind": "asset",
                "review_key": f"asset:{asset.character}:{asset.phase}:{asset.asset_id}",
                "title": f"{asset.pipeline} #{asset.asset_id}",
                "candidate_image_path": str(candidate),
                "candidate_image_exists": candidate.is_file(),
                "locked_image_path": str(locked),
                "locked_image_exists": locked.is_file(),
            }
            rows.append(self._indexed_row(
                "image_review_asset", payload["review_key"], payload["title"].casefold(), payload,
                character=asset.character, phase=asset.phase,
            ))
            rows.append(self._indexed_row(
                "image_review", payload["review_key"], payload["title"].casefold(), payload,
                character=asset.character, phase=asset.phase,
            ))
        for task in self.production_work_summary_service._manual_tasks():
            manifest = task.manifest
            key = str(manifest.get("ask_id") or getattr(task, "ask_id", ""))
            rows.append(self._indexed_row(
                "manual_task", key, key, {"ask_id": key},
                character=getattr(task, "character", ""), phase=getattr(task, "phase", ""),
                story_slug=manifest.get("story_slug"), scene_slug=manifest.get("scene_slug"),
            ))
        return rows

    def indexed_list(self, kind: str, **filters):
        return self.library_index_service.repository.query_indexed_list(kind, **filters)

    def indexed_production_work_summary(
        self, workspace: str, character: str = "", phase: str = "",
        story_slug: str = "", scene_slug: str = "",
    ) -> dict:
        current_scope = {}
        if workspace == "character":
            current_scope = {"character_name": character or None, "phase": phase or None}
        elif workspace == "story":
            current_scope = {"story_slug": story_slug or None, "scene_slug": scene_slug or None}
        scopes = {}
        for prefix, scope in (("project", {}), ("current", current_scope)):
            scopes[f"{prefix}_manual"] = {"list_kind": "manual_task", **scope}
            scopes[f"{prefix}_analysis"] = {
                "list_kind": "analysis_pending",
                **(scope if workspace == "story" or prefix == "project" else {}),
            }
            scopes[f"{prefix}_asset"] = {
                "list_kind": (
                    "image_review_asset" if workspace == "character" or prefix == "project" else "__none__"
                ), **(scope if workspace == "character" or prefix == "project" else {})
            }
            scopes[f"{prefix}_scene"] = {
                "list_kind": (
                    "image_review_scene" if workspace == "story" or prefix == "project" else "__none__"
                ), **(scope if workspace == "story" or prefix == "project" else {})
            }
        generation, counts, freshness = self.library_index_service.repository.indexed_list_counts(scopes)
        def payload(prefix: str) -> dict:
            return {
                "prompt_available": counts[f"{prefix}_manual"],
                "analysis_pending": counts[f"{prefix}_analysis"],
                "render_waiting": counts[f"{prefix}_manual"],
                "image_review_waiting": counts[f"{prefix}_asset"] + counts[f"{prefix}_scene"],
            }
        return {
            "scope": {"workspace": workspace, "character": character, "phase": phase,
                      "story_slug": story_slug, "scene_slug": scene_slug},
            "current": payload("current"), "project": payload("project"),
            "generation": generation, "freshness": freshness,
        }

    def refresh_library_index(self) -> dict:
        """Synchronously reconcile successful writes before returning refreshed state."""
        report = self.library_index_service.reconcile()
        if report.get("changed_sources") or report.get("invalidated_scopes"):
            from zet.services.summary_cache import invalidate_summary_cache
            invalidate_summary_cache()
        return report

    def request_library_index_refresh(self):
        """Derived discovery must not delay or fail a successful primary mutation."""
        from zet.services.summary_cache import invalidate_summary_cache
        invalidate_summary_cache()
        self.library_index_reconciler.request_refresh()
        return {"refresh_pending": True}

    def _indexed_write(self, operation):
        result = operation()
        self.request_library_index_refresh()
        return result

    def entity_library_assets(self, **filters):
        return self.entity_library_service.list_assets(**filters)

    def entity_library_asset(self, asset_id: str):
        return self.entity_library_service.get_asset(asset_id)

    def entity_library_update_asset(self, asset_id: str, data: dict):
        asset = self.entity_library_service.update_asset(asset_id, data)
        self.request_library_index_refresh()
        return {"asset": asset, "refresh_warning": ""}

    def entity_library_replace_asset(self, asset_id: str, mime_type: str, data: bytes, *,
                                     expected_version: str, operation_id: str, source: str = "upload"):
        return self._indexed_write(lambda: self.entity_library_service.replace_asset(
            asset_id, mime_type, data, expected_version=expected_version, operation_id=operation_id, source=source))

    def entity_library_apply_generated_image(self, asset_id: str, expected_version: str, mime_type: str,
                                             data: bytes, prompt: str, negative_prompt: str,
                                             request_id: str, result_index: int, *, operation_id: str, production: dict):
        return self._indexed_write(lambda: self.entity_library_service.apply_generated_image(
            asset_id, expected_version, mime_type, data, prompt, negative_prompt, request_id, result_index,
            operation_id=operation_id, production=production))

    def entity_library_import(self, label: str, mime_type: str, data: bytes, **metadata):
        return self._indexed_write(lambda: self.entity_library_service.import_asset(label, mime_type, data, **metadata))

    def entity_library_import_generated_image(self, label: str, mime_type: str, data: bytes, **metadata):
        return self._indexed_write(lambda: self.entity_library_service.import_generated_image(label, mime_type, data, **metadata))

    def entity_library_import_generation_result(self, generation_service, request_id: str, result_index: int, *,
                                                 label: str, entity_id: str = "",
                                                 reference_role: str = "depicted_subject",
                                                 provenance: str = "", inventory_prompts: dict | None = None):
        data, mime_type, generation = generation_service.library_result(request_id, result_index)
        descriptions = inventory_prompts if inventory_prompts is not None else generation_service.inventory_prompts(request_id)
        prompt = descriptions["prompt"]
        negative_prompt = descriptions["negative_prompt"]
        reconstruction = generation.get("reconstruction") or {}
        if reconstruction or entity_id:
            provenance = json.dumps({"details": provenance, "production": generation, "reconstruction": reconstruction,
                                     "render_prompt": generation.get("prompt", ""), "seed": generation.get("seed")}, ensure_ascii=False)
        if entity_id:
            return self._indexed_write(lambda: self.entity_library_service.import_generated_image(
                label, mime_type, data, entity_id=entity_id, reference_role=reference_role,
                provenance=provenance, prompt=prompt, negative_prompt=negative_prompt))
        return self._indexed_write(lambda: self.entity_library_service.import_asset(
            label, mime_type, data, origin="imagegen",
            origin_key=f"imagegen:{hashlib.sha256(data).hexdigest()}",
            prompt=prompt, negative_prompt=negative_prompt,
            provenance_details={"source": "local_image_generation", "request_id": request_id,
                                "result_index": result_index, "details": provenance,
                                "reconstruction": reconstruction, "seed": generation.get("seed"), "production": generation}))

    def entity_library_create_entity(self, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.create_entity(data))

    def entity_library_update_entity(self, entity_id: str, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.update_entity(entity_id, data))

    def entity_library_delete_entity(self, entity_id: str):
        return self._indexed_write(lambda: self.entity_library_service.delete_entity(entity_id))

    def entity_library_update_variant(self, variant_id: str, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.update_variant(variant_id, data))

    def entity_library_delete_variant(self, variant_id: str):
        return self._indexed_write(lambda: self.entity_library_service.delete_variant(variant_id))

    def entity_library_update_facet(self, facet_id: str, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.update_facet(facet_id, data))

    def entity_library_delete_facet(self, facet_id: str):
        return self._indexed_write(lambda: self.entity_library_service.delete_facet(facet_id))

    def entity_library_create_facet(self, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.create_facet(data))

    def entity_library_merge(self, kind: str, source_id: str, target_id: str, token: str, resolutions: dict):
        return self._indexed_write(lambda: self.entity_library_service.merge_records(kind, source_id, target_id, token, resolutions))

    def entity_library_create_set(self, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.create_set(data))

    def entity_library_save_descriptor(self, data: dict):
        return self._indexed_write(lambda: self.entity_library_service.save_descriptor(data))

    def entity_library_save_logical_reference(self, data: dict, reference_key: str = ""):
        return self._indexed_write(lambda: self.entity_library_service.save_logical_reference(data, reference_key))

    def entity_library_backfill_costume_references(self, *, dry_run: bool = True):
        result = self.entity_library_service.backfill_costume_references(dry_run=dry_run)
        if not dry_run:
            self.request_library_index_refresh()
        return result

    def list_assets(self, character: str, phase: str) -> list[Asset]:
        return sorted(self.asset_repository.list_assets(character, phase), key=asset_sort_key)

    def story_workspace_summary(self, story_slug: str):
        """Return Story Telling progress for one story."""
        return self.workspace_summary_service.story_summary(story_slug)

    def list_stories(self):
        return [StoryRecord(s["id"], s["title"], str(self.narrative_scene_service.repository.folder(s["id"])), "", False)
                for s in self.narrative_scene_service.repository.stories()]


















    def list_scenes(self, story_slug):
        return [SceneRecord(story_slug, s["id"], s["title"], str(self.narrative_scene_service.repository.path(story_slug, s["id"])))
                for s in self.narrative_scene_service.story(story_slug)["scenes"]]

    def discovery_context(self) -> DiscoveryContext:
        """Create one request-scoped discovery context for related reads."""
        return DiscoveryContext(self.story_service, self.path_service)








    def scene_image_path(self, story_slug: str, scene_slug: str) -> Path:
        """Read a Narrative final/legacy image, or an unmigrated historical image."""
        try:
            final = next((s for s in self.narrative_scene_service.finished_sources(story_slug)
                          if s["scene_id"] == scene_slug), None)
            if final:
                return Path(final["image_path"])
            return Path(self.narrative_scene_service.legacy_image(story_slug, scene_slug)["image_path"])
        except (ValueError, KeyError):
            try:
                mapped = self.narrative_scene_service.legacy_location(story_slug, scene_slug)
                return Path(self.narrative_scene_service.legacy_image(mapped["story_id"], mapped["scene_id"])["image_path"])
            except KeyError:
                reference = self.story_service.story_reference_service.resolve_scene_reference(
                    f"{{{{SCENE:{story_slug}:{scene_slug}}}}}", story_slug, scene_slug)
                return Path(reference["path"])



    def list_pending_asset_image_reviews(self, character: str = "", phase: str = ""):
        return self.production_work_summary_service.list_asset_reviews(character, phase)

    def production_work_summary(
        self,
        workspace: str,
        character: str = "",
        phase: str = "",
        story_slug: str = "",
        scene_slug: str = "",
    ) -> dict:
        return self.production_work_summary_service.summary(
            workspace,
            character,
            phase,
            story_slug,
            scene_slug,
        )



























    def scene_image_reference_rows(
        self,
        character: str = "",
        text_filter: str = "",
        include_base: bool = False,
        **filters,
    ) -> list[ImageReferenceRow]:
        """List catalog-backed image references for the scene editor."""
        items = self.image_catalog_service.list_items(
            q=text_filter,
            character=character,
            include_base=include_base,
            **filters,
        )
        rows = [ImageReferenceRow(
            tag=item.tag,
            label=item.label,
            character=item.character,
            phase=item.phase,
            kind=item.source_type,
            pipeline=item.pipeline,
            image_path=item.image_path,
            thumbnail_path=item.thumbnail_path,
            costume=item.costume,
            view=item.view,
            available=item.available,
            story_slug=item.story_slug,
            scene_slug=item.scene_slug,
            candidate_pending=item.candidate_pending,
            image_review_key=item.image_review_key,
            catalog_id=item.catalog_id,
            semantic_category=item.semantic_category,
            collections=item.collections,
            keywords=item.keywords,
            is_base_pipeline=item.is_base_pipeline,
            description_status=item.description_status,
            identity_status=item.identity_status,
            costume_status=item.costume_status,
        ) for item in items]
        if self.entity_library_service is not None:
            for asset in self.entity_library_service.list_assets():
                if asset["status"] != "approved":
                    continue
                entity_labels = [item["name"] for item in asset.get("entities", [])]
                label = asset.get("label") or asset["file_name"]
                row_values = dict(
                    label=label, character=", ".join(entity_labels), phase="", kind="entity-library",
                    pipeline=asset["origin"], image_path=asset["image_path"], thumbnail_path=asset["thumbnail_path"],
                    available=True, semantic_category=next(
                        (item.get("entity_type", "") for item in asset.get("entities") or []), ""
                    ),
                    asset_id=asset["asset_id"], origin=asset["origin"], descriptor_ready=asset["descriptor_ready"],
                )
                rows.append(ImageReferenceRow(tag=f"{{{{LIB:ASSET:{asset['asset_id']}}}}}", **row_values))
                logical = asset.get("logical_reference")
                if logical:
                    rows.append(ImageReferenceRow(
                        tag=f"{{{{LIB:REF:{logical['reference_key']}}}}}",
                        **{**row_values, "reference_key": logical["reference_key"], "asset_id": ""},
                    ))
        return rows

    def image_catalog_items(self, *, discovery_context: DiscoveryContext | None = None, **filters):
        if discovery_context is not None:
            filters["discovery_context"] = discovery_context
        return self.image_catalog_service.list_items(**filters)

    def image_catalog_item(self, catalog_id: str):
        return self.image_catalog_service.get_item(catalog_id)

    def update_image_catalog_item(self, catalog_id: str, changes: dict):
        return self.image_catalog_service.update_item(catalog_id, changes)

    def import_image_catalog_item(self, label: str, semantic_category: str, reference_set_id: str, image_bytes: bytes, content_type: str):
        return self.image_catalog_service.import_image(label, semantic_category, reference_set_id, image_bytes, content_type)

    def replace_image_catalog_content(self, catalog_id: str, image_bytes: bytes, content_type: str):
        return self.image_catalog_service.replace_image_content(catalog_id, image_bytes, content_type)

    def delete_image_catalog_item(self, catalog_id: str, force: bool = False):
        return self.image_catalog_service.delete_image(catalog_id, force)

    def bulk_update_image_catalog(self, catalog_ids: list[str], changes: dict):
        return self.image_catalog_service.bulk_update(catalog_ids, changes)

    def image_catalog_organization(self) -> dict:
        return self.image_catalog_service.list_organization()

    def harvest_image_catalog_description(self, catalog_id: str):
        self.harvest_ai_answers()
        return self.image_catalog_service.get_item(catalog_id)

    def character_source_options(self, character: str = "", phase: str = "") -> dict:
        """Return safe dropdown options for a character-source consumer."""
        return self.character_source_service.options(character, phase)

    def image_reference_rows(
        self,
        character: str = "",
        phase: str = "",
        costume: str = "",
        text_filter: str = "",
        scope: str = "context",
        include_unavailable: bool = True,
    ) -> list[ImageReferenceRow]:
        """List reusable image-reference tags with contextual filters."""
        return self.story_service.image_reference_rows(
            character,
            text_filter,
            phase,
            costume,
            scope,
            include_unavailable,
        )

    def resolve_image_reference_tag(self, tag: str) -> dict:
        """Resolve one exact Zet image-reference tag."""
        return self.story_service.story_reference_service.resolve_image_tag(tag)

    def compile_character_source(
        self,
        *,
        character: str,
        phase: str,
        costume_slug: str | None,
        view_token: str,
        selected_sections: tuple[str, ...],
        reference_tags: tuple[str, ...],
    ) -> dict:
        """Compile one immutable character-source snapshot."""
        return self.character_source_service.compile(
            character=character,
            phase=phase,
            costume_slug=costume_slug,
            view_token=view_token,
            selected_sections=selected_sections,
            reference_tags=reference_tags,
        )

    def list_zines(self):
        """List saved zines."""
        return self.zine_service.list_zines()

    def load_zine(self, slug: str):
        """Load one saved zine."""
        return self.zine_service.load_zine(slug)

    def zine_story_scene_sources(self, story_slug: str):
        """List readable story scene images for zine auto-fill."""
        return self.zine_service.story_scene_sources(story_slug)

    def create_zine(self, payload: dict):
        """Create and render a zine."""
        return self.zine_service.create_zine(payload)

    def update_zine(self, slug: str, payload: dict):
        """Update, optionally rename, and render a zine."""
        return self.zine_service.update_zine(slug, payload)

    def regenerate_zine(self, slug: str):
        """Regenerate a zine from its saved image tags."""
        return self.zine_service.regenerate_zine(slug)

    def delete_zine(self, slug: str) -> None:
        """Delete one saved zine folder."""
        self.zine_service.delete_zine(slug)

    def phase_comparison(
        self,
        character: str,
        left_phase: str,
        right_phase: str,
        pipeline: str = "",
        selected_index: int = 0,
        selected_slot_key: str = "",
        left_costume: str = "",
        right_costume: str = "",
    ) -> PhaseComparisonResult:
        """Build a read-only comparison between two character phases."""
        return self.phase_comparison_service.compare(
            character,
            left_phase,
            right_phase,
            pipeline,
            selected_index,
            selected_slot_key,
            left_costume,
            right_costume,
        )

    def compare_side(self, character: str = "", phase: str = "", target: str = ""):
        """Return options and locked images for one comparison side."""
        from zet.services.character_phase_discovery_service import CharacterPhaseDiscoveryService

        discovery = CharacterPhaseDiscoveryService(self.config.base_character_path)
        characters = discovery.list_characters()
        selected_character = character if character in characters else (characters[0] if characters else "")
        phases = discovery.list_phases(selected_character) if selected_character else []
        selected_phase = phase if phase in phases else (phases[0] if phases else "")
        result = self.phase_comparison_service.compare_side(selected_character, selected_phase, target) if selected_phase else {
            "character": selected_character, "phase": "", "target": "pipeline:character-assembly", "targets": [], "views": {}}
        return {**result, "characters": characters, "phases": phases}

    def character_onboarding_options(self):
        """Return options used by new character and phase onboarding."""
        return self.character_onboarding_service.options()

    def character_onboarding_status(self, character: str, phase: str):
        """Return onboarding status for a character phase."""
        return self.character_onboarding_service.status(character, phase)

    def costume_template_status(self, character: str, phase: str, costume: str) -> dict[str, Any]:
        """Return local readiness for one costume template without foundation onboarding."""
        template_path = self.path_service.costume_template_path(character, phase, costume)
        errors: list[str] = []
        try:
            self.costume_service.validate_template_file(template_path)
        except CostumeServiceError as exc:
            errors.append(str(exc))
        return {
            "character": character,
            "phase": phase,
            "costume": costume,
            "template_path": str(template_path),
            "template_exists": template_path.is_file(),
            "template_ready": not errors,
            "validation_errors": errors,
        }

    def character_onboarding_prefill(self, character: str, source_phase: str = ""):
        """Return metadata defaults for a new character or phase."""
        return self.character_onboarding_service.prefill(character, source_phase)

    def save_character_onboarding_draft(self, payload: dict):
        """Create or update a draft character phase template."""
        return self.character_onboarding_service.save_draft(payload)

    def manual_character_options(self):
        """Return the shared template and options for first-character setup."""
        return self.character_onboarding_service.manual_character_options()

    def create_manual_character(self, payload: dict):
        """Validate and publish a manually authored first character."""
        return self.character_onboarding_service.create_manual_character(payload)

    def upload_character_template(self, character: str, phase: str, contents: str, create_only: bool = False):
        """Install and validate an uploaded character image template."""
        return self.character_onboarding_service.upload_template(character, phase, contents, create_only=create_only)

    def initialize_character_foundation(self, character: str, phase: str) -> None:
        """Create foundation assets for a validated character phase."""
        self.character_onboarding_service.initialize_foundation(character, phase)

    def asset(self, character: str, phase: str, asset_id: int) -> AssetRef:
        return AssetRef(self, character, phase, asset_id)

    def prompt_review_context(self, character: str, phase: str, asset_id: int) -> PromptReviewContext:
        return self.prompt_review_service.get_context(character, phase, asset_id)

    def generate_local_test_render(self, character: str, phase: str, asset_id: int):
        return self.prompt_review_service.generate_local_test_render(character, phase, asset_id)

    def stage_prompt_condense_ask(self, character: str, phase: str, asset_id: int, force: bool = False):
        return self.ai_proxy_service.stage_prompt_condense_ask_if_enabled(character, phase, asset_id, force)

    def stage_prompt_inspection_render_ask(self, character: str, phase: str, asset_id: int):
        return self.ai_proxy_service.stage_prompt_inspection_render_ask_if_enabled(character, phase, asset_id)

    def stage_render_task_prompt_condense_ask(
        self,
        manifest: dict,
        prompt_path: Path,
        target_output_dir: Path,
        force: bool = False,
    ):
        return self.ai_proxy_service.stage_render_task_prompt_condense_ask_if_enabled(manifest, prompt_path, target_output_dir, force)

    def stage_render_task_local_render_ask(
        self,
        manifest: dict,
        prompt_path: Path,
        target_output_dir: Path,
        *,
        allow_parallel: bool = False,
        seed: int | None = None,
        checkpoint: str | None = None,
    ):
        return self.ai_proxy_service.stage_render_task_local_render_ask(
            manifest,
            prompt_path,
            target_output_dir,
            allow_parallel=allow_parallel,
            seed=seed,
            checkpoint=checkpoint,
        )


    def recompile_prompt_review(
        self,
        character: str,
        phase: str,
        asset_id: int,
        invalidate_review_artifacts: bool = False,
    ) -> PromptReviewContext:
        with self.asset_repository.transaction(character, phase):
            context = self.prompt_review_service.recompile(character, phase, asset_id, invalidate_review_artifacts)
            self.ai_proxy_service.stage_current_ai_ask(character, phase, asset_id)
            return context

    def harvest_ai_answers(self):
        results = []
        for universe in self.universe_service.list_universes():
            try:
                target = self if universe["universe_id"] == self.universe_id else ZetApp.from_config(
                    self.config_path, universe_id=universe["universe_id"]
                )
                results.extend(target._harvest_current_universe())
            except Exception:
                import logging
                logging.getLogger(__name__).exception("AI collection failed for %s", universe["universe_id"])
        return results

    def _harvest_current_universe(self):
        import logging
        results = []
        refresh_needed = False
        try:
            results.extend(self.asset_service.harvest_ai_answers())
            refresh_needed = bool(results)
        except Exception:
            # A failed harvest may have completed part of its publication before
            # raising. Keep the refresh on this uncertain path.
            refresh_needed = True
            logging.getLogger(__name__).exception("Asset answer collection failed for %s", self.universe_id)
        if refresh_needed:
            self.request_library_index_refresh()
        return results






    def run_available_workers(self, character: str, phase: str):
        return self.asset_service.run_available_workers(character, phase)

    def advance_assets(self, character: str, phase: str, asset_ids: list[int]) -> list[dict]:
        """Advance each requested non-locked asset as far as its current worker allows."""
        results = []
        for asset_id in asset_ids:
            try:
                asset = self.asset_repository.get_asset(character, phase, int(asset_id))
                if asset.asset_state == "LOCKED" or asset.pipeline_stage == "LOCKED":
                    results.append(
                        {
                            "asset_id": asset.asset_id,
                            "status": "SKIPPED",
                            "message": "Asset is locked.",
                            "before_stage": asset.pipeline_stage,
                            "after_stage": asset.pipeline_stage,
                        }
                    )
                    continue
                before_stage = asset.pipeline_stage
                before_actor = asset.actor
                result = self.asset_service.run_current_worker_chain(character, phase, asset.asset_id)
                progressed = result.asset.pipeline_stage != before_stage or result.asset.actor != before_actor
                if result.asset.pipeline_stage == "ERROR":
                    status = "ERROR"
                elif progressed:
                    status = "ADVANCED"
                else:
                    status = "WAITING" if result.worker_count else "SKIPPED"
                results.append(
                    {
                        "asset_id": result.asset.asset_id,
                        "status": status,
                        "message": " | ".join(result.messages) or "No worker ran.",
                        "worker_count": result.worker_count,
                        "before_stage": before_stage,
                        "before_actor": before_actor,
                        "after_stage": result.asset.pipeline_stage,
                        "after_actor": result.asset.actor,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "asset_id": int(asset_id),
                        "status": "ERROR",
                        "message": str(exc),
                    }
                )
        return results

    def reset_pipeline_assets_to_render(
        self,
        character: str,
        phase: str,
        pipeline_name: str,
        include_locked: bool = False,
    ) -> list[BatchRenderResetResult]:
        return self.asset_service.reset_pipeline_assets_to_render(character, phase, pipeline_name, include_locked)

    def preview_pipeline_assets_to_render(
        self,
        character: str,
        phase: str,
        pipeline_name: str,
        include_locked: bool = False,
    ) -> list[BatchRenderResetPreviewResult]:
        return self.asset_service.preview_pipeline_assets_to_render(character, phase, pipeline_name, include_locked)

    def fail_render_review_to_render(self, character: str, phase: str, asset_id: int, reason: str = "") -> Asset:
        return self.asset_service.fail_render_review_to_render(character, phase, asset_id, reason)

    def render_review_comment(self, character: str, phase: str, asset_id: int) -> str:
        """Read the render-review comment for an asset."""
        return self.asset_service.get_render_review_comment(character, phase, asset_id)

    def save_render_review_comment(self, character: str, phase: str, asset_id: int, comment: str) -> str:
        """Save the render-review comment for an asset."""
        return self.asset_service.save_render_review_comment(character, phase, asset_id, comment)

    def queue_snapshot(self):
        return self.ai_proxy_service.queue_snapshot()

    def codex_jobs(self):
        from zet.services.local_body_reference_service import LocalBodyReferenceService

        return LocalBodyReferenceService(self, Path(__file__).resolve().parents[1]).list_codex_jobs()

    def inspect_manual_render_publications(self) -> list[dict]:
        """Inspect manual-render publication journals and staging bundles."""
        return self.manual_render_publication_service.inspect(
            dependency_validator=lambda manifest: not bool(manifest.get("story_slug")),
        )

    def recover_manual_render_publication(self, ask_id: str):
        """Explicitly recover one complete manual-render publication."""
        return self.manual_render_publication_service.recover(
            ask_id,
            dependency_validator=lambda manifest: not bool(manifest.get("story_slug")),
        )

    def asset_ai_proxy_status(self, asset_id: int):
        return self.ai_proxy_service.asset_job_status(asset_id)

    def archive_harvested_answers(self):
        """Archive harvested AI answer folders."""
        return self._indexed_write(self.ai_proxy_service.archive_harvested_answers)

    def delete_failed_ai_job(self, job_id: str) -> dict:
        """Discard a job, including active work; retain this name for API compatibility."""
        from zet.services.ai_job_cleanup_service import AIJobCleanupService
        return AIJobCleanupService(self.ai_proxy_service.ai_proxy_path_service).delete(job_id)

    def cleanup_ai_queue(self) -> dict:
        """Report legacy queue cleanup candidates without deleting files."""
        return self.ai_proxy_service.cleanup_ai_queue()

    def harvested_answer_count(self) -> int:
        return self.ai_proxy_service.harvested_answer_count()

    def recent_ai_harvests(self, limit: int = 20):
        from zet.services.ai_queue_query_service import AIQueueQueryService
        return AIQueueQueryService(self.ai_proxy_service.ai_proxy_path_service).query(history=True, limit=limit)["items"]

    def backfill_ai_harvest_history(self, batch_size: int = 200) -> dict:
        return self.library_index_service.backfill_history(batch_size=batch_size)

    def process_statuses(self):
        return self.process_service.statuses()

    def start_process(self, process_id: str):
        return self.process_service.start(process_id)

    def stop_process(self, process_id: str):
        return self.process_service.stop(process_id)

    def restart_process(self, process_id: str):
        return self.process_service.restart(process_id)

    def restart_zet(self):
        return self.process_service.restart_zet()

    def pipeline_control_snapshot(self, character: str, phase: str) -> PipelineControlSnapshot:
        return self.pipeline_control_service.snapshot(character, phase)

    def save_automation_settings(self, settings: AutomationSettings) -> None:
        self.pipeline_control_service.save_automation_settings(settings)

    def list_turnaround_rows(self, character: str, phase: str) -> list[TurnaroundRow]:
        """List dashboard rows for turnaround sheet generation."""
        return self.turnaround_service.list_rows(character, phase)

    def turnaround_row(self, character: str, phase: str, turnaround_id: str) -> TurnaroundRow:
        """Return one dashboard row for a turnaround sheet."""
        return self.turnaround_service.get_row(character, phase, turnaround_id)

    def generate_turnaround(
        self,
        character: str,
        phase: str,
        turnaround_id: str,
        detection_tolerance: float | None = None,
    ) -> TurnaroundRow:
        """Generate a candidate turnaround sheet for review."""
        return self.turnaround_service.generate_candidate(character, phase, turnaround_id, detection_tolerance)

    def promote_turnaround_to_locked(
        self,
        character: str,
        phase: str,
        turnaround_id: str,
        replace_existing: bool = False,
    ) -> TurnaroundRow:
        """Promote a reviewed turnaround candidate to the locked reference image."""
        return self.turnaround_service.promote_to_locked(character, phase, turnaround_id, replace_existing)

    def save_partial_turnaround(
        self,
        character: str,
        phase: str,
        parent_turnaround_id: str,
        label: str,
        crop_percent: float,
        detection_tolerance: float | None = None,
    ) -> TurnaroundRow:
        """Create or update a partial turnaround sheet under a full turnaround."""
        return self.turnaround_service.upsert_partial_sheet(
            character,
            phase,
            parent_turnaround_id,
            label,
            crop_percent,
            detection_tolerance,
        )

    def update_partial_turnaround(
        self,
        character: str,
        phase: str,
        partial_turnaround_id: str,
        label: str,
        crop_percent: float,
        detection_tolerance: float | None = None,
    ) -> TurnaroundRow:
        """Update and regenerate an existing partial turnaround sheet."""
        return self.turnaround_service.update_partial_sheet(
            character,
            phase,
            partial_turnaround_id,
            label,
            crop_percent,
            detection_tolerance,
        )

    def delete_partial_turnaround(self, character: str, phase: str, partial_turnaround_id: str) -> TurnaroundRow:
        """Delete an auxiliary partial turnaround sheet."""
        return self.turnaround_service.delete_partial_sheet(character, phase, partial_turnaround_id)

    def list_identity_keys(self, character: str, phase: str):
        """List saved identity keys for a character phase."""
        return self.identity_key_service.list_identity_keys(character, phase)

    def local_asset_sources(self, character: str, phase: str, pipeline: str = ""):
        """List checksum-verified local locks for derived character workflows."""
        return self.local_asset_source_service.list_sources(character, phase, pipeline)

    def identity_key(self, character: str, phase: str, identity_key_id: str):
        """Return one saved identity key."""
        return self.identity_key_service.get_identity_key(character, phase, identity_key_id)

    def identity_key_editor(self, character: str, phase: str, identity_key_id: str):
        return self.identity_key_service.editor_data(character, phase, identity_key_id)

    def set_identity_key_locked(self, character: str, phase: str, identity_key_id: str, locked: bool):
        return self._indexed_write(
            lambda: self.identity_key_service.set_locked(character, phase, identity_key_id, locked)
        )

    def preview_identity_key(
        self,
        character: str,
        phase: str,
        source_asset_id: int | None,
        label: str,
        crop_percent: float,
        identity_key_id: str | None = None,
        source_local_key: str | None = None,
        *, crop_box=None, expected_source_sha256=None, expected_source_size=None,
        expected_updated_at=None,
    ) -> IdentityKeyPreview:
        """Generate an identity key preview crop."""
        return self.identity_key_service.preview_identity_key(
            character,
            phase,
            source_asset_id,
            label,
            crop_percent,
            identity_key_id,
            source_local_key,
            crop_box=crop_box, expected_source_sha256=expected_source_sha256,
            expected_source_size=expected_source_size, expected_updated_at=expected_updated_at,
        )

    def save_identity_key(
        self,
        character: str,
        phase: str,
        source_asset_id: int | None,
        label: str,
        crop_percent: float,
        identity_key_id: str | None = None,
        source_local_key: str | None = None,
        *, crop_box=None, expected_source_sha256=None, expected_source_size=None,
        expected_updated_at=None,
    ):
        """Save or update an identity key crop."""
        return self._indexed_write(lambda: self.identity_key_service.save_identity_key(
            character,
            phase,
            source_asset_id,
            label,
            crop_percent,
            identity_key_id,
            source_local_key,
            crop_box=crop_box, expected_source_sha256=expected_source_sha256,
            expected_source_size=expected_source_size, expected_updated_at=expected_updated_at,
        ))

    def delete_identity_key(self, character: str, phase: str, identity_key_id: str):
        """Delete an identity key."""
        return self.identity_key_service.delete_identity_key(character, phase, identity_key_id)

    def list_costumes(self, character: str, phase: str, *, include_asset_counts: bool = True):
        """List costume templates for a character phase."""
        return self.costume_service.list_costumes(character, phase, include_asset_counts=include_asset_counts)

    def list_costume_closet(self, character: str, phase: str):
        return self.costume_service.list_closet(character, phase)

    def copy_costume_from_closet(self, character: str, phase: str, source_id: str, name: str, revision: str):
        return self.costume_service.copy_from_closet(character, phase, source_id, name, revision)

    def create_costume(self, character: str, phase: str, costume_name: str, markdown: str) -> CostumeCreateResult:
        """Create a costume template and its Costume-Dressing assets."""
        return self.costume_service.create_costume(character, phase, costume_name, markdown)

    def update_costume(self, character: str, phase: str, costume_slug: str, costume_name: str) -> CostumeUpdateResult:
        """Update a costume template and its Costume-Dressing assets."""
        return self.costume_service.update_costume(character, phase, costume_slug, costume_name)

    def delete_character_phase(self, character: str, phase: str, **confirmation) -> str:
        """Move a character phase and its related library data to deleted storage."""
        result = self._indexed_write(lambda: self.library_deletion_service.delete_phase(character, phase, **confirmation))
        from zet.services.todo_service import TodoService
        TodoService(self).clear_owner(f"phase-delete:{character}:{phase}", character=character, phase=phase)
        return result

    def delete_character(self, character: str, **confirmation) -> str:
        result = self._indexed_write(lambda: self.library_deletion_service.delete_character(character, **confirmation))
        from zet.services.todo_service import TodoService
        TodoService(self).clear_owner(f"character-delete:{character}", character=character)
        return result

    def rename_character_or_phase(self, character: str, phase: str, new_name: str, scope: str):
        from zet.services.character_management_service import CharacterManagementService
        result = CharacterManagementService(self).rename(character, phase, new_name=new_name, scope=scope)
        self.request_library_index_refresh()
        return result

    def delete_costume(self, character: str, phase: str, costume_slug: str, **confirmation) -> str:
        """Move a costume and its related library data to deleted storage."""
        disposition = confirmation.pop("disposition", "delete")
        if disposition not in {"delete", "closet"}:
            raise ValueError("Choose Delete or Put in Closet.")
        if disposition == "closet" and confirmation.get("confirm_ids") is not None:
            from uuid import uuid4
            from zet.services.atomic_file_service import write_bytes_atomic, replace_with_retry
            from zet.services.workflow_storage import file_lock
            source = next((Path(item.path) for item in self.list_costumes(character, phase) if item.slug == costume_slug), None)
            if source is None:
                raise ValueError("Costume is unavailable.")
            closet = self.path_service.costume_closet_path()
            with file_lock(closet / ".closet.lock"):
                destination = closet / source.name
                suffix = 2
                while destination.exists():
                    destination = closet / f"{source.stem}_{suffix}{source.suffix}"
                    suffix += 1
                staged = closet / f".pending-{uuid4().hex}.tmp"
                write_bytes_atomic(staged, source.read_bytes())
                try:
                    archive = self.library_deletion_service.delete_costume(character, phase, costume_slug, **confirmation)
                except Exception:
                    staged.unlink(missing_ok=True)
                    raise
                try:
                    replace_with_retry(staged, destination)
                except OSError as exc:
                    self.request_library_index_refresh()
                    raise ValueError(f"Costume removed. Recover the staged Closet template from {staged}. Archive: {archive}") from exc
        else:
            archive = self.library_deletion_service.delete_costume(character, phase, costume_slug, **confirmation)
        from zet.services.todo_service import TodoService
        TodoService(self).clear_owner(f"costume-delete:{character}:{phase}:{costume_slug}",
            character=character, phase=phase, costume=costume_slug)
        self.request_library_index_refresh()
        return archive

    def list_scene_appearances(self, character: str, phase: str):
        """List reusable Scene Appearance definitions for a character phase."""
        return self.scene_appearance_service.list_definitions(character, phase)

    def create_scene_appearance(
        self,
        character: str,
        phase: str,
        appearance_id: str,
        name: str,
        costume: str,
        instructions: str,
        supporting_references: list[dict],
    ) -> SceneAppearanceCreateResult:
        """Create one Scene Appearance definition and its eight view assets."""
        return self.scene_appearance_service.create(
            character, phase, appearance_id, name, costume, instructions, supporting_references
        )

    def update_scene_appearance(
        self,
        character: str,
        phase: str,
        appearance_id: str,
        name: str,
        costume: str,
        instructions: str,
        supporting_references: list[dict],
    ) -> SceneAppearanceUpdateResult:
        """Update one Scene Appearance and invalidate its assets when render inputs change."""
        return self.scene_appearance_service.update(
            character, phase, appearance_id, name, costume, instructions, supporting_references
        )

    def list_expression_assets(self, character: str, phase: str):
        """List Expression assets for a character phase."""
        return self.expression_service.list_expression_assets(character, phase)

    def list_expression_definitions(self, character: str, phase: str):
        """List expression definitions for a character phase."""
        return self.expression_service.list_expression_definitions(character, phase)

    def create_expression(
        self,
        character: str,
        phase: str,
        label: str,
        identity_key_id: str,
        markdown: str,
    ) -> ExpressionCreateResult:
        """Create an expression definition and its Expression asset."""
        return self.expression_service.create_expression(character, phase, label, identity_key_id, markdown)

    def update_expression(
        self,
        character: str,
        phase: str,
        asset_id: int,
        label: str,
        identity_key_id: str,
        regenerate: bool = False,
    ) -> ExpressionUpdateResult:
        """Update an expression definition and optionally reset it for regeneration."""
        result = self.expression_service.update_expression(character, phase, asset_id, label, identity_key_id)
        if regenerate:
            regenerated = self.asset_service.regenerate(character, phase, asset_id)
            return ExpressionUpdateResult(expression=result.expression, asset=regenerated)
        return result
