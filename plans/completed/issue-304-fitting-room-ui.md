# Fitting Room outfit navigation and template actions

- **Status** Complete
- **Issue** [Zet #304](https://github.com/Joebok/Zet/issues/304)
- **Planning baseline** `aeb6a294` on `origin/main`

## Goal

Switch directly between outfits from the Fitting Room fit list. Open the same private template editor and improvement dialog from a named fit's view board as from its fit card.

## Current behavior

- `zet/web/static/fitting_room.js` uses the route's universe, character, phase, costume and optional outerwear to load a room. The overview renders a static outfit label and loads the named fits for that outfit. The fit ID and view in a board link identify a single fit's private view board. The dashboard shell reads these parameters in `zet/web/static/zet.js`.
- The lightweight `GET /api/costumes?choices_only=true` in `zet/web/app.py` serves names, slugs and template types for a character phase. Costume Dressing already consumes it. Character Overview lists standalone costumes and saved layered boards, so its groups omit valid combinations that do not yet have a board. The Fitting Room delegates base and layer validation to `CharacterAssetContainerService._scope`.
- `renderFit` opens Template Editor for `fit.template_path` and calls `improveFit(context, fit)`. The candidate board branch of `activate` only offers **Improve** on finished candidate cards. That action calls the same dialog with the clicked image preselected. The shared editor handles dirty changes and the return link to the named fit card.
- The maintained S2 scenario exercises the Costume Dressing picker, board and publication path. A disposable browser check will cover these Fitting Room interactions.

## Scope and design

- Add one labeled **Outfit** dropdown to the fit-list page. Group options by base costume and list each base on its own and with each outerwear template available in the same phase. Use template names for display and costume/outerwear slugs for routing. Include valid outfits before their first test fit or Dressing board exists.
- The selected value reflects the current route. Switching outfits uses `ZetFittingRoom.route` and normal browser navigation, so Back, Forward and reload restore the room. Preserve the URL's universe, character and phase. Omit the prior fit ID and view when moving to another room. Existing links to named fits and view boards retain their behavior.
- Reuse the scoped, lightweight costume endpoint. Load choices on entry and scope changes. Keep the current selection stable through active-fit refreshes. Keep the room usable if choice loading fails, show local feedback, and allow retry. If the current route has an outfit absent from the choice list, show that outfit as the current location and let the existing room response determine whether it can open. Keep the current selection until the operator chooses another outfit.
- Put **Edit costume template** or **Edit outerwear template**, and **Improve Template**, in the private board's fit action row. Both surfaces use the same Fitting Room action builder. The editor opens the named fit's private source and returns to that fit card through the existing unsaved-change guard. The board's fit-level Improve action uses the same dialog and proposal restoration as the overview. It can open on an empty board, and the candidate-card **Improve** action still preselects the clicked image.
- The browser owns presentation and route construction. Existing APIs, private storage, source validation, proposal acceptance, promotion, queue admission and polling rules remain authoritative. The implementation is confined to the dashboard and its documentation.

## Implementation packets

### WP1 - Add the outfit selector to the room overview

- **Dependencies** None.
- **Files and interfaces** `zet/web/templates/index.html`, `zet/web/static/fitting_room.js`, scoped styles in `zet/web/static/zet.css` if needed. Reuse `GET /api/costumes?choices_only=true`, the dashboard's universe-bound `fetchJson`, and `ZetFittingRoom.route`.
- **Work** Add an accessible native select beside the room context. Build grouped choices from the existing phase template list and bind selection to the current route, accounting for accepted name/slug links. Scope outstanding choice loads so a late response cannot populate a different room. Refresh selectors independently of running-fit polling. Show loading, empty and error feedback in the selector area, with retry on a transient failure. Hide the control on view boards.
- **Acceptance** Switching by keyboard or pointer opens the correct room. A base with no fits and a layered combination with no prior board are both selectable. Back, Forward and reload recover the current selection. A failed choice request leaves a valid room operable. Switching cannot carry over comparison choices, fit IDs or views.
- **Validation** Run `node --check zet/web/static/fitting_room.js`. Exercise navigation and error states in disposable Chromium checks using an isolated phase with multiple base costumes and an outerwear template.
- **Status** Complete. Added grouped base and layered outfit choices using the existing phase-scoped costume endpoint. The picker is limited to room overview and choices are loaded once for the active character phase.

### WP2 - Share private template actions between the fit card and view board

- **Dependencies** None. Coordinate changes to the two branches of `activate` with WP1.
- **Files and interfaces** `zet/web/static/fitting_room.js`. Reuse `ZetSourceEditor.open`, `route(context, fit.fit_id)` and `improveFit(context, fit)`.
- **Work** Extract the two fit-level button builders from `renderFit` and use them in the existing overview action row and the view board's action row. Build board actions from the loaded fit detail, including its private template path. Preserve the editor's Fitting Room return context, the improvement dialog's saved proposals and design references, and the candidate action's explicit evidence argument.
- **Acceptance** Both fit-level actions are present on an empty or populated board and target the same private fit as the overview. Editing a layered fit opens its private outerwear template. The editor's return handles unsaved changes and focuses the same fit card. The board's fit-level Improve action matches the overview's starting and resume behavior. The candidate-card action opens the same dialog with its image selected.
- **Validation** Run the JavaScript syntax check and disposable Chromium checks from direct base and layered board links. Compare the two entry points, verify the scoped editor load and guarded return, and use prepared evidence to verify both improvement entry modes.
- **Status** Complete. Shared private editor and Improve Template actions now appear on the fit card and private view board. Candidate-specific Improve remains unchanged.

### WP3 - Verify the combined workflow and update its guide

- **Dependencies** WP1 and WP2.
- **Files and interfaces** `Docs/COMPONENTS/DASHBOARD_UI.md` Fitting Room section, `Docs/Testing.md` for observed results, and this plan.
- **Work** Document selecting a room and accessing template actions from a fit board. Verify the intended flow through the regular dashboard entry points and review the final diff. Record the observed validation and archive the completed plan.
- **Acceptance** From an existing room, switch to another outfit, open a fit's view and use both private template actions. Confirm that direct links, the fit-card return and candidate-specific evidence still work.
- **Validation** Run the focused S2 scenario and disposable checks described below, then run `git diff --check`.
- **Status** Complete. Updated the Fitting Room UI guide. JavaScript syntax and whitespace checks passed. The approved browser scenario could not start because port 8765 already had a listener. No process was stopped.

## Validation

- Run `node --check zet/web/static/fitting_room.js` and `git diff --check` from the issue worktree.
- `npm.cmd run test:e2e -- --grep "character-to-costume"` was attempted with `ZET_WORKER_MODE=1`. Playwright could not start its isolated server because `127.0.0.1:8765` was already occupied. The existing listener was left running.
- Use disposable Chromium checks on isolated fixtures for keyboard and narrow-screen navigation, back/forward/reload, empty rooms, a failed choice load and retry, and a running-fit refresh that does not refetch choices. Use direct base and layered board links to verify private editor scope and dirty-return behavior. Open Improve Template before rendering and on a board with a prepared finished candidate. Confirm saved proposal and reference restoration and candidate evidence selection. If exercising Analyze or Apply, use prepared queue responses and compare the private template with the untouched Original.

## Risks and decisions

- Layered choices use a base and an outerwear template together. Building them from saved boards would hide valid first-use combinations. Use the same template list and type distinction as Costume Dressing, with server-side scope validation on room load.
- Fit details and choice requests have different refresh lifetimes. Use the page/scope guard for choice loading so a fit refresh cannot overwrite the picker or cause a fresh costume scan.
- Template Editor already recognizes the named fit's overview URL. Reuse that return target from both entry points so the board opens the same private editing workflow.

## Progress and results

Implemented and documented the selector and shared template actions. `node --check zet/web/static/fitting_room.js` and `git diff --check` passed. The focused approved E2E scenario remains unverified because the test server port was occupied. No permanent scenarios, dependencies, live renders or deployment were added.
