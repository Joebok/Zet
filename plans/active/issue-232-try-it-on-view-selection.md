# Fitting Room Dressing settings and Try it on view selection

**Status** Active, awaiting approval

**Issues** [Zet #232](https://github.com/Joebok/Zet/issues/232) and [Zet #233](https://github.com/Joebok/Zet/issues/233)

**Delivery** One plan, the existing `codex/issue-232-try-it-on-view-selection` worktree, and one PR closing both issues. Base `63d33ea14c9acc2c4d6d1de4a17b761285e54459`.

## Goal

Give each test fit the same per-view Costume Dressing options as its Original workspace. Use the fit's settings to determine which views Try it on needs, what Resume must revisit, and which settings promotion copies with the template.

## Current behavior

- Original settings live in `container.sources.dressing_settings` on the specific costume or costume-plus-outerwear container. [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py) validates the per-view settings and already resolves selected references in the owning board, including a non-FRONT reference or no dressed reference. The three modes share the existing compiler and ordered input contract.
- [The Fitting Room dialog](../../zet/web/static/fitting_room.js) offers two modes, sources defaults from Original, and sends FRONT for every reference. The service substitutes FRONT again and converts the no-reference mode. Checking FRONT refills all eight checkboxes. The backend rejects FRONT subsets at launch and expands dispatch to all eight again in the runner. The private board page already shows the fit's candidates and submitted prompts.
- [FittingRoomService](../../zet/services/fitting_room_service.py) persists the attempt's chosen views, recipe, template snapshot and FRONT winner. Resume checks that snapshot and the saved FRONT selection, then skips `completed_views`. A cleared view can still appear complete in that list. Promotion previews Original image effects and promotes the private template, then optionally clears Original through the existing Inventory protections. It currently omits Dressing settings.

## Design and acceptance

- Store one effective recipe per named fit in its private container's existing Dressing settings. A new fit copies Original's effective settings or the chosen parent fit's settings. Existing fits resolve their defaults from recorded attempt settings where available, then Original and the shared defaults. Materialize the recipe on the first settings write or new run. Reading or promoting a legacy fit requires no bulk migration. Keep FRONT's fixed Assembly/base-costume behavior. In both fit surfaces, use the same three named modes and non-self reference choices as Original. Disable reference choice in no-reference mode.
- The Try it on dialog opens with all views checked. Selecting a view includes its direct and transitive dressed references. With the default recipe, selecting BACK from empty yields FRONT and BACK. If BACK references LEFT PROFILE and LEFT PROFILE uses FRONT, the run is FRONT, LEFT PROFILE, BACK. A no-reference BACK can run alone. Unchecking a required view also unchecks its dependents and leaves unrelated choices available. Refresh the required set when settings change. Explain missing or cyclic reference chains and disable an empty or invalid run.
- Treat settings changes as drafts until confirmed. On the fit view page, saving a changed recipe clears only that view. In Try it on, edited settings are applied for checked views as part of the run reset. Reuse the reset for views that are both edited and being regenerated. Cancel and no-op saves leave images alone. Clear affects only the private fit. Preview selected and locked images, require approval for each selected image replacement, and block replacement of locked images. Check the entire affected set before any reset side effects.
- Plan the exact set of run views on the server. Use a stable prerequisite-first order with display order to break ties. Select each prerequisite's Luna winner before rendering its dependents. A failed prerequisite blocks its dependents while independent branches can continue. Reset and render only the confirmed set. Preserve finished excluded images and their captured inputs even if a reference view is regenerated later.
- Manual Resume keeps the original template snapshot and aspect ratio. It reopens previously completed views whose recipe was edited or whose selected result was cleared, and replans dependencies for unfinished work. A usable same-fit winner can satisfy a prerequisite on Resume. Add newly required views when they lack a usable winner. Preview any expanded scope and any further clear before resuming. Keep valid completed views and compatible partial Drafts. If a pending view has Drafts tied to a replaced reference winner, require approval for any selected-image replacement when resetting that view. Unrelated completed results keep their original inputs. Process recovery continues the last persisted run intent. Legacy attempts retain their stored meaning and support verified retained FRONT where applicable.
- Promotion previews and copies the fit's exact effective per-view recipe with the private template, including when Original clearing is off. For layered fits, the existing template destination is the shared outerwear master. Recipe writes and optional clear target only the Original base-costume-plus-outerwear combination that owns the fit. Existing original and private candidates retain their submitted prompts and bindings.

## Implementation

### WP1 - Shared recipe and dependency contract

- **Dependencies** None.
- **Ownership** `zet/services/character_asset_container_service.py`, `zet/services/fitting_room_service.py`, and a focused service module for the fit dependency planner if needed.
- **Work** Reuse or extract the board's effective defaults and validation around the shared mode list. Keep validation, recipe normalization and the saved recipe shape common to the production board and fit adapter. Seed new private boards and project legacy effective settings in fit detail. Use one service planner to derive selected roots, dependencies, stable order and cycle errors for a proposed recipe and subset. Keep the existing compiler, fit-owned dressed-reference lookup and production Assembly/base admission. Remove the FRONT coercions for new fits and verify that the normalized recipe flows through prompt compilation and request provenance as well as reference selection.
- **Acceptance and validation** In a disposable service check, cover FRONT plus BACK, a non-FRONT chain with the prerequisite later in display order, no-reference BACK, a shared ancestor, a self-reference and a cycle. Confirm a child fit inherits settings and a legacy fit resolves its effective recipe. Verify ordered inputs for Rotate and both Doll-dressing modes.
- **Status** In progress.

### WP2 - Settings writes, confirmed runs and Resume

- **Dependencies** WP1.
- **Ownership** `zet/services/fitting_room_service.py`, `zet/web/fitting_room_router.py`, existing fit-board mutation and attempt state.
- **Work** Expose a read-only run/Resume preview and revision-bound settings save, with thin transport adapters. Share one private reset implementation for settings save and run launch. Check revision, exact selected effect approvals, selected image availability and locks under the fit board fence before superseding owned jobs or detaching candidates. Reject edits while a fit run is active or settling. Save recipe edits and board reset together. Preserve the existing revision, withdrawal, cleanup and late-result fences. Make recovery after the reset write safe to retry without clearing newly generated work.
- **Work** On launch, rederive the plan from the submitted settings and roots. Verify it matches the scope the operator approved before persisting and dispatching. Store the confirmed order, effective modes and prerequisite information with the private template snapshot. Use the stored scope for reset, staging, stopping and automatic recovery. When manual Resume changes the recipe or scope, reconcile saved completion with current board state and validate reusable Drafts against captured settings, template and ordered reference bindings. Persist the confirmed Resume plan before dispatch. Leave preexisting attempts readable without new metadata.
- **Acceptance and validation** Use isolated route and runner checks with controlled stage results. Confirm only approved boards clear, a prerequisite's winner feeds its dependents, an independent branch continues after a failure, and an excluded board's selection and review survive. Exercise stale revision, changed selected effect, locked candidate, and late receipt. Resume an interrupted fit after editing a completed view's mode or reference. Verify the changed view renders again, missing prerequisites are ordered correctly, compatible Drafts survive, and legacy retained-FRONT behavior still works.
- **Status** In progress.

### WP3 - Use the same fit settings on both dashboard surfaces

- **Dependencies** WP1 and WP2.
- **Ownership** `zet/web/static/fitting_room.js`, `zet/web/templates/index.html`, and existing Fitting Room styles.
- **Work** Share the mode/reference controls and labels between Try it on and the fit view page. Use server-provided dependency and effect data for confirmation. Mark auto-included prerequisites, discard stale preview responses after rapid changes, and keep errors visible within the dialog. Put the fit view settings beside the image cards and submitted prompts. Show the impact before saving or resuming.
- **Acceptance and validation** Run `node --check zet/web/static/fitting_room.js` and a disposable Playwright check that edits a recipe on the view page, sees it in Try it on, verifies FRONT plus BACK and a non-FRONT chain, then checks no-reference, cancel, approval, and a narrow-screen layout. Capture the submitted set and confirm the visible preview matches it.
- **Status** In progress.

### WP4 - Promote the recipe with the template

- **Dependencies** WP1 and WP2.
- **Ownership** The existing promotion preview and commit in `zet/services/fitting_room_service.py` and the promotion dialog in `zet/web/static/fitting_room.js`.
- **Work** Preview per-view recipe differences alongside existing image effects. Bind confirmation to the effective private recipe, private template bytes, current master and destination board revision. Under the existing template/publication and destination board fences, recheck both source and destination. Commit the Original recipe via a single revision-checked board write, including when clear is off. Extend the existing fit promotion record to retain enough phase and revision evidence to retry a partially applied template/recipe write safely. Report incomplete promotion if either write fails. Retry only when the recorded inputs still match and never overwrite a newer edit. If Original clearing was requested, preserve the existing approval and preserve-lock behavior and finish required template/recipe writes before clear. Recheck the approved effects after the recipe write.
- **Acceptance and validation** With isolated fixtures, promote a recipe with clear off and verify an Original candidate and captured inputs survive. Cover a layered fit and verify another combination keeps its own settings. Verify stale private and destination edits reject promotion. Inject interruption between the two writes and confirm safe retry or a visible conflict. Exercise the existing preserve-lock option on a representative clear.
- **Status** In progress.

## Documentation and release validation

Update [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), the [Dashboard UI guide](../../Docs/COMPONENTS/DASHBOARD_UI.md), the [data model](../../Docs/DATA_MODEL.md), and the [code map](../../Docs/CODE_MAP.md). Record the durable recipe, prerequisite and Resume decisions beside [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md). Record observed checks in [Testing](../../Docs/Testing.md).

Run the approved `npm.cmd run test:e2e` baseline and `git diff --check`. The maintained character board safety and character-to-costume scenarios cover shared board protections and Costume Dressing. The disposable checks cover the new Fitting Room behavior using worker mode and isolated fixtures. Live rendering or Test deployment requires separate authorization.

## Progress

Both issues are picked up. The combined plan was approved with “Go go go.” Recipe storage, dependency ordering, fit view settings, selected-image checks and promotion recipe copying are implemented in part. The approved 20-scenario E2E baseline and disposable planner checks passed. Resume re-planning and approval, expanded-scope preview, promotion recovery fencing and dedicated browser/API acceptance remain incomplete. Do not archive or deliver until those behaviors are implemented and validated.

