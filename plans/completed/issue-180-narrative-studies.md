# Reusable manual narrative studies

Status: implementation complete on issue branch; draft PR review pending.
Acceptance follow-up: disposable browser and API verification passed after fixing
the study creation transport contract and unavailable-source retention. Test
deployment validation passed for `f37bc7496d8c1d755a16f60ecc6d43cda42ec3e3`.
Related issue: [#180](https://github.com/Joebok/Zet/issues/180), M3 of [#177](https://github.com/Joebok/Zet/issues/177).
Master: [assistance roadmap](zet-assistance-roadmap.md).
Prepared: 2026-12-09 against fetched `origin/main` at `23aae9d8`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-180/Zet`.
Branch: `codex/issue-180-narrative-studies`.

## Goal and approval

Deliver a universe-owned manual library of reusable narrative studies for major
characters, Minor Characters, props, environments and other narrative subjects.
Joe can write a study before artwork exists, distinguish established material
from notes and questions, and explicitly reuse one study across scene elements.
Studies remain useful if no later assistance milestone ships.

Joe approved this plan with “Go go go” on 2026-12-09. Implementation proceeded
on this issue branch through the review handoff.
No LLM interview, Ask study-context integration, automatic prompt enrichment,
story continuity, image generation, study deletion, compulsory migration,
dependency or permanent test is included. M4 owns study assistance and Ask study
context; M5 owns story interpretation, changing states and viewpoint knowledge.

## Current behavior and evidence

- `zet/models/narrative.py:NarrativeElement` has scene-local UUID identity,
  name/kind, appearance and independent image/logical-reference bindings. It has
  no reusable narrative-study owner. `NarrativeStory` has a brief and scene IDs.
  Searches of current models, repositories and services found no equivalent
  study implementation to extend.
- `NarrativeRepository` owns atomic, locked `NarrativeStories` records with
  validated IDs. `GeneralChatRepository` demonstrates explicit record version
  and universe checks using `atomic_file_service` and `workflow_storage.file_lock`.
  These existing primitives fit small human-authored study records; a second
  database or generic document framework is unnecessary.
- `EntityLibraryService.create_entity/list_entities/update_entity` already own
  stable catalog entity IDs, including entities with zero images.
  `CharacterManagementService._rename_catalog` retains character entity IDs
  during supported major-character rename. Major character directories themselves
  remain name/path based; they are not a new stable study identity.
- `MinorCharacterService.list_characters` enumerates stable collection IDs from
  templates without needing images. Rename changes template NAME under the same
  ID. `list_collections/get_character` also project production state and should
  not be used just to populate a study source picker.
- `NarrativeSceneService.save_element` explicitly patches visual fields and
  persists the containing scene under its repository lock. `copy_scene` copies
  elements with new element IDs. There is no general scene revision fence to
  reuse for a study binding.
- `narrative_prompt_service.prompt_input_basis` hashes entire element detail
  dictionaries. `llm_request` explicitly projects visual element fields, while
  `NarrativeSceneService.ask_context` currently includes full element details.
  Merely appending a study field to these dictionaries would change freshness
  and leak metadata into Ask. This requires deliberate boundary work.
- `narrative.js:elementsHtml/editElement`, `narrative.html` and the story workspace
  in `zet.js` own the relevant presentation/navigation. They call domain services
  through `narrative_router.py`; reusable study policy belongs behind that layer.
- M1 #178 and M2 #179 are closed and their implementation/repair is on current
  main. `AskContextService.preview` provides bounded saved/editor scopes and
  digests; it currently accepts source documents and Narrative scenes/targets,
  not studies. M3 needs neither that API extension nor an inference transport.
  The roadmap records M2's Test acceptance and remaining live pending-switch
  timing limit. M3 must not revive older claims that M2 is still only proposed.

Navigation consulted: [index](../../Docs/INDEX.md),
[code map](../../Docs/CODE_MAP.md#current-maintenance-routes),
[architecture](../../Docs/ARCHITECTURE.md),
[data model](../../Docs/DATA_MODEL.md),
[Narrative](../../Docs/COMPONENTS/NARRATIVE.md),
[invariants](../../Docs/INVARIANTS.md),
[UI guide](../../Docs/UI_STYLE_GUIDE.md),
[testing](../../Docs/Testing.md), and
[issue workflow](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review).

## Proposed ownership and interfaces

The contracts below are proposed new interfaces, not claims that APIs already
exist. Establish them once before implementing consumers.

### Study record and repository

Use `zet/models/narrative_study.py`,
`zet/repositories/narrative_study_repository.py` and
`zet/services/narrative_study_service.py` as the focused owners. Construct one
universe-bound `NarrativeStudyService` on `ZetApp`, alongside existing services.

Persist `NarrativeStudies/<study_id>/study.json` directly beneath the bound
universe library. This is authored creative material, beside `NarrativeStories`,
not machine-local cache, character Markdown, Inventory description or queue
state. Use existing atomic JSON replacement and one root file lock for study
mutations. Validate 32-character hex IDs, resolved path confinement, record ID,
`version: 1` and `universe_id` against the owner on every read/write. Unknown
versions and corrupt records must surface errors without replacing their data.
Missing storage means an empty library, not a migration requirement.

Version 1 fields:

| Field | Contract |
| --- | --- |
| `id`, `version`, `universe_id` | Server-generated stable ID, format version and explicit universe ownership |
| `revision` | Integer starting at 1; increments on each accepted effective change |
| `title`, `kind` | Required human title, at most 200 characters; `character`, `prop`, `environment` or `other` |
| `established` | Optional plain-text fields: `motivations`, `temperament`, `relationships`, `history`, `voice`, `behavioral_tendencies`, `purpose`, `significance`, `rules`, `creative_constraints` |
| `notes`, `questions` | Separate plain text, never implicitly promoted into established material |
| `source_links` | Optional explicit same-universe catalog entity or Minor Character links, by stable ID with a saved display label |
| `supporting_asset_ids` | Optional same-universe Inventory IDs for visual orientation; never subject/study identity |
| `created_at`, `updated_at` | Server timestamps for manual library presentation |

No personality field is mandatory for any kind. Present relevant fields first,
but preserve and expose all authored values when kind changes. Relationships are
prose, not inferred edges. The established section is explicitly reusable
baseline material; label notes/questions accordingly and direct story-only
events/state to later story work. Do not parse prose to decide what is canon.

Reject unsupported mutation fields, malformed types and excessive payloads.
Use explicit bounds: 16 KiB UTF-8 per prose field, 128 KiB total authored prose,
at most 16 source links and 16 supporting assets. These are visible authoring
limits, not silent truncation. IDs, revision and timestamps are server-owned.

Service operations: `list_studies`, `get_study`, `create_study`, `update_study`
and bounded source-option/detail projections. Update requires the expected study
revision and matching universe; stale updates return conflict without modifying
the file. Partial updates merge only supplied authored fields. Unchanged saves
return the same revision. Reads/listing never create authored records or repair production
records. List summaries omit study prose and use title/kind filtering and bounded
pagination. A malformed record is reported visibly, not silently hidden.

### Source identity and lifecycle

Reuse `EntityLibraryService` and `MinorCharacterService.list_characters` for
source lookup. Extend those existing owners with a bounded read projection only
if necessary; do not put catalog SQL or template discovery in routes/UI. Store
source links as `{kind, source_id, universe_id, label_at_link}`, with kinds
`catalog_entity` and `minor_character`. Resolve exact IDs in the bound universe.
Deduplicate identical links; never match titles to infer a source.

Catalog entities cover existing major-character identities and non-character
entities. Entities need no image. For a major character that has no catalog
entity yet, the study is usable standalone immediately; Joe can explicitly
create/select its entity through existing entity controls. Study save never
creates or guesses a catalog entity from a character directory name. This avoids
a new character-ID registry, sidecar migration or coupling to image publication.
The UI must explain that a link is to the selected catalog entity, not to an
arbitrary same-named folder or an image. Folder-only major navigation is not
added in this milestone.

New or changed links require an existing, permitted source in the same universe.
Previously saved unavailable sources remain attached and visible with their
last label and an unavailable explanation. Their absence never blocks editing
the study's prose. Supported catalog/Minor Character renames resolve through the
same ID and show the current label; study titles remain Joe-authored. Deleted
sources never delete a study, cause automatic rebinding or bind to a newly
created same-named source. Detach/relink is explicit and study-revision fenced.
Missing supporting images use the same retention policy. No image bytes or
metadata are changed by linking, unlinking or editing a study.

Scene-element association has one authoritative representation, described next;
do not also store a reverse binding list inside studies. Source associations do
not automatically bind any scene element, and matching names do not suggest an
accepted binding. The picker may show already linked studies to encourage reuse.

### Scene-element binding and visual separation

Add optional `study_id` and `study_binding_revision` to `NarrativeElement`.
Old records are interpreted as unbound/revision 0 in memory, without a bulk
rewrite. Each element references zero or one study. Two elements in different
scenes may point to the same study. Store no study prose or frozen duplicate in
the scene; read current study information only when explicitly opening the study
or binding presentation. Binding is independent of appearance, asset/reference
choice and target assignment.

`NarrativeSceneService.set_element_study` owns bind/unbind under the existing
Narrative lock, validates element membership, the caller universe, expected
binding revision and study existence/ownership, and then persists only the scene
binding change. Use empty study ID for explicit unbind. An actual binding change
increments the element binding revision. Generic `save_element` must preserve
these fields and reject attempts to change them through its visual edit payload.
It must continue accepting its existing payloads unchanged.

Acquire Narrative lock before study lock when both are required. Study edits
never acquire Narrative locks or write scenes. Resolve optional source evidence
before taking the study mutation lock; do not hold it while acquiring catalog or
Minor Character locks. There is no multi-record study/scene transaction because
studies have no delete operation and binding changes touch one scene only.

Copy Scene retains study IDs, uses fresh element IDs and resets binding revision
to 0 for the new elements. Deleting a scene/element never deletes the referenced
study. A damaged/missing study produces an unavailable binding with explicit
unbind/relink options; ordinary visual editing, rendering and image locking
must continue. No automatic healing or library-wide reference scan runs.

Introduce one small pure element projection in the existing Narrative prompt
owner that removes only the new study binding/presentation keys. Reuse it at
prompt freshness, new frozen production-detail capture and Ask target projection
boundaries. Keep all pre-existing element keys and values, so legacy digests are
byte-for-byte equivalent for unchanged inputs. `llm_request` continues its visual
allowlist and receives no study prose. Do not replace existing hashes wholesale,
rewrite saved prompt provenance, invalidate historical jobs or change retry
inputs. UI study summaries must not be inserted into production detail.

M3 bind/unbind or prose edits must leave current prompt readiness and existing
prepared/frozen request evidence unchanged. Visual appearance/reference edits
must still change readiness normally. Later M4/M5 context consumption requires
its own scoped projection and explicit captured revision; this plan supplies no
placeholder context endpoint or automatic enrichment.

### HTTP and manual workspace

Add `narrative_study_router.py`, wired in `web/app.py`, with list/create/read/patch
under `/api/narrative-studies`, plus bounded source options. Add the binding action
to `narrative_router.py` at
`PUT /api/narrative/stories/{story}/scenes/{scene}/elements/{element}/study`.
Mutation payloads carry `universe_id` and the expected study/binding revision.
Check captured universe on reads too; follow the existing captured browser
context and request universe agreement conventions. Add `/api/narrative-studies`
to the existing HTTP-family guard, since `/api/narrative` does not cover that
hyphenated path. Do not rely only on the globally selected app.
Return missing records as 404, stale revisions as 409 and validation failures
as 400, with usable local messages. Apply the body bound before accepting
unbounded JSON. Services remain the authority for validation and storage.

Add a Narrative Studies page in the existing Story Telling workspace, implemented
in focused `narrative_studies.js`/`.css` with shell markup/navigation in the
existing dashboard template and `zet.js`. Deep links carry universe and optional
study ID. Deliver list/search/kind filter, New Study, readable detail, explicit
Edit/Save/Cancel, Established Material, Notes, Questions, optional source links
and Inventory support selection. Reuse the shared Inventory picker/client.
Display the selected source's type and identity context, including no-image and
unavailable states. Plain text must be escaped, not rendered as arbitrary HTML.

Scene and target element cards expose Choose/Change Study, Open Study and Unbind.
Use the saved scene element, without saving unsaved visual edits as a side effect.
New unsaved elements must first be saved; show this condition beside the action.
Allow creation from the study picker followed by explicit binding; a failed bind
leaves the newly created standalone study accessible and reports that outcome.
Opening a study uses the normal unsaved-editor navigation guard. Do not introduce
an independent browser state store for study data in each consumer.

Capture universe, study ID and load generation for each request; discard late
responses after navigation/universe change. On save conflict retain the local
draft, explain the newer saved revision and offer reload after discard approval.
Show saving/saved/error beside the editor, prevent duplicate submissions and
retain drafts after errors. Use existing theme tokens, keyboard-accessible forms,
and scrollable desktop/narrow layouts. Refresh on entry, relevant actions and
tab return, preserving dirty drafts. No timer polling is needed.

## Impact and invariants

- New authored records are optional and isolated by universe. No migration,
  template edits, machine-index rebuild or catalog schema change is needed.
- Existing entity/Minor Character owners retain identity and lifecycle policy.
  Studies do not extend visual descriptors or duplicate source templates.
- `NarrativeSceneService`, repository/model compatibility, scene-copy behavior,
  prompt freshness, generation snapshot capture, Ask projection and element UI
  are affected consumers. Make the small shared projection authoritative across
  those boundaries rather than stripping keys independently in callers.
- Preserve ordered image bindings, queue ownership, attempt fences, publication
  receipts, selected/locked images and finished prompt records. Source differences
  remain FYIs under ADR 0045. Study changes do not add production work or scans.
- Keep `ZET_WORKER_MODE=1`. Use disposable fixture roots and queues for validation.
  No live source mutation, provider call, downtime render, scheduled video export,
  Test/Production deployment or merge is part of this work.
- Documentation owners at delivery: `Docs/DATA_MODEL.md` for schema/identity,
  `Docs/COMPONENTS/NARRATIVE.md` for operation/binding, `Docs/CODE_MAP.md` and
  `Docs/INDEX.md` for navigation, `Docs/INVARIANTS.md` for visual separation, and
  `Docs/Testing.md` for observed coverage/limits. Add a short ADR using the next
  free number at implementation time and link it from the decisions index.

## Luna sized implementation packets

Packets define work boundaries for one implementer. They do not authorize
delegation. Establish the above interfaces before UI integration.

### WP1 - Versioned study ownership and manual persistence

- Dependencies: plan approval.
- Files: new `zet/models/narrative_study.py`,
  `zet/repositories/narrative_study_repository.py`,
  `zet/services/narrative_study_service.py`; service construction in `zet/app.py`.
- Work: implement portable storage, strict record/path/universe validation,
  authored-field validation/limits, list summaries, CRUD subset (create/read/
  update; no delete), root locking and revision-fenced partial updates.
- Acceptance: standalone character and environment studies save/reopen without
  images or source records; concurrent stale save cannot overwrite newer prose;
  no-op save is stable; corrupt/foreign/unknown-version data is preserved and
  reported; importing a foreign record does not make it owned by this universe.
- Validation: a disposable Python 3 probe under ignored
  `test-results/issue-180/check_storage.py` using temporary universe roots and
  real repository/service operations; `python3 -B <probe-path>` and
  `git diff --check` from this worktree.
- Status: pending.

### WP2 - Optional stable source associations

- Dependencies: WP1.
- Files: `narrative_study_service.py`; focused read-projection additions to
  `entity_library_service.py` and `minor_character_service.py` only as needed.
- Work: implement exact-ID link admission and bounded option/resolution methods,
  zero-image entity support, missing-source retention, revision-fenced link edits
  and supporting-asset validation through existing Inventory ownership.
- Acceptance: link a major-character entity, a Minor Character and a prop entity;
  renamed entities/collections retain their study association; deleted sources
  and same-named replacements cannot silently capture it; missing links do not
  prevent prose edits; no calls into image collection/recovery just for listing.
- Validation: `python3 -B test-results/issue-180/check_links.py`, a disposable
  probe using real fixture entity/Minor Character rename paths, source removal
  only in owned temporary roots, zero-image and foreign-ID cases; diff check.
- Status: pending.

### WP3 - Explicit element binding and production isolation

- Dependencies: WP1; source association rules from WP2 are fixed.
- Files: `zet/models/narrative.py`, `narrative_repository.py`,
  `narrative_scene_service.py`, `narrative_prompt_service.py`,
  `narrative_generation_service.py`; Ask boundary in the existing scene service.
- Work: add optional binding fields/defaults and fenced bind/unbind method;
  preserve generic visual edits; define copy/missing/deletion behavior; implement
  the shared study-free visual projection and apply it at the three boundaries.
- Acceptance: two scenes reuse one study; study edits update explicit study reads
  without scene rewrites; binding conflicts reject; copy retains ID; missing
  study does not block visuals. Binding and prose edits leave legacy/current
  prompt-basis digests unchanged, while appearance/reference changes still
  invalidate correctly. Frozen retry inputs and completed-image locks survive.
- Validation: `python3 -B test-results/issue-180/check_binding.py`, a disposable
  service probe covering actual prompt readiness, frozen evidence, Ask projection
  and one completed selected/locked candidate; run existing S1/S3 using
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative|narrative interview"`.
- Status: pending.

### WP4 - Universe-bound HTTP adapters

- Dependencies: WP1-WP3.
- Files: new `zet/web/narrative_study_router.py`; `narrative_router.py`, `web/app.py`
  and the existing universe transport guard in `web/inventory_context.py`.
- Work: expose list/create/read/patch/source options and binding endpoints;
  keep adapters thin; enforce request bounds/captured universe; map domain errors
  consistently and preserve missing-record versus conflict semantics.
- Acceptance: HTTP payloads cannot change owner/ID/version/revision arbitrarily,
  follow a foreign path or bind a foreign study; late universe selection cannot
  redirect a mutation. Rejected operations leave all relevant files unchanged.
- Validation: `python3 -B test-results/issue-180/check_http.py`, a disposable ASGI
  probe against the isolated fixture and real routes, covering reads and writes,
  stale revisions, oversized/invalid bodies and header/query/body disagreement;
  Python 3 syntax and diff checks.
- Status: pending.

### WP5 - Manual library and shared binding controls

- Dependencies: WP4.
- Files: new `zet/web/static/narrative_studies.js` and `.css`; dashboard
  `zet/web/templates/index.html`, `zet.js`, `narrative.js`, `narrative.html` as
  required for shell mount/navigation and element controls. Reuse existing
  `inventory_client.js`/`image_inventory_picker.js` rather than copying them.
- Work: implement the complete manual workspace and element picker flow defined
  above; share the study picker between scene/target cards; add local feedback,
  draft/error/conflict handling, captured-universe fencing and deep-link resume.
- Acceptance: Joe can create, edit and read image-free studies of each kind,
  attach/detach sources and supporting images, bind two scene elements, reopen
  the same study from either, and unbind without changing visual fields.
  Notes/questions remain separate and non-character fields are optional.
  Failed saves/navigation/universe switches preserve the correct draft and never
  apply a stale response. No model or renderer is contacted.
- Validation: `node --check` for changed JS; disposable Playwright journey
  `node test-results/issue-180/check_browser.mjs` using the existing isolated
  fixture. Inspect desktop and 600px screenshots, keyboard focus, conflict and
  held-response cases. Repair existing selectors only if needed to retain their
  approved purpose, not to add a permanent study scenario.
- Status: pending.

### WP6 - Delivery evidence and knowledge reconciliation

- Dependencies: WP1-WP5.
- Files: this plan, master roadmap, affected documentation owners listed above,
  new ADR and decisions index. No speculative downstream implementation.
- Work: review the final diff, run approved regressions/baseline, reconcile
  delivered interfaces and limitations with #181/#182 and any directly affected
  wizard milestone, update roadmap discovery log and document actual operation.
  Record exact candidate/revision evidence and archive this plan only once done.
- Acceptance: every issue criterion has named evidence or an honest uncovered
  limitation; no stub API or later-milestone prerequisite remains for manual use.
  Roadmap stays active; this completed milestone plan moves to `plans/completed/`.
- Validation: focused existing command below, then `npm.cmd run test:e2e` and
  `git diff --check`; inspect local documentation links and the complete diff.
  Follow branch delivery workflow for commit/push/draft PR/board handoff after
  implementation approval. Merge and deployment remain separately authorized.
- Status: pending.

## Validation and acceptance matrix

Use existing tools/dependencies and approved isolated fixture startup. Inspect
`Scripts/run-e2e.mjs`/`tests/e2e/server.py` when implementing disposable probes,
and use their documented environment/interpreter setup. All probe filenames
above are planned ignored evidence artifacts, not maintained test additions.

| Issue criterion / risk | Evidence required at implementation |
| --- | --- |
| Major, Minor Character and non-character study, including no image | WP1/WP2 service checks and WP5 manual browser journey |
| Two scene elements share one authority | WP3 two-scene binding/prose update checks and WP5 reopen journey |
| Visual templates, images, prompts and evidence remain intact | Compare source bytes, scene visual fields, target/job evidence, digests and image hashes around study/binding operations; completed-image select/lock check |
| Cross-universe, rename, missing-source behavior | WP2 real supported rename paths and exact-ID replacement check; WP4 transport and foreign/copy-record rejection; WP5 delayed responses |
| Existing records/workflows | Missing-field legacy fixture checks; S1/S3; existing Minor Character, Character Wizard and Character management scenarios; full approved baseline |
| Manual usable stopping point, no later milestone | Image-free create/edit/read/bind journey with no AI work admitted and no unfinished controls |
| Documentation, roadmap, honest results | WP6 source-linked documentation, discovery log, downstream clarification and revision-bound evidence |

Existing focused regressions:

```powershell
$env:ZET_WORKER_MODE = '1'
npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative|narrative interview"
npm.cmd run test:e2e -- workflow-minor-character.spec.mjs workflow-character-wizard.spec.mjs workflow-z-character-management.spec.mjs
npm.cmd run test:e2e
git diff --check
```

Run the baseline once after final code changes; repeat only after relevant edits
or a diagnosed failure. Keep suites serial across worktrees. S1 covers saved
story/scene/element appearance and source reload; S3 covers Narrative interview,
prompt/render retry and final assembly. The Minor Character scenario covers
create/rename/safe removal, Character Wizard covers reviewed publication, and
Character management covers rename preservation and guarded archive. None
proves the new study model or binding contract; disposable checks supply that
evidence. No permanent scenario expansion is requested. No live creative quality
claim is relevant to this manual milestone.

## Risks, alternatives and deliberate limits

- Catalog entities already provide stable non-image identity, but are not proof
  that an arbitrary major-character folder is that entity. Exact user selection
  is intentional. A new folder UUID registry or automatic name-based association
  would add migration and lifecycle obligations without serving manual reuse.
- JSON records reuse current patterns and keep authorship portable. A database
  or reverse-usage index is unnecessary for a small manually searched library;
  bounded source reads must not expand into full production scans.
- Study summaries can accidentally become prompt inputs through broad detail
  dictionaries. The WP3 shared projection and digest-equivalence checks are
  required architecture work, not optional cleanup.
- Creative prose can mix baseline facts and scene events. Separate visible
  established/notes/questions sections and clear help provide a manual boundary;
  automatic classification or continuity validation belongs outside M3.
- Source deletion may leave a retained unavailable link. This is an explicit
  survivable state, not permission to delete or repair the study automatically.
  Study deletion/archive and global usage management are deferred because they
  are not required by the requested list/create/edit/read/bind stopping point.

## Progress, reconciliation and observed validation

- [x] Read #180, current master roadmap, relevant downstream #181/#182 comments,
  existing source owners, transport patterns and maintained scenario assertions.
- [x] Apply `in-progress`; create/attach the isolated feature worktree from fetched
  main and verify root/branch before the first repository write.
- [x] Check retained issue-worker ownership without printing tokens: no #180
  claim exists; the unrelated #156 retained record was left untouched.
- [x] Define shared persistence/source/binding/projection interfaces before
  splitting into six Luna sized packets. Effort remains Medium, with transport
  and visual-separation work now explicit.
- [x] Validate review documents: 37 local Markdown links resolve; six packet
  headings and the new plan's dash policy pass; `git diff --check` passes.
- [x] Publish the review copy and downstream clarification; Joe approved the
  plan and implementation is complete on the issue branch.
- [x] Implement WP1-WP6, update knowledge and reconcile downstream milestones.
- [x] Run focused S1/S3 and adjacent regressions, then the full approved baseline.

Validation: the isolated service probe passed image-free CRUD, source association,
listing and stale revision rejection. Focused S1/S3, Minor Character, Character
Wizard and Character management scenarios passed. The approved 20-scenario
`npm.cmd run test:e2e` baseline passed again after the acceptance fixes. A
disposable Playwright scenario in the isolated Test fixture passed image-free
study creation, character and Minor Character links, exact-ID rename retention,
deleted-source retention through prose edits, foreign-universe link rejection,
two elements bound to one study, stale revision rejection, unchanged scene
appearance, and ready prompt state after binding and study edits. The browser
journey confirmed the unavailable link remains selected when editing the study,
and exercised unbinding plus image-free environment authoring. The scenario was
removed after the run and is not a maintained test. `git diff --check` passed.

The HTTP create-path check exposed that the route's `universe_id` was rejected by
the service, and the browser journey exposed that unavailable links were omitted
from source selectors, causing a prose save to detach them. Both defects were
fixed in this follow-up. Prompt readiness and unchanged scene appearance were
checked directly; selected-image hashes and completed production-evidence bytes
were not separately mutated or hash-compared in this acceptance run. Existing
visual production workflows remain covered by S1/S3 and the approved baseline.
No live inference/render or Test creative-library records were created.

Test deployment: `Update_Test.ps1 -Action Deploy` staged the committed issue
worktree revision `f37bc7496d8c1d755a16f60ecc6d43cda42ec3e3`. The wrapper's
approved 20-scenario baseline passed and its health check reported that same
revision ready at `http://127.0.0.1:8082` (boot `d4b50b318c914f419f68e88cfde679d5`).
No study records were written to the Test creative library.

Cross-universe validation used a mismatched universe identifier on a source-link
payload in the isolated fixture. A source ID originating in a separately
registered foreign universe was not used. Supported catalog rename and deletion
paths were exercised; Minor Character rename is covered by its approved existing
scenario, while its study-link identity was checked before deletion of the
catalog entity.

## Final results

Implementation is complete on the issue branch and ready for draft PR review.
Follow the master discovery log for remaining contract limits. This acceptance
follow-up does not add a permanent test scenario or claim image-hash preservation
from a direct destructive-operation test.
