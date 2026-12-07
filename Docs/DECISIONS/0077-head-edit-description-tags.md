# 0077 - Head Edit uses one all-view description

Status: accepted
Date: 2026-12-07

## Context

Head Image Edit had a FRONT-named description and a separate view-override
section. The shared tag system now expresses line-level view visibility, so the
section split no longer matches how authors organize reusable head facts. Direct
concatenation of old sections is unsafe because section directives have local
scope and prompt source maps must point to the original lines.

## Decision

Use `HEAD_EDIT_DESCRIPTION` as the only description authoring key. Untagged facts
apply to all eight views; leading view tags scope individual facts. Keep preserve,
phase-change, reference, expression and review sections for their distinct jobs.

During rollout, read the old FRONT description and view overrides as independent
physical fragments. Apply each fragment's directives and view conditioning before
joining emitted prose, and keep fragment source paths and line numbers in the
prompt source map. Fail on simultaneous nonempty canonical and legacy sections.

Migrate only current Character.md masters with the existing reviewed, journaled
template migration mechanism. Reports preserve exact backups and reject default
or canonical-only scope that cannot be shown safe. Deploy compatible readers and
writers before applying the Test report and then the separate Live report. Saved
sessions, proposals, frozen prompts/retries and published images remain unchanged.

## Consequences

Authors no longer use a misleading FRONT section or duplicate view storage.
Untagged head facts intentionally reach every view. Legacy readers remain until
current masters are migrated and retained older inputs no longer require them.
The library path, queue records and image publication formats do not change.

See [issue 156](https://github.com/Joebok/Zet/issues/156), the
[implementation and rollout plan](../../plans/active/issue-156-head-edit-view-tags.md),
and [recorded validation](../Testing.md#head-edit-description-rollout-issue-156-2026-12-07).
