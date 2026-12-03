# AI Queue delete eligibility

Make deletion succeed when the AI Queue offers Delete. Job `9a6fd6041b0548459c63bde3ebed99a5` displays "Recovery required" and offers Delete, but the request fails with "Only HARVEST_FAILED or RECOVERY_REQUIRED jobs can be deleted."

## In scope and settled behavior

- The existing displayed `HARVEST_FAILED` or `RECOVERY_REQUIRED` condition remains the workflow eligibility gate for showing Delete.
- Once Delete is offered and confirmed, deletion must not be rejected by another status check. Joe explicitly chose to proceed even if the job becomes active after the button appears.
- Preserve immediate durable deletion, automatic cleanup retry, universe isolation, job ownership, attempt fencing, and protection of library images and domain workflow records.
- Make the smallest coherent local change. No new dependencies, permanent tests, live deletion, deployment, or changes to AI_Proxy are authorized by this plan.

## Current behavior and verified cause

The existing browser action in [ai_queue.js](../../zet/web/static/ai_queue.js) shows Delete from the displayed row status. It calls `DELETE /api/ai/jobs/{job_id}` through [the HTTP route](../../zet/web/app.py) and [ZetApp.delete_failed_ai_job](../../zet/app.py).

[AIJobCleanupService._delete](../../zet/services/ai_job_cleanup_service.py) separately calls [AIJobService.inspect](../../zet/services/ai_job_service.py), requires `HARVEST_FAILED` or `RECOVERY_REQUIRED`, and rejects any Ask or Running folder. Only afterward does it commit the existing `DeletedJobs` marker.

Read-only investigation on 2026-12-03 established the reported case:

- The running dashboard's `GET /api/ai/jobs?limit=200` returns the exact job as `RECOVERY_REQUIRED`, reason `MISSING_JOB_EVIDENCE`, in universe `Moonsea`, producer `JoeAI`.
- The saved local Jobs record has `harvest_state=PUBLISHED`, with no replacement attempt recorded.
- Its Ask, Running, Answer and local Inbox folders are absent.
- Its shared Superseded marker exists and says `The owning Draft image was deleted.`
- `AIJobService.inspect` returns `SUPERSEDED` before examining missing evidence. Cleanup only overrides that result if an Answer or Inbox directory exists, so the reported job reaches the status rejection. The activity projection in [AIQueueQueryService.rows](../../zet/services/ai_queue_query_service.py) independently classifies the missing evidence as recovery required.

This is a disagreement between the two status calculations. The example does not require an active job or a timing race to fail.

## Proposed design

**Treat the confirmed DELETE as the explicit deletion command.** Keep the current UI visibility condition. Remove the cleanup service's second workflow status gate, its status inspection, and its special case for superseded answers. Do not introduce another status field, eligibility token, or dependency on the latest activity snapshot.

The endpoint will deliberately accept a valid, safely scoped job deletion without enforcing a workflow status condition. This also permits the already offered action when the latest status has changed. Preserve identifier, producer, folder identity, and path containment checks; these keep cleanup within the requested job's storage.

**An active job does not veto committing deletion.** Write the existing durable marker and remove the row from the activity snapshot without waiting for worker or collection locks. Preserve existing idempotent repeat deletion and restart behavior. Record universe ownership from saved job evidence when available rather than assuming the currently selected universe owns an all-universe queue row.

**Keep active worker files until the worker releases them.** If Ask or Running exists, leave disk cleanup pending and retry through existing coordinator sweeps. After those transport folders disappear, remove the existing known cleanup targets under the coordinator and job locks. Busy transport is a deferred cleanup condition, not a failed Delete action.

A queued or running operation may still execute and consume resources. This change does not add worker cancellation or roll back images/domain writes already committed. Existing deletion fences must prevent later publication, adoption, recovery publication, or collection from recreating or applying the deleted identity.

| Case | Result after the proposed fix |
| --- | --- |
| Reported missing transport job with a Superseded marker | Delete commits; the row disappears; known local files are cleaned later. |
| Job becomes active after Delete was offered | Delete commits; active transport cleanup waits; later answers cannot apply. |
| Repeat DELETE or restart before cleanup completes | Existing marker remains authoritative; pending cleanup resumes. |
| Unsafe linked path or explicit foreign producer metadata | Existing storage safety checks remain effective; no foreign or out-of-scope files are removed. |

## Impact and constraints

- Primary implementation owner: [ai_job_cleanup_service.py](../../zet/services/ai_job_cleanup_service.py). Reuse `AIJobRepository`, `AIQueueQueryService.mark_deleted`, and existing coordinator scheduling.
- Existing API and facade signatures can remain unchanged. Browser confirmation and Delete visibility remain unchanged unless a localized wording correction is necessary.
- Preserve the `DeletedJobs` serialization format and known cleanup target inventory. Do not add broad queue scans, recurring validation, or normal-library lineage checks.
- Inspect the existing deletion fences in `AIJobService`, `FileProxyClient`, `AIJobCoordinator`, and `AIAttemptRecoveryService` for the active-transition acceptance case. Change them only if a disposable check proves a required fence is missing.
- Documentation owners: [AI jobs](../../Docs/COMPONENTS/AI_JOBS.md#deleting-retained-failures), [Queues](../../Docs/COMPONENTS/QUEUES.md), and the deletion entry in [Code map](../../Docs/CODE_MAP.md). A short followup ADR should supersede the status and active-job restrictions in [ADR 0019](../../Docs/DECISIONS/0019-failed-ai-job-deletion.md) and [ADR 0034](../../Docs/DECISIONS/0034-immediate-ai-job-deletion.md), preserving their historical text and the immediate deletion design.
- The only repository change during planning is this brief. No real job has been deleted or modified.

## Luna sized work packets

### WP1 - Remove the second workflow eligibility decision

- Dependencies: whole-plan acceptance and an explicit implementation request.
- Files/interfaces: `zet/services/ai_job_cleanup_service.py`; existing `ZetApp.delete_failed_ai_job` and DELETE endpoint contracts.
- Work: remove fresh status inspection, status allowlist enforcement, and superseded-answer exception; use existing job evidence for deletion metadata; preserve safe cleanup boundaries, marker format, idempotency, and immediate snapshot removal.
- Acceptance: an isolated copy of the reported PUBLISHED record plus Superseded marker, with no transport files, deletes successfully. A repeated request succeeds. No workflow status is used to reject the explicit delete command.
- Validation: disposable service and HTTP checks against temporary queue/state storage, including the reported superseded/missing-evidence case, a harvest failure, and an all-universe row whose universe differs from the selected universe.
- Status: complete.

### WP2 - Defer active transport cleanup without blocking deletion

- Dependencies: WP1.
- Files/interfaces: `zet/services/ai_job_cleanup_service.py` and existing `AIJobCoordinator._sweep` integration. Inspect existing deletion fences in the owners named above; modify only proven gaps.
- Work: allow marker commitment with Ask/Running present; wait for transport release during pending cleanup; reuse existing locks and retry scheduling without restoring the row.
- Acceptance: a job that moves to Ask/Running after being displayed as deletable disappears immediately; cleanup remains pending while active; after terminal transport release, cleanup completes. A late answer is not applied. Repeating cleanup and restarting with the marker remain safe.
- Validation: disposable temporary-storage checks for queued/running transitions, busy locks, transport release, late answers and restart. Verify producer/path/identity protections and preservation of representative library/workflow files.
- Status: complete.

### WP3 - Verify the user action and synchronize affected knowledge

- Dependencies: WP1 and WP2.
- Files/interfaces: owning component docs, relevant code-map paragraph, a short followup ADR and its index, and this plan. No permanent scenario additions.
- Work: exercise button visibility, confirmation, successful DELETE and row removal in a disposable browser/API fixture; document the agreed timing and cleanup boundary; record observed validation and complete the plan after implementation.
- Acceptance: a displayed eligible row deletes without another workflow restriction, including the reported state combination and the active-transition case. Existing cleanup safety remains intact.
- Validation: `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"`; disposable service/API/browser checks; `git diff --check`; inspect the final diff for unrelated changes.
- Status: complete.

## Validation and coverage limits

[Testing](../../Docs/Testing.md) owns the approved baseline. The existing S4 scenario covers queue/background/history behavior but has no maintained deletion assertions. Disposable checks will cover this defect without adding permanent coverage.

Planning checks performed: read-only dashboard GET, targeted saved-record/marker reads, folder existence checks and source tracing. Implementation review confirmed the new marker check precedes deferred cleanup and that existing publication/collection paths consult the deletion fence. `git diff --check` passed. No runtime deletion or tests were run. The real job remains untouched.

## Open questions and next step

No product question remains open. All three implementation packets are complete. The live example remains untouched; its existing deletion marker is already present.
