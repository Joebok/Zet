# Pose workspace overview and candidate boards

- **Status** Complete, ready for review
- **Issue** [Zet #339](https://github.com/Joebok/Zet/issues/339)
- **Planning baseline** `e7c1a20e` on `origin/main`

## Goal

Make Poses work like the Fitting Room. Open an outfit's Poses overview from Character Overview, scan locked poses by body view, open a dedicated board for each head turn, and start a run by choosing body views. Include newly harvested Pose renders in Recent Renders with a direct link to their candidate board.

## Current behavior

- [Character Overview](../../zet/web/static/character_hub.js) builds a heading and Fitting Room link for each Costume Dressing group. The [Dressing controller](../../zet/web/static/character_asset_container.js) already links to Poses. The [dashboard shell](../../zet/web/static/zet.js) activates only the Poses overview page and omits Pose from its scoped URL handling.
- [The Pose controller](../../zet/web/static/costume_poses.js) combines overview, per-pair run controls, source images, candidate history, and review in one page. [Fitting Room](../../zet/web/static/fitting_room.js) already demonstrates the overview-to-board navigation, shared card classes, fullscreen viewer, and return link that Pose needs.
- [CostumePoseService](../../zet/services/costume_pose_service.py) generates the four supported head turns for each of the eight body views. `overview` projects full candidate and review details for every pair. `pair_detail` calls it to extract one pair. `prepare_many` rejects missing or locked pairs and treats an approved prior selection as a retained selection. `prepare` reserves four slots and uses shared image production.
- `CostumePoseService.progress` reconciles and saves outputs from both the visible browser and [AIJobCoordinator](../../zet/services/ai_job_coordinator.py), including startup recovery. It never calls the shared `record_harvests` helper. [RecentRenderStore](../../zet/services/recent_render_service.py) already groups completed attempts by board and streams snapshots to generic **Open board** and **Review latest** actions.
- The maintained E2E suite covers Character Overview, candidate safety, and prepared render collection in adjacent workflows. Its inventory contains no Pose, private Fit board, or Recent Renders journey. See [Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).

## Desired behavior

- Each Costume Dressing group on Character Overview shows **Pose** next to **Fitting Room**, with a visible gap between the heading and actions and clean wrapping at narrow widths. The shortcuts carry the character, phase, universe, costume, and any outerwear.
- Poses shows eight body-view groups in the established order. Each group presents four head-turn cards. A card shows only the pair's locked image or an empty state, uses a transparent image background, and opens that pair's candidate board even when empty.
- A dedicated board shows four current candidate positions in slot order, identifies the outfit, body view and head turn, and links back to Poses. It uses Fitting Room card and action conventions. The board retains Pose review, prompt and input inspection, guidance, retry, select, lock, and unlock where applicable. Existing finished images remain usable when current source locks change or disappear.
- One top-level **Run Poses** button opens a dialog for body-view selection and Draft or Final quality. **Clear locked images** starts unchecked on each open. For each selected body view, the server considers all four supported turns. It skips a pair with missing required locks quietly. It also skips a locked pair unless clearing locks is enabled. A new pair run replaces the current working selection and slots with four fresh candidates of the chosen quality.
- Before changing any protected pair, show its body view, head view, effect and image preview, and require explicit approval for every selected or locked image affected. Clearing a lock also clears that image's selection, so one approval can describe both effects on the same image. Cancel, incomplete approval, and stale approval leave the affected images intact.
- Recent Renders shows one row per Pose pair with its count, latest image, and a link to the exact candidate board. A successfully committed harvest contributes once per attempt. Failed or stale responses contribute nothing.

## Ownership and constraints

- Keep admission, protected effects, and Pose state in `CostumePoseService` and `CostumePoseRepository`. The router binds and validates transport input. The browser handles interaction and rendering. Reuse the current universe guard, candidate image endpoint, preview machinery, action controls and shared fullscreen viewer.
- Keep schema version 1 and the existing pair keys, run/candidate IDs and ordered references. Current Costume Dressing canvas comes first and the current Head Image Edit lock second. Preserve older output, captured prompts and frozen inputs; clearing means resetting the active board. Retain legacy history as evidence outside the four slots. Preserve access to any historical candidate that is still the actual published lock, including its unlock action. Enforce current slot membership for new selections and locks.
- Use the existing Inventory journal and `preserve_and_unbind_workflow_locks` path for approved lock removal. Archived image bytes and their asset IDs continue to resolve for saved Narrative bindings. A failed preparation or failed publication transaction leaves that pair's previous state available.
- Protect active render and review ownership. Skip an in-flight pair and report it distinctly if necessary. A missing-source skip leaves any existing board as it was, including any lock. A never-run pair with missing sources stays empty. Finished-image source changes remain an informational **Ref image changed** notice. Follow [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md), [ADR 0091](../../Docs/DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes), and [ADR 0095](../../Docs/DECISIONS/0095-costume-pose-source-and-publication.md).
- Record new Recent Renders activity through harvest and existing recovery. The feed starts with newly harvested attempts. Older saved candidates stay available from their boards.

## Implementation packets

### WP1 - Project an overview and a single pair board

- **Dependencies** None.
- **Files and interfaces** `zet/services/costume_pose_service.py`, `zet/web/costume_pose_router.py`. Own `GET /api/costume-poses`, `GET /api/costume-poses/pair`, and scoped candidate previews.
- **Work** Share the existing pair identity and view ordering between projections. Keep the overview bounded to outfit scope, revision, per-pair locked-image identity and compact activity. Make pair detail read the same saved revision and only the requested pair and its relevant inputs. Return all four slot positions, review and source information, and saved history needed on that board. Use persisted lock state as the authority for the locked image, including when current inputs are unavailable. Keep historical lock/image lookup scoped to its pair and universe.
- **Acceptance and validation** Use disposable service and API checks for empty and existing schema-1 records, a saved lock with missing current inputs, an unlocked selection, a historical lock, and invalid or foreign pair requests. Compare overview and board revisions to the same record. Run Python syntax checks for touched files.
- **Status** Complete.

### WP2 - Plan and apply a protected body-view run

- **Dependencies** WP1's pair and scope contracts.
- **Files and interfaces** `zet/services/costume_pose_service.py`, `zet/repositories/costume_pose_repository.py`, `zet/web/costume_pose_router.py`. Own `POST /api/costume-poses/run/preview` and adapt `POST /api/costume-poses/run` for body-view selection.
- **Work** Use the same service planner for preview and submit. Validate quality and body-view IDs, deduplicate and expand via `pairs`, then classify pairs using current Dressing and Head locks, active work, and Pose lock state. Preview supplies a revision, eligible count, and scoped effect IDs and image identities. Submit takes the selected views, quality, explicit clear-lock option, expected revision, and approved effect IDs. Recompute the plan and require exact current approvals before any change. A no-op with zero eligible pairs is a normal result.
- **Work** Extend the existing pair preparation path with a replacement operation that stages all four frozen requests before changing the board. Recheck current source identities, active ownership and approved effects at commit under the same outfit lock used by the repository. Serialize journal recovery and Pose lock/clear mutations with that lock. Reset selection and previous-selection pointers, advance selection fencing, and replace active membership and review state in the durable commit. If a lock is cleared, include its release in that same journaled operation. Keep each pair atomic. If a later pair changes or preparation fails, report it without disturbing that pair or undoing earlier committed pairs.
- **Work** Dispatch only committed candidates through the existing Pose image-production path. Fence dispatch and settlement by run, candidate and attempt. Extend the existing Pose recovery path to resolve an interrupted handoff between board commit and dispatch so its reserved slots either resume once or become explicitly retryable. Preserve Stop and Retry entry points and their captured-input behavior; keep a changed-source fresh run distinct from a retry of an unchanged frozen attempt.
- **Acceptance and validation** Use a disposable fixture and prepared responses. Mix an eligible empty pair, a selected pair, an existing locked pair, a missing-source pair and active work in one run. Verify defaults, a no-op run, two body views, four candidates per admitted pair, both qualities and ordered inputs, cancel, missing/extra/stale approval, a source changing after preview, archived asset resolution, a failed preparation and a retry after interrupted dispatch. Verify an old attempt or review cannot refill cleared slots or restore an old selection.
- **Status** Complete.

### WP3 - Build the overview, dialog and dedicated board

- **Dependencies** WP1 and WP2.
- **Files and interfaces** `zet/web/static/costume_poses.js`, `zet/web/static/character_hub.js`, `zet/web/static/character_asset_container.js`, `zet/web/static/zet.js`, `zet/web/templates/index.html`, `zet/web/static/zet.css`. Use `page=costume-poses` and `page=costume-poses-board`, with `body_view` and `head_view` on the board route.
- **Work** Add a shared Pose URL builder for the existing Dressing shortcut, the new Character Overview shortcut, the overview cards and the board's return link. Integrate both pages with shell activation, direct entry, history, and universe selection. Reuse the Fitting Room and Character Overview card styles and fullscreen controls. Scope the transparent thumbnail treatment to the Pose overview, group the two outfit shortcuts so their spacing survives wrapping, and update the cache versions of changed dashboard assets.
- **Work** Render four overview cards per body view and move the existing candidate actions, prompt and source details, and review behind the dedicated board link. Keep the existing guidance scopes reachable. Use the run dialog for body views and quality. Preview each protected effect using the dashboard shell's `confirmProtectedEffects` callback in individual mode and send the IDs it returns. Pass it through activation as the Character Asset Container does. Require each affected preview to load before approval. Make cancellation and double-submit handling local to the active outfit.
- **Work** Refresh on entry, mutation, tab return and explicit Refresh. Poll compact progress for visible active pairs and reload detail when they settle. Dispose polling and ignore stale responses when the page, outfit, pair or universe changes. Refreshing active work must preserve dialog selections and in-progress review of effects.
- **Acceptance and validation** Run `node --check` for changed scripts and a disposable Playwright journey on wide and narrow viewports. Check Character Overview and Dressing entry, locked-only cards and transparent previews, empty-board links, all four positions, direct reload, back/forward, outfit and universe scope, dialog cancellation and confirmations, and navigation during active work. Inspect representative overview and board screenshots alongside the existing Fitting Room pages.
- **Status** Complete.

### WP4 - Publish Pose harvests to Recent Renders

- **Dependencies** WP1's scoped board data and WP3's destination route. Coordinate with WP2's attempt fencing in the same service.
- **Files and interfaces** `zet/services/costume_pose_service.py`, shared `record_harvests` in `zet/services/image_candidate_board_service.py`, and the existing Recent Renders stream and UI. The Pose service owns harvest publication.
- **Work** Publish each newly completed, owned candidate through `record_harvests` after saving its image path. Group by the stable Pose workspace ID and pair key. Key idempotency by candidate and attempt, keep character/phase/costume/outerwear/body/head route parameters, and supply the committed image path for the latest thumbnail. Use the coordinator's existing application and replay path so an interrupted or repeated settlement can publish the same attempt without duplicate rows or new timestamps on replay. Keep failed, unowned or superseded output out of the feed.
- **Acceptance and validation** With prepared outputs, verify collection without a Pose page open, a repeated application, completion of a second candidate on the same board, a second pair, and a failed or stale response. Verify the stream updates once per unique success, grouped counts and thumbnails match, and **Open board** opens the exact pair. Check existing non-Pose destinations still resolve.
- **Status** Complete.

### WP5 - Validate and update the owning docs

- **Dependencies** WP1 through WP4.
- **Files and interfaces** `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/CODE_MAP.md`, `Docs/DATA_MODEL.md`, `Docs/DECISIONS/0095-costume-pose-source-and-publication.md`, `Docs/Testing.md`, and this plan.
- **Work** Update the current Pose and Recent Renders guidance, including replacement and history semantics, the protected-lock transaction and the revised routing and service ownership. Record the revised replacement policy in the owning Pose ADR, record observed validation, and archive the plan after acceptance.
- **Acceptance and validation** Run `npm.cmd run test:e2e` under `ZET_WORKER_MODE=1` and `git diff --check`. The Character management scenario exercises the shared Character Overview entry, the Character Candidate Board safety scenario exercises existing review and protected cleanup, and the character-to-costume and unified AI queue scenarios exercise published source images and background collection. Use the disposable checks above for the direct Pose, Fitting Room layout and Recent Renders gaps. Use isolated fixture data and prepared responses. Permanent tests or separately invoked live checks require their existing approvals.
- **Status** Complete.

## Progress and decisions

- Traced from `origin/main` through the activation fix for issue #335, the current Pose and Fitting Room controllers, the per-pair repository and Inventory journal, the queue collector, and the Recent Renders snapshot.
- Clear means replacing active board contents while retaining saved render evidence and archived Inventory bytes. Missing prerequisites are checked before any approved effect is applied to that pair.
- Joe approved implementation with Go go go. Product changes and disposable planner, preparation and browser checks are implemented. The approved baseline passed 20 scenarios. Final revision validation and delivery remain in progress.

- The browser reuses the existing overview response for pair rendering. Pair service detail limits projection to its body group. Disposable browser checks cover wide/narrow empty boards and dialog defaults. Full live render quality remains outside this validation.

## Test deployment

The authorized updater staged commit `900554e56c57f3f811f6c3ebd4d5eef9acb8731e` and started it at `http://127.0.0.1:8082`. The release passed all 20 E2E scenarios, diff validation and `/api/health`. No live render was submitted.

## Final results

Implemented Character Overview shortcuts, locked-image overview cards and exact pair routes, a body-view run dialog, protected replacement through the shared Inventory journal, recovery of interrupted preparation, and Pose harvest publication to Recent Renders. Updated the owning component, code-map, data and policy docs. The approved E2E suite passed 20 scenarios. Python compilation, JavaScript syntax, git diff --check and disposable planner/preparation/journal/recovery/feed/browser checks passed. The baseline emitted a non-fatal storage-maintenance lock contention warning.

The browser retains the existing full overview payload for navigation and filters it to one pair for board presentation. Live provider rendering and Production deployment remain unverified. Test staged revision `900554e56c57f3f811f6c3ebd4d5eef9acb8731e`; its 20-scenario suite and health check passed at `127.0.0.1:8082`. No outfit-specific render was run because the Test library has no issue-owned prepared Pose fixture. Older candidates remain evidence outside current working slots. Review the draft PR and authorize Test deployment for acceptance of a real outfit.
