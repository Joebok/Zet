# ADR 0085: Story wizard publication

Date: 2026-12-11
Status: accepted with issue #184 implementation.

## Decision

A complete, accepted wizard draft can be explicitly published to ordinary Narrative story, scene, element and target records. `NarrativeStoryboardImportService` remains the one image-free materializer. Portable imports keep their raw-byte digest identity; wizard publication uses a universe-local session identity so separate drafts do not reopen one another merely because their exported bytes match.

Publication freezes the saved wizard draft and writes its ordinary receipt and source snapshot under `_state/NarrativeStoryboards/wizard-<session-id>/`. Repeated completed publication reopens the existing story. A kept partial publication is retained for manual completion and cannot resume through the wizard. Neither flow removes records or automatically generates prompts, images or assembly layers.

## Consequences

The existing portable version-1 format and file-import contract remain unchanged. Direct publication accepts explicitly reviewed element asset/reference/study mappings and optional participant, scene binding and fact continuity using wizard-local keys. The existing Narrative element and continuity owners validate and save the translated records. Drafting context alone is never promoted. Source checksums/revisions are not fully captured in publication evidence yet. The immutable accepted visual draft and review are saved with an evidence digest. Each scene gets a durable intent before its writes and a post-state digest after completion. An incomplete destination is preflighted for unowned membership, field changes and image work before scene writes continue. A manual conflict stops recovery and retains the receipt. Per-binding intent/completion digests are recorded in the receipt. Individual low-level file write receipts and source catalog checksums/revisions remain incomplete.

See [Narrative](../COMPONENTS/NARRATIVE.md#publish-a-story-wizard-draft-issue-184), [data model](../DATA_MODEL.md), [wizard guide](../STORY_WIZARD_GUIDE.md), and [issue plan](../../plans/completed/issue-184-wizard-publication.md).
