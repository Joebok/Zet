# ADR 0087: Reviewed, recoverable Narrative revisions

Status: accepted for issue #185 implementation.
Date: 2026-12-12.

## Context

Narrative needs bounded assistant proposals that can update an existing story
without replacing unrelated saved authoring or production evidence. Repository
files are atomically replaced one at a time, so scene insertion, subscene
creation and membership updates need explicit recovery. Ordinary Narrative
writers share the same repository and may update the same JSON records.

## Decision

`NarrativeRevisionService` owns scoped proposals, captured authoring basis,
field-level review, selected-effect preview and apply. The assistant returns
allowlisted operations against server-captured record IDs. It cannot choose
arbitrary paths or perform writes. Additions receive deterministic IDs derived
from the story, revision and proposal-local key. Dependent additions and
membership operations are reviewed as one group.

`NarrativeRevisionRepository` stores universe-local sessions, frozen attempt
requests and apply receipts under `_state/NarrativeRevisions/`. The apply
receipt records selected operations and progress. A per-story active marker
reserves Narrative authoring while an apply is incomplete. Receipt intent is
written before marker publication and before destination writes. Repository
write and delete methods serialize their reservation check with mutation;
when a crash leaves an applying receipt without its marker, pending receipts
are discovered and remain fenced until explicit recovery.

Revision reads use `NarrativeRepository.revision_read`, which returns the
normal saved defaults without running target Inventory-journal recovery. This
keeps proposal and impact previews read-only. Apply merges reviewed fields
into freshly read records, writes child records before membership, and records
each boundary. Resume reuses the saved receipt and IDs. Keep applied work is
available only at a complete dependency-group boundary that passes validation.

Pending proposals do not reserve the story. Completed-image production
records remain separate from authoring changes: revision operations do not
rewrite candidate prompts, captured inputs, image files, selected IDs, locks,
or Inventory publication. Changed authoring can require prompt review before
new work while saved output remains evidence of the work already completed.

For element operations, the model may not invent persistent Inventory or study
identities. The review UI may collect explicit image, logical-reference, or
study choices. Existing owners resolve and validate these choices, and preview
rechecks the captured source evidence before Apply. No binding is required.

## Consequences

- Ordinary editing is allowed while a proposal is pending. During interrupted
  apply, authoring changes to that story stop until recovery is resolved.
- Unrelated fields in the same record survive a selected field update.
- A conflicted or missing owned projection stops recovery and retains its
  receipt and files for inspection; the service does not force overwrite or
  destructive rollback.
- AI output quality and provider-specific behavior require separate prepared
  or authorized live validation. Synthetic proposal checks establish only the
  contract and persistence behavior.

## Evidence

See the [completed issue #185 plan](../../plans/completed/issue-185-scoped-narrative-revision.md)
for implementation ownership, scope and validation evidence.
