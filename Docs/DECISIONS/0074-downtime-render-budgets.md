# 0074: Shared time budgets for downtime Final image admission

Accepted: 2026-12-06.

## Context

The original [downtime fill](0067-downtime-rendering.md) admits every empty slot
on every enrolled board. Joe wants to limit the amount of routine work staged
while preserving partial boards for later downtime.

## Decision

The existing Config contract exposes local Morning and Bedtime times plus an
estimated Final render runtime and waking downtime budget. Defaults are 05:00,
21:00, six minutes, and sixty minutes. The admission service reads these settings
from the active file once per eligible pass so both coordinator hosts honor edits.

At bedtime, use time remaining until the next local Morning, accounting for its
calendar date and daylight saving offset. During waking hours use the configured
waking allowance. Divide by estimated runtime and round down. Share that slot
count across universes and boards in current visitation order, reducing the
overnight allowance as staging consumes time. Domain adapters retain readiness,
locking, request construction and persistence ownership. They report durable
reservations, including slots retained after a submission failure. Uncertain
failures stop further image admission in the pass.

Full boards consume enrollment at admission; partial boards remain enrolled.
Existing MP4 dispatch retains its activity gate and concurrency policy and is
independent of the image allowance, including when no image fits.

The existing queue-local cadence marker also stores the admitted proxy idle
episode timestamp. Claim it before domain admission under the existing lease,
preventing a second pass from granting another allowance before the proxy reports
new activity. Release a claim after a successful pass with no reservations so
prerequisites can become ready during the same idle episode. Retain it after a
crash or uncertain admission. A later proxy idle episode grants a fresh allowance.
No per-render downtime log, daily quota, new queue, or scheduler is introduced.

## Consequences and validation

This is an admission estimate, not a completion deadline or preemption policy.
Slow renders, staging overhead, foreground activity and budget-free MP4 work can
push completion beyond Morning. A crash after claiming an episode but before
publication can defer work until the next episode. Creative record versions and
universe enrollment versions remain unchanged.

Validation belongs to isolated disposable time/config/admission checks and the
existing approved E2E scenarios. Observed results are recorded in
[Testing](../Testing.md) and the implementation plan.
