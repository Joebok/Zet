# To-do list order and Luna Review acknowledgement

**Status** Implementation complete, validation passed, ready for PR review.

**Issue** [Zet #318](https://github.com/Joebok/Zet/issues/318)

**Base** `603ca02e` from `origin/main`

## Goal

Show the oldest outstanding To-do items first. Remove a full-board reminder immediately after Luna Review is accepted for that board, so the same reminder cannot start another review. Keep the reminder available when submission fails.

## Current behavior

- [TodoService.list](../../zet/services/todo_service.py#L87) reads the universe's SQLite ledger in descending `created_at` and ID order. The dashboard renders the API order directly. Each producer event writes one UTC timestamp shared by its rows.
- [The To-do action](../../zet/web/todo_router.py#L29) reads an eligible reminder and dispatches to Character, Minor Character, or Narrative. It currently returns `started: true` without checking the owner's result. [The browser](../../zet/web/static/zet.js#L11935) briefly disables the clicked button, then re-enables it and leaves the row visible.
- [Character](../../zet/services/character_asset_container_service.py#L307) and [Narrative](../../zet/services/narrative_generation_service.py#L79) already clear the matching full-board reminder when staging a review, before executor submission returns. [Minor Character](../../zet/services/minor_character_service.py#L877) records submission failure as a saved `FAILED` job and returns the session. That workflow currently leaves the board-filled reminder in the ledger after a successful submission.

## Acceptance criteria

- Entry and Refresh show saved reminders in ascending creation time, with a stable ID tie-break for rows that share a timestamp.
- Clicking Luna Review sends a single request while it is pending, even if Refresh redraws the list. The row stays visible while the submission outcome is pending.
- After acknowledgement, the row disappears immediately. Refresh and reopening the page agree with the saved ledger. A GET started before acknowledgement cannot restore the dismissed row. Other reminders keep their order, and the last row leaves an intelligible empty state.
- A rejected or failed submission leaves the reminder available and shows the error. An action from an earlier universe cannot remove rows or overwrite status in the current universe.
- The behavior covers Character, Minor Character, and Narrative full-board reminders. Image Generation retains its workspace link. Character and Narrative can still publish their separate review-completed reminders.

## Ownership and boundaries

The ledger owns list order and reminder removal. Workflow services own review eligibility, submission, and review state. The To-do router keeps the active-universe check and translates the service result to the existing HTTP contract. The browser owns pending controls and immediate rendering after acknowledgement. Use the existing review start guards, board scopes, locks, and reminder event receipts. A review worker can fail later after its submission was accepted. That failure remains visible in the owning workspace.

The ordering change uses existing timestamps and IDs in saved ledgers. Review consumption applies only to the `board-filled` kind and exact owner, including outfit scope, view, or Narrative target. Fitting Room's private boards retain their current eligibility. Preserve candidate membership, image bindings, and the review attempt fence. Keep the current reminder schema and event replay behavior.

## Implementation packets

### WP1 - Order reminders at the ledger read

- **Dependencies** None.
- **Files and interfaces** [TodoService.list](../../zet/services/todo_service.py#L87) and `GET /api/todo`.
- **Work** Order the query by `created_at ASC, id ASC`. Use the same query for existing and newly created ledgers and leave the index schema in place.
- **Acceptance** Mixed reminder kinds render oldest first with deterministic ties in service and HTTP results.
- **Validation** Run a disposable Python 3 probe through the list endpoint using a temporary ledger with distinct and equal UTC timestamps. Check order and universe isolation.
- **Status** Complete.

### WP2 - Acknowledge review submission and persist removal

- **Dependencies** None.
- **Files and interfaces** [TodoService](../../zet/services/todo_service.py), [To-do router](../../zet/web/todo_router.py), and the three review services linked under Current behavior.
- **Work** Move the To-do dispatch into `TodoService` and resolve it against the same app bound to the active universe. Reuse the typed reminder eligibility lookup and the existing workflow action for each owner. Accept the Character and Narrative `RUNNING` acknowledgement and inspect Minor Character's returned board review status. Surface its saved submission error as a failed To-do action. Keep the existing success response and missing or ineligible reminder behavior. Serialize the lookup and dispatch for To-do review requests using the existing workflow file lock at a single path per universe ledger. Release the SQLite read connection before dispatch. A second POST can then check the ledger after the first request settles, even if the worker finishes before the second request enters the workflow.
- **Work** Reuse the review-start event path for durable removal. In Character and Narrative, move the existing matching `board-filled` clear to after executor acceptance. Use the existing board lock and active-review set to keep another request from observing a staged review as accepted before submission. If submission raises, release the active marker and save a retryable failure for that attempt before surfacing the error. In Minor Character, add the matching clear after successful Luna submission using the existing owner keys and job ID. This gives its workspace action the same reminder lifecycle as the other two workflows. Use the existing event receipt and limit the clear to the reviewed board and reminder kind.
- **Acceptance** For each eligible owner, a successful POST leaves the source reminder absent in a fresh GET. A replay of its reminder ID cannot dispatch a second job. A submission failure retains the reminder and permits retry. Other boards, other reminder kinds, and review-completed events retain their existing behavior.
- **Validation** Exercise the real To-do transport and an isolated ledger with prepared dispatches for all three owners. Exercise the actual start branches with controlled executor or AI workflow success/failure, including Minor Character returning `FAILED`. Check overlapping POSTs, including a prepared worker that finishes immediately, stale IDs, failure followed by retry, and receipts preventing the old full-board event from restoring the row. Parse the changed Python modules with verified Python 3.
- **Status** Complete.

### WP3 - Update the visible row and verify integration

- **Dependencies** WP1 and WP2.
- **Files and interfaces** [Dashboard controller](../../zet/web/static/zet.js#L11935), [script cache key](../../zet/web/templates/index.html#L2526), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md#to-do), and [reminder lifecycle](../../Docs/DATA_MODEL.md#to-do-reminders-issue-264). Update the [Code Map](../../Docs/CODE_MAP.md#to-do-reminders-issue-264) for the new service entry point.
- **Work** Key the browser's pending review state by universe and reminder ID so a redraw keeps the action disabled. After `started: true`, remove the currently displayed matching row before waiting for a list request. Reuse the existing list request sequencing to supersede stale GETs and reconcile with one action-driven refresh. Keep the confirmation visible and handle the last row. On failure release the pending state, keep the row, and show the error. Guard settlement with the captured universe and existing cancellation conventions. Bump the script cache key.
- **Acceptance** A delayed POST, a concurrent Refresh returning stale data, a failed request, and a universe switch all meet the acceptance criteria above. Clear and Open workspace remain usable and no polling is introduced.
- **Validation** Run `node --check zet/web/static/zet.js` and a disposable Playwright check with prepared To-do requests. Run the approved fast baseline with `npm.cmd run test:e2e` in worker mode and review `git diff --check`. Record results and archive the plan after implementation.
- **Status** Complete.

## Validation scope

The maintained tests cover Character candidate review navigation and cleanup protections, Minor Character workspace lifecycle, Narrative render/retry/assembly, and queue universe ownership. They do not exercise the To-do list or Luna Review POST. The disposable HTTP, executor, and browser probes cover those contracts using temporary state and prepared responses. The fast suite runs against the isolated fixture described in [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).

## Risks and decisions

- The workflow save, executor, and reminder ledger are separate systems. Keep the existing best-effort ledger boundary. Preserve the review attempt fence so an accepted job remains authoritative if a later reminder write fails. Reuse the active job on retry where the workflow already supports it and avoid treating a post-acceptance ledger problem as a failed submission.
- The existing descending index serves persisted databases. For this advisory list, changing the query order is sufficient and avoids a storage migration.
- Pending state must survive a list redraw. A detached row or a disabled button alone cannot cover a Refresh initiated while the POST is outstanding.

## Progress and final results

Implemented oldest-first ledger ordering, serialized server-side Luna Review dispatch and reminder removal after accepted submission, and browser pending-state handling. Updated the To-do ownership documentation. `node --check zet/web/static/zet.js`, Python compilation for all five changed Python modules, and `git diff --check` passed. `npm.cmd run test:e2e` passed all 20 approved scenarios in 2.5 minutes.
