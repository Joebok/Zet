# Downtime rendering page controls

Status: complete, ready for review
Related issue: [Zet #192 - Downtime Controls](https://github.com/Joebok/Zet/issues/192)

## Goal

Add **Downtime Now** and **Turn All Off** to the Downtime rendering page. Reuse
ordinary image-board admission and enrollment ownership so the manual action has
the same budgets, prerequisites and protection as scheduled filling.

Joe approved implementation with "Go go go" on 2026-12-09. No
deployment, live render, permanent test expansion or dependency change is implied.

## Current behavior and evidence

Inspected fetched `origin/main` at
`3a2ebe820c82d10d92e3cb6d4819ec2baf4fa632` on 2026-12-09.

- `zet/web/templates/index.html` has a Downtime rendering page with Refresh,
  Next Downtime Run, image-board rows and scheduled MP4 rows.
- `zet/web/static/downtime_render.js:loadDowntimeBoards` loads the visibility-filtered
  cross-universe list. Each image row calls the enrollment PUT to turn off;
  MP4 rows use a separate Narrative schedule cancellation endpoint.
- `zet/web/downtime_render_router.py` exposes listing and individual enrollment
  GET/PUT only. Listing combines image and export presence for `next_run`.
- `DowntimeRenderService.next_run` is read-only. `waiting` has an estimated `at`;
  `eligible` means ready now and deliberately has `at: null`. Busy, blocked,
  unavailable, disabled, empty, claimed and budget states have no start estimate.
- `DowntimeRenderService.sweep` runs under `AIJobCoordinator`'s existing
  `Locks/coordinator.lock`. It applies the 60-second cadence, fresh AI_Proxy
  activity, idle threshold, global time allowance, idle-episode claim, enrollment
  fencing, typed domain adapters and full-board consumption.
- Domain `fill_downtime` methods own readiness, locks, Final request construction
  and durable slot accounting. `DowntimeRenderRepository` owns version-1
  universe enrollments and their `enrollment_id` values.
- `VideoDowntimeDispatcher` is an independent web-host dispatcher. Its existing
  MP4 admission/replacement contract is separate from image filling.
- The approved E2E suite covers surrounding Character, Minor Character,
  Narrative, Image Generation and queue workflows. It does not assert either new
  control or the downtime admission races. The fast fixture uses a development
  session, where real downtime dispatch must remain disabled.

Primary references: [code map](../../Docs/CODE_MAP.md#current-maintenance-routes),
[AI jobs](../../Docs/COMPONENTS/AI_JOBS.md),
[data model](../../Docs/DATA_MODEL.md),
[ADR 0067](../../Docs/DECISIONS/0067-downtime-rendering.md),
[ADR 0074](../../Docs/DECISIONS/0074-downtime-render-budgets.md),
[invariants](../../Docs/INVARIANTS.md),
[UI guide](../../Docs/UI_STYLE_GUIDE.md), and
[testing policy](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).

## Desired behavior and acceptance

1. Both buttons appear beside the existing page controls and acknowledge clicks
   locally, including keyboard activation. Prevent overlapping page mutations
   while a request is running; show results/errors and refresh list and estimate.
2. **Downtime Now** processes the currently listed image boards in existing
   universe/board order, as one ordinary image admission pass whose idle wait and
   minute cadence have elapsed. It queues ordinary Finals into eligible empty
   slots and consumes full enrollments as the scheduler does.
3. Enable Downtime Now only after a successful current listing, with at least one
   listed image board and an image next-run state of `waiting` or `eligible`.
   Treat `eligible` as an immediate known start, rather than incorrectly requiring
   non-null `at`. An export-only estimate must not enable image admission.
   Recheck eligibility on the server after acquiring the coordinator lease.
4. The action skips only the elapsed idle threshold and the cadence delay. It
   still requires fresh, idle, unblocked AI_Proxy status, enabled runtime and
   available storage. Preserve the existing idle-episode fence and use the
   current time budget at the actual click, shared across all visited boards.
   A budget that fits at a future estimate can fail to fit now; report no current
   slots rather than borrowing a future allowance. No repeated click grants a
   second allowance to the same admitted idle episode.
5. **Turn All Off** disables every image-board enrollment in the displayed
   snapshot, across its visible universes, with the same effect as the individual
   Turn off controls. Disable it when no image boards are listed. Leave newly
   enrolled boards outside that snapshot alone, including disable/re-enable
   replacements of a displayed enrollment.
6. Neither action operates on hidden universe rows or scheduled MP4 exports.
   The issue names boards; retain MP4's separate Cancel scheduled export control
   and independent automatic dispatcher. Label adjacent help to make the image
   board scope clear without changing the requested button text.
7. Turning off enrollment does not cancel jobs already queued, clear candidates,
   or alter selected/locked images. If an automatic pass admitted work before
   the off action acquired the enrollment lock, that work remains queued.
8. Expected prerequisites can skip boards; report admitted image-slot count and
   relevant unchanged/failed counts without implying render completion. Storage
   or unexpected partial failures must remain visible. Refresh after partial
   outcomes and never automatically replay an uncertain admission request.

## Architecture and interfaces

Keep one admission implementation in `DowntimeRenderService`, with an explicit
manual entry mode for the two allowed gate exceptions. The automatic sweep keeps
its default all-universe behavior. Both modes use the same allowance, marker,
domain calls, ordering, consumption and uncertain-failure handling.

Add a focused coordinator entry method for manual image admission, using its
existing app refresh, storage health and coordinator lease. It must call the
shared downtime admission path directly, not run an entire collection sweep or
call domain adapters from HTTP. Lease contention returns an actionable busy
result, not an invisible no-op.

The following are proposed additions, not existing APIs:

- Extend listing with server-owned manual availability and a reason. Calculate
  it from shared image eligibility/projection helpers, independent of exports;
  retain the existing combined `next_run` display contract. Check the actual
  current allowance as well as the projected estimate.
- `POST /api/downtime-boards/run-now` accepts the captured `show_nsfw` value and
  listed board references: `{universe_id, identity, enrollment_id}`. Route through
  the focused coordinator method. Validate identities, known visible universes
  and enrollment membership on the server. Process only still-matching rows.
- `POST /api/downtime-boards/turn-all-off` accepts the same snapshot. A focused
  `DowntimeRenderService` operation resolves the visible universe owners and
  delegates conditional removals to their existing repositories under locks.
  Return disabled, already-absent, changed and failed counts; do not promise a
  cross-universe atomic transaction.
- Both responses distinguish rejected/no-work, completed and partial outcomes.
  Return a conflict for stale eligibility or lease contention and an unavailable
  response for pre-admission storage/status failure. If work was already admitted,
  retain and report the partial result rather than representing it as no work.

Enrollment IDs fence stale browser snapshots against new requests. Recheck each
row under its repository lock, in the same lock order used by the existing sweep.
Do not add a request queue, new worker, new durable operation log, new polling
loop, or new service hierarchy. Existing marker/enrollment formats remain intact.

## Impact and constraints

- Backend owners: `zet/services/downtime_render_service.py`,
  `zet/services/ai_job_coordinator.py`, and
  `zet/repositories/downtime_render_repository.py`.
- Transport/wiring: `zet/web/downtime_render_router.py` and router construction
  in `zet/web/app.py`; inject the existing coordinator, retaining app refresh
  behavior and explicit universe resolution.
- Presentation: `zet/web/static/downtime_render.js` and
  `zet/web/templates/index.html`. Reuse existing button/status styles; add scoped
  CSS in `zet/web/static/zet.css` only if wrapping requires it.
- Shared consumers: dashboard and standalone automatic coordinator hosts,
  Character containers, Minor Characters, Narrative generation, Image Generation,
  existing board toggles and listing. Preserve their default contracts.
- Documentation owners: AI Jobs for admission, Dashboard UI for controls,
  CODE_MAP for entry points, Testing for observed results. Update ADR 0067's
  elapsed-wait statement with the explicit manual exception and cross-reference
  ADR 0074; adjust DATA_MODEL only if its gate description needs clarification.
  No new ADR or serialization migration is needed for this bounded extension.
- Keep `ZET_WORKER_MODE=1`. Never exercise downtime rendering or scheduled video
  export in Dev. Use synthetic status, temporary storage and fake domain adapters
  in disposable checks; real normal-library/Test execution requires Joe's separate
  authorization. No permanent tests or production dependencies are proposed.

## Implementation work packets

### WP1 - Shared manual image admission

- Dependencies: plan approval.
- Files/interfaces: downtime render service and coordinator entry method.
- Work: factor shared read-only activity/eligibility and admission internals;
  retain automatic defaults. Add the manual mode with only cadence/idle-wait
  exceptions, current allowance, snapshot filtering, enrollment fencing and
  structured admission results. Acquire existing storage guards and coordinator
  lease before revalidation/admission.
- Acceptance: a waiting idle proxy can admit immediately; automatic mode still
  waits. Busy/stale/blocked/Dev/claimed states cannot admit. Two manual or
  manual/automatic callers cannot duplicate a grant. Unexpected reservation
  failures stop later admissions and retain the episode claim.
- Validation: disposable Python 3 service checks under temporary roots, with
  frozen clocks/status and fake adapters. Include one real completed-slot domain
  case in an isolated fixture, proving full-board consumption without mutation of
  its selected/locked image or production record. No provider calls.
- Status: complete. Shared admission and coordinator entry verified by disposable checks.

### WP2 - Snapshot enrollment removal and HTTP actions

- Dependencies: WP1's coordinator interface and response outcomes.
- Files/interfaces: downtime repository/service, router and app construction.
- Work: add conditional bulk removal using current repository storage/locks;
  validate snapshot identities and visibility before mutation. Add thin POST
  actions and coordinator injection. Expose authoritative manual availability
  from listing without letting export-only estimates authorize image filling.
- Acceptance: all four board kinds and multiple visible universes work; hidden,
  unlisted and newly replaced enrollments survive. Off leaves queued jobs and
  creative bytes unchanged. Stale/busy and partial errors are distinguishable.
- Validation: disposable service and HTTP checks with temporary enrollments;
  include mixed-universe visibility, changed enrollment IDs, repeated off,
  lease contention and a per-universe write failure. Check automatic/manual
  transport behavior and guard rejection in the real Dev fixture.
- Status: complete. Conditional removal, storage failures and HTTP outcomes verified.

### WP3 - Page controls and feedback

- Dependencies: WP2's listing and POST contracts.
- Files/interfaces: downtime JS, page markup, existing styles if needed.
- Work: render the two buttons, shared page mutation state, captured list
  references and visibility, adjacent progress/results and disabled reasons.
  Reject stale load/action responses after visibility/navigation changes using
  the existing sequence pattern. Refresh after every outcome that may have
  changed state and emit the existing downtime-refresh event for board toggles.
- Acceptance: waiting and ready-now states enable correctly; no-estimate,
  export-only, empty and load-error states disable safely. Pending clicks cannot
  overlap; partial failures stay visible after refresh. No new timer or retry.
- Validation: `node --check zet/web/static/downtime_render.js`; disposable
  Playwright check using mocked listing/action responses for enabled UI states,
  keyboard activation, double clicks, visibility changes, result persistence
  and wrapped controls. Inspect a desktop and narrow-viewport screenshot.
- Status: complete. Browser/API checks and desktop/narrow screenshots verified.

### WP4 - Regression, documentation and review handoff

- Dependencies: WP1-WP3 complete.
- Files/interfaces: affected docs listed above and this plan; existing tests
  remain unchanged unless a repair preserves their approved purpose.
- Work: run approved validation serially, fix failures in scope, review final
  diff, update documentation with actual evidence and limitations, complete and
  archive this plan. Follow issue delivery workflow once implementation is
  authorized; no merge/deployment without Joe's approval.
- Acceptance: requested controls and isolated admission cases pass; no unrelated
  behavior/creative-data changes; evidence distinguishes software checks from
  real render completion.
- Validation: `npm.cmd run test:e2e` (20 approved scenarios), JS syntax,
  Python 3 AST parsing of changed Python modules, and `git diff --check`.
- Status: complete. Approved baseline, affected docs and final diff reviewed; final
  committed-revision repeat validation precedes PR delivery.

## Validation and remaining risks

The full baseline checks adjacent workflows, especially S2 domain publication,
S3 Narrative jobs, S4 cross-universe collection, Minor Character and Image
Generation. It does not establish manual downtime eligibility, concurrency or
live rendering; the disposable service/HTTP/browser checks above cover the new
software behavior without expanding maintained coverage.

Admission can take time while domain services prepare requests. Keep the existing
serialized admission behavior and show pending feedback; introduce no separate
background runner. A lost HTTP response may follow successful admission, so the
client refreshes instead of automatically replaying. The existing marker and
durable slots remain authoritative after interruption.

Visibility can change during an action; retain its captured scope for the server
request and invalidate presentation results for a different view. A future
automatic pass may process hidden universes normally, but these page actions
must not extend beyond the listed snapshot.

Planning validation observed: source/test inspection and a Python 3 check of all
relative Markdown link targets and prohibited dash characters passed. No
application tests, model calls, image renders or MP4 exports were run while
planning. The staged plan must pass `git diff --cached --check` before publishing.

## Progress and decisions

- 2026-12-09: Read issue body (no comments), relevant docs and authoritative
  scheduler, repository, router, UI, dispatcher and approved-test assertions.
- Applied `in-progress`. No retained issue-192 worker claim, matching branch or
  open PR was found. Created and attached isolated worktree
  `C:/Users/Joe/.codex/worktrees/issue-192/Zet` on
  `codex/issue-192-downtime-controls` from fetched `origin/main`; verified root and
  branch before the first repository file write. Primary checkout left unchanged.
- Scope decision for review: both buttons operate on listed image boards;
  scheduled MP4 exports retain separate controls. Ready-now is a known immediate
  start, even though the existing projection uses null `at` for that state.
- Joe approved all packets with "Go go go"; implementation resumed under
  [issue progress and plan review](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review).
- WP1-WP3 complete: both page actions use the existing domain admission and
  enrollment owners. No new process, durable format or polling loop was added.
- Review refinement: only domain prerequisite exceptions are skipped. A failed
  enrollment write after reservation is a partial failure and retains its claim.
  Manual passes use one settings snapshot for projection and current allowance.
- WP4: 56 disposable backend/HTTP and 28 browser/API checks passed. The real
  Image Generation completed-board adapter consumed enrollment while preserving
  saved board/selected image bytes. The actual Dev API rejected dispatch. UI
  success cases used mocked responses; screenshots were inspected at 1400px and
  390px with no horizontal overflow.
- `npm.cmd run test:e2e` passed all 20 scenarios in 2.2 minutes. A non-fatal
  Windows workflow-read PermissionError was logged during Costume Wizard; that
  scenario and the suite passed. Preserve this observation without unrelated
  workflow-reader changes. Final revision-bound validation is recorded in the
  delivery and ignored `test-results/issue-192/validation-final.json`.
- Prepared the existing declared Python/npm dependencies. A disposable fixture
  initially placed inside the worktree was correctly rejected by Task workflow
  storage guards; browser validation instead used the existing fixture with all
  runtime state under the system temporary directory. No environment-policy
  bypass or dependency change was made.
- Updated AI Jobs, Dashboard UI, code map, data model, ADR 0067 and Testing. No
  additional ADR or permanent test scenario was needed. No Test acceptance was
  requested; merge and deployment remain Joe's decision.

## Final results

Implemented Downtime Now and Turn All Off for the listed image-board snapshot,
with shared budgets/admission, visibility/enrollment fencing, local feedback and
partial failure reporting. Completed all four work packets and archived the plan.

Validation: approved E2E baseline (20/20), disposable backend/HTTP (56),
browser/API (28), inspected desktop/narrow screenshots, Python AST, JS syntax,
added documentation link targets and diff whitespace. No permanent tests were added.

Limitations: real downtime renders and MP4 export were not run. Dev dispatch
remains disabled; success-state browser checks use mocked responses. Existing
time budgets are estimates rather than completion deadlines. No merge or
deployment was performed. Next action: Joe's PR review and choice of merge or
explicit deployment to Test.
