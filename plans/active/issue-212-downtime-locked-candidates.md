# Downtime Fill only for boards without locked candidates

Status: active, implementation complete; approved E2E baseline passed.
Related issue: [Zet #212](https://github.com/Joebok/Zet/issues/212).
Planning date: 2026-12-11.
Inspected base: `46b96198dec3243c00a01617132d7c90301ae114` from fetched `origin/main`.
Branch: `codex/issue-212-downtime-locked-candidates`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-212/Zet`.

## Goal

Prevent unnecessary downtime renders once a Candidate Board contains a locked
candidate. Apply the rule both when enabling Downtime Fill and immediately before
staging jobs. Encountering a locked candidate disables that board's enrollment
and continues normally, without an error or per-board warning.

This is an admission change. Existing queued/running jobs, completed images,
selection, locking, publication, foreground generation and MP4 scheduling retain
their existing behavior. No migration, dependency or permanent test is proposed.

## Current behavior

- `zet/services/downtime_render_service.py:DowntimeRenderService.set` validates
  identity and the development-session guard, then writes enrollment without
  inspecting the board. The HTTP router and shared toggle already return and
  display the persisted `enabled` value.
- `DowntimeRenderService.fill` dispatches four typed identities to their current
  domain owners. Each `fill_downtime` holds its domain lock and calls
  `fill_downtime_slots`. That helper considers only empty slots and the allowance;
  it returns `DowntimeFillResult(full, reserved)`.
- Automatic `sweep` and manual `run_now` share `_admit`. It fences enrollment IDs,
  consumes full boards, preserves partial boards, accounts for durable reservations
  and protects the shared idle episode. Domain prerequisite failures are skipped.
- Character Asset Containers, Minor Characters and Narrative target records store
  candidate IDs in `slots` and lock flags in `candidates[id].locked`. Their shared
  `image_candidate_board_service` rules treat current slot membership as ownership.
  Draft and Final candidates share a board. Minor Character STYLE has a private
  lock; official views publish through their domain owner.
- Image Generation asset records have slot assignments and `selected_slot`, but
  no candidate lock state. `publish` copies/updates Inventory without establishing
  a board lock. Selection or publication must not be invented as a lock surrogate.
- `local_character_overview_service.py:enable_downtime` filters the current
  published-lock projection, calls `set` per unlocked view, then unconditionally
  reports each attempted view as enabled. A publication projection is not an
  authoritative substitute for the candidate's own lock flag.
- Existing documentation describes full-board consumption but not locked-board
  consumption. The approved E2E suite exercises surrounding workflows, without
  direct coverage of this downtime rule.

## Desired behavior and acceptance criteria

1. Enabling a board with any locked candidate in an occupied current slot returns
   normal success with `enabled: false`, leaves no enrollment for that identity,
   and submits no job. An existing enrollment is removed by the same operation.
2. A selected but unlocked candidate does not prevent enrollment or filling.
   A locked candidate outside current slot membership does not stop this board.
3. Either Draft or Final locks stop filling. Minor Character STYLE locks count.
   A lock in another view, target, costume/outerwear combination or universe does
   not stop the requested board.
4. When an enrolled board becomes locked, the next eligible automatic or manual
   admission pass detects the lock under the domain lock before reserving any
   slots. It consumes only that current enrollment and continues to later boards.
5. Locked-board consumption still works when allowance is zero, including an
   already-used idle episode reached by the automatic pass. It reserves zero,
   consumes no allowance and creates no persistent empty-pass episode claim.
   Existing manual eligibility gates continue to apply.
6. Unlocking later does not re-enroll the board. The user can explicitly enable
   it again. Missing render prerequisites on an unlocked board continue to allow
   enrollment, with prerequisite admission checks deferred until actual staging.
7. Lock presence depends on saved board state, without inspecting current source
   files, prompt freshness, publication availability or image hashes. Completed
   image production records and bytes are unchanged by this admission decision.
8. The toggle reflects the server's returned state without an error. Character
   Overview reports only views actually enrolled. Manual aggregate feedback stays
   accurate without classifying a locked board as full or failed.
9. Image Generation continues its existing enrollment and fill behavior because
   it currently has no candidate lock. Its selected/published candidates do not
   silently acquire new stopping semantics.

## Solution architecture and impact

Keep the policy in the existing downtime admission owner and reuse the domain
adapters, rather than adding independent lock readers or a new scheduler.

- Extend the in-memory `DowntimeFillResult` with a backward-compatible `locked`
  flag defaulting to false. Keep `full` as the literal empty-slot result and
  `reserved` as actual durable reservations.
- Extend `fill_downtime_slots` with an optional candidate mapping. Validate the
  limit, inspect lock flags only for IDs in its supplied slots, and return a
  locked result with zero reservations before invoking the staging callback.
  A zero-limit call performs no generation or render-prerequisite validation.
- Character, Minor Character and Narrative adapters pass their current candidate
  mapping while holding their existing domain lock. Image Generation keeps the
  current assignment-only path and the default false lock result. No general
  candidate selection/locking rules need to change.
- Reuse `fill(identity, limit=0)` in `set` when enabling to observe the domain's
  current board state through the same typed dispatch. Persist false when the
  result is locked. A full but unlocked board keeps its existing enrollment
  behavior, to be consumed by ordinary admission. Disabling does not need to
  load a board and must still work for missing/stale board identities.
- `_admit` consumes a locked result using the existing enrollment-ID fence and
  repository lock. Add a separate aggregate `locked` count, defaulting to zero,
  rather than overloading `full`, `skipped` or `failed`. The Tools summary can
  report the combined number of boards turned off without special lock warnings.
- The overview shortcut must honor `set(...)["enabled"]` before adding a view
  to `enabled_views`. Existing shared toggle code already honors this response;
  retain its transport and refresh contract.

The enable-time observation and enrollment write are not a cross-store
transaction. If the board locks immediately after that observation, enrollment
may briefly exist; the staging-time observation under the domain lock is the
authoritative guarantee against new reservations. Do not add lock callbacks,
background scans or reverse domain-to-enrollment locking to close that harmless
window. The scheduler retains its existing repository-then-domain lock order.

No creative serialization or enrollment version changes are needed. The only
additive HTTP data is the manual admission summary count; existing callers remain
compatible.

## Invariants and constraints

- Preserve universe binding, ordered inputs, ownership, attempt fencing, receipt
  recovery, enrollment-ID fencing and the shared coordinator lease.
- Inspect locks before any generation prerequisite checks or staging callback.
  Domain reads may retain their existing recovery behavior; a zero-limit probe
  must not create asks, slots, rendering jobs or a new generation attempt.
- Keep durable-reservation accounting and uncertain-failure behavior intact.
  Consuming a locked board is a successful terminal enrollment result, not an
  exception. It must not suppress a later real failure or release an uncertain
  episode claim.
- Scope is current Candidate Boards. Do not add Image Generation locking,
  Inventory-lock inference, cancellation of accepted work, or changes to legacy
  generation workflows.
- Keep `ZET_WORKER_MODE=1`. Validate with isolated fixtures, fake submission and
  prepared images. Dev sessions must never dispatch downtime renders; no live
  Test/Production deployment or provider execution is needed for this change.
- No permanent tests or coverage expansion without Joe's separate approval.

## Implementation packets

### WP1 - Shared lock-aware domain admission

- Dependencies: plan approval.
- Files/interfaces: `zet/services/downtime_render_service.py` result/helper;
  `zet/services/character_asset_container_service.py:fill_downtime`;
  `zet/services/minor_character_service.py:fill_downtime`;
  `zet/services/narrative_generation_service.py:fill_downtime`;
  verify `zet/services/image_generation_workspace_service.py:fill_downtime` compatibility.
- Work: extend the result and helper; supply the three current candidate maps;
  retain the same domain locks and generation callbacks. Check locks before full
  slot handling so a full locked board has an explicit lock outcome.
- Acceptance: locked partial/full boards return zero reservations for zero or
  positive limits without invoking staging; unlocked partial/full behavior and
  reservation failure reconciliation are unchanged.
- Validation: disposable `test-results/issue-212/check_admission.py` run with the
  worktree's verified Python 3 environment. Use actual adapters on temporary
  records and fake generation at the submission boundary. Include one completed
  locked-image case with before/after record and image-byte comparisons.
- Status: complete.

### WP2 - Enrollment, scheduler and caller integration

- Dependencies: WP1.
- Files/interfaces: `DowntimeRenderService.set` and `_admit` in
  `zet/services/downtime_render_service.py`;
  `zet/services/local_character_overview_service.py:enable_downtime`;
  aggregate result text in `zet/web/static/downtime_render.js`;
  verify unchanged routes in `zet/web/downtime_render_router.py`.
- Work: add the zero-limit enable probe; consume locked results with accurate
  counts; honor returned enrollment state in the overview; update the generic
  manual summary. Reuse current snapshot fencing, budgets and activity gates.
- Acceptance: locked enable returns HTTP 200/off; existing enrollment disappears;
  unlocked prerequisites remain deferrable. Automatic/manual passes skip staging
  locked boards and continue to unlocked boards with allowance unchanged.
  Stale enrollment snapshots cannot consume replacement enrollments. No lock
  warning, error state or recurring scan is introduced.
- Validation: disposable `test-results/issue-212/check_transport.py` against an
  isolated ASGI app and temporary coordinator state; disposable browser checks
  using mocked responses for normal off-state feedback and the generic summary.
  Run `node --check zet/web/static/downtime_render.js`.
- Status: complete.

### WP3 - Regression validation, documentation and review handoff

- Dependencies: WP1 and WP2.
- Files/interfaces: `Docs/COMPONENTS/CANDIDATE_BOARD.md` owns user behavior;
  `Docs/DECISIONS/0067-downtime-rendering.md` owns consumption policy;
  `Docs/COMPONENTS/QUEUES.md` owns admission lifecycle;
  `Docs/COMPONENTS/LOCAL_CHARACTERS.md` owns overview semantics;
  `Docs/CODE_MAP.md` owns maintenance entry points;
  `Docs/Testing.md` owns observed verification; this plan owns progress/results.
- Work: update the affected paragraphs with links to the primary policy owner;
  record actual checks and limits. Amend ADR 0067 with the issue's policy extension;
  no separate architecture ADR or data-model schema section is needed.
- Acceptance: all criteria are evidenced, approved existing scenarios pass, final
  diff contains only related changes, and the plan records actual results before
  moving to `plans/completed/` on implementation completion.
- Validation: run `npm.cmd run test:e2e` serially under worker mode, then
  `git diff --check` and review `git diff --stat` plus the complete diff.
- Status: complete; the approved 20-scenario baseline passed after the fixture
  port became available. One non-fatal Windows fixture `PermissionError` was
  logged during AI workflow resume.

## Validation detail and coverage limits

Existing approved scenarios provide adjacent regression evidence: S2 covers
character-to-costume generation, selection and locking; Character source
consumption covers published-lock/unlock behavior; Narrative finishing covers a
persisted locked candidate; Image Generation covers prepared publication and
queued cancellation; Minor Character lifecycle covers workspace management only.
None directly verifies this downtime lock rule, so use disposable checks for it.

Bounded disposable cases must cover both qualities; Minor STYLE and official-view
locks; selected-only and orphaned candidates; zero allowance; a lock acquired
after enrollment; unlock/re-enable; sibling-view and two-universe isolation;
an unchanged completed production record/image; enrollment replacement fencing;
locked-only empty passes and a following unlocked board; partial reservation
failure; successful HTTP off responses and overview enabled-view counts. Mock
submission only, without disabling the development dispatch guard in real apps.

Disposable shared-helper checks passed for locked partial/full boards at zero and
positive allowance, unlocked staging, and orphaned locked records. Changed Python
modules compiled, the changed JavaScript passed `node --check`, and
`git diff --check` passed. The approved `npm.cmd run test:e2e` baseline passed
all 20 scenarios in 2.3 minutes after the fixture port became available. The
passing run logged one non-fatal Windows fixture `PermissionError` while resuming
an AI workflow. An earlier run failed to bind the occupied fixture port and its
scenario connection failures were discarded. No process was stopped. The planned
disposable domain adapter, ASGI and browser integration checks were not run.

## Risks and alternatives

- Using publication availability or selected IDs would miss private locks or
  introduce a new completion policy. Saved current-slot lock flags match the
  requested rule and existing shared board ownership contract.
- Zero-limit observation deliberately reuses existing dispatch and domain reads.
  Disposable checks must demonstrate no staging callback or new job occurs and
  unlocked missing-prerequisite boards still enroll. If a domain read requires
  a material unrelated behavior change, report that specific blocker instead of
  introducing a second persisted lock index.
- Existing work accepted before a later lock can still finish. Automatically
  canceling that work would cross the admission scope and is excluded.

## Progress and decisions

- 2026-12-11: Read the issue, workflow, code map, relevant component/ADR documents,
  authoritative adapters, shared lock policy and existing scenario assertions.
- Applied `in-progress` for direct issue work. Existing retained worker ownership
  belongs to a different issue; no worker claim was taken or modified.
- Created and attached the issue worktree from fetched `origin/main`; verified
  its root and branch before writing this plan.
- Planning checks passed: referenced implementation/document paths, packet
  structure, dash characters, complete staged-diff review and
  `git diff --cached --check`. No application tests were run for this plan-only change.
- Joe approved with `Go go go`; implementation proceeded on this same branch.
- WP1 and WP2 are implemented and syntax/helper checks passed. WP3 documentation
  is updated and all 20 approved E2E scenarios passed. The planned disposable
  domain adapter, ASGI and browser integration checks remain unrun.

## Final results

### Production regression follow-up

Joe reported all queued Character boards being skipped after deployment. The
adapter supplied `value["candidates"]`, but candidates live at
`value["boards"][view]["candidates"]`. The resulting `KeyError` was caught as a
domain admission skip. Corrected that single lookup on branch
`codex/issue-212-board-lock-map` from merged main and reopened #212.

Disposable verification now exercises the actual Character adapter against a
temporary in-memory copy of Mia/Adult/Dock_Outfit/LEFT_PROFILE (six empty slots,
no locked candidate), with generation replaced at its submission boundary.
It passes zero-limit observation, two slot reservations, locked candidate refusal
and full-board detection. Production source bytes remain unchanged. A separate
temporary-repository check passes locked enrollment refusal and scheduler
continuation to an open board without reducing its allowance. No real job or
production write was performed. The approved `npm.cmd run test:e2e` rerun passed
all 20 scenarios in 2.3 minutes, and `git diff --check` passed.

Joe requested verification of every board family, including outerwear. An
additional 69 disposable cases passed through the real domain admission methods,
typed dispatch, enrollment and scheduler. Coverage includes all four Character
pipelines and layered Dressing, Minor STYLE/FRONT, Narrative and Image Generation;
open/selected/full/locked states, current-slot ownership and sibling locks where
applicable, zero allowance with retained idle-episode fencing, and exact owner,
view, Final mode and outerwear submission arguments. Base/layered storage,
enrollment keys and navigation are distinct; a lock in either does not block
the other. Character scope/path/detail and Image Generation reads use temporary
files; Minor/Narrative reads use temporary JSON at their read boundaries.
Generation is faked. No additional defect was found and no additional production
code change was needed. See ignored
`test-results/issue-212/check_all_board_adapters.py` and the Testing follow-up.

Implementation is complete and available as a draft PR.
Successful checks: disposable lock-aware helper cases, Python compilation,
JavaScript syntax, `git diff --check`, and the approved 20-scenario E2E baseline
(2.3 minutes; one non-fatal fixture PermissionError). The disposable domain
adapter and HTTP integration checks remain unverified. No deployment or live
rendering was performed.
