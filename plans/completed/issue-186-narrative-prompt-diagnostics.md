# Evidence-based Narrative prompt explanations

Status: complete; draft PR #219 review handoff prepared.
Related issue: [#186](https://github.com/Joebok/Zet/issues/186), M9 of the [assistance roadmap](../active/zet-assistance-roadmap.md).
Prepared: 2026-12-11, America/Los_Angeles.
Inspected baseline: `d935d2edc2e1e8d04a73527309a27a4ba389bc8b` on fetched `origin/main`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-186/Zet`.
Branch: `codex/issue-186-prompt-diagnostics`.
Authority: investigation and planning only. Joe must approve this plan before implementation. Packets are for one agent and do not authorize delegation.

## Goal

Make Ask useful for questions such as "Why does this prompt say transparent background?", "Which reference was image 2?", and "Was this image made with the current style?" Supply a deterministic, inspectable evidence view before asking a model to explain it. Keep recorded construction facts, current authoring and hypotheses about image behavior distinct.

The usable stopping point is an on-demand Narrative diagnostic panel and a read-only Ask consultation using the same bounded evidence. No later milestone, model call or render is needed to inspect the evidence itself. Existing authoring, generation, selection, locking and publication continue to work independently.

Excluded: automatic corrections, Apply, prompt regeneration, render dispatch, library-wide retrieval, historical backfill, pixel inspection without an attachment, proven model causation, changes to Character diagnostics, and new permanent tests/dependencies. This is not a replacement for Narrative interviews or M8 revision review.

## Current behavior and prerequisite reconciliation

- M2 #179 is closed. `AskContextService.preview` reprojects saved/editor offers at Send and checks their digest. `GeneralChatService` freezes contexts, prepared messages, guidance and image snapshots per attempt, budgets the actual preparation, and fences completion/Retry/Clear. Local HTTP and Codex use AI_Proxy. Preserve these owners and limits.
- #205 is present on main: Ask preserves answer formatting and supports explicit bound-image choices with checksum checks. Current choices are Inventory assets attached to the current Narrative scene/target or study. Historical candidate and frozen-reference bytes are not offered by this contract.
- `NarrativeSceneService.ask_context` shares `_effective_ask_visuals` with target detail. It projects authored/overridden/effective text, but omits complete production records and fragment attribution. `prompt_input_basis` is a digest, not reversible evidence.
- `target()` repairs lock selection and derives state; `references()` can write a cropped file. Even `NarrativeRepository.read()` can recover a publication journal. `revision_read()` already supplies normalized non-recovering reads. Diagnostics must use that path and shared pure projection helpers, not the normal detail/progress/reference actions.
- `narrative_prompt_service.llm_request` prepares model inputs; `assemble_prompt` combines model-written scene/rendering prose with deterministic reference bindings, framing, subject-count/background rules and assembly placement. The structured model result is currently replaced by the assembled string in the job. This is the correct boundary for prospective attribution.
- `NarrativeGenerationService.start/_stage_renders` capture job detail, ordered frozen references, candidate prompts, `render_request`, render settings and assembly snapshots. `NarrativeProxyService` retains prepared text requests; AI jobs and lifecycle receipts own transport/harvest evidence. Domain records are evidence of preparation; a receipt is separate evidence of collection.
- Current `ImageRenderRequest` has no protocol version field. Preserve its interface. Add optional versioned diagnostic metadata to existing Narrative records rather than changing the shared renderer schema or inventing another request store.
- Successful upscales replace candidate image bytes, while `_cleanup_upscale` removes the job request and its input folder. `candidate.render_request` can still describe the original Draft. Failed upscales can also change `candidate.job_id` while keeping the old image. The current job ID alone is insufficient proof of which request produced visible bytes.
- Scene lettering and finish-composite masking are further presentation/finishing steps. An attached lettered image is not identical to raw model output. Local backdrop crop/reuse also needs an explicit operation label rather than a claim that a model generated it.
- M5 continuity and M8 revision services are merged. Historical diagnosis can use captured continuity in prompt-job detail when present. Current continuity and revision receipts do not reconstruct old production inputs. Pending/rejected proposals and authoring receipts are not production facts. M9 still depends only on M2.
- Pending [PR #218](https://github.com/Joebok/Zet/pull/218) archives M8 documentation and corrects roadmap delivery metadata. Its file list and diff were inspected. Do not copy its archive or overwrite its discovery entries. Reconcile those links from main at implementation/delivery.
- Character source maps already exist through `PromptTemplateService` and the static compiler. `PromptReviewService` is tied to historical asset/pipeline contracts; it is not a Narrative reader. Reuse native maps only for sources actually captured with a request. Do not compile today's Character template to explain an older Narrative reference image.

Relevant documentation: [Narrative](../../Docs/COMPONENTS/NARRATIVE.md), [prompts](../../Docs/COMPONENTS/PROMPTS.md), [AI jobs](../../Docs/COMPONENTS/AI_JOBS.md), [invariants](../../Docs/INVARIANTS.md), [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md), [testing](../../Docs/Testing.md), and [dev environment](../../Docs/DEV_ENVIRONMENT.md).

## Desired behavior and shared architecture

All names and version-1 fields below are proposed implementation contracts, not delivered APIs.

### One domain diagnostic owner

Add `NarrativeDiagnosticService`, constructed once per universe-bound `ZetApp`. It owns bounded projection, evidence identity and safe attachment resolution. It composes existing Narrative prompt/scene/assembly and production records; Ask and web routes delegate to it. Domain services retain authoring, provenance capture and eligibility policy. No generic provenance engine or autonomous retrieval is needed.

Use a strict diagnostic offer through existing `POST /api/general-chat/context`:

```json
{"kind":"narrative_diagnostic","universe_id":"...","story":"...","scene":"...","target":"...","basis":"candidate","candidate_id":"...","sections":["prompt","settings","bindings"]}
```

`basis` is `current`, `editor` or `candidate`. Current/editor accepts the existing allowlisted target and shared-scene draft shape; candidate forbids drafts. Reject extra fields, arbitrary file paths, unrelated IDs and unsupported sections. Check story-scene-target containment and candidate ownership/slot membership using non-recovering records. Missing optional evidence produces explicit limitations, not a failed image eligibility check. The diagnostic does not invoke publication recovery.

Return the established context/digest/summary/image_choices envelope. Its context contains diagnostic `version: 1`, scope/basis/record identities, selected sections, evidence rows with stable local IDs and origins, and explicit availability/limitations. Origins distinguish authored fields, inherited values, target overrides, captured model prose, compiler rules, captured render/assembly records, and unavailable evidence. Hashes identify exact prompt/evidence content; they do not establish model causation. Return only allowlisted facts, never entire job dictionaries, transport paths or whole histories.

Keep three visible concepts separate:

1. **Current inputs / editor snapshot:** show authored values, inheritance sources, effective settings, ordered prospective reference metadata and the current saved/edited prompt. Label that prompt's recorded source/basis separately; current settings do not prove they produced its wording.
2. **If prepared now:** a deterministic preview of bindings and constraints from the same assembly owner. Model-written scene/rendering prose is explicitly unavailable until a real prompt request completes. Do not splice old prose into a claimed new full prompt, read/create crop artifacts, take assembly snapshots, or dispatch an LLM. If a binding requires unavailable source dimensions, show that limitation instead of guessing placement.
3. **Captured candidate:** prefer the successful output attempt's retained request, then the candidate's recorded generation request with honest legacy limitations. Use captured authoring/continuity and assembly inputs only through recorded links. Show the exact saved prompt, ordered inputs/settings, relevant prepared guidance identifiers and available harvest evidence. Current values belong to a separately selected view; never silently substitute them.

Do not introduce source scans or new source-difference persistence in this reader. Display existing persistent `source_change_fyi` where recorded. Prompt freshness remains a new-request concern; historical evidence availability never changes selection/lock controls.

### Attribution at actual construction boundaries

Refactor `assemble_prompt` internally around a single deterministic composition result, keeping its string-returning public API and byte-for-byte prompt output. A companion result exposes `prompt`, SHA-256 and ordered spans using Python Unicode offsets `[start, end)`, fragment kind and source selectors into frozen input evidence. Headings/separators are compiler-owned. UI can render the returned fragment text without JavaScript slicing incompatible Unicode indices.

Record model scene/rendering prose as model-written sections. `_bind_reference_names` substitution can attribute the inserted image marker to its ordered binding without asserting which authored sentence caused the model prose. Exact template/source attribution is shown only when a native captured source map supports it. The prompt request's included fields are evidence that those values were supplied, not proof that each influenced particular wording.

Use the same binding/constraint builders for production assembly and the hypothetical deterministic preview, including backdrop adaptation and all three assembly modes. Freeze an optional `prompt_assembly` version-1 record on new prompt jobs. Copy the matching record into prompt provenance used by future candidates; render-only and Retry paths retain the correct saved record. Manual prompt edits invalidate exact attribution unless the hash still matches; saving or adopting a completed prompt cannot silently attach another prompt's map. Legacy jobs remain readable without inferred spans.

### Successful output identity and transformations

Keep production evidence in existing target jobs/candidates. For future successful placements, retain `job.render_request` and add versioned `job.output_provenance` with operation, image-relative path and output hash. Set `candidate.image_production_job_id` only after successful image placement. Preserve the original candidate generation request and prompt for existing consumers. A failed/cancelled upscale must not move the successful-image pointer.

For successful upscale, preserve its request/operation before cleanup of temporary input bytes. Record input identity/hash while bytes are already available; later missing pixels are an availability limitation. Diagnostics can explain original generation and latest upscale separately. For local reuse/crop and final lettering/composite, project their actual saved records as distinct steps; do not create fake render receipts. Older upscales lacking sufficient history explicitly say that the retained request may describe the earlier Draft. No retroactive hashing survey, file retention expansion or migration.

### Read-only consultation and attachments

Add a fixed `narrative-diagnostic-consultation-v1` profile to the shared instruction composer, using the existing authoring consultation package plus a small repository-owned diagnostic guidance package. It requires evidence IDs for factual claims, a separate hypothesis/limitations explanation, and no tools, edits, dispatch or claimed image access without attachments. Reuse applicable repository-owned Qwen reference guidance through the existing resolver if selected; keep consultation authority explicit rather than using the authoring role. General context-free Ask stays skill-free. Update existing Config resource disclosure so it shows the actual selected packages.

Narrative launches **Explain prompt** from the target and **Explain this image** from candidate review. Both open the same evidence panel, with a visible basis, selected sections, exact preview, expertise label and optional **Ask about this** action. Ask also exposes diagnostic context while a Narrative target is active. Inspecting evidence never sends a question. Existing interview controls are unchanged.

Extend the existing context-image resolver with discriminated identifiers for a diagnostic candidate image or frozen input, preserving Inventory asset choices. The server derives paths from owned records and confines them to the selected universe's existing approved storage roots; requests never supply paths. Recheck diagnostic digest, ownership, membership, content hash and image limits before freezing an attachment. Freeze its evidence identity with the existing Ask image snapshot. Label raw candidate versus lettered/finished display. Missing bytes disable that attachment only; metadata remains explainable.

Keep the existing two-image, 8 MiB attachment, 16 KiB context, six-reply, 8,000-character and local 8,192-context bounds. Section selection narrows large evidence without silent trimming; include a manifest of omitted sections. Reject an oversized selected prompt/section with a clear narrower-scope choice. Diagnostic history is segmented by scope and basis digest, like continuity-scoped consultation, so a previous current-input answer cannot become historical candidate evidence. Retry uses the captured snapshot, expertise and image bytes; it does not read today's sources. Preserve existing selected-model Retry behavior and record a new attempt if Joe changes provider/model, while retaining earlier attempts. Show submitted basis/evidence and attached pixels per turn, including retained history image status.

## Impact analysis and constraints

- Main owners: `narrative_scene_service.py`, `narrative_prompt_service.py`, `narrative_generation_service.py`, `narrative_assembly_service.py`, new `narrative_diagnostic_service.py`, `ask_context_service.py`, `general_chat_service.py`, `llm_skill_service.py`, `pipeline_control_service.py`, and `zet/app.py`.
- Presentation/transport: `general_chat_router.py`, `general_chat_ui.js`, `narrative.js`, `narrative_candidate_board.js`, existing chat/Narrative markup and scoped styles. Reuse the Candidate Board action contract and lifecycle; do not add a second review controller.
- Supporting pure extraction may affect `narrative_continuity_service.py`: use supplied non-recovering records for diagnostic resolution, preserving its purpose/viewpoint/review filtering. Historical views consume only captured continuity. No whole-story injection.
- Persistence is additive to existing prompt/job/candidate dictionaries; no new repository, storage root, board version, queue protocol or shared `ImageRenderRequest` schema. Confirm normalization, relocation serialization and copy/adopt/retry behavior before adding fields. `prompt_input_basis` semantics stay stable.
- Preserve universe isolation, ordered references, ownership/attempt fencing, publication journals, creative-data protection and finished-image policy. AI_Proxy registry/service configuration is outside scope. Diagnostics remain available during an M8 authoring reservation without taking mutation authority.
- Required doc owners after implementation: Narrative and prompt contracts, AI Jobs/Ask, code map, invariants only where new evidence contracts need explanation, a short ADR for durable attribution/output identity, and this plan plus the master roadmap. `Docs/Testing.md` records actual results and gaps without expanding the maintained inventory.

## Implementation packets

### WP1 - Pure current-input projection

- Dependencies: none.
- Files/interfaces: `narrative_scene_service.py`, `narrative_continuity_service.py`, existing `NarrativeRepository.revision_read`.
- Work: extract record-based projection from `ask_context` and shared effective-value helpers; provide non-recovering current/editor input resolution. Resolve only the chosen target and relevant continuity, without `target()`, crop writes, recovery or collectors. Existing normal callers keep their current recovery contracts.
- Acceptance: saved/editor inheritance agrees with existing Ask/production for representative style overrides; diagnostic reads leave story/scene/target/journal/candidate bytes unchanged, including a pending publication journal.
- Validation: disposable `test-results/issue-186/check_projection.py` with temporary actual repository records, a write-denying spy and before/after hashes; Python 3 execution after documented fixture setup.
- Status: pending.

### WP2 - Deterministic prompt fragments

- Dependencies: WP1 for current preview inputs.
- Files/interfaces: `narrative_prompt_service.py`, metadata-only assembly reference projection in `narrative_assembly_service.py` where needed.
- Work: establish one composition result and shared bindings/constraints builders; retain `assemble_prompt` string behavior; map prose, inserted markers, rules and source selectors. Preview only supported deterministic fragments.
- Acceptance: byte equality for subscene transparency, backdrop adaptation and three assembly modes; non-ASCII/repeated prose has exact non-overlapping spans; unavailable sources never acquire invented attribution.
- Validation: disposable `check_fragments.py` compares old/new outputs from recorded fixture inputs and exercises new span/source contracts; existing Narrative prompt regression after WP3 integration.
- Status: pending.

### WP3 - Capture provenance at production boundaries

- Dependencies: WP2.
- Files/interfaces: `narrative_generation_service.py`, `narrative_scene_service.py` prompt edit/adopt/copy paths; existing model/repository normalization only if needed.
- Work: persist versioned prompt composition evidence; bind it by exact prompt hash; retain successful output request/provenance and candidate success pointer across ordinary render, frozen Retry and upscale. Preserve existing prompt/publication behavior and temporary-file cleanup.
- Acceptance: manual edit shows unavailable exact attribution; candidate history survives changed current inputs; successful upscale identifies its own request; failed upscale retains the previous image's evidence; older records load unchanged. Completion records do not depend on current source equality.
- Validation: disposable `check_capture.py` using actual start/collection boundaries with prepared text/image responses, normal Retry and successful/failed upscale; approved Narrative/finishing regressions.
- Status: pending.

### WP4 - Bounded diagnostic projection and image resolution

- Dependencies: WP1-WP3.
- Files/interfaces: new `narrative_diagnostic_service.py`, `zet/app.py`, `ask_context_service.py`; existing receipt reader and saved assembly/reference records.
- Work: implement strict offer/context v1, evidence IDs/digest, section selection, current/candidate separation, unavailable legacy states and typed image choices. Read only a selected target and explicitly linked attempt evidence. Use existing lifecycle `read_receipt` rather than polling/status reconciliation; report absent/corrupt receipt as a limitation.
- Acceptance: representative candidate explanation resolves its captured setting/binding, unavailable files still permit metadata diagnosis, forged/cross-universe IDs and paths are rejected, and no story/image/selection/lock/queue file changes during preview or image retrieval.
- Validation: disposable `check_diagnostics.py` with two universes, missing/legacy evidence, linked/mismatched receipt ownership, stale preview and source hashes, plus a completed selected/locked fixture with unchanged publication/image hashes.
- Status: pending.

### WP5 - Frozen Ask diagnostic consultation

- Dependencies: WP4.
- Files/interfaces: `general_chat_service.py`, `llm_skill_service.py`, `pipeline_control_service.py`, `general_chat_router.py`, `Config/LLM_Skills/narrative-diagnostics/` guidance and manifest.
- Work: select the fixed diagnostic profile from admitted context, freeze profile/evidence/typed attachment identity in existing turn/attempt records, segment incompatible history, budget full preparation, and extend the existing attachment resolver route compatibly.
- Acceptance: Codex and local preparation carry the same evidence/rules; no image claims without explicit attached pixels; stale Send fails; Retry/Clear/delayed universe responses retain existing fencing; no authoring or dispatch tools are available to the helper. Oversized evidence is rejected with actionable narrowing.
- Validation: disposable `check_consultation.py` drives loopback HTTP preparation and normal file-proxy publication/collection with prepared replies; compares saved request, wire messages, evidence IDs, image hashes, budget and Retry capture.
- Status: pending.

### WP6 - On-demand Narrative and Ask presentation

- Dependencies: WP4-WP5.
- Files/interfaces: `narrative.js`, `narrative_candidate_board.js`, `general_chat_ui.js`, existing relevant HTML/CSS; add a focused diagnostic UI module if needed to keep the controllers small.
- Work: add target/candidate entry actions, basis/section controls, evidence/fragment disclosure, limitations, expertise and image attachment status. Reuse existing Ask opener and Candidate Board intent dispatch. Fetch only on explicit open/refresh/Send, and fence responses on scope/universe changes. Do not flush/save draft authoring merely to inspect it.
- Acceptance: Joe can inspect and consult on a prompt or a locked image; current/hypothetical/captured views remain visibly distinct; missing attribution/pixels is visible; no additional polling or changes to board eligibility. Desktop and 600 px controls remain usable.
- Validation: disposable `check_browser.mjs` with actual fixture server, candidate/current/editor handoff, attachment, scope switch/delayed response and locked-image inspection; compare authoring/publication/image hashes and network calls before/after. Node syntax checks for changed JS.
- Status: pending.

### WP7 - Evidence, documentation and delivery

- Dependencies: WP1-WP6.
- Files/interfaces: the affected documentation owners above, active implementation plan and master roadmap.
- Work: run acceptance matrix below, fix scoped failures, reconcile latest main and PR #218, record observed usefulness separately, complete/archive this plan only after implementation. Keep the master roadmap active. Commit/push and draft PR only under subsequent implementation authorization; no merge/deployment implied.
- Acceptance: all issue criteria map to evidence or a clearly disclosed limitation; no stub/later API is required. Final source diff contains no unrelated changes or new maintained scenario.
- Validation: approved full `npm.cmd run test:e2e` with clean exit; `git diff --check`; review final diff and validation ledger for the delivered revision.
- Status: pending.

## Validation and acceptance matrix

Keep `ZET_WORKER_MODE=1`. After implementation approval, prepare isolated fixtures with `python3 -B -m zet.scripts.prepare_issue_workspace`; select the verified worktree Python 3 for disposable scripts and `ZET_TEST_PYTHON`. All disposable checks live under ignored `test-results/issue-186/`. Execute the named Python scripts with that verified interpreter and the browser check with `node test-results/issue-186/check_browser.mjs`. They are planned checks, not existing or already passing tests. Tests run serially across worktrees.

| Issue outcome | Required evidence | Existing coverage / gap |
| --- | --- | --- |
| Explain an effective setting and binding with evidence | Actual projection + fragment IDs + frozen Ask request + browser answer citing those IDs | S3 covers interview/prompt/render packaging; diagnostic attribution needs disposable checks |
| Historical candidate uses captured production | Change current style/participants after prepared completion; original captured prompt/inputs/settings remain stable; separate current view | S3 already checks frozen render Retry and locking; capture/explanation separation is additional disposable evidence |
| Missing provenance/pixels is explicit | Legacy/manual prompt, unavailable snapshot/receipt, old upscale and omitted section cases in service/browser | No maintained diagnostic scenario; no fabricated history |
| Diagnostics do not mutate eligibility or generation | Selected/locked lettered fixture hashes, pending journal, two-universe/attempt fencing, no new render or polling requests | S1 authoring, S3 production/lock and S4 queue plus existing finishing cover surrounding contracts |
| Independent usable stopping point | Evidence inspection works offline; provider failure leaves existing workflows usable; Ask text works without pixels | Disposable actual-boundary/browser checks |
| Honest utility and documentation | Recorded answer/source comparison and limitation ledger; roadmap reconciled | Synthetic replies prove contract, not creative usefulness |

Run focused existing checks after affected code settles:

```powershell
$env:ZET_WORKER_MODE = '1'
npm.cmd run test:e2e -- fast.spec.mjs --grep 'library and narrative|narrative interview|unified AI queue'
npm.cmd run test:e2e -- workflow-narrative-finishing.spec.mjs
git diff --check
```

Then run the unchanged approved full baseline once the final candidate is ready. No optional live Narrative render check is authorized.

Use the authorized isolated Dev environment for at most four text consultations through installed AI_Proxy: current-input and historical-candidate questions with each of Codex and the configured local model, one with an explicitly attached completed image when vision is supported. Stage copies read-only from live/Test; no renders, downtime jobs or scheduled exports. Save actual input sizes, prepared evidence, replies and factual/hypothesis/limitation assessment. If a provider is unavailable or the frozen prompt does not fit its existing budget, record the exact unverified path; do not change dependencies, raise budgets or treat a synthetic answer as quality validation. Deployment and live Test acceptance require separate authorization.

## Risks and decisions

- Effort is reassessed as **Large** within the original Medium-to-large estimate: pure reads, prospective spans, actual-output identity and shared Ask lifetime are separate responsibilities. Seven bounded packets retain one authoritative implementation per concern.
- Extracting composition may accidentally change production wording. Byte equality and the approved production regressions are gates; diagnostic wording changes are not an excuse to rewrite prompts.
- Strict existing context bounds can exclude a full complex assembly. Explicit sections and unavailable model prose keep the tool honest; do not silently truncate or promise every whole request fits every provider.
- Historical fidelity is limited by what was saved. No heuristic sentence matching, current-template replay, reconstructed old continuity or receipt-free claim of successful harvest. New attribution/output records improve future evidence only.
- A model can still make unsupported claims despite instructions. Deterministic evidence remains visible, and bounded real answers must be assessed for factual accuracy and usefulness separately.
- Pending PR #218 overlaps the roadmap. Preserve its M8 archive/status work and rebase/merge compatible current documentation before delivery; no need to block this planning branch on that documentation PR.
- No milestone follows M9 in the current roadmap. Publish reconciliation on #177 and #186; no downstream issue contract needs an invented update. Reconcile newly added consumers if the roadmap changes before implementation.

## Progress and observed validation

- Read issue body and all comments, fetched main, inspected the delivered M2/M5/M8 and #205 contracts, relevant code and approved test assertions, and PR #218's pending documentation changes.
- Applied `in-progress` at investigation start. Checked retained worker ownership without exposing its token; the existing helper claim belongs to another issue and was not changed. Created/attached the issue-186 worktree from fetched main and verified root/branch before writing.
- Reconciled the master roadmap in this worktree. Original outcomes and M2 prerequisite remain unchanged; proposed contracts above await Joe's approval.
- Planning validation: local Markdown file targets in both changed documents resolve; seven packet headings, explicit planning status and plan punctuation checks passed. Whitespace checks and final staged diff review passed at publication. No application implementation, E2E run, provider call, deployment or production-data mutation was performed for planning.
- Implementation authorization: Joe issued "Go go go" on 2026-12-11 local time. The approved plan is in force. Issue labels returned to `in-progress`; implementation is on the retained issue branch.
- Implemented bounded diagnostic projection using `NarrativeRepository.revision_read`, wired to Ask context admission, frozen diagnostic guidance and current/candidate Explain actions. Deterministic section boundaries are captured with prompt hashes at the actual assembly boundary; model-written sections are identified only at section level. Added successful image output hashes/job identity and retained completed upscale request metadata. Candidate image attachment checks target containment, slot membership, preview digest and content hash.
- Validation: `python3 -m py_compile` passed for changed Python modules; `node --check` passed for changed JS modules; the diagnostic instruction profile prepared with the expected resource; a disposable actual-service Ask envelope check passed for captured marker/binding evidence and explicit legacy output limitation. The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios with clean exit on the final revision. Focused Narrative prompt/render/retry also passed before the later section-map addition; final full suite includes that addition.
- No live provider or render call, Dev real-answer usefulness assessment, dedicated browser flow for opening/attaching diagnostics, manual image-byte comparison, or explicit journal non-write fault fixture was run. Existing E2E proves surrounding Narrative protection and rendering behavior, not every new diagnostic contract. No maintained scenario, dependency, Test deployment, or production-library mutation was added.
- Final diff review confirmed no unrelated edits; `git diff --check` passed. PR #218 remains open and contains an overlapping M8 roadmap/archive update; this branch preserves its M8 content but the roadmap may need a routine merge resolution if PR #218 merges first.

## Final results

Delivered behavior in commit `5be5975e`, draft [PR #219](https://github.com/Joebok/Zet/pull/219): Ask accepts bounded version-1 current/editor/candidate evidence, uses the fixed evidence consultation guidance, and can attach an explicitly selected candidate image after digest, ownership, path containment and content-hash checks. Narrative offers Explain prompt and Explain image. Prompt assembly captures hash-bound Unicode section spans for deterministic references/constraints and identifies model-written sections only at section level; ambiguous serialized headings produce unavailable spans. Successful render placement records output identity/hash; successful upscale retains its captured request and output identity before temporary cleanup. Legacy history remains explicit as unavailable. Source differences do not affect selection or locking.

Limitations: the current UI selects saved current inputs or a candidate; the server accepts an editor snapshot, but the UI does not expose that basis. The hypothetical bindings/constraints-only preparation is not surfaced. Attribution is by assembler section, not authored-field-to-word mapping. The safe reader proves no writes by using `revision_read`, but pending-journal non-recovery was not exercised with a dedicated fixture. Real-provider usefulness and attached-pixel visual quality remain unevaluated. The original user outcomes are preserved; these are validation and attribution limits for review.

Plan archived with implementation. Merge and Test/Production deployment remain separately authorized.
