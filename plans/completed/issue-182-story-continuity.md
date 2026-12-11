# Issue 182: Story briefs and ordered narrative continuity

Status: implementation complete; Test candidate deployed and awaiting Joe's manual acceptance. Draft PR #204 remains open for review. Joe approved the plan with “Go go go” on 2026-12-10.
Related issue: [#182](https://github.com/Joebok/Zet/issues/182), M5 of the [master roadmap](../active/zet-assistance-roadmap.md).
Prepared: 2026-12-10. Inspected baseline: fetched `origin/main` at `0ac166b9`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-182/Zet`.
Branch: `codex/issue-182-story-continuity`.
Authority: Joe approved implementation of this plan with “Go go go” on 2026-12-10. Seven Luna sized packets below are sequential responsibilities, not delegation authorization. Merge and deployment remain separate decisions.

## Goal and stopping point

Provide a manual story workspace where Joe can edit intent, accepted constraints, optional study participation, story-specific interpretation and facts that change along the existing scene sequence. Ask and current Narrative interviews/prompt writing can consult the appropriate bounded snapshot. Reusable studies, local visual direction and finished images retain their own authority.

This milestone must work without M6-M9. It adds no wizard, autonomous story changes, historical reconstruction, manuscript system, simulation, new dependencies or permanent tests. Existing stories without continuity remain usable without migration or extra setup. Existing image generation remains an explicit action.

## Verified current behavior and prerequisites

- `zet/models/narrative.py:NarrativeStory` stores `brief`, ordered `scene_ids`, scene-text style and provenance. There is no story revision or continuity record. `NarrativeRepository` stores atomic files beneath universe-local `NarrativeStories` and uses one workflow lock; no global Narrative schema version exists.
- `NarrativeSceneService.create_story/update_story/create_scene/copy_scene/delete` own manual story mutations. Reorder validates a permutation of current IDs; creation/copy append. Copy assigns new scene/element/target IDs, retains authoring and strips production state. Scene elements are local identities with optional study bindings. There is no automatic cross-scene actor identity.
- The storyboard importer writes records and appends scene IDs directly under its existing recoverable create boundary. `StoryAnimationService` consumes ordered scene sources but owns separately edited shots. Neither becomes a second continuity owner.
- M2 #179 and M3 #180 are delivered on main. `NarrativeSceneService.ask_context` reads saved/editor values without invoking repair-producing `target()`, sharing `_effective_ask_visuals`. `AskContextService.preview` enforces explicit universe, offer allowlists, a 64 KiB offer and 16 KiB context ceiling. Send recomputes the preview digest; General Chat freezes exact per-attempt preparation for both provider paths.
- M3 study v1 and M4 #181 are also on main. PR #198 merged on 2026-12-10, with head `0229741b`. `NarrativeStudyService.context_snapshot(study_id, fields)` exposes explicitly selected established fields and the current revision. Study assistance/transcripts/proposals are not accepted facts. M4 remains optional to this milestone.
- `narrative_prompt_service.visual_elements` excludes study metadata from visual inputs. `llm_request` intentionally excludes whole-scene intent from target requests. Preserve both boundaries.
- `NarrativeGenerationService.start` captures detail, references and guidance; replay uses frozen detail. Prompt publication compares `prompt_input_basis`, while interview Apply compares field values and mode. Continuity therefore needs an explicit captured basis and Apply check; adding prose to a prompt alone is insufficient.
- `GeneralChatService._prepare_attempt` currently includes the full preceding conversation and every preceding authoring context. `llm_request` includes prior target interviews. A filtered current snapshot alone cannot prevent future facts leaking through earlier discussion.
- `narrative.js` has story title/brief editing, scene order controls, scene copying, animation and scene/target Ask offers. Story-level Ask is absent. New behavior belongs in a focused UI module, with current controller lifecycle and save integration.

Relevant knowledge: [Narrative](../../Docs/COMPONENTS/NARRATIVE.md), [data model](../../Docs/DATA_MODEL.md), [invariants](../../Docs/INVARIANTS.md), [AI Jobs](../../Docs/COMPONENTS/AI_JOBS.md), [UI style](../../Docs/UI_STYLE_GUIDE.md), [Testing](../../Docs/Testing.md), [finished-image policy](../../Docs/DECISIONS/0045-finished-image-source-policy.md).

## Proposed architecture and interfaces

The following decisions are proposed for approval with this plan. They preserve the issue's outcomes; they are not delivered APIs.

### One story owner, optional continuity v1

Extend `NarrativeStory` with a monotonic `revision` and optional `continuity` object with its own `version: 1`. Legacy reads supply defaults without saving. Keep `brief` as the existing story-intent prose; do not duplicate it in another dossier. Store continuity in `story.json` so manual fact edits, participation, review acknowledgments and their revision commit atomically.

Introduce a focused `NarrativeContinuityService` constructed in `ZetApp`, using `NarrativeSceneService.repository`, its lock and persistence boundary. It owns continuity validation, resolution and review bases. Existing scene service remains the owner of scene/target creation, ordering, deletion and visual edits. Routes delegate; UI never calculates effective facts. No new repository, queue, journal or generic assistance executor is needed.

Proposed continuity record:

| Part | Contract |
| --- | --- |
| Participants | Stable story-local ID, display label, optional study ID, explicitly selected established study fields and last reviewed study revision, plus story-only interpretation prose. A participant may have no study or image. Two interpretations of one study remain distinct participants. |
| Scene participation | Map keyed by existing scene ID, with explicit participant-to-scene-element bindings and optional viewpoint participant. No second scene list, name matching or Inventory-based identity inference. A study match may be offered to Joe, never applied automatically. |
| Facts and constraints | Stable row ID, nonempty state key, participant subject IDs, accepted/unresolved/note status, text, start anchor (story start or existing scene ID), audience (all viewpoints or explicit participant IDs), and opt-in visible-context eligibility. Constraints use the same scoped rows, not an unrestricted second prompt channel. |
| Review records | Per-scene acknowledgment of a server-computed basis digest. Read-time diagnostics identify changed ordering/prefix, source study revisions, missing bindings and changed authoring assumptions. Accepted facts remain saved even when review is needed. |

Start with explicit storage bounds: at most 64 participants, 512 fact rows and 256 KiB serialized continuity; labels/keys at most 200 characters and individual prose at most 8 KiB UTF-8. Reject unsupported fields, invalid types/versions and oversized writes before persistence. New references must resolve in the current universe; an existing unavailable reference may be retained unchanged or explicitly repaired, never used to smuggle a new foreign ID. Context ceilings remain stricter and unchanged. These are admission limits, not truncation rules.

Revision-fenced continuity saves require the current story revision and reviewed basis digest. Story metadata/order saves send the revision once continuity is enabled; legacy callers without continuity keep existing behavior. All story mutations preserve unknown additive fields and advance the revision on actual change. Initialize/append helpers shared with the importer prevent its direct writes from dropping the new fields; do not generalize its materializer. A no-op does not advance revision. Stale edits return a conflict with refresh guidance and preserve the browser draft.

### Time, uncertainty and knowledge

Facts become true **at the start of the selected scene**, inclusive. A change happening during a scene belongs to the next scene if it is not true at entry. The UI uses that wording. Order comes exclusively from `scene_ids`; stored rows refer to IDs, never numeric positions.

For each state key and subject set, the latest eligible row at or before a scene replaces the earlier row. Reject ambiguous duplicates at the same anchor. An unresolved row replaces the earlier assertion with an explicit unknown, not an inherited certainty. Notes never become facts. Audience filtering happens after resolving the latest state, preventing a restricted later state from exposing an obsolete earlier assertion. Restricted or unresolved values must not appear in omission explanations; report only that context is restricted/unknown.

Story discussion is an explicit author-level scope and can inspect the whole sequence, future rows and restrictions. Scene planning stops at that scene, includes relevant interpretation and selected baseline fields, and applies its selected viewpoint. With no viewpoint, include only unrestricted facts. Do not infer a character's knowledge from appearance or assignment. Target authoring never receives raw story brief, full study biography or interpretation prose: it receives only accepted, reviewed, explicitly visible rows whose subjects all map to assigned target elements, plus explicitly scene-scoped environment rows with no participant subjects. Backdrops receive environment rows only. Assemblies retain their existing source-group/reference boundary; do not inject participant prose into them.

Structured scoping cannot discover spoilers or extra actors buried inside arbitrary prose. Show exactly what will be supplied and require authors to place changing information in anchored rows and classify visible facts. No LLM classifier or semantic guarantee is proposed.

### Projections and review policy

Provide `get_workspace`, revision-fenced `save_continuity`, `review_scene` and pure `context_snapshot` methods on the focused owner. Snapshot inputs explicitly select story/scene/target, viewpoint and purpose (`story_discussion`, `scene_planning`, `target_authoring`). IDs and revision evidence are server-resolved. Snapshot outputs include contract version, scope, included accepted content, source IDs/revisions, relevant-content digest, isolation key and safe review diagnostics. Presentation/provenance metadata is separate from model content.

Snapshot resolution reads authoring files and selected studies, never `story()`/`target()` summaries that inspect candidates or repair records. Validate universe and parent membership, including target membership in its scene. Capture study snapshots without nested inverse study/Narrative lock acquisition; recheck source revisions and the story basis before save/dispatch, rejecting concurrent changes rather than claiming a cross-store transaction.

Acknowledgment captures current scene-prefix order, applicable facts/interpretation, selected study revisions and pure authoring values: scene intent/elements/visual fields and target moment/assignment/override fields. Exclude jobs, candidates, prompts, rendered bytes and assistance session state. Compute these bounded comparisons on workspace entry, explicit refresh or request preparation, never compact job polling. Missing/deleted scene anchors, element links and studies stay inspectable as unavailable; no silent remapping, deletion or fact rewrite.

Insertion/reorder or a changed earlier assumption makes affected scene reviews visibly outdated. An appended scene does not invalidate unchanged earlier prefixes. A future-only edit must not invalidate an earlier scene's effective-content digest. Acknowledge Review records the current basis without rewriting creative prose. Unreviewed/stale continuity is available to explicit author discussion with warnings; scene/target projections omit the affected assumptions and explain the need to review. Existing local authoring and image review remain available.

New/copy/import operations preserve the authoritative order. Copy does not copy story continuity or viewpoint settings by display name; even a same-story copy requires explicit participant mapping/review. Existing deletion protection stays unchanged; removal of a referenced scene/element leaves a visible unavailable continuity link for manual repair. No new destructive cleanup is proposed. Animation shots are not automatically reordered or regenerated.

### Ask, interview and prompt capture

Add a `narrative_story` Ask offer and bounded continuity options to existing scene/target offers. Story continuity uses saved values; unsaved continuity has an explicit Save first state. Preserve M2 editor snapshots for the existing scene/target visual fields and label their mixed saved-continuity/editor-visual basis accurately. A scoped story request can select a scene range or participant subset if the full projection exceeds 16 KiB; partial selection is visible and never silently expands/trims.

Ask continues preview/Send digest checks, exact preparation, current provider admission, immutable per-attempt evidence and universe fencing. Freeze both selected content and source evidence. Changing scope, viewpoint or effective continuity digest starts a new provider-context segment. Keep the visible transcript, but exclude previous segments, including their answers and attachments, from the new request. Include only consecutive matching-segment turns and show the boundary to Joe. Persist the segment start/key with the attempt so Retry repeats its captured prefix. This isolation is activated by continuity scopes; ordinary legacy conversations retain their current semantics. A later return to an old scope starts a new segment, not reuse of an earlier prefix.

Narrative interviews use the same continuity isolation key to choose compatible prior evidence; old/future-scope turns remain visible but are not resubmitted. Raw story-level Ask text never enters target interviews automatically. Existing local visual overrides and reviewed field-replacement authority take precedence. Conflicting continuity produces a question/conflict, never an automatic overwrite of appearance, assignments, references or local visual settings.

Freeze continuity projection v1 and its relevant-content digest in new interview/synthesis/generate jobs alongside existing detail/guidance. Supported Retry/rerun uses the original frozen snapshot; legacy jobs remain replayable without fabricated continuity. Compare current relevant digest at interview Apply and automatic prompt publication, in addition to existing field/mode checks. Stale answers remain inspectable and cannot overwrite or dispatch a newly generated render from obsolete preparation.

Add the relevant visible-continuity content to `prompt_input_basis` only when present, without hashing whole story revisions, labels or review metadata. Thus unrelated future edits do not stale earlier prompts. A changed effective target snapshot can stale a prompt for **new** render admission under the existing policy. Do not retrofit continuity into completed candidates, rewrite their captured inputs, change selection/locking or scan their former sources. Current manual prompt adoption retains its existing meaning and can proceed without continuity.

## Observable acceptance

1. One study's reusable temperament, one story participant's interpretation and a later scene's changed trust state are separately editable and inspectable. Editing the story does not write the study or appearance fields.
2. An early scene contains no later state or restricted knowledge. Repeat after discussing the ending in Ask and in target interview history, and after changing viewpoint. An unresolved latest state does not expose an older accepted value.
3. A two-person target receives only mapped, assigned, reviewed visible facts; an unassigned third participant stays absent. Backdrop and assembly reference order/appearance authority remain unchanged. Nonblank local overrides survive conflicting advice.
4. Reorder, middle insertion, copy, changed study and manual authoring edits expose understandable review needs. Acknowledgment changes review state only. Future-only edits leave an earlier scene current. Unavailable links retain authored text and permit repair.
5. A late or replayed answer cannot overwrite newer preparation. Frozen request evidence still contains its submitted context after edits/restart. A selected/locked completed image retains exact bytes, prompt/provenance and normal review/selection/lock eligibility.
6. An old story without continuity completes the existing authoring/render path. The manual workspace and existing helpers work independently of all later milestones.

## Implementation packets

### WP1 - Story data, validation and atomic manual saves

- Dependencies: none; architecture above approved first.
- Files/interfaces: `zet/models/narrative.py`, new `zet/services/narrative_continuity_service.py`, `zet/repositories/narrative_repository.py`, `zet/app.py`.
- Work: optional v1 defaults, typed bounded validation, participant/fact identities, revision-fenced one-record saves and service construction. Reuse study reads and Narrative persistence. Keep interpretation outside study storage and visual element dictionaries.
- Acceptance: legacy read is write-free; create/edit/reopen works; stale/foreign/malformed/oversized saves do not mutate storage; missing sources preserve text.
- Validation: disposable `test-results/issue-182/check-storage.py` under the verified worktree Python 3 interpreter; actual service/repository calls against temporary roots, not replacement validators.
- Status: complete.

### WP2 - Order, lifecycle and review assumptions

- Dependencies: WP1.
- Files/interfaces: continuity service; `narrative_scene_service.py` create/update/copy/delete, `narrative_storyboard_import_service.py`; existing story-order/parent-write interfaces.
- Work: revision-preserving story mutation helpers, explicit insert-after support in ordinary scene creation, source-order checks and review basis/acknowledgment. Preserve importer receipts and copy remapping; retain unavailable links without new deletions. Compare pure authoring fields on demand and avoid candidate traversal.
- Acceptance: reorder and insertion flag affected prefixes; earlier unaffected scenes remain current; stale acknowledgment cannot hide intervening changes; copy/import retain their existing identity/recovery behavior; animation order remains authoritative without rewriting saved shots.
- Validation: disposable `check-order-review.py`, actual create/copy/import/order flows and interrupted/stale basis cases in temporary storage. No image deletion or production data.
- Status: complete.

### WP3 - Scoped continuity resolution

- Dependencies: WP1-WP2.
- Files/interfaces: continuity service `context_snapshot`; `narrative_scene_service.py` pure projection integration; `narrative_study_service.py:context_snapshot` reused, not duplicated.
- Work: resolve initial and scene-anchored states, unknowns, audience/viewpoint, assignments and opt-in visible context; implement explicit bounded subsets and versioned content/evidence digests. Keep story/scene/target purpose rules in this one owner.
- Acceptance: acceptance 1-3 at actual projection boundary, with future/nonassigned/restricted sentinel prose absent from serialized model content; no writes or candidate scans on preview; missing links produce safe diagnostics.
- Validation: disposable `check-projections.py` using real owners, foreign universe/membership, changed study, unknown/latest restrictions and future-only edits. Compare file hashes before/after read-only projection.
- Status: complete.

### WP4 - Ask consumption and conversation isolation

- Dependencies: WP3.
- Files/interfaces: `ask_context_service.py`, `general_chat_service.py`, `general_chat_repository.py` additive per-turn/attempt metadata if needed, `zet/web/static/general_chat_ui.js`, existing chat router transport.
- Work: strict story/continuity offer validation, source summaries, saved/editor distinction, context segmentation, exact provider budgeting and attempt freezing. Preserve immutable Retry prefixes and ordinary non-continuity chat.
- Acceptance: story-ending discussion followed by early-scene Ask excludes old context/answers/images in both Codex and local HTTP prepared envelopes; UI shows the segment boundary. Stale preview/foreign/over-limit requests reject without dispatch; restart/retry preserves the captured segment.
- Validation: disposable `check-ask.py` at service and real FastAPI HTTP boundaries plus queue request inspection; local HTTP capture replaces only the provider response. Inspect both actual preparation paths and persisted attempts, not a stubbed snapshot builder.
- Status: complete.

### WP5 - Existing Narrative helper capture and publication

- Dependencies: WP3; coordinate isolation contract with WP4.
- Files/interfaces: `narrative_prompt_service.py`, `narrative_generation_service.py`, `narrative_interview_service.py`, `narrative_scene_service.py:apply_interview`, `narrative_proxy_service.py` only if capture needs forwarding.
- Work: supply versioned target snapshot, compatible interview history, immutable request/provenance, relevant-only prompt basis and stale Apply/publication fencing. Preserve existing replay/reference/assembly code and response schemas; no new model role or generic executor.
- Acceptance: prior ending/future interview prose cannot leak; live preparation edits retain completed job result but prevent stale Apply or generated-render dispatch. Appearance/visual overrides and ordered images stay authoritative. Legacy replay without continuity remains supported.
- Validation: disposable `check-helper-capture.py` through actual File Proxy prepare/publish/collect and domain Apply, with prepared responses, held stale replies, existing retry/rerun actions and byte comparisons for one completed selected/locked image.
- Status: complete.

### WP6 - Manual story workspace and scoped previews

- Dependencies: WP1-WP5.
- Files/interfaces: `zet/web/narrative_router.py`, `zet/web/static/narrative.js`, new focused `narrative_continuity.js`, scoped rules in `narrative.css`; existing Ask context offer and workspace unmount/save lifecycle.
- Work: story intent/constraint editing, participant study picker/interpretation, explicit scene-element mapping and viewpoint, ordered anchored fact editor, unresolved/note distinctions, review diagnostics/acknowledgment and insertion control. Add exact context preview and story/range/participant Ask scope; preserve existing title/brief/order/animation controls. Revision conflict retains drafts and offers refresh/reconcile rather than overwriting.
- Acceptance: acceptance 1-4 through save/reload/navigation, local action feedback and keyboard use. Stale responses/universe switches cannot render or save the wrong story. Desktop and 600px views have usable controls without horizontal overflow. No idle continuity polling.
- Validation: disposable `browser-check.mjs` through the isolated fixture server, with actual API/storage persistence, delayed-response checks and screenshots inspected at both widths. JS syntax checks for changed modules.
- Status: complete.

### WP7 - Integrated evidence, documentation and review handoff

- Dependencies: WP1-WP6.
- Files/interfaces: affected Narrative, AI Jobs, data-model and invariant docs; code map; new short ADR for continuity scope/history isolation; this plan and master roadmap. Update Testing only with observed evidence, not new scenarios.
- Work: close the acceptance matrix below; run the approved baseline serially; resolve defects; record limits and exact candidate SHA. Reconcile #183-#186 against delivered interfaces. Complete/archive only this milestone plan; keep the master roadmap active. Commit/push and draft PR follow implementation approval and normal delivery workflow; merge/deployment remain Joe's decision.
- Acceptance: all issue outcomes have revision-bound evidence or an explicitly unresolved blocker. No later milestone placeholder is needed. Documentation describes delivered APIs rather than this proposal.
- Validation: focused existing selection, full `npm.cmd run test:e2e`, `git diff --check`, local documentation link checks and final diff review. Record real outcomes separately from planned checks.
- Status: complete; Test acceptance is awaiting Joe's manual decision.

## Validation strategy and limits

Use the existing workspace preparation and disposable fixture server from the workflow, with `ZET_WORKER_MODE=1`. `python3` is inaccessible in this shell; `C:/Python314/python.exe` was verified as Python 3.14.6. For implementation use the prepared worktree interpreter after verifying its major version; do not load root production config. Temporary scripts/results live under ignored `test-results/issue-182/`.

| Acceptance | Evidence required during implementation | Existing coverage and gap |
| --- | --- | --- |
| Separate baseline/story/state and optional legacy data | Real service CRUD, stale revisions, independent files; browser save/reopen | S1 saves story/scene/element authoring; it does not cover continuity or studies |
| Early-scene/viewpoint/unknown isolation | Sentinel absence in actual Ask provider envelopes and Narrative published requests, including earlier broad discussion | No approved scenario establishes temporal or conversation-history scoping; disposable checks are required |
| Target relevance/local authority | Assigned-only projection, exact ordered bindings, conflict Apply and backlog-free backdrop/assembly cases | S3 exercises interview review/Apply, prompt, render retry and assembly; not continuity relevance |
| Reorder/revision review | Initial/append/middle insertion/reorder, changed earlier assumptions and studies, stale acknowledgments, unavailable/copy/import links | Existing animation test persists timed/lettered shots; scene continuity invalidation is uncovered |
| Frozen/stale results and completed image | Held replies, source edits, restart/retry capture; exact selected/locked image and production-record comparison | S3 covers prepared production; full snapshot/finished-image preservation needs a disposable representative |
| UI/transport | Real route validation, conflict/error/over-budget feedback, explicit scope, navigate/universe fencing, inspected screenshots | Current S1/S3 do not exercise new controls or Ask context segments |

Focused command after dependency preparation: `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt|Narrative animation"`. Final code-delivery command: `npm.cmd run test:e2e`, all twenty approved scenarios, followed by `git diff --check`. No permanent test/scenario expansion is authorized.

Synthetic replies prove contracts, not creative quality or reliable model obedience. A bounded optional Dev walkthrough may later measure real Ask/helper usefulness through AI_Proxy; no live/Test/Production check or deployment is required by this plan. Preserve M2's unobserved live pending-switch timing and M3's earlier unmeasured image/evidence comparisons as historical limitations, then record this milestone's actual checks independently.

## Risks, alternatives and approval boundaries

- Effort is reassessed from Medium to Medium-large: ordering alone is modest, but knowledge scoping, revision review, both conversation histories and frozen publication need seven bounded packets. No outcome/dependency change or delegation is proposed.
- Manual structured facts avoid a speculative inference engine. Free text still depends on correct author classification; exact previews and conservative target eligibility make that limit visible.
- A separate continuity file would require cross-file creative-state transactions. One optional story object fits the existing atomic write/lock owner. Referenced scenes/studies still require digest checks and honest unavailable-source handling.
- Reusing every prior chat/interview turn defeats temporal scoping. Visible retained transcripts with explicit provider segments are proposed instead of deleting history or trusting an instruction to ignore spoilers.
- A whole-story revision in every prompt hash would stale unrelated early scenes. Hash effective target content; keep source revisions separately as evidence. Conversely, local field comparisons alone cannot fence stale continuity, so add the specific digest at Apply/publication.
- A required Test deployment, new dependency/permanent tests, materially larger product behavior or unrelated refactor needs Joe's separate authority. Plan approval permits the stated implementation, disposable checks and documentation; it does not permit merge or deployment.

## Progress and decisions

- 2026-12-10: read #182 and all comments, latest roadmap and relevant downstream charters. Applied `in-progress`; successful CLI result trusted without board polling.
- Confirmed no retained #182 worker record/branch/worktree before creating this attached issue worktree from fetched main. An unrelated retained worker record was left untouched. Verified worktree root/branch before the first repository write; primary main remains untouched.
- Reconciled actual M1-M4 code with earlier proposed-only comments. PR #198 is merged; no open PRs were reported at inspection. M4 remains optional.
- Located current story/order/copy/import, pure Ask, target request, interview Apply and generation capture owners. Identified prior-discussion leakage and missing continuity fencing as required implementation responsibilities.
- Joe approved implementation with “Go go go”; `needs-input`/`plan-ready` were cleared and `in-progress` restored. Implementation and documentation are complete on the same issue branch. The final `origin/main` fetch succeeded after allowing access to shared worktree metadata; the branch was current with no main-only commits and no overlapping upstream changes.

## Final results

Implemented optional story-local continuity with revisioned validated saves, explicit participant/study bindings, anchored facts, scene review digests, bounded discussion/planning/target projections, and provider-context segmentation when scopes or effective content change. Assigned target requests carry only visible accepted facts whose participants are bound to that target. Existing scene IDs remain the ordering source, and completed-image production records remain untouched. The manual story workspace exposes editing, preview and scene review controls. Updated the Narrative component/data/invariant docs, code map and assistance roadmap. No permanent test or dependency was added, and no live provider call or production deployment was made. Joe later requested Test acceptance, so the isolated Test release was deployed through the authorized updater.

Validation on the final working tree: the pre-Test `npm.cmd run test:e2e` run completed 19/20 approved scenarios in 3.9 minutes. The sole failure timed out in the pre-Narrative library portion at `tests/e2e/fast.spec.mjs:75`, because the locator expected a row while the rendered page showed the existing costume card view. Two focused retries could not start the web server after Playwright re-downloaded browsers; Windows reported “The system cannot execute the specified program.” The authorized Test updater then staged exact commit `c38183282562a98c542f437814d2b148547ab5fc`, passed the full approved E2E suite (20/20 in 2.6 minutes), passed release contract/config/template checks, and deployed the immutable release. Test health passed on `http://127.0.0.1:8082`; the Test harvester launched. The recorded release is `c38183282562a98c542f437814d2b148547ab5fc`, boot `bed98e76666b4d1e959044dbe9e0dd30`. The previous Test release was verified and cleanly stopped before switching. No live provider request or authored Test fixture was created. Final `git diff --check`, JS syntax checks, Python 3 AST parsing, the disposable continuity service/repository smoke check, and the Markdown link audit passed except for one pre-existing broken link at `Docs/CODE_MAP.md:395`, targeting absent `Scripts/Investigate_Head_Views.py`. Draft PR [#204](https://github.com/Joebok/Zet/pull/204) remains open. Final delivery and downstream clarification comments were posted on issues #182-#186. Joe's Test acceptance and `On Test` board decision remain pending; no merge or production deployment was attempted.

## Test acceptance handoff

- Current candidate and release: `a91f906a0f0d870fd98f8efdedbff02317b74845` from `codex/issue-182-story-continuity`; healthy Test dashboard at `http://127.0.0.1:8082`. The Test updater passed all 20 approved E2E scenarios (2.5 minutes), release contract/config/template checks, health check, and harvester startup.
- Joe's first Ask in story `ZetTester/6026647a120f42a399c9af89d679e752` selected the whole-story author view. That is a valid check of story discussion, but it does not test spoiler-safe scene or target context. Preserve this throwaway story and its existing conversation.
- Plain-language Ask scopes: Saved values means the last saved values in the selected scene/target workspace; Editor snapshot means its current unsaved editor values; Selected narrative study means only the established fields selected for that study; Narrative story continuity means the whole story, including later scenes and restricted facts. The preview is the source-of-truth for what will be supplied.
- In Test, use Joe's existing throwaway story if it is still disposable; otherwise create a new one. It needs two ordered scenes and local elements. Do not modify saved creative stories or locked images.
- Add a story participant, map them explicitly to a scene element and viewpoint, and add one accepted visible fact at `start` plus a second fact anchored to the later scene. Save, reload, and confirm the record and scene order persist.
- Acknowledge review through the first scene, then through the later scene. Confirm edits to the fact rows or earlier scene assumptions require review again.
- For AI behavior acceptance, use one story-scoped Ask that discusses the ending, then one early-scene target interview. Confirm the target context excludes the later fact and prior broader conversation. For the later target, confirm only accepted visible facts for participants mapped to assigned target elements are supplied; unresolved, note, restricted, and unassigned facts remain absent. These interactions send live requests through the Test provider.
- The minimum no-spoiler check can be limited to opening the early scene's target context preview and confirming the later fact is absent. Sending an interview is optional because it makes a live Test-provider request; a model response alone cannot prove its input scope.
- Confirm a legacy story without continuity still opens normally and existing authored images are unchanged. Record Joe's acceptance and make any `On Test` board decision manually. No provider call was made by the deployment workflow.

After Joe's question about the Ask labels, the context summary now names the whole-story scope and warns that it can include later scenes and restricted facts. Scene review uses only the relevant scene prefix, and resolves the latest state before audience filtering. A disposable service check confirmed a restricted latest value does not expose an earlier value and future-only facts leave an earlier review basis unchanged. The 20-scenario local run from the restricted coding shell marked the template-edit fixture as failed; the authorized Test updater's full suite passed all 20 scenarios. No Ask/Interview provider request was made.
