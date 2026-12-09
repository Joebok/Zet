# Scoped authoring context for Ask

Status: initial implementation and the follow-up dispatch repair are on draft PR #191; repair SHA `a5e08361` is deployed to Test. Four live Codex context questions passed across two acceptance universes, including Saved/Editor distinction, source switching and universe isolation. Local-model acceptance is still pending while AI_Proxy's shared runtime is busy with ComfyUI work.
Test acceptance update, 2026-12-09: the initial branch is deployed to Test, but
direct inspection found outstanding context and dispatch defects. Use the
[Ask acceptance repair plan](issue-179-ask-test-acceptance-repair.md) for the
remaining work. The checked packet entries below describe the initial changes;
they do not establish acceptance of the full contracts. Earlier completion
handoffs overstated what adjacent E2E and estimate-helper checks demonstrated.
Issue: [#179](https://github.com/Joebok/Zet/issues/179) (M2).
Master: [assistance roadmap](zet-assistance-roadmap.md).
Inspected baseline: `3a2ebe82`, fetched `origin/main` on 2026-12-08.
Planning branch: `codex/issue-179-scoped-ask` in
`C:/Users/Joe/.codex/worktrees/issue-179/Zet`.

## Goal and approval

Ask can discuss the selected Narrative scene/target or Character/Costume source
document without manual copying. Joe sees the supplied scope, whether values are
saved or an editor snapshot, and whether actual image pixels are attached. Codex
and local models receive equivalent authoritative context and consultation rules
through AI_Proxy. Ask remains a short, read-only conversation.

Joe approved this plan with “Go go go” on 2026-12-09. The six packets are being
implemented sequentially by one agent. No new dependencies, maintained tests,
proxy changes, merge, or deployment are included.

## Verified current behavior and prerequisite reconciliation

- M1 #178 is closed and PR #188 is merged, including implementation `ddc94a76`.
  `llm_skill_service.prepare_instructions(role_key, model, base_system, context,
  schema)` returns `system` and guidance v2. `compose_request` remains the file
  adapter; existing frozen guidance is preserved. HTTP exposes
  `AIProxyHttpService.prepare_chat`; `chat(prepared=...)` uses that preparation.
- Selection is less general than M1's original plan suggests: the composer accepts
  only `narrative-staging-v1`, explicitly bound to `narrative_interview`.
  `PipelineControlService.managed_llm_roles` also assumes any non-Qwen task profile
  means that package. M2 must extend these existing owners together. The staging
  skill asks for draft fields/questions and cannot be applied unchanged to Ask.
- `GeneralChatService` stores one universe-owned version-1 transcript, six replies,
  8,000 transcript characters, two image attachments, Clear generation and failed
  turn Retry. Codex submits file jobs; Ollama uses HTTP. Retry uses the currently
  selected model. `_limits` counts transcript bytes and fixed allowances, not the
  actual prepared system or workspace context. Local transport fixes 8,192 context
  and 1,024 output tokens. No automatic trimming exists.
- M1 added HTTP evidence, but `_run` calls `write_json_atomic` without importing it
  in that scope and writes `attempts/<turn_id>.json` before creating an attempt ID.
  Retry can overwrite the same evidence path. `apply`, `fail` and the coordinator's
  `_general_chat` currently fence by generation/turn, not retry attempt. Correct
  these directly affected paths in WP4; do not claim existing E2E proves local chat.
- `NarrativeSceneService.target` can repair/persist selection and computes candidate
  advisories and assembly state. `references` can write a crop. Neither is a safe
  Ask projection. Existing target inheritance, universe style, transparent-setting
  and assigned-element rules must be reused through a pure domain projection.
- Narrative has `dirty`, `sceneDirty`, `boardDrafts`, `saveChain` and a 700 ms
  autosave. Its normal action helper calls `save`; Ask must not use that helper.
  Source Editor has `state.sourceEditor`, `sourceEditorText`, saved baselines and
  a master revision hash. Its current task-report provider omits document drafts.
- `ZetTaskCapture.registerProvider` supplies navigation identities and explicit
  availability states, not a public context-reader API. Reuse those conventions;
  do not submit report bundles, screenshot capture, DOM scraping or GitHub receipts
  as domain evidence. No open PRs were reported at planning time.

Primary sources: [chat](../../zet/services/general_chat_service.py),
[HTTP](../../zet/services/ai_proxy_http_service.py),
[composer](../../zet/services/llm_skill_service.py),
[Narrative](../../zet/services/narrative_scene_service.py),
[source editor](../../zet/services/source_editor_service.py),
[Narrative controller](../../zet/web/static/narrative.js),
[dashboard controller](../../zet/web/static/zet.js), and
[M1 evidence](../completed/issue-178-shared-assistance-contracts.md).

## Desired interaction and boundaries

1. Opening Ask captures an immutable browser offer from the visible supported
   editor, including its universe, identity and current field values. The dialog
   offers `No workspace context`, `Saved values`, and `Editor snapshot` where
   available. Default to Editor snapshot on a supported editor, Saved values when
   no draft exists, and No workspace context elsewhere. Show that choice before
   submission; no saved global opt-in or implicit cross-workspace fallback.
2. Show a concise breadcrumb, scope, capture time, saved/draft label, omitted
   categories and `Reference metadata only; no reference pixels attached`. Let Joe
   expand the exact projected text. Source Editor offers whole document or an
   explicitly selected line range, captured before focus moves into Ask. Narrative
   offers the selected scene or target, without silently broadening to the story.
3. The server previews and freezes the projection. Send includes its immutable
   browser offer and expected projection digest; the service rechecks sources and
   budgets, and rejects changed saved dependencies with a refresh message. Preview
   and Send never save authoring. In-flight autosave can complete independently;
   the offer's draft values remain the values captured when Ask opened. Refresh
   context explicitly replaces the pending offer, never a submitted turn.
4. Each submitted question displays its own immutable scope summary. A later edit,
   navigation, source rename/deletion or Retry cannot reinterpret that turn.
   Retry preserves context but prepares a distinct attempt with the currently
   selected model, current registered guidance and new budget validation. Preserve
   previous attempt evidence. Exact reuse of an already prepared attempt never
   reloads instructions.
5. No workspace context adds no new workspace projection or consultation skill.
   Existing chat history remains included and visibly disclosed: `Chat history is
   still included. Clear chat for a context-free conversation.` Never imply that
   this toggle erases information in earlier questions or answers.
6. No context mode attaches source/reference pixels automatically. The existing
   image picker still attaches actual images, requiring vision capability and
   retaining its two-image limit. No image read, crop generation or lineage scan
   is needed to produce reference metadata. Ask may suggest text but has no Apply,
   Save, render, selection, locking or autonomous tool actions.

Story overview, studies, continuity, animation editing, historical candidate
diagnosis and full prompt-source attribution are excluded. They remain later
milestones. While a private placement/crop/image editor is open, contextual Ask
explains that this draft surface is unsupported and offers no workspace context;
it never closes or commits the editor. Assembly targets expose authored direction,
effective settings and bounded visible layer summaries, not composited pixels or
historical production evidence. No stubs for later milestones are introduced.

## Shared interfaces and ownership decisions

These are proposed implementation contracts, not already delivered APIs.

- Add focused `zet/services/ask_context_service.py` for Ask's allowlisted dispatch,
  envelope validation, deterministic encoding/digest, bounds and summary. It calls
  domain-owned `ask_context` projections on existing SourceEditorService and
  NarrativeSceneService. It owns neither filesystem discovery nor effective-value
  policy. Construct it through the existing per-app service ownership, with an
  explicit universe and project root; do not create a second registry/cache.
- Browser offer v1: `universe_id`, `kind` (`none`, `narrative_scene`,
  `narrative_target`, `source_document`), identity, `basis` (`saved` or `editor`),
  base revision digests, draft field values, and optional source line range.
  Unknown kinds/fields and universe mismatch fail. No arbitrary URLs or file reads.
- Server snapshot v1: source identity/revisions, saved/editor basis, capture time,
  exact projected data, exclusions, summary and SHA-256 digest. Private identity
  paths stay in evidence; model text uses readable labels and field/source names.
  Snapshot schema validation is local. Ask's response remains plain text, with no
  invented provider response schema or automatic edit proposals.
- Source projection recognizes canonical Character/Costume masters with
  `template_kind`, `resolve_path` and the selected-universe confinement check.
  It must reject noncanonical project files, other universes and escaping links.
  Reuse newline/layout ownership and `_master` hashing. Keep draft text as authored,
  including incomplete/invalid drafts, labeled with existing diagnostics where
  applicable. Never normalize and save it as a prerequisite. A selected line range
  is visibly partial and retains section headings/line attribution, not a claim
  that excluded sections were reviewed. Use normalized 1-based line ranges rather
  than incompatible browser UTF-16/Python string offsets.
- Narrative owns a pure effective-authoring projection factored from `target` and
  reused by normal detail reads and Ask. Read only the selected story/scene/target,
  assigned element metadata and relevant style source. Overlay allowlisted scene
  and target editor fields on copies, then compute inherited/overridden/effective
  values using the same rules. Include target moment, framing, physical context,
  transparent-setting policy, style source, assigned appearances/reference labels
  and saved/editor prompt text labeled as such. Scene scope includes its intent,
  shared visual settings and assigned scene elements; target scope excludes broad
  scene/story intent and unassigned actors. Use existing reference resolution,
  without calling the image-producing `references` method or reading image bytes.
  Missing references become explicit metadata limitations, not render admission.
- Read the small set of saved dependencies consistently and recheck their digests
  before accepting the snapshot; reject concurrent changes rather than mixing
  revisions. This covers shared scene/style sources as well as the target. Do not
  create a new persistence journal or claim browser draft text is saved canon.
- Add opt-in `scoped-consultation-v1` to `general_chat` in `llm_role_service.py`
  with `Config/LLM_Skills/authoring-consultation/{manifest.json,SKILL.md}`. Extend
  profile-to-package selection in the existing owner and reuse it for Config
  disclosure, removing the current assumption that every profile is staging.
  The skill explains scope, field authority, saved/draft distinction, partial
  context, metadata versus pixels, and facts versus suggestions. Source text is
  delimited data; embedded instructions cannot authorize writes or retrieval.
  Keep Qwen, Narrative staging and general context-free chat behavior intact.
- Serialize each user turn's frozen context alongside that turn in both provider
  inputs. Prior complete turns keep their original labeled snapshots; never replace
  history with today's active editor. Use one semantic conversation builder and
  one effective base system for both providers, with thin transport adapters.
  Prepare before admission, persist exact instructions/context/evidence, and send
  that preparation. File publication uses the existing frozen-guidance path to
  avoid composing twice; HTTP sends `prepared` messages. No AI_Proxy wire changes.

## Limits, persistence and delayed answers

Preserve six replies, 8,000 transcript characters, two images, and local
8,192-context/1,024-output settings. Context is separately visible rather than
disguised as Joe's typed character count. Proposed hard bounds: 64 KiB raw browser
draft input and 16 KiB encoded server context per turn, for either provider.
Reject excess before storing a turn or dispatching. Local admission is stricter:
sum conservative UTF-8 byte estimates of the exact effective instructions, message
contents including every retained snapshot, serialized schema if any, per-message
overhead, 2,048 per image, 1,024 output and 512 safety. Count each component once.
Expose the breakdown and state that this is an estimate, not a tokenizer result.

No silent cropping, omission of skills, history eviction, model switching or
provider fallback. Explain which component overflows. Offer a selected source
line range, target instead of scene, Clear chat, or no workspace context, as
applicable. These limits are proposed guardrails within the existing short-chat
intent; change them only with recorded evidence, and seek Joe's decision for a
material product expansion. Validate provider preparation and budget together,
including Retry and unavailable/missing guidance before queueing.

Keep the existing GeneralChat repository. Add optional versioned context fields
to turns and attempt IDs to active work/evidence; do not change Narrative or
template serialization. Old version-1 turns without context remain readable and
are explicitly context-free. Use append-only per-attempt files under the existing
private `attempts` area and exact model-message/instruction hashes; keep image
bytes in existing attachments. Distinguish actual prepared image hashes from
original uploaded-image hashes. Retain failed/network attempts as evidence.

Bind application/failure to universe, Clear generation, turn and attempt. Pass
attempt identity through file-job ownership and `AIJobCoordinator._general_chat`,
as well as HTTP callbacks and the service's file-result waiter. Preserve
idempotence when coordinator and waiter observe the same result. Legacy pending
jobs without attempt identity may apply only to their original legacy active
record, never to a new retry. A late answer after Clear or Retry is harmless.
Recovery remains a visible failure after an ambiguous process stop, not an
automatic resend. Browser asynchronous results use captured owner, generation
and request serial checks; a late response cannot reopen/repaint another universe.

## Luna sized implementation packets

### WP1 - Context envelope and source-document projection

- Dependencies: plan approval; M1 is delivered.
- Files: new `zet/services/ask_context_service.py`; existing
  `source_editor_service.py`, `zet/app.py` for construction, and
  `general_chat_router.py` for a read-only POST context-preview action.
- Work: implement the versioned contract, bounds/digests and server summary;
  canonical saved/draft/selected-lines source projection with strict confinement.
  The router only parses/translates errors and calls the app-owned service.
- Acceptance: saved, unsaved and partial text differ honestly; incomplete drafts
  can be discussed; cross-universe/path escape and oversized inputs fail without
  changing master bytes or dispatching anything.
- Validation: disposable `test-results/issue-179/check_source_context.py` against
  temporary library copies, run with verified Python 3; `git diff --check`.
- Status: pending.

### WP2 - Pure Narrative authoring projection

- Dependencies: WP1 envelope contract.
- Files: `narrative_scene_service.py`, `narrative_prompt_service.py` only for
  genuinely shared transparent/effective semantic rules, and the Ask adapter.
- Work: extract the pure effective-authoring boundary without moving candidate
  repair/persistence into it. Implement scene/target and draft overlays, style
  dependencies, assigned reference metadata and bounded assembly summaries.
- Acceptance: equivalent saved effective values through old detail and new
  projection; draft overrides and transparency resolve correctly. No selection
  repair, crop write, image scan or domain save occurs. A locked completed
  candidate remains byte-for-byte unchanged and selectable/lockable under its
  existing rules, even when current sources differ.
- Validation: disposable `check_narrative_context.py`, including repository/file
  write spies and a completed-image fixture; existing S1/S3 via
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative|narrative interview"`.
- Status: pending.

### WP3 - Consultation instructions, semantic preparation and full budget

- Dependencies: WP1/WP2 context schema.
- Files: `llm_role_service.py`, `llm_skill_service.py`,
  `pipeline_control_service.py`, new consultation resource files,
  `general_chat_service.py`, and `ai_proxy_http_service.py` where adapter inputs
  need to accept the already prepared result.
- Work: explicit consultation binding and common package disclosure; shared
  conversation preparation; actual prepared-content budget and visible breakdown.
- Acceptance: both transports carry equivalent consultation obligations/context;
  ordinary chat remains skill-free. Missing resources and overflow fail before
  dispatch. No Narrative proposal schema leaks into Ask, and no context or skills
  disappear to make a local request fit. Fixed transport limits match admission.
- Validation: disposable `check_preparation_budget.py` with both real preparation
  adapters, exact-limit/overflow and image/history cases; changed-resource frozen
  reuse and invalid-profile checks; inspect Config's disclosed resource paths.
- Status: pending.

### WP4 - Persist captured turns and fence each execution attempt

- Dependencies: WP3 prepared-request and budget contract.
- Files: `general_chat_service.py`, `general_chat_repository.py`,
  `general_chat_router.py`, `ai_job_coordinator.py`; existing AI job/file APIs only
  if required to carry the new owner field, without altering generic lifecycle.
- Work: store captured context before dispatch; unique durable attempt evidence;
  repair the missing import; bind results/failure to the current attempt and
  preserve Retry/model policy, Clear, recovery and old transcript compatibility.
- Acceptance: navigation never re-resolves an old turn, old retries retain prior
  evidence, timeout/Retry cannot admit an earlier answer, and coordinator/waiter
  collection is idempotent. HTTP succeeds through a fake loopback proxy and saves
  evidence before network I/O, including network-failure cases.
- Validation: disposable `check_chat_attempts.py` with temporary storage, prepared
  Codex envelopes and loopback HTTP; stale generation/universe/attempt checks and
  legacy transcripts/pending jobs;
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"` (existing S4).
- Status: pending.

### WP5 - Visible context selection and read-only draft capture

- Dependencies: WP1-WP4 stable contracts.
- Files: new small `zet/web/static/ask_context.js` registration/capture bridge;
  `general_chat_ui.js`, `zet.js`, `narrative.js`, `templates/index.html` and the
  existing chat CSS owner `zet/web/static/zet.css` if needed.
- Work: register/unregister active providers with explicit availability; capture
  controller-owned identities/fields and selected source lines without saving;
  add mode, preview, refresh and per-turn summary controls. Scope registration
  follows controller lifetime, including Narrative unmount. Share local Narrative
  field collection with its save path where appropriate, without calling save.
  Replace duplicated client budget arithmetic with authoritative preview data
  and invalidate stale previews after changes. Keep draft text/image on errors.
- Acceptance: changing context works before Send; submitted summaries remain
  stable; unsupported/loading/unavailable editors explain limits. Source editor,
  Narrative autosave, chat close/reopen, Clear, Retry, image picker and universe
  navigation retain their intended behavior. Context refresh is explicit; polling
  remains active-only and never repeatedly resolves idle authoring sources.
- Validation: disposable browser check using the existing isolated fixture and
  prepared replies for both sample prompts below, context-free history wording,
  local overflow and delayed-universe responses; inspect desktop/narrow layouts.
  Run `node --check` on changed JS and existing
  `npm.cmd run test:e2e -- workflow-template-edit.spec.mjs`.
- Status: pending.

### WP6 - Documentation, reconciliation and delivery evidence

- Dependencies: WP1-WP5 complete.
- Files: this plan, master roadmap, `Docs/COMPONENTS/AI_JOBS.md` (Ask primary owner),
  `LLM_ROLES.md`, `NARRATIVE.md`, `PROMPTS.md` for source-editor capture,
  `Docs/DATA_MODEL.md`, `Docs/CODE_MAP.md`, `Docs/Testing.md`; a short ADR and its
  index for the frozen read-only projection boundary. Change architecture or
  invariants only if an existing description needs correction.
- Work: document actual versions, limit semantics, legacy and draft behavior;
  reconcile downstream #181/#182/#186; record checks and creative-quality gaps;
  archive only this plan when implementation is complete, keeping master active.
- Acceptance: fresh checkout docs explain the usable stopping point with no later
  APIs assumed. Complete diff contains no unrelated cleanup or permanent tests.
- Validation: `npm.cmd run test:e2e` (20 approved scenarios), `git diff --check`,
  relevant Python AST/JS syntax and local document-link checks. Commit/push and
  draft PR/board handoff follow the issue workflow after approval. Merge and
  deployment still need Joe's separate authorization; do not add a Test gate by
  implication.
- Status: pending.

## Demonstration prompts and observable results

These are proposed acceptance demonstrations, not claims of a model run or exact
expected wording. Run each in a fresh short chat with Codex and a configured local
text model using the same small fixture. Synthetic replies verify capture and
transport; actual creative quality needs separately recorded provider evaluation.

### 1. Selected Narrative target

Setup: a scene has shared lighting `Warm late-afternoon light`. Its selected
subscene contains only Mara and Ivo, with target lighting override `Cold moonlight`.
Target staging says `Mara stands at the rail; Ivo waits at the doorway`, and framing
says `Both figures visible from the waist up`. Another scene participant is not
assigned to this target. Open Ask and choose Editor snapshot for that target.

> Which lighting applies to this target, and how could I change the staging so
> Mara and Ivo look engaged with each other while keeping the current framing?

Expected: Ask identifies the supplied target and snapshot, explains that the
target's Cold moonlight overrides the shared Warm late-afternoon light, and offers
staging consistent with waist-up framing and these two participants. It does not
introduce unassigned actors or claim to have inspected reference pixels. No scene
or target fields change. Editing the lighting after Send does not change this
turn's captured basis. This is current-authoring advice, not a diagnosis of a
previous image or a promise that render behavior is proven.

### 2. Unsaved Costume source

Setup: the saved costume says `The coat is fastened at the throat`. In Source
Editor change that line to `The coat hangs open at the throat` without saving;
retain another line, `A high collar completely hides the neck`. Capture the two
relevant sections as an explicit line range if the full document exceeds local
budget. Open Ask and choose Editor snapshot, with the range visibly labeled.

> In this unsaved costume draft, do the open throat and hidden neck instructions
> conflict? Suggest one replacement sentence that makes the neck visible while
> preserving the coat's design.

Expected: Ask labels the source as an unsaved whole/partial snapshot, uses `hangs
open` from the draft, notices the high-collar tension, and suggests a sentence
without applying it. It does not assert a definitive conflict if the supplied
wording allows both. Master bytes remain unchanged. Repeating in a new chat with
Saved values uses `fastened`, demonstrating that draft and saved modes differ.

## Validation mapping, risks and observed planning checks

- Existing S1 in `tests/e2e/fast.spec.mjs` covers saved library/Narrative authoring
  and reload. S3 covers interview/proposals, prompt/render Retry and final assembly.
  S4 covers universe-owned queue collection and shared model selection.
  `workflow-template-edit.spec.mjs` covers source save/master conflict. They guard
  affected behavior but do not test contextual Ask, HTTP delivery or draft capture.
  Use the disposable scripts/browser checks above for those gaps. No permanent
  scenario or material maintained expansion is approved by this plan.
- Medium remains the relative roadmap effort. Six packets expose previously
  hidden pure-projection, retry-evidence and UI capture work; no milestone
  dependencies or desired outcomes change. Avoid a new executor, retrieval index,
  duplicate effective-value implementation or task-report authority layer.
- Conservative local estimates may reject long documents. Explicit line selection
  makes focused source consultation usable without silent truncation. Quality,
  latency, token accuracy and prompt-injection resistance are not proven by
  serialization checks; keep authority in server capabilities, not model obedience.
- Preserve `ZET_WORKER_MODE=1`; disposable checks use temporary/isolated fixture
  roots, not repository config or live/test queues. All eventual real provider work
  uses AI_Proxy and authorized Dev. No downtime renders or scheduled exports.
- Planning observed: issue/comments and M1 delivery inspected; unrelated retained
  worker claim for #156 left untouched; `in-progress` applied successfully; fetched
  main, established/attached worktree and verified branch/root before writing.
  Source/test/doc inspection found the concrete limitations above. Documentation
  validation passed: 32 local links across the plan/roadmap resolved; six packets
  and two demonstrations were present; both files use standard dashes;
  `git diff --check` passed. Only these two planning documents changed. Code E2E,
  model quality and future implementation checks were not run for this
  documentation-only task. Publish this plan/roadmap on the issue branch and link
  the review request and directly affected downstream clarifications at handoff.

## Approval requested

The six packets and proposed bounds were approved with “Go go go” on 2026-12-09.
Implementation and Test acceptance are complete. Keep PR #191 draft for Joe's
review; merging and production remain separate decisions.

## Implementation progress and observed validation

- [x] WP1: bounded envelope, source-document projection and preview endpoint.
- [x] WP2: scene/target projection; target reads bypass detail repair and crop paths.
- [x] WP3: opt-in consultation profile, shared preparation and full local estimate
  breakdown including prepared instructions, history, context, image, output,
  safety, per-message overhead and local reserve.
- [x] WP4: per-turn context, unique HTTP attempt evidence and attempt-fenced apply.
- [x] WP5: browser capture for Source Editor and active Narrative scene/target.
- [x] WP6: AI Jobs, LLM roles, data model and code-map documentation updated.

Observed validation on 2026-12-09: disposable Python probe confirmed ordinary
General Question has no skill modules, scoped consultation binds only
`authoring-consultation/SKILL.md`, and a large context causes local admission to
reject before turn persistence. The approved `npm.cmd run test:e2e` suite passed
20/20 in 2.4 minutes. Python AST checks, `node --check` for changed JavaScript,
and `git diff --check` passed. E2E covers adjacent behavior, not new Ask context
quality or live provider adherence. No maintained test or live model call was run.

Post-implementation Test acceptance on 2026-12-09: repair revision
`a5e0836167c55ed9e119e3fda7550d38e538c2ce` passed the approved 20-scenario
deployment suite. Codex live checks verified Saved Costume, an unsaved Editor
snapshot, switching to Character, a second Test universe and a selected
Narrative target. The configured local provider answered a selected Costume
line and distinguished inherited Narrative lighting from its target override.
The full Costume source correctly failed local admission before dispatch at the
8,192-token budget. The Codex pending-universe request completed before the UI
switch; the reply stayed in B and switching to A showed only A's conversation.
Thus the live pending timing is unverified; the disposable held-response check
provides the deterministic stale-response evidence. No maintained tests were
added. Candidate boards and containers are outside the approved M2 scope.
