# Story wizard

The Story wizard starts an editable visual storyboard and exports the supported
version-1 file for the existing Narrative Scenes importer. The wizard keeps its
saved draft and selected study/continuity context in the selected universe.

Open **Narrative Scenes > Story wizard**, enter a title and brief, and create a
draft. Select established study fields as JSON when needed. An optional source
story supplies broad story discussion to sequence drafting. Map a wizard scene
key to a saved source scene ID to include that scene's scoped planning context.
Preview selected context before dispatch; the preview displays the actual
selected sources. An unmapped wizard scene has no resolved temporal continuity.

Propose a scene sequence, review its questions or proposed beats, and accept or
reject it. Develop one saved scene at a time, then review and resolve the result.
The JSON editor can edit every portable version-1 scene, element, backdrop,
interaction-group, and assembly field. Save to keep work and resume later. A
stale revision requires reloading before changes can be saved.

Complete scenes require intent, elements, backdrop direction, assembly staging,
and narrative/staging for each interaction group. Every visible subject and prop
must belong to a group. Validate and preview to see the importer breakdown and
reference gaps. Download a validated `.json` file, then choose **Import
storyboard** in Narrative Scenes and review the importer preview.

Portable storyboard version 1 contains visual authoring only. Selected study
fields, source mappings, questions, and proposal history stay in the saved wizard
session and are not embedded in the download. The wizard does not create
Narrative records, attach Inventory references, or start image work.

AI requests use the configured `narrative_story_wizard` model role through
AI_Proxy. A sequence or scene request is bounded, saved before dispatch, and
reviewed before acceptance. Retry reuses its frozen request. Changes to a draft
make an outstanding proposal stale.
