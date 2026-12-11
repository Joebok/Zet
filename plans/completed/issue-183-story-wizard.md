# Issue 183: Resumable, editable storyboard wizard

Status: implementation complete; draft PR #209 is open for review.
Related issue: [#183](https://github.com/Joebok/Zet/issues/183), M6 of the [assistance roadmap](zet-assistance-roadmap.md).
Prepared: 2026-12-10. Inspected baseline: fetched `origin/main`, `9d282b95`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-183/Zet`.
Branch: `codex/issue-183-story-wizard`.
Authority: Joe approved the plan with "Go go go" on 2026-12-11. The eight Luna sized packets below are sequential responsibilities, not delegation authorization. Merge and deployment remain separate decisions.

## Goal and usable stopping point

Turn a text brief into an ordered, editable storyboard with backdrops, scene elements, interaction groups and assembly direction. Save and resume independently of the browser or provider. Review AI suggestions explicitly, refine one accepted scope without replacing unrelated work, and download a version-1 storyboard that the existing Import storyboard preview accepts.

The wizard is useful without M7. Its export creates no Narrative records or image work. Existing manual authoring, external storyboard authoring and import remain available. Direct publication, automatic Inventory binding, prompt generation, rendering, selection, locks and existing-story mutation belong outside M6.

## Verified current behavior

- `narrative_storyboard_format.py:parse_storyboard` owns strict version-1 validation: unknown properties reject, scene/group/element keys are local, group membership must resolve, limits are 2 MB and 100 scenes with 100 elements/groups per scene. It accepts incomplete authoring text and empty backdrop/assembly objects, so parser validity alone does not establish a complete visual draft.
- `NarrativeStoryboardImportService.preview` provides parsed structure, reference-gap warnings and exact-byte digest identity. `import_storyboard` owns deterministic create receipts and interrupted-import recovery. Neither supports study/continuity metadata in the portable file. Preview can be reused without invoking import.
- `Config/LLM_Skills/scene-storyboard/SKILL.md` owns visual-beat decomposition, coordinated interaction grouping and relative assembly staging. It is currently an external authoring skill, not a registered model task package. `llm_skill_service.prepare_instructions` requires package manifests and explicitly admitted task profiles.
- M5 #182 is merged through PR #204, merge `063f18a5`; optional M4 #181 is merged through #198. `NarrativeContinuityService.snapshot(story_id, purpose, scene_id=..., participant_ids=...)` supplies revisioned discussion/planning/target projections for existing Narrative identities. `scene_ids` owns order. Narrow scene snapshots with outstanding review suppress facts. These APIs do not resolve continuity for wizard-local scene keys.
- `NarrativeStudyService.context_snapshot` supplies explicitly selected established fields and revision. Studies are separate sources; interview answers, pending/rejected proposals and Ask transcripts are not established facts. M4 assistance version 2 is a domain-specific review session, not a reusable wizard executor.
- `AIWorkflowService` registers owner/method continuations, recovers waiting work and fences cancellation. `NarrativeStudyAssistanceService` demonstrates durable request envelopes, attempt IDs, admission locks and `jobs.generate_json` through AI_Proxy. Reuse this infrastructure rather than cloning an executor or making browser-held requests.
- `ZetApp` constructs universe-bound services. `narrative_router.py` and `narrative.js` own the existing storyboard entry/import actions. Approved S1/S3 cover nearby authoring/production; Character/Costume Wizard scenarios cover their own domains. No approved scenario covers storyboard wizard review, export, or its restart/conflict contracts.

## Desired operator flow

1. Open Story wizard from Narrative Scenes, create a draft, enter title/brief and accepted constraints, and optionally select study fields or an existing story context source. Resume saved drafts from a universe-local list.
2. Preview the exact selected context and model. Ask for a proposed ordered scene sequence. A response either asks up to three material questions or proposes beats with assumptions and missing references. Answers remain discussion evidence until explicitly promoted to accepted choices.
3. Review/edit/accept the sequence. Each beat is one visual moment. Generate one selected scene's details per explicit action, then review its elements, backdrop, coordinated groups and assembly instructions. This staged flow is deliberate: it avoids one huge whole-story request and provides usable progress after each accepted scene.
4. Edit all supported storyboard fields manually, including scene order, scene/element/group titles and direction, group membership and visual overrides. Refine a selected scene or one backdrop/group/assembly scope with direction. Accept or reject the resulting proposal; unrelated scopes stay byte-equivalent in the accepted draft.
5. Save/reopen at any stage. Validate completeness, inspect an ordered breakdown and reference gaps, and export the exact reviewed JSON. Open the existing Import storyboard action to select that file. Export and wizard preview do not invoke import.

## Architecture and contracts decided before packets

### Ownership and persistence

Add focused `NarrativeStoryWizardService`, `NarrativeStoryWizardRepository` and `narrative_story_wizard_contract.py`. The service owns session actions, review, context capture and export; the contract module owns wizard-specific validation and proposal operations, reusing the portable parser. Register one service on `ZetApp` and one continuation owner in `AIWorkflowService`. Reuse atomic-file and file-lock utilities. Do not generalize existing study/costume services into a universal wizard framework.

Store universe-owned records under `<universe library>/NarrativeStoryWizards/<uuid>/session.json`, with immutable `attempts/<uuid>/request.json` and `result.json`. Validate IDs, path confinement, universe and version on every read/write. Session v1 contains identity, timestamps, monotonic revision, title/brief, accepted choices/constraints, open questions, accepted sequence/draft, explicit study/source mappings, pending proposal/dispositions, active attempt summary and apply receipts. Accepted creative state, discussion and attempt evidence are separate fields. All session transitions use one lock and atomic record write; do not make acceptance depend on a transaction across session and evidence files. Write immutable evidence first, then activate its pointer; unreferenced evidence has no authority.

Maintain stable wizard-local scene, element and group keys across edits/refinement. They are never Inventory or Narrative record IDs. New keys are service-issued; model-local suggestion keys are mapped and checked. Preserve accepted provenance separately, including selected study ID/revision/fields and optional source story/scene IDs, captured content/digest and acceptance revision. M7 can later consume the accepted session and exact export digest without retrofitting canon from transcript history.

### Draft, proposals and acceptance

Keep incomplete drafts saveable with diagnostics. A sequence can contain undeveloped beats; it is not exportable until every accepted scene is complete. Derive completeness from explicit accepted fields, not a persisted magic ready flag. Require a nonempty title and intent per scene, at least one element, backdrop narrative, assembly staging, and nonempty narrative/staging for each group. Each visible subject/prop must have a group membership; environments can be described through the backdrop. Flag missing appearance/reference information as inspectable gaps rather than inventing it. Unsupported types/fields, duplicate keys, dangling membership and invalid visual overrides reject before acceptance/export. Extract the existing visual-override check from `NarrativeSceneService._validate_target` into a pure function in that existing domain module and call it from both owners; do not copy its allowed-field policy or require a fake persisted target.

Proposals have server-issued IDs, base session revision/content digest, source evidence and a declared scope: sequence, scene, backdrop, group or assembly. Sequence acceptance is atomic for its order/new beats; changing an existing sequence must retain scene keys and explicitly preview affected developed scenes. It must not silently remove or overwrite their content. Scene replacement is one dependent unit, covering elements and memberships together; a group/target refinement changes only its admitted fields. No arbitrary JSON Patch or model-chosen file/record path. Individual prose edits remain manual; independent proposal units may be accepted separately only when dependencies validate. Acceptance requires current session revision, proposal/attempt identity and an idempotency key. Repeated acceptance returns its receipt; stale acceptance rejects without overwriting local/manual work.

Accepted constraints are supplied verbatim as governing input. Proposed assumptions stay pending until accepted, answered or rejected. Rejected suggestion text is never replayed as a fact; it may be included only in a labeled, bounded exclusions section when Joe explicitly wants that negative direction retained. The service enforces structural scope/identity, while Joe reviews semantic fidelity, coordinated action and incompatible moments. Do not claim automated semantic correctness.

### Studies and continuity

Use only explicit selections. Initial sequence drafting may capture a visibly labeled author-level `story_discussion` snapshot from an optional existing story. A selected wizard scene may explicitly map to an existing source scene and request `scene_planning`; preserve its review-needed diagnostics and do not silently substitute broad context. Use participant filters and study field selection through the delivered owners. Reject unavailable/foreign sources for new model capture with a visible resolution action; retain already accepted draft text and frozen provenance.

Wizard-local scenes have no M5 record IDs. Do not fabricate temporary Narrative records or add a second ordered continuity engine. For scenes without an explicit source-scene mapping, send only explicitly selected studies plus accepted wizard constraints relevant to that scene; show that no source continuity was resolved. Accepted scene-specific constraints stay keyed to that scene. New story facts are authored draft choices, not writes to source studies or story continuity.

Construct every request from accepted state and its current explicit context selection. A focused refinement includes its selected scope, membership dependencies and applicable constraints, never the previous broad provider conversation, rejected output, or unrelated future scenes. Study/story changes during a pending request preserve its evidence but stale acceptance; Refresh context starts a new explicit attempt. Frozen Retry retains the original request and may still require re-review against changed sources. M5 remains the authority for source-state projection and later publication binding.

### Model expertise, bounds and execution

Register text-only `narrative_story_wizard`, inheriting `ai_narrative_scene_model`, with Codex/Ollama support and a `storyboard-draft-v1` profile. Extend existing role/package disclosure. Extract shared visual decomposition/staging guidance within the existing scene-storyboard resource package; retain its external authoring/delivery wrapper and version-1 reference. In-app output/authority schemas remain task-specific. Do not attach image-prompt/Qwen guidance to story decomposition or introduce conflicting rules.

Each explicit Generate/Answer/Refine action admits at most one provider call, questions or one proposal stage. No autonomous batch, repair loop, timed work, implicit resubmission or automatic Retry. Proposed M6 bounds: 24 accepted scenes, 32 elements/groups per scene, 8 selected studies, 3 questions per response, 8 question rounds per drafting/refinement operation and 2 explicit retries per operation. Session creative payload cap 2 MiB; each prepared request and result cap 96 KiB; brief/direction/answer cap 8 KiB each. Immutable attempt evidence is outside the hot session; UI history is paged and requests never replay it wholesale. The portable v1 parser's larger limits remain unchanged for external files.

Use model catalog text-capability validation and shared role resolution. Freeze full model/system/prompt/schema/options/guidance hashes and source snapshots before activating an attempt. Apply a conservative UTF-8 byte-based context estimate including prepared instructions, schema, framing, reserved output and safety margin, following existing GeneralChat admission practice. Local requests use an 8192-token context with 2048 output and 1024 safety reserve; an over-budget request fails before queue publication with a scope-reduction action. Byte caps alone are not token admission. Do not silently truncate or claim the catalog guarantees model capacity. Codex uses the same bounded schema/input checks and provider defaults. Bound checks may require selecting fewer fields or refining a smaller target; widening defaults needs recorded evidence and plan reconciliation.

Use `AIWorkflowService` plus existing `jobs.generate_json` for both providers; register the owner, continuation resolver, job attribution and publication-admission guard through existing extension points. Cancellation targets only that session/attempt. Session/attempt/revision checks run before publication and before result commit. Persist malformed/failed/stale results as evidence, without mutating accepted state. Resume must recover a request saved before submission, reuse deterministic work identity after a crash, and avoid duplicate provider publication. `AIPending` retains normal continuation semantics. Retry creates a new attempt with the frozen envelope, never recomposes current templates/context.

### HTTP and browser boundary

Add a focused router mounted under `/api/narrative/story-wizards`, with guarded list/create/detail/save, context preview, generate/answer/refine, accept/reject, cancel/retry, validation/preview and download actions. These are proposed interfaces, not existing APIs. Every mutation carries universe/session revision plus applicable proposal/attempt identity. Detail returns compact summaries; separate evidence detail is on demand. Download requires the current revision and validation digest and returns a deterministic UTF-8 v1 artifact; preview and download use identical bytes. Repeated exports of unchanged accepted content have identical digests, preserving importer exact-byte identity.

Use a focused `narrative_story_wizard.js` controller and template, with a small entry-point change in Narrative. Follow the existing universe transport, action feedback and navigation disposal patterns. Preserve unsaved fields on errors/conflicts; distinguish unsaved, saved, proposed and accepted state. Poll compact active progress only while visible; refresh detail when settled, on entry/tab return and explicit actions. No idle source scans, candidate scans or completed-image checks. No Publish or render placeholders for later milestones.

## Implementation packets

### WP1 - Durable session and manual draft contract

- Dependencies: none.
- Files/interfaces: new contract module, repository and service above; `zet/app.py` construction; the narrow shared visual-override extraction in `narrative_scene_service.py`.
- Work: implement versioned storage, IDs, locks, revisions, accepted/draft/evidence separation, saveable incomplete states, stable-key mutations and limits. Locate/reuse Narrative visual-override validation. No model dispatch in this packet.
- Acceptance: create/save/reload two universe-isolated drafts; order and membership edits preserve IDs; invalid/foreign/stale writes reject; accepted choices survive restart and pending evidence cannot become accepted state.
- Validation: disposable `test-results/issue-183/check-session.py` through actual repository/service using temporary roots and before/after hashes.
- Status: complete; service boundary and manual draft contract are implemented.

### WP2 - Shared storyboard expertise and proposal validation

- Dependencies: WP1.
- Files/interfaces: contract module; `Config/LLM_Skills/scene-storyboard/` wrapper/shared resource/manifest; `llm_role_service.py`, `llm_skill_service.py`, existing Config disclosure owner `pipeline_control_service.py` if needed.
- Work: register role/profile, compose shared expertise, define sequence/scene/target response schemas and scoped proposal validation. Reuse parser for portable data; enforce wizard completeness separately. Server-map new keys and reject unsupported scopes/memberships.
- Acceptance: external skill still describes valid v1 output; both provider preparations disclose identical expertise provenance; responses cannot invent persistent IDs, replace unrelated fields, mix question/proposal stages or accept incomplete dependent structures.
- Validation: disposable `check-contracts.py`, actual `prepare_instructions` envelopes and malformed/prepared-response cases. No permanent test expansion.
- Status: complete; registered role/profile and shared expertise are in place.

### WP3 - Explicit source context and bounded request preparation

- Dependencies: WP1-WP2.
- Files/interfaces: wizard service; existing study `context_snapshot`, continuity `snapshot`, model catalog and role resolver reused.
- Work: explicit source selection/mappings, exact preview, source digests, narrow refinement input, accepted constraints and request admission. Preserve source owners; no change to their persistence schemas or temporal algorithm.
- Acceptance: captured requests include only selected study fields and appropriate source scope. Early-scene refinement excludes broad history, future-scene/rejected sentinel prose and unselected studies. New local keys never reach M5 as saved IDs. Over-budget and unavailable-source requests publish nothing.
- Validation: disposable `check-context.py` against real source services, serialized requests for both providers, pending source edits, review-needed/missing links and file-hash read-only checks.
- Status: complete; explicit sources and scoped previews are implemented.

### WP4 - Durable execution, questions, recovery and review acceptance

- Dependencies: WP1-WP3.
- Files/interfaces: wizard service; `ai_workflow_service.py`, existing `ai_job_service.py` admission extension point and coordinator/activity attribution only where required.
- Work: frozen attempts, one-call transitions, normal File Proxy continuation/collection, answer rounds, scoped cancellation, bounded frozen Retry, stale-result fencing, selective dependent-unit accept/reject and idempotent receipts. Keep accepted state editable during work; edits invalidate pending acceptance.
- Acceptance: queue request/collect, process restart before/after submission, duplicate callbacks, explicit Retry, cancellation and manual/source edits preserve accepted state and avoid duplicate publication. One operation cannot cancel another session or universe.
- Validation: disposable `check-lifecycle.py` using actual workflow/job/publish/collect boundaries and prepared answers, replacing only provider responses. Verify persisted requests rather than stubbing request preparation or the continuation owner.
- Status: complete for durable collection: a bounded Dev request was stopped while pending, then resumed on restart with the same attempt ID and reached review. Broader generic worker failure cases remain outside this feature check.

### WP5 - Manual wizard workspace and resume

- Dependencies: WP1; integrate WP2-WP4 actions in WP6.
- Files/interfaces: new `zet/web/narrative_story_wizard_router.py`, controller/template; router/page registration in existing web app; `narrative.js` entry link; focused `narrative.css` rules.
- Work: list/new/resume, brief/constraint/question editing, study/source selection, ordered beat/scene/element/group/target editors, explicit saves, diagnostics and stale-revision recovery. Keep business logic in the service.
- Acceptance: an entirely manual draft can be saved/reopened and completed without AI. User can edit every supported v1 field; order/membership edits are coherent; conflicts retain editor text; navigation/universe changes discard late responses. Desktop and 600px controls remain usable.
- Validation: disposable `browser-manual.mjs` through real scoped API/storage; keyboard/error/conflict/navigation checks and visually inspected screenshots; changed JS syntax checks.
- Status: implementation complete; create/save/preview/download and saved-draft/request resume pass, including a Dev stop/start. Browser conflict, two-tab and narrow-layout checks remain unverified; revision fencing passed at the service boundary. The controller stayed in the existing Narrative dashboard module rather than adding a separate controller file, keeping navigation disposal and transport ownership together.

### WP6 - Generation and focused proposal review UI

- Dependencies: WP3-WP5.
- Files/interfaces: focused wizard router/controller/template; existing model-selection UI reused.
- Work: visible exact context/model, sequence proposal/questions, scene detail/refinement actions, old/new review with assumptions/gaps, accept/reject/cancel/retry, bounded active progress and lifecycle disposal.
- Acceptance: text brief leads to accepted sequence and developed scenes; refining one group preserves other fields; rejected ideas never become facts; answer/accept distinctions are clear; refresh/resume works with pending/failed/stale work. No idle polling or hidden generation.
- Validation: disposable `browser-review.mjs` with actual API/workflow and prepared provider answers, held replies, two tabs and universe navigation; inspect desktop/narrow screenshots and browser errors.
- Status: implementation complete; bounded Dev sequence and scene proposals were reviewed and accepted, with the scene schema corrected from observed provider failures. Browser lifecycle checks remain unverified.

### WP7 - Complete validation, preview and compatible export

- Dependencies: WP2, WP5-WP6.
- Files/interfaces: wizard service/router/controller; `parse_storyboard` and importer `preview` reused without changing v1 schema/import behavior.
- Work: complete-draft diagnostics, deterministic serialization, revision/digest-fenced preview/download and explicit metadata-loss disclosure. Keep selected study/continuity provenance in the session. Provide clear instructions to the existing file picker; no in-app publication endpoint.
- Acceptance: same accepted draft exports identical bytes; incomplete/unsupported/stale content cannot export. Existing parser and preview accept the artifact. Separate explicit import in a disposable fixture creates expected ordered scenes/memberships without jobs. Export itself writes no Narrative records and performs no import.
- Validation: disposable `check-export.py` and `browser-export.mjs`; hash session/source/Narrative files before and after preview/export; round-trip through actual parser/preview/import in isolated storage, including repeated identical file import. Record that links/review history are retained only by the wizard session.
- Status: implementation complete; parser/preview/import round trip and completeness-gated preview pass. The operator guide discloses metadata excluded from v1 export. Browser stale-export and disclosure checks remain unverified.

### WP8 - Integrated evidence, documentation and delivery

- Dependencies: WP1-WP7.
- Files/interfaces: affected `Docs/COMPONENTS/NARRATIVE.md`, `AI_JOBS.md`, `LLM_ROLES.md`, `Docs/DATA_MODEL.md`, `INVARIANTS.md`, `CODE_MAP.md`, new wizard operator guide and focused ADR; this plan/master roadmap. Update Testing only with observed evidence.
- Work: close acceptance gaps, run approved regressions serially, fix failures, record candidate SHA/results/limits and reconcile M7/M8 contracts with linked issue comments. Finish/archive this milestone plan only; master remains active. Commit/push and draft PR after implementation approval, preserving merge/deployment gates.
- Acceptance: all original #183 outcomes have observed evidence or explicit blockers; stopping point is fully usable without M7; no new dependency, maintained scenario, production edit or later-milestone stub.
- Validation: focused existing tests, full `npm.cmd run test:e2e`, `git diff --check`, affected Python AST/JS syntax and Markdown link checks; final diff review.
- Status: complete; operator/component docs, code map, data model, testing evidence, invariant and ADR are updated. Commit `7f574f0f` is pushed, draft PR #209 is open, and #183 carries `in-progress` plus `needs-review`. Merge and deployment remain separate decisions.

## Validation strategy and limits

During implementation use the documented issue workspace/fixture preparation with `ZET_WORKER_MODE=1`, isolated libraries/queues and serial tests. `C:/Python314/python.exe` was verified as Python 3.14.6 for planning; verify and use the prepared worktree Python 3 for implementation checks. Do not load root production config.

| Contract | Required disposable evidence | Approved regression and gap |
| --- | --- | --- |
| Accepted choices versus discussion/proposals | Real session save/reload, selective acceptance, reject, idempotent receipt and manual conflicts | S1 authoring save/reload is adjacent; no wizard coverage |
| Source selection and refinement scope | Exact provider envelopes, study revision and M5 purpose, no future/rejected sentinel leakage | Existing scenarios do not establish these new scopes |
| Durable bounded jobs | Real queue publication/collection, restart/frozen Retry, malformed/stale/cancel fencing | Unified queue and existing Wizard tasks are infrastructure regressions, not proof of M6 |
| Draft structure/completeness | Sequence order, coordinated-group membership, invalid keys and all editable fields; manual review of visual moments | Parser proves schema only; prepared replies do not prove creative quality |
| Portable stopping point | Actual browser download, byte-stable parser/preview and separate fixture import | S1/S3 cover ordinary Narrative records, not new export |
| Isolation and image integrity | Source/Narrative file hash comparisons, including one existing selected/locked candidate's bytes and frozen production record | Existing production/finishing regressions are adjacent; export must never touch them |
| UI lifetime | Real routes/storage, two-tab conflicts, hidden/visible polling, tab return and universe/navigation races, inspected screenshots | Disposable checks required; no permanent scenario proposed |

Focused regression command: `npm.cmd run test:e2e -- fast.spec.mjs workflow-character-wizard.spec.mjs workflow-costume-wizard.spec.mjs workflow-narrative-finishing.spec.mjs`. Final baseline: `npm.cmd run test:e2e`, all twenty approved scenarios, followed by `git diff --check`. These are planned commands, not results from planning.

Include one bounded real-provider Dev acceptance walkthrough through AI_Proxy after prepared checks: a short two-scene brief with explicit study/continuity selection, sequence review, scene development, a question or focused refinement, reject/accept, resume and export. At most eight provider calls total across Codex/Ollama, no image renders or automatic repair. Record actual input/output fidelity and unusable suggestions rather than treating valid JSON as quality evidence. Authorized Dev use permits this gate without Test deployment; if the provider/catalog is unavailable, report a blocker or seek Joe's decision to waive it. No Test/live Narrative check or deployment is required by this plan. Keep M2's older live pending-switch timing and M3's unmeasured evidence comparisons as historical limitations; record M6 evidence independently.

## Risks, trade-offs and downstream impact

- Large effort remains Large, now eight bounded packets. Complete editor coverage, durable review, both provider-preparation paths and a bounded real-provider recovery walkthrough explain the expansion from the issue's three suggested responsibility groups. No additional milestone outcome is introduced.
- Version 1 cannot transport study bindings or continuity. Export includes visual authoring only; its UI/docs must disclose this. M7 must map accepted session provenance through a separately planned publication contract, rather than adding unsupported file properties or recovering links by name. No format extension is proposed here.
- M5 requires saved scene identities and review. Explicit source-scene mapping avoids a duplicate state resolver, but drafts without that mapping cannot claim resolved temporal continuity. Automatic continuity inference would require a product/architecture decision outside this plan.
- Small provider windows mean some drafts need fewer selected fields or smaller refinements. The staged sequence/scene flow is the supported stopping point, not autonomous whole-story production. Bound increases must be justified by actual serialized request evidence.
- Creative prose can contradict intent despite valid schema. Human review and a real Dev gate establish representative usefulness, not universal model reliability or semantic spoiler detection.
- Implementation approval authorizes the stated code, disposable validation, bounded Dev gate, documentation and draft delivery. Permanent tests, new dependencies, material product/scope changes, merge and Test/Production deployment retain their separate gates.

## Progress and observed planning validation

- 2026-12-10: read original #183 and all comments, workflow, roadmap, relevant current code and approved test inventory. Applied `in-progress` through successful CLI command; no board read-back or Action polling.
- Created and attached this feature worktree from fetched main. Verified root/branch before the first plan write. No existing #183 branch/worktree or retained worker record was found; unrelated ownership and primary checkout are unchanged.
- Reconciled merged M4/M5 with stale proposed/draft statuses in earlier notes. M5 APIs are delivered; its earlier recorded Test/manual acceptance statements are historical and are not independently verified by this planning task.
- Identified strict v1 metadata exclusion, parser/completeness distinction, manifest/profile integration and saved-scene continuity limitations. These are implementation responsibilities and disclosed limits, not APIs assumed to exist.
- 2026-12-11: Joe approved the plan with "Go go go". Resumed the attached issue branch and returned #183 to `in-progress`. Implemented universe-bound session storage, revision-fenced manual editing, completeness validation, importer preview, deterministic v1 export, bounded sequence/scene requests, frozen provider envelopes, explicit questions/answers, accept/reject, stale-result fencing, cancellation, frozen retry, and selected study/M5 continuity projections. Narrative supports JSON editing, source selection, review, and resume. Disposable service, provider instruction preparation, scoped-context, proposal idempotence, and real browser create/save/preview/download/import round-trip checks passed. The first final-suite attempt could not start because an independent process occupied port 8765; the subsequent full baseline passed 20/20 in 2.3 minutes.
- 2026-12-11 continuation: A bounded private Dev AI_Proxy walkthrough created and accepted a sequence, developed and accepted a scene, and verified that a pending request resumes with the same attempt ID after Zet stop/start. The actual model response exposed strict-schema requirements for every nested field plus enum constraints; the scene response schema now supplies them. Preview blocked export until remaining scenes are developed, as designed. The Test source was staged through the focused narrative-target path and remained read-only. Browser resume/conflict/two-tab/narrow-layout checks remain. The existing Narrative controller was extended rather than split into another controller so navigation disposal and shared transport stay cohesive.

## Final results

Implementation packets are complete and delivered in [draft PR #209](https://github.com/Joebok/Zet/pull/209). The approved E2E baseline passed 20/20, the bounded private Dev walkthrough passed sequence/scene acceptance and pending-request restart recovery, and disposable service, both-provider instruction preparation, scoped-context, proposal, browser export and importer round-trip checks passed. The editor exposes all v1 fields and preview remains gated while accepted scenes are incomplete. Browser two-tab, narrow-layout, and conflict presentation checks were not separately exercised; revision fencing was verified at the service boundary. The live check used the Codex role; local-provider instruction composition passed, but a live local-model call was not made. No merge or deployment was performed.
