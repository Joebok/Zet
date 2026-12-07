# 0073 - LLM prompt context projections

Accepted: 2026-12-05 through the approved LLM prompt review plan.

## Decision

Build each new LLM request from the task's applicable creative requirements,
ordered reference roles and current operator direction. Keep ownership, UUIDs,
source paths, hashes, board slots, seeds, queue history and repeated provenance
in Zet's records and request manifests. Shared guidance must not reintroduce
those values from a full routing-context dump.

When a model needs to identify an output, element, source or line, use a
request-local label and map it back to the saved identity before existing
validation and persistence. Preserve exact frozen production prompts, ordered
inputs, retries and older saved requests. New saved review criteria may be added
alongside a frozen prompt when later analysis needs the criteria without its
render-time attachment numbering.

Keep authored creative text intact, including literal text intended for an image.
Replace file-like values only when they are generated labels or metadata being
projected into model context. Use visible image headers only for the scoped
Dressing and Assembly review path supported by the prior identity experiment.
Retired and unused processes stay out of scope.

## Consequences

Prompt producers own a small semantic projection, while Zet retains the full
source record and reversible mappings. Existing response validators and saved
record shapes remain authoritative. Old records without an additive criteria
projection continue without that unavailable context; they are not recompiled
from newer sources.

The implementation and documentation are recorded in the [prompt review
plan](../../plans/completed/llm-prompt-review.md). Disposable composed-request
checks, copied-board Luna reviews, image-header inspection, and two Dev renders
were completed for the recorded cases. The approved isolated E2E suite passed
after the final shared-renderer fix. These checks do not establish broad model
reliability or production rollout.
