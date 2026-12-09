# Identity Key visual crop editor

Status: complete - implementation and isolated validation complete; review handoff
Related issue: [Zet #195 - Improved Identity Keys](https://github.com/Joebok/Zet/issues/195)
Acceptance input: [Joe's workflow requirements](https://github.com/Joebok/Zet/issues/195#issuecomment-7562273031)
Planning date: 2026-12-09
Branch: `codex/issue-195-identity-key-editor`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-195/Zet`
Inspected base: `dfe1551a` (`origin/main` fetched for this plan)

## Goal

Make creating and updating an Identity Key straightforward: choose a source,
draw and adjust its crop rectangle, name it, and deliberately save it. Existing
keys reopen with their actual saved source and rectangle. Updating requires
unlocking first. Create and edit have visibly different modes and actions.

Preserve the existing explicit publication lifecycle: Save/Update persists the
named crop in Identity Keys; Lock publishes it to Inventory using the existing
name and stable item binding. Unlock archives that publication, Update changes
the private saved crop, and Lock restores the same Inventory item with the new
crop. State this next to the save action so there is no ambiguity about when
Inventory changes. No automatic relocking or silent publication.

Scope excludes uploads and arbitrary Inventory source browsing, changes to
Turnaround partial crops, Narrative crop policy, retired asset workflows,
generated images, library migration, permanent tests, and deployment.

## Current behavior and causes

- [IdentityKeyService](../../zet/services/identity_key_service.py) resolves every
  preview/save through `LocalAssetSourceService.get_category_source`. It uses
  `CharacterGridService.crop_identity_image` for an automatic character-width,
  top-percentage crop. Saved records already contain source path/hash/Inventory
  ID, `crop_box`, analysis path, and an immutable crop revision path.
- [The browser controller](../../zet/web/static/zet.js), particularly
  `renderIdentityKeyUpdate`, treats saved `source_local_key` as a category after
  stripping `final:`. Current container sources save `inventory:<asset-id>`,
  whereas picker option values are category keys. Consequently the saved source
  does not match and edit actions can become disabled. The service also expects
  a category, so simply enabling those buttons would not fix round trips.
- Changing the source only changes state/buttons; it does not immediately stage
  that image. The preview response then rerenders an existing saved record,
  which can restore its old label and percentage over unsaved changes.
- `Create Identity Key` generates a temporary preview; `Save Identity Key`
  persists a crop. Neither name explains that distinction. The list has no
  explicit New action and Update remains enabled on published keys.
- The save service intentionally republishes locked edits today. This conflicts
  with #195's unlock-before-update requirement. Deletion already requires unlock.
- [The model](../../zet/models/identity_key.py) and
  [repository](../../zet/repositories/identity_key_repository.py) preserve old
  percentage records and pending-publication receipts. Legacy crop coordinates
  describe the analyzed/scaled image. The current single-image default scale is
  1, but compatibility must use recorded analysis rather than assume that for
  every saved record.
- [LocalAssetSourceService](../../zet/services/local_asset_source_service.py)
  already owns category selection and saved Inventory source resolution through
  `get_source`. Saved Inventory sources can survive upstream unlock. Reuse it;
  do not implement an independent source catalog or change category semantics
  for other consumers.
- [Inventory publication](../../zet/services/entity_library_service.py),
  `publish_identity_key`/`unpublish_identity_key`, owns stable identity, label,
  provenance and reference activation. [ADR 0048](../../Docs/DECISIONS/0048-identity-key-publication.md)
  describes the current contract, including the locked-edit behavior being
  superseded here.
- Existing crop interactions were inspected: fullscreen clipboard snipping in
  `zet.js`, and Narrative backdrop move/ratio-resize in
  [narrative.js](../../zet/web/static/narrative.js). Neither is a reusable free
  rectangle editor. Use their image-relative pointer mapping and capture
  patterns, but keep their distinct clipboard and scene policies intact.

## Desired behavior and acceptance

1. **New Identity Key** opens an empty editor titled **New Identity Key**.
   Selecting an eligible locked local source immediately displays it. Draw a
   rectangle in any direction, move it, resize its edges/corners freely, and see
   the exact crop preview. No fixed aspect ratio or automatic character trimming.
2. **Save Identity Key** is the sole primary persistence action in create mode.
   It requires a source, nonempty name, and positive in-bounds crop. One click
   creates one saved key. The list and editor show the saved result. Preview is
   local and immediate; no confusing second Create button is needed.
3. **Update** on an unlocked list item opens **Edit Identity Key: <name>**, stages
   its saved source and rectangle, and labels the primary action **Update Identity
   Key**. Change name, crop, source, or any combination, retaining the same key ID.
4. Source replacement retains the edited name and key ID, immediately loads the
   replacement image, and resets the rectangle to its full bounds. The previous
   rectangle is never silently applied to different source dimensions. Cancel
   leaves the persisted record untouched.
5. A locked key has an unavailable Update action with an unlock explanation.
   Row/keyboard activation can show a read-only saved preview but cannot bypass
   that restriction. The service rechecks lock state under the existing phase
   write lock before writing crop files or metadata, including a stale tab that
   was opened before another tab locked the key.
6. Lock/Unlock remain clearly distinct from saving. Lock publishes the saved
   crop and name as `<Character> <Phase> IDKEY <label>`. Unlock, edit, save, and
   relock preserve the Inventory asset ID and logical reference. Failed updates
   preserve the preceding saved record and publication.
7. Opening a key never silently switches it to the current category lock. If its
   original source is unavailable, retain the saved crop preview and show a clear
   replacement-source action. Do not regenerate a crop or block use/relocking of
   the already saved image merely because upstream selection changed.
8. Edits survive image loading and responsive resizing. Dirty editor navigation
   offers discard/cancel. Pending saves prevent duplicate activation; failures
   retain the draft with nearby error feedback. Late source loads/responses
   cannot apply to another key, character, phase, or universe.
9. Desktop and compact layouts keep source, rectangle, name and primary action
   usable. Pointer capture supports mouse/touch; labeled pixel coordinates offer
   a keyboard-accessible adjustment path. Client preview and saved PNG use the
   same integer pixel bounds and preserve alpha.

## Architecture and interfaces

The Identity Key service owns source eligibility, crop validation, revision
creation, lock protection and persistence. FastAPI and `ZetApp` only transport
those actions. Browser code owns draft state, image interaction and local preview.
The existing catalog remains the authority for publication and locking.

- Extend preview/save through `ZetApp` and existing Identity Key endpoints with
  `crop_box: [left, top, right, bottom]`, integer original-image pixel coordinates
  with exclusive right/bottom. Explicit rectangles must be inside decoded source
  bounds with positive area. Reject booleans, nonfinite/fractional values,
  malformed lists and outside rectangles server-side; do not silently clamp a
  tampered request. Drag calculations clamp before submission.
- Add a focused editor-data endpoint under
  `GET /api/identity-keys/{identity_key_id}/editor`, backed by the service. It
  returns the saved record version, scoped source descriptor/dimensions,
  normalized rectangle and availability notice. For a saved source, the server
  resolves the record's stored identity, never a client-supplied file path.
- New selections continue to use the existing current category source picker,
  but the browser captures its resolved stable `source_key` and image identity
  for preview/save. Extend the service source resolver to accept category keys
  for old callers and stable keys only after matching an eligible current source
  or the existing key's own saved source. Do not turn `get_source`'s historical
  fallback into unrestricted admission of arbitrary old images for new keys.
- Rectangle saves carry the displayed source hash and dimensions, and updates
  carry the record's `expected_updated_at`. Recheck them before writing; reject
  changed source bytes or concurrent record edits with actionable reload feedback.
  This fences a new edit to what was displayed, without adding historical hash
  policing to finished-image selection or Lock.
- Keep the percentage request path working for existing callers. Rectangle
  cropping uses Pillow in the existing service crop path, original pixels,
  fresh revision files, and the existing atomic writer. It bypasses character
  detection/scaling. Do not modify Turnaround's automatic crop implementation.
- Add backward-compatible `crop_mode` (`percent` default for absent fields,
  `rectangle` for new saves) and `source_image_size` metadata to `IdentityKey`.
  Existing required fields remain readable; `crop_percent` is compatibility
  metadata for rectangle records and never controls their geometry. Save the
  normalized rectangle/dimensions/mode in analysis and Inventory provenance.
  No bulk rewrite or schema-version reset. Preserve pending receipt reads.
- For old percentage records, restore their recorded `crop_box`; map from
  recorded scaled dimensions to original pixels if needed. If the box is absent,
  derive it using the existing percentage routine against the verified saved
  source in a disposable preview location. If reliable restoration is impossible,
  show the existing crop and require a deliberate new rectangle/source, rather
  than presenting invented coordinates as the old crop.
- A small `image_crop_editor.js` presentation module owns drawing, moving,
  free resizing, coordinate fields and local preview. Its interface takes an
  image, initial pixel box and change callback, and exposes disposal. Identity
  Key draft state remains in the existing controller. Do not copy Narrative
  persistence or introduce a general editor framework. No new dependency.

## Impact and constraints

Primary implementation files: `zet/services/identity_key_service.py`,
`zet/models/identity_key.py`, `zet/repositories/identity_key_repository.py`,
`zet/services/entity_library_service.py` (provenance only), `zet/app.py`,
`zet/web/app.py`, `zet/web/static/zet.js`, `zet/web/static/image_crop_editor.js`,
`zet/web/static/zet.css`, and `zet/web/templates/index.html`.

Reuse `LocalAssetSourceService` without changing shared resolution semantics.
Related consumers inspected: `image_catalog_service.py`,
`story_reference_service.py`, `story_service.py`, and `expression_service.py`.
They keep using the saved key ID/image; no caller migration or reactivation of
retired Expressions is required. Turnarounds retain their percentage contract.

Documentation owners: Local Characters for workflow; Data Model for rectangle
metadata and source identity; Dashboard UI for editor behavior; Code Map for the
new significant entry point; ADR 0048 for publication. Add a short superseding
ADR for unlock-before-edit and saved-source restoration, linking rather than
duplicating the original publication contract. Record observed validation in
Testing. Preserve universe isolation, immutable saved bytes, stable references,
catalog authority, receipt compatibility and finished-image policy in ADR 0045.

No live/test writes, AI calls, downtime work, new packages, permanent scenarios,
or deployment. Keep `ZET_WORKER_MODE=1`. Joe approved implementation through
review handoff with `Go go go`. No delegation is authorized.

## Luna sized implementation packets

### WP1 - Service crop and saved-source contract

- Dependencies: approved plan.
- Files/interfaces: model/repository, IdentityKeyService, provenance in
  EntityLibraryService; existing local source and atomic write helpers.
- Work: add compatible metadata; resolve exact saved sources; restore legacy
  boxes; share rectangle validation/crop behavior between preview and save;
  check source and record versions; reject locked edits under the phase lock.
  Retain old receipt reads and stable lock/unlock publication paths.
- Acceptance: exact source pixels are saved without auto-trimming; legacy
  percentage callers work; locked/stale/foreign requests make no saved changes;
  unavailable upstream does not invalidate the saved crop or its publication.
- Validation: disposable isolated service checks under
  `test-results/issue-195/`, including pixel/alpha comparisons, legacy reopen,
  invalid crop rejection, stale edits and unlock/update/relock identity.
- Status: complete.

### WP2 - Transport the authoritative editor state

- Dependencies: WP1.
- Files/interfaces: `zet/app.py`, `zet/web/app.py`; existing scoped endpoints and
  new editor-data route described above.
- Work: expose service editor data; forward crop/source/version inputs without
  implementing web-layer resolution or crop rules; preserve percentage callers.
- Acceptance: API round trip identifies the saved image and exact rectangle;
  changing current category selection does not change a reopened key's source;
  direct locked or cross-universe requests fail safely.
- Validation: disposable fixture API checks; then
  `npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs`.
- Status: complete.

### WP3 - Interactive rectangle control

- Dependencies: WP1 pixel contract; independent of HTTP wiring.
- Files/interfaces: `image_crop_editor.js`, focused styles in `zet.css`, script
  inclusion in `index.html`.
- Work: implement draw in either direction, move, free edge/corner resize,
  boundary clamping, exact coordinate inputs, alpha-preserving local preview,
  image-load/resize synchronization and event disposal.
- Acceptance: preview bounds stay identical at original and scaled display
  sizes; mouse/pointer and keyboard edits agree; loading or disposing a different
  image cannot mutate the old rectangle.
- Validation: disposable browser checks with known-color/transparent fixture
  images at desktop and compact widths; inspect screenshots and pixel output;
  `node --check zet/web/static/image_crop_editor.js`.
- Status: complete.

### WP4 - Clear create, edit and locked-review workflows

- Dependencies: WP2 and WP3.
- Files/interfaces: Identity Key controller in `zet.js`, Identity Key markup in
  `index.html`, focused layout in `zet.css`.
- Work: explicit New/Create/Edit/Read-only state; one Save or Update action;
  immediate source staging and local preview; saved-source option distinct from
  replacement categories; discard/cancel behavior; locked Update explanation;
  mutation feedback and owner/version fencing. Refresh lock changes in both
  list and open editor. Remove the misleading Create-preview action.
- Acceptance: complete the nine user-visible requirements above, including
  name-only edits, source-and-crop replacement, late source loads, and switching
  keys/scopes without carrying draft state into another owner.
- Validation: disposable Chromium create/save/reopen/edit/lock/unlock/relock
  journey against isolated fixtures; inspect desktop and compact screenshots;
  `node --check zet/web/static/zet.js`.
- Status: complete.

### WP5 - Regression, documentation and review handoff

- Dependencies: WP1-WP4.
- Files/interfaces: affected documentation owners listed above and this plan.
- Work: run approved baseline, review callers and final diff, record actual
  results/limitations, complete and archive plan, then commit/push and open a
  draft PR when implementation is authorized through delivery.
- Acceptance: existing source-consumption, Inventory and Narrative tasks remain
  valid; no permanent test/dependency or unrelated change; report any gaps.
- Validation: `npm.cmd run test:e2e`, `git diff --check`, relevant JS syntax and
  Python compile checks. Run tests serially across worktrees. No live check.
- Status: complete.

## Validation and known gaps

The maintained `workflow-character-source-consumption.spec.mjs` verifies
percentage key creation, locking, Inventory source identity and retained output
after upstream unlock. It does not exercise the existing-key editor, drag
geometry, locked-update rejection, or unlock/update/relock. Use disposable
service/API/browser checks for those named contracts; this plan does not request
new maintained scenarios. The full baseline supplies regression coverage for
related character, Inventory and Narrative consumers.

Planning validation: source/caller and approved-test inspection only. No runtime
or E2E validation has been performed for the proposed behavior. Documentation
checks passed for all relative links, prohibited dash characters and the five
work packets. `git diff --check` passed before publication. No application code
or maintained tests were changed.

## Risks, alternatives and decisions

- A replacement category may acquire a different lock while the editor is open.
  Bind the displayed source explicitly; never recrop silently from the new lock.
- Old records may lack a usable original source or analysis. Preserve their
  finished crop, explain what cannot be restored, and require an explicit source
  choice before changing pixels. Do not inspect/rewrite the whole library.
- Existing locked-edit transactions and pending receipts remain readable even
  though new edits require unlock. Do not delete their compatibility code as
  unrelated cleanup.
- Existing browser crop tools share geometry concepts but have different
  interactions and persistence policies. This bounded editor avoids refactoring
  Narrative or clipboard snipping merely to share a few pointer calculations.
- Explicit Save then Lock follows the current publication contract. Combining
  those actions would be a product change and is excluded from this plan.

## Progress and review gate

- Issue marked `in-progress` when planning began. No retained worker claim for
  #195 or existing #195 branch/PR was found; unrelated retained worker ownership
  was left untouched.
- Created and attached the isolated issue worktree from fetched `origin/main`;
  verified root and branch before the first plan write.
- The plan was published on the issue branch and linked from #195 for approval.
  Joe approved implementation through review handoff with `Go go go`; approval
  labels were removed and the issue returned to `in-progress`.
- All five implementation packets are complete. Merge and deployment retain
  their separate approval boundaries. No Test acceptance run was requested.

## Final results

Implemented exact rectangle cropping and the New/Edit/Read-only workflow, restored
saved sources, enforced unlock-before-edit, and retained stable explicit Inventory
publication. Updated Local Characters, Data Model, Dashboard UI, Code Map, Testing
and ADR 0081; ADR 0048 links its superseding locked-edit decision.

- `npm.cmd run test:e2e` passed all 20 approved scenarios (2.3 minutes). A final
  clean-commit baseline is run again before PR delivery.
- Disposable service and browser checks passed; artifacts/scripts remain ignored
  under `test-results/issue-195/`. Desktop and 600px screenshots were inspected.
- JavaScript syntax, Python compilation, documentation links and diff whitespace
  checks passed. No maintained tests, dependencies or normal library data changed.
- Explicit editor universe binding and a delayed cross-universe response check
  were added during final review. Source requests and callback ownership include
  the universe even when character/phase names match.
- No live model, physical touch-device or deployed Test acceptance was performed.
  Ready for Joe's PR review; an authorized Test deployment is the recommended
  next product acceptance step.

### Implementation observations (2026-12-09)

- Saved sources use the record's own validated source path and metadata. This
  preserves the recorded pixels instead of following an Inventory item that may
  now point to replacement bytes. Current-source admission continues through
  LocalAssetSourceService; no shared resolver behavior was changed.
- Defaults in the extended dataclass already provide compatible repository
  loading, so IdentityKeyRepository required no implementation change. Its
  pending-publication receipt reader is preserved.
- Browser checks caught and repaired a source-load/name-edit race by freezing
  editor controls during loading. Read-only reopen/unlock also restores the
  attached local preview. Compact screenshots prompted a bounded table wrap and
  editor-first layout, avoiding clipped controls and nested review scrolling.
- Existing source-consumption scenario passed (1 test, 10.2 seconds). Disposable
  service checks passed exact RGBA pixels, invalid/stale requests, legacy reads
  and missing-box restoration, immutable revisions and relock after source loss.
  Disposable browser checks passed drawing in reverse, move/free resize, source
  replacement, save/reopen, locked rejection, same-item relock, navigation Cancel
  and failed-save draft retention at desktop/600px widths.
