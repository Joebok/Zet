# Storage outages and automatic recovery

Implemented for the approved 2026-10-17 fault-tolerance plan. The configured
library, application storage/indexes, and shared queue remain in place, including
on E:. Recovery does not substitute an empty library or move its contents to C:.

## Owners and local evidence

Local pipeline recovery reads compact run specification/state summaries first.
Completed, stopped and otherwise irrelevant batches are skipped before `detail()`
performs candidate or locked-image validation. Interrupted work still uses the
persisted runner lease and current ownership/image checks before resubmission.

- [storage_health_service.py](../../zet/services/storage_health_service.py) returns
  cached availability for roots already verified healthy. Ordinary status reads do
  not create writable probes. Unknown or recovering roots are probed, and failed
  roots require two successful probes separated by five seconds before recovery.
  Explicit forced checks remain available for startup and evidence-driven recovery.
  Failed healthy-state checks are limited to once every thirty seconds. Observed
  directory/volume identities must match.
  Separate monitor instances briefly share a fresh per-resource probe result by
  resolved path, including across different universe health journals. The shared
  result is rechecked against current root identity/metadata and expires after
  250 milliseconds. Changed roots cannot reuse it, and recovery-success probes
  spaced five seconds apart remain distinct.
  Required authoritative catalogs are checked through closed read-only SQLite
  connections. Only `SQLITE_READONLY_ROLLBACK` retries the same query through a
  read/write-existing connection so SQLite can recover an interrupted transaction
  under its own locks. The probe never creates a missing catalog or manually
  removes a rollback journal. Other errors retain their existing classification.
  Confirmed corruption is `RECOVERY_REQUIRED`, not an index rebuild.
- Recovery metadata lives under `Runtime.Root/state/StorageRecovery`, or the
  machine-local `ZetRecovery/StorageRecovery` directory when Runtime.Root is unset. It must not
  reside on the monitored removable volume. Root identities, compact request
  metadata, attempt reservations, and registered continuation arguments survive
  loss of application storage. Prompts, images and queue bundles stay on their
  existing paths. Shared queue/library locks resolve to stable local OS locks.
- [storage_recovery_service.py](../../zet/services/storage_recovery_service.py)
  owns recurring per-universe recovery, used by web startup and the common
  coordinator/standalone harvester. The recovery loop checks cached health every
  two seconds. Batch discovery
  is bounded to once per ten seconds per host, with a process-shared recovery
  lease and runner eligibility checked again when an executor starts.

Local locks coordinate hosts on this machine; they do not provide distributed
queue safety. The one-assigned-proxy-per-queue contract still applies.

Probes run in at most one background thread per monitor, with equivalent
near-simultaneous checks across monitors sharing one resource probe. A device call taking more
than five seconds pauses its resource without holding the status lock or spawning
more probe workers. Independent verified resources remain usable. The ten most
recent outage causes remain in diagnostic history when active errors clear. Exclusive local
identity markers prevent competing startup hosts from replacing the first root
observation. Fast fixtures keep recovery metadata under their own Runtime folder.
Expected missing job records and receipts use cached health and verify their
root without starting another full probe for each missing file. When a direct
root stat briefly reports `FileNotFoundError`, `require()` forces a fresh full
probe before classifying the root as disappeared; a successful probe
and stat keep it available, while a confirmed missing root still pauses recovery.

## Execution, collection, and continuation

[AIAttemptRecoveryService](../../zet/services/ai_attempt_recovery_service.py)
keeps the original logical job identity while reserving a fresh transport ID for
a verified interrupted/storage-failed execution. AI_Proxy never executes the same
transport attempt twice. Recovery checks receipts and retained answers first;
successful execution with an interrupted publication/collection is collected
without generating again.

Replacement asks contain verified frozen input bytes, original seed/options and
ordered bindings. Their identity changes are inventoried before atomic publication.
A durable reservation precedes publication, so repeated sweeps/process restarts
reuse the same pending replacement. Backoff is capped at thirty seconds. Verified
replacement results are materialized as producer-local logical answers; shared
envelopes remain immutable. Child attempt rows do not become independent UI tasks.
The original failed bundle is retained under local queue `RecoveryAttempts`.

Existing native asks and retained `PROXY_INTERRUPTED` outcomes can use this path
while their owning work remains current. Missing/changed frozen inputs, malformed
records, absent routes, genuine provider/content failures, and unresolved ownership
require attention. Recovery does not invent missing historical requests.

[AIWorkflowService](../../zet/services/ai_workflow_service.py) journals registered
continuation identity/arguments locally before saving its normal application copy.
Waiting, running and storage-paused continuations resume on polling/restart. Domain
revision, cancellation, current candidate and publication fences still apply.
Image Generation saves child reservation IDs and submission intent before dispatch;
Narrative saves text requests before publication and reattaches submitting jobs.

Body, Head, Assembly and Dressing recover orphaned runners using persisted targets
and operation mode. Supplemental slots, overview jobs and Run All Remaining retain
their own ownership. Recovery preserves completed images, locks, explicit stops,
cancellations, selections, and waits for human input or prerequisites.

Native ComfyUI reconciliation remains AI_Proxy-owned. A managed ambiguous execution
is fenced by verified owned-backend shutdown before new local admission; an
unresolved external backend remains held with intervention guidance. Cloud work
and independent resources continue.
Surviving worker hosts retain local execution ownership or cloud capacity across a
proxy restart. Exited Windows processes are distinguished from still-open process
handles; a stale proxy lock does not block recovery merely because a launcher kept
the old process handle. Reserved launches are fenced before abandonment.

## Dashboard and startup

`GET /api/storage/status` reports availability and per-resource cause. Queue
inspection/activity adds logical/current attempt identity, recovery stage and time.
`PAUSED_STORAGE` and `RECOVERING` are nonterminal; `HELD` can identify an unsettled
backend. During outages, compact local activity is explicitly stale and counts are
unknown, not zero. The dashboard displays a storage banner and retains known work.
Storage-dependent API actions return HTTP 503 with `Retry-After: 10`, including
temporary exceptions during render-status reads. Active Image Generation and local
character pages poll every five seconds. The global storage banner checks on page
entry and return, then retries every thirty seconds only while storage is known
unavailable.

[storage_bootstrap_service.py](../../zet/services/storage_bootstrap_service.py)
provides a waiting dashboard if initialization cannot access storage. It initializes
normal services after recovery and forwards requests without restarting the server.
The standalone harvester likewise waits before constructing storage-dependent
services. Startup and recurring reconciliation use the same backend recovery owner.

## Catalog and index integrity

An observed authoritative `catalog.sqlite3` is never silently recreated after it
disappears. Existing catalogs open in SQLite read/write-existing mode; missing or
corrupt catalogs need restoration. This is distinct from rebuilding a derived index.

Index scans propagate unreadable sources/directories and check availability before
and after snapshot construction. A failed/incomplete scan does not publish a new
generation or invalidate dependencies from missing-volume evidence. Atomic writes,
optional workflow reads and request/receipt readers propagate unavailable storage;
short Windows replacement locks are retried without treating records as absent.

## Verification boundary

On 2026-12-04, the production Space catalog's hot rollback journal caused
`SQLITE_READONLY_ROLLBACK` during initialization. After Joe approved a verified
paired catalog/journal backup, a read/write-existing SELECT let SQLite recover
the transaction. Live integrity_check returned ok with 62 assets; initialization
resumed without a restart and health returned ready with recovery complete.
The preventative probe fix passed four existing core E2E scenarios and disposable
checks but remained local at recovery time. See the
[incident record](../../plans/completed/catalog-rollback-recovery.md) for backup
location and validation evidence.

The approved four Zet E2E scenarios and six AI_Proxy scenarios remain the maintained
baseline. Isolated disposable checks cover fresh-attempt/logical result recovery,
root identity and reconnect probes, offline bootstrap with real ZetApp construction,
incomplete index publication, missing authoritative catalogs, and local continuation
intent, lost child-state commits, runner stop/completion rechecks, stalled probes,
and surviving-worker lane/capacity fencing with successful publication after restart.
They do not establish physical E: disconnect behavior or live provider
settlement. No live drive, model, or production queue is used for these checks.

## Local asset publication recovery

Startup recovery scans local-asset publication journals. The catalog receipt decides
whether recovery finishes the journaled next lock state or restores the previous
state and removes only newly created image files. `LocalAssetStoreService` performs
the same recovery under the workspace lock before returning lock data, so reads
cannot observe an unresolved catalog/JSON boundary. Recovery is idempotent across
repeated startup and read attempts.
