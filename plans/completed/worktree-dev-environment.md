# Worktree dev environment

Status: complete for implementation and pre-use static acceptance.

Follow-up: the [isolation review](dev-environment-isolation-review.md) replaces
recurring copied-job holds with one-time cancellation before first launch and
records operational validation. This document preserves the original work's
implementation history; use [the current guide](../../Docs/DEV_ENVIRONMENT.md)
for commands and behavior.
Related specification: Joe's request and decisions in this chat, 2026-12-06.

## Goal and agreed scope

Let Codex reproduce live or test jobs using Zet code from a selected worktree,
with creative data under **E:\Zet\Zet_Library_Dev**. Copy the files, catalog
records, and assets needed for the reproduction, then let agents exercise normal
Zet workflows and AI_Proxy processing without requesting permission for each run.

- Prefer a focused copy of the selected job and its dependencies. A full owning
  universe copy is allowed when needed, but it must still exclude files that
  serve no purpose for the reproduction. Large universe copies are expensive.
- Preserve copied pending jobs and their inputs for inspection. They remain held
  until the agent chooses to execute them. Once chosen, ordinary downstream
  processing, collection, retries, and rendering may proceed.
- Dev is an agent-owned junkyard. Agents may stage, edit, replace, or delete dev
  content, including selected and locked copies. No retention or cleanup after
  use is required. Keep copies independent of source bytes.
- Give future coding chats and issue workers these standing permissions through
  AGENTS.md, the saved worker prompt, and the relevant workflow documentation.
- Preserve live/test sources. Copy permission does not authorize source edits,
  source deletion, production deployment, or changing the running production Zet.
- Existing AI_Proxy operation is authorized for dev jobs without added model,
  render, or per-run approval limits. Changes to the AI_Proxy repository or shared
  service setup require a separate discussion when a concrete need arises.
- Keep the approved fast suite and its fixture isolation. Do not add permanent
  tests, scenarios, dependencies, or delegation without their existing approval.

## Current behavior and implementation owners

| Concern | Verified owner and implication |
| --- | --- |
| Universe discovery and binding | [UniverseService](../../zet/services/universe_service.py) binds creative roots, while the queue and shared templates remain external. A changed library path alone does not isolate a run. |
| Configuration and issue-worker guard | [ConfigService](../../zet/services/config_service.py) accepts development configs in worker mode. Their library and queue must be children of the config directory. Source inspection must be read-only and must not construct an app against production or disable worker mode. |
| Authoritative catalog and paths | [EntityLibraryRepository](../../zet/repositories/entity_library_repository.py) owns catalog.sqlite3. [PathService](../../zet/services/path_service.py) owns creative roots; [LibraryReferenceService](../../zet/services/library_reference_service.py) handles typed portable paths. |
| Machine storage | [StoragePathService](../../zet/services/storage_path_service.py) separates indexes, queue state, workflow state, and migration state from creative data and transport. Rebuild derived indexes in dev. |
| Recovery runtime | [StorageHealth](../../zet/services/storage_health_service.py) places recovery journals under Runtime.Root and rejects journals sharing a monitored non-system drive. Dev recovery runtime therefore belongs on C:, outside E: data. |
| Transport and saved evidence | [FileProxyClient](../../zet/services/file_proxy_client.py), [AIJobRepository](../../zet/repositories/ai_job_repository.py), and queue lifecycle services split transport, routes, requests, receipts, and producer-local state. A universe folder is not a complete saved-job bundle. |
| Automatic processing | [AIJobCoordinator](../../zet/services/ai_job_coordinator.py) collects results, resumes continuations, and invokes downtime admission. [AIAttemptRecoveryService](../../zet/services/ai_attempt_recovery_service.py) can publish fresh attempts. Detail/status calls can also advance domain work. |
| Recovery hook qualification | [StorageRecoveryService](../../zet/services/storage_recovery_service.py) currently checks health; it does not resume retired character batches. Do not revive those batches to implement dev staging. |
| Existing private proxy example | [tests/e2e/server.py](../../tests/e2e/server.py) demonstrates generated registry/runtime files and a private queue with installed native AI_Proxy workers. Reuse the production service pattern, rather than importing the test server as dev infrastructure. |
| Derived previews | [LocalPipelineThumbnailService](../../zet/services/local_pipeline_thumbnail_service.py) stores regenerable thumbnails in runtime cache; [ImageThumbnailService](../../zet/services/image_thumbnail_service.py) derives previews from source bytes. |
| Agent restrictions to reconcile | [.github/CODEX_WORKFLOW.md](../../.github/CODEX_WORKFLOW.md) currently limits workers to prepared fixture answers. [.github/SCHEDULED_PICKUP.md](../../.github/SCHEDULED_PICKUP.md) is the saved pickup prompt. Both must acknowledge the new dev exception. |

Discover live/test roots from the explicitly selected source configuration.
The current Windows repository config uses D:/Zet/AppData and D:/Zet/AI_Queue;
some documentation still records E: paths. Neither a historical note nor an
available workspace root establishes the current source location.

## Proposed design

### Independent sessions tied to a worktree

Use short session IDs so worktree names and issue titles do not lengthen paths.
One session contains one or more cloned universes and retains a manifest binding
the source selection, worktree root, code revision, configuration, and destinations.

Illustrative layout, with exact child names left to implementation:

~~~text
E:\Zet\Zet_Library_Dev\s\<short-id>\
    config.toml
    lib\<universe>\
    q\                       private dev transport
    app\                     derived index and producer-local queue state
    evidence\                inert source job evidence and copy receipts
    session.json

%LOCALAPPDATA%\Zet\Dev\<short-id>\
    runtime\                 recovery journals, process records, logs
    proxy\                   generated registry and private AI_Proxy runtime
~~~

Set Runtime.Role to development, explicitly set Runtime.Root and state paths to
the C: session runtime, and put library, queue, and Storage.Root beneath the E:
session config directory as separate siblings. Override platform-specific source
settings too, so inherited Windows paths cannot redirect writes back to live.

Launch the verified Python 3 runtime with the selected worktree as its working
directory and module source. Use a free loopback port distinct from production
8081 and test ports 8765/8766. Report worktree, revision, dirty state, session,
universe, library, queue, and URL for review. A session cannot run two code roots
against the same mutable state at once.

### Stage from an explicit selector

Accept a source config, universe, and either a saved job ID or an owning workflow
record. A universe selector requests a filtered universe copy. Resolve the owner
before enumerating files; do not scan or hash every live universe for each job.

Build a manifest before copying. Every included item has an owner, source,
destination, reason, and verification information. Report estimated files/bytes,
excluded groups, missing dependencies, and why a broader copy is required.
Ordinary manifest review does not create a new permission gate for agents.

Focused copying operates at the smallest coherent owner boundary, such as a
character phase/container or Narrative story/target, then follows its actual
references. It need not minimize every small metadata file. It must avoid copying
unrelated image histories merely because they share a top-level directory.

When owner-specific discovery cannot prove completeness, broaden to the relevant
owner and then, if necessary, the filtered universe. Record the reason and size.
This fallback is already authorized. Missing required source bytes remain a
reported blocker; copying a larger folder cannot manufacture them.

### Decide what is needful through owners and references

| Material | Default copy policy |
| --- | --- |
| Universe descriptor, applicable species/style settings, owner records, current governing templates | Include what the chosen workflow needs. Preserve versions, IDs, and relevant settings. |
| catalog.sqlite3 | Create a consistent read-only SQLite backup. For focused staging, retain the needed assets and related entities, variants, aliases, sets, logical references, usage/provenance, and publication records as a coherent destination subset. Preserve schema/version and relationship order. Full-universe fallback keeps its authoritative catalog intact. |
| Images and saved workflow outputs | Include selected/locked publications, frozen ordered inputs, masks, candidate outputs, comparisons, and source revisions referenced by the reproduction. Unselected or old does not mean dispensable. |
| Prompts, manifests, receipts, continuations, attempts, journals | Include the selected job's production record and required application/recovery evidence. Store executable source records inert until explicit dev activation. |
| Worktree Config and Shared_Library | Resolve current code-owned templates from the worktree. Copy source-frozen versions when part of saved production evidence. Never replace a frozen prompt silently with today's compilation. |
| External input files | Materialize required bytes into dev and rebind typed execution references. Do not leave live files as writable dependencies or use source hardlinks/junctions. |
| Machine index databases and known generated thumbnail caches | Omit and regenerate in dev. These are known derived stores, not authoritative data. |
| Process leases, PID files, OS/file locks, source runtime selection and server state | Do not install as active dev state. Recreate for the session; retain an inert diagnostic copy only when relevant. |
| Unrelated queue envelopes, results, logs, backups, migration exports, debug captures, and test traces | Omit when the owner/reference analysis establishes they are unrelated. Include specific evidence when needed for the chosen defect. |
| SQLite WAL/SHM and partial writes | Do not copy independently as the database. Use SQLite backup to capture committed state; detect/retry unstable file reads. Never discard uncommitted recovery evidence while claiming it was reproduced. |
| Unknown folders or files | Classify through their callers/references. Never exclude solely by names such as archive, backup, temp, or cache. Broaden or report uncertainty when need cannot be established. |

Do not reuse the library reference migrator's exclusion list as a clone policy.
It answers a different question and has explicit historical waivers. Likewise,
never blanket-exclude _state, PipelineCandidates, images, or every .log/.json file.

Keep the source backup separate from destination filtering. Catalog subset logic
belongs with the authoritative repository, and workflow eligibility/dependency
decisions stay with their domain owners. A generic JSON string search is useful
for diagnostics, but cannot define every logical or catalog dependency.

### Consistent copying, paths, and repeat use

Read source data without constructing ZetApp, initializing a source catalog,
running source migrations, checkpointing source databases, or consuming queues.
Use read-only configuration discovery even under ZET_WORKER_MODE=1; retain the
existing prohibition on loading production configuration for execution.

Use a SQLite backup plus captured file metadata and hashes for required inputs.
Recheck the selected owner and referenced files after copying. Retry bounded
changes or report that the selected source is busy; never advertise a coherent
snapshot assembled from changing records without verification.

Preserve relative layouts and typed portable references where possible. Rebase
typed absolute paths and execution destinations only in dev. Keep original raw
source records as evidence; do not globally replace text inside prompts.

Copy into an incomplete session area, verify required files and catalog integrity,
then publish the staged session as ready. A failed transfer stays incomplete and
cannot be launched. Reuse a previous successful manifest to copy only changed
items; validate reuse rather than trusting an old path. Do not introduce a global
content store or a retention service for this feature.

Keep destination roots short and support Windows long paths in the copy layer.
Do not rename arbitrary saved files, truncate components, edit the registry,
or silently omit paths to make copying succeed. Report the exact failing source,
destination, OS error, and whether the limit is total path or one component.

### Hold copied work and activate only chosen dev jobs

Record held source jobs in session metadata without destroying their saved status,
prompts, or outputs. Apply the hold at shared submission/recovery/continuation
boundaries and at domain paths that can advance work during reads. Cover downtime
and video schedulers as well as startup/background collection.

Choose one staged job or workflow through a CLI/service action or the equivalent
normal dashboard action. Create fresh dev executable request, workflow, and
attempt IDs where needed, while preserving source IDs in provenance. Update the
cloned owner's bindings through its service and preserve attempt fencing.

Allow the chosen job's normal child work and retries. Leave unrelated copied work
held across restart, detail visits, and universe switching. A blanket coordinator
shutdown is insufficient because chosen dev jobs still need normal collection.

Validate application and output routes before publishing a dev request. They must
resolve to dev-owned roots or the selected worktree's permitted code/template
inputs. Source Ask/Running/Answer folders and source receipt directories are never
active dev queue state. An original live answer must not satisfy a dev attempt.

Stage historical records for inspection without reactivating retired workflows.
For an active saved job with complete frozen inputs, support its normal retry or
resume through its owner. Preserve evidence of missing historical inputs and
explain the precise execution limitation.

### Run existing AI_Proxy code with dev-owned configuration

The proposed default is a separate queue and AI_Proxy process using its supported
CLI, generated registry, and private runtime. Use its existing native Ollama,
Codex, and ComfyUI workers; Zet request preparation and result application run
from the selected worktree. Bind any required retained compatibility worker
explicitly to that worktree and dev config.

Verify installed worker/runtime and provider lifecycle contracts before choosing
launch arguments. Use AI_Proxy's supported handling of available providers.
Do not call Ollama or ComfyUI directly or start ComfyUI Desktop as a workaround.

Creating dev-owned launch files is part of this environment. Editing the
AI_Proxy checkout, changing shared provider/service settings, or disrupting the
running production proxy is outside this plan. If supported private operation
needs such a change, stop that part and report the concrete boundary for Joe.

### Agent authority and cleanup

Add a durable section to AGENTS.md with the requested dev root and standing
authority to copy any live/test content, launch worktree Zet, submit normal dev
AI work, review results, and delete/restage dev data without per-use approval.
State that this includes dev copies of selected/locked images and real provider
processing. Link to the operational guide for commands and changing details.

Update issue-worker guidance to distinguish read-only source staging from
production execution. Workers keep ZET_WORKER_MODE=1 and use generated development
configs. Prepared fixture answers remain the default fast regression path; dev
reproductions may use real AI_Proxy. The separately named optional Narrative live
suite keeps its existing invocation policy.

Cleanup commands validate resolved paths against the fixed dev root and the
matching C: session runtime, reject source overlap and junction escapes, and
stop only recorded dev processes after verifying their identity. Agents may
deliberately clear dev content without asking Joe. No automatic cleanup or idle
expiration is required. Separate sessions avoid accidental interference during
another agent's current review; they do not create a data preservation promise.

## Luna sized implementation packets

New module names and CLI verbs below describe the proposed implementation.
They are not existing commands. Each packet is a bounded responsibility for one
agent; packets do not authorize delegation. Use a verified Python 3 interpreter
for all Python validation. Keep progress here during implementation.

### WP1 - Session identity, roots, and read-only source discovery

- Dependencies: none.
- Files/interfaces: proposed zet/models/dev_environment.py,
  zet/services/dev_environment_service.py, zet/scripts/dev_environment.py;
  narrow ConfigService read-only source discovery helper if needed.
- Work: define session/manifest versions, root separation, source config reading,
  worktree binding, destination ownership markers, and inspect/status CLI output.
- Acceptance: worker mode can inspect source locations without starting source
  services; inherited platform paths cannot become dev output paths.
- Validation: proposed CLI --help and inspect; disposable checks for source/dev
  overlap, unsafe links, worker mode, and C: recovery placement.
- Status: complete for static readiness. Read-only source discovery, session IDs, an explicit
  activation record, a marked session root, and a read-only inspection command
  exist. Launch requires a registered Git worktree and records its revision;
  activation, all staging publication/appends, launch, stop, and reset are
  serialized by a per-session cross-process lock. Runtime contention behavior is
  a post-completion operational check. Generated configs retain
  source model-role and rendering settings while replacing all storage roots,
  omitting GitHub/candidate-source settings, and clearing source archive paths.

### WP2 - Verified copy engine and Windows path handling

- Dependencies: WP1.
- Files/interfaces: proposed zet/services/dev_library_copy_service.py; focused
  read-only backup support in EntityLibraryRepository.
- Work: copy manifest items with independent bytes, SQLite backup, bounded source
  stability checks, incomplete/ready publication, and precise long-path errors.
- Acceptance: a WAL-backed catalog and referenced assets form a verified copy;
  interrupted copying cannot produce a launchable session or change source data.
- Validation: disposable Python harness with a changing source, active SQLite
  WAL, a path over 260 characters, missing assets, and an interrupted transfer.
- Status: complete for static readiness. SQLite backup, per-file hashes, bounded single-file change
  detection, extended Windows paths, component/full-path diagnostics including
  directory enumeration errors, per-copy progress, and ready publication exist.
  Appending to the same session reuses its verified library. Long-path behavior
  evidence is a post-completion staging check.

### WP3 - Common dependency graph and coherent catalog subset

- Dependencies: WP1-WP2.
- Files/interfaces: proposed zet/services/dev_staging_service.py;
  EntityLibraryRepository, LibraryReferenceService, and PathService adapters.
- Work: represent file/record dependencies with reasons, follow typed paths and
  catalog links, preserve required reference-set membership/order, and materialize
  external inputs. Implement destination-only catalog subsetting.
- Acceptance: no copied catalog row required by the reproduction points to an
  omitted required blob or relation; no derived index is treated as authoritative.
- Validation: disposable graph/subset harness; SQLite integrity_check and
  foreign_key_check on the destination; review exclusion and size receipts.
- Status: complete for static readiness. Focused catalog filtering and file-reference discovery now
  serve Narrative targets and Character Asset Containers. Static comparison
  against EntityLibraryRepository schema version 5 finds a filter for every
  catalog table and relationship, with foreign-key checks after subsetting.
  Other workflow families use the approved selected-universe fallback.
  Catalog data-level integrity remains a post-completion check.

### WP4 - Character container staging adapter

- Dependencies: WP3.
- Files/interfaces: staging adapter plus character_asset_container_service.py,
  character_container_prompt_service.py, and local_asset_source_service.py only
  where their existing owners need dependency discovery hooks.
- Work: collect phase/container records, governing masters, applicable costume,
  Body/Head/Assembly/Dressing sources, candidates, frozen inputs, and publications.
- Acceptance: stage one saved character job without copying unrelated characters;
  include a representative completed/locked image and its exact prompt.
- Validation: disposable staging reproduction; existing S2 via npm.cmd run
  test:e2e -- fast.spec.mjs --grep "character-to-costume".
- Status: complete for static readiness. A focused container command copies its container, current
  phase master, typed file references, and catalog-linked blobs. Frozen-input
  completeness and a representative saved-job reproduction are post-completion
  checks.

### WP5 - Narrative staging adapter

- Dependencies: WP3.
- Files/interfaces: staging adapter, NarrativeRepository, narrative_scene_service.py,
  narrative_generation_service.py, and narrative_prompt_service.py as needed.
- Work: collect story/scene/target owners, element references, backdrop/subscene/
  assembly bindings, frozen prompts, candidates, and relevant finishing inputs.
- Acceptance: a saved Narrative job opens with ordered image bindings and needed
  sources; scenes use NarrativeStories and /api/narrative.
- Validation: disposable focused stage and completed-image check; existing S3 via
  npm.cmd run test:e2e -- fast.spec.mjs --grep "narrative interview".
- Status: complete for static readiness. A focused target command copies its story/scene/target records,
  typed file references, and catalog-linked blobs. Dependency closure and a
  representative saved-job reproduction are post-completion checks.

### WP6 - Wizard and Minor Character staging paths

- Dependencies: WP3; reuse WP4 source/reference discovery.
- Files/interfaces: staging adapter; character_wizard_service.py,
  costume_wizard_service.py, minor_character_service.py, and their repositories.
- Work: prefer focused collection of saved authoring sessions, chosen references,
  governing templates, private trials, collection boards, and continuations. Use
  the approved selected-universe fallback when no focused owner adapter exists.
- Acceptance: each family has a documented focused path or explicit full-universe
  fallback; missing or unsupported historical inputs are reported.
- Validation: static owner-path review before completion. Post-completion first
  use can exercise Wizard and Minor Character staging; do not run it before the
  active plan is complete.
- Status: complete for static readiness. Wizard and Minor Character jobs use the
  selected-universe fallback, whose exclusion and missing-link reporting is
  explicit. Saved continuations and pending requests append to the same held
  session. Focused adapters remain a future performance improvement, not a
  prerequisite to stage those owners.

### WP7 - Image jobs, shared requests, and fallback inventory

- Dependencies: WP3; reuse completed domain adapters.
- Files/interfaces: staging adapter; image_generation_workspace_service.py,
  ad_hoc_image_generation_service.py, image_reconstruction_service.py;
  AIJobRepository and AIWorkflowService read adapters.
- Work: cover Image Generation/reconstruction, prompt/review/refinement requests,
  and registered saved continuations; inventory every active consumer/continuation
  from authoritative registrations. Add the filtered-universe fallback.
- Acceptance: every inventoried active saved-job family has an owner/dependency
  route or a concrete fallback; missing original inputs produce an explicit report.
  Unknown evidence is never silently declared safe to exclude.
- Validation: disposable request/continuation copies and fallback manifest;
  relevant existing Image Generation/reconstruction scenarios. Record unsupported
  historical execution separately from successful staging.
- Status: complete for static readiness. `stage-job` captures one pending Ask/Running task, validates
  its file inventory, and preserves its producer record/route as inert evidence.
  Character and Narrative manifests use focused staging; other owners use the
  universe fallback. Saved continuations distinguish requests still pending in
  Ask/Running from earlier request IDs that will be regenerated from copied
  owner state in the private dev queue. Source Answers remain excluded;
  continuation replay and representative request-owner combinations are
  post-completion checks.

### WP8 - Held jobs and explicit dev activation

- Dependencies: WP1, WP3-WP7.
- Files/interfaces: proposed dev_execution_service.py; shared submission,
  AIJobCoordinator, AIWorkflowService, AIAttemptRecoveryService, domain advancing
  reads, and downtime/video entry points identified during implementation.
- Work: enforce persistent holds for copied work; activate only chosen owners
  and their descendants with fresh executable IDs and dev output routing.
- Acceptance: startup, detail visits, restart, and downtime cause zero submissions
  for held work; chosen work collects normally; source answers cannot be adopted.
- Validation: disposable boundary harness with a fake transport and copied
  pending/completed cases; existing S4 and affected recovery scenarios.
- Status: complete for static readiness. Copied pending Ask/Running bundles and saved continuations stay
  inert until explicit activation; selected bundles are installed in the private
  dev transport and continuation state is installed under dev recovery storage.
  Coordinator collection holds staged source request IDs and workflow resume
  holds inventoried source continuations, while newly submitted dev requests
  remain collectible. Quick Character detail reads now preserve unactivated
  copied candidate states and do not start review continuations for their held
  request IDs. Development role now disables downtime render admission and
  scheduled video dispatch at both lifecycle and service entry points. The
  coordinator's Minor Character detail sweep now runs
  during development: its owner-level request-ID guard protects copied held
  candidates, while new and activated dev work can advance normally. Universe
  staging inventories pending source queue jobs and running Character Wizard
  continuation IDs; focused Character Container staging records active
  candidate request IDs. Their detail/read paths retain the per-ID hold. Staging
  inventories source Narrative jobs,
  and focused target staging holds copied active job IDs until their verified
  source bundle is activated. Universe staging also derives held continuation
  IDs from active Character Refinement, Post Render, and Template Revision
  owner records, covering their deterministic detail-read reattachment path
  when a continuation file is absent. Static review covered registered
  continuation owners and detail-triggered dispatch paths. Persistent hold,
  child-attempt lineage, and downtime behavior are post-completion operational
  checks.

### WP9 - Worktree and private AI_Proxy launcher

- Dependencies: WP8; no launchable copied session before the hold is effective.
- Files/interfaces: dev_environment_service.py and dev_environment CLI;
  extract reusable launcher behavior into Zet services rather than test helpers.
- Work: generate explicit development config and private proxy launch files,
  verify Python/worktree/provider readiness, allocate loopback port, and manage
  only the session's processes/logs.
- Acceptance before plan completion: health/status identifies the worktree and
  dev roots; generated registry, runtime, and CLI arguments match the installed
  AI_Proxy contract; source inspection shows every process and output root is
  session-owned. Real dev requests must traverse existing AI_Proxy and publish
  only in dev, with that behavioral acceptance deferred until after completion.
- Validation: static launcher/config review and read-only comparison with the
  installed AI_Proxy CLI/registry contract. No launch or provider request before
  the plan-completion gate is removed, per Joe's instruction.
- Status: complete for static readiness. Private registry generation, CLI validation, worktree revision
  and registered-root validation, dirty-state capture, free-port selection,
  Python 3 interpreter probes, AI_Proxy checkout state capture, process records,
  and Zet HTTP readiness checks exist. Code inspection found and fixed proxy
  checkout path use before assignment, and platform-specific proxy Python
  selection now matches Zet's interpreter selection. Installed AI_Proxy source
  confirms the generated registry shape and run CLI options. Native worker IDs
  and historical pending `ollama`/`local_image` IDs are registered against the
  private proxy and selected worktree. Its runtime source defines queue wait and
  generation settlement defaults; the dev launcher omits overrides so ordinary
  proxy defaults apply. Provider lifecycle and transport remain post-completion
  first-use checks; no dev process has been launched.

### WP10 - Reuse, reporting, and disposable cleanup

- Dependencies: WP2, WP8-WP9.
- Files/interfaces: copy/session services and CLI.
- Work: reuse verified unchanged copies, show copy progress and include/exclude
  reasons, implement agent-controlled session reset/removal and process checks.
- Acceptance: repeat staging avoids copying unchanged large assets; reset handles
  locked dev copies without a Joe approval prompt and rejects source paths.
- Validation: disposable repeat-stage byte/count comparison, partial-copy retry,
  active-process handling, link escape, and source-root rejection checks.
- Status: complete for static readiness. Marked-session reset, read-only inspection, and recorded
  process checks exist. Failed first copies are now marked for safe reset.
  Inspection now reports held and activated job/workflow IDs. Staging reports
  copy progress, and both pending jobs and workflow records can append to one
  held session without recopying its library. The existing-session append path
  is the supported reuse strategy. Appends mark the session incomplete before
  evidence writes and restore readiness only after publishing the complete
  manifest; a failed append requires resetting and restaging. Partial-transfer
  recovery and process lifecycle acceptance remain. Universe staging reports
  individual cache, runtime-sidecar, symlink, and junction exclusions with
  reasons; linked entries are listed as missing dependencies. Repeat use of the
  same session appends jobs/workflows without recopying the library. Reset and
  active-process behavior remain post-completion operational checks.

### WP11 - Agent instructions and owning documentation

- Dependencies: established contracts from WP1-WP10.
- Files/interfaces: AGENTS.md, .github/CODEX_WORKFLOW.md,
  .github/SCHEDULED_PICKUP.md, proposed Docs/DEV_ENVIRONMENT.md;
  affected Docs/DEVELOPMENT.md, Testing.md, ARCHITECTURE.md, DATA_MODEL.md,
  INVARIANTS.md, CODE_MAP.md, INDEX.md, and relevant component sections.
- Work: record standing dev authorization, verified commands, source protection,
  held jobs, staging/exclusion owners, session reset, and AI_Proxy boundary.
  Add a short ADR for the durable staging/activation design.
- Acceptance: a fresh ordinary chat or issue-worker prompt can discover and use
  dev without interpreting old fixture-only text as a ban on authorized dev AI.
- Validation: instruction consistency and local-link checks; walk the documented
  stage/launch/choose/review/reset recipe using only the written instructions.
- Status: complete. Agent, issue-worker, scheduler, operator, queue, data-model,
  code-map, invariant, and ADR guidance cover the current implementation.
  Instruction consistency and relative links passed static review; the written
  stage/choose/launch/review/reset recipe was checked against the CLI.

### WP12 - Final acceptance and plan completion

- Dependencies: WP1-WP11.
- Files/interfaces: affected implementation and documentation only; this plan.
- Work: run static checks and final source/config isolation review; record changed
  files. Do not stage a source job or run dev processing before marking this
  implementation plan complete, per Joe's explicit sequence instruction.
- Acceptance: all criteria below met, or clearly report a concrete blocker.
  Leave the plan active if required work is incomplete.
- Validation: Python compilation, CLI `--help`, `git diff --check`, final diff,
  instruction/link consistency, and documented post-plan dev recipe review. No
  test suite or dev job is run before completion. First staging, long-path
  behavior, and real provider transport are post-completion checks.
- Status: complete for the pre-use gate. Python compilation, CLI help, diff
  whitespace, relative links, worker identifier compatibility, source/output
  root isolation, explicit holds, and downtime entry-point guards passed static
  review. The first staging run, long-path behavior, catalog data integrity,
  launch/stop/reset lifecycle, and real AI_Proxy transport are the authorized
  post-completion operational checks. No tests, staging, launch, activation,
  proxy process, provider call, or dev job was run before completing this plan.

## Acceptance and validation boundaries

Plan completion means the implementation and static safeguards are ready for the
first authorized staging run. That first run is post-completion by Joe's
instruction and must then confirm that an agent can inspect and stage a coherent
reproduction, run the worktree dashboard, choose copied work, process it normally
through AI_Proxy, review results, and discard or restage dev data.

Post-completion first-use verification covers focused Character and Narrative
copying, owner discovery for remaining registered families, universe fallback,
long-path copying, catalog integrity, a completed selected/locked image,
persistent holds, private queue identity/routing, source answer isolation,
repeat staging, provider transport, and dev cleanup. Use disposable checks for
contracts outside existing scenario assertions.

Keep normal fast E2E isolated from this persistent dev library, source queue,
machine indexes, and real providers. Dev validation authorized here is separate
from changing or automatically invoking the optional Narrative live suite.
Do not impose new AI limits or approval prompts on future agent dev reproductions.

Record worktree revision/dirty state, source selector, session roots, manifest,
commands, outcomes, and material missing prerequisites with each acceptance run.
Do not claim exact historical reproduction when its original inputs are absent.

## Risks, exclusions, and unresolved implementation evidence

- **Source consistency:** SQLite backup is transactional for the database, not
  for every JSON/image file. Owner/file rechecks must expose cross-file changes.
- **Indirect dependencies:** typed file paths alone miss catalog IDs, logical
  references, aliases, and service-specific inputs. Domain owners and fallback
  are part of initial scope, not optional later correctness work.
- **Source data protection:** source repositories may initialize or migrate during
  ordinary construction. Use dedicated read-only readers for staging.
- **Provider lifecycle:** validate supported private proxy configuration against
  the installed version before launch. A required AI_Proxy change is a separate
  concrete approval boundary; do not work around it with direct provider calls.
- **Filename-length report:** Joe's live-to-test copy error has not been diagnosed;
  the failed command and paths are unknown. Dev staging must handle long paths.
  Broader repair of the existing copy operation remains separate unless it blocks
  this environment. No system long-path setting change is authorized by this plan.
- **Existing user changes:** several prompt and workflow services are already
  modified. Preserve them and limit implementation diffs to this plan's behavior.
- **Historical jobs:** missing frozen bytes and retired execution paths may limit
  replay; preserve their records and disclose that limit rather than invent inputs.

## Open questions

No product questions remain for this draft. Technical evidence checks above are
implementation responsibilities. Joe authorized implementation and the
accepted scope in this chat.

## Progress and observed validation

- 2026-12-06: Created this local brief under plans/active/ and inspected the
  knowledge index, code map, storage/config/queue owners, and worker instructions.
- Joe chose to hold copied pending jobs until the agent chooses to run them.
- Joe authorized full universe copying when necessary and required copying only
  needful files in every mode. Focused staging and explicit exclusions are now
  part of the initial implementation scope.
- Added an initial stage/launch/reset/activation CLI, generated isolated config,
  catalog SQLite backup, per-file hashes, dev hold config, coordinator and
  continuation filters, and private AI_Proxy registry/runtime creation.
- Added AGENTS, issue-worker, scheduled-pickup and operator guidance. The saved
  pickup prompt preserves fixture-only fast checks while permitting the isolated
  dev workflow Joe authorized.
- Added session stop/reset process command-line verification and preserved the
  session when a recorded PID has been reused.
- Added extended Windows path conversion for copy and hash I/O, including UNC
  shares. SQLite catalog paths remain shallow and use SQLite's URI handling.
- Source selection rejects development-role configs and library/queue roots
  beneath the dev root, including custom configs that mislabel those paths.
- Added Narrative target selection to the CLI. Its focused manifest includes
  story/scene/target records, typed file references, and catalog-linked image
  blobs. The copied catalog is reduced to linked assets and related entities,
  variants, sets, references, usage, tags, facets, and provenance, with foreign
  key verification. Other workflow families still use universe staging.
- Added Character Asset Container selection to the CLI. It copies the selected
  container, current character phase master, typed file references, and related
  catalog blobs. Fixed Narrative staging to publish its temporary copy at the
  final session path. Extended catalog closure for derived/replacement assets,
  typed descriptors, and related publication receipts.
- Added worktree revision and dirty-state capture, Zet HTTP readiness checking,
  startup failure cleanup, duplicate-launch rejection, and restartable stop state.
- Added `stage-job` for one pending source Ask/Running bundle. It verifies the
  saved job inventory, keeps the bundle plus producer record and route inert,
  prefers focused Character/Narrative staging when the saved manifest identifies
  those owners, and otherwise uses the authorized universe fallback. Explicit
  activation installs the selected job in the private dev queue after rebasing
  typed output paths. Source Answer data is never copied.
- Added `stage-workflow` for an active saved continuation record. Pending request
  IDs are reported until matching job bundles are appended with `stage-job
  --session`; activation requires each pending request to be staged and
  explicitly activated. Earlier request IDs are classified for replay through
  the continuation's private dev execution; source Answer payloads remain
  excluded. Missing owner inputs may still make exact historical replay
  impossible and must be disclosed.
- Fixed copied-job activation so it installs the held task, rebased route, and
  producer record into the private queue-local state before writing its persistent
  activation marker. When source producer metadata is absent, activation registers
  the copied request using its private bundle. Dev request IDs remain isolated by
  the private queue/runtime namespace.
- Tightened dev hold behavior so copied legacy results and Minor Character
  collection are not advanced in the coordinator, and copied Image Generation
  slots do not dispatch as a side effect of a detail/status read.
- Corrected the dev hold boundary so newly submitted work remains collectible;
  only explicitly staged source IDs are held. A domain read that tries to resume
  an explicitly staged continuation is gated until the agent activates it.
- Kept held continuation records visible to owner-level pending checks so detail
  reads do not mistake copied in-flight state for interrupted work. Gated
  Quick Character copied candidate polling and review resume by held request ID.
- Fixed the launcher's AI_Proxy checkout inspection order and selected its
  Python 3 executable using the host platform's virtual-environment layout.
- Added development-role guards at downtime render, video schedule, dispatcher,
  and coordinator entry points. Verified by call-path inspection; no dispatcher
  was started and no job was admitted.
- Saved continuation staging now records source-pending request IDs separately
  from earlier IDs that the selected workflow will regenerate through the
  private dev queue. Activation gates only on source-pending requests; source
  Answer payloads remain excluded.
- Extended Windows long-path handling through held-job activation and private
  queue inventory and dev-session reset; reject linked or escaping staged
  evidence before install.
- Added per-copy CLI progress on stderr while preserving JSON command output,
  and allow saved continuations to append to an existing held session without
  copying the universe again.
- Universe staging now inventories source continuation IDs from the
  selected source's queue-local and recovery workflow stores. Their IDs are held
  even before their saved records are staged, preventing deterministic detail
  resubmission from launching those continuations.
- Full-universe staging scans Narrative target records for active job IDs,
  preventing the Narrative read path from re-publishing copied pending work.
- Focused Narrative staging records active job IDs from its target owner record;
  Narrative detail/progress skips those jobs until the agent stages and activates
  the matching private queue bundle.
- Failed first copies now retain a small marked incomplete-session record so
  `reset` can remove the partial staging folder and matching C: runtime safely.
- Job and workflow appends now mark an existing session incomplete before
  writing evidence and restore `ready` only after the manifest is fully
  published. Failed appends therefore cannot be launched; reset and restage is
  the documented recovery path.
- Development-role downtime guards cover the web startup hook, coordinator
  sweep, render fill/sweep/set entry points, video schedule enable/admission,
  and dispatcher start/sweep. No downtime or video dispatcher was started.
- Append-failure recovery documentation and status writes were checked. Affected
  Python modules compile, CLI `--help` succeeds, and `git diff --check` passes
  with normal Windows line-ending notices. No test suite was run. No source was
  staged, and no dev app, proxy, or downtime job was started.
- Removed the coordinator-wide Minor Character collection suppression. Its
  owner-level held-request guard is narrow enough to preserve copied pending
  candidates while allowing new or activated dev candidates to advance.
- The coordinator, Quick Character hold owner, staging service, and CLI compile;
  `git diff --check` passes with normal Windows line-ending notices. No tests or
  staging/job commands were run.
- Activation rollback now removes a producer record it created when private
  queue installation fails, including invalidating the queue metadata cache so
  an explicit retry is not blocked by partial local state.
- Launch readiness and running-state manifest publication now share one cleanup
  guard, so a manifest write failure terminates the started Zet and AI_Proxy
  processes instead of leaving them unrecorded.
- Read-only inspection of the installed AI_Proxy checkout confirms the private
  registry fields and `run --external-comfyui` CLI shape used by the launcher.
  Zet's `FileProxyClient` worker IDs (`ai_ollama`, `ai_codex`, `ai_comfyui`)
  match the generated registry. A subsequent compatibility audit found that
  staged historical pending envelopes may still use `ollama` or `local_image`;
  the generated private registry now binds those IDs to the selected worktree's
  retained Zet adapters and dev config. `validate-subscriber` loads worker
  registrations but does not test command launch; no CLI validation or proxy
  process was run. Provider transport remains deferred until after the plan-
  completion gate.
- Source pending-job discovery now holds Ask/Running IDs for the staged universe
  without copying queue contents. Unreadable or changing manifests are held
  conservatively when the folder is inside that source subscriber queue.
- Focused Character Asset Container manifests record active candidate ask IDs,
  and its refresh path preserves each held candidate until explicit activation.
- Full-universe staging derives Character Wizard continuation IDs from copied
  RUNNING session records as well as saved continuation files, preventing detail
  reads from re-creating a missing deterministic workflow.
- Continued the hold audit across read/status paths. AI workflow pending checks
  are observational, resume filters held continuations, and direct downtime
  entry points reject development sessions. Universe staging now also holds
  deterministic workflow IDs that active Character Refinement, Post Render,
  and Template Revision records may reattach during detail reads if the
  continuation file is absent.
- Read-only review of remaining startup/reconciliation paths confirms
  `StorageRecoveryService.recover` checks storage health only, Narrative review
  reconciliation marks a lost review interrupted without restarting it, and
  local prompt-review detail marks lost work failed without submitting it.
  Continue the owner-path audit for any other active workflow families.
- Added a persistent per-session operation lock around activation, all staging
  publication/appends, launch, stop, and reset so concurrent commands cannot
  both pass the same readiness check or race session/process mutation. The lock
  uses the existing short alphanumeric session ID and lives in the fixed C: dev
  runtime lock area; Python compilation passes. Runtime contention behavior
  remains unverified.
- Matched the derived Template Revision hold scan to the service's actual
  detail reattachment rule, excluding Character Assembly proposals that do not
  auto-resume. Python compilation and CLI help pass; no staging command was run.
- Removed private AI_Proxy queue-wait and generation-settlement overrides after
  checking the installed runtime defaults. Dev processing now inherits normal
  AI_Proxy defaults instead of shorter dev-specific timeouts.
- Split static readiness from first-use acceptance to respect Joe's instruction:
  no staging, launch, activation, or provider request is allowed until the plan
  gate is removed. First staging, long-path behavior, and private proxy transport
  are now explicitly post-completion checks rather than prerequisites for
  completion.
- Full-universe copy now detects Windows junctions as well as symbolic links,
  records all skipped per-path entries and reasons, and reports linked entries
  as missing dependencies. CLI inspection includes that exclusion evidence.
- All stagers now generate configs from approved source AI/model/render settings
  while overriding every library, queue, storage, and runtime destination.
  GitHub and external scene candidate sources are omitted; source queue archive
  paths are cleared; absolute custom prompt paths are reported instead of used.
- Static comparison of focused catalog filtering with EntityLibraryRepository
  schema version 5 confirms handling for every table, including aliases,
  relations, usages, provenance, descriptors, legacy references and receipts.
  Data-level closure remains unverified until staging is permitted.
- Python compilation, CLI inspect help, and `git diff --check` pass after these
  changes. No tests or staging, launch, activation, or AI job commands were run.
- Latest static pass compiles 14 affected Python modules, CLI `--help` succeeds,
  and `git diff --check` passes with normal Windows line-ending notices. No
  tests, staging, launch, activation, or AI job commands were run.
- Static-readiness completion: supported focused owners have focused stagers;
  all other job families have the explicitly approved selected-universe fallback.
  Active saved continuation IDs, known deterministic owner continuations, and
  pending source queue IDs are held until explicit activation. Activated
  continuation requests must be staged and activated before continuation
  activation. Historical envelopes with current and retained worker IDs are
  covered by the private registry. Detailed behavioral evidence is intentionally
  deferred to first use after this plan is completed.
- Static validation: Python compilation, CLI `--help`, and `git diff --check`
  passed. No dev folder was created, no source data was copied, no application
  or proxy was started, and no AI job was submitted, per Joe's instruction to
  wait until the implementation plan is complete.
- Repeated static validation after the Quick Character hold and launcher fixes:
  affected modules compile, CLI `--help` succeeds, and `git diff --check` passes
  with only normal Windows line-ending notices. No tests were run. The plan is
  still active; no stage, launch, activation, or dev job command was run.
- Extended-path activation, inventory and evidence validation were added after
  the previous static pass. All affected Python modules compile, CLI help
  succeeds, and diff checking passes again. Windows long-path and symlink
  behavior remain unverified without running the prohibited staging/activation
  flow.
- Per-copy progress and existing-session continuation append were added next.
  All affected modules compile, CLI help succeeds, and diff checking passes.
  No staging, launch, activation, or dev job command was run.
- Operator examples now document continuation append and stderr progress. Final
  static validation passes; implementation packets and final readiness evidence
  remain incomplete. The active-plan execution gate stays in force.
- Added guards so development-role sessions cannot start or invoke downtime
  render/video dispatch. Updated continuation dependency reporting to separate
  source-pending tasks from earlier requests replayed by the chosen workflow.
  Affected Python modules compile, CLI help succeeds, and diff checking passes.
  No dispatcher was started and no staging or job was run.
- Documentation validation: relative links in dev-related instructions, operator
  docs, ADR, and the active plan pass. No trailing whitespace or disallowed
  dashes were found. A broader scan also found a pre-existing missing script link
  in CODE_MAP.md, outside this change's scope. Final `git diff --check` passes.
- Pre-use implementation and static acceptance are complete. The user-authorized
  first-use checks are not run as part of this plan because Joe explicitly
  required plan completion before anyone stages or runs dev jobs.

## Final results

Implemented the isolated dev library/session tooling, focused Narrative and
Character Asset Container staging, selected-universe fallback, held job and
continuation activation, worktree launcher, private AI_Proxy registry, cleanup,
downtime guards, and agent/operator guidance. The private registry supports
native worker IDs and retained `ollama` / `local_image` IDs on historical
pending envelopes. AI_Proxy source and shared service configuration were not
changed.

Static validation passed: Python compilation for affected modules, dev CLI
`--help`, `git diff --check`, documentation relative-link checking, and review
of source/output root isolation, worker registrations, hold boundaries, and
downtime entry points. No test suite, staging operation, launch, activation,
proxy process, provider call, or dev job was run while the plan was active, per
Joe's instruction. First-use staging, Windows long-path behavior, catalog data
integrity, process lifecycle, and real AI_Proxy transport remain operational
checks after this plan's completion.
