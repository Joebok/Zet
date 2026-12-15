# Clarify Fit Promotion

**Status** Complete

**Issue** [Zet #240, Unclear Fit Promotion Confirmation](https://github.com/Joebok/Zet/issues/240)

## Goal

Make it clear what promoting a fit will copy, which Original images it will clear, and what the operator must approve. Keep the dialog compact and give the operator a visible next action when promotion is blocked. Use the [reported outerwear example and its three locked images](https://github.com/user-attachments/assets/f9866eef-0a5a-4019-b084-9c88bdd90fbb) as the visual acceptance case.

## Current behavior

- The browser concatenates the destination, shared outerwear notice, and seven Dressing settings into one paragraph. Effect cards show the view and raw candidate ID. Each card loads Original's current selection for that view even though the effect identifies a specific candidate.
- Promoting with unchecked effects writes the message to the Fitting Room page behind the modal. The server and browser require approval for all selected and locked images whenever clear is enabled, even for locks the operation will preserve.
- The service fingerprints the fit source, target master, Original container revision, recipe and protected effects. Promotion writes the master and recipe, then uses the existing Unlock and cleanup paths if requested. During clear it rechecks the revision before unlocking, then reads the board again after unlocking. The fresh read can include edits made after the revision check.
- The approved E2E suite covers Costume Dressing publication and Candidate Board cleanup safety. Fit promotion has only historical disposable coverage for copy-only and pending feedback. The protected clear and recovery paths need targeted checks. [Browser controller](../../zet/web/static/fitting_room.js) · [Promotion router](../../zet/web/fitting_room_router.py) · [Fitting Room service](../../zet/services/fitting_room_service.py) · [Testing](../../Docs/Testing.md)

## Desired behavior

- Lead with the destination file in normal-size text. Give each effective Dressing setting its own smaller, readable line in canonical view order, with the mode and reference where applicable. Keep the shared outerwear notice visible. Make clear that the master is shared and that settings and optional clearing apply only to this Original combination.
- Keep **Clear original workspace** and **Preserve locked images** on by default. With clear off, show that the template and settings will be copied and image cards are unnecessary. With clear on and preservation on, explain that locked images stay and affected unlocked selections require approval. With preservation off, explain that affected locks will be removed from Original and their Inventory entries archived where bound.
- Show the exact image on each approval card. Use a checkbox and a lock glyph where applicable. Omit visible view labels and raw IDs from the cards. Give each checkbox an accessible name with the action, view, slot and lock status as applicable. Above the cards, instruct the operator to check each image they approve removing. Summarize any additional occupied slots that clear will remove and any active renders it will cancel using the service's existing rules.
- In the reported case, unchecking preservation reveals three unchecked approval cards. Clicking **Promote** with one or more unchecked leaves the dialog open, explains what is missing beside the button, and sends no write request. Approving all three permits the existing promotion and clear. Toggling options or refreshing a changed preview requires fresh approval of the resulting effects.
- Keep progress and failures beside the modal action row. Refresh a stale preview. After an unconfirmed response, refresh the fit and check its recorded promotion outcome before offering another submission. Explain a reported partial completion and which step failed. Keep the file path readable, the cards wrapped and the action row reachable at the report's width and at 390 px, without horizontal scrolling.

## Design and impact

The Fitting Room service will own a single option-aware clear projection used by preview, commit validation and the removal step. It will identify occupied slots to clear, protected images that need approval, and the counts needed for the explanation. Treat a locked selection as one protected effect and require the complete applicable set. Bind the options and scope to the current token together with the existing source, recipe, master and board evidence. While clearing, hold the existing reentrant Original-container lock from the revision and effect recheck through unlock and slot cleanup. Follow the existing Candidate Board lock order and Inventory unbind path. Keep the template and recipe write sequence and existing partial-completion records.

The existing GET preview will accept clear and preserve options with both defaulting to true. The existing POST will use those same options and its checked effect IDs. With clear off, normalize preservation as irrelevant and require an empty approval set. This changes preview and approval semantics in the first-party dialog. Existing open reviews may need to refresh. Reuse the scoped Character Asset Container candidate image route with its card preview size. The existing view-only Original image route also serves comparison and keeps its current contract. The plan requires no saved data migration.

The dialog will use the server's effect projection, the existing Dressing mode labels, shared lock glyph and action feedback styles. A failed protected thumbnail must remain unapprovable and show a recovery action. Keep acknowledgements tied to the displayed preview and fit scope. [UI style guide](../../Docs/UI_STYLE_GUIDE.md) · [Invariants](../../Docs/INVARIANTS.md) · [Fitting Room decision](../../Docs/DECISIONS/0089-fitting-room-test-fits.md)

## Implementation packets

### WP1 - Make the preview match the clear

- **Status** Complete.
- **Files** [Fitting Room service](../../zet/services/fitting_room_service.py) and [router](../../zet/web/fitting_room_router.py). Reuse [Character Asset Container](../../zet/services/character_asset_container_service.py) revision, candidate lookup and Unlock behavior.
- **Work** Derive the removal set and protected effects from one Original snapshot and the requested options. Validate that each affected protected image is available. Skip protected image lookups for retained candidates. Expose effect view, candidate and slot identity, flags and clear counts. Recompute on submit and reject stale tokens, changed scope and wrong or missing effect IDs before the first write. Before destructive work, recheck the projected removals and expected revision after the recipe save under the board lock. Clear only that set using the existing unbind and attempt fencing. Give the browser a distinguishable stale response and preserve actionable partial-failure details.
- **Acceptance and validation** Use a disposable isolated API/service check for copy-only, preserve locks, and remove locks. Cover three locks, a selected unlocked candidate, ordinary candidates, no protected effects and a missing protected image. Check stale options and revisions, missing or extra approvals, exact candidate thumbnail identity, catalog archive when a lock is cleared, and no unapproved clear after a concurrent board update. Verify invalid requests leave the master, board and catalog untouched. Run Python syntax and diff checks.

### WP2 - Make the confirmation and feedback readable

- **Status** Complete.
- **Files** [Fitting Room controller](../../zet/web/static/fitting_room.js), [dialog markup](../../zet/web/templates/index.html) and [dashboard styles](../../zet/web/static/zet.css).
- **Work** Render the destination, compact settings list, option-dependent removal summary and wrapped image cards. Use the exact scoped card preview per effect. On option changes, discard old approvals and load a fresh preview. Ignore callbacks from older options, a closed dialog or a changed fit scope. Keep a stable action and status region for loading, missing approvals, failed thumbnails, and commit results. Prevent duplicate submissions during commit. Give stale reviews a preview refresh action. When the response is lost, reload the fit and reconcile its recorded status against the submitted preview before offering another submit. Keep a reported partial result visible and distinguish it from a completed promotion. Use accessible checkbox names, focus the first missing approval after an invalid submit, and restore focus after cancellation. Update changed static asset version references using the dashboard's existing convention.
- **Acceptance and validation** Run `node --check zet/web/static/fitting_room.js` and a disposable Playwright check through **Fitting Room > Promote template**. Recreate the issue's three locked cards. Verify option changes, visible feedback and zero POSTs for incomplete approval, one POST after all approvals, pending and stale responses, failed thumbnail recovery, and focus by keyboard. Inspect the modal at 788 × 526 and 390 px with a long path and all Dressing rows.

### WP3 - Validate the workflow and record the result

- **Status** Complete.
- **Files** [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md#fitting-room), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225), and this plan. Update the [code map](../../Docs/CODE_MAP.md#current-maintenance-routes) if ownership or significant entry points move.
- **Work** Document the option and approval behavior. Run the approved isolated `npm.cmd run test:e2e` baseline and `git diff --check`. The existing character-to-costume scenario checks publication. The Candidate Board safety scenario checks stale and incomplete approval rejection in a neighboring workflow. Record the disposable Fit checks separately because they cover the new dialog and its real commit path. Keep fixtures isolated and use the approved suite without adding permanent scenarios.
- **Acceptance and validation** On disposable data, compare the master bytes, Original recipe, board slots and Inventory bindings before and after the representative clear. Confirm the private fit survives and a sibling combination's boards are untouched by shared master promotion. Capture the desktop and narrow dialog and record exact observed results before archiving the plan.

## Progress and decisions

Reviewed the issue screenshot and traced the browser, preview, clear, and Inventory paths on `f88d4e60`. The issue's hidden warning and approval mismatch are confirmed in source. Implemented the option-aware preview, protected clear locking, and compact dialog. Dressing settings expand on request. The existing Inventory Unlock path handles removed locks.

## Final results

- Approved fast E2E baseline passed 20 of 20. JavaScript syntax, Python parsing and diff whitespace checks passed.
- Disposable isolated API and browser checks passed copy-only, preserved-lock preview, stale option rejection, missing approval rejection, and three-lock promotion. The browser sent zero writes for incomplete approval and one for the completed promotion. The catalog contained three archived lock entries and the private fit remained.
- Desktop 788 by 526 and narrow 390 px dialogs were inspected. Narrow dialog scroll width matched its client width. No permanent scenarios or live render jobs were added.
- Concurrent edits, missing-image recovery and lost-response recovery were reviewed in source. Their failure paths were not separately exercised in the disposable browser run.
