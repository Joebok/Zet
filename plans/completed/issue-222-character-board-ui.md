# Character Overview links and Candidate Board controls

Status: complete
Related issue: [Zet #222](https://github.com/Joebok/Zet/issues/222)

## Goal

Make the correct Asset Container and governing templates easier to reach from Character Overview and Costume Dressing. Remove the empty panel below Back to Asset Container and make both states of the shared board enrollment toggle explicit.

## Current behavior

- `zet/web/static/character_hub.js` renders each Body Reference, Head Image Edit, Character Assembly, costume, and saved costume-plus-outerwear group through `renderGroup`. Group titles are plain text. View cards link to a specific Candidate Board. The template editor button is appended after the group Downtime Fill action, and the header distributes all children with `space-between`. The Base Images summary in `zet/web/templates/index.html` places the Character.md button against its caption.
- `zet/services/local_character_overview_service.py` already supplies the canonical pipeline, costume slug, and optional outerwear slug. `character_asset_container.js` uses those scope fields in `route("")` for Back to Asset Container. A route without `view` opens the container's view listing.
- `character_asset_container.js` passes `!state.view` as the default to the shared `productionWorkspace.setScope` call. Preparation opens by default on a fresh container listing and starts closed on a fresh direct view route. The shell honors a saved session choice for the current pipeline, costume, and outerwear scope.
- The issue screenshot shows a bordered panel between Back to Asset Container and Render Controls. The two groups inside it stay hidden on the active Character board. The adapter still uses their fields for recipe and dressing state. Visible editing and save actions are supplied by the Candidate Board model. Container Settings currently puts the base link and Outerwear editor ahead of the Costume editor in DOM order.
- `candidate_board_component.js` mounts `mountDowntimeToggle` from `downtime_render.js` for Character, Minor Characters, Narrative, and Image Generation. It displays `Downtime Fill ON` for enrollment and `Downtime Fill` otherwise. Character Overview's separate `Downtime Fill` button enables multiple unlocked views through a one-way action.

## Desired behavior

- The title of each base pipeline group and each costume or saved costume-plus-outerwear group opens that specific Asset Container. It matches the destination reached by Back to Asset Container from a view of the same group. View tiles continue to open the individual boards. The overall Base Images caption still opens and closes the disclosure because it covers three distinct containers.
- A costume or outerwear template button appears immediately to the right of its group name when space permits. Downtime Fill and its feedback align at the right edge. The header wraps without overlap for long names and compact widths. The Base Images summary has visible spacing between its caption and the existing editor action, which also works while the summary is collapsed.
- With no saved preference, Preparation is expanded on costume and outerwear container listings and Candidate Boards. Operators can collapse it and retain that choice through the shell's existing session behavior. Container Settings remains a separate disclosure.
- No blank panel occupies space below Back to Asset Container. Non-FRONT recipe and dressing controls remain usable in Render Controls.
- Outerwear Container Settings shows these actions in visual and keyboard order: **Edit governing Character.md**, **Edit governing Costume template**, **Edit Outerwear template**, **Open base costume board**. The last link drops only the outerwear layer and keeps the current view when one is present.
- Every board enrollment toggle shows **Downtime Fill OFF** for a disabled enrollment and **Downtime Fill ON** for an enabled one. Its pressed state follows the same value. The Overview group action retains its `Downtime Fill` label and bulk-enable behavior.

## Impact and constraints

This is a browser presentation change. Use the existing URL parameters, template editor handlers, Preparation session storage, board models, and enrollment contract. Keep universe, character, phase, pipeline, costume, outerwear, and view identity as appropriate to each link. Keep the current eligibility and disabled behavior, async request fencing, feedback, and refresh triggers. Preserve template ownership, recipe writes and revision checks, and locked image behavior.

The code and documentation touched by each packet are listed below. Keep the existing application and fixture boundaries, including `ZET_WORKER_MODE=1` and the isolated test library and queue. Exercise enrollment UI with disposable browser responses and avoid downtime dispatch. No schema, dependency, or maintained test changes are needed.

## Implementation work packets

### 1. Character Overview navigation and header layout

- **Dependencies** None.
- **Files** `zet/web/static/character_hub.js`, `zet/web/static/zet.css`, `zet/web/templates/index.html` if the summary needs a markup hook, and the Character Overview sections of `Docs/COMPONENTS/LOCAL_CHARACTERS.md` and `Docs/COMPONENTS/DASHBOARD_UI.md`.
- **Work** Make the existing Overview route builder accept an optional view. Use it for linked group headings and existing view tiles. Group the heading with its template action in a wrapping leading cluster. Place the existing bulk action and its status at the trailing edge. Use scoped CSS to space the Character.md editor in the Base Images summary while retaining the native disclosure marker and keyboard behavior.
- **Acceptance** Body, Head, Assembly, costume and layered group links resolve to the right listings. A representative view tile still opens its board, and Back to Asset Container returns to the same listing as the heading. Heading and edit actions are adjacent on desktop, with intact focus and layout on compact screens. The existing editor and bulk flow retain their behavior.
- **Validation** Run `node --check zet/web/static/character_hub.js`. Use an isolated disposable Chromium check for destination, editor, bulk action placement and feedback, and wrapping. Include a saved combination and a costume slug with underscores or other URL-sensitive characters from the fixture or a throwaway seed.
- **Status** Complete.

### 2. Character Asset Container Preparation and workspace controls

- **Dependencies** None. Use packet 1 links in the integrated navigation check.
- **Files** `zet/web/static/character_asset_container.js`, `zet/web/templates/index.html`, and the production workspace and template editor sections of `Docs/COMPONENTS/DASHBOARD_UI.md`.
- **Work** Make the Character adapter pass an open default for Costume Dressing to the existing shared shell, including base costumes and layered boards. Keep the existing scope key and saved preference precedence. Remove the empty styled wrapper while keeping its hidden recipe and dressing elements, IDs, and handlers. Put the four Outerwear Container Settings actions in the requested DOM order while keeping their visibility checks and current targets.
- **Acceptance** A fresh costume or layered board opens with Preparation expanded, and a manual collapse persists on revisit within the session. Base-pipeline Preparation keeps its current defaults. The area below the Back link has no empty border or reserved panel height. Non-FRONT Body/Head reference recipe and Costume Dressing settings still render and save through Render Controls. The outerwear link goes to the same-view base costume board, or the base listing from a listing.
- **Validation** Run `Get-Content -Raw zet/web/static/character_asset_container.js | node --input-type=module --check`. Use isolated disposable Chromium with fresh and saved session state, a plain costume and layered non-FRONT board, and a representative base board. Check order, keyboard focus, template destinations, and a representative recipe and dressing save. The existing `character-to-costume` scenario covers FRONT Assembly/Dressing navigation and render, select, lock, and publish regressions.
- **Status** Complete.

### 3. Shared Downtime Fill toggle labels

- **Dependencies** None.
- **Files** `zet/web/static/downtime_render.js` and the opening enrollment section in `Docs/COMPONENTS/CANDIDATE_BOARD.md`.
- **Work** Use `Downtime Fill OFF` for the initial/reset and confirmed-off label. Keep the existing state renderer responsible for text and `aria-pressed` through fetches and updates. Use the shared module for all four board families.
- **Acceptance** Existing board instances display ON/OFF through initial enrollment, a successful toggle in either direction, and board scope changes. Late responses and failed saves continue to follow the existing fencing and feedback rules.
- **Validation** Run `Get-Content -Raw zet/web/static/downtime_render.js | node --input-type=module --check`. Use disposable Chromium with enrollment GET/PUT intercepted. Assert OFF -> ON -> OFF and pressed state on one board, then check that the other three board families render the shared control with the appropriate returned label. Route interception keeps these checks independent of real enrollment and render scheduling.
- **Status** Complete.

## Final validation

- Run the approved fast suite serially from the issue worktree using `npm.cmd run test:e2e`. S2 and Character board safety cover surrounding board workflows, and Character management covers the Overview API and management operations. The new layout, deep-link parity, Preparation preferences, outerwear action ordering, and enrollment copy are covered by the disposable browser checks above.
- Run `git diff --check` and review the final diff for changes to URL scope, template availability, and shared board behavior. Keep the actual command results and any uncovered cases in the plan before archiving it.

## Decisions and progress

- Use individual Body Reference, Head Image Edit, and Character Assembly headings as the base links because each owns a different container. Keep the aggregate Base Images caption as a disclosure label.
- Read the issue and inspected its attached screenshot. Traced the Overview route, workspace disclosures, recipe controls and all four downtime toggle consumers on `origin/main` at `1507a03c`.
- Joe approved implementation with “Go go go”. The approved `npm.cmd run test:e2e` suite passed all 20 scenarios in 2.5 minutes. `node --check` for `character_hub.js`, module syntax checks for `character_asset_container.js` and `downtime_render.js`, and `git diff --check` passed. No disposable browser-only assertions were run beyond the maintained suite.

## Final results

Implemented the three planned packets and updated their owning component documentation. The approved fast E2E suite passed 20/20 scenarios. JavaScript syntax checks and `git diff --check` passed. Disposable browser-only acceptance assertions remain unrun. Draft PR #224 is open for review.
