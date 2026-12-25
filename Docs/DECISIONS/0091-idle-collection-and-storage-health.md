# 0091 - Idle collection and storage health

Status accepted for issue #294.

When the coordinator has registered jobs whose result or application can still
change, it checks their compact records and targeted receipts on the existing
two-second cadence. Full discovery of transport folders, legacy history,
universes and saved continuations runs initially and then at the five-minute
fallback, including while known jobs are active. Same-process request
publication wakes the coordinator after the queue publication commits, and
records an owned workflow ID so the matching continuation can resume without a
workflow-directory scan. The standalone harvester keeps its configured interval
and shares the sweep lease. Queue and owner records remain durable authorities
for ownership, attempts, receipts and recovery.

Derived library discovery retains prompt write-triggered refresh and startup
reconciliation. Its cross-process fallback is five minutes. Full discovery still
checks snapshot completeness and preserves the last good generation. This bounds
discovery of changes made outside Zet without relying on parent directory times.

Storage health returns its saved healthy status without creating routine
writable probes. `require()` still checks root metadata and learned identity.
Forced checks remain available for first observation, explicit startup or
recovery, and confirmed storage errors. A failed forced check retains the
existing two-success recovery rule. Near-simultaneous checks in different
monitors share one per-resource probe result for up to 250 milliseconds after
completion, provided the resolved resource path and current metadata still
match. This covers queue and application roots shared across universe monitors
without combining their persisted health journals. It does not merge distinct
recovery successes because those remain separated by five seconds.
Authoritative catalog checks remain
read/write-existing when SQLite reports a hot rollback journal and never create
a missing catalog.

The dashboard storage banner checks on entry and tab return, then retries every
30 seconds only after it has observed unavailable storage. Task attention loads on
entry and user open, and refreshes every 30 seconds only while its dialog is open.
The AI Queue view uses a short two-second entry window so recently published
jobs can appear after the coordinator adopts their durable records. Settled
activity then checks every 10 seconds and returns to its two-second cadence while
a visible job is queued, running, or being collected. Pending route-specific
workflow status keeps its existing fast cadence.
The server-side queue activity projection refreshes when its endpoint is queried
and otherwise waits five minutes between fallback refreshes. It does not run a
separate two-second loop while the queue page is closed. If the visible queue
response indicates that its projection is stale, the browser temporarily returns
to two-second reads until it catches up, then settles again at ten seconds.

Unregistered cross-process queue publication may take one five-minute fallback
to discover while the coordinator is settled. This trades prompt discovery of
unregistered external work for less idle polling. Registered active jobs keep
the faster collection cadence, and an explicit/manual sweep remains available.

See [issue #294](https://github.com/Joebok/Zet/issues/294), the
[implementation plan](../../plans/completed/294-disk-efficiency.md),
[queue ownership](../COMPONENTS/QUEUES.md), and
[storage recovery](../COMPONENTS/STORAGE_RECOVERY.md).
