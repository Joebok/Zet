# Fitting Room updates

**Status** Implementation complete, ready for review

**Issue** [Zet #263](https://github.com/Joebok/Zet/issues/263)

## Goal

Make it easy to rerun only the views a fit needs while keeping a usable FRONT. Show when each fit template was promoted and whether it has been edited since.

## Current behavior

- [The Try it on dialog](../../zet/web/static/fitting_room.js) and the [Python recipe planner](../../zet/services/fitting_room_recipe_service.py) both expand selected views through their Dressing reference chain. That expansion can reselect FRONT. The dialog caption still says “FRONT requires all views.”
- [FittingRoomService](../../zet/services/fitting_room_service.py) resets and generates its planned views, captures a private template snapshot, and records the FRONT candidate ID when available. Resume and interrupted recipe edits also consult the saved attempt. [Candidate Board reference resolution](../../zet/services/character_asset_container_service.py) already resolves the selected image for a view that uses a dressed reference.
- Promotion writes a single current receipt in `fit.json`. It records when the template was saved, then saves the recipe and optionally clears Original. The badge reads the final receipt status, so it can stay visible after an edit. Direct Template Editor saves and accepted private Template Improvement changes both go through [SourceEditorService](../../zet/services/source_editor_service.py). A fit rename separately updates the template's `Test Fit` note.

## Proposed behavior

**Try it on.** Open with all views selected and **Select all** checked. Show a compact aspect-ratio control and the caption “All views require a selected FRONT”. Clearing **Select all** clears every optional view. When there is no usable selected FRONT, FRONT stays checked and a FRONT-only run is allowed. When a usable FRONT exists, clearing **Select all** can leave zero views and disables Run. Selecting every view manually checks **Select all**, and a partial selection shows its mixed state.

| Fit state | Action | Result |
| --- | --- | --- |
| FRONT has no usable selection | Clear **Select all**, then choose BACK | FRONT stays selected for regeneration and runs before BACK. |
| FRONT has a usable selection | Clear **Select all**, then choose BACK | The saved FRONT stays in place. BACK and any required non-FRONT prerequisites run. |
| FRONT has a usable selection | Select FRONT and BACK | Both are queued for regeneration in dependency order, subject to lock and replacement approvals. |

A fit's selected FRONT must belong to its FRONT board and have an available image. When reused, it never appears in the run's replacement approval, clear, render, or review list. A mode with no dressed reference still requires a FRONT winner for the run and retains its current input recipe. Other reference choices and dependency ordering retain their current meaning.

**View cards.** Put the checkbox and view name above a row with the thumbnail on the left and the Dressing mode and reference view stacked on the right. FRONT uses the same card structure without Dressing controls. Keep the dialog usable at desktop and narrow widths, including cards with no selected image.

**Promotion history.** Under all fit cards, show one collapsed **Promotion history** section for the room. List each recorded promotion, newest first, with the fit name and “Promoted mm/dd/yy hh:mm” in dashboard local time. Show “fit template outdated” for a row when that fit has had a later saved template edit. A later promotion adds a fresh row. The persistent “Template promoted” badge is shown only when a recorded promotion is current and complete. Partial promotion warnings stay visible.

History starts with the first new promotion and is gathered across the fits in the current room. Old promotion receipts remain readable for recovery but contribute no history rows. Each row stores the fit name at promotion. Under the proposed retention rule, deleting a fit also removes its promotion history from the room.

## Impact and constraints

- The existing room scope is the universe, character, phase, costume, and optional outerwear. Shared Outerwear destinations keep their existing publication behavior. History stays in the originating room.
- Keep the existing revision checks, selected-image approvals, locked-image protection, frozen template snapshot and input order, cancellation ownership, and explicit Test deployment boundary. Use the same run endpoints. An omitted FRONT means reuse in a new run. Older saved attempts retain their persisted view lists.
- Use `fit.json` as the durable owner of forward-only promotion entries. Append an entry in the same atomic fit-record write that records `TEMPLATE_SAVED`, using a distinct promotion attempt identity. Both recipe and clear steps may fail after the template has been saved. Keep their existing status and report it separately from history. An interruption before a receipt can confirm the write keeps the existing unconfirmed outcome.
- Use the private template file's modification timestamp as its latest content write time. Capture it with the copied bytes under the existing publication fence. The existing editor only replaces the file on a real byte change. Preserve its timestamp across the display-note-only rename with the atomic replacement path, so both editing entry points are covered without a second timestamp write. Compare each history entry against that timestamp during an existing detail or overview read. Missing templates produce an unknown freshness result instead of a false outdated mark.
- Update [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md) and [Data Model](../../Docs/DATA_MODEL.md) where they own these contracts. Update the [code map](../../Docs/CODE_MAP.md) if the entry points or responsibilities change and record verification in [Testing](../../Docs/Testing.md). Check [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md) for wording that the new behavior supersedes.

## Implementation packets

### WP1 - Plan and run with a saved FRONT

- **Dependencies** None. Define the contract used by WP2.
- **Files and interfaces** `zet/services/fitting_room_recipe_service.py`, `zet/services/fitting_room_service.py`, and the existing fit detail/Try it on contract in `zet/web/fitting_room_router.py`.
- **Work** Add an explicit planner input for a reusable FRONT. If the request includes FRONT, order it first. If the request omits FRONT, require an available selected FRONT and treat it as an already-satisfied prerequisite, including for indirect chains. Keep non-FRONT dependency expansion and cycle rejection. Expose FRONT availability in fit detail using the same eligibility check and the existing candidate ownership/path checks. Recheck under the existing container revision and attempt fences before a reset or new dependent preparation. Use the existing saved candidate ID to verify reuse across manual Resume, automatic recovery, and interrupted recipe changes. Replan interrupted recipes without adding FRONT or newly clearing unapproved views. Preserve already prepared candidates and retry inputs.
- **Acceptance** A run with a reusable locked FRONT can regenerate BACK without affecting FRONT. A direct request missing a usable FRONT is rejected before any reset. A replaced or unavailable saved FRONT blocks new dependent work without silently switching sources. Locked regenerated views, stale revisions, and unapproved replacement effects still block the run.
- **Validation** Disposable service/API checks on isolated fit boards with stubbed dispatch for saved/missing FRONT, transitive prerequisites, no-reference mode, scope/slot checks, cycle rejection, approvals, and Resume/recovery. Confirm one completed FRONT keeps its selection, prompt, image and lock.
- **Status** Complete.

### WP2 - Update the Try it on dialog

- **Dependencies** WP1 for FRONT eligibility and the regeneration contract.
- **Files and interfaces** `zet/web/static/fitting_room.js`, `zet/web/templates/index.html`, and `zet/web/static/zet.css`.
- **Work** Use the server's availability field to choose whether FRONT can be unchecked. Make Select all and the per-view controls update one selection flow. Retain the existing dependency behavior for other views, and show approval effects only for planned replacements. Put planning feedback inside the dialog. Use labeled controls with a compact aspect control and a two-part card body. Keep the existing desktop grid and narrow single-column layout. Update existing static asset versions where needed.
- **Acceptance** Each open starts with all views checked. Bulk and individual changes follow the table. Reusing FRONT leaves the dependent selections checked. The keyboard, thumbnails, labels and mode selectors remain usable with no horizontal overflow.
- **Validation** `node --check zet/web/static/fitting_room.js` and a disposable Chromium check at desktop and 390 px. Intercept or stub Try it on and inspect the request and approvals without invoking a provider.
- **Status** Complete.

### WP3 - Persist and display promotion history

- **Dependencies** None on WP1 behavior. Apply after WP2 when touching shared browser files.
- **Files and interfaces** `zet/services/fitting_room_service.py`, the atomic file helper if needed for timestamp preservation, existing room list/detail responses, and the Fitting Room JS, template and CSS.
- **Work** Capture a confirmed template copy and its source timestamp under the publication fence. Serialize the receipt updates with concurrent attempt writes using the room record lock and avoid saving a stale fit snapshot across promotion phases. Save history with the template receipt and leave the original options, recipe and clear checks intact. Preserve the private source timestamp for note-only renames under the same fence used for template edits. Aggregate room history from fit records, reading private template metadata once per fit with history on the relevant existing refresh. Render the collapsed section without separate polling and preserve its open state during same-room refreshes. Clear the success badge when the template changes and preserve partial-failure feedback.
- **Acceptance** Two fits contribute to one list. Editing either through the editor or accepted improvement updates only its own older rows and clears its badge. A no-op save and fit rename keep freshness. Re-promotion creates one current row. A recipe or clear failure after a confirmed copy retains one dated row and the warning. A failure before the template write adds no row. Legacy fits show no reconstructed entries. Reload, room changes, and concurrent run progress preserve the expected history.
- **Validation** Disposable service checks for first and repeated promotion, stale and partial outcomes, no-op save, rename, scope, record concurrency, and template edits. Use disposable browser checks for expansion, row wording/order, refresh, and the obsolete badge.
- **Status** Complete.

### WP4 - Validate and document

- **Dependencies** WP1-WP3.
- **Files and interfaces** The owning documents above and this active plan.
- **Work** Update the affected operator and storage descriptions. Record validations and gaps, review the final diff, and archive the plan after implementation and validation.
- **Acceptance** Documentation matches the actual run and history contracts. All approved checks pass or any remaining gap is explicitly recorded.
- **Validation** Run `npm.cmd run test:e2e` with `ZET_WORKER_MODE=1` and a verified `ZET_TEST_PYTHON`, Python syntax checks for changed modules, JS syntax, and `git diff --check`. The maintained suite covers adjacent Costume Dressing, template editing and board protection. The disposable checks above cover this Fitting Room behavior. Permanent test changes require approval. Use isolated fixtures and stubbed dispatch.
- **Status** Complete.

## Validation and results

The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios. Python compilation, JavaScript syntax, isolated planner cases, and `git diff --check` passed. Dedicated browser interaction, full promotion-service behavior, and live renders were not checked.

Selected FRONT dependencies now reuse an available selected fit image unless FRONT is explicitly selected for regeneration. The Try it on dialog includes Select all, compact aspect selection, and thumbnail-led view cards. Promotion receipts are retained per fit and shown in a room-wide list, with template freshness based on file modification time. Fit rename preserves source modification time. Updated fitting room, data, and testing documentation.
