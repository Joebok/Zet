# Story Wizard Test repairs

Implementation and Test deployment complete for [Zet #177](https://github.com/Joebok/Zet/issues/177) and [draft PR #220](https://github.com/Joebok/Zet/pull/220).

## Goal

Let Joe resume **The Very Last Ferry** and complete the [Story Wizard walkthrough](../../Docs/STORY_WIZARD_GUIDE.md#the-last-ferry). Save should reliably preserve the work on screen. Scene development should make studies, style, groups and AI actions easy to find. AI should return a reviewable scene and apply the selected edits on the first click.

## Baseline and findings

- The retained worktree is `C:/Users/Joe/.codex/worktrees/issue-177-final/Zet` on `codex/issue-177-final`. Local HEAD matches draft PR #220 at `fd277c969e8c5c768aad1932538ccf980b4a1d97`. The active Test manifest records `3fa1a1f9ab9cf27ddf7f2ebd7a4503b93b00b465` from that same worktree and branch. The intervening diff contains two plan documents only.
- The saved ZetTester draft at revision 88 contains both Marrah and The Bell in Cast and context, and has no saved element-to-study links. Other populated Mara and bell studies exist in the same universe. Waiting has an accepted scene proposal. Ringing has a failed scene proposal with `scenes[0].elements[2].key is duplicated.` The earlier blank-key error comes from Joe's notes.
- [The wizard client](../../zet/web/static/story_wizard.js) saves draft fields and Cast and context through the draft endpoint. Scene study links set a separate publication review dirty flag. The global Save calls only the draft save, while navigation checks both flags. Preview and study-change review already flush the draft before reading it.
- The Linked study picker reads selected Cast and context studies and filters by element kind when the card is built. Changing Kind edits the draft but leaves the old choices in the picker until the card is rebuilt. A new element starts as a Subject. The publication screen offers a broader study picker and shares the stored mappings.
- Scene proposals pass through the strict storyboard parser before review. The request gives both scopes the same direction about empty keys for additions. The sequence path assigns stable keys. The scene path replaces the top-level scene key and passes element keys through unchanged. Model output can therefore fail independently of whether the draft saved.
- Applying a ready proposal is a local, revision-checked write with a receipt. It does not submit a new AI job. The saved Waiting result confirms eventual acceptance. The exact trigger for the first click's reported waiting state remains to be reproduced.

## Design

- Use one wizard save coordinator for draft fields and publication review. Save the draft first so new element keys exist, then save pending links and review fields using the returned revision. Use separate acknowledged baselines. A partial failure should say which changes still need saving, preserve them for retry, and keep navigation protection active. Also protect edits made while a save is in flight.
- Keep explicit Cast and context selection and field choice. Show the selected studies and save feedback there. Rebuild Linked study choices immediately after Kind changes. Explain where to add a missing study, and preserve saved links until the user explicitly changes or clears them. Preview selected context and Review study changes keep their existing review purposes.
- The wizard service owns stable IDs for scene proposals. Separate model references for proposed additions from saved IDs. Preserve existing IDs and their links. Give new elements and groups stable IDs, and resolve group members before strict storyboard validation. Handle blank or repeated model keys when the mapping is unambiguous. Explain ambiguous group references as a proposal failure, preserving the accepted draft. Before applying a subset, check it against the resulting scene, group membership, study links and continuity bindings. Keep portable import validation strict.
- Put Direction for AI, model and the two start actions at the top of Scene outline and Scene development, with the scene picker first in Scene development. Say what the current action needs and let the user start from a premise or brief direction and an outline scene, as applicable. Show queued generation, ready review, applying, applied and failed as distinct states.
- Use compact light-green cards for elements and interaction groups. Put short controls side by side where they fit. Keep free-form text full width. Show group titles and count even when details are closed, and open and focus the group immediately after it is added. Use the existing Narrative style vocabulary and defaults for scene and target dropdowns. Give study proposals a checkbox beside the content and distinguish Current, Proposed and Reason using the candidate prompt review as the visual reference.

## Luna-sized work packets

### 1. Save and navigation

- **Owner** `story_wizard.js` and `story_wizard_publication.js`. Use the existing draft and publication review endpoints in `narrative_router.py`.
- **Depends on** None.
- **Acceptance** Add an element, select a link, edit a Cast and context field, click Save and return to Story Wizards with no warning. Reopen and verify each edit. A rejected or stale write remains visible and retryable. Clean Review and publish visits do not mark the draft dirty.
- **Validation** Disposable Playwright checks cover delayed and failed requests, a save with a concurrent edit, and draft success followed by a review failure.

### 2. Study selection and linking

- **Owner** `story_wizard.js`, `story_wizard_publication.js` and the wizard sources endpoint as needed. Reuse Narrative Study discovery if pagination or unavailable rows prove relevant.
- **Depends on** Packet 1 for durable links.
- **Acceptance** A selected character can be linked to a Subject. A selected bell can be linked immediately after changing an element to Prop, in Waiting and Ringing. Remaining Mara and bell studies are discoverable in Cast and context. Show a reason when a study cannot be selected. Distinguish context selection from element linking and preserve legacy, unavailable or incompatible links until explicitly resolved.
- **Validation** Disposable browser replay with multiple characters and props, a study with no established fields, and saved links across reload.

### 3. Scene proposal identity and validation

- **Owner** `narrative_story_wizard_service.py`, `narrative_story_wizard_contract.py` and the active `narrative_story_wizard` instructions. Keep `narrative_storyboard_format.py` as the strict validator.
- **Depends on** None. Coordinate final integration with packet 2 because study links use the same element keys.
- **Acceptance** Generate an initial Ringing proposal from intent or direction with a partially developed scene. Exercise the reported blank and duplicate key shapes. Valid additions and group membership survive review and apply. Ambiguous references produce a readable failure with a fresh-request path. Existing group members, study and Inventory links, and continuity bindings keep their IDs. Frozen retries keep their captured request.
- **Validation** Disposable prepared replies cover old and new keys, new groups, ambiguity, partial acceptance, and reload and export. Exercise manual and AI drafts through the same service validation.

### 4. Review application and AI status

- **Owner** `story_wizard.js` and `NarrativeStoryWizardService.resolve`. Inspect the existing continuation and queue reporting only to trace a genuine generation discrepancy.
- **Depends on** Packets 1 and 3.
- **Acceptance** Applying a ready sequence or scene proposal shows Applying then Applied, reflects the saved values on reload, and produces no new queue job. Preserve selections while the same proposal is visible and after a recoverable apply failure. A newer attempt or stale proposal cannot receive an older selection. Compare genuinely running generation to the queue and keep polling limited to active work.
- **Validation** Disposable prepared responses exercise a same-page first Apply, a failed apply, a delayed response, a competing draft revision and reopening pending review. Run the existing S3 and S4 checks for shared Narrative and queue behavior.

### 5. Cards, style and control placement

- **Owner** `story_wizard.js`, `narrative_studies.js`, `narrative.css` and the existing Narrative style control in `narrative.js`.
- **Depends on** Packet 2 for the final linked-study control and packet 4 for status text.
- **Acceptance** Existing group names and count are apparent, the added group opens, and card controls stay contained at narrow widths. Scene style offers Canonical and Environmental. Use Inherit scene only for targets where supported. Existing unset values show their effective default and unrecognized saved values stay visible for correction. Start an outline or scene request from the controls at the top. The study checkbox aligns with the suggestion and the three comparison fields are distinct on desktop and at narrower widths.
- **Validation** JavaScript syntax checks and disposable browser inspection at desktop and narrow widths. Verify style selection across save, reload and publication in disposable data.

### 6. Walkthrough, candidate and Test

- **Owner** Issue worktree and [deployment workflow](../../.github/CODEX_WORKFLOW.md#branch-testing-before-pr-delivery). Refresh the [walkthrough](../../Docs/STORY_WIZARD_GUIDE.md) and affected Narrative and code-map notes if the final behavior changes their directions or ownership.
- **Depends on** Packets 1 through 5.
- **Acceptance** Replay study interview review, Cast and context, outline, Waiting and Ringing, Apply and publication preview with prepared responses and disposable data. Use a dev copy or fixture equivalent to the reported draft. Preserve Joe's original draft and verify it still opens on the deployed revision. Capture the pending milestone walkthrough handoff for Joe on Test.
- **Validation** Run JavaScript syntax checks for edited modules, Python 3 compilation for edited modules, `npm.cmd run test:e2e` and `git diff --check`. Compare source to current `origin/main` before pinning a clean, committed candidate. From the primary checkout, invoke the authorized Test wrapper with the retained worktree and full SHA. Record the wrapper's suite result, active revision, and Test smoke checks. Update the existing draft PR with the validated candidate and acceptance steps under the issue workflow.

```powershell
& 'C:\Users\Joe\Projects\Zet\Update_Test.ps1' -Action Deploy -SourcePath 'C:\Users\Joe\.codex\worktrees\issue-177-final\Zet' -Revision '<full candidate SHA>' -AuthorizedDeployment
```

## Validation boundaries and status

The approved 20-scenario suite provides shared regression coverage. Focused disposable checks cover wizard-specific behavior missing from that suite. Use isolated dev storage and a private fixture queue for scripted replays. The existing optional live Narrative check is outside this run. Deployment and a Test smoke check require the approved work to have passed isolated validation. PR approval and production delivery are separate decisions.

2026-12-12 planning verified the branch, Test release manifest, persisted draft state and code paths. Joe then approved implementation and Test deployment.

## Results

- Implemented all six packets. JavaScript syntax, Python compilation and Git whitespace checks passed. The approved `npm.cmd run test:e2e` suite passed all 20 scenarios locally.
- Disposable browser replay covered Cast and context, changing Kind and linking a prop, compact group controls, the style dropdown, a rejected publication review save followed by retry, an edit made during Save, clean exit, first-click Apply, reload, and incomplete and successful publication previews. A prepared study reply verified the checkbox beside the Current, Proposed and Reason rows. Prepared scene replies covered blank keys, duplicate keys, group remapping, ambiguous references, and preserving saved link identity. Apply generated no additional request.
- The Test updater staged `69cefa92032ee6af756f6d974d3535cad3fa4ad7`, passed all 20 scenarios again, confirmed health on port 8082 and started the answer harvester. A read-only smoke check opened the original ferry draft and inspected Ringing, style options, group count and Cast and context. The saved draft matched its pre-deployment SHA-256 hash.
- The first reported waiting display was not reproduced from the historical session. The isolated checks used prepared replies. Joe's live walkthrough and PR acceptance remain pending. Start a fresh request in Ringing to use the updated proposal instructions.
