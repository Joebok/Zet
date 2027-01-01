# Data, configuration, and ownership

## To-do reminders (issue #264)

The dashboard's reminder ledger is `ToDo/<universe-id>/reminders.sqlite3` under
the configured workflow state root. `reminders` holds current, dismissible rows
with typed owner and destination JSON. `events` holds committed producer event
IDs so a repeated collector call cannot restore a dismissed row. The SQLite
transaction applies an event's row changes and receipt together. Each ledger is
bound to the app's selected universe.

Try it on completion and promotion are recorded by `FittingRoomService`. A
successful canonical costume template save and an accepted original Dressing
render clear matching promotion reminders. Character and Minor Character
harvest collection records a full board when every slot meets the configured
quality threshold. Draft accepts either quality and Final requires eight Final
images. Character and Narrative save successful
Luna review results. Character actions and Narrative selection, lock, or image
removal clear that board's reminders. Named Image Generation harvests and
selection/removal use the saved slot assignments. Rows are advisory. They do not
alter candidate eligibility, lock protection, or publication state.

Pose completion records one `pose-selected` reminder for a settled pair with a
selected, completed, unlocked candidate. Its route returns to the exact body/head
pair. Replacing or retrying renders, unselecting, deleting the selected candidate,
or locking it clears the reminder. Event receipts make repeated pair reads safe.

Opening the page reads the ledger oldest first and projects captions from saved owner/route
fields. Narrative reminders resolve the saved story, scene, and target IDs through
the repository's read-only revision projection, with per-list caching and saved
label/ID fallbacks when records are unavailable. The page does not poll, search
workspaces, or reconstruct prior events. Writes from independent workflow records are
best-effort if the process stops between the workflow save and ledger commit.
There is no historic backfill. Renamed-parent route maintenance and parts of
Image Generation lifecycle wiring remain candidates for follow-up if observed
use reveals stale links.

## Story wizard drafts (issue 183)

Draft sessions currently live under the selected universe's
`NarrativeStoryWizards/<uuid>/session.json`, with an explicit universe ID and
monotonic revision. Accepted storyboard fields are saved separately from the
portable version-1 JSON projection. Version 1 cannot carry study bindings,
continuity links or review history; the session retains explicit source
selections and mappings. AI attempt envelopes and results live below that
session outside its accepted draft. Save checks the current revision. Export requires a complete draft
and returns deterministic version-1 JSON for the existing Import storyboard
preview. Direct publication records a session-scoped receipt under `_state/NarrativeStoryboards/wizard-<session-id>/`; portable file imports retain digest-scoped receipts. A session publication pointer freezes the accepted draft after creation begins. Completed sessions reopen the ordinary Narrative story; incomplete records are retained for explicit recovery. Optional explicit per-element Inventory/study mappings and continuity review are saved on the wizard session and included in immutable publication evidence. The importer stores a per-scene intent and completed post-state digest; it applies element mappings after visual materialization; optional explicitly reviewed continuity is translated and saved by the existing continuity service. See [ADR 0085](DECISIONS/0085-wizard-story-publication.md), [ADR 0084](DECISIONS/0084-resumable-storyboard-wizard.md) and the
[implementation plan](../plans/completed/issue-183-story-wizard.md) for boundaries and evidence.

## Scoped Narrative revisions (issue 185)

`<universe>/_state/NarrativeRevisions/<story-id>/<revision-id>/` stores the
versioned session, frozen `attempts/<attempt-id>/request.json` and result, and
the `apply.json` receipt. `<story-id>.active.json` is the per-story authoring
reservation while a receipt is applying or awaiting recovery. Session and
receipt IDs are path-validated 32-character lowercase hex values; proposal
record IDs are local keys, with persistent IDs derived deterministically from
the story, revision and qualified key. The receipt, rather than session UI
state, owns accepted apply choices and per-operation progress. No Narrative
record schema migration is introduced. See [ADR 0087](DECISIONS/0087-reviewed-narrative-revisions.md).

The operation schema is allowlisted: story/scene/target/element fields,
ordered scene creation, image-free element/subscene creation, explicitly
reviewed Inventory/reference/study bindings, and validated continuity fact
creation. Binding source IDs are selected in the review UI, resolved through
the existing Inventory and Narrative study owners, and checked again before
Apply. Revision reads normalize saved defaults without recovering Inventory
journals; ordinary reads retain their existing recovery behavior.

## General question chat

`<universe>/_state/GeneralChat/settings.json` stores the versioned selected model.
`conversation.json` stores the universe ID, Clear generation, revision, ordered
messages, at most one active turn, and terminal errors. New user turns may retain
an optional bounded `authoring_context` snapshot with scope, saved/editor basis,
digest and summary; old version-1 turns without it remain context-free. Each
active attempt has a distinct ID, and HTTP preparation evidence is retained under
that turn/attempt identity. Private original image
snapshots and normalized 1,024-pixel model copies live below `attachments/`; paths
are relative and never returned by the API. Codex queue attempts retain existing
AI job ownership and receipts. Ollama request/result status is recorded with the
conversation; a dispatched HTTP call with no saved answer is ambiguous after a
host crash and is not replayed. Clear increments the generation to fence late
answers while preserving the model setting. See [AI jobs](COMPONENTS/AI_JOBS.md).

## Worktree development sessions

Agent-owned sessions live beneath `E:/Zet/Zet_Library_Dev/sessions/<id>/`.
`session.json` records source universe, copied file hashes, runtime/proxy roots,
and worktree launch identity. Each session has a private library container,
transport queue, and machine storage directory. Recovery journals, process logs,
and proxy runtime state are under the matching C: `LOCALAPPDATA/Zet/Dev/<id>/`.
`Runtime.DevHoldCopiedJobs` identifies managed staged sessions and requires
one-time owner preparation before application startup. `dev-activation.json`
records selected request and continuation IDs before first launch. Preparation
cancels other copied executable owner state, keeps changed originals in
`evidence/owners/`, and records `prepared_at`, `cancelled_state_count`, and
`prepared_owner_count` in `session.json`. Restart uses the persisted terminal
states, without recurring copied-job filters in domain readers or the coordinator.

Selected pending queue bundles, producer records, and routes remain inert evidence;
activation installs the selected bundle, rebases typed paths and creates fresh
producer metadata with its current private inventory. Source harvest/retry state
is not reused. Continuations and cancellation markers use the bound universe's
recovery namespace. Config validation fixes library, queue, storage and runtime
write roots to the matching session; the switch cannot be disabled there.
Image Generation scratch work lives in that runtime's `image-workspaces/`.
Source IDs are safe inside the separate transport namespace; new Dev jobs keep
normal collection and recovery. Source answers are never copied into Dev. See
[the dev guide](DEV_ENVIRONMENT.md).

## Downtime rendering

`AIHarvest.DowntimeFillEnabled` is a Boolean, default `false`. It gates image-board
enrollment and automatic/manual image admission. Existing enrollments remain saved
while disabled. `AIHarvest.DowntimeFillQuality` is `draft` or `final`, default
`final`, and selects the quality queued by each image-board adapter.
`AIHarvest.DowntimeIdleMinutes` is a positive integer, default 30. Set it in the
active config and reload/restart the hosting application to apply it. The fixed
check cadence is 60 seconds; it does not change `AIHarvest.IntervalSeconds`.

The Config page's Background work group and `[AIHarvest]` also expose `Morning`
(default `"05:00"`), `Bedtime` (`"21:00"`), `DraftRenderRuntimeMinutes` (`1`),
`FinalRenderRuntimeMinutes` (`6`), and `WakingMaxDowntimeMinutes` (`60`). The
allowance uses the runtime matching the selected Downtime Fill quality. Times are distinct local `HH:MM` values;
durations are finite positive numbers of minutes. Missing settings use defaults.
These admission settings are read from the active config on each eligible
pass, including passes hosted by the standalone collector.

One allowance covers all enrolled boards across universes: whole Final image
slots that fit before the next Morning during bedtime hours, or within the waking
budget during waking hours. Bedtime is inclusive; Morning begins waking hours.
Local calendar dates and daylight saving offsets determine the next Morning.
Partially filled boards remain enabled. MP4 exports use their separate dispatcher
and do not debit this allowance. See [ADR 0074](DECISIONS/0074-downtime-render-budgets.md).
Universe-owned `_state/DowntimeRendering/boards.json` is a versioned registry of
enabled typed board identities, labels, and enrollment tokens. It stores no
prompts or jobs and defaults to empty without a migration. The queue-local
`downtime-check.json` holds shared cadence and the admitted `idle_since` timestamp
to prevent another pass or coordinator host granting the same idle episode a
second allowance. The coordinator lease fences these writes. A successful pass
with no reservations releases its claim; a crash or uncertain reservation failure
retains it until a new proxy idle episode. See
[registry](../zet/repositories/downtime_render_repository.py) and
[ADR 0067](DECISIONS/0067-downtime-rendering.md) for ownership and consumption rules.

Manual Downtime Now uses these same formats, budgets and episode claims, skipping
only the idle threshold and cadence. The page captures universe, typed identity
and enrollment ID for each listed image board. Manual admission and Turn All Off
ignore replaced enrollments; neither operation creates an additional queue or
history record. Turn All Off writes atomically per universe, with visible partial
results across universes.

Character/costume Markdown supports grouped physical sections with reserved role
headings while retaining existing logical compiler sections. This does not change
library path-format, image or queue versions. Current masters migrate separately
from code rollout using reviewed manifests and verified byte backups. Historical
inputs, saved evidence and completed prompts remain unchanged. See
[ADR 0062](DECISIONS/0062-character-template-role-headings.md).

Head Image Edit authors all-view facts in `HEAD_EDIT_DESCRIPTION`; line tags scope
view-specific details. Existing current masters may still carry the retired FRONT
description and view-override markers until the reviewed issue 156 migration runs.
The compiler reads those as independent source fragments during rollout. Wizard
session files and frozen production requests are not part of the master migration.
See [ADR 0077](DECISIONS/0077-head-edit-description-tags.md).

New Character Assembly requests always use the Edit container for their published head input. Cross-phase head source settings store a phase without a pipeline choice. Historical Construct candidates and publications remain stored under their original identities. See [ADR 0054](DECISIONS/0054-edit-only-head-images.md).

## Character Asset Containers (2026-11-06)

Character candidate state lives under the selected universe library at
`_state/CharacterAssetContainers/<character>/<phase>/<pipeline>/<costume>/container.json`;
path components are URL-encoded, and Dressing uses its canonical costume slug
(`_` for non-costume pipelines). The record scope repeats universe, character,
phase, pipeline, costume, and ordered views and is checked against the path. Each
view has one eight-slot board, one selection and one lock across Draft and Final.
The locked candidate retains its Inventory asset ID and publication image path
after unlock, so a saved Inventory source remains addressable after board removal.
The current record format is owned by
[CharacterAssetContainerService](../zet/services/character_asset_container_service.py).
Each container saves its shared Draft/Final aspect ratio in
`render_settings.aspect_ratio`. Older records default to `1:1` for Head
Edit, and `2:3` for Body Reference, Assembly, and Dressing.
Dressing settings are scoped to the selected costume. Each render request
captures its resolved ratio and dimensions.

Head containers use one `sources.phase_change` setting for both request
qualities. A locked source records its phase and head pipeline; preparation
resolves the current locked and published FRONT there. Older
`sources.phase_change_by_mode` records prefer Final when present, otherwise
Draft; an explicit unavailable Final choice does not fall back. Upload bytes are
checksum-verified beneath the container's `inputs/phase-change` directory.
Reviewed migration retains per-quality provenance in `legacy_migration` while
choosing the Final entry when available.

Costume Dressing containers store `sources.dressing_settings` by target view.
Each setting records the selected rendering mode and, when required, a different
costume view as reference. Existing records default to Doll-dressing without
reference. Candidate render requests capture the selected settings and ordered
image inputs, preserving them for retry and review.

Character render inputs now include the frozen prompt, ordered references, and
captured template-source hashes when available. Candidate state and local lock
records may contain permanent `source_change_fyi`; older records omit it. New
local Draft locks and Final Inventory publications copy the candidate prompt into
the lock record. Minor Character candidates and Narrative candidates use the same
optional FYI field after an observed saved authoring change. No migration is
required for historical images. See [ADR 0045](DECISIONS/0045-finished-image-source-policy.md).

Character Run available and slot/view regeneration operations use versioned JSON records under the configured
fixed-local storage recovery root's `LocalPipelineOperations/records`. Records own
request identity, preparation status, progress and outcome; the universe batch
state owns reserved candidate identities and commit checkpoints. Its Stop generation
is included in operation input tokens so a request formed before Stop cannot
start later. `dismissed_at` hides an error from Activity without changing its status
or checkpoint. The Activity projection includes active statuses and undismissed
errors; terminal successes, partial handoffs and expected blocks remain available
for seven-day request identity recovery but are not listed. They do not replace the
AI_Proxy transport or the entity catalog. Implementation and recovery
limits are recorded in the [completed plan](../plans/completed/character-pipeline-operations.md).

Candidate-review retry checkpoints live in batch state under
`operation_candidate_retries`. They retain the operation ID, candidate identity,
original artifact presence, frozen state changes and detach/commit phase. A
matching operation-owned directory under the candidate render directory holds old
generated output until the reset commits; cancellation before commit restores it.

Body-Reference cancellation markers carry a unique stop token. The in-progress
Start/Resume adapter records the digest of a consumed marker in batch state;
a newer marker still cancels the batch. Older markers without a token remain
valid.

In-progress head phase-change batches may store `front_sources_by_mode` entries with a snapshot path, checksum and origin. Existing `front_source` fields retain Draft compatibility. See the [superseded plan](../plans/completed/phase-change-mode-sources.md) for validation status.

Narrative targets retain legacy `slots` and `selected_id` as Draft and use
`final_slots` and `final_selected_id` for Final. Candidate `render_mode` defaults
to Draft when absent; new render jobs retain frozen `render_sizing`. See the
[completed draft/final plan](../plans/completed/draft-final-rendering.md) for validation.

Character run state retains legacy `slots_by_view` and `selected_views` as Draft,
with `final_slots_by_view` and `final_selected_views` for Final. Local asset keys
use their existing key for Draft and a `final:` prefix for Final. Minor Character
workspaces similarly retain `boards`, `selected` and `locked` as Draft alongside
`final_boards`, `final_selected` and `final_locked`. Image Generation migrates the legacy Draft and Final boards into mixed-quality asset records. Missing legacy mode fields mean Draft.

Story animation version-2 shots may contain `camera_mode: "target"`; missing
mode retains legacy camera-center interpretation. Camera keyframes store normalized
image target coordinates and zoom factors. Timed lettering remains opacity
keyframes, with no separate persisted timing record. Pinned assets also retain the
confirmed lettering style for scene-card presentation; older assets recover matching
confirmed styles where possible and otherwise use the current inherited style. See
[Narrative](COMPONENTS/NARRATIVE.md#story-animation-initial-implementation-2026-10-30).

## Independent head edits (2026-10-22)

`head-image-edit` stores `kind: local_head_image_edit` batches under each character/
phase's `Head-Image-Edit` directory using existing spec/state and portable-path
formats. `recipe_version: 1` and `source_policy: independent_front` distinguish its
FRONT/remaining policy. LocalAssets keys use `head-image-edit:<VIEW>`; catalog
origins also include the pipeline. No catalog migration is required.
New phase-sourced batches may add `front_source_origin` to their spec with the
source phase, locked asset key/ID, and actual snapshot checksum. `front_source`
remains the batch-local copied FRONT input. The optional origin is cleared when
that input is replaced through the upload action; older specs remain readable.

Historical batch Assembly added `head_pipeline` to specs, defaulting missing fields to
`head-image`. Resolved source records retain actual pipeline/key/batch/candidate
identities and frozen bytes; refresh and promotion keep the selected family.
Head Edit refinement attempts add operation, guide view, recipe version and
`render_references` for actual ordered render inputs. `reference_inputs` retains
ancestry, including original FRONT and any BACK finishing guide. Parent attempt/
session identities and frozen payload/seeds remain separate. See
[Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#independent-head-image-edit-2026-10-22)
and [Prompts](COMPONENTS/PROMPTS.md#independent-head-image-edit-authoring-2026-10-22).

Character view overrides use the existing batch `added_candidates`,
`detached_candidates`, `slots_by_view`, `selected_views` and `front_anchor` state.
[LocalCharacterOverrideService](../zet/services/local_character_override_service.py)
creates a distinct candidate with validated uploaded bytes in its own render
directory and additive `override` provenance (original filename and replaced
candidate identity). It retains the view's recipe fields for future regeneration;
these fields do not describe how the uploaded image was made. Existing portable
path serialization applies. Historical artifacts and published library images
remain unchanged; no schema migration is required.

Paths below are relative to the **bound universe root** unless stated otherwise. Definitions in code own exact fields; this document describes relationships and compatibility, not a copy of every schema. [LIBRARY](COMPONENTS/LIBRARY.md) explains service workflows; [INVARIANTS](INVARIANTS.md) explains contracts.

## Inventory replacement records

Image replacement keeps the asset row and writes a new revision-specific image
file. The existing `provenance` table stores `image_replacement` receipts keyed by
operation ID, including the reviewed request fingerprint, previous row, resulting
version/file, and production evidence. Generated reference bytes are copied to
revision files; their receipt paths are relative to the bound universe. Prior
images and receipts remain historical. No schema migration is introduced.

`EntityLibraryService.replacement_info` derives the reviewed version from current
asset-row values. It is a concurrency token, not a persisted serialization version
or a freshness check of historical generation sources. See
[Library](COMPONENTS/LIBRARY.md#inventory-replacement-and-detail-editing) for API
arguments and [ADR 0063](DECISIONS/0063-inventory-image-replacement.md) for the
identity and protection contract.

## Persistence map

| Store | Owner and authoritative definition | Lifecycle / compatibility |
| --- | --- | --- |
| `universe.json` | [UniverseService](../zet/services/universe_service.py): descriptor with universe ID, name, canonical art style, optional sparse `llm_role_models`, layout version | New universes use layout version 1. Missing role maps inherit Config defaults; saves keep only nonempty registered role choices. Legacy Moonsea resolves to the container root only when legacy root-level authoring folders are present. Selection is project-local `Config/universe-selection.json`, not image data; writes are atomic and malformed selection records fall back to the first discovered universe. Successful descriptor discovery is cached for two seconds, with explicit refresh for the universe list. |
| `catalog.sqlite3` and `images/` | [EntityLibraryRepository](../zet/repositories/entity_library_repository.py), [EntityLibraryService](../zet/services/entity_library_service.py) | Authoritative entity image catalog and ID-addressed blobs. Schema version 5 via `PRAGMA user_version`; initialization rejects newer versions and backs up an older existing database before migration. `catalog_publication_receipts` records committed local publication operation IDs and asset IDs. `assets.preferred_reference_key` selects the displayed active logical reference; empty means use the direct asset tag, and older active keys remain aliases. |
| `ImageCatalog/ImageCatalog.json`, `Records/`, `ReferenceSets/`, `Organization.json` | [ImageCatalogRepository](../zet/repositories/image_catalog_repository.py) | Distinct record-oriented catalog: manifest schema 3, record version 1, organization version 1. A v3 manifest must be complete and its declared layout present. Old/incomplete catalogs require explicit migration; `load` does not silently convert them. |
| `Characters/<character>/<phase>/Character.md`, costume Markdown, expression/appearance definitions | [PathService](../zet/services/path_service.py), [CharacterSourceService](../zet/services/character_source_service.py), [CostumeService](../zet/services/costume_service.py), models under [zet/models](../zet/models/) | Authoring sources. Shared templates/instructions are in repository `Shared_Library/`; generated prompt artifacts are not canonical source replacements. |
| `_state/CostumeWizard/<session>/session.json` | [CostumeWizardService](../zet/services/costume_wizard_service.py) | Private costume interviews, revisions, test renders, and one saved vision `model`. Missing legacy models resolve to the current wizard default in memory and persist on the next explicit mutation. Model changes preserve the text revision and existing evidence; acceptance does not transfer this model to Costume-Dressing. |
| `_state/CharacterWizard/<session>/` | [CharacterWizardService](../zet/services/character_wizard_service.py) | Private interview state, ordered reference copies, template and style snapshots, and draft revisions. Version 2 stores one model, section drafts and proposals, durable attempts, and the preview revision. Saved legacy sessions retain their original format. Acceptance publishes the canonical phase or saves against the captured master revision. Abandonment marks an unfinished session `ABANDONED`, fences late results, and retains interview records and published files. |
| Character-phase `Assets.json`, `Pipelines.json` and identity/turnaround records | [Asset](../zet/models/asset.py), [PipelineDefinition](../zet/models/pipeline.py), [repositories](../zet/repositories/) | Retained traditional pipeline data; numeric asset IDs are scoped by character and phase. Optimistic `revision` guards saves. Local character generation does not use these as its run state. |
| `PipelineCandidates/Character-Pipeline/` | [LocalBodyReferenceService](../zet/services/local_body_reference_service.py), [LocalHeadImageService](../zet/services/local_head_image_service.py), [LocalCharacterAssetPipelineService](../zet/services/local_character_asset_pipeline_service.py) | Durable batch `spec.json`, run state, source snapshots, candidate images, human decisions, rankings, and selections. Final ranking uses `final_rankings`, `final_evaluations`, and `final_ranking_history`; absent fields mean empty state. Multi-candidate advice records matching locked-Draft comparison provenance and hash. Review records use `review_version: 3`; `library_path_format_version` remains an independent path contract. Read serializers/mutation helpers in [local_image_pipeline_policy.py](../zet/services/local_image_pipeline_policy.py) before changing state. |
| `_state/LocalAssets/<character>/<phase>/local_assets.json` | [LocalAssetStoreService](../zet/services/local_asset_store_service.py) | Schema version 1 workspace with keyed assets. Separates selected candidate, published lock, upstream dependencies, entity asset ID, and logical reference. A usable lock requires its permanent file; batch history and byte verification are not required. `publications/*.json` journals previous/next workspace state across a catalog commit; [LocalAssetPublicationRecoveryService](../zet/services/local_asset_publication_recovery_service.py) finishes or rolls back interrupted operations using the catalog receipt. |
| `_state/ImagePromptJobs/<job-id>.json` | [ImagePromptGenerationService](../zet/services/image_prompt_generation_service.py) | Durable image prompt/identity draft and status, including owning `universe_id`. Records are loaded on demand; drafts are retained. Legacy records without an owner are interpreted in the universe store that contains them. |
| `Stories/<story>/` | Preserved legacy source files; [retirement archive](../Archive/scene-builder/README.md) | Original V4 JSON, Markdown, images and optional 3D layouts remain unchanged; no active authoring or normalization. |
| Legacy story pipeline artifacts | Preserved files and [offline source archive](../Archive/scene-builder/README.md) | Historical compiler/review/queue records; retired execution paths do not stage or publish new work. |
| `NarrativeStories/<story-id>/<scene-id>/<target-id>/` | [NarrativeRepository](../zet/repositories/narrative_repository.py), [Narrative models](../zet/models/narrative.py) | `story.json`, `scene.json`, `target.json` plus images/snapshots. Independent of Scene Builder. Target reads fill absent model defaults; no global schema version is declared in these models. |
| `NarrativeStories/<story-id>/story.json` continuity | [NarrativeContinuityService](../zet/services/narrative_continuity_service.py) | Optional story-local version-1 continuity with stable participants, explicit scene-element bindings/viewpoints, anchored fact rows, review digests and a monotonic story revision. Legacy stories read as empty continuity and are not rewritten. |
| `NarrativeStudies/<study-id>/study.json` | [NarrativeStudyRepository](../zet/repositories/narrative_study_repository.py), [NarrativeStudyService](../zet/services/narrative_study_service.py) | Version-1 universe-owned manual studies with stable ID, revision, established prose, notes/questions and explicit source links. Narrative elements may bind by study ID; study prose is not copied into scenes. |
| `_state/NarrativeStoryboards/<sha256>/` | [NarrativeStoryboardImportService](../zet/services/narrative_storyboard_import_service.py) | Exact source JSON and receipt for universe-local file identity, destination story, and import status. Identical bytes map to one story; edited bytes create a distinct import. |

Scene JSON may store optional `interview_model` and `prompt_model` overrides.
Targets retain their own optional overrides. Empty values inherit by role, and
job provenance records the resolved model. Existing scene JSON needs no rewrite.

Narrative target `board_version: 2` stores one eight-entry `slots` list and one
`selected_id`; each candidate retains its own `render_mode` and frozen render
inputs. Legacy targets require the dry-run/backup conversion command
`python3 -B -m zet.scripts.migrate_narrative_image_board <library-root> [--apply]`.
`prompt_provenance.input_basis` optionally stores a SHA-256 digest of effective
target preparation when a prompt is written or explicitly saved. Target reads
derive `prompt_state` as ready, stale, unknown, or missing without rewriting old
records. Rendering requires a ready prompt; saving or updating a prompt adopts
the current basis. Submitted render candidates and retries retain their frozen
prompt and inputs. See [ADR 0054](DECISIONS/0054-narrative-prompt-freshness.md).
| Zine documents/outputs | [ZineDocument/ZineRecord](../zet/models/zine.py), [ZineService](../zet/services/zine_service.py), `PathService.zines_path` | Source selections and page/spread layout. Use service validation and slot constants rather than inventing another ordering. |
| Machine-local index `<library-hash>.sqlite3` | [LibraryIndexRepository](../zet/repositories/library_index_repository.py) | **Derived**, schema version 1, under `[Storage].Root/Indexes`; Windows config selects `E:/Zet/AppData`. Root rejected inside Git/Dropbox or the authored library. One published snapshot is kept; parsed-source payloads match current sources; completed history is limited to seven days. |
| Producer-local queue state | [AIQueueLifecycleService](../zet/services/ai_queue_lifecycle_service.py), [StoragePathService](../zet/services/storage_path_service.py) | `[Storage].Root/AI_Queue/<queue-hash>/<producer>/`; shared queue transport remains at `BaseAIQueuePath`. Routes, receipts, requests, continuations and model cache are local state, not authored data. See [QUEUES](COMPONENTS/QUEUES.md) and [AI jobs](COMPONENTS/AI_JOBS.md). |
| Machine-local task workflow and migration reports | [runtime_state_service.py](../zet/services/runtime_state_service.py), [LibraryReferenceMigrationService](../zet/services/library_reference_migration_service.py) | Configured relative children `TaskWorkflow` and `LibraryReferenceUpdates`; explicit Runtime/GitHub state overrides retain precedence. Loading configuration creates no directories. |

## Species catalog

Each universe reads the [bundled Species definitions](../Config/Species_Render_Rules.json)
until its first edit. A revision-checked atomic save writes a complete catalog to
the universe's `_state/Species.json`. A definition has an immutable ID, display
name, and required Body Reference guidance. Alternate names, traits to avoid,
and per-view instructions are optional. Renaming a species adds its former
display name as an alternate name. New Character.md files store the stable ID in
the Species field. See [ADR 0054](DECISIONS/0053-universe-species-catalog.md).

## Character template revisions

Production template publication receipts use version 1 in
`Runtime.Root/state/template-publication.json`; per-operation snapshots, patches,
receipts and private checkouts remain under `state/template-publications/<id>/`.
They bind the running root/revision, captured bytes/raw hashes, published Git
content hashes, validation revision and PR/merge identity. These are machine-local
deployment records, not universe/library data. New releases ignore receipts owned
by earlier release roots. [The GitHub workflow](GitHub_Task_Workflow.md#accepted-template-edits-and-update-recovery)
owns recovery actions and retention behavior.

Character batches retain `template_improvement/revisions/<id>.json`, compiled artifacts and `active.json`. [LocalTemplateRevisionService](../zet/services/local_template_revision_service.py) reads historical version-1 image-evidence revisions and creates version-2 text reviews with frozen sources/prompts, independently selectable findings, saved decisions and accepted READY child versions. Sources retain stable `library/` and `project/` identities and master baselines. Acceptance selects a batch overlay; promotion remains an explicit separate master write.

Revision detail responses also expose `editable_source_ids`: the canonical current character template, plus the selected costume template for Costume Dressing (empty for Assembly). This live authorization list is separate from frozen `sources` and persisted proposal `source_ids`; historical project sources remain compilation context and cannot authorize new edits or master writes. New reviews and accepted child versions restrict `source_ids` to allowed governing templates. Existing revision files and frozen overlays need no migration.

Post-render improvement stores `post_render_prompt/<session_id>/session.json`, frozen evidence, compiled previews and private trial images under the batch. [LocalPostRenderPromptService](../zet/services/local_post_render_prompt_service.py) owns the selected view, source baseline, round decisions, two frozen render attempts for that view, cancellation and resumable keep status. `post_render_prompt_sessions` in batch state maps each view to its current session; older session files remain readable. Keep writes a READY `template_improvement` revision and activates it; trials and cancellation never add gallery candidates or catalog records. No schema migration is required. Costume-Dressing now uses the costume-owned version-2 specialization and four trials described under Costume adjustment records below.

New version-2 records also retain additive `from_master` and `review_skipped`
flags. A master restart ignores the active overlay and has no parent; skip creates
an accepted, active READY snapshot without AI analysis. Manual replacements compile
directly to an inactive READY child; explicit activation records its identity in
progression just like correction acceptance. Detail responses include the accepted
identity and whether active frozen text differs from current master sources for
the UI status summary. Historical records need no migration.

New batches have additive version-1 `character_progression` in `state.json`, owned by [LocalCharacterProgressionService](../zet/services/local_character_progression_service.py). It records accepted template identity, requested/required views, opened stage and BACK reference choice. Batch detail projects stage readiness and advisory reference warnings. Per-view recipes and frozen `render_input` preserve actual selected candidate identities, ordered reference bytes and template identity. Legacy batches have no progression record until explicitly enrolled; `review_version` is unchanged.

[LocalCharacterRefinementService](../zet/services/local_character_refinement_service.py) owns `refinements/<session_id>/session.json`, private original/comparison snapshots and iterative outputs. Records bind universe, batch, view, original/adopted selection, comparison report and attempt identities, accepted direction, frozen single-image payload/seeds and resumable work IDs. `refinement_sessions` in batch state remembers each view's current session. Adoption adds a new gallery candidate in the original slot, detaches the prior working candidate and copies the adopted image to its own render directory; original/attempt history and published locks remain intact. No catalog schema migration is required. Operational paths use the existing portable library serializer.


## Entity image relationships

`Entity` is the depicted subject (including costume as an entity type); `Variant` is an entity-specific life stage, form, state, or version. `Asset` here means an actual catalog image with immutable identifier and file metadata. This is distinct from the numeric traditional `zet.models.asset.Asset` workflow record.

[EntityLibraryRepository.initialize](../zet/repositories/entity_library_repository.py) owns the SQL tables: entities/variants and their aliases/relations; assets and entity assignments; reference sets/members; descriptors; facets/tags; logical and legacy references; usages; provenance. Foreign keys are enabled. Descriptors are purpose-specific text, facets are structured attributes, and tags are flexible labels. Some polymorphic ownership (such as descriptor owner IDs) is enforced at the service layer rather than by an SQL foreign key.

Logical references can bind an image or reference set and survive image replacement. Usage records connect consumers and locations to assets/references; services use them to protect archive/delete and merge operations. A usage with a direct asset ID remains bound to that image even if it also carries a historical logical key; a key-only usage follows the key's current binding. Refresh validates both fields independently, reports missing endpoints, and retains the valid endpoint. Read [EntityLibraryService](../zet/services/entity_library_service.py) for ID construction, allowed values, deduplication, and operation-specific validation instead of treating filenames as identity.

Whole-image edits are independent PNG Inventory assets. Their existing catalog
provenance records the `image_edit` origin, `image-edit:<save UUID>` retry key,
source asset and logical selector, source hash and dimensions, version-1 normalized
recipe, and output hash. Narrative element JSON stores only its existing concrete
`asset_id` binding after the user saves the element; there is no editor recipe field,
catalog schema migration, alias transfer, or pipeline lock transfer. See
[ADR 0086](DECISIONS/0086-narrative-reference-image-editor.md).

Active image-bound logical references cannot target archived images. Pipeline
reconciliation deactivates references in the same transaction that archives their
assets. To repair an existing mismatch, use the preview-first
[`repair_archived_reference`](../zet/scripts/repair_archived_reference.py) command
with an explicit universe root, key, and expected asset ID; `--apply` makes a
verified catalog backup before changing only the reference status and timestamp.

The asset editor saves image metadata, organization links, its two asset descriptors,
and preferred reference in one PATCH transaction. The asset detail endpoint queries
the selected image directly; pipeline discovery belongs to inventory search and
reconciliation, not a detail read.

## Identifier and reference conventions

| Identifier | Authority / meaning |
| --- | --- |
| Universe ID | Safe folder identifier validated by `UniverseService._safe_id`, including Windows reserved-name restrictions; exact descriptor lookup |
| Traditional asset | `(character, phase, integer asset_id)`; not a global entity image ID |
| Local source key | `LocalAssetStoreService.key(pipeline, view, qualifier)`; view and costume qualification matter |
| Record image catalog | `img_` plus truncated SHA-256 of `source_key`; reference-set filenames use a hashed ID |
| Scene Builder scene/target | Safe story/scene slugs and scoped target IDs; `main` is the full-scene target, subscenes have their own definitions |
| Narrative record ID | `uuid4().hex`; repository accepts exactly 32 lowercase hexadecimal characters for story/scene/target paths |
| Queue job/attempt | Producer-generated IDs in manifests, not directory position; consumers compare ownership and current attempts |
| Prompt image input | Ordered attachment binding with roles and render mode from [chatgpt_prompt_contract.py](../zet/services/chatgpt_prompt_contract.py); order is semantically significant |

Library-owned typed JSON paths use portable format version 1: forward-slash paths relative to the owning universe, such as `PipelineCandidates/Character-Pipeline/...` or `images/<asset-id>`. [LibraryReferenceService](../zet/services/library_reference_service.py) owns the explicit path-field selectors and storage-boundary codec; [PathService](../zet/services/path_service.py) resolves these against the configured, universe-bound root with containment checks. Runtime reads return resolved filesystem paths while stored records retain portable paths. Document-relative and job-relative names, logical keys, IDs, repository templates, and explicitly external paths keep their existing owners. Legacy absolute paths remain readable; relocation is performed only by the offline updater with explicitly supplied old roots. Unsupported path-format versions fail closed. See [the portable-path ADR](DECISIONS/0011-portable-library-references.md) and [development command](DEVELOPMENT.md#existing-library-path-update).

The path codec memoizes identical typed strings only within one encode/decode
walk. Each subsequent document read resolves them again against its bound
universe; no cross-request filesystem or containment result is retained.

## Configuration and templates

Universe descriptors have an optional boolean `nsfw`, defaulting to false for
older descriptors and unchecked new universes. `UniverseService` validates and
persists it without replacing unrelated fields, and binds it as
`Config.universe_nsfw`. The browser stores Show NSFW separately in
`zet:show-nsfw`, initially false. It does not alter the stored universe flag or
background discovery. Selection still uses the existing selection record;
visibility fallback uses discovery order and preserves the selected universe if
every universe is hidden. See [ADR 0064](DECISIONS/0064-nsfw-universe-defaults.md)
for the model-default and visibility boundaries.

[config.toml](../config.toml) is loaded into frozen [Config](../zet/services/config_service.py). Platform-specific `BaseFoldersByPlatform` overlays base folders; environment/user expansion and relative subfolder resolution belong to `ConfigService`. `Storage.Root` resolves relative to the config file; child settings must remain relative and contained beneath it. Windows production selects `E:/Zet/AppData`. Other platforms and older configs keep their prior machine-local default. [StoragePathService](../zet/services/storage_path_service.py) rejects overlap with the creative library/shared queue and reports an unavailable configured drive instead of falling back. `UniverseService.bind_config` changes library/character/asset/pipeline roots while retaining the shared queue and repository templates.

Key sections to locate are `BaseFolders`, `BaseFoldersByPlatform`, `AIModels`, `LocalRender`, `ComfyUI`, `Render`, `AIHarvest`, `AIPromptAnalysis`, `PromptCondense`, `Zine`, and `Turnaround`, plus `SceneCandidateSources` tables. Consult the loader for defaults/coercion. `render_backend` selects final dispatch; `local_render_backend`/preset/checkpoint selects local generation. They are not interchangeable. Old saved local profile choices normalize to supported defaults; already-staged job validation still enforces current renderer policy.

`[Storage]` owns machine-local `Indexes`, `QueueState`, `MigrationState`, `WorkflowState`, seven-day `CompletedRetentionDays`, and daily `MaintenanceIntervalHours`. `python3 -B -m zet.scripts.manage_storage --config config.toml` is read-only; `--cutover-preview` emits a bounded path/checksum manifest, `--migrate-from <manifest> --confirm-offline` copies verified operational state and leaves sources intact, and `--apply` cleans only verified completed local queue state. Explicit `--rebuild-index --all-universes`, `--verify-indexes`, and offline `--compact-indexes` manage the disposable index. Regenerate the cutover preview after all writers stop. Old-source removal remains a separate approved step; authoritative catalog/library data is outside this operation.

`[ComfyUI.QwenImage21]` in `config.toml` is machine-local renderer tuning read by
the ComfyUI adapter: `reference_resize_enabled`, `reference_max_pixels`,
`reference_total_max_pixels`, `cache_device`, and `cache_dtype`. Valid machine
settings override corresponding Qwen preset defaults. Render-job-local
`Qwen_Reference_Inputs/v1/` and `Qwen_Reference_Preparation.json` store prepared
reference PNGs and reproducibility metadata beside the compiled workflow; they are
artifacts rather than Narrative/library source data. Saved pending workflows and
their submission journal remain authoritative across settings changes. See
[PROMPTS](COMPONENTS/PROMPTS.md).

`[GitHub]` configures the shared repository, CLI timeout, machine-local StatePath, usage reserve and trusted reply authors. `[Runtime]` configures role, deployment Root and persistent StatePath. Issue-worker claims and delivery checkpoints use SQLite outside Git/library. Runtime releases keep their own config.runtime.toml beside code; mutable universe selection, renderer presets and model caches use explicit persistent state paths. [GitHub task workflow](GitHub_Task_Workflow.md) owns these interfaces. Kanban files are not migrated or deleted implicitly.

Prompt task bundles, templates, section metadata, view text, and aliases are repository `Config/` assets. Shared character/costume Markdown uses compiler section markers and view directives; [PROMPTS](COMPONENTS/PROMPTS.md) owns their processing. Machine-local state and generated artifacts are not templates.

## Change checklist

Locate both writers and readers. Preserve required/default fields and unknown stored fields where repository saves merge them. Check schema gates, ID/reference usages, normalization, snapshots, and generated source maps. Use [Testing](Testing.md) for the approved scenarios; dedicated migration tests were retired, so inspect uncovered format transitions in source rather than claiming baseline coverage. Prefer approved migration tooling for persistent format changes; do not hand-edit or rebuild `catalog.sqlite3` as if it were the discovery index.

Narrative scene metadata may include `legacy_image` (independent catalog binding).
Copies record source identity and description under
`source_provenance.copied_from`. Copies have fresh scene/element/target IDs and
destination-owned pinned inputs; they omit legacy output bindings and assembly
targets. The [Narrative copy workflow](COMPONENTS/NARRATIVE.md#copy-a-scene) owns
the copy boundary.

Other scene metadata includes
`source_provenance` and `migration` review/source records. Elements bind either a direct
asset or logical `reference_key`; repository reads fill absent scene/element defaults.
`_state/NarrativeMigration/journal.json` owns migration reservations/completion and
backup location; `_state/NarrativeCandidates/state.json` owns passed choices and import
reservations. These stores are universe-scoped. Historical source snapshots are not
editable generation state. `NARRATIVE` tags bind story/scene/target/candidate IDs;
legacy `SCENE`/`SCENE_RENDER` tags are read-only image compatibility.

New Narrative scenes default `canvas` to `4:3`; legacy scenes missing it still
read as `16:9`. New backdrop and assembly render requests use the current scene
ratio with Draft/Final target pixels. New and imported subscenes save editable
`aspect_ratio` from their destination scene. Persisted target dimensions and
historical snapshots are not migrated; old subscenes without a ratio display the
scene ratio when saved dimensions match its former canvas size, or saved
width:height otherwise. Existing images and frozen retries retain their sizes.

`Render.DraftTargetPixels` and `Render.FinalTargetPixels` default to 1,048,576
and 4,194,304. Config persists both; the shared sizing policy and explicit Image
Generator requests resolve them, with mode-separated workspace boards and output
controls. Explicit-mode character slot requests also retain the resolved sizing
on their candidate and frozen input. AI Proxy filenames for newly prepared
frozen-size requests start with the mode and a unique identifier; existing queued
requests retain their saved filenames. See the completed draft/final plan for validation.

Narrative interview jobs may include a `review` record built by
[interview_review](../zet/services/narrative_interview_service.py): validated whole-field proposals
with server-bound IDs/old values, conflicts/questions and pending/applied/superseded status.
Applied reviews retain chosen actions. Authored fields change only through the explicit
`NarrativeSceneService.apply_interview` operation. No global Narrative schema version or migration
is introduced; old completed drafts remain readable, and incoming legacy replies normalize to
proposals. UI-only field-purpose metadata is not a new authored scene field. Candidate `prompt`
already records submitted render text; freshness indicators derive from it without stored flags.

Narrative targets also store `use_transparent_background` (boolean, default true;
only subscenes use it). Repository defaults cover missing fields on current targets
without changing historical nested job snapshots. New job detail and copied source
inputs retain explicit true/false. Background policy participates in text-result
application fencing; a historical snapshot without the field is distinguishable.
Assembly layers may identify a scene element with `element_id` and retain its
resolved `asset_id` and an assembly-owned source copy. Existing target/candidate
layer identities remain supported. Element layers keep their pinned copy after
the scene element or reference changes.

Assembly layers accept numeric `opacity` from 0 to 1, defaulting to 1 when
absent. It applies to group layers; the base backdrop remains opaque. Current
layer reads supply the default without rewriting historical nested snapshots.
New snapshots and reference manifests retain the effective value.

`assembly_mode` additionally accepts `harmonize_composite`, without changing the
default `finish_composite`. Harmonization snapshots set `has_composite=true`, freeze
one composition reference and source bytes, and omit edit-mask/protected artifacts.
Candidates retain their mode/snapshot and complete dimension-validated output.

Inventory-backed Narrative backdrop `source_snapshot` records carry `asset_id`,
`title`, and the saved Inventory `prompt`, plus the existing target-owned
`image_file`, oriented dimensions, hash, snapshot ID and destination IDs.
They omit source story/scene/target IDs and source authoring inputs. Existing
Narrative-backed snapshots retain those fields. Both use the existing integer
source-pixel crop settings; fit and zoom are editor controls, not new stored
fields or a schema migration. Explicit refresh replaces the pin; saved candidates
retain their prior source snapshot and crop.

## Render slot ownership (2026-10-12)
Character `spec.json` retains initial candidate definitions and initial `slots_by_view`. `state.json` can override slot maps and owns `slot_version=1`, `added_candidates` definitions, mutable `candidates` updates, `detached_candidates`, and persisted supplemental target IDs. New independent slot submissions use `slot_render_ids`, `slot_review_views`, and per-candidate `slot_managed`; older `target_candidate_ids` remain supported for interrupted batch-runner work. Shared merging excludes detached identities from execution/review and active counts. Slots refer to stable candidate IDs, independently of ranking. Existing >8-candidate views remain legacy galleries; compatibility never truncates them. Per-candidate `render_input` freezes prompt text, ordered copied reference paths/hashes and preset for new render attempts.

New mode-scoped local character locks copy the selected candidate's prompt into the local asset record; Final pipeline Inventory publication saves that prompt in the catalog. Existing locks without a recorded prompt remain usable. Narrative candidates may carry additive `source_change_fyi: true` after a saved prompt change; the marker is advisory and persistent.

Image Generation jobs remain under universe `_state/ImageGeneration/<request_id>/job.json`. New jobs use `image_slots_version=1`, child-index image arrays, per-child status/error/seed, and persisted `render_payload` for replay. Historical completion-order jobs retain their original result indices. Version 2 asset records in `_state/ImageGeneration/assets/<asset_id>.json` own the display name, revision, eight mixed-quality assignments, one selection, editable generation inputs including ordered reference bytes, and reconstruction and refinement state. The version 1 `workspace.json` is the migration source. Recovery preserves child indices and splits boards when necessary to retain capacity or both selections. Board deletion removes bindings and retains independent Inventory records. See [ADR 0007](DECISIONS/0007-stable-render-slots.md).

An asset may have an `upscales` map keyed by zero-based slot. An entry holds
the pending Final request ID or the last failure message. The Draft assignment
remains in the slot until the Final passes output validation. The Final job
records `upscale_source` and stores the captured Draft in its ordered inputs.

Character staging adds optional `render_payload.render_config` (`preset`,
`checkpoint`, `disable_prompt_globals`, `append_reference_labels`) and optional
reference `metadata` for ordered role/index/view bindings. Persisted `submission`
also saves the resolved globals policy; old submissions default to disabling
globals as before. Browser input state retains render configuration/reference
metadata alongside its existing IndexedDB image bytes. Staging atomically clears
board assignments and selection after input validation; job/image history remains.
These additive fields require no board or job format migration.

## Style and reconstruction records (2026-10-14)

Universe style remains the multiline `canonical_art_style` in `universe.json`. Narrative scenes add boolean `use_universe_style`; new=true, absent legacy=false. Effective style/source and the universe snapshot travel in target context and frozen job provenance. Existing saved prompts and historical jobs are not migrated.

`_state/ImageReconstruction/<32-hex-id>/job.json` version 1 owns analysis status, model, source asset identity/hash, task-relative source filename, destination style snapshot, optional notes, extracted content/uncertainties and final prompt. Its immutable source bytes live beside the record. Style source location is informational provenance, not a path used to rediscover creative data. Interrupted analysis fails explicitly; successful handoff uses the same ID for the persisted Image Generation render job.

Existing eight-slot workspace reservations are saved before analysis. Submission verifies reservation ownership; clearing/replacing reserved slots prevents a late analysis result from dispatching. Render payload/job records optionally retain `reconstruction` metadata. Retries retain frozen inputs; edited regeneration retains lineage plus its actual new prompt. Library imports retain model, source hash, style/content, effective render prompt and per-result seed; reconstruction does not populate source-replacement bindings.

### Shared reconstruction targets and reports (2026-10-15)

New ImageReconstruction records use version 2. Ordered source snapshots live at task-relative `sources/<index>.<ext>` names. `target` separates source observations, preserve/change instructions with stable decision IDs, effective description/identity, proposed completions/questions, task context and frozen style; `target_hash` fingerprints it. Editing an approved description/identity/proposal creates a distinct task with `parent_task_id`; changing preserve/change intent causes fresh analysis. Existing v1 records remain readable without migration or replay.

`reports/<id>/report.json` binds target/source/candidate hashes, candidate identity, context, model and instruction version; its candidate/front snapshots are report-relative. Findings carry category, evidence, expected/observed appearance, visibility, severity and optional correction. Successful intentional changes and hidden details cannot be selected for correction. Separate `corrections.json` maps repeated correction requests to durable attempts; correction tasks reserve fresh Image Generation slots. Interrupted analysis/comparison explicitly fails; persisted render jobs reconcile handoff.

New wizard sessions use version 2 with `style_mode`, preserve/change inputs, analysis model and reconstruction task/hash links. The public target brief is derived from the shared task. Missing fields preserve legacy source-style behavior. Candidates retain frozen payload/request IDs, target/view/front bindings, byte hash, seed, comparison and correction/retry ancestry. Payload image data is omitted from public session responses. Publication retains the actual candidate's reconstruction metadata. No catalog table change is required.

Custom Image Generation feedback is appended to the next target's ordered changes and change text, with a new target hash; its submitted metadata identifies that effective target. Wizard comparison context includes the applicable refinement chain. A rendered `REVIEW_FAILED` wizard candidate can still be selected, refined with custom feedback, or published as an operator-selected view. Review state is not an artistic approval requirement.

### Legacy Minor Character boards (2026-10-15)

See [Minor Character collection records](#minor-character-collection-records) for the active format.

New records retain `_state/QuickCharacterWizard/<id>/session.json` and base session version 2, adding `workflow_version: 1`. Retired records without this marker are excluded/rejected, not migrated. Names remain trimmed, case-insensitive and universe-local. Stable reference IDs preserve entry order; primary identity and comparison designation are independent.

`boards` maps STYLE and supported view IDs to one current four-slot board each. A board holds alignment/true_up mode, monotonic revision, template candidate, selected/prior-selection IDs, edit state and one private undo snapshot. `selected[STYLE]` enables independent view alignment. Working selections require slot membership; `locked[view]` references immutable Inventory assets for official views; `locked[STYLE]` records the private candidate ID, source session ID and lock timestamp without an asset/set ID. Unlock removes that stage’s workspace record without deleting Inventory assets or clearing the selected candidate. Clear/Regen clears a replaced working selection, never its lock. List thumbnails use locked front.

The ordered public `views` list is `STYLE`, `FRONT`, `FRONT_LEFT_3_4`, `FRONT_RIGHT_3_4`, `LEFT_PROFILE`, `RIGHT_PROFILE`. Missing boards are supplied on read and persisted with the next write; existing board contents are retained. Saved `side` fields remain compatible but do not choose the available views. Session version 2 and workflow version 1 are unchanged; no bulk migration is required.

Restart view resets only that board and starts a fresh alignment candidate from the selected STYLE image. Restart STYLE resets all boards, increments each board revision, clears working selections and analysis-derived inputs, and re-analyzes retained references. Old candidate bytes may remain privately for reproducibility, but board membership revokes access and late results cannot restore it. Published `locked[view]` records are not changed by restart. The public board prompt continues to come from its current template candidate.

Candidates freeze inputs, accepted direction, selected correction text, kind, stage, anchor, source and submitted payload. Carrying changes neither prompt nor kind. Only generated view true_ups publish. Additional renders replay the template with fresh seeds. Public candidates and image reads expose current slots only; private source/request files may remain for reproducibility and dependent work, without recoverable image history.

Undo restores one previous recipe/edit state and frozen findings, empties all slots, clears working selection and consumes its snapshot. A private restored-source binding permits different corrections without exposing that source as a working image. Public boards expose prompt, findings, edit state and action availability, omitting undo internals and payloads. Expected revisions reject stale mutations; late results cannot restore discarded membership. Review is advisory.

Publication retains immutable candidate IDs/origin keys and per-view reference-set replacement. Catalog tables are unchanged. Workspace deletion uses deleted_at/ABANDONED and preserves published assets. See [ADR 0015](DECISIONS/0015-minor-character-alignment.md).

## Shared AI lifecycle records (2026-10-16)
The existing machine-local queue/producer root now contains compact `Jobs/` request
records, registered `Workflows/` continuations, and `StructuredResults/`, alongside
Inbox/Receipts/Routes. They are producer-local lifecycle state, not library assets or
the derived library index. Native request payload version 1 extends the unchanged
File Proxy protocol-v1 envelope. [Shared AI jobs](COMPONENTS/AI_JOBS.md) owns interfaces.

`DeletedJobs/<sha256(job_id)>.json` version 1 is a producer-local deletion fence:
job/producer/universe identity, deletion timestamp, cleanup-complete flag and an
optional cleanup error. It precedes payload deletion; incomplete cleanup is visible
and retryable. Completed deletions are excluded from activity/history and cannot be
republished or collected under the same identity. This marker and shared locks
survive cleanup; authored workflow/library records are not deletion targets.

Collection diagnostics add `failure_stage`, `exception_type`, `affected_path` and
`failed_at` to local job records. Receipts retain `execution_status` separately
from `answer_status`; image application can include `applied_artifact` with its
checksum, image flag and diagnostic destination path. Destination authorization
still comes from the owning workflow, never that diagnostic path. Older receipts
remain readable. Local character batch review uses current-file availability;
missing/outdated candidate hashes are refreshed on explicit Re-evaluate rather
than rejecting an existing image. Existing-image review does not require historical receipts or matching bytes;
current candidate/attempt ownership still fences new work. See [ADR 0021](DECISIONS/0021-file-based-local-image-availability.md).

New I/O collection failures also retain `collection_failures` and
`collection_retry_at` for delayed collection-only retry. Historical failures
without a scheduled retry stay unchanged until explicitly handled.

`Followups/` stores immutable publication timestamp reservations keyed by parent
render, analysis kind, frozen inputs and evaluation. Reconstruction's
`preparation.json` fingerprints its owner and inputs. Wizard sessions may retain
`draft_workflow_id` and `analysis_continuation` checkpoints, and candidates retain
`render_harvest` evidence. Wire versions and catalog schemas are unchanged.

## Recovery metadata (2026-10-17)
Version-1 fixed-local recovery records add root identities, compact request activity, registered continuation arguments and logical-to-current attempt reservations. Existing library and protocol-v1 envelope formats remain readable. New request records optionally retain the original envelope for interrupted staging publication. Recovery status fields are additive; fresh execution uses a new transport ID, with verified producer-local logical results. Details and storage ownership: [storage recovery](COMPONENTS/STORAGE_RECOVERY.md).

## Streamlined image integrity metadata (2026-10-17)

Catalog schema 3 and existing checksum/receipt fields remain compatible. Checksums
record Zet-managed writes, not file-system anti-tampering proof. New reconstruction
sources and wizard references may carry `managed_checksum` separately from the digest
of captured bytes; legacy snapshots fall back to their saved checksum metadata.
Preparation markers use `identity_version: 2` with request/source metadata identity.

Local Inbox `.zet-admitted.json` records one-time successful transfer verification;
it is local collection state, never trusted from a shared answer. Per-consumer
ImageUsages pending markers live under the existing machine-local recovery journal,
scoped by library configuration, with a bounded lock pool. `asset_usages` retains its
schema and direct-ID/key-only semantics; no bulk catalog migration is required.
Archive confirmations carry `confirm_ids` and per-image `expected_versions` derived
from catalog metadata, checked under the catalog transaction.

## Identity Key source modes

Identity Key records include `source_render_mode` (`draft` or `final`) alongside
the actual `source_local_key`, including current `inventory:<asset-id>` source
identity. Older records derive the mode from the stored key on load. Source
picker categories resolve eligible current locks; rectangle saves carry the
displayed stable source key, SHA-256 and dimensions. Reopening uses the saved
record's source path/identity rather than resolving the current category again.

Rectangle records add `crop_mode: "rectangle"` and `source_image_size: [width,
height]`; `crop_box` stores integer original-pixel `[left, top, right, bottom]`
with exclusive right/bottom. `crop_percent` remains compatibility metadata and
does not control rectangle geometry. Missing `crop_mode` defaults to `percent`;
old records need no rewrite. Legacy analysis maps scaled boxes back to original
pixels when needed. New crop revisions retain their own PNG and analysis files.
Updates check the saved `updated_at` and displayed source identity before writing.

New saves also capture the source Inventory asset ID when available. Historical
`IdentityKeys.json` pending crop revisions remain receipt-selected as described
in [ADR 0048](DECISIONS/0048-identity-key-publication.md). The API derives
`inventory_asset_id` from the approved catalog publication. New edits require
unlocking; Save/Update does not publish. Relock uses the same stable Inventory
item/reference and records crop mode, dimensions and geometry in provenance.
See [ADR 0081](DECISIONS/0081-identity-key-rectangle-editor.md).

## Simplified Assembly preparation (2026-10-20)

Fresh local Assembly frozen inputs add `assembly_input_version: 1`; view prompt directories carry `Assembly_Input_Version.json` with `version: 1`. Missing/older markers trigger compilation before Generate/Regenerate or Image Generator staging. Historical frozen inputs remain valid for Retry. Existing anchor/recipe/revision fields remain readable but do not add inputs to new Assembly rendering. Multi-candidate non-front Assembly rankings require `comparison_references`, containing the selected FRONT candidate ID, view, portable path and SHA-256 actually supplied to Luna. FRONT rankings and the deterministic single-survivor shortcut retain an empty comparison list. These references are advisory evidence and create no publication dependency; existing document/schema versions remain unchanged.

Assembly retains the existing `character_progression` record shape: Run front sets `stage: 0` and targets FRONT; after a valid selected FRONT, Run remaining sets `stage: 4` and targets remaining requested views with missing batch images. A legacy opened stage never bypasses the current selected-FRONT prerequisite. `use_front_anchor` remains false for Assembly because FRONT is ranking evidence, not a render input. Explicit single-view work stays bounded; whole-batch reruns return to FRONT. FRONT changes supersede outstanding non-front evaluations and mark existing advice stale without clearing downstream choices. Complete multi-candidate rankings lacking matching FRONT comparison provenance project as stale. Other pipelines retain their stage semantics and existing schema versions are unchanged.

## LLM role settings and frozen provenance (2026-10-22)

Optional `[LLMRoles.Models]` entries override registry model defaults by role key, below explicit task/session choices; empty values inherit. New text manifests carry `llm_role`, `llm_context` and frozen `llm_guidance`; the native request stores the same provenance and effective system instructions. Applicable envelopes inventory `llm_instructions.md`. Existing version-1 requests/records remain readable without those additive fields. New character/reconstruction records use optional `model_explicit` to distinguish saved operator selections; absent means retain the historical saved model. Reconstruction records may identify the character-description fragment role. See [LLM roles](COMPONENTS/LLM_ROLES.md) and the authoritative services for field ownership.

The shared instruction composer records guidance version 2 for newly prepared
requests, including ordered repository package/module IDs, resource versions,
manifest/module hashes, schema and effective system/message hashes. File jobs
retain this data in their existing ask/native request records. HTTP General Chat
stores the prepared attempt under `_state/GeneralChat/attempts`; it refers to
existing attachment IDs and hashes instead of duplicating image payloads. Neither
path rewrites already frozen version-1 requests.

## Costume adjustment records (2026-10-26)

Per-view `render_settings` in batch state stores mode, chosen costume-reference view and a revision counter. Missing settings derive from existing reference recipes/predecessor defaults. Prepared render inputs capture these settings, ordered image hashes and a render profile; retries retain their captured ask.

`<costume-workspace>/adjustment_criteria.json` is version 1, with a per-view revision and stable criterion IDs/text/status. It is outside batch directories, shared across modes and batches, moved with the existing costume workspace on rename, and archived with it on costume deletion. Checklist writes are locked and reject stale revisions.

Costume post-render sessions retain the existing `<batch>/post_render_prompt/<session-id>/session.json` location but use version 2 and `kind=costume`. `LocalCostumePostRenderService` owns the editable costume source identity, frozen master/active-version baseline, mode/reference contract, criteria snapshot, four session seeds, render profile, suggestion scopes, cumulative source changes, round history, private trials and advisory assessments. Each mutation advances a session revision; trial approval binds the current revision and diff digest. Criteria persist independently of session cancellation or template save. No catalog schema migration is required.

New costume findings add `source_line_id`, `source_line` and `section`, binding a section/line/digest address and exact original text to the session's current source. Model responses contain replacement prose only; saved findings also retain the original spatial annotation for application. Earlier findings without IDs retain unique-text application. One bounded repair's runtime is optionally nested under `analysis.runtime.repair`; unresolved omissions are described in the review summary. These additive fields do not change the session version or human approval fences; see [ADR 0035](DECISIONS/0035-costume-suggestion-source-binding.md).

Historical `prompt_generator` files are retained without conversion or write-on-read migration. The original Pilot pages and execution services are retired. Existing candidates/locks with `prompt_generator` metadata retain their prompt, ordered-reference and source-view provenance through the existing catalog publication compatibility readers. Historical costume Character.md post-render records cannot be resumed as costume-source reviews.

## Scene-text overlays (2026-10-29)

Universe descriptors optionally store `scene_text_style`; Narrative stories store partial `scene_text_style_override`. Style pixel dimensions scale by square root of actual image pixel count relative to packaged `zet/assets/scene_text_test.png` (896x1184). This changes future render sizing without rewriting saved style data or existing confirmed PNGs. Assembly targets store ordered `scene_text` entries (stable ID, restricted text, tail choice and normalized raw placement) and `scene_text_revision`. Candidates store independent `scene_text_placements` and an optional `scene_text_final` frozen snapshot with a target-relative PNG under `lettering/<candidate-id>/`. Assembly snapshots retain `scene_text_seed`. Defaults preserve older unlettered records without bulk migration. This is separate from image generation and canonical art style. [Narrative](COMPONENTS/NARRATIVE.md#manual-scene-text-2026-10-29) owns the workflow.

Scene-text fonts additionally support installed Comic Sans MS, Calibri, Cambria, Consolas, Segoe UI and Trebuchet MS. The explicit registry in `scene_text_style_service.py` requires all four faces for each family; Cambria regular uses its installed TTC collection. Existing stored family names and lettering records remain compatible. Candidate draft saves optionally include shared entries alongside candidate placements; finished images remain immutable revisions over original artwork.

## Narrative backdrop linking (2026-10-29)

Narrative targets add `backdrop_link_mode` (`reference`, `unmodified`, `regenerate`). `backdrop_adaptation` includes boolean `crop_enabled` and integer source-pixel `crop` x/y/width/height. Repository reads normalize legacy center/zoom rectangles using the saved target aspect ratio and source dimensions. Legacy unchanged maps to unmodified; legacy crop enables cropping; other legacy operations default uncropped. Historical frozen jobs/candidates are not rewritten.


## Environmental universe style (2026-10-30)

Universe descriptors additionally support `environmental_art_style`. Missing/empty universe-style variants resolve to canonical. New character batches freeze variant/text/hash/source in `Universe_Style.json` and expose the snapshot in their specification. Existing saved requests are retained.

## Final assembly backdrop placement

Narrative assembly layers accept `fit: manual` for a backdrop. Its existing `x` and `y` are normalized canvas coordinates and `scale` is width divided by canvas width. Cover and contain retain centered preset behavior. Frozen assembly snapshots retain the layer values used at submission.

Story animation version 2 stores transitions by boundary, independent of scene order. Refresh pins artwork and confirmed lettering as content-derived snapshots and revision-checks the updated document.

### Minor Character collection records

`MinorCharacters/<id>/MinorCharacter.md` holds the name, source Inventory
asset ID, shared prompt sections, view refinement sections, and the optional
`STYLE_ALIGNMENT_CHANGES` section. Templates without that section read as blank.
Only Style Alignment compiles and applies proposals to that section. Zet view tags
condition those fields before authoring. Dashboard template saves compare the
saved byte hash and write the validated Markdown atomically.

Runtime records use workflow version 3 at
`_state/MinorCharacterCollections/<id>/session.json`. Each of six asset IDs
has a prompt, aspect ratio, jobs, and one board with a selection and lock
across qualities. An optional collection-level `intake_job` records the
captured Inventory image, the starting template and image hashes, and the
resulting status and saved fields. The continuation applies to blank shared
fields only when the source and template still match. Frozen
ImageRenderRequests belong to individual candidates. Successful upscales retain
a separate completed request with the exact Final prompt and frozen Draft input.
Records without that request keep their original generation evidence. Boards may
also retain `prompt_provenance` with the effective model that wrote the current
prompt and an `edited` flag. Manual edits preserve that model and set the flag;
existing records need no migration. Official
views own journaled catalog locks. New STYLE locks are private. Previously
published STYLE records are preserved until an explicit unlock or approved
bulk removal retires their binding. Legacy session files stay
in their original storage. See [ADR 0050](DECISIONS/0050-minor-character-asset-collections.md).

## Prompt rewrite state (2026-12-01)

`_state/PromptRewriteJobs/<request-id>/request.json` is a version 1 universe-owned record with frozen context, model, operator instructions, ordered snapshot descriptors/hashes and mutable status/output. Reference bytes live beside it. Shared AI job records own effective instruction provenance. Image Generation version 2 assets optionally store backend-owned `prompt_rewrite` request identity, captured basis and latest atomic application receipt (`before`, `after`, `undone`, and the writing `model`). Editable instructions live in `authoring.rewrite_instructions`. Existing assets need no migration.

## Animation soundtrack version 3

Pinned native FLAC files use `audio/flac` and `.flac`; MP3 and PCM WAV remain
supported. FLAC is recommended for new inputs. All source bytes and their
SHA-256 identities are preserved, with the existing 50 MiB cap and no migration.

Animation `spec.json` retains its revision, image assets and interviews, adding
`audio_assets` keyed by SHA-256. Each audio asset records local file, MIME, display
name and byte size. Version-3 specs optionally include `audio` with `asset_id`,
`offset_ms` (zero only) and `volume` (finite 0..1). Attachment upgrades the spec;
detachment removes `audio`, retaining version 3. Explicit soundtrack mutations
remove obsolete animation-owned audio files and their `audio_assets` entries
after committing the attachment. Failed deletions retain entries for retry;
historical lyric `audio_asset_id` remains provenance, not a retained-blob reference.
Reads never clean up or migrate existing audio. Version 2 is
still accepted, without audio or read-time migration. No source-path dependency
or automatic soundtrack refresh is retained. See Narrative for playback policy.

## Animation video export

Each animation may have one completed `video.mp4`, a versioned
`video-export.json` attempt/status record, and a short-lived publication journal.
Temporary render files are isolated under that animation's
`video-export-work/<attempt-id>/` and removed after the worker settles. Metadata
records the animation revision that produced the stored video. No previous MP4
versions are retained. `StoryAnimationVideoService` owns these files; published
MP4 replacement is atomic, while the MP4 and status JSON remain separate writes.

## Animation lyrics version 4

Version 4 accepts optional `lyrics` alongside version-3 audio. The track contains
`enabled`, `audio_asset_id` (the soundtrack used for timing) and `verses`. Each
verse has `lines` and `end_ms`; a line has stable `id`, plain `text` and
`start_ms`. Draft times may be null. Complete playback requires strictly ordered
nonnegative integer marks and an End verse mark after each final phrase.
`story_animation_lyrics.validate_lyrics` owns limits and validation.

Versions 2/3 remain readable without migration on read. Soundtrack attachment
preserves version 4 and lyric data; detachment retains the track. Scene changes
do not retime marks. A changed soundtrack ID is a persistent dialog FYI until
saving adopts the current track. ResolvedAnimation carries an optional global
track with a default of None for older callers.

## Image Generation Inventory prompt snapshot

New upscale records retain `upscale_source.inventory_prompts` with `prompt`,
`negative_prompt`, and a missing-source `notice`. This additive snapshot preserves
the source descriptions without changing the upscale prompt or render payload.
Older jobs resolve their saved source link on demand. Reviewed Inventory prompts
remain separate from render evidence. See [Library](COMPONENTS/LIBRARY.md#image-generation-prompt-staging).

## Animation timing version 5

Version 5 permits `timing: {mode: "duration"}` or `timing: {mode: "transition_sync", end_ms: <positive integer>}`. Internal transitions may carry either `lyric_line_id`, referencing a lyric row's start mark, or `lyric_end_line_id`, referencing the end mark of the verse whose final row has that ID. The two anchor fields are mutually exclusive. Unmarked or missing anchors produce repair diagnostics. Opening/closing transitions cannot carry anchors. Versions 2-4 keep their duration semantics without rewriting on read. Lyric saves preserve higher versions.

Shot durations and tracks retain a usable duration baseline. Valid sync saves materialize the resolved timing into this baseline. Invalid sync drafts preserve usable durations, lengthening them only if structural/transition edits require it for duration recovery. Reads return computed `timing_errors` and canonical `duration_ms`; errors are not persisted as user instructions. Missing, reused, unmarked, out-of-order and infeasible anchors prevent compilation while remaining editable. Mode conversion uses the revision-fenced `POST .../animations/{id}/timing-mode` action with revision, spec and mode.

## Pending animation MP4 exports

`_state/DowntimeVideo/exports.json` is universe-owned version-1 scheduling metadata.
The focused repository validates the universe and atomically saves enrollments
keyed by story/animation coordinates. Each carries a stable enrollment/request
identity, replacement consent token, display label and optional blocking error.
It stores no creative input snapshot: admission resolves the latest saved revision
and freezes inputs through the ordinary video service. Admission consumes the
pending row; a retained row after a crash reconciles against the attempt request
identity. Existing animation specs and completed MP4 storage are unchanged.

## Optional outerwear containers (issue #147)

Dressing identity now includes optional `outerwear`, a phase-local costume slug.
Version 2 writes it explicitly. Version 1 records and journal scopes normalize to
empty outerwear. Base-only paths are unchanged; combinations live beneath
`<base-costume>/outerwear/<outerwear>/container.json`. Other pipelines cannot have
outerwear. The pure identity/path/enumeration owner is
`zet/services/character_container_identity.py`. Existing Inventory source IDs and
base-only category keys remain valid. Layered categories explicitly include both
slugs; display labels are not parsed back into identity.

Costume Type metadata accepts `costume` or `outerwear`; omission means `costume`.
`COSTUME_OUTERWEAR` is optional for ordinary masters and required, non-placeholder
content for outerwear. Existing masters require no bulk migration. Wizard sessions
retain type and a temporary test-base choice, while accepted templates contain no
base pairing. See [ADR 0077](DECISIONS/0077-layered-outerwear.md).
`COSTUME_OUTERWEAR_FITMENT` is an optional marked section. Old Costume and Outerwear
masters remain readable; authored content is valid only on Outerwear masters.

## Fitting Room test fits (issue #225)

Named test fits live under `_state/FittingRooms/<universe>/<character>/<phase>/<costume>/<outerwear-or-_>/fits/<fit_id>/`.
Each `fit.json` owns the name, lifecycle status, run attempt and verified costume scope;
`template.md` is a private copy, and `container.json` uses the existing Character Asset
Container schema with `fitting_room_id` in its private scope. Its
`sources.dressing_settings` stores effective per-view modes and reference views.
Attempts retain the launch-time template snapshot, effective recipe and planned view
sequence. New `promotion_history` entries in each fit record store the fit name, promotion time, and template modification time. Fit detail derives freshness from the current private template. Existing fits receive no reconstructed history. The shared Dressing compiler overlays
that text at the canonical costume or outerwear source identity, while completed
candidates keep their original prompts and captured inputs. Listing a Fitting Room
does not create or change the production board. Promotion writes the selected private
template to its governing master; optional clear is limited to the source combination
and uses existing Inventory unlock semantics. See [ADR 0089](DECISIONS/0089-fitting-room-test-fits.md).
A fit's versioned `references.json` stores an ordered set of up to three design
references with a set revision, generated IDs, captions and byte digests. The
`references/` directory owns the copied images. Missing manifests mean an empty
set. The template proposal owns its frozen copy and ordered captions beneath
`template-proposals/<proposal_id>/`. Reference revisions fence concurrent edits.
Proposal and fit evidence follow the existing fit removal or archive lifecycle.
Dressing candidate inputs continue to follow the saved render recipe.

Costume removal archives matching room subtrees under the deleted archive's
`FittingRooms` directory. Base removal includes its layered rooms, and outerwear
removal includes rooms using that layer across bases in the same phase. Closet
copies retain the canonical template only.

## Head-turn Poses (issue #335)

Each outfit's `poses.json` is stored under `_state/CostumePoses/<character>/<phase>/<costume>/<outerwear-or-_>/` and carries schema version 1, universe/outfit scope and a revision. Its pair map is keyed by body and head view. Each pair retains the current four-slot run, captured source identities, compiled prompt and request evidence, guidance scope revisions, one selected pose and optional locked Inventory asset identity. A completed replacement removes the displaced candidate records and their `renders/<candidate-id>` trees after the new slot set commits. A successful individual delete uses the same cleanup path. `cleanup_pending` records committed deletions that recovery must finish. Published Inventory copies remain available by their stable asset IDs. Candidate inputs and renders live under sibling `runs/` and `renders/` directories. Render attempts are owned by the shared AI job records; review state is local to the pair and selection revisions fence automatic winner application. Lock and Unlock stage the desired local record beside `poses.json` in its `.inventory-journal` and complete recovery against the catalog publication receipt. Unlocked pose images are retained as archived Inventory assets so existing Narrative asset IDs continue to resolve while new approved-pick queries omit them. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#head-turn-poses-issue-335).

Pose prompt guidance is independently stored as revisioned text under
`_state/CostumePoseTemplates/<scope>/.../rules.json`. The universal default,
canonical character type, character, phase, exact outfit and body/head pair text
compose in increasing specificity with the code-owned prompt template. Type
guidance is keyed by the canonical ID from the universe Species catalog.
View-tagged lines use the shared body/head view conditioning rules. A
`## Feature: key` block is replaced by the same case-insensitive key from the
most specific applicable scope. Candidate prompts, the code-owned master
version, and guidance scope revisions are immutable production evidence.
Reviewed guidance proposals are stored under `_state/CostumePoseTemplates/proposals/`.
Candidate-backed proposals retain copies and hashes of the finished pose and its
ordered captured inputs. Their source prompt, compiled before/after previews,
suggested scope text, upstream findings and original scope revision remain with the
proposal. Acceptance uses the normal optimistic revision check.

Base-costume and outerwear renames move the matching Pose workspace tree with
saved Dressing containers, rewrite outfit scopes and captured managed paths, and
reject active renders, reviews, or pending publications. Rename preflight checks
Pose state without moving it. Costume removal archives its Pose tree with the
costume's other workflow state.

Selective library backup includes authored Pose rule records, completed selected and locked Pose images and
the ordered frozen request references they depend on. Restore keeps only those
finished candidates, projects their fields to the current Pose record contract,
and clears run and review state. The Pose source-change notice is derived from
saved source identities and current Costume Dressing and Head Image Edit locks,
so it is recalculated when the restored workspace is opened.
## Narrative study assistance

Universe `NarrativeStudies/<id>/study.json` remains version 1. Optional versioned `assistance` state records the current session and review lifecycle; records without it remain valid manual studies. Immutable provider request/result artifacts and replaced session archives are stored beneath the study's assistance directory. Established prose remains governed by the existing study field and total limits. Apply atomically updates selected established values, the study revision when content changes, proposal dispositions and the operation receipt. Session revision is independent from study revision. See [Narrative](COMPONENTS/NARRATIVE.md#study-assistance-issue-181).

## Pose replacement (issue #339)

Schema version 1 and existing pair keys remain current. A body-view run replaces four working slots, clears the working selection and increments selection fencing, while retaining older candidate evidence. Approved lock removal stages the new pair record through the existing Inventory journal. Concrete archived asset IDs remain available to saved bindings. Recent Renders keys completed attempts by Pose workspace, pair, candidate and attempt.

The ordered `slots` list defines the current one-based physical position. Browser projections derive position from membership in this list. Candidate slot metadata remains the queue-owner position captured at submission, so legacy attempts continue to reconcile against their original owner. A pair-board four-candidate run requires all four current positions to be empty. Grouped outfit replacement retains its own admission and approval behavior.
