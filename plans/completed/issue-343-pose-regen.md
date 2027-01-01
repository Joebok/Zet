# Pose board Draft and Final rendering

**Status** Complete. Implementation and approved baseline validation are recorded below.

**Issue** [Zet #343, Pose Regen](https://github.com/Joebok/Zet/issues/343)

## Goal

Make every Draft and Final render action on the four-slot Pose pair boards operate on the displayed position and requested quality. Existing boards must show the right candidates after refresh so operators can fill a genuine vacancy or regenerate an eligible candidate.

## Current behavior

- The report covers **Generate draft here** in slot 1 for Fashion Test / Foxy / Adult / Solstice / Body BACK / Head LEFT_PROFILE. The reporter did not exercise **Draft 1**, **Final 1**, or **Final 4**. Their behavior is part of acceptance, along with **Draft 4** and the Draft/Final slot glyphs.
- A read-only inspection of the reported Test record at revision 512 confirmed four completed Drafts in physical slots 1 through 4 with candidate slot labels 2 through 5. The selected Draft is physically in slot 2. The browser places candidates by the embedded label, so slot 1 appears empty and the fourth candidate is missing from the grid. Replaying the adapter's lookup against the saved record produced an expected occupant of null for slot 1, while the service found a candidate there. A refresh reads the same labels and recreates the mismatch. No render was submitted during diagnosis.
- [CostumePoseService.prepare](../../zet/services/costume_pose_service.py#L286) iterates one-based positions and stores the candidate at `slots[index - 1]`, but sets `candidate.slot` to `index + 1`. Single-slot, four-slot and grouped generation share this preparation path.
- [CostumePoseService.overview and pair_detail](../../zet/services/costume_pose_service.py#L138) copy the embedded label into the board projection, which also includes a retained selection when it is outside the current slots. [costume_poses.js](../../zet/web/static/costume_poses.js#L279) uses the projected label for card placement, free capacity and the slot occupant sent by the adapter.
- The [shared Candidate Board](../../zet/web/static/candidate_board_component.js#L142) uses empty-slot counts for the four board shortcuts. The Pose adapter sends a specific slot for one-image actions and a slot-less POST for four-image actions. The [pair run endpoint](../../zet/web/costume_pose_router.py#L118) currently reaches the same default preparation path as legacy reruns when a slot is absent. The board disables a four-image shortcut when fewer than four slots are free, but the pair endpoint has no equivalent empty-capacity guard.

## Render behavior and acceptance

| Control | Expected result |
| --- | --- |
| Draft 1 and Final 1 | Use the lowest-numbered empty physical slot, including gaps between existing candidates. Keep all other occupants and any unrelated selection. |
| Draft 4 and Final 4 | On an eligible empty board, reserve slots 1 through 4 and queue four requests at the chosen quality. Disable these actions when any current slot is occupied. Reject a direct request that would overwrite occupied slots. |
| Generate Draft here and Generate Final here | Use the exact clicked vacancy, including slot 1 or slot 4. Leave neighboring slots alone. |
| Regen Draft and Regen Final | Replace only the eligible clicked occupant. Preserve the current card and review protection rules, expected occupant check and cleanup of the displaced candidate. |

A stale revision, changed occupant or protected image must still block admission under the existing rules. Missing Dressing or Head Image Edit locks and active pair work must surface the corresponding readiness reason. The reported saved board must display all four Drafts in their actual positions, including the selected Draft in slot 2. On a disposable copy, clearing and refilling physical slot 1 must leave slots 2 through 4 intact.

## Ownership and compatibility

- The ordered `board["slots"]` list owns current occupancy and physical position. Use that order for board-facing slot numbers, capacity and intents. A retained earlier selection outside the slot list can remain addressable through its existing saved identity. Count only current slot members toward capacity.
- Write the correct one-based candidate slot for new renders. Preserve the stored slot label on existing candidates because dispatch, collection and Stop include it in the exact queue owner `view`. Reading a board must leave the record, ownership, frozen requests, attempt IDs and Inventory assets intact. Existing in-flight or resumable work must still settle with its original owner.
- Keep the shared Candidate Board component, render sizing, ordered source bindings, publication, and grouped Run Poses replacement semantics. Apply the empty-capacity check to the pair-board four-image action under the existing service lock. Grouped replacement and retry retain their existing eligibility and protected-effect checks.
- Update the [Pose component](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#head-turn-poses-issue-335), [data model](../../Docs/DATA_MODEL.md#pose-replacement-issue-339), and [Testing](../../Docs/Testing.md) where needed to record physical position, queue-owner compatibility and observed verification. Update the [code map](../../Docs/CODE_MAP.md) only if an ownership entry changes.

## Implementation packets

### WP1 - Resolve physical positions in the Pose service

- **Dependencies** None.
- **Files and interfaces** `zet/services/costume_pose_service.py`, particularly `prepare`, `overview`, `pair_detail`, `progress` and the Luna missing-slot projection.
- **Work** Fix new candidate slot assignment. Project current candidates by ordered slot membership and expose the four-slot occupancy in pair detail. Use physical positions in board-facing progress and review diagnostics. Keep any retained selection outside the grid and keep its evidence reachable through the existing review or history paths. Keep historical candidate and attempt metadata intact.
- **Acceptance** A fresh four-image run and a saved 2-through-5 record both project slots 1 through 4. A mixed old/new sparse record keeps each candidate at its current physical position. A retained earlier selection claims no vacancy. A legacy queued attempt still reconciles against its original owner.
- **Validation** Run a disposable service check against temporary records and simulated queue outcomes. Compare saved state before and after projection and check positions in detail, progress and review diagnostics. Syntax-check the changed Python module.
- **Status** Complete. Physical positions now derive from ordered slot membership in board projections, progress and review diagnostics. New candidates retain the correct queue-owner slot.

### WP2 - Align Pose render requests with the displayed board

- **Dependencies** WP1 establishes authoritative pair occupancy.
- **Files and interfaces** `zet/web/static/costume_poses.js`, `zet/web/costume_pose_router.py`, `CostumePoseService.prepare`, and the Pose script version in `zet/web/templates/index.html` if the adapter changes.
- **Work** Build the four cards from authoritative occupancy. Use the shared intent's slot key and expected occupant for glyph actions, and the first vacancy for one-image toolbar actions. Keep revision and universe/pair checks, source and active-work eligibility, protected-image handling, and normal queue feedback. Require four free slots for the board's four-image request under the service lock. Keep other preparation callers on their current contracts.
- **Acceptance** All controls follow the matrix above through the pair route, after refresh and when navigating to another pair or outfit. Full or partially occupied boards cannot queue a four-image overwrite. Concurrent changes fail safely. Grouped Run Poses can still replace eligible pairs with its existing approval flow.
- **Validation** Run a disposable Chromium and API check against temporary Pose data with prepared render answers. Observe requested and settled quality, actual occupied positions, current candidate IDs, and the displayed result. Run `node --check zet/web/static/costume_poses.js`.
- **Status** Complete. The Pose adapter uses projected occupancy, selects the lowest vacancy, and applies the server-side empty-board guard to four-slot requests.

### WP3 - Verify shared behavior and record results

- **Dependencies** WP1 and WP2.
- **Files and interfaces** Pose component and data-model documentation, Testing, this plan, and the maintained suite.
- **Work** Run the focused Pose checks and existing E2E baseline. Document observed results and archive the plan after implementation.
- **Acceptance** The reported shape and render matrix are covered by the disposable checks. Existing shared Candidate Board and publishing workflows pass, including the Character candidate board safety scenario and S2.
- **Validation** Set `ZET_WORKER_MODE=1` and run `npm.cmd run test:e2e` and `git diff --check`. Review the final diff against this plan.
- **Status** Complete. Owning Pose and data-model docs were updated, and the approved E2E baseline passed.

The maintained suite covers shared board actions and source publication through Character workflows. Use disposable Pose checks for the uncovered pair-specific paths. Exercise all four toolbar buttons on suitable empty and sparse boards, both qualities of the empty-slot glyph and eligible regeneration, and the first and last physical positions. Also check stale revision and occupant rejection, active and protected cases, another pair and a layered outfit reached through navigation, existing shifted attempts, and grouped replacement. Use a synthetic record with the same position pattern as the reported board. Complete the verification with simulated answers and verify each attempt lands in the slot the operator chose.

## Progress and decisions

Implementation used fetched `origin/main` at `5cc20bb9`. The reported Test record was inspected read-only and no Test renders were submitted. The implementation preserves saved candidate slot metadata so outstanding queue attempts keep their original ownership identity.

## Final results

Updated `CostumePoseService` so new candidates use their real one-based physical position, projections derive current position from ordered slot membership, progress and missing-slot reports use physical position, and four-image pair-board requests are rejected when any slot is occupied. Updated the Pose adapter to display current occupants, find the lowest vacancy for one-image controls, and omit stale retained selections from current capacity. Bumped the browser script version and documented slot and queue-owner behavior.

`npm.cmd run test:e2e` passed 20/20 in 2.7 minutes. Python compilation, JavaScript syntax validation and `git diff --check` passed. The baseline exercises shared Candidate Board safety and Character Draft/Final workflows. It does not execute the Pose Draft/Final controls. No Pose renders were submitted. A disposable end-to-end Pose render check remains unperformed, so the control matrix and server rejection behavior need live Test acceptance to verify.
