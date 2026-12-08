# Output-sized assembly editor
Status: complete - implementation and isolated evaluation; awaiting Joe's acceptance
Related issue: https://github.com/Joebok/Zet/issues/94

## Remaining implementation plan (2026-12-07)

Joe requested implementation and remaining evaluation in this chat. This is an
internal plan under that authority, with no additional implementation gate.

### Current behavior and architecture
`narrative.js:refreshSavedComposite` refreshes the Draft composite after editor
Save and on preparation entry. `assemblyHtml` presents it as `#assembly-raw`.
`narrative.css` currently gives that image 100% width. The viewport editor moves
the separate `#assembly-canvas` into a dialog. `NarrativeAssemblyService` owns
composition, normalized geometry and immutable placement snapshots. The issue
comment requests a presentation thumbnail, not reduced saved artwork resolution.

### Desired behavior and constraints
Preparation shows an aspect-preserving thumbnail, bounded to 240 by 180 CSS
pixels and constrained to available width. Save and reload show current placement.
The existing full-screen editor and output dimensions remain intact. Preserve
snapshots, selected sources and candidates. No storage/API changes, permanent
tests, dependencies, live AI calls, deployments or production data edits.

### WP4 - Bound the saved preparation preview
- Dependencies: existing WP1/WP2 implementation.
- Files: `zet/web/static/narrative.css`; presentation owner remains `#assembly-raw`.
- Work: replace full-width image sizing with bounded intrinsic/aspect-preserving
  thumbnail styling. Keep editor sizing separate.
- Acceptance: large landscape and portrait composites stay within the thumbnail
  bounds on desktop and narrow screens; the editor retains its large canvas.
- Validation: disposable browser assertions and inspected screenshots.
- Status: complete.

### WP5 - Complete focused placement acceptance
- Dependencies: WP4.
- Files/interfaces: disposable checks under ignored `test-results/`, existing
  Narrative API and `NarrativeAssemblyService` snapshot interfaces.
- Work: compare manual backdrop/group geometry, black uncovered areas and saved
  composite; reopen saved placement/snapshot; inspect narrow layout. Exercise
  Save and preparation reload without rerendering.
- Acceptance: editor/composite coordinates agree at configured dimensions;
  saved geometry survives reopening and snapshots preserve their captured inputs.
- Validation: isolated fixture server, disposable service/browser checks and
  screenshot inspection. Existing S3 covers surrounding persisted assembly flow,
  but does not establish these geometry or presentation contracts.
- Status: complete.

### WP6 - Validate and deliver
- Dependencies: WP4/WP5.
- Files: this plan, `Docs/COMPONENTS/NARRATIVE.md`, issue branch and draft PR.
- Work: run approved 20-scenario baseline and `git diff --check`, inspect final
  diff, record results, update owning documentation, archive completed plan,
  commit/push and deliver a draft PR. Keep issue open pending Joe's acceptance.
- Validation: `npm.cmd run test:e2e`; `git diff --check`; clean final revision.
- Status: complete; final validation and handoff recorded below.

### Risks and alternatives
CSS is sufficient for the preparation display size change. Downsampling
the artifact would change a production input and adds unnecessary backend work.
Record any geometry/layout defect found by WP5 and repair only within this scope.

## Goal
Keep the placement editor and raw composite aligned to the configured output size, with movable backdrop and black uncovered areas.

## Work packets
- WP1: Add manual backdrop placement to composition and reference prompts; preserve existing presets and snapshots. Validate with disposable composition checks.
- WP2: Update the browser canvas, active layer interaction, dimension refresh and text button order. Validate with an isolated browser.
- WP3: Run the approved fast baseline, syntax and diff checks; update Narrative documentation and archive this plan.

## Constraints
Preserve existing user data, pinned sources, snapshots and generated candidates. No permanent tests, live AI calls or production-library writes.

## Progress and validation

Implemented manual backdrop composition, reference geometry, active-layer editing, dimension updates and text button order. `npm.cmd run test:e2e` passed all four scenarios (42.3s). Disposable temporary-library checks passed output dimensions, black background, manual placement and reference coordinates. JavaScript and Python syntax and `git diff --check` passed. Dedicated browser placement comparison, narrow layout, snapshot/reopen and screenshot inspection remain outstanding.


## Current survey checkpoint (2026-12-06)

Historical checkpoint: focused placement acceptance remained at this date.

Current NarrativeAssemblyService has manual backdrop fit and a black output-sized canvas. Later canvas-sizing work concerns target initialization, not proof that the placement preview matches the saved composite. Remaining packet: compare editor/composite at configured dimensions, reopen a snapshot and inspect narrow layout using an isolated scene; record closure without rerendering.

## Completion and evaluation (2026-12-07)

- WP4: preparation thumbnails now preserve aspect ratio within 240 by 180 pixels
  and available width, displayed below their status. Hidden previews stay hidden.
- WP5: disposable service checks passed configured 1184 by 896 output, manual
  backdrop/group placement, black uncovered pixels, unchanged captured snapshot
  after a later edit, and byte-equivalent composition replay from frozen layers.
  Browser checks passed the same normalized coordinates, actual editor Save,
  persisted geometry on reload/reopen, six thumbnail states and no page errors.
- Narrow screenshot inspection found a pre-existing stretched canvas and squeezed
  controls. The scoped repair fits the existing large editor canvas to both stage
  dimensions using its scene ratio and wraps narrow controls. Desktop canvas
  remains about 1078 by 809 pixels. Narrow canvas retains 4:3 rather than stretching.
  This adds `narrative.js:renderPlacement` to WP5 ownership solely to supply the
  numeric ratio for CSS container sizing; storage/composition remain unchanged.
- Browser measurements: landscape 238 by 180, narrow landscape 227 by 172,
  portrait 120 by 180; source artwork remains 1184 by 896 or 832 by 1248.
- Inspected desktop preparation/editor, narrow preparation/editor and portrait
  preparation screenshots under ignored `test-results/issue94/`. Disposable
  scripts and JSON evidence remain there; no maintained tests were added.
- `npm.cmd run test:e2e` passed 20/20 (2.3 minutes) before the responsive repair.
  Final post-repair baseline and diff validation are recorded at delivery.
- `node --check zet/web/static/narrative.js` passed. Updated Narrative component
  documentation; no service ownership, data or invariant changes require an ADR.
- No real model/render, production/Test data write, merge or deployment occurred.
  Engineering work and isolated evaluation are complete. Issue #94 stays open:
  Joe must confirm acceptance, then its accepted date can be recorded on the
  project. Test deployment is available upon explicit authorization.
