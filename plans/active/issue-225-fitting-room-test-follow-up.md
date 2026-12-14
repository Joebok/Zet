# Fitting Room Test follow-up

Status: active. Qwen Assembly is complete. Joe deferred live acceptance while the [prompt and navigation fixes](../completed/issue-225-fitting-room-prompt-and-navigation.md) were implemented. Related [Zet issue #225](https://github.com/Joebok/Zet/issues/225) and [draft PR #226](https://github.com/Joebok/Zet/pull/226).

Make controls easy to find on the Fitting Room and its fit boards. Restore the Try it on sequence so completed Drafts reach Luna review and the selected FRONT drives the remaining views.

## In scope

- Left-align and wrap the workspace controls, the actions within each named fit, and the controls on private candidate board pages. Remove the duplicate Character Overview link from the workspace. Keep the contextual Return to Fitting Room link on private boards, and show create and compare controls only where they apply.
- Arrange Try it on as two columns by four rows in the desktop dialog, with one column when the available width is too narrow. Give each tile a checkbox and view name on the first line, its mode selector below, and its existing image preview where present. Keep the aspect ratio and action row visible. Provide vertical scrolling if needed, with no horizontal scrolling or overlapping controls.
- Keep the existing Draft generation and Luna review services. Repair their handoff within the Fitting Room runner. Preserve the original recipe defaults, selectable view modes, FRONT rule, and selected image previews.
- Use a fresh named fit for Test verification. Preserve First and its four FRONT Drafts for inspection.
- Run a full eight-view Test acceptance after Qwen has selected published Character Assembly images for all eight views. Test currently has them only for FRONT and the two front 3/4 views, so five other views correctly reject new Dressing requests for missing required references.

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
- Acceptance: four completed FRONT candidates cause one review and a selected winner before any dependent view dispatches. One failed Draft does not block Luna when another succeeds. An all-failed FRONT, failed review, or interrupted attempt does not start dependent work. A partial run leaves unrequested boards and the kept FRONT alone. Concurrent board changes during candidate preparation receive a bounded fresh-revision retry.
- Validation: disposable fixture run through the actual service with fixture render and Luna answers. Exercise the refresh response, rank and select, and next dispatch with the selected FRONT in its input bindings. Check one failure case and that restart or stop does not duplicate dispatch. Run `git diff --check`.
- Status: handoff fix implemented and verified on Test through four FRONT completions, Luna Review, winner selection, and next-view dispatch. A later Test race motivated the bounded retry below, which passed static and full E2E checks but has not yet been rerun against live renders.

### WP2 - Align controls and lay out the eight views

- Dependencies: none. Can be reviewed separately from WP1.
- Files: `zet/web/templates/index.html`, `zet/web/static/fitting_room.js`, and `zet/web/static/zet.css`.
- Move the workspace actions and named fit actions to local left-aligned rows. Hide the entire workspace-only control group when opening a private board. Keep the back link on that board and align it and its card actions to the left. Scope styles so Character Overview and other shared page and dialog layouts keep their alignment.
- Build semantic view tiles with independent labels and full-width mode selects. Preserve view order, start with all eight checked, and require all eight when FRONT is checked. Keep non-FRONT choices and retained-image previews usable when FRONT is unchecked. At desktop width the tiles read across as FRONT and Front Left 3/4, Front Right 3/4 and Left Profile, Right Profile and Back Left 3/4, then Back Right 3/4 and Back. Stack tiles in reading order on narrow screens.
- Acceptance: workspace, fit, and board controls start at the left edge of their groups. The duplicate Character Overview link is gone and the board return link works. At the reported dialog width and a narrow viewport, no controls overlap, labels stay readable, keyboard access follows reading order, and the dialog actions remain reachable.
- Validation: `node --check zet/web/static/fitting_room.js` plus a disposable Playwright check at desktop and narrow widths. Verify all/subset selection, an alternate view mode, the candidate board and return link, and left-aligned toolbars with multiple fits.
- Status: implemented. Desktop and narrow viewport measurements passed, and the duplicate link stays hidden on the workspace. All/subset behavior and private-board action alignment still need a focused repeat after deployment.

### WP3 - Verify a complete run and close the Test follow-up

- Dependencies: WP1 and WP2.
- Files and interfaces: disposable fixture and Test run, [Testing](../../Docs/Testing.md), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), and the plan archive. Update the code map only if an entry point or owner changes.
- Run `npm.cmd run test:e2e` and the disposable regression. After deploying the candidate to Test with authorization, create a fresh named fit in Qwen / Adult / Spacesuit in ZetTester. Verify Rendering FRONT, Reviewing FRONT, a selected winner, the next dependent view, and the terminal result across all eight views. Then use the new fit to check that a subset can rerun while retaining FRONT and the other unrequested views.
- Preserve First's failed attempt and four completed FRONT Drafts. Record the exact candidate revision, layout checks, and observed queue and review outcomes in the completed plan.
- Status: deferred by Joe. First completed all eight views after the Assembly images were ready. The subsequent Electric Blue attempt was interrupted after its prepared prompts exposed a private template binding defect.

## Progress and decisions

- The approved `npm.cmd run test:e2e` suite passed all 20 scenarios on the worktree and during the Test deployment. The installed Test revision is `03f545605e1341a2b1cd9c2be1e654877035c503`.
- The desktop dialog at 1100 px showed two tiles per row in view order across four rows. At 390 px the tiles stacked in one column, the dialog had no horizontal overflow, and vertical scrolling exposed every tile.
- Fresh Test fit `Follow-up 4cef765a` reached FRONT `Reviewing`, completed Luna Review, selected winner `5e845076ec2943a3bf8f1ad82d28c0ed`, and advanced to `Rendering FRONT_LEFT_3_4`. A race during its candidate preparation then failed that view. The later bounded retry is deployed but was not exercised by this run.
- The same run confirmed the other five views lack selected published Qwen Character Assembly images. Those are required production references for Costume Dressing. Preserve `First` and the failed follow-up fit. After Test restart, both had no active render candidates. No remaining jobs from the follow-up fit need cancellation.
- Final Test acceptance, including the Electric Blue and partial-run checks, is deferred at Joe's request. The linked follow-up passed isolated validation. Deploy an authorized candidate before resuming live acceptance.
