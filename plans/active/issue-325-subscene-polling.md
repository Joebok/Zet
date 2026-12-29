# Keep Narrative subscene results current

- **Status** Active, awaiting implementation approval
- **Issue** [Zet #325 - Polling on subscenes](https://github.com/Joebok/Zet/issues/325)
- **Planning base** `defd2ae0`

## Goal

Keep an open Narrative subscene current after queuing prompt writing or image generation. Show the generated prompt or completed candidate in the same workspace when the result is ready. Poll the visible target only while it has active work.

## Current behavior

- In [`narrative.js`](../../zet/web/static/narrative.js), `initialize()` calls `loadPage()` and then starts a two-second interval. Every later `loadPage()` clears that interval. Scene-card links, the target selector, and actions that reload the workspace reuse the same mount and call `loadPage()`. That path never re-arms the timer. A browser reload remounts the controller, and the target detail read can pick up settled work. A disposable Node harness using the current functions and browser-style timer IDs reproduced one interval after initialization and zero after in-app navigation or another `loadPage()`.
- The controller already knows how to refresh a target. `poll()` reads compact job/slot statuses, uses `updateLive()` for active-only status changes, and fetches detail for settlement. `mergeTarget()` applies the generated prompt and candidate image through the existing board while preserving dirty fields and in-progress placement edits. The current revision and board epoch guard against late responses.
- The [Narrative router](../../zet/web/narrative_router.py) delegates `GET /targets/{target}/progress` and the target detail GET to [`NarrativeGenerationService`](../../zet/services/narrative_generation_service.py). Both reconcile the target under the repository lock. Compact progress includes job IDs, slot occupants, attempt IDs, statuses, and the Luna Review status. The detail response contains the applied prompt and candidate image data.

## Desired behavior

- From Narrative's scene page, open a subscene using its card, queue **Write Prompt**, and stay on the target. The generated prompt appears and the prompt operation settles without navigation or a browser reload. **Update Prompt** uses the same path.
- Queue an image on that subscene. Its slot updates to show a usable candidate image and actions as soon as the result is applied. A failed image shows its failure and Retry becomes available. Retrying or queuing another job after idle starts polling again.
- Opening a target with work still pending resumes polling. Opening a target with a saved result shows it on entry. The same lifecycle works for the existing Backdrop and Final Assembly target boards.
- Keep approximately two seconds between compact reads while the visible target is active, with one poll sequence in flight. Fetch full detail on a change that needs it, including settlement, and on the existing tab-return refresh. Stop recurring reads when the target settles, is hidden, or is left. On return to a visible target, reconcile once and resume recurring reads only if it still has active work.
- Delay or failure of a progress or detail read leaves the last good board visible. A later successful poll reconciles the result. A delayed response from a previous target, universe, or board revision cannot overwrite the current page or a newer edit.

## Implementation design and scope

Own one target-scoped timeout in the existing Narrative mount. Arm it after the target board loads and after job responses are applied, including retry and Luna Review. Reconcile the timer when the board state changes and after a poll sequence finishes. Use the existing active job predicate in the [Narrative board adapter](../../zet/web/static/narrative_candidate_board.js), the visible slots, and the Luna Review state to determine whether active work remains. Let the next timeout run only after the current progress/detail sequence finishes. When a tab-return refresh is temporarily blocked by an in-flight read, mutation, or image editor, coalesce it into one refresh when the current target can accept it.

Use the existing `/progress` and detail contract, `updateLive()`, and `mergeTarget()`. Keep foreground actions, autosave, and board rendering on their existing paths. Server queue collection and persistence stay with their current service owners, including [the shared coordinator](../../zet/services/ai_job_coordinator.py). Polling applies to the open target workspace. Story and scene lists refresh through their existing navigation paths.

Preserve the [universe and frozen-job invariants](../../Docs/INVARIANTS.md), [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md) for finished images, and [ADR 0091](../../Docs/DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes) for idle reads. Update the active polling description in [Narrative](../../Docs/COMPONENTS/NARRATIVE.md) and record observed validation in [Testing](../../Docs/Testing.md). The maintenance map continues to point to the same controller and service.

## Implementation packets

### WP1 - Restore target polling and result application

- [ ] **Status** Pending
- **Dependencies** Existing Narrative board and progress/detail endpoints.
- **Files and interfaces** `zet/web/static/narrative.js` around `loadPage`, `updateLive`, `poll`, `disposeBoard`, and visibility/unmount hooks. `zet/web/static/zet.js` and `zet/web/templates/index.html` own the browser asset version references if a version bump is needed for rollout.
- **Work** Capture the before-fix run from the planning base using the disposable browser journey in WP2. Replace the initialization-only interval with one re-armed timeout. Start it from the mounted board and accepted job state, including actions that rebuild the same page. Stop it when the target is inactive, hidden, or disposed. Resume after busy actions and image editor close. Preserve the existing epoch/revision guards across both reads and check that the target is still visible and able to merge. After a stale or failed read, re-evaluate the current target and keep observing any outstanding work. Keep the terminal transition pending until full detail has been accepted so an interrupted detail read cannot lose the result. Preserve candidate/attempt identity checks when applying compact updates.
- **Acceptance** The open subscene picks up generated prompt text, completed candidate images, and retry outcomes. A second job starts polling after idle. No overlap, hidden or settled polling, or cross-target updates occur.
- **Validation** Run `node --check zet/web/static/narrative.js` and the focused S3 command below. Run `node --check zet/web/static/zet.js` if changed.

### WP2 - Verify navigation, result settlement, and request cadence

- [ ] **Status** Pending
- **Dependencies** WP1.
- **Files and interfaces** Read the approved scenario and prepared-answer helpers in `tests/e2e/fast.spec.mjs`. Use a disposable Chromium check backed by the isolated `tests/e2e/server.py` fixture. Update the Narrative component, Testing record, and this plan.
- **Work** Run the same disposable browser journey before and after the fix. Navigate from a scene to its subscene using the card. Take job IDs from the browser's submission responses, deliver prepared File Proxy envelopes, and assert updated prompt text and a loaded candidate image without test-side reads of target detail to force collection. Use the browser's normal request stream to verify compact reads during work, one terminal detail refresh in the ordinary case, and zero recurring target requests across multiple idle or hidden polling intervals. Exercise queue-after-idle, return with pending work, and a held old-target response followed by a target switch with work active on the new target. Check a failed detail read followed by recovery while staying on the same page.
- **Acceptance** The browser journey distinguishes the failing and fixed revisions. S3 still verifies interview review, render failure/retry, image selection/lock, assembly, and persisted output. Neither prepared-response check depends on real model or image processing.
- **Validation** Run the disposable journey and approved suite below. Review the diff, record results, and archive this plan after implementation acceptance is met.

## Validation after approval

Run in the issue worktree with `ZET_WORKER_MODE=1` and the [isolated E2E fixture](../../Docs/Testing.md#commands-and-prerequisites). Run suites serially.

```powershell
$env:ZET_WORKER_MODE = "1"
node --check zet/web/static/narrative.js
npm.cmd run test:e2e -- --grep "narrative interview, prompt, render, retry, and final assembly persist"
npm.cmd run test:e2e
git diff --check
```

S3 opens targets with `page.goto()` and uses fixture detail requests to observe settlement. S3 provides regression coverage for applying prepared results. Use the disposable check to verify polling after an in-app route change and measure the request cadence. Save its observed requests and outcomes with the validation record, then remove the temporary scenario from the maintained test directory. Live Narrative and Test deployment are outside this plan's validation.

## Risks and decisions

Simply restarting an interval on each page load would restore the normal path, but would keep waking an idle mount and leave several restart and cleanup paths to coordinate. A single active-only timeout keeps the wake and stop decisions with the visible target and follows ADR 0091. Keep the current cadence because there is no evidence that changing the frequency would solve the report.

A slow response can cross a route change or action. Keep the existing epoch and revision fence and check it after each await. Treat terminal compact data as a reason to fetch detail before updating the board's last known active state, so a temporary detail failure remains recoverable.

## Planning results

Confirmed the timer lifecycle in a disposable Node harness against the planning base. Pending approval, the browser reproduction, implementation, and E2E validation are open.
