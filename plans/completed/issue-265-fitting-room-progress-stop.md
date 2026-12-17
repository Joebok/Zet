# Keep Try it on progress and Stop in sync

**Status:** Implementation complete, ready for review
**Related issue:** [Zet #265](https://github.com/Joebok/Zet/issues/265)
**Implemented revision:** see issue branch commit

## Goal

A temporary read failure should clear when the same Try it on run successfully continues. A fit with active work should present a working Stop action on its overview and when opened into a view. A terminal failure should remain actionable if it has left owned renders behind.

## Findings

- The reported Space / Mia / Adult / Outfit_Techwear fit was inspected read-only. Its fit and attempt are both `FAILED`, with `FRONT: The test fit is unavailable.` and stage `Rendering LEFT_PROFILE`. FRONT and both front three-quarter views are recorded complete, with completed Drafts and Luna Reviews. LEFT_PROFILE has four fit-board slots recorded as QUEUED. Those are saved board statuses. Provider execution was not checked.
- [FittingRoomService](../../zet/services/fitting_room_service.py) converts every fit JSON read error into the same unavailable message. On Windows it bypasses the shared reader that retries brief replacement locks. In the view loop, an exception inside a stage can permanently mark the view failed even after preparation, dispatch, or selection committed. The saved error does not include the underlying exception. The exact I/O failure for this fit could not be established.
- [AIJobCoordinator](../../zet/services/ai_job_coordinator.py) calls fit recovery on recurring collection passes. Recovery submits RUNNING records without reserving the attempt until an executor thread begins. When the pool is busy, multiple callbacks can queue for the same attempt. A delayed callback checks its ID but accepts the same attempt even after it becomes terminal. A disposable probe using the current worker method reproduced a FAILED attempt entering LEFT_PROFILE and trying to finalize FINISHED. A replay can explain why the reported fit still has a failed FRONT error after moving on. No executor trace establishes the specific callback history for that fit.
- [The dashboard controller](../../zet/web/static/fitting_room.js) gates Stop and polling on RUNNING. It joins all fit details in one promise, so a failed detail read prevents rendering the new controls and scheduling the next refresh. A direct view has neither run-level Stop nor active-run polling. [The current Stop API](../../zet/web/fitting_room_router.py) sets intent only for RUNNING and returns full fit detail. Worker cleanup calls Candidate Board's queued-only cancellation and silently skips errors. Accepted work and the stale FAILED case need explicit handling.

## Acceptance

- Brief storage or sharing failures leave a current run recoverable. The same attempt clears its transient message after recovery and continues from committed progress using its frozen template and recipe. It does not reset views twice, duplicate a Draft, or select a winner twice.
- A stale executor callback cannot enter or mutate a terminal or replaced attempt. Persistent invalid, removed, wrong-scope, or corrupt fit data and genuine render, reference, and Luna failures remain diagnosable.
- The overview and direct view expose Stop during preparation, Draft generation, and Luna Review. The action remains usable when a full detail refresh fails after the run is known. An active fit with a failed run record and remaining verified private work offers Stop for that remaining work. Idle failed fits show their error without Stop or polling.
- Stop is idempotent for the displayed attempt. It prevents new dispatch, further winner selection, and advancement. It withdraws owned queued Drafts and clearly reports accepted work settling. Once settled, a stopped live sequence becomes INTERRUPTED and keeps completed views and images. Stopping leftover work from a terminal failure preserves the failure and does not restart the sequence.
- A recovered read clears its refresh message automatically. A failed fit detail request leaves other fit panels usable. Compact progress polling is restricted to visible active work or a known active fit briefly awaiting a successful read.

## Ownership and constraints

`FittingRoomService` owns attempt identity, recovery, stop intent, and public progress. Keep the existing private Candidate Board and AI queue services authoritative for Draft ownership, cancellation, and harvest fencing. The FastAPI router exposes progress and actions, and the controller renders them. Keep existing status values and saved-fit compatibility. Use additive fields or optional ownership metadata where needed. Apply current [fit storage](../../Docs/DATA_MODEL.md), [private fit design](../../Docs/DECISIONS/0089-fitting-room-test-fits.md), [queue cancellation](../../Docs/COMPONENTS/AI_JOBS.md#cancelling-jobs-and-deleting-retained-failures), and [workflow invariants](../../Docs/INVARIANTS.md).

A view name or matching prompt hash alone does not establish queue ownership. Candidate and render-attempt IDs, fit scope, and queue owner must match before Stop affects a render. For the reported legacy record, the unfinished planned private view and its verified board and queue identities can establish the remaining fit-owned work. A legacy mismatch gets an actionable diagnostic and remains available for manual inspection. Accepted execution may finish physically. Use the established owned cancellation or settlement path and prevent late results from advancing the stopped Try it on sequence. Preserve unrelated boards, jobs, and completed selections. Keep the current explicit approval rules for resets and protected images.

## Implementation packets

### WP1 - Fence the fit executor and recover fit reads

- **Files/interfaces.** `fitting_room_service.py` scheduling, fit record reads, worker checkpoints, and private template reads. Reuse `atomic_file_service.read_json` and storage health classification.
- **Work.** Reserve the scoped attempt before submitting through one path shared by start, manual Resume, and coordinator recovery. Release the reservation if submission fails or the callback exits. Require a matching RUNNING attempt at entry and before work or mutations, including finalization. A stop-requested RUNNING attempt enters cleanup only. Recheck identity and intent at protected side-effect boundaries using existing locks and avoid holding locks across queue or model waits. Require the run's frozen source through the active worker path. Resume from persisted reset state, candidate slots, current review, and selected winner, including a board commit followed by a lost fit checkpoint. Retry specifically classified short read failures and use coordinator recovery for observed storage outages. Keep diagnostics and distinguish persistent/unavailable data from recoverable I/O. Clear recovered per-view errors from the same attempt once its view succeeds. Preserve real independent/dependent view failure behavior.
- **Acceptance and validation.** Use a disposable isolated fixture with an executor double. Repeated recovery while queued submits one callback. A delayed terminal callback performs zero work. Inject a sharing error after dispatch and after winner selection, then verify the same attempt continues without repeat dispatch, reset, or selection. Verify genuine bad state stops with a diagnostic. Run Python syntax checks. **Status:** Implemented.

### WP2 - Provide attempt-scoped progress and Stop

- **Dependencies.** WP1 owns executor fencing and the source of truth for attempt state.
- **Files/interfaces.** `fitting_room_service.py`, `fitting_room_router.py`, and narrow fit-owned board integration with `character_asset_container_service.py` if needed. Reuse existing queue cancellation and candidate ownership helpers.
- **Work.** Expose compact, read-only run state with attempt ID, stage, status, Stop availability, cleanup disposition, and board change information sufficient to refresh the active view. Update the existing Stop endpoint to take an expected attempt ID, check it under lock, persist intent, and acknowledge from compact state without loading templates or production detail. Fence new work, reconcile queued withdrawals and accepted work with current owner and attempt checks, and retain durable stopping state if cleanup must retry. Use the current review identity to ensure late Luna results cannot select or advance a stopped or replaced run. Make verified active leftovers on a terminal legacy fit stoppable without reopening the failed sequence. Keep retained Drafts, finished views, and valid Resume behavior.
- **Acceptance and validation.** Use disposable service/API fixtures for stale and repeated Stop requests, queued withdrawal, dispatcher claim race, pending cleanup after restart, Luna completion after Stop, and a legacy FAILED record shaped like the report. Verify an unrelated fit and finished images are unaffected. **Status:** Implemented.

### WP3 - Keep Stop visible and refresh progress

- **Dependencies.** WP2 progress and Stop contract.
- **Files/interfaces.** `fitting_room.js` and its existing page markup only where required.
- **Work.** Use one run-control renderer for overview and direct-view routes. Render Stop from run state independently of full detail, retain last successful scoped controls on a temporary refresh error, and clear the message after success. Handle one failed fit's detail independently. Acknowledge Stop immediately and display settling or an actionable error. Poll compact state while active and visible. Refresh relevant detail on board progress and settling, and refresh idle detail on entry, action, or tab return. Reuse navigation generation and visibility guards so delayed responses cannot replace another fit or universe.
- **Acceptance and validation.** In disposable Playwright checks, fail one detail fetch during an active run, recover it, stop from both routes, and verify the error clears and idle polling stops. Cover a failed record with work, an idle genuine failure, and navigation during a late response. Run `node --check zet/web/static/fitting_room.js`. **Status:** Implemented.

### WP4 - Validate and document the behavior

- **Dependencies.** WP1 through WP3.
- **Files/interfaces.** [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225), [code map](../../Docs/CODE_MAP.md), [testing](../../Docs/Testing.md), and this plan. Update the data model and ADR 0089 if the implementation adds durable attempt or board fields.
- **Work.** Record the fit executor and Stop lifecycle in the owning docs. Run the approved isolated `npm run test:e2e` baseline and `git diff --check`. Record the disposable Fitting Room checks separately because the maintained scenarios do not cover this lifecycle. Archive the plan with the observed results.
- **Acceptance and validation.** Review the final diff for queue ownership, attempt fencing, saved-fit compatibility, and documentation alignment. **Status:** Implemented.

## Validation and review

The reported saved state and original stale-callback defect were verified. A disposable worker probe after the fix confirmed that a delayed callback for a FAILED attempt performs no template read, stage, or finish operation. The approved E2E baseline passed all 20 scenarios. Python compilation, controller syntax, and diff whitespace validation passed. WP2 and WP3 received these focused checks, while dedicated browser interaction and queue cancellation race fixtures remain unverified. Provider execution, Test deployment, and action on the saved live fit were outside this implementation.
