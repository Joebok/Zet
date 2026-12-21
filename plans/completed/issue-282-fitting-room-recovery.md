# Resume recoverable Try it on runs

Status: implementation complete, ready for review.

Related issue: [Zet #282](https://github.com/Joebok/Zet/issues/282). Builds on [#265](../completed/issue-265-fitting-room-progress-stop.md) and the [Fitting Room design](../../Docs/DECISIONS/0089-fitting-room-test-fits.md).

## Goal

Let an operator resume a failed Fitting Room Try it on run when its saved work is
safe to continue. Keep the same fit attempt, its finished views, and its available
Drafts. A failed run ready to resume should show Resume in place of Stop. A run
with a blocker should explain the next action. This change applies to costume and
outerwear fits. Resume is an explicit operator action for failed runs. The existing
automatic recovery for runs saved as RUNNING and AI transport recovery keep their
current roles.

## Current behavior

- The Test API showed B - Fashion and C - Anatomical as FAILED with healthy storage.
  Each has four finished and selected views, one view with four finished Drafts
  and a failed Luna Review, and three unfinished views with three PREPARED
  candidates and one SUBMITTING candidate each. B needs review for
  FRONT_RIGHT_3_4 and renders for LEFT_PROFILE, RIGHT_PROFILE, and BACK_LEFT_3_4.
  C needs review for FRONT_LEFT_3_4 and renders for FRONT_RIGHT_3_4, LEFT_PROFILE,
  and RIGHT_PROFILE. All eight Draft images from the two failed review views were
  served successfully. The candidate template hashes match their saved fit attempts.
- [FittingRoomService](../../zet/services/fitting_room_service.py) records
  string-only per-view errors in fit.json and marks the sequence FAILED.
  Its Resume endpoint admits only INTERRUPTED attempts. Startup and coordinator
  recovery schedule only RUNNING fits. The status projection infers Stop from
  candidate status alone, so a saved SUBMITTING reservation can look like live work.
- The fit runner already uses the saved template snapshot and recipe, skips
  completed views, dispatches PREPARED candidates and runs Luna Review through
  [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py).
  A SUBMITTING slot can reconcile to a live ask, a retained answer, or a failed
  unpublished submission through [ImageProductionService](../../zet/services/image_production_service.py).
  The current runner counts a FAILED slot as occupied and cannot repair it on Resume.
  The shared board service also saves Luna failures as strings. A saved RUNNING Luna
  review with no live worker requires the existing review admission check to settle.
- [The browser controller](../../zet/web/static/fitting_room.js) gates Resume by
  the INTERRUPTED status and has separate overview and direct-view Stop controls.
  [The existing route](../../zet/web/fitting_room_router.py) already passes the
  expected fit attempt ID to Resume.

## Design and acceptance

- Keep the existing fit status model. A failed attempt remains FAILED until
  Resume is admitted. Derive action eligibility and a human-readable blocker in
  FittingRoomService, and share that policy across detail, run-status and mutation
  admission. The server rechecks safety under existing locks when Resume is clicked.
- Save structured failure reasons at the point where evidence is available. Cover
  attributed storage interruption and execution or submission interruption where
  existing queue evidence establishes retry safety. Keep the readable error.
  Distinguish views skipped because an earlier view failed from independent failures.
  A skipped view can continue after its prerequisite recovers. Missing or mismatched
  snapshots, invalid ownership, unavailable required inputs, changed prerequisite
  selections that the run had already bound, provider/content errors without a
  recoverable outcome, and unknown failures require attention. For previously saved
  records, recognize the exact legacy storage and interruption diagnostics emitted by
  the current owners. Require all normal eligibility checks before offering Resume.
  A mix of recoverable and blocking failures reports the blocker.
- Resume the saved attempt in dependency order. Reconcile reserved renders and
  harvest completed answers before sending replacement work. Keep current queued
  and running asks. Dispatch prepared requests using their frozen inputs and retry
  only terminal, recoverable slots through the existing board retry and attempt
  fencing. Fill open slots through the existing Draft preparation path. A view with
  its Drafts already available proceeds to Luna Review and selection. Reuse a
  valid completed review. Keep completed views, selections, Draft identities,
  locks, receipts, and unrelated fit and production boards.
- The overview and direct fit view expose the same server-approved Resume/Stop
  availability. A resumable failed fit shows Resume and hides Stop. A live fit
  can still be stopped. Preserve #265 cleanup for non-resumable terminal fits
  with verified active fit-owned work. A stale SUBMITTING reservation alone does
  not qualify. Keep the deliberate new Try it on action and its replacement
  confirmations on the overview. A visually stale click must fail safely.
- A second storage interruption keeps the fit eligible for another explicit
  Resume once storage is available. An accepted Resume creates at most one fit
  runner and one current transport attempt per slot or review. A successful run
  clears recovered errors and records the existing completion To Do once.

## Impact and constraints

- **Fit owner and API.** FittingRoomService owns attempt eligibility and
  sequencing. Extend existing fit attempt and view error records additively and
  keep reading schema version 1. Expose the action decision on the existing
  routes. Keep list and routine progress reads bounded. Check queue evidence only
  for candidate reservations relevant to a terminal fit, and perform full
  authoritative checks at explicit action admission. Avoid background scans of
  completed images and new idle polling.
- **Shared candidate and review owners.** Keep queue admission, frozen input
  verification, collection and retry with ImageProductionService and
  CharacterAssetContainerService. Preserve failure evidence where these layers
  currently stringify it. Ordinary manual candidate retries and Luna Reviews
  on other character boards retain their existing behavior. Use the existing
  storage health and AI attempt recovery services for storage and transport
  evidence. No new queue protocol, parallel recovery worker, or dependencies.
- **Safety.** Respect universe, fit, view, candidate, and transport ownership.
  Preserve revision and attempt fences for dispatch, collection, review, and
  selection. Validate the saved template and required current references using
  the existing snapshot and preparation checks. Reuse harvested images as saved
  production records. A changed current template or source alone does not
  invalidate a finished image. Use an isolated fixture with prepared responses
  for validation. The reported Test records remain read-only during this work.
- **Knowledge.** Update the Fitting Room section in Local Characters, the Code Map
  recovery route, and the testing record. Update ADR 0089's recovery note for
  explicit failed-run Resume and active-run startup recovery.

## Implementation packets

### WP1 - Preserve and recognize recovery evidence

- **Dependencies:** None.
- **Files and interfaces:** fit.json attempt and per-view errors in
  FittingRoomService. Relevant reconciliation results in ImageProductionService
  and Luna Review results in CharacterAssetContainerService.
- **Work:** Trace typed storage exceptions through wrapping, and use existing
  execution and receipt evidence for unpublished or interrupted attempts. Preserve
  an additive reason beside the existing diagnostic before it is reduced to a
  string. Use a narrowly bounded legacy reader for the two known storage messages
  and confirmed unpublished-render diagnostics. Avoid generic text matching for
  provider errors. Keep the error phase and upstream view when useful for Resume.
- **Acceptance and validation:** A disposable fixture classifies both saved error
  patterns, a dependency skip, and a new typed storage exception as recoverable
  when supported. Unknown errors, missing-template failures, ownership failures,
  and unrelated provider errors remain blocked. Run Python syntax checks and
  the focused fixture.
- **Status:** Implemented.

### WP2 - Admit Resume and reconcile unfinished work

- **Dependencies:** WP1.
- **Files and interfaces:** FittingRoomService, the fit-bound
  CharacterAssetContainerService, and the existing Resume/Stop endpoints.
- **Work:** Extend Resume admission to eligible FAILED attempts and retain
  INTERRUPTED handling. Use the expected fit attempt ID, fit/board scope, locks,
  and active-run reservation to prevent duplicate admission. Check the saved
  snapshot, bound prerequisites and pending work. Continue without the reset
  branch on an already initialized fit. Reconcile SUBMITTING slots before
  deciding whether to wait, harvest or retry. Reuse the existing slot retry path
  and current Luna Review identity guard. If a saved review says RUNNING but its
  worker is gone, let review admission settle the stale identity before waiting.
  Recheck Stop and current fit identity before dispatch, review or selection.
- **Acceptance and validation:** Replay both Test record shapes in an isolated
  fixture. Verify the eight ready images keep their candidate IDs and bytes,
  each failed review runs once over those existing Drafts, and only the remaining
  views dispatch renders. Check mixed PREPARED/SUBMITTING slots, an already
  published ask, a retained answer, an unpublished reservation, and a late
  superseded result. Check double Resume, another storage failure followed by
  Resume, an existing stopped fit, and blocked snapshot or reference admission.
  Assert zero changes to the Original board and zero duplicate completion items.
- **Status:** Implemented.

### WP3 - Share run controls across Fitting Room views

- **Dependencies:** WP2.
- **Files and interfaces:** FittingRoomService detail/run-status and
  [fitting_room.js](../../zet/web/static/fitting_room.js).
- **Work:** Use one server projection and one browser control implementation
  across the overview and direct view. Show a recovery explanation or concrete
  blocker where relevant. Hide Stop for recoverable failures, and retain Stop
  for active runs and verified non-resumable cleanup under #265. Preserve the
  current action request and status refresh behavior. Guard concurrent clicks
  and keep status refresh tied to visible active work and explicit actions.
- **Acceptance and validation:** Verify both routes in a disposable browser
  session using the fixture. Verify Resume takes the failed fit to Running and
  exposes Stop at that point. Verify blocked, stopped and active fits, a stale
  click, and temporary detail-read failure. Run
  `node --check zet/web/static/fitting_room.js`.
- **Status:** Implemented.

### WP4 - Run approved checks and update project knowledge

- **Dependencies:** WP1 through WP3.
- **Files and interfaces:** Local Characters, Code Map, ADR 0089, Testing, and this plan.
- **Work:** Document the operator and recovery behavior, record the isolated
  verification and any gaps, then complete and archive this plan with the change.
- **Acceptance and validation:** Run `npm.cmd run test:e2e` with
  `ZET_WORKER_MODE=1`, including the maintained Character recovery journey for
  queue ownership and late-result fencing. Run `git diff --check` and review the
  final diff. The approved baseline does not cover Fitting Room Resume. Record
  the disposable service and browser results separately. Permanent scenario
  expansion, live provider work, and Test deployment require their usual approval.
- **Status:** Implemented.

## Risks and decisions

- An unconditional rerun replaces working candidates, and resending every
  SUBMITTING slot can duplicate work already accepted by AI_Proxy. The plan
  reconciles each reservation before any retry and uses the frozen request.
- A missing template or changed run binding can look like a temporary problem
  in older string-only records. The narrow fallback only recognizes known legacy
  diagnostics and remains subject to the same authoritative checks as a new failure.
- The compact UI reports the best saved decision. Storage or the fit can change
  before the user acts, so the existing route revalidates under lock and reports
  the current blocker.

## Validation and results

- `npm.cmd run test:e2e` passed all 20 approved scenarios, including Character
  queue recovery and late-result fencing.
- `python3 -B -m compileall -q zet/services/fitting_room_service.py
  zet/services/character_asset_container_service.py` passed.
- `node --check zet/web/static/fitting_room.js` and `git diff --check` passed.
- A disposable Python service fixture passed for saved legacy storage
  diagnostics, dependency skips, blocking errors, frozen template integrity,
  and candidate retry classification.
- Full Fitting Room browser Resume and queue reconciliation replays were not run.
  The approved maintained scenarios do not cover this feature. No live Test fit,
  provider, or render was modified.

The implementation adds failed-run eligibility, saved candidate reconciliation
and retry, and Resume controls on overview and direct-view routes. It retains
active-run Stop controls, completed boards, saved prompts, and current fences.
Documentation was updated in Local Characters, the Code Map, ADR 0089, and
Testing. No new permanent test scenario was added.
