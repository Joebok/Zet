# Ask Test acceptance and defect repair

Make Ask reliable enough to evaluate on Test, with clear context selection and
direct evidence for every acceptance criterion in [issue #179](https://github.com/Joebok/Zet/issues/179).
This fresh repair brief supplements the [original implementation plan](issue-179-scoped-ask-context.md).
Joe approved implementation on 2026-12-09. Work stays on
`codex/issue-179-scoped-ask` and PR #191.

## In scope

- Diagnose questions that remain on Waiting for AI without a new queue job.
- Correct stale context when changing the open Character/Costume source document.
- Explain and directly verify Saved values, Editor snapshot, and no context.
- Check universe isolation, delayed answers, Retry, Clear, actual provider inputs,
  and context limits against #179 rather than relying on adjacent E2E scenarios.
- Repair confirmed gaps in the existing scope and update affected documentation,
  the active implementation plan, roadmap, and directly affected downstream guidance.
- Preserve current Test conversations as diagnostic evidence. Planning performs
  read-only Test inspection; it does not restart Test, clear chats, or submit jobs.
- Keep candidate boards and containers outside context discovery. The approved
  M2 scope is selected Narrative scene/target and Character/Costume source editor.
  Joe described board behavior as an observation, not a request to expand scope.

## Intended operation and operator checks

| Mode | Intended input | Simple acceptance check |
| --- | --- | --- |
| Saved values | Current saved document or Narrative authoring values, resolved by the owning service | Use a saved sentence that differs from the unsaved editor. Ask must use the saved sentence and identify its source. |
| Editor snapshot | An explicit copy of the visible editor at capture time, including unsaved changes | Change a sentence without saving. Ask must use the draft sentence and label it as an editor snapshot. The saved file must remain unchanged. |
| No workspace context | No new workspace input for that question | Start a fresh chat and ask a general question. No authoring snapshot or consultation skill should be attached. Existing chat history is still included unless cleared. |

For Narrative, existing autosave may save an edit independently of Ask. A draft
test must hold autosave in an isolated fixture to establish a real difference;
merely choosing two modes after autosave completes may legitimately give the
same answer. Character/Costume Source Editor is the clearest manual mode check.

Changing the visible source document must update the pending context offer and
summary. Already submitted turns retain their original context. On every open,
the dialog captures the current document or selected target and shows its exact
scope before Send. Capture reads controller state without saving. An explicit
Refresh context action replaces only the pending snapshot. Source identity
changes invalidate any old pending snapshot; a visible old summary cannot be
used with a different underlying context. Closing/reopening the dialog captures
the newly opened document. Late responses never overwrite the new offer.

## Agreed real Test evaluation

Joe selected **Codex runs it on Test** on 2026-12-09. After repair approval and a
separately authorized Test deployment, Codex will execute the bounded acceptance
walkthrough and record actual requests, captured context and replies. This
selection settles evaluation ownership; it does not approve implementation or
another deployment by itself.

Use at most twelve short text-only provider requests through AI_Proxy. Select
Codex and one available local text model through Zet's existing model catalog;
report an unavailable local path as incomplete rather than substitute another
provider silently. No image renders or scheduled work are part of this check.

Prepare small text-only fixtures in two clearly named acceptance-owned Test
universes using existing supported setup operations. Plan approval includes
those fixture records and normal chat Send/model/Clear effects inside them.
Do not clear Joe's Photoland or ZetTester conversations or modify his existing
creative records. Preserve their queued-turn evidence for diagnosis. Any
recovery that would replay an existing request needs its own concrete review;
do not automatically resubmit ambiguous work.

The fixtures contain contrasting source facts and target overrides, with no
selected/locked images. Exercise each provider against saved/draft Costume and
Character sources and a selected Narrative target, including more than two
successive Codex replies. Switch universes while a reply is genuinely pending
and confirm it returns only to its original chat. If a reply settles too quickly,
use the disposable held-response check for the deterministic timing assertion
and record the live limitation rather than claim the live race was exercised.
Keep snapshots/replies in ignored private evidence. Retain the acceptance-owned
fixtures identified in the final handoff so Joe can inspect them; no bulk cleanup
or deletion of pre-existing data is authorized.

## Observed evidence, 2026-12-09

- Test `/api/health` reports ready at revision
  `5497e6b9e5c71203b018ce9830c652070246c982`, boot
  `0526b24d20e74627891d22300817abf7`. PR #191 is open at that same revision.
- Joe reports Narrative/source context is available and can answer specific
  questions. This supports basic usefulness; it does not establish saved/draft
  correctness or provider parity.
- Read-only saved-state inspection found active Codex turns still `QUEUED` in
  Photoland (created `2026-12-09T13:22:13Z`) and ZetTester (created
  `2026-12-09T13:23:29Z`). Chat contents were not changed.
- `GeneralChatService` has a shared two-thread executor. Its Codex branch waits
  for up to 7,500 seconds without checking whether the active turn settled or was
  cleared. `AIJobCoordinator._general_chat` can independently apply and finish
  the same answer, removing the payload the waiter expects. Worker exhaustion is
  a strong hypothesis for queued turns with no new job, not yet a proven live
  thread diagnosis. Both consumers and terminal-failure handling must be traced.
- `general_chat_ui.js` resets its context object on open but does not reset the
  selected mode and displayed summary. Capture runs on mode change only. This
  can display old context while no matching snapshot is held. Source Editor's
  bridge reads the current `state.sourceEditor`, so the current source identity
  and the dialog's retained presentation must be checked separately.
- Inspection also shows remaining acceptance gaps: Send accepts a browser
  snapshot without resolving its original offer/digest; context preview reads
  sources through broad editor loading; Narrative draft overlays do not fully
  recompute effective visual values; provider preparation/byte estimates use
  separate builders and Codex can compose guidance twice. These require direct
  contract checks and proportionate repairs, not more claims based on the 20
  adjacent scenarios passing.
- `detail()` omits submitted context summaries, despite saving snapshots in the
  private transcript. The UI therefore cannot show each old turn's basis after
  navigation. The no-context preview returns a nonempty context object, which
  `_run` can treat as scoped; this violates the intended skill-free general path.
- Budget preview and dispatch use different encodings. `_limits` does not count
  all context labels/message framing, Retry checks the full transcript rather
  than its exact submitted prefix, and the browser adds question/image amounts
  to GET results that may already include them. Exact request/budget comparison
  is required, including a selected source line range that fits a local request.

## Implementation progress

- **WP1 repaired locally:** the active turn owns a stable file-job ID before
  publication. Its submission worker returns once published, and the existing
  coordinator owns answer/failure settlement. Late cleared/recovered results are
  marked superseded. Direct disposable checks passed three sequential Codex
  submissions and completion, terminal failure settlement and late-result
  fencing. The first real Test send exposed an integration gap at file-proxy
  publication; the follow-up repair now passes actual FileProxyClient staging
  and publication with frozen guidance.
- **WP2 complete:** Send recomputes the preview and requires its digest. Source
  reads are canonical Character/Costume templates in the selected universe.
  Narrative effective-style projection now belongs to `NarrativeSceneService`
  and is shared by target detail and Ask; saved/editor overlays remain read-only.
- **WP3 complete:** Send/Retry prepare one frozen prefix, instruction set,
  context and ordered image evidence before accepting the active attempt. File
  submission reuses the saved instructions; HTTP uses the same instructions and
  records the actual wire-message/request hashes. Disposable fake-proxy checks
  passed a Retry-prefix comparison, one system instruction, success/failure
  settlement and local budget boundary.
- **WP4 complete:** Ask captures on every open, refreshes on template identity
  changes, invalidates a changed draft, carries explicit source line selection,
  shows the exact pending projection and retains per-turn basis summaries.
  A private browser check passed Costume -> Character, Saved -> Editor snapshot,
  selected lines and no-context display.
- **WP5 complete:** affected ownership/operation docs and roadmap are updated.
  Direct checks, the approved E2E baseline and final diff review passed for
  `a5e08361`. Joe authorized and Test deployed that exact SHA. Four live Codex
  requests completed across both acceptance universes. Saved and editor-snapshot
  projections returned their distinct expected values; reopening Ask after
  switching the source editor from Costume to Character showed the Character
  scope; switching universes loaded only the second universe's Costume scope.
  The local provider subsequently completed two short, context-bounded checks:
  `general:latest` answered `Green` from the selected saved Costume line, and
  correctly distinguished inherited `warm afternoon` from the selected
  Narrative target's effective `cold moonlight` override. The full Costume
  template was rejected before dispatch by the 8,192-token local budget.
  A further Codex Narrative question returned the unique violet-lantern target
  marker. All submitted requests completed; no request was duplicated.

### Final Test acceptance record, 2026-12-09

- Test health reports the deployed app revision
  `a5e0836167c55ed9e119e3fda7550d38e538c2ce`. The exact SHA's deployment run
  passed the approved 20-scenario E2E suite. The repair commit is pushed on the
  issue branch; later branch commit `998f7ef0` contains documentation only.
- Codex live checks passed Saved Costume, unsaved Editor snapshot, source switch
  to Character, a second universe's Costume, and the selected Narrative target.
  The local HTTP path passed a selected saved Costume line and Narrative
  inherited/override check. The submitted job records appeared as Complete in
  their expected universe. Captured Narrative context showed the selected target,
  assigned participant metadata, inherited lighting, local override and
  effective lighting, with no reference pixels.
- The pending-universe live timing row is **unverified live**: the Codex answer
  settled before the UI could switch universes. The resulting B reply remained
  in B; switching to A showed A's own chat/context and no B reply. The disposable
  held-response check covers the deterministic stale/universe-response fence,
  but is not claimed as a live pending race. Retry/Clear live user workflows
  were not repeated because their bounded transport/lifecycle checks are
  disposable service/browser checks.
- Full-template local admission correctly rejected before dispatch at the
  8,192-token budget. The short selected-line request was accepted and answered
  after the shared AI_Proxy runtime cleared. Candidate boards and containers
  remain outside the agreed M2 context scope; their lack of context discovery is
  expected under issue #179's selected editor/Narrative scope.
- Direct disposable checks, Python compilation, the approved 20-scenario E2E
  baseline and `git diff --check` passed. No maintained scenario was added.
  Acceptance-owned universes `Ask179 Acceptance A` and `Ask179 Acceptance B`
  remain on Test for Joe to inspect.

WP5 is complete with the live pending-race limitation recorded above. No further
Test deployment is needed for the documented-only follow-up. Keep PR #191 draft
for Joe's review; merge and production remain separate decisions.

## Proposed solution architecture

Keep context policy with SourceEditorService and NarrativeSceneService. The Ask
context service should coordinate bounded, universe-owned projections and source
digests. Extract the shared pure effective-value projection rather than retain a
second implementation in Ask. Browser controllers supply explicit identity and
draft values; the server validates and freezes the accepted basis.

Use one prepared conversation/instruction owner for admission, persisted attempt
evidence and both transports. Preserve the existing coordinator as the owner of
file-job collection and return the short submission worker once the job is
published. Persist the job/attempt binding so the coordinator can apply success
or failure without a competing 7,500-second waiter. Reuse existing receipts and
recovery rather than build a new scheduler. HTTP work retains bounded execution
and explicit failure handling. Diagnose whether another condition contributes to
the live stall before applying this change; record any deviation with evidence.

Retry uses the failed turn's frozen conversation prefix, context and images.
It may use the current selected model and current guidance as an explicit new
attempt, preserving prior attempt evidence. It does not acquire later turns or
read today's editor state. Clear and legacy jobs must be fenced against the
exact active generation, turn and attempt. Read-only GET/status calls do not
reload full context or repeatedly compose guidance during polling.

## Proposed Luna sized work packets

### WP1 - Prove stalled-turn cause and repair dispatch lifetime

Status: complete; direct lifecycle checks pass.

- Files: `general_chat_service.py`, `ai_job_coordinator.py`, existing job receipt
  and failure handlers as needed. Dependencies: plan approval.
- Capture a minimal diagnostic summary of active turns, job IDs/receipts and
  worker state without exposing prompts. Reproduce more than two successive
  coordinator-collected answers in a disposable fixture. Trace terminal failures,
  Clear, navigation and Retry before choosing the narrow lifecycle repair.
- Acceptance: a third and later question stages promptly; terminal failures leave
  Waiting; Clear and late answers release work and cannot apply to a newer attempt.
- Persist job/attempt identity before reporting execution as queued; distinguish
  submission waiting from an actual staged job. Transport failure must produce
  a visible failure, not an abandoned QUEUED record. Do not replay a possibly
  published request after a process stop. Retained failure receipts must settle
  only their matching active turn.
- Validation command: verified Python 3 runs ignored
  `test-results/issue-179-repair/check_dispatch.py`, with prepared coordinator
  results and worker completion assertions. Never increase the pool or shorten
  a timeout to hide the cause. Confirm existing S4 with
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"`.

### WP2 - Resolve authoritative saved and draft context

Status: complete; direct context checks pass.

- Files: `ask_context_service.py`, `source_editor_service.py`,
  `narrative_scene_service.py`, and existing pure prompt/effective-value owners.
  Dependencies: agreed snapshot contract before WP3/WP4.
- Constrain source documents to canonical selected-universe masters; keep saved
  revision/draft identity and explicit partial ranges. Reuse one pure Narrative
  projection for inherited settings, local overrides, style and transparency.
  Resolve only assigned participants and metadata. Preview and Send never save.
- Acceptance: both sample prompts use the intended saved/draft values; source
  changes between preview and Send are visible; no broad file reads, domain
  writes, crop creation or completed-image changes occur.
- Server projection must reject cross-universe, noncanonical, oversized and
  unknown fields before reads/dispatch. Recheck the bounded offer and source
  dependencies at Send, comparing the preview digest; stale saved dependencies
  yield a refresh instruction. Do not accept browser-authored summaries or
  snapshots as proof of authoritative source identity. A partial document is
  explicitly labeled and exposes selected lines/section context before Send.
- Validation command: verified Python 3 runs ignored
  `test-results/issue-179-repair/check_context.py`, using disposable source/target
  fixtures, write spies, source/style revision changes and one representative
  completed-image record. Reuse the existing template save/conflict scenario.

### WP3 - Prepare, budget and freeze a complete attempt once

Status: complete; direct prepared-attempt checks pass.

- Files: `general_chat_service.py`, `ai_proxy_http_service.py`, existing skill
  owner and file adapter only as needed. Dependencies: WP1/WP2 contracts.
- Make admission use the exact prepared instructions/messages/context subsequently
  dispatched. Retain each attempt and actual image evidence. Validate Send and
  Retry, including model changes, before persistence; preserve legacy records.
- Acceptance: equivalent semantic context/skills across Codex and local requests;
  no double composition; no silent truncation; overflow has actionable feedback;
  late legacy/retried work cannot apply to a new attempt.
- No-context turns attach no new authoring projection; retained scoped history
  is still labeled as historical data and its instruction allowance is counted.
  Store the final prepared content and hashes before I/O. The publication adapter
  reuses frozen guidance rather than appending a second copy. Use the same
  prepared content for authoritative preview, Send and Retry admission. Missing
  skills and model capability errors leave no accepted active turn.
- Validation command: verified Python 3 runs ignored
  `test-results/issue-179-repair/check_prepared_attempts.py`: real file preparation
  and a loopback fake HTTP proxy; inspect complete envelopes, message/system
  hashes, payload/image evidence, history, exact budget boundaries and network
  failure. These checks exercise Send/Retry, not only the estimate helper.

### WP4 - Make context lifecycle and errors visible

Status: complete; disposable browser walkthrough and controller checks pass.

- Files: `general_chat_ui.js`, `zet.js`, `narrative.js`, existing chat markup/CSS.
  Dependencies: WP2/WP3.
- Bind pending context to the current editor identity; reset/rebuild it on open
  and source switches. Show saved/draft/partial basis and exact supplied context;
  retain immutable submitted summaries. Use explicit refresh where applicable.
  Reject stale universe responses and keep draft questions after failed actions.
- Acceptance: Costume -> Character -> Costume updates the pending context; old
  turns retain their basis; no context is accurately explained; Waiting/error
  status reflects actual work; universe switches cannot mix messages or context.
- Source scope comes from the open document, not the character/costume used to
  launch the editor. For local budgets, expose an explicit selected-line range
  captured before focus moves into Ask; never truncate the document silently.
  Return submitted summaries through `detail()` and render them on their turns.
  Capture universe/epoch/request identity before every async action and discard
  stale results, including model catalog, preview, send and polling responses.
- Validation: ignored disposable Playwright check via the existing inspection
  fixture, using held replies and controlled autosave; both context modes, source
  switching, close/reopen, Clear and delayed responses. Inspect desktop/narrow
  layouts. Run `node --check` on each changed JS controller. No maintained scenario
  is added; reuse `npm.cmd run test:e2e -- workflow-template-edit.spec.mjs`.

### WP5 - Direct acceptance matrix and operator handoff

Status: complete; Test acceptance recorded with one live timing limitation.

- Files: affected docs, both issue plans, assistance roadmap and PR/issue handoff.
  Dependencies: WP1-WP4.
- Check every #179 criterion explicitly. Record code/service/browser evidence
  separately from model-quality evidence and Joe's observed successful questions.
- Reuse S1/S3/S4 and the template editor scenario, then the approved
  `npm.cmd run test:e2e` baseline and `git diff --check`. New maintained scenarios
  still require Joe's explicit approval; use ignored disposable checks by default.
- Execute the small Test walkthrough described above after authorized deployment:
  saved/draft source questions, Narrative overrides, source switch, sequential
  replies and universe isolation. Compare received facts with exact frozen
  inputs, not subjective wording alone. If a live reply settles before the
  universe switch, record the timing as unverified live and rely only on the
  disposable held-response check for the deterministic race.
- Finalize the plan and roadmap honestly; archive completed implementation plans
  only when the required behavior and direct checks actually pass. Any new Test
  deployment/start/stop retains the repository's explicit approval boundary.

## Acceptance matrix and evidence to retain

| #179 criterion | Direct check and pass condition | Evidence/owner |
| --- | --- | --- |
| Ask answers chosen Narrative and Character/Costume context and reports it | Source switch changes pending summary/payload; source facts and target overrides match the selected saved/draft mode. Both old turns and new pending scope remain inspectable. | WP2/WP4 browser snapshots and exact source/context hashes; real Test replies for both providers. |
| Both provider paths include intended skills/context through AI_Proxy | Capture the real prepared file envelope and fake HTTP body; compare equivalent effective system/context content and ensure skill appears once. Ordinary fresh chat has no consultation skill. | WP3 prepared-attempt evidence plus small real Test Codex/local sample. |
| Navigation, editing and universe changes cannot reinterpret/leak basis | Hold A's reply, navigate to B and edit A after Send; A's frozen basis stays unchanged and B receives no A messages. A stale preview cannot be sent for a different identity. | WP1/WP4 deterministic held-response check; bounded real Test attempt. |
| Budgets, general questions, Clear and Retry work | Exact final request fits/rejects at the boundary; overflow stages no job or accepted turn and preserves the draft. A failed turn retries its own prefix once under a new attempt. Clear fences late success/failure; more than two sequential replies continue dispatching. | WP1/WP3 service and fake HTTP checks; Test successive replies. |
| M2 works independently of later milestones | Exercise fixtures without study/continuity/wizard records. Do not require later APIs or widen board/container scope. | WP2 fixture setup and normal user flows. |
| Docs/roadmap state actual contracts and limits | Replace unsupported completion claims, update owners and M2 discovery log; clarify directly affected #181/#182/#186 if interface guidance changes. | WP5 document/diff review. |
| Validation is honest about uncovered behavior and creative quality | Maintain a pass/fail/unverified ledger per row, including provider/model, revision, Test instance and observed waiting/errors. Do not infer new Ask coverage from adjacent E2E passing. | WP5 acceptance record, logs and PR handoff. |

### Concrete Test examples

1. **Saved/draft source facts:** saved coat is red; editor draft says blue.
   Ask `What color is the coat in the supplied context, and is that saved or an
   editor snapshot?` Both modes must return their respective supplied fact.
2. **Change source:** open Costume, then Character, and ask `Which document did
   you receive, and what identifying fact does it contain?` Use distinct fixture
   facts and inspect actual request content as well as the reply.
3. **Narrative target:** shared lighting is warm afternoon; selected subscene
   overrides it with cold moonlight. Ask `Which lighting applies to this target,
   and where does that value come from?` Include only assigned participants.
4. **Universe switch:** A contains an arbitrary unique fixture marker absent from
   B. Submit A's question, move to B while pending, then reopen each chat. A's
   reply/context must appear only in A. Request inspection must show no A marker
   in B's conversation; a model failing to mention it is insufficient proof.

## Open questions

None require a product decision for this repair plan. Worker exhaustion remains
a diagnosis to confirm with WP1. Real provider capability/availability and live
timing are factual checks to record during execution, not assumptions of success.

## Proposed delivery sequence

1. Approve this repair brief; implement WP1-WP4 in the retained issue worktree.
2. Run direct disposable checks and the approved baseline; repair failures and
   commit a reproducible candidate. Complete the initial evidence ledger.
3. Request the existing Test deployment approval with that exact candidate SHA.
4. After deployment, Codex runs the authorized bounded Test walkthrough. If a
   defect is found, repair/revalidate and obtain authorization for the new Test
   deployment before repeating affected acceptance.
5. Finish WP5, record final evidence, complete/archive the implementation plans
   and update the draft PR/board for review. Joe's On Test/Ready to ship decisions
   remain manual. Merge and Production retain separate approval boundaries.

## Planning validation and limitations

## Implementation validation and remaining acceptance

- `python3 -B test-results/issue-179-repair/check_dispatch.py` passed: saved,
  draft and no-context behavior; canonical source scope; stale digest; Narrative
  inheritance and override; staged Codex dispatch; three sequential replies;
  terminal failure and late-result fencing.
- `python3 -B test-results/issue-179-repair/check_prepared_attempts.py` passed:
  Retry prefix isolation, one frozen local instruction set, AI_Proxy body parity,
  success/failure settlement and local admission boundary.
- `python3 -m py_compile` passed for the six modified Python modules.
- `node --check` passed for `general_chat_ui.js`, `zet.js` and `narrative.js`.
- The private disposable Playwright check passed source switching, selected line
  context, Saved/Editor basis, exact preview and draft invalidation.
- `npm.cmd run test:e2e` passed the approved 20-scenario baseline. The targeted
  unified AI queue and template editor scenarios also passed.
- `python3 -B test-results/issue-179-repair/check_file_proxy_submission.py`
  passed actual `FileProxyClient` staging/publication with the registered
  `general_chat` role, matching frozen guidance and exactly one composed system.
- `git diff --check` passed. No maintained test scenario was added.

The first live Test question on `7eae1953` used `codex:gpt-6-luna` with Saved
Costume context in `Ask179 Acceptance A`. It failed with `Unknown LLM role: None`
before file-proxy publication. The failed transcript and prepared attempt are
retained under ignored `test-results/issue-179-live-acceptance/`; a matching
unpublished `.CHAT_...staging` directory remains in the Test queue as diagnostic
evidence. The question was not retried or replayed. This is a confirmed defect
in the real dispatch handoff, now repaired locally. No provider answer was
received for that attempt.

Test live execution update, 2026-12-09: the supported Test deployment reported
healthy revision `a5e0836167c55ed9e119e3fda7550d38e538c2ce` after its isolated
20-scenario suite passed. In `Ask179 Acceptance A`, Codex answered the Saved
Costume question with blue and cited `Costume_Ask179_Blue_Coat_A.md`. An
unsaved editor change to violet was visible only to an Editor snapshot query,
which answered violet. After changing the editor source to `Character.md` and
reopening Ask, Saved values were scoped to the Character template and the answer
identified Rowan's brass compass and inner pocket. In `Ask179 Acceptance B`,
Ask loaded only `Ask179 Green Coat B` and Codex answered green. The Test AI Queue
showed all four live Codex jobs as Complete in the expected universes.

The optional local check selected `general:latest`. Sending the whole Costume
template was rejected by the documented 8,192-token local budget before a
provider request; no job was published. A separate short question with source
line 34 selected was accepted. Its active attempt is `RUNNING` through the
configured AI_Proxy HTTP path, while the read-only AI_Proxy status reports the
shared runtime busy with a ComfyUI job and two queued requests. There is no
answer or provider failure yet. The request was not duplicated or cancelled.

Codex dispatch and scoped-context behavior have live Test evidence; local-model
acceptance remains pending the shared AI_Proxy runtime becoming available. Keep
this plan active until that request settles or a concrete provider failure is
recorded. Any code change after this deployed SHA requires a new exact Test
deployment authorization. Work remains single-agent under project instructions.
