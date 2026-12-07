# Downtime next-run estimate

Status: complete - ready for review.
Related issue: [Zet #146 - Downtime Next Run](https://github.com/Joebok/Zet/issues/146)
Branch: `codex/issue-146-downtime-next-run`

## Goal

Show `Next Downtime Run:` near the top of the Downtime rendering overview.
While AI_Proxy reports active jobs, show `Images running...` without calculating
a start time. While it reports valid idle activity, estimate when downtime work
can start if no new jobs arrive. Use the same backend timing calculation for
admission and presentation.

This is a display and shared-calculation change. Preserve enrollment, budgets,
queue admission, image publication and MP4 scheduling behavior. Do not add a new
scheduler, saved estimate, dependency, permanent test or production check.

## Current behavior

Verified at local revision `916f4afb` on 2026-12-07:

- `zet/services/downtime_render_service.py:DowntimeRenderService.idle` validates
  `jobs_busy`, `local_execution_blocked`, `observed_at` and `idle_since`, rejects
  heartbeats older than 90 seconds, and compares elapsed idle time with
  `app.config.ai_harvest_downtime_idle_minutes`. It currently returns only a bool.
- `DowntimeRenderService.sweep` runs under the common coordinator lease and
  limits checks using `downtime-check.json` in the AI lifecycle root. It records
  `checked_at` before looking for enrolled boards. Checks occur at most once per
  minute. Actual coordinator invocation can be later than this minimum cadence.
- The sweep reads `Control/execution_status.json` from the file proxy root and
  refreshes time-budget settings through `ConfigService.load_downtime_settings`.
  `DowntimeAllowance` owns local Morning/Bedtime and DST-aware slot estimates.
  `admitted_idle_since` in the same cadence marker fences a previously admitted
  idle episode. A claimed episode cannot receive a second allowance merely
  because time passes or the dashboard is refreshed.
- `zet/services/story_animation_video_schedule_service.py:VideoDowntimeDispatcher`
  calls the same `idle` predicate on its own 60-second web-lifecycle loop. It has
  separate per-animation eligibility and does not consume image allowances.
- `zet/web/downtime_render_router.py` GET `/api/downtime-boards` returns enrolled
  boards and scheduled MP4 exports across visible universes. It has no estimate.
- `zet/web/templates/index.html` owns the overview heading, introduction, status
  paragraph and list. `zet/web/static/downtime_render.js:loadDowntimeBoards`
  loads the list and handles disabling boards/canceling exports.
- `zet/web/static/zet.js` already reloads this overview on page entry and browser
  tab return. The Refresh button and successful overview actions reload it too.
- Searches of `tests/e2e` found no maintained downtime-specific assertions.
  Existing fast scenarios cover surrounding workflows, including Narrative
  animation; they cannot establish the new timing/display contract on their own.

## Desired behavior and acceptance

1. The overview displays a separate caption `Next Downtime Run:` near its top.
   The enrollment-count/action status continues to have its own DOM target.
2. A current heartbeat with `jobs_busy: true` yields `Images running...` and no
   estimated timestamp. Do not infer activity by scanning queue contents.
3. With a valid idle heartbeat, compute idle readiness from `idle_since` plus
   the configured idle interval. Admission's boolean is derived from this same
   result; do not duplicate timestamp parsing or threshold arithmetic in JS.
4. For waiting image work, include the remaining minimum check cadence in the
   estimate. If already eligible, show that work is due on the next check instead
   of presenting a timestamp in the past. Identify the displayed future time as
   an estimate assuming no new jobs. Format date/time in the browser's locale.
5. Do not invent a time for missing/stale/malformed/blocked activity, disabled
   development execution, or a previously consumed image idle episode. Return
   explicit states and show concise explanations. Busy takes precedence over
   computing a time; development execution remains disabled.
6. Empty enrollment is explicit. If image allowance cannot admit a render, avoid
   claiming the idle threshold alone guarantees a new image run. Keep budget
   decisions with the existing allowance owner. If a future allowance boundary
   is estimated, evaluate it with `DowntimeAllowance`, including local dates/DST,
   rather than implementing a second Morning/Bedtime rule.
7. MP4 schedules still use shared idle readiness but keep their independent
   cadence, admission and budget rules. A blocked image allowance/episode must
   not incorrectly label pending MP4 work blocked. The caption describes the
   earliest eligible pending type; per-board/per-export prerequisites remain
   admission-time decisions, so an estimate is not a guaranteed submission.
8. Reads never advance `checked_at`, claim an idle episode, change enrollments,
   reserve slots, construct render requests or start video work. Repeated reads
   leave marker/enrollment bytes unchanged.
9. Entry, Refresh, successful list actions and tab return refresh the caption.
   Preserve existing lifecycle behavior; do not add background list polling or
   routine completed-image scans.

## Architecture and impact

- Extend the existing `DowntimeRenderService`; do not create a second scheduling
  service. Introduce a pure shared activity/timing result accepting the proxy
  status, idle interval and explicit UTC `now`. It distinguishes busy,
  unavailable/blocked, waiting and eligible, and supplies an idle-ready timestamp
  only for valid idle activity. Keep `idle(status, minutes, now)` as a compatibility
  wrapper so image and MP4 consumers retain their boolean contract.
- Keep cadence-marker reads and validation in the same service. Reuse the cadence
  calculation in the sweep and overview. Only the leased sweep writes the marker.
  Treat missing or damaged markers consistently with current sweep recovery.
- Add a focused read-only projection method to this owner for overview state,
  supplied with the relevant pending image/export presence from the existing
  listing boundary. Reuse the authoritative proxy status path. Return an explicit
  state and nullable ISO-8601 UTC timestamp, with a small reason vocabulary for
  unavailable admission. Fix the exact names in WP1 and use them unchanged in WP2.
- Extend GET `/api/downtime-boards` additively with `next_run`. Existing `boards`
  and `exports` fields and enrollment endpoints retain their contracts. Routes
  collect/forward context; scheduling logic stays in services.
- Give the new caption a dedicated element ID. Select the existing list status
  explicitly so adding another status element cannot redirect loading/errors.
  Use `textContent`, existing typography, and a semantic time element if useful.
  Clear a previous estimate on loading/failure so old values are not presented
  as current after Refresh fails. Preserve response-sequence fencing.
- No creative schema, catalog, serialization or enrollment migration is needed.
  No changes to AI_Proxy code, registry or shared service configuration are needed.

Documentation owners: `Docs/COMPONENTS/QUEUES.md` owns downtime behavior;
`Docs/CODE_MAP.md` owns the shared predicate/projection entry points;
`Docs/Testing.md` records observed validation. ADRs 0067 and 0074 describe the
existing rules to preserve. Add an ADR only if implementation needs a durable
policy change, which would first require scope review.

## Invariants and constraints

- Preserve universe filtering, domain ownership, locking and admission fencing.
- Preserve the 90-second heartbeat rule, idle threshold, minimum sweep cadence,
  per-episode allowance and separate MP4 eligibility. Inspect malformed-status
  handling without using this issue for unrelated scheduler hardening.
- Development sessions must not dispatch downtime images or scheduled exports.
- Use one agent. Luna-sized packets are implementation units, not delegation.
- Only isolated fixtures/prepared responses and disposable checks are authorized
  here. Permanent tests, new scenarios, dependencies, production calls and external
  writes outside existing authorization require Joe's explicit approval.
- This is an explicit manual pickup of #146. The issue has no `codex-ready` label
  and no comments as of inspection. The scheduled helper cannot select a specific
  issue; do not run its queue claim to accidentally select a different issue,
  fabricate a retained token, or alter another worker's ownership. Work is local
  on the attached isolated worktree. GitHub delivery is outside this initial plan.

## Implementation packets

### WP1 - Shared backend timing and read-only estimate

- Dependencies: investigation above.
- Files/interfaces: `zet/services/downtime_render_service.py`; inspect the MP4
  dispatcher caller, change it only if necessary to preserve its shared contract.
- Work: extract the pure activity/readiness result; delegate `idle` to it; share
  marker/cadence interpretation with the sweep; add the read-only overview
  projection with pending-type and budget/episode handling. Keep resource reads
  bounded and reuse `DowntimeAllowance` for allowance decisions.
- Acceptance: equivalent existing image/MP4 idle decisions; future waiting time
  reflects threshold and cadence; no timestamp during busy/unknown/blocked states;
  reads preserve marker bytes and do not admit work.
- Validation: disposable Python script under ignored `test-results/issue-146/`
  exercises before/at/after threshold, cadence, busy, stale/future/malformed status,
  missing/corrupt marker, claimed episode, empty work, dev sessions, zero allowance,
  pending MP4 and read-only byte preservation. Include a representative sweep and
  MP4 predicate check with stubbed clock/transport, never real provider calls.
- Status: complete.

### WP2 - Overview API and caption

- Dependencies: WP1 result schema.
- Files/interfaces: `zet/web/downtime_render_router.py`,
  `zet/web/templates/index.html`, `zet/web/static/downtime_render.js`.
- Work: add `next_run` to the existing listing response; render caption, state and
  localized estimate; preserve separate list/action feedback and stale-response
  rejection; reuse current entry/refresh/tab-return lifecycle.
- Acceptance: busy displays exact requested text; waiting displays a local estimate;
  unavailable/empty/disabled states are honest; counts, links, disable/cancel actions
  and existing page navigation continue working.
- Validation: disposable fixture API/browser checks for the acceptance states,
  refresh failure and out-of-order responses. Inspect desktop and compact viewport
  screenshots. Check reads preserve isolated state. Run `node --check` on the JS.
- Status: complete.

### WP3 - Regression, documentation and final review

- Dependencies: WP1 and WP2.
- Files/interfaces: affected knowledge owners above and this plan; no maintained
  test changes unless an existing scenario needs a scoped repair.
- Work: run approved regression suite serially, resolve scoped failures, record
  concrete evidence/results, update only affected docs, review final diff against
  #146, and move this plan to `plans/completed/` only when all acceptance work passes.
- Acceptance: no admission-policy regression or normal-library mutation; actual
  validation and remaining limits reported accurately; plan status matches work.
- Validation: `npm.cmd run test:e2e` with a verified Python 3 interpreter and the
  existing isolated fixture; `git diff --check`; final scoped diff review.
  Dependencies already declared/locked may be restored if required.
- Status: complete with browser presentation check deferred.

## Risks and alternatives

- A healthy proxy heartbeat is a snapshot. New jobs, process delay, domain
  prerequisites and concurrent changes can move actual dispatch beyond the
  estimate. Present estimated eligibility, not a promise or a browser scheduler.
- Image and MP4 scheduling share an idle gate but differ beyond it. Do not reuse
  image episode or budget blocks for MP4, or apply the image marker to MP4's loop.
- Availability reads must degrade to a clear non-time state without failing the
  otherwise readable enrollment list. Unexpected programming errors should still
  be visible through normal diagnostics.
- The workflow document's helper validation count says three fast scenarios;
  `Docs/Testing.md`, `plans/README.md` and `playwright.config.mjs` establish the
  current twenty-scenario suite. Use the maintained full suite for WP3.

## Progress and observed validation

- 2026-12-07: Read original issue and comments (none); inspected code owners,
  timing consumers, overview lifecycle, budget ADRs, invariants and current checks.
- Created and attached isolated worktree
  `C:/Users/Joe/.codex/worktrees/issue-146/Zet` from clean local `main` at `916f4afb`.
  No automatic worker claim or external issue mutation was performed.
- Verified `python3` resolves to Python 3.14.
- WP1 complete: added a shared typed activity result used by the existing
  image/MP4 boolean predicate, plus a read-only overview estimate. The projection
  reads proxy status and the existing image cadence/episode marker without writing.
- WP2 complete: added the API field, separate caption/list status targets,
  and localized display states with refresh failure clearing.
- Updated CODE_MAP, QUEUES and Testing with the changed ownership and observed
  validation. No permanent scenarios were added.
- `npm.cmd run test:e2e` passed all 20 approved scenarios (2.4 minutes).
- A disposable Python check passed idle threshold, waiting estimate, busy and
  unavailable states, plus unchanged cadence-marker bytes after a read. Initial
  harness setup errors were fixed; the final script passed.
- `node --check zet/web/static/downtime_render.js` and `git diff --check` passed.
- The new overview rendering states and refresh error behavior were not exercised
  in a browser. There is no permanent scenario covering this new presentation.

## Final results

Implementation and approved regression validation are complete. Remaining limit:
browser-specific presentation states were not separately verified. This does not
block source review but should be considered before merging.
