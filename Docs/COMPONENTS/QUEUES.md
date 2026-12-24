# AI queues, harvesting, and recovery

The common coordinator also drives optional downtime fills. The dashboard server
or standalone autoharvester can host the same leased sweep; one must remain
running. This feature adds no process or browser timer, and never scans proxy logs.
Downtime jobs are ordinary render requests after admission. See
[ADR 0067](../DECISIONS/0067-downtime-rendering.md) for the compact status and single-use enrollment policy.
The Downtime rendering overview shows the shared proxy idle readiness estimate
and refreshes it on entry, manual refresh, and tab return. It is an estimate of
the next eligible check; new activity and domain prerequisites can defer admission.

Final image admission shares a time-based slot allowance across all enrolled
universes. Domains reserve only the empty slots that fit and report their actual
reservation count. Incomplete boards remain enrolled; already-full boards are
consumed even when the allowance is zero. A partial or uncertain submission error
stops further image admission in that pass. The compact queue-local marker fences
repeated admission for the same proxy idle episode. MP4 dispatch remains separate
and budget-free. Configuration and timing rules are owned by
[Data model](../DATA_MODEL.md#downtime-rendering) and
[ADR 0074](../DECISIONS/0074-downtime-render-budgets.md).

Candidate Boards with a locked candidate in a current slot stay unenrolled or are
silently consumed before staging, including when the image allowance is zero.
The domain checks its current saved lock state under its existing board lock;
accepted jobs are not cancelled. See [ADR 0067](../DECISIONS/0067-downtime-rendering.md).

Slot render collection checks pending candidates at 30-second intervals. Queue age alone does not fail a slot; terminal worker errors remain failures and collection errors retain the pending request. Timeout recovery reuses only current slot identities and never submits a replacement request.

Zet is a **producer/subscriber** of a separate AI Proxy system. Queue payloads may be shared across machines; consumer routes and completion state may be local. This document owns transport/recovery flow; per-workflow state semantics belong to [LOCAL_CHARACTERS](LOCAL_CHARACTERS.md), [SCENE_BUILDER](SCENE_BUILDER.md), or [NARRATIVE](NARRATIVE.md).

## Worktree dev queue staging

The dev stager reads a source Ask/Running bundle only after verifying its
`job.json` inventory. It copies the listed input files and `job.json` into
session evidence; it omits unlisted worker locks and transient files. Producer
records and routes are separate evidence files. Nothing reaches the active dev
queue until explicit activation, which rebases typed output routes and publishes
the verified bundle under the private queue's Ask root. Source Answer bundles
are never copied. See [the dev guide](../DEV_ENVIRONMENT.md) and
[ADR 0075](../DECISIONS/0075-worktree-dev-staging.md).

Before first launch, copied execution state is cancelled once unless explicitly
activated. Changed original owners remain in session evidence. Unselected
continuations receive persistent cancellation markers in the bound universe's
private recovery directory. Selection closes at preparation; restarts do not
recheck source eligibility. The regular coordinator, collection, and recovery
paths serve selected and newly submitted Dev work. No ordinary source Ask is
withdrawn or cancelled. Activation and preparation failures mark the session
incomplete before publication, preventing accidental dispatch of partial work.

## Interfaces and storage boundaries

- [FileProxyClient](../../zet/services/file_proxy_client.py) fixes `subscriber_id=zet`, maps new requests to `ai_ollama`, `ai_codex` and `ai_comfyui`; old worker IDs remain registered for immutable legacy envelopes, and exposes `create_staging`, `publish`, `answer_is_ready`, `load_route` and queue scans.
- Shared layout: `<BaseAIQueuePath>/File_Proxy/{Ask,Running,Answer}/zet/<job-id>/`. `job.json` protocol version 1 records file inventory, producer ID, worker/resource key, route requirement and priority. `ask_manifest.json` carries workflow instructions; responses have answer/proxy-result/output artifacts.
- [AIProxyService](../../zet/services/ai_proxy_service.py) packages supported asks, including scene/local render tasks and prompt work. [AIProxyPathService](../../zet/services/ai_proxy_path_service.py) abstracts roots/task scans and manual queues. [AI_Manager](../../AI_Manager/) holds worker adapters; external AI Proxy owns the shared dispatcher.
- Structured generation and render packaging use the [shared AI job boundary](AI_JOBS.md).
  Every new submission gets a durable request identity; common collection verifies and
  drains all registered consumers, records receipts and retains application failures.

- Manual final-render tasks use `<BaseAIQueuePath>/Manual_Render_Queue/{Ask,Answer}`. [ManualRenderPublicationService](../../zet/services/manual_render_publication_service.py), [ManualRenderSubmissionService](../../zet/services/manual_render_submission_service.py), and retained [RenderConsoleQueue](../../zet/render_console/queue.py) support that dashboard workflow.
- [AIQueueLifecycleService](../../zet/services/ai_queue_lifecycle_service.py) owns producer-local `Inbox`, `Receipts`, `Routes`, and optional `Debug`; [queue_local_state_root](../../zet/services/ai_queue_paths.py) keys these under configured `[Storage].Root/AI_Queue` by queue path and hostname. The shared AI queue still owns transport. Shared `Zet_File_Proxy_State` still holds some markers/archive state and legacy route compatibility; not all task state is local.

## Publication and answer lifecycle

File Proxy routes remain producer-local. Route destinations owned by a library are written relative to their declared universe and resolved by the matching producer before result application; shared asks, answers, bundles, producer identity, and attempt fences keep their existing ownership. The offline updater scans only current-producer routes and refuses to edit shared transport bundles. See [portable library references](../DECISIONS/0011-portable-library-references.md).

```mermaid
flowchart LR
    Snapshot[Freeze prompt and reference bytes] --> Hidden[Hidden staging bundle]
    Hidden --> Ready[Atomic publish to Ask]
    Ready --> Running[External worker: Running]
    Running --> Answer[Answer with inventory and output]
    Answer --> Local[Verify and drain to local Inbox]
    Local --> Apply[Owner/attempt check and apply result]
    Apply --> Receipt[Durable receipt and cleanup/debug retention]
```

`publish` copies/localizes absolute input paths and ordered references, externalizes absolute output routes, writes a file inventory, and renames staging to ready. Local routing is required for jobs that need it; portable bundles do not carry arbitrary machine output paths. Status/readiness checks inspect metadata and file sizes. Collection verifies inventory hashes while copying to hidden local staging, records local admission, then publishes atomically. Incomplete/mismatched transfers retain the shared answer for retry; admitted local files are not repeatedly rehashed.

`drain_answer` verifies direct-child location, symlink restrictions, matching producer, readiness, and equal copied contents before removing the shared source. Copy failure leaves the source available. Receipts handle a leftover shared duplicate; debug retention preserves selected local payload when enabled.

After result application, the durable receipt is the completion barrier. Removing the local Inbox payload is best effort because another process may temporarily hold a file open on Windows; the receipt keeps the result from being applied again, and a leftover payload can be cleaned up later.
An absent receipt or job record while work is pending uses the routine storage-health check and verifies the root; it does not start a full probe for every status read. Actual storage I/O failures still enter the storage recovery path. Character Asset Container jobs are collected by the same coordinator as Narrative jobs. Their producer-local job record keeps a pending board-application marker across the queue receipt boundary so a crash after harvesting can replay the board commit. Settled jobs no longer participate in background collection.

[AIAnswerHarvester](../../zet/services/ai_answer_harvester.py) dispatches supported task results, reconstructs routes, checks ownership/attempts, writes harvest status and delegates scene review where required. Domain services interpret their own records through common collection; registered consumers are coordinated by AIJobCoordinator rather than separate provider wait loops. [workflow_storage.py](../../zet/services/workflow_storage.py) supplies image validation, locks, immutable manual snapshots and supersession markers. Stopping/withdrawing queued work must fence late answers even when a running worker cannot be removed immediately.

## Background execution and failure investigation

[auto_harvest_ai_answers.py](../../zet/scripts/auto_harvest_ai_answers.py) and platform launchers provide separate harvester execution. [ProcessService](../../zet/services/process_service.py) manages dashboard/harvester process discovery and [PipelineControlService](../../zet/services/pipeline_control_service.py) exposes controls. FastAPI lifespan starts the common AIJobCoordinator, index reconciliation and local workflow recovery. The optional standalone harvester hosts the same coordinator; an OS-backed sweep lease prevents competing background sweeps. It is not the external execution dispatcher.

Both dashboard restart paths manage the harvester lifecycle. ProcessService recognizes release configs under the same `Runtime.Root/releases` directory, so workers left by an earlier release remain visible and manageable. A current-version self-restart stops matching harvesters before scheduling Zet shutdown; the detached restart helper starts Zet and then the harvester with the active config. Update promotion captures managed Zet and harvester PIDs before staging, stops those exact processes after validation, then starts the promoted dashboard and harvester.

The AI Queue dashboard's single activity feed merges durable request records,
Ask/Running/Answer, local Inbox and receipts. A background refresher publishes an
in-memory snapshot; changed JSON metadata is incrementally reread and requests do
not rebuild history. Cross-process changes are picked up on the two-second cadence.
All local-producer universes are shown by default. Its current and recent-history
APIs do not depend on derived library-index generations. The dashboard coordinator
checks known pending jobs every two seconds and backs off to a five-minute discovery
fallback when its registered queue is settled. `FileProxyClient.publish` wakes the
same-process coordinator after durable publication. External and unregistered queue
changes are discovered at the fallback. Derived library discovery likewise runs on
startup, explicit writes, or its five-minute cross-process fallback. See [Shared AI jobs](AI_JOBS.md)
for paging, filters, handlers and the shared model popup.

The confirmed per-row **Cancel job** action discards active work regardless of
age; **Delete job** discards retained `HARVEST_FAILED` / `RECOVERY_REQUIRED`
payloads. Both use `AIJobCleanupService` and reject explicit foreign ownership.
The durable producer-local fence immediately hides the row and blocks late
answers. Background cleanup withdraws queued Asks atomically and waits for
Running workers to release their files. Pending owners settle through existing
domain collectors; completed creative assets remain intact. Missing ownership
metadata does not prevent retained-payload cleanup. Deferred cleanup errors are
kept in the marker for diagnostics and retried by the coordinator. See
[cancellation and deletion](AI_JOBS.md#cancelling-jobs-and-deleting-retained-failures)
for the exact boundary.

`python3 -B -m zet.scripts.manage_storage --config config.toml` reports configured
storage, index pages/generations, shared queue size, and retention candidates.
`--cutover-preview` is read-only and includes a bounded source file/checksum
manifest; it must be regenerated after workers stop. `--apply` takes the common
coordinator lock and removes only old completed local queue detail whose receipt
confirms success. Unknown/failed/missing-receipt work and lock files stay. No
automatic cleanup runs against shared transport or the external harvest archive.

Failures include mismatched queue roots, absent workers, incomplete Dropbox sync, missing local routes, foreign producers/universes, superseded attempts, invalid output bytes, blocked Windows replacement, and failed archive/copy operations. Inspect `job.json`, ask/answer manifests, `proxy_result.json`, receipts, superseded markers, and owning workflow errors. Prefer service recovery/retry logic over moving/deleting folders manually. [INVARIANTS](../INVARIANTS.md) owns ordering, ownership, locking and stale-result contracts.

Missing routes/ownership are shown as `RECOVERY_REQUIRED`; the queue displays
collection stage, age, cause and recovery guidance. They are not evidence that a
file transfer is currently progressing. A missing Body Reference run is isolated
from other runs, and the coordinator calls only its bound universe's harvester.
The common [AI job interface](AI_JOBS.md#collection-and-dependent-image-admission)
owns read-only inspection and explicit retained-answer retry.

When adding a task type, define producer manifest, input snapshots, worker/response contract, routing, owner/attempt checks, result application, restart/duplicate semantics, and cleanup together. A new router alone is insufficient. Live queue mutations and real rendering are separate operations from fixture-based tests.

## Tests and related decisions

[fast.spec.mjs](../../tests/e2e/fast.spec.mjs) S2/S3 publish real private asks and consume prepared answers through local/Narrative workflow services; the fast suite does not run the external dispatcher or generic harvester. The separately requested [live check](../../tests/e2e/live.spec.mjs) starts a private AI Proxy for Narrative final synthesis/rendering. No dedicated maintained scenario covers every readiness, producer/universe ownership, stale answer, receipt, copy-failure or manual-upload branch. See [Testing](../Testing.md). [ADR 0001](../DECISIONS/0001-library-authority-and-derived-index.md) distinguishes authored and local state; production policy is [ADR 0003](../DECISIONS/0003-local-character-production-boundary.md).

## Retired scene ownership

Scene Builder producers, batch services and recovery wiring no longer dispatch work.
Owned late legacy scene/prompt-analysis answers are marked superseded without publishing
into either source or Narrative records; answer bytes and attribution remain preserved.
Foreign universe/consumer results still fail or skip ownership checks. Existing shared
queue files are not automatically cancelled/deleted during migration. Narrative jobs
retain independent consumer IDs and attempt fencing. Manual scene publication recovery
is fenced; supported character/manual transports remain available.

## Supplemental render-slot work (2026-10-12)
Character slot allocation saves new candidate identities and target IDs before dispatch. An independent slot collector resumes persisted `slot_render_ids` after restart; existing batch runners exclude these additions and empty slots are not queued work. New slot actions can publish while other renders run, with state transactions fencing cleared candidates. Clearing/replacing a candidate detaches its active membership and changes the advisory evaluation fence, retaining old artifacts so late answers cannot populate replacement slots. Prompt/reference snapshots persist per candidate and remain ordered. Image Generation saves its board reservation before staging jobs and persists child seeds/status/errors; new result arrays are indexed by submission child rather than arrival order. Queue publication/readiness/ownership protocols are unchanged. See [ADR 0007](../DECISIONS/0007-stable-render-slots.md).

Explicit view regeneration can request cancellation of active local image asks. Zet writes a hidden `.zet_cancel.json` marker inside the exact Running ask directory; the registered local-image worker checks it while waiting for that ask's ComfyUI prompt, requests `POST /interrupt` with the owned `prompt_id` through AI_Proxy, and waits for that prompt's history entry before ending. Zet does not detach or replace the candidate until the collector observes the terminal answer. A missing acknowledgement leaves the operation waiting; the marker is not a generic queue cancellation or proxy-wide interrupt.

Slot collection holds the run-state lock for one candidate at a time, allowing
dashboard reads and pause/slot actions between candidates. Each transaction
reloads pending membership; sweep bookkeeping merges into current state so
concurrent additions survive and ranking waits for newly reserved work too.

## Automatic outage recovery
Queue/library unavailability pauses work while both polling hosts remain alive. Fixed-local evidence coordinates reconnect and restart; verified interrupted executions receive subscriber-owned fresh attempts, while successful results receive collection-only recovery. Ordinary retained failures still require their existing recovery path. See [storage recovery](STORAGE_RECOVERY.md).


### Candidate Board queued cancellation

A board withdraws the exact owned render by moving its ready Ask to a hidden
sibling. This competes with AI_Proxy's atomic move to Running. When AI_Proxy
claims the Ask first, the board leaves the attempt and normal harvest in place.
After withdrawal, the board commits slot or upscale removal, then purges the
withdrawn bundle and producer metadata. Workflow refresh can finish an
interrupted withdrawal. Image Generation applies this per child, preserving
the other indices and their shared inputs while they are needed.

## Downtime MP4 exports

MP4 schedules use the same proxy activity predicate as board downtime fills, but
remain local video work. A dedicated web-lifecycle dispatcher checks compact
universe enrollments at most once a minute. The standalone collector does not
launch these process-owned workers. No inference request is added to AI_Proxy.
See [ADR 0072](../DECISIONS/0072-animation-export-performance-scheduling.md).
