# Downtime render limits

## Goal

Keep routine candidate boards moving during downtime while limiting how much final image work is staged. Let Joe edit the time limits on the Config page and in the config file.

## In scope

- Add Morning, default 5:00am, and Bedtime, default 9:00pm, to the config file and Config page.
- Add Final Render Runtime, default 6 minutes, and Waking Max Downtime, default 1 hour, to both configuration surfaces.
- During bedtime hours, calculate a final image render allowance using only the time remaining until the next Morning and Final Render Runtime. Handle dates correctly across midnight. Joe chose remaining time on 2026-12-06.
- During waking hours, calculate an allowance using Waking Max Downtime and Final Render Runtime.
- Stage the empty candidate slots that fit. Keep Downtime Render enabled for a board with remaining unstaged slots; use the current completion behavior when all slots are queued.
- Always stage eligible MP4 exports without charging them against the final image allowance.
- Inspect recent final render timings read-only and recommend a reasonable initial runtime estimate.
- Produce Luna sized implementation packets with affected files, dependencies, acceptance checks, and validation after inspecting the current implementation.

## Current behavior

- [DowntimeRenderService](../../zet/services/downtime_render_service.py) checks AI_Proxy's compact execution status at most once per minute under the common coordinator lease. A fresh, unblocked global idle period of 30 minutes is required by default. Unknown, stale, or busy status defers admission.
- One accepted pass visits all enrolled boards across universes. Each domain `fill_downtime` fills every empty slot with ordinary Final requests and reports whether the board is full. A full board loses its enrollment at admission, before rendering finishes.
- [DowntimeRenderRepository](../../zet/repositories/downtime_render_repository.py) owns universe enrollments and disable/re-enable fencing. The queue-local `downtime-check.json` currently stores cadence only.
- Config load belongs to [ConfigService](../../zet/services/config_service.py). The Config page uses `AutomationSettings`, [PipelineControlService](../../zet/services/pipeline_control_service.py), `/api/pipeline-controls/automation`, and the current app reload path. The standalone coordinator can retain an older app configuration, so new budget settings must not rely on that cached instance.
- MP4 scheduling belongs to [StoryAnimationVideoScheduleService and VideoDowntimeDispatcher](../../zet/services/story_animation_video_schedule_service.py). It uses the same idle predicate but starts local process-owned work separately, with one admitted export per dispatcher pass. Image allowance exhaustion must not change this path.

## Proposed staging contract

### Configuration

Extend the existing `AIHarvest` section and the Config page's Background work group. Proposed serialized names make units explicit:

| Config key | Config page label | Default |
| --- | --- | --- |
| `AIHarvest.Morning` | Morning | `"05:00"` |
| `AIHarvest.Bedtime` | Bedtime | `"21:00"` |
| `AIHarvest.FinalRenderRuntimeMinutes` | Final Render Runtime (minutes) | `6` |
| `AIHarvest.WakingMaxDowntimeMinutes` | Waking Max Downtime (minutes) | `60` |

Use time inputs for Morning and Bedtime and numeric minute inputs for the two durations. Read absent keys with their defaults so existing config files keep loading. Validate real `HH:MM` times, distinct Morning and Bedtime values, and finite positive durations; reject booleans, blanks, and malformed values consistently at load and save. Preserve omitted fields when existing API clients save other settings. Keep time and duration validation with the backend config owner and reuse it from settings persistence.

These are machine-local wall-clock times, consistent across universes. The budget calculation reads the active config once per admitted sweep so a Config page save also reaches a standalone collector. A malformed edited file defers image admission and reports the configuration problem through existing logging; collection remains active. Do not add polling or change the existing idle threshold.

### Time window and render count

Locate the local Morning occurrence immediately before or at now, and its following Bedtime. The interval from Morning inclusive to Bedtime exclusive is waking time. The interval from Bedtime inclusive to the next Morning exclusive is bedtime time. This circular rule also handles a user moving either clock time across midnight; equal values are invalid.

- At bedtime, budget seconds are the actual elapsed seconds from now to the next Morning. Build the correct local calendar date before converting endpoints for subtraction. Handle a daylight saving transition using the machine's local timezone rules, rather than assuming every night is eight hours.
- During waking time, budget seconds are Waking Max Downtime multiplied by 60. The requested waking allowance is not shortened just because Bedtime is approaching.
- Maximum new final image slots are `floor(budget_seconds / (FinalRenderRuntimeMinutes * 60))`. Round down and never queue a fractional slot. Recheck remaining time while staging a long overnight pass so setup time cannot expand its original allowance.
- Share one remaining slot allowance across every eligible board and universe in the pass, preserving current visitation order. Carry unused allowance from a completed board to the next board. Count image slots, including children of a multi-image request, rather than transport folders.

Illustrations use the requested six-minute default:

| Downtime admission time | Budget | Maximum new Finals |
| --- | --- | --- |
| Monday 9:00pm | Until Tuesday 5:00am: 8 hours | 80 |
| Tuesday 12:30am | Until Tuesday 5:00am: 4.5 hours | 45 |
| Tuesday 3:00am | Until Tuesday 5:00am: 2 hours | 20 |
| Tuesday 4:55am | Until Tuesday 5:00am: 5 minutes | 0 |
| Tuesday 5:00am or 2:00pm | Waking budget: 1 hour | 10 |

### Partial admission and later downtime

Give each domain adapter a bounded slot limit and return both its completion state and admitted/reserved slot count. Allocate only empty slots under existing domain locks. Keep prompt readiness, frozen input capture, ordinary request creation, and all publication rules with the existing domain services.

Charge durable slot reservations conservatively, including a reservation whose submission fails. A failed occupied slot keeps its existing retry behavior and is not treated as an empty slot. If an exception leaves the actual reservation count uncertain, stop further image admission for that sweep. Preserve the current admission-based definition of a full board; do not turn this into a render-success or retry scheduler.

For example, with ten available renders and two empty eight-slot boards, stage eight on the first board and two on the second. Turn off the first board's Downtime Render and keep the second enabled for its six remaining slots. A board whose prerequisites are unavailable stays enabled and does not consume slots. Inspect already-full boards even when the allowance is zero so their enrollment can still be consumed.

A later qualifying idle episode gets a new allowance. Do not grant a second full allowance to another 60-second sweep seeing the same `idle_since` heartbeat before proxy activity catches up. Extend the existing shared marker with a compact admitted idle-episode identity, under the coordinator lease, without a per-render log or new scheduler. Fence the admission before reservations; after a crash at that boundary, the conservative recovery is to wait for the next proxy idle episode. Document and check this narrow behavior. No cross-event daily cap is proposed.

### MP4 exports

Keep MP4 exports eligible for their normal downtime dispatch even when no final image slots fit or the image allowance is exhausted. Their runtime does not reduce the image allowance. Preserve existing export prerequisites, cancellation, revision checks, and worker concurrency. Do not make MP4s bypass the existing downtime activity gate.

## Recent final render timing analysis

Read-only analysis on 2026-12-06 inspected the current machine's producer-local job JSON files under `D:/Zet/AppData/AI_Queue/d0945a53c0918b6d2b52/JoeAI/Jobs`. It selected `local_image_render` requests marked `final`, successfully applied, with a finite positive `render_duration_seconds`. The sample contains Body, Head, Assembly, and Dressing workflows using the current Qwen profiles. It contains no measured Narrative or ad hoc image sample, so it does not establish their runtime.

| Sample | Renders | Mean | Median | 90th percentile | Slowest |
| --- | --- | --- | --- | --- | --- |
| Completed since Dec 1, UTC | 378 | 4.24 min | 4.18 min | 4.77 min | 5.36 min |
| Latest 100 | 100 | 4.38 min | 4.55 min | 4.66 min | 4.94 min |
| Latest 30 | 30 | 4.52 min | 4.58 min | 4.60 min | 4.87 min |

All measured renders in these samples finished within six minutes. Of 665 applied Final job records in the inspected store, 259 lacked a usable worker duration and were excluded. This is a practical estimate from available successful executions, not a complete performance study. Do not substitute submission-to-harvest elapsed time, which can include a long queue wait.

**Recommendation: retain the requested six-minute default.** It is reasonably close and leaves room for setup and variation. Five minutes is a possible later setting to increase admitted work by about 20%, with occasional overruns; the measured maximum since Dec 1 was about 5 minutes 22 seconds. Using six minutes, the most recent 100 renders averaged about 73% of the budget, before staging or other overhead.

Timing provenance: [ImageProductionService.render_duration_seconds](../../zet/services/image_production_service.py) reads AI_Proxy's ready worker result and persists it on the job record. AI_Proxy's `file_proxy/engine.py` records execution-start to execution-complete duration, excluding earlier queue waiting. Candidate records can fall back to local elapsed time, so this analysis used the producer job duration instead. Latest sampled job: `98d6b96bb9ee4b8c92226bf3835cd90d`; slowest of the latest 100: `85e62c07f6284734b91f2ece3ce96976`.

## Impact and documentation owners

- Config schema and save contract: `zet/services/config_service.py`, `zet/services/pipeline_control_service.py`, `zet/web/app.py` payload parsing, and `config.toml`.
- Presentation: `zet/web/templates/index.html` and `zet/web/static/zet.js`, including load, save, dirty indicators, and errors. Reuse existing styles.
- Admission policy: `zet/services/downtime_render_service.py`; preserve coordinator construction, lease and host ownership in `zet/services/ai_job_coordinator.py`.
- Domain adapters: `character_asset_container_service.py`, `minor_character_service.py`, `narrative_generation_service.py`, and `image_generation_workspace_service.py`, all under `zet/services/`.
- Existing serialized creative records and universe enrollment version stay unchanged. The machine-local cadence marker gains backward-compatible bookkeeping only.
- Update the downtime sections in `Docs/DATA_MODEL.md`, `Docs/COMPONENTS/QUEUES.md`, and `Docs/CODE_MAP.md`. Add a short ADR at the next available number for the shared admission allowance and idle-episode fence, linking ADR 0067. Add observed implementation validation to `Docs/Testing.md`; update component documents only where their described behavior actually changes.

## Implementation steps

Each packet has one bounded responsibility and can be implemented by one agent. Packet boundaries are checkpoints, not extra approval gates.

### WP1 - Config schema and persistence

- Dependencies: accepted plan.
- Files/interfaces: `config_service.py`, `pipeline_control_service.py`, `_automation_settings_from_payload` in `web/app.py`, and `config.toml`.
- Work: add defaults, shared strict validation, AutomationSettings projection, omitted-field preservation, and TOML persistence for the four settings. Use the existing save/reload route.
- Acceptance: old config loads with defaults; edited times and durations survive save/reload; invalid settings fail before the config file changes; unrelated settings retain their values.
- Validation: disposable temporary-config load/save checks through the actual config and settings owners; `git diff --check`. Do not load the normal library to validate persistence.
- Status: complete.

### WP2 - Bounded domain fills

- Dependencies: accepted plan; may precede WP1.
- Files/interfaces: the four domain `fill_downtime` adapters and their dispatcher in `downtime_render_service.py`.
- Work: pass a maximum slot count and return a compact result with full-board state and actual reserved/admitted count. Preserve existing locking, ordinary generation calls, and admission-based completion. Make failure accounting conservative and explicit.
- Acceptance: a limit of two fills two empty slots, preserves other candidates, and leaves an incomplete board enrolled. Full boards return complete without staging work. Multi-image requests debit each reserved slot. Prerequisite and partial-publication failures cannot create uncounted subsequent admissions.
- Validation: disposable prepared-response service checks for each adapter, including one completed/selected/locked candidate and one transport-publication failure; existing focused `npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume|narrative interview"` and Image Generation/Minor Character scenarios as appropriate to changed adapters.
- Status: complete.

### WP3 - Shared time allowance and event fence

- Dependencies: WP1 and WP2.
- Files/interfaces: `downtime_render_service.py`, existing queue-local `downtime-check.json`; touch the coordinator only if required to preserve the shared host boundary.
- Work: compute the local date-aware window, read current budget settings once per admitted pass, share and decrement the allowance across universes, and fence repeated admission for the same idle episode. Keep zero-budget/full-board cleanup and MP4 dispatch independent.
- Acceptance: the scenario table holds; two eight-slot boards with a ten-slot allowance receive eight plus two; busy/stale/unknown status still admits nothing; a repeated idle heartbeat cannot obtain another allowance; a later episode can; both coordinator hosts honor saved settings and the same lease.
- Validation: disposable fixed-clock checks at Morning/Bedtime, before/after midnight, insufficient remaining minutes, reversed clock order, and a daylight saving transition; shared-lease, restart, repeated-heartbeat, cross-universe, partial-failure, and zero-image-budget MP4 checks in private storage. Run `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"` and `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs` for surrounding contracts.
- Status: complete.

### WP4 - Config page controls

- Dependencies: WP1; full behavior requires WP3.
- Files/interfaces: `web/templates/index.html`, `web/static/zet.js`, existing Config load/save and dirty-state functions.
- Work: add the four controls with clear units and local-time guidance, populate defaults/current values, include values in saves, and reuse existing dirty/error feedback.
- Acceptance: Joe can edit all four values, save, navigate away, reload, and see the same settings. Invalid values show actionable feedback without losing entered values or overwriting saved config.
- Validation: `node --check zet/web/static/zet.js`; a disposable browser extension using the existing isolated fixture to exercise Config save/reload, omitted fields, invalid values, and dirty navigation. Restore any temporary scenario edits after the check.
- Status: complete.

### WP5 - Documentation and integrated verification

- Dependencies: WP1-WP4.
- Files/interfaces: affected documentation named above and this plan.
- Work: document defaults, local calendar behavior, shared per-episode allowance, partial enrollment, conservative crash handling, and the MP4 exemption. Record actual validation results and archive the plan only after implementation is done.
- Acceptance: documentation matches implementation, normal creative data and queues are untouched, and the final diff contains only authorized changes.
- Validation: run `npm.cmd run test:e2e` once after integration, then `git diff --check` and inspect the final scoped diff. Repeat only for new failures or changes. Record failures and unverified cases accurately.
- Status: complete.

## Validation boundaries

The approved E2E scenarios cover surrounding Character, Minor Character, Narrative, Image Generation, animation export, and collection workflows. They do not establish the new timing mathematics, budget sharing, Config field round trip, or idle-episode crash fence. Use disposable checks for these gaps. Do not add permanent scenarios without separate explicit approval. Keep checks isolated from production libraries, indexes, queues, and live models.

Planning validation before implementation: authoritative source and approved test inspection, read-only aggregation of saved worker durations, saved-plan readback and whitespace check. That phase changed only this document. Implementation validation is recorded below.

## Risks and tradeoffs

- This limits estimated work admitted at a downtime event. It does not stop or cancel a render at Morning, preempt foreground work, or account for MP4 duration. Slow execution, future foreground work, setup, and model changes can cause an overrun.
- A six-minute estimate intentionally leaves spare capacity. Joe can tune the runtime in Config after observing actual results.
- Current visitation order is retained; this adds no fairness or priority system. A partially filled board continues on later qualifying downtime.
- The idle-episode marker prevents heartbeat lag from multiplying the allowance. A crash after claiming an episode but before work is submitted can defer that episode's work until the next idle period. This is a small, explicit conservative gap rather than a new recovery scheduler.
- Worktree changes in several affected services and component docs already existed before planning. Preserve and integrate with those edits when implementation is requested.

## Open questions

No blocking product question remains. Joe accepted this plan and explicitly requested implementation on 2026-12-06.

## Constraints

- Implementation is authorized within this accepted plan. External publication, production deployment, and live model checks are outside this request.
- Preserve current queue ownership, universe isolation, attempt fencing, and board eligibility rules.
- Use existing approved tests and disposable checks. Adding permanent tests requires Joe's explicit approval.
- Keep unrelated existing working tree edits intact. Use one agent.

## Progress and decisions

- 2026-12-06: created a fresh brief and inspected the current downtime/config owners.
- 2026-12-06: Joe selected time remaining until Morning for overnight admission.
- 2026-12-06: completed the requested read-only timing analysis and retained the requested six-minute default in the proposal. Prepared Luna sized packets; no implementation has begun.
- 2026-12-06: Joe accepted the plan and requested implementation. WP1-WP4 code is implemented and awaiting isolated validation. Successful passes that reserve no slots release their idle-episode claim, allowing prerequisites to become ready without requiring new proxy activity. Ambiguous failures retain the conservative fence.

## Implementation validation so far

- Disposable fixed-clock checks passed local midnight, Morning/Bedtime boundaries, reversed clock order, declining overnight allowance, and both daylight saving transitions through OS timezone rules and ZoneInfo.
- Disposable sweep checks passed cross-universe eight-plus-two admission, full-board consumption at zero allowance, busy/stale deferral, repeated heartbeat fencing, later idle episodes, malformed config deferral, fresh settings with a cached app, prerequisite skips, and uncertain partial-admission fencing. A separate MP4 dispatcher check passed with zero image allowance.
- Real private fixture services passed bounded Character, Minor Character, Narrative and Image Generation fills. A completed selected/locked Character image remained protected. A real transport-publication failure retained and charged two reservations without touching the protected image.
- Actual config owners passed defaults, save/reload, fractional minutes, omitted fields, and invalid-save byte preservation. The disposable Playwright Config check passed save/reload, dirty navigation, API validation, and error feedback (one scenario, 9.1 seconds).
- Initial shared checkout integration was blocked by an unrelated in-progress indentation SyntaxError in `zet/services/ai_job_coordinator.py:231`. Initial validation therefore used a temporary detached checkout of `a24035dacba20c4e300fa47104ff2204bf8bd3f2` plus only this feature, excluding the separate development-environment edits. The original working tree edits remain intact.
- `npm.cmd run test:e2e` passed all twenty approved scenarios in that temporary checkout (2.3 minutes). No live AI calls, production-library work, deployment, external writes, dependencies, or permanent tests were added.

## Final results

Implemented all five packets. The four config fields and Config page controls use the requested defaults, and all four board adapters honor the shared allowance and retain incomplete enrollment. MP4 dispatch stays independent. The six-minute default is supported by the recorded recent-render sample. Updated data, queue, code-map, ADR and testing documentation.

The twenty approved scenarios, disposable service and browser checks, feature syntax checks and final whitespace review passed against the isolated baseline. After the separate development-environment work corrected its syntax error, the approved twenty-scenario suite passed again in the shared checkout (2.3 minutes), and all disposable service checks passed there as well. The separate edits were preserved. No blocker remains for this feature. No permanent tests or dependencies were added. No commit, push, deployment or live render was performed.

The additional shared-checkout run resolved the previously unverified integration with concurrent edits. The temporary validation checkout was later removed with the reviewed cleanup helper; its recovery bundle is retained under `.codex_tmp/validation-cleanup-backup/20261206-122108-865/` in the primary checkout.

## Subsequent development-session guard

After this implementation, the development environment added an app-level guard that disables downtime image staging and scheduled video dispatch in development sessions, independently of these budgets. The current entry-point guards run before config reads or job admission; the overnight and waking limits do not enable downtime work in development. See [development environment rules](../../Docs/DEV_ENVIRONMENT.md) and [current downtime render service](../../zet/services/downtime_render_service.py). The retained validation checkout predates these guards and must not be launched. Validation and cleanup work must not dispatch downtime image jobs or scheduled video exports.

The follow-up cleanup helper's read-only preview passed against the retained checkout, including its current inventory of fixture records and shared dependency junction. Joe ran the helper after the safe-CRLF warning fix. The worktree registration and stale pointer are gone, shared dependencies remain intact, and all nineteen recovery file hashes passed verification. The completed cleanup record is in [temporary validation cleanup plan](temporary-validation-cleanup.md).

Joe's first local apply attempt stopped on Git's harmless safe-CRLF warning before writing recovery files; it left one empty timestamped directory, recorded in the cleanup plan. The helper disables that warning for its read-only diff capture.
