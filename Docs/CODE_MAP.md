# Capability code map

Shared reusable instructions: `llm_role_service.py` owns explicit role/task
bindings; `llm_skill_service.prepare_instructions` resolves repository-owned
resources for file and HTTP adapters. See [LLM roles](COMPONENTS/LLM_ROLES.md)
and [ADR 0080](DECISIONS/0080-shared-llm-instruction-preparation.md).

Inventory universe isolation (2026-12-03):
[`inventory_context.py`](../zet/web/inventory_context.py) owns guarded HTTP families
and header/query agreement before route execution in `web/app.py`.
[`inventory_client.js`](../zet/web/static/inventory_client.js) owns captured browser
context, image reads/conversion, asset lookup and imports. Shared input/picker,
Character/Costume references, Narrative/Minor Character imports and reconstruction
use that owner. The image-catalog migrator binds selected/explicit config first.
Existing domain services retain publication, lock and storage policy. See
[Library](COMPONENTS/LIBRARY.md#explicit-inventory-universe) and
[ADR 0066](DECISIONS/0066-explicit-inventory-universe.md).

Mirrored Candidate Board images: `view_conditioning_service.MIRRORED_VIEWS`
owns the paired official orientations. Character Asset Container and active Minor
Character boards mirror a locked candidate into the first available partner slot
and publish it through their existing lock transactions. The shared board
component owns paired mirror/lock icons and lock, unlock, and clear treatments,
including Narrative and Image Generation. See
[Candidate Board](COMPONENTS/CANDIDATE_BOARD.md#mirrored-view-lock-action).

Inventory detail and replacement (2026-12-02):
[`EntityLibraryService`](../zet/services/entity_library_service.py) owns
`replacement_info`, shared `_replace_image`, and same-ID upload/generated
adapters. `ZetApp` and the entity/image-generation routes pass reviewed target
versions and operation IDs; `ImageGenerationWorkspace.publish` retains candidate
assignment fencing. [`image_inventory_picker.js`](../zet/web/static/image_inventory_picker.js)
owns paged replacement target selection and shared old/new review.
`zet.js`, detail markup/scoped CSS, and `image_generation.js` own local feedback
and the compact Tags-only editing flow. The Minor Character detail handoff is
removed; its workspace and compatibility services remain. See
[Library](COMPONENTS/LIBRARY.md#inventory-replacement-and-detail-editing) and
[ADR 0063](DECISIONS/0063-inventory-image-replacement.md). Existing Inventory,
Image Generation, reconstruction, and Minor Character scenarios preserve their
approved purposes; disposable checks cover replacement and layout.

Grouped character/costume templates (2026-12-02):
[`character_template_layout_service.py`](../zet/services/character_template_layout_service.py)
owns physical groups, stable logical roles, conversion, role edits and shared AI
template-authoring instructions. The section parser delegates role expansion to it.
Source Editor, Character/Costume Wizard and
section editing use that boundary; existing compilers retain their logical inputs.
[`character_template_migration_service.py`](../zet/services/character_template_migration_service.py)
and [`migrate_character_templates.py`](../zet/scripts/migrate_character_templates.py)
own reviewed current-master report/apply/resume/restore. See
[Prompts](COMPONENTS/PROMPTS.md#grouped-character-and-costume-authoring-2026-12-02).

Versioned shared templates (issue #350):
[`shared_template_service.py`](../zet/services/shared_template_service.py) owns
version 1 marker, heading, metadata, bullet and selector parsing, source lines,
and context-based selection with explicit workspace, independent view axes,
wardrobe state, review-only roles and Expression slots. `TemplateValidationService` routes marked sources
through that reader. `CharacterOnboardingService` and `CostumeService` accept
the marked structure without requiring legacy section markers. The legacy
compiler section reader rejects marked input until its workflow adopts shared
selection. [`seed_template_exercise.py`](../zet/scripts/seed_template_exercise.py)
uses the running Test app's universe and Inventory APIs with a hash manifest to
seed selected source masters, reference images, mapped Inventory entity roles
and reference-set memberships, the checked-in synthetic Mira case, and an
unlinked-subject Narrative reference-order fixture with proposed contexts for
#353. Test IDs are local to its catalog. See [Prompts](COMPONENTS/PROMPTS.md#versioned-shared-templates-issue-350)
and [Test fixture staging](DEVELOPMENT.md#issue-350-template-exercise-fixture).

## Current maintenance routes

Head-turn Poses (issue #335): [`CostumePoseService`](../zet/services/costume_pose_service.py)
and [`CostumePoseRepository`](../zet/repositories/costume_pose_repository.py) own
pair state, current Dressing/Head lock summaries, render admission, source-change
advice, retry, review and Inventory publication. Pair boards adapt the shared
Candidate Board with four slots and scoped original/captured-image routes. The Pose
service owns accepted batch preparation, candidate deletion and replacement cleanup.
`RecentRenderStore` removes previews for discarded candidates. `AIJobCoordinator`
collects and resumes Pose-owned render attempts. `costume_pose_router.py` is the universe-guarded
transport, `costume_poses.js` owns the Poses page, and the shared Inventory lock
service owns catalog receipts. `TodoService` records selected completed Pose pairs,
links back to the exact board and clears the reminder on lock or regeneration.
`CostumePoseTemplateService` owns scoped guidance,
optimistic edits and deterministic prompt compilation from
`Config/Prompt_Templates/costume_pose_v2.md`. The Pose view service owns supported
turn offsets and signed body-to-head turn steps. The master emphasizes the
lower-body pose and facing from the Dressing image, the target head view and
appearance from the Head image, and a natural transition with proportionate
head scale. It avoids rigid body-part lists and extra rear-view clauses.
`AIWorkflowService` owns durable
Pose guidance-review continuation. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#head-turn-poses-issue-335)
and [Dashboard UI](COMPONENTS/DASHBOARD_UI.md#head-turn-poses-issue-335).

Image previews: `ImageThumbnailService` owns bounded PNG rendering and the
machine-local cache. `zet/web/image_preview.py` provides private conditional
responses after each route resolves its authorized source. Shared image controls
own full-resolution Copy. `ImageGenerationWorkspace.list_assets` caches display
summaries from atomic asset records. See [ADR 0088](DECISIONS/0088-shared-image-previews.md).

Scoped Narrative revisions: [`NarrativeRevisionService`](../zet/services/narrative_revision_service.py)
owns bounded proposals, captured basis, field/group preview, and durable apply
recovery; [`NarrativeRevisionRepository`](../zet/repositories/narrative_revision_repository.py)
owns session/attempt/receipt files. [`NarrativeRepository`](../zet/repositories/narrative_repository.py)
serializes the per-story reservation check with writes and deletes and provides
side-effect-free normalized revision reads. `narrative_router.py` owns thin
revision endpoints; `narrative.js` mounts and disposes
[`narrative_revision.js`](../zet/web/static/narrative_revision.js) on saved story
pages. The normal element workspace retains reference/study binding ownership.
See [Narrative](COMPONENTS/NARRATIVE.md#scoped-revisions-of-existing-stories-issue-185),
[ADR 0087](DECISIONS/0087-reviewed-narrative-revisions.md), and the active
[completed issue plan](../plans/completed/issue-185-scoped-narrative-revision.md).

Image editing: [`ImageEditService`](../zet/services/image_edit_service.py) owns
source admission, canonical raster transforms, preview and idempotent Inventory
copy publication. [`image_edit_router.py`](../zet/web/image_edit_router.py) is the
universe-guarded transport; [`image_editor.js`](../zet/web/static/image_editor.js)
and `image_crop_editor.js` own the reusable dialog and rectangle interaction.
`narrative.js` provides the element-reference adapter and existing **Save element**
commit. No Narrative schema or new persistence owner is needed. See
[Narrative](COMPONENTS/NARRATIVE.md) and [ADR 0086](DECISIONS/0086-narrative-reference-image-editor.md).

AI Queue cancellation: `AIJobCleanupService` owns durable discard intent and
deferred job-scoped cleanup. `AIJobCoordinator._settle_deleted` invokes existing
domain collectors before request removal; `FileProxyClient.withdraw_queued`
shares atomic Ask withdrawal with `ImageProductionService`. `ai_queue.js` uses
the existing DELETE route for Cancel job and retained-failure deletion. See
[Shared AI jobs](COMPONENTS/AI_JOBS.md#cancelling-jobs-and-deleting-retained-failures).
Narrative story continuity: `NarrativeContinuityService` owns optional story
participant/fact records, validation, review and bounded context resolution.
`NarrativeSceneService` supplies assigned target context to prompt preparation;
`AskContextService` admits explicit story discussion offers. Story editing and
scene review controls live in `narrative.js`; the service API is in
`narrative_router.py`. See [Narrative](COMPONENTS/NARRATIVE.md#story-continuity-issue-182).

Manual narrative studies: `NarrativeStudyService` and `NarrativeStudyRepository`
own universe-scoped versioned authoring and source links. `NarrativeSceneService`
owns explicit element bindings. `narrative_study_router.py` and
`narrative_studies.js` provide the manual dashboard; `narrative_prompt_service.py`
excludes study bindings from visual freshness and production evidence. See
[Narrative](COMPONENTS/NARRATIVE.md) and ADR 0082.

General question chat: `GeneralChatService` and `GeneralChatRepository` own
universe-scoped transcript/model state, immutable prepared attempts, image
snapshots, context admission, retry prefixes and clear fencing. Codex publication
returns the short submitter after recording a stable job/attempt owner;
`AIJobCoordinator` alone applies its result/failure. `AIProxyHttpService` sends
the same prepared instruction source through its configured listener.
`/api/general-chat` enforces explicit universe ownership; `general_chat_ui.js`
owns the shared header and workspace composer, scope preview, attachment selection and active-only polling. See
[AI Jobs](COMPONENTS/AI_JOBS.md#general-question-chat) and
[ADR 0079](DECISIONS/0079-short-general-question-chat.md).
`AskContextService` validates bounded, universe-owned projections, exposes only
explicitly bound Narrative, study and template-workspace image choices and rechecks preview membership
and checksums before serving a selected attachment. `general_chat_router.py`
owns the thin context-image transport route. `AskContextService` enforces
the preview digest at Send. `NarrativeSceneService.ask_context` owns a read-only
projection using the same effective visual inheritance helper as target detail;
`SourceEditorService` supplies canonical template reads. Saved/draft content,
per-turn summary and prepared provider inputs stay bound to the submitted attempt.
GeneralChatService._prepare_attempt scopes provider history to the current
conversation segment. See [ADR 0090](DECISIONS/0090-ask-workspace-context.md).
`NarrativeDiagnosticService` owns bounded current/candidate evidence projections
through `revision_read`; Ask selects the fixed diagnostic guidance profile from
that captured context. Candidate image attachments are membership/hash checked
and use the existing Ask image snapshot. Narrative's explicit Explain actions
open this flow. See [Narrative prompt diagnostics](COMPONENTS/NARRATIVE.md) and
[the completed issue #186 plan](../plans/completed/issue-186-narrative-prompt-diagnostics.md).
The global Config pipeline-controls form saves `AIProxy.HttpBaseURL` and downtime
fill enabled, quality, and idle-wait settings in the active release config. The
Test release manager carries those dashboard-owned values forward from the prior
verified release while preparing each new release.

Authorized deployment from coding shells: `Update_Release.ps1` and
`Update_Test.ps1` accept `-AuthorizedDeployment` and share the fixed-target
[`authorized_deployment.py`](../zet/scripts/authorized_deployment.py) child launcher.
It removes `ZET_WORKER_MODE` only from the selected deployment manager child's
environment. `ConfigService` retains ordinary development protection. Authorization
and handoff policy is in [the workflow](../.github/CODEX_WORKFLOW.md#authorized-deployment-from-a-coding-shell).

Issue board synchronization: `issue_workflow_labels.py` owns shared workflow
labels; `IssueWorkerService.checkpoint` and the `issue_worker` CLI pair plan-ready
with needs-input. [`ProjectBoardSyncService`](../zet/services/project_board_sync_service.py)
owns lifecycle mapping, personal-project discovery, preview, and verified writes;
[`sync_project_board.py`](../zet/scripts/sync_project_board.py) runs it without
ZetApp or runtime state. [The Action](../.github/workflows/sync-project-board.yml)
serializes issue events and manually requested repairs. See
[workflow setup and repair](../.github/CODEX_WORKFLOW.md#project-synchronization-setup-and-repair).
Use disposable contract checks plus the existing E2E baseline; no maintained
board-automation scenario is added. Activation requires project credentials and
verification of Attention/Labels in the actual saved Status board.

Worktree dev staging and launch: [`dev_environment_service.py`](../zet/services/dev_environment_service.py)
owns read-only source discovery, isolated session copies, copied-job activation,
and the private AI_Proxy launch; [`dev_environment.py`](../zet/scripts/dev_environment.py)
exposes the CLI. [`dev_environment_preparation.py`](../zet/services/dev_environment_preparation.py)
rebases typed owner paths and cancels unselected copied execution state once
before first launch. It retains external compiler-source provenance as inert
Dev evidence and recognizes saved local Wizard image URLs. Full-universe staging
can explicitly omit archived deletions with `--exclude-deleted`.
`ConfigService` validates all managed session destinations;
`ZetApp.from_config` rejects unprepared sessions. The ordinary coordinator and
domain readers retain their normal collection and recovery behavior. Downtime
services reject development sessions. See [the dev guide](DEV_ENVIRONMENT.md).
Pending proxy-job staging supports focused Character/Narrative selection and a
full-universe fallback. Disposable checks verified private process lifecycle,
continuation activation, source preservation and prepared-result placement;
real provider replay remains a first-use operational check.

Downtime filling: [DowntimeRenderService](../zet/services/downtime_render_service.py)
owns cadence, activity gating, the read-only next-run projection, local-time
allowances shared across universes, idle-episode fencing, typed adapter dispatch
and management navigation;
[DowntimeRenderRepository](../zet/repositories/downtime_render_repository.py) owns
universe enrollment. Domain `fill_downtime` methods in Character containers, Minor
Characters, Narrative generation and Image Generation own readiness and bounded
admission; `fill_downtime_slots` accounts for durable slot reservations under their
domain locks. `ConfigService.downtime_settings` owns validation shared by load and
settings persistence; `load_downtime_settings` refreshes admission values without
reconstructing apps. The Config page uses the existing automation save contract.
The coordinator hosts the pass under its existing lease. The
[router](../zet/web/downtime_render_router.py) and
[shared UI](../zet/web/static/downtime_render.js) expose toggles, the localized
next-run estimate on the overview, and the Tools page.
The Tools page's manual actions use the same service: `AIJobCoordinator.run_downtime_now`
holds the existing lease while shared `_admit` processes only matching listed
enrollment IDs; `DowntimeRenderService.turn_all_off` validates visible owners and
calls repository `disable_snapshot`. Listing exposes manual availability separately
from the combined image/MP4 next-run display. Neither action dispatches MP4 exports.
Before enrollment and staging, domain adapters check current-slot candidate locks;
locked boards stay off without an error. Image Generation has no candidate lock
field and retains its existing behavior.
The listing projects current Costume and optional Outerwear names from Dressing
container identity; saved enrollment labels remain the fallback for other board
kinds. Costume template renames update matching Downtime identities through the
universe enrollment repository, preserving enrollment IDs.
Disposable fixtures cover the new boundary; existing approved scenarios cover
surrounding workflows without a new permanent scenario. See
[ADR 0067](DECISIONS/0067-downtime-rendering.md) and
[ADR 0074](DECISIONS/0074-downtime-render-budgets.md).

Start here for active changes. Follow the owning component and named source, then
inspect the relevant existing assertions. Dated notes below may record superseded
workflows; a historical filename is not evidence of an active entry point.
[Testing](Testing.md#maintained-e2e-baseline-2026-11-23) owns the current scenario
inventory and coverage policy. The [completed maintenance plan](../plans/completed/ai-ownership-maintenance.md)
records the retirement manifest and validation limits.

| Change | Entry and authoritative owners | Persistence / boundary | Existing validation route |
| --- | --- | --- | --- |
| Character preparation, candidate actions or publication | [container router](../zet/web/character_asset_container_router.py), [CharacterAssetContainerService](../zet/services/character_asset_container_service.py); [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md) | Universe-scoped container boards; approved Inventory records and publication journals | S2 plus Character board-safety, recovery and upstream-input workflow scenarios |
| Character Overview downtime shortcut | [LocalCharacterOverviewService.enable_downtime](../zet/services/local_character_overview_service.py), `POST /api/local/character-overview/fill-downtime` in `web/app.py`, and `character_hub.js`; [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#character-overview-hub) | Fresh current-lock projection selects views; existing DowntimeRenderService/repository own typed enrollment and universe storage | Character management and S2 cover surrounding workflows; shortcut requires focused disposable service/API and browser checks |
| Wizard or Minor Character maintenance | [CharacterWizardService](../zet/services/character_wizard_service.py), [CostumeWizardService](../zet/services/costume_wizard_service.py), [MinorCharacterService](../zet/services/minor_character_service.py); [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md) | Independent wizard sessions and MinorCharacterCollections; private Costume trial adapter is retained; [orientation wording](../zet/services/minor_character_orientation.py) has one shared owner | Existing Character Wizard, Costume Wizard and Minor Character workflow scenarios; authoring equivalence beyond their assertions needs focused inspection/disposable checks |
| Narrative authoring, prompt freshness or image output | [NarrativeSceneService](../zet/services/narrative_scene_service.py), [prompt service](../zet/services/narrative_prompt_service.py), [NarrativeGenerationService](../zet/services/narrative_generation_service.py); [Narrative](COMPONENTS/NARRATIVE.md) | [NarrativeRepository](../zet/repositories/narrative_repository.py) / NarrativeStories; frozen target inputs, domain-owned attempts and publication | S1/S3 and Narrative finishing; animation/zine scenarios for those consumers |
| Image service construction, caching or reload | [image_service_runtime.image_services](../zet/services/image_service_runtime.py), web `_create_available_app` / `_reload_app`; [AI Jobs](COMPONENTS/AI_JOBS.md#ownership-and-entry-points) | Per-app caches, caller-owned universe locks; same-root generation rebind; coordinator compatibility export | S4, Character recovery, Image Generation; disposable construction/reload checks recorded in the maintenance plan |
| Queue collection, continuation or recovery | [AIJobCoordinator](../zet/services/ai_job_coordinator.py), [AIWorkflowService](../zet/services/ai_workflow_service.py), [ImageProductionService](../zet/services/image_production_service.py), [storage recovery hook](../zet/services/storage_recovery_service.py); [AI Jobs](COMPONENTS/AI_JOBS.md), [Queues](COMPONENTS/QUEUES.md) | AI job repository/receipts and recorded universe owner; domain handlers own application and attempt fences. Storage hook does not resume retired batches | S4 and Character recovery; inspect ownership/late-result cases beyond maintained assertions |
| Image Generation or reconstruction | [AdHocImageGenerationService](../zet/services/ad_hoc_image_generation_service.py), [ImageGenerationWorkspace](../zet/services/image_generation_workspace_service.py), [reconstruction](../zet/services/image_reconstruction_service.py) | Universe-owned result/asset records; reconstruction retains a generator-owned analyzer | Existing Image Generation and reconstruction workflow scenarios |
| Library sources and downstream references | [EntityLibraryService](../zet/services/entity_library_service.py), [LocalAssetSourceService](../zet/services/local_asset_source_service.py); [Library](COMPONENTS/LIBRARY.md) | Catalog is authoritative; machine index is derived. Historical image readers and migration tools remain separate | Inventory edit, Character source-consumption and Narrative zine scenarios |

Remaining compatibility is deliberate: private Costume trials and refinement still
consume older preparation services; legacy Minor collection and saved continuations
remain; historical image/reference readers and migration CLIs remain. Unloaded old
operation UI and residual markup were not removed without a consumer inventory.
Future retirement must trace those consumers and produce its own bounded manifest.

## Supporting ownership and dated implementation notes

`image_service_runtime.py:image_services` owns cached per-app Image Generation
and prompt-analysis construction for web startup/providers, collection, durable
continuations, refinement and private prompt trials. The coordinator re-exports
the helper for compatibility. Callers retain universe locks and lifetime ownership;
web settings reload retains its existing same-library generation rebind.

ComfyUI output policy: all active graph compilers use `PreviewImage`.
AI_Proxy owns native file and HTTP cache cleanup; the retained Zet file worker's
HTTP capture uses [comfyui_output_service.py](../zet/services/comfyui_output_service.py)
with a proxy-supplied managed temp root. See
[AI jobs](COMPONENTS/AI_JOBS.md#comfyui-temporary-output) for capture ordering,
output-node cache requirements and rollout boundaries.

Character Asset Containers expose Head Image Edit as the sole head pipeline. Assembly resolves the matching published Edit view, and cross-phase Edit sources resolve the other phase’s published FRONT. See [ADR 0054](DECISIONS/0054-edit-only-head-images.md).

Character Asset Container template improvement is owned by
`CharacterContainerTemplateService`: it stores finished-candidate-backed
Character.md proposals and text-only reviews, validates and compiles previews, and
promotes only after explicit acceptance and a current-master revision check.
The dashboard controller clears scope-stale status and retries temporary review
poll failures while a proposal remains pending.
The container router and `character_asset_container.js` expose proposal review
on the Assets container page. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#character-asset-container-workflow-2026-11-06)
and the [completed migration plan](../plans/completed/character-image-production-workflow.md).
The service now also persists optional text-only, eight-view reviews and selected
exact-text corrections for Character.md and Dressing's Costume template.
`CharacterContainerTextPreviewService` builds declared, non-renderable prompts;
`AIWorkflowService` resumes review continuations. The container controller owns
the separate disclosure, source/evidence controls, findings and preview actions.
Directed Head Image Edit Codex reviews identify individual frozen-source bullets
by section and line ID, allowing duplicated text to be selected independently.

Fitting Room test fits are owned by [FittingRoomService](../zet/services/fitting_room_service.py)
and the universe-bound [router](../zet/web/fitting_room_router.py). Its Resume admission
classifies recoverable failed attempts, validates the saved source, and resumes existing
private candidates through the shared collection and retry paths. The browser exposes the
same action decision in overview and direct-view routes. The service binds
the current Dressing board implementation to private fit storage, while
`CharacterAssetContainerService` supplies prompt compilation and candidate harvest.
The existing template review workflow is scoped to the private source, and promotion
uses the template publication fence plus normal Inventory unbinding. The dashboard
controller is [fitting_room.js](../zet/web/static/fitting_room.js). See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225)
and [ADR 0089](DECISIONS/0089-fitting-room-test-fits.md).

The character container controller renders a pipeline overview or a Candidate
Board according to the optional route view. The dashboard shell owns header
scope changes. The shared Candidate Board component and stylesheet own cards, review, and Render Controls for Character, Minor Characters, and Narrative. Character bulk cleanup is owned by
`CharacterAssetContainerService`; Narrative target cleanup is owned by
`NarrativeGenerationService`.
`candidate_board.js` also exports `mountCandidateBoard` for workflow migrations.
`candidate_board_component.js` and `candidate_board.css` own the reusable controls,
grid, review modal, and duration display. `image_candidate_board_service.py`
records worker duration when available and falls back to local elapsed time;
`ImageProductionService` captures AI_Proxy duration for active board workflows.
Subscribers supply action handlers and pass accepted
polling results through `update(model)`. The board also owns the shared bulk
delete controls and confirmation presentation. Workflow services validate and
commit their previews. [ImageProductionService](../zet/services/image_production_service.py)
withdraws owned queued Draft attempts and fences late and recovery answers. See the
[subscriber guide](COMPONENTS/CANDIDATE_BOARD_INTEGRATION.md).
`production_workspace.js` owns the reusable context, persistent preparation
disclosure, activity row, and results layout. Character Asset Container, Minor
Characters, Narrative target boards, and Image Generation use the shell.
`narrative.js` also owns the inline shared scene-direction editor
and separate scene/target saves. `operation_status.js` owns shared Candidate Board operation labels,
and `image_inventory_picker.js` supplies a callback-based Inventory selection
dialog. `image_input.js` provides Browse/Paste controls and adds Image Inventory
where a workflow adapter supplies a handler; Image Generation references,
Reconstruction sources, Character Wizard references, Costume Wizard references,
and Narrative scene-element references have migrated. Narrative image imports
are committed to an element only on Save element. Minor Character source acquisition uses the same
Browse/Paste controls and an explicit entity-library import before source bind.
`image_input.js` explicitly decorates Paste/Choose/Inventory and can move an
existing `inventoryButton` into its toolbar. Narrative, Minor Character sources
and Image Generation reconstruction use that adapter to retain their pickers.
Cross-phase Character FRONT references also use Browse/Paste/Image Inventory.
Task-capture evidence, Character refinement comparisons, post-render galleries,
and Pipeline Inspection image previews open in a full-screen zoom viewer.
Inventory ingestion and task evidence retain their purpose-specific actions.
Costume Wizard trial images open through `ZetOpenFullscreenImage` and the shared zoom controls.
`review_image_zoom.js` supplies wheel and button zoom plus pointer pan/pinch to
Candidate Board, the shared full-screen image viewer and standalone auxiliary
image pages. It also owns their common labeled zoom-button treatment, exempt
from icon inference. Physical touch-device gestures have not been verified.
Head Container settings in `index.html` and `character_asset_container.js` own
FRONT upload/paste, Phase Change source selection, render-mode captions, and
per-view Head reference choice. `CharacterAssetContainerService` resolves the
selected source and enforces the Phase Change/reference requirement at prompt
compilation.
The shared `draft_upscale_spec` in `image_render_request.py` defines the
single-image Qwen edit at the Draft's exact ratio. The Candidate Board
component supplies the action in the grid and review. Character, Narrative,
Minor Character, and Image Generation services dispatch through AI_Proxy and
settle the result in the existing slot.

The shared board renders the Earlier prompt badge and queued Cancel action.
Workflow adapters supply saved-prompt evidence and the displayed attempt identity.
`ImageProductionService.cancel_queued` owns the File Proxy withdrawal and cleanup
boundary. The workflow services own slot updates and Image Generation applies
cancellation to the specific child index.

Legacy Character batch operation contexts and preparation services remain shared
by private Costume Wizard trials, template/refinement workflows and compatibility
readers. Startup does not resume those batches. The unmounted batch, preparation
operation and Quick Character Wizard router modules were removed in the approved
AI ownership Phase B. The active character boundary is
`CharacterAssetContainerService` plus `/api/character-containers`.
`zet.js` translates saved character-batch links to that boundary before activation;
the retired `local_asset_pipeline.js` controller is no longer loaded or retained.
The batch controller descriptions below are historical, not active entry points.

`minor_character_orientation.py:alignment_prompt` owns the unchanged orientation
wording used directly by current Minor Character authoring.
`MinorCharacterWorkflow.alignment_prompt` delegates to it for retained workflows.
Legacy Minor Character collection/continuation and migration readers remain intact.

Current source/guard policy (2026-11-02):
`LocalTemplateRevisionService.accept` commits reviewed masters;
`render_slot_service.prepare_input` freezes current master and same-mode inputs
for each new ask. `LocalModeSelectionService` and `LocalAssetStoreService` retain
finished selected bytes and prompt; `LocalPipelineProjectionService.view`
observes permanent advisory source differences. Character restart/Draft cleanup,
Minor board restart/Draft cleanup, and Narrative Draft cleanup use state-bound
protected-effect previews. `zet.js` renders the shared approval dialog. See
[ADR 0045](DECISIONS/0045-finished-image-source-policy.md).

Retired Character batch/view pages: `LocalPipelineProjectionService` owns scoped summary
and single-view reads; `LocalPipelineThumbnailService` owns verified bounded image
derivatives; `LocalPipelineComparisonService` owns requested difference reports;
`LocalCurrentMastersService` owns explicit master preparation and its per-view
report. `LocalImagePipelineWorkflowService` and the local router expose these
contracts. `local_asset_pipeline.js`, `zet.js`, and `index.html` own page navigation,
review controls, thumbnail URLs and scoped refresh. Render-slot preparation
rechecks the chosen master baseline on a new ask; mode selection and the local
asset store own Final publication integrity.
`local_asset_pipeline.js` presents the five pipeline summaries in the shared
FRONT-to-BACK view order, opens Batch actions in a dialog, and builds summary image
review navigation from `selected_cards`; its reports remain in the summary page.

Retired Character Run available and slot/view regeneration preparation: `LocalPipelineOperationService`,
`LocalPipelineAvailableOperationHandler` and `LocalPipelineOperationReservation`
own local admission, preparation and candidate checkpoints; the now-unmounted
operation router and `local_pipeline_operations.js` formerly exposed status and
Activity. Activity was an
active/error projection with explicit error dismissal and navigation refresh;
terminal records remain for request identity recovery. Batch/view Re-evaluate uses
`LocalPipelineEvaluationOperationHandler`; Start and Resume use
`LocalPipelineBatchOperationHandler` and `LocalPipelineBatchTransitionService`.
Candidate-review retry uses `LocalPipelineCandidateRetryOperationHandler`,
`LocalPipelineCandidateRetryReservation` and `LocalPipelineRetryArtifactService`;
`local_pipeline_operation_context.py` projects its candidate-specific token.
The old retry route rejects writes when operation admission is mounted. The
[completed plan](../plans/completed/character-pipeline-operations.md) records validation limits.

Character batch restart: `LocalCharacterBatchRestartService` owns the fingerprinted
preview and mode-scoped clearing transition. The local router and shared pipeline
controller expose Re-start without dispatching renders. The completed plan records
validation and limits: [character pipeline UI](../plans/completed/character-pipeline-ui.md).

Retired batch render recovery: historical CharacterRenderSlots timeout recovery and `StorageRecoveryService` batch discovery are not active. The container service owns its own per-candidate attempt fence and visible-view recovery; AI_Proxy publishes the execution heartbeat.

Mode-aware local batches: `CharacterRenderSlots.run_available` reserves configured candidates for the slot collector. `local_mode_progress_service.py` projects Draft/Final progress for workflow detail and batch summaries. The shared local pipeline and batch-status controllers expose the mode actions.

Character image ranking keeps Draft and Final evaluations separate. The shared ranking service resolves matching Draft locks as comparison-only evidence; character adapters fence results and the slot collector recovers each mode independently. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md).

Draft/Final rendering: `image_sizing_service.py` owns target-pixel sizing; `LocalModeSelectionService` and `LocalAssetStoreService` own mode-scoped character selection and locks. Narrative uses `image_candidate_board_service.py` for shared board rules and `image_render_request.py` for frozen candidate handoffs. `NarrativeSceneService` owns locked Inventory publication; `migrate_narrative_image_board.py` performs backed-up legacy conversion. The workflow and dashboard expose individual and bulk mode actions. See the [completed plan](../plans/completed/draft-final-rendering.md).

Character Overview Hub: `LocalCharacterOverviewService` returns selected-phase
published locks and cached bounded PNG thumbnails; `ImageThumbnailService` owns
alpha-preserving resizing and presentation-revision cache identity shared with
Minor Characters and local pipeline preview helpers. Overview and Minor Character
URL producers expose that revision to bypass old browser thumbnails. The full-image endpoint serves a
confined locked original to the shared viewer. `character_hub.js` owns card actions
and character/phase management controls. `CharacterManagementService` owns rename
and recovery journal behavior; `LibraryDeletionService` archives phases/characters
and rechecks active containers. `zet.js` applies successful rename scope to the
URL, stored selection and refreshed selectors; the hub retains progress/outcome
feedback through that awaited refresh. Disclosure preferences are scoped by universe,
character and phase. The hub performs no polling. Old `local-overview` routes map
into the hub. See [Dashboard UI](COMPONENTS/DASHBOARD_UI.md#character-overview-hub)
and [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#character-overview-hub).

Character pipeline bulk locks (2026-10-27): `LocalImagePipelineWorkflowService._bulk_asset_action`
owns selected-view lock targeting, aggregate lineage previews, selection fencing,
scoped unlock and per-view outcomes. The local router exposes run `lock-all-preview`,
`lock-all` and `unlock-all`; `local_asset_pipeline.js` shares one-confirmation
controls across all five pages. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#bulk-pipeline-locks-2026-10-27).

Character/costume template editing (2026-10-26): `SourceEditorService` owns canonical selected-universe load/analyze/diff, disk revision checks and fenced atomic saves through `/api/edit-source/*`. `TemplateValidationService` reuses canonical upload checks, the shared unsaved section parser and concrete-view source maps for validation/applicability. `template_editor.js` owns native editing, view/search decoration and read-only current-master diff; `zet.js` connects character setup, costume Edit Template, costume-scoped Dressing navigation and dirty/save navigation. Pipeline master edit actions use `window.ZetSourceEditor.open`, sharing canonical loading and dirty/save navigation. Config plain-source compatibility and batch proposal acceptance/promotion remain. S1/S2 are regression coverage; disposable service/browser checks cover the new editor. See [UI](COMPONENTS/DASHBOARD_UI.md#character-and-costume-template-editor-2026-10-26) and [prompts](COMPONENTS/PROMPTS.md#character-and-costume-source-editing-2026-10-26).

AI Queue deletion (2026-10-26): `AIJobCleanupService.delete` commits the local
deletion fence without collection locks; `cleanup_pending` runs from coordinator
sweeps under existing locks and retries disk cleanup automatically. Query snapshots
omit pending deletions, including when loading the saved startup snapshot. See
[AI jobs](COMPONENTS/AI_JOBS.md#deleting-retained-failures).

Costume modes and adjustments (2026-10-26): `CostumeRenderModeService` owns persisted settings, availability and shared preparation for generation/staging/previews. Costume prompt provenance is checked before saved prompt reuse. `LocalPipelineAvailableOperationHandler` requests ask-scoped cancellation for active view regeneration and waits for collector settlement; `local_image_proxy_worker.py` passes the ask-local marker into ComfyUI preparation. `CostumeAdjustmentCriteriaService` owns cross-batch view criteria; `costume_mode_conditioning_service` composes source-line view/mode scopes. `LocalCostumePostRenderService` specializes shared private trials with costume-only suggestions, four fixed seeds, advisory assessment and explicit master save. The workflow/router and existing batch/post-render controllers expose these behaviors. `AIWorkflowService` fences retired Pilot continuations; legacy adopted-image provenance readers remain. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#costume-dressing-modes-and-adjustments-2026-10-26).

Code-review remediation (2026-10-22): `PathService.resolve_served_path` and
`/api/file` own browser file confinement; `UniverseService` owns recoverable
selection and cached descriptor discovery; image prompt routes resolve the
request-bound `ZetApp`, while `ImagePromptGenerationService` reads per-job state
from disk. `LocalAssetStoreService.promote_chain` and
`EntityLibraryService.register_locked_pipeline_images` own labeled, transactional
lock publication; `LocalAssetPublicationRecoveryService` coordinates its receipt
and JSON journal during startup and before local-state reads. Inventory paging and
entity/variant summary queries remain in the entity library service/repository.
`AIWorkflowService` owns in-process continuation enqueue deduplication. See
[remediation plan](../plans/completed/code-review-remediation.md), [library](COMPONENTS/LIBRARY.md),
[AI jobs](COMPONENTS/AI_JOBS.md), and [storage recovery](COMPONENTS/STORAGE_RECOVERY.md).

Independent Head-Image Edit (2026-10-22):
[LocalHeadImageEditService](../zet/services/local_head_image_edit_service.py)
specializes the shared head lifecycle;
[Run_Head_Image_Edit_Jobs.py](../Scripts/Run_Head_Image_Edit_Jobs.py) and the two
`head_image_edit_*` task templates own separate authoring/compilation. Progression,
references, previews, slots, routing, batch status and storage recovery recognize
its identity. `LocalCharacterRefinementService` owns scoped render guides,
BACK-guided hair finishing and explicit adoption. `LocalCharacterAssetPipelineService`
owns Assembly's frozen `head_pipeline` and promotion lineage. New character
sections are optional for legacy onboarding. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#independent-head-image-edit-2026-10-22),
[ADR 0028](DECISIONS/0028-independent-head-image-edit.md) and the
[plan](../plans/completed/head-image-edit.md). S2 remains legacy Assembly/Dressing
regression coverage; disposable checks cover new contracts, not live image quality.

Character view override imports (2026-10-20):
[LocalCharacterOverrideService](../zet/services/local_character_override_service.py)
owns byte validation, active-work/current-selection fencing, candidate/slot
adoption and shared manual selection. `LocalImagePipelineWorkflowService` exposes
`import_override`; the local router accepts raw image bytes at each pipeline's
view `/override` endpoint. `local_asset_pipeline.js` owns per-view browse/paste,
preview/apply and the explicit published-image unlock control. S2 protects existing
publication; disposable checks cover 32 view imports and four pipeline UIs. See
[local characters](COMPONENTS/LOCAL_CHARACTERS.md#per-view-override-images-2026-10-20).

Head rear-view pilot (2026-10-19):
[Investigate_Head_Views.py](../Scripts/Investigate_Head_Views.py) owns explicitly
authorized private snapshot/compile/submit/collect/comparison operations for the
Tsaeytte Adult pilot. It uses the existing native AI_Proxy submission and shared
validated collection services, preserving the source batch. Sixteen screening
renders completed; Joe accepted ear/neck gains but preferred the existing lower
bob. Four hair diagnostics completed without restoring that contour. Joe then
approved confirming the original silhouette recipe with lower hair deferred;
12 matched-seed comparisons across BACK and both rear quarters completed after
proxy repair, reaching 32 collected logical image slots. Joe rejected both
selected rear-quarter ears as camera-facing; prior agent quarter passes are
withdrawn. The full recipe is not validated and production integration did not
proceed. The pilot budget is exhausted. Disposable resume/transfer
checks and approved S2 passed. See the
[closed pilot](../plans/completed/head-reference-quality.md); this adds no maintained
scenario or production recipe default.

AI collection/recovery additions (2026-10-16):
[AIJobService](../zet/services/ai_job_service.py) owns read-only state inspection,
dual-outcome checks and one-time transfer admission;
[image_harvest_service](../zet/services/image_harvest_service.py) rechecks local
candidate/evaluation ownership and image-file availability at publication, and
refreshes candidate file bookkeeping during explicit Re-evaluate;
[AIJobRecoveryService](../zet/services/ai_job_recovery_service.py) owns read-only
retained-answer reports and explicit fenced collection retry, exposed by
[inspect_ai_recovery](../zet/scripts/inspect_ai_recovery.py). Domain handlers and
request schemas retain their existing owners. S2/S4 are maintained regressions;
crash/two-process/mixed-workload checks are disposable, not new maintained scenarios.

Use this map to select a narrow search, inspect the named entry point and callers, and select approved scenario assertions. Paths and symbols are stable module references; the table is not an exhaustive class inventory. [Components](INDEX.md) explain workflows; [INVARIANTS](INVARIANTS.md) owns contracts.

**Current validation:** [Testing](Testing.md#maintained-e2e-baseline-2026-11-23) records twenty maintained fast scenarios: S1-S4 in [fast.spec.mjs](../tests/e2e/fast.spec.mjs) and sixteen additional workflow scenarios. L is the separately invoked [live final-assembly check](../tests/e2e/live.spec.mjs). A mapped scenario covers only its stated assertions, not every contract of a capability. Deleted Python/browser test paths are not runnable checks.

| Capability / change location | Principal implementation and callers | Maintained verification / gap | Likely impact |
| --- | --- | --- | --- |
| Local E2E harness and seed | [fast.spec.mjs](../tests/e2e/fast.spec.mjs), [workflow specs](../tests/e2e/), [live.spec.mjs](../tests/e2e/live.spec.mjs); [server.py](../tests/e2e/server.py): `prepare`, `build_app`, `seed_narrative`, `live_preflight`, `start_private_proxy`; [seed](../tests/library/README.md), package scripts and Playwright configs | Twenty maintained fast scenarios; L separately invoked. Recovery scenario restarts an owned server with the same fixture root/config/queue/context. See [Testing](Testing.md) for isolation and limits | Disposable universe/queue/index, reset endpoints, prepared responses, explicit ports, retained failure artifacts |
| Scheduled issue worker and machine-local coordination | [task_service.py](../zet/services/task_service.py): shared workflow state and checkout identity, [task_workflow_repository.py](../zet/repositories/task_workflow_repository.py), [issue_worker_service.py](../zet/services/issue_worker_service.py), [issue_worker.py](../zet/scripts/issue_worker.py), [worker_router.py](../zet/web/worker_router.py), [worker_bridge_service.py](../zet/services/worker_bridge_service.py), [worker_bridge_client.py](../zet/services/worker_bridge_client.py) | Disposable protocol/coordination checks; no maintained issue-worker scenario | Fenced claims, authenticated loopback actions, scoped delivery |
| Issue pickup and quota | [issue_worker_service.py](../zet/services/issue_worker_service.py), [issue_worker.py](../zet/scripts/issue_worker.py), [codex_usage_service.py](../zet/services/codex_usage_service.py), [worker_bridge_service.py](../zet/services/worker_bridge_service.py), [worker_bridge_client.py](../zet/services/worker_bridge_client.py); [workflow](../.github/CODEX_WORKFLOW.md) | Disposable coordination/protocol checks; no maintained scenario | Singleton claims, trusted replies, quota reserve |
| Production release deployment and template recovery | [deployment_service.py](../zet/services/deployment_service.py), [deploy_release.py](../zet/scripts/deploy_release.py), [launch_runtime.py](../zet/scripts/launch_runtime.py); [Update_Release.ps1](../Update_Release.ps1) calls [update_release.py](../zet/scripts/update_release.py) for terminal initiation, live identity checks and operation waiting; the CLI tails per-operation controller output; shared `run` explicitly pipes child stdout/stderr with command timing, heartbeats and failure details; `update_log` retains Test ([manage_test_release.py](../zet/scripts/manage_test_release.py)) and offline production transcripts; health failures include startup logs; named Playwright scenario starts/results are streamed; E2E timeout is 900s and CLI wait is 2700s; `-SkipTests` terminates TCP 8765 listener owners and bypasses the complete npm test invocation; [template_publication_service.py](../zet/services/template_publication_service.py) owns snapshots/isolated PR delivery; [template_publication_core.py](../zet/services/template_publication_core.py) owns shared stdlib guards/fence; ProcessService and restart UI | Disposable Git/GitHub/controller/route/browser and CLI checks; twenty fast scenarios remain regressions, no maintained deployment scenario | Exact merged snapshots, master-write fence, fixed-port validation lock, revision/boot identity, stable state, profile-catalog merge (mutable entries win conflicts; target-only custom entries and missing release profiles are retained), unchanged rollback templates; releases must support the configured library path format |
| Portable library paths and offline conversion | [library_reference_service.py](../zet/services/library_reference_service.py), [path_service.py](../zet/services/path_service.py); owning repositories/services encode/decode records; [library_reference_migration_service.py](../zet/services/library_reference_migration_service.py) and [normalize_library_references.py](../zet/scripts/normalize_library_references.py) update existing data | Historical relocation/update checks are in [Development](DEVELOPMENT.md); current S1/S2/S3 pass in the recorded twenty-scenario maintenance run. Relocation itself has no dedicated maintained scenario | Explicit typed path selectors, universe containment/ownership, legacy-root mapping, saved hashes, process quiescence and release compatibility; live library conversion remains a rollout action |
| App construction and dashboard | [app.py](../zet/app.py): `ZetApp.from_config`, `AssetRef`; [web/app.py](../zet/web/app.py): `create_app`, lifespan, request universe binding and runtime version header; [task_service.py](../zet/services/task_service.py): worker workflow store; [runtime_identity_service.py](../zet/services/runtime_identity_service.py): checked-out revision and commit timestamp; [templates](../zet/web/templates/), [zet.js](../zet/web/static/zet.js), [zet.css](../zet/web/static/zet.css) | S1/S3 browser actions and reload; all scenarios use the fixture server. Full startup/recovery not covered | Service construction, cached apps, serializers, background lifecycle |
| Configuration and universe lifecycle | [config_service.py](../zet/services/config_service.py): `ConfigService.load`, scoped `worker_render_root`, `Config`; [universe_service.py](../zet/services/universe_service.py): `bind_config`, `initialize`; [path_service.py](../zet/services/path_service.py); [universe_migration_service.py](../zet/services/universe_migration_service.py); called by app/HTTP and scripts | Test config/universe exercised by all; disposable worker-render boundary check; lifecycle/migration/config-error branches not covered | Every store, shared queues, style application, migration routing |
| Entity image library and usage tracking | [entity_library_service.py](../zet/services/entity_library_service.py): `EntityLibraryService`, SQL-paged `list_asset_page`; [entity_library_repository.py](../zet/repositories/entity_library_repository.py); [local_asset_publication_recovery_service.py](../zet/services/local_asset_publication_recovery_service.py); [library_deletion_service.py](../zet/services/library_deletion_service.py); app/library routes and story/Narrative reference consumers | S1 uses a seeded reference; S2 publishes locks. Catalog migration, search freshness and confirmed deletion have no dedicated scenario; disposable checks cover page hydration, missing-blob metadata, publication rollback/recovery and file confinement | Filters/order/limit are applied before relationship hydration; entity and variant summaries use aggregates/batched descriptors; catalog receipt plus local journal fences publication across SQLite and lock JSON; `/api/file` only serves resolved selected-universe/shared-library paths |
| Record image catalog and derived dashboard discovery | [image_catalog_service.py](../zet/services/image_catalog_service.py), [image_catalog_repository.py](../zet/repositories/image_catalog_repository.py); [library_index_service.py](../zet/services/library_index_service.py): `LibraryIndexService`, `LibraryIndexReconciler`; [library_index_repository.py](../zet/repositories/library_index_repository.py); `ZetApp.refresh_library_index`, `_indexed_list_rows` | Fixture initialization is incidental; no catalog/index migration, pagination, freshness or corruption scenario | Catalog callbacks, paging/generation freshness, reference picker, index error reporting |
| Machine-local storage, bounded retention and cutover inventory | [config_service.py](../zet/services/config_service.py), [storage_path_service.py](../zet/services/storage_path_service.py), [storage_maintenance_service.py](../zet/services/storage_maintenance_service.py), [manage_storage.py](../zet/scripts/manage_storage.py); queue/index/task workflow consumers | S4 runs on isolated configured storage; no maintained storage-migration scenario | `Storage.Root` containment, index publication/pruning, seven-day successful queue retention, read-only manifest and explicit offline compaction |
| Character onboarding and source editing | [character_onboarding_service.py](../zet/services/character_onboarding_service.py), [character_source_service.py](../zet/services/character_source_service.py), [quick_character_wizard_service.py](../zet/services/quick_character_wizard_service.py), [quick_character_publication_service.py](../zet/services/quick_character_publication_service.py), [source_editor_service.py](../zet/services/source_editor_service.py); [template_editor.js](../zet/web/static/template_editor.js) renders editing; `zet.js` loads scoped template choices and manuals | S1 uploads/restores the character template; approved editor conflict regression; disposable chooser, narrow layout and manual copy rejection checks | Shared templates, measurements, derived prompts, initial image publication |
| Costume authoring and lifecycle | [costume_service.py](../zet/services/costume_service.py) moves Dressing Asset Containers on rename; [library_deletion_service.py](../zet/services/library_deletion_service.py) previews container Inventory locks and archives its board/evidence on deletion; [costume_wizard_service.py](../zet/services/costume_wizard_service.py), shared costume templates; app/wizard HTTP | S1 edits/restores a costume name; S2 consumes it for Dressing. Disposable checks cover container rename/path continuity, deletion preview/archive, and private Wizard test input snapshots | Costume qualifiers, view-conditioned text, references, dressing containers |
| Shared image production | [image_production_service.py](../zet/services/image_production_service.py), used by [CharacterAssetContainerService](../zet/services/character_asset_container_service.py) and [NarrativeProxyService](../zet/services/narrative_proxy_service.py) | Maintained recovery journey restarts an owned test server, resumes a queued Character render, and fences a late response after retry; full AI_Proxy process recovery is outside this scenario | Common AI_Proxy image publication, frozen-request/owner validation and result collection; candidate persistence and slot transitions remain pipeline-owned |
| Character Asset Containers | [character_asset_container_service.py](../zet/services/character_asset_container_service.py), [character_container_prompt_service.py](../zet/services/character_container_prompt_service.py), [character_container_template_service.py](../zet/services/character_container_template_service.py), [character_asset_container_router.py](../zet/web/character_asset_container_router.py), [character_asset_container.js](../zet/web/static/character_asset_container.js), shared [Candidate Board](../zet/web/static/candidate_board_component.js); [character_container_migration_service.py](../zet/services/character_container_migration_service.py) and [migration CLI](../zet/scripts/migrate_character_asset_containers.py) | Disposable import, managed-upload, quality-specific phase-source, compiler, template proposal/preview/conflict and publication-recovery fixtures; approved E2E baseline passed, S2 exercises shared board generation, mixed-quality review, publication, and downstream Dressing | One shared mixed-quality board per view, adapter-owned actions and polling, quality-keyed Head phase sources, per-view Costume Dressing modes, captured-input template proposals, scoped references and Inventory publication; migration apply requires reviewed report, verified backup, quiescence and approval |
| Fitting Room test fits (issue #225) | [FittingRoomService](../zet/services/fitting_room_service.py), fit-bound `CharacterAssetContainerService`, [fitting_room_router.py](../zet/web/fitting_room_router.py), [fitting_room.js](../zet/web/static/fitting_room.js), `AIJobCoordinator` collection and `AIWorkflowService` template-review continuation | Approved 20-scenario baseline passed. Disposable check verified desktop/mobile view-tile layout. Test run verified four FRONT Drafts, completed Luna Review, winner selection and next-view dispatch. Full eight-view and partial-run acceptance await the remaining Qwen Assembly sources; selected/locked clear remains unexercised | Named private copies, view-selective automated Dressing runs, private candidate review and template improvement, live Original compare, and explicit template promotion with optional Inventory-aware clear; see [completed plan](../plans/completed/issue-225-fitting-room.md), [active Test follow-up](../plans/active/issue-225-fitting-room-test-follow-up.md), and [ADR 0089](DECISIONS/0089-fitting-room-test-fits.md) |
| On-demand Luna image review | [local_image_ranking_service.py](../zet/services/local_image_ranking_service.py) owns attachment order, current-prompt mapping, gray review mattes and original alpha facts; Character Container, Narrative, and Minor Character services supply current prompts and candidate records; [candidate_board_component.js](../zet/web/static/candidate_board_component.js) owns shared board display | Disposable request capture validates mixed-source/current-prompt evidence and transparency presentation; approved fast E2E baseline covers surrounding board workflows | Finished outputs are numbered first. The current prompt applies to every image. Original hashes remain authoritative. Historical render inputs remain evidence. Blank or unavailable prompts fall back to visual criteria and identify skipped prompt fidelity |
| Retired local character batches | [local_body_reference_service.py](../zet/services/local_body_reference_service.py), [local_head_image_service.py](../zet/services/local_head_image_service.py), [local_character_asset_pipeline_service.py](../zet/services/local_character_asset_pipeline_service.py), local router (`../zet/web/local_character_asset_pipeline_router.py`, removed; historical reference); backend helpers retained for private trials and compatibility; router removed | Historical S2 covered the former Assembly/Dressing flow; not a current workflow validation | Batch routes, Run All Remaining, Activity staging and startup batch recovery are retired |
| Local ranking, human review and approved sources | [local_candidate_review_contract.py](../zet/services/local_candidate_review_contract.py), [local_image_pipeline_policy.py](../zet/services/local_image_pipeline_policy.py), [local_image_evaluation_service.py](../zet/services/local_image_evaluation_service.py), [local_image_ranking_service.py](../zet/services/local_image_ranking_service.py): legacy ranking; [local_asset_store_service.py](../zet/services/local_asset_store_service.py): legacy `locked_assets`, `promote_chain`; [local_asset_source_service.py](../zet/services/local_asset_source_service.py): current container lock projection and Inventory-keyed saved references; [character_asset_container_service.py](../zet/services/character_asset_container_service.py): one board lock per view; conversion-only retirement tooling [retire_local_gates.py](../zet/scripts/retire_local_gates.py) | S2 covers current container publication; Character board-safety, recovery and source-consumption scenarios cover their named lifecycle assertions. Disposable checks cover additional compatibility/publication cases; other branches remain uncovered | Legacy candidate attachments and rankings, current mixed-quality container locks, immutable Inventory outputs, source consumers |
| Character prompt review, stages, Image Generator handoff and image refinement | [local_prompt_preview_service.py](../zet/services/local_prompt_preview_service.py), [local_template_revision_service.py](../zet/services/local_template_revision_service.py), [local_character_progression_service.py](../zet/services/local_character_progression_service.py), [local_character_refinement_service.py](../zet/services/local_character_refinement_service.py), [costume_no_reference_service.py](../zet/services/costume_no_reference_service.py), [image_generator_staging_service.py](../zet/services/image_generator_staging_service.py); shared workflow/router, local template UI and dedicated refinement page | S2 retains its front Assembly/Dressing purpose; disposable all-view no-costume-reference compilation and Image Generator handoff checks cover the new action | New-batch review gate, batch overlays, explicit stage advancement, same-side references, costume-free view staging, image-only edits, same-slot adoption and advisory drift |
| Character Re-evaluate action | [local_image_workflow_service.py](../zet/services/local_image_workflow_service.py): `reevaluate`, `reevaluation_reason` and mode/view eligibility projection; [local_image_evaluation_service.py](../zet/services/local_image_evaluation_service.py): replacement staging vs. fenced updates; [local_prompt_improvement_service.py](../zet/services/local_prompt_improvement_service.py); shared local router/dashboard | S2 covers initial ranking/publication; disposable checks cover repeated/view/batch reevaluation, unrelated slot work and missing/queued advice | Refresh existing-image ranking without rendering or human-choice resets; AI Observations remain opt-in |
| Identity keys, turnarounds, Compare | [identity_key_service.py](../zet/services/identity_key_service.py), [turnaround_service.py](../zet/services/turnaround_service.py), [phase_comparison_service.py](../zet/services/phase_comparison_service.py), [image_sheet_service.py](../zet/services/image_sheet_service.py); `/api/compare/side` and browser controller in `zet.js` | Character source-consumption covers representative Identity Key/Turnaround inputs; Compare has no dedicated maintained scenario | Compare resolves each side in its request-bound universe and displays current locked pipeline/costume views. Identity Key editor state (`/api/identity-keys/{id}/editor`) restores the recorded source and rectangle; `image_crop_editor.js` owns pixel interactions, and IdentityKeyService rejects locked edits. Save/Update is private, Lock publishes the stable Inventory item. Source choices show Draft/Final. Eligible Turnaround rows link missing views to the local source workspace. Legacy phase comparison route remains available. |
| Character prompt compilation | [Compile_Character_Template.py](../Scripts/Compile_Character_Template.py): `load_template_sections_with_sources`, `select_sections_for_prompt`; [Build_Static_Final_Prompt.py](../Scripts/Build_Static_Final_Prompt.py): `render_static_prompt_with_source_map`; [prompt_template_service.py](../zet/services/prompt_template_service.py), [view_conditioning_service.py](../zet/services/view_conditioning_service.py): scoped conditioning and legacy fragment provenance; [Run_Head_Image_Edit_Jobs.py](../Scripts/Run_Head_Image_Edit_Jobs.py); [character_template_layout_service.py](../zet/services/character_template_layout_service.py): canonical Head Edit description/read adapter; `Scripts/Run_*_Jobs.py` callers | S2 compiles front Assembly/Dressing prompts; issue 156 disposable checks cover all eight Head Edit views and source-fragment provenance. No maintained scenario covers all view-tag/variant permutations | Bundles, template markers, source maps, generation/analysis variants, attachment order |
| Shared image prompt contract | [chatgpt_prompt_contract.py](../zet/services/chatgpt_prompt_contract.py): roles, modes, manifest/diagnostic helpers; [Job_File_Utils.py](../Scripts/Job_File_Utils.py); compiler and queue producers | S2/S3 use packaged references incidentally; no exhaustive role/order/schema scenario | Prompt schema, ordered references, mode-specific constraints |
| Legacy scene retirement and migration | [narrative_migration_service.py](../zet/services/narrative_migration_service.py), [CLI](../zet/scripts/migrate_narrative_scenes.py), [manifest](../Config/Legacy_Narrative_Migration.json), [offline archive](../Archive/scene-builder/README.md) | Disposable/manual migration verification; no maintained geometry/legacy pipeline scenario | Stable IDs, backups, immutable legacy image bindings, reviewed staging, resume journal |
| Archived 3D layout | [archive guide/manifest](../Archive/scene-builder/README.md); preserved models, projection services, browser controls and Three.js | Offline historical code, no maintained runnable scenario | Future integration requires a focused Narrative design; no runtime imports |
| Adventure Log Candidates | [narrative_candidate_import_service.py](../zet/services/narrative_candidate_import_service.py), [scene_candidate_source_service.py](../zet/services/scene_candidate_source_service.py), Narrative router and dashboard Candidates | Disposable/manual import, resume, source-review and association checks; no new maintained scenario | Read-only Markdown, universe-local state, multiple associations, editable stubs |
| Portable storyboard import | [narrative_storyboard_format.py](../zet/services/narrative_storyboard_format.py), [narrative_storyboard_import_service.py](../zet/services/narrative_storyboard_import_service.py), Narrative router and overview UI; [storyboard skill](../Config/LLM_Skills/scene-storyboard/SKILL.md) | Disposable service checks cover import, repeat/revised files and interrupted recovery; focused existing Narrative authoring and production scenarios pass; disposable isolated browser check covers file preview and import | Versioned JSON preview/import, exact-byte identity, per-universe receipts and source copy, ordered scenes and component targets, no image generation |
| Story wizard (issue #183) | [NarrativeStoryWizardService](../zet/services/narrative_story_wizard_service.py), [repository](../zet/repositories/narrative_story_wizard_repository.py), wizard contract, Narrative router and `narrative.js`; role/instruction preparation and `AIWorkflowService`; [guide](STORY_WIZARD_GUIDE.md), [ADR 0084](DECISIONS/0084-resumable-storyboard-wizard.md), [completed plan](../plans/completed/issue-183-story-wizard.md) | Disposable session/export and scoped-context checks; both-provider instruction preparation; approved baseline 20/20; isolated browser importer round trip; bounded Dev provider sequence/scene review and pending-request restart recovery. Browser two-tab and narrow-layout checks are not separately covered. | Universe-local manual drafts, bounded sequence/scene proposals, explicit context preview, review, cancellation/retry, importer preview and v1 export. Export does not publish Narrative records. |
| Narrative authoring, references, assembly, generation | [narrative_scene_service.py](../zet/services/narrative_scene_service.py): `NarrativeSceneService`; [narrative_repository.py](../zet/repositories/narrative_repository.py); [narrative_generation_service.py](../zet/services/narrative_generation_service.py): `start`, `start_background`; [narrative_prompt_service.py](../zet/services/narrative_prompt_service.py), [narrative_reference_service.py](../zet/services/narrative_reference_service.py), [narrative_assembly_service.py](../zet/services/narrative_assembly_service.py), [narrative_qwen_workflow.py](../zet/services/narrative_qwen_workflow.py), [narrative_proxy_service.py](../zet/services/narrative_proxy_service.py), [ai_job_service.py](../zet/services/ai_job_service.py); [narrative_router.py](../zet/web/narrative_router.py) | S1 saves/reloads authoring; S3 prepared jobs, retry, assembly, lock and published image; L real final synthesis/render only | Independent records, selected/locked image protection, model provenance, frozen layers, Qwen reference preparation, background polling |
| Queue protocol, dispatch and harvest | [file_proxy_client.py](../zet/services/file_proxy_client.py): `publish`, `answer_is_ready`; [ai_proxy_service.py](../zet/services/ai_proxy_service.py), [ai_proxy_path_service.py](../zet/services/ai_proxy_path_service.py), [ai_answer_harvester.py](../zet/services/ai_answer_harvester.py), [ai_queue_lifecycle_service.py](../zet/services/ai_queue_lifecycle_service.py), [ollama_model_service.py](../zet/services/ollama_model_service.py): structured inference staging; [AI_Manager](../AI_Manager/), harvester scripts | S2/S3 prepared private queue answers; L private dispatcher. Generic harvester/stale/foreign ownership branches not comprehensively covered | Shared-machine routing, readiness hashes, universe ownership, attempts, receipts; synchronous schema/image requests use external-consumer File Proxy answers |
| Manual submission and publication | [manual_render_submission_service.py](../zet/services/manual_render_submission_service.py), [manual_render_publication_service.py](../zet/services/manual_render_publication_service.py), [workflow_storage.py](../zet/services/workflow_storage.py); retained [render_console/queue.py](../zet/render_console/queue.py) is queue support used by web | No dedicated maintained scenario; S3 uses Narrative candidate publication, not manual upload | Immutable asks, uploaded-image validation, duplicate/obsolete answers, lock state |
| Render policy/adapters and ad hoc images | [local_render_policy.py](../zet/services/local_render_policy.py): `require_qwen_profile`; [qwen_reference_preparation_service.py](../zet/services/qwen_reference_preparation_service.py); [local_render_backend_service.py](../zet/services/local_render_backend_service.py); [comfyui_render_service.py](../zet/services/comfyui_render_service.py), [comfyui_workflow_registry.py](../zet/services/comfyui_workflow_registry.py), [Local_Render_Adapters](../Scripts/Local_Render_Adapters/); [ad_hoc_image_generation_service.py](../zet/services/ad_hoc_image_generation_service.py), [image_prompt_generation_service.py](../zet/services/image_prompt_generation_service.py) | Fast scenarios use prepared images. L uses Narrative Qwen workflow; existing Image Generation and reconstruction scenarios use prepared responses. Historical adapters have no dedicated scenario | Per-image/aggregate pixel budgets, pending workflow recovery, cache settings, workflow nodes, backend availability, generated-image imports |
| Process/automation and dashboard summaries | [process_service.py](../zet/services/process_service.py), [pipeline_control_service.py](../zet/services/pipeline_control_service.py), [pipeline_inspection_service.py](../zet/services/pipeline_inspection_service.py), [workspace_summary_service.py](../zet/services/workspace_summary_service.py), [production_work_summary_service.py](../zet/services/production_work_summary_service.py); focused web routers | No dedicated process-control/recovery scenario; S3 checks Narrative story summary/image only | Harvester lifecycle, queue visibility, UI summaries; read-only inspection also lists current Character Asset Container and Narrative files under their library-owned roots while retaining legacy pipeline diagnostics |
| Recent render activity | [recent_render_service.py](../zet/services/recent_render_service.py) stores harvest snapshots; [image_candidate_board_service.py](../zet/services/image_candidate_board_service.py) publishes harvests and captured thumbnail paths; `/api/recent-renders/events` and row UI in `zet.js` | Character recovery and Narrative journeys exercise board harvest paths; disposable check covers Review latest/Open board | Universe-scoped board route, latest preview path and count; older snapshots can lack a preview |
| Zine print composition | [zine_service.py](../zet/services/zine_service.py): `ZineService`, crop/spread helpers; [zine.py](../zet/models/zine.py), `PathService.zines_path`, app/web; Zine Maker UI in `zet.js` and `index.html` | Existing Narrative zine journey covers create/reload/regenerate and source-byte preservation; disposable UI check covers thumbnail selection and required-slot feedback | Finished story sources, slot ordering, dimensions, print scale |
| Retained asset records and retirement guards | [asset_repository.py](../zet/repositories/asset_repository.py): `save_assets`; [asset_service.py](../zet/services/asset_service.py), [state_machine.py](../zet/services/state_machine.py), [pipeline_repository.py](../zet/repositories/pipeline_repository.py), [worker_service.py](../zet/services/worker_service.py), [pipeline_retirement.py](../zet/services/pipeline_retirement.py) | No dedicated maintained scenario; inspect guards/revisions in source | Revisions, stage/actor assignment, saved historic assets; guard blocks traditional character execution |

## Search and impact routine

Compact image-card presentation (2026-10-20):
[image_card_ui.js](../zet/web/static/image_card_ui.js) owns scoped SVG control
decoration, accessible labels/tooltips and stable action keys; `zet.css` owns sizing
and responsive review layout. Local/Narrative renderers own single-status cards,
image-less details inspection and collapsed prompt/source disclosures; local review
places available Luna advice above human decisions. Generation, Minor Characters,
Inventory, shared fullscreen viewers and refinement reuse the decorator without
changing workflow APIs. Four fast scenarios remain regression coverage; disposable
prepared-response checks cover presentation. See [Dashboard UI](COMPONENTS/DASHBOARD_UI.md).

Responsive dashboard presentation: [DASHBOARD_UI](COMPONENTS/DASHBOARD_UI.md) owns
shell/card/review conventions. `zet.js:syncResponsiveChrome` relocates compact
utilities and keeps all pipeline destinations available. `image_input.js` owns
touch clipboard/file-picker presentation through existing file-input handlers.
`local_asset_pipeline.js:openReview/renderReview` owns viewport review and gallery
return behavior. `Scripts/capture-dashboard-ui.mjs` inspects explicit fixture URLs
and records screenshots/metadata under ignored test-results; this adds no
maintained scenario.

Supplemental template images: the four character compilers resolve tags after view
filtering; Body initial packaging and [render_slot_service.py](../zet/services/render_slot_service.py)
retain the full ordered manifest. [comfyui_workflow_registry.py](../zet/services/comfyui_workflow_registry.py)
binds all Body/Head Qwen images and enforces file/capacity checks. Required source
roles remain compiler-owned. See [prompt contracts](COMPONENTS/PROMPTS.md#supplemental-template-images-2026-10-19)
and the [completed plan](../plans/completed/template-reference-images.md) for
disposable validation and live/release limits.

Character template improvement: [LocalTemplateRevisionService](../zet/services/local_template_revision_service.py) owns text-only findings, exact selected corrections, accepted batch versions and conflict-checked master promotion. Historical representative-image records retain their continuation support. [TemplateSourceService](../zet/services/template_source_service.py) supplies context-local source overlays; [LocalViewReferenceService](../zet/services/local_view_reference_service.py) resolves selected same-batch reference recipes and shares their prompt descriptions with declared previews. [LocalPromptPreviewService](../zet/services/local_prompt_preview_service.py) uses the five production compilers with future ordered inputs; Body render slots pass resolved references into compilation before freezing the Qwen prompt. New progression and refinement services are mapped above. `AIWorkflowService` registers resumable prompt-review and image-refinement continuations. See [local characters](COMPONENTS/LOCAL_CHARACTERS.md#prompt-review-staged-generation-and-image-refinement-2026-10-18).

Post-render Character.md improvement: [LocalPostRenderPromptService](../zet/services/local_post_render_prompt_service.py) owns the shared per-view private evidence/trial lifecycle for Character.md and the costume specialization, including resume pointers, selectable source-only findings, isolated two-render trials for the chosen view, cancellation and keep. The shared local workflow/router and dedicated page expose it with the existing side-by-side template diff presentation. [LocalPromptImprovementService](../zet/services/local_prompt_improvement_service.py) runs AI Observations only on explicit request. Assembly compilation honors accepted post-render overlays while retaining its pre-render gate. See [local characters](COMPONENTS/LOCAL_CHARACTERS.md#post-render-charactermd-improvement-2026-10-23).

Governing-template review UI: [local_template_improvement.js](../zet/web/static/local_template_improvement.js)
owns skip/restart/reload controls, master links to Template Editor, diff ordering
and pending/batch/master status. `LocalTemplateRevisionService.start` compiles
explicit master skips and manual READY proposals without AI; `from_master` resets
analysis inputs. local_asset_pipeline.js (`../zet/web/static/local_asset_pipeline.js`, removed; historical reference)
supplies `frontRenderControl`, sharing continuation readiness and `perform("proceed")`
with the top control. Approved S2 covers existing acceptance/progression; disposable
service/browser checks cover these new choices and layouts.

Completed character batch publication: `LocalAssetStoreService.all_selected_views_locked`
verifies requested selections against same-batch, costume-scoped lock identities and permanent image
availability. Body, Head, Assembly and Dressing adapters use it in detail and summary
projections so stale advisory rankings do not hide completed publication. Disposable
checks cover invalid publications and protected statuses; S2 remains Assembly/Dressing
regression coverage.

Failed AI job deletion: [AIJobCleanupService](../zet/services/ai_job_cleanup_service.py)
owns explicit deletion, foreign-producer/path validation, job-scoped payload cleanup
and deferred retry under coordinator/job locks. `ZetApp.delete_failed_ai_job`,
`DELETE /api/ai/jobs/{job_id}` and `ai_queue.js` expose the confirmed action.
`AIJobRepository.DeletedJobs` fences queries, publication and collection against
late/replayed answers. Disposable service/API/browser checks cover cleanup; S4
remains queue/background/history regression coverage, without a new scenario.

AI Queue performance: [AIQueueMetadataService](../zet/services/ai_queue_metadata_service.py)
shares changed-record metadata for the physical queue and producer;
[AIQueueQueryService](../zet/services/ai_queue_query_service.py) refreshes one activity
snapshot in the background and serves filters/pagination from memory. The activity
feed owns counts/history, while process controls remain on their existing `zet.js` path.
`AIJobCoordinator` uses receipt/job summaries to find collection candidates, and
`StorageRecoveryService` reads spec/state-only summaries before candidate details.
Missing request evidence is classified after two available observations; deletion
inspects and removes only the selected identity under a bounded shared lock deadline.

## Idle collection and storage health (issue #294)

`AIJobCoordinator` checks compact registered-job summaries and known receipts on
its two-second cadence. Full transport, legacy-history, universe and saved-work
discovery runs initially and then every five minutes, even while known work is
active. Durable local `FileProxyClient.publish` wakes the process coordinator,
and known workflow IDs resume through a targeted record read. External or
unregistered transport work and cross-process library changes use five-minute
fallbacks. `LibraryIndexReconciler` still wakes on authoritative local writes.
`StorageHealth` serves cached availability after a successful root verification
and skips healthy writable probes during routine status reads. See
[Queues](COMPONENTS/QUEUES.md) and [Storage recovery](COMPONENTS/STORAGE_RECOVERY.md)
for ownership and outage behavior.

1. Search the capability's named symbol with `rg -n '<symbol>' zet Scripts tests` to find real consumers; do not assume all entry points go through a facade method.
2. Read the relevant approved E2E scenario and [fixture server](../tests/e2e/server.py) as well as implementation. Fast fixtures isolate their library and replace external model/render responses; they do not prove live-service correctness. Obtain explicit approval before adding scenarios.
3. For serialization changes inspect both producer and consumer plus [DATA_MODEL](DATA_MODEL.md). For async changes inspect the owning workflow and queue contract.
4. Former scene experiment tools are preserved in [the offline archive](../Archive/scene-builder/README.md). They are not runtime workflows or maintained validation commands.

## Narrative interview review and prompt indicators (2026-10-13)
- [narrative_interview_service.py](../zet/services/narrative_interview_service.py) owns field purposes,
  editable-field contracts and validated/legacy-normalized proposals; generation stores pending
  reviews and preserves attempt fencing. `NarrativeSceneService.apply_interview` owns selected
  replacements and Shared override clearing, via the target `/interview-review` POST route.
- `llm_request` supplies shared/local/effective context and conflict/proposal guidance;
  `_bind_reference_names` binds first mentions only. `narrative.js` owns Old/New selection UI,
  local override save/effective display and candidate-prompt comparison badges.
- S1/S3 retain authoring/lifecycle purposes; S3 now reviews and applies the interview before
  synthesis. Additional field-action/indicator checks are disposable, not permanent scenarios.

## Fixed render-slot entry points (2026-10-12)

- Character-to-generator handoff: [image_generator_staging_service.py](../zet/services/image_generator_staging_service.py)
  owns validated current-view preparation and creation of a prefilled Image Generation
  asset. The Character Asset Container router exposes view `/image-generation-stage`.
  The Character board adapter supplies the view settings and `zet.js` opens the new asset.
  `AdHocImageGenerationService.render_configuration` preserves optional pipeline settings
  through dispatch and Retry. Disposable checks cover 32 view inputs,
  eight matched-seed graphs and four browser handoffs; S1–S4 remain regressions.
  Costume **Stage Rotation** adds [costume_rotation_service.py](../zet/services/costume_rotation_service.py)
  for same-batch selected-source choice and temporary compilation. The existing
  costume compiler's `rotation=True` alternative and `costume_rotation_v1.md`
  own the dressed-edit-base/Assembly-orientation prompt. Slot projection exposes
  source/reason fields; the existing stage route accepts `rotation` and the same
  browser handoff preserves labels/settings. See [prompt contracts](COMPONENTS/PROMPTS.md)
  and [local character staging](COMPONENTS/LOCAL_CHARACTERS.md#fixed-render-slots-2026-10-12).

- Retired Character allocation/protection: [render_slot_service.py](../zet/services/render_slot_service.py), called by the unmounted local router (`../zet/web/local_character_asset_pipeline_router.py`, removed; historical reference). The historical router exposed view `/slots` generation and `/slots/{slot}/{operation}` actions; its batch recovery and Run All Remaining startup path are no longer active. The new container board uses [image_candidate_board_service.py](../zet/services/image_candidate_board_service.py).
- Image Generation board and prompt controls: [image_generation_workspace_service.py](../zet/services/image_generation_workspace_service.py), via `/api/image-generation/assets` list/detail/save/progress/actions; [ad_hoc_image_generation_service.py](../zet/services/ad_hoc_image_generation_service.py) retains job APIs and child-index result application. The [Image Generation controller](../zet/web/static/image_generation.js) mounts the shared Candidate Board and manages gallery, prompts, and reference inputs.
- Shared controls: [render_slots.js](../zet/web/static/render_slots.js); character live updates in local_asset_pipeline.js (`../zet/web/static/local_asset_pipeline.js`, removed; historical reference), ad hoc board updates in `zet.js`. S2/S3 protect existing publication/Narrative behavior. Separately approved disposable checks verify the reported deep-link, containment, prompt and overlapping-action issues; full Body/Head generation and general recovery remain coverage gaps.

## Style unification and reconstruction (2026-10-14)
- Shared style ownership/composition: [universe_style_service.py](../zet/services/universe_style_service.py), used by the compiler adapter and Narrative/reconstruction services.
- Image Generation reconstruction: [image_reconstruction_service.py](../zet/services/image_reconstruction_service.py), `/api/image-generation/reconstructions` start/status/options, asset-scoped analysis-only prompt drafts, correction reservations, and render provenance. Generation service instances follow request-universe binding and settings reloads.
- Narrative scene `use_universe_style`: scene defaults/read compatibility, effective context, job provenance and existing scene editor. Target style overrides retain precedence; rendering retains saved prompts.
- S1–S3 pass. Disposable prepared-response/browser checks cover new style, reconstruction/replay and UI contracts; they are not added maintained scenarios. Live batch quality is not established by these checks.

## Shared reconstruction and true-up (2026-10-15)

- `image_reconstruction_contract.py` owns frozen v2 target intent/precedence and report validation; `image_true_up_service.py` owns intent-aware comparison and direct composition of selected suggestions/custom feedback. `image_reconstruction_service.py` exposes shared prepare/analyze/revise/render-spec/compare operations independently of board allocation, plus Image Generation wrappers.
- `quick_character_wizard_service.py` owns the reusable analysis/render/review engine. `minor_character_service.py` extends its existing store with named ongoing workspaces, legacy adoption, reference selection, working selection and per-view locking. `quick_character_publication_service.py` publishes locked views without replacing prior image bytes. A successful model review is not required to select or lock a rendered image.
- Image Generation adds selected-result reconstruction, `/api/image-generation/comparisons`, report polling, source image reads and `/corrections`; workspace ownership revalidates the selected input during handoff. The Image Generation controller edits refinement state saved on the asset.
- S1–S3 remain regression coverage only. Disposable prepared-response/browser checks cover the new flow; Freydis artistic acceptance remains pending. See [ADR 0013](DECISIONS/0013-shared-reconstruction-target-and-true-up.md).

## Minor Characters alignment workspace (2026-10-15)

Candidate review wheel zoom is shared by `review_image_zoom.js`, loaded from
`index.html` and attached by `character_asset_container.js`,
`minor_characters.js`, `narrative.js`, and `zet.js`. `zet.css` bounds transformed
images to their review viewports; comparison candidates share the focal position.

- `minor_character_service.py` owns fresh named workspaces, reference inputs, analysis and publication. `minor_character_workflow_service.py:MinorCharacterWorkflow` owns stage render/review, short prompts, four-slot boards, revisions, selection gates, carry and one-level recipe-only undo. Retired workspaces are excluded without migration.
- `MinorCharacterWorkflow._views` exposes STYLE followed by front, front left/right three-quarter and left/right profile for every current workspace. `MinorCharacterService._read` supplies missing boards without resetting existing work. `minor_characters.js` labels each view explicitly; the dashboard has no side selector.
- `minor_character_router.py` exposes `/api/minor-characters`, stage board actions and revision-fenced lock/unlock. `MinorCharacterWorkflow.board_action` atomically selects an explicit rendered current-view `candidate_id` when continuing to true-ups, preserving matching saved feedback/suggestions; omitted IDs use the existing selection. `minor_characters.js` enables Continue for a rendered preview and explains the refinement gate inline. `MinorCharacterService` allows all current rendered stage candidates to lock, retaining STYLE privately and publishing official views; unlock retains Inventory images. Cards and review dialogs share an accessible icon toggle. `quick_character_publication_service.py` independently rejects style publication and retains immutable candidate-based assets.
- `minor_characters.js`, `index.html` and scoped CSS own stage tabs, slots, advisory findings, prior-selection badges, undo/restart actions, current-round prompt display and looping left comparisons. The current prompt wraps in readable page-flow text without an inner scroll container. The board action endpoint implements per-view reset and confirmed STYLE reset/re-analysis; `zet.js` saves edits and opens the complete list on main navigation; direct character links/history retain their routing. Image details no longer start or open Minor Character workspaces.
- Shared reconstruction adds an optional anchor label for stage-aware reviews; Image Generation behavior stays unchanged. See [ADR 0015](DECISIONS/0015-minor-character-alignment.md), [local characters](COMPONENTS/LOCAL_CHARACTERS.md) and [data model](DATA_MODEL.md).
- Disposable service/API/browser checks cover gates, publication, carry, undo/replay/reload, revisions/late results, carousel wrapping and navigation. S1-S3 remain regression checks; real image quality is unverified.

## Unified creative AI boundary (2026-10-16)

- `AIJobService`, `AIJobRepository`, `AIJobCoordinator` and `AIWorkflowService` own
  durable requesting, admitted collection, registered consumer application and
  resumable continuations. `AIRequestPreparation` compiles frozen requests/graphs;
  provider execution belongs to AI_Proxy's native workers.
- `AIQueueQueryService`, `/api/ai/jobs` and `ai_queue.js` own all-universe activity,
  immediate activation, polling, filtering and durable recent history.
- `AIModelCatalogService`, `/api/ai/models` and `ai_model_picker.js` own one cached
  capability source and the shared Codex/Ollama popup. Replacement model buttons
  retain the labeled source field and current value in their accessible name so
  repeated controls remain independently addressable. Native registrations retain
  legacy worker aliases only for previously published envelopes.
- S4 is the approved unified queue/background/history/selector scenario; S1-S3
  remain domain regressions. See [shared AI jobs](COMPONENTS/AI_JOBS.md).

## Removable storage recovery (2026-10-17)
- `storage_health_service.py` owns fixed-local health/identity and request metadata; `storage_recovery_service.py` owns per-universe batch recovery and runner rechecks.
- `ai_attempt_recovery_service.py` owns subscriber replacement reservations and logical answer materialization; `AIWorkflowService` mirrors continuation intent locally.
- `storage_bootstrap_service.py` owns deferred service construction and storage availability presentation; existing web routes delegate to it. Index scanning and authoritative catalog opening retain their existing owners.
- S1-S4 remain regressions. Disposable outage checks and their limits are recorded in [storage recovery](COMPONENTS/STORAGE_RECOVERY.md).

## Streamlined image integrity (2026-10-17)

- [ImageUsageService](../zet/services/image_usage_service.py) owns changed-consumer
  observations, recovery markers and explicit report/rebuild scans. NarrativeRepository
  observes reference-bearing writes; source/onboarding/costume services journal their
  own mutations. Inventory GETs never scan authored consumers.
- [image_deletion_service](../zet/services/image_deletion_service.py) owns metadata
  version confirmations shared by inventory and phase/costume deletion. Confirmed
  removal is allowed with recorded usages; external authored bindings survive.
- LocalAssetStore/Source, character adapters and prompt observations use file
  availability plus stored versions. AIJob/Lifecycle/FileProxy separate cheap status
  reads from verified transfer. Reconstruction/wizard sources distinguish managed
  metadata from captured bytes. LibraryIndexReconciler coalesces write requests;
  image dependencies do not rehash payloads. See
  [ADR 0023](DECISIONS/0023-streamlined-image-integrity.md).

## Simplified Character Assembly (2026-10-20)

`Run_Character_Assembly_Jobs.compile_character_assembly_job` and the Assembly task template own natural-join compilation. Active `CharacterContainerPromptService` compilation opts into selected-universe Inventory resolution for view-conditioned `LIB:REF` tags after the two prerequisite images. Container text previews use the same compiler policy and declare their required image roles. `CharacterAssetContainerService` freezes the ordered compiler inputs in each candidate request. `LocalCharacterAssetPipelineService` retains its legacy two-source batch policy, excludes FRONT from render/publication dependencies and requires selected-FRONT provenance for non-front ranking; `supplied_ranking_references` numbers ranking-only comparison attachments and prioritizes head/body proportionality matches. `CharacterRenderSlots.prepare_input` owns legacy preparation upgrades, reused by Image Generator staging. Progression/workflow services bypass Assembly governing-template acceptance and recipes; template revision mutations reject Assembly. Shared dashboard controls hide Assembly's improvement/reference controls. S2 covers Assembly-to-Dressing publication; disposable checks cover Inventory resolution and frozen-input behavior. Other pipelines retain their existing behavior.

Assembly front-first workflow: `local_character_progression_service` owns the selected-FRONT availability gate, FRONT/remaining dispatch and advice invalidation; `LocalImagePipelineWorkflowService` restarts batches at FRONT. `LocalCharacterAssetPipelineService` fences ranking commits against changed FRONT selections/bytes and projects legacy advice without current comparison provenance as stale. `local_asset_pipeline.js` owns Run front/Run remaining controls and guidance. Render inputs and publication lineage remain matching body/head only. Disposable prepared-runner/ranking/browser checks cover all eight views, selection waits, comparison ordering, stale advice, late-result fencing and legacy recovery; S2 remains the maintained front-only regression.

## LLM role and guidance ownership (2026-10-22)

NSFW universe support (2026-12-02): `UniverseService` owns the boolean descriptor
flag, hidden universe IDs, and selection fallback. `universe_visibility.js` shares the
browser preference and lookup with `zet.js`, Narrative, and auxiliary restoration.
`AIQueueQueryService.query(hidden_universe_ids=...)` filters display projections
before pagination/aggregates without changing shared snapshots or collection.
Universe flag changes use the existing web app reload path. See
[ADR 0064](DECISIONS/0064-nsfw-universe-defaults.md) and
[dashboard behavior](COMPONENTS/DASHBOARD_UI.md#nsfw-universe-visibility-2026-12-02).

[llm_role_service.py](../zet/services/llm_role_service.py) owns the explicit role inventory, global and Universe model resolution, override validation and instruction-module selection; `UniverseService` stores sparse overrides in `universe.json` and binds them into runtime Config. Config renders global defaults; Universe Settings renders Universe overrides using the shared role inventory. [llm_skill_service.py](../zet/services/llm_skill_service.py) composes frozen guidance at FileProxyClient publication for both request formats/providers. Domain producers supply purpose and downstream render intent. See [LLM roles](COMPONENTS/LLM_ROLES.md) and [ADR 0078](DECISIONS/0078-universe-llm-role-overrides.md). S1–S4 retain their existing purposes.

## Narrative candidate board

Narrative mounts the shared board through the controller and [Narrative adapter](../zet/web/static/narrative_candidate_board.js). The adapter maps eligibility, captured evidence, and workflow intents. The controller reconciles compact progress and applies terminal detail. Existing Narrative services own render attempts, lettering, and Inventory publication.

Narrative prompt freshness is derived by `NarrativeSceneService.target` using
`narrative_prompt_service.prompt_input_basis`; `NarrativeGenerationService`
stores the basis with prompt jobs, fences late results, and rejects stale or
unknown prompts at render admission. `NarrativeSceneService.update_target`
adopts the current basis for explicit prompt saves. `narrative_candidate_board.js`
shows Write/Update Prompt and the readiness reason. The disposable prompt
freshness scenario validates stale rejection, manual adoption, and late results;
the maintained N scenarios continue to cover the existing Narrative task.

## Narrative scene text (2026-10-29)

`narrative_scene_text_service.py` owns drafts, confirmation, candidate box shrinking and shared `finished_path`; `scene_text_style_service.py` owns inherited appearance/font validation; `scene_text_render_service.py` owns restricted markup, pixel-area scaling and shared Pillow layout. `zet/assets/scene_text_test.png` anchors scale and style preview. `scene_text.js`/`scene_text.css` own the shared live style dialog and manual full-viewport placement. Narrative router delegates these actions; generation enforces confirmation for selection/locking; assembly snapshots freeze raw placement seeds. Narrative finished sources and StoryReferenceService resolve confirmed output for discovery/zines/references. S1/S3 remain baseline regressions; new contracts use disposable checks.

Scene-text finish/settings follow-up: `scene_text.js` shares inline and dialog appearance controls; candidate editing saves shared entries and independent placements through `NarrativeSceneTextService`. `narrative.js` routes selected-image editing and clean review with finished-revision URLs. `zet.js` owns combined universe settings; the universe API exposes read-only `storage_path`. The [style suggestion service](../zet/services/universe_style_suggestion_service.py) reviews the current canonical and environmental drafts through the shared structured AI job path. The POST binds to the universe being edited. Save Settings persists applied drafts through the existing PATCH.

Backdrop linking/cropping (2026-10-29): `narrative_backdrop_policy.backdrop_reference` owns effective image-use policy; `NarrativeReferenceService` owns pinned sources, legacy normalization and exact crops. Scene reference binding prepares cropped inputs; generation freezes them and fences mode changes. `narrative.js` owns conditional modes and crop interaction. Approved S1-S4 remain regressions; new behavior uses disposable checks.

Inventory backdrop sources use the same `NarrativeReferenceService.backdrop_action`
attach/refresh boundary with an `asset_id`. `narrative.js` uses the shared Inventory
picker and exposes scene-ratio fit/zoom. `NarrativeSceneService.references` and
`narrative_prompt_service.llm_request` omit a duplicate full-image element binding
for that same Inventory source. See [Narrative](COMPONENTS/NARRATIVE.md#backdrop-linking-and-exact-crops-2026-10-29).


## Environmental universe style (2026-10-30)

universe_style_service owns variant defaults and batch snapshots; pipeline_compiler_support reads frozen styles for the four active character compilers. NarrativeSceneService owns canonical compatibility and explicit inheritance.

## Story animation editor (2026-10-30)

narrative.js and narrative.css own cards, positional transitions, scene ordering, replacement picker and text timing; story_animation_service.py owns version-2 timelines, revision-fenced refresh/replacement and content-derived snapshots; narrative_router.py exposes the focused replacement action; story_animation_html_compiler.py renders the resolved player. See [Narrative](COMPONENTS/NARRATIVE.md#story-animation-initial-implementation-2026-10-30).

`StoryAnimationVideoScheduleService` and its universe repository own pending single-use
exports. `VideoDowntimeDispatcher` runs only in the web lifecycle, using cached
universe apps and the existing proxy idle predicate. It freezes the latest saved
revision at admission. The standalone collector never launches MP4 work. The
worker streams fast lossless PNGs to FFmpeg with backpressure. See
[ADR 0072](DECISIONS/0072-animation-export-performance-scheduling.md).

`StoryAnimationVideoService` owns one stored MP4 per animation, background attempt
state, and replacement publication. `story_animation_video_runtime.py` locates
local browser and encoder tools; `Scripts/render-story-animation-video.mjs`
captures fixed-time canvas frames and streams them for MP4 encoding. The Narrative router exposes
status/start/cancel/download and `narrative.js` owns workspace controls. Release
staging restores the locked browser tools after E2E cleanup through
`Scripts/ensure-video-runtime.mjs`.

## Subscene image Inventory saves (2026-10-30)

`NarrativeSceneService.save_subscene_image_to_inventory` owns selected/locked
eligibility, independent byte copies, frozen prompts and plain-text source notes.
The Narrative candidate `/inventory` POST route and `narrative.js`/`narrative.html`
expose the review action and naming dialog. Existing `ZetApp.entity_library_import`
creates fresh items without an origin key or source relationship. Disposable
private fixture checks cover saves, repeats and source preservation; S1/S3 remain
maintained regressions. See [Narrative](COMPONENTS/NARRATIVE.md#save-a-subscene-image-to-inventory-2026-10-30).

## Final assembly output canvas (2026-10-30)

NarrativeAssemblyService owns manual backdrop composition and reference geometry; narrative_prompt_service.py describes it for reference assembly. narrative.js and narrative.css own active-layer placement and output-size canvas presentation. See [Narrative](COMPONENTS/NARRATIVE.md#final-assembly-output-canvas-2026-10-30).

New Narrative renders resolve Draft/Final pixels from subscene `aspect_ratio` or
the current scene `canvas` for backdrops and assemblies. NarrativeGenerationService
freezes those pixels in each job; NarrativeAssemblyService uses them for composite
and placement snapshots. Failed-image Retry retains frozen sizing. The target UI
shows inherited scene ratio and a Draft composite preview. Ad hoc generation and
reconstruction accept ratio plus mode for new requests; historical job dimensions
remain transport and recovery data.

## Draft and Final rendering

`image_sizing_service.py` owns configured mode sizing. `CharacterRenderSlots`,
`LocalModeSelectionService` and `LocalAssetStoreService` own character mode
slots, selections and locks. Narrative uses one eight-slot mixed-quality board;
Minor Character services retain independent mode boards. Image
Generator workspace validates reconstruction sources on their original board,
independently of the destination board. Refinement and private post-render
trials retain their session mode and frozen sizing. See the
[completed plan](../plans/completed/draft-final-rendering.md) for validation.

Selective copy: `zet/scripts/backup_image_manifest.py` enumerates non-archived
Inventory and legacy/Narrative locked Final image paths from metadata;
`Backup-Images.ps1` copies those paths and existing Markdown/text scope.
`zet/scripts/backup_library.py` provides the capture, verify and restore CLI.
`zet/services/library_backup_sources.py` owns read-only discovery and file
primitives, `library_backup_service.py` owns incremental capture, progress records,
sharing violation retries and manifest verification, and
`library_backup_restore.py` owns staged restore and record projection. See
[Library backup](LIBRARY_BACKUP.md) and
[Library](COMPONENTS/LIBRARY.md).

Draft cleanup: `CharacterRenderSlots.delete_draft_images`,
`MinorCharacterService.delete_draft_images`, `NarrativeGenerationService.delete_draft_images`
and `ImageGenerationWorkspace.delete_draft_images` own their respective scopes.
`AdHocImageGenerationService.cancel_owned_request` fences shared image jobs.

`AIWorkflowService.cancel_matching` fences matching durable continuations and
attributed structured AI asks; `AIJobService` binds new asks to workflow IDs.

Symbolic Inventory locks resolve through `EntityLibraryService.bind_workflow_lock`
and `image_binding`. `workflow_lock_journal.py` recovers Minor Character and
Narrative record updates from catalog receipts. `reconcile_inventory_locks.py`
owns the offline cutover and orphan move manifest.

## Minor Character asset collections

`minor_character_templates.py` owns universe Markdown, section updates and
view conditioning. `MinorCharacterService` owns authoring, reference eligibility
and the shared board adapter. Its `start_intake` entry point, exposed as
`POST /api/minor-characters/{sid}/intake`, uses the existing durable authoring
continuation to fill blank shared fields from a frozen Inventory image.
The service projects locked asset summaries and serves bounded previews.
`minor_characters.js` owns overview, container, board routes, and the Minor
Character adapter for `mountCandidateBoard`. The shared component owns the
Render Controls, cards, and review. `minor_character_service.py` owns scoped
evidence, the private STYLE lock, and journaled official-view publication. Intake progress
is collection-scoped and render and authoring progress is asset-scoped.
The service also owns name- and revision-fenced deletion previews and removes
workspaces after preserving published bytes in Inventory. The controller exposes
Rename and individually approved Delete actions on the overview and container.
The shared image production service transports
frozen requests. AIJobCoordinator applies answers by owning universe,
collection, asset, candidate, slot and attempt. The offline name-and-source
bootstrap lives in `zet.scripts.bootstrap_minor_character_templates`.

## Recent Renders

`image_candidate_board_service.record_harvests` is the post-commit entry point
for Character, Minor Character, Narrative, and Image Generation.
`recent_render_service.py` persists and groups the per-universe snapshot in
workflow state. `/api/recent-renders/events` pushes snapshots to the dashboard
shell. Board adapters retain their own image admission and placement rules.
Character harvests carry the private fit ID for Fitting Room views. The store also
resolves retained legacy fit rows when the thumbnail owner and saved board ID agree.

## To-do reminders (issue #264)

`TodoService` stores universe-scoped reminders and idempotent producer event
receipts in a SQLite ledger under workflow state. Workflow owners write reminders
after their durable state transition. The thin `/api/todo` router exposes listing
per-row dismissal, and serialized Luna Review dispatch. `TodoService.list` projects each saved event into Job,
Workspace, and State captions, including read-only targeted Narrative title
resolution. The To-do page uses a four-column table and loads on entry, explicit
refresh, dismissal, and accepted Luna Review requests. It orders reminders oldest first and does not poll. Destinations and Luna Review
eligibility continue to use typed producer routes. See the [reminder storage
and event owners](DATA_MODEL.md#to-do-reminders-issue-264).
Full-board reminders use the current Config quality threshold across Character,
Minor Character, Narrative and Image Generation. The To-do page offers Luna Review
for board owners with an existing review action. Image Generation retains its
workspace link because it has no Luna Review workflow.

## Species catalog

[SpeciesCatalog](../zet/services/species_service.py) owns seed loading,
resolution, and revision-fenced universe saves. Character Wizard, Manual Setup,
and the Body Reference compiler consume its definitions. The dashboard's
[Species editor](../zet/web/static/species_settings.js) calls `/api/species`.
See the [storage contract](DATA_MODEL.md#species-catalog).

## Costume Wizard

`CostumeWizardService` owns saved interviews, revision checks, private FRONT
renders and review targets; `costume_wizard_sections.py` supplies enabled-input review
context and validates targeted instructions. `zet.js` owns once-per-review staging,
same-tab direction recovery across saved revisions, and proposal-local apply/save.
The existing section `apply` action saves a single proposed replacement.
`costume_wizard_sections.py` also owns section instructions,
bullet validation and the mapping to the shared template. The dashboard
uses `/api/costume-wizard` for intake, progress, editing and acceptance.
`zet.js` labels resumable drafts with creation time and a collision-expanded
session ID suffix while retaining the full ID as the resume value.
See the [Costume Wizard guide](COSTUME_WIZARD_GUIDE.md).

## Character Wizard

The section interview, prompt assembly, and plain-text result collection live in
[character_wizard_sections.py](../zet/services/character_wizard_sections.py).

[CharacterWizardService](../zet/services/character_wizard_service.py) owns
ordered interview evidence, resumable AI turns, template validation and explicit
publication. The dashboard controller in character_wizard.js calls
/api/character-wizard. CharacterOnboardingService owns first-phase scaffolding,
and SourceEditorService fences existing-master writes.

`/api/onboarding/manual-character` serves the first-character starter and
species/presentation choices and publishes a validated authored template.
CharacterOnboardingService owns this operation and the shared name collision
guard. `manual_character_setup.js` owns the dialog draft; `character_wizard.js`
passes create-intake values to it. Existing-phase setup and repair continue to
use the onboarding draft and template endpoints.

Directed text-only Head Image Edit reviews use `CharacterContainerTemplateService` line IDs. Ollama version 1 reviews retain unique-line mapping, while Codex version 2 reviews resolve exact source occurrences, including repeated bullets across sections. Both derive affected views from compiled prompts and review criteria before the existing selection and preview flow.

Local batch status, run-all discovery, and preparation operation admission derive active pipelines from `LOCAL_IMAGE_PIPELINES` in `local_image_pipeline_policy.py`. Retired pipeline entries in saved campaigns are skipped during recovery.

## Image Generation prompt rewriting (2026-12-01)

`prompt_rewrite_service.py:PromptRewriteService` owns frozen inference requests and validated output; `image_generation_prompt_rewrite_service.py:ImageGenerationPromptRewriteService` owns Image Generation admission, basis checks, application/discard and Undo. The ad hoc image router exposes rewrite status/actions. `image_generation.js` supplies prompt fields/actions through the existing Candidate Board contract. `AIWorkflowService` resumes `prompt_rewrite._run`.

Maintained `workflow-image-generation.spec.mjs` and `workflow-image-reconstruction.spec.mjs` cover surrounding Image Generation regressions, superseding older entries claiming no ad hoc scenario. Rewrite behavior uses disposable prepared-response checks rather than a new maintained scenario. See [prompts](COMPONENTS/PROMPTS.md#image-generation-prompt-rewriting-2026-12-01).

## Animation soundtrack

Explicit soundtrack mutations also retire obsolete canonical audio files after
commit; failed deletions retain retry metadata and surface a workspace warning.
The soundtrack GET and browser playback URLs fence the current audio asset ID
and disable media caching. HTML resolution and MP4 preparation hold the repository
lock while capturing audio. See [ADR 0071](DECISIONS/0071-soundtrack-replacement-lifetime.md).

`story_animation_audio_service.py` owns bounded FLAC/MP3/PCM WAV acceptance (FLAC recommended), immutable
byte copies, audio metadata and revision-fenced attachment/detachment. Its private FLAC validator checks stream metadata and frame-header presence without adding an upload runtime dependency.
`StoryAnimationService.html` resolves export inputs; the HTML compiler embeds
one track and coordinates audio-driven time with the existing visual evaluator.
The Narrative router exposes scoped soundtrack POST/GET/DELETE; narrative.js
owns file controls, volume and duration comparison. The existing animation E2E
remains the silent-image/text regression; audio uses disposable checks.

Narrative preparation editors: `narrative.js` owns `openImageEditor` draft lifecycle, viewport dialogs, and saved previews. `NarrativeAssemblyService.initial_layers`, `selected_source`, and `skipped_layers` own initial membership and current source eligibility. `NarrativeSceneService.target` projects skipped layer IDs into prompt freshness and presentation; assembly snapshots omit these layers without editing authored membership.

## Animation lyrics

`story_animation_lyrics.py` owns bounded draft/complete track validation;
`StoryAnimationService` owns version-4 persistence/resolution and enabled-export
completion checks. `story_animation_html_compiler.py:lyricState` in the generated
player evaluates stationary fitting lines, minimum-travel overflow, and gap fades;
`drawLyrics` paints the global strip after scene composition. See
[ADR 0068](DECISIONS/0068-adaptive-animation-lyrics.md). `animation_lyrics.js` owns paste, marking, corrections
and dialog audio lifetime, shared sidebar/waveform marker labels, and selection focus/scroll behavior; `animation_lyrics_waveform.js` owns browser audio peak preparation, overview/detail rendering, marker playback navigation, full-height marker lines, explicit selection centering, and separate background pan/click and marker drag intentions. The lyric dialog owns adjacent save-progress feedback and duplicate-submit prevention. Previous/Next seek to adjacent saved markers while preserving playback state. Draft policy and history remain in the dialog. `narrative.js` mounts it using existing endpoints.

Image Generation Inventory defaults: `AdHocImageGenerationService.inventory_prompts`
resolves source snapshots; `ImageGenerationWorkspace.publish` serves the fenced
`inventory-metadata` action on demand. See [Library](COMPONENTS/LIBRARY.md#image-generation-prompt-staging).

## Lyric transition synchronization

`story_animation_timing.py` owns ordered closest lyric-marker assignment (phrase starts and verse ends), completion-time materialization, proportional key retiming, diagnostics, duration fallback and the 500 ms sync soundtrack margin. `StoryAnimationService.set_timing_mode` and save/read own version-5 persistence and revision fencing; `narrative_router.py` exposes the timing-mode action. `narrative.js` presents mode/anchor controls and repair status. HTML and MP4 consume the same resolved timeline. Reads expose its visual duration; the HTML compiler adds a sync-only black tail through the longer of that endpoint or decoded soundtrack, plus the margin. `render-story-animation-video.mjs` waits for player readiness and uses its resolved playback duration for frame counts; the video service reconciles progress totals.


## Animation scene zoom preview

`StoryAnimationService.scene_preview` and the POST animation shot `/preview` route accept endpoint mode for current draft instructions against pinned artwork, including unsaved inserted shots. Revision and saved-shot source checks remain enforced. `story_animation_html_compiler.py:compile_html(endpoint_preview=True)` draws stationary artwork-only Start/End crops using production camera functions. `narrative.js` owns collection, debouncing, stale-response rejection and source-matched iframe sizing; `narrative.css` owns paired-preview and compact-action layout. The legacy compact player remains supported. `StoryAnimationService.bind` owns default insertion into a supplied revision-fenced draft and domain timing diagnostics; the browser uses it for append and Add Scene After. Later transitions and lyric anchors remain intact, and the new internal anchor is unset. The approved animation E2E remains the saved-timing/export regression; endpoint/insertion checks are disposable.

## Outerwear composition (issue #147)

`CharacterAssetContainerService.saved_scopes` lists validated saved combinations
without creating boards or requiring locked images; `LocalCharacterOverviewService`
uses it to show empty combination workspaces. `character_hub.js` edits the
Outerwear source for layered groups. Layered prompt compilation selects only the
Outerwear master for garment content; optional Fitment uses the standard costume
view/mode conditioning path. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#reusable-outerwear-issue-147)
and [Prompts](COMPONENTS/PROMPTS.md#outerwear-composition-issue-147).

`character_container_identity.py` owns normalized combination identities, paths,
bounded enumeration and category serialization. CostumeService owns type-aware
master validation and template lifecycle. CharacterAssetContainerService owns
Dressing-base admission and combination boards. The existing Dressing compiler
owns layered prompt/reference composition; Wizard retains its private FRONT adapter.
Source discovery and overview/Compare/Turnaround consumers expose combined outfits.
CostumeService relocates Pose state on costume rename, and LibraryDeletionService
archives the Pose tree with a removed costume.
See [data contracts](DATA_MODEL.md#optional-outerwear-containers-issue-147) and
[ADR 0077](DECISIONS/0077-layered-outerwear.md).
## Narrative study assistance (issue #181)

`NarrativeStudyAssistanceService` owns bounded questions/proposals, frozen request envelopes, attempt lifecycle and the registered durable continuation; `NarrativeStudyService` owns accepted-field projection and atomic selective apply. `llm_role_service`/`llm_skill_service` bind the study-development resource. `AskContextService` projects explicitly selected saved study fields. The study router and `narrative_studies.js` expose start, answer, retry, cancel and apply through the guarded universe route family. Existing `AIWorkflowService`/`AIJobService` own publication, continuation and collection. See [Narrative](COMPONENTS/NARRATIVE.md#study-assistance-issue-181) and [ADR 0083](DECISIONS/0083-reviewed-study-assistance.md).


## Story Wizard save and proposal identity

[The wizard client](../zet/web/static/story_wizard.js) coordinates draft and publication review saves. Linked study options update with element kind using the selected story context, and Review and publish consumes the same mappings. [The proposal contract](../zet/services/narrative_story_wizard_contract.py) resolves AI-local references to stable keys before strict storyboard validation. [The service](../zet/services/narrative_story_wizard_service.py) checks selected scene changes against saved element references and group membership before committing the proposal receipt.

## Wizard story publication (issue 184)

`NarrativeStoryWizardService` owns completeness/admission and the wizard publication pointer; `NarrativeStoryboardImportService` owns session-scoped receipt identity and ordinary image-free Story/Scene/Target creation. The Narrative router exposes publication preview/apply/status/keep-partial, and `story_wizard.js` presents creation and the normal story handoff. Portable import remains digest-scoped. `NarrativeContinuityService.validate_publication` reuses the shared domain validator against reserved destination IDs and planned scene records before review persistence. See [Narrative](COMPONENTS/NARRATIVE.md#publish-a-story-wizard-draft-issue-184) and [ADR 0085](DECISIONS/0085-wizard-story-publication.md).

## Narrative authoring collections (issue 177)

- The Narrative shell reads the study and wizard deep links. The editors live
  in [narrative_studies.js](../zet/web/static/narrative_studies.js) and
  [story_wizard.js](../zet/web/static/story_wizard.js). Wizard and published
  story continuity share the typed form. The Inventory chooser remains in
  [story_wizard_publication.js](../zet/web/static/story_wizard_publication.js).
- [NarrativeStoryWizardService](../zet/services/narrative_story_wizard_service.py)
  owns draft state, scene mutations, scoped attempts and publication. Its
  repository reads v1 and v2 sessions. It returns per-scene completeness
  findings for preview while preserving structural validation. Narrative
  routes expose compact progress and dispatch state transitions to the service.
- [NarrativeStudyService](../zet/services/narrative_study_service.py) owns
  accepted-value comparisons. [NarrativeContinuityService](../zet/services/narrative_continuity_service.py)
  applies story-owned choices and produces the scoped downstream context.
  Study detail requests include the explicit universe query required by its
  route guard. The wizard list derives Published from its existing story link;
  scene study bindings share the publication review mapping.

Reference visibility instruction ownership lives in
[llm_skill_service.py](../zet/services/llm_skill_service.py), with allowed roles in
[llm_role_service.py](../zet/services/llm_role_service.py) and prose in
[reference-visibility](../Config/LLM_Skills/reference-visibility/SKILL.md).
Workflow callers select the profile explicitly. Fitting Room delegates to
CharacterContainerTemplateService, including section-specific head requests.

Issue 299: FittingRoomService owns saved design references and
FittingRoomTemplateService admits them to private review. The shared
CharacterContainerTemplateService snapshots the ordered evidence for
AI_Proxy and reuses exact edits, compiled preview and explicit acceptance.
The Fitting Room router serves fit-scoped authoring and previews.
See [Fitting Room](COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225).

Issue 288: `view_conditioning_service._expand` owns canonical/short view tokens.
`CharacterContainerTemplateService` owns bounded prose-bullet replacements and
rejected evidence. Container and Fitting Room controllers display the same review
notes; private-source ownership and separate promotion remain in Fitting Room.

## Pose workspace changes (issue #339)

`CostumePoseService.run_preview` and `run_views` own body-view admission, protected effect IDs and batch replacement. `costume_pose_router.py` exposes preview and submit. `costume_poses.js` owns the locked-image overview, run dialog and pair routes. The shared `record_harvests` publishes committed Pose attempts to Recent Renders. Repository locks serialize preparation, collection and explicit candidate mutations with journal recovery.
