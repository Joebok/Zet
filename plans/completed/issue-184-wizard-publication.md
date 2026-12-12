# Publish reviewed story wizard drafts into Narrative

Status: implementation complete on draft PR #211, ready for review; all seven packets and approved validation are complete. Merge and deployment remain unapproved.
Related issue: [#184, M7](https://github.com/Joebok/Zet/issues/184).
Master: [assistance roadmap](zet-assistance-roadmap.md). Downstream: [#185, M8](https://github.com/Joebok/Zet/issues/185).
Prepared: 2026-12-11. Inspected fetched `origin/main`: `f061f7db254ecc9f7bb3d59d17823483bb995ad2`.
Ownership: `codex/issue-184-wizard-publication`, isolated worktree `C:/Users/Joe/.codex/worktrees/issue-184/Zet`.
Authority: Joe approved the plan with Go go go on 2026-12-11. Implement the approved scope through draft PR review; merge and deployment remain unapproved.

## Goal and usable stopping point

Joe can review a complete accepted wizard draft, optionally choose same-universe visual references, study links and story continuity, then create one ordinary Narrative story with ordered scenes, elements, backdrops, interaction subscenes and final assembly targets. The dashboard opens that story for normal editing and production. Existing portable v1 download/import remains useful independently.

Creation saves authoring records and evidence only. It never writes prompts, starts AI/image work, constructs assembly layers, selects candidates or locks images. Updating completed stories, publishing another revision into an existing story, destructive rollback, automatic matching and M8 revision operations are excluded.

## Verified current behavior

- M6 [PR #209](https://github.com/Joebok/Zet/pull/209) is merged, with head `046e792b8186e61af9fe3d502663c132e2a07b51`; this plan starts from its merge `f061f7db`. Earlier M6 planning comments and pending-approval roadmap prose are superseded. Deployment and manual acceptance are not established by this planning pass.
- `NarrativeStoryWizardService` owns revision-fenced session v1 saves, proposals, accepted visual scenes, selected source studies and optional source-story/scene mappings. Its `preview` delegates to the importer; `export` produces deterministic portable v1 bytes after completeness checks. `NarrativeStoryWizardRepository` binds the session to the universe.
- M6 sources are drafting context. They do not bind a draft element to a study or participant and do not contain destination continuity facts. Accepted constraints are text, not typed M5 facts. `study_binding_revision` on an element counts binding changes, not changes to study content.
- `NarrativeStoryboardImportService.import_storyboard` is the sole portable materializer. Exact raw-byte digest owns file-import identity and deterministic IDs; source bytes and a building/complete receipt are stored in `_state/NarrativeStoryboards/<digest>/`. It creates normal records through `NarrativeRepository`, preserving image-free assembly creation.
- Completed import retries reopen the destination without rewriting it. Incomplete recovery compares selected fields, but has no full per-write pre/post evidence or public request-local ID map. Its building loop retains a story snapshot while writing child files. Extend this boundary rather than calling normal `create_target`, which initializes assembly layers, or reproducing materialization in the wizard.
- `NarrativeSceneService.library_asset`, `element_asset` and `save_element` own Inventory/reference binding; `set_element_study` owns explicit same-universe study binding. `NarrativeStudyService.context_snapshot` owns selected study fields and content revisions. `NarrativeContinuityService.save` owns revision-fenced continuity v1 validation and persistence against real scene/element IDs.
- `NarrativeRepository.lock` supports nested same-thread calls; atomic replacement is per file, not a multi-record transaction. Story membership changes must preserve revision and unrelated fields.
- Wizard and continuity presentation/actions currently live in `zet/web/static/narrative.js`; routes are in `narrative_router.py`. Wizard preview is currently a JSON breakdown, with no direct publication controls.

## Observable acceptance

1. Review shows ordered scenes, elements, group membership, backdrop/assembly direction, visual settings, every chosen reference/study/participant link and every unresolved gap before Create story.
2. One accepted session publishes to one destination. Two different sessions with identical visual bytes can create independent stories. File import retains its exact-byte deduplication behavior. Neither route silently adopts the other's destination.
3. Same-request repeats, concurrent tabs, response loss, process restart and interrupted writes return/resume the same destination without duplicate records. A completed publication only reopens it, even after ordinary manual edits.
4. An incomplete destination edited outside publication is preserved and conflicts visibly before further writes. Recovery offers Resume unchanged work, Open partial story, or explicitly Keep partial story and stop publication. No force overwrite, automatic undo, deletion or replacement destination is offered.
5. Explicit visual references and study identities are validated by existing universe-owned services. Unchosen/unknown/ambiguous matches remain named gaps and do not block an otherwise complete visual draft. A chosen invalid link blocks confirmation until removed or reselected.
6. Reviewed continuity uses destination IDs, retains selected study revision evidence and opens in the existing story continuity workspace. Drafting context/history is never promoted to story facts or appearance prose automatically.
7. Normal file import and manual authoring work as before; created targets have no prompts/jobs/candidates/layers/selections/locks. Ordinary prompt freshness and finished-image policy continue unchanged.

## Architecture and proposed contracts

All names below are proposed M7 interfaces, not claims about delivered APIs. Set these shared boundaries before implementing packets.

### One create/recovery owner, two identity adapters

Keep public file `preview(raw)` and `import_storyboard(raw, expected_digest)` compatible, including raw-byte identity, deterministic IDs and return fields. Extend `NarrativeStoryboardImportService` with an internal normalized create plan and journal executor used by both file import and wizard publication. Do not create another scene/target builder, generic transaction engine or universal mutation service. A small adjacent contract module is appropriate for bounded publication-envelope validation; persistence and recovery stay with the importer.

The wizard adapter uses identity `(universe_id, wizard_session_id)` rather than the exported-file digest. Server-reserved deterministic IDs are derived from that namespace and fully qualified scene/element/group keys. Return versioned maps for story, scenes by scene key, elements by scene/element key, targets by scene/kind/group key, and continuity participants/facts by their publication-local keys. Names and client-supplied record IDs never establish ownership. Same element keys in different scenes remain distinct.

Store wizard publication evidence below `_state/NarrativeStoryboards/wizard/<session_id>/`; retain existing file receipt paths. A receipt v2 records owner kind/universe/session, immutable accepted revision and envelope digest, source snapshot hashes, destination ID/map, ordered operation intent/outcomes, last failure/conflict and status `building`, `conflict`, `complete` or `kept_partial`. The exact accepted session snapshot and exact v1 source bytes are stored before any destination write; provider attempts/history remain in the original session and are referenced as evidence. The publication snapshot includes accepted fields and source selections, with pending/rejected proposals clearly non-authoritative.

Keep one authoritative journal. The wizard session gets an optional `publication` pointer with its own version 1 and receipt identity; it does not duplicate operation state. Missing pointers preserve existing v1 sessions. Store a separate optional version-1 `publication_review` block for saved reviewed mappings; it is revision-fenced, bounded and excluded from portable v1 output. The importer journal can reconstruct a missing session pointer after a crash. Invalid/unknown versions fail visibly and preserve files.

Read existing receipts compatibly. Completed legacy file receipts remain reopen-only. For legacy building receipts, reconstruct and verify the importer-owned initial records and membership against the saved source before attaching v2 recovery evidence; an ambiguous difference stops for review. Never invent a previously accepted hash for arbitrary existing content. The v1 portable parser continues to reject unsupported provenance properties.

### Explicit review and admission

`NarrativeStoryWizardService` owns `save_publication_review`, `publication_preview`, `publish`, `publication_status` and `keep_partial` adapters. The importer owns their create/recovery operations. These methods use existing domain validators, not parallel Inventory/study/continuity rules.

The review block has these bounded sections:

- Element mappings keyed by scene key plus element key: at most one visual binding (`asset_id` or `reference_key`) and one optional `study_id`, with explicit selected study fields where used by a participant. Capture resolved asset identity and current selected study revision/digest in the server preview. Reuse the existing Inventory picker/client and source resolver. No fuzzy match or background catalog scan is needed; Joe explicitly chooses or leaves unassigned.
- Optional continuity v1 expressed in local keys: explicitly reviewed participants, scene participation/viewpoint and facts/constraints. Use existing M5 field meanings and bounds (64 participants, 512 facts, 256 KiB); local scene keys replace scene anchors until materialization. Map participant/fact keys to server IDs. Study fields and story interpretation remain separate from visual appearance.
- Optional source participant/study offers come only from explicitly selected M6 sources. Selecting drafting context alone accepts no destination links. Show chosen fields/current revision and require confirmation. Do not copy a source story wholesale, its reviews, later/restricted facts, transcripts or free-text constraints into continuity. Facts can be explicitly entered/reviewed in the supported continuity editor; unsupported/unmapped anchors are visible errors. Destination reviews start empty.

Share continuity validation with `NarrativeContinuityService`: extract its pure structure/identity validation enough to check a proposed destination graph before writes, with the existing service still owning runtime source checks and final save. Translate local keys to the reserved server IDs before validation. Do not implement a second continuity resolver or relax its contract. Apply element references through `save_element`, studies through `set_element_study`, and final continuity through `save`, with idempotent pre/post checks from the shared journal.

Preview is read-only and returns a versioned structure tree, mappings, gaps, source diagnostics, destination information and a digest of the exact accepted content plus review choices and current relevant source projections. It does not submit models or reserve destination files. Reference pixel inspection uses existing universe-owned APIs. No mandatory rendered-image reference is introduced.

Apply requires the saved session revision and preview digest, no unsaved editor changes, a complete visual draft and no RUNNING, QUESTIONS or REVIEW proposal. Joe must settle/cancel outstanding drafting first. Re-read session, review choices, source bindings and relevant study/continuity projections under existing domain locking before reserving the immutable publication. Changed chosen sources require another preview; missing unchosen sources remain warnings. Once publication begins, fence all session authoring/proposal admission and late collectors against its pointer. This freezes the accepted source, not the destination's ordinary editor.

After `complete` or `kept_partial`, retain the frozen session for evidence/export and present Open story. Revising that destination belongs to ordinary authoring or M8; M7 does not republish another revision of the same session. Before any publication starts, ordinary wizard editing and export remain unchanged.

### Recoverable writes and manual edits

Use lock order wizard session then Narrative repository when both are needed. Never acquire the wizard lock from an importer/domain callback already holding Narrative. Importer execution never calls wizard persistence; the adapter updates its pointer outside the importer call with the already-held outer wizard lock. Source validators use existing study/catalog locks and transactions with their established order; do not introduce reverse callbacks or long-lived catalog transactions.

Build the complete typed authoring plan before destination mutation. For every mutation, persist the intended operation with normalized pre-state and exact expected post-state/hash before calling its domain writer, then record acknowledgement. Include story/scene membership and revisions, reference/study bindings, continuity and provenance in this evidence. Preserve unrelated fields when writing parents; re-read the parent rather than using a pre-child snapshot.

On retry, first validate all already-owned records and the outstanding step under the Narrative lock. Current state equal to pre-state means execute; equal to post-state means the write committed before acknowledgement and can be acknowledged without repeating it. Any third state, unexpected extra membership, foreign identity, missing previously acknowledged record, source binding conflict or image work on an incomplete target stops before more writes. Never recreate deleted acknowledged records automatically. Normalize only documented repository defaults, not user-authored fields, out of comparisons.

Keep the create sequence explicit: reserve journal and IDs; create image-free visual records and ordered memberships; apply reviewed element bindings; save remapped continuity; save source provenance; mark complete; repair/update session pointer. Domain call outcomes and revision increments must be captured so a crash between any two files is decidable. No all-files atomicity is claimed.

Resume needs no model execution and uses frozen accepted inputs, never a newly edited draft. Revalidate still-unwritten chosen bindings with their domain owner; source changes requiring a different mapping cannot rewrite an in-flight intent. Joe can keep the partial destination and finish it manually. `keep_partial` is an explicit revision/receipt-fenced terminal action retaining every record and the receipt; repeated calls are harmless, publication never resumes afterward, and the UI discloses which steps were not completed. It does not mark publication successful.

Use synchronous, bounded create/resume calls and existing action feedback; this is filesystem authoring, not an AI queue workflow. Limit each call to one scene's bounded create/binding steps or the bounded story finalization step. While its view remains active, the browser can await successive apply/resume calls against the same immutable publication identity and envelope digest, showing saved progress between calls. Leaving the view prevents further calls; the last committed batch remains resumable. On failure or lost response, status is an on-demand journal read. No idle polling, startup auto-publication or new background worker is needed.

### Thin transport and ordinary handoff

Add guarded routes under `/api/narrative/story-wizards/{session_id}/publication`: `PUT /review`, `POST /preview`, `POST /apply`, `GET` status and `POST /keep-partial`. First apply carries the saved session revision and preview digest; resume carries the server-returned publication identity and immutable envelope digest. Keep-partial additionally checks the observed journal state revision. Routes pass to the focused service and use existing error conventions. Do not accept browser-provided destination IDs or filesystem paths. Explicit universe context is required and header/query disagreements fail before mutations.

Use a focused `story_wizard_publication.js` presentation module mounted from the existing wizard view rather than duplicating the wizard controller. It renders the structure/mapping review, optional continuity editor, chosen reference previews, gaps, source changes, busy/error/recovery state and terminal handoff. Reuse `inventory_client.js`/`image_inventory_picker.js`; keep all mapping decisions and validation on the server. Dirty draft/review changes require save and fresh preview. Two-tab stale responses cannot replace the currently displayed revision. Disable duplicate submission while retaining server idempotency.

After completion, navigate through the existing Narrative story route with the captured universe and created story ID. Resume and Open partial story use the same normal workspace. Incomplete destinations remain visibly identified in wizard review; ordinary manual editing is permitted but will stop automated recovery. Portable download and the file-import UI retain their existing explicit workflow.

## Impact and knowledge ownership

Implementation touches the importer/contract, wizard service/repository, continuity validation and existing element binding owners, Narrative router, wizard presentation and scoped CSS. Keep `ZetApp` construction unchanged unless a helper needs an existing app-owned dependency. Narrative production, prompt compilation, selection/locking, animation/zine and image library schemas need no behavioral change.

Update `Docs/STORY_WIZARD_GUIDE.md`, the relevant sections of `Docs/COMPONENTS/NARRATIVE.md`, `Docs/DATA_MODEL.md`, `Docs/INVARIANTS.md`, `Docs/CODE_MAP.md`, and the master roadmap. Add one ADR for session publication identity, immutable accepted evidence and conflict/keep-partial policy; preserve ADR 0057's file identity and ADR 0084's historical M6 scope with explicit follow-up links. Record revision-bound evidence in the completed milestone plan; update `Docs/Testing.md` only for actual validation evidence or a changed documented testing boundary.

## Implementation packets

Each packet is one bounded responsibility for sequential implementation by one agent. No delegation or permanent tests are authorized. All statuses below are pending.

### WP1 - Versioned publication and mapping contracts

Status: complete.

- Dependencies: approved plan.
- Files: `narrative_story_wizard_contract.py`, a focused `narrative_storyboard_publication_contract.py` if needed, `narrative_story_wizard_repository.py`, `narrative_continuity_service.py` validation boundary.
- Work: define bounded review/envelope/receipt v2/local-to-record maps, source evidence, optional session pointer and legacy read rules; share pure continuity graph validation with existing save.
- Acceptance: old wizard v1 sessions and portable v1 files still load; malformed/foreign/local-key conflicts fail before writes; preview can validate continuity against a reserved destination graph without saving it.
- Validation: disposable contract checks at `test-results/issue-184/contracts.py`, run with verified Python 3; Python AST and diff checks. Include scene-local duplicate element keys, invalid viewpoint/anchor, study binding versus study content revision and oversized review inputs.

### WP2 - Shared image-free visual creation

Status: complete.

- Dependencies: WP1.
- Files: `narrative_storyboard_import_service.py`, `narrative_repository.py` only for a necessary shared persistence helper.
- Work: extract one typed creation plan/executor, separate file/wizard identities, reserve ID maps, keep existing file APIs and image-free defaults, create versioned intent before destination files. Preserve story revisions and reread parent memberships.
- Acceptance: file imports retain exact-byte deduplication; different wizard sessions with identical bytes remain independent; scene/group order and target defaults match the existing importer; no prompt/job/layer/candidate creation.
- Validation: disposable `test-results/issue-184/materialization.py` using actual importer/repository; include file import and wizard adapter outputs, complete-repeat preservation, changed raw bytes and no alternate builder. No production config.

### WP3 - Journal replay, conflict and terminal recovery

Status: complete.

- Dependencies: WP2.
- Files: importer journal/executor and receipt validation from WP1; wizard pointer persistence where needed.
- Work: pre/post state evidence, missing-ack replay, full owned-record checks, legacy receipt handling, recoverable failure detail, completed reopen-only and `keep_partial` terminal transition.
- Acceptance: fault injection before/after each write class resumes one destination; response loss and competing callers do not repeat mutations; manual field/membership/image changes and deleted acknowledged records stop before further writes. Complete retries preserve later manual edits and image work. Keeping partial work never deletes or reports success.
- Validation: disposable `test-results/issue-184/recovery.py` with real files/domain calls and injected failures, including receipt corruption, late pointer failure, source-copy failure, story/scene/target acknowledgement and legacy building receipts. Compare bytes/records before rejected resume.

### WP4 - Reviewed binding, continuity and wizard admission

Status: complete.

- Dependencies: WP1-WP3.
- Files: `narrative_story_wizard_service.py`, importer binding steps, existing scene/study/continuity owners only where shared validators require extension.
- Work: save review choices, build digest-fenced preview, resolve explicit Inventory/study offers, translate continuity, journal domain saves, freeze accepted source and fence all mutators/collectors after publication starts. Keep context selections separate from accepted destination canon.
- Acceptance: chosen references/studies are same-universe and inspectable; stale choices require review; unassigned elements remain named gaps; study/continuity survive publication without altering appearance; no context/history is implicitly accepted. Old export stays byte-compatible for the same visual content.
- Validation: disposable `test-results/issue-184/bindings.py`; actual Inventory/study/continuity service fixtures, source changes between preview/apply and during recovery, repeated study/continuity operations, participant reuse across scenes, no source-story mutation, late AI answer fencing and export/parser equivalence.

### WP5 - Guarded publication API

Status: complete.

- Dependencies: WP4.
- Files: `narrative_router.py`; existing universe-family registration only if inspection shows the new routes are not covered.
- Work: expose the proposed route family as thin adapters with revision/digest/owner checks and read-only status; preserve file routes.
- Acceptance: missing/foreign/disagreeing universe, stale revision/digest and forged destination identifiers reject without mutation; duplicate apply and status-after-response-loss return the same journal/destination.
- Validation: disposable `test-results/issue-184/api.py` against the existing prepared fixture server. Exercise actual HTTP transport, not only service calls. Verify request logs contain no model/render dispatch.

### WP6 - Review, recovery and normal workspace handoff

Status: complete.

- Dependencies: WP5.
- Files: `narrative.js`, new focused `story_wizard_publication.js`, `narrative.css`; `narrative.html` only if its module loading/layout requires it.
- Work: structure review, explicit optional Inventory/study/continuity mapping, saved-choice feedback and fresh-preview confirmation; busy/stale/conflict/partial states; resume/open/keep-partial actions; preserve export and file import.
- Acceptance: a complete draft publishes and opens the ordinary story; refresh/two tabs/response loss remain safe; gaps and selected references are readable on desktop and at 600 px; unsaved inputs cannot be silently published. Terminal sessions expose evidence/export and Open story without implying M8 support.
- Validation: disposable `test-results/issue-184/browser.mjs` against the prepared fixture with screenshots inspected; test one fully mapped story, one no-reference story, one interrupted/edited partial destination and duplicate click/two-tab conflict. Run `node --check` on changed JavaScript.

### WP7 - Integrated regression, evidence and documentation

Status: complete.

- Dependencies: WP1-WP6.
- Files: affected knowledge owners listed above, master roadmap and this plan; implementation fixes only within these contracts.
- Work: run representative real-boundary checks, normal authoring/file import regression, completed-image preservation check, approved baseline; reconcile M7/M8 and document actual interfaces/limitations. Record candidate revision, complete/archive only this milestone plan and prepare the review handoff.
- Acceptance: all issue criteria have evidence or explicit limitations; original master outcomes remain intact; M8 has accurate delivered mapping/recovery contracts; no new maintained scenario, dependency, merge or deployment occurs without authority.
- Validation: commands below, final diff review and `git diff --check`. Draft PR delivery follows the issue workflow after implementation approval. Test deployment/acceptance is optional unless Joe separately requests it; there is no model-quality claim for this deterministic publication feature.

## Validation commands and evidence limits

Keep `ZET_WORKER_MODE=1` in every coding/test shell. Use verified Python 3 and the worktree's isolated fixture environment; never load repository-root production config or use live/test writable storage. Prepare declared dependencies with the documented `zet.scripts.prepare_issue_workspace` flow when implementation checks need it.

Planned disposable scripts above are implementation deliverables under ignored `test-results/issue-184/`, not existing commands or permanent coverage. Execute each with the prepared verified Python 3 interpreter; use the existing fixture/browser tools rather than adding dependencies. Keep all tests serial across worktrees.

Existing regressions:

```powershell
$env:ZET_WORKER_MODE = '1'
npm.cmd run test:e2e -- fast.spec.mjs --grep 'library and narrative authoring|narrative interview'
npm.cmd run test:e2e -- workflow-narrative-finishing.spec.mjs
npm.cmd run test:e2e
git diff --check
```

S1 covers ordinary authoring/save/reload; S3 covers prompt/render/retry/assembly; finishing covers confirmed lettering and locked output. They do not establish importer replay, new mappings or wizard UI contracts, hence the disposable checks. In an isolated representative completed-image fixture, compare selected/locked identities, artwork hashes, frozen prompt/input records and ordinary review eligibility before/after completed publication retries and a rejected partial-resume attempt. Do not hash or scan the normal library.

No live provider/render check is needed for publication. If Joe requests Test deployment or live creative acceptance later, record its authorization and revision separately; synthetic/fixture results do not establish creative quality or actual deployed state.

Observed planning and implementation evidence, 2026-12-11:

- CLI confirmed M6 merged and fetched main; worktree/feature branch verified before writes. No retained #184 worker claim or existing #184 branch/worktree was found; another issue's worker state was left untouched.
- The repository's open-PR listing was empty during reconciliation, so no pending PR interface changes were available to integrate into this plan.
- Disposable verified Python 3 check used the actual portable example, importer and repository in a temporary directory: PASS, 2 scenes / 6 targets; exact-byte repeat reopened the same destination; a completed-story manual brief edit survived; targets had no prompts/jobs/candidates/layers/selections. Temporary data was removed automatically.
- Current source/route/schema/test assertions were inspected. All 35 local Markdown links across the plan and reconciled roadmap resolved; seven implementation packets were prepared; new text has no en/em dashes; staged whitespace check passed. These are planning checks only.

## Risks, decisions and approval

- Effort is reassessed from Medium to large to Large: seven bounded packets are needed because receipt fencing, local identity mapping and accepted-versus-context review cross existing owners. This changes the implementation breakdown, not the requested outcome.
- Conservative conflict policy can require manual completion after a benign edit. That is preferable to guessing which incomplete records may be overwritten; an automatic merge/reset facility is outside M7.
- New optional typed continuity is reviewed in the existing JSON style. A graphical continuity editor, automatic context-to-fact inference and source-story cloning are outside scope. This avoids silently treating M6 inputs as accepted destination canon.
- Receipt/source evidence is authoritative for retry, not a source of current render eligibility. Once complete, no lineage scan, equality check or source refresh may rewrite completed images or block ordinary selection/locking.
- The one-destination/frozen-session policy and explicit keep-partial action are proposed here for Joe's plan approval. No unresolved prerequisite blocks planning; material changes to these policies require a plan revision before implementation.

## Progress and final result

The approved scope is implemented across seven packets. Publication uses the shared image-free importer, explicit visual/study mappings, typed continuity translated through `NarrativeContinuityService`, frozen wizard state, guarded API/UI handoff, per-file write receipts and source evidence. Recovery handles reserved pointers, receipt replay, acknowledged-record deletion, manual conflicts and terminal keep-partial. Disposable service and browser journeys cover publication, same-destination recovery, two-tab conflict, partial retention, mappings, continuity and source changes. Merge and deployment remain unauthorized.


## Implementation checkpoint, 2026-12-11

- Delivered in the current candidate: wizard session publication identity distinct from file digest identity; importer path reuse; wizard preview/apply/status/keep-partial routes; complete repeat returns the same story; completed wizard edits are fenced; ordinary story URL handoff; basic publication UI.
- Disposable Python fixture using the actual wizard, importer and Narrative repositories passed: 2-scene publish, status, repeat reopen and wizard freeze. Another disposable importer fixture passed distinct same-export session destinations, file identity preservation and no image work.
- Approved baseline `npm.cmd run test:e2e`: 20/20 passed in 2.4 minutes. Python 3 compilation, `node --check zet/web/static/narrative.js`, and `git diff --check` passed at the recorded run.
- Follow-up checkpoint: explicit Inventory/study map validation and application passed against service fixtures (2 mapped elements). Open scope gaps: per-file intent/acknowledgement and binding-step receipts, independent source snapshot hash/revision capture beyond the immutable accepted-envelope digest, and browser review of mapping/recovery states. Scene-level intent/post digests and session-pointer retry reconciliation now cover the regular story-create path. The current JSON mapping editor needs usability review against the approved picker-oriented plan. Current status is in-progress, not complete. No permanent scenario or dependency was added.


### Continued implementation checkpoint

- WP1 partial: version-1 element mapping list, server validates selected Inventory asset/logical reference and study IDs, publication digest binds the mapping choices, and session elements apply via existing save/bind methods. This does not yet capture source revision/checksum evidence or classify invalidated chosen sources during recovery.
- WP4 partial: optional visual/study element mapping is wired through a JSON review field; API revalidates before save and apply. Continuity/participant/fact key translation is implemented through the existing continuity service; check its browser workflow.
- WP5 extended: guarded PUT review endpoint added. WP6 has a basic JSON mapping control. No Inventory picker, graphical continuity editor, or recovery browser journey has been delivered yet.
- Disposable service check: two element study mappings survived publication; two scenes materialized. Approved baseline rerun is in progress.

- Continued disposable continuity fixture passed one participant, one scene binding and one anchored fact through the actual `NarrativeContinuityService` validator; all published references resolve to server-assigned IDs.
- Importer resume preflight now scans owned scene/element/target memberships and authored fields before continuing, rejecting foreign/manual additions and image work before the next write. Dedicated injected-failure verification is pending.

- Final approved baseline rerun after continuity/preflight changes: `npm.cmd run test:e2e` passed 20/20 in 2.2 minutes. Python 3 compilation, browser JavaScript syntax and `git diff --check` passed.
- Attempted to create/run a temporary Playwright browser journey for the wizard, then remove it; command execution was blocked by the tool policy before file creation. No temporary scenario was left behind. Browser review remains unverified.
- Disposable importer fault injection interrupted a target write, added a manual element to the incomplete scene, then confirmed resume detected the conflict before continuing and preserved the building receipt.
- Completed-image fixture check: after import, a selected/locked candidate with frozen prompt was added to a target; complete publication retry returned the existing story and preserved the exact target record. No real-library image bytes were read.
- Immutable-evidence fixture passed same-evidence repeat and rejected changed review input; each completed scene had a saved intent/status/post digest.
- Binding-step fixture passed: two study-linked elements plus one participant/scene/fact continuity projection wrote five durable binding-operation receipts; repeated publication reopened the completed story.
- Source evidence now records SHA-256 for chosen image bytes, selected asset catalog-record digests, current logical-reference resolution, study revision/content digests, and selected continuity study projections. Publish fences still-unwritten bindings against that evidence while allowing completed binding receipts to resume without depending on later source edits.
- A disposable Python service check confirmed asset/study evidence capture, stale-image rejection, and completed-step recovery after a study revision changed. No live or normal-library image bytes were read.
- A per-element Inventory search and study selector is now mounted in the wizard review. It uses the existing `/api/narrative/library` owner, preserves explicit asset-versus-logical-reference choices, and serializes only selected bindings into the existing revision-fenced review request. Continuity remains an explicit JSON review.
- Approved baseline `npm.cmd run test:e2e` passed 20/20 in 2.4 minutes after the review UI, unsaved-draft guard, Enter-to-search and live result announcements were added. JavaScript syntax, Python 3 compilation, and `git diff --check` passed.
- A disposable Playwright browser check exercised two element searches, exact-image choices, a logical-reference choice, study selection and hidden review serialization. The flow passed at 900 px and 600 px; inspected screenshots are in ignored `test-results/issue-184/`. This does not cover the full dashboard route, publication apply/recovery, or two-tab behavior. The user's existing Zet Chrome session on the older deployed revision was left untouched. Legacy partial-receipt reconciliation and full browser recovery acceptance are still open. Do not mark WP6/WP7 or M7 complete yet.
- Materializer writes now journal intent and expected serialized JSON digests for story creation, scene creation/elements/memberships, target creation and story scene membership. A disposable actual-repository fault injection crashed after a target file write and resumed successfully, completing 15 per-file operations and two scene receipts. Receipt validation rejects malformed file-operation records. This does not yet cover full browser recovery or legacy partial-receipt reconciliation.
- A second disposable recovery check added an unrelated field to a target after the crash; resume rejected the changed record before another repository write and preserved the manual edit.
- Approved baseline `npm.cmd run test:e2e` after the importer journal change passed 20/20 in 2.5 minutes. Python compilation, browser JavaScript syntax and `git diff --check` passed. A focused source-evidence fixture also confirmed a selected catalog-record change blocks unapplied mappings and completed bindings can resume after that change.
- Disposable full-dashboard publication passed after saving a two-scene draft, confirming the unsaved-draft guard, creating the ordinary story with unassigned references, and opening its Narrative workspace. Two simultaneous tabs created one destination; the stale tab received the expected conflict. A reserved pointer without an importer receipt resumed in the dashboard and completed the same publication. A legacy partial receipt without `file_operations` resumed successfully; keep-partial rejects a reservation with no story and repeated terminal calls do not advance the session revision.
- Final approved baseline `npm.cmd run test:e2e` passed 20/20 in 2.5 minutes after the reserved-pointer and keep-partial changes. Python compilation, JavaScript syntax, and `git diff --check` passed. No permanent test or dependency was added.
- A disposable crash-recovery sweep injected failures around 14 repository write points (30 injected faults) and resumed the same destination. A deleted acknowledged story, scene, element, target or membership was rejected before any additional repository write. The complete-story retry ordering was corrected so later legitimate scene changes do not invalidate completed receipts.
- A disposable continuity integration check confirmed invalid fact status is rejected before review persistence and valid continuity is checked using the existing domain validator against reserved destination IDs and a virtual scene map. Publication and apply share one local-key translation path.
- Final approved baseline after continuity preflight, deleted-record guards and malformed-review-input handling: `npm.cmd run test:e2e` passed 20/20. Three malformed service payloads returned validation errors without writing the session. Python 3 compilation for affected services, `node --check` for changed browser modules and `git diff --check` passed. A fixture queue-recovery `PermissionError` was logged during one passing scenario; it did not fail the scenario or suite. No permanent scenario or dependency was added.
- Remaining boundary: source/evidence file creation is guarded by immutable source and evidence digests, but individual writes to those two files are not separately journaled. A global catalog revision is not captured; selected binding sources are instead revalidated by identity and digest. Test deployment, manual Test acceptance and merge have not been requested or performed.
