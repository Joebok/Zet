# Costume Closet and Costumes cards

Status: completed

Related issue: [Zet #249](https://github.com/Joebok/Zet/issues/249)

## Goal

Make it easy to reuse a costume in another character or phase and put the Costumes page's creation and per-costume actions where they are needed. A Closet entry carries one Markdown template. The destination is an ordinary costume with its own name and future Dressing images.

## Current behavior

- [CostumeService](../../zet/services/costume_service.py) lists phase-local `Costume_*.md` files, creates templates from uploaded Markdown or the shared starter, and renames the existing Dressing data alongside the template. Ordinary uploads are formatted and validated against the current template contract. The Wizard accepts through the same create method. Active Costume summaries derive their name from the canonical filename, while the service already parses Markdown metadata.
- [ZetApp](../../zet/app.py) exposes costume operations and refreshes the derived index after removal. [LibraryDeletionService](../../zet/services/library_deletion_service.py) owns costume removal. It checks the affected base and layered Dressing containers, locks and active work, confirms the exact Inventory IDs and versions, then archives the affected material and clears catalog entries. Selected unpublished Dressing images currently block removal until unselected. Its SQLite transaction covers catalog writes while files move to the deleted folder.
- [Costumes routes](../../zet/web/app.py) supply the table, Costume Wizard acceptance, and costume selectors elsewhere in the dashboard. The table's selected row opens a side panel with rename, delete, and a locked turnaround preview. [Character Overview](../../zet/services/local_character_overview_service.py) separately resolves the current published per-view images and exposes bounded thumbnail and original-image routes. Overview treats base costumes and saved base-plus-outerwear combinations as distinct Dressing scopes. Its browser controller already links those scopes to `ZetFittingRoom.route`.
- S1 in [fast.spec.mjs](../../tests/e2e/fast.spec.mjs) renames the fixture costume and restores its name. S2 uses the costume for manual Dressing and publication. The [Costume Wizard regression](../../tests/e2e/workflow-costume-wizard.spec.mjs) starts from the Costumes page, tests privately, and accepts into the ordinary workflow.

## Desired behavior

- Show a viewport-wrapping grid of compact cards. Each card displays the costume name, template filename, a locked FRONT thumbnail when available, and **Edit**, **Dressing**, **Fitting Room**, **Rename**, and red **Delete** actions. The name is editable in a dedicated Rename dialog. Existing template editing and Dressing links retain their scope.
- Open the shared full-screen viewer from a thumbnail. Left/right follows the visible card order, with the costume name and an empty state on a card without a locked FRONT. The viewer uses original image bytes and keeps its existing close and zoom behavior.
- **Add New** opens a dialog with **Costume Wizard**, a name with optional Markdown upload, and **Pick from Closet**. The picker loads on entry, distinguishes identical names by character/phase or Closet, and seeds an editable destination name from the picked template. The result appears among ordinary costumes immediately and survives reload.
- List the saved Closet templates and the active costume templates from every other phase folder in the selected universe. Include other phases of the selected character. Exclude the current phase folder, regardless of names. Copies and duplicate display names remain available from other folders, and taking a copy leaves the source available. Repeated takes use the requested name when free, then append ` 2`, ` 3`, and so on to produce distinct canonical filenames. Display the actual saved name.
- **Delete** opens a choice between **Delete** and **Put in Closet**, with a cancel option and the affected images and recorded usages. Both choices remove the same material from the active character assets. Delete uses the existing recoverable archive. Put in Closet additionally preserves the template in the universe Closet.

## Impact and design

- Use `<universe library>/CostumeCloset/Costume_<slug>.md` for explicitly stored entries. Discover other templates through [CharacterPhaseDiscoveryService](../../zet/services/character_phase_discovery_service.py), confined to the configured character root for that universe, including legacy universe layouts with a separately configured character root. Enumerate only direct canonical costume Markdown files in known phase folders and the Closet root. Exclude deleted archives, nested workspaces, and paths that resolve outside the owning folders. The picker only reads template filenames and metadata.
- The picker uses the template's `Costume Name` field with a filename-derived fallback. The costume service reuses the canonical slug and destination metadata helpers. Preserve the source Markdown and its embedded references, updating only the destination identifying fields as needed. Copy saved starter and legacy templates through the same internal costume writer without applying the upload-only formatting and validation gate. Render admission continues to enforce its existing input rules. No copy-origin field, catalog schema change, or migration is needed.
- Published base-only FRONT is the preview for a base costume. An outerwear card can use a published FRONT from a saved layered scope that uses that template. When several qualify, use stable base-name order and identify the base in the preview caption. For an outerwear Fitting Room action, route with both the base and layer. Offer the existing eligible base costumes if a base choice is needed and explain the prerequisite if none exists. Private Fitting Room sessions are independent of the active production Dressing assets. The existing costume removal scope governs both choices.
- Keep FastAPI transport in [app.py](../../zet/web/app.py). Expose Closet operations through ZetApp and keep file discovery, copying and removal effect calculation in their owning services. Preserve fields used by the existing Costume API consumers. Give the page a FRONT-only projection built on the Overview source matching, with one source lookup per phase and the existing scoped image URLs. Use the existing thumbnail cache and fetch the full image on open or navigation.

## Constraints

- New operations resolve the selected universe, character and phase on the server. Accept a picker entry identity bound to its universe and source revision, then resolve it against the current eligible files. Reject stale or out-of-scope selections. Apply existing path and source rules even when called outside the UI.
- For each removal, the server recomputes the protected effects and validates the approved IDs and versions before mutating. Preserve the active-work, unpublished-selection, pending-review and publication guards. The chooser must bind the approval to the costume revision and selected action. A stale preview returns current effects for fresh approval.
- A take or Put in Closet creates at most one new template per successful request. Serialize filename allocation with the competing costume writers and recheck availability using Windows-compatible case-insensitive matching. Use an atomic write with a no-overwrite guarantee for the selected destination.
- Fix the affected approved tests only where the controls change. New behavior uses disposable checks with isolated data and prepared images. Use `ZET_WORKER_MODE=1` during implementation and validation.

## Implementation packets

### WP1 | Closet discovery and taking a template

- Dependencies: none.
- Files and interfaces: `zet/services/path_service.py`, `zet/services/costume_service.py`, `zet/app.py`, and `zet/web/app.py`. Reuse phase discovery and the existing atomic write and usage tracking.
- Work: add the Closet root accessor and narrow template-only listing and copy operations. Provide `GET /api/costumes/closet` for listing and `POST /api/costumes/closet` for taking, using the existing scoped request context and costume create response shape. Resolve the submitted entry afresh and recheck its revision. Reuse canonical name/metadata handling and coordinate filename allocation with ordinary create, Wizard accept, and rename. Keep ordinary create and rename conflict behavior.
- Acceptance: an entry with a friendly name and a matching name in a different folder can be picked twice into one phase. Verify distinct destination names, ordinary template shape, unchanged source bytes, and empty destination Dressing state. A stale entry and an entry from a second universe are rejected.
- Validation: disposable service and HTTP check using two universes, two characters, and another phase of the destination character. Include saved Closet Markdown, a default starter, a name collision, and competing writes.
- Status: complete.

### WP2 | Shared removal and Closet storage

- Dependencies: WP1 storage and filename ownership.
- Files and interfaces: `zet/services/library_deletion_service.py`, `zet/services/image_deletion_service.py` where needed for shared confirmation, `zet/app.py`, and `zet/web/app.py`. Extend the scoped costume delete route with an explicit disposition and a review of the exact existing removal effects.
- Work: compute the template revision and removal effects under existing container and catalog guards. Keep the existing delete behavior and response for callers that omit disposition. For **Put in Closet**, reserve a unique destination and save the exact template bytes after confirmation and before the first destructive move. Use the existing archive and catalog cleanup for both actions. Track that costume operation's file moves and edited JSON so an ordinary cleanup or commit exception can roll them back together with the new copy. If an interruption prevents rollback, retain recoverable copies, surface the partial outcome with the archive location, and require fresh inspection before a retry. Use the existing costume archive as recovery evidence and cover the error path with an injected failure.
- Acceptance: cancel or stale confirmation leaves the active costume and Closet intact. A failed Closet write leaves active files untouched. Delete and Put in Closet remove the same scoped Dressing records and preserve neighboring costumes. After Put in Closet, the only new reusable asset is the Markdown entry.
- Validation: disposable removal fixture with one published FRONT, an affected layered container, a neighboring costume, a stale confirmation, and forced save and cleanup failures. Verify the successful branch and rollback at the filesystem and catalog boundary.
- Status: complete.

### WP3 | Cards, Rename, and locked FRONT gallery

- Dependencies: none for cards and Rename. WP2 supplies the removal chooser contract used in WP4.
- Files and interfaces: `zet/services/local_character_overview_service.py`, `zet/web/app.py`, `zet/web/templates/index.html`, `zet/web/static/zet.js`, `zet/web/static/zet.css`, and the existing S1 costume rename steps.
- Work: factor the exact-scope FRONT projection from Overview's published-source lookup. Render the grid, keep the existing editor and Dressing handlers, use the shared Fitting Room route helper, and submit Rename using the existing PUT. Extend the shared image-list viewer with an optional item label and an absent-image entry. Use the same order as the card grid and keep existing scene and image callers working. Apply the [dashboard UI guide](../../Docs/UI_STYLE_GUIDE.md) for compact destructive actions and responsive controls.
- Acceptance: compact cards wrap at desktop and tablet widths. The three navigation actions open the correct source or workspace. Rename persists without losing the Dressing lock. An image-less costume remains navigable between its neighbors and the viewer never shows a stale image for it.
- Validation: `node --check zet/web/static/zet.js`, S1, and a disposable browser check covering base-only FRONT, layered FRONT, a missing FRONT, keyboard navigation and focus return. Spot-check an existing Overview or scene viewer caller for regression.
- Status: complete.

### WP4 | Add New, Pick from Closet, and the removal dialog

- Dependencies: WP1-WP3.
- Files and interfaces: Costumes markup and styles, the costume and Wizard handlers in `zet.js`, and the existing Costume Wizard scenario.
- Work: move manual creation, optional upload, template instructions and the Wizard entry into Add New while keeping Wizard resume and acceptance. Wire the Closet picker with a local loading, empty and error state, source selection and editable name. Bind async responses to the captured page scope. Show the disposition options and affected images in the same removal dialog, with its destructive action styling and explicit approval. Close on successful save or removal, update the relevant cards and asset state, and restore focus to the initiating control or nearest remaining card.
- Acceptance: all three creation paths are reachable. A failed save retains the user's input. The accept/cancel flows return to the cards with the expected state. Changing universe or phase prevents a late response from repainting the current dialog. A stale removal updates the preview and prompts for fresh confirmation.
- Validation: run the existing Wizard scenario and S2. Use a disposable browser flow for optional upload, blank-template creation, duplicate takes, rename collisions, both removal choices, cancel and stale results.
- Status: complete.

### WP5 | Final validation and knowledge maintenance

- Dependencies: WP1-WP4.
- Files and interfaces: [Data model](../../Docs/DATA_MODEL.md), [Code map](../../Docs/CODE_MAP.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), and this plan. Record the durable template storage and removal ownership decision using the repository's ADR convention if implementation changes existing boundaries.
- Work: update the canonical storage entry, removal lifecycle and operator flow. Reconcile changed selectors and confirm other Costume API consumers still work. Record observed validation and archive the plan with the implementation once complete.
- Validation: `npm.cmd run test:e2e`, `git diff --check`, and final diff review. The maintained suite covers rename, Wizard and Dressing regressions. The disposable checks cover the new cross-universe, failure, removal and viewer contracts.
- Status: complete.

## Progress and validation

Planning reviewed the issue and current owners, their dashboard callers, and the affected approved scenarios at `57c6c671`. Implementation and runtime validation await approval.

## Final results

Implemented the universe Closet, template copy and revision checks, staged
storage during removal, costume cards, and creation and rename dialogs.
The existing Wizard and rename scenarios now use the new dialogs.

The approved isolated E2E baseline passed 20/20. Python compilation,
JavaScript syntax and git diff checks passed. Disposable checks covered
duplicate copies, stale source rejection and staging failure. The outerwear
base chooser uses the browser prompt. Full image-backed Closet removal and
keyboard gallery behavior were not exercised in the maintained suite.
