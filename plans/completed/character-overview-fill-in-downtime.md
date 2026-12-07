# Character Overview Fill in Downtime

Status: active - implementation complete; final delivery validation pending
Related issue: [Zet #144](https://github.com/Joebok/Zet/issues/144)
Prepared: 2026-12-07

## Goal

Add a **Fill in Downtime** button to each container group on the selected
character/phase Character Overview. One click enables the existing downtime
enrollment for every view in that group without a locked image. This is a
shortcut for visiting those view boards and enabling their existing toggles.

The only workflow eligibility condition is at least one view without a locked
image. Do not require a valid governing template, prepared prompt, upstream
references, empty candidate slots, available provider, or idle AI_Proxy.
Existing universe/scope validation and the development-session prohibition remain.
Do not change render admission, scheduler budgets, board filling, image selection,
locking, or the per-view toggle behavior. Planning does not authorize implementation.

## Current behavior

- The original issue has no comments or attachments. Its acceptance input is the
  request to set, rather than invert, the toggles of views without locked assets.
- `zet/services/local_character_overview_service.py:overview` owns the groups:
  Body Reference, Head Image Edit, Character Assembly, and one Costume Dressing
  group per costume. Each has eight views in `DISPLAY_VIEW_ORDER`. Its `locked`
  field reports an available current published lock through
  `LocalAssetSourceService.list_sources`; selected but unlocked candidates do not
  qualify. Preserve that existing definition and source-publication policy.
- `zet/web/static/character_hub.js:renderGroup` renders the group title, optional
  costume editor, and view cards. `activate` captures character/phase/universe
  context and fences stale loads. The hub has no recurring polling.
- `zet/web/static/character_asset_container.js` supplies typed downtime identities
  to the shared Candidate Board. `downtime_render.js:mountDowntimeToggle` calls
  `/api/downtime-boards/enrollment`.
- `DowntimeRenderService.set` validates the identity and development-session
  boundary, then delegates to `DowntimeRenderRepository.set`. Enabling an already
  enrolled identity preserves its enrollment token. The universe-owned version-1
  registry is the sole enrollment store.
- `CharacterAssetContainerService.detail` initializes an absent container through
  the ordinary empty-board path. `fill_downtime` requires that container file to
  exist. Merely enrolling a never-opened view would otherwise leave it skipped.
- The coordinator holds the enrollment registry lock while calling domain fill,
  which acquires the container lock. Avoid an inverse nested lock order.
- Existing S2 covers Assembly/Dressing generation and publication; Character
  management checks overview availability after rename. Neither asserts this
  shortcut. Downtime-specific contracts currently have disposable validation.

## Desired behavior and acceptance

1. Each incomplete group shows one button labeled **Fill in Downtime**, including
   each costume separately. Fully locked groups omit it. Collapsed disclosures
   retain their existing behavior; do not expand them automatically.
2. Clicking enables all currently unlocked views in that group, including views
   with selected images, completed candidates, full boards, missing prerequisites,
   or enrollment already enabled. It never disables any view or changes another
   container, costume, character, phase, or universe.
3. The server selects targets from fresh authoritative overview data. Do not trust
   client-supplied view lists or stale thumbnail state. If all views became locked
   before the request, return a successful no-op and refresh the group.
4. A never-opened container is initialized through the existing service so ordinary
   downtime admission can later find it. No prompt preparation or render submission
   occurs on click. The normal downtime pass still decides readiness and consumes
   full-board enrollments under its existing rules.
5. Show pending, success, and error feedback beside the group action. Prevent
   duplicate submissions while pending. Report the number of target views enabled;
   this includes targets already enabled. Keep the action available for safe repeat
   use while the group still lacks locks, rather than making it an on/off toggle.
6. Navigating or changing context during a request cannot apply its feedback or
   refresh to a different group/scope. Ordinary revisits read current data without
   introducing timers or per-view enrollment reads on the overview.

## Architecture and impact analysis

Keep the shortcut policy in `LocalCharacterOverviewService`, the existing owner of
group membership and published-lock projection. Add an `enable_downtime` action
there, using `CharacterAssetContainerService.detail` for ordinary scope
normalization and initialization and `DowntimeRenderService.set(..., True, label)`
for each target. Do not put eligibility, identity construction, file discovery,
or enrollment persistence in the browser or route.

Expose a thin `POST /api/local/character-overview/fill-downtime` beside the existing
overview routes in `zet/web/app.py`. Require explicit `universe_id` and the active
app agreement already used by the overview service. Body coordinates are
`character`, `phase`, `pipeline`, and `costume` (empty for base groups). Normalize
costume identity using the container service's returned scope, then find the
matching overview group. Return the normalized scope, `enabled_views`, and a
human-readable acknowledgement. No arbitrary identity or view list is accepted.

Use the same character identity fields and per-view labels as the existing board
adapter. Preserve all pre-existing enrollments, including those of locked views;
this action only enables its target views. Release container locks before calling
the enrollment setter. The fresh request-time projection determines targets;
subsequent foreground lock changes follow ordinary per-view enrollment semantics.

For at most eight targets, reuse the existing setter sequentially. Do not add a
batch registry API, new transaction format, or parallel persistence mechanism.
If a later write fails, earlier successful enrollments remain. Report failure
with an explicit partial-save/retry-safe message and never claim all targets were
enabled. Retrying is safe because enabling is idempotent and retains existing
tokens. Check the existing development-session guard before initializing a board.

Affected implementation files:

- `zet/services/local_character_overview_service.py`: shortcut policy and action;
  update the currently read-only module description to reflect its new action.
- `zet/web/app.py`: thin scoped endpoint and error translation.
- `zet/web/static/character_hub.js`: group button and captured-context feedback.
- `zet/web/static/zet.css`: only scoped wrapping/action layout if needed.
- `zet/web/templates/index.html`: bump the changed hub asset version.

No persistent schema, dependency, configuration, or queue contract changes.
Documentation owners are `Docs/COMPONENTS/LOCAL_CHARACTERS.md` (workflow),
`Docs/COMPONENTS/DASHBOARD_UI.md` (interaction), `Docs/CODE_MAP.md` (new action
entry point), and `Docs/Testing.md` (observed validation). Existing data-model,
invariant, and downtime ADR contracts remain authoritative; no new ADR is needed.

## Invariants and constraints

- Preserve universe isolation, typed costume/view coordinates, enrollment fencing,
  publication receipts, protected images, and existing single-use admission.
- Do not compile prompts, inspect source drift, or use template/provider readiness
  to gate enrollment. Do not add image hashing or full-library validation.
- Do not alter published image bytes, selected IDs, locks, or candidate slots.
  Existing publication recovery through ordinary container access remains intact.
- No new permanent tests/scenarios without Joe's approval. Disposable checks may
  exercise this shortcut against isolated fixture data with prepared results.
- Do not run downtime dispatch in a development session, use normal-library writes,
  or perform a live render. No delegation is authorized.
- The original planning-only boundary was superseded by Joe's explicit
  implementation and review-handoff request on 2026-12-07. Merge and Test
  deployment remain approval-gated.

## Implementation steps

### WP1 - Add the overview service action and HTTP boundary

- Dependencies: none.
- Files/interfaces: `local_character_overview_service.py:enable_downtime` and
  `web/app.py` overview route family; reuse the existing container and downtime
  services without changing their storage or admission contracts.
- Work: enforce app/universe agreement and the existing development prohibition;
  initialize/normalize the requested container with `detail`; obtain the current
  matching overview group; select its unlocked views; enable their existing typed
  identities; return enabled view names and acknowledgement. Add the all-locked
  no-op and explicit partial-save failure behavior described above.
- Acceptance: mixed groups target only missing locks; all-locked groups are a
  no-op; repeated requests preserve enrollment IDs; missing prerequisites do not
  block enrollment; never-opened containers become available to normal admission.
  Wrong scope/universe and development requests cannot write enrollments.
- Validation: disposable service/API checks under ignored
  `test-results/issue-144/`, using a verified Python 3 runtime. Verify exact
  identities, unchanged completed-image bytes/lock state, partial failure plus safe
  retry, and unchanged other-group/universe registry entries. Record the actual
  harness command and result when implemented.
- Status: complete.

### WP2 - Add the group shortcut and local feedback

- Dependencies: WP1 response contract.
- Files/interfaces: `character_hub.js:renderGroup`/`activate`, scoped `zet.css`,
  and the hub script version in `templates/index.html`.
- Work: render the action when `group.views.some(view => !view.locked)`; capture
  the current scope/group and activation generation; POST coordinates using the
  existing `fetchJson` wrapper; disable while saving and display a local status.
  Refresh current data after success without losing disclosure preferences or
  the acknowledgement. Suppress stale completion effects after context changes.
  Retain the costume editor and existing image links/fullscreen behavior.
- Acceptance: Base groups and multiple costumes act independently; repeated
  clicks enable rather than invert; all-locked no-op refresh hides the action;
  errors remain local and retryable; keyboard activation and compact-width title
  wrapping work without overflow. No recurring polling or per-view status fetches.
- Validation: `node --check zet/web/static/character_hub.js`; disposable browser
  journey in the isolated fixture for incomplete/complete groups, server-rechecked
  locks, duplicate clicks, save failure/retry, and a context change during a delayed
  response. Inspect desktop and compact-width screenshots. Record commands and
  evidence paths when implemented.
- Status: complete.

### WP3 - Validate the workflow and synchronize affected knowledge

- Dependencies: WP1 and WP2.
- Files/interfaces: affected component docs, code-map action entry, Testing
  validation record, and this plan.
- Work: run the approved focused regressions, finish disposable gap checks, inspect
  the final diff for unintended behavior, update only affected documentation, and
  record observed results. Archive this plan only after implementation completes.
- Acceptance: original issue criteria hold with no readiness gate or render on
  click; ordinary view toggles and surrounding Character workflows still work;
  all documented results distinguish observed checks from untested behavior.
- Validation: `npm.cmd run test:e2e -- --grep "character-to-costume|Character rename"`;
  `git diff --check`. Run the full approved `npm.cmd run test:e2e` baseline if
  implementation changes shared enrollment behavior or reveals broader impact.
  Keep fixture runs serial. No live check or maintained scenario expansion.
- Status: complete.

## Validation status

Planning verification: read the original issue and all comments (none), inspect
current overview/source/container/enrollment owners and callers, and map existing
E2E assertions. The working tree was clean before adding this plan.

Implementation checks: the approved focused Character scenarios passed (2 tests,
18.6 seconds); issue-worker full E2E validation passed (20 scenarios) at its
recorded base revision before commit; JavaScript syntax, Python compilation, and
`git diff --check` passed. A disposable successful-enrollment endpoint probe was
blocked by the expected development-session guard, which prevents downtime writes
in the isolated fixture. This gap is recorded explicitly; no live or Test
enrollment was attempted. Final helper validation must run against the committed
revision before delivery.

## Risks and alternatives

- Partial enrollment writes are possible with the existing per-view setter. Safe
  retry and truthful error reporting are proportionate to this eight-view shortcut;
  atomic bulk enrollment would require unnecessary persistence changes.
- Current `locked` presentation means an available published image, not merely a
  thumbnail element or an old candidate flag. Reuse that authoritative projection;
  do not introduce an independent lock/source policy for this button.
- Enrollment is a request-time operation. It does not promise immediate filling
  or successful later generation, and it does not manage locks added afterward.
- Container initialization is necessary for never-opened groups. Use ordinary
  service initialization rather than creating records from the web layer or
  changing the scheduler to create containers globally.

## Progress and decisions

- 2026-12-07: reused the overview lock projection, ordinary container initialization,
  and idempotent per-view enrollment. No unresolved product decision identified.

## Final results

Implementation complete; final committed-revision validation and draft PR handoff
remain. Merge and Test deployment require Joe's approval.
