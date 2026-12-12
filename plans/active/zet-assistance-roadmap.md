# Zet assistance and story wizard master roadmap

2026-12-12. Test feedback reopened authoring acceptance. The [Narrative authoring follow-up](issue-177-narrative-authoring.md) is implemented with isolated verification. Test acceptance of this candidate is pending. Earlier validation covers only the prior candidate.

Status: approved active roadmap; M1-M9 merged. M8 merged in [PR #217](https://github.com/Joebok/Zet/pull/217) as `d935d2edc2e1e8d04a73527309a27a4ba389bc8b`; [PR #218](https://github.com/Joebok/Zet/pull/218) archives its documentation and records validation limits in the [completed issue #185 plan](../completed/issue-185-scoped-narrative-revision.md). M9 implementation merged in [PR #219](https://github.com/Joebok/Zet/pull/219); its [completed implementation plan](../completed/issue-186-narrative-prompt-diagnostics.md) records the contracts and unverified checks. M5's earlier Test handoff is historical; its manual acceptance was not independently verified during M6 planning. M2 repair is deployed to Test and the bounded Codex/local-provider acceptance walkthrough passed, with live pending-switch timing recorded as unverified.
M1 delivery: [issue #178 completed plan](../completed/issue-178-shared-assistance-contracts.md), implementation `ddc94a76`, merged in [PR #188](https://github.com/Joebok/Zet/pull/188).
M2: [initial issue #179 plan](../completed/issue-179-scoped-ask-context.md) and [acceptance/defect repair plan](../completed/issue-179-ask-test-acceptance-repair.md) are complete. Candidate `7eae1953` exposed an unregistered file-proxy role handoff. Repair SHA `a5e08361` is deployed to Test; Codex and `general:latest` answered scoped-context questions across both acceptance universes. Full-template local admission correctly rejected at the 8,192-token budget. A live universe switch during a pending answer settled too quickly to observe; disposable held-response checks cover deterministic fencing.
Coordination issue: [#177](https://github.com/Joebok/Zet/issues/177).
M3 delivery: [issue #180 completed plan](../completed/issue-180-narrative-studies.md), merged through [PR #197](https://github.com/Joebok/Zet/pull/197) at `00b844c7` on 2026-12-09. Focused S1/S3 and the approved 20-scenario baseline passed. A disposable API/browser acceptance check verified shared binding, prompt readiness after study edits, and unavailable-source retention; selected-image hashes and completed evidence bytes were not directly compared.
Roadmap PR: [#187](https://github.com/Joebok/Zet/pull/187).
Prepared: 2026-12-08; M2 repair follow-up: 2026-12-09; M4 merged: 2026-12-10; M5 merged and M6 planning reconciliation: 2026-12-10; M6 merge and M7 planning reconciliation: 2026-12-11; M7 merge and M8 planning reconciliation: 2026-12-11 local time; M8 implementation reconciliation and merge: 2026-12-11 local time (2026-12-12 UTC).
Inspected baseline: `45eec9fb` on `origin/main`.
Authority: organize the endeavor and create milestone issues. Each selected milestone still needs its own implementation plan and required approval.
Approval: Joe approved the roadmap and authorized proceeding with #177 in this chat on 2026-12-08. The coordination deliverables are complete; merge/deployment and individual milestone implementation retain their existing approval boundaries.

## Intended outcome

Build shared assistance that improves Ask and focused helpers, then supports a story wizard capable of translating Joe's text direction into editable Narrative scenes, elements and subscenes. Deliver independently usable increments that can pause between milestones as the credit budget allows. No milestone may depend on unfinished later work for basic operation.

Add reusable narrative studies for major characters, minor characters and other elements. These inform decisions about action, relationships, behavior and story meaning while remaining separate from visual templates, image metadata and the changing circumstances of an individual story.

The milestone tickets are planning prompts, not approved implementation plans. Their packet outlines establish shared responsibility and boundaries; the implementing plan must inspect current code and make its interfaces and validation concrete.

## Architecture and authoritative ownership

| Responsibility | Existing starting point | Direction |
| --- | --- | --- |
| Role purpose, capabilities and model inheritance | [LLM role registry](../../zet/services/llm_role_service.py) | Keep one inventory; role and skill are different concepts |
| Reusable expertise and invocation composition | [Instruction composer](../../zet/services/llm_skill_service.py), [LLM skills](../../Config/LLM_Skills/) | Extend the current owner beyond its Qwen-specific package; separate task output/authority from reusable guidance |
| Provider transport and frozen requests | [File Proxy](../../zet/services/file_proxy_client.py), [AI jobs](../../zet/services/ai_job_service.py), [HTTP chat](../../zet/services/ai_proxy_http_service.py) | Equivalent preparation before either transport, using AI_Proxy; retain existing lifecycle and retry semantics |
| Short consultation | [GeneralChatService](../../zet/services/general_chat_service.py) | Context-aware, read-only Ask; retain bounded short-chat behavior |
| Reusable narrative identity | New focused study owner, located during M3 planning | Stable universe-owned studies with optional validated source links; no visual-template duplication |
| Story-local facts and changing state | [Narrative model](../../zet/models/narrative.py), [scene service](../../zet/services/narrative_scene_service.py) | Optional ordered continuity referencing existing scenes and studies |
| Target authoring and application | [Narrative request builder](../../zet/services/narrative_prompt_service.py), scene service | Keep task-specific context, validation and editing authority with Narrative |
| Story decomposition and initial creation | [Storyboard skill](../../Config/LLM_Skills/scene-storyboard/SKILL.md), [parser](../../zet/services/narrative_storyboard_format.py), [importer](../../zet/services/narrative_storyboard_import_service.py) | Reuse the current format and recoverable create boundary; do not introduce a second materializer |
| Durable assistance sessions | Existing domain job/session state and [AI continuations](../../zet/services/ai_workflow_service.py) | Reuse suitable owners; do not add another execution engine |
| Images and publication | Existing Narrative, reference, assembly, generation and Inventory services | Skills and wizards propose; domain services validate and apply |

Do not introduce a vector database, general agent framework, autonomous tool discovery or a universal mutation API as prerequisites. Fixed helper/wizard tasks select skills explicitly. Ask may use bounded workspace/question routing; classification is optional and must justify its cost.

The architecture must support a useful subset of skills and context for each task. Combining expertise is not permission to attach every study, full history or whole-universe data. Domain schemas, validators, explicit operator direction and task authority remain authoritative.

## Studies, continuity and visual direction

These layers must remain distinct:

1. **Reusable study:** motivations, temperament, relationships, history, voice, behavioral tendencies, significance and creative constraints as appropriate for the element. Non-character studies need not have personality fields. A study can exist before artwork.
2. **Story interpretation:** the participation, relationships and constraints relevant to one story. An alternate interpretation does not rewrite the reusable baseline.
3. **Ordered continuity:** what changes at a scene, and what a character/viewpoint knows then. Later events are not automatically true in earlier scenes.
4. **Visual authoring:** existing element appearance, templates, effective visual settings, pose, staging, references and generated prompts. Study material may inform visible action but does not automatically become render-prompt prose.

Accepted facts, speculative notes, unanswered questions, and rejected/pending AI suggestions must be distinguishable. A transcript is evidence of discussion, not the authoritative state of a study or story.

Identity must not be inferred from matching display names or a convenient Inventory image. Reuse existing source identities and rename conventions where valid; assign a stable study identity and define missing-link behavior. Studies remain universe-isolated. Linking a study never grants authority to overwrite its visual source.

For visual decomposition, a scene/shot is one visual beat. A subscene is an independently renderable interaction group inside that image. Touching or coordinated participants generally belong together. The wizard must not combine incompatible moments simply because they involve the same characters.

## Milestone map and usable stopping points

Relative effort is a comparison, not a credit, duration or quality estimate. Reassess it when each issue is planned.

| Milestone | Issue | Prerequisites | Usable stopping point | Relative effort |
| --- | --- | --- | --- | --- |
| M1: Establish shared assistance instructions and invocation contracts | [#178](https://github.com/Joebok/Zet/issues/178) | None | One existing Narrative helper uses shared expertise; all existing jobs still operate. | Medium |
| M2: Make Ask aware of scoped Zet authoring context | [#179](https://github.com/Joebok/Zet/issues/179) | M1 | Ask can discuss active authoring with visible bounded context across both providers. | Medium |
| M3: Add reusable narrative studies for characters and other elements | [#180](https://github.com/Joebok/Zet/issues/180) | None | Manual studies can be edited and reused without any LLM or wizard. | Medium |
| M4: Add reviewed LLM assistance for narrative character studies | [#181](https://github.com/Joebok/Zet/issues/181) | M1, M2, M3 | Study interviews produce selectively reviewable proposals and resume safely. | Medium; reassessed during planning |
| M5: Add story briefs and ordered narrative continuity | [#182](https://github.com/Joebok/Zet/issues/182) | M2, M3 | Manual story continuity informs Ask and current Narrative assistance. | Medium-large; merged in [PR #204](https://github.com/Joebok/Zet/pull/204) |
| M6: Build a resumable story wizard that produces editable storyboard drafts | [#183](https://github.com/Joebok/Zet/issues/183) | M5 | An editable, resumable storyboard draft exports through the existing importer. | Large; merged in [PR #209](https://github.com/Joebok/Zet/pull/209) |
| M7: Create Narrative stories from reviewed wizard drafts | [#184](https://github.com/Joebok/Zet/issues/184) | M6 | Reviewed drafts create normal Narrative authoring records directly in app. | Large; receipt and mapping scope reconciled in the M7 plan |
| M8: Add scoped story and scene revision through reviewed proposals | [#185](https://github.com/Joebok/Zet/issues/185) | M7 | Scoped create/update proposals revise existing work while preserving manual edits and images. | Large; merged in [PR #217](https://github.com/Joebok/Zet/pull/217) at `d935d2ed`; provider quality and targeted UI/production concurrency checks remain unverified |
| M9: Explain Narrative prompts using captured authoring and production evidence | [#186](https://github.com/Joebok/Zet/issues/186) | M2 | On-demand prompt explanations distinguish current settings from captured production evidence. | Medium to large; implementation complete in PR #219, validation limits recorded in the issue plan |

Recommended main progression is M1, M2, M3, M5, M6, M7 and M8. M3 is technically independent and may be selected earlier for immediate authoring value. M4 is a useful study-authoring branch but is not a prerequisite for manual studies or the story wizard. M9 is an optional diagnostic branch after M2; it does not block story-wizard delivery.

Use native GitHub blocked-by relationships in addition to this table. The parent issue tracks the endeavor and is not a blocking dependency that must close before children can start. Do not add `codex-ready` to backlog tickets automatically, schedule pickup, buy credits or estimate available quota from this roadmap.

## Milestone charters and packet boundaries

### M1: Establish shared assistance instructions and invocation contracts

- Goal: Give Zet one provider-independent way to compose reusable expertise with an explicit task contract, while preserving existing inference behavior and frozen requests.
- Dependencies: none.
- Exclusions: Universal autonomous tool calling, broad prompt rewrites, new execution engines, proxy changes, automatic schema generation or migration of all roles.
- Delivered: [shared assistance contracts](../completed/issue-178-shared-assistance-contracts.md), implementation `ddc94a76`, merged in PR #188. Rechecked during M2 planning against `3a2ebe82` on 2026-12-08. The earlier proposal entries in the discovery log are historical, superseded by the delivery/reconciliation entries below.
- Delivered shared boundary: pure `llm_skill_service.prepare_instructions` returns effective system/guidance; the existing role registry binds profiles; file publication and HTTP `prepare_chat` use guidance v2 with frozen v1 compatibility. Domain context, schemas and editing authority remain with their owners.
- The implemented profile selector supports `narrative-staging-v1` only, and Config disclosure assumes a non-Qwen profile is staging. New profiles must extend both existing owners coherently rather than assume a general package-binding API already exists.
- HTTP prepares through the shared owner, but M2 inspection found a missing `write_json_atomic` import in chat execution and turn-named evidence that Retry can overwrite. M2 proposes repairing these affected paths and adding attempt fencing as part of frozen contextual turns. The M1 baseline did not establish HTTP wire delivery.
- Representative adoption is the existing non-assembly backdrop/subscene interview. Preserve specialized assembly and synthesis behavior. Legacy jobs without full-system evidence retain saved text with an honest provenance limitation; do not invent historical skill versions.
- Relative effort remains Medium, with the supporting transport/replay work made explicit. No prerequisite or product outcome changes are proposed.
- Recorded validation: M1's full 20-scenario E2E baseline and preparation probes passed on its implementation revision. HTTP wire parity, live provider adherence and creative quality were not demonstrated. Merged delivery is not deployment evidence.

### M2: Make Ask aware of scoped Zet authoring context

- Goal: Let Ask answer a question about the active Narrative work or Character/Costume source editor using authoritative, visible context, with equivalent semantics for Codex and local models.
- Dependencies: M1.
- Concrete plans: [initial scoped Ask implementation](../completed/issue-179-scoped-ask-context.md) and the approved [Test acceptance repair plan](../completed/issue-179-ask-test-acceptance-repair.md). Repair SHA `a5e08361` is deployed to Test; the approved 20-scenario baseline, direct service/browser checks and final Test walkthrough passed. No maintained scenario was added.
- Prerequisite reconciliation: use delivered pure instruction preparation and HTTP `prepare_chat`, not the filesystem composer as a shared API. General Question remains skill-free unless a scoped consultation profile is explicitly selected. M2 extends the current profile/package binding and disclosure, repairs HTTP evidence and fences retries; total prepared-content budgeting remains M2 work.
- Proposed context contract: domain-owned, read-only scene/target and canonical source-document projections, optional unsaved snapshots and explicit source line ranges. Normal Narrative detail reads can persist repair state, so extract shared pure effective-value logic instead of calling the mutating getter. No image pixels are inferred from reference metadata.
- Proposed UI/lifetime: visible No workspace context / Saved values / Editor snapshot; exact projected context and immutable per-turn basis. History remains included when a turn adds no workspace context; Clear starts a context-free conversation. Snapshot preview/admission reject changed dependencies, oversized input and local budget overflow without silent trimming. See the issue plan for exact proposed bounds and approval status.
- Exclusions: Record mutations, automatic job dispatch, entire-project retrieval, unrestricted filesystem access, story-long chat storage or diagnostic certainty about render causes.
- Concrete packet boundaries: source envelope/projection; pure Narrative projection; consultation preparation/budget; frozen turns/attempt fencing; visible browser capture; documentation/validation. Ownership, dependencies and commands are in the linked issue plan; these are single-agent packets.
- Acceptance and validation: retain the issue criteria; disposable prepared-response, loopback HTTP, file-proxy publication and browser checks cover repaired service/browser contracts, with existing S1/S3/S4 and source-editor regressions plus the approved 20-scenario baseline. No new maintained scenario was added. The first live Test attempt found a real dispatch defect; the deployed follow-up passed live Codex and local-model context checks across two universes. A pending live universe switch was unverified because the reply settled first; see the completed repair plan for the exact evidence ledger.

### M3: Add reusable narrative studies for characters and other elements

- Goal: Provide an independently useful manual study library for major characters, minor characters and other narrative elements, separate from visual description templates and image metadata.
- Dependencies: none.
- Exclusions: LLM interviews, importing appearance templates as psychology, compulsory migration, general world encyclopedia, graph database, or automatic application of study changes to existing scenes.
- Delivered implementation: [issue #180 completed plan](../completed/issue-180-narrative-studies.md), six Luna sized packets. Merged through PR #197 at `00b844c7`; effort remained Medium.
- Ownership: `NarrativeStudyService` and a focused model/repository, with version-1 records at universe `NarrativeStudies/<id>/study.json`. Reuse atomic JSON and locking. Studies have stable IDs and fenced revisions; established prose, notes and questions stay separate.
- Source identity: UI/service explicitly select existing catalog entity IDs (including zero-image entities) or Minor Character collection IDs. No directory-name inference or new major-character ID registry. Missing saved sources retain the study and last-label evidence; the disposable API/browser follow-up verified unavailable-source retention during prose edits.
- Binding: optional scene-element study ID and binding revision; no copied prose or reverse binding store. Existing full-element prompt hashing and frozen job detail use a shared study-free visual projection. M3 adds no study content to Ask or render prompts. Digest equivalence remains unverified by a dedicated check.
- Acceptance and validation: the concrete plan maps #180 criteria to disposable storage/link/binding/HTTP/browser checks and approved existing Narrative, Minor Character, Character Wizard and management regressions, followed by the approved baseline. No maintained test expansion, study deletion, live inference or deployment is proposed.

### M4: Add reviewed LLM assistance for narrative character studies

- Completion, 2026-12-09: PR #198 implements the original M4 contracts and passed disposable service/HTTP/browser/queue/restart checks, the approved 20-scenario baseline, and the approved six-call real-provider Dev gate. The [completed plan](../completed/issue-181-reviewed-study-assistance.md) and [completion record](../completed/issue-181-verification-completion.md) document evidence and limits. Ollama's interview proposal was unrelated to the supplied purpose and remains unaccepted. This is a creative-quality limit, not a deployment blocker.

- Goal: Help Joe develop or refine a narrative study through bounded interviews and reviewable suggestions while retaining manual authorship and a reusable study as the source of truth.
- Dependencies: M1, M2, M3.
- M1/M2 reconciliation: M1 and M2, including the M2 repair, are on current main at M3 planning (`23aae9d8`). M2 has bounded saved/editor source/Narrative projections and per-attempt evidence; the acceptance limits remain recorded below. Neither milestone supplies study canon or apply authority. M4 should extend the delivered domain projection and M3's revision-fenced study owner with its own edit contract; the short Ask transcript and staging skill are not study canon. M3 study v1 is merged at `00b844c7`; M4 planning has rechecked its actual owner, atomic lock and revision contract.
- Exclusions: Autonomous canon generation, relationship inference from names or images, story continuity management, visual-template edits or compulsory model calls.
- Implementation plan: [completed study assistance plan](../completed/issue-181-reviewed-study-assistance.md) and [verification record](../completed/issue-181-verification-completion.md), seven single-agent Luna sized packets covering study ownership, expertise/disclosure, durable turns, routes, Ask, UI, and verification.
- Delivered ownership: `NarrativeStudyService` keeps optional assistance session state in the version-1 study record so accepted prose, review dispositions and apply receipt commit atomically. The focused assistance service uses existing `AIWorkflowService`/structured `AIJobService`; immutable attempts and archived sessions are evidence, not canon. No separate executor or cross-file apply transaction.
- Delivered shared context: explicit selected accepted study fields, saved revision/digest and a shared study-development package, with separate study-edit and read-only consultation contracts. No automatic binding-based enrichment, rejected/unanswered material as facts, image-derived psychology, or story/continuity injection. Context capacity metadata remains unavailable in the catalog; bounded preparation uses explicit application limits and local execution options without inventing a proxy API.
- Effort reassessed as Medium because atomic application, cancellation/recovery, package disclosure, context admission and browser lifetime need explicit work. No outcome or dependency changes; M4 remains optional to M5-M8.
- Acceptance and validation: disposable prepared responses for both providers, stale/late rejection, frozen Retry, resumption, selective Apply and Ask wire evidence passed. The approved baseline passed 20/20. The six-call Dev gate verified actual Codex and local-provider interview/Ask dispatch; Codex Apply passed. Ollama's proposal did not match author intent and was left pending. No maintained coverage, dependency, merge or deployment was added.
- Approval/delivery: the implementation and WP6 provider gate were approved on 2026-12-09. PR #198 merged on 2026-12-10 with head `0229741b`. This supersedes the earlier draft-review status; deployment is not established by merge.

### M5: Add story briefs and ordered narrative continuity

- Goal: Give authors and assistants a shared, editable account of story intent and what is true at each scene without changing reusable character studies or leaking later events into earlier scenes.
- Dependencies: M2, M3. These are delivered on inspected main `0ac166b9`. M4 PR #198 is merged (head `0229741b`); it remains optional and does not supply story state.
- Concrete plan: [issue 182 story continuity](../completed/issue-182-story-continuity.md). PR #204 merged on 2026-12-10, merge `063f18a5`, head `e630aa6e`; verified through the CLI during M6 planning at `9d282b95`. This supersedes the earlier draft-PR status. The completed plan retains revision-bound Test and validation history; this planning pass did not re-run those checks or establish current deployment/manual acceptance.
- Shared ownership: optional continuity v1 in the existing story record, monotonic revision, and `NarrativeContinuityService` using the Narrative repository/lock. Existing `scene_ids` remains the sole order. Stable story participants may reference reusable studies and explicitly map to scene elements; study/interpretation/anchored state remain separate.
- Projection contract: explicit story discussion, scene planning and target authoring; scene-entry anchors, latest state, explicit unknowns and viewpoint audiences. Targets receive only reviewed, assigned, opted-in visible facts, with no whole brief or biography. Legacy stories remain unchanged.
- Inspection found a second leakage path: General Chat and Narrative interviews resubmit earlier discussion. M5 retains visible transcripts with new provider-context segments on continuity scope/viewpoint/content changes. Captured snapshots and digests fence stale Apply/prompt publication without touching completed production records.
- Order/insertion/manual/source edits produce on-demand continuity review needs, preserving accepted facts and unavailable links. No candidate scans or idle continuity polling. Future-only changes must not stale earlier scene content.
- Exclusions remain full simulation, historical reconstruction, manuscript management, exhaustive world data and automatic scene rewriting. No wizard/publication transaction, new role/dependency/permanent test or deployment is proposed.
- Seven Luna sized packets cover data/atomic saves, lifecycle/review, projections, Ask isolation, Narrative capture, manual UI and integrated evidence/docs. Relative effort is proposed as Medium-large because history isolation and stale publication extend beyond the original three-packet outline; original outcomes/dependencies are unchanged.
- Acceptance uses actual serialized provider requests, disposable temporal/revision/browser/completed-image checks and the approved S1/S3/animation/full baseline. These are planned checks, not observed feature validation. No mandatory live/Test acceptance is introduced.

### M6: Build a resumable story wizard that produces editable storyboard drafts

- Goal: Turn Joe's text direction into a coherent, resumable and editable storyboard draft using studies and story context, with usable export through the existing importer even before in-app publication is added.
- Dependencies: M5. M4 remains optional.
- Delivered: [completed issue 183 plan](../completed/issue-183-story-wizard.md), approved with Go go go on 2026-12-11 and merged through [PR #209](https://github.com/Joebok/Zet/pull/209), head `046e792b`, merge `f061f7db`. Merge confirmed through the CLI during M7 planning on 2026-12-11. Deployment/manual acceptance was not reverified.
- Delivered ownership: universe-owned wizard session v1, revision-fenced manual drafts, bounded sequence/scene proposals and durable attempts, explicit selected study fields and source-story/scene context, proposal review, cancel/frozen retry, completeness checks, importer preview and deterministic portable v1 download. Existing AI continuations, instruction composition and model roles remain authoritative.
- Source contract: M6 selections are drafting context, not accepted destination study/participant bindings or typed continuity facts. M5 requires real saved scene identities; unmapped wizard scenes have no resolved temporal continuity. Accepted free-text constraints are not M5 rows.
- Format boundary: portable v1 contains visual authoring only and rejects study/continuity/review metadata. Session evidence retains those source selections and review history. M7 must explicitly map reviewed local keys to destination records; it must not infer canon from context or add unsupported export properties.
- Recorded M6 validation: approved 20-scenario baseline passed 20/20; bounded private Dev provider walkthrough covered sequence/scene acceptance and pending-request recovery after stop/start. Browser two-tab/narrow-layout presentation and live local-model behavior were not separately exercised. These are historical revision-bound results, not checks rerun in M7 planning.
- Usable stopping point: resumable editable drafts and explicit file export/import, with no direct publication, automatic reference binding, prompts, renders, image selection or existing-story mutation. Earlier proposed/pending-M6 entries below are historical and superseded by this delivery reconciliation.

### M7: Create Narrative stories from reviewed wizard drafts

- Goal: Let Joe review and publish an accepted wizard draft directly into ordinary Narrative stories, scenes, elements and subscenes, preserving the usable export/import route.
- Dependencies: merged M6, with delivered M3/M5 identity and continuity services. No new prerequisite or provider capability is needed.
- Completed plan: [issue 184 wizard publication](../completed/issue-184-wizard-publication.md), prepared at fetched `f061f7db` and approved with Go go go. [PR #211](https://github.com/Joebok/Zet/pull/211) merged as `46b96198`; #184 is closed. Rechecked during M8 planning at fetched main `4df36afa`.
- Implemented shared owner: `NarrativeStoryboardImportService` creates the same image-free Narrative records. File imports retain exact-byte digest identity; wizard publication has session-specific receipt identity, so equal exports from separate sessions produce separate stories.
- Implemented: wizard session publication pointer, explicit element Inventory/reference/study mapping choices, mapping-bound preview digest, selected-source identity/content evidence and application through existing binding services. Portable v1 and file-import identity stay compatible. Story, scene, element membership, target and binding writes have journal receipts. Selected references and studies are revalidated by captured source evidence; no catalog-wide revision is captured.
- Review: the wizard provides per-element Inventory search and study selection. Typed continuity uses reserved destination IDs and the shared `NarrativeContinuityService` validator before review persistence and again on apply. M6 context is not promoted automatically.
- Recovery: the session freezes at publication start; completed retry reopens the story; reserved-pointer reconciliation, legacy partial receipt recovery, preflight conflicts, deleted acknowledged-record guards, resume and keep-partial are implemented. Browser journeys cover full publication, concurrent tabs, reserved recovery and partial retention. Source/evidence file creation has immutable digest protection rather than per-file journal entries.
- M7 is delivered on main. The recorded final approved E2E baseline and disposable service/browser validation passed on its implementation revision. Deployment/manual Test acceptance were not reverified during M8 planning; merge evidence does not establish deployment.
- Seven sequential Luna sized packets: contracts/shared continuity validation; common image-free creation; replay/conflicts/terminal recovery; reviewed mappings and wizard admission; guarded API; review/recovery/handoff UI; integrated evidence and knowledge maintenance. Relative effort reassessed as Large because the existing importer has partial-field comparisons rather than a complete publication journal.
- Validation: disposable real-boundary materialization, fault/replay, binding/continuity, HTTP and browser checks; existing S1/S3/finishing plus approved baseline and diff checks. Planning fixture confirmed file deduplication, completed manual-edit preservation and image-free creation (2 scenes/6 targets); this does not validate unimplemented M7 behavior. No permanent scenario, dependency, model run or deployment is required.
- Exclusions: updating completed stories, autonomous matching, automatic prompt/render/layer/image work, replacement/deletion or a generic transaction framework. Source/destination and recovery policies above were approved for implementation; delivered behavior and remaining gaps are recorded in the issue plan. Original M7 outcomes remain unchanged.

### M8: Add scoped story and scene revision through reviewed proposals

- Goal: Allow directions such as 'add a scene after this one' or 'change this interaction' to create or update the intended existing Narrative records while preserving unrelated authoring and image work.
- Dependencies: merged M7; actual services and receipt fields rechecked at `4df36afa`.
- Exclusions: Destructive scene/element/image deletion, autonomous restaging/rendering, bulk image replacement, rewriting finished production records or a universal agent tool API. Deletion would require a separately reviewed scope and existing protected-image approvals.
- Concrete plan: [completed issue 185 scoped Narrative revision](../completed/issue-185-scoped-narrative-revision.md). Joe approved implementation with Go go go after partial PR #216 was merged, then explicitly approved PR #217 for ready status and merge. PR #217 merged at `d935d2ed`; original outcomes and M7 prerequisite remain unchanged.
- Delivered M7 identity is `wizard-<session_id>` plus importer-qualified `_id` keys, receipt scene IDs and wizard translation. A public complete versioned ID-map API and receipt-v2 schema were proposed but are not delivered. M8 binds actual existing destination IDs rather than names, images or guessed wizard mappings; accepted wizard publication stays frozen.
- Delivered ownership: focused revision service/repository, existing Narrative mutation/continuity owners, extracted image-free element/subscene constructors, and current AIWorkflow/AI_Proxy machinery. No generic mutation/transaction engine or new execution service. Explicit image/reference/study selections are made in the review UI and validated by their existing owners; model output cannot invent persistent source IDs.
- Implemented authority: bounded typed additive/update operations, selected field conflicts, dependent addition groups, explicit old/new review and shared scene/element effect projection. Unrelated fields merge into current records. Continuity additions use the continuity validator. Prompt review is flagged for affected new work; completed-image evidence and eligibility remain independent.
- Implemented recovery: durable accepted receipt/IDs, per-operation progress, per-story reservation during incomplete apply, explicit Resume and Keep applied work only at validated group boundaries. Repository writes/deletes serialize reservation checks; generation admission checks before snapshot/queue effects. A prepared collector result remains unreleased when the reservation blocks its write and is collected after recovery. Inventory-journal interaction and collector restart remain unverified; no blind rollback.
- Nine sequential Luna sized packets: contracts/storage; shared preparation/sources; context/AI attempts; selection preview; existing-writer coordination; apply/recovery; guarded HTTP; review/recovery UI; integrated validation/knowledge. Effort remains Large because current whole-file create receipts cannot safely replay updates over existing output.
- Validation proposal: disposable grouping/conflict/source/writer/fault/restart/HTTP/browser checks, one actual completed-image preservation case including concurrent collection, approved S1/S3/S4/finishing and final twenty-scenario baseline. Up to four bounded Dev text calls assess both providers; no render/live Narrative check, new maintained scenario, dependency or deployment is included. Synthetic checks do not establish creative quality.
- M9 remains optional and independent. Revision receipts are authoring evidence, not replacements for a completed image's captured prompt/inputs. A linked clarification was added to #186.
- Validation: disposable scene/target/element/subscene/continuity/recovery, collector deferral, reference-role effect checks, and a synthetic selected/locked candidate projection passed. The approved E2E suite printed `ok` for all twenty scenarios after stabilizing the browser cache, but the runner hung after the final line and was interrupted; no clean exit status is claimed. Revision-specific browser journeys, provider quality and catalog-backed publication hash comparison remain unverified. See [Testing](../../Docs/Testing.md#scoped-narrative-revisions-issue-185-2026-12-11).

### M9: Explain Narrative prompts using captured authoring and production evidence

- Goal: Give Ask and Narrative helpers evidence-based explanations of effective inputs and generated prompts, distinguishing recorded facts from hypotheses about image-model behavior.
- Dependencies: M2.
- Exclusions: Claiming proven image-model causation, retroactively inventing historical provenance, automatic corrections, full-library scans, continuous completed-image lineage checks or render dispatch.
- [Completed issue #186 plan](../completed/issue-186-narrative-prompt-diagnostics.md), implementation `5be5975e`, is in draft [PR #219](https://github.com/Joebok/Zet/pull/219). M2 and #205 supply actual scoped context, frozen attempts and optional current-bound image attachment; M5/M8 are merged but remain optional evidence sources rather than prerequisites.
- Proposed ownership: a focused Narrative diagnostic service composes non-recovering domain projections and captured production records. Existing prompt assembly owns future deterministic fragment attribution; existing jobs/candidates own additive version-1 evidence. Ask owns consultation, immutable attempts, bounded transport and attachments. Web controls remain on demand.
- Proposed distinctions: current/editor inputs, a deterministic bindings/constraints-only hypothetical preparation, and captured candidate evidence. Model prose has section-level origin only; missing history/pixels is unavailable. Current templates, continuity or authoring revision receipts never reconstruct an older request.
- Discovered supporting work: ordinary repository reads can recover/write; successful upscales discard their request while candidate evidence can still describe the original Draft. Use existing `revision_read`, share pure builders, and prospectively retain successful output identity/request before temporary cleanup. Do not change frozen renderer protocols or backfill creative records.
- Seven Luna sized packets: pure projection; deterministic fragments; production evidence capture; bounded diagnostics; frozen Ask consultation; on-demand UI; validation/documentation. Effort reassessed as Large within the original range. Single-agent work; no later milestone API required.
- Validation: map issue criteria to existing S1/S3/S4 and finishing plus disposable read-only, Unicode-span, transport, current-versus-captured, selected/locked-image and upscale checks. Keep existing request budgets and unchanged approved baseline. Bounded real Dev text consultations assess utility separately from synthetic contract checks; no render or live Test/deployment authorization is implied.
- Delivery: approved 20-scenario E2E baseline passed 20/20 on final revision `5be5975e`; focused Narrative prompt/retry, Python compilation, JS syntax, diagnostic profile and disposable Ask evidence checks passed. No live provider, diagnostic browser/attachment journey, journal recovery fixture, or image-byte comparison ran. The completed plan, Testing note and PR describe these limits. PR #218 overlaps the roadmap archive/status edits and needs reconciliation if it merges first.


## Milestone planning and roadmap reconciliation

The master document is `plans/active/zet-assistance-roadmap.md`. Keep one canonical roadmap, not a copy per milestone. Read the latest default-branch version and relevant pending roadmap changes before planning. Until this initial roadmap PR merges, use its published review branch. The original branch link is a review copy, not a permanent instruction to use stale content.

At the start of each selected issue:

1. Follow [planning worktree ownership](../../.github/CODEX_WORKFLOW.md#planning-worktree-ownership). Apply progress labels for actual started work, create/reuse the isolated issue worktree, and inspect current code/docs/tests. Backlog creation is not implementation pickup.
2. Reconcile completed prerequisites and their actual interfaces, evidence and limitations with this roadmap and the selected issue. Do not assume the earlier design survived implementation unchanged.
3. Write the issue plan in `plans/active/` with Luna sized packets. Establish shared ownership/interfaces before dividing packets. Identify affected docs/invariants and any approval boundaries.
4. Update this roadmap with discoveries, revised dependencies, acceptance changes and effort implications. Update only directly affected downstream issue bodies or linked clarification comments; preserve their original requested outcomes and link the rationale/evidence.
5. Seek Joe's required approval of the concrete issue plan. Material product/scope changes remain proposed and explicitly pending Joe; do not present them as accepted architecture.

During work and at handoff:

- Record accepted decisions, failed assumptions, contract/version changes and evidence as they become known, rather than waiting for the final milestone.
- Complete roadmap/affected-ticket reconciliation before delivering the milestone. Later tickets must be usable without this chat.
- Record the delivered commit/PR, validation, remaining gaps and actual usable stopping point. An implemented branch is not proof of merge or deployment.
- Keep the master roadmap active until the overall endeavor is complete or Joe explicitly supersedes it. Archive each finished milestone's own implementation plan under the normal convention; archive the master only when its tracked endeavor is complete.
- Update this file alongside the milestone changes in that milestone's isolated worktree and PR. Resolve overlapping roadmap edits from current main; do not overwrite another milestone's discoveries.

Use this discovery log structure:

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-10 | #205 implementation: shared Ask dialog and `AskContextService` | Ask answers need preserved line breaks and copy; context pixels must be chosen explicitly from selected Narrative scene/target bindings or study supporting assets, with a fresh membership/checksum check. Attachment reuses the existing frozen image snapshot contract. | M6-M9 and future shared Ask consumers | Keep response presentation and opt-in bound-image resolution in shared Ask. Do not infer images from story continuity, source text or study identity links; do not attach automatically or add a parallel store. | Implemented in #205 branch; PR review pending |
| 2026-12-08 | Initial code assessment at `45eec9fb` | Qwen/role composition, frozen requests, proposal review and storyboard import already exist | M1, M6-M8 | Extend existing owners; avoid replacement registries/executors/materializers | Baseline constraint |
| 2026-12-08 | User direction | Narrative studies must be separate from visual templates and useful for major/minor characters and other elements | M3-M8 | Separate reusable study, story interpretation, ordered state and visual authoring | Required outcome |
| 2026-12-08 | Joe's roadmap approval in the originating chat | Roadmap and milestone boundaries approved; proceed with coordination issue #177 | M1-M9 | Finalize the roadmap PR; each selected milestone still needs its own implementation plan | Roadmap approved; implementation not started |
| 2026-12-08 | Ask source inspection | HTTP local chat bypasses the file-job composer and has a short bounded context | M1-M2, M6 | Shared preparation before either transport; durable wizard session separate from short Ask | Baseline constraint |
| 2026-12-08 | Narrative request builder | Target context intentionally excludes broad intent that can leak actors/events | M2, M5-M9 | Distinct story/scene/target projections, no blanket whole-story injection | Baseline constraint |
| 2026-12-08 | Existing importer and interview apply | Create receipts exist; multi-record updates are not a transaction | M7-M8 | Reuse create recovery; design bounded recoverable revision before implementation | Design work reserved for milestone plan |
| 2026-12-08 | M1 planning at `0965f8c5`; PR #187 merged | No prerequisites are missing; current composer remains file/Qwen-specific, and Config disclosure joins all modules to the Qwen root | M1-M2, M4 | Extend existing owners and share resolved resource disclosures; five bounded packets replace the initial three-packet outline, effort remains Medium | Plan proposed; awaiting Joe's approval |
| 2026-12-08 | `AIProxyHttpService.chat`, `GeneralChatService._run/retry` | HTTP lacks shared preparation and pre-dispatch request evidence; explicit chat Retry may choose another model | M1-M2 | Propose pure preparation plus durable per-attempt evidence; preserve skill-free chat and existing Retry policy. M2 retains contextual capture and total budgeting | Plan proposed; no API delivered |
| 2026-12-08 | `NarrativeGenerationService` replay and `NarrativeProxyService.publish`; durable `AIJobRepository.request` | Saved prompt text alone does not freeze composed system guidance; assembly replaces generic interview advice | M1, M4, M6 | Propose full prepared-instruction capture/reuse, honest legacy evidence fallback and non-assembly staging adoption. Later helpers must freeze effective instructions, not only prompt text | Plan proposed; legacy provenance limit recorded for approval |
| 2026-12-08 | M1 shared interface proposal | Guidance v2 is additive; v1 native requests/protocol and already frozen guidance remain readable and unchanged | M2, M4-M9 | Confirm actual API/version at pickup; keep context projections and domain schemas outside reusable skills. Link clarification comments on #179 and #181 at plan publication | Pending M1 approval and implementation |
| 2026-12-08 | M2 pickup at `3a2ebe82`; #178 closed, PR #188 merged, implementation `ddc94a76` | M1 delivered pure preparation, guidance v2, HTTP prepare_chat and explicit staging adoption; original proposal statuses above are historical | M2, M4-M9 | Consume delivered API; preserve frozen v1 and domain authority. General profile selection/disclosure still needs extension for new expertise | M1 merged; deployment unverified |
| 2026-12-08 | `GeneralChatService._run/apply/retry`, coordinator `_general_chat` | HTTP evidence call lacks its import, evidence is turn-named, and delayed results are not retry-attempt fenced; local estimate omits prepared context/system | M2, M4, M9 | Repair affected chat evidence/fencing; budget exact preparation before dispatch, preserve selected-model Retry and prior attempts; use disposable HTTP checks | Proposed in M2; pending Joe's plan approval |
| 2026-12-08 | `NarrativeSceneService.target/references`, Narrative dirty/autosave state, SourceEditorService | Normal detail/reference paths can write; browser report context is navigation evidence, not saved/draft authority | M2, M5, M9 | Extract a pure shared domain projection; freeze explicit editor snapshots with source digests. Do not invoke saving, crop production or candidate scans from Ask | Proposed in M2; no scope/dependency change |
| 2026-12-08 | M2 concrete plan, six Luna sized packets | Add saved/editor/partial scope, per-turn immutable context and opt-in read-only consultation; no broad story retrieval, continuity or production diagnosis | M4, M5, M9 | Extend domain projections later; do not assume M2 includes study canon, ordered history or historical image attribution. Link clarification comments on #181/#182/#186. Effort remains Medium; hidden transport/pure-projection work now explicit | Plan ready for review; implementation not started |

### M2 acceptance reconciliation, 2026-12-09

Joe observed useful context questions
but stale template-source reporting and queued turns without dispatch. Read-only
inspection at deployed revision `5497e6b9` found missing direct acceptance
coverage, competing Codex waiters, incomplete draft projections, client-supplied
snapshot trust and divergent preparation/budget paths. The approved repair plan
addressed these in existing owners; direct checks confirm the worker no longer
waits alongside the coordinator. The fix was deployed to Test at `a5e08361` and
bounded real Test acceptance passed for saved/draft scopes, Narrative target
projection, both provider paths, sequential Codex turns, and post-completion
universe isolation. A live switch during a pending response was not observed
because the response settled first; the disposable held-response check covers
deterministic stale/universe fencing. Downstream M4/M5/M9 must confirm the
repaired context/attempt APIs at pickup. The original outcomes and dependencies
remain unchanged.

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-09 | M2 deployed `5497e6b9`; Joe's Test report and source/state inspection; repair `a5e08361` on Test | Context could answer questions but source reporting, exact capture/preparation, and dispatch lifetime had unresolved defects; repair passes live scoped-context and provider checks | M4/M5/M9 | Reconfirm repaired context/attempt APIs at pickup. Keep M2 scope limited to selected editor/Narrative target; board/container discovery remains out of scope | Repair implemented and Test acceptance complete; live pending-switch timing unverified |

### M3 planning reconciliation, 2026-12-09

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-09 | M3 acceptance follow-up on `codex/issue-180-narrative-studies`; see completed plan | Disposable API/browser acceptance check found and fixed study-create universe transport rejection and loss of unavailable source links during prose edits. Two elements shared one study; scene appearance stayed unchanged and saved prompt state remained ready across binding and study edits. The approved 20-scenario baseline passed again. Selected-image hashes and completed evidence bytes were not directly compared. Test deployment revision is recorded in the completed plan. | M4-M8 | Extend delivered service and ID/revision contracts. M4 owns selective study proposals; M5 adds scoped story state; M7 maps studies explicitly. No name/image inference. | Implemented; draft PR review pending |
| 2026-12-09 | `prompt_input_basis`, `NarrativeSceneService.ask_context`, generation capture | Whole element dictionaries feed some hashes and context snapshots, so binding metadata could change visual behavior if exposed indiscriminately | M4, M5, M7-M9 | M3 delivers one shared visual projection that strips only study metadata. Later context consumers must explicitly capture relevant study IDs/revisions; do not inject biographies into render inputs or rewrite completed evidence | Implemented in #180; preserve the projection contract |
| 2026-12-09 | Current main and #178/#179 closed; roadmap acceptance evidence | M1/M2 delivery supersedes the earlier proposed-only roadmap language; M3 remains independent and has no unmet prerequisite | M4, M5 | Reconcile M4 charter and linked #181/#182 clarification comments at plan publication; retain M2's documented live pending-switch timing limit | Reconciled for planning; milestone implementation still requires approval |

### M4 planning reconciliation, 2026-12-09

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-09 | M4 pickup at fetched `00b844c7`; PR #197 merged; study owner/model/repository inspected | M1-M3 are delivered; study v1 has atomic manual revision fencing, optional explicit source links and a study-free visual projection. Older M3 proposed/draft-review language is superseded by this merge evidence. | M4-M8 | Consume actual study IDs/revisions, retain M2 live pending-switch timing limitation and M3 unmeasured completed-evidence/image-byte comparisons. | Prerequisites reconciled; M4 implementation not approved |
| 2026-12-09 | M4 concrete plan; study root lock and deep-copy updates; existing AI continuations and structured jobs | Propose optional assistance v1 in the study record for one atomic prose/review/receipt apply; immutable attempts outside the hot record; reuse the existing executor and provider publication. | M5-M8 | Transcripts and pending/rejected proposals are not canon. M4 does not supply story state, a generic wizard executor or multi-record transactions. Downstream #182/#183 receive linked clarification. | Proposed; awaiting Joe's plan approval |
| 2026-12-09 | `prepare_instructions`, `PipelineControlService.llm_roles`, `AskContextService`, `GeneralChatService`, model catalog | Current profile/package disclosure is specialized; Ask lacks study context; catalog does not guarantee context capacity metadata. Shared expertise, explicit accepted-field scope and separate response contracts require bounded extensions to existing owners. | M4-M6 | Seven Luna sized packets replace the three-packet outline; effort reassessed as Medium. Preserve role overrides, frozen inputs, no silent trimming and M4's optional dependency position. No proxy/shared registry change. | Proposed; original desired outcomes unchanged |

### M4 completion discovery, 2026-12-09

| Date | Evidence | Finding | Affected milestones | Adjustment | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-09 | PR #198 candidate `fe9f6045`; current study service, router, controller and Ask sources | M4 was incomplete despite earlier focused passes: no frozen Retry, no complete admission/bounds, incomplete session concurrency/cancel behavior, UI polling/lifetime gaps and Ask context regressions. | M4; M5-M8 must not assume proposed M4 contracts are delivered | Seven Luna sized completion packets repair original contracts, retain revision-bound evidence and verify actual queue/restart/browser paths. A bounded real-provider Dev walkthrough was selected as the final gate; no Test deployment was needed. | Findings addressed by implementation and verification |
| 2026-12-09 | PR #198 final candidate and ignored `test-results/issue-181/verification-ledger.json` | The approved 20-scenario baseline passed; service, HTTP, browser, File Proxy, restart and six-call Dev provider checks passed. The local proposal was unrelated and left pending. | M5-M8 consume stable study ID/revision and explicit selected-field context; they still own their distinct story-state contracts. | Preserve the manual-authority, frozen-input, bounds, session-revision and explicit-context interfaces. Keep selected/locked completed-image integrity and broader local creative quality limitations visible. | M4 implementation complete; PR ready for review |

### M5 planning reconciliation, 2026-12-10

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-10 | Fetched main `0ac166b9`; #182 comments; #181 closed and PR #198 merged, head `0229741b`; no open PRs at inspection | M2 pure saved/editor projection and exact attempt capture, M3 study v1 and M4 selected-field snapshots are delivered. Earlier proposed/draft-only statements are historical. | M5-M9 | Use actual IDs/revisions and owners. Keep M4 optional; retain recorded M2 live pending-switch and M3 unmeasured production-byte limitations. | Prerequisites reconciled for planning |
| 2026-12-10 | `NarrativeStory`, scene create/update/copy/delete and direct storyboard importer writes | No story revision or continuity record exists. Scene elements are local IDs; copies remap them. | M6-M8 | Proposed optional continuity v1 in `story.json`, explicit story participants/scene-element mapping and revision-preserving shared mutation helpers. M7 must remap draft IDs through its existing importer; M8 still owns recoverable multi-record apply. | Proposed in M5 plan; awaiting Joe |
| 2026-12-10 | `GeneralChatService._prepare_attempt` and `narrative_prompt_service.llm_request` interview history | Filtering a new snapshot alone still exposes future/restricted facts through prior broad discussion and answers. | M5, M6, M9 | Proposed explicit purpose/viewpoint/content isolation keys and retained-transcript provider segments; freeze their exact prefix on attempts. Downstream helpers must not resubmit broader history into narrow contexts. | Proposed; no API delivered |
| 2026-12-10 | Generation prompt-basis publication and field-based interview Apply; finished-image policy | Existing field comparisons do not fence changed story knowledge. Hashing all story revisions would also stale unrelated early scenes. | M6-M9 | Proposed relevant-content digest checks for new helper Apply/publication, source evidence stored separately. Future-only edits do not change early target content; completed records/bytes/eligibility remain intact. M9 distinguishes captured v1 from current or unavailable legacy context. | Proposed; preserve original outcomes |
| 2026-12-10 | Concrete seven-packet M5 plan and validation matrix | Ordering/review, dual history isolation and exact helper capture require more work than the initial outline. Structured prose scoping still depends on correct author classification. | M5-M8 | Proposed effort Medium-large, explicit previews and conservative visible-fact eligibility. No dependency/outcome change, semantic inference engine, permanent tests or deployment. Clarification comments link this plan on #183-#186. | Plan ready for review; implementation not started |

### M6 planning reconciliation, 2026-12-10

| Date | Evidence | Finding | Affected milestones | Adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-10 | Fetched main `9d282b95`; PR #204 merged at `063f18a5`; actual study/continuity services | M1-M5 are merged. M5 supplies scoped snapshots for existing story/scene IDs, not wizard-local scenes or a draft executor. Earlier draft/proposed M5 language is historical. | M6-M8 | Consume delivered `snapshot` and explicit selected study fields; retain source diagnostics and distinguish unmapped draft scenes. No prerequisite or original outcome change. | Prerequisites reconciled; current deployment/manual acceptance not reverified |
| 2026-12-10 | `parse_storyboard`, importer preview/create receipts, external scene-storyboard skill and instruction composer | Portable v1 rejects provenance metadata; parser validity permits incomplete visual authoring. External expertise needs manifest/profile composition for in-app use. | M6-M8 | Proposed session v1 retains accepted/proposal/evidence distinctions and study/source mappings; export stays v1. Shared expertise and wizard completeness validation extend existing owners. M7 consumes explicit session provenance at publication. | Proposed in #183 plan; awaiting Joe's approval; no API delivered |
| 2026-12-10 | #183 concrete plan and continuation/job admission source | Durable review, bounded staged requests, conflicts, recovery and complete editing require eight Luna sized packets. Broad history must not enter focused refinement. | M6-M8 | Effort remains Large. Explicit sequence/scene/target actions, frozen attempts and source digests; two-provider bounded Dev evidence plus disposable real-boundary checks. Clarification comments on #184/#185 preserve their original outcomes/dependencies. | Plan ready for review; implementation not started |

### M7 planning reconciliation, 2026-12-11

| Date | Origin milestone / evidence | Discovery or decision | Affected later milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11 | Fetched main `f061f7db`; CLI confirms M6 PR #209 merged, head `046e792b`; actual wizard service/repository/contract | M1-M6 are delivered on main. M6 retains source context and accepted visual drafts but has no destination binding map or accepted typed continuity. | M7-M8 | Consume delivered v1 session APIs; explicitly review destination study/participant/fact mapping. Never infer acceptance from drafting context, free-text constraints, names or images. Correct stale M6 pending-approval status. | Prerequisite delivery reconciled; deployment/manual acceptance not reverified |
| 2026-12-11 | Importer source and disposable actual-repository file round trip, 2 scenes/6 targets | File imports own exact-byte identity and complete retries preserve manual edits. Incomplete recovery has selected-field checks rather than complete operation evidence; raw-byte identity would conflate equal exports from different wizard sessions. | M7-M8 | Proposed one importer create executor with distinct file/session adapters, receipt v2, immutable source and qualified ID map, pre/post step checks, legacy compatibility and conservative conflicts. M8 must still design scoped update recovery; this is create-only. | Proposed in issue 184 plan; awaiting approval |
| 2026-12-11 | Wizard mutators/collectors, Inventory/study/continuity owners and current JSON UI | Publication crosses independent locks/files and needs explicit admission plus accepted-versus-context review. No delivered transaction or automatic continuity transfer exists. | M7-M8 | Proposed freeze-at-start, one destination/session, optional reviewed mappings, keep-partial terminal choice and seven bounded packets; effort reassessed as Large. Clarify #185 before plan approval; original outcomes/dependencies preserved. | Plan ready for review; implementation not started |


### M8 planning reconciliation, 2026-12-11 local time (2026-12-12 UTC)

| Date | Origin milestone / evidence | Discovery or decision | Affected milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11 | Fetched main `4df36afa`; CLI #184 closed and PR #211 merged at `46b96198`; actual importer/wizard/continuity source | M1-M7 are delivered; draft-review roadmap text and proposed receipt-v2/public ID-map interfaces do not describe actual delivery. M7 owns create/reopen, not existing-story mutation. | M8; M9 evidence interpretation | Use actual destination IDs and receipt contracts; preserve file/session identity and immutable published wizard. Deployment and manual acceptance remain unverified here. | Prerequisites reconciled; M8 planning only |
| 2026-12-11 | `apply_interview`, `NarrativeRepository`, importer `_journaled_repo_write`, generation/reference/assembly writers and `workflow_lock_journal` | Field comparisons exist, but multi-file update intent and writer coordination do not. Full-file create digests would conflict with unrelated edits and completed job output. | M8 | Propose field/list/row conflict units, grouped read/write sets, current-record merge, durable intent and per-story authoring reservation only during partial apply. Reuse shared pure builders/validators; retain production-safe collection and finished-image controls. | Proposed in #185 plan; Joe's approval required |
| 2026-12-11 | Concrete nine-packet plan and approved test assertions | Structural recovery, shared impacts and ordinary writer/collector compatibility require dedicated bounded packets. Existing S1/S3/S4/finishing do not prove the new recovery contract. | M8; M9 remains optional | Effort remains Large; add disposable actual-boundary fault/browser/transport and finished-image checks, final approved baseline, and bounded Dev text evidence. Clarify current revision receipts versus frozen production evidence on #186; preserve all original milestone outcomes. | Plan ready for review; implementation not started |

### M8 implementation reconciliation, 2026-12-11 local time (2026-12-12 UTC)

| Date | Origin milestone / evidence | Discovery or decision | Affected milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11 | Completion branch `codex/issue-185-completion`; source review, disposable revision and collector checks, synthetic candidate hash check and approved E2E output | Revision service supports story/scene/target scope, ordered scene and image-free element/subscene additions, continuity facts, explicit review-time source selections, field merge, impact projection, active reservation and recovery. Twenty baseline scenarios printed `ok`; runner teardown did not return a clean status. | M8; M9 evidence interpretation | Keep M9 independent. Document revision receipts as authoring evidence and preserve finished production snapshots. Do not claim provider quality or catalog-backed Inventory publication hash comparison. PR #217 merged as `d935d2ed`; no deployment was performed. | M8 implementation merged; stated validation limits remain |

### M9 planning reconciliation, 2026-12-11 local time

| Date | Origin milestone / evidence | Discovery or decision | Affected milestones | Required adjustment / approval | Status |
| --- | --- | --- | --- | --- | --- |
| 2026-12-11 | Fetched main `d935d2ed`; #179 closed; actual Ask/#205 and M5/M8 code; pending PR #218 diff | M1-M8 are merged. M2 supplies bounded, digest-checked context and frozen provider attempts; #205 adds opt-in current-bound image choices. M8 receipts record authoring, not finished-image production. Pending archive/status changes remain in PR #218. | M9; coordination #177 | Consume delivered owners, keep M2 as the only prerequisite, preserve M8 validation limits and reconcile pending roadmap overlap at delivery. No downstream milestone currently depends on M9. | Prerequisites reconciled for planning; deployment not reverified |
| 2026-12-11 | `NarrativeRepository.read/revision_read`, `ask_context`, `target/references`, prompt assembly and upscale cleanup | Normal reads may persist recovery; exact fragment attribution is absent; upscale can leave original-Draft request metadata attached to newer pixels. Existing character source-map readers have a different domain contract. | M9; future diagnostic consumers | Propose shared pure record projection and assembly builders, additive prospective prompt spans/successful-output evidence, and an on-demand bounded domain reader. Legacy attribution/output history stays unavailable. No source replay or backfill. | Proposed in #186 plan; Joe's approval required |
| 2026-12-11 | Concrete seven-packet plan and approved E2E assertions | Current/captured separation, optional pixels and prepared-request bounds needed more work than surrounding Narrative scenarios exercise. | M9 | Reassess effort as Large within original range; retain current limits, use bounded disposable checks and record uncovered browser/provider/pixel verification. Clarify coordination #177 and #186; no downstream issue rewrite required. | Plan approved; implemented in draft PR #219 |
| 2026-12-11 | Issue #186 implementation `5be5975e`, full approved E2E baseline, focused Narrative and disposable Ask/profile checks | Captured section spans, candidate input markers, future output hashes and upscale requests now feed read-only Ask diagnostics. Current UI has saved-current/candidate views; editor offer is accepted server-side. Hypothetical preparation, real provider quality, manual browser attachment, pending-journal fixture and direct image-byte comparison remain unverified. | M9; no current downstream milestone | Preserve these verification limits in review; PR #218's open roadmap archive still overlaps and must retain both M8 and M9 records. Deployment is not implied. | Implementation ready for review; no Test deployment |

### Final integration discovery, 2026-12-11

All nine tickets are closed at main 78754400 after #218 and #219. The parent
remains open for [integrated acceptance](issue-177-final-acceptance.md).
M6 browser decisions fetch the latest attempt before resolving, despite service
guards. Verify stale-tab behavior before trusting M7 publication. M1-M9 need
one connected walkthrough including M9 attachments and completed evidence.
Joe's approval is pending. No downstream milestone scope changes proposed.

## Invariants, budget and approval boundaries

- Every milestone ends with a fully functioning Zet, including when later tickets are never implemented. No stub UI, unimplemented API, compulsory migration or disabled existing path is an acceptable stopping point.
- New capabilities should be usable when their milestone ships. Backward-compatible optional records are preferable to a coordinated all-at-once cutover.
- Reuse current service construction, universe binding, locks, schemas and domain-owned persistence. Keep reusable logic out of routes/browser controllers.
- All model work goes through AI_Proxy. No new production dependency, proxy/shared registry/config change, direct local-model call or replacement execution framework is implied.
- Freeze the selected instructions, model, context and request evidence. Replayed work retains its original basis; late answers cannot overwrite newer accepted state.
- Current prompt freshness governs new render admission. Completed-image prompts/inputs remain production records; source differences are FYIs, never new lock/selection blockers. Preserve ordered image bindings, ownership, attempt fencing, harvest receipts and locked bytes.
- No automatic dispatch, image selection/locking or destructive action is authorized by the roadmap. M8 excludes deletion; any later destructive scope must follow protected-image previews and explicit approvals.
- Keep `ZET_WORKER_MODE=1`. Isolated dev usage follows [DEV_ENVIRONMENT](../../Docs/DEV_ENVIRONMENT.md); live/test sources stay read-only. No downtime renders or scheduled video exports in dev. Merge and deployment require their established separate authorization.
- Do not turn token budget control into silent content loss. Bound each request, expose context limitations, and allow focused refinement rather than full-story regeneration.
- Shared prompt files reduce maintenance duplication, not necessarily inference cost. Record model quality, latency and request size only when measured; structural correctness does not establish creative usefulness.

## Validation and documentation

Each milestone plan must inspect [Testing](../../Docs/Testing.md), map its changed behavior to the actual existing scenario assertions, and name uncovered contracts. The approved baseline is `npm run test:e2e`; `git diff --check` is required. Run the smallest sufficient checks during work and the required baseline at code delivery under the normal issue workflow.

New maintained tests/scenarios or materially expanded coverage require Joe's explicit approval. Prefer disposable prepared-response/service/browser checks for new contracts where existing scenarios are insufficient. Do not claim synthetic replies establish model adherence, story quality, image quality or latency. Use the authorized isolated dev environment for deliberate real-provider evaluation if needed; the separately invoked live Narrative check and Test/Production operations retain their explicit approval boundaries.

Update only affected docs, including LLM roles, Narrative, data model, invariants and the code map when ownership or significant entry points change. Add an ADR for a significant durable design decision. The [index](../../Docs/INDEX.md) and [code map](../../Docs/CODE_MAP.md#current-maintenance-routes) are navigation aids; authoritative source/tests settle current behavior.

## Organization progress and observed validation

- [x] Inspect the existing role/skill, Ask, Narrative proposal, model and storyboard-import owners.
- [x] Establish the shared architecture, study boundaries and milestone stopping points.
- [x] Publish nine linked milestone issues with native sub-issue and blocked-by relationships.
- [x] Publish this roadmap for review and link it from the knowledge index.
- [x] Record documentation checks and the final coordination handoff.
- [x] Record Joe's roadmap approval and finalize the coordination PR for review.

Observed checks on 2026-12-08: 19 local document links resolved; all nine milestone charters and issue links were present; the dependency graph was acyclic; nine native sub-issue links and ten blocked-by relationships were created successfully. The first staged diff check found an extra EOF blank line; it was corrected and `git diff --cached --check` passed. The roadmap was committed and pushed for review in draft PR #187. No milestone carries `codex-ready`.

No feature code, tests, library data, live inference, rendering, merge or deployment was performed during roadmap preparation. Documentation validation must not be reported as validation of the future milestones.

### Final integration implementation, 2026-12-11

Wizard actions now use the draft revision and attempt shown in the tab.
Publication uses the saved source review, which lets the existing server
guard catch a changed source. The Last Ferry passed a disposable study,
draft, publication, scoped revision and image explanation journey. The
approved regression suite passed 20/20. See [acceptance evidence and gaps](issue-177-final-acceptance.md#implementation-and-isolated-checks-2026-12-11).
Human review remains open.
