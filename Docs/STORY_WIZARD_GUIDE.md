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
session and are not embedded in the download. After a complete draft passes validation, choose **Create Narrative story** to publish it directly. Publication uses a session-specific destination and can be reopened from the wizard. Once publication starts, the draft is frozen. A partial publication can be resumed or kept for manual completion in Narrative. The element review searches approved Inventory images and lets you choose an exact image or available logical reference, plus an optional study link. An optional continuity JSON review can define participants, wizard-scene element bindings and facts; the server maps those keys to the created Narrative records. Review evidence captures selected image-byte checksums and study revision/content projections; changes to a chosen source before its binding is written require another review. Drafting context is not accepted automatically. Publication creates authoring records only and does not start image work. The portable file download and separate importer remain available.

AI requests use the configured `narrative_story_wizard` model role through
AI_Proxy. A sequence or scene request is bounded, saved before dispatch, and
reviewed before acceptance. Retry reuses its frozen request. Changes to a draft
make an outstanding proposal stale.

Publishing opens the normal Narrative story. From that saved story, **Revise
this story with a proposal** can add an ordered scene or revise a saved
interaction without copying the story. The separate revision session does not
change the wizard's accepted draft or publication receipt. Review each change
group and its affected work before Apply; saved image and render evidence stay
attached to their existing Narrative records. See [Narrative](COMPONENTS/NARRATIVE.md#scoped-revisions-of-existing-stories-issue-185).
