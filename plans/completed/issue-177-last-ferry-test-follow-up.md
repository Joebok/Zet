# Address The Last Ferry Test findings

Status: Complete on Test at `3fa1a1f9ab9cf27ddf7f2ebd7a4503b93b00b465`.
Related: [Zet #177](https://github.com/Joebok/Zet/issues/177), [draft PR #220](https://github.com/Joebok/Zet/pull/220), [authoring plan](issue-177-narrative-authoring.md), [acceptance plan](issue-177-final-acceptance.md).

## Goal and Test evidence

The Test build at `abe936a46a368922e67ea348f673d5f5edbe6e7c` published the manual two-scene story and completed a live GPT Luna 6 outline with individual change review. Both old drafts resumed without blinking. Rename, archive filtering, and the move to Deleted passed. Existing saved studies opened blank and disabled with a status of `[object Object]`. That blocked a real study revision and its field review in both draft and published story. Required scene fields surfaced one at a time late in validation. Scene elements required typing names and linking studies again at publication. Active included a published card.

Keep study snapshots and explicit field decisions, scene and element keys, portable storyboard v1, revision and publication receipt checks, and GPT Luna 6 defaults. Keep manual element entry and free stage navigation. Treat published status as a list presentation based on the existing story link. Retain the existing Active, Archived, and Deleted lifecycle and restore behavior.

## Luna work packets

### 1. Repair saved study loading and confirm revision review

- **Files and interfaces** · `zet/web/static/narrative_studies.js`, `zet/web/narrative_study_router.py`, the existing wizard and published story study update endpoints and shared `mountStudyChanges`.
- **Work** · Use the same scoped query contract for study detail as the list and save paths. The detail GET currently sends the universe header but omits the required `universe_id` query parameter. Render FastAPI's structured errors as readable messages, with a fallback if the body is unreadable. Surface detail and source list failures where the author can retry safely, preserving any existing source links. Keep the router's universe guard. Investigate the update services only if the restored normal journey exposes another failure.
- **Acceptance** · Open a legacy study and a newly created study from the list and from a direct URL. Existing fields and sources appear and Save works. Reload and see the new revision. With two established fields changed after a draft and a story captured the earlier version, compare old and new values in both consumers. Accept one field and keep the earlier value of the other, then reopen and verify both choices. Confirm the change was pending before review and exercise a missing study and wrong universe with readable feedback.
- **Validation** · Disposable browser journey and GET/PATCH response inspection in an isolated universe. Module syntax check. This packet can ship independently of the usability changes.
- **Progress** · Fixed the detail GET to send the required universe query and made structured API errors readable. In Test, opened the saved Mara study and confirmed established values load; changed two fields and reviewed them field by field in a draft and published story. Accepted one field and kept the other in each consumer, then confirmed both reviews cleared. Removed the temporary participant and restored the source study values.

### 2. Surface actionable scene completeness

- **Files and interfaces** · `zet/services/narrative_story_wizard_contract.py`, `narrative_story_wizard_service.py`, `zet/web/static/story_wizard.js` and its styles.
- **Work** · Have the existing server contract collect semantic completeness findings for all scenes, with stable scene, section, and field identifiers where applicable. Keep the existing preview response's human-readable issues and add structured details for navigation. Reuse the same checks for publication and export admission. Keep malformed data checks separate and preserve the ability to save partial work. Show short field guidance beside intent, visual elements, backdrop direction, interaction members and group direction, and final assembly staging. Surface validation feedback next to the action, and make each scene finding open the scene and relevant section. Keep focus and edits stable across save and navigation.
- **Acceptance** · Omit different requirements in two scenes. See both sets of findings in one validation, jump directly to each field, fix it, and save. Verify group membership for subjects and props and the existing environment exception. Verify incomplete work can autosave but cannot publish or export. A complete manual and an accepted AI scene pass the same checks.
- **Validation** · Disposable two-scene browser check, including malformed input and successful preview/export. Module syntax check.
- **Progress** · Added inline guidance for backdrop direction and final assembly staging. `NarrativeStoryWizardService.validate` now retains structural validation and returns semantic completeness findings for every scene. Publication preview preserves the human-readable issues and exposes scene/section/field coordinates; its controls navigate to the affected scene and open its relevant section. The same validator gates preview, export and publication. On Test, both scenes' six missing element, backdrop and assembly requirements appeared together. The Backdrop finding selected the correct scene and opened that section.

### 3. Pick studied subjects and props while developing scenes

- **Files and interfaces** · `story_wizard.js`, `story_wizard_publication.js`, wizard service publication review and its existing scene/element mapping.
- **Work** · Add a name-searchable picker for eligible studies already selected in Cast and context. Offer clear kind labels, prefill a matching subject or prop name, and keep appearance and staging editable. Reuse the existing publication element mapping keyed by scene and element. Make scene development and publication review edit the same mapping so the author can see, change, or clear the study without re-entering it. Keep explicit Inventory references independent. Define and exercise the save order for new elements and mappings, including dirty status and retry if the draft saves but the mapping write fails. Route removal or replacement through existing binding guards. Keep study revision incorporation explicit and avoid copying unselected study material into scene text.
- **Acceptance** · Pick Mara and the bell in Scene development, add a manual element, save and reload, and confirm the selected studies appear in publication review without a second selection. Change or clear a binding and preserve an independent Inventory reference. Verify manually entered and older draft elements remain editable, and publishing carries the reviewed associations into Narrative. Reuse packet 1's published update check with these links.
- **Validation** · Disposable picker, save/reload, and publish journey using the existing receipt path.
- **Progress** · Added a kind-filtered picker for studies selected in Cast and context to each scene element and wired it to the existing publication review mapping. Selecting a study on a new element also supplies its name while preserving manual editing. Test inspection exposed a kind-name mismatch that omitted character studies from Subject elements; mapped Subject to character/other and redeployed. On Test, Mara appeared for a Subject, selecting her prefilled the name, and the publication review showed the link after save and reload. Cleared the mapping and removed the temporary element. Inventory references remain independent.

### 4. Give published stories a clear home in the wizard list

- **Files and interfaces** · List rendering and saved filters in `story_wizard.js`, existing list `story_id` and `lifecycle` values, published story route.
- **Work** · Add a Published view derived from active rows with a publication link. Active shows work the author can continue. Published cards identify the published story and offer **Open Narrative story**, with access to the read-only wizard record. Keep archived and deleted records in their existing views regardless of publication and show their publication status where relevant. Use existing lifecycle actions and support old saved filters.
- **Acceptance** · Publish once and see the wizard move out of Active into Published. Open the matching Narrative story and read-only wizard. Archive or restore the wizard record through existing controls and verify the published story remains accessible. Confirm draft search, resume and Deleted filtering still work.
- **Validation** · Disposable list and route check with one published record and one draft.
- **Progress** · Added a Published list filter derived from `story_id`, a direct Narrative story link, and lifecycle visibility for archived or deleted published records. On Test, the published acceptance card appeared in Published with **Open Narrative story** and disappeared from Active after reload. The existing Deleted view and saved active drafts remained accessible.

### 5. Review and rerun acceptance

- **Dependencies** · Packets 1–4. Update [the walkthrough](../../Docs/STORY_WIZARD_GUIDE.md) for required inputs, study selection and revision review. Update the [Narrative component guide](../../Docs/COMPONENTS/NARRATIVE.md) and [code map](../../Docs/CODE_MAP.md) where contracts or entry points change. Record results in the [acceptance plan](issue-177-final-acceptance.md).
- **Review** · Check shared error handling and universe routing, stale revisions, publish/export admission, mapping round trips, current and older drafts, focus and labels, and the separation of wizard lifecycle and published story. Review the final diff for scope and unintended changes.
- **Validation** · Final `npm run test:e2e` passed all 20 approved scenarios. `node --check` passed for both modified JavaScript modules; `git diff --check` passed. The authorized deployment wrapper reran the 20-scenario suite and started Test at the candidate below. Browser checks verified saved study loading, draft resume, GPT Luna 6 default, multi-scene findings and navigation, the Published list and link, draft and published field reviews, and linked Subject study save/reload. No live AI request, export, new publication or render was made during this follow-up.

## Validation results

- Candidate `3fa1a1f9ab9cf27ddf7f2ebd7a4503b93b00b465` is running at `http://localhost:8082`.
- The supported Test deployment wrapper passed all 20 approved E2E scenarios, whitespace validation, and the Test health check.
- `node --check zet/web/static/narrative_studies.js`, `node --check zet/web/static/story_wizard.js`, `git diff --check`, and `npm run test:e2e` passed on the candidate before deployment. The deploy wrapper repeated the 20 approved scenarios.
- UI inspection suggestion: the scene editor is vertically long; focusing the first missing input after a finding jump may make completion faster. This is not blocking acceptance.
- No live model request, export, publication, or image render was made in this follow-up. The full #177 milestone acceptance and Joe's product review remain separate.
