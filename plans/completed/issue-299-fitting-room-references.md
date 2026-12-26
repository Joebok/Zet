# Fitting Room design references for template improvement

Status: complete
Related issue: [Zet #299](https://github.com/Joebok/Zet/issues/299)
Planning baseline: `620e6dec` on `origin/main`

## Goal

Let an operator attach up to three captioned costume design references to a named Fitting Room fit. **Improve Template** uses the images, the current private template and the operator's direction to propose reviewable template corrections. An optional finished fit candidate lets the same action compare an actual result with the intended design.

## Current behavior

- [FittingRoomService](../../zet/services/fitting_room_service.py) owns the named fit, private template and candidate board under the universe-bound FittingRooms tree. New fits start from Original or a parent fit's template and Dressing recipe. `FittingRoomTemplateService` exposes the private template as the sole editable source.
- [CharacterContainerTemplateService](../../zet/services/character_container_template_service.py) prepares a text review from [compiled view previews](../../zet/services/character_container_text_preview_service.py), or a candidate review from one finished image and its captured render prompt. It validates exact before/after findings, previews selected edits and conflict-checks the private save. [AIWorkflowService](../../zet/services/ai_workflow_service.py) restores the fit-bound adapter when the queued review resumes.
- [Fitting Room UI](../../zet/web/static/fitting_room.js) opens the same dialog from the overview and the candidate card. The card preselects its candidate. The dialog restores the latest review and polls while it is pending.
- [Costume Wizard](../../zet/services/costume_wizard_service.py) accepts one to three ordered, captioned images. It separates design references from a private test render and uses the shared [image input](../../zet/web/static/image_input.js), [Inventory client](../../zet/web/static/inventory_client.js), and [costume fidelity guidance](../../Config/LLM_Skills/reference-visibility/COSTUME.md). Fitting Room already selects the same guidance package for Dressing review. The existing Wizard scenario exercises private test and acceptance. The maintained suite has no reference-assisted Fitting Room scenario.

## Desired behavior

- From either Improve entry point, choose, paste or pick from Image Inventory, preview, caption, replace or remove up to three references. **Save references** saves the ordered set for the current fit. Reopening the dialog or refreshing restores saved references. Captions describe what each image contributes, such as “rear coat opening” or “boot buckle detail.”
- The candidate selector offers **No fit candidate** and eligible finished candidates from the current fit. A saved set of zero supports today's text or candidate reviews. A saved set of one to three supports template-plus-references review before rendering, or candidate-plus-references review. A candidate is separate from the three design slots.
- The review identifies the submitted references by number and caption. Suggestions cite the relevant reference or visible candidate discrepancy, with concise exact edits, rationale and affected views. Explicit direction governs conflicting images. Ambiguous or hidden details stay uncertain. Correct clear source omissions or contradictions and report when a visible render miss has no justified source edit.
- Select corrections, preview compiled changes and explicitly save to the fit. For a layered fit the editable source is its private outerwear template. Production publication still goes through **Promote**. Design references are review evidence. Render bindings continue to come from the Dressing recipe.
- Default ownership is one reference set per named fit. New fits, including fits created from another fit, start with empty reference slots. Older fits start empty and can use the feature without conversion.

## Architecture and contracts

- Add a fit-owned, versioned ordered reference manifest and image directory, managed through `FittingRoomService`. Keep the manifest alongside `fit.json` so reference edits and asynchronous run updates write separate records. A reference entry has a generated ID, safe display filename, caption, server-derived image suffix and SHA-256. Expose IDs, captions, previews and a set revision through fit-scoped endpoints. Keep filesystem locations private. Only the current fit's matching IDs can be retained or previewed.
- Replace the saved set atomically under the existing `fitting_phase_lock` using an expected reference revision. Stage validated image bytes before committing the manifest. A failed write leaves the previous set usable. Remove superseded files after commit, with cleanup scoped to unreferenced fit-owned files. Existing fit deletion and costume archive already own the enclosing directory.
- The private template adapter admits the saved reference revision and snapshots its ordered images and captions beneath the existing proposal directory. The shared review service consumes that frozen evidence through the same continuation on first run and restart. Keep the existing proposal schema readable with optional reference metadata. Check the snapshot hash and containment before dispatch. A later reference change affects future analyses. Existing proposals retain the evidence they were based on. Coordinate this capture and the final fit-proposal write with the fit lifecycle so a deleted or archived fit cannot be recreated by a late continuation.
- Preserve the existing `text` and `candidate` review modes. References are an optional second input. Model attachments are the finished candidate first when selected, then design references in saved order. Prompt labels match that exact order. Compiled/render prompt reference roles describe Dressing inputs and remain separate from attached review evidence. Preserve the prompt and attachment signature for existing in-flight reviews without design references.
- Use the existing review model path through AI_Proxy. Require a vision-capable model for image-backed requests through the shared catalog. Give design-reference reviews the existing vision model picker as a way to override an unavailable or text-only default for that analysis. Reuse the existing structured findings contract and shared reference-visibility/costume guidance. The Wizard's drafting interviews, session and render loop are outside this feature's scope.

## Implementation packets

### WP1 - Save and serve the fit's ordered references

- **Dependencies** None.
- **Files and interfaces** `fitting_room_service.py`, `fitting_room_router.py`, existing wizard upload validation in `costume_wizard_service.py`, multipart parsing in `web/app.py`, and shared low-level helpers where extracted.
- **Work** Add GET and revision-checked multipart PUT under `/api/fitting-rooms/fits/{fit_id}/references`, plus keyed image preview. The PUT gives the complete ordered set of retained IDs or uploaded slots with captions. Resolve upload, retention and preview only within the supplied universe/character/phase/costume/outerwear/fit. Reuse the existing header/query agreement and preview helpers. Extract the established fixed multipart parser and Costume Wizard's image-format/size verification at their narrow common boundaries, preserving current wizard callers. Reject a fourth image, invalid or oversized bytes, empty or overlong captions, duplicate IDs and unknown or foreign IDs. Use bounded multipart input, capped captions and the Wizard's current per-image limit. Inventory selection supplies copied bytes through the browser's existing universe-bound client.
- **Acceptance** A fit saves and reloads 0-3 correctly ordered images. Replacement, caption-only changes and removal work. Stale writes conflict. A failed update leaves prior references readable. Another fit or universe cannot fetch or retain the references.
- **Validation** Run disposable FastAPI/service checks against the approved isolated fixture for save/read/remove, invalid input, stale revisions and foreign scope. Run `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs` for the extracted upload path.
- **Status** Complete.

### WP2 - Use frozen design evidence in template review

- **Dependencies** WP1.
- **Files and interfaces** `FittingRoomTemplateService`, `CharacterContainerTemplateService.start_review` and `_review_job`, `fitting_room_router.py`, existing `AIWorkflowService` continuation and model catalog.
- **Work** Add the expected reference revision to the fit review payload and admit it at the fit boundary under the lifecycle lock. Fail clearly if the set changed or its bytes cannot be verified. Use a fit-specific extension point for supplying references so the production review handler cannot admit client-supplied paths. Snapshot and label evidence as described above. Validate the effective vision model before starting a reference-led review. Teach the prompt to compare the template with visible, captioned garment details and, when supplied, distinguish the intended design from the candidate's visible outcome. Use candidate view and prompt provenance and preserve layered garment ownership. Carry the frozen reference manifest into the public result as safe metadata. Keep existing correction validation, compiled previews, private apply, and queue progress and recovery.
- **Acceptance** Pre-render review with three references and candidate comparison with three references submit ordered evidence and return selectable edits. A change to the saved set during analysis leaves the submitted evidence intact. Missing or altered snapshot bytes fail explicitly. An old proposal and both zero-reference entry paths still work.
- **Validation** Exercise the real review endpoint with disposable queue fixtures. Inspect request image order, hashes and caption labels, deliver a structured result through normal collection, preview and accept a correction, and verify Original and other fits by hash. Include a layered source check, a queued continuation resume, corrupt evidence and fit removal fencing.
- **Status** Complete.

### WP3 - Add reference controls to Improve Template

- **Dependencies** WP1 and WP2.
- **Files and interfaces** `web/templates/index.html`, `web/static/fitting_room.js`, shared `ZetImageInput`, `ZetInventory` and `ZetModelPicker`, scoped styles if needed.
- **Work** Add a compact design-reference group in the existing dialog with numbered preview and caption slots, replace/remove controls, save feedback and a conditional vision model control. Keep the existing candidate selector, direction, proposal and confirmation flow. Require saving dirty references before Analyze so the reviewed set is visible and explicit. Show submitted captions on the proposal and indicate when they are from an earlier saved set. Bind async image reads, previews, saves and polls to the current dialog and fit generation. Dispose temporary preview URLs and ignore late responses after navigation.
- **Acceptance** Both entry points show the correct saved set. The card still preselects its candidate. Choose, paste and Inventory share the slot workflow. Saved references survive a reload, and switching fits does not carry files or captions into a different fit. A reference review offers the same selection, compiled preview and explicit save as the current dialog.
- **Validation** Run `node --check zet/web/static/fitting_room.js` and any touched shared scripts. Use disposable browser checks for upload, paste and Inventory selection, save/reload, cross-fit isolation, candidate entry, and late response handling on the isolated fixture.
- **Status** Complete.

### WP4 - Validate the full task and update owning docs

- **Dependencies** WP1-WP3.
- **Files and interfaces** [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Data Model](../../Docs/DATA_MODEL.md), [Code Map](../../Docs/CODE_MAP.md), [Testing](../../Docs/Testing.md) and the active plan. Record reference ownership under the Fitting Room design already documented in [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md).
- **Work** Exercise the two reference-led review paths through the dashboard, with one accepted private edit. Document storage, evidence order, existing fit compatibility and the distinction between review evidence and Dressing inputs. Record actual validation and archive the plan once implemented.
- **Acceptance** The approved baseline and the disposable issue checks pass, or any failure and its impact are recorded before handoff.
- **Validation** Run `npm.cmd run test:e2e` with `ZET_WORKER_MODE=1` and `git diff --check`. Inspect the diff for accidental changes to candidate production and promotion. Keep feature-specific checks disposable under [the testing policy](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).
- **Status** Complete.

## Risks and decisions

- Three design images plus a candidate make four ordered attachments. Validate the actual AI_Proxy request manifest with the isolated queue and exercise a reference-backed quality example in the authorized dev environment if a suitable sample and model are available. Record separately what the fixture and model run demonstrate.
- A well-formed review can legitimately return zero edits. Keep the existing no-change, rejected-finding and failure states distinct. Review instructions should protect identity, view tags, placeholders, intentional styling and garment ownership while making the supported visual correction actionable.
- Per-fit copies keep reference selection stable if an Inventory asset changes or is archived. Proposal snapshots preserve the submitted input across retries. Keep copies under the existing fit and proposal lifecycle so their retention follows the feature that owns them.

## Progress and results

Implemented the approved fit-owned reference set, ordered review snapshots and
Improve Template controls. Reference files and provider evidence use existing
fit and proposal storage. Compilation and result writes share the fit lifecycle
lock. The removal check exposed a Windows directory race during compilation
and passed once preview preparation used that lock.

The maintained npm E2E suite passed 20 scenarios. Two disposable Playwright
checks passed against the isolated server and queue. They verified all three
image input paths, reload, removal, stale writes, scope checks, ordered
attachments and captions with and without a candidate, private base and
outerwear edits, corrupt evidence rejection and late fit removal. The tests used
prepared provider responses. Python and JavaScript syntax and Git whitespace
checks passed. A live quality comparison and Test deployment remain available
for the review handoff.

## Test acceptance follow-up

Joe accepted the image-guided reviews on Test and asked to remove the separate
reference save step. Images and removals save immediately. Caption edits save
after a brief pause. Analyze Template and Close wait for pending changes. New
images can be saved with a default caption, so caption entry is optional.
Review snapshots retain the existing fit lifecycle. A disposable Playwright
check verified serialized saves across overlapping edits, analysis during an
upload, caption persistence on close and automatic removal.
