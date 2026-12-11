# Cancel and discard stuck AI jobs

Status: complete; validated in the isolated feature worktree, not deployed.
Related issue: none supplied. Plan and implementation authorized on 2026-12-10.

## Goal

Let Joe cancel unwanted jobs from AI Queue, including jobs that remain queued,
running or stuck in recovery. Cancelled work must stop appearing as active,
must never apply a late result, and must not restart automatically. Discard job
payloads without collecting or saving their outputs. Preserve existing creative
assets, selected/locked images and unrelated jobs.

Use job `f114f62e0f874600b68521a7a7da1df4` as the initial operational acceptance
case after implementation approval. Joe explicitly wants its outputs discarded.
Joe initially limited work to planning, then approved clearing the named job and
implementing the fixes. The named job has now been discarded through the running
dashboard API; its durable deletion marker confirms physical cleanup completed.

## Current behavior and evidence

- `zet/web/static/ai_queue.js` exposes Delete job only on HARVEST_FAILED and
  RECOVERY_REQUIRED rows. Queued, held and running jobs have no equivalent action.
- `DELETE /api/ai/jobs/{job_id}` in `zet/web/app.py` delegates through
  `ZetApp.delete_failed_ai_job` to `AIJobCleanupService.delete`.
- Despite its historical name, the backend deletion command does not require
  a failure status. It commits a producer-local DeletedJobs fence, immediately
  hides the row, and defers cleanup to coordinator sweeps. It rejects explicit
  foreign producers, conflicting IDs and unsafe linked paths.
- `AIJobCleanupService._delete` waits while Ask or Running exists. It never
  withdraws a ready Ask, so a queued abandoned request can remain dispatchable
  and retain transport files indefinitely after local deletion.
- `FileProxyClient` rejects publication for deleted identities.
  `AIJobService`, `AIJobCoordinator`, query discovery and repository readers
  already consult deletion markers. Reuse this authoritative fence.
- `ImageProductionService.cancel_queued` already competes with dispatcher claim
  by atomically renaming the exact Ask to a hidden `.withdrawn` sibling. It is
  image-specific and commits a domain slot change before its cleanup. Its
  `finish_withdrawal` removes local state and the recovery journal.
  Reuse/generalize only the transport operation; preserve domain commit policy.
- The runtime StorageRecovery journal records the named job as a final ComfyUI
  costume-dressing render, universe Space, character Syn, phase Adult, consumer
  zet-character-containers, created 2026-12-07T00:53:50Z. This is saved evidence,
  not proof of its current execution state. No exact Ask/Running/Answer directory
  was found in the repository config's D:/Zet/AI_Queue during this inspection.
  Resolve the actual active release configuration and journal/request identities
  before operational cleanup; do not infer missing files from a cached row.
- Docs/COMPONENTS/QUEUES.md still describes deletion as refusing active work;
  current code and Docs/COMPONENTS/AI_JOBS.md describe the newer immediate fence.
  Correct this contradiction with the affected documentation update.

## Desired behavior

1. Each locally owned active or stuck AI Queue row offers **Cancel job** without
   requiring a timeout or failure classification. Existing retained-failure
   deletion remains available. Age is information, not an automatic failure rule.
2. Confirmation identifies the job and says its output will be discarded. A
   running provider may finish, but its result will not be applied. No bulk action.
3. Successful cancellation durably fences the identity before acknowledging it,
   removes it from active counts/feed and prevents recovery or continuation replay.
4. A queued Ask is withdrawn atomically and cleaned up. A race won by the
   dispatcher still commits discard intent and fences the late answer. Never
   delete a Running directory out from under a worker or send a global interrupt.
5. The owning pending task/candidate settles using its existing cancellation or
   supersession contract. It does not remain pending forever, erase completed
   creative data, or start replacement work automatically.
6. Busy files, coordinator contention, restart and delayed sync do not undo intent.
   Cleanup resumes through the existing sweep; failures remain diagnosable.
7. Foreign jobs, unsafe identities and paths are rejected with useful feedback.
   Completed/locked-image operations retain existing approval and lock rules.

## Architecture and impact

Keep one durable discard fence and one job-scoped cleanup implementation in
AIJobCleanupService. Extend the existing DELETE contract for Cancel job rather
than introducing a second cancellation registry, timeout monitor or polling loop.
Return additive cancellation/cleanup disposition fields so the UI can accurately
acknowledge discard even when a worker still holds the transport files. Preserve
existing callers and marker readability.

Put a small shared atomic Ask-withdrawal primitive with FileProxyClient, used by
cleanup and ImageProductionService where their transport contracts agree.
Keep image-slot eligibility, owner commits and retry policy in domain services.
Audit the existing DeletedJobs handling for zet-character-containers and registered
continuations before selecting any domain adapter changes. Share terminal handling
where the same contract applies; do not make unrelated workflow state machines
uniform. Treat any unsupported owner that cannot settle safely as an explicit
implementation blocker rather than silently leaving permanent pending state.

Affected knowledge: AI_JOBS.md, QUEUES.md, relevant LOCAL_CHARACTERS.md sections,
CODE_MAP.md if ownership/entry points change, and this plan. Existing serialized
requests, frozen attempts, ordered bindings and image production records stay valid.
AI_Proxy code, registry and service configuration are outside this change. Stopping
an already running native file job immediately would require separate proxy work
if no supported per-job protocol exists; durable discard must work independently.

## Implementation packets

### WP1 - Durable discard and bounded transport cleanup

- Dependencies: implementation approval.
- Files: ai_job_cleanup_service.py, file_proxy_client.py,
  image_production_service.py, ai_job_repository.py only if additive marker fields
  are needed, and existing coordinator cleanup entry point.
- Work: verify every publication/collection fence; extend cleanup to withdraw an
  owned queued Ask with the existing atomic rename pattern. Preserve crash safety,
  restart cleanup and path/producer checks. Handle previously withdrawn bundles.
  Do not wait indefinitely for job locks before recording user intent. Make
  repeated cancellation idempotent and expose accurate cleanup disposition.
- Acceptance: queued work becomes undispatchable; a claim race cannot apply a late
  answer; repeat/restart finishes cleanup; foreign and linked paths are rejected.
- Validation: disposable Python 3 checks using temporary queue/local-state roots
  for Ask withdrawal, simulated claim race, busy files and crash checkpoints.
- Status: complete.

### WP2 - Settle the owning pending work

- Dependencies: WP1.
- Files: ai_job_coordinator.py, ai_job_service.py, ai_workflow_service.py,
  ai_attempt_recovery_service.py, storage_health_service.py and the authoritative
  character-container consumer located from the coordinator registration.
  Touch other consumers only where the audit identifies the same stuck state.
- Work: trace DeletedJobs through consumer polling, recovery journals,
  logical/current attempt mappings and deterministic continuation replay. Use
  existing domain cancellation/supersession operations to terminalize only the
  matching pending attempt. Prevent fresh attempts being mistaken for the
  discarded one. Retain existing saved images and production records.
- Acceptance: the cancelled character-container render does not stay pending or
  reappear after restart; fresh explicit retries use new identities. Late results
  cannot publish or alter an existing selected/locked image.
- Validation: disposable consumer/recovery checks and a representative completed
  image check proving unchanged image bytes, selection and captured prompt.
- Status: complete.

### WP3 - Expose Cancel job in AI Queue

- Dependencies: WP1-WP2.
- Files: zet/app.py, zet/web/app.py, ai_queue_query_service.py,
  zet/web/static/ai_queue.js and existing queue styles only as needed.
- Work: project server-owned cancellation availability with ownership constraints;
  add Cancel job to active/stuck rows and retain Delete job for retained failures.
  Recheck identity/ownership on action, tolerate status changes, and show immediate
  pending/success/error feedback. Preserve focus, visibility filters and stale
  response protection. Explain deferred backend settlement without implying that
  provider execution was interrupted.
- Acceptance: Joe can cancel an old queued row directly; rejection preserves the
  row and error; stale refreshes cannot restore a successfully discarded job.
- Validation: disposable isolated HTTP/browser checks for queued/running/recovery
  actions, status races, failed requests, keyboard focus and refreshed counters.
- Status: complete.

### WP4 - Validate, document and clear the named job

- Dependencies: WP1-WP3; separate deployment authorization if updated deployed
  code is required. No deployment is authorized by this planning request.
- Files: affected component docs, code map as needed, and this plan.
- Work: run the approved baseline, review final diff and synchronize documentation.
  Resolve the active release's effective queue/local-state roots without starting
  a coding instance against production. Inspect only the named job's ownership
  and current/replacement identity, then invoke the supported cancellation command
  through the running application. Do not harvest, render or preserve outputs.
  Do not edit creative data or blindly remove directories. Verify absence from
  active activity and no resurrection on the next normal collection pass.
- Acceptance: named job is discarded; no output adopted; related pending owner
  settled; unrelated jobs and saved images preserved. Report separately whether
  physical cleanup is complete or a running worker still holds files.
- Validation: npm run test:e2e and git diff --check in the isolated worktree;
  targeted disposable checks above; bounded read-only operational verification
  after the authorized cancellation. No live model invocation is required.
- Status: complete.

## Validation and approval boundaries

The approved twenty-scenario E2E baseline covers adjacent image/Narrative tasks,
not generic stuck-job cancellation races. Use disposable checks for those gaps;
add no permanent scenario, framework or dependency without Joe's approval.
Keep ZET_WORKER_MODE=1 and fixture queues isolated. No scheduled timeout,
automatic cancellation, global proxy interrupt, service restart or deployment is
part of this plan. Long queue waits can be legitimate; manual cancellation is
available regardless of age.

## Progress and final results

2026-12-10: completed read-only investigation and the isolated plan worktree, then
received implementation and named-job cleanup approval. No issue was supplied or
created; no board or external repository writes were needed.

WP1-WP3 implemented using the existing DELETE route, DeletedJobs marker and
coordinator sweep. Domain settlement reuses the existing registered collectors,
with domain locks acquired before job cleanup locks. ImageProductionService and
Candidate Board cancellation share FileProxyClient's atomic withdrawal primitive.
The API adds can_cancel and cleanup_pending without changing request/receipt
versions. Active owners settle through existing failed/retry states with explicit
cancellation messages rather than a new domain status. No proxy changes are needed.

WP4 operational acceptance: DELETE on the existing localhost dashboard returned
deleted=true for f114f62e0f874600b68521a7a7da1df4. Subsequent activity showed no
matching row. Its producer-local DeletedJobs marker records cleanup_complete=true.
The existing deployed endpoint was sufficient, so this happened before completion
of the code changes. No result was collected, no provider call was made and no
deployment or service restart was performed. Read-only verification of the matched
Syn/Adult/Zazoom container found no current candidate with this ask ID or its saved
source candidate ID. No creative owner record was rewritten during removal.

Validation evidence (disposable scripts under ignored test-results/):

- check_job_cancellation.py: 35 passing checks for durable intent, repeated calls,
  Ask withdrawal, dispatcher claim races, Running preservation, busy-file retry,
  restart, late synced answers, logical replacement fencing, producer/identity
  rejection, journal isolation, shared readers and Image Generation settlement.
  Final review found that a recovery child can be reserved before its request
  record exists. Cleanup now verifies the recovery journal's logical ID, universe
  and current child ID before fencing that reservation; both extra checks passed.
- check_cancelled_owner.py: real copied E2E fixture and HTTP route checks passed.
  A pending Character candidate settled as failed; an existing locked candidate,
  selection, captured prompt and image bytes remained unchanged. Duplicate DELETE
  succeeded; explicit foreign ownership returned 409 without removing files.
- check_cancel_ui.mjs: actual controller in isolated Chromium with mocked API/DOM
  passed active-row availability, confirmation rejection, failed request feedback,
  keyboard cancellation, refreshed-row removal and completed-row preservation.
  Initial disposable harness failures (fixture inside a Git tree, wrong page ID
  and ambiguous error locator) were corrected without product/test weakening.
- npm.cmd run test:e2e: all 20 approved scenarios passed in 2.5 minutes in the
  first baseline run. A repeat run passed 19 and failed character archival with
  WinError 32 on Traveler/Adult/TurnaroundSheets.json. The retained error context
  is under the temporary test-results run-14780-1796966820199. Inspection found
  unchanged LibraryDeletionService._move uses shutil.move; the reported sharing
  violation establishes an open handle, but its holder was not identified.
  The unchanged character archive scenario passed in isolation (7.7 seconds).
  Focused unified-queue and Character recovery scenarios passed after the final
  reserved-attempt guard (2 tests, 27.2 seconds). The final full run passed all
  20 approved scenarios in 2.4 minutes on the final source changes.
  No archive code, assertions or test timeouts were changed.
- git diff --check and JS syntax checks passed during implementation.

Updated AI_JOBS.md, QUEUES.md, LOCAL_CHARACTERS.md and CODE_MAP.md. Corrected the
old queue documentation's active-work refusal statement and retained the old
deletion-section anchor for existing links. No maintained tests or dependencies
were added. No new ADR: this extends the immediate-discard design in ADR 0034.

Rollout limitation: the new Cancel job control is implemented in this worktree,
not deployed. Deployment remains separately authorized; immediate provider
interruption is outside scope. No code/queue blocker remains.
