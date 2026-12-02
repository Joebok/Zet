# Inventory backdrop crops
Status: complete
Related request: Control Room backdrop, Space story 75c654f053a04ae8ac0d1f260d756216.

## Goal and current behavior
Allow an Inventory image to be pinned in Backdrop source and cropped locally to
the scene ratio with zoom and positioning. The existing source picker only
accepts Narrative backdrop candidates. The reported target has no source snapshot
and uses Inventory asset 2ea21d47-720a-4fbe-af02-32d3554aab27 as a scene element.

## Desired behavior
Choose an Inventory image, fit the crop to the scene ratio, zoom and drag it,
preview, and use the exact crop as a candidate without an AI request. Preserve
existing Narrative source linking and generation behavior.

## Impact and constraints
NarrativeReferenceService owns pinning and immutable bytes; narrative.js owns
the picker and crop interaction. Reuse the universe-scoped catalog and existing
source snapshot/crop schema. Inventory snapshots add asset_id and title, without
pretending to have source scene inputs. Existing snapshots and candidates remain
independent. Keep ordered reference bindings and avoid supplying the uncropped
Inventory image again through an element referencing the same asset.
Documentation owners: COMPONENTS/NARRATIVE.md, DATA_MODEL.md and CODE_MAP.md.
No production writes, new dependencies, permanent tests or live AI calls.

## Implementation packets
### WP1 - Pin Inventory sources
- Dependencies: none.
- Files: narrative_reference_service.py, narrative_scene_service.py,
  narrative_prompt_service.py.
- Work: accept an asset_id through the existing attach action; copy validated
  bytes into target-owned sources; support explicit Inventory refresh; preserve
  Narrative sources. Deduplicate the same Inventory source in render/text bindings.
- Acceptance: source bytes and crop survive reload and original source changes;
  invalid/foreign IDs fail through the existing HTTP error contract.
- Validation: disposable isolated API checks, existing Narrative E2E.
- Status: complete.

### WP2 - Expose Inventory and ratio crop controls
- Dependencies: WP1.
- Files: narrative.js.
- Work: shared Inventory picker in Backdrop source; appropriate source labels
  and actions; fit-to-ratio and zoom controls alongside existing drag/coordinates.
- Acceptance: Inventory sources expose the existing preview/local reuse actions;
  fit/zoom preserves source bounds and uses integer source pixels.
- Validation: node --check; disposable browser journey.
- Status: complete.

### WP3 - Verify and document
- Dependencies: WP1, WP2.
- Files: Docs/COMPONENTS/NARRATIVE.md, Docs/DATA_MODEL.md, Docs/CODE_MAP.md,
  this plan.
- Work: document additive snapshot identity and user controls; record checks;
  review final diff and archive this plan.
- Acceptance: relevant approved E2E and disposable checks pass.
- Validation: npm.cmd run test:e2e -- --grep "library and narrative|narrative interview";
  git diff --check.
- Status: complete.

## Progress and decisions
- Verified reported target with a read-only production API request. No source
  snapshot is attached; its scene element points at an existing Inventory image.
- Exact crops retain original pixels and quality. No automatic upscaling.
- Inventory pins retain the saved prompt; Narrative-source pinning shares the
  existing snapshot writer. No migration or new serialization fields for zoom.
- Initial full-image crop enable fits to the scene ratio. Re-enabling a saved
  smaller region preserves it. Corner resizing retains the current ratio.
- The disposable browser harness initially needed explicit scrolling and scoped
  expansion of the outer Preparation panel after reload. Those harness failures
  were corrected; they did not require production layout changes.

## Final results
- Updated the Narrative reference, scene and prompt services and narrative.js.
  Backdrop source accepts Inventory images, scene-ratio fit/zoom and local exact
  crop reuse. The same Inventory image is not supplied again through an element
  in reference mode. Existing Narrative source attachment remains supported.
- Updated COMPONENTS/NARRATIVE.md, DATA_MODEL.md and CODE_MAP.md.
- `npm.cmd run test:e2e -- --grep "disposable Inventory backdrop|library and narrative|narrative interview"`:
  three passed in 36.1 seconds (two approved scenarios and one disposable check).
- Final disposable rerun after preserving crops across No/Yes toggles: one passed
  in 11.1 seconds. Verified Inventory selection; invalid IDs and non-backdrop
  rejection; fit, zoom, pan and ratio-preserving resize; exact preview/candidate
  byte equality; reload; reference and prompt deduplication; same-size refresh;
  original-byte independence; failed-refresh preservation; changed-size reset;
  existing Narrative source linking and completed-candidate preservation.
- JavaScript syntax, Python AST parsing and `git diff --check` passed. Final diff
  reviewed; temporary browser test removed. No permanent coverage or dependencies
  added. Browser crop screenshot inspected at 1280x720; physical touch unverified.
- No live AI calls, production writes or deployment performed. The live link was
  read only to verify the reported configuration.

## Follow-up: existing Chrome tab loads the previous module
- The user's Chrome tab displayed production revision `dd83f3d0`, but its
  Sources panel showed the previous `sourcePanelHtml` without the Inventory
  button. A direct server read of the same module URL included the new button.
  The unchanged import URL was
  `/static/narrative.js?v=20261127-shared-image-controls`; page query changes do
  not change that imported resource's URL.
- Changed the Narrative import in `zet.js` and the `zet.js` script URL in
  `index.html` to `v=20261201-inventory-backdrop-crops`. This gives both the
  module and its loader a new resource identity.
- `node --check zet/web/static/zet.js`, `git diff --check`, and
  `npm.cmd run test:e2e -- --grep "library and narrative"` passed (one approved
  scenario, 12.3 seconds including setup). Reviewed the two-line code diff.
- This follow-up is local and awaits release delivery. Its effect in the user's
  existing production tab remains unverified until deployed.
