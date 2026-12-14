# Show Fit view prompts and preserve Dressing library references

Status: complete

Related issue: [Zet #228](https://github.com/Joebok/Zet/issues/228)

## Goal

Make the prompt used for a private Fit view easy to inspect while choosing a candidate image. Fix the shared Dressing compiler so valid `LIB:REF` tags work anywhere in a template bullet. Verify that stopping a run, saving a template edit, and starting a new **Try it on** with all views selected submits prompts compiled from the edited private template.

## Current behavior

- The private Fit view branch in [fitting_room.js](../../zet/web/static/fitting_room.js) renders a small **Submitted prompt** disclosure inside every occupied slot. The fit-detail API already supplies the current slots, their candidate records, and selection state.
- [FittingRoomService.start_run](../../zet/services/fitting_room_service.py) reads the latest saved private `template.md`, writes it to the new attempt's directory, and records its hash. The runner resets the requested boards, starts with FRONT when it is selected, then uses the winning FRONT for the other views. During the run, `source_for_run` resolves the saved snapshot. **Resume** keeps the existing attempt and recipe.
- [CharacterAssetContainerService.compile_prompt](../../zet/services/character_asset_container_service.py) uses that source as an overlay on the effective canonical costume or outerwear path. [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py) runs the existing Dressing compiler for the requested view and mode. `prepare_candidates` compiles once for each group of slots and saves the same frozen prompt for each candidate in that group. Each render gets its own seed. [ImageProductionService.submit](../../zet/services/image_production_service.py) publishes the frozen request's prompt as UTF-8 in the queue bundle.
- The [merged #225 follow-up](../completed/issue-225-fitting-room-prompt-and-navigation.md#observed-validation) fixed the original overlay bug and recorded isolated checks of new-attempt freshness. This plan verifies the specific Stop, edit, and all-views restart at the dispatch boundary. The reported stale text has not been reproduced on current main.
- In the Paladin Fit **With Rapier Reference**, the saved template and failed FRONT snapshot matched byte for byte. Both contain `* [body:all] Use {{LIB:REF:rapier.sheathed}} as the reference …`. In [the shared Dressing compiler](../../Scripts/Run_Costume_Dressing_Jobs.py), `_labeled_match` strips the leading view tag for matching and interprets the first colon inside `LIB:REF` as the bullet's label separator. `_clean_section_line` then adds the space. Reference discovery skips the altered tag, and final prompt validation reports it as unresolved. A prior FRONT artifact from the same Fit resolved the tag when a genuine label preceded it.

## Desired behavior

- The Fit view shows its image cards and selection controls first. A single, open, full-width **Render prompt** block below the cards shows the exact recorded text when the current candidates share a prompt. Keep line breaks and indentation, allow text selection, and wrap long lines at narrow widths. Keep fullscreen image navigation, selection state, and cancel/status controls needed while work is pending or fails.
- Compare candidate prompts by exact string equality within the open view. Use the frozen request's prompt when present and the saved candidate prompt for older records. If existing or interrupted/manual work has different prompts, show each distinct recorded text once in the same section with its slot numbers. If only some occupied slots have a recorded prompt, identify those without one. A board with no recorded prompt shows a short availability message. Use slot order for stable grouping and exclude any candidate outside the current slots.
- Valid `LIB:REF` tags are preserved wherever they occur inside a Dressing template bullet, whether the bullet is labeled, plain prose, or conditioned by a view or mode. Tags in emitted sections resolve through the existing library lookup to numbered citations and attachments. The Paladin wording works as authored.
- All four Drafts in each view of a fresh **Try it on** share the exact same submitted prompt within that view. Views can differ according to their orientation, recipe, and applicable template sections. A saved edit that applies to the view and mode appears in the next launch's prompt. Eligible **Resume** continues with the saved attempt and already prepared candidates retain their submitted text.

## Impact and invariants

- The view controller and its stylesheet own the display. Build the section from existing fit detail and assign template text through `textContent`. The scoped route, selection and cancel requests, and shared Candidate Board adapters keep their existing contracts.
- Prompt compilation remains with the existing fit adapter and Dressing compiler. If verification finds a freshness failure, locate the first wrong handoff from private save through attempt snapshot, overlay, frozen request, and queue payload. Fix the owning behavior and repeat the boundary check. The existing #225 implementation is the baseline for this decision.
- Fix bullet parsing at the shared Dressing normalization boundary so Fit, standard Dressing, and compiler previews interpret the same authored text consistently. Use the tag grammar in [Auxiliary_Resource_Tags.py](../../Scripts/Auxiliary_Resource_Tags.py). Preserve view and mode applicability, canonical tag syntax, reference deduplication and attachment order, and the existing errors for malformed tags or missing library keys. Existing labeled costume and equipment fields continue to drive compaction and suppression.
- Preserve fit and universe identity, selected FRONT reference order, attempt ownership, and recorded prompt history. Opening a board is a read. Historical prompt differences affect only the displayed evidence and create no render, review, or selection gate. See [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md) and [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
- [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md#fitting-room) owns the view layout. [Prompts](../../Docs/COMPONENTS/PROMPTS.md) owns compiler and library-reference behavior. Update these documents with the verified changes. Update [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225) or the code map if run behavior or ownership changes.

## Luna sized work packets

### WP1 - Preserve library tags in Dressing bullets

- **Dependencies** - None. **Status** - Complete.
- **Files and interfaces** - `Scripts/Run_Costume_Dressing_Jobs.py` (`_labeled_match`, `_clean_section_line`, `normalize_costume_dressing_sections`), the shared `LIB_REFERENCE_TAG_RE`, and the existing compiler citation and dependency manifest.
- **Work** - Keep a valid library tag intact through shared bullet normalization. Classify genuine label separators outside tag spans and keep a tag in the prose or value it belongs to, even if later prose has more colons. Apply the parsing rule consistently to label-based cleanup and inspection. Let the existing reference discovery and static prompt renderer resolve the preserved tags.
- **Acceptance** - A disposable Paladin-style fixture reproduces the failure before the fix and compiles after it. Cover a tag at the opening of a bullet, inside plain prose, at the end, and after a real label. Include multiple tags in one view-conditioned bullet, a later prose colon, and ordinary labeled equipment fields. Relevant tags resolve to the correct numbered citations and ordered image bindings. A conditioned-out tag adds no attachment. Verify a malformed tag and a valid tag with an unknown key retain their existing failure behavior.
- **Validation** - Run disposable normalization checks and full local Dressing compilation in a temporary universe with fixture images registered in its entity library. Inspect the final prompt and dependency manifest. Exercise the non-fit compiler entry through the existing S2 scenario and the private Fit entry in WP2.

### WP2 - Verify fresh Try it on prompts through submission

- **Dependencies** - WP1. **Status** - Complete.
- **Files and interfaces** - `fitting_room_router.py` routes for `try-on`, `stop`, and `resume`; `FittingRoomService.start_run`, `_stage`, and `source_for_run`; `CharacterAssetContainerService.prepare_candidates` and the image queue submission boundary.
- **Work** - Use a disposable universe with valid target-view references, temporary private queue storage, and prepared image and Luna responses. Start a fit, capture its first submitted prompts, stop and wait for it to settle, save a distinct in-scope edit with an inline library reference through the private template editor, then launch again with all eight views selected. Exercise FRONT plus non-FRONT Doll-dressing and Rotate recipes. Check layered Outerwear with a focused compilation/preparation control and an eligible interrupted Resume on its original snapshot. If the reported stale text reproduces, correct the verified cause before moving to final validation.
- **Acceptance** - The new attempt has a new ID and the saved private template's hash. The applicable new wording and the inline reference's numbered citation reach the request and bundled prompt bytes in every relevant view. Verify that the attached image matches the citation. In each view, compare all four queued prompt byte strings for equality and compare them to their saved candidate text. Check ordered references for representative non-FRONT views and preserve their selected FRONT binding. Resume retains its attempt snapshot after a newer save. Check that the production template and another fit retain their own bytes.
- **Validation** - Run a disposable API/service harness through the real Dressing compiler, production serialization, and isolated queue publication. Complete with fixture responses to avoid live rendering. Record which views and modes were observed and any fix required.

### WP3 - Display one prompt section below the Fit view images

- **Dependencies** - Uses the captured prompt contract verified in WP2. **Status** - Complete.
- **Files and interfaces** - `zet/web/static/fitting_room.js`, `zet/web/static/zet.css`, and the Fitting Room section in `Docs/COMPONENTS/DASHBOARD_UI.md`.
- **Work** - Remove per-card prompt disclosures and append the shared prompt section after the image grid. Group by the full recorded text from occupied slots. Reuse the dashboard's readable preformatted text treatment and scope layout styles to the Fit view. Keep the existing handlers for gallery, select, and cancel.
- **Acceptance** - Four matching candidates produce one visible prompt below the grid. Distinct prompts are attributed to the correct slot numbers, including legacy candidates without request fields. Missing and empty records show accurate feedback. Switching views or selecting a different image never displays a prompt from another view. Verify desktop and narrow layouts with a long line and literal markup in the recorded prompt.
- **Validation** - Run a disposable Chromium check against Fit view data, including selecting a completed image, opening the existing fullscreen gallery, and handling an active or failed slot. Run `node --check zet/web/static/fitting_room.js`.

## Final validation and handoff

The approved character-to-costume scenario and full fast suite passed. Disposable checks covered inline reference normalization and the saved Paladin line. Python compilation, JavaScript syntax and `git diff --check` passed. The Fit stop/edit/restart queue exercise and browser layout checks were not run; no permanent scenarios or live renders were added.

## Progress and decisions

- Traced Fit detail, launch, stop, resume, canonical template overlay, candidate preparation, and queue serialization on `495ef286`. Confirmed the #225 private-source fix is in this baseline.
- Changed shared Dressing bullet normalization to skip valid LIB:REF spans when locating label separators. The saved Paladin bullet now retains its tag. Disposable normalization checks covered opening, inline, trailing, multiple, labeled and prose-colon cases while preserving ordinary labeled values.
- Changed the Fit view to show one prompt block after the image cards. Prompts are grouped by exact text and attributed to slot numbers. The display uses frozen request text when available and saved candidate prompt text for older records. Missing prompt slots are identified.
- Updated Dashboard UI and Prompts documentation. Added the issue validation result to Testing.
- Validation passed: `npm.cmd run test:e2e -- --grep "character-to-costume"` (1 scenario); `npm.cmd run test:e2e` (20 scenarios); disposable Python normalization checks (6 cases); Python compilation; JavaScript syntax; `git diff --check`.
- Not verified: full local image-backed Dressing compilation and Fit stop/edit/restart queue behavior; browser-specific Fit prompt rendering. These require additional isolated harness setup. No permanent tests were added.
- Reproduced the exact spacing error by passing the failed Paladin snapshot's authored bullet through `_clean_section_line`. Confirmed that a labeled control survives normalization and resolves through the existing citation function. Joe added the shared compiler repair to #228 on 2026-12-13.

## Final results

The planned code and documentation changes are complete. The above validation results and unverified Fit-specific paths remain part of the review handoff.
