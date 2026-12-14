# Fitting Room prompt improvement from any view

**Status** Active, awaiting implementation approval

**Issue** [Zet #230](https://github.com/Joebok/Zet/issues/230)

**Planning base** `dfcfa2d1` on `origin/main`, including the Fit view changes from #228

## Goal

Let an operator open Template Improvement from a finished image on any private Fit view card. Make the dialog's Image evidence picker usable directly from the Fit overview and from a view card, with every eligible filled slot in the same fit identified by its view and slot number.

## Current behavior

- [fitting_room.js](../../zet/web/static/fitting_room.js) opens `improveFit(context, fit)` from the overview's **Improve Template** action. It already walks all returned boards and includes occupied `COMPLETE` candidates with an image path. It uses object iteration order and numeric option indexes, and opens on **Template only (no image)**. The Fit view route fetches the same complete fit detail, but its cards currently offer selection and render cancellation without an Improve action.
- [FittingRoomService.detail](../../zet/services/fitting_room_service.py) returns the fit's private container and eight boards, including slot occupant IDs, candidate records and the container revision. The source inspection found no FRONT filter in the picker or fit detail. Whether the reported session had finished non-FRONT images is unverified.
- [character_asset_container.js](../../zet/web/static/character_asset_container.js) already offers **Improve template from this image** in the production review panel and opens Template Improvement with a view and candidate ID. For Fitting Room, the existing dialog and [fit-specific review route](../../zet/web/fitting_room_router.py) already send and accept that pair.
- [CharacterContainerTemplateService.start_review](../../zet/services/character_container_template_service.py) checks the fit's current revision, candidate membership and completion, image availability under the board's storage, and frozen render request identity and bindings. The review records the chosen view and uses the candidate's submitted prompt and a copy of its image. `FittingRoomTemplateService` binds the same service to the private fit and its `private-template.md` source.

## Desired behavior

- A completed candidate with an image in a filled slot has an **Improve** button directly below **Select** or **Selected**, on FRONT and non-FRONT Fit view pages. Selected and unselected candidates are both eligible.
- **Improve** opens the existing dialog with that exact image preselected. The operator can switch images, choose **Template only (no image)**, or close the dialog. Clicking **Improve** only sets the evidence choice. **Analyze template** starts review, and the existing **Select** action controls the board's selected image.
- The picker lists every eligible occupied slot in the current fit in Fit view order, then slot order. Use the existing readable view-and-slot labels. Skip empty slots, incomplete candidates and candidates without an image path. Show template-only when the fit has no eligible evidence, and keep it as the overview entry point's default.
- Candidate analysis sends the chosen view and candidate ID, the current fit's scope and the revision from which the choices were drawn. Template-only analysis sends text mode without a candidate ID or view. If the fit changed, surface the existing server rejection and let the operator refresh and choose again.

## Impact and invariants

The implementation belongs in [fitting_room.js](../../zet/web/static/fitting_room.js). Reuse the current dialog in [index.html](../../zet/web/templates/index.html) and its proposal retrieval, review, preview and save actions. Use the existing card layout for the vertical action order. The API, model workflow, saved records, fit storage and production review are expected to need no changes. Document the new entry point in [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#fitting-room-test-fits-issue-225).

Keep fit, universe, phase, costume and optional outerwear scope on all requests. Keep the server authoritative for candidate revision, ownership and availability. Acceptance writes to the private fit copy via the existing path. Promotion remains a separate action under [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md). Use the candidate's captured prompt even where the current template has since changed.

## Implementation packets

### WP1 - Fill the evidence picker from the private fit's slots

- **Dependencies** None.
- **Files and interfaces** `zet/web/static/fitting_room.js`, the evidence choice construction and `improveFit(context, fit, evidence?)`.
- Traverse the existing Fit view order and each board's `slots` in order. Resolve IDs through the board's candidate map and use one eligibility rule for picker entries and the card entry point. Use the slot position for display and a stable view/candidate pair for lookup and optional preselection.
- Rebuild the picker on every open. Keep the template-only option and map candidate submissions through the selected option into the existing request payload. Preserve the existing proposal loading and confirmation flow.
- **Acceptance** A fit with FRONT and non-FRONT images lists all eligible slots in order, and manual selection submits the corresponding view and candidate ID. Template-only remains available and sends no candidate evidence.
- **Validation** Run `node --check zet/web/static/fitting_room.js` and the picker cases in the disposable browser check below.
- **Status** Pending.

### WP2 - Open improvement from a Fit view card

- **Dependencies** WP1.
- **Files and interfaces** `zet/web/static/fitting_room.js`, the card loop in `activate` and the shared `improveFit` entry point. Update the Fitting Room subsection of `Docs/COMPONENTS/LOCAL_CHARACTERS.md`.
- Append **Improve** after the Select/Selected control for an eligible card. Pass the card's view and ID alongside the fetched full fit detail so the dialog can preselect that card and still offer candidates from other views. Keep the Select and Cancel render handlers independent of the new action.
- **Acceptance** A non-FRONT unselected candidate opens the dialog on the exact slot, including when another view has the same slot number. Opening or closing the dialog makes no board mutation or review submission. The user can change evidence before analysis. Reopening from the overview defaults to template-only.
- **Validation** Run the card-entry cases below, `node --check zet/web/static/fitting_room.js`, and `git diff --check`.
- **Status** Pending.

### WP3 - Verify the review handoff and record results

- **Dependencies** WP1 and WP2.
- **Files and interfaces** Disposable browser and route/service checks using the isolated fixture, and this plan's validation record. The fit-specific `/template-reviews` route and `CharacterContainerTemplateService.start_review` are the verification boundary.
- Exercise the existing dialog and review transport through Chrome with prepared fit data. Verify the server-side evidence record using valid prepared candidate images and frozen requests. Stub only the asynchronous model dispatch at that boundary.
- **Acceptance** The posted view and ID identify the exact non-FRONT candidate and the server records that candidate's image and frozen prompt. A stale revision, wrong view or another fit's candidate cannot start analysis. The text-only route still accepts a fit without renders.
- **Validation** Run the checks below and record actual results and limits. Review the final diff and archive the completed plan after implementation validation.
- **Status** Pending.

## Validation

- Use a disposable Playwright check against the isolated test app with prepared boards for FRONT and at least one non-FRONT view, including identical slot numbers across views and a mix of selected, unselected, empty and unfinished slots. Inspect picker order and exact preselection, browser request scope and body, absence of a board selection mutation on Improve, and the overview's template-only default. Check action placement at desktop and narrow widths.
- Exercise the actual fit review route with temporary fit files and a stubbed workflow submit. Verify the proposal stores the copied non-FRONT evidence bytes and exact frozen prompt, and exercise stale revision, wrong view, and another fit's candidate rejection. Use the same process to verify template-only review with an empty fit. Stop at the model dispatch boundary.
- Run `npm.cmd run test:e2e -- --grep "character-to-costume"` for the approved S2 regression covering the production Assembly/Dressing candidate review, selection and publication path. [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) identifies the surrounding assertions. The disposable checks cover the Fitting Room picker and private evidence handoff, which S2 does not exercise.
- Use `ZET_WORKER_MODE=1` and isolated test library and queue paths. Run the full approved baseline at issue delivery, plus `node --check zet/web/static/fitting_room.js` and `git diff --check`. Use the approved suite and disposable checks for this scope.

## Risks and decisions

- The report describes FRONT-only evidence, while fetched `origin/main` contains an all-board walk. Prepared non-FRONT candidates make the acceptance check independent of the number of completed views in any particular Test or production fit.
- A candidate can become unavailable while the dialog is open. Send the revision for the displayed choices and show the existing server error if the review rejects it. Avoid substituting whatever candidate later occupies the same slot.
- The shared service checks frozen input bindings. A candidate with a missing image or invalid saved evidence can be rejected even when its card displays a completion record. Keep this plan focused on choosing any eligible view, and report any existing evidence-validation failure found with a valid prepared non-FRONT candidate.

## Progress and results

2026-12-14. Verified the browser entry points, all-board fit detail, private template adapter, and candidate review checks by source inspection. Plan ready for approval. Implementation and its validation are pending.
