# ADR 0089: Fitting Room test fits

**Status:** Accepted for Zet issue #225

## Context

Costume and outerwear Draft generation, Candidate Board review, prompt compilation,
template authoring, queue collection, and Inventory publication already exist. A
Fitting Room should coordinate those operations around private named comparisons
without changing how the production Dressing workspace owns its boards or images.

## Decision

Store each named fit, private template, and view board beneath a universe-bound
FittingRooms root. Adapt the current Character Asset Container service to the private
board path and identify render ownership with the fit ID so ordinary collection and
attempt fencing still apply. Compile the private text through the canonical source
identity, retaining the captured prompt and reference snapshots on each candidate.

Persist run intent and its launch-time template and view recipe before dispatch.
Bind the snapshot to the same canonical editable source as the improvement preview
and record the effective text hash in new requests. Manual Resume uses the same
attempt when its snapshot and saved requests can be verified. It retains completed
views and fills vacant Draft slots in unfinished views.
Selective clearing is scoped to requested private boards. Full runs use the selected
FRONT as the reference for subsequent views; partial runs require and retain an
existing selected FRONT. Startup queue recovery also resumes active fit sequences.

Template Editor and Template Improvement may modify only the private costume or
outerwear copy. Promotion copies that source to its canonical master under the
existing publication fence. An optional clear is scoped to the originating production
combination, rechecks selected/locked effects, and delegates Inventory unbinding to the
existing Character Asset Container publication path. Promotion leaves the fit intact.

## Consequences

Promoting a shared outerwear template affects every combination using that master;
the optional board clear affects only the combination from which promotion started.
Fitting Room state is private and does not create production boards during listing.
The maintained fast E2E inventory does not cover the full Fitting Room lifecycle;
feature-specific disposable checks remain separate until explicitly approved for
permanent coverage.
