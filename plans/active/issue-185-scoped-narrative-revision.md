# Scoped Narrative revision through reviewed proposals

Status: implementation ready for PR review; specified integration limits remain open.
Related issue: [#185, M8](https://github.com/Joebok/Zet/issues/185).
Master: [assistance roadmap](zet-assistance-roadmap.md).
Prepared: 2026-12-11 local time (2026-12-12 UTC).
Original planning baseline: `4df36afa`; current completion baseline: merged `main` at `11be3110`, including partial PR #216.
Branch: `codex/issue-185-completion`.
Worktree: `C:/Users/Joe/Projects/Zet_Runtime/state/issue-185-completion`.
Authority: Joe approved implementation with `Go go go`. The earlier PR #216 was merged with known gaps; this branch completes the issue's remaining scope. Packets are sequential work for one agent.

## Completion status

PR #216 supplied the initial storage, service, route and reservation scaffolding; it was merged with those gaps documented. This completion branch adds the story-page entry point and saved-session recovery controls; durable AI admission/cancel/retry; bounded captured context; explicit group choices and selected impact preview; field-level merge; ordered scene insertion; image-free element/subscene creation and membership; validated continuity fact creation; explicit review-time image/reference/study choices validated through existing owners; repository-level reservation and deterministic recovery; and affected ownership documentation. Model output cannot invent persistent source IDs; selections are made in the review UI and revalidated before Apply.

Disposable checks now cover ordered insertion, apply retry after child-write and lost-acknowledgement boundaries, receipt-without-marker fencing, same-record unrelated-field preservation, element/subscene grouping, continuity validation, reference-role impact, controlled collector deferral/replay, and a selected/locked finished-candidate evidence projection with image-byte hashing. At commit `15207b4b`, the approved E2E suite printed `ok` for all 20 scenarios with a stable worktree-local browser cache; the runner did not exit after the final result line and was interrupted. A focused reference-role regression then passed on the updated code. The synthetic completed-image projection is not a live Inventory publication test. Provider quality, two-tab browser behavior, collector process restart, Inventory-journal interaction during a held apply, and real catalog-backed lock/publication preservation remain unverified. The final review PR remains the delivery checkpoint; merge and deployment are separately authorized.

## Goal and usable stopping point

Joe can request an ordered scene insertion or a focused change to an existing interaction, review the exact affected authoring, and apply selected consistent groups to the same Narrative story. Existing story, scene, element and target identities survive. Unrelated manual edits, ongoing production results, selected/locked images and frozen production evidence survive.

The capability is independently usable from the ordinary Narrative story/scene/target workspace. A published wizard opens that workspace; its accepted session and publication receipt remain frozen. Revisions do not republish or unfreeze the wizard, duplicate the story, or require a later milestone.

Scope includes additive scenes/elements/subscenes, allowlisted authoring field changes, ordered memberships, explicit reference/study bindings and bounded story-local continuity changes. Exclude scene/element/target/image deletion, arbitrary JSON patches, source-study edits, assembly-layer changes, prompt replacement, automatic rendering/restaging, candidate changes, and modification of historical production records. Unassigning an element from a subscene changes authoring membership only; it does not remove the element or any output.

## Verified current behavior and prerequisite reconciliation

- M7 [PR #211](https://github.com/Joebok/Zet/pull/211) merged as `46b96198`; #184 is closed. Its merged source is present at the inspected baseline. Earlier issue comments and the master roadmap's draft-review status are historical. Deployment and manual Test acceptance were not reverified.
- `NarrativeSceneService.apply_interview` and `narrative_interview_service.py` already bind proposal old values to server-captured fields, restrict moment/appearance/visual authority, preserve unrelated fields, and fence relevant continuity changes. Shared scene writes precede target review writes without a durable multi-file apply receipt. Keep its existing HTTP/choice contract and legacy result compatibility.
- `NarrativeSceneService` owns ordinary story/scene/element/target mutation and binding validation. Story order and continuity saves use story revision checks. Scenes and targets have no general authoring revision. A story revision alone cannot detect every scene/element/target edit and would unnecessarily conflict with unrelated story changes.
- `NarrativeRepository` owns universe-bound NarrativeStories paths, nested locking, normalized reads, serialization and Inventory usage observation. Its atomic replacement is per file. Generation, reference, assembly, lettering, importer and lock-publication paths also write through it. A target read can normalize/persist state and recover an Inventory journal, so it is not a pure preview primitive.
- `NarrativeStoryboardImportService` is the sole image-free storyboard materializer. File imports retain raw-byte identity; wizard publication uses `wizard-<session_id>`. Its `file_operations` journal records exact serialized pre/post record digests. Completed repeats reopen the story. This is a create contract, not an update executor.
- Delivered M7 uses importer `_id(identity, qualified_key)`, receipt `scene_ids`, and wizard-local translation in `_publication_continuity_candidate`; it does not expose the proposed public versioned complete ID-map API. Receipt fields are read compatibly, not through a delivered receipt-v2 schema. M8 must use real saved destination identities, not presume either proposed interface exists or match names/images.
- `NarrativeStoryWizardService` owns draft attempts, explicit publication choices and selected-source evidence. Its publication pointer freezes accepted sessions. `AIWorkflowService` already owns registered durable continuation, failure and admission handling for wizard/study assistance. Extend that machinery rather than adding a runner.
- `NarrativeContinuityService.validate_publication` can validate a hypothetical story/scene graph using the same validator as save. Its selected-field snapshots and review bases own temporal scope. `prompt_input_basis` and `visual_elements` own visual freshness; study binding metadata is excluded from visual inputs.
- `workflow_lock_journal.py` bridges one workflow record and an Inventory transaction receipt. It cannot supply a multi-record authoring transaction; do not repurpose its automatic recovery to write revision authoring during ordinary reads.
- `narrative.js`, `interview_proposals.js`, `story_wizard_publication.js` and `narrative_router.py` provide existing review, explicit choices, Inventory selection, guarded transport and ordinary navigation patterns.

## Desired behavior and acceptance

1. From a saved story or selected scene/target, Joe requests a revision, sees the captured scope/context and receives questions or a bounded proposal. Nothing in Narrative changes until explicit Apply.
2. Add a complete scene after an identified scene, preserving the existing story and its other records. Add an element/subscene and revise one interaction without replacing unrelated targets or outputs.
3. Review identifies old/new fields, new records, insertion/order positions, membership changes, shared scene/element effects, explicit study/reference changes, continuity review consequences and affected prompt readiness. Local overrides and shared changes are distinct choices, never an implicit promotion.
4. Independent groups can be rejected. Dependent creation/binding/membership/order changes are selected together. The server rejects inconsistent choices and stale authority before the first Narrative write.
5. A changed selected field or dependency conflicts visibly. Unrelated current edits survive, including edits to another field in the same JSON file. Missing records, moved memberships, foreign identities and invalid reference/continuity choices are rejected.
6. Retry, lost acknowledgement and restart finish the same accepted apply without duplicate IDs or replacing intervening output. Recovery is explicit and exposes partial progress; it never automatically reapplies on startup or view reads.
7. Prompt freshness for new work reflects current authoring. Completed candidates, prompts captured with them, inputs, job/harvest evidence, selected/locked IDs, Inventory publication and image bytes retain their production record and ordinary review/select/lock eligibility.
8. Normal manual authoring, portable import, wizard publication, queue collection and Narrative finishing still work. No permanent test/dependency, production write, merge or deployment is implied.

## Proposed architecture and interfaces

The following contracts are proposed for this milestone, not delivered APIs. Resolve these shared responsibilities before packet implementation.

### Ownership and persistence

Add focused `NarrativeRevisionService`, `NarrativeRevisionRepository` and `narrative_revision_contract.py`. Their responsibility is an existing-story proposal, captured basis, reviewed selection and recoverable apply. This differs from immutable wizard publication and read-only Ask. Construct one universe-bound service on `ZetApp` using its existing Narrative/study/continuity/AI owners.

Store version-1 sessions below universe `_state/NarrativeRevisions/<story_id>/<revision_id>/`: `session.json`, immutable `attempts/<attempt_id>/request.json` and `result.json`, and `apply.json`. Validate all IDs/paths and universe ownership. The session holds lifecycle/revision, direction, captured handles/basis, pending questions/proposal, dispositions and the apply pointer. `apply.json` is the sole authoritative accepted plan/intent/outcome journal. It contains immutable choices, operation IDs, reserved local-to-record identities, basis and source evidence, per-step pre/post projections, receipt revision and last conflict/error. No duplicate journal in story/wizard records.

Use a per-story active-apply marker alongside that story's revision sessions, read under `NarrativeRepository.lock`; it references exactly one journal. Persist journal intent before publishing the marker and before any Narrative write. No destination mutation is legal without the marker. A crash before marker publication leaves a harmless reserved apply that can be resumed; a marker with missing/unreadable journal stops affected authoring visibly. Terminal journal state can reconcile a leftover marker without rewriting Narrative content. No scans of completed revisions or completed images on routine polling.

Proposed lifecycle: `draft`, `running`, `questions`, `review`, `rejected`, `applying`, `recovery_required`, `complete`, `kept_partial`. Attempt failure/cancellation is recorded separately from apply progress. Before apply, editing/regeneration supersedes proposals with revision/attempt fencing. After accepted intent, choices and reserved IDs are immutable.

### Explicit scope and bounded operations

Entry scopes are story structure, one saved scene, or one saved subscene/target. Server-issued request handles map to the captured existing IDs; new records use fully qualified proposal-local keys. A model cannot select arbitrary paths or uncaptured record IDs. Resolve only IDs belonging to the selected universe/story, then check scene/target membership and assigned elements again at Apply. Existing manual stories work without wizard provenance. A link to a wizard receipt is optional evidence only.

Define a discriminated version-1 operation union, with no arbitrary field path:

| Operation | Allowed destination and effect |
| --- | --- |
| `set_fields` | Story title/brief; scene title/intent, shared visual fields, canvas and universe-style flags; element name/kind/appearance/reference role; target title, moment fields, local visual overrides, transparency, style variant and subscene aspect ratio. Scope-specific allowlists and existing validators apply. |
| `create_scene` | One complete image-free visual scene specification with local elements, backdrop, interaction groups and final assembly, positioned after a captured scene or at the beginning. Reuse storyboard/wizard completeness and pure record construction. |
| `create_element` / `create_subscene` | Add within a captured existing/new scene; subscene membership resolves only to that scene's elements. New target production state is empty. |
| `set_membership` / `set_order` | Complete ordered target element list, scene target list or story scene list as applicable. Existing records cannot disappear; order contains each surviving member once. Explicit newly created IDs are included. No element moves across scenes. |
| `bind_element` | Explicit chosen Inventory asset OR logical reference, optional study binding, including a reviewed unbind. Existing domain owners validate; generated names never imply identity. |
| `set_continuity` | Bounded additions/updates to identified participants, scene participation/viewpoint and fact rows, retaining untouched IDs/rows/reviews. No removals or automatic conversion of discussion to facts. Use M5 field meanings, selected study fields and shared graph validation. |

AI proposals may offer narrative content and request-local links, but Inventory/study choices must come from explicitly offered same-universe selections or Joe's review picker. Model output cannot invent a source binding. Shared visual changes do not clear target overrides unless the review includes that separate explicit change. Do not add a generic patch endpoint.

Proposal bounds: at most 32 operations, 8 selectable groups, 4 new scenes, 64 KiB structured response, 8 KiB direction or individual prose field, and 2 MiB captured session/accepted plan excluding immutable attempts. Retain the parser's per-scene element/group bounds and M5's 64 participants, 512 facts and 256 KiB continuity limit. These constrain one revision, not total existing story size. Oversized scope fails before dispatch/apply with an actionable suggestion to split the direction; no silent trimming or whole-story regeneration.

### Reuse before adding builders or validation

Extract the importer's pure image-free scene/element/target construction into `narrative_authoring_contract.py`, accepting a validated specification and server-supplied ID resolver. Both importer and revision creation call it. Keep exact-byte/session identity, receipt compatibility and publication policy with their current owners. Do not call `create_target` for a new assembly, because it binds layers.

Share the relevant allowlists, pure target/scene/element validation and effective-input projection with `NarrativeSceneService`; do not copy ordinary authoring rules into the revision service. Use existing domain methods for binding and continuity, extending them with a narrow prepared-write adapter where journaling must surround a mutation. That adapter validates, merges into freshly read current records, and persists through `NarrativeRepository`; it cannot accept arbitrary fields. Keep normal endpoint contracts intact.

Extract selected-source evidence/resolution currently owned by wizard publication into a focused Narrative authoring-source helper only where both binding contracts match. Wizard publication and revision preview/apply must use the same asset identity/checksum, logical-reference and selected study snapshot rules. Preserve completed-publication replay semantics. Unchanged/unselected bindings need no image-byte scan; only newly accepted binding dependencies are captured and revalidated.

### Preparation and AI lifetime

Add the task-specific `narrative_revision` role/profile with current Narrative model inheritance, the existing storyboard expertise package and a strict revision schema/authority prompt. Extend `llm_role_service.py`, `llm_skill_service.py`, Config profile disclosure where needed, and the fixed `AIWorkflowService` service/method/admission/failure registry. Reuse shared prepared instruction composition, AIJob/File Proxy and HTTP services through AI_Proxy.

Save a complete admitted request envelope before dispatch: model/options, composed instructions/profile/package evidence, schema, exact bounded prompt, source selections/digests, scope, handle map, session/attempt identity and answer prefix. Retry creates a new attempt from those frozen inputs. Cancellation/supersede fences both publication and late collectors. Questions and suggestions remain evidence until reviewed Apply.

Focused interaction requests include the selected target, assigned elements, effective visual context and explicit M5 target-authoring projection. Scene requests include only that scene's relevant authoring/continuity; story-structure requests disclose their broader author-level scope. Selected studies use explicit fields and revisions. Do not feed earlier broad story discussion or rejected/pending suggestions into a focused request. Apply the existing provider context-budget admission rules to the full prepared request, not just the new direction. Show context/size limitations before Send.

### Conflict unit, dependency groups and preview

The smallest scalar conflict unit is a captured authored field, including presence versus absence and override versus inherited value. Element fields are keyed by stable element ID, not list index. An ordered membership list is one conflict unit. A continuity participant/fact row is one unit; a scene participation mapping is one unit. Source selection projections and relevant M5 context digests are explicit read dependencies. Capture the source story revision for evidence but do not reject solely because an unrelated field increased it.

Every operation has server-derived read/write sets. A shared field's consumers, inheritance flags and membership required to justify its preview are read dependencies. At preview/apply, a changed dependency affecting authority, context or displayed impact requires refresh/reproposal; rejection of an unrelated group removes its exclusive dependencies. Preserve unrelated values by merging selected field patches into current records under the lock. Never replay a captured full story/scene/target snapshot onto current work.

Build groups on the server from graph dependencies: a new scene with its child records and story insertion is one group; a new element plus subscene assignment and associated participation/facts are inseparable. Combine overlapping writes and prerequisite operations into one group. Cycles, duplicate destinations, unknown dependencies or a selection not closed over prerequisites fail before writing. Independent field groups can be rejected. Review shows full effects for the exact selection, then Apply carries session revision, proposal/attempt identity, selected group IDs, preview digest and an operation token. Reusing a token with different choices is rejected.

Preview is read-only: use repository records and shared pure effective projections, not target detail getters with recovery/repair side effects. For affected scene/element fields, enumerate only their story-local target consumers, show overridden/unaffected versus effectively changed values, and calculate prompt-state effects with the shared `prompt_input_basis` projection. Use M5 to show relevant continuity review changes without automatically accepting/clearing reviews. Changing future-only facts must not stale earlier targets through a global story revision hash. No recurring library/lineage scans.

### Recoverable apply and ordinary writer coordination

Use the existing reentrant Narrative lock for apply and marker coordination. Establish lock order revision-session lock, then Narrative lock; Narrative callbacks never acquire the session lock. Short source/study validation uses existing domain lock order. No model/network dispatch or image processing runs while holding authoring locks.

Before the first Narrative write, validate the entire selected virtual graph and sources against the captured basis. Reserve IDs deterministically from universe/story/revision plus qualified local key. Freeze the selected plan, expected field/list projections, write ordering and exact revision increments. Persist receipt and marker. For multi-file structural work, create child files before adding parent membership and add elements before targets refer to them. Validate each committed boundary so readers cannot encounter dangling membership. Temporary unlisted new files are retained and identified by the journal, never discovered as new story members by folder scans.

Add a narrow repository authoring reservation check for an active apply. Under the same lock, ordinary writes/deletes that change the reserved story's authoring or membership fail with the recovery identity before changing a file. Service entry guards run before multi-file side effects, including ordinary create/copy/delete, interview Apply, continuity saves, reference changes and new generation admission. Repository validation is defense in depth for direct writers, not the only protection against a half-completed ordinary action. No reservation exists while a proposal is merely pending, and other stories remain editable.

Existing jobs, candidates, harvest receipts, prompt outputs, selection/lock/publication, lettering and unrelated production state are not owned by the revision plan. Permit those updates when authored projections remain unchanged. Each apply step re-reads and merges its owned fields, preserving such concurrent output. If a collector also needs to change reserved authoring (for example layer/source rebinding), retain its completed result/evidence and surface deferral rather than discarding it or overwriting either side. Audit actual generation/reference/assembly/Inventory-journal writers for this boundary. New prompt/render submission on an affected partial authoring scope is paused until recovery settles; completed-image review/select/lock remains available. Include this coordination in acceptance before treating the journal as safe.

For each bounded step: persist intent with owned pre/post projections before mutation; current equals pre means execute, current equals post means acknowledge an already committed write, and any third state means stop for recovery. Merge unrelated fields. Journal-generated revision/binding increments are acknowledged exactly once. Do not use the importer's whole-file digest as the update conflict unit. Reuse a small Narrative-specific intent/acknowledgement primitive with importer writes if it cleanly preserves its existing whole-record policy; domain read/write sets, grouping and recovery policy remain separate. No general transaction framework or migration of unrelated journals.

After a crash, inspect all acknowledged owned projections and the next intent before further writes. Deleted acknowledged records or changed authoring stop recovery without recreating/overwriting them. The normal UI surfaces the active receipt on entry. Resume uses its frozen accepted plan and does not call a model. Persist full graph validation and terminal outcome before clearing the marker. Completed retry returns the saved result without inspecting current authoring for equality or rewriting it, so later manual work is valid.

Recovery offers Resume, Open current story, and Keep applied work only at a fully acknowledged dependency-group boundary whose current graph passes domain validation. If a group is interrupted, finish that same group before releasing its reservation; there is no force overwrite, rollback, automatic deletion or abandoning a half-group. Keep records and report exactly which groups applied and which did not; status is `kept_partial`, never success. Irreconcilable out-of-band conflicts remain visible with retained files and a precise diagnostic for manual resolution. If no Narrative write occurred, cancellation can terminate the reservation safely.

Apply/resume processes one bounded group per explicit request, recording progress between requests. The active view can request successive groups; navigation stops further requests. Recovery/status refresh is on entry, tab return, relevant action or explicit request. Poll compact attempt progress only while visible model work is active. No startup auto-apply, idle polling or long-running new worker.

### Transport, review UI and handoff

Add thin routes under `/api/narrative/stories/{story}/revisions`: create/list; detail; captured-context preview; generate/answer/retry/cancel; selected-change preview; apply/resume; status; keep-applied. Route payloads carry explicit universe plus version/session revision/attempt or receipt identity as appropriate. The service owns all decisions; browser IDs/paths cannot expand scope. Add a typed revision conflict handled as HTTP 409 with changed fields/recovery ID; retain existing 400/404 conventions and inventory header/query agreement checks.

Mount focused `narrative_revision.js` from `narrative.js` with story/scene/target navigation identity and explicit dispose/lifetime handling. Reuse proposal comparison/decision helpers, Inventory picker/client and existing action feedback/CSS. Provide a direction field and bounded context preview, questions, group choices, old/new and shared effects, source mapping controls, conflict/recovery status and normal Open story/scene/target links. No raw operation JSON editing is required for the two primary tasks. Typed optional continuity edits may reuse the existing explicit continuity editor with row-level review.

Unsaved ordinary editor changes require Save or Cancel before capture. Save must finish before preview is prepared. Dirty review changes require fresh selection preview. Two-tab/session revision checks, double-click prevention, captured-universe responses and late-result disposal apply to every mutating action. After apply, refresh the normal workspace and retain review/receipt access. Show prompt review required only for new work; finished candidates keep their frozen evidence and controls. Wizard publication's Open story link naturally leads to this entry point, without changing publication identity.

## Impact analysis and knowledge owners

- New focused owners: revision contract/repository/service/controller; shared pure authoring construction/projection and selected-source helpers only where extracted from existing behavior.
- Affected shared callers: Narrative manual mutation, importer, wizard bindings, interview Apply, continuity, generation admission/collection, reference/assembly writers, Inventory lock recovery and usage observation. Preserve their existing serialization, identity, lifetime and domain contracts; the authoring reservation is scoped to an actual in-flight revision.
- No global Narrative schema migration, catalog schema change, new dependency, proxy/shared-service change or source-story clone. Existing records without revision sessions behave as before. Unsupported session/journal versions stop visibly without rewriting files.
- Update `Docs/COMPONENTS/NARRATIVE.md`, `Docs/STORY_WIZARD_GUIDE.md`, `Docs/DATA_MODEL.md`, `Docs/INVARIANTS.md`, `Docs/CODE_MAP.md`, `Docs/COMPONENTS/LLM_ROLES.md` and `Docs/PIPELINE_LLM_REQUIREMENTS.md` for their affected ownership/contracts. Add one ADR for field/group authority, reservation, recovery and finished-image independence, choosing the next available ADR number at implementation. Update the master throughout; keep it active. Update `Docs/Testing.md` only for observed validation or a changed approved testing boundary.
- M9 #186 remains optional and not blocked by M8. Send a linked clarification that current revision context and apply receipts are separate from a finished image's captured production record; do not make that diagnostic feature depend on new revision APIs.

## Implementation packets

Each packet is Luna sized: one bounded responsibility with named interfaces, a selective validation command and dependencies. Status of every implementation packet is pending. The disposable filenames below are to be created during implementation, not existing checks or permanent tests. `PY3` means a verified Python 3 executable, reused for the run.

### WP1 - Revision contract, storage and authority

- Status: implemented with an inline typed contract rather than a separate contract module. Versioned sessions, deterministic qualified IDs, operation allowlists, bounds and dependent addition groups are present. Review-token fencing is the preview digest plus session revision and immutable receipt choices.

- Dependencies: Joe's approval of this plan.
- Files/interfaces: new `zet/services/narrative_revision_contract.py`, `zet/repositories/narrative_revision_repository.py`; existing Narrative field constants/model defaults by reference.
- Work: versioned session/attempt/receipt structures, bounded typed operations, local/existing handle validation, field/list/row conflict projections, dependency grouping and immutable token semantics. Define active-marker protocol and lock order shared by later packets.
- Acceptance: old stories/wizards untouched; unknown fields, paths, versions, out-of-scope operations and invalid dependent selections rejected; qualified local keys never alias across scenes.
- Validation: `PY3 -B test-results/issue-185/contracts.py`; disposable malformed/foreign-ID, bounds, grouping, absence/override and duplicate-token checks. `git diff --check`.

### WP2 - Shared authoring preparation and source validation

- Status: implemented within revision scope. Image-free element/subscene constructors are extracted from `NarrativeSceneService`; continuity fact validation reuses `NarrativeContinuityService`; pure normalized revision reads avoid Inventory-journal recovery. Explicit review-time image/reference/study choices resolve and revalidate through existing owners. Importer materialization and selected-source mapping contracts remain unchanged.

- Dependencies: WP1.
- Files/interfaces: `narrative_scene_service.py`, `narrative_storyboard_import_service.py`, `narrative_story_wizard_service.py`, `narrative_continuity_service.py`, `narrative_prompt_service.py`; focused extracted `narrative_authoring_contract.py` and `narrative_authoring_source_service.py` only for the shared responsibilities above.
- Work: extract image-free constructors and matching pure validators/projections; reuse source-evidence preparation; expose virtual-graph continuity validation without duplicating M5 rules. Keep binding writes with current owners.
- Acceptance: importer file/session identity and receipts remain compatible; new scenes have no jobs/prompts/layers/images; ordinary validation and M7 chosen-source fencing still agree. Preview performs no destination writes.
- Validation: `PY3 -B test-results/issue-185/authoring.py`; temporary actual repositories exercise file/session materialization, image-free construction, bindings and virtual continuity. Focused existing S1/S3 command in Validation below.

### WP3 - Scoped context, immutable attempts and proposal generation

- Status: implemented for bounded text-only proposals. Role/profile, frozen attempts, worker admission, failure, cancel and frozen retry use AIWorkflow/AI_Proxy. No real provider-quality call was made; provider behavior and post-restart HTTP transport remain unverified.

- Dependencies: WP1, WP2.
- Files/interfaces: new `narrative_revision_service.py`; `zet/app.py`, `ai_workflow_service.py`, `llm_role_service.py`, `llm_skill_service.py`, existing profile disclosure owner and `Config/LLM_Skills/scene-storyboard/` task integration if needed.
- Work: service construction, context capture/admission, schema and role/profile, registered durable generate/answer/retry/cancel/failure paths, frozen requests and result validation. Reuse AIWorkflow/AI_Proxy; preserve provider parity and focused history boundaries.
- Acceptance: prepared Codex/File Proxy and local HTTP requests have equivalent bounded authority; saved authoring is unchanged by questions/proposals; late/cancelled/foreign attempts cannot replace the active review; Retry uses frozen inputs.
- Validation: `PY3 -B test-results/issue-185/attempts.py`; prepared-response continuation, budget, queue/restart and controlled loopback transport checks. Existing S4 queue command below. No real provider is required for this packet.

### WP4 - Pure selected-change preview and conflicts

- Status: implemented with bounded effects. Field conflicts, current-record merge, membership validation, inherited scene/element impact projection, continuity review scenes, explicit binding evidence, and new-work prompt-review notices are implemented. These effects do not inspect candidate images.

- Dependencies: WP1-WP3.
- Files/interfaces: `narrative_revision_service.py`, revision contract, shared pure authoring/projection helpers, `NarrativeContinuityService` snapshot/review basis.
- Work: resolve server handles; derive read/write sets; evaluate selected groups over a virtual current graph; return exact old/new, direct/shared effects, source gaps and new-work prompt/continuity consequences plus digest.
- Acceptance: unrelated field edits survive; changed chosen fields/list/dependencies conflict; rejected groups cannot leave unresolved dependencies. Future-only changes do not create global early-scene staleness. No preview mutation or completed-image lineage scan.
- Validation: `PY3 -B test-results/issue-185/preview.py`; compare before/after fixture trees, effective overrides, selective dependencies, same-file unrelated edits, memberships and temporal projections.

### WP5 - Authoring reservation and existing writer coordination

- Status: partial with a controlled collector check. `NarrativeRepository.write/delete` serialize reservation checks under the repository lock, pending receipts without markers remain fenced, and generation admission checks before snapshots/queue work. A prepared image result stays unreleased when a repository write is fenced, then collects after recovery. Inventory-journal interaction during a held recovery reservation and collector process restart remain unverified.

- Dependencies: WP1, WP2, WP4.
- Files/interfaces: `NarrativeRepository` lock/write/delete boundary; `NarrativeSceneService`, continuity, generation, reference/assembly and importer entry points; existing Inventory-journal recovery integration where affected.
- Work: marker ownership, per-story authoring fence before multi-file side effects, overlapping preparation/admission pause and defensive write validation. Permit unrelated production updates and preserve/defer any completed result requiring authoring rather than dropping it.
- Acceptance: pending reviews never block manual edits; interrupted apply does block reserved story authoring before its first ordinary write; other stories remain usable. Collect/harvest/lock can retain completed evidence without reverting authoring. No bypass via direct repository or Inventory recovery writes.
- Validation: `PY3 -B test-results/issue-185/writers.py`; actual writer entry points with temporary storage, active marker and prepared collector/publication events. Include same-file production updates and reentrant lock/deadlock checks. Run S3/S4 plus finishing as below.

### WP6 - Idempotent apply, fault recovery and terminal outcomes

- Status: partial with representative fault injection. Ordered creation and field update replay use deterministic IDs and per-step receipts; injected child-write and marker-publication failures resume safely; incomplete structural groups cannot be kept. The full fault matrix, fresh-process restarts at every boundary and all group-boundary permutations remain unverified.

- Dependencies: WP1-WP5.
- Files/interfaces: revision service/repository/contract; small Narrative-specific journal primitive shared with importer only where contracts match; existing prepared authoring/binding/continuity writers.
- Work: freeze selected plan/IDs, journal intent before writes, patch into current values, acknowledge pre/post outcomes, validate each group boundary, persist receipt before marker release. Implement explicit Resume and validated Keep applied work, terminal replay and precise conflicts.
- Acceptance: ordered scene insert and focused interaction edit retain all other IDs/fields; every injected failure before/after intent, file write, acknowledgement, terminal state and marker release resumes without duplicates. A third-state or deleted acknowledged record stops before another write. No whole-record replay over completed output.
- Validation: `PY3 -B test-results/issue-185/recovery.py`; disposable fault matrix and fresh-process restart across create/update/binding/continuity/list steps; group selection, token mismatch, concurrent apply and exact revision-increment checks. Hash the representative completed-image fixture described below.

### WP7 - Guarded HTTP revision boundary

- Status: implementation present. Routes expose create/list/generate/retry/cancel/propose/preview/status/apply/keep-applied and map revision conflicts to 409. Revision creation carries explicit universe identity. Actual ASGI/middleware and two-universe HTTP checks remain unverified.

- Dependencies: WP3-WP6.
- Files/interfaces: `zet/web/narrative_router.py`, existing universe guard registration, app service exposure and typed conflict mapping.
- Work: thin revision endpoints, bounded shape validation, explicit universe/membership checks, revision/attempt/preview/token fences, compact status and ordinary handoff URLs.
- Acceptance: API callers cannot expand captured authority, change immutable choices, resume another story or bypass an active reservation. Missing and mismatched universe contexts fail before writes; duplicate requests return saved outcomes.
- Validation: `PY3 -B test-results/issue-185/http.py`; disposable ASGI/service integration through actual middleware/routes, stale/two-universe/response-loss cases and finished-image selection/lock after authoring change.

### WP8 - Review, recovery and normal-workspace UI

- Status: implemented for the primary task flows. Story-page mount, saved-session selection, question/answer, explicit group and source choices, impact preview/apply, dirty editor save guard, active receipt recovery and normal-workspace reload are present. Disposable browser checks for desktop/600px layout, cancellation, two tabs and delayed responses remain unverified.

- Dependencies: WP4, WP6, WP7.
- Files/interfaces: new `zet/web/static/narrative_revision.js`; `narrative.js`, `interview_proposals.js`, `narrative.css` and `zet/web/templates/narrative.html` only for mounts/dialogs needed; reuse existing picker and action feedback.
- Work: story/scene/target entry, dirty-editor Save/Cancel, exact context disclosure, questions, grouped old/new review and explicit source choices, selected-impact refresh, apply progress/conflict/recovery and normal navigation. Add browser lifetime/universe/two-tab fences and accessible busy/error feedback.
- Acceptance: both primary tasks work without editing operation JSON; dependencies cannot be selected inconsistently; leaving the view stops extra group calls; reload exposes partial work; completed-image controls and normal manual editing work when recovery settles. Desktop and 600px layouts are usable.
- Validation: `node --check zet/web/static/narrative_revision.js` and changed JS modules; disposable `node test-results/issue-185/browser.mjs` against the isolated E2E fixture with prepared replies. Exercise actual routes, Save/Cancel, two tabs, delayed responses, rejected groups, recovery and handoff; inspect desktop/600px screenshots.

### WP9 - Integrated acceptance, knowledge and review handoff

- Status: review evidence assembled with limits. The final approved suite printed `ok` for all 20 scenarios on this branch using `ZET_TEST_PYTHON=C:/Python314/python.exe` and a worktree-local Playwright cache, but its wrapper did not exit after the final scenario and was interrupted. AST, JavaScript syntax, disposable service/recovery/continuity/finished-image projections, reference-role impact, controlled collector deferral/replay and `git diff --check` passed. Real provider quality, browser-specific revision journeys, catalog-backed image hash comparison, Inventory-journal concurrency and collector restart remain uncovered.

- Dependencies: WP1-WP8.
- Files/interfaces: affected documentation named above, this plan and master roadmap. Existing approved tests may be repaired only to preserve their purpose; add no permanent scenario.
- Work: run the integrated matrix below, fix failures, review diff for duplication/unintended changes, record exact evidence/limits, reconcile M9, write ADR and finalize affected guides. Complete and archive only this milestone plan once its criteria are met. Keep master active for unfinished milestones.
- Acceptance: all issue criteria have revision-bound evidence or an explicit unverified limit; no stub/later API is needed. Publish review handoff under the approved issue workflow; merge/deployment remain separately authorized.
- Validation: disposable integrated service/HTTP/browser checks, `npm.cmd run test:e2e`, changed Python AST/JS syntax and `git diff --check`. No requested Test acceptance or live Narrative check is presumed.

## Validation strategy and coverage gaps

All implementation checks run with `ZET_WORKER_MODE=1`, temporary libraries/queues/indexes and prepared model/image responses. Use a verified interpreter; this planning session verified `C:/Python314/python.exe` as Python 3 after the `python3` Windows alias could not run. Re-verify any selected worktree interpreter before implementation and set `ZET_TEST_PYTHON` for approved E2E commands. Run suites serially across worktrees.

Existing approved regressions:

- `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative authoring|narrative interview"`: S1 manual authoring/reload and S3 interview Apply, prompt/render/retry/selection/lock/assembly persistence.
- `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"`: S4 cross-universe collection, durable history and model capability boundaries.
- `npm.cmd run test:e2e -- workflow-narrative-finishing.spec.mjs`: finished assembly/crop/lettering preservation. Include the existing animation/zine scenarios in the final full baseline because revised story order/target membership must preserve their pinned finished-source consumers.
- `npm.cmd run test:e2e`: final approved twenty-scenario baseline. `git diff --check`, changed JavaScript syntax and Python AST/compilation checks complete source validation.

These scenarios do not cover new revision grouping, field-level merges, marker/receipt failures, new HTTP authority or revision UI. Disposable checks in the packets supply that evidence. Do not report the adjacent E2E suite as proof of those contracts.

The completed-image case must use an actual isolated Narrative finished-candidate fixture with selected/locked IDs and Inventory publication. Hash candidate/published image bytes, captured prompt/input/job/harvest evidence and relevant catalog publication fields before and after a shared-authoring revision, interrupted apply/retry and later source unavailability. Compare immutable production projections rather than the entire target JSON, which legitimately contains changed authoring and appended evidence. Verify old images remain reviewable/selectable/lockable under ADR 0045, new rendering requires current prompt preparation, and no auto-deselect/relock/regeneration occurs. Also exercise a queued render completing between two group writes and an unrelated manual field change after proposal capture.

Synthetic transport/browser checks establish contracts, not useful creative quality. After deterministic checks pass, use the authorized isolated Dev environment for at most four deliberate text calls through AI_Proxy: ordered scene insertion and focused interaction revision with the configured Codex and local text providers. Review outputs before applying in Dev, record sizes/latency/context and accept/reject decisions, and leave unsuitable output unaccepted. No image render, optional live Narrative scenario, downtime job, shared proxy change or Test deployment is included. If a provider is unavailable, record that quality/transport gap; do not replace it with a claim based on synthetic output.

## Risks, alternatives and approval boundary

- Field-level merge plus production-safe recovery is the largest risk. WP5 is a prerequisite, not optional hardening: a receipt alone cannot stop ordinary multi-file writers from invalidating an interrupted apply. Do not ship structural Apply if writer coordination or fault checks remain incomplete.
- A story-wide authoring reservation during actual partial apply is deliberately simpler than a general concurrent transaction system. Pending proposals allow normal editing; completed-image and independent production work retain their separate contract. Temporary reservation and keep-at-valid-group-boundary policy are proposed for plan approval.
- Whole-story replace would overwrite work; re-import would change identity; unrestricted model mutation would exceed authority. Reuse domain validators/builders and the existing AI executor while retaining distinct create versus revision policies.
- Selection previews can touch many target consumers of a shared field. Work is limited to affected story records on explicit action, not idle polling. Reject scopes exceeding the stated request/plan budget; no speculative background index.
- Out-of-band file edits can defeat an application reservation. Recovery preserves files and reports the exact changed owned projections. No force overwrite or automatic destructive rollback is authorized.
- New maintained tests, permanent dependencies, shared AI_Proxy changes, destructive scope, materially broader product behavior, merge or deployment require their established separate approvals. There are no unapproved implementation phases hidden after these packets.

## Progress, observed checks and final results

- Planning only: read #185 and all four comments; checked current source, owning documents, approved test assertions and M7's completed plan; verified #184 closed and PR #211 merged through the command line. Applied `in-progress` successfully and trusted board synchronization without polling it.
- Created the isolated issue branch from fetched `origin/main`; verified root/branch before writing. Primary checkout changes are not part of this plan.
- Reconciled actual M7 receipt/ID construction with earlier proposed interfaces. Selected the bounded conflict/group/recovery contracts above and nine sequential Luna sized packets. Updated the master roadmap in this worktree.
- Joe approved implementation with Go go go. Added a universe-local revision session/receipt repository, allowlisted saved-field proposal and explicit accept/reject preview/apply service, and mounted service construction and basic HTTP operations. Apply journals changed fields and resumes after a write before acknowledgement; recovery status and keep-applied terminal action are exposed.
- The current implementation is incomplete against the approved plan: it does not yet provide AI/AIWorkflow attempts, additive scene/element/subscene operations, complete shared-field impact analysis, a revision review UI, accepted-source validation, or the required fault/completed-image matrix. The NarrativeRepository write/delete boundary rejects mutations while a revision marker is active; only the matching revision executor context can write. Inventory-journal callback paths need integrated testing. Do not use this as a complete release or mark issue acceptance criteria complete.
- Validation checkpoint: verified Python 3.14.6; changed Python modules compile; existing `narrative.js` syntax and `git diff --check` passed. Disposable temporary-repository checks passed create/propose/preview/apply/repeat, foreign-universe rejection, and active-marker refusal for ordinary writes with matching executor success. The approved full suite printed 19 passing scenarios and one failure in `workflow-character-wizard.spec.mjs`; the failed scenario passed alone on rerun. Both runner invocations hung during teardown and were interrupted after the scenario output, so the exact failure/exit state and full suite are not established. Narrative S1/S3 and animation, finishing and zine passed in the full run. Existing regressions do not cover the new revision contract. No disposable service/HTTP/fault/finished-image matrix has run.
- No permanent scenario, normal library edit, model request, render, merge or deployment has been performed. Keep the plan active and report the remaining implementation work as a blocker at any handoff.
