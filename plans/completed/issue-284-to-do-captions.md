# To-do workspace captions

Status: complete

Related issue: [Zet #284](https://github.com/Joebok/Zet/issues/284)

Base: `d0ebd2eb` on `origin/main`

## Goal

Make the To-do page easy to scan across workflows. Give each saved reminder four columns in this order: **Job**, **Workspace**, **State**, and **Actions**. The job identifies the kind of work. The workspace identifies the exact owner and view or target. The state describes the saved event. Keep the existing destinations, buttons, and reminder lifecycle.

## Current behavior

- [TodoService](../../zet/services/todo_service.py) reads rows from the active universe's SQLite ledger. A row has an event kind, typed owner and route, and a producer-written label. [The To-do router](../../zet/web/todo_router.py) lists, dismisses, and starts eligible Luna reviews.
- [The dashboard controller](../../zet/web/static/zet.js) renders the producer label next to a hyphen-stripped event kind. [The page markup](../../zet/web/templates/index.html) uses a list, and [the row CSS](../../zet/web/static/zet.css) uses a wrapping flex layout. The title mixes the event and workspace, and varying title lengths move the controls across rows.
- [Fitting Room](../../zet/services/fitting_room_service.py) writes the fit name in the Try it on label and saves character, phase, costume, optional outerwear, and the fit ID in owner and route data. Its promotion reminder points to the original Dressing FRONT. [Character containers](../../zet/services/character_asset_container_service.py) already supply typed scope for both full boards and completed reviews. The review label omits phase and outfit.
- [Minor Character](../../zet/services/minor_character_service.py) records the subject and human-readable board view in its full-board label. [Named Image Generation](../../zet/services/ad_hoc_image_generation_service.py) records the asset title in its full-board label. Their owner/route IDs identify the destinations.
- [Narrative generation](../../zet/services/narrative_generation_service.py) records story, scene, and target IDs on both event kinds. A full-board label may have all three titles. The completed-review label contains only the target title. The [Narrative repository](../../zet/repositories/narrative_repository.py) has a targeted, read-only `revision_read` method that can supply titles and the target kind without journal recovery.

## Desired behavior

| Saved reminder destination | Job | Workspace, in display order |
| --- | --- | --- |
| Try it on completion | Fit | Character, phase, costume, outerwear when present, fit name |
| Character Body Reference board | Body | Character, phase, view |
| Character Head Image Edit board | Head | Character, phase, view |
| Character Assembly board | Character | Character, phase, view |
| Costume Dressing board or template promotion | Costume | Character, phase, costume, outerwear when present, view |
| Minor Character board | Minor Character | Minor Character name and board view |
| Narrative target | Sub-scene, Backdrop, or Scene for an assembly | Story, scene, target |
| Named Image Generation board | Image Generation | Saved asset title |

The state comes from the event kind. Show **Board filled**, **Luna review completed**, **Fit finished**, and **Template promoted** for the four current events. Keep distinct view names so FRONT and other boards under the same parent remain identifiable. Omit empty scope parts. For example, a successful fit can read **Fit** | **Mara / Adult / Travel clothes / Winter coat / Coat length trial** | **Fit finished**.

Retain **Open workspace** and **Clear** for every row. Retain **Luna Review** for eligible full Character, Minor Character, and Narrative boards. Keep newest-first ordering, the existing status feedback, keyboard operation, and the current universe selection behavior. Use a real table with named column headers. At narrow widths let long titles and the action group wrap, with any residual horizontal scrolling contained in the To-do table region.

## Impact and constraints

- Add a display projection to `TodoService.list`, for example `display: {job, workspace, state}` with three strings. Keep the original list fields, SQLite schema, event receipts, producer writes, exact owner matching, route parameters, and action handlers. Existing and new rows use the same projection.
- Use typed owner and route data for classification and Character/Fit scope. Use the known producer prefix only to extract the opaque display label for a fit, Minor Character board, or named Image Generation asset and to provide a fallback for a missing Narrative record. Preserve user-authored separators within titles. Keep captured labels for these rows, so this work does not require live rename tracking or a backfill.
- Resolve Narrative titles and the target kind through the active app's `narrative_scene_service.repository.revision_read` for the exact saved IDs. Reuse story, scene, and target reads within one listing. Perform them after closing the ledger connection. Where an expected record failure leaves metadata unavailable, use the available titles, stored label, and saved identifiers as fallbacks. Keep other rows and the affected row's existing actions usable. Use **Narrative** when the target kind is unavailable.
- Keep `/api/todo` to its existing page-entry and explicit refresh behavior, plus refresh after dismissal. No workspace scans, queue or image checks, new polling, or proactive reminder generation. Keep read-only Narrative lookups free of recovery and writes.
- The maintained E2E suite protects nearby workflow contracts. Existing scenarios do not check captions or the full Fitting Room reminder flow. Use disposable isolated probes for those gaps.
- Documentation owners are [Code Map](../../Docs/CODE_MAP.md#to-do-reminders-issue-264), [Data Model](../../Docs/DATA_MODEL.md#to-do-reminders-issue-264), and [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md). The current Data Model description of a ledger-only read needs to account for targeted Narrative title resolution.

## Implementation packets

### WP1 - Project captions from saved reminders

- **Dependencies** None.
- **Files and interfaces** `zet/services/todo_service.py` owns the additive display projection returned through the existing `GET /api/todo` route. Reuse the existing Narrative repository interface.
- **Work** Map the current reminder kinds and supported destination/pipeline combinations to the agreed job and state labels. Build Character and Fit captions from saved scope fields. Reuse `app.costume_service.costume_name_from_slug` for non-empty outfit identifiers, as the Downtime listing does. Preserve the stored identifiers in the navigation and review payloads. Preserve the usable named caption portion for Minor Character and Image Generation. Resolve Narrative names and kind by ID with a per-list cache and graceful row-level fallback.
- **Acceptance** Every current writer has a named job, identifying workspace, and readable state. Already-saved rows render immediately. A stale Narrative record does not hide a row or the rest of the list. Dates, IDs, owner matching, dismissal, route data, and replay behavior retain their contract.
- **Validation** Use a disposable ledger and prepared workspace records for all producer shapes, including a fit with outerwear, two views of one character phase, both Narrative event kinds, a missing Narrative record, and a title with separators. Verify exact route and owner payloads, newest-first order, replay and dismissal, universe isolation, and the number and read-only behavior of Narrative lookups. Compile the changed Python with a verified Python 3 interpreter.
- **Status** Complete.

### WP2 - Render the To-do table

- **Dependencies** WP1.
- **Files and interfaces** `zet/web/templates/index.html`, `zet/web/static/zet.js` (`loadTodo`), and scoped rules in `zet/web/static/zet.css`.
- **Work** Use a table with the four named headers and a row per reminder. Render the API's display strings as text. Keep the action group, status feedback, exact URL parameters, and existing review eligibility. Scope the table styling to To-do, reuse current button and scroll-region conventions where they fit, and update static asset version references for the changed files.
- **Acceptance** The columns align on desktop and remain usable at tablet and phone widths. Full owner names and controls stay readable. Keyboard focus reaches the same actions in the same order. Loading, empty, error, refresh, and Clear remain usable. A stale response cannot replace the current universe's rows.
- **Validation** Run `node --check zet/web/static/zet.js` and a disposable Playwright probe using prepared To-do responses. Check desktop and narrow layouts with long names, header semantics, action eligibility and targets, Clear, and a delayed response across a universe switch. Count requests to verify there is no routine polling.
- **Status** Complete.

### WP3 - Verify and record the completed change

- **Dependencies** WP1 and WP2.
- **Files and interfaces** The three owning docs listed above and this plan.
- **Work** Update the To-do documentation with caption sources, fallback behavior, the four columns, and the listing boundary. Review the diff and record the actual checks, then archive this plan after acceptance.
- **Acceptance** The docs describe the delivered lookup and UI behavior, and validation covers the shared workflows plus direct reminder behavior.
- **Validation** From the issue worktree run `npm.cmd run test:e2e` and `git diff --check`. Review the Character board and character-to-costume, Minor Character workspace, Narrative render and assembly, named Image Generation, and multi-universe queue results as the relevant existing regressions. Include the disposable results from WP1 and WP2. Use the approved isolated fixture and prepared responses.
- **Status** Complete.

## Risks and decisions

- Saved Narrative IDs are opaque and the completed-review label lacks the parent names. A targeted metadata read through the existing repository supplies the missing context for existing reminders while keeping the ledger schema and writing workflows stable. The per-list cache bounds repeated reads for rows sharing parents.
- The other producer labels are sufficient as captured display names when their typed owners supply scope. Strip only the expected fixed prefix and retain the remaining caption as one value. A future producer can use the same projection contract.
- Classify a template promotion as **Costume** because its action opens original Dressing. Classify assembly as **Scene** and include the saved assembly title in Workspace. Keep **Backdrop** distinct and use the issue's spelling **Sub-scene**.

## Progress and decisions

Implemented additive Job, Workspace, and State projections for every current reminder kind. Narrative names use targeted `revision_read` calls with per-list caching and saved-label/ID fallbacks. Existing owner, route, action, and ledger fields remain intact. Replaced the reminder list with a semantic four-column table and retained open, clear, and eligible Luna Review actions. Updated static asset cache keys and the Code Map, Data Model, and Dashboard UI guides.

Disposable caption projection checks passed for Try it on with outerwear, a promoted Costume board, and Narrative names containing separators. `python3 -B -m py_compile zet/services/todo_service.py zet/web/todo_router.py`, `node --check zet/web/static/zet.js`, and `git diff --check` passed. `npm.cmd run test:e2e` passed all 20 approved scenarios in 2.5 minutes. No permanent test scenario was added.

## Final results

Issue #284's To-do reminders now show Job, Workspace, State, and Actions, with full saved Character/Fitting Room scope and targeted Narrative titles. The current approved E2E suite and focused syntax/projection checks passed. No live Narrative check or deployment was run. The plan is complete and ready for review.
