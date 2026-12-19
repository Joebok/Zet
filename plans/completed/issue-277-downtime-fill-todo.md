# Downtime Fill options and To-do board review
Status: complete
Related issue: [#277](https://github.com/Joebok/Zet/issues/277)
Branch: `codex/issue-277-downtime-fill-todo` in `C:/Users/Joe/.codex/worktrees/issue-277/Zet`

## Goal

Make image downtime filling an explicit, default-off Config choice with an editable idle wait and Draft/Final quality. Use that quality as the threshold for full-board To-do reminders. Offer a direct Luna Review action on eligible board-filled reminders. Test may opt in through its own Config; development sessions retain the documented no-downtime-dispatch boundary. No existing saved candidates or enrollment records are migrated.

## Current behavior

- `ConfigService._downtime_minutes` reads `AIHarvest.DowntimeIdleMinutes` (default 30), but the Config form and `PipelineControlService.save_automation_settings` do not expose it. `ConfigService.downtime_settings` validates the time/budget fields and `DowntimeRenderService` rereads them on passes.
- `DowntimeRenderService.enabled_for_app` rejects development/held-copy sessions; sweep, manual availability, next-run projection and enrollment use that gate. There is no image-downtime master switch. All four domain `fill_downtime` adapters hardcode Final. `DowntimeAllowance` budgets using Final runtime.
- `TodoService.record_full_board` checks for eight completed images without quality filtering. Character containers, Minor Characters, Narrative and named Image Generation call it after harvest. Character, Minor and Narrative candidate records carry `render_mode`; Image Generation assignments carry quality, and its named asset has a single board. To-do's ledger has idempotent event receipts and does not reconstruct older events.
- `zet.js` renders Open workspace and Clear for every To-do row. Character, Minor and Narrative have Luna Review actions/routes; named Image Generation does not. The board review services already own running state, completion and reminder clearing.
- Current owners: [code map](../../Docs/CODE_MAP.md#current-maintenance-routes), [data model](../../Docs/DATA_MODEL.md#downtime-rendering), [candidate boards](../../Docs/COMPONENTS/CANDIDATE_BOARD.md), [dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), [ADR 0067](../../Docs/DECISIONS/0067-downtime-rendering.md), [ADR 0074](../../Docs/DECISIONS/0074-downtime-render-budgets.md), and [Testing](../../Docs/Testing.md). Current fast scenarios cover surrounding workflows, not the new Config/To-do combination.

## Desired behavior and shared decisions

1. Config exposes `Downtime Fill Enabled` (Boolean, default Off), `Wait time (minutes)` (positive integer, default 30), and `Downtime Fill Quality` (`draft` or `final`, default `final`). Missing keys use these defaults. Save, reload, and validation share the authoritative Config contract. Opting in on Test uses the same configuration and admission path as production. The development-session dispatch prohibition remains.
2. The master switch gates image downtime enrollment and both automatic and manual image admission, including the displayed availability/next-run reason. Turning it Off does not erase saved board enrollments or cancel accepted jobs; turning it back On can resume them. MP4 scheduling retains its separate policy.
3. The selected quality is captured for each admitted image pass and passed to each domain adapter. Draft queues Draft, Final queues Final. Existing retry inputs remain frozen. Time budget remains conservative and safe for the selected quality: check whether the existing Final runtime estimate should remain the allowance for Draft or whether an established Draft estimate exists; do not invent a new setting.
4. A board-filled reminder requires all eight current slots to have completed images that meet the current Config threshold. `final` admits Final only; `draft` admits Draft or Final in any combination. The same helper applies to all four producers. Avoid reinterpreting or reviving dismissed historical reminders on Config changes. Image Generation's assignment quality must be read from saved assignments rather than synthesized as Final.
5. Board-filled To-do rows offer Luna Review when that board has an existing review route. Starting it uses the same backend action and state handling as its workspace, reports an actionable result, prevents duplicate submissions, and refreshes the row when the review changes the ledger. Never manufacture a review result from a To-do click.

## Impact analysis

- Config and transport: `config.toml`, `zet/services/config_service.py`, `zet/services/pipeline_control_service.py`, `zet/web/app.py`, `zet/web/templates/index.html`, `zet/web/static/zet.js`.
- Downtime: `zet/services/downtime_render_service.py` and four `fill_downtime` adapters in `character_asset_container_service.py`, `minor_character_service.py`, `narrative_generation_service.py`, `image_generation_workspace_service.py`; retain repository identity/episode and queue fencing.
- To-do: `zet/services/todo_service.py`, four harvest producers (including `ad_hoc_image_generation_service.py`), `zet/web/todo_router.py` only if a thin action route is needed, and `zet/web/static/zet.js`. Prefer a service-side action dispatch that reuses each existing review owner and validates the saved reminder's universe, kind, owner and live board before invoking it. The browser must not construct privileged review URLs from untrusted row JSON.
- No schema migration is expected. Existing `AIHarvest` keys gain defaulted values; To-do event receipts and ordered board slots remain intact. Update the owning downtime, To-do, UI and code-map docs only where behavior or ownership changes.

## Invariants and constraints

- Preserve universe binding, queue ownership, durable reservation counting, idle-episode fencing, lock protection, and candidate order. Config Off blocks new image admissions, including manual Downtime Now, without touching accepted jobs.
- Keep `ZET_WORKER_MODE=1` for coding and isolated tests. Dev runs must never dispatch downtime image renders or scheduled video exports. Test deployment or live Test execution requires Joe's separate authorization.
- No permanent tests, new scenarios, expanded maintained coverage, or live Narrative check without approval. Use disposable checks for the new contract and the approved fast suite for regression.
- Decision from Joe: only offer Luna Review where the board already supports it. Named Image Generation retains Open workspace and Clear.

## Implementation steps

### WP1 - Config contract and form

- Dependencies: none.
- Files/interfaces: `config_service.py` owns defaults/validation; `pipeline_control_service.py` and `web/app.py` carry settings; `index.html` and `zet.js` render/edit them; `config.toml` records default Off.
- Work: Expose the three options through the current automation settings contract. Validate Boolean, positive integer and enum with identical file/form rules; make the current wait setting editable. Confirm saved values survive reload.
- Acceptance: Missing keys resolve to Off, 30, Final; invalid values are rejected; the Config page round-trips all three.
- Validation: disposable Config load/save/API probe and browser form check; `node --check zet/web/static/zet.js`.
- Status: complete.

### WP2 - Shared downtime gating and quality

- Dependencies: WP1.
- Files/interfaces: `downtime_render_service.py` owns master gate, pass snapshot and adapter dispatch; four domain `fill_downtime` methods accept explicit quality; existing queue methods retain frozen retry behavior.
- Work: Apply the switch consistently to enrollment, automatic/manual admission and projection. Pass quality through the typed dispatch to existing generators. Preserve episode/allowance accounting and ensure any budget choice is documented. Confirm Test is controlled by Config rather than an environment-name exclusion, while development remains blocked.
- Acceptance: Off prevents new image requests without deleting enrollments; On with Draft queues Draft, On with Final queues Final across four board families; Test can opt in; Dev cannot dispatch.
- Validation: disposable mocked activity and domain-adapter probes for Off/On, Draft/Final, Test/Dev, locks and episode fencing; existing fast scenarios relevant to affected boards.
- Status: complete.

### WP3 - Quality-aware To-do producers

- Dependencies: WP1; WP2's quality contract.
- Files/interfaces: `todo_service.py` owns shared threshold evaluation; four harvest producers supply accurate saved candidate or assignment quality. No To-do schema change.
- Work: Centralize the eight-slot completion/quality check and call it from each durable harvest owner. Inspect the Image Generation assignment and saved job contracts before choosing its projection. Keep event IDs and clearing semantics stable.
- Acceptance: Eight Final images trigger in either setting; Draft or mixed boards trigger only when quality is Draft; partial, failed or unavailable slots never trigger. Repeated harvest remains idempotent.
- Validation: disposable ledger and producer probes for all four families and mixed quality; existing task-flow E2E scenarios as applicable.
- Status: complete.

### WP4 - To-do Luna Review action

- Dependencies: WP3; scope decision resolved by Joe.
- Files/interfaces: `todo_service.py` and optionally `todo_router.py` own verified action eligibility/dispatch; `zet.js` owns row control, feedback and refresh; existing review services remain authoritative.
- Work: Add the shortcut only for supported board-filled owners, reuse existing review operations, check current board availability and running state, and display completion/failure without losing the row's Open/Clear actions. Respect active universe and stale-reminder behavior.
- Acceptance: Eligible board-filled cards start the same Luna Review as the workspace; duplicate clicks are fenced; unsupported/stale cards give a clear path to the workspace and no unintended job.
- Validation: disposable API/browser check with prepared review responses for Character, Minor and Narrative; check universe mismatch and stale row handling; `node --check zet/web/static/zet.js`.
- Status: complete.

### WP5 - Documentation and final validation

- Dependencies: WP1-WP4.
- Files/interfaces: `Docs/DATA_MODEL.md`, `Docs/CODE_MAP.md`, `Docs/COMPONENTS/CANDIDATE_BOARD.md`, `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/Testing.md` as affected; update ADR 0067/0074 only if their durable decision changes.
- Work: Record actual Config, quality, To-do and Test/Dev behavior; review final diff and packet results. Complete and move this plan to `plans/completed/` after implementation and observed validation.
- Acceptance: Docs and source agree; no unrelated files or persistent new test scenarios.
- Validation: approved `npm run test:e2e`, `git diff --check`, targeted Python compilation and changed JS syntax checks. Record exact results and gaps.
- Status: complete.

## Validation

`C:/Python314/python.exe -m compileall -q zet/services zet/web`, `node --check zet/web/static/zet.js`, and `git diff --check` passed. The approved `npm.cmd run test:e2e` suite passed all 20 scenarios. A disposable To-do ledger probe passed Final-only, mixed-quality rejection in Final mode, and mixed-quality acceptance in Draft mode. Real downtime dispatch, Test deployment, and live provider processing were not run.

## Risks and alternatives

- Saved `board-filled` reminders reflect the quality policy when created. Avoid a read-time sweep or retroactive backfill that would defeat dismissal receipts. A Config change applies to later harvest events.
- Image Generation's named asset is one board with quality on assignments. The producer must use persisted quality, and its lack of Luna Review remains a product decision above.
- Manual Downtime Now and MP4 exports share activity visibility but not image admission. The master image switch must not silently disable MP4.

## Progress and decisions

- 2026-12-19: Issue and current `origin/main` inspected. Isolated branch/worktree created before plan write. `in-progress` applied. Planning only; no product source edited.
- 2026-12-19: Joe approved implementation and confirmed review actions only for boards with existing Luna Review support.
- Config controls and validation, quality-aware downtime dispatch, To-do quality filtering, and supported-board review actions are implemented. Documentation updated. Approved E2E and focused checks passed. Commit `4cce1adf` is on the issue branch and draft PR 278 is open.

## Final results

Downtime Fill now defaults off and supports configured idle wait and quality. The setting gates image board enrollment and admission while preserving scheduled video export behavior. To-do board-filled reminders use the configured quality. Character, Minor Character and Narrative cards can start their existing Luna Review. Image Generation cards link to their workspace.

Validation passed: Python compilation, `node --check zet/web/static/zet.js`, `git diff --check`, all 20 approved E2E scenarios, and disposable To-do quality probes. Real downtime dispatch and Test deployment were not run.
