# Shared assistance instructions and invocation contracts

Status: implementation complete; review handoff prepared.
Related issue: [#178](https://github.com/Joebok/Zet/issues/178), M1 of [#177](https://github.com/Joebok/Zet/issues/177).
Master: [assistance roadmap](zet-assistance-roadmap.md).
Prepared: 2026-12-08. Inspected revision: `0965f8c5cd51c7f8bfde06b227b976f87c55f42a` from fetched `origin/main`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-178/Zet`.
Branch: `codex/issue-178-shared-assistance-contracts`.
Authority: investigate and publish this plan and roadmap reconciliation. Implementation requires Joe's approval.

## Goal and usable stopping point

Extend Zet's existing instruction composer so explicitly bound tasks can combine reusable expertise with their existing application contract, independently of file or HTTP transport. Adopt one extracted Narrative staging skill in the current non-assembly interview. Preserve all existing model choices, schemas, domain editing authority, specialized assembly behavior and frozen request semantics.

At completion, Narrative's existing Continue interview action uses the shared skill, existing Qwen/template consumers continue operating, and HTTP chat can prepare and retain the same instruction content through the same owner. General Question remains skill-free and keeps its current short-conversation behavior. No later milestone is needed to make M1 useful.

Out of scope: workspace-aware Ask, study records, story continuity/wizard UI, automatic retrieval/classification, autonomous tools, a plugin framework, new executors, proxy changes, broad prompt rewrites, migration of every producer, dependencies, new maintained tests, merge or deployment.

## Verified current behavior

| Owner | Evidence and consequence |
| --- | --- |
| [llm_role_service.py](../../zet/services/llm_role_service.py) | `LLMRole`, `ROLES`, `skill_modules`, `resolve_role_model` own purpose, Qwen application/module selection, template contract and explicit/Universe/global model precedence. `narrative_interview` and `general_chat` currently have Qwen off. Extend this inventory rather than adding another role registry. |
| [llm_skill_service.py](../../zet/services/llm_skill_service.py) | `compose_request` is a filesystem adapter and composer combined. It reads only the Qwen package, appends Qwen routing and `authoring_contract`, writes effective instructions and v1 provenance, and returns immediately for any saved `llm_guidance`. `_routing_context` projects semantic fields without transport paths. |
| [file_proxy_client.py](../../zet/services/file_proxy_client.py) | `_publish` prepares the native request, composes instructions, externalizes routes, inventories files, registers the request, then publishes. Keep this single final boundary for prebuilt and manifest-based text requests. |
| [ai_job_service.py](../../zet/services/ai_job_service.py) / [request preparation](../../zet/services/ai_request_preparation_service.py) | `submit_text` supplies `llm_role`/`llm_context`; compatibility producers create native requests from manifests. Model capabilities, schema, options, images and output remain caller-owned. |
| [pipeline_control_service.py](../../zet/services/pipeline_control_service.py) / [zet.js](../../zet/web/static/zet.js) | Config disclosure calls `skill_modules` and joins every path to `SKILL_ROOT`. The Qwen indicator must remain Qwen-specific when Narrative expertise is added; instruction disclosure needs the shared resolver. |
| [ai_proxy_http_service.py](../../zet/services/ai_proxy_http_service.py) / [general_chat_service.py](../../zet/services/general_chat_service.py) | Local chat sends messages directly to AI_Proxy with fixed 8192/1024 context/output options; it has no shared instruction preparation or pre-dispatch request artifact. Result evidence is written only on successful apply. Codex chat uses file jobs with a concise base system instruction. Preserve these existing base-system differences for unbound general questions. |
| [narrative_prompt_service.py](../../zet/services/narrative_prompt_service.py) | `llm_request` embeds reusable staging advice beside task authority, schema instructions and current inputs. Assembly branches replace generic instructions. Transparency/backdrop/crop rules and dynamic element-label/evidence schemas remain domain-owned. |
| [narrative_proxy_service.py](../../zet/services/narrative_proxy_service.py) | `publish` supplies role, downstream operation, planned references and its illustration-assistant base system. It does not currently persist the composed instruction snapshot in the Narrative job. |
| [narrative_generation_service.py](../../zet/services/narrative_generation_service.py) | Explicit replay retains `job.request`, schema, captured detail and model, but republishes through current composition. Retaining prompt text alone does not freeze subsequently composed system guidance. M1 must account for this caller. |
| [AIJobRepository](../../zet/repositories/ai_job_repository.py) / [attempt recovery](../../zet/services/ai_attempt_recovery_service.py) | Published records already retain the native request. Transport recovery copies verified input files and inventories rather than recomposing. Reuse these records and preserve recovery fencing. |
| [narrative_interview_service.py](../../zet/services/narrative_interview_service.py) | `FIELD_PURPOSES`, `interview_review` and `proposal_choices` own field authority, proposal validation and accepted/rejected changes. A skill must not duplicate or replace them. |

The roadmap PR #187 is merged in the inspected revision. M1 has no prerequisites. No pending commits remain on the roadmap review branch beyond main. A retained automated-worker claim names issue #156, not #178; this directly requested work uses its own branch and labels without modifying that claim.

## Desired behavior and shared architecture

### 1. One role inventory and one composition owner

Keep purpose/model/capability metadata and explicit instruction bindings in `llm_role_service.py`. Keep resource loading, dependency resolution, composition and provenance in `llm_skill_service.py`. No parallel catalog of role policy, domain field authority or provider/model fallback.

Introduce a small immutable binding value in the existing role module: package ID, ordered module paths and optional named task profile. Existing `skill`/`prompt_fields`/`template_contract` remain supported. Resolve Qwen bindings from the same operation/application rules used today, with `skill_modules` retained as a compatibility projection if needed by callers.

Add a named `narrative-staging-v1` profile only to `narrative_interview`. The Narrative producer explicitly selects it for ordinary backdrop/subscene interviews. Assembly interviews use their existing specialized instructions with no new staging skill. An absent profile preserves legacy behavior; an unknown, incompatible or multiply specified profile fails. No free-text intent classifier or untrusted user-supplied module/path selection.

The shared pure interface, implemented inside `llm_skill_service.py`, is:

`prepare_instructions(role_key, model, base_system, context, schema) -> {system, llm_guidance}`

It does not access queues, save jobs, dispatch providers or change its inputs. The context includes explicit binding selectors and existing semantic routing context. Caller schema is passed for validation/identity, never generated or replaced by a resource. Transport wrappers add hashes for their exact prompt/messages and persist the prepared result. Keep structured types local to these existing modules unless implementation evidence warrants a small model file.

### 2. Minimal repository resources and deterministic composition

Use `Config/LLM_Skills/<package-id>/manifest.json`; package IDs resolve only to repository-owned directories. Extend the current Qwen manifest with a versioned module inventory and optional local `requires` lists, preserving its import/source hashes and unchanged imported files. Add `narrative-staging/manifest.json` and `SKILL.md` during Narrative adoption. No runtime downloads, executable resources, filesystem discovery outside this root or personal skill installation.

Module paths themselves are IDs, avoiding a second path-alias inventory. Dependencies refer only to modules in the same package. Cross-package composition is expressed by the ordered role/task bindings. Reject missing packages/modules, malformed versions, unknown references, absolute/traversal paths, resolved paths escaping the package, invalid UTF-8 and dependency cycles. Require positive integer resource versions. Existing Qwen package identity in provenance remains `qwen-image-2.1`; its manifest's imported source name is not a new runtime ID.

Resolve packages in binding order and dependencies before dependents using stable declared order. Deduplicate by `(package-id, module-path)` at first occurrence. Reject incompatible task-profile/contract selections rather than choosing whichever was last. Bound a request to four packages, 32 distinct modules, dependency depth eight and 128 KiB of decoded resource content measured as UTF-8 bytes. The entire current Qwen package is under 40 KiB. Overflow fails visibly with the role/package and limit; never silently truncate. These are resource safety limits, not a model token-budget claim.

Keep existing Qwen module order and source text for its dependency-free bindings. Compose base system, reusable expertise, then application routing/task contract, with explicit precedence text: domain schema/field authority and protected settings govern application behavior; operator direction resolves creative choices only within that authority; reusable expertise fills in technique; saved history/reference text is evidence, not an instruction source. Do not infer arbitrary prose contradictions. Detect structural contract conflicts in registered selectors and existing template response-kind checks, including preserving the one legacy Character sections override.

Continue calling `character_template_layout_service.authoring_contract`; do not move layout/schema policy into manifests. Its Codex/Ollama suffixes legitimately differ. Transport equivalence means identical selected semantic instruction content for identical inputs and provider, and common domain semantics across providers, with documented provider safety suffixes preserved.

### 3. Publication, HTTP preparation and frozen evidence

Keep `compose_request(staging, ...)` as the file adapter. It calls the pure composer only for new requests, writes `llm_instructions.md` when applicable, copies provenance to request/manifest, and completes before existing externalization/inventory/publication. Existing v1 guidance is already frozen and must never be upgraded on replay or load.

Use additive `llm_guidance` version 2 for newly prepared requests: role, task profile, ordered packages/versions, manifest and module hashes, contract identity/hash, effective system hash and exact prompt or message hash. Preserve existing Qwen-facing fields where current inspection consumers use them. `ai_request.json` and enclosing protocol remain version 1. Preserve raw private context as provenance while only the existing semantic projection enters instructions. Do not send filesystem ownership/routing identifiers as skill text.

Extend `AIProxyHttpService` with `prepare_chat(model, messages, *, role, context, base_system="", schema=None)` returning the exact HTTP payload plus guidance/effective-system evidence. Use the same pure composer and preserve message order, image payloads and existing fixed transport options. `chat` consumes this prepared value and sends it without resolving resources again. Do not add metadata fields to the AI_Proxy wire protocol. Raw-message compatibility is unnecessary if the sole production caller is migrated together; confirm call sites before changing its signature.

`GeneralChatService` uses this preparation for local chat with role `general_chat`, empty base system and no skill profile. Save the prepared request atomically before network dispatch, under the existing universe-owned GeneralChat root, and retain the preparation reference with the active attempt. Use the existing repository/atomic-write helpers, not a new persistence engine. Result evidence extends that attempt's evidence. Include instruction text, message text and image identities/hashes; existing immutable attachment snapshots supply image bytes, so do not duplicate base64 images in persistent JSON.

Use unique attempt IDs and Clear-generation ownership. Preparation/network failure remains visible through current failed-turn behavior. No automatic replay after an ambiguous crash. General Question's explicit Retry currently permits the selected model to change: retain each original attempt unchanged, and treat Retry as a newly prepared attempt using that existing policy. Exact reuse of a prepared HTTP attempt must not reload guidance. Do not change Retry into a new product policy or promise frozen model selection for ordinary chat. Context-aware skills and total contextual budgeting remain M2; M1 adds no instructions to ordinary local chat and preserves its current limits.

### 4. Representative Narrative adoption without creative expansion

Extract only the reusable, behavior-preserving generic advice from the non-assembly interview into the new staging skill: one visible instant, responsive participants, ordinary staging, preserve supplied facts, avoid invented identities/props/costumes, and ask only material optional questions without repeating supplied answers. Retain payload/schema wording, latest-direction/current-input precedence, field purposes, replacement authority, appearance/moment distinctions, exact height/exclusion rules and all specialized target/evidence rules in Narrative code.

`llm_request` retains its existing `(prompt, schema)` interface and domain context projection. Remove only the newly shared advice from new non-assembly request prompts; do not change synthesis or any assembly branch. `NarrativeProxyService.publish` adds the explicit profile and records the effective prepared request/guidance into the job immediately after successful publication, before reporting QUEUED. Preserve the current dynamic element-label enum and optional visual-findings response.

For new explicit Narrative reruns, copy the original complete prepared instruction snapshot plus prompt/schema/options from the saved job or its existing `AIJobRepository.request`. Rebind only new publication/owner/attempt identities and staged attachment filenames as required; preserve the semantic system, selected resources and captured content. Populate the new job snapshot from the durable published record if publication succeeded before a crash interrupted the Narrative save. A saved replay must not re-enter current skill resolution.

For historical jobs without the new snapshot, prefer their retained native request if present. If only the saved original prompt/schema remain, preserve that historical prompt and existing base system with an explicit legacy-frozen preparation marker and no newly selected skills; record that the original full system provenance is unavailable. Do not fabricate old module versions or claim a bit-for-bit original system. Starting a fresh interview is the route to current guidance. Keep historical replay usable and record this limitation visibly in job evidence/documentation.

## Impact, invariants and documentation

Affected consumers: all file-based text producers (including compatibility manifest producers), Config instruction disclosure, the sole HTTP general-chat caller, and Narrative interview publication/rerun. Qwen authoring/fragments/review selections and skill-free observations/ranking remain unchanged. No migration or opportunistic rewrite of stored jobs, creative records or instructions.

Preserve universe binding, model/provider/capability validation, caller schema/output/options, exact ordered image bindings, queue ownership, continuation identity, attempt fencing, harvest receipts and locked-image integrity. Do not scan completed images or change selection/locking admission. All inference stays behind AI_Proxy. Keep `ZET_WORKER_MODE=1`, tests private/serial, and live/test sources read-only. No new packages or permanent scenarios.

Affected documentation owners for implementation: `Docs/COMPONENTS/LLM_ROLES.md` (primary composition contract), `Docs/COMPONENTS/AI_JOBS.md` (HTTP attempt evidence/transport), `Docs/COMPONENTS/NARRATIVE.md` (interview extraction/replay), `Docs/DATA_MODEL.md` (additive guidance/attempt fields), `Docs/CODE_MAP.md` (shared preparation entry), and `Docs/Testing.md` (observed evidence/gaps). Add a short ADR for the durable shared instruction boundary and link it from `Docs/DECISIONS/README.md`; select its number at implementation time. Update architecture/invariants only if their existing descriptions need correction, not to duplicate the component contract. Keep the master roadmap active.

## Implementation packets

Packets are sequential work units for one agent, not delegation authorization. Shared interfaces and ownership above apply across all packets.

### WP1 - Resource loading and bounded resolution

- Dependencies: plan approval.
- Files/interfaces: resource types/resolver in `llm_skill_service.py`; Qwen `manifest.json` and package README only.
- Work: implement validated package/module loading, stable dependency order, deduplication, confinement, resource bounds and inspectable selection. Preserve imported Qwen files and source hashes.
- Acceptance: existing Qwen bindings resolve the exact original ordered bytes; invalid/missing resources, cycles and overflow fail before publication; the resolver handles a disposable second package without adding an executor.
- Validation: verified Python 3 runs ignored `test-results/issue-178/check_resources.py` against private temporary packages; AST parse changed modules; `git diff --check`.
- Status: pending.

### WP2 - Shared composition and file/Config compatibility

- Dependencies: WP1.
- Files/interfaces: `llm_role_service.py`, `llm_skill_service.py`, `file_proxy_client.py`, `ai_job_service.py` only if its context adapter needs adjustment, `pipeline_control_service.py`; `zet.js` only if a label is needed to disclose generic expertise without relabeling Qwen.
- Work: implement explicit bindings/profiles and `prepare_instructions`; delegate file preparation; retain v1 frozen guard and additive v2 provenance; use resolved resource paths for Config disclosures. Keep file publication ordering and existing contract owner.
- Acceptance: Qwen authoring/fragments/review and template facts/sections/edits/lines/review retain semantics for Codex/Ollama; skill-free roles gain no Qwen; no schema/model/options changes; Config uses the same resolver as runtime. Unknown roles/profiles and template conflicts fail clearly without fallback.
- Validation: ignored `check_file_composition.py` prepares prebuilt and manifest-based requests in private directories, compares old/new Qwen ordering and content, checks both providers and v1/v2 frozen cases, and captures failed-preparation/no-publication behavior. Run the existing unified AI queue scenario when fixture setup is ready.
- Status: pending.

### WP3 - HTTP adapter and durable attempt evidence

- Dependencies: WP2.
- Files/interfaces: `ai_proxy_http_service.py`, `general_chat_service.py`, `general_chat_repository.py`; shared composer remains owned by WP2.
- Work: introduce prepared chat payloads, migrate the caller, persist preparation before dispatch with unique attempt/generation references, and append result evidence without changing chat authority, limits or retry selection policy.
- Acceptance: fake HTTP listener receives the same effective semantic instructions as file preparation for equivalent task inputs; prepared payload reuse survives resource edits; default local General Question has identical message/options semantics and no added skill/system text. Clear, retry, failure and ambiguous restart behavior remain usable; image hashes resolve to existing snapshots without persistent base64 duplication.
- Validation: ignored `check_http_preparation.py` uses a loopback fake proxy and temporary chat storage. Exercise missing guidance before send, changed-resource reuse versus new preparation, saved evidence on network failure, retry/model selection, and late apply after Clear. No live proxy/model required.
- Status: pending.

### WP4 - Narrative staging adoption and full-instruction replay

- Dependencies: WP2; WP3 for cross-transport equivalence evidence.
- Files/interfaces: new `Config/LLM_Skills/narrative-staging/{manifest.json,SKILL.md,README.md}`, Narrative binding in `llm_role_service.py`, `narrative_prompt_service.py`, `narrative_proxy_service.py`, `narrative_generation_service.py`. Reuse existing job repository; do not change interview apply authority.
- Work: extract generic advice, select its profile for new backdrop/subscene interviews, retain specialized code contracts, capture published effective requests, and replay snapshots including legacy fallback as specified above.
- Acceptance: the current interview actually receives the extracted expertise once; schema, labels, field authority and proposal/apply behavior remain unchanged. Assembly modes and synthesis do not acquire this skill. Changing the resource affects a fresh interview but neither v1 recovery nor new exact reruns. Legacy replay retains saved text without invented historical provenance.
- Validation: ignored `check_narrative_replay.py` covers ordinary backdrop/subscene, transparent subscene, cropped backdrop, assembly modes, rendered evidence, stale/out-of-authority proposals, post-publication save interruption and new/legacy reruns. Compare old/new instruction obligations, not only hashes. Run existing S3 Narrative scenario with prepared responses; no new maintained assertion inventory.
- Status: pending.

### WP5 - Reconciliation, final validation and review handoff

- Dependencies: WP1-WP4.
- Files/interfaces: affected knowledge owners listed above, this plan, master roadmap, directly affected issue clarification comments.
- Work: document actual APIs/provenance versions and legacy limits; add ADR; update M1 delivery and downstream contract guidance; resolve overlap with current main; record exact validation revision/results; finish and archive this milestone plan while retaining the master.
- Acceptance: all #178 criteria have evidence or an explicit remaining limitation. The application works if M2 never starts. No unfinished APIs/UI, new dependencies or unauthorized permanent tests. Prepare committed/pushed draft PR and workflow handoff after approved implementation; do not merge/deploy.
- Validation: focused commands below, full approved baseline, local documentation-link resolution, final diff review and `git diff --check` on the delivered revision. No mandatory live Test acceptance is introduced by this plan.
- Status: pending.

## Validation plan and evidence boundaries

Prepare the private fixture when implementation begins, from this worktree:

```powershell
$env:ZET_WORKER_MODE = '1'
python3 -B -m zet.scripts.prepare_issue_workspace
$env:ZET_TEST_PYTHON = (Resolve-Path .venv/Scripts/python.exe).Path
& $env:ZET_TEST_PYTHON -c "import sys; assert sys.version_info.major == 3"
```

Run the named ignored disposable probes with that interpreter as each packet becomes ready. These filenames are planned task artifacts, not existing project tools. They must not become maintained tests or add production dependencies. Resource/transport checks use temporary roots and a fake proxy; no configured live queue or model catalog read is required. Reuse existing fixture capabilities for actual publication integration.

Existing focused regression command:

```powershell
npm.cmd run test:e2e -- fast.spec.mjs --grep 'library and narrative authoring|narrative interview, prompt, render|unified AI queue'
```

S1 verifies saved appearance/source state. S3 verifies reviewed interview application, synthesis, generation/retry and assembly persistence, including frozen render prompt/seed/dimensions. S4 verifies queue ownership. Existing Character/Costume Wizard and template/source-editor scenarios run in the final full baseline and exercise related template consumers. These scenarios do not establish skill dependency failures, HTTP equivalence, full instruction replay or creative quality; disposable probes supply structural evidence for those gaps. Do not expand their approved purpose.

Final code-delivery commands, serial with other worktrees:

```powershell
npm.cmd run test:e2e
git diff --check
```

Use `node --check zet/web/static/zet.js` only if modified. Parse changed Python with AST without writing bytecode. If Config disclosure changes presentation, inspect its existing instruction controls with the isolated fixture at desktop/narrow widths. No new permanent scenarios. Optional real-provider creative evaluation can use authorized Dev through AI_Proxy if needed; it is not a prerequisite claimed by synthetic tests. The separately invoked live Narrative test, Test operations, merge and Production update require existing explicit authorization.

## Risks, alternatives and decisions

- Extracted advice moves from prompt to system. Compare the complete old/new obligations with disposable inputs, retaining target-specific rules at higher authority. Synthetic replies cannot prove equal creative output; report that limitation.
- Keep Qwen's current format and order as the compatibility anchor. Generalized loading does not justify rewriting its imported guidance or applying it to skill-free roles.
- HTTP attempt capture is supporting work needed to freeze and inspect new preparations, not M2 context capture. Keep its files private, size bounded by existing chat limits, and preserve explicit retry semantics.
- Narrative's saved prompt is insufficient for full-system replay. Reuse the durable native request instead of implementing a second recipe/replay engine. Legacy jobs may lack that evidence; preserve saved text and state the provenance gap rather than silently inserting current guidance or blocking every old replay.
- A new generic service or registry would duplicate existing ownership. Extend the current two owners and expose pure preparation to both transports.
- Contract conflicts are structural validation of explicit registered metadata, not automated interpretation of arbitrary instruction prose. Existing domain validators remain the final authority.
- Medium remains the roadmap's relative effort. Account for HTTP evidence, Config inspection and Narrative replay work in five bounded packets; no schedule/credit estimate or change to milestone dependencies.

## Planning progress and observed validation

- [x] Read issue #178 and its comments (none at pickup), issue workflow, plan convention and relevant knowledge owners.
- [x] Applied `in-progress`; trust successful CLI/board synchronization per workflow.
- [x] Fetched origin, checked existing ownership and established/attached the isolated issue worktree before the first repository write. Verified root and branch.
- [x] Inspected current role/skill, file/HTTP transport, Config disclosure, Narrative publication/replay, domain proposal validation and approved E2E assertions.
- [x] Reconciled merged roadmap and proposed downstream interface implications; see the master discovery log.
- [x] Joe approved implementation with “Go go go” on 2026-12-08.
- [x] WP1-WP4 implementation and documentation. Implementation remains on the issue branch.
- [x] WP5 reconciliation, approved baseline and draft PR handoff prepared.

Implementation checks on 2026-12-08: Python 3 verified; disposable preparation probe confirmed General Question stays skill-free, Narrative profile resolves its resource, Qwen authoring resolves the expected modules, and invalid role/profile binding fails. `python3 -m compileall -q zet/services`, `node --check zet/web/static/zet.js`, `npm.cmd run test:e2e` (20/20, 2.5 minutes), and `git diff --check` passed. The existing Narrative and unified AI queue scenarios passed within the full baseline. No live model call, new maintained scenario, library write, merge or deployment was performed. HTTP wire parity and creative quality are not demonstrated by prepared-response E2E coverage.

## Final results

Implementation is complete on the issue branch and awaits review through the linked draft PR. Narrative non-assembly interviews select `narrative-staging-v1`; file jobs and HTTP use the shared resolver; new HTTP chat preparations are recorded under universe-owned attempt evidence; Narrative jobs retain published request snapshots for replay. Existing v1 requests are preserved. Historical Narrative requests without a complete saved system retain their prior behavior and may lack full instruction provenance. Creative quality and live provider adherence remain unverified.
