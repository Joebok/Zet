# Complete issue #181 verification and delivery

Status: implementation and verification complete; review handoff pending.
Prepared: 2026-12-09. Inspected candidate: `fe9f60455f9e55df9727fdd03caa37d1e5892cce`.
Issue: [#181](https://github.com/Joebok/Zet/issues/181). Draft: [PR #198](https://github.com/Joebok/Zet/pull/198).
Worktree: `C:/Users/Joe/.codex/worktrees/issue-181/Zet`, branch `codex/issue-181-study-assistance`.

## Outcome and scope

Finish the approved study-assistance contracts and demonstrate that the actual
dashboard, domain services, queue publication and collection work together.
Produce a revision-bound evidence ledger and a clear recommendation for review
and merge. A clean GitHub merge state alone does not establish readiness.

The [approved implementation plan](issue-181-reviewed-study-assistance.md) remains
the product and architecture baseline. This brief owns completion sequencing and
evidence. Its scope includes repairs needed to meet that baseline; it does not
add features, dependencies or permanent scenarios. Implement with one agent.

Joe approved this brief on 2026-12-09, including its bounded Dev provider gate.
Implementation and verification below followed that approval. Merge, Production
updates, and Test deployment remain separate actions under
[the workflow](../../.github/CODEX_WORKFLOW.md).

## Current evidence and its limits

The following are historical results from this chat, not checks rerun during
this planning turn. Preserve their limitations when updating the PR.

| Evidence | What it establishes | What remains open |
| --- | --- | --- |
| Approved suite: 20/20 passed before later edits | Adjacent Narrative, Wizard and queue tasks worked at that revision | Final candidate regression and new study contracts |
| Temporary study storage with `generate_json` replaced by prepared replies | Questions, selective apply, duplicate-operation conflict, stale prose review, basic Ask projection | Actual publication, collector, HTTP transport, model errors and frozen Retry |
| Resource preparation for Codex and local model names | Shared expertise hashes and distinct role bindings | Successful provider execution and actual wire inputs |
| Playwright with assistance routes intercepted | Proposal rendering and selected Apply UI | Real browser-to-service interview, questions, retries, reopening and Ask handoff |
| Held fake response and recreated service instance | Final late-result fence and reuse of saved prompt/system in that narrow case | Actual process restart, queue cancellation and publication races |
| HTTP create/read with an unavailable foreign universe | Rejection of that request | Two valid universes with conflicting ownership and mutation attempts |

The previous claim that focused verification was complete was too broad. These
checks are useful supporting evidence, but several approved behaviors are absent
or incomplete in the current code.

## Initial findings

1. `NarrativeStudyAssistanceService` and its router have no frozen Retry action.
   Failed continuations can leave the visible study session `RUNNING`, because
   errors are recorded in workflow state without updating study session state.
2. Request preparation happens inside `run_turn` before the saved request is
   loaded. A missing or changed skill can therefore affect resume; saved model,
   schema and options are not consistently used as the replay authority.
   Exact prepared-request admission and the planned aggregate bounds are absent.
3. Session replacement overwrites current assistance state without archiving it.
   `_save_session` compares the creative revision only, so concurrent session
   actions can overwrite one another. Answering replaces prior answers rather
   than preserving bounded author evidence. Missing session versions and malformed
   response objects need explicit validation.
4. Apply compares the caller's study revision with current storage but does not
   compare the review's captured study revision. It can accept an old proposal
   if a caller supplies the latest creative revision after a non-prose edit.
   Receipt matching also needs attempt/session identity and a required nonempty
   operation ID. Keep the successful atomic record-write design.
5. Cancel invalidates the session before cancelling all workflows for the study,
   so it can catch a newly started attempt. There is no domain admission callback
   immediately before publication. The existing held fake response check misses
   these races.
6. `narrative_studies.js` starts no polling timer after Start. Dirty detection
   checks only the title; asynchronous actions are not fenced by captured study
   identity. Unmount does not dispose the new callbacks/timers. Close/reopen can
   lose Ask context; there is no usable failed-turn Retry control.
7. Ask profile selection checks only the latest turn, so a follow-up without new
   context can lose study expertise while retaining study context in history.
   `AskContextService` now reports all summaries as Saved, including existing
   editor snapshots. Config disclosure and modal handoff need browser verification.
8. The original active plan still marks all packets pending; the master roadmap
   still describes proposed M4 contracts. Documentation needs an accurate delivery
   and evidence account before handoff.

The completion work addressed these findings in the existing service, workflow,
Ask and UI owners. The completed plan records the implementation and evidence.

Authoritative owners are the existing study service/repository, focused
assistance service, shared instruction/role owners, `AIWorkflowService`,
`AIJobService`, Ask owners, and mounted study controller. Reuse them. Do not
create another executor, study store or provider integration.

## Verification approach

Repair service contracts before using browser success as acceptance evidence.
Freeze one prepared envelope at admission and reuse all of its inputs for resume
and Retry; Retry changes attempt/workflow/job identity only. Keep creative and
session revisions separate. Apply accepted prose and review receipts together.

Run disposable probes through real production boundaries using private fixtures.
Prepared Answers may replace a provider's reply, but must pass through normal
File Proxy publication, inventory, collection and continuation. For Ask local
HTTP, capture a loopback HTTP request and inspect its actual payload. Route
interception may test failure presentation, but cannot establish the happy path.

Final acceptance included one bounded real study interview and one Ask follow-up
per supported provider through AI_Proxy in the authorized Dev environment. Joe
approved this gate. It required no Test deployment. Shared AI_Proxy changes were
outside scope.

## Luna sized work packets

### WP1 - Freeze inputs and enforce bounded contracts

- Dependencies: approval of this brief.
- Files: `zet/services/narrative_study_assistance_service.py`; focused response
  contract module from the approved plan; existing role/composer owners as needed.
- Work: move preparation/admission before activating a turn; validate selected
  catalog model and complete system/prompt/schema/options budget. Enforce the
  approved field/context/response/turn/session bounds and response shape. Resume
  loads the entire saved envelope before reading current skill resources.
- Acceptance: invalid input publishes no Ask and changes no active session;
  changed/missing skills cannot alter frozen work. Empty suggestions settle
  visibly; malformed, unknown-field and mixed-stage replies fail cleanly.
- Validation: disposable `check_admission.py`, including unknown keys/types,
  exact budget boundary and saved-envelope replay after resource changes.
- Status: complete.

### WP2 - Complete attempt lifecycle and frozen Retry

- Dependencies: WP1.
- Files: assistance service, `zet/services/ai_workflow_service.py`,
  `zet/web/narrative_study_router.py`; study owner for session writes.
- Work: persist visible failure, Retry, scoped cancel/supersede, archive-before-
  replacement and bounded question/answer history. Fence transitions by expected
  session and attempt identity under the existing lock. Recover the gap between
  saved attempt and workflow registration. Add publication admission and preserve
  storage pauses. Carry a domain cancellation reason without changing old callers.
- Acceptance: failed work can be retried with byte-identical inputs/model and new
  IDs; cancel cannot affect a replacement session; late results cannot restore it.
- Validation: disposable `check_lifecycle.py` through real workflow/job objects,
  including prepared failures, restart gap, duplicate actions and cancellation
  before publication and during a held response.
- Status: complete.

### WP3 - Complete apply ownership and HTTP isolation

- Dependencies: WP1-WP2.
- Files: `narrative_study_service.py`, assistance service/router.
- Work: check captured whole-study revision, session/attempt ownership and strict
  receipt identity before atomic selective apply. Reject stale reviews after
  every authored change; preserve manual study operation without assistance.
- Acceptance: retrying the same completed operation is harmless; reusing its ID
  for different work conflicts. A fresh caller revision cannot authorize an old
  review. Invalid and cross-universe requests never partially mutate records.
- Validation: disposable `check_http.py` against the actual guarded fixture app
  with two valid universes, matching study IDs and distinct record owners; test
  detail/start/answer/retry/cancel/apply, header/query disagreement, malformed IDs,
  manual title/notes/link edits and atomic-write failure recovery.
- Status: complete.

### WP4 - Repair browser and Ask journeys

- Dependencies: WP1-WP3.
- Files: `narrative_studies.js`, focused assistance UI module where justified,
  `narrative.js`, Narrative markup/styles, `zet.js`, `general_chat_ui.js`,
  `ask_context_service.py`, `general_chat_service.py`, Config disclosure owner.
- Work: add active-only polling, Retry, scoped errors, full dirty-form guards,
  study/lifecycle fencing, deterministic dispose/reopen and explicit Ask handoff.
  Preserve choices and typed answers during polling. Restore editor-summary basis;
  retain the right consultation profile for contextual follow-up prefixes.
- Acceptance: Start settles visibly; edits are never replaced by late responses;
  close/reopen/reload resumes the saved session. Ask can open from the study modal
  with explicit accepted fields, rejects a changed preview at Send, and clears
  context and expertise with Clear. No unselected study or future story data leaks.
- Validation: disposable `check_browser.mjs` against actual APIs/queue-backed
  prepared replies; desktop and 600px screenshots, keyboard actions, failure/
  Retry, stale view, delayed response, dirty navigation and modal focus checks.
  JS syntax and focused source-editor context regression included.
- Status: complete.

### WP5 - Verify real transport and process recovery

- Dependencies: WP1-WP4.
- Files: disposable scripts under ignored `test-results/issue-181/`; production
  fixes only in the owners implicated by a reproduced failure.
- Work: publish helper jobs for Codex/local models through real File Proxy,
  inspect worker routes and inventories, deliver prepared answer bundles, and
  collect via the normal coordinator. Exercise actual Ask Codex publication and
  loopback local HTTP. Restart the fixture server with its retained private roots.
- Acceptance: one provider request per attempt; stable request hashes through
  suspension and actual process restart; correct receipt/owner routing and no
  retired/unknown worker dispatch. New Retry uses new IDs but frozen inputs.
  Verify representative visual digests, selected/locked image hashes and completed
  prompt/input artifacts are unchanged across study actions.
- Validation: disposable `check_transport.mjs` and `check_restart.py`, saving
  request/answer inventories, hashes, process logs and results. Reuse fixture
  `--fixture-root`/`--resume-fixtures`; never kill an unrelated service.
- Status: complete.

### WP6 - Bounded provider acceptance in Dev

- Dependencies: WP5; Joe approved the six-call real-provider gate.
- Files: Dev session evidence and acceptance ledger; no live/test source edits.
- Work: stage/launch the issue worktree following
  [Dev environment](../../Docs/DEV_ENVIRONMENT.md). Use one incomplete text study
  per provider, one interview, at most one question-answer continuation, selective
  Apply and one read-only Ask follow-up. Cap at six provider calls total; stop on
  a material failure and diagnose before spending further calls.
- Acceptance: installed Codex and local model each return through AI_Proxy to
  the intended UI; author intent is retained; suggestions stay pending until
  Apply; Ask sees accepted fields. Record actual models, request sizes, outcome
  and creative-quality observations, including shortcomings.
- Validation: browser/API journey plus private proxy and Zet logs, immutable
  request/result evidence and before/after study values. Keep worker mode and all
  Dev roots; no downtime renders, scheduled exports or Test deployment.
- Status: complete. Joe approved the six-call Dev gate. Codex completed question,
  continuation, selective Apply and Ask; Ollama completed interview and Ask. Its
  unrelated proposal was left pending. See the evidence ledger for timings and
  the creative-quality limitation.

### WP7 - Final regression, documentation and review handoff

- Dependencies: WP1-WP5 and disposition of WP6.
- Files: both issue plans, master roadmap, affected Narrative/AI Jobs/LLM Roles,
  data/invariant/code-map/Testing docs and short ADR if required by the final design.
- Work: reconcile claims with delivered behavior; record each check's revision,
  command, inputs, output path, boundary exercised and result. Explain exactly
  where replies are prepared versus real. Retain disposable evidence in ignored
  files, not a new maintained suite. Update downstream issue clarifications if
  delivered interfaces differ; keep M4 optional to the story milestones.
- Acceptance: no missing mandatory issue behavior or failed required check;
  all covered original packets marked complete and plans archived only then.
  Publish final committed revision, evidence and honest limits on PR #198 and
  issue #181. Apply `needs-review` only at this validated handoff. GitHub currently
  has no checks/reviews; do not invent CI gates or claim absent CI is a failure.
- Validation: after final code changes, run the approved `npm.cmd run test:e2e`
  baseline, changed Python/JS checks, link checks and `git diff --check`; review
  the diff for unintended dependencies, tests or creative-data changes. Repeat
  only affected checks if later documentation-only changes occur.
- Status: complete. Draft PR #198 is ready for Joe review.

## Evidence ledger and completion rules

The ignored `test-results/issue-181/verification-ledger.json` records
rows for domain admission/apply, workflow retry/cancel, HTTP isolation, browser,
Ask, provider transport, process recovery, visual integrity and final baseline.
Each row records the full SHA, command, evidence files, whether a boundary was
stubbed, pass/fail and unresolved limits. An inline probe without retained evidence
is historical support, not the final acceptance record.

Every failure gets a focused repair and rerun. A provider outage is reported as a
specific incomplete gate; it is never converted into a synthetic pass. No Test
release is needed for WP1-WP5. If Joe later requests Test acceptance, perform it
against the committed branch before final delivery under the normal deployment
authorization rules. Merge and deploy only on Joe's explicit request.

## Approved gate decision

Joe approved the bounded WP6 real-provider Dev walkthrough, including the six-call
cap. It passed the transport and author-controlled Apply/Ask acceptance. The local
model's study proposal was unrelated to the established purpose and remains
unaccepted; creative grounding is an explicit limitation, not a passing quality
claim. No Test deployment was required.

## Planning validation

Read-only inspection compared the approved plan with candidate `fe9f6045`, its
service/router/UI/Ask owners, and PR metadata. The worktree is clean before this
brief; fetched main has no commits absent from this branch. No code, provider
work, behavioral checks, merge or deployment ran during this planning turn.
The original planning snapshot records its own planning checks; final behavioral and document validation is recorded below and in the ignored evidence ledger.

## Completion results (2026-12-09)

Disposable service, guarded HTTP, browser, queue publication/collection, retry,
cancellation, restart and selected-field Ask checks passed. Manual create/update
checks also passed for prop, environment and other studies with no assistance
session or provider call. A 12-file before/after
hash comparison of isolated story, scene/target, character-source and reference
image data found no changes during the browser study workflow. The approved E2E
baseline passed 20/20 on its final repeat (2.4 minutes); a transient Windows file
lock in the first 19/20 run passed on focused and full repeats. The temporary
alternate test port was restored after the baseline.

The Dev acceptance used six calls: two Codex interview turns, two Codex Ask calls
(the second followed a disposable harness-path failure), one Ollama interview and
one Ollama Ask. Codex's selected motivation was applied. Ollama's unrelated
proposal remains pending. The captured Ollama Ask request was 2,572 message bytes,
1,717 system bytes and an estimated 6,353 context tokens; it used only the
accepted motivation. Its cold interview took 163.393 seconds. The exact request
artifacts, hashes, job IDs and output files are listed in the ignored ledger.

No selected/locked completed image existed in the isolated study fixture, so a
study-action hash comparison of such a selected image remains unverified. Existing
Narrative image generation, rendering and finishing scenarios passed in the
approved baseline. No permanent test, dependency, merge or deployment was added.
