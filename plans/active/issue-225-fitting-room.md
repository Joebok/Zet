# Fitting Room for Costume Dressing

**Status:** Active. Planning for [Zet #225](https://github.com/Joebok/Zet/issues/225).

## Goal

Automate the existing manual Draft render, Luna Review and selection sequence so Joe can compare costume designs and promote a chosen template. Each costume or costume-plus-outerwear combination has one Fitting Room with multiple named, disposable test fits. The Fitting Room owns the sequence, private state and promotion. The current Dressing compiler, render presets, Candidate Board behavior, AI_Proxy queue and Luna criteria continue to own their respective steps.

## Operator workflow and acceptance

1. Open **Fitting Room** from the relevant Dressing group on Character Overview. Reopening the same group takes you to the same list, even for a group with empty image boards. The base costume and each combination have distinct rooms.
2. Choose **New test fit**, give it a name and choose **Original** or a saved fit in this room. The named fit appears immediately as **Not started**. It starts with a copy of the source template and eight empty view boards. A base fit edits the costume template. A layered fit edits its outerwear template and uses the approved base-only Dressing images as usual. The editable source list in both Template Editor and Improve Template contains just the private copy. The official Character.md remains a compiler input where needed.
3. Open **Try it on** to review or change the recipe for this run. Use the original container's aspect ratio and default to each view's Dressing mode. Keep Rotate where configured. A view set to Doll-dressing without a reference defaults to Doll-dressing with FRONT for a test fit. Choose either Doll-dressing with FRONT or Rotate from FRONT per non-FRONT view using the existing Dressing mode controls and labels. The run's changes affect only this attempt. On launch, Zet generates four FRONT Drafts, runs the standard Dressing Luna Review and selects its first-ranked image. With that selected FRONT as the costume reference, Zet generates four Drafts for each of the other seven Dressing views, reviews each view and selects its Luna winner. This uses the existing Draft preset, sizing, candidate slots, queue and harvester. The preview and render receive the same effective per-view settings. The run progresses with the page closed. The list displays **Running** and the current stage, then **Finished** when all eight winners are selected.
4. **Stop** interrupts the sequence and withdraws queued work owned by this attempt. Jobs already claimed by a worker can settle through normal handling for an existing fit. They cannot trigger another stage or change a selection after Stop. Finished and interrupted fits keep completed candidates and any winners already selected. A failed FRONT stage has no automatic fallback. If a later view fails, remaining independent views can finish. Show **Interrupted** or **Failed** with the relevant detail and show available images on the fit. The current template stays available as a starting point for a new fit at any stage.
5. Choose two fits, or one fit and **Original**, to open the existing Compare experience at the first available view. Match both sides by view and rotate in Dressing display order, with an empty side where a selection is missing. A fit shows its selected Draft. Original reads the live board's selected output, using its published image when locked. This includes changes subsequent to promotion. Keep the existing standalone Compare choices and locked-image behavior.
6. Rename or delete fits from the list. Rename updates the private template's optional `Test Fit` metadata and retains the fit identity. Delete is available for every fit, including one with work in progress. It stops further work, withdraws pending jobs and removes the private files. Attempts that settle later cannot restore deleted state.
7. Promote an existing fit at any status. Copy the current saved private template bytes over the corresponding master, retaining the `Test Fit` note. Offer **Clear original workspace** and **Preserve locked images**, both enabled by default. Copy only when clearing is off. When preserving locks, clear every occupied non-locked slot of every view in the target original container, including selections and both render qualities. With preservation off, clear all occupied slots and apply the same Inventory unbinding as the existing Unlock action. List affected selected and locked images and require approval for each effect before changing the original. For reusable outerwear, show that copying affects all combinations using the layer while any requested clear applies to the originating combination.

A fit can be edited after a run, including through candidate-backed Improve Template. Its displayed images remain the results of the last run until the next **Try it on**. A rerun starts a new attempt with a fresh private board and replaces that fit's previous results. Start a new named fit from a saved one to keep both sets for comparison. A running fit uses the template, aspect ratio and effective per-view recipe captured at launch. After a save, the operator can still promote the current saved template while a run is active.

## Current behavior and implementation seams

- [Character Overview service](../../zet/services/local_character_overview_service.py) and [Character Overview controller](../../zet/web/static/character_hub.js) already carry the phase and Dressing group identity, including saved combinations without published images.
- [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py) owns `resolve_references`, `prepare_candidates`, dispatch, background result application, `luna_review`, selection and publication. For non-FRONT Dressing, its existing reference resolver accepts a selected, unpublished candidate from the same container. Ordinary Dressing binds matching published Assembly. Layered Dressing binds matching published base-only Dressing. The private FRONT Draft can supply the ordinary selected-reference input using existing binding order. [Container identity](../../zet/services/character_container_identity.py) and the [background collector](../../zet/services/ai_job_coordinator.py) currently resolve ordinary boards by costume and optional outerwear.
- [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py) calls the [Dressing compiler](../../Scripts/Run_Costume_Dressing_Jobs.py). [Template source overlays](../../zet/services/template_source_service.py) already substitute saved text at a canonical source path during compilation. [Template Improvement](../../zet/services/character_container_template_service.py) uses that mechanism in selected-edit previews, and currently exposes both the Character master and the governing Dressing template. [SourceEditorService](../../zet/services/source_editor_service.py) recognizes and saves canonical phase templates by path, so private template editing needs a verified fit-specific source and save target.
- [AIWorkflowService](../../zet/services/ai_workflow_service.py) resumes admitted continuations via the coordinator. [ImageProductionService](../../zet/services/image_production_service.py) owns attempts, handoff, withdrawal and supersession. The manual board review currently launches an in-process worker. The fitting workflow needs to invoke the same review rules through a reload-safe continuation with a stable request and review ID.
- [PhaseComparisonService](../../zet/services/phase_comparison_service.py) currently projects published views for standalone Compare. Its [browser controller](../../zet/web/static/zet.js) already aligns and rotates views, handles missing images and guards against stale fetches. Fit comparison needs a scoped image projection for the existing presentation.
- The Character board's existing bulk operations keep selections or clear Drafts only. Promotion needs an all-view, both-quality effect preview and commit on the original container built on the same candidate removal, active-attempt cleanup and publication-unbind mechanisms. [Source editor template writes](../../zet/services/source_editor_service.py) already use a template change fence and shared promotion lock. The promotion action can use that fence with an atomic byte replacement.

## Architecture and invariants

- Persist named fits in a universe-owned Fitting Room repository under `_state/FittingRooms`. Key each room by the existing canonical Character phase and Dressing identity. Use opaque fit and attempt IDs. Reuse the Character container board representation in the fit directory. Bind a private board service to a validated fit scope. Resolve upstream Assembly and base-only Dressing through the normal production scope. Keep the existing ordinary container path and manifest shapes compatible with saved records. Continue to use the Character render consumer with private scope and attempt identity added to its owned manifest. A missing or retired private owner is an obsolete result, including when an answer lands during deletion. Collectors must never recreate the fit or resolve against the original board.
- Each fit has a private template, proposals and view boards. Use the template overlay at the existing compiler and preview boundaries with the canonical template identity and the actual overlay hash. Freeze the edited template at launch and the prompt, ordered input snapshots, sizing and seed at candidate preparation. Keep ordinary published-source eligibility and attempt fencing. A missing published upstream view is reported for its stage using the current Dressing requirement. Preserve the exact submitted prompt and captured references on completed candidates.
- Fit reference selection is local to the room. Keep Inventory Lock, downtime enrollment and ordinary published source discovery outside the private scope, including at the service boundary. Use selected candidates in Compare and Template Improvement. A regular Dressing lock remains the existing publication transaction.
- Reuse `DISPLAY_VIEW_ORDER` and the shared review validation and dispatch sizing. Reserve candidate and review identities before side effects, resume through the coordinator with stable workflow keys, and fence commits and submit steps on the active attempt under the fit lock. Stop and Delete record their intent before queue cleanup. Keep the minimum recovery state needed to settle in-flight jobs and purge private data safely.
- Store the fit name as optional Markdown header metadata alongside the costume fields, outside compiler sections. Creation and rename write the note. Any missing, stale or hand-edited note has no effect on rendering, comparison or promotion. The fit record owns its display name. Test that the note survives the current edit flows and never enters prompt or review instructions.
- Promotion uses the exact owned template file and the server-resolved master path. Each selected or locked removal is a separately shown effect bound to the destination revision and preview. Recheck the whole approved effect set before any overwrite or clear. Reuse normal Unlock semantics for public images and withdraw or fence destination-owned active candidates included in the clear. Make a partially completed promotion visible and recoverable without repeating a clear against newer board state. A template-only promotion has no board effects.
- Keep workflow transitions, path resolution, promotion and effect checks in services and repository code. FastAPI binds and validates the requested universe and delegates. Browser progress reads stay compact and only repeat while work is visible and active.

## Luna sized work packets

### WP1. Persist and manage named test fits

- **Dependencies** None.
- **Files and interfaces** Fitting Room repository and service, `zet/app.py`, canonical Dressing identity and source resolution.
- **Work** Implement list, create from current Original or saved fit, read, rename and private removal. Resolve editable template ownership from the official scope. Set the metadata note through the repository and reuse atomic files and locks. Store stable identities and scope without touching live boards on list or create.
- **Acceptance** Base and combined rooms remain independent. Copying a fit starts empty and keeps source edits, with the new name in metadata. Cross-room parents, path traversal and mismatched universes are rejected.
- **Validation** Disposable repository checks on two scopes and two universes. Inspect the changed paths against ordinary source discovery. Run `git diff --check`.
- **Status** Pending.

### WP2. Bind existing Dressing boards, prompts and result application to a private fit

- **Dependencies** WP1.
- **Files and interfaces** `character_asset_container_service.py`, `character_container_identity.py`, `character_container_prompt_service.py`, `template_source_service.py`, `ai_job_coordinator.py` and existing board/review helpers.
- **Work** Resolve private candidate paths, editable overlay and same-fit selected references. Carry that identity end to end through prepare, frozen render request, dispatch, result application and ranking. Refuse private publication on the service path. Expose the existing ranking operation to registered workflows with resumable IDs and its existing input/evidence checks.
- **Acceptance** On both ordinary and layered fits, a prepared prompt contains the private template text and has the expected ordered inputs. An actual prepared response applies to its private view through the standard harvester. The selected FRONT works with no Inventory record. Existing original boards still compile, harvest, select and publish as before.
- **Validation** Disposable compiler and prepared-response fixtures for both scopes, stale and foreign manifest checks, and S2 via `npm.cmd run test:e2e -- --grep "character-to-costume"`.
- **Status** Pending.

### WP3. Run and stop Try it on in the background

- **Dependencies** WP2.
- **Files and interfaces** Fitting Room service and repository, `ai_workflow_service.py`, existing Image Production and Luna Review interfaces.
- **Work** Implement one active attempt per fit. Persist the resolved settings and private template for the attempt. Prepare, dispatch, review and select FRONT before starting the remaining view batches. Apply the validated first rank to its existing slot. Resume without duplicate jobs or selections. Handle stop, delete, rerun and terminal errors while keeping usable partial results.
- **Acceptance** A fixture with all published prerequisites queues four FRONT Drafts first and then 28 other Drafts. Eight Luna results select eight winners without publication. Existing Rotate defaults and run-only overrides preserve normal reference ordering and do not alter the original settings. Reload and server restart during either stage do not duplicate submissions. Stop before or after claim, and deletion during rendering, leave other fits and original jobs untouched.
- **Validation** Disposable prepared-answer workflow with phase boundaries, failures, restart, duplicate clicks, Stop and late completions. Run the existing Character board safety and recovery scenarios around shared behavior.
- **Status** Pending.

### WP4. Edit and improve the private template

- **Dependencies** WP1 and WP2.
- **Files and interfaces** `source_editor_service.py`, `character_container_template_service.py`, `character_container_text_preview_service.py` and the existing Source Editor and Template Improvement browser components.
- **Work** Bind the existing authoring controls to a server-resolved editable private source and its revision. Use private revisions and proposals for manual edits and text/candidate reviews. Scope the proposal payload, prompt previews and accept write path to the selected fit. Reuse the ordinary template diagnostics and valid section checks.
- **Acceptance** Manual and accepted AI edits only change the staged costume or outerwear copy. Character.md and the base costume of a combined fit cannot be submitted as edit targets. Editing after a completed run keeps that run's captured prompts and images. The next attempt uses the edited text.
- **Validation** Disposable editor and proposal acceptance checks including candidate evidence, deleted fit, stale save and a forged master target. Run the relevant approved authoring and Costume Wizard scenarios if a shared editor or compiler path changes.
- **Status** Pending.

### WP5. Promote the saved template and optionally clear the original

- **Dependencies** WP1 and WP2.
- **Files and interfaces** Fitting Room promotion service, production `character_asset_container_service.py`, existing template publication fence and Inventory unbind API.
- **Work** Preview the overwrite destination and cleanup scope. Add the original board operation for both-quality clear across all views, reusing protected-image approval and normal unbinding. Commit through target locks with an atomic template copy and bounded recovery for the combined operation. Leave the named fit available.
- **Acceptance** Copy-only, clear with locks, and clear including locks each have the specified effect. Exact copied bytes include the advisory name. A stale preview or missing per-image approval changes neither destination. Public unlock follows the existing Inventory semantics. A combined fit's template copy affects the shared layer, and selected cleanup only affects its original combination.
- **Validation** Disposable checks over all three options, mixed-quality slots, active candidates, selected and locked images, stale previews, ownership and a simulated interruption. Run the approved Character board safety and S2 scenarios.
- **Status** Pending.

### WP6. Wire the dashboard, Compare and final validation

- **Dependencies** WP3, WP4 and WP5.
- **Files and interfaces** Fitting Room API and page controller, `character_hub.js`, dashboard page shell/navigation, `phase_comparison_service.py` and the existing Compare presentation.
- **Work** Add the entry action and named list with launch, Stop, edit/improve, rename, delete, compare and promote controls. Reuse the Dressing mode vocabulary and controls for per-view run options, showing the effective defaults before launch. Keep fit selection and deep links bound to the room. Feed the existing Compare view navigation with scoped fit and live Original projections. Surface progress, failures, expected empty views and protected promotion confirmations.
- **Acceptance** A browser user can perform the full issue workflow for a costume and a combination, including return after navigation, a partial comparison and promotion. Standalone Compare still behaves normally.
- **Validation** Disposable browser walkthrough with prepared answers and browser error checks. Run the approved isolated `npm.cmd run test:e2e` baseline and `git diff --check`. Update [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Code Map](../../Docs/CODE_MAP.md), [Data Model](../../Docs/DATA_MODEL.md) and [Testing](../../Docs/Testing.md) for implemented behavior and observed results. Record the private execution and promotion boundary in a short ADR, then archive this plan.
- **Status** Pending.

## Validation scope

S2 covers existing Assembly and Dressing generation, review, selection and public locking. The maintained Character safety and recovery scenarios cover representative queue and protection behavior. The Costume Wizard scenario covers the existing private FRONT trial. Fitting Room sequencing, private compare and promotion need the disposable checks listed above. Use the isolated library and prepared AI_Proxy responses under `ZET_WORKER_MODE=1`. No permanent scenario is required by this plan.

## Risks and tradeoffs

- An interrupted or failed run can have candidates with no selected winner. Compare shows an empty side for a view without a selection. The fit's Candidate Board keeps completed candidates available for review and template feedback.
- A shared outerwear master can be promoted from multiple rooms. Preview identifies the shared master and the one original combination whose boards the optional clear will affect. The template promotion lock serializes writes to that master.
- An eight-view run requires the corresponding published upstream images. Surface missing prerequisites by view before dispatch when available. A failed view shows its error and available Drafts. Automatic selection requires a validated Luna ranking of that view's completed four-Draft batch.

## Decisions and progress

- Joe confirmed one editable and promotable template for a combined fit, the outerwear master. Fits are named when created and listed immediately. Original comparison reads the live original workspace. Try it on starts from the original settings and accepts run-only overrides. The two test-fit modes both use the selected FRONT, so an original no-reference recipe opens with Doll-dressing with FRONT.
- Planning inspected fetched `origin/main` at `8dfb5d52`. The isolated issue worktree contains the plan. Implementation validation is pending.
