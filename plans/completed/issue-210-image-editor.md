# Image editor and Narrative element reference integration

Status: implementation complete; prepared for review handoff
Related issue: [Zet #210 - Image Editor](https://github.com/Joebok/Zet/issues/210)
Prepared: 2026-12-11 against `f061f7db` (`origin/main`).
Branch: `codex/issue-210-image-editor`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-210/Zet`.

## Goal and scope

Provide a reusable editor for rectangular crop, rotation, horizontal/vertical
flip, saturation, blur and opacity. Show the result, support Reset and Cancel,
and save a separate edited image. Integrate its first entry point into the
Narrative scene element editor: select a reference, press **Modify reference**,
save an edited copy, then save the element. Subsequent requests for assigned
subscenes use that copy.

Use the [issue's attached layout](https://github.com/user-attachments/assets/fc264521-5208-4f70-89a7-3878ad3c43e7)
as the compact composition guide: large image/crop stage, adjacent grouped
controls, and Cancel / Reset / Save edited copy actions. The attachment was
downloaded and visually inspected during planning; it shows arbitrary-angle
rotation, rectangular crop handles and whole-image adjustments. Follow Zet's
existing theme and dialog behavior rather than adding the mockup's navigation.

This phase does not add AI editing, painting, masks, resizing, background removal,
per-subscene reference overrides, editable recipe history, or entry points across
every workspace. Existing assembly placement, backdrop adaptation, Identity Key
publication and Image Generator Modify retain their domain contracts.

## Verified current behavior

- [NarrativeElement](../../zet/models/narrative.py) stores either `asset_id` or
  `reference_key`, plus appearance and role. `NarrativeSceneService.save_element`
  validates that exclusivity and persists through the usage-aware Narrative
  repository. No image-edit field or alternative reference format is needed.
- [NarrativeSceneService](../../zet/services/narrative_scene_service.py)
  `element_asset`, `element_detail`, `library_asset` and `references` already
  resolve concrete and logical references. `references` preserves element order,
  role and the ten-image limit. Target elements come from scene membership.
- [narrative.js](../../zet/web/static/narrative.js) `editElement` supports Inventory
  choice and image import. Import creates an Inventory item immediately, sets the
  element draft's concrete asset ID, clears its logical key, and requires **Save
  element** to commit. There is no basic raster modification action. Its existing
  `openImageEditor` edits assembly placement/backdrop crop, a different contract.
- [ZetImageCropEditor](../../zet/web/static/image_crop_editor.js) already supplies
  pointer drawing, move/resize handles, exact integer pixel coordinates, canvas
  preview, read-only mode and disposal. Its sole current caller is the Identity
  Key editor in `zet.js`. It has Identity Key-specific alternative text but no
  workflow persistence. Reuse this geometry rather than writing another crop UI.
- [IdentityKeyService](../../zet/services/identity_key_service.py) owns private
  crops, locked-source eligibility and publication. It is not the owner for
  arbitrary Inventory edits. Existing rotation/blur code in image sheets,
  lettering and assembly does not provide this editor's combined recipe.
- [EntityLibraryService](../../zet/services/entity_library_service.py)
  `image_binding` resolves selected images without discovery scans; `import_asset`
  already accepts `origin_key` and `provenance_details`, writes a new managed PNG
  and catalog row, and returns prior imports by origin key. Use
  `ZetApp.entity_library_import` to retain derived-index maintenance. Do not use
  asset replacement or pipeline-lock publication.
- [NarrativeGenerationService.start](../../zet/services/narrative_generation_service.py)
  freezes ordered reference bytes into job snapshots. Retry uses those captured
  inputs. [prompt_input_basis](../../zet/services/narrative_prompt_service.py)
  includes visual element bindings; a changed element binding already makes an
  existing prompt stale for a new render. Completed candidates remain usable.
- `copy_scene` deep-copies element bindings. Imported subscene creation in
  `NarrativeReferenceService.create` copies `asset_id` and other supported fields
  for newly created elements; a saved edited concrete asset fits that path.
- [inventory_context.py](../../zet/web/inventory_context.py) already guards the
  `/api/entity-library` and `/api/narrative` route families. Missing or conflicting
  universe context must be rejected before selecting a service.

## Desired behavior and acceptance

1. A saved element or unsaved new element with a selected, available reference has
   a separate **Modify reference** button and current-reference thumbnail. Text-only
   elements cannot launch it. Selecting/importing/removing a reference updates the
   thumbnail and action eligibility without losing form edits.
2. The editor opens over the element form, resolves the current reference in its
   captured universe, and shows source label and dimensions. A logical reference
   resolves to its current concrete image when opened.
3. All six adjustments have neutral defaults, labeled numeric controls and live
   preview. Crop supports pointer handles and keyboard-accessible pixel fields.
   Saturation, blur and opacity affect all pixels uniformly; crop is the only
   spatial selection. Arbitrary rotation is supported, including -12.5 degrees.
4. Reset returns to this invocation's source with neutral adjustments and full
   crop. Cancel, Escape and navigation discard unsaved editor changes without
   creating an asset or changing the element. Return focus to Modify on close.
5. **Save edited copy** creates an independent approved Inventory PNG with a label
   defaulting to `<source label> - edited`. It selects that concrete asset in the
   element draft and clears `reference_key`. A visible message says **Save element
   to use this reference**. Other element fields remain intact.
6. **Save element** commits the copy for all targets assigned that scene element.
   Reopening shows the saved copy. New prompt/render requests resolve its pixels
   in the established reference order. Existing prompt freshness rules apply.
7. Saving the copy is an explicit Inventory save. Cancelling the outer element
   form afterward retains that Inventory item and leaves the saved element
   unchanged, matching existing image import behavior. State this next to Save.
8. Reopening Modify starts from the currently selected raster with neutral
   controls; each explicit save makes another copy. It does not reconstruct a
   previous recipe or silently follow the original logical reference afterward.
9. Original Inventory bytes, labels, logical aliases, pipeline locks, other
   consumers and finished Narrative images remain unchanged. Earlier jobs and
   retries retain their original captured bytes even after the element changes.

## Solution architecture and interfaces

### Shared backend owner

Add `zet/services/image_edit_service.py:ImageEditService`, constructed once per
universe-bound `ZetApp` after the entity library is available. It owns source
admission, canonical recipe validation, Pillow processing and edited-copy import.
Use declared image dependencies. It receives the bound library and the existing
indexed import callable; no independent catalog, persistence journal or queue.

Proposed focused router `zet/web/image_edit_router.py`, mounted by `web/app.py`,
uses prefix `/api/entity-library/image-editor` so the existing explicit-universe
guard applies. Routes only translate HTTP data and service errors:

| Action | Proposed request/response contract |
| --- | --- |
| `POST /source` | Exactly one `asset_id` or `reference_key`; return resolved asset ID, label, original selector, EXIF-oriented dimensions and actual source SHA-256. No filesystem path supplied by the browser. |
| `POST /preview` | Frozen source descriptor plus whole-image recipe; return the full transformed PNG with `Cache-Control: no-store`. No durable write. Native image dimensions define crop coordinates. |
| `POST /copies` | Same source/recipe plus crop, label and per-save UUID; return imported asset identity and dimensions. Recompute authoritative pixels, never accept browser-rendered pixels as the saved result. |

Read source bytes once per operation and hash those same bytes. Re-resolve the
selector and reject a changed logical binding, changed bytes or missing source
with a reload-required conflict; do not silently edit a replacement source.
The source descriptor is evidence to verify, not authority over paths/universes.

Use `origin='image_edit'`, `origin_key='image-edit:<save UUID>'` and existing
`provenance_details` to record recipe version, source asset/logical selector,
source hash/dimensions, normalized recipe and output hash. Do not transfer lock
ownership, preferred logical aliases or pipeline classification to the copy.
Use the existing import metadata contract, not a new schema or provenance table.

Retain the same save UUID for a transport retry. Check an existing receipt's
recorded source/recipe/label fingerprint before returning it, including after
source disappearance. A fresh explicit save gets a new UUID, even for identical
pixels. Handle an import origin-key race by resolving and validating the existing
record; do not create another persistence mechanism. Preview and Cancel write
nothing. A failed catalog import uses the existing rollback behavior.

### One pixel recipe

Version 1 processing order is EXIF orientation / RGBA normalization, horizontal
and vertical flips, rotation with expanded transparent bounds, saturation, blur,
opacity, then crop. The order is fixed, not determined by control interaction.

- Rotation: clockwise degrees from -180 to 180, 0.1-degree input; neutral 0.
- Flip flags: booleans, initially false.
- Saturation: factor 0 to 2, displayed as 0 to 200 percent; neutral 1.
- Blur: Gaussian radius 0 to 20 source pixels; neutral 0.
- Opacity: factor 0 to 1, displayed as 0 to 100 percent; neutral 1. Multiply the
  existing alpha, preserving transparency rather than replacing it.
- Crop: optional integer half-open `[left, top, right, bottom]` in the full
  transformed raster; absent means full image. Reject empty/outside rectangles,
  booleans masquerading as numbers, unknown fields and nonfinite/out-of-range
  values. No output rescaling or matte flattening.
- Use alpha-aware resampling/blur to avoid dark fringes. Neutral operations must
  preserve oriented source RGBA pixels; output is lossless PNG with transparency.
- Accept the Inventory raster formats PNG/JPEG/WEBP/GIF. Animated sources use
  their first frame with a visible still-image notice. Reject unreadable inputs.
  Bound encoded input and output to 32 MiB and source/transformed rasters to
  32 million pixels before expensive allocation; report unsupported size locally.

Preview and Save use the same transformation function. The browser receives the
full transformed raster, mounts the shared crop component on it, and previews the
exact crop of those pixels. Save runs the same transforms and integer crop.
Changing rotation or either flip resets crop to full image with a visible notice;
color/blur/opacity changes preserve crop. This avoids an ambiguous remapping of
crop coordinates when geometry changes.

### Shared browser component and Narrative adapter

Add `zet/web/static/image_editor.js` with a focused `ZetImageEditor.open` contract:
captured universe, source selector, default label, owner-alive predicate and
on-saved callback. It owns the dialog, recipe, preview requests, save state and
cleanup. Persistence and reference policy remain backend/workflow-owned.

Extend `ZetImageCropEditor.mount` only with caller-provided accessible source text
and any strictly necessary presentation option. Preserve its existing defaults
and return contract for Identity Keys. Reuse its canvas/coordinates and disposal;
do not fold whole-image transformations into the Identity Key service.

Use shared CSS tokens and a scoped editor stylesheet loaded in `index.html`.
Large stage plus compact control panel on desktop; stack controls on narrow
screens with reachable actions and no horizontal overflow. Show a checkerboard
for transparency. The component can own its dialog DOM, leaving Narrative's
existing assembly/backdrop dialog lifecycle independent.

Debounce whole-image preview requests by about 200 ms, abort superseded requests,
and reject late responses by invocation/recipe generation and captured universe.
Revoke object URLs and dispose crop controllers on replacement/close. Save waits
for the latest valid preview, disables duplicate submissions and keeps the draft
on failure. Distinguish an unknown save outcome from a definite rejection; retry
with the retained UUID. No polling or background render/provider calls.

The Narrative adapter changes only the live `elementDraft` on success, then uses
the existing element save route. Preserve appearance/name/type/role/study form
state and ignore callbacks after route, universe, reference or draft replacement.
Do not add an automatic scene save or a second element-reference resolver.

## Impact, invariants and documentation

Production ownership is limited to the new service/router/component and their
composition points in `zet/app.py`, `zet/web/app.py`, `index.html`,
`image_crop_editor.js`, `narrative.js` and scoped styles. Narrative service,
prompt and generation code should change only if a demonstrated integration gap
requires it; existing concrete asset bindings already meet the planned contract.

No Narrative schema migration, element fields or catalog schema version change
is planned. Existing records and old jobs continue to load unchanged. All new
routes and browser fetches carry explicit captured-universe context. Keep catalog
authority, usage-aware element writes, ordered inputs, job attempt fencing and
finished-image selection/lock rules. Source differences on completed images stay
advisory under ADR 0045; do not use this feature to add lineage scans or blockers.

After implementation update only the affected owners:
[Narrative](../../Docs/COMPONENTS/NARRATIVE.md),
[Library](../../Docs/COMPONENTS/LIBRARY.md),
[Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md),
[data model](../../Docs/DATA_MODEL.md) for recipe provenance,
[code map](../../Docs/CODE_MAP.md), and observed checks in
[Testing](../../Docs/Testing.md). Add a short ADR for the shared raster recipe and
copy/binding semantics. The overall architecture and invariant documents were
consulted; update them only if the implemented design changes their contracts.

## Luna-sized implementation packets

Packets are sequential units of work for one agent. They do not authorize
delegation. Shared recipe, coordinates, persistence and binding semantics above
are authoritative across packets.

### WP1 - Source admission and canonical raster transforms

- Dependencies: plan approval.
- Files/interfaces: new `zet/services/image_edit_service.py`; `source` admission,
  recipe normalization and one pure raster transformation path.
- Work: implement verified source reads, size/type limits, recipe validation,
  alpha-preserving transforms and crop; keep catalog writes for WP2.
- Acceptance: representative asymmetric RGBA image gives the specified orientation,
  dimensions, crop and alpha; identity recipe preserves pixels; malformed recipes
  and changed/foreign sources fail without writes.
- Validation observed: disposable `python3 -B
  test-results/issue-210/check_image_editor.py` using temporary source bytes;
  RGBA identity, flips, rotation bounds, opacity, crop and changed-source checks.
  A separate transparent-edge check exercised rotation and blur.
- Status: complete. Isolated checks covered source admission, limits, recipe
  identity, flips, expanded rotation, opacity, crop and transparent-edge handling.

### WP2 - Edited-copy publication and HTTP boundary

- Dependencies: WP1.
- Files/interfaces: `image_edit_service.py`, `zet/app.py`, new
  `zet/web/image_edit_router.py`, `zet/web/app.py`; proposed routes above.
- Work: inject the bound library/indexed import, implement preview and copy save,
  provenance and UUID replay, map conflicts and validation errors through HTTP.
- Acceptance: one save imports independent PNG bytes and provenance; same UUID
  returns that item; a different explicit save creates another. Source/catalog
  locks/aliases stay unchanged. Preview has no durable effects. Missing/conflicting
  universe, invalid source or failed import produces no committed partial result.
- Validation observed: disposable service checks exercised independent PNG save,
  provenance and UUID replay; the browser flow exercised the source, preview and
  copy HTTP routes against the isolated E2E library.
- Status: complete. The production transport routes were exercised by the
  disposable browser flow; the saved asset carries verified recipe/source
  provenance and UUID replay returns the same copy.

### WP3 - Reusable compact editor UI

- Dependencies: WP2.
- Files/interfaces: new `image_editor.js` and scoped stylesheet,
  `image_crop_editor.js`, `zet/web/templates/index.html`.
- Work: reusable dialog, all controls, transformed/cropped preview, geometry reset
  notice, transparency, keyboard labels, local status, Reset/Cancel/Save and
  request/draft lifetime fences. Generalize only crop alternative text as needed.
- Acceptance: screenshot-guided layout works at desktop and 600px; preview and
  final PNG agree; crop is operable by handles and numeric fields. Cancel/Reset,
  rapid slider changes, failed Save and delayed preview do not lose the draft or
  install a stale result. Identity Key crop behavior remains unchanged.
- Validation observed: `node --check` for both editor scripts; disposable
  Playwright flow with desktop/600 px screenshots and no horizontal overflow;
  the existing Character source-consumption scenario passed in the full baseline.
- Status: complete. Desktop and 600 px Chromium screenshots were inspected; the
  editor fit both widths without horizontal overflow. Identity Key's existing
  crop consumer passed the maintained source-consumption scenario.

### WP4 - Narrative element reference integration

- Dependencies: WP3.
- Files/interfaces: `narrative.js` element form, reference choice/import/remove
  handlers and save submission; `narrative.css` only for adapter-specific layout.
  Existing `save_element`, `element_asset` and `references` remain domain owners.
- Work: add thumbnail/Modify action, pass draft concrete/logical selector to the
  shared editor, install saved copy only into the still-current draft, clear its
  logical key, and explain the two explicit saves and outer-Cancel behavior.
- Acceptance: saved and new elements work; appearance and other fields survive;
  Save element/reload points at the new asset. Every assigned subscene sees it,
  unrelated elements do not. New requests freeze edited bytes in existing order;
  older Retry retains old bytes. Existing prompt staleness requires the usual
  prompt save/update; a representative selected/locked completed image remains
  selectable/lockable with its original prompt and production record intact.
- Validation observed: disposable browser flow saved a concrete edited reference
  and committed it through **Save element**. Existing Narrative authoring,
  generation/retry, finishing and Inventory scenarios passed in the maintained
  baseline. Multi-subscene frozen-byte replay was not separately exercised.
- Status: complete. The browser flow edited a saved element reference, saved the
  Inventory copy, committed **Save element**, and confirmed the element resolves
  the new concrete asset. The existing Narrative and finishing scenarios passed.

### WP5 - Documentation, final validation and review handoff

- Dependencies: WP4.
- Files/interfaces: documentation owners listed above and this plan.
- Work: document actual controls, recipe/provenance and copy/binding lifetime;
  record results/limitations, review final diff and archive the completed plan.
  On implementation authorization, commit/push, open/update a draft PR and apply
  the existing review workflow. Do not close the issue at PR creation.
- Acceptance: implementation and validation evidence cover the issue's full
  requested task; no new dependency, permanent scenario, live render or source
  library modification. Review-ready result includes remaining limitations.
- Validation: full existing `npm.cmd run test:e2e`, changed Python AST/JavaScript
  syntax checks and `git diff --check`, serial with other worktrees.
- Status: complete. Documentation, full approved regression validation and review
  handoff are recorded below.

## Validation strategy and coverage gaps

Follow [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).
Prepare this worktree with the documented isolated fixture tools and verified
Python 3 environment before implementation checks. Keep `ZET_WORKER_MODE=1`.

| Existing check | Evidence it supplies | New behavior it does not prove |
| --- | --- | --- |
| `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative authoring\|narrative interview"` | S1 appearance save/reload and seeded reference display; S3 prepared render, retry prompt/seed/dimensions and assembly | Raster edits, exact new/old reference bytes and two-subscene propagation |
| `npm.cmd run test:e2e -- workflow-narrative-finishing.spec.mjs` | Surrounding finished-image/assembly workflow | New editor lifecycle or arbitrary-angle alpha fidelity |
| `npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs` | Existing Identity Key/source/publication workflow around the shared crop consumer | Pointer rectangle behavior and every source format |
| `npm.cmd run test:e2e -- workflow-inventory-edit.spec.mjs` | Inventory metadata editing preserves bytes and logical aliases | This issue's new pixel-copy action; despite its name, it edits metadata |
| `npm.cmd run test:e2e` | Approved twenty-scenario isolated regression baseline | Creative-quality judgment, physical touch and deployed Test acceptance |

Disposable pixel, service and browser checks used temporary images and prepared
responses; they were removed after validation. The browser journey verifies real
HTTP preview/copy routes and the two explicit saves. Screenshots cover desktop and
600 px layout. The full approved baseline covers adjacent Narrative, Inventory,
finishing, Identity Key/source and candidate workflows. No live Narrative check
was needed. Test deployment is not a planned acceptance gate and requires a later
explicit request.

## Risks and alternatives

- Large previews can be expensive. Bound pixels/bytes, serialize/debounce active
  previews and cancel/ignore superseded work; avoid a second browser rendering
  algorithm that could disagree with Save. Measure normal 1024-4096px inputs in
  disposable validation. If full-resolution preview is impractical, stop and
  revise the shared preview/coordinate design before implementing another path.
- Arbitrary rotation creates transparent corners and crop coordinates change.
  Expanded bounds and the explicit geometry-reset notice make this observable.
  Alpha-aware operations require pixel checks beyond the maintained suite.
- An edited logical reference becomes a concrete copy. This deliberately freezes
  the chosen appearance; later costume publication does not replace the edit.
- Copy save and element save are separate, matching existing import. An outer
  cancellation can leave a deliberately saved Inventory copy. Do not add rollback
  deletion or a cross-store transaction to hide this documented behavior.
- Existing element saves have no general optimistic revision fence. This plan
  preserves that contract and adds invocation/source fences for the new editor;
  broader concurrent authoring conflict handling is outside this issue.
- A scene-private override store would require new persistence, resolution,
  copying and usage rules. Reusing an independent Inventory asset satisfies the
  request with existing consumers and avoids those parallel implementations.

## Progress and decisions

- 2026-12-11: read issue body/comments and inspected its layout attachment; applied
  `in-progress`, established the isolated issue worktree and branch, and incorporated
  the latest `origin/main` change before implementation.
- Implemented all five packets on `codex/issue-210-image-editor`. The shared service
  owns validated raster edits and Inventory-copy receipts; the Narrative adapter
  uses the existing concrete/logical binding and Save element workflow. No new
  dependency, catalog schema, Narrative schema, permanent scenario or live render.
- Updated Narrative, Library, Dashboard UI, data model, code map, testing and ADR
  owners. No invariant or migration document needed a contract change.
- No unresolved product decisions or implementation deviations remain.

## Final results

The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios after the final
implementation changes. The focused disposable browser flow passed, including a
-12.5 degree rotation, blur, HTTP copy save, Narrative element save and concrete
asset binding. A delayed-save check confirmed recipe controls, label, Reset and
Cancel stay locked until the request outcome is known. Disposable service checks
passed identity pixels, flips, rotation, opacity, crop, preview, provenance receipt
replay and stale-source rejection. A separate transparent-edge check passed for
rotation and blur. Python AST, changed JavaScript syntax and `git diff --check`
passed. Desktop and 600 px layouts were
captured and inspected; no horizontal overflow was observed.

No live model/render or deployment was run. The disposable browser journey checked
one saved element binding; it did not replay a new job across multiple assigned
subscenes or exercise physical touch. Those paths retain existing Narrative
binding and ordered snapshot ownership. Plan and documentation are complete;
branch validation, commit, push, draft PR and issue review handoff follow.
