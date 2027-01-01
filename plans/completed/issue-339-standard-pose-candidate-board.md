# Standard candidate boards for Poses

- **Status** Complete
- **Issue** [Zet #339](https://github.com/Joebok/Zet/issues/339)
- **Approved plan** [Standard candidate boards for Poses](https://chatgpt.com/space/page_a81851ddc5a4819193b0e6dc4f5c8628)
- **Branch** `codex/issue-339-pose-workspace`

## Goal

Make each Pose body/head pair use Zet's standard production candidate review with four slots. Close the body-view run dialog when pair work is durably accepted. Discard displaced candidates and let operators delete eligible candidates while preserving Inventory lock and saved-asset rules.

## Current behavior

`costume_poses.js` rendered pair cards and used a custom fullscreen image viewer. `run_views` prepared and dispatched each pair inside one HTTP request, leaving the modal busy while queue work was already starting. Pose records retained old completed candidate records. The shared `candidate_board_component.js` already supports four supplied slots, full-image review, navigation, zoom, actions and comparisons.

## Invariants and boundaries

- Pose pair identity, universe scope, candidate membership, revisions, attempts and publication remain service-owned.
- Existing protected run approvals and the Inventory receipt journal remain authoritative. Locked candidates require unlock before individual deletion. Selecting a candidate for deletion requires confirmation.
- Captured inputs are exposed only through a universe-scoped route that verifies pair membership, path ownership and recorded digest.
- Published Inventory copies and stable asset IDs stay available to saved work. A discarded working candidate cannot remain in Recent Renders.
- Historical Test cleanup is separate manual work. It requires no product code or deployment.
- Do not add a permanent E2E scenario without Joe's explicit approval. Use disposable fixtures plus the approved twenty-scenario baseline.

## Implementation packets

### WP1 - Acknowledge accepted body-view runs

- **Files and interfaces** `costume_poses.js`, `costume_pose_router.py`, `CostumePoseService`.
- **Work** Persist each eligible four-candidate pair cohort before dispatch. Return accepted, skipped and failed pair results, then dispatch through FastAPI background work. Keep PREPARED recovery and visible progress able to finish the handoff after a restart. Do not offer duplicate work after a lost response because active pairs are skipped by the shared planner.
- **Acceptance** The dialog closes after a delayed accepted response without Cancel. The overview identifies accepted, skipped and failed pairs. A retry after an uncertain response cannot submit a second cohort.
- **Validation** Disposable prepared-service check and delayed-response browser check; Python and JavaScript syntax checks.
- **Status** Complete.

### WP7 - Partial Run Poses approval and run list

- **Files and interfaces** `CostumePoseService.run_preview/run_views`, shared protected-effects confirmation helper, Run Poses browser adapter, owning docs.
- **Dependencies** WP1 accepted batch admission and WP6 Run Poses progress feedback.
- **Work** Group replacement approval by pose pair. Allow unchecked selected poses to be skipped while approved selected poses and poses without selected images run. Keep the confirm action enabled and show a live list of poses that will run.
- **Acceptance** Partial confirmation starts only checked replacement pairs plus eligible pairs with no selected candidate. Unchecked selected pairs remain unchanged and are reported as skipped. The confirmation shows the current run list and the requested instructions.
- **Validation** Disposable service checks for mixed accepted/skipped pairs and protected-effect validation, JavaScript syntax, maintained E2E baseline, and `git diff --check`. Do not add permanent scenarios.
- **Status** In progress.

### WP2 - Mount the shared four-slot Pose review

- **Files and interfaces** `costume_poses.js`, `costume_pose_router.py`, `CostumePoseService`, `index.html`, shared `candidate_board_component.js`.
- **Dependencies** WP1's accepted-run lifecycle.
- **Work** Use the scoped pair endpoint. Map four ordered slots, actions and Luna entries by candidate ID. Give the shared component separate thumbnail and original image URLs. Serve verified captured body and head inputs for comparisons. Clearly label current-source fallbacks for old requests. Keep guidance and body-view run controls reachable.
- **Acceptance** Cards show each candidate's own rank and assessment. Review opens original bytes, navigates candidates, supports zoom, exposes eligible actions and compares the selected Pose plus captured body/head inputs. Desktop and narrow layout remain usable.
- **Validation** Disposable synthetic pair browser check; shared Candidate Board safety scenario in the approved baseline.
- **Status** Complete.

### WP3 - Delete candidates and clean replacements

- **Files and interfaces** `CostumePoseService`, `RecentRenderStore`, Pose router and board adapter.
- **Dependencies** WP2's four-slot pair model.
- **Work** Add revision-checked unselect and individual delete actions. Remove all displaced records and render/input trees after replacement commits. Persist recoverable cleanup paths, remove matching Recent Renders rows, and retry cleanup during recovery. Never clean active work. Keep published Inventory data independent from deleted working renders.
- **Acceptance** Individual deletion frees one slot and removes the candidate's review and feed preview. Replacement removes the previous candidate cohort. Interrupted cleanup finishes on recovery. Individual locked deletion is rejected until unlock. Approved bulk deletion archives and unbinds affected Inventory locks.
- **Validation** Disposable delete, cleanup and Recent Renders checks; approved Character Board safety scenario.
- **Status** Complete.


### WP4 - Update owning docs and complete verification

- **Files** `Docs/COMPONENTS/CANDIDATE_BOARD.md`, `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, `Docs/CODE_MAP.md`, `Docs/DATA_MODEL.md`, `Docs/DECISIONS/0095-costume-pose-source-and-publication.md`, `Docs/Testing.md`, this plan.
- **Dependencies** WP1-WP3.
- **Work** Record the shared board contract, four-slot exception, replacement cleanup and publication preservation. Run the approved full E2E baseline, syntax checks, `git diff --check`, and review the final diff. Archive this plan after results are recorded.
- **Acceptance** All approved E2E scenarios pass, disposable Pose checks cover the gaps without adding permanent scenarios, documentation matches current code, and no unrelated changes remain.
- **Status** Complete.


### WP5 - Pair navigation, captured comparisons and Pose reminders

- **Files and interfaces** `CostumePoseService`, `TodoService`, Pose router and page adapter, `index.html`, dashboard CSS, owning docs.
- **Dependencies** WP2 pair review model and WP3 lifecycle actions.
- **Work** Correct captured-input authorization to resolve and verify saved run input paths. Add direct body/head view selectors to the pair header. Add an idempotent selected-Pose reminder linked to the pair board after a settled run, and clear the pair reminder on regeneration, retry, unselection, deletion or lock.
- **Acceptance** Captured Costume Dressing and Head Image Edit comparisons load for current candidates. Body and Head can each be changed directly from the pair header. A completed selected Pose appears in To-do with an Open workspace link. Locking or regenerating clears it.
- **Validation** Disposable service and browser checks, maintained 20-scenario E2E baseline, syntax checks and `git diff --check`. Do not add permanent scenarios.
- **Status** Complete.

### WP6 - Reliable Pose bulk deletion and run admission feedback

- **Files and interfaces** `CostumePoseService`, Pose router and browser adapter, candidate board component integration, owning docs.
- **Dependencies** WP2 candidate board adapter and WP3 Pose-owned candidate cleanup and Inventory lock lifecycle.
- **Work** Implement preview and revision-fenced commit for Delete Drafts and Delete Non-Selected, including explicit approval for selected or locked candidates, safe lock unbinding, and candidate render/Recent Renders cleanup. Give immediate progress feedback in Run Poses while preview and queue admission are pending.
- **Acceptance** Both bulk actions work for eligible candidates after confirmation, reject stale board state with a useful response, and preserve Inventory and cleanup invariants. Clicking Run Poses immediately displays a queueing state and dismisses after durable acceptance.
- **Validation** Disposable service and browser checks for both bulk modes and run-dialog feedback, maintained E2E baseline, Python and JavaScript checks, and `git diff --check`. Do not add permanent scenarios.
- **Status** Complete.

## Validation

- `npm.cmd run test:e2e`
- `python3 -B -m py_compile` for changed Python files
- `node --check` for changed JavaScript files
- `git diff --check`
- Disposable service and Playwright checks for accepted run response, four-slot review, selection confirmation, candidate deletion, cleanup and feed invalidation.
- Disposable bulk-deletion checks cover selected Draft approval, non-selected keeper preservation, stale revision rejection, and locked Draft archival/unbinding. Run Poses admission feedback is visible while preview and queue requests are pending.

## Progress and decisions

- The approved plan uses one shared Candidate Board adapter and retains the existing Pose service as authority.
- New batch pairs persist four PREPARED candidates first. The HTTP response confirms acceptance and the background dispatch begins after it. Startup recovery and progress dispatch retained PREPARED candidates.
- A focused disposable review test passed with synthetic candidate records. A prepared-service check passed acceptance, skip reporting and eight-candidate dispatch. A selected-delete check passed confirmation, slot removal, file cleanup and Recent Renders invalidation.
- Final maintained E2E baseline passed all 20 scenarios in 2.1 minutes after implementation. Python compilation, changed JavaScript syntax checks, and `git diff --check` passed. Disposable Pose review, accepted-run, deletion, cleanup, and Recent Renders checks passed.
- Follow-up Test feedback identified that captured references are stored under each pair run directory. The route now authorizes those input paths against the candidate run ID and verifies their saved digest. Test verified both captured comparison images load, the Body and Head selectors navigate directly between pairs, and To-do links back to an unlocked selected pair. A disposable service check verified reminder creation, idempotency, and clearing.
- Pose bulk controls now use preview and revision-fenced commit routes. Selected or locked Drafts require individual image approval. Approved locked Draft deletion archives and unbinds its Inventory image through the publication journal. The dialog shows preparation and queueing feedback before closing after accepted pair work.
- Partial Run Poses approval groups protected effects by pose pair. Unchecked selected pairs skip without changing candidates while checked selected pairs and pairs without selected images proceed. The confirmation summary updates its run list with each checkbox. Test release validation passed all 20 scenarios for both the bulk-fix and partial-run candidates.

## Final results

Implemented the shared four-slot candidate review, durable body-view run acceptance, candidate deletion and replacement cleanup. Follow-ups added direct Body and Head selectors, captured-input comparisons, selected-Pose To-Do reminders, reliable bulk deletion, queue admission feedback, and partial run approval with a live run list. The maintained E2E suite passed 20/20 in 2.6 minutes. Test independent release validation passed 20/20 for release `0e079db490903304222876088ca439f9fbb9dcca`, now running at `127.0.0.1:8082`. Python compilation, JavaScript syntax checks, `git diff --check`, disposable service checks for bulk deletion and mixed partial runs, and a disposable Playwright confirmation check passed. The one-time cleanup removed four displaced completed candidates from Fashion Test / Foxy / Adult / Crop_Top_and_Skirt / FRONT:LEFT_PROFILE while preserving current slots and selection. No new render or permanent test was submitted. Live render quality and user acceptance remain unverified.
