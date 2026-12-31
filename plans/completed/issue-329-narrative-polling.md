# Keep Narrative polling responsive while editing

- **Status** Complete
- **Issue** [Zet #329](https://github.com/Joebok/Zet/issues/329)
- **Planning base** `91ea19a6` (fast-forwarded from `9b276101` through #330 and #331 before implementation)

## Goal

Keep render progress visible while someone edits a Narrative target. If a tab return occurs during an image edit or a foreground action, refresh the affected target as soon as its board is available. The refresh must preserve drafts and use the existing active-only polling policy.

## Current behavior

- Target field input calls `updateLive()`, which calls `schedulePoll()`. The scheduler clears its timeout before every eligibility check, so inputs arriving less than two seconds apart keep pushing the next compact progress read back.
- On tab return, `poll(true)` sets `pollRefreshPending` if an image editor, foreground action, or another poll blocks it. Only a poll's `finally` drains the flag. Editor close calls `schedulePoll()`, and both foreground action wrappers usually reach it via `updateLive()`. Those paths schedule nothing while the board is idle, leaving the pending detail refresh stranded.
- The page already serializes poll sequences with `pollBusy` and fences responses by board epoch and revision. The response guard checks `busy` but omits tab visibility and the editor. The pending boolean lives for the entire mount and survives a target change. The controller, both editor kinds, and both action wrappers live in [narrative.js](../../zet/web/static/narrative.js).
- [Zet #325](https://github.com/Joebok/Zet/issues/325) established the compact-while-active and detail-on-settlement contract. The existing [Narrative routes](../../zet/web/narrative_router.py) already expose both reads for a universe-bound target. `mergeTarget()` protects focused and dirty fields and in-progress placement state. The editor's Save and Cancel paths own commit and rollback.

## Acceptance criteria

- Repeated target-field input at intervals under two seconds leaves the original active deadline intact. A queued render is observed and its candidate appears while typing continues. The focused draft survives and can still autosave.
- Returning to an idle target with an image editor open produces no polling request during the edit. Cancel restores the editor's original state and then triggers one target detail GET. Save, on success, releases the same refresh after committing its edits. If work began elsewhere, the detail GET shows it and compact polling resumes while it remains active. If the target stays idle, there are no recurring reads.
- A tab return blocked by a foreground action or in-flight poll uses the same release path. Repeated returns during one block coalesce. At most one polling sequence is in flight, with any progress and detail reads in that sequence running serially.
- Hiding, changing targets or universes, and unmounting stop the departing timer. An old refresh or late response cannot affect a new board. Active progress still reaches terminal detail, and settled targets stop polling.

## Implementation design and impact

Use the mounted Narrative controller as the sole owner. The scheduler reconciles one active timeout and one pending tab-return refresh for the mounted board epoch. Keep the existing two-second cadence, active-state predicate, compact status and slot identity checks, and compact-to-detail transition. A pending one-shot detail refresh takes priority when the target is visible and unblocked. Reset its ownership when the board is disposed. The next board's entry detail read handles navigation.

Keep polling changes in `zet/web/static/narrative.js`. `narrative_candidate_board.js` supplies the existing active-status predicate, and the existing router, repository, API payloads, and stored jobs supply the same data contracts. Preserve universe scoping, revision fences, serialized autosave, finished-image policy, and the disk-read limits in [ADR 0091](../../Docs/DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes). Update the relevant polling paragraph in the [Narrative component guide](../../Docs/COMPONENTS/NARRATIVE.md) and record observed validation in [Testing](../../Docs/Testing.md). The code map's ownership stays applicable.

## Implementation packets

### WP1 - Preserve active polling deadlines

- **Status** Complete.
- **Dependencies** Existing Narrative controller and active-status predicate.
- **Files and interfaces** `narrative.js` around `schedulePoll()`, `poll()`, and timer cleanup on hide, board disposal, and unmount.
- **Work** Reconcile eligibility before changing the timer. Clear it when polling is blocked or inactive. Keep the current deadline while the same board is eligible, using an explicit null check for the timer handle. On timeout, release the handle before starting the existing compact poll. Re-arm after the poll settles if active work remains. Share the active check within the controller if both call sites still need it. Clear the timer at the existing lifecycle boundaries.
- **Acceptance** Routine input and UI refreshes leave one deadline in place. An active render continues through compact updates and terminal detail. Idle and hidden targets have no recurring timer.
- **Validation** Run `node --check zet/web/static/narrative.js` and the disposable fake-timer check below.

### WP2 - Release deferred refreshes through the scheduler

- **Status** Complete.
- **Dependencies** WP1.
- **Files and interfaces** `narrative.js` around the visibility listener, `schedulePoll()`, `poll()`, `disposeBoard()`, the editor close hook, and the `action()` and `boardAction()` release paths. Update the Narrative import URL in `zet/web/static/zet.js` and its shell script version in `zet/web/templates/index.html` together for browser cache invalidation.
- **Work** Record tab return against the open board epoch. Use the scheduler after tab return, editor Save or Cancel, busy release, and poll completion. When visible and unblocked, consume the current epoch's refresh before considering the active timer, clear any competing timeout, and use the existing detail read even when idle. Ensure busy release wakes the currently mounted board even when the releasing action's original epoch is stale. Keep stale-action UI updates guarded by their original epoch.
- **Work** Keep the existing version and epoch fences and require a visible, unblocked board after each await before applying progress or detail. If an in-flight tab-return read is invalidated by an editor, hide, or revision change on the same board, retain one refresh for that epoch and release it through the same scheduler. Clear it on board disposal. Use the existing error handling for a transport failure, with normal active cadence if jobs remain. A failed idle refresh must not spin or become recurring polling.
- **Acceptance** One idle detail GET follows editor cancellation or action release. Refresh resumes active polling only if the current target has work. Switching targets drops the departing refresh, and stale or delayed results cannot overwrite a draft or reach the replacement board.
- **Validation** Run Node syntax checks for both changed scripts and the deferred-refresh cases in the disposable lifecycle check.

### WP3 - Validate the operator journeys and record results

- **Status** Complete.
- **Dependencies** WP1 and WP2.
- **Files and interfaces** Existing S3 in `tests/e2e/fast.spec.mjs`, the isolated E2E fixture and prepared replies, and the Narrative and Testing docs linked above.
- **Work** Ran the existing S3 workflow and all 20 approved E2E scenarios. Ran an extracted-controller fake-timer check for the two scheduling regressions. Documented the active deadline and deferred tab-return behavior in the Narrative component guide and recorded observed checks in Testing.
- **Acceptance** S3 applies interview, prompt, failed and retried render, and final assembly results. The controller check verifies the two regression fixes. Browser-level request cadence remains unverified.
- **Validation** Run the commands below and review the final diff. Keep disposable checks outside the tracked test suite.

## Validation

Run from the issue worktree against the isolated fixture. S3 covers prepared result application and persistence. It does not assert browser request cadence or the combination of tab return and editor cancellation.

```powershell
$env:ZET_WORKER_MODE = "1"
node --check zet/web/static/narrative.js
node --check zet/web/static/zet.js
npm.cmd run test:e2e -- --grep "narrative interview, prompt, render, retry, and final assembly persist"
git diff --check
```

- **Controller check.** Ran a temporary Node harness against the actual scheduler and poll functions with fake timers and stubbed GETs. The check confirmed the first active deadline stays at two seconds after 30 seconds of scheduling, editor-close releases one idle detail refresh, active work resumes its timer, and settled work clears it. The existing poll serialization and board-epoch checks remain in place.
No new Chromium scenario was added. The approved S3 browser scenario passed, and the extracted-controller harness exercised both scheduling regressions. Browser-level request cadence and the combined tab-return/editor journey remain unverified.

## Risks and decisions

Autosave can advance the board revision while a poll is in flight. Preserve the stale-response guard and let the scheduler resume from the accepted board state. Terminal compact data must continue to request detail before the board is treated as settled. A foreground action can rebuild a target while holding `busy`. Keep refresh ownership with the board epoch and reconcile scheduling when the shared busy flag is released.

## Progress and decisions

- Reproduced both defects on `9b276101` with the actual `poll()` and `schedulePoll()` functions in an isolated Node harness. Scheduling every 500 ms through 30 seconds moved the first deadline to 32 seconds. Tab return while editing followed by idle editor close left the flag set with no timer.
- Plan approved. The worktree was fast-forwarded through #330 and #331 before implementation. The focused S3 scenario passed in 27.5 seconds. All 20 approved E2E scenarios passed in 2.5 minutes. The disposable controller check, changed-script syntax checks, and diff whitespace check passed.

## Final results

Changed `narrative.js` to preserve active poll deadlines and release deferred tab-return detail refreshes after editor or busy-action completion. Board epoch and revision fences still protect accepted updates. Updated the Narrative docs and browser cache versions in `zet.js` and `index.html`.

Validation passed with the focused S3 scenario (27.5 seconds), the full approved E2E suite (20 scenarios, 2.5 minutes), `node --check` on both changed scripts, the disposable Node lifecycle harness, and `git diff --check`. Browser-level cadence and the combined tab-return/editor-close journey remain unverified. No permanent E2E scenario or live render was added.
