# Show the submitted prompt on each Fit view

Status: active, awaiting implementation approval

Related issue: [Zet #228](https://github.com/Joebok/Zet/issues/228)

## Goal

Make the prompt used for a private Fit view easy to inspect while choosing a candidate image. Verify that stopping a run, saving a template edit, and starting a new **Try it on** with all views selected submits prompts compiled from the edited private template.

## Current behavior

- The private Fit view branch in [fitting_room.js](../../zet/web/static/fitting_room.js) renders a small **Submitted prompt** disclosure inside every occupied slot. The fit-detail API already supplies the current slots, their candidate records, and selection state.
- [FittingRoomService.start_run](../../zet/services/fitting_room_service.py) reads the latest saved private `template.md`, writes it to the new attempt's directory, and records its hash. The runner resets the requested boards, starts with FRONT when it is selected, then uses the winning FRONT for the other views. During the run, `source_for_run` resolves the saved snapshot. **Resume** keeps the existing attempt and recipe.
- [CharacterAssetContainerService.compile_prompt](../../zet/services/character_asset_container_service.py) uses that source as an overlay on the effective canonical costume or outerwear path. [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py) runs the existing Dressing compiler for the requested view and mode. `prepare_candidates` compiles once for each group of slots and saves the same frozen prompt for each candidate in that group. Each render gets its own seed. [ImageProductionService.submit](../../zet/services/image_production_service.py) publishes the frozen request's prompt as UTF-8 in the queue bundle.
- The [merged #225 follow-up](../completed/issue-225-fitting-room-prompt-and-navigation.md#observed-validation) fixed the original overlay bug and recorded isolated checks of new-attempt freshness. This plan verifies the specific Stop, edit, and all-views restart at the dispatch boundary and ties it to the board display. The original report predates this inspection of current main and has not been reproduced here.

## Desired behavior

- The Fit view shows its image cards and selection controls first. A single, open, full-width **Render prompt** block below the cards shows the exact recorded text when the current candidates share a prompt. Keep line breaks and indentation, allow text selection, and wrap long lines at narrow widths. Keep fullscreen image navigation, selection state, and cancel/status controls needed while work is pending or fails.
- Compare candidate prompts by exact string equality within the open view. Use the frozen request's prompt when present and the saved candidate prompt for older records. If existing or interrupted/manual work has different prompts, show each distinct recorded text once in the same section with its slot numbers. If only some occupied slots have a recorded prompt, identify those without one. A board with no recorded prompt shows a short availability message. Use slot order for stable grouping and exclude any candidate outside the current slots.
- All four Drafts in each view of a fresh **Try it on** share the exact same submitted prompt within that view. Views can differ according to their orientation, recipe, and applicable template sections. A saved edit that applies to the view and mode appears in the next launch's prompt. Eligible **Resume** continues with the saved attempt and already prepared candidates retain their submitted text.

## Impact and invariants

- The view controller and its stylesheet own the display. Build the section from existing fit detail and assign template text through `textContent`. The scoped route, selection and cancel requests, and shared Candidate Board adapters keep their existing contracts.
- Prompt compilation remains with the existing fit adapter and Dressing compiler. If verification finds a freshness failure, locate the first wrong handoff from private save through attempt snapshot, overlay, frozen request, and queue payload. Fix the owning behavior and repeat the boundary check. The existing #225 implementation is the baseline for this decision.
- Preserve fit and universe identity, selected FRONT reference order, attempt ownership, and recorded prompt history. Opening a board is a read. Historical prompt differences affect only the displayed evidence and create no render, review, or selection gate. See [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md) and [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
- [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md#fitting-room) owns the view layout. [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225) owns run semantics. Update the UI guide with the display change. Update run documentation and the code map if verification leads to a behavior or ownership change.

## Luna sized work packets

### WP1 - Verify fresh Try it on prompts through submission

- **Dependencies** - None. **Status** - Pending.
- **Files and interfaces** - `fitting_room_router.py` routes for `try-on`, `stop`, and `resume`; `FittingRoomService.start_run`, `_stage`, and `source_for_run`; `CharacterAssetContainerService.prepare_candidates` and the image queue submission boundary.
- **Work** - Use a disposable universe with valid target-view references, temporary private queue storage, and prepared image and Luna responses. Start a fit, capture its first submitted prompts, stop and wait for it to settle, save a distinct in-scope edit through the private template editor, then launch again with all eight views selected. Exercise FRONT plus non-FRONT Doll-dressing and Rotate recipes. Check layered Outerwear with a focused compilation/preparation control and an eligible interrupted Resume on its original snapshot. If the reported stale text reproduces, correct the verified cause before moving to final validation.
- **Acceptance** - The new attempt has a new ID and the saved private template's hash. The applicable new wording reaches the request and bundled prompt bytes in every relevant view. In each view, compare all four queued prompt byte strings for equality and compare them to their saved candidate text. Check ordered references for representative non-FRONT views and preserve their selected FRONT binding. Resume retains its attempt snapshot after a newer save. Check that the production template and another fit retain their own bytes.
- **Validation** - Run a disposable API/service harness through the real Dressing compiler, production serialization, and isolated queue publication. Complete with fixture responses to avoid live rendering. Record which views and modes were observed and any fix required.

### WP2 - Display one prompt section below the Fit view images

- **Dependencies** - Uses the captured prompt contract from WP1. The UI can be built against representative fit-detail records while the isolated check is prepared. **Status** - Pending.
- **Files and interfaces** - `zet/web/static/fitting_room.js`, `zet/web/static/zet.css`, and the Fitting Room section in `Docs/COMPONENTS/DASHBOARD_UI.md`.
- **Work** - Remove per-card prompt disclosures and append the shared prompt section after the image grid. Group by the full recorded text from occupied slots. Reuse the dashboard's readable preformatted text treatment and scope layout styles to the Fit view. Keep the existing handlers for gallery, select, and cancel.
- **Acceptance** - Four matching candidates produce one visible prompt below the grid. Distinct prompts are attributed to the correct slot numbers, including legacy candidates without request fields. Missing and empty records show accurate feedback. Switching views or selecting a different image never displays a prompt from another view. Verify desktop and narrow layouts with a long line and literal markup in the recorded prompt.
- **Validation** - Run a disposable Chromium check against Fit view data, including selecting a completed image, opening the existing fullscreen gallery, and handling an active or failed slot. Run `node --check zet/web/static/fitting_room.js`.

## Final validation and handoff

Run `npm.cmd run test:e2e -- --grep "character-to-costume"` for the approved S2 workflow through shared Assembly and Dressing preparation and selection. Use the disposable Fit checks above to cover the newer private workflow. If WP1 changes shared render behavior, run `npm.cmd run test:e2e` as well. Keep `ZET_WORKER_MODE=1` and all fixture activity isolated. Review the diff and run `git diff --check`. Record actual results before archiving the plan. Permanent test additions and live Test acceptance require separate authorization.

## Progress and decisions

- Traced Fit detail, launch, stop, resume, canonical template overlay, candidate preparation, and queue serialization on `495ef286`. Confirmed the #225 private-source fix is in this baseline.
- Proposed comparing prompt equality per view and retaining accurate slot attribution for older or mixed records. The implementation will first verify the reported restart with a disposable fixture.

## Final results

Implementation and runtime validation are pending approval.
