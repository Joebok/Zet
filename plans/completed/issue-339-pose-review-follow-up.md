# Pose candidate review and Inventory follow-up

**Status** Complete. The scoped review/guidance behavior, four-slot board actions, partial-run settlement, Inventory rename/removal paths, To-do sync, and focused validation are complete.

**Issues** [#335 Head-Turn Poses](https://github.com/Joebok/Zet/issues/335) and [#339 Pose Workspace Changes](https://github.com/Joebok/Zet/issues/339)

**Review basis** Zet Test release `0e079db490903304222876088ca439f9fbb9dcca`, read from the Test release manifest. The #339 worktree head `a57d23f7` has identical application code.

## Goal

Make the four-slot Pose board reliable through review, promotion and publication. Keep the grouped Run Poses workflow and protect completed images and saved Narrative references through ordinary outfit lifecycle operations.

## Findings

| Priority | Finding | Evidence |
| --- | --- | --- |
| P1 | Opening a new or refreshed candidate in review can restore the board as it appeared at first load. The stale revision can block actions from the dialog. | `costume_poses.js` installs an `onEvent` callback that closes over the first `makeModel`. A disposable JavaScript check refreshed an empty board to a finished candidate, then confirmed that opening review restored the empty board and its first revision. |
| P1 | A delayed guidance response can put text from one scope into another scope’s editor. Saving can overwrite the second scope when both revisions match. | A disposable JavaScript check switched from character to phase while reads were pending and confirmed that Save sent character guidance to the phase endpoint. `loadGuidance` and Save share a single revision across all scopes. |
| P1 | Renaming a costume or outerwear moves the locked Pose image, but the approved Inventory asset keeps the old path. Narrative thumbnails and ordered render references using that asset then fail, and Unlock cannot preserve the old catalog path. | `CostumePoseRepository.rename_outfit` rewrites the Pose record and moves the directory. `CostumeService._rename_character_container` updates catalog paths only for the base Dressing container. A temporary catalog and a saved Narrative binding reproduced the failure after the Pose move. |
| P1 | Ordinary costume removal fails in a phase that has never saved a Pose. Layered Pose removal looks for an `outerwear` subdirectory that Pose records do not use, so affected layered state is missed. | A disposable check reached the unguarded directory enumeration in `LibraryDeletionService._delete_costume` and reproduced the missing-directory error. The layered-path mismatch follows from comparing that method with `CostumePoseRepository.path`. |
| P2 | Draft Upscale is enabled for eligible Pose candidates, but the adapter sends it as a candidate action that the service rejects. Empty-slot generation and individual regeneration are disabled. Stop, Retry, compiled prompt preview and image-backed Improve guidance are wired only to retired markup. | The shared component synthesizes Upscale and per-slot render actions. `renderPair` supplies neither a handler for Upscale nor shared intents for the older controls. The current pair route never calls the renderer that produced the legacy controls. |
| P2 | Deleting a settled slot while other slots are active can strand the completed run in RUNNING. Clearing a reviewed candidate also leaves its old review cohort current. | `CostumePoseService.progress` requires all four slot entries, including empty slots, to be terminal. A disposable service check reproduced the stuck run and refused review. Individual and bulk removal do not invalidate the saved review cohort. |
| P1 | The selected Pose To-do reminder can be delayed until the candidate board is opened. Luna Review selects its top-ranked candidate on a background worker, but the worker did not sync To-do after persisting the selection. | `AIJobCoordinator._costume_pose` invokes progress before the asynchronous review finishes. `CostumePoseService._review` updates selection later, and only a subsequent pair-detail/progress call runs `_sync_selected_todo`. |
| P2 | Accepting a ready guidance proposal after changing the editor scope can send the current scope's revision with a proposal from another scope. | The proposal displays its recorded scope, while the accept handler previously sent `current.guidanceRevision`. The proposal service correctly checks the recorded revision, so a mismatched current editor could reject an otherwise valid proposal. |

## Shared contracts and impact

- `CostumePoseService` owns scoped slot occupancy, render and review transitions, and protected-effect checks. Keep one shared Candidate Board with a Pose adapter. Use existing intents, protections and publication services where applicable.
- `CostumePoseRepository` owns the actual outfit state layout. Rename, removal and recovery should use that layout and the affected saved records. The catalog is authoritative for Inventory paths and asset identity.
- An approved Pose is a concrete Inventory asset. Narrative uses the same element resolution, reference ordering and attachment path as other concrete Inventory images. Standard Dressing entries may also expose a logical reference key that follows the current Dressing lock. Keep Pose links pinned to the exact published image per ADR 0095.
- Preserve universe scope, expected revision, slot and attempt checks, frozen input order, existing lock data and exact prompts. Unlock and approved replacement continue to archive the old Pose asset and preserve bytes and ID for existing Narrative scenes.
- Existing group replacement approvals remain pair-specific. Keep the worktree isolated and run fixtures in worker mode. Review detailed [Candidate Board](../../Docs/COMPONENTS/CANDIDATE_BOARD.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [ADR 0095](../../Docs/DECISIONS/0095-costume-pose-source-and-publication.md), [Testing](../../Docs/Testing.md), and [Code Map](../../Docs/CODE_MAP.md) contracts during implementation.

## Implementation packets

### WP1 - Keep review on the latest board

- **Dependencies** None.
- **Files and interfaces** `costume_poses.js`, shared board adapter event and comparison contracts.
- **Work** Build review state from the latest scoped pair and revision. Reject out-of-order detail responses. Keep captured Body and Head comparisons synchronized as the operator moves across candidates and after refresh, without resetting the review to an earlier snapshot.
- **Acceptance** Start on an empty or active pair, allow a candidate to appear, then open and navigate review. Confirm the current candidate, captured inputs, rank and revision. Select, lock, unlock or delete as allowed and verify the dialog reconciles while open. Leave the workspace during an outstanding refresh and verify it cannot replace the next view.
- **Validation** Disposable browser check with delayed pair responses and a captured two-image fixture. Run `node --check` on changed browser modules.

### WP2 - Complete the four-slot action wiring

- **Dependencies** WP1.
- **Files and interfaces** `costume_poses.js`, `costume_pose_router.py`, `CostumePoseService`, shared Candidate Board and image production request helpers.
- **Work** Wire supported Stop/Cancel, Retry, compiled prompt preview, and image-backed Improve guidance to the visible board, then remove retired markup and handlers. Implement the ordinary single-slot Draft/Final generation, regeneration and Draft-to-Final promotion actions using the shared request semantics where they apply. Respect four-slot capacity and use the existing occupant and attempt checks, protected-effect confirmation and frozen-source rules. Keep grouped Run Poses as the four-candidate outfit workflow. Mark genuinely workflow-specific actions such as downtime fill or mirror lock unavailable when their prerequisites are absent. Check disabled reasons against server eligibility.
- **Acceptance** Every enabled action reaches its intended endpoint. Final promotion follows the same protected-image behavior as regular boards and preserves the source Draft if the operation fails. A failed candidate can be retried, eligible queued work can be stopped, and a completed image can drive a guidance proposal using its captured evidence. The board never shows more than four working slots.
- **Validation** Disposable adapter and service checks using simulated queue admission and results, plus the maintained Candidate Board safety check in the full fast baseline.

### WP3 - Settle partial runs and reconcile review cohorts

- **Dependencies** WP2 establishes the final set of slot mutations.
- **Files and interfaces** `CostumePoseService` progress, retry, individual and bulk clear, and Luna review. Reuse the shared review contract and conventions for previous assessments where applicable.
- **Work** Settle against occupied slots while handling an empty board explicitly. Allow partial runs to review remaining finished images. Invalidate or mark a changed cohort as previous. Fence review completion against the live run and current candidate cohort, preserve human selection or lock changes, and keep partial and interrupted outcomes visible. Keep Recent Renders and To-do consistent with the resulting board.
- **Acceptance** Clear a failed slot while others render, finish remaining work, and review the remaining images. Delete a reviewed candidate during and after review. No removed image can be selected from a late result, and no obsolete rank is presented as the latest ranking. Existing saved partial boards can settle through normal progress and recovery.
- **Validation** Disposable service checks for sparse boards, changed cohorts, manual selection during review, and recovery with no live AI work.

### WP4 - Preserve published links through outfit rename

- **Dependencies** None. Coordinate repository layout work with WP5.
- **Files and interfaces** `CostumePoseRepository.rename_outfit`, `CostumeService`, existing catalog lock-path rewrite and publication recovery.
- **Work** Keep the same asset ID, bytes, approved status and owner when the locked pose moves. Make the record and catalog change recoverable or roll back the move on failure. Cover base and layered outfits. Provide a scoped repair for already-moved Pose records if stale catalog paths exist, based on the matching owner, candidate and available image. Keep existing archived copies readable.
- **Acceptance** Attach a locked Pose to a Narrative element, rename the base costume and outerwear, then verify Inventory open, Narrative preview and ordered render-reference resolution. Unlock, delete the working candidate or replace the pair, and confirm old saved links still resolve while archived poses disappear from new approved picks.
- **Validation** Disposable temporary catalog and Narrative scene fixtures using real lock, rename, recovery and reference code. Confirm a normal Dressing reference follows its established path as a control.

### WP5 - Use the real Pose layout for costume removal

- **Dependencies** WP4's repository-owned outfit layout.
- **Files and interfaces** `LibraryDeletionService`, `CostumePoseRepository`, the existing Inventory affected-image preview and confirmation, and the character/outfit lifecycle callers.
- **Work** Treat missing Pose state as empty. Reuse one affected-Pose enumeration for preview, idle and pending-publication checks, and commit. Cover base and layered outfits and PREPARED candidates. Include selected or locked images in the destructive effects, use the existing usage checks for affected Narrative references, and recheck under the relevant locks before moving data. Preserve existing removal behavior for plain costumes.
- **Acceptance** An ordinary costume without Pose state can be removed. An active or pending layered Pose blocks removal. Preview and commit cover the same affected images and exact outfit combinations. Declined or stale approval leaves all state intact.
- **Validation** Disposable isolated remove-preview and commit fixtures for no Pose directory, layered Pose state, and protected Narrative references. No user library data is needed.

### WP6 - Bind guidance edits and proposals to their scope

- **Dependencies** WP1's scoped browser refresh.
- **Files and interfaces** `costume_poses.js` guidance editor and proposal UI, existing revision-checked template endpoints.
- **Work** Keep the loaded scope and revision with its text and dirty state. Ignore late responses from another scope and block Save until the chosen scope has loaded. Keep candidate progress refreshes from replacing unsaved guidance. Use the proposal's recorded scope and revision for acceptance and display where the proposal will be saved.
- **Acceptance** Switch scopes while both reads are pending, then save only the text belonging to the chosen scope. Polling or reviewing a candidate preserves unsaved text. A stale proposal or a concurrent template edit cannot overwrite newer guidance.
- **Validation** Disposable browser checks with reversed responses, a dirty editor during candidate refresh, and a proposal spanning a scope change.

## Verification and handoff

- The code review reproduced the stale review model, the stale catalog binding after a Pose rename, missing-directory removal failure, the sparse-board settlement failure, and a write sent to the wrong guidance scope. A temporary catalog also confirmed that Dressing and Pose use the same ordered Narrative reference path and that a saved Pose retains its ID and bytes after archival and removal of the working image, while leaving the approved picker.
- Review validation on the matching #339 worktree passed all 20 maintained E2E scenarios in 2.3 minutes. The deployed source diff passed `git diff --check`.
- During implementation run `npm.cmd run test:e2e`, focused disposable checks above, syntax checks and `git diff --check`. Update the owning documentation only where behavior or ownership changes. Record actual results in this plan and archive after completion.
- Current changes fix stale review model generation, prevent guidance responses from crossing scopes, preserve per-scope unsaved guidance drafts, show a proposal's recorded guidance scope, settle runs with empty slots, mark reviews obsolete after deletion, update Inventory lock paths during Pose renames, and handle a missing Pose phase directory during costume removal. Stop, Retry, image-backed guidance improvement, scoped single-slot Draft/Final generation and regeneration, and Draft upscale are wired through the shared board. Upscale retains the original Draft when the promoted render fails and refuses selected or locked candidates.
- The background Luna Review completion path now syncs a newly selected Pose to To-do immediately after saving the ranked selection, so reminders no longer depend on opening the pair board.
- A disposable locked-Pose rename fixture and a disposable upscale admission/protection check passed. Disposable upscale settlement checks covered success, invalid dimensions, and failed render, retaining the original Draft on failure. A disposable selected-Pose To-do check passed after adding a sync at the end of background review completion. Disposable browser checks passed for reversed guidance responses, a dirty scope save at its captured revision, and accepting a proposal after switching to a different guidance scope. An isolated service check passed for single-slot admission, retaining neighboring candidates, and removing the displaced Recent Renders entry. The final approved E2E baseline passed 20/20 after the proposal revision correction. Python compilation, JavaScript syntax, and `git diff --check` passed. No live Pose render or Test deployment was needed for these checks.
- The maintained baseline does not cover all Pose-specific transitions. Permanent scenarios, live AI checks, Test operations and deployment follow the existing approval workflow.
