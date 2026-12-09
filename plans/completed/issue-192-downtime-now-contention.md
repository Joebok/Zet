# Downtime Now waits for coordinator collection

Status: complete, ready for review
Related issue: [Zet #192](https://github.com/Joebok/Zet/issues/192)
Report: [latest failure comment](https://github.com/Joebok/Zet/issues/192#issuecomment-7557357315)

## Goal

Make an enabled Downtime Now action queue eligible image-board work when routine
background collection briefly owns the coordinator lock. Preserve the original
manual admission contract and distinguish persistent coordinator contention from
AI_Proxy image activity. This is a follow-up to the deployed
[controls implementation](../completed/issue-192-downtime-controls.md).

Planning only is authorized. Approval is required before implementation under
[issue progress and plan review](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review).
Do not merge, deploy, render real downtime work, add permanent tests or change
dependencies as part of this plan's approval.

## Current behavior and evidence

Inspected fetched main `33bce6a1` on 2026-12-09, including the latest report:
Production shows an estimated start, enables Downtime Now, then displays
"Downtime processing is busy. Refresh before trying again." No jobs queue.

- `zet/web/downtime_render_router.py:run_now` emits that exact message when
  `AIJobCoordinator.run_downtime_now` raises any `TimeoutError`. This is separate
  from the structured `reason: busy` returned for active proxy image jobs.
- `zet/services/ai_job_coordinator.py:run_downtime_now` acquires
  `Locks/coordinator.lock` with `timeout=0.05`, matching the intentionally short
  automatic `sweep` timeout. It checks storage and calls manual admission only
  after acquiring that lock.
- `_sweep` holds the lock across cleanup, adoption, job collection, universe
  recovery, maintenance and downtime admission. Dashboard collection wakes every
  two seconds. `zet/scripts/auto_harvest_ai_answers.py` can also run a coordinator
  against the same roots. The lock may be occupied with no image renders running.
- `workflow_storage.file_lock` uses a process-local RLock and an OS file lock.
  Its normal timeout is 30 seconds; the OS contention retry sleeps 50 ms.
  Lock files intentionally persist and must not be deleted to clear contention.
- `DowntimeRenderService.run_now` already bypasses idle duration and minute
  cadence. `_manual_context` rereads current proxy activity, episode marker and
  settings under the coordinator lock. There is no second automatic idle-duration
  gate on this manual path. Keep this implementation authoritative.
- A disposable check invoked the actual coordinator entry method with its real
  file lock under a temporary root. While another thread held the coordinator
  lock, it raised `TimeoutError` after 0.059 seconds and never called admission.
  After release, the same entry reached a stub admission exactly once. No real
  queue, config, library or provider was used.
- Prior ignored checks in `test-results/issue-192/check_backend.py` deliberately
  expected immediate rejection of a second manual caller. They checked exclusion
  but did not assert that a click survives ordinary collection and proceeds once
  the lock becomes free. Existing maintained E2E scenarios do not cover that task.

Diagnosis: the 50 ms user-action lock timeout is a demonstrated failure mechanism
consistent with the report. The exact Production lock holder and duration have
not been measured. The router's broad timeout translation also prevents its
message alone from proving which acquisition or nested operation timed out.

## Desired behavior and acceptance

1. With listed boards, an estimated start and fresh idle proxy status, a click
   remains pending through brief collection contention and admits eligible Finals
   once the coordinator lock is available. No second click or page refresh is
   required for ordinary contention.
2. The request waits a bounded period. If the coordinator remains occupied,
   return an explicit coordinator-contention outcome without calling admission or
   changing cadence, episode, enrollment or creative state for that request.
3. Revalidate after acquisition. If collection queued work first, proxy activity
   changed, status became stale, a budget changed, or an enrollment was replaced,
   use the existing current-state rejection/fencing rules. Do not grant a second
   allowance to the same idle episode.
4. Pending feedback identifies that the request may wait for background
   processing. Keep controls disabled until it settles, preserve error/result
   feedback after refresh, and do not automatically replay a POST.
5. Manual/manual and manual/automatic callers remain serialized across threads
   and processes. Automatic sweeps retain their 50 ms fail-fast acquisition and
   two-second loop. Turn All Off, MP4 scheduling and domain admission stay intact.
6. A timeout from storage or another operation after lock acquisition must not be
   described as failure to acquire the coordinator. Preserve existing partial
   admission reporting when reservations may already exist.

## Architecture and impact

Keep the existing coordinator lock and shared downtime service. Give only the
explicit manual action the normal bounded `file_lock` wait (`timeout=30`, matching
the helper default). Do not change shared lock semantics, split the coordinator's
critical section, add a scheduler/request queue, or introduce a persistent job
record for this fix. The helper has separate local-thread and OS acquisition
stages; its timeout is not a hard end-to-end HTTP deadline.

Scope the acquisition catch to entering the lock context, before storage checks
or admission. Use the existing rejected-result contract with a specific
`coordinator_busy` reason. The HTTP route maps that rejection to 409; unexpected
or pre-admission operational timeouts receive an accurate unavailable response,
not the coordinator-busy message. Never convert an uncertain admission into a
safe retry. Prefer an explicit context acquisition scope over a new lock service.

Affected implementation owners:

- `zet/services/ai_job_coordinator.py`: manual acquisition wait and classification.
- `zet/web/downtime_render_router.py`: HTTP translation at the transport boundary.
- `zet/web/static/downtime_render.js`: pending text and coordinator-busy reason.
- `zet/services/downtime_render_service.py`: shared eligibility/admission remains
  authoritative; change only if focused checks expose a related contract defect.

Shared consumers include dashboard and standalone coordinators, Character,
Minor Character, Narrative and Image Generation board adapters. No serialized
format, configuration setting, app construction, global lock behavior or domain
ownership changes are proposed. Documentation owners are
[AI Jobs](../../Docs/COMPONENTS/AI_JOBS.md),
[Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md) and
[Testing](../../Docs/Testing.md). Update CODE_MAP only if entry-point ownership
changes. No new ADR or data migration is needed.

## Implementation work packets

### WP1 - Wait for the shared coordinator and classify contention

- Dependencies: plan approval.
- Files/interfaces: coordinator manual entry and downtime router; existing
  `run_downtime_now(payload)` and structured rejected results.
- Work: give manual acquisition its bounded wait, isolate acquisition timeout
  handling, add `coordinator_busy`, and remove the route's broad busy translation.
  Retain health checks and fresh shared admission inside the acquired context.
- Acceptance: a collector holding the real lock for longer than 50 ms can release
  it and allow the waiting manual request through once. Persistent contention
  returns 409 with no admission or marker mutation. A nested timeout is not
  mislabeled. Automatic sweeps still skip a held lock promptly.
- Validation: disposable Python 3 service/ASGI checks with temporary roots and
  fake domain adapters. Exercise same-process threads and a separate lock-holder
  process, release-after-wait, exhaustion using an injected short test timeout,
  and storage failure. Assert admission call counts and marker bytes.
- Status: complete. Manual admission waits on the existing 30-second lock bound;
  only acquisition timeout becomes `coordinator_busy`.

### WP2 - Explain the wait and verify revalidation and races

- Dependencies: WP1's `coordinator_busy` response contract.
- Files/interfaces: downtime JS; disposable checks under ignored
  `test-results/issue-192/`, not maintained test sources.
- Work: update local pending and contention feedback. Adapt the prior disposable
  concurrency checks to release the holder while a second request is waiting,
  rather than synchronously expecting immediate failure. Use the real coordinator
  and admission path with synthetic status and fake fills for the success case.
- Acceptance: one click waits then queues expected slots once; a second manual
  request rechecks the episode and cannot duplicate them. Include automatic
  admission winning first, status becoming busy/stale while waiting, replaced
  enrollments and current-budget changes. Verify snapshot/visibility scope,
  development rejection and existing partial results. Exercise a real completed
  board adapter and confirm selected/locked image and production bytes survive.
- Validation: `node --check zet/web/static/downtime_render.js`; disposable
  backend/HTTP checks and a delayed-response Playwright check for pending controls,
  double clicks, coordinator error persistence and refresh without POST replay.
  Browser success mocks verify presentation only; backend success must actually
  wait on the real lock. No recurring polling or real render dispatch.
- Status: complete. Pending UI explains the wait and coordinator contention has a
  specific response.

### WP3 - Validate, document and hand off

- Dependencies: WP1 and WP2.
- Files/interfaces: affected AI Jobs, Dashboard UI and Testing documentation,
  this plan and the eventual draft PR.
- Work: run the existing approved baseline serially, fix scoped failures, inspect
  the final diff, record observed evidence and limits, then archive the completed
  plan. Commit/push the implementation and open/update a draft PR under the issue
  workflow when authorized. Do not mark this reopened report complete merely
  because the original PR was merged.
- Acceptance: concurrency and affected domain checks pass; no unrelated changes,
  permanent tests or dependencies. Evidence distinguishes fake admission from
  actual live rendering. Review handoff states the remaining rollout step.
- Validation: `npm.cmd run test:e2e` (20 approved scenarios under the existing
  shared test lock), changed Python AST parsing, JS syntax and `git diff --check`.
  Record candidate SHA and results. No live Narrative check is requested.
- Status: complete. The approved E2E baseline passed all 20 scenarios.

## Constraints, risks and alternatives

Keep `ZET_WORKER_MODE=1`. Dev downtime dispatch and scheduled video exports remain
disabled. All focused checks use temporary roots, synthetic activity and fake
adapters; live/test source data remains read-only. Permanent coverage expansion
requires Joe's explicit approval. Completed-image validation follows
[ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).

A genuinely long collection pass can exceed the bounded wait. Report that
accurately rather than promising admission or automatically retrying. If isolated
checks reveal sustained lock starvation, record it and reassess before expanding
into coordinator scheduling/refactoring. Do not delete locks, weaken episode
fencing or bypass storage/AI_Proxy checks to make the button succeed.

No live acceptance or deployment is required by this plan. After implementation,
Joe may authorize Test/Production acceptance: with a real eligible board and idle
proxy, click once before the estimated start, confirm ordinary Final jobs queue
within budget, and confirm a second click cannot repeat the episode allowance.
Such execution would dispatch real downtime work and needs separate authorization.

## Progress and observed validation

- 2026-12-09: Read issue body and all four comments, selected current documentation,
  source owners and previous disposable checks. Applied `in-progress`.
- No retained issue-192 worker claim was found. Reused attached issue worktree
  `C:/Users/Joe/.codex/worktrees/issue-192/Zet`, branch
  `codex/issue-192-downtime-controls`. Fetched and merged current main; verified
  root/branch and an identical tracked tree to `origin/main` before this plan write.
  Primary checkout and the original completed plan remain unchanged.
- Reproduced the 0.059-second contention failure and successful admission entry
  after release with the actual coordinator and file lock. No code was changed.
- Planning link/punctuation checks and the real-lock contention reproduction
  passed before implementation. Validation results will be recorded below.
- Implementation validation: the real coordinator waited 0.314 seconds for a
  held temporary file lock, then reached fake admission once. An ASGI route check
  mapped acquisition timeout to HTTP 409 `coordinator_busy`. Python AST and JS
  syntax checks passed. `npm.cmd run test:e2e` passed all 20 scenarios in 2.3
  minutes. `git diff --check` passed. No permanent tests or dependencies added.

## Final results

Downtime Now now waits up to the normal 30-second workflow lock bound for
background collection, rechecks current admission under the shared lease, and
reports sustained lock contention separately. Automatic sweeps retain their
short fail-fast behavior. Pending feedback explains the wait. The existing
approved 20-scenario baseline and focused temporary-root lock/HTTP checks passed.
No permanent test or dependency was added; no real rendering or deployment was
performed. Implementation is committed on the issue branch and ready for review.
