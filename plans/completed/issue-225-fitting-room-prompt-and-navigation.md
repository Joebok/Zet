# Fitting Room prompt and navigation fixes

**Status** - Implementation and isolated validation complete. Live Test acceptance remains deferred.

**Issue** - [Zet #225](https://github.com/Joebok/Zet/issues/225) and [draft PR #226](https://github.com/Joebok/Zet/pull/226). The [earlier Test follow-up](../active/issue-225-fitting-room-test-follow-up.md) retains its layout and runner history. Live acceptance is deferred at Joe's request.

## Goal

A new Try it on run uses the latest saved template for that fit. Returning from the editor or opening a recent render takes Joe to the relevant private workspace or board. Costume Dressing exposes the Fitting Room alongside template editing in the container and its view boards. The button style and editor label identify fit context at a glance.

## Verified behavior

- On Test revision `03f54560`, First's private template and the run snapshot both contained electric blue and had identical hashes. A new FRONT request contained the live master's dark fuschia and recorded the live Costume_Spacesuit.md hash. The Electric Blue attempt is interrupted and has zero active render slots.
- `CharacterAssetContainerService.compile_prompt` applies the private snapshot to the path returned by `governing_template()`. That path is Character.md. The Dressing compiler loads clothing from the Costume or Outerwear path. `FittingRoomTemplateService._sources` already resolves the editable costume or outerwear source for improvement previews and directs saves to the private copy. Candidate provenance currently hashes the physical canonical file even when an overlay supplies the text.
- The seven accepted suggestions saved privately. Two repeated plum references were absent from the suggestions and corrected in First's private editor before launch. This plan addresses compiling the exact saved text.
- The old `FRONT: 'boards'` error disappeared after a successful run. `start_run` retains the previous top-level error until the new attempt finishes, so an old error can appear beside a Running badge.
- Try it on creates a new attempt and clears the selected views. It selects all eight by default. The existing startup recovery only continues attempts still marked Running. An Interrupted fit has no manual continuation action.
- The character container harvest path always records a production board route. Recent Renders uses that route directly. The Template Editor constructs Costume Dressing navigation from the file path, while the private editor launch only supplies a path and label. Costume Dressing shares `renderAuthoring()` across its overview and view boards.

## Shared design

- **Template ownership.** Reuse one fit-owned mapping from private text to the canonical editable source for both render compilation and improvement previews. A base fit overlays the canonical costume. A layered fit overlays the canonical outerwear and uses the existing base reference. Keep the shared context-local overlay and Dressing compiler. Preserve canonical source identity for compiler rules and record the effective source hash for newly prepared requests.
- **Attempt lifetime.** Each new Try it on captures the latest saved private template bytes and revision together. All regenerated views in the attempt use that snapshot, including recovery after an app restart. Missing or mismatched snapshots fail clearly before new dispatch. Retrying an existing submitted candidate uses its frozen request. Partial reruns keep the selected FRONT and other unrequested views. Resume continues an eligible Interrupted attempt with the same snapshot and recipe. Keep existing queue ownership and scope checks.
- **Navigation.** Use an encoded destination with universe, character, phase, costume and outerwear. `page=fitting-room&fit_id=…` opens the room and focuses the named fit card. `page=fitting-room-board&fit_id=…&view=…` opens an exact view board. Pass explicit return context into the editor and route through the existing unsaved changes guard.
- **Visual identity.** Add a semantic Fitting Room class and CSS tokens for accent, hover and tint. Use the fit name and private template type as text so the distinction also works without color. Keep the shared keyboard focus treatment and normal action hierarchy.

## Approved palette

Use **Slate Blue** for the Fitting Room. Keep focus indication from the shared dashboard styles.

| Control | Text and border | Background | Hover |
| --- | --- | --- | --- |
| Fitting Room navigation | Dark slate blue `#34516F` | Light slate blue `#E6EEF8` | Deep slate blue `#273F58` text and border |
| Try it on and Run Try it on | White `#FFFFFF` text, slate blue `#34516F` border | Dark slate blue `#34516F` | Deep slate blue `#273F58` fill and border |
| Private template context label | Dark slate blue `#34516F` text | Light slate blue `#E6EEF8` | Static label |

Default text contrast is 7.0:1 for dark slate on the tint and 8.2:1 for white on dark slate.

## Luna sized work packets

### WP1 - Compile from the correct private source

- **Dependencies** - None. **Status** - Implemented.
- **Files and interfaces** - `zet/services/fitting_room_service.py`, `character_asset_container_service.py`, `character_container_prompt_service.py` and the existing `template_source_service.py` overlay and hash contract.
- **Work** - Replace the Character.md overlay target with the editable costume or outerwear identity used by private proposal previews. Bind the attempt snapshot explicitly to candidate preparation. Use its effective hash in new provenance. Clear the previous displayed error when a new attempt is recorded. Validate the snapshot before dispatch or recovery.
- **Acceptance** - Make a private manual edit and inspect the exact prepared prompt. Accept a second edit through the private proposal path and start a new attempt on the same fit. Confirm the new prompt and source hash reflect that save. Edit again during an attempt and simulate recovery to verify it keeps its original snapshot. Layered Dressing uses the private outerwear and its ordinary base reference. Master bytes, ordinary Dressing, sibling fits and retained views stay independent. A missing or invalid snapshot fails before submission.
- **Validation** - Disposable check through the real compiler and candidate preparation with temporary library data and fake dispatch. Check prompts, provenance and ordered references.

### WP2 - Route Recent Renders to fit boards

- **Dependencies** - Shared route contract above. **Status** - Implemented.
- **Files and interfaces** - `character_asset_container_service.py` post-harvest route, `recent_render_service.py` saved snapshot compatibility, `fitting_room_service.py` fit identity checks, and `zet.js` Recent Renders link.
- **Work** - Record the exact fit ID and view with each fit harvest. Keep grouping by board ID. For retained legacy entries, derive the route from the saved thumbnail owner only when it resolves under the correct universe and costume scope and matches the stored board identity. Put this compatibility in snapshot generation so initial and pushed results agree. Show board unavailable for identifiable private entries whose boards are gone.
- **Acceptance** - New and recognizable legacy entries open the correct private board, including layered fits. Two fits with the same view stay separate. Deleted fits have no misleading link. A production entry still opens its original board.
- **Validation** - Disposable store and browser checks with new and retained rows and an ordinary Dressing control.

### WP3 - Add Fitting Room entry and editor return

- **Dependencies** - Shared route contract above. **Status** - Implemented.
- **Files and interfaces** - `zet/web/templates/index.html`, `zet/web/static/character_asset_container.js`, `fitting_room.js` and `zet.js` Source Editor and route handling.
- **Work** - Add the Fitting Room shortcut in the Costume Dressing container and in Container settings beside Edit governing Costume template or Edit Outerwear template on the view board. Generate links from the loaded scope. Pass explicit fit context when launching the editor. Show Return to Fitting Room and a private template label with the fit name. Focus that fit card on arrival. If the fit is gone, show an unavailable notice in the room.
- **Acceptance** - Base-only and layered containers and boards open their respective Fitting Rooms. After saving or reloading First's private template, Return to Fitting Room lands on First in the right room and respects unsaved changes. Opening a governing master afterward restores ordinary editor navigation.
- **Validation** - Disposable Playwright checks at desktop and narrow widths, including direct and stale-fit links. Run `node --check` on changed controllers.

### WP4 - Apply the Slate Blue Fitting Room palette

- **Dependencies** - WP2 and WP3. **Status** - Implemented with Slate Blue.
- **Files and interfaces** - `zet.css`, the navigation and editor components above, and `Docs/UI_STYLE_GUIDE.md`.
- **Work** - Apply tinted navigation styling to the entry and return links and fit-owned Open board. Give Try it on and its dialog confirmation the solid Slate Blue primary style. Use the tint for the private editor context and reuse the accent for the existing fit card border. Document both button treatments.
- **Acceptance** - Fitting Room destinations have dark slate text and borders on a light background. Try it on and its confirmation have white text on a solid dark slate background. Hover and keyboard focus stay distinct, text stays readable, and controls wrap at narrow widths. Governing masters show ordinary editor styling.
- **Validation** - Check contrast and keyboard focus. Inspect navigation and editor surfaces in the disposable browser check.

### WP5 - Resume an interrupted attempt

- **Dependencies** - WP1. **Status** - Implemented.
- **Files and interfaces** - `fitting_room_service.py` runner and attempt state, `fitting_room_router.py`, `fitting_room.js` fit actions, and the existing candidate retry and Luna review contracts.
- **Work** - Add Resume next to Try it on for interrupted attempts. Reuse the existing runner and saved recipe. Verify the snapshot, candidate provenance and settled cancellation before reactivating the same attempt. Keep completed views, winners, and valid completed Drafts in the unfinished view. Reconcile an interrupted view against the actual board and retry only unfinished work using existing ownership checks and frozen inputs. Protect against a double click or late cancellation and show why Resume is unavailable when the attempt cannot be continued safely. The UI explains that Resume uses the original snapshot, including when newer edits exist.
- **Acceptance** - Interrupt after FRONT selection and partway through the next view. Resume continues that view and keeps FRONT, the original recipe and completed work. Repeat before the initial clear, during Draft dispatch and during Luna review to check that clear, dispatch and completed reviews are applied once. Unsafe legacy attempts, including First's current Electric Blue attempt with master-derived prompts, require a new Try it on and show why. Repeated clicks and stale cancellation cannot start a second runner or cancel resumed work.
- **Validation** - Disposable runner scenario with fake Draft and Luna jobs plus a browser check for eligible and ineligible Interrupted states.

## Final validation and handoff

Run the approved `npm.cmd run test:e2e` and `git diff --check`. Existing Character source consumption and board safety scenarios cover shared references and candidate behavior. Use the disposable checks above for Fitting Room specifics, including a comparison fixture with the private selected image beside the live Original. Update the affected Local Characters and Dashboard UI docs, code map and Fitting Room ADR, then record the results. Live Try it on and Compare acceptance remain deferred until Joe resumes that test.

## Observed validation

- The approved fast E2E suite passed all 20 scenarios, including Character source consumption, board safety and template editing.
- The disposable service check used the real compiler, preparation and private editor and proposal save. It verified base and layered prompts, new-attempt freshness, fixed-attempt recovery, effective provenance, retained thumbnails, unchanged masters and sibling isolation.
- With fake Drafts and Luna replies, the runner stopped before clearing, resumed after partial Draft dispatch, and resumed an interrupted review. It finished all eight views with the original FRONT and without duplicating completed work.
- The disposable Chromium check verified the container and board entry, editor return and fit focus, Slate Blue styles, narrow dialog, a stale fit link, Recent Renders link, Compare and Resume eligibility. The browser fixture used simulated Recent Renders and selected-image data.
- JavaScript syntax, Python syntax and diff whitespace checks passed. First on Test remains interrupted. Live renders, live Compare and Test deployment are deferred.