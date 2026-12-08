# General question chat

Status: implemented; validation passed; ready for review.
Related issue: [Zet #175](https://github.com/Joebok/Zet/issues/175).
Investigated: 2026-12-08, against `origin/main` at
`8f4a894159e305efc5e8fe3e69e942bb8f5894a3`.
Branch: `codex/issue-175-general-question-chat`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-175/Zet`.

## Goal and confirmed conversation choice

Provide a quick question dialog available throughout Zet, with optional image
input, an inline model selector, and one saved conversation per universe. Keep
requests working when the dialog closes and show saved answers when it reopens,
including from another machine using the same universe library.

Joe selected **one conversation with follow-ups until Clear chat** on 2026-12-08,
with a visible context limit and early indicators that the conversation is getting
too long. This is a quick-question utility, intentionally limited to short
conversations. Keep one outstanding turn per universe. This revision records the
selection and guardrails; implementation has not started.
There is no archive, conversation list, streaming UI, automatic
template editing, image generation, agent tool access, or implicit page context.
Only the user's messages and attached images become question context.

### Difficulty and follow-up trade-off

Engineering estimates on a 1-5 scale, where 1 is a small local change and 5 is a
large change with substantial infrastructure uncertainty:

| Option | Overall difficulty | Principal issues |
| --- | --- | --- |
| Independent prompt and answer, retaining only the latest exchange | 3/5, moderate | Still needs durable universe storage, image capture, both provider transports, background execution, restart handling, and Clear fencing. Replacing a pending exchange must fence its eventual answer. |
| One conversation with follow-ups until Clear chat | 4/5, moderately difficult | Adds ordered message context, earlier-image retention, model changes during a conversation, bounded context, and stale-turn rejection. Async transport and machine ownership are the same as above. |
| Additional complexity of follow-ups once the common infrastructure exists | 2/5, modest | Estimated 25-40% more work than independent Q&A, not a measured delivery forecast. Most complexity is already required by the asynchronous and cross-machine requirements. |

Follow-ups fit questions such as "make that description shorter" and "what is
that hairstyle called?" without reattaching the image. No provider-side session
is needed: resend the saved context for each turn. Switching providers therefore
does not require migrating a provider conversation ID. The main additional
operational issue is longer prompts and repeated vision processing for local
models; an explicit context limit prevents unbounded accumulation.

The independent Q&A comparison above records the requested planning assessment.
Follow-up conversation is selected; do not implement an independent-Q&A mode or
a mode toggle.

## Verified current behavior and reusable owners

- [Dashboard shell](../../zet/web/templates/index.html) places workspace buttons
  and `#recent-renders-button` in the header. Recent Renders can be hidden when
  empty. [zet.js](../../zet/web/static/zet.js) owns universe changes and shell
  lifetime. There is no general question dialog.
- [ZetImageInput](../../zet/web/static/image_input.js) already offers file input,
  clipboard paste and the Inventory picker. [ZetInventory](../../zet/web/static/inventory_client.js)
  captures universe context and converts Inventory images into files. Reuse these
  controls rather than adding another attachment picker.
- [ZetModelPicker](../../zet/web/static/ai_model_picker.js) and
  [AIModelCatalogService](../../zet/services/ai_model_catalog_service.py) own
  capability-aware Codex/Ollama selection and submission validation. Saved missing
  models remain visible. Model discovery belongs to AI_Proxy.
- [CharacterWizardService](../../zet/services/character_wizard_service.py) has
  universe-owned interview history and resumable turns, but its schema, template
  review, publication and session lifecycle are domain-specific. Reuse shared
  primitives; do not turn that service into a generic chat engine.
- [AIJobService.submit_text](../../zet/services/ai_job_service.py) accepts text,
  images, stable IDs and owner metadata, publishes **file jobs**, and uses
  `answer.txt` for unstructured output. Even the current
  [OllamaModelService](../../zet/services/ollama_model_service.py) inference facade
  delegates to file jobs. It is not an interactive HTTP chat client.
- [AIJobCoordinator](../../zet/services/ai_job_coordinator.py) collects jobs without
  a page being open and resolves universe-bound apps. Its registered consumers
  own domain application. [AIWorkflowService](../../zet/services/ai_workflow_service.py)
  resumes registered file-backed continuations, but its four-thread continuation
  pool should not be occupied by long-lived HTTP chat waits.
- [PathService.state_path](../../zet/services/path_service.py) resolves universe
  `_state/` storage. AI job records and workflow recovery also have machine-local
  stores. Those local stores cannot be the authoritative chat transcript.
- [ConfigService](../../zet/services/config_service.py) has an `[AIProxy]`
  subscriber setting, but no current queued Ollama HTTP endpoint setting. Legacy
  worker URLs and raw Ollama port 11434 are not an appropriate fallback.
- Read-only inspection of the sibling AI_Proxy checkout confirmed
  `file_proxy/http_proxy.py` forwards `POST /api/chat` and accepts ordinary
  message/image payloads. Its README and `Docs/COMPONENTS/HTTP_TRANSPORT.md` explain
  HTTP preference, non-preemption, and the default two-second continuation grace.
  Queued HTTP request bodies are memory-only. Ollama execution status/diagnostics
  do not provide a retained answer payload for later harvesting. ComfyUI result
  caching does not establish equivalent Ollama answer recovery.
- [Dev launch](../../zet/services/dev_environment_service.py) creates a private
  queue and proxy runtime. Its current launcher does not enable the proxy HTTP
  listener; dev validation of this feature must extend that private launch path.

Relevant documentation owners: [Architecture](../../Docs/ARCHITECTURE.md),
[Data model](../../Docs/DATA_MODEL.md), [AI jobs](../../Docs/COMPONENTS/AI_JOBS.md),
[Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md),
[UI style](../../Docs/UI_STYLE_GUIDE.md), [Invariants](../../Docs/INVARIANTS.md),
[Dev environment](../../Docs/DEV_ENVIRONMENT.md), and
[Testing](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).

## Desired behavior and acceptance

1. An accessible chat glyph sits immediately after Recent Renders in header DOM
   order and remains available when that button is hidden, in both workspaces.
   Without a valid selected universe it is disabled with a clear explanation.
2. Opening Chat overlays the current page without changing its route, form values
   or scroll position. Close/Escape returns focus to the opener. The dialog works
   at desktop and narrow widths and can open the existing model/image pickers.
3. Show the bound universe, saved messages, image previews, model, prompt field,
   Send, Clear chat and Close. Accept text plus at most one new image per turn
   through the usual upload/paste/Inventory control. Require nonblank text.
4. Seed a new universe chat with `codex:gpt-6-luna`. Persist an explicitly changed
   model immediately in universe chat settings, without visiting Config. Retain
   unavailable choices visibly and require a compatible choice before Send.
5. Selected conversation behavior: each successful answer enables a follow-up
   that includes prior successful turns and images. A model change applies to the
   next turn and does not reinterpret an in-flight turn. If prior context contains
   images, the selected model must still support vision.
6. Send saves frozen inputs before dispatch and returns promptly with an accepted
   turn identity. Disable further Send while that universe has an outstanding
   turn; the backend enforces this across tabs, regardless of UI state.
7. Closing the dialog, navigating, switching universe, or disconnecting the browser
   does not cancel accepted work. The owning Zet process saves the answer. Reopen
   loads the transcript; switch universe loads only that universe's chat. Another
   machine sees saved messages/settings/attachments after normal library sync.
8. Clear chat starts a new empty conversation and preserves the model preference.
   It can clear a pending conversation. Its generation fence prevents old answers
   from repopulating the dialog. It does not promise to interrupt provider work.
9. Failures remain visible with the submitted question. Retry is explicit and
   creates a new attempt for the same frozen turn. Failed/partial answers do not
   enter later conversation context. An ambiguous HTTP interruption is never
   automatically resubmitted. Collection retries do not re-execute file jobs.
10. Save answers as text and render through safe text DOM operations. No model
    output becomes executable HTML. There is no automatic access to templates,
    application secrets, or unrelated universe files.
11. Keep short-chat usage and limits visible beside the composer, including the
    draft question and attachment. Show approaching-limit and near-limit warnings
    before rejecting another turn. Enforce the same limits on the server, including
    after changing models or retrying. At the limit, preserve the conversation and
    point to Clear chat; do not offer automatic context expansion or summarization.

## Architecture and shared contracts

### Domain storage and concurrency

Add `GeneralChatService` with `GeneralChatRepository`, constructed once per bound
`ZetApp`. This is the sole owner of model preference, transcript, accepted-turn
reservation, image snapshots, retries, Clear, and answer application for both
transports. Use existing atomic writes, image validation and workflow locks.

Store versioned `settings.json`, an active conversation pointer/generation, and
conversation/attempt records beneath `PathService.state_path("GeneralChat")`.
Store attachments and frozen request/result payloads within that tree using
relative paths, explicit universe ownership, turn IDs, attempt IDs and input
hashes. No absolute machine paths in portable records. Original Inventory bytes,
metadata, selections and locks are never edited; a selected image becomes a
private chat snapshot and does not need an Inventory publication or usage link.

Mutations carry the expected conversation generation/revision plus a client
operation ID. Under the repository lock, reserve one turn or reject stale/busy
requests; repeated operation IDs return the same accepted turn. Application
requires universe, conversation generation, turn and current attempt agreement.
Apply the durable answer before finishing the shared file-job receipt. A repeat
collection after a crash must be harmless.

Clear first commits a new generation and empties the public transcript. Remove
only chat-owned obsolete payloads once active readers/requests settle. Keep the
minimal supersession evidence needed to reject late results; do not introduce a
browsable history archive or delete arbitrary shared queue/library files.

Cross-machine portability means sequential use through the existing shared/synced
universe storage. Existing OS locks and revision checks serialize local processes
and tabs; they are **not distributed locks across independently synced copies**.
Record the dispatching host/producer and never let another machine automatically
take over or replay its pending HTTP request. Simultaneous offline edits and
conflict merging are outside this feature. Surface an observed conflict or
unavailable origin host instead of claiming safe failover.

### Provider transport and background lifetime

- **Codex:** use `AIJobService.submit_text` with no response schema, frozen ordered
  images, a stable attempt/job ID and a `zet-general-chat` consumer. A new
  coordinator handler calls the same domain `apply_result` for plain-text results
  and terminal failures. Existing transport validation, receipts and producer
  ownership stay authoritative. Do not add a second file queue or continuation
  engine. Format the saved transcript with explicit roles and image bindings in
  the prompt; the native worker need not implement a persistent provider session.
- **Ollama:** introduce a small reusable `AIProxyHttpService` transport adapter
  under `zet/services`. POST role-preserving `messages` to the configured queued
  `/api/chat`, with images on their original user messages and `stream:false`.
  Read the complete answer, reject malformed/error/incomplete output, and return
  model/runtime/request-ID evidence. Do not route through raw Ollama or silently
  fall back to file jobs. This adapter owns HTTP I/O, not conversation policy.
- Use one dedicated bounded executor per hosting process, owned by the coordinator
  chat runtime, outside the sweep and continuation pool. Allow at most two active
  HTTP waits per hosting process; additional accepted intents remain saved and waiting.
  Coordinator passes discover pending intents for their bound universes and
  schedule eligible local work without waiting for network responses. The same
  per-app service cache is used by routes, collection and settings reload.
- An HTTP worker records dispatch intent before network I/O, keeps the connection
  independently of browser lifetime, and atomically saves a complete result
  before applying it. Use separate finite connect and long response timeouts;
  the response deadline must cover the proxy's documented queue and inference
  windows rather than a normal short page-request timeout. Display "Waiting for
  AI" when HTTP cannot establish exact queued/running state.
- Restart can apply an already saved complete answer and dispatch an intent
  proven never started. An attempt with dispatch intent but no complete answer
  becomes interrupted/unknown on its owning host; do not replay it automatically.
  A process crash after receipt but before durable save can lose an HTTP answer.
  Reopen-after-dialog-close is supported; crash-proof recovery of unsaved Ollama
  HTTP answers would require an additional AI_Proxy contract and is not promised.
- Clear fences publication and may leave an active HTTP call draining until it
  settles, preserving proxy scheduling ownership. Runtime shutdown has bounded
  cleanup and records unresolved requests for explicit recovery. No thread or
  executor is created per browser request, tab, or universe switch.

### Endpoint configuration and dev isolation

Add optional machine configuration `[AIProxy].HttpBaseURL`, default empty. A
configured value must be an HTTP(S) origin for the AI_Proxy listener; reject
credentials, query/fragment and endpoint paths. Probe `/_proxy/status` through
that origin before allowing Ollama submission. Do not infer port 11434 or modify
the shared AI_Proxy registry, service configuration or scheduler.

When unset/unreachable, keep Codex usable and explain why Ollama Send is blocked;
keep a previously selected Ollama model visible. Deployment documentation must
identify the operator-owned endpoint configuration step. No configuration or
deployment change is performed during planning.

Extend Zet's dev session generator/launcher to allocate a private loopback proxy
HTTP port, record it in the private manifest/config, enable the installed proxy's
existing CLI listener, and verify listener identity/readiness. Private dev
configuration must never inherit the production listener. Copied chat execution
records must be made inert by `dev_environment_preparation.py`, following the
existing copied-work policy; do not let staging replay source chats.

### Context and limits

Retain all successful turns in the active conversation until Clear. For each new
turn, send those turns in order plus the new question, with each saved image bound
to its original turn. Use a small neutral question-answering system instruction,
not pipeline prompt-writing or template-revision instructions.

Use conservative fixed limits rather than facilitating a long conversation:

- At most **six completed exchanges**, **8,000 conversation text characters**
  including the draft question, and **two attached images** in the active chat.
  Keep the 8 MiB upload limit per image. Prepare model-facing copies at a maximum
  1,024-pixel longest edge, preserving aspect ratio, using existing image
  preparation primitives where available. Retain the original chat snapshot and
  freeze the derived copy once per attachment; do not repeatedly resample it.
- For Ollama, explicitly send `num_ctx=8192` and `num_predict=1024`. Do not request
  a larger window because the conversation is approaching its limit. The current
  shared model catalog exposes capabilities, not a verified per-model context
  capacity, so do not label this application limit as the selected model's maximum.
- Before local dispatch, calculate a conservative admission estimate: one token
  per UTF-8 byte of the complete system/message text, plus 2,048 tokens per
  model-facing image, plus the 1,024-token answer allowance and a 512-token safety
  allowance. Reject a request whose estimate exceeds 8,192. This deliberately
  favors short chats and may reject text earlier than the character cap. The byte
  and image allowances are admission heuristics, not an exact tokenizer or a
  guarantee of every vision model's actual token use. Do not add a tokenizer
  dependency, model probing calls, or proxy catalog changes for this feature.
- Apply the exchange/character/image caps to both providers. The additional
  estimated local-window check applies to Ollama. Model changes recompute
  eligibility against the full retained context before another Send or retry.
  Freeze the actual budget/options with the attempt and bound response reads;
  detect local length stops and report truncation without silently continuing.

Keep a compact usage strip beside the composer throughout the open dialog. Show
completed exchanges against six, text characters against 8,000, image count
against two, and, for Ollama, estimated context against the 8,192-token request
budget. Label token usage **estimated** and state that it includes image and reply
allowances. For example: `4/6 replies - 3,100/8,000 characters - 1/2 images`, with
an estimated local-context meter when a local model is selected. These are
short-chat limits, not a promise about provider capacity.

Recalculate the preview as the draft or attachment changes, after responses,
model changes and reopen. At 75% of either text/context budget, or after the fifth
completed exchange, show an amber textual warning: "This chat is getting long.
Finish up or clear chat to start fresh." At 90% use stronger near-limit wording.
At six completed exchanges or when the proposed request exceeds a budget, disable
Send and explain the specific limit. An image count of two only prevents adding
another image; it does not by itself prohibit text follow-ups that otherwise fit.
Do not rely on color alone. Keep Clear chat reachable alongside the explanation.

Public detail/progress includes the server's authoritative limits, usage,
estimate basis and admission reason. Browser draft previews mirror that policy;
the server always recalculates before reserving or dispatching a turn. Save and
display an answer even if it pushes the saved transcript over a text threshold,
then prevent another turn; never discard a completed answer to fit a budget.
For a draft-only excess allow shortening the draft/removing its attachment; for
retained-context excess require Clear chat. Never silently omit earlier
messages/images, truncate the transcript, summarize, roll context forward or
increase the window. Preserve provider context-limit errors and require explicit
correction/retry. A smaller-context model may still reject an admitted request;
report that honestly rather than retrying with a larger context.

### HTTP and browser boundary

Add a focused `/api/general-chat` router: detail, compact progress, save model,
send, retry, clear, and owned attachment reads. Public detail excludes raw disk
paths and frozen provider packets. Mutation responses identify the accepted
operation and current revision; stale mutations return a conflict.

Require explicit universe context on the entire route family through
`inventory_context.py`, before resolving the app. Use captured universe context
for uploads, picker reads, mutations and progress. Keep browser logic in
`general_chat.js` and scoped styles; only small shell lifecycle hooks belong in
`zet.js`. Add a shared chat glyph to `image_card_ui.js` if an equivalent key is
absent. Reuse existing modal/focus/feedback conventions.

Poll compact progress only while the dialog is visible and its universe has
active work. On settlement fetch detail once, then stop. Refresh on open, tab
return and relevant actions. Close stops browser polling, not backend execution.
Universe changes invalidate pending browser callbacks and close/reset the view;
opening again binds the new universe. Backend workers never consult the browser's
current selection. Unsent drafts may remain in memory per universe, with no
browser-storage dependency or draft autosave requirement.

## Luna sized implementation work packets

All packets remain pending. Execute serially with one agent after approval.

### WP1 - Universe chat records and domain transitions

- Dependencies: confirmed follow-up conversation and short-chat policy above.
- Files/interfaces: new `zet/repositories/general_chat_repository.py`,
  `zet/services/general_chat_service.py`; `zet/app.py` service construction.
- Work: implement the portable versioned records, model persistence, frozen image
  capture, idempotent Send/reservation, authoritative context-budget projection,
  normalized model-facing image copies, limits, retry and Clear generations. Define
  one `apply_result` contract for both transports before either adapter is added.
- Acceptance: two universes remain isolated; repeated Send cannot create a second
  turn; stale operations fail; Clear retains the model and rejects old attempts;
  over-budget sends/retries are rejected before provider work.
- Validation: disposable Python 3 fixture under ignored
  `test-results/issue-175/`, using temporary library roots and prepared image
  bytes; check save/reload, copied-library reads and unchanged source image hashes.

### WP2 - Queued HTTP adapter and isolated configuration

- Dependencies: WP1 record and attempt contract.
- Files/interfaces: new `zet/services/ai_proxy_http_service.py`;
  `config_service.py`, `dev_environment_service.py`,
  `dev_environment_preparation.py`, and dev/config documentation.
- Work: add explicit endpoint loading/validation, proxy identity check, bounded
  request/response handling, fixed local context/output options and evidence;
  enable private dev HTTP launch and
  prevent copied chat intents from dispatching.
- Acceptance: text/image message bodies reach a fake queued proxy unchanged;
  malformed/error/truncated responses fail visibly; unset/raw/wrong endpoints do
  not dispatch; private dev launch never selects the production listener.
- Validation: disposable local HTTP server and config/session fixture checks;
  no real provider or shared AI_Proxy configuration changes.

### WP3 - Page-independent dispatch, collection and recovery

- Dependencies: WP1 and WP2.
- Files/interfaces: `general_chat_service.py`, `ai_job_coordinator.py`,
  `zet/app.py` and hosting lifespan/reload hooks in `zet/web/app.py`.
- Work: connect the bounded HTTP executor and coordinator discovery, register the
  Codex consumer using existing plain-text file jobs, apply saved answers through
  the domain fence, and handle failures, restart/shutdown and superseded results.
- Acceptance: accepted work completes without an open dialog or selected universe;
  duplicate collection applies once; Clear/retry rejects late answers; simulated
  HTTP crash does not auto-resubmit; saved answers apply after restart.
- Validation: disposable prepared file responses and fake HTTP provider with a
  controllable delay, plus the existing S4 "unified AI queue" scenario.

### WP4 - Explicit-universe API

- Dependencies: WP3.
- Files/interfaces: new `zet/web/general_chat_router.py`;
  `zet/web/app.py`, `zet/web/inventory_context.py`.
- Work: expose the domain actions/detail/compact progress and safe attachment
  reads; retain operation IDs and revision conflicts in the HTTP contract.
- Acceptance: send returns before the delayed provider settles; missing/conflicting
  universe context fails before storage access; foreign attachments are rejected;
  polling remains read-only and compact; limits, usage, estimate basis and
  rejection reasons are available without full provider payloads.
- Validation: disposable API calls against the isolated fixture, including two
  clients, a delayed response, malformed input and universe changes.

### WP5 - Header chat dialog and existing pickers

- Dependencies: WP4.
- Files/interfaces: `zet/web/templates/index.html`, new
  `zet/web/static/general_chat.js`, scoped chat CSS, small `zet.js` lifecycle hooks,
  and the existing glyph registry `image_card_ui.js` if needed.
- Work: implement the global glyph/dialog, text transcript, shared model/image
  controls, always-visible usage strip, 75%/90% warnings and specific hard-stop
  feedback, Clear and explicit retry; bind visibility,
  focus restoration, universe changes and compact polling.
- Acceptance: text question and image follow-up both work; selected model survives
  reopen/reload/Clear; navigation and underlying unsaved form survive dialog use;
  late callbacks cannot paint another universe; idle/closed dialogs stop polling;
  draft/model/image changes immediately refresh visible usage and Send eligibility.
- Validation: disposable Chromium journey using prepared answers at desktop and
  narrow widths; inspect screenshots, console errors, focus and network requests.
  Exercise upload, clipboard pathway and Inventory pathway without live AI.

### WP6 - Integration validation and knowledge handoff

- Dependencies: WP1-WP5.
- Files/interfaces: affected sections of `Docs/ARCHITECTURE.md`,
  `Docs/DATA_MODEL.md`, `Docs/COMPONENTS/AI_JOBS.md`,
  `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/CODE_MAP.md`,
  `Docs/DEV_ENVIRONMENT.md`, `Docs/DEVELOPMENT.md`, `Docs/Testing.md`;
  a short ADR for universe-owned chat and the HTTP recovery boundary; this plan.
- Work: record the implemented ownership, configuration, limits and observed
  results. Run approved regression checks; resolve scoped failures; review the
  diff and archive the plan only when implementation acceptance is met.
- Acceptance: documented behavior agrees with code and observed evidence; no new
  maintained tests/dependencies, live/test data changes, merge or deployment.
- Validation: commands and acceptance matrix below. Commit/push implementation
  and deliver a draft PR only under subsequent implementation authorization.

## Validation plan and coverage gaps

Keep `ZET_WORKER_MODE=1`. Use the worktree's prepared, verified Python 3 environment
and isolated fixture. Tests run serially across worktrees. Commands for later
implementation, not results of this planning pass:

```powershell
npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"
npm.cmd run test:e2e -- workflow-character-wizard.spec.mjs
npm.cmd run test:e2e -- workflow-universe-species.spec.mjs
npm.cmd run test:e2e -- workflow-template-edit.spec.mjs
npm.cmd run test:e2e
git diff --check
```

S4 protects shared collection/universe ownership/model-picker behavior. The Wizard
protects existing resumable interviews. Universe/species protects surrounding
universe revision behavior, and Template Editor protects the underlying template
task used while opening chat. None proves the new chat contract. Use disposable
service/API/browser checks for the acceptance above, especially close/reopen,
cross-universe callbacks, clear-during-wait, duplicate Send, image-context replay,
model changes, crash recovery and copying saved data to a second fixture root.
Exercise representative normal/warning/near-limit/blocked states, a multibyte
question, image allowance, fixed Ollama options, and a response that crosses the
saved-text limit. Verify API rejection without a provider request and visible
guidance to Clear chat. These remain disposable checks, not new maintained tests.
Do not add permanent scenarios without separate approval.

After implementation, a small real text/image smoke check may use the authorized
private dev environment and installed AI_Proxy. Record it separately from fake
transport evidence; if unavailable, report it as unverified. Physical multi-host
sync and clipboard permissions require explicit observed evidence before claiming
them verified. Do not run the separately gated live Narrative check or deploy to
Test/Production without Joe's request.

## Risks, boundaries and alternatives

- HTTP preference improves interactive admission but cannot interrupt active image
  rendering. Show pending state without promising immediate service or changing
  proxy scheduling. Continuation grace is too short to guarantee priority for a
  human's next follow-up, and must not be treated as a held conversation slot.
- A closed dialog is independent of the server worker; a stopped server is not.
  Fully recoverable unsaved HTTP answers would require AI_Proxy development and
  separate approval. Existing file jobs offer stronger recovery for Codex.
- The endpoint must be reachable from the hosting Zet process on each machine.
  Actual listener address, firewall and existing proxy settings were not queried
  or changed in planning. Use documented configuration, not a guessed URL.
- Sync stores saved results across machines, but machine-local job state cannot
  support automatic HTTP takeover. Avoid building a distributed coordinator for
  this personal utility. Escalate if concurrent independent-host writing becomes
  an actual requirement.
- Conservative text/image admission can require Clear earlier for image-heavy or
  multibyte chats. That trade-off is intentional for quick questions. The estimate
  is not a tokenizer or GPU-memory prediction; fixed `num_ctx` bounds the requested
  local window, but cannot guarantee that any selected model fits available VRAM.

## Progress and observed planning validation

Implementation completed 2026-12-08 on the approved issue branch. Added
universe-owned chat state/API, Codex collection, queued Ollama HTTP, private Dev
HTTP listener configuration, the global dialog and visible short-chat guardrails.
No permanent scenario or dependency was added; no live AI call was made.

- Applied `in-progress` to #175 before investigation. No issue comments existed
  when inspected. Existing worker ownership was for #156, not #175; it was not
  modified or recovered.
- Fetched `origin/main`, created the isolated feature worktree and attached it to
  this chat. Verified its root and branch before writing this plan.
- Inspected current code, relevant documentation, existing scenario assertions and
  AI_Proxy HTTP source read-only. No provider calls, application startup,
  deployment, implementation or permanent test changes were performed.
- Documentation says to verify board fields in one older plan-convention section;
  the authoritative workflow and AGENTS explicitly prohibit routine read-backs.
  Follow successful CLI results and the board Action without polling/read-back.
- `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"` passed (1 test,
  13.4s).
- `npm.cmd run test:e2e` passed all 20 approved scenarios (2.4 minutes).
- Python 3 compileall passed for modified services/routes; Node syntax checks
  passed for the chat UI; `git diff --check` passed.
- New general-chat API and live provider behavior were not directly exercised by
  an approved permanent scenario. The full suite validates startup and shared
  surrounding workflows only. Private dev listener/provider smoke remains to run
  under a selected authorized dev session.
- 2026-12-08: Joe selected follow-ups until Clear chat and required visible limits,
  approaching-limit indicators and protection against overloading local models.
  Reduced the initial short-chat caps, added fixed Ollama context/output settings,
  conservative preflight admission and explicit UI warning/stop behavior. These
  accepted bounds were implemented as written. No long conversation management
  or extra maintained tests were added.

## Final results

All six implementation packets are complete. The feature is ready for review;
the live text/image provider smoke check remains unverified. No merge or deployment
was performed.
