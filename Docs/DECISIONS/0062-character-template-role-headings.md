# 0062 - Grouped character templates retain logical compiler roles

Status: accepted
Date: 2026-12-02

## Context

Joe approved consolidation with short subheadings, allowing whitespace and order
changes while preserving every instruction. Facts, view notes and suppression have
different normalization, review and source-selection behavior. A plain merge changes
emitted instructions.

## Decision

Use one physical boundary pair per description group with reserved level-three
role headings. The shared layout service exposes the original logical section names
and actual physical source lines. Each role retains independent directive state.
Head Edit and feature-specific identity sections keep separate operational roles.
Generic view and reference instructions remain centrally owned.

Read both layouts. New shared templates use grouped sections. Current masters migrate
through reviewed manifests with verified backups, writer fences and journaled atomic
per-file writes. Frozen asks, completed prompts, archives and deleted sources are
excluded. An older deployed release must not read migrated masters.

## Consequences

Authors preserve short role headings instead of multiple boundary pairs. Full
syntax lives in shared manuals; brief template guides are outside emitted sections.
Section editing uses physical role spans, and malformed role structure fails validation.
The library path-format version and image/queue formats remain unchanged.

See [the completed implementation plan](../../plans/completed/character-costume-template-organization.md)
for validation and the completed Test and production migrations. Verified backups
and per-file journals are retained in the respective runtime state directories.
