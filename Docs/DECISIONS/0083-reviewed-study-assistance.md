# ADR 0083: Reviewed narrative study assistance

Status: accepted with issue #181 implementation.
Date: 2026-12-09.

Narrative studies remain manually authored records. LLM interviews may retain
bounded questions, answers, proposals and dispositions as evidence, but only
explicitly selected proposals become established study facts. Current session
state stays optional in the version-1 study record so a selected Apply can
atomically commit authored values, dispositions and an idempotency receipt.
Immutable prepared requests, results and replaced session archives stay outside
the study record's hot path.

Each attempt saves the complete bounded provider request before activation.
Resume and Retry use that frozen model, instructions, prompt, schema and options;
Retry receives new attempt and job identities. Session revision is separate from
the creative study revision. Apply requires the captured study revision plus
session and attempt ownership. Authored edits stale the review, while cancellation
and publication admission are fenced to the owning attempt.

General Question Ask receives only an explicit, revision-captured projection of
selected accepted study fields. Study editing and consultation share expertise
but keep separate mutation contracts. Scene bindings do not enrich prompts,
render inputs or unrelated Ask context automatically. This preserves manual
authority, avoids cross-file apply recovery, and keeps image production records
independent from study prose.
