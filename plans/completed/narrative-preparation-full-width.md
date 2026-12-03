# Narrative Preparation layout

Make Narrative Scenes Preparation and its subpanels expand across the available workspace width above Render Controls. This should give preparation fields more room while keeping the board at its full width.

Status: complete. Joe accepted the plan and requested implementation on 2026-12-02.

## In scope

- Plan an inline, full-width expanded Preparation area above Render Controls in Narrative Scenes.
- Include the Shared scene direction and Target preparation subpanels.
- Keep the current nesting: both subpanels remain inside the outer Preparation disclosure.
- Preserve existing preparation actions and render behavior.
- Use normal page scrolling: expanded Preparation grows with its content and pushes Render Controls down. Collapsing it brings the controls back up.
- Apply the layout to Narrative backdrop, subscene, and final assembly target boards at desktop and smaller viewport sizes.

## Scope boundaries

- Keep the current page margins and maximum workspace width. Full width means the available Narrative content width.
- Preserve disclosure defaults and remembered per-target choices, independent subpanel toggles, preparation actions, unsaved input behavior, keyboard interaction, status visibility, and render/candidate behavior.
- Retain viewport dialogs for backdrop cropping and assembly placement. This change concerns the inline preparation panels.
- Preserve the layout of other workflows that use the shared production shell.

## Current behavior

- `zet/web/static/narrative.js`, in the target view, passes Shared scene direction and Target preparation into `mountProductionWorkspace`.
- `zet/web/static/production_workspace.js` owns the outer Preparation disclosure and session-scoped open state. Other image workflows use this shell too.
- `zet/web/static/zet.css` changes the shared shell to two columns when Preparation opens. Its preparation content has an internal scroll area capped at `min(68dvh, 760px)`, reduced to `36dvh` on narrow or short viewports.
- `zet/web/static/narrative.css` forces Target preparation content to one column inside this shell.
- `Docs/COMPONENTS/DASHBOARD_UI.md` owns the shell documentation. `Docs/COMPONENTS/NARRATIVE.md` owns Narrative preparation behavior.
- This section records the pre-change source inspection. The isolated running UI has since been validated as recorded below.

## Open questions

None remain for this layout change.

## Desired layout

Keep the current hierarchy and expand each disclosure in place above Render Controls. The expanded area uses the available Narrative workspace width, within the existing page margins.

```text
Preparation (full width)
  Shared scene direction (full available width)
  Target preparation (full available width)
Render Controls (full width)
Candidate images (full width)
```

## Agreed scrolling behavior

Let the expanded area grow with its content and use normal page scrolling. This gives each editor room but moves Render Controls further down the page while Preparation is open. Collapse the outer group to return to the compact layout. Preparation has no dedicated height cap or scrolling container.

## Technical approach and impact

Use scoped rules in [narrative.css](../../zet/web/static/narrative.css) beneath `#narrative-root` to keep the workspace layout in one column while Preparation is open. Override the shared preparation content height limit, overflow, and scroll containment for Narrative only, including the shared narrow/short viewport rules. Keep Target preparation cards in their existing single column so the sections use the available width.

This is a presentation change. Keep [production_workspace.js](../../zet/web/static/production_workspace.js), its session storage contract, [narrative.js](../../zet/web/static/narrative.js), services, routes, records, and saved images unchanged. The existing DOM order already places Preparation before results, so no node movement or board remount is needed.

Update only the Narrative stylesheet cache token in [index.html](../../zet/web/templates/index.html) if required by the existing static asset convention. This template already has unrelated working-tree edits; preserve them.

Documentation owners are [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md#expandable-production-workspace-shell-2026-11-24) and [Narrative](../../Docs/COMPONENTS/NARRATIVE.md#data-and-job-lifecycle). Update the Narrative full-screen editor paragraph's sidebar-preview wording to match its inline preview location. No responsibility moves, serialization changes, or new architecture decision are planned, so code-map and ADR updates are unnecessary.

## Implementation steps

### WP1 - Expand Narrative Preparation in the page

- Dependencies: whole-plan acceptance and an explicit request to implement.
- Files/interfaces: `zet/web/static/narrative.css`; the Narrative stylesheet query token in `zet/web/templates/index.html` if needed.
- Work: add localized layout and scrolling overrides. Keep existing disclosure elements, events, defaults, internal card order, and full-screen editing actions.
- Acceptance: opening Preparation never creates a sidebar or narrows the board. Shared scene direction and Target preparation expand within it across the available width. Long preparation content uses page scrolling. Closing Preparation restores its compact header above Render Controls.
- Validation: disposable isolated browser inspection at 1920x1080, 1133x610, and 390x844. Check backdrop, subscene, and assembly; both inner panels open together; an empty board and a completed-image board; long content; keyboard toggles; no horizontal overflow; and preserved typed input when toggling. Confirm one other shared-shell workflow retains its existing layout at a large viewport. Use existing fixture records and prepared responses only.
- Status: complete. Scoped CSS, the Narrative asset token, and disposable browser validation are complete.

### WP2 - Verify workflows and synchronize documentation

- Dependencies: WP1.
- Files/interfaces: `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/COMPONENTS/NARRATIVE.md`, and this plan. Existing tests are validation inputs, with no permanent additions planned.
- Work: document the Narrative layout and page scrolling, run focused approved scenarios, record observed results and remaining gaps, and review the final scoped diff.
- Acceptance: preparation saving/reloading and the existing Narrative interview, prompt, retry, render, and assembly journey pass. Documentation describes full-width preparation accurately. Unrelated changes remain intact.
- Validation: `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render"`; `git diff --check`; inspect the scoped CSS/template/documentation diff. Verify Python 3 before invoking the approved runner, using `ZET_TEST_PYTHON` if a verified fallback is needed.
- Status: complete. Owning documentation, focused workflow validation, and final diff review are complete.

## Validation coverage and limits

The focused command selects two existing scenarios in [fast.spec.mjs](../../tests/e2e/fast.spec.mjs): authoring save/reload and Narrative interview/prompt/render/retry/final assembly persistence. These protect the surrounding workflows but do not establish geometry or scrolling behavior; the disposable browser inspection supplies that evidence.

Use the isolated server and copied library described in [Testing](../../Docs/Testing.md#commands-and-prerequisites). Run these checks serially because the approved harness uses port 8765. No live Narrative check, AI_Proxy request, normal-library server, new dependency, or permanent scenario is needed.

During implementation, record observed commands and results separately from these planned checks. When implementation and validation are complete, record final results and move this plan to `plans/completed/`.

## Risks and tradeoffs

- Expanded long forms move Render Controls further down the document. Joe chose page scrolling; collapsing Preparation restores quick access.
- Shared CSS has special rules for narrow or short viewports. The Narrative override must win in both cases without affecting other shell consumers.
- Full-width forms provide more space but can create long text lines. Keep the existing page width limit and card styling; no broader form redesign is planned.

## Constraints

- Preserve unrelated working-tree edits.
- Use one agent.
- New permanent tests or expanded scenarios require Joe's approval. Plan to reuse the approved Narrative scenarios and use disposable layout checks as needed.
- Keep live model/render services and the normal creative library outside validation.

## Progress

- Draft created after inspecting the knowledge index, plan convention, current shell documentation, and Narrative target mounting code.
- Joe chose to keep the current nesting.
- Joe chose normal page scrolling.
- Source inspection confirms this can be localized to Narrative CSS and its asset token. No backend or shared shell API change is required.
- Plan text has been read back and `git diff --check` passed during planning. No application changes, browser validation, or E2E runs have been made.
- Joe authorized implementation and noted concurrent work in another chat. Captured the four affected source/documentation files before editing; shared template changes are limited to the Narrative stylesheet token.
- Added Narrative-only grid and scrolling overrides. Shared shell code, storage, and all render behavior are unchanged.

## Final results

- Added two Narrative-only CSS rules: a single workspace column and preparation content without a height cap, internal overflow, or scroll containment. Existing nesting, events, and per-target choices remain intact.
- Updated only the Narrative stylesheet token in the shared template. Reviewed that change against a pre-edit copy, confirming the other thread's existing template changes were preserved.
- Updated the owning Dashboard UI and Narrative documentation. Preserved concurrent Inventory documentation additions.
- Verified `python3` is Python 3.14.6 before invoking the isolated harness.
- `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render"` passed both existing scenarios in 32.0 seconds.
- Disposable Playwright inspection passed 11 layout cases: backdrop, subscene, and assembly at 1920x1080, 1133x610, and 390x844; a real completed-image backdrop using a prepared response; and a Character board retaining its shared sidebar. Narrative cases confirmed matching preparation/results widths, results below preparation, full-width nested panels, no internal scroll area, and no horizontal document overflow.
- Keyboard toggles, preserved typed input, remembered per-target collapse choices after reload, and the default collapsed state in a fresh session with a completed image passed. No uncaught browser exceptions were observed. Desktop screenshots were inspected visually; the viewport checks do not establish physical device behavior.
- The first disposable run reloaded before the existing deferred session-storage callback completed. Updated only the disposable script to wait for the saved choice before reload; the rerun passed. No production behavior change was required.
- `git diff --check` passed. Git reported line-ending normalization warnings on unrelated concurrent files; no whitespace errors were reported.
- No permanent tests, dependencies, live inference, normal creative-library changes, commits, or deployment were added. No blockers remain.
- Disposable evidence is retained under `C:/Users/Joe/AppData/Local/Temp/zet-narrative-preparation-01a23953/`, including `layout-results.json`, the disposable script, and screenshots. The isolated inspection server was stopped after validation.
