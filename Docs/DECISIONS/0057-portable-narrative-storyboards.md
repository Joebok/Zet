# ADR 0057: Portable Narrative storyboard imports

Date: 2026-12-01
Status: Accepted

## Context

Storyboard authors need to create a complete ordered Narrative story with a backdrop and separately staged interaction groups per scene. The existing Adventure Log importer consumes configured Markdown candidates and combines subjects into a single target. It cannot accept a portable storyboard file with explicit groups.

## Decisions

- Accept a versioned JSON file through a preview and confirmation flow in Narrative Scenes. Parsing and durable import belong to a focused service; the web layer handles presentation.
- Store image-free authoring inputs in existing Narrative scene, element, and target records. Keep the final composition in written assembly staging until images exist.
- Identify an import by the exact source-byte SHA-256 digest within its universe. Identical bytes reopen the original story, while changed bytes create a separate story. Local edits to a completed story are preserved.
- Store an import receipt and source copy in universe-local `_state/NarrativeStoryboards/`. Reserve deterministic record IDs before multi-file writes so retries can resume without duplicating owned records.
- Import does not generate prompts or images and does not create candidate, selection, lock, or assembly layer records.

## Consequences

Formatting changes to the JSON create a separate story. The preview must show when an exact-byte import already exists. Import validation must reject unsupported data rather than silently dropping fields. Recovery can only resume its own incomplete destination; edits to that destination require review before retry.

## Scope

Music timing, lyric cues, numerical composition placement, and updates to existing stories from revised files are outside this contract.
