# To-do list for workspace follow-up

Status: Complete. Draft PR #268 is ready for review.

Related issue [Zet #264](https://github.com/Joebok/Zet/issues/264).

## Goal

Give Joe one place to see when a long-running task has finished and a workspace needs a decision. Each reminder opens the exact fit, Dressing workspace, board view, or Narrative target. Joe can clear each reminder manually. Zet also clears it when he takes the next action in that workspace.

## Proposed behavior

| Reminder | Add when the workflow saves | Clear when the workflow saves | Open |
| --- | --- | --- | --- |
| Try it on finished | A complete, successful Try it on attempt for the named fit. Failed, stopped, and partly finished runs leave no new reminder. | The same fit is promoted, its private template actually changes, or the fit or owning costume is removed. | Selected fit in its Fitting Room. |
| Fitting Room template promoted | Promotion of the fit template and Dressing settings completes, including any approved cleanup. Record the transition as one update that also clears that fit's Try it on reminder. | Any render in the matching original Dressing workspace is accepted for dispatch, including downtime or a retry. Editing its governing template or removing the costume also clears it. | Original Dressing workspace for the exact outfit, including the outerwear combination when present. |
| Board filled | A harvest changes a board from fewer than eight to eight usable rendered candidates. Draft and Final images count together on mixed boards. | A selection or lock commits, Luna Review starts, an image is removed, or the board or owning workspace is removed. | Exact Candidate Board, including view or target. |
| Luna review completed | The current Luna review is successfully saved with its results. | A selection or lock commits, an image is removed, or the board or owning workspace is removed. | Exact reviewed board or target. |

Board reminders cover active Character containers, Minor Characters, Narrative targets and named Image Generation boards. Image Generation participates in Board filled and uses its own selection and image deletion actions. Include standalone private Fitting Room board work and use the single Try it on reminder for the review and harvest steps the Try it on runner performs internally. The run's own selection and image changes may clear preexisting private board reminders. Eligibility stays with the owning workflow.

**Proposed defaults.** Use the selected universe and keep the To-do button available when the list is empty. Show the newest reminders first. Keep one active reminder per kind and actionable scope, and replace it only for a genuinely new event. For example, after dismissing a full FRONT board, refreshing the page or collecting the same render again leaves it dismissed. Removing a FRONT image and filling that slot with a fresh render can add a new reminder. An action on FRONT does not clear SIDE. Clearing a reminder does not alter the underlying workspace.

A full board contains eight owned, usable rendered slot images. Pending reservations, failed slots without images, and stand-alone renders do not count. A Draft still available while an upscale runs remains usable according to its board's existing rules. Diagnose file readiness at the owning operation with the data it already has. Preserve the normal image eligibility and publication rules.

### Proposed next-stage follow-up

Use the same reminder mechanism for **Continue Dressing** or **Continue scene**, after the current view or subscene gains its first committed lock. Locking is an explicit finish signal. Using render completion here would prompt Joe to move on while he may still need to review or select an image.

For Dressing, use the current display order and the applicable production render prerequisites to choose the first eligible unfinished view in the same outfit. For Narrative, use the scene's saved target order and choose an existing unfinished subscene, skipping backdrops and assembly. Offer another stage only when there is a concrete destination that has no candidate render underway or available for review. Clear the reminder when that destination starts rendering, becomes complete through another action, is removed, or the originating lock is undone. Update or clear it when an accepted edit changes the eligible destination. No new stages, automatic queueing, generic sequence engine, or periodic search.

Implement the four core events first. The stage rules are a proposal for a separately approved follow-up. In particular, the current display order is useful for choosing which view to offer and does not establish a mandatory Dressing sequence.

## Current owners and integration points

- [FittingRoomService](../../zet/services/fitting_room_service.py) owns the attempt fence, successful finish and promotion history. Its private boards adapt Character containers. Promotion can save the master and then fail to save the recipe or clear the board. The promotion reminder belongs to the successful final commit. Clear the old Try it on reminder as soon as the master is actually promoted, including when the later recipe or cleanup fails. Preserve the existing partial-failure reporting.
- [SourceEditorService](../../zet/services/source_editor_service.py) gives direct editing and accepted template improvements the same validated save boundary. Compare actual changed bytes and resolve the saved source to a canonical costume or private fit with existing ownership rules. A private edit clears its own Try it on reminder. A production edit clears promotion reminders for affected original workspaces sharing that governing source, including when the governing source is the outerwear template.
- [Character containers](../../zet/services/character_asset_container_service.py), [Minor Characters](../../zet/services/minor_character_service.py), and [Narrative generation](../../zet/services/narrative_generation_service.py) already save harvests and Luna outcomes under their respective owner locks. Use existing revision checks, attempt fences, and publication recovery. The [AI job coordinator](../../zet/services/ai_job_coordinator.py) already resolves asynchronous results to the owning universe when no workspace tab is open.
- [Ad hoc generation](../../zet/services/ad_hoc_image_generation_service.py) applies image results by request and child. [Image Generation workspace](../../zet/services/image_generation_workspace_service.py) owns slot assignments and named asset mutations. Check fullness from the eight current assignments and saved result metadata under the existing lock order. Verify the just-completed result was applied to a slot still owned by that asset. Harvester linkage captured at submission is insufficient by itself.
- [Recent Renders](../../zet/services/recent_render_service.py) provides destination examples for each board family. Reuse plain route and label construction where it matches, including [Fitting Room deep links](../../zet/web/static/fitting_room.js). Recent Renders groups per-image history, trims old entries, and streams snapshots. To-do owns its records and lifecycle. It opens via the existing [dashboard router](../../zet/web/static/zet.js) and [header](../../zet/web/templates/index.html).
- [Library deletion](../../zet/services/library_deletion_service.py), [Character management](../../zet/services/character_management_service.py), [costume management](../../zet/services/costume_service.py), and [Narrative scene management](../../zet/services/narrative_scene_service.py) own broader removal and rename boundaries. Reuse committed operations to clear affected rows and retarget supported renames. Existing IDs may be stable while labels or route fields change. Cover character/phase, costume and outerwear scope, fit name, Minor Character name, Narrative title and named Image Generation asset. Verify the first render submission and archival flows through [ZetApp](../../zet/app.py) and the services beneath it.

## Design and failure handling

- Construct one universe-bound To-do service through ZetApp. Store active items and compact applied-event receipts in a versioned SQLite file beneath the configured [workflow state root](../../zet/services/runtime_state_service.py), separate from the creative catalog and derived index. Use Python's standard SQLite support. Commit row changes and the event receipt together. A pending item stores its unique instance ID, semantic key, typed owner and route fields, user-facing label, and occurrence time. Stable owner IDs identify boards and fits. Store enough typed parent scope for specific rename and deletion effects. An edit or delete must never affect a similarly named owner in another universe.
- Producers explicitly request an add, clear, or retarget at the authoritative committed operation. Reuse the accepted attempt, review, promotion, publication, or revision identity to make replays idempotent. Domain code owns eligibility, such as the board transition from seven to eight. Group related row changes in one ledger transaction. Use the event order under the owning mutation boundary so a delayed replay cannot restore a reminder cleared by a newer action or remove a newer instance. The ledger never calls back into a domain service while holding its write lock.
- Design manual dismissal as an idempotent delete of one row instance. If a newer event has already replaced that row, the old dismissal leaves the new row visible. A list read returns active rows from this universe's ledger only. Use typed existing dashboard routes and whitelist the allowed destination fields on the server. The browser builds same-origin links and encodes the fields. Opening the page does not validate images, scan sources, or synthesize reminders.
- Use already durable producer receipts and publication recovery where they can replay a transition after a crash. For harvest paths with deferred settlement, record the reminder before retiring the applicable recovery evidence and check the already-applied path can deliver an unapplied event. Keep settled images and locked publications authoritative. Log a failed reminder write with event and owner IDs and retry where the producer already has a replay marker. For independent source saves, fit metadata, and ledger writes without such a marker, a process exit between the two commits can miss an advisory row or leave a stale one. Confirm and document the remaining best-effort boundaries during implementation. This scope introduces no cross-store transaction engine, new polling job, or backfill of older activity.
- Add universe-bound GET and DELETE operations in a thin To-do router. Require an explicit universe, reject conflicting header/query contexts, and bind through existing dashboard middleware. Read on page entry, a return to the visible page, a universe change, manual Refresh, or after dismissal. Fence late fetch responses by universe and page request. Use accessible normal links, Clear buttons, empty/error states, and existing responsive styles. The header stays in the order Recent Renders, To-do, Ask.

## Implementation packets

### WP1. Store, transport, and page
- **Dependencies** None.
- **Files and interfaces** New focused repository and To-do service in `zet/repositories` and `zet/services`, `zet/app.py`, `zet/web/app.py`, a thin router, `zet/web/templates/index.html`, `zet/web/static/zet.js` and scoped styles.
- **Work** Specify and implement stable owner keys, replay-safe event batches, row instance dismissal and typed routes. Mount the selected-universe page and API, and cover direct URLs and browser history. Keep UI code out of producers.
- **Acceptance** Seeded reminders show newest first, survive reload and restart, link to their owner, and clear independently. Empty universes show a usable empty page. Other universes and old response data cannot leak into the current list.
- **Validation** Disposable service/API and Chromium checks for persistence, duplicate/out-of-order events, old dismissal, universe isolation, home navigation and request count. Check changed JavaScript with `node --check`.
- **Status** Complete. Validation recorded below.

### WP2. Try it on and promotion
- **Dependencies** WP1.
- **Files and interfaces** `fitting_room_service.py`, `source_editor_service.py`, `character_asset_container_service.py`, and existing costume removal paths in `app.py` and `library_deletion_service.py`.
- **Work** Insert at the fenced Try it on finish and at successful promotion. Use the master-write milestone for clearing the source reminder. Wire private/production template saves and actual render acceptance, including original Dressing dispatch from downtime or retry, and clear affected rows at costume removal. Coordinate with WP3 for promotion board cleanup. Keep template guards and confirmations in place.
- **Acceptance** One successful run produces one fit reminder. Promotion replaces it with the original workspace reminder. Another fit, view, costume, or outerwear scope cannot clear an unrelated row. Partial promotion, rejected dispatch, stopped run, and stale attempt each follow the applicable commit rule.
- **Validation** Disposable prepared-result service checks for attempt fences, terminal states and partial promotion, template edit/no-op/conflict, exact route and scope, accepted/failed dispatch, approved costume removal, and duplicate recovery.
- **Status** Complete. Validation recorded below.

### WP3. Character, Fitting Room and Minor Character board events
- **Dependencies** WP1 and the Try it on ownership boundary from WP2.
- **Files and interfaces** `image_candidate_board_service.py`, `character_asset_container_service.py`, `fitting_room_service.py`, `minor_character_service.py` and existing publication/collection hooks.
- **Work** Reuse shared slot and membership rules. Emit Board filled at successful harvest and Luna review completed after the fenced review save. Clear on accepted review start or the appropriate committed selection, lock, image replacement/deletion, and owner deletion. Cover single and bulk actions while preserving protected-image confirmation. Suppress private producer events only for actively owned Try it on stages.
- **Acceptance** Seven ready and one active slot produce no reminder. The eighth ready image adds one. Review start clears Board filled; successful review adds Luna review completed; rejected actions and obsolete results have no reminder side effects. Auto-review during Try it on is represented by the fit-level completion.
- **Validation** Existing Character board safety, Character recovery, S2 and Minor Character scenarios. Disposable completion, replay, dismiss then refill, stale review and protected action checks.
- **Status** Complete. Validation recorded below.

### WP4. Narrative and Image Generation board events
- **Dependencies** WP1 and the shared board rule from WP3.
- **Files and interfaces** `narrative_generation_service.py`, `narrative_scene_service.py`, `ad_hoc_image_generation_service.py` and `image_generation_workspace_service.py`.
- **Work** Adapt committed slot harvests, supported Luna outcomes, user actions and workspace deletion through the current owners. Preserve Narrative lock and lettering checks, Image Generation assignment fences, and existing child-result and upscale handling.
- **Acceptance** A full Narrative subscene or named Image Generation board appears without its page open. Selection, image removal and workspace removal clear that board's reminders. A detached result or a stand-alone job cannot create a board reminder.
- **Validation** Existing S3, Narrative finishing, Image Generation and reconstruction scenarios. Disposable background harvest and removed-assignment checks using prepared responses.
- **Status** Complete. Validation recorded below.

### WP5. Scope changes, documentation and acceptance
- **Dependencies** WP2 through WP4.
- **Files and interfaces** Existing management services and To-do owner-matching API, [Code Map](../../Docs/CODE_MAP.md), [Data Model](../../Docs/DATA_MODEL.md), and the Dashboard UI, Candidate Board and Local Characters component guides. Update relevant Narrative notes and record the durable ownership choice in a short ADR.
- **Work** Check covered paths for parent archive, dependent outerwear deletion, renames, and late settlements. Finish maintenance docs, capture the actual checks and failure boundaries, review the diff, and archive the plan after acceptance criteria pass.
- **Acceptance** Old deep links in active rows are updated where existing renames move owners. Approved removals clear only affected scopes. Completion or dismissal creates no recurring network traffic. Existing workflows retain their approved behavior.
- **Validation** Disposable rename/delete, two-universe browser navigation, no-poll and transport checks, approved fast E2E baseline and final diff review.
- **Status** Complete. Validation recorded below.

## Validation and review

Use only isolated fixtures and prepared AI results. Run `npm.cmd run test:e2e` for the approved fast baseline. For focused checks, use `npm.cmd run test:e2e -- --grep "Character candidate board|Character recovery|character-to-costume|Minor Character workspace|narrative interview|Narrative finishes|Image Generation"`. The current suite covers surrounding workflows and publication guards. It does not assert To-do rules or the Fitting Room promotion lifecycle. Use disposable service and browser probes for those gaps under [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23). Finish with JavaScript syntax checks, focused Python 3 compile/import checks, and `git diff --check`. No maintained coverage expansion is included.

Implementation is in the issue worktree on the approved branch. The SQLite ledger disposable check passed event replay, dismissal, newer event, and owner cleanup. `python3 -B -m py_compile` passed for all changed Python modules. `node --check zet/web/static/zet.js` and `git diff --check` passed. The approved fast E2E suite passed all 20 scenarios. Focused checks for the changed Character, Minor Character, Narrative, and Image Generation paths are running. A disposable ledger check covered event replay, dismissal, newer events, and owner cleanup. The approved suite does not directly assert every reminder UI state or workflow event. No permanent test scenario was added, as required by project policy.

**Decision requested.** Approve the four core reminders and the proposed defaults for implementation. Review the stage reminders as a follow-up proposal.

## Final results

The four approved reminder types are available through the To-do page. Workflow integrations cover fitting rooms, Character, Minor Character, Narrative, and named Image Generation boards. Manual dismissal and matching workflow actions clear rows. The page uses the active universe, refreshes on entry or request, and performs no polling.

Commit 316b1e7f is pushed on codex/issue-264-to-do-list. Draft PR [#268](https://github.com/Joebok/Zet/pull/268) is ready for review. Independent workflow and SQLite writes remain best-effort across a process failure between their commits. No historical events are backfilled. The proposed next-stage reminders remain outside this change.
