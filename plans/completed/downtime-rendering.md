# Downtime rendering

Fill unused Candidate Board slots with Final renders while AI_Proxy is idle. Joe can mark boards in advance, keep working normally, and manage the marked boards from one page.

Status: complete. Joe accepted the complete revised plan and authorized implementation on 2026-12-03. Implemented and validated locally on 2026-12-03.

## In scope

- Add a persistent **Fill in downtime** toggle to every active Candidate Board and a page listing enabled boards with controls to disable them.
- Evaluate the current board state when downtime occurs. Queue Final renders for all eligible empty slots using the same prompt preparation and submission behavior as manual rendering.
- Reuse the existing **Final 1** / **Draft 1** criteria for admitting a new candidate. Occupied slots, including drafts, failures, pending renders, selections, and locks, are not replaced by downtime filling. Joe confirmed this on 2026-12-03.
- Allow normal drafts, selection, locking, editing, and manual rendering while the toggle is enabled.
- Silently skip slots that cannot render at dispatch time, including missing references. Do not require render readiness to enable the toggle.
- Submitted renders follow their normal lifecycle without separate downtime tracking.
- Automatically turn a board's toggle off once its empty slots have been filled with queued Finals. Do this at admission, without waiting for render completion. Later clearing slots requires Joe to enable the toggle again. Joe specified this on 2026-12-03.
- Keep the trigger simple and inexpensive. Proposed downtime threshold: no AI_Proxy jobs for a configurable number of minutes, initially 30.
- Include the small AI_Proxy status addition. Joe approved including this scope on 2026-12-03.

## Current behavior and evidence

- [Shared board allocation](../../zet/services/image_candidate_board_service.py), `allocate`, finds `None` entries when creating candidates without an explicit replacement slot. [Image Generation](../../zet/services/image_generation_workspace_service.py), `action("generate", ...)`, applies the same empty-slot rule under its workspace lock.
- [Character containers](../../zet/services/character_asset_container_service.py), `generate`, use their existing preparation and dispatch path under a container lock. [Narrative generation](../../zet/services/narrative_generation_service.py), `start`, owns its render preparation and allocation. These workflow owners should remain authoritative.
- [Standalone autoharvester](../../zet/scripts/auto_harvest_ai_answers.py) constructs and reuses [AIJobCoordinator](../../zet/services/ai_job_coordinator.py). The dashboard also runs the coordinator without depending on which page is open. `sweep` uses the existing OS-backed `Locks/coordinator.lock` to prevent competing sweeps. The standalone host can run without the dashboard server.
- Searches of Zet Python and browser code found no general user inactivity timer or session timeout. Browser visibility handling exists, but is not a user activity record.
- AI_Proxy already writes `File_Proxy/Control/execution_status.json`, consumed by Zet, with a periodic `observed_at` heartbeat and local execution health. Its current `active_job` covers an unresolved ComfyUI guard, not all proxy activity. The heartbeat timestamp does not measure the last job.
- AI_Proxy's `/_proxy/status` exposes queue/current execution information, but no aggregate last-job timestamp. It also performs backend health checks and filesystem status enumeration. Repeated empty snapshots cannot prove that no short job ran between polls.

AI_Proxy evidence: `file_proxy/engine.py` (`cloud_dispatch`, `status`), `file_proxy/http_proxy.py` (`_special_route`), `file_proxy/scheduler.py` (`snapshot`), and `file_proxy/backend.py` (`status`) in the adjacent AI_Proxy repository. Inspection was read-only; no runtime calls or live jobs were performed.

## Implemented design

### Trigger and cost

Extended `File_Proxy/Control/execution_status.json` with `jobs_busy` and `idle_since`. These additive fields preserve current health fields and `observed_at`. A busy or unknown proxy has no usable idle timestamp.

The summary covers queued and executing work across subscribers, local file workers, cloud workers, and HTTP admission. Include backend preparation and ComfyUI settlement in the busy interval. Metadata requests that bypass job admission, status reads, and the status heartbeat do not reset the clock.

Record transitions at the existing admission and completion boundaries, so even a short job between Zet polls resets the clock. Publish changes promptly through the existing atomic status writer, retaining its periodic heartbeat when nothing changes. Reuse existing queue scans for waiting file work. Do not scan logs, retained answers, or execution history to compute inactivity, or add new queue scans for every status read.

Start a fresh inactivity period after AI_Proxy starts and completes its initial queue/recovery reconciliation. This may delay filling by 30 minutes after a proxy restart, but avoids reconstructing history or mistaking unavailable information for downtime. Queue outages, unresolved execution ownership, or incomplete reconciliation make activity unknown.

Add a positive `AIHarvest.DowntimeIdleMinutes` setting, default 30. Use a fixed 60-second check cadence, separate from the normal two-second collection interval. Skip proxy reads when no boards are enrolled. Require a fresh heartbeat, proposed at most 90 seconds old, matching the current 30-second publication cadence. Missing, stale, malformed, future-dated, or older proxy status defers filling without a user error.

### Board enrollment and interface

Keep one small, versioned enrollment registry in each universe's library state, `_state/DowntimeRendering/boards.json`. It is the sole source of truth for the toggle; existing board records do not need a duplicate flag or migration. All boards default to off.

Store a typed board identity and display/navigation metadata, not prompts, reference snapshots, or pending render records. Identities use the existing owner coordinates: Character container scope plus view; Minor Character workspace plus view; Narrative story/scene/target; Image Generation asset. Resolve each identity through its universe-bound domain service. Do not use browser URLs as execution instructions.

Add **Fill in downtime** as a clearly labeled toggle in shared Render Controls. It stays usable on full boards and boards with missing prerequisites. An enabled toggle survives restarts while awaiting a fill, but automatically turns off when the board's empty slots have been filled with queued Finals. Do not wait for images to finish. Later clearing slots does not re-enable it; Joe must enable it again.

Retain enrollment when empty slots remain because the board was skipped or admission was incomplete. A board already full when checked needs no further filling, so clear its enrollment as well. This also settles a restart after the last slot was reserved but before enrollment was cleared, using ordinary board state without tracking submitted jobs.

Add a **Downtime rendering** page listing enabled boards with universe, workflow, board name, Open board, and a control to turn the toggle off. Use the configured library's universe discovery and existing visibility rules. Refresh on entry, return, and actions; do not poll board details or render progress from this page. Retain an unavailable board's enrollment row so Joe can disable it.

### Fill pass

1. The coordinator checks the compact status on its slow cadence. A fresh, known idle period of at least the configured length admits a fill pass.
2. Read enabled registries for configured universes. Read only enrolled boards, without scanning the full library or auditing completed-image lineage.
3. Recheck each board's enrollment and current slot/readiness state while using the existing domain locks. Queue Final candidates through the same owner and preparation path as **Final 1**, reserving only currently empty slots. Use a supported count where the domain supports it, otherwise repeat normal single-candidate admission.
4. Use saved prompts, current saved settings, and references as they stand at dispatch. Do not synthesize missing prompts or infer unsaved browser edits. A board that requires local reuse instead of an AI render is skipped.
5. Silently skip expected prerequisite failures, unavailable boards, and concurrent state changes. Reuse domain preflight before committing a candidate so an expected missing reference does not leave a failed placeholder. Unexpected internal failures use ordinary server diagnostics, without a per-slot notification stream.
6. Continue through the enabled boards in the admitted pass. The first downtime ask becoming busy does not prevent the remaining boards from being filled. Existing domain reservations and attempt fences prevent replacement or duplicate admission when manual rendering races the pass.
7. Recheck current slot state under the enrollment/domain locks and turn the matching enrollment off when no empty slots remain, including when the board was already full. Do not remove a newer enrollment created after the pass's original enrollment. Retain enrollment if an incomplete or skipped fill leaves empty slots.
8. After admission, use only normal queue, cancellation, harvest, retry, selection, and locking behavior. Automatic or manual disabling affects subsequent admissions; it does not cancel accepted jobs or depend on their eventual outcomes.

The existing coordinator lock serializes dashboard and standalone hosts. Use an enrollment-lock-then-domain-lock order for each admission, and avoid acquiring enrollment locks from ordinary render internals. Disabling a toggle may wait for the current admission to finish; after the disable succeeds, no further candidate is admitted for that enrollment. No lock spans the whole set of boards.

Repeat the cheap check while boards remain enrolled. Full boards cause no new work and are removed from enrollment. Skipped boards with empty slots can be reconsidered on the next eligible check without retained skip logs or a new scheduler queue. A crash resumes from ordinary persisted slot membership and current enrollment.

This is a trigger, not a reservation of future AI capacity. Work arriving after the idle check follows AI_Proxy's existing scheduling and non-preemptive execution rules. There is no new foreground priority, handshake, or interruption policy.

### Hosting

Add a focused downtime service to the existing coordinator's locked sweep. Either the dashboard's background coordinator or the standalone autoharvester can drive it. Browser tabs do not run timers for this feature, and user activity tracking is unnecessary.

At least one existing host must be running. Closing the dashboard server is supported when the standalone autoharvester remains running; closing both means no fills occur. Do not create another process or change process auto-start behavior as part of this feature.

## Acceptance examples

| Situation | Expected result |
| --- | --- |
| Board has two Drafts, one failed attempt, one queued candidate, and four unused slots | Queue four new Finals, then turn the toggle off; preserve all occupied slots and their selection/lock state. |
| Board is enabled with missing references, then references are saved before downtime | Evaluate current references and use the normal Final preparation path. |
| Board is still missing a required prompt/reference at downtime | Skip silently, retain enrollment, and do not occupy a slot for the skip. |
| A short HTTP or another subscriber's cloud job runs between Zet checks | Reset inactivity through proxy lifecycle events. |
| A job runs longer than 30 minutes | Remain busy until it settles, then begin the inactivity interval. |
| Both dashboard and autoharvester are running | One serialized pass; no extra candidates from competing hosts. |
| A manual render or clear races the pass | Domain locks and fresh allocation preserve slot ownership and protected images. |
| An enabled board fills, and Joe later clears a slot | The toggle is off; no more downtime renders occur until Joe enables it again. |
| A queued downtime Final later fails or is cancelled | Use ordinary failure/cancellation behavior; do not re-enable the toggle. |
| Board is already full when the downtime pass checks it | Queue nothing and clear enrollment. |
| Joe disables a board after some jobs were admitted | Already accepted jobs behave normally; subsequent admissions stop. |
| AI_Proxy is unavailable, outdated, or restarting | Defer filling until fresh compatible status establishes a full idle interval. |

## Luna sized implementation packets

All eight packets are complete. Work was performed by one agent.

### WP1 - Publish compact AI_Proxy activity

- Dependencies: none. Repository: adjacent `AI_Proxy` checkout.
- Files/interfaces: `file_proxy/engine.py`, `file_proxy/scheduler.py`, and HTTP wiring in `file_proxy/http_proxy.py`; a focused tracker module only if needed to share thread-safe state. Extend the existing control status writer.
- Work: maintain global busy/idle transitions across local/cloud/file/HTTP paths and recovery; preserve existing status consumers and the heartbeat cadence while publishing activity changes promptly. Use a single synchronized snapshot so the publisher cannot overwrite a recent activity event with stale state.
- Acceptance: short jobs reset idle, long jobs stay busy through settlement, bypass reads do not reset idle, and restart/outage cannot produce a false idle interval.
- Validation: disposable fake-clock/worker fixtures for the new contract; existing isolated scheduler, cloud, and ComfyUI settlement scenarios in `tests/test_e2e.py`. Use verified Python 3 from `.venv`, then `.\.venv\Scripts\python.exe -m pytest tests/test_e2e.py -q`. No live backend check.

### WP2 - Store enrollment and configure the threshold

- Dependencies: none; the trigger consumer depends on WP1's contract.
- Files/interfaces: proposed `zet/repositories/downtime_render_repository.py`, `zet/services/downtime_render_service.py`, `zet/services/config_service.py`, and `zet/app.py`. Use existing atomic writes, file locks, and universe binding.
- Work: typed universe-owned identities; idempotent enable/disable/list; positive idle-minutes configuration; service construction; compact status parsing and eligibility decision.
- Acceptance: enrollment survives restart, unknown/stale status cannot admit work, namespaces cannot cross libraries/universes, and setting a toggle performs no prompt or reference validation.
- Validation: disposable temporary-library fixtures covering persistence, binding, toggle/read concurrency, clock boundaries, and status compatibility; `git diff --check`.

### WP3 - Integrate Character and Minor Character boards

- Dependencies: WP2.
- Files/interfaces: `zet/services/character_asset_container_service.py`, `zet/services/minor_character_service.py`, shared `zet/services/image_candidate_board_service.py` only where its allocation contract applies.
- Work: small domain-owned entry points that inspect the current board and reuse `generate` preparation/admission with Final quality. Supply stable scope/view identities and display metadata. Keep current revision, template, prompt, and reference checks authoritative.
- Acceptance: current governing inputs are used; full or unready boards skip; no prepared placeholder remains from an expected prerequisite skip; occupied and locked candidates are unchanged.
- Validation: disposable request capture comparing downtime/manual Final prompt and ordered inputs; representative completed-image protection check. Reuse existing Character and Minor workflow scenarios during integration validation.

### WP4 - Integrate Narrative boards

- Dependencies: WP2.
- Files/interfaces: `zet/services/narrative_generation_service.py`, the target owner in `zet/services/narrative_scene_service.py` as needed, and the downtime service's typed adapter dispatch.
- Work: reuse saved-prompt `render` admission with Final quality, current story/scene/target ownership and revision, sizing, and ordered references. Skip missing/stale prompts and local reuse targets without starting interview or synthesis jobs.
- Acceptance: backdrop, subscene, and assembly targets use their normal Final request preparation; unavailable targets skip; NarrativeStories remains authoritative.
- Validation: disposable prepared-request comparison and missing-prerequisite inspection; existing S3 Narrative render/retry/publication scenario during integration validation.

### WP5 - Integrate Image Generation boards

- Dependencies: WP2.
- Files/interfaces: `zet/services/image_generation_workspace_service.py`, cached construction through `zet/services/image_service_runtime.py`, and typed adapter dispatch.
- Work: reuse asset-owned saved inputs and `action("generate", ...)` with Final quality and the latest board revision. Preserve the current generation/reconstruction behavior for the saved asset. Do not capture transient browser input as server state.
- Acceptance: enabled asset boards remain addressable across page changes/restart; new Finals match manual saved-input requests and preserve existing assignments, publication, and reconstruction state.
- Validation: disposable reservation/concurrency and saved-payload comparisons; existing Image Generation and reconstruction scenarios during integration validation.

### WP6 - Run the fill pass in the common coordinator

- Dependencies: WP1-WP5.
- Files/interfaces: `zet/services/ai_job_coordinator.py`, downtime service; `zet/scripts/auto_harvest_ai_answers.py` only if its existing hosting needs an explicit wiring adjustment.
- Work: slow cadence within the existing sweep lease; read enabled registries, gate on fresh global idle evidence, and dispatch each board through its owner. Keep cadence bookkeeping shared between processes under the sweep lease so both hosts do not double the check rate. Do not hold a registry lock across the whole pass or track accepted jobs separately.
- Acceptance: all ready enrolled boards fill in one admitted pass and automatically turn off; own submissions do not cut the pass short; incomplete fills retain enrollment; disable is respected before subsequent admissions; collection remains independent of downtime eligibility/failure.
- Validation: disposable two-host and restart fixtures with isolated queues and a fake proxy status file; assert exact admitted slot counts, automatic disable at admission, no refill after a later clear without re-enabling, one shared cadence, missing-reference skips, and normal result collection. Include restart between final slot reservation and automatic disable, and protect newer enrollments. No normal library or queue writes.

### WP7 - Add shared board toggles and API

- Dependencies: WP2-WP5.
- Files/interfaces: proposed `zet/web/downtime_render_router.py`; router registration in `zet/web/app.py`; `zet/web/static/candidate_board_component.js` and `candidate_board.css`; adapters/controllers `character_asset_container.js`, `minor_characters.js`, `narrative_candidate_board.js`, `narrative.js`, and `image_generation.js`.
- Work: shared toggle presentation and acknowledgement, typed identity projection, and thin API delegation to the focused service. Read and update enrollment explicitly without adding an idle-board polling loop.
- Acceptance: every active shared board offers the same toggle, including full/unready boards; switching board or universe shows the correct enrollment; normal active-render refresh shows automatic disable without new polling; rejected saves do not falsely show success.
- Validation: disposable browser/API check across the four active board families, including keyboard toggle operation, reload persistence, and an unready board. Run `node --check` on changed JavaScript and `git diff --check`.

### WP8 - Add the management page and finish integration

- Dependencies: WP6-WP7.
- Files/interfaces: shared shell/navigation in `zet/web/templates/index.html` and `zet/web/static/zet.js`, proposed focused management-page JavaScript, and the downtime router. Verify the existing shell insertion point before editing.
- Work: list enabled boards across the configured library with universe labels, existing board navigation, and disable actions. Complete only affected documentation: `Docs/COMPONENTS/CANDIDATE_BOARD.md`, `Docs/COMPONENTS/AI_JOBS.md`, `Docs/COMPONENTS/QUEUES.md`, `Docs/DATA_MODEL.md`, `Docs/CODE_MAP.md`; AI_Proxy activity ownership in its scheduling/data/invariant docs and subscriber guide. Add a short ADR for the durable cross-repository status contract using each repository's convention where appropriate.
- Acceptance: a row opens the correct universe-owned board; disable updates both page and board on refresh; no page-driven background render/status loop exists. Record actual validation and any uncovered cases.
- Validation: existing isolated Zet baseline `npm.cmd run test:e2e` once after integration, existing isolated AI_Proxy suite if not already passed on its final diff, temporary end-to-end fixture for toggle -> idle -> Final admission -> collection -> disable, documentation link checks, and `git diff --check` in both repositories.

## Constraints and verification limits

- Preserve universe isolation, queue ownership, attempt fencing, ordered image bindings, receipts, publication transactions, and completed-image selection/locking rules. No finished-image lineage audit belongs in the idle check.
- Preserve user edits and normal creative data. No production migration, deployment, queue mutation, dependency addition, scheduler-priority change, or live inference is authorized by this plan.
- New permanent tests or material scenario expansion require Joe's separate approval. Disposable checks may cover the new timing/transport contract; existing scenarios remain regression evidence for their approved tasks.
- Runtime code was implemented and checked through the isolated validation recorded below. No dependency changes were made; live backend behavior and production deployment remain unverified.

## Open questions

None. Joe accepted the full revised plan, including skipped/incomplete fills and already-full boards, and requested implementation.

## Observed planning validation

During planning, only this plan changed. Read-only source inspection was performed in Zet and AI_Proxy. `git diff --check` passed for the planning changes. No application tests or live jobs were run during planning.

## Implementation progress

- Implemented additive proxy activity with job-boundary tracking and existing status publication, universe-scoped enrollment, current-domain Final fill methods, shared coordinator cadence, explicit-universe API, shared toggles, and the management page.
- Existing AI_Proxy isolated suite: 7 passed. Existing Zet baseline: all 20 scenarios passed in 2.4 minutes.
- Disposable real-domain fixture passed Character, Narrative, and Image Generation Final admission; manual prompt equivalence; protected candidate and image-byte preservation; missing prompt/source skips; single-use toggles, re-enable, already-full recovery, shared cadence, and stale status deferral.
- Disposable proxy fixture passed global busy/idle publication, short HTTP work, running/cancelled requests, another subscriber's activity, unknown startup, and status-only reads.
- Disposable browser fixture passed toggles for all four active board families, reload persistence, unready boards, all management navigation links, disable/refresh, and missing/conflicting universe rejection with no browser errors. Its first run used an incorrect test response shape for Minor creation; the fixture was corrected and rerun successfully.
- Additional disposable fixture passed Minor Character saved-prompt Final admission, reference capture, ordinary Character harvest/receipt, and preservation of the existing selection/lock. It was rerun after the final domain guard change. Deleted Character boards are skipped without recreating their container.
- Final focused regression command `node Scripts/run-e2e.mjs fast --grep "character-to-costume|narrative interview|Image Generation renders|Minor Character workspace"`: 4 passed in 43.9 seconds after final integration adjustments.
- Python syntax, changed JavaScript `node --check`, added documentation link checks, and final diff review passed. `git diff --check` passed in both repositories. New durable contracts are recorded in Zet ADR 0067 and AI_Proxy ADR 0009.
- No permanent tests, dependencies, normal-library writes, live inference, or deployment were added.

## Final result and operational boundary

Implemented the toggle, automatic consumption, configurable inactivity threshold,
compact proxy status, common background triggering, all four domain adapters,
and the management page. The enrollment registry is the single toggle owner;
the only shared check record stores cadence. Domain service construction remains
explicitly bound to each app and reuses the existing image service runtime.

No required implementation work remains. Both repositories contain uncommitted
local changes. Restart/release the updated Zet and AI_Proxy to activate them;
this task did not restart or deploy either normal runtime. At least one existing
Zet coordinator host must remain running. Live backend execution and production
runtime health were not tested.
