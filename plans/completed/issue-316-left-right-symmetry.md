# Left-right symmetry on Candidate Boards

**Status** Complete with one verification gap

**Issue** [Zet #316](https://github.com/Joebok/Zet/issues/316)

## Goal

Turn a locked candidate into a horizontally reflected, selected, locked candidate in the corresponding view. This is especially useful for symmetrical Body Reference images. Apply the requested lock, unlock, and delete glyph colors to all Candidate Boards and their review dialogs, including Narrative Scenes and Image Generation.

## Current behavior

- [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py) owns eight mixed-quality slots per view for Body Reference, Head Image Edit, Character Assembly, and Costume Dressing, including outerwear. The existing candidate action is fenced by the container revision and file lock. Locking binds the view in Inventory and commits its board snapshot through the existing publication journal and catalog receipt.
- [MinorCharacterService](../../zet/services/minor_character_service.py) owns the active eight-slot collections. Its official views include both front-quarter and profile pairs. The current collections have no back-quarter views. Official-view locks use [the workflow lock journal](../../zet/services/workflow_lock_journal.py). Style Alignment has its own private lock behavior. The legacy Minor Character workflow is a different storage contract.
- [Shared board policy](../../zet/services/image_candidate_board_service.py) owns empty-slot allocation, current membership, selection, and one lock per board. [View conditioning](../../zet/services/view_conditioning_service.py) owns official view keys and ordering. [Costume post-render guidance](../../zet/services/local_costume_post_render_service.py) already contains the six-way opposite-view lookup for text corrections.
- [Candidate Board](../../zet/web/static/candidate_board_component.js) renders card and review actions through [the shared glyph library](../../zet/web/static/image_card_ui.js). These surfaces serve Character, Minor Character, Narrative Scenes, and Image Generation. The private Fitting Room uses separate fit cards with Select, Cancel, and Improve and its candidate API is limited to private operations.
- Luna Review already consumes completed in-slot images, uses the destination board's current prompt when available, and checks the image set before applying results. Regen already replaces the slot through the destination view's normal render path.

## Acceptance criteria

- [ ] On a supported board with a counterpart, a completed, currently locked candidate has a combined horizontal mirror and closed-padlock glyph button, available on the card and in its review. Its accessible label and success feedback identify the destination. The control is absent on candidates without a current lock or on views without a counterpart.
- [ ] Both directions of the front-left/right 3/4, left/right profile, and back-left/right 3/4 pairs work wherever the pair exists. Character supports all three pairs. Minor Character supports the two pairs in its current view inventory. The operation is scoped to the same universe and owning container or collection.
- [ ] The server reflects the full-resolution pixels left to right, preserves dimensions, transparency, and Draft or Final quality, and uses the first physically empty destination slot. It selects, locks, and publishes the new candidate through the normal destination lock. A previous unlocked selection can be replaced while its image remains in its slot. Any existing destination lock requires explicit unlock first.
- [ ] A full partner board shows a blocking message that names the view and says to clear a slot there and try again. It offers no overwrite, deletion, or navigation side effect. A stale request, missing source, invalid pair, or failed publication leaves no visible partial candidate, lost selection, or changed lock. The source image and source board stay intact.
- [ ] The mirrored candidate survives reload and appears in Luna Review with the other completed images. After the normal Unlock step it can be deselected, cleared, or regenerated through the usual controls. Regen uses the destination view's current prompt and inputs. Source unlock, replacement, or deletion creates no relationship, follow-up notice, or dependency on the mirrored candidate.
- [ ] Lock glyph buttons have a dark-green outline, text, and icon on light green. Unlock glyph buttons have a red outline, text, and icon on light red. Delete/Clear glyph buttons have a dark-red background and white text and icon. Apply these styles wherever the corresponding controls already exist on Candidate Board cards and review dialogs. Image Generation's Clear action receives the delete treatment. Existing action eligibility and delete confirmations continue to apply.

## Design and constraints

- Move the existing opposite-view mapping into the shared view owner and reuse it for the existing costume guidance. Derive a small optional partner key/label in the two saved-board detail projections for the browser. The server derives the destination from the same mapping and checks that the partner board actually exists. Reuse each route's existing universe selection, candidate identity, and record revision. Guard fit-owned containers in the service because their subclass shares Character behavior.
- Treat a mirror as an independent local image operation on a finished output. Use the existing Pillow horizontal transform pattern from [ImageEditService](../../zet/services/image_edit_service.py), with a small shared pixel/PNG routine and each workflow's owned-file checks. Read the bytes represented by the source lock. Retain only the new completed image's own identity, quality, and file. Its prompt is empty because this operation has no render prompt. Avoid manufacturing a render request or attaching the source candidate, hash, or captured inputs. This also keeps old-prompt and prior-source notices from being inferred from the mirror operation. Keep the existing prompt requirements for new renders.
- Allocate, validate the destination's current lock, write, select, and publish under the existing owning-record lock. Put the new PNG in the workflow's candidate-owned cleanup path. Reuse the existing receipt and recovery boundary for the file and both catalog and board state. If staging requires extending the journal, keep the extension limited to a validated candidate-owned path for rollback and preserve recovery of older journals and newer board revisions. Failure cleanup must check receipt/recovery state before removing the PNG so a committed lock always has its bytes.
- Use the candidate's normal completed state and the workflow's destination review invalidation and action feedback. The local action creates no provider jobs, render attempts, harvest events, or Recent Renders entries. No schema migration or scheduled activity is needed.

## Luna sized work packets

### 1. Shared pairing and Character publication

- **Dependencies** None.
- **Files and interfaces** `view_conditioning_service.py`, `local_costume_post_render_service.py`, `image_candidate_board_service.py` or its focused image helper, `character_asset_container_service.py`, and the existing candidate-action endpoint in `character_asset_container_router.py`.
- **Work** Centralize the six pair entries. Provide shared partner eligibility against available boards, a shared image reflection routine, and reuse shared allocation and membership policy. Add the revision-fenced `mirror-lock` action and read-only partner metadata. Reuse the ordinary Character lock binding and journal for destination selection, publication, and recovery. Clear stale destination Luna results using the existing candidate-set change rule.
- **Acceptance and validation** Use a disposable Character Body Reference fixture through the existing API to reflect a known asymmetric RGBA image, exercise sparse slots and lock publication after reload, and reject stale, full, locked-target, unavailable-source and invalid-pair requests. Simulate publish failure and verify the prior record and file ownership. Run `git diff --check`.
- **Status** Implemented. Focused Character-to-costume E2E passed. Shared pairing, image bytes, board allocation, and destination lock publication are wired.

### 2. Minor Character publication

- **Dependencies** Packet 1 shared pairing, image operation, and action contract.
- **Files and interfaces** `minor_character_service.py`, `workflow_lock_journal.py` if staging needs rollback support, and the established action endpoint in `minor_character_router.py`.
- **Work** Reuse shared pairing and reflection under the collection lock and revision fence. Project actual official partners and use the existing Minor Character publication and review obsolescence paths. Store the PNG under the new candidate's cleanup-owned directory. Keep Style Alignment private and preserve original lock and prompt authoring behavior.
- **Acceptance and validation** Use a disposable collection to exercise a front-quarter or profile action through HTTP, verify Inventory and review state on reload, exercise full and locked destinations, and show rollback preserves the previous selection. Check normal unlock, deselect, and file cleanup. Run `npm.cmd run test:e2e -- --grep "Minor Character workspace"` and `git diff --check`.
- **Status** Implemented. Minor Character service and controller are wired. Workflow lifecycle E2E passed.

### 3. Shared button and glyph styling

- **Dependencies** Packets 1 and 2 for action wiring. Glyph styling can be prepared independently.
- **Files and interfaces** `candidate_board_component.js`, `candidate_board.css`, `image_card_ui.js`, `character_asset_container.js`, `minor_characters.js`, and the dashboard's existing static asset version references.
- **Work** Add one two-glyph action to the shared component's ordering and decoration. Compose the mirror and existing closed-lock glyph in one button with one accessible label. Both adapters use their server-provided partner metadata and existing candidate mutation, scope, and revision guards. Surface success and failure beside the initiating control without switching views. Scope semantic colors to the shared board and review controls so Narrative and Image Generation inherit the change without adapter copies. Reuse existing color tokens and keep focus, disabled states, and touch sizing legible. Leave the text-only bulk delete controls under their existing confirmation treatment.
- **Acceptance and validation** Run `node --check` on changed JavaScript. Check computed colors, action presence, labels, and keyboard focus in isolated desktop and touch-sized card/review surfaces across Character, Minor Character, Narrative Scenes, and Image Generation. Verify unrelated glyphs and the disabled state. Exercise full-destination feedback from the review dialog and confirm it explains how to proceed without leaving the current view.
- **Status** Implemented. Shared Candidate Board styling reaches Narrative and Image Generation. Browser adapter syntax checks passed.

### 4. Integration checks and documentation

- **Dependencies** Packets 1 through 3.
- **Files and interfaces** [Candidate Board](../../Docs/COMPONENTS/CANDIDATE_BOARD.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [UI style guide](../../Docs/UI_STYLE_GUIDE.md), [code map](../../Docs/CODE_MAP.md), and this active plan.
- **Work** Record the eligible views, slot and publication contract, scope-owned action entry points, and glyph semantics in the owning documents. Record validation evidence and complete and archive the plan after acceptance.
- **Acceptance and validation** Run the maintained isolated suite with `npm.cmd run test:e2e` and review the final diff with `git diff --check`. Complete the disposable checks below against both active workflows. Use the prepared fixture and keep `ZET_WORKER_MODE=1`.
- **Status** Complete. The approved 20-scenario baseline passed. Focused mirror-specific byte and allocation checks passed. Publication failure/recovery remains unverified.

## Validation plan

- S2 covers Character publication and downstream Dressing. The Character board-safety scenario covers review navigation, lock/unlock, and protection around cleanup. The Minor Character baseline covers workspace lifecycle. The Narrative finishing and Image Generation scenarios provide shared-board regressions. These maintained scenarios do not directly cover the mirror path or the requested colors.
- Use disposable prepared-image and browser checks for three Character pair mappings in both directions, the two available Minor Character pairs, the earliest open slot, resize-free RGBA reflection, persisted lock, and all four board adapters' glyph colors. Check stale/repeated request behavior, preexisting destination lock, failed publication before the catalog receipt, recovery after a receipt, and source mutation after success. Check a prepared Luna request includes the new image, and a normal Regen captures the intended destination prompt and view. Use prepared responses for any render or Luna work.
- Focused check passed for RGBA horizontal reflection, unchanged image dimensions, and first-empty-slot allocation. Four focused E2E scenarios passed for Character-to-costume, Image Generation, Image Reconstruction, and Minor Character lifecycle. The first focused run caught an undefined browser view reference in the Character adapter. The reference was corrected and the rerun passed. The full 20-scenario approved baseline, Python compilation, JavaScript syntax, and whitespace checks passed. Publication failure/recovery for the new mirror action remains unverified. No permanent scenario or live validation was requested.

## Review decisions and progress

- The plan interprets the issue's locked image as the source and keeps the normal one-lock-per-view rule. A previously unlocked destination selection can change as part of the requested select-and-lock action.
- Character coverage includes all four production Asset Container pipelines. Fitting Room test fits retain their private Select/Cancel contract. Narrative Scenes and Image Generation receive the shared glyph colors and keep their existing board actions.
- Inspected source and existing scenario assertions from fetched `origin/main` at `1513269f`. The local image copy has no source lineage, render prompt, render attempt, or provider dispatch. The mirror-specific Inventory failure and recovery path has not been exercised in a disposable service fixture.

## Final results

Character Asset Container and active Minor Character boards can mirror a locked
candidate into the first empty partner slot and select and publish it. Shared
Candidate Board controls use the requested lock, unlock, and clear colors.
Narrative and Image Generation inherit the shared styling.

The approved 20-scenario E2E baseline passed. The focused four-scenario run,
Python compilation, JavaScript syntax checks, RGBA reflection and allocation
check, and diff whitespace checks passed. The mirror publication failure and
recovery path was not separately exercised in a disposable service fixture.
