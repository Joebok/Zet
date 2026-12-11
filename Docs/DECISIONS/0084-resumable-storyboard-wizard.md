# ADR 0084: Resumable storyboard wizard

Status: accepted with issue #183 implementation.
Date: 2026-12-11.

The story wizard owns a universe-scoped draft and its review evidence under
`NarrativeStoryWizards`. It does not mutate Narrative stories or scenes. Every
AI request is saved with its selected sources, task instructions, schema,
model, prompt and options before it is submitted through AI_Proxy. A durable
continuation is fenced by the wizard session revision and attempt ID; resuming
the dashboard can recover a pending request. A proposal remains separate from
accepted content until the user resolves it.

Study fields are selected explicitly. A saved source story contributes only
through an explicit source-scene mapping for a wizard-local beat; the wizard
does not infer temporal order or continuity. Current source revisions are
checked before accepting a proposal.

Export remains the existing version-1 visual storyboard format. Study links,
continuity, review history and provider evidence stay in the wizard session,
and the UI discloses that export omits them. Export is deterministic and only
available after every scene meets the wizard's completeness rules. Import
remains an explicit separate Narrative action; the wizard creates no Narrative
records, bindings or image jobs.

This keeps authoring, provenance and proposal evidence durable without changing
the established importer contract or treating provider output as accepted
creative data. See [the operator guide](../STORY_WIZARD_GUIDE.md),
[Narrative component](../COMPONENTS/NARRATIVE.md), and
[completed issue plan](../../plans/completed/issue-183-story-wizard.md).
