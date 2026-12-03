# Costume Wizard feedback staging

Make feedback from a private costume test usable in the four interview sections. Automatically stage relevant instructions, retain both staged and manual direction through the section-by-section refine/save cycle, and place an apply/save action beside each suggested replacement.

## In scope

- Map review suggestions to Costume at a glance, Upper body and waist, Lower body and footwear, and Equipment, jewelry, and props.
- Put the instruction text in the relevant box without a "Suggested refinement" prefix.
- Stage automatically after review. Preserve direction already entered by Joe.
- Stage a separate, relevant instruction in every affected revision box when a finding spans multiple inputs.
- Restore staged directions and Joe's edits after a reload in the same browser tab, when that draft is resumed.
- Retain every section's revision direction through refine submission, proposal return, acceptance choices, and saves that advance the draft revision. This applies equally to review-staged, manually entered, and manually edited direction.
- Provide Apply and save section beside each proposed replacement so Joe can save it and continue to the next section without scrolling to the bottom.
- Preserve review and editing before the existing section refinement action.
- Use the verified template-to-interview mapping and the Luna sized implementation packets below.

## Current evidence

- [Costume Wizard guide](../../Docs/COSTUME_WIZARD_GUIDE.md) describes the four interviews and the Refine section, proposal acceptance, and Save Draft flow.
- [CostumeWizardService](../../zet/services/costume_wizard_service.py), especially `_render_job`, currently receives review refinements as an array of strings. The reviewer sees the assembled template, but receives no interview destination schema or interview text. Section interviews reject the older whole-template refine action.
- [costume_wizard_sections.py](../../zet/services/costume_wizard_sections.py), especially `template_design`, merges overview, upper, and lower bullets into garment facts. Equipment bullets remain separate. A labeled Footwear bullet in lower also supplies the separate Footwear field.
- Overview supplies Scene Costume Identity, Scene Costume Anchors, and Costume Identity Rules. These generated sections do not correspond to separate editable wizard inputs. A fact repeated in overview and a detailed interview can therefore need direction in both inputs.
- [zet.js](../../zet/web/static/zet.js), especially `renderCostumeSections` and `setCostumeWizardSession`, creates empty direction inputs whenever session detail is rendered. Direction text is currently lost when a section operation rebuilds the controls. Multiple staged directions must survive that rebuild so Joe can refine sections one at a time.
- `_render_job` stores each review with its render ID and draft revision. `_section_job` produces an unaccepted proposal and keeps the revision until Save Draft applies accepted replacements. Saving reassembles all generated template sections.
- `syncCostumeSectionActions` disables further section actions when accepted proposals or manual fact edits make the draft dirty. After checking a proposed replacement, Joe must save before continuing refinement. `saveCostumeWizardDraft` then clears proposal acceptance and rebuilds every section from the returned session, losing the other direction inputs today.
- The existing section action route in [app.py](../../zet/web/app.py) already supports `apply`. `CostumeWizardService.run_section(..., action="apply")` saves only that section's proposal through `edit_sections`, reassembles the template, and returns the new revision. The browser currently offers a checkbox and the bottom Save Draft control instead of exposing this focused action.
- [Existing Costume Wizard E2E scenario](../../tests/e2e/workflow-costume-wizard.spec.mjs) covers interview, private FRONT test, acceptance, and Dressing handoff. Its prepared review has no refinements, so it does not verify targeting or staging. Use disposable checks for the new behavior unless further coverage is approved.

## Desired behavior and design

**Automatic staging is agreed.** Place suggestions in their destination boxes after the completed test review. Joe still chooses when to Refine section and whether to accept its proposed replacement. Apply and save section provides acceptance and saving beside that replacement; the existing checkbox and Save Draft path remains available.

**Preserve operator text.** Automatic staging must retain direction Joe has typed. The proposed merge appends new instructions on separate lines and tracks each review so repeated detail refreshes cannot reinsert suggestions Joe edited or removed.

**Review contract for implementation.** Ask the existing render reviewer for instructions addressed to enabled interview keys, using the four interview labels and their current text alongside the generated template. Store validated targets with the render record and revision. Keep old string-only reviews readable; do not guess their targets through keyword matching or rerun old reviews automatically. Existing reviews gain automatic targeting only after a new test review.

Use an additive `section_refinements` object whose keys are enabled interview keys and whose values are arrays of plain instruction strings. An example is `{"lower": ["Set the lower garment length to mid-thigh.", "Keep the Footwear bullet as matching fuzzy thong slippers."]}`. Preserve the existing `review` and string `refinements` fields for display and compatibility. Absent structured targets mean there is nothing to stage.

The browser stages only a newly applicable review once and retains staged direction across section operations. A historical render review remains visible without being reapplied to a changed draft.

**Same-tab reload recovery is agreed.** Store the direction text and processed-review tracking in browser session storage, keyed by universe and wizard session, with per-section text. Restore it when the same draft is resumed after a reload. This includes deliberate empty text so cleared suggestions do not return. Retain it across draft saves while other sections still have work; clear its entry when that session is accepted or abandoned. Closing the browser tab ends this recovery scope.

Capture text as Joe edits it and before rebuilding the controls. A new review appends new instructions without overwriting text; repeated copies of the same instruction from that review are staged once. Keep staged text until Joe edits or clears it, so proposal rejection or a failed refine does not lose the direction. If browser storage is unavailable, preserve the current-page state and report that reload recovery is unavailable.

### Preserve directions through sequential refinement

**Direction belongs to the wizard session and section, not to a draft revision or review.** Store manual direction even if no test review has run or no structured targets exist. A saved replacement creates a new draft revision without invalidating the pending directions in other sections. Review revision matching controls whether new suggestions may be staged; it must not erase existing direction text.

Capture every enabled box before submitting Refine section or any save/apply action, and persist text on input. Starting a job temporarily removes direction controls today; do not interpret their absence as empty direction or overwrite the saved map. Restore the direction map after the running response, completed proposal, failed request, and successful save.

| Operator step | Required preservation |
| --- | --- |
| Stage review directions, enter a manual direction in another section, and edit a third | Keep the exact current text for each section independently |
| Refine the first section and wait for a proposal | Retain all direction text while controls rebuild and the job completes |
| Check Accept suggested replacement and use Save Draft | Save accepted facts; preserve direction for every section across the new revision |
| Use Apply and save section beside the first proposal | Save only that proposal; preserve all remaining directions and unrelated acceptance choices |
| Leave a proposal unaccepted, or encounter a failed refine/save | Retain the direction so Joe can edit or retry it |
| Continue with another section, then reload and resume in the same tab | Restore the pending text exactly and submit it as that section's direction |

Do not clear a session's direction map when a proposal is returned, an acceptance checkbox changes, Save Draft clears its checkbox selections, or the revision changes. Keep even the processed section's direction until Joe changes or clears it, or the session is accepted/abandoned. Preserving direction does not itself make the saved costume facts dirty or block another section action.

### Apply beside the suggested replacement

**Provide Apply and save section directly beside each proposal.** This button explicitly accepts and saves the displayed replacement in one action, using the existing section `apply` endpoint with the current revision. Joe can then continue to another section with its direction intact. Use a section-specific accessible name and show save success or failure beside the proposal.

The focused action saves only the named proposal. Preserve other pending proposals and their acceptance selections. Disable it while a job or its save is running, and when unsaved manual fact edits would be lost by rebuilding the controls; explain that those edits need Save Draft first. Accepted proposal checkboxes alone must not disable this focused action. Keep server revision checks and retain all direction text if the request fails. The existing bottom Save Draft continues to save its selected proposals and manual fact edits.

### Mapping examples

| Feedback | Input that owns the editable fact | Other input that may need direction |
| --- | --- | --- |
| Set lower garment length to mid-thigh | Lower body and footwear | Costume at a glance, if its summary or signature bullets also state garment length |
| Preserve matching fuzzy thong slippers | Lower body and footwear, with a Footwear label | Costume at a glance, if its current bullets describe footwear inconsistently |
| Preserve the deep V-cut neckline with black lace trim | Upper body and waist | Costume at a glance, if the neckline should appear in the generated identity and anchors |

**Every affected box is agreed.** Produce a short instruction tailored to each affected interview. Mention the editable fact and required result, rather than asking Joe to locate generated template sections. Preservation instructions remain valid direction when they express a review finding; unchanged matching facts do not need duplicate edits merely because generated sections repeat them.

## Impact and boundaries

- Backend ownership stays in CostumeWizardService and costume_wizard_sections.py. The existing public session projection passes through additive review fields; no new endpoint is needed for targeting.
- Keep the existing string refinements readable for historical sessions and review cards. Add structured targets to section-based render reviews, rather than changing every review consumer to interpret objects as strings.
- Send enabled interview keys, labels, current bullets, and the mapping of derived identity/anchor/footwear fields in the existing review request. No additional model call is needed. Validate target keys and instruction types before staging; invalid targeting must not discard the private image or the readable review.
- Retain draft revision checks, private render ownership, explicit proposal acceptance, and Save Draft behavior. Staging direction does not change saved costume facts or mark the draft as having unsaved fact edits.
- The nearby apply control reuses the existing backend action and remains explicit user acceptance. Preserve the serial refine/save workflow; parallel refinement and automatic application are outside this change.
- Stage only the latest review for the current draft revision. Retain directions already staged when Joe saves one accepted section and continues with the others. Historical reviews do not automatically stage again after a save.
- Use multiline Revision direction fields so several instructions remain readable. Keep the existing Refine section action and its accessible section-specific name.
- Documentation owners are Costume Wizard guide and the Costume Wizard subsection in Local Characters. Add a short code-map note only if the new targeting contract changes maintenance navigation; architecture and canonical template layouts stay unchanged.

## Implementation packets

Joe approved implementation on 2026-12-03. All four Luna sized packets are complete.

### WP1 - Return review directions addressed to wizard inputs

- Dependencies: acceptance of the plan.
- Files/interfaces: zet/services/costume_wizard_service.py (_render_job, section review response schema, saved render record); zet/services/costume_wizard_sections.py (shared interview descriptions and template mapping).
- Work: extend the section interview review request with its actual inputs and derivation rules; request tailored directions for every affected enabled key; validate and save additive structured instructions beside existing readable review text and string refinements. Leave the legacy editor review flow compatible.
- Acceptance: the garment length and neckline examples identify all affected inputs; footwear targets lower; omitted equipment receives no target; old sessions and string-only reviews remain readable; invalid targeting cannot silently misroute directions.
- Validation: disposable service checks using prepared responses and isolated temporary sessions, covering the three examples, skipped equipment, invalid targets, and legacy records. Use a verified Python 3 interpreter if those checks use Python. Run git diff --check.
- Status: complete.

### WP2 - Stage directions and preserve section editing state

- Dependencies: WP1.
- Files/interfaces: zet/web/static/zet.js (renderCostumeSections, setCostumeWizardSession, costumeSectionAction, syncCostumeSectionActions, save/resume/reset handling); existing /api/costume-wizard session and section action payloads.
- Work: render multiline direction boxes; initialize direction state for every interview session, including manual-only use; keep direction text and processed review tracking in sessionStorage keyed by universe/session, with per-section text. Capture all directions before refine/save and on input. Append new staged instructions after operator text and track processed render IDs. Restore text after controls rebuild, including running responses where direction controls are absent. Retain the direction map across proposal/acceptance changes and saved revisions. Restore the same tab's state after reload, including cleared boxes; isolate sessions and handle terminal cleanup and unavailable storage.
- Acceptance: suggestions arrive automatically in all affected boxes without a prefix; direction retention works without any review; manual, review-staged, and edited direction survive the full Refine section -> proposal -> Accept suggested replacement -> Save Draft -> next section sequence. The next request contains the exact retained direction and current revision. Direction-only changes do not dirty the saved facts; old reviews do not replay after save; reload/resume restores edited and deliberately cleared text.
- Validation: node --check zet/web/static/zet.js; disposable browser checks for the sequential flow above with mixed direction sources, including at least two revision-changing saves and a manual-only session, plus failed requests, repeated detail, session switching, reload/resume, and storage fallback. Run git diff --check.
- Status: complete.

### WP3 - Apply and save beside each proposed replacement

- Dependencies: WP2.
- Files/interfaces: zet/web/static/zet.js (proposal rendering, section action handler, syncCostumeSectionActions, acceptance state and local feedback); existing POST /api/costume-wizard/{session_id}/sections/{section}/apply; existing CostumeWizardService.run_section apply behavior.
- Work: place Apply and save section adjacent to each proposed replacement, with an accessible section-specific label and local result feedback. Reuse the current revision and existing focused apply endpoint. Capture direction state before submission, clear only the applied section's acceptance selection after success, and restore every direction from the retained map. Separate this action's guards from the generic dirty guard so a checked proposal can be applied; protect unsaved manual fact edits and preserve unrelated proposal selections.
- Acceptance: Joe can inspect a proposal and save it without scrolling to the bottom or first checking its acceptance checkbox. The action saves only the named proposal, advances the revision, and leaves all other directions and pending proposal choices intact. Failure preserves directions and proposals and shows the error locally. The bottom Save Draft path continues to work.
- Validation: node --check zet/web/static/zet.js; disposable prepared browser check of a nearby apply followed by another section's refine/apply, checking saved facts, request revisions, retained direction, unrelated proposals, the manual-edit guard, and failure recovery. Run git diff --check.
- Status: complete.

### WP4 - Verify the complete workflow and update its guide

- Dependencies: WP1, WP2, and WP3.
- Files/interfaces: Docs/COSTUME_WIZARD_GUIDE.md; Docs/COMPONENTS/LOCAL_CHARACTERS.md; this plan; Docs/CODE_MAP.md only if its maintenance note needs the new contract.
- Work: document automatic staging, input destinations, preservation of all direction sources through sequential refinement and saves, same-tab reload recovery, and the nearby Apply and save section action alongside the existing Save Draft path. Record validation evidence and limitations.
- Acceptance: a prepared private review stages actionable directions; Joe can add manual directions, refine/apply sections individually without scrolling to the bottom, and preview the derived template after multiple saves. Pending directions survive the checkbox/Save Draft route as well. No ordinary Dressing board is changed by a private test.
- Validation: npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs; inspect the disposable complete mixed-source direction/refinement/save case and nearby apply case because the approved scenario currently uses an empty refinements list; git diff --check and final diff review. Do not add permanent scenarios or materially expand coverage without approval. Do not invoke live AI or normal-library checks.
- Status: complete.

## Validation observed during planning

- Inspected the canonical section mapping, service review/proposal/revision flow, browser rendering and resume/save handlers, existing Costume Wizard scenario, and E2E runner argument forwarding.
- Verified the current dirty-state guard, acceptance checkbox handling, Save Draft rebuild, and the existing section-specific apply route/service while updating the plan. These were source inspections, not runtime validation.
- git diff --check passed after the brief updates. No application files have changed and no application tests have been run. Planned implementation checks above remain unrun.

## Open questions

None remain. Joe approved the complete plan and implementation is complete.

## Planning constraints

- Joe explicitly approved implementation on 2026-12-03. No external writes or live-library operations were performed.
- Use one agent, following the repository working agreement.
- Preserve existing changes. New permanent tests or scenarios require approval; select existing checks and disposable validation where sufficient.

## Progress

- 2026-12-03: Started a fresh brief under the repository's established plans/active convention. No application files changed.
- 2026-12-03: Joe chose automatic staging after review. Inspected authoritative template mapping, browser rebuild behavior, service revision/proposal flow, and existing scenario assertions. Application tests have not been run because this is planning only.
- 2026-12-03: Joe chose a tailored instruction in every affected revision box. Added three pending implementation packets for targeted reviews, browser staging/state preservation, and workflow validation/documentation. Browser reload lifetime is the remaining product choice.
- 2026-12-03: Joe chose to retain edited directions through reloads in the same tab. Completed the storage and staging rules and all packet acceptance checks. Plan ready for whole-plan review; all implementation packets remain pending.
- 2026-12-03: Joe clarified that sequential proposal acceptance and draft saves lose unprocessed directions, including manually entered direction. Made preservation across every stage and draft revision an explicit contract and disposable acceptance case, including manual-only use.
- 2026-12-03: Joe requested a save/apply option near each suggested change. Added Apply and save section using the existing focused apply endpoint, a separate Luna sized packet, and checks that other directions and proposals remain intact. The revised four-packet plan awaits whole-plan acceptance; no application implementation has begun.


## Final results

Implemented and validated on 2026-12-03. CostumeWizardService requests enabled interview targets in the existing review call and persists validated section_refinements with each render. Legacy string reviews remain readable. The browser stages current review instructions once, preserves manual/staged/cleared direction through sequential section operations and revision-changing saves, and restores it on same-tab reload. Each proposal has Apply and save section with local feedback and guards for unsaved manual facts. Terminal sessions clear retained direction.

Updated Costume Wizard guide, Local Characters, and the code map. No dependencies or permanent tests were added.

Observed validation:

- `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs`: passed, 1 scenario. Repeated after the final terminal-session cleanup change, also passed (26.5 seconds total).
- `node --check zet/web/static/zet.js`: passed.
- Python 3 AST syntax checks on both changed service modules: passed.
- Disposable Python checks: enabled/omitted interviews, mapping context, invalid targets, legacy missing targets, prefix removal, and duplicate normalization passed.
- Disposable Playwright checks exercised the actual browser functions with prepared responses: targeted staging, edited/deleted direction, duplicate prevention, manual-only direction, refine submission/running/proposal return, multiple revision-changing local applies, checkbox/Save Draft, unrelated proposal selections, manual-fact guard, failed apply, same-tab reload, and unavailable-storage memory fallback passed. The disposable script was removed.
- Final diff inspection and `git diff --check`: passed.

Limits: no live AI/render call or production-library check was performed. Real model targeting quality remains unverified; the existing approved scenario uses a prepared empty-refinements review, while disposable checks cover the new targeting/staging behavior.
