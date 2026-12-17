# 0067: Single-use downtime fills through ordinary render admission

Accepted: 2026-12-03.

## Context

Joe wants to fill selected Candidate Boards while other AI work is idle, without
new session tracking, log scanning, a scheduler queue, or a separate render lifecycle.

## Decision

AI_Proxy publishes global `jobs_busy` and `idle_since` alongside its existing
`observed_at` heartbeat. The proxy owns activity across subscribers, file workers,
cloud workers, and queued HTTP work, including settlement. Metadata bypasses do
not count. Startup and unknown execution/storage state establish no usable idle
period. The authoritative publisher is AI_Proxy's `JobActivity` and existing
control-status writer; Zet does not infer inactivity from empty queue snapshots.

`DowntimeRenderService` checks this small file at most once per minute under the
existing coordinator lease, and only when enrollments exist. The inactivity
threshold is `AIHarvest.DowntimeIdleMinutes` (positive integer, default 30).
Missing fields, unknown activity, future timestamps, or a heartbeat older than
90 seconds defer admission. Either existing coordinator host can perform a pass.

Enrollment has one owner per universe: `_state/DowntimeRendering/boards.json`.
Typed domain coordinates identify boards; saved prompts and image requests remain
with their existing workflow owners. Domain methods lock and admit ordinary Final
renders into current empty slots. Expected prerequisite failures skip silently.
One admitted pass visits all enrolled boards even after its first ask makes the
proxy busy. New foreground work follows normal non-preemptive proxy scheduling.

Each enrollment is consumed when the board becomes full, at admission rather than
render completion. Already-full boards are consumed without submitting work;
incomplete or skipped boards with empty slots stay enrolled. Later clears require
explicit re-enrollment. Enrollment identities fence a disable/re-enable race.
Ordinary slot state settles a restart between the last reservation and consumption.
Accepted jobs retain normal cancellation, harvest, retry, selection, and locking.

Before enabling and again under each domain board lock before staging, admission
checks whether a locked candidate occupies a current slot. A match consumes or
keeps the enrollment off silently and submits no new work. The lock check is
independent of the slot allowance; selected unlocked candidates do not block it.
Candidate locks are defined by the Character, Minor Character and Narrative
domain records. Image Generation has no candidate lock state, so its behavior is
unchanged. Accepted work is not cancelled when a lock is added later.

### Manual page actions (2026-12-09, issue 192)

**Downtime Now** is an explicit exception to the elapsed idle threshold and minute
cadence. The page submits only its listed image-board snapshot; the coordinator
revalidates fresh idle status, storage, enrollment IDs and the current allowance
under the existing lease, then uses the same admission loop. The
[shared time budget and idle-episode fence](0074-downtime-render-budgets.md) still
apply. Waiting and ready-now projections can enable the action; an export-only
estimate cannot enable image admission. Dev dispatch remains disabled.

The manual response retains reservation, full, locked, skipped and changed counts
and includes per-board prerequisite and remaining-budget reasons for listed
enrollments. A domain reservation means slots were durably reserved. It does not
promise provider completion, and the UI describes it as reserved work. Expected
domain prerequisites leave partial boards enrolled. Stale enrollment snapshots
remain counted as changed, and uncertain pass failures retain the idle-episode
claim.

**Turn All Off** conditionally removes matching displayed enrollment IDs, atomically
per universe. Replacement/new enrollments, queued jobs, saved images and scheduled
MP4 exports remain unchanged. Partial failures are reported; uncertain admission
retains its episode claim and is never automatically replayed by the browser.

## Consequences and validation

No additional process, priority policy, history log, or per-render downtime tracker
is needed. At least one existing coordinator host must remain running. Restarting
AI_Proxy starts a new idle period. Normal libraries and queues were not exercised.
The existing isolated Zet and proxy suites passed; disposable fixtures exercise
the new status, admission, protected-image, enrollment, and browser boundaries.

Implementation: [service](../../zet/services/downtime_render_service.py),
[registry](../../zet/repositories/downtime_render_repository.py), and
[shared UI](../../zet/web/static/downtime_render.js).
