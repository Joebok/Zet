# Standard candidate boards for Poses

- **Status** In progress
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
- **Acceptance** Deletion frees one slot and removes the candidate's review and feed preview. Replacement removes the previous candidate cohort. Interrupted cleanup finishes on recovery. Locked deletion is rejected until unlock, and saved Inventory bindings still resolve.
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
- **Status** In progress.

## Validation

- `npm.cmd run test:e2e`
- `python3 -B -m py_compile` for changed Python files
- `node --check` for changed JavaScript files
- `git diff --check`
- Disposable service and Playwright checks for accepted run response, four-slot review, selection confirmation, candidate deletion, cleanup and feed invalidation.

## Progress and decisions

- The approved plan uses one shared Candidate Board adapter and retains the existing Pose service as authority.
- New batch pairs persist four PREPARED candidates first. The HTTP response confirms acceptance and the background dispatch begins after it. Startup recovery and progress dispatch retained PREPARED candidates.
- A focused disposable review test passed with synthetic candidate records. A prepared-service check passed acceptance, skip reporting and eight-candidate dispatch. A selected-delete check passed confirmation, slot removal, file cleanup and Recent Renders invalidation.
- Final maintained E2E baseline passed all 20 scenarios in 2.1 minutes after implementation. Python compilation, changed JavaScript syntax checks, and `git diff --check` passed. Disposable Pose review, accepted-run, deletion, cleanup, and Recent Renders checks passed.
- Follow-up Test feedback confirmed captured source URLs return 200, but the captured-input route returns 404 because it checks candidate input paths under the render directories while the frozen inputs are stored beneath the run directory. Direct pair navigation and selected-Pose To-do reminder/clear lifecycle are being implemented in WP5.

## Final results

Implemented the shared four-slot candidate review, durably accepted body-view runs, confirmed candidate deletion, and immediate replacement cleanup with recovery support. Updated the Pose service, Recent Renders service, router, shared board component, Pose page template and adapter, and the owning candidate board, local character, code map, data model, decision and testing documentation. The maintained E2E baseline passed 20/20 in 2.1 minutes. Changed Python modules compiled, changed JavaScript modules passed syntax checks, and `git diff --check` passed. Disposable Pose checks covered the acceptance gap, candidate-specific review, captured comparisons, deletion, cleanup, and feed invalidation. No permanent tests were added. After deployment, the one-time Test cleanup removed four displaced completed candidates from Fashion Test / Foxy / Adult / Crop_Top_and_Skirt / FRONT:LEFT_PROFILE. Verification confirmed the current four slots and selected candidate remained, with no historical candidate records, render trees, or Recent Renders entries left. Live rendering quality and user acceptance remain unverified.

WP5 follow-up is in progress. Final verification and re-archival remain outstanding.




