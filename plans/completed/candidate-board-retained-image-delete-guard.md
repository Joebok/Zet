# Require a retained image before deleting non-selected candidates

Status: complete. Joe accepted the plan and authorized implementation on 2026-12-06. Local implementation and validation are complete.
Related issue: [Joebok/Zet#143](https://github.com/Joebok/Zet/issues/143).

## Goal and scope

Prevent an accidental board clear when Joe forgets to select an image before using the bulk action described in the issue as "Delete all but selected." The current dashboard calls this action **Delete Non-Selected** (`delete-non-selected`).

- Disable that action when the current board has no selected or locked image.
- Preserve its existing behavior when an image is selected or locked, including other reasons the action may be unavailable.
- Keep **Delete Drafts** behavior unchanged, including confirmation for affected selected or locked Draft images.
- Apply the rule to Character Asset Containers, Minor Characters, Narrative Scenes and Image Generation, which use the shared Candidate Board.

## Initial behavior and evidence

Read-only GitHub inspection on 2026-12-06 found issue #143 as the only Zet project item with Horizon **Now**. Its status was **Todo**, with the `codex-ready` label. These values are an observation, not an issue claim or a roadmap update.

Before implementation, [`boardActions()`](../../zet/web/static/candidate_board_component.js) excluded selected and locked candidates from the non-selected deletion targets. It checked for targets and active renders, but did not require any image to remain. A populated board with no selection or lock could therefore enable the action for every candidate.

The workflow services also lacked this prerequisite:

- [`CharacterAssetContainerService._bulk_clear_preview()`](../../zet/services/character_asset_container_service.py) builds both preview and commit effects.
- [`MinorCharacterService.bulk()`](../../zet/services/minor_character_service.py) handles preview and commit under the workspace lock.
- [`NarrativeGenerationService._non_selected_delete_preview()`](../../zet/services/narrative_generation_service.py) is reused by preview and commit.
- [`ImageGenerationWorkspace.bulk()`](../../zet/services/image_generation_workspace_service.py) handles preview and commit under its lock. Image Generation uses selection; publishing to Inventory does not create a board lock.

The [Candidate Board specification](../../Docs/COMPONENTS/CANDIDATE_BOARD.md) owns shared presentation and disabled reasons. [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) owns the approved scenario inventory. The existing [Character board-safety scenario](../../tests/e2e/workflow-character-board-safety.spec.mjs) checks protected Draft cleanup and stale confirmations, but does not assert this new prerequisite.

## Agreed behavior

Keep the existing labels. Use the existing disabled-button tooltip and accessible wrapper to explain: "Select or lock an image to keep first."

| Current board | Delete Non-Selected | Delete Drafts |
| --- | --- | --- |
| Completed images, no selection or lock | Disabled | Existing behavior |
| A selected image and another deletable image | Available, subject to existing blockers | Existing behavior |
| A locked image and another deletable image | Available, subject to existing blockers | Existing behavior |
| No deletable images | Disabled | Existing behavior |

A retained image must belong to an occupied slot on this board. A stale selection ID or a lock on another board does not qualify. Preserve all selected and locked candidates under the existing target rules.

Also reject non-selected deletion at the service boundary when the prerequisite is absent. Check fresh state for preview and again under the existing commit lock. This prevents a direct request or an older browser view from clearing the board. Use the existing service errors and conflict handling; retain confirmation tokens, revisions, active-render restrictions and protected-effect approval.

## Implementation packets

Each packet is sized for Luna and has one bounded responsibility. Joe authorized implementation of these packets. Work uses one agent.

### WP1 - Shared action eligibility

- Dependencies: acceptance of this plan.
- Files: `zet/web/static/candidate_board_component.js`.
- Work: determine whether an occupied candidate is selected or locked; add the missing prerequisite only to `delete-non-selected`. Preserve existing action labels and blockers. Use normal model updates to reflect selection, locking and removal.
- Acceptance: the table above holds through selection, unselection, lock and unlock. A stale selection ID cannot enable deletion. Disabled controls expose the reason through the existing accessible tooltip.
- Validation: `node --check zet/web/static/candidate_board_component.js`; a disposable browser check of the shared component using representative completed-image models and action callbacks. No permanent test is added.
- Status: complete. Syntax, real-board UI checks and disposable locked-only/stale-ID models passed.

### WP2 - Character and Minor Character service guard

- Dependencies: agreed prerequisite from WP1; can be developed independently after plan acceptance.
- Files: `zet/services/character_asset_container_service.py`, `zet/services/minor_character_service.py`.
- Work: enforce the prerequisite in the existing non-selected preview/commit paths. Keep policy with each domain service and reuse existing locks and errors. Leave Draft cleanup unchanged.
- Acceptance: preview and direct commit reject a populated board with no retained image without changing records, files or queue state. Selected and locked completed images remain protected. Removing the keeper after preview prevents commit.
- Validation: disposable isolated service/API checks for these cases; `npm.cmd run test:e2e -- workflow-character-board-safety.spec.mjs workflow-minor-character.spec.mjs` for existing cleanup and lifecycle regression coverage.
- Status: complete. Disposable service/API checks passed; both named existing scenarios passed within the approved full baseline.

### WP3 - Narrative and Image Generation guard, documentation and final validation

- Dependencies: agreed prerequisite from WP1; WP1 and WP2 before final review.
- Files: `zet/services/narrative_generation_service.py`, `zet/services/image_generation_workspace_service.py`, `Docs/COMPONENTS/CANDIDATE_BOARD.md`; record implementation validation in `Docs/Testing.md` and this plan.
- Work: enforce the same prerequisite in existing preview/commit paths, using Image Generation's occupied selected slot. Document the shared rule and record observed validation without expanding the maintained scenario inventory.
- Acceptance: Narrative and Image Generation reject unsafe direct requests without mutation; eligible deletion retains the keeper; Draft deletion and whole-asset deletion retain their existing behavior. All four adapters supply the shared model fields needed by WP1.
- Validation: disposable isolated service/API checks and one representative browser/API journey with a completed image. Run the existing `npm.cmd run test:e2e` baseline once after integration, then `git diff --check` and a scoped final diff review.
- Status: complete. Disposable service/API checks, full baseline, focused Image Generation rerun, documentation and final review passed.

## Constraints and validation limits

- Preserve the existing dirty working tree and exclude unrelated changes.
- No schema change, new dependency, permanent test, polling or model/render request is proposed.
- Disposable checks use isolated fixtures. Do not perform bulk deletion against normal creative data.
- Existing E2E scenarios provide regression evidence. Disposable checks must establish the new button and transport behavior because the maintained suite does not assert it directly.
- This implementation is local. Issue claiming, comments, labels, project updates, commits, pushes and PR delivery are separate from these packets. Before editing, issue #143 was rechecked as open, unassigned and without comments.
- Update the code map only if implementation changes ownership or significant entry points. No such move is proposed.

## Open questions

- None. Joe accepted the shared UI and service protection.

## Observed validation

- `npm.cmd run test:e2e`: all 20 approved scenarios passed in 2.3 minutes, including Character board safety and Minor Character lifecycle. One non-failing fixture workflow-resume PermissionError was logged during Costume Wizard.
- `npm.cmd run test:e2e -- workflow-image-generation.spec.mjs`: passed in 6.8 seconds after preserving the existing detail-refresh order before checking the selected slot.
- `node node_modules/@playwright/test/cli.js test --config test-results/issue-143/playwright.config.mjs`: one disposable scenario passed in 16.1 seconds. It checked real completed Character candidates, disabled state and tooltip, selection changes, a synthetic locked-only keeper and stale-ID model, all four actual preview/commit API rejection paths, stale confirmation without board/image mutation, successful cleanup retaining a locked selected image and its bytes, and protected Draft deletion.
- `python3 -B test-results/issue-143/service-check.py`: 40 disposable checks passed across the four real service implementations with isolated storage doubles. Cases covered missing/stale/unslotted keepers, selected/locked eligibility, commit rechecks, Draft previews, Image Generation whole-asset preview and a selection cleared by detail refresh.
- `node --check zet/web/static/candidate_board_component.js` and Python AST parsing of all four edited services: passed.
- `git diff --check`: passed. Existing unrelated line-ending warnings remain outside this change.
- Inspected the retained no-keeper screenshot. The Delete Non-Selected button is disabled alongside the unchanged available Delete Drafts button.

## Progress and decisions

- Kept existing button labels, action keys, target calculation, confirmation protocols and storage formats.
- Kept eligibility with the existing domain services. No ownership or entry point moved, so no code-map change or ADR was needed.
- Image Generation detail refresh can settle cancellation and clear selection. Its prerequisite uses the selected slot after that existing refresh; a disposable check covers this ordering.
- The first disposable browser invocation needed an explicit repository server working directory. The service harness initially used the wrong Narrative Draft-preview result key. Both harness issues were corrected before the passing runs; no maintained test was edited.

## Final results

The shared Candidate Board now disables non-selected deletion until an occupied candidate is selected or locked. All four workflow service paths reject the same unsafe request during preview and commit. Draft cleanup remains available under its existing rules.

Changed the shared component, Character/Minor Character/Narrative/Image Generation service guards, the Candidate Board specification and the validation record. Archived this plan after validation. Disposable checks and screenshots remain in ignored `test-results/issue-143/`.

The changes are local and uncommitted. No GitHub issue/project state, normal creative data, deployment, maintained tests or dependencies changed. Existing unrelated working-tree edits were preserved.
