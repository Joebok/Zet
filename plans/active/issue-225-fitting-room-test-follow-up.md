# Fitting Room Test follow-up

Status: active, awaiting review. Related [Zet issue #225](https://github.com/Joebok/Zet/issues/225) and [draft PR #226](https://github.com/Joebok/Zet/pull/226).

Make controls easy to find on the Fitting Room and its fit boards. Restore the Try it on sequence so completed Drafts reach Luna review and the selected FRONT drives the remaining views.

## In scope

- Left-align and wrap the workspace controls, the actions within each named fit, and the controls on private candidate board pages. Remove the duplicate Character Overview link from the workspace. Keep the contextual Return to Fitting Room link on private boards, and show create and compare controls only where they apply.
- Arrange Try it on as two columns by four rows in the desktop dialog, with one column when the available width is too narrow. Give each tile a checkbox and view name on the first line, its mode selector below, and its existing image preview where present. Keep the aspect ratio and action row visible. Provide vertical scrolling if needed, with no horizontal scrolling or overlapping controls.
- Keep the existing Draft generation and Luna review services. Repair their handoff within the Fitting Room runner. Preserve the original recipe defaults, selectable view modes, FRONT rule, and selected image previews.

## Current behavior

- The supplied screenshots show the overlapping checkbox, label, and select, plus the `FAILED` badge and `FRONT: 'boards'` error. The shared title and action classes distribute or right-align controls. The dialog uses an auto-fit grid with 140 px minimum cells and places three elements into a two-column label grid, so selectors overflow adjacent tiles.
- A read-only request to Test on `f51457640365df6c6509655f880c8088a20acb89` confirmed that Qwen / Adult / Spacesuit / First in ZetTester has `reset_done = true`, four completed FRONT candidates, no Luna result or selected winner, and zero completed views on the failed attempt. No job was submitted for diagnosis.
- [`FittingRoomService._stage`](../../zet/services/fitting_room_service.py) queues four Drafts, then reads `boards` from `refresh_view()`. [`CharacterAssetContainerService.refresh_view`](../../zet/services/character_asset_container_service.py) reconciles the board and returns `progress()`, which contains view `slots` and no `boards`. The resulting `KeyError` ends the run before Luna. The separate background collector still harvests all four Drafts.

## Proposed design

The runner uses the returned slot states to wait for the current view to settle. It reads full board detail only at the existing review and selection boundaries. The sequence is four owned Drafts, terminal slot states, one Luna review, winner selection, then the next view. A real failure displays its view and stage. FRONT gates the other views, and a partial run uses the selected FRONT it already has.

Use Fitting Room-specific layout classes around the existing shared controls. Keep each fit's title, status, and compare choice together, with actions on a wrapping row below. Keep view card navigation and fullscreen viewing as they are. Use the same local action alignment inside the related dialogs and private candidate pages.

## Implementation packets

### WP1 - Restore the Draft-to-Luna handoff

- Dependencies: none.
- Files and interfaces: `zet/services/fitting_room_service.py`, with the existing `refresh_view()`, Luna review, and selection contracts in `zet/services/character_asset_container_service.py`.
- Use compact progress to distinguish active slots, completed Drafts, and a genuine all-failed view. Recheck attempt ownership at stage transitions and retain existing stop and harvest fencing. Log unexpected exceptions with their view and stage so the UI can surface useful context. Keep the shared refresh response stable for manual board callers.
- Acceptance: four completed FRONT candidates cause one review and a selected winner before any dependent view dispatches. One failed Draft does not block Luna when another succeeds. An all-failed FRONT, failed review, or interrupted attempt does not start dependent work. A partial run leaves unrequested boards and the kept FRONT alone.
- Validation: disposable fixture run through the actual service with fixture render and Luna answers. Exercise the refresh response, rank and select, and next dispatch with the selected FRONT in its input bindings. Check one failure case and that restart or stop does not duplicate dispatch. Run `git diff --check`.

### WP2 - Align controls and lay out the eight views

- Dependencies: none. Can be reviewed separately from WP1.
- Files: `zet/web/templates/index.html`, `zet/web/static/fitting_room.js`, and `zet/web/static/zet.css`.
- Move the workspace actions and named fit actions to local left-aligned rows. Hide the entire workspace-only control group when opening a private board. Keep the back link on that board and align it and its card actions to the left. Scope styles so Character Overview and other shared page and dialog layouts keep their alignment.
- Build semantic view tiles with independent labels and full-width mode selects. Preserve view order, start with all eight checked, and require all eight when FRONT is checked. Keep non-FRONT choices and retained-image previews usable when FRONT is unchecked. At desktop width the tiles read across as FRONT and Front Left 3/4, Front Right 3/4 and Left Profile, Right Profile and Back Left 3/4, then Back Right 3/4 and Back. Stack tiles in reading order on narrow screens.
- Acceptance: workspace, fit, and board controls start at the left edge of their groups. The duplicate Character Overview link is gone and the board return link works. At the reported dialog width and a narrow viewport, no controls overlap, labels stay readable, keyboard access follows reading order, and the dialog actions remain reachable.
- Validation: `node --check zet/web/static/fitting_room.js` plus a disposable Playwright check at desktop and narrow widths. Verify all/subset selection, an alternate view mode, the candidate board and return link, and left-aligned toolbars with multiple fits.

### WP3 - Verify a complete run and close the Test follow-up

- Dependencies: WP1, WP2, and the decision below on First's existing Drafts.
- Files and interfaces: disposable fixture and Test run, [Testing](../../Docs/Testing.md), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), and the plan archive. Update the code map only if an entry point or owner changes.
- Run `npm.cmd run test:e2e` and the disposable regression. Use a fresh named Test fit for a full run if starting clean. Verify Rendering FRONT, Reviewing FRONT, a selected winner, the next dependent view, and the terminal result across all eight views. Also check that a subset can rerun while retaining FRONT. Record the exact candidate revision, layout checks, and observed queue and review outcomes. Use Zet's deployment wrapper once a revised Test deployment is authorized.
- If First must continue from its completed Drafts, add a separately reviewed recovery step before live acceptance. Confirm that the failed attempt's snapshot, scope, and original candidate ownership still match, reuse the existing FRONT candidates at the review boundary, and verify no duplicate FRONT dispatch. Keep automatic retries of unrelated failed runs out of this follow-up.

## Open question

Should implementation continue the failed First attempt from its four existing FRONT Drafts, or use a new named fit to prove the corrected flow and leave First available for inspection? Starting a new fit keeps this fix focused. Continuing First adds recovery work with checks to avoid ranking or dispatching against the wrong attempt.
