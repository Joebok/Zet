# AI ownership and maintenance

Status: complete - Phases A-D implemented and validated
Created: 2026-12-02
Related issue/specification: Joe's AI ownership and maintenance request in this chat; no tracker issue.

## Goal

Make Zet easier for Codex to maintain reliably: fewer competing implementations, clear responsibility for each active behavior, small change boundaries, and trustworthy navigation and validation instructions. Preserve the workflows Joe uses and their saved creative work.

Codex owns technical investigation, dependency tracing, implementation choices within an approved packet, relevant validation, and affected documentation. Joe supplies product intent, resolves genuine uncertainty about feature use, and reviews creative or visible behavior changes. Routine technical choices should not require Joe to manage the code.

This request authorizes creation of this plan. Audit execution and implementation remain pending. Follow the repository's phase approval rules when work resumes; approval of one phase does not authorize later phases. Use one agent. Luna sized packets define bounded work, not delegation.

### Scope

- Establish the active workflow and dependency map, including startup, recovery, browser navigation, scripts, and persisted compatibility contracts.
- Finish code retirement where callers and preservation requirements support it.
- Reduce demonstrated duplication in the remaining active workflows.
- Improve service ownership, composition, and selected browser boundaries where they reduce future maintenance effort.
- Reconcile current maintenance guidance and record an evidence-backed handoff for future Codex work.

### Exclusions

- Character/costume template simplification is a separate project. Do not change section schemas, authored masters, view-tag semantics, task wording, compiler output, model guidance, or wizard interview content here.
- Page-by-page UI redesign, styling, responsive improvements, and creative-quality review.
- Framework replacement, new production dependencies, a generic workflow engine, wholesale service rewrites, or a repository-wide renaming/reformatting pass.
- Production deployment, external issue/PR writes, live AI execution, migration application, data deletion, or historical artifact cleanup.
- Automatic closure or deletion of unrelated active plans. Review overlaps and preserve their recorded unresolved acceptance work.

## Current behavior and evidence

Planning inspection was read-only apart from this plan. The following are verified leads, not a completed dead-code or duplication audit.

| Observation | Evidence | Consequence for the audit |
| --- | --- | --- |
| Active character production uses container routes and services; the code map describes the old preparation-operation router as unmounted. | `zet/web/app.py:create_app`, `zet/web/character_asset_container_router.py`, `zet/services/character_asset_container_service.py`, `Docs/CODE_MAP.md` | Trace old code from every entry point before classifying it as removable. |
| Old character controllers remain wired into the browser shell. Several old page names canonicalize to the container page. | `zet/web/templates/index.html` loads `local_asset_pipeline.js`; `zet/web/static/zet.js:canonicalDashboardPage` and `ZetLocalAssetPipeline` calls | Determine reachability after canonicalization; preserve useful saved links while removing proven obsolete controller/markup paths. |
| Costume Wizard uses part of the older character implementation for private trials. | `zet/services/costume_wizard_service.py` constructs `LocalCharacterAssetPipelineService` and uses `LocalImagePipelineWorkflowService` | Preserve or isolate the private FRONT trial behavior before retiring its surrounding batch implementation. |
| Active Minor Character authoring uses an older workflow helper. | `zet/services/minor_character_service.py` calls `MinorCharacterWorkflow.alignment_prompt`; `zet/app.py` constructs a legacy service as `quick_character_wizard_service` | A legacy filename alone is insufficient deletion evidence. Trace helper, migration, initialization, and router consumers independently. |
| Shared board and image transport boundaries already exist. | `image_candidate_board_service.py`, `image_render_request.py`, `image_production_service.py`, `candidate_board.js`, `candidate_board_component.js` | Prefer completing these existing boundaries where contracts match. Domain services continue owning their records and policy. |
| Construction is spread across `ZetApp` and web lifetime/universe handling. | `zet/app.py`, `zet/web/app.py:_image_generation_service`, reload and universe paths | Identify actual lifecycle inconsistencies or repeated setup before proposing composition changes. |
| Maintenance documents contain superseded descriptions. | `Docs/ARCHITECTURE.md` retains Construct-era wording; `AGENTS.md` says four fast scenarios while `Docs/Testing.md` and `plans/README.md` describe twenty | Resolve current guidance against code, approval history, and newer decisions. Keep historical validation clearly historical. |

The checked-in runner currently discovers the four `fast.spec.mjs` scenarios plus sixteen `workflow-*.spec.mjs` scenarios. `Scripts/run-e2e.mjs` forwards Playwright arguments; `playwright.config.mjs` keeps the live spec separate and runs one worker on an isolated server. No tests were run for planning.

## Desired behavior and success criteria

1. Each active capability has a discoverable entry point, domain owner, persistence owner, and validation route in the existing code map.
2. Every retirement candidate has evidence of callers, dynamic dispatch, stored identifiers, recovery implications, and historical access requirements. Uncertainty is recorded explicitly.
3. Approved obsolete implementations leave the active runtime, browser payload, and startup/recovery path. Necessary compatibility is narrow and documented.
4. Shared operations have one implementation where their contracts genuinely match. Workflow-specific policy remains explicit.
5. A routine change can be scoped through the index, code map, one relevant component document, and its source/tests without reconstructing an obsolete workflow.
6. Existing user-visible behavior, prompt/reference output, stored records, retry behavior, and published images remain compatible unless Joe separately approves a specific change.
7. Selected refactors pass their mapped existing scenarios and relevant disposable checks. Final integration passes the existing fast runner; remaining gaps are stated.

Measure improvement by removed active entry points, removed duplicate responsibilities, fewer independent construction paths, and a smaller set of files needed for a representative change. Record before/after evidence. Line counts and file counts are supporting information, not targets.

## Impact analysis and documentation ownership

Candidate implementation surfaces below require confirmation in Phase A; listing a file is not a finding that it needs changing.

| Responsibility | Source entry points | Knowledge owners |
| --- | --- | --- |
| App composition and lifecycle | `zet/app.py`, `zet/web/app.py`, `zet/services/ai_job_coordinator.py`, `zet/services/storage_recovery_service.py` | `Docs/ARCHITECTURE.md`, `Docs/CODE_MAP.md`, `Docs/COMPONENTS/AI_JOBS.md`, `Docs/COMPONENTS/STORAGE_RECOVERY.md` |
| Character runtime and retirement | Container services/router; `local_image_workflow_service.py`, `local_character_asset_pipeline_service.py`, `local_pipeline_operation*`, their actual callers | `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, `Docs/CODE_MAP.md` |
| Wizard and Minor Character dependencies | `costume_wizard_service.py`, `minor_character_service.py`, `minor_character_workflow_service.py`, `legacy_minor_character_service.py`, relevant migration scripts | Local Characters and the existing Wizard/Minor Character guides |
| Browser shell and board adapters | `zet.js`, `index.html`, `local_asset_pipeline.js`, `local_pipeline_operations.js`, active board controllers and shared components | `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/COMPONENTS/CANDIDATE_BOARD.md`, `Docs/COMPONENTS/CANDIDATE_BOARD_INTEGRATION.md` |
| Shared image lifecycle and publication | `image_production_service.py`, `image_candidate_board_service.py`, `image_render_request.py`, domain services, `workflow_storage.py`, library publication/journal owners | AI Jobs, Queues, Library, Narrative, Local Characters, `Docs/INVARIANTS.md` |
| Navigation and validation | `AGENTS.md`, `Docs/INDEX.md`, `Docs/CODE_MAP.md`, `Docs/Testing.md`, `Docs/DEVELOPMENT.md`, `plans/README.md`, existing E2E files/runner | The existing document for each concept; link rather than duplicate |

Expect no serialized-data, public API, storage-root, template-language, or queue-format changes. If an opportunity needs one, record the exact impact and separate it for approval instead of silently including it. Add an ADR only for a significant durable design decision, following `Docs/DECISIONS/README.md` and verifying the available identifier.

## Invariants and constraints

- Preserve universe binding, current-output eligibility, queue ownership, attempt fencing, harvest receipts, atomic writes, publication journals, lock protection, ordered image bindings, and frozen retry inputs.
- Preserve completed-image prompt/input records and advisory-only saved-source differences under [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
- `catalog.sqlite3` remains authoritative; derived indexes and machine-local queue/runtime data remain separate.
- Inventory, zines, saved references, migration tools, and old image readers can be consumers of a retired producer. Trace them before removing the producer's support code.
- Existing retired endpoints may intentionally return 410, and old links may intentionally redirect. Treat those as explicit compatibility decisions.
- Preserve compact active-work polling and stop it when a view leaves or work settles. Do not add routine lineage scans or full-library validation.
- Use AI_Proxy for any authorized model/render execution. This project plans isolated prepared-response validation only.
- Do not construct the configured production app merely to inspect dependencies: construction can write persistent state. Use static inspection and disposable fixtures.
- Preserve user changes. Ask before destructive actions, external writes, new dependencies, or material scope expansion. Prepare a concrete file/effect manifest before requesting any required approval.
- No permanent test additions or coverage expansion without Joe's specific approval. Disposable checks may close a relevant validation gap.

## Implementation steps

### Phase A - Establish ownership and the retirement boundary

This phase produces the evidence and exact implementation choices for review. Record its findings in this plan; promote only stable navigation facts to the existing knowledge owners when that documentation work is authorized.

### WP1 - Capability, lifecycle, and validation map
- Dependencies: none.
- Files/interfaces: `zet/app.py`, `zet/web/app.py`, mounted routers, `zet/services/ai_job_coordinator.py`, `storage_recovery_service.py`, `Docs/CODE_MAP.md`, test runner/config and existing E2E scenarios.
- Work: map each active capability from entry point through domain owner, persistence and collection/recovery owner to representative validation. Include Characters, both Wizards, Minor Characters, Narrative/finishing/animation, Image Generation/reconstruction, Inventory/references, zines, settings, and task/deployment tooling. Follow only relevant dependencies. Record plan overlaps and reconcile the four-versus-twenty testing guidance against the maintained suite and approval history.
- Acceptance: one concise capability table; known gaps and contradictory authority identified. No scenario is added, disabled, or reclassified to resolve a documentation conflict. If approval history cannot resolve the conflict, raise that specific question before changing test scope.
- Validation: source/caller inspection with `rg`; inspect `playwright.config.mjs`, `Scripts/run-e2e.mjs`, `fast.spec.mjs`, and `workflow-*.spec.mjs`. Do not run live services.
- Status: complete. Capability map and validation-policy evidence recorded below.

### WP2 - Retirement and compatibility manifest
- Dependencies: WP1.
- Files/interfaces: legacy character batch/operation modules and controllers, legacy Minor Character helpers, retirement guards/routes, Scene Builder compatibility readers, `zet/scripts`, `Scripts`, active callers and migration services.
- Work: classify candidates as active, shared helper, migration-only, historical reader, removable, or unresolved. Check Python imports, late imports, registries/worker names, CLI/config entry points, HTML script loads, JS globals/navigation, saved identifiers, and test fixtures. For each proposed removal list exact files/symbols, surviving consumers, prerequisite extraction, retained route/link behavior, data obligations, and rollback.
- Acceptance: every proposed deletion has caller evidence and a preservation decision. Unproven reachability stays unresolved. Historical user data is outside the removal manifest.
- Validation: targeted `rg` searches across source/config/scripts/tests; inspect dispatch and migration readers directly. Search-only absence is insufficient where dynamic lookup exists.
- Status: complete for the bounded first retirement slice. Broader groups remain retained or unresolved as recorded below.

### WP3 - Active-code ownership and consolidation decisions
- Dependencies: WP1-WP2.
- Files/interfaces: shared image/board services, Character/Minor/Narrative/Image Generation domain services, composition paths, active browser shell/controllers, existing component documents.
- Work: compare duplicated responsibilities by inputs, state ownership, side effects, locking, failure/retry semantics, and consumers. Rank candidates by maintenance benefit, risk, and validation cost. Select at most one bounded consolidation and one bounded composition/browser extraction for the first implementation cycle. Record exact source/destination symbols and existing interfaces before implementation; leave unrelated large modules alone.
- Acceptance: ranked findings with evidence, including deliberate non-changes where contracts differ. Each selected change has a concrete file list, benefit, invariant/validation mapping, and rollback; unsupported opportunities are deferred.
- Validation: inspect representative call paths and existing assertions. Demonstrate how the selected change reduces independent implementations or the context required for one real maintenance task.
- Status: complete. Ranked findings and exact proposed boundaries recorded below; implementation awaits the phase checkpoint.

**Phase A checkpoint:** present the retirement manifest and selected refactors. Obtain approval for the concrete implementation phase and any destructive file effects required by AGENTS. A finding does not itself authorize deleting or migrating anything. Rebase the remaining packet details on the approved manifest before execution.

### Phase B - Complete approved retirement

### WP4 - Preserve Costume Wizard's private trial dependency
- Dependencies: approved Phase A; WP2's exact dependency map.
- Files/interfaces: `costume_wizard_service.py`, the consumed portions of `local_character_asset_pipeline_service.py` and `local_image_workflow_service.py`, existing focused preparation/render services identified by WP3, `workflow-costume-wizard.spec.mjs`.
- Work: isolate the needed private FRONT preparation/collection behavior from obsolete batch orchestration using existing compiler/transport services. Name the exact destination during Phase A; preserve generated prompt and ordered inputs. If retaining a narrow helper is cheaper and clearer, record that decision and retain it.
- Acceptance: private trials still freeze published Assembly FRONT, keep ordinary Dressing boards untouched, survive collection, and publish only through the existing acceptance flow. Wizard/template content and render semantics are unchanged.
- Validation: `npm.cmd run test:e2e -- --grep "Costume Wizard"`; disposable before/after prepared-request comparison of prompt, ordered references, sizing, and ownership if the existing scenario does not assert them.
- Status: complete; Phase B validation passed.

### WP5 - Separate active Minor Character helpers from retired execution
- Dependencies: approved Phase A; WP2-WP3.
- Files/interfaces: `minor_character_service.py`, `minor_character_workflow_service.py`, `legacy_minor_character_service.py`, `zet/app.py`, relevant migration scripts; exact helpers selected in the manifest.
- Work: preserve the alignment wording and any other proven active helper; separate it from retired execution only where this enables a concrete retirement. Trace `quick_character_wizard_service` wiring independently and preserve any required runtime or migration consumer.
- Acceptance: active authoring emits identical instructions and references; existing saved records and migration readers remain usable. No legacy service is removed solely because of its name.
- Validation: `npm.cmd run test:e2e -- --grep "Minor Character"`; disposable prepared authoring request and saved-record compatibility checks for touched paths. Record that the existing lifecycle scenario does not establish rendering/authoring equivalence by itself.
- Status: complete; Phase B validation passed.

### WP6 - Remove the approved obsolete backend slice
- Dependencies: WP4-WP5 where the manifest requires them; approved deletion effects.
- Files/interfaces: one bounded group from WP2's exact removal manifest, plus its composition/dispatch references, retained compatibility readers and guards.
- Work: remove that group's obsolete execution and startup/recovery wiring. Keep intentional 410 responses, redirect contracts, migrations and historical readers as recorded. If more independent groups remain, add separately named Luna sized packets before implementing them; do not turn this packet into a bulk purge.
- Acceptance: no active import/dispatch reaches removed symbols; required historic outputs still resolve; retired mutations stay retired; no library/queue records are deleted or rewritten.
- Validation: targeted import/dispatch/registry searches; existing mapped scenario commands. For character execution, `npm.cmd run test:e2e -- --grep "character-to-costume|Character recovery"`; disposable compatibility reads for any uncovered retained format.
- Status: complete; Phase B validation passed.

### WP7 - Remove the corresponding obsolete browser slice
- Dependencies: WP6 and WP2's navigation/compatibility decisions.
- Files/interfaces: `zet.js`, `index.html`, the approved portions of `local_asset_pipeline.js`, `local_pipeline_operations.js`, and directly dependent assets.
- Work: remove proven obsolete markup, script loads, handlers and state for the approved slice. Keep old links mapping to the intended active workflow and preserve task context. Do not redesign active controls or introduce a frontend build system.
- Acceptance: no removed global is called; current navigation, saved links, scope changes and board review still work; navigation stops the relevant polling/listeners. No intended visual changes.
- Validation: `node --check` on changed JS; `npm.cmd run test:e2e -- --grep "character-to-costume|Character candidate board"`; disposable old-link/navigation-away checks where existing scenarios are insufficient.
- Status: complete; Phase B validation passed.

### Phase C - Refactor the remaining active code

Approve this phase after reviewing retirement results. Reassess WP3's candidates because deleting obsolete code may eliminate the need for an abstraction.

### WP8 - Consolidate one repeated active operation
- Dependencies: Phase B complete; approved Phase C selection from WP3.
- Files/interfaces: exact source symbols and the existing focused service selected in WP3; likely candidates are existing board allocation/projection or image request/collection helpers. No candidate is predeclared defective.
- Work: move one matching responsibility to its existing owner and migrate its active callers. Keep domain-specific eligibility, state, lock/attempt rules and publication policy with their owners. Preserve stored shapes and returned payloads.
- Acceptance: one implementation replaces the demonstrated duplication; each migrated caller retains observable success/failure behavior. Changed guards retain transport and completed-image behavior.
- Validation: run only the mapped existing scenario subset first; add a disposable failure/late-result or completed-image comparison when the change touches those contracts. Record exact commands and results in this packet.
- Status: complete; focused, disposable and full-suite validation passed.

### WP9 - Clarify one composition or module boundary
- Dependencies: WP8; approved Phase C selection from WP3.
- Files/interfaces: one exact construction/lifecycle responsibility from `zet/app.py` and `zet/web/app.py`, or one active shell/controller responsibility from `zet.js`; destination and callers fixed in WP3 and refreshed after retirement.
- Work: give the selected responsibility an explicit existing/focused owner. Preserve instance lifetime, universe binding, reload behavior and shutdown ownership for backend work; preserve URLs, state, listeners and polling for browser work. Introduce no general service container or universal workflow abstraction.
- Acceptance: one fewer independent wiring path or one smaller real change boundary, with documented callers. Reviewers can locate the owner without following hidden attribute mutation or unrelated shell behavior.
- Validation: backend: `npm.cmd run test:e2e -- --grep "unified AI queue|Character recovery|Image Generation renders"`, plus disposable universe/reload checks if touched. Browser: changed-JS syntax, the owning workflow scenario, and a disposable navigation lifecycle check. Run only the branch applicable to the selected change.
- Status: complete; focused, disposable and full-suite validation passed.

### Phase D - Finish the Codex maintenance handoff

### WP10 - Reconcile the affected knowledge and working instructions
- Dependencies: approved implementation phases complete.
- Files/interfaces: affected rows/sections in `Docs/INDEX.md`, `Docs/CODE_MAP.md`, `Docs/ARCHITECTURE.md`, component owners, `Docs/Testing.md`, `Docs/DEVELOPMENT.md`, `plans/README.md`, and `AGENTS.md` where a verified contradiction requires correction.
- Work: update knowledge alongside its owning code packets, then perform a final consistency pass. Describe current entry points and deliberate compatibility boundaries; keep historical results labeled. Make the current validation command/scenario policy unambiguous. Add only necessary working guidance; retain one primary owner per concept. Link related active plans without declaring their unfinished work complete.
- Acceptance: source-backed navigation works for a representative Character change, a Narrative change, and a queue/recovery change; documentation does not direct new work through retired execution. Template documentation changes are limited to maintenance navigation if necessary.
- Validation: resolve changed local Markdown links; check referenced symbols/commands against source; `git diff --check`; inspect changed guidance for accidental permission or test-policy expansion.
- Status: complete; guidance, source navigation and changed-link checks passed.

### WP11 - Integration and final ownership report
- Dependencies: WP10.
- Files/interfaces: existing fast E2E runner/scenarios, final source/documentation diff, this plan.
- Work: verify Python 3 per AGENTS before Python-based checks; run the current existing fast runner serially in isolated storage; review the entire scoped diff. Record actual removed entry points/responsibilities, retained compatibility and why, selected consolidations, navigation improvements, results and remaining gaps. Stop after approved phases.
- Acceptance: existing fast suite passes; changed JS/import/dispatch/link checks pass; no unrelated changes, dependencies, permanent tests, creative-data writes or prompt differences. Any unexpected prompt difference blocks the affected refactor until resolved or separately approved. Failed/unperformed checks remain explicit.
- Validation: `npm.cmd run test:e2e`; `git diff --check`; `git status --short`; manual diff review. No live suite, production app startup, deployment or external writes.
- Status: complete; final 20-scenario suite and scoped review passed.

## Validation strategy

- Planning-only validation: changed Markdown link targets, required packet fields, standard hyphens, final diff and whitespace. Runtime tests are unnecessary for adding this plan.
- Establish a pre-change fast baseline when implementation is authorized, after resolving WP1's policy evidence. Use the same existing runner for final integration; do not create a different testing baseline for this project.
- Character retirement: S2 plus recovery, upstream-input, source-consumption and board-safety scenarios as mapped to the touched behavior. Costume and Minor helper changes use their own scenarios and narrow disposable request checks.
- Shared lifecycle changes: S4 and the affected Character/Image Generation/Narrative scenarios. Preserve frozen retry inputs, old-answer fences, queue ownership and published-image access in focused disposable checks where permanent coverage is absent.
- Template editing and wizard scenarios are compatibility regressions only. This plan authorizes no template simplification or new artistic acceptance criteria.
- Run the smallest relevant subset after each code packet, then the existing full fast suite once for final integration. Repeat broader validation only for new changes, failures, or unresolved concerns. Keep runs serial because the harness uses a fixed port.
- Record commands, results, revision, fixture boundary and uncovered contracts separately from historical test claims. Prepared responses establish software behavior, not live image quality.

## Risks and alternatives

- A retired producer can still own a useful compiler/helper or saved-data reader. Extract narrowly or retain a documented adapter; do not force a migration to achieve deletion.
- Similar workflows can intentionally differ in eligibility, publication and recovery. Keep separate policy when shared code would obscure those differences.
- Composition changes can alter universe ownership or initialization timing. Keep the first change bounded and compare existing lifetime behavior before choosing a new owner.
- Existing in-flight plans include unresolved acceptance and deployment work. Coordinate affected files and defer overlapping changes rather than overwrite or silently complete those plans.
- Significant retirement may already deliver most of the maintenance gain. WP8-WP9 may be explicitly deferred with evidence; they are not justification for speculative restructuring.

## Progress and decisions

- 2026-12-02: inspected project/plan conventions, code-map and invariant guidance, mounted routes, selected runtime and browser dependencies, current runner, maintained scenario declarations, and relevant active-plan overlaps.
- 2026-12-02: template simplification excluded at Joe's direction. Preserve template contents and compiled prompt/reference behavior throughout this project.
- 2026-12-02: created this plan only. Audit findings, exact deletion manifest, selected refactor destinations, phase approvals and implementation validation remain pending.
- Planning validation: all eleven packets have dependencies, files/interfaces, work, acceptance, validation and status fields; local Markdown link targets resolve; standard-dash and trailing-whitespace checks passed. `git diff --check` passed, with the new untracked plan also checked directly. Final scoped review found only this added plan. Runtime tests were not run for this documentation-only change.

## Final results

Completed the agreed first maintenance cycle across Phases A-D.

- Removed three unmounted router modules (665 source lines) and the redirected character batch controller (3,128 source lines), its script load and obsolete shell calls. Old links still translate to active container scope.
- Minor Character orientation wording now has one focused owner with a retained workflow delegate; all eight outputs match the original. Active authoring no longer imports the older workflow for this helper.
- Image-service construction now has one focused owner. Two duplicate web construction sites use that owner; four workflow/private-trial consumers import it directly. The coordinator compatibility export, caller locks, same-root rebind, instance ownership and lifespan remain intact.
- INDEX and CODE_MAP now lead to current Character, Narrative and queue/recovery owners and their existing validation routes. Reconciled current test-count/architecture claims and removed links/commands that pointed at retired code; preserved dated historical outcomes.
- Final `npm.cmd run test:e2e`: all 20 existing scenarios passed (2.3 minutes). Disposable equivalence/construction/reload checks, Python/JS syntax, new local link/anchor checks, deletion manifest and final diff/whitespace review passed.
- Retained older preparation services, Costume Wizard private trial adapter, legacy Minor collection/saved continuations, historical reference readers, migration tooling, unloaded operation UI and residual markup where the approved manifest required preservation. Further retirement is deferred to a separate bounded review, not unfinished work in this cycle.
- Artistic quality, live AI execution, production rollout and exhaustive compatibility/error coverage are unverified. Template simplification and page-by-page UI review remain separate projects. No persistent library/queue data, schema, dependency or maintained-test changes; no deployment or external writes.
- All eleven work packets are complete. Archive this plan in plans/completed; unrelated active plans retain their existing acceptance/deployment work.

## Phase A results - 2026-12-02

### Capability and lifecycle ownership

Paths below are relative to the repository root. Scenario names refer to existing files under `tests/e2e/`; these are validation routes, not claims of full coverage.

| Capability / entry | Domain and persistence owner | Completion / lifetime | Existing validation |
| --- | --- | --- | --- |
| Characters: `character_asset_container_router.py` | `CharacterAssetContainerService`; universe-scoped container JSON and Inventory publication/journals | `AIJobCoordinator._character_container` applies prepared results; domain service fences attempts | S2, `workflow-character-board-safety`, `workflow-character-recovery`, `workflow-character-upstream-images` |
| Character Wizard: actions in `web/app.py` | `CharacterWizardService`; `state_path("CharacterWizard")`; explicit source publication | `AIWorkflowService` continuation and coordinator Wizard handler | `workflow-character-wizard`, template save/conflict scenario |
| Costume Wizard: actions in `web/app.py` | `CostumeWizardService`; library `_state/CostumeWizard`; private run under session work root | `AIWorkflowService` costume continuation; legacy adapter prepares/collects private trial | `workflow-costume-wizard`; ordinary Dressing preservation is asserted |
| Minor Characters: `minor_character_router.py` | `MinorCharacterService`; `state_path("MinorCharacterCollections")`, `MinorCharacterTemplates`, Inventory lock journal | `AIJobCoordinator._minor_collection`; authoring via workflow continuation | `workflow-minor-character` covers lifecycle; authoring helper equivalence needs disposable checks |
| Narrative authoring/render: `narrative_router.py` | `NarrativeSceneService` and `NarrativeGenerationService`; `NarrativeRepository` / NarrativeStories | Coordinator Narrative handler plus durable workflows; domain owns frozen target inputs | S1/S3, `workflow-narrative-finishing` |
| Narrative finishing/animation | Scene-text, assembly and animation services; Narrative repository and pinned export assets | Local composition/export; no new render transport | `workflow-narrative-finishing`, `workflow-narrative-animation`; live quality/audio branches not established |
| Image Generation/reconstruction: ad hoc router | `AdHocImageGenerationService`, `ImageGenerationWorkspace`, reconstruction service; generator results root / asset JSON | `image_services`, coordinator image handler, workflow reconstruction continuation | `workflow-image-generation`, `workflow-image-reconstruction` |
| Inventory / reference consumers: entity/image APIs in `web/app.py` | `EntityLibraryService` and catalog repository; `ImageCatalogService`, source services and derived index | Index reconciler; publication/lock journals owned by workflows | `workflow-inventory-edit`, `workflow-character-source-consumption` |
| Zines: APIs in `web/app.py` | `ZineService`, Narrative finished-source resolution; existing zine records | Local regeneration; preserve pinned source bytes | `workflow-narrative-zine` |
| Universe/species/settings | Universe, SpeciesCatalog and pipeline controls services; universe/config stores | Request-bound app resolution and cached universe instances | `workflow-universe-species`, S4 |
| Queue and recovery | `AIJobCoordinator`, `AIWorkflowService`, AI job repository/lifecycle; domain handlers | One coordinator; per-universe apps; `StorageRecoveryService` now checks storage without resuming old batches | S4 and Character recovery; all legacy continuation permutations uncovered |
| Task capture / deployment | task router, `TaskService` / `TaskWorkflowRepository`, deployment routes / `DeploymentService` | Task worker bridge; deployment owns its process/receipt path | No dedicated fast task/deployment scenario; source inspection only, no external writes |

### Validation policy reconciliation

`Docs/Testing.md`'s dated 2026-11-23 maintained-baseline section explicitly records the approved expansion to twenty scenarios, their purposes and observed run. `plans/README.md` and `Docs/INDEX.md` agree. `AGENTS.md`'s four-scenario count predates that recorded expansion. Keep its approval requirement for any further additions. Proposed documentation correction: change that count to twenty and point to the dated maintained-baseline section; do not change discovery or tests.

Observed now: `npm.cmd run test:e2e -- --list` passed and listed 20 tests in 17 files, excluding `live.spec.mjs`. This invokes the existing pretest tool check and test discovery; it does not execute scenarios or start the fixture server. No dependency declaration or lockfile changed.

### Retirement and preservation manifest

| Exact candidate | Classification and caller evidence | Proposed action / preservation |
| --- | --- | --- |
| `zet/web/local_pipeline_operation_router.py` | Unmounted; factory/module searches find only its own declaration. `create_app` mounts no operation router. No dynamic web-router loader found. | Remove this module in WP6 after approval. No mounted endpoint changes; retain operation services/repository and records. |
| `zet/web/local_character_asset_pipeline_router.py` | Unmounted; factory/module searches find only its declaration. Active container router is explicitly mounted. | Remove this module in the same bounded WP6 slice. Keep services used by private trials, template workflows and saved data. Existing app retirement responses remain unchanged. |
| `zet/web/quick_character_wizard_router.py` | Unmounted; only its own factory declaration appears. Active Minor router is explicitly mounted. | Remove this module in WP6. Retain `QuickCharacterWizardService`, exception types, legacy service and publication helper. |
| `zet/web/static/local_asset_pipeline.js` | Script is loaded; its exported `ZetLocalAssetPipeline` is called only through `LOCAL_ASSET_PAGES`. `canonicalDashboardPage` maps every member of that set into active container navigation. Old controller carries retired `head-image` entry as well. | WP7 first disables shell calls and script loading for these redirected pages, retaining aliases and pipeline-context translation. Delete controller only after disposable saved-link/task-context checks. Exact markup removal is deferred until ID consumers are inventoried; do not purge all `local-pipeline-*` nodes by prefix. |
| `zet/web/static/local_pipeline_operations.js` | No HTML script load found; shell retains optional `ZetLocalOperations.onNavigation()` hook. | Retain file for this cycle; removing its isolated hook is optional only when the corresponding browser manifest is finalized. |
| `local_pipeline_operation_service.py`, context, reservation, handlers and repository | Router is unmounted, but reservations/context have callers in render slots, selection, costume modes, overrides and template-related paths. | Retain. Removing the operation family together would exceed the verified boundary. No operation-record cleanup. |
| `local_character_asset_pipeline_service.py`, `local_image_workflow_service.py`, `render_slot_service.py` | Costume Wizard constructs a private run, prepares input, queues it, harvests it and checks proxy status. Template revision and refinement paths also consume workflow services. | Retain in WP4. A wholesale private-render replacement has a large equivalence burden with no requirement to change working trial behavior. Document active consumers before future retirement. |
| `minor_character_workflow_service.py` | Active `MinorCharacterService` uses static `alignment_prompt`; migration script uses `_working_ids`; legacy service owns a workflow instance. | WP5 extracts only alignment wording to a focused helper and leaves a compatibility delegate. Preserve migration and legacy execution code. |
| `legacy_minor_character_service.py`, `quick_character_wizard_service.py`, `quick_character_publication_service.py` | App construction, coordinator candidate scan, `AIWorkflowService`'s saved `minor` owner and publication reconstruction still reference these services. | Retain. Discovering that the router is unmounted does not establish that stored continuations can be abandoned. |
| `StorageRecoveryService.submit_recovered_run` | Not scheduled at startup; retained handler handoff still exists. | Retain until all handler imports/dispatch and saved recovery obligations are retired together. |
| StoryService / `ZetApp.scene_image_path` / Narrative legacy readers | Active image resolution supports Narrative legacy-location mapping and historical sources. Scene mutation routes intentionally return 410. | Retain readers, retirement guards and source data. No migration application. |

Dynamic-dispatch inspection found configured worker loading in `WorkerService.run_named_worker`, guarded by pipeline retirement. Factory/module searches covered tracked source, scripts, config and tests; web mounts are explicit. This supports the three-router slice, not a claim that all legacy services are unreachable. Source rollback for that slice restores the three files and their documentation; no data rollback is needed.

### Ranked consolidation decisions and exact follow-on scope

1. **Highest benefit, low behavioral risk: remove the three unmounted router modules.** They present obsolete callable APIs to future Codex searches. WP6 changes those three files plus affected ownership documentation only. Validate existing S2/Character recovery and confirm mounted routes remain identical in a disposable fixture.
2. **High benefit, moderate browser risk: stop loading the redirected character controller.** WP7 changes `zet.js` shell call sites and `index.html` script loading, followed by removal of `local_asset_pipeline.js` only after alias/context checks. Leave markup for a later bounded inventory if still referenced. Retain all supported old URLs and current UI.
3. **Small, precise ownership improvement: separate Minor Character alignment instructions.** WP5 destination: new `zet/services/minor_character_orientation.py:alignment_prompt`; active service imports it directly. `MinorCharacterWorkflow.alignment_prompt` delegates to it for compatibility. Move the function body byte-for-byte in meaning; compare every supported view's returned text before/after. No template or model-guidance wording changes.
4. **Selected WP8/WP9 consolidation: one image-service construction owner.** Existing `ai_job_coordinator.image_services` already caches per-app generation/prompt services, but `web/app.py` independently constructs them at startup and in `_image_generation_service`. Move that existing helper unchanged to `zet/services/image_service_runtime.py:image_services`; migrate imports in coordinator, workflow, refinement, post-render and quick-wizard services. Preserve a coordinator re-export for compatibility. Web startup and generation provider use the same helper under their existing locking/lifetime rules. Keep config-reload `rebind_app` and selected/startup app ownership unchanged. This removes two duplicate construction sites and lets a construction change avoid collector logic. Exact files: the new runtime module, `ai_job_coordinator.py`, `ai_workflow_service.py`, `local_character_refinement_service.py`, `local_post_render_prompt_service.py`, `quick_character_wizard_service.py`, `web/app.py`. Validate S4, Character recovery, Image Generation plus disposable per-app instance/reload checks. No generic container or new locks.
5. **Retain current shared board/transport boundaries.** Character, Minor and Narrative already use the board allocation helpers; Image Generation owns a different slot-backed projection. Domain eligibility, publication and failure contracts differ. No further board abstraction is justified in the first cycle.

WP4 is a documented retention decision, not a render rewrite. WP5, WP6 and WP7 implement the approved bounded slice. WP8 covers helper ownership/import migration; WP9 covers the web construction callers. Do not combine unrelated domain lifecycle or storage changes into them.

### Documentation and overlap decisions

- Update `Docs/CODE_MAP.md` with the retained active consumers and new runtime/helper owners when their code lands. Mark retained batch descriptions as compatibility/private-trial context.
- Replace superseded opening architecture claims about batch preparation/default Construct with the verified container/Edit and explicit compatibility boundary. Correct current test-count wording without rewriting dated historical outcomes.
- Preserve incomplete active plans, particularly Costume Wizard revision targeting, phase-change sources, template-review failures, reconstruction acceptance, cross-universe verification, and test artifact cleanup. This audit neither reruns their creative/deployment acceptance nor closes them.
- No new ADR yet: proposed changes clarify existing responsibility and remove unused presentation adapters without changing persistent contracts.

### Checkpoint and observed validation

- WP1-WP3 completed through source/dispatch inspection and existing test discovery. Full runtime regression has not run because no runtime changes have been made.
- Runtime files, templates, library state, queues, dependencies and test definitions are unchanged.
- Required next approval is concrete Phase B: retain the Costume trial adapter; extract the identical Minor orientation helper with compatibility delegation; remove the three unmounted routers; retire the redirected controller loading after saved-link checks. Phase C's exact construction consolidation is recorded above for review after Phase B results.
- The checkpoint follows `AGENTS.md`: "may implement only a user-approved phase from a written review or plan" and "Approval never carries to later phases." Joe's request to implement starts execution of this plan, including its explicit Phase A review checkpoint. No additional approval is requested for routine decisions within an approved packet.

## Phase B execution - 2026-12-02

- Joe explicitly approved the concrete Phase B scope in this chat.
- WP4: retained the private Costume Wizard adapter without changing its preparation, prompt, input or collection behavior.
- WP5: moved identical orientation wording to the focused helper; retained a compatibility delegate. All eight view outputs match the original Git version through both entry points.
- WP6: removed only the three approved unmounted router modules. Domain services, saved continuations, storage, retirement responses and migrations remain unchanged.
- WP7: removed the obsolete controller script load, shell activation/task-context calls and controller source after the disposable navigation checks passed. Kept aliases, context translation, remaining markup and unloaded operation controller as scoped. Bumped the shell asset URL.
- Updated affected code-map/component owners and corrected links to removed code in the historical polling inventory/ADR and current style-guide reference. No template simplification or Phase C changes.
- Pre-change baseline: all 20 existing fast scenarios passed (2.4 minutes). Disposable saved-link/route/context/navigation comparison passed before and after; mounted API route/method inventory is identical.
- Disposable harness corrections: fixed fixture cwd and expected canonical costume slug; normalized asynchronous title/query canonicalization before comparing stable route/context fields. These were validation-script fixes, not application behavior changes.
- Final post-change `npm.cmd run test:e2e`: all 20 scenarios passed in 2.3 minutes.
- Final disposable browser check after controller source deletion passed (11.4 seconds): all four saved-link scopes, task context and mounted API routes match the captured pre-change behavior; removed controller global/resource are absent; no old pipeline requests or container polling after leaving; no browser exceptions.
- Changed Python compiles; JS syntax, new documentation links, exact four-file deletion manifest, source/reference scans and `git diff --check` passed. Git-mounted app source comparison normalizes Windows checkout line endings. Disposable validation scripts remain ignored under `test-results/phase-b-checks`; no maintained tests were added.
- Final diff review: only approved Phase B runtime changes, necessary affected knowledge, and this plan. Templates, config/dependency declarations, test definitions, Costume Wizard source and all persistent library/queue data remain unchanged.
- Phase B is finished. Stop here under the phase boundary. Proposed Phase C remains the exact image-service construction consolidation documented in the Phase A findings; it has not been started.

## Phase C execution - 2026-12-02

- Joe explicitly approved Phase C in this chat. WP8/WP9 are in progress.
- Moved the existing image_services function unchanged to image_service_runtime.py; the coordinator retains its import as the compatibility export. Migrated four service callers and the web startup/generation provider.
- Existing universe locking, reload rebind logic and lifespan start/stop remain unchanged. Generation lookup now also lazily initializes the prompt service through the existing paired helper; that constructor sets up its model adapter without executing a model request.
- Phase B's just-completed 20-scenario passing run is the pre-change baseline. No intervening runtime edits outside the approved Phase C files.
- Focused existing suite: `npm.cmd run test:e2e -- --grep "unified AI queue|Character recovery|Image Generation renders"` passed all 3 scenarios (28.0 seconds).
- Disposable construction/reload checks passed: helper AST unchanged; compatibility export identity; per-app cache reuse, universe isolation, partial initialization, same-root generation rebind and retained pending state, fresh prompt ownership, changed-root recreation, host-versus-selected service ownership and unchanged lifespan/reload function AST. No real app or storage construction.
- Disposable check initially looked under the public create_app wrapper; corrected it to inspect the actual _create_available_app closure. No runtime fix was needed.
- Updated the code map, AI Jobs ownership entry and focused architecture lifetime guidance. Full documentation reconciliation remains Phase D.
- Final `npm.cmd run test:e2e`: all 20 existing fast scenarios passed (2.3 minutes). No live suite was run.
- Seven Phase C Python files compile; new owner-documentation links and `git diff --check` passed. Source scan confirms the coordinator compatibility export remains and active helper consumers import the focused runtime module. Reconstruction retains its intentionally generator-owned analyzer.
- Final scoped diff review found only the named Phase C code changes and affected ownership/validation documentation on top of preserved Phase B work. Templates, persistent schemas, queue contracts, dependency declarations and maintained test definitions are unchanged.
- WP8 and WP9 are complete. Phase C stops here; Phase D has not started.

## Phase D execution - 2026-12-02

- Joe explicitly approved Phase D in this chat. WP10/WP11 are in progress.
- Reconciling current architecture, test-policy counts and maintenance navigation; dated validation history remains historical. No runtime changes are planned in this phase.
- WP10: corrected the approved count to twenty in AGENTS/Development/Testing, retaining approval requirements and dated historical results; removed the obsolete Three.js build command absent from package.json. Replaced default-Construct/batch architecture claims with current container/Edit ownership and retained compatibility boundaries.
- Added a current-maintenance table in CODE_MAP with entry points, domain/persistence owners and existing validation routes. INDEX now points Character/Narrative/queue work there and labels the old polling inventory as historical. Removed stale links to deleted router/controller source; corrected affected lifecycle coverage claims.
- Maintenance route verification: Character container router -> CharacterAssetContainerService -> board/Inventory publication (S2/board-safety/recovery); Narrative router -> scene/prompt/generation services -> NarrativeRepository (S1/S3/finishing); coordinator/workflow/runtime -> AI job receipts and domain application (S4/recovery). Named source symbols were checked directly.
- Final disposable checks passed again: unchanged eight-view orientation text; original helper/lifespan/reload AST; cache, partial-initialization, universe/reload/root-change behavior using stubbed constructors and extracted web closures. Changed Python compiles and shell JavaScript parses; source-reference scan finds no runtime references to the removed modules/controller.
- Final Phase D integration: `npm.cmd run test:e2e` passed all 20 scenarios in 2.3 minutes. No new scenarios or live calls.
- Final owner navigation checked against actual Character, Narrative and queue/recovery entry points. Existing plan convention already described the correct twenty-scenario baseline, so plans/README.md needed no change. No new ADR was warranted for clarifying existing ownership and removing unused adapters.
- Completed WP10/WP11 and archived the plan after the final scoped review. Added link/anchor checks include the archived location; prior phase and unrelated user work are preserved.
