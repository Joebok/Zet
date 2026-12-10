# Reviewed assistance for narrative studies

Completion status (2026-12-09): implementation and verification complete; draft PR #198 is ready for review. The [verification and delivery completion brief](issue-181-verification-completion.md) records the final acceptance evidence and limits. Earlier focused passes below establish only their named boundaries.

Status: implementation complete; review handoff pending.
Related issue: [#181](https://github.com/Joebok/Zet/issues/181), M4 of [#177](https://github.com/Joebok/Zet/issues/177).
Prepared: 2026-12-09. Inspected baseline: `00b844c7d741ab81f1850c7ed196be916f6897cb` (`origin/main`).
Worktree: `C:/Users/Joe/.codex/worktrees/issue-181/Zet`.
Branch: `codex/issue-181-study-assistance`.

## Goal and authority

Help Joe develop an incomplete reusable study through a few material questions
and selectively accepted suggestions. Manual authoring remains available before,
during and after assistance. Closing the UI or restarting Zet preserves the
session. Accepted prose remains the study's source of truth.

Joe approved implementation and the bounded Dev acceptance gate on 2026-12-09.
The work completed under this plan is in draft PR #198. Merge and deployment
remain separate approval decisions under [the issue workflow](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review). No permanent test, dependency or shared AI_Proxy change was added.

Out of scope: automatic canon, inferred psychology/relationships from artwork,
visual-template edits, renders, story continuity, automatic scene enrichment,
study deletion and later wizard APIs. Character, prop, environment and other
studies retain the same manual capabilities. The helper is text-only and
requires neither a source link nor an image.

## Verified current behavior and prerequisites

- M1 #178 and M2 #179 are merged. M3 #180 merged through
  [PR #197](https://github.com/Joebok/Zet/pull/197); fetched main is `00b844c7`.
  Earlier issue comments calling these contracts proposed are historical.
- [NarrativeStudyService](../../zet/services/narrative_study_service.py) owns
  list/get/create/update and authored validation. Version-1 records live at
  `NarrativeStudies/<id>/study.json`; the repository provides a root lock and
  atomic writes. Updates deep-copy the saved record and revision-fence edits.
  Established prose has ten allowed fields, a 16 KiB per-field limit and a
  128 KiB authored-total limit. Notes/questions are distinct plain text.
- [The model](../../zet/models/narrative_study.py) has four study kinds. Sources
  explicitly select catalog entity or Minor Character IDs. Saved unavailable
  links can survive edits. Sources/images do not establish study identity.
- [Study routes](../../zet/web/narrative_study_router.py) and
  [the controller](../../zet/web/static/narrative_studies.js) provide manual
  authoring. The mounted Narrative view owns their lifetime. There is no study
  assistance session, proposal apply API or study Ask projection yet.
- `narrative_prompt_service.visual_elements` strips study binding metadata from
  visual consumers. Study edits do not enrich render requests. Preserve this
  boundary and the optional ID/revision element bindings.
- [AIWorkflowService](../../zet/services/ai_workflow_service.py) has allowlisted
  domain continuations, restart/storage recovery, attributed requests and
  cancellation fencing. [AIJobService](../../zet/services/ai_job_service.py)
  `generate_json` suspends a continuation with `AIPending`, uses stable request
  identity, collects structured output and supports both providers through File
  Proxy. Its publication accepts prepared guidance with matching role, context,
  system and prompt hashes. A failed job identity must not be reused for Retry.
- [Character Wizard](../../zet/services/character_wizard_service.py) demonstrates
  persisted attempts, pending questions, explicit acceptance and late-result
  checks. Reuse its lifecycle pattern, not its appearance-template domain or its
  older whole-document proposal logic. Narrative's review owns scene fields and
  shared/override behavior, so it is not the study apply implementation.
- [Instruction preparation](../../zet/services/llm_skill_service.py) currently
  selects staging and consultation profiles explicitly. `LLMRole.task_package`
  exists but is not used to select packages; Config's
  `PipelineControlService.llm_roles` assumes any task profile uses staging.
  Extend the shared binding/disclosure owner for the new expertise instead of
  adding another registry or repeating package choices in Config.
- [AskContextService](../../zet/services/ask_context_service.py) admits explicit
  saved/editor source or scene/target offers, recomputes canonical projections,
  and caps projected context at 16 KiB. `GeneralChatService.send` checks the
  preview digest, captures exact per-attempt content and budgets it. Its local
  HTTP and Codex File Proxy transports share preparation. Ask has six replies
  and 8,000 conversation characters; it is not the durable study session.
  `window.ZetAskContext` in `zet.js` currently gives mounted Narrative context
  precedence. Study context requires an explicit scoped offer and precedence.
- M2's recorded Test acceptance passed both providers. A live universe switch
  during a pending response was not observed; deterministic held-response
  fencing was checked. M3 checked browser/API authoring and missing-source
  retention, but did not directly compare selected-image hashes or completed
  production-evidence bytes. These are prior evidence limits, not new failures.

## Desired authoring journey

1. Open or create a saved study, choose Develop study, select model and the
   established fields to work on, and enter creative direction. Unsaved edits
   require explicit Save or Cancel before starting assistance; no hidden save.
2. Preview the exact accepted context, selected fields, any explicitly included
   notes/questions, excluded field names and request-size/admission feedback.
   Nothing reads templates, supporting image metadata, other studies or stories.
3. Start one bounded turn. The helper asks up to three material questions or
   proposes complete replacements for selected established fields. Answers may
   explicitly remain unknown. Direction and answers are discussion evidence
   until Joe accepts prose. A question must not presuppose invented facts.
4. Show each proposed field's current value, complete proposed value and concise
   reason. Start with no accepted rows. Apply selected explicitly ends this
   review, accepts checked rows and rejects the rest; explain that beside the
   action. Reject all changes no authored values. No application is implicit.
5. Close/reopen or restart and resume the current session. Manual edits remain
   possible, but invalidate applicability of the old review. Show stale reviews
   for inspection with a Start from current study action; never rebase them
   automatically.
6. Cancel or supersede a session without deleting accepted prose or evidence.
   Retry a failed turn with exactly its original inputs/model/instructions and a
   new attempt identity. Changing model requires a new turn/session and current
   admission, not a disguised frozen Retry.
7. Explicitly offer selected accepted study fields to Ask. Ask discusses them
   with the same study-development expertise under its read-only contract.
   Suggestions, unanswered questions, notes, other studies and story knowledge
   are not attached as accepted context. Manual studies still work if AI or all
   later milestones are unavailable.

## Architecture and delivered contracts

The approved interface is implemented: the guarded assistance route family
owns start, detail, answer, retry, cancel and apply. The focused assistance
service owns prepared requests and session lifecycle; the study service owns
accepted projection and atomic apply. Existing workflow/job services own
execution.

### Domain and atomic persistence

Keep `NarrativeStudyService` as the only creative-study mutation owner. Add a
focused `NarrativeStudyAssistanceService`, constructed once per bound `ZetApp`,
for interview admission, request preparation and continuation dispatch. Add
`narrative_study_assistance_contract.py` for the study response schema and pure
validation. Do not introduce a universal edit engine or second queue/executor.

Add an optional version-1 `assistance` object to the existing study v1 record;
absent means no session. It contains the current session ID/revision, status,
selected fields/context options, explicit direction/answered-question evidence,
active attempt ID, bounded question/proposal review, row dispositions and the
last apply operation receipt. Keep assistance state out of ordinary manual
detail/list responses except a compact availability/status summary. Preserve it
when manual updates deep-copy the study. Unsupported assistance versions fail
helper operations visibly without disabling manual study reads/edits.

Store immutable per-attempt prepared request/result artifacts beneath
`NarrativeStudies/<study_id>/assistance/<session_id>/<attempt_id>/`. This is
evidence, not a second source of study facts. One current session per study is
sufficient. Starting a replacement first archives the old session state under
its session directory with atomic write, then replaces the current in-record
session; an archive failure leaves the current session intact. Archive writes
may leave harmless unused evidence after a crash, never accepted prose changes.
Archived sessions are read-only evidence, not independently resumable owners.

All in-record transitions use the existing study root lock. Take no study lock
while waiting for a model or acquiring workflow/queue locks. Prepare and publish
an immutable attempt artifact before installing its active pointer; use a
revision compare on installation. Dispatch after releasing the study lock.
The continuation has a final owner/attempt/status check and an admission
callback before publication. If cancel wins, it cannot publish applicable work.

Apply is a single atomic study-record write: current prose, incremented study
revision, completed review dispositions and apply receipt commit together.
Reuse existing field/total validation. This avoids introducing a cross-file
study/session transaction or copying Narrative's nontransactional apply logic.
Retrying the same operation ID and identical choices returns its prior result;
reusing it with different choices conflicts. This receipt remains valid until
the session is archived; old sessions cannot submit new apply operations.

Study `revision` changes only for actual authored changes, including accepted
prose, as today. Assistance state has its own monotonic session revision.
Questions, polling, cancellation, model results and rejection never advance the
creative revision or affect scene visual freshness. Manual edits mark current
review applicability stale in the same write. A late model result may be kept
as historical evidence but never restores current applicability.

### Bounded input, response and apply authority

Proposed service methods: `context_snapshot(study_id, fields)` on the study
owner; `start`, `detail`, `progress`, `answer`, `retry`, `cancel`, `supersede` on
the assistance owner; `apply_assistance` on the study owner. Each mutation
includes universe ID, expected study/session revision as applicable and an
operation ID. Server-created IDs own sessions, attempts, questions and proposals.

`context_snapshot` accepts an explicit nonempty subset of `ESTABLISHED_FIELDS`
and returns title/kind, study ID/revision, selected current values and excluded
field names. It does no source discovery or repair writes. Default selection
is all established fields; oversized context fails visibly so Joe can narrow
it. Never silently drop prose. Identity/revision provenance remains in Zet's
evidence rather than implying source names establish identity.

For assistance only, explicitly selected notes/questions may be attached in
separately tagged speculative/open sections. They never populate established
fields directly. Input direction and answered questions remain author evidence
with their original uncertainty. Do not carry assistant-generated prose,
rejected proposals or unanswered-question premises into the next turn's facts.
Next turns rebuild from current accepted study values and tagged author evidence.
No automatic interview loop: each turn requires a user action.

Bounds: at most eight submitted turns per session, three questions per reply,
ten unique field proposals, 16 KiB per replacement and 32 KiB total raw response.
Direction plus answered-question text is capped at 8 KiB per turn; projected
study context is capped at 16 KiB; the complete prepared prompt is capped at
32 KiB. Session review/history state is capped at 128 KiB separately from the
existing 128 KiB authored-prose limit. Reject overflow before persisting an
unusable transition; preserve existing state and offer a fresh focused session.
Do not count frozen retries as new interview turns. These are implementation
bounds, not changes to the manual study limits.

The backend-owned response contract has a version, a `questions` or `proposals`
stage, and the corresponding bounded list; forbid mixed stages, unknown keys,
unknown/unselected fields, duplicate fields, nontext values and malformed lists.
Each proposal contains field, complete replacement and a nonempty concise reason.
Capture the old value from the saved request, never trust a provider-supplied
old value or ID. Backend validation is required even if the provider accepts a
JSON schema. Zero changes may be reported as no suggestions; it never applies
or invents facts. Do not use images or image metadata as psychological evidence.

Apply accepts only server proposal IDs belonging to the current review. Validate
the entire choice set and all resulting prose before any write. Require exact
universe/study/session/attempt ownership and captured whole-study revision,
including when only an unrelated field changed. Stale/foreign/late/cancelled
reviews return a conflict and preserve all authored content. Rejecting a stale
review remains possible because it does not apply prose. AI cannot change title,
kind, notes, questions, source links, supporting assets or scene bindings.

### Instructions, model, transport and cancellation

Add repository expertise at `Config/LLM_Skills/study-development/` with manifest
and `SKILL.md`. It teaches material questions, non-character adaptation,
uncertainty and preservation of explicit intent, independently of JSON shape.
Bind `study-edit-v1` to a new text-only `narrative_study` role, inheriting
`ai_narrative_scene_model` through existing explicit/universe/global precedence.
Use the existing capability-aware model picker and catalog; no new config key
or provider dependency. Extend existing explicit profile bindings so Config
and preparation disclose/resolve the same package/module sources. Preserve all
old staging, consultation, Qwen and frozen guidance-v1/v2 behavior.

Register only `narrative_study.run_turn` with `AIWorkflowService`. Use structured
`AIJobService.generate_json` through File Proxy for both Codex and local models;
Ask retains its established HTTP local path. Do not borrow GeneralChat's short
executor or add a waiter alongside the common collector. Prove actual envelope
worker routing as part of transport checks, given M2's historical dispatch bug.

Before dispatch, freeze role/profile, selected model/provider, study revision,
context, author evidence, effective system, prompt, schema, options and hashes.
Pass matching prepared guidance, including `prompt_sha256`, through the existing
publication boundary. Resume reuses the attempt/job identity and artifacts;
Retry creates new attempt/workflow/job IDs, copying the original prepared inputs.
It does not recompose installed skills, read fresh context or switch models.
Retry of a now-stale basis stays historical; offer Start from current study.

The catalog validates model availability/capabilities but does not guarantee
context-capacity metadata. Do not invent a capacity API or require proxy changes.
Cap complete composed system/prompt/schema bytes at 48 KiB for every provider.
For local structured turns, explicitly freeze `num_ctx: 8192` and
`num_predict: 2048`; conservatively estimate the complete prepared request using
the existing Ask byte-based convention plus schema, output and safety reserves.
Reject estimates beyond that requested budget before dispatch; honor any smaller
capacity explicitly advertised in existing model metadata. This is an application
admission policy, not proof of a model's native capacity. Show the estimate and
unknown-capacity limitation; overflow offers narrower fields or another model,
never trimming or substitution. Truncated output fails visibly for focused Retry
or a new turn. Ask retains its existing 8,192/1,024 local options and exact
payload checks. Codex uses the finite byte limits without claiming a token limit.

Cancel first fences the study session/attempt under its lock, then calls scoped
`AIWorkflowService.cancel_matching` outside it using universe, service, study,
session and attempt IDs. Extend that existing helper with an optional reason
instead of its hardcoded Draft-image-deletion message; carry that reason through
the marker, queue supersession and terminal workflow status, preserving existing
caller defaults. A running provider may finish, but no late result can become applicable.
Use the current storage pause/recovery path; do not turn storage failure into
an editable replacement session. Recovery must dispatch an installed but not yet
submitted attempt once, and never reactivate a superseded one.

### Explicit Ask projection and browser boundaries

Add `kind: narrative_study` to `AskContextService` with saved-only basis, explicit
study ID and selected established fields. Recompute through the shared study
projection for preview and Send; reject digest/revision drift. Show exactly
which fields and revision are attached. A study with unsaved changes must Save
before those changes can enter this accepted context; Editor snapshot is not
offered for study context in M4.

Add a read-only `study-consultation-v1` profile on `general_chat`, combining the
same study-development expertise with the existing consultation contract. Select
it for prepared Ask prefixes containing explicit study context, including
follow-up questions; Clear removes that context and profile. No study provider
response is executable in Ask. Package limits, exact budgeting, frozen per-attempt
evidence and both existing transports apply unchanged.

Add a focused study-assistance UI module mounted by `narrative_studies.js` with
markup in `narrative.html` and scoped styles in `narrative.css`. Preserve manual
drafts and use existing navigation guards for study/New/universe changes. Give
the explicit study context offer precedence over mounted Narrative only while
that study is selected for Ask; remove it on close/unmount/universe change.
Do not attach all studies or a bound study automatically from scene context.

Guard every request with captured universe, study/session/attempt and lifecycle
generation. Dispose listeners, pending response ownership and timers on unmount.
Poll compact progress only while visible active work exists, load detail when
settled, and refresh on reopen/tab return/action. Keep row choices and typed
answers across polling and dialog close; persist submitted author evidence and
pending review across restart. Unsubmitted answers/choices need only survive
the current mount and must be guarded before navigation. Render provider prose
as text, with local progress/error feedback, accessible labels and keyboard use.

Proposed HTTP additions under `/api/narrative-studies/{study_id}/assistance`:
POST start; GET detail; GET `/progress`; POST `/answer`, `/retry`, `/cancel`,
`/supersede`, `/apply`. Routes validate/serialize and delegate, using the existing
guarded universe family. Return 409 for stale ownership/revisions, 404 for absent
same-universe resources, 400 for invalid shape/bounds. No new unguarded route.

## Impact and invariants

- Owners: study model/repository/service plus the focused assistance service and
  contract; `zet/app.py` constructs it. Existing atomic storage owns persistence.
- Shared consumers: instruction composer, role registry, Config disclosure,
  workflow cancellation callers, coordinator recovery and GeneralChat preparation.
  Preserve their defaults and frozen historical envelopes.
- Browser/HTTP: study router, `narrative_studies.js`, focused assistance module,
  `narrative.html`/`narrative.css`, `zet.js`, and `general_chat_ui.js` only where
  required for the explicit saved study offer and visible context selection.
- Knowledge owners: `Docs/COMPONENTS/NARRATIVE.md`, `AI_JOBS.md`, `LLM_ROLES.md`,
  `Docs/DATA_MODEL.md`, `Docs/INVARIANTS.md`, `Docs/ARCHITECTURE.md` for the new
  service relationship, `Docs/CODE_MAP.md`, and observed evidence in
  `Docs/Testing.md`. Add a short ADR for same-record selective apply and context
  authority if this architecture is approved. Allocate the next ADR number at
  implementation time. Keep the master roadmap active.
- Never change rendering/templates, ordered bindings, selected/locked images,
  completed prompt/input records or study-free visual projection. No catalog
  rebuild, normal-library writes, optional live Narrative run or production
  configuration load. Keep `ZET_WORKER_MODE=1` for all coding/checks.

## Implementation packets

Each packet is Luna sized: one bounded responsibility, explicit interfaces,
dependencies and an acceptance checkpoint. Commands below identify focused
evidence; observed results are recorded after the packet list.
Disposable scripts live only under ignored `test-results/issue-181/`.

### WP1 - Study session aggregate, projection and atomic apply

- Dependencies: Joe's plan approval; recheck fetched main for changed interfaces.
- Files: `narrative_study.py`, `narrative_study_repository.py`,
  `narrative_study_service.py`; new `narrative_study_assistance_contract.py`.
- Work: implement optional assistance v1 state, compact public projection,
  session/creative revision separation, read-only selected-field context,
  response validation, archive-before-supersede and single-record selective apply.
- Acceptance: image-free studies still CRUD manually; valid selected rows commit
  together once; other rows reject; malformed/stale choices preserve every field;
  manual edits preserve session evidence and invalidate old applicability.
- Validation: `python3 -B test-results/issue-181/check_study_contract.py` with
  temporary roots, malformed replies, failure injection and repeated Apply.
- Status: complete.

### WP2 - Shared expertise, role binding and Config disclosure

- Dependencies: WP1 schema/context decisions.
- Files: new `Config/LLM_Skills/study-development/manifest.json` and `SKILL.md`;
  `llm_role_service.py`, `llm_skill_service.py`, `pipeline_control_service.py`.
- Work: bind edit and consultation profiles to the shared expertise, distinguish
  their output/authority contracts, centralize applicable package disclosure in
  the existing registry/composer boundary, preserve old profiles.
- Acceptance: structured helper and Ask use identical expertise hashes; Ask has
  no edit schema/authority; Config opens the actual resources; no Qwen guidance
  attaches to the text-only helper. Frozen v1/v2 envelopes remain unchanged.
- Validation: `python3 -B test-results/issue-181/check_preparation.py` for both
  supported model families, old profiles and invalid bindings/resources.
- Status: complete.

### WP3 - Durable bounded turns, frozen Retry and cancellation

- Dependencies: WP1 and WP2.
- Files: new `narrative_study_assistance_service.py`; `zet/app.py`,
  `ai_workflow_service.py` and narrowly affected cancellation callers if needed.
- Work: implement start/answer/detail/progress/retry/cancel/supersede; exact
  preparation/budgeting, attempt artifacts, admission fences, continuation
  registration and storage/restart recovery. Reuse existing structured AI jobs.
- Acceptance: held Codex/local prepared responses suspend without duplicate
  submission; restart resumes once; cancel/supersede fences late answers;
  Retry preserves inputs/model/hashes while changing IDs, including after a skill
  update. No result writes creative prose. Oversized prepared requests reject;
  absent capacity metadata remains an explicit estimate limitation.
- Validation: `python3 -B test-results/issue-181/check_lifecycle.py` using real
  preparation/publication with private queues and prepared result files; include
  cancel-before-publication, storage failure and restart windows.
- Status: complete.

### WP4 - Thin study assistance routes

- Dependencies: WP3 and WP1 apply API.
- Files: `zet/web/narrative_study_router.py`; existing universe guard only if
  inspection shows an uncovered subpath (the family is already guarded).
- Work: expose the proposed HTTP contract with consistent status/conflict
  handling and compact progress; do no orchestration in routes.
- Acceptance: foreign/header/query ownership, malformed IDs, stale session and
  unknown proposal IDs cannot mutate or reveal another study; duplicate Apply
  is harmless; API start does not force image/source availability.
- Validation: `python3 -B test-results/issue-181/check_http.py` against the
  isolated fixture/ASGI app with held prepared replies.
- Status: complete.

### WP5 - Explicit accepted-study Ask integration

- Dependencies: WP1 projection, WP2 expertise, WP4 study detail.
- Files: `ask_context_service.py`, `general_chat_service.py`, `zet.js`,
  `general_chat_ui.js`, and a small context handoff from `narrative_studies.js`.
- Work: admit saved selected study fields with revision/digest; bind read-only
  study consultation for contextual prefixes; offer explicit saved study context
  and exact preview/refresh, retaining existing No context and history semantics.
- Acceptance: both Ask providers use the same accepted snapshot and expertise;
  follow-up retains tagged context; Send rejects changed study revisions; Clear
  removes it; no notes/questions/rejections/other studies or story state leak.
- Validation: `python3 -B test-results/issue-181/check_ask.py` including loopback
  HTTP wire capture and File Proxy inventory hashes; disposable browser context
  precedence/refresh/Clear/universe-switch checks.
- Status: complete.

### WP6 - Study interview and review UI

- Dependencies: WP4, WP5 handoff and shared navigation/model controls.
- Files: `narrative_studies.js`, new `narrative_study_assistance.js`,
  `zet/web/templates/narrative.html`, `narrative.css`; minimal mount integration
  in `narrative.js` only if required.
- Work: implement the seven-step authoring journey, current/proposed rows,
  explicit selective Apply/reject, question answers/unknown, visible scope/model,
  resume/Retry/cancel, dirty-editor guards and active-only polling.
- Acceptance: close/reopen/restart retains pending review and submitted answers;
  manual edits survive; delayed foreign/stale responses are discarded; keyboard
  actions and desktop/compact layouts keep action feedback near the controls.
- Validation: `node --check` on changed JS; disposable
  `node test-results/issue-181/check_browser.mjs` with prepared replies and
  screenshots inspected at desktop and 600px width.
- Status: complete.

### WP7 - Reconciliation, representative regression and review handoff

- Dependencies: WP1-WP6 complete.
- Files: affected documentation listed above; master roadmap; this plan, then
  its archive under `plans/completed/` after actual completion.
- Work: run the acceptance matrix, fix failures, record measured evidence and
  limits, reconcile main/downstream planning prompts, complete documentation and
  deliver committed/pushed changes in a draft PR. No merge/deployment implied.
- Acceptance: all issue criteria have evidence or an explicit unresolved limit;
  functionality is complete without M5-M9; roadmap distinguishes delivery from
  deployment and no proposed interface is described as delivered prematurely.
- Validation: focused approved commands below, approved 20-scenario baseline,
  link checks and `git diff --check`; final diff review for accidental source,
  production-record, dependency or maintained-test changes.
- Status: complete.

## Validation and acceptance matrix

Prepare the existing isolated fixture with
`python3 -B -m zet.scripts.prepare_issue_workspace` when implementation begins;
use its verified worktree Python 3 environment for probes. No fixture/bootstrap
or E2E execution is necessary for this documentation-only planning revision.
Run suites serially across worktrees. All new checks are disposable, not
maintained coverage additions.

| Required outcome | Planned direct evidence | Existing regression and its limit |
| --- | --- | --- |
| Develop an incomplete study and resume without losing manual edits | WP1/WP3/WP6 image-free question, unknown answer, close/reopen, process restart and selected apply journey | Character Wizard's prepared resume/accept journey exercises shared continuation behavior, not study persistence |
| Pending/rejected/unanswered material remains distinct from facts | Inspect next-turn prepared payload after reject/skip, accepted projection and archive | S3 checks explicit Narrative review, not study canon |
| Stale/late results cannot overwrite | Held replies, cancel/publication race, manual edit, supersede, foreign universe and all-or-nothing apply probes | S4 checks cross-universe collection; new study ownership needs direct checks |
| Reusable expertise, different contracts | Compare edit/Ask package hashes, schemas, final systems, HTTP and File Proxy evidence | No maintained Ask scenario proves this |
| Frozen retry/resume and bounded both-provider transport | Compare immutable requests after skill/model changes; new Retry IDs; oversize rejection, absent-capacity disclosure and prepared replies | Existing recovery test checks late retry fencing in another workflow |
| Standalone and non-character manual functionality | Prop/environment/other/manual CRUD with AI unavailable and missing sources | No dedicated maintained study scenario |
| Visual and finished-image integrity | Compare visual input digests, scene/source bytes, completed prompt/input artifacts and selected/locked image hashes before/after question/reject/apply; one completed-image select/lock path using disposable fixture | S1/S3 and finishing preserve representative visual/lock tasks, not byte equality for all M4 operations |
| Honest stopping point and knowledge | API/UI feature audit, links, roadmap/discovery entries and downstream clarification | Synthetic answers do not establish creative quality or live timing |

Focused existing commands after shared changes:

```powershell
$env:ZET_WORKER_MODE = '1'
npm.cmd run test:e2e -- --grep "library and narrative|narrative interview|unified AI queue|Character Wizard|universe style and species"
npm.cmd run test:e2e
git diff --check
```

The approved baseline and policies are owned by [Testing](../../Docs/Testing.md).
Do not add permanent scenarios or expand existing assertions beyond their
approved task purpose. New role Config disclosure and both Ask paths need direct
disposable checks; passing the baseline alone does not establish them.

For creative quality, a bounded real-provider study interview and Ask follow-up
may run through AI_Proxy in the authorized isolated dev environment after
implementation. Record exact selected models, request sizes and observed
outcome separately from prepared-response correctness. If unavailable or not
performed, explicitly leave creative quality/provider adherence unverified.
The optional live Narrative check and Test/Production execution still require
their separate authorization. Test acceptance is not a prerequisite invented by
this plan; if Joe requests it, finish it before final PR handoff.

## Risks, decisions and roadmap reconciliation

- A new domain continuation and single-record review require more than the
  original three-packet sketch. Seven bounded packets keep shared contracts
  explicit; relative effort is reassessed as Medium, not a schedule/credit
  estimate. M4 remains optional to M5-M8; do not add dependencies on it.
- Embedding current assistance state is a deliberate atomicity choice. Evidence
  and archived sessions stay out of the hot record; public manual detail stays
  compact. A separate session file would require cross-file apply recovery that
  this single-study mutation does not need.
- Extending shared package disclosure and cancellation is limited to existing
  owners and preserves old callers. Do not migrate unrelated workflows or
  redesign the instruction framework during this issue.
- Large studies/local capacities can exceed bounded context. Narrow selected
  fields or select an adequate model; never silently truncate or infer absent
  facts. Exact measured latency/quality is unknown at planning time.
- M3's visual projection must stay unchanged. M5 must still define reusable
  baseline versus story-local/ordered state; M4 session transcripts and Ask
  history cannot be used as either layer's canon.
- Publish a linked clarification on #182 and #183: M3 is merged, M4 contracts
  are proposed, selected accepted context is explicit, and M4 does not provide
  continuity or a generic wizard executor. Reconcile again on discoveries and
  at delivery. Significant product/scope changes need Joe's decision.

## Progress and observed checks

- 2026-12-09: read issue #181 and its trusted prerequisite comments, fetched
  `origin/main`, confirmed PR #197 merged, inspected authoritative study,
  preparation, workflow, Ask, UI and approved regression owners.
- Created/attached the isolated issue worktree and verified its root and branch
  before writing this plan. The retained scheduled-worker claim belongs to
  issue #156; it was neither recovered nor replaced for this direct request.
- Issue #181 was marked `in-progress` at investigation start. The M4 roadmap
  entry and affected component, invariant, data-model, role and testing docs were
  reconciled with delivered behavior. Publication and final document validation
  are recorded in the completion plan.

## Focused check follow-up (2026-12-09)

A disposable Python 3 check with temporary study storage and prepared structured
responses passed interview questions, an explicit unknown answer, complete-field
proposal validation, selective apply, operation idempotency/conflict, explicit
Ask projection, immutable per-attempt request artifacts, and stale review fencing
after manual edits. The check exposed that duplicate Apply evaluated the now
terminal session before its receipt; receipt lookup now occurs first, so an
identical operation is safe to retry while changed choices conflict.

Instruction preparation passed for `codex:gpt-6-luna` and `general:latest`:
edit and read-only Ask profiles resolve the same study-development resource hash
while preserving distinct role contracts. Python compilation, changed JavaScript
syntax checks and `git diff --check` passed again. No provider execution, Test
release, permanent test or production/library mutation was used.

Additional fixture verification passed API create/read and foreign-universe
rejection, plus a disposable Playwright journey that selected a study, opened
assistance, reviewed a prepared proposal, submitted selected Apply and observed
the authored field refresh. A held provider response race confirmed Cancel fences
the late proposal. Recreating the assistance service after `AIPending` resumed
the same attempt and preserved model, system, prompt and guidance bytes before
accepting the prepared result. These are local prepared-response checks, not a
live provider or Test deployment.

The historical planning checks did not establish actual provider execution,
quality or process restart. The completion plan records the final verification
and remaining limits.

## Completion verification (2026-12-09)

All issue behavior is implemented in the study, assistance, workflow, Ask and
browser owners. The completion plan's WP1-WP6 are complete; WP7 covers final
commit, push, board update and draft PR handoff. No new permanent scenario,
dependency, Test deployment or production/library mutation was used.

Disposable service checks passed bounded request admission, malformed response
handling, frozen retry, scoped cancel/supersede, publication admission, receipt
identity, stale review rejection, cross-universe mutation rejection and
process-restart resumption through actual File Proxy collection. The browser
check passed create/save, a question and answer, pending proposal review,
selective Apply, accepted-field Ask handoff, editor-basis preservation, failed
attempt Retry and unchanged frozen request fields. A 12-file before/after hash
comparison covering story/scene/target records, character source records and
reference images found no visual-data changes.

The approved E2E suite passed 20/20 on its final repeat (2.4 minutes), with the
same Character management scenario passing alone after a transient Windows file
lock in the first 19/20 run. Because an unrelated E2E fixture already owned
port 8765, the suite used a temporary isolated port 8775 configuration; those
test-only edits were restored. `git diff --check`, Python compilation and the
changed JavaScript syntax checks passed.

The approved real-provider Dev gate used six calls. Codex returned questions,
accepted one bounded answer, produced a motivation proposal that was selectively
applied, and answered a read-only Ask from that saved field. Ollama returned a
motivation unrelated to the supplied purpose; it remains unaccepted. Ollama also
answered a read-only Ask using the accepted Codex motivation. This verifies both
provider transports and the author-controlled Apply path, but does not establish
that local-model study proposals are creative or grounded. Its cold model load
took 163.393 seconds. The ignored verification ledger records request
identities, sizes, hashes, artifacts and limits.

No selected/locked completed image was present in the isolated study fixture;
image byte equality for a study action against a selected/locked completed image
remains unverified. Existing Narrative render/finishing baseline scenarios pass.
No Test acceptance was requested, so deployment is not part of this completion.
