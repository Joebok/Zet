# Make Downtime Now queue eligible boards and explain skipped work

Status: active, approved for implementation

Related issue: [Zet #260](https://github.com/Joebok/Zet/issues/260)

Prior behavior: [Zet #192](https://github.com/Joebok/Zet/issues/192)

Planning baseline: `9ff7ebc113869446cd9419ee0c41fff91e7a0c55`

## Goal

When Downtime Now is available and a listed board is eligible, queue ordinary Final renders into its empty slots within the current allowance. When a pass queues nothing or only makes partial progress, explain what prevented the remaining work and identify the affected boards.

## Current behavior and evidence

- `zet/web/downtime_render_router.py` delegates to `AIJobCoordinator.run_downtime_now`. The coordinator waits for its shared lease and checks storage. `DowntimeRenderService.run_now` validates the visible enrollment snapshot, rechecks activity and the budget, then uses the same `_admit` loop as the scheduled sweep.
- Enrollment and global availability do not prove per-board readiness. `_admit` reduces expected domain errors to a skipped count and similarly counts open, zero-reservation boards as skipped after the allowance runs out. `downtime_render.js` reports counts alone and describes reserved slots as queued. A reservation may survive a publication failure. In particular, `CharacterAssetContainerService.generate` handles individual dispatch failures by reading the latest saved board and continuing.
- During a read-only production check after the report, the listing showed Downtime Now enabled while the scheduled estimate showed waiting. All 17 enrolled boards were Costume Dressing boards with eight empty slots each and no current candidate locks. Five lacked a selected image for the matching base view. Ten more had a missing or invalid selected Dressing reference under their saved mode. The last two passed the saved selection and publication-field checks. The production symptom is therefore explained for 15 boards by valid domain prerequisites. The last two still need Inventory approval, file availability, Final compilation, render profile and queue publication verification.
- Production access logs show both HTTP 409 and HTTP 200 responses for the manual endpoint. They contain neither the reject reason nor the successful response counts. The historical zero-queue cause for the last two boards remains unconfirmed.

## Desired behavior

- A ready board within the submitted snapshot reserves and publishes Final work through its existing domain path even if other listed boards lack prerequisites. The action identifies which boards could not stage work and gives the domain reason.
- A budget-limited pass distinguishes boards deferred by the allowance from boards that fail prerequisites. The result distinguishes successful publication from retained or uncertain reservations when those differ. Full, locked and changed enrollments retain their existing treatment.
- An actual activity, budget, storage, lease or episode rejection is visible with its existing meaning. An MP4 estimate cannot enable image admission. Automatic passes retain their existing timing and guards.

## Impact and constraints

- `DowntimeRenderService` owns the shared pass, reason classification and response summary. The Character domain owns Costume Dressing reference resolution, Final preparation and dispatch evidence. Keep `AIJobCoordinator` and the HTTP router at their current boundaries. Other consumers of the shared fill contract include Minor Character, Narrative and Image Generation.
- Preserve the shared coordinator lease, universe and enrollment ID fences, domain board locks, existing empty-slot allocation, Final reference integrity, one allowance per proxy idle episode and conservative handling of uncertain publication. Charge retained reservations to the budget. Keep eligible incomplete or prerequisite-blocked boards enrolled and preserve the established full/locked enrollment cleanup.
- Keep the current on-disk contracts. Use the existing domain validation and evidence. Avoid an extra readiness scan on page load or a separate dispatcher. Keep new diagnostics scoped to submitted, visible board identities and use safe operator messages for expected failures.
- [ADR 0067](../../Docs/DECISIONS/0067-downtime-rendering.md) and [ADR 0074](../../Docs/DECISIONS/0074-downtime-render-budgets.md) own the admission policy. Update the manual-result contract in ADR 0067 and record validation in [Testing](../../Docs/Testing.md). Update the [code map](../../Docs/CODE_MAP.md) only if ownership or a major entry point moves.

## Implementation packets

### WP1 - Reproduce and fix missed Costume Dressing admission

- Dependencies: Approved plan.
- Files and interfaces: `zet/services/character_asset_container_service.py` and the specific existing Final compilation, reference or dispatch owner identified by reproduction.
- Work: For the two boards that passed saved-field checks, read the matching Inventory status and reference availability, saved mode and Final profile without triggering a live pass. Recreate one representative ready board in a disposable workspace with a fake publisher. Drive the existing Costume Dressing adapter from reference resolution through durable reservation and publication. Record the observed domain failure for the remaining boards. Correct a confirmed domain defect only if the disposable reproduction demonstrates one.
- Acceptance: A matching ready board queues within the allowance. A blocked board leaves its slots and enrollment intact and its reason is reported. The check distinguishes failure before reservation from failure during publication.
- Validation: Run a disposable Python check with a valid Costume Dressing board and a reproduction of the observed blocker, using the actual domain adapter and a temporary queue with fake transport.
- Status: complete. The read-only inspection explains the immediate issue for 15 of the 17 enrolled boards through missing Dressing references. No production render was dispatched. The remaining two boards had populated saved references, but their Inventory and queue readiness were not changed or verified. The backend now returns domain prerequisite messages so the next attempt identifies any blocker for those boards.

### WP2 - Return actionable results from the shared pass

- Dependencies: WP1 identifies the failing boundary and the evidence available at dispatch.
- Files and interfaces: `zet/services/downtime_render_service.py` and `zet/web/static/downtime_render.js`. Preserve the route and existing HTTP rejection handling.
- Work: Preserve the reservation counter for accounting. Report board-level prerequisite and no-allowance outcomes using the validated identity and enrollment snapshot. Use the existing changed/full/locked summary. Render zero-queue reasons in the existing action feedback. Keep scheduled passes on the same admission path with existing logging and fencing.
- Acceptance: A mixed pass queues the eligible board even if an earlier board is blocked. A zero-queue result explains prerequisite and budget blockers. Budget deferral, an enrollment replaced after listing, and uncertain publication remain distinct. Describe domain slot reservations as reservations, since the shared adapter cannot confirm provider completion or every contained dispatch.
- Validation: Exercise the real route with temporary roots and fake publishers. Check the existing Tools page with a disposable mocked response for successful, zero-queue and partial feedback. Run `node --check zet/web/static/downtime_render.js`.
- Status: complete. The shared admission response now distinguishes prerequisite blocks and budget deferrals per listed board. The Tools page reports reservations and displays those reasons.

### WP3 - Verify shared behavior and document the result

- Dependencies: WP1 and WP2.
- Files and interfaces: [Testing](../../Docs/Testing.md), [ADR 0067](../../Docs/DECISIONS/0067-downtime-rendering.md), this plan and the approved E2E suite.
- Work: Verify a representative completed board, budget exhaustion, automatic/manual episode fencing, stale enrollment, and a publication failure that leaves a reservation. Check the other fill adapters against any shared result-contract change. Record the observed cause and validation, then archive the plan after implementation is complete.
- Acceptance: Existing protected/completed state and normal queue behavior survive the change. A mixed manual pass and the zero-queue case are both verified in isolation.
- Validation: Run the targeted disposable checks and `npm.cmd run test:e2e` with `ZET_WORKER_MODE=1`. Run `git diff --check` and review the final diff. The maintained suite covers adjacent workflows. Disposable checks cover manual downtime because development dispatch remains disabled.
- Status: complete.

## Progress and decisions

- Read the current service, transport, browser and domain paths at the fetched main revision. Inspected production access logs and performed read-only listing and board checks. No live admission request was sent.
- Planning follows the existing manual-policy exception for wait time and cadence. The timing estimate, shared admission budget, protection rules and MP4 lifecycle remain governed by the existing ADRs.
- Joe approved implementation with “Go go go.” On resumption, the host GitHub CLI successfully removed `needs-input` and `plan-ready` and applied `in-progress`.
- Disposable mixed-admission check passed for blocked, reserved and budget-deferred boards. Python compilation, `node --check zet/web/static/downtime_render.js` and `git diff --check` passed.
- A second disposable check confirmed already-full boards still consume enrollment when the remaining budget is zero.
- `npm.cmd run test:e2e` passed all 20 approved scenarios. The Playwright browser cache was kept in the ignored issue worktree results directory through setup and execution.
- The plan review comment is published on issue #260. The resume transition to `in-progress` succeeded through `gh issue edit`.

## Final results

The dashboard explains board-level prerequisite and budget skips and labels slot reservations accurately. Per-board results are additive to the existing response contract. Existing enrollment cleanup, stale-enrollment accounting, shared lease and episode claim remain in place. The two production boards with populated saved reference fields remain unverified beyond those fields. No live downtime admission was run.

Validation passed the disposable mixed-board and zero-budget/full-board checks, Python compilation, browser JavaScript syntax, all 20 approved E2E scenarios and `git diff --check`. No permanent tests, live renders, production library mutations or deployment were performed.
