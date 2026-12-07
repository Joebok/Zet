# Head Image Edit description naming, view tags and master migration

Status: complete - Test and Live deployments and migrations verified.
Related issue: [Zet #156](https://github.com/Joebok/Zet/issues/156)
Review copy: [plan and approval request](https://github.com/Joebok/Zet/issues/156#issuecomment-7493285105).

## Goal and authority

Make Head Image Edit honor its description for every requested view. Replace
`HEAD_EDIT_FRONT_DESCRIPTION` with `HEAD_EDIT_DESCRIPTION`, and eliminate
`HEAD_EDIT_VIEW_OVERRIDES` by merging its authored content into that description.
Bracket tags such as `[f]`, `[b]` and `[rearish]` express per-line applicability.

Include a one-time cleanup of current character masters in both libraries:

- Live: `E:/Zet/Zet_Library_v5`.
- Test: `E:/Zet/Zet_Library_Test`.

Joe approved this revised plan on 2026-12-07, then authorized the Test and Live
deployments. Both reviewed current-master migrations are complete. No model/render
checks, dependencies, permanent test expansion or saved production-record rewrites
were in scope.

## Current behavior and evidence

Inspected at checkout `f47921c5` on 2026-12-07:

- At the inspected baseline, `Scripts/Run_Head_Image_Edit_Jobs.py::compile_head_image_edit_job`
  loads separate FRONT_DESCRIPTION and VIEW_OVERRIDES sections, then clears
  FRONT_DESCRIPTION for every non-FRONT view before prompt selection. This loses
  applicable tagged facts.
- `PromptTemplateService.select_sections` delegates to the shared
  `view_conditioning_service`. Its filter correctly handles head-domain bracket
  tags, aliases, defaults, canonical-only controls and spatial notes.
- Syn Adult's live FRONT_DESCRIPTION contains the reported rule:
  `* [pl,pr,br,bl,b] Ears are covered by hair. Ears are not visible.`
  PRESERVE omits that rule and VIEW_OVERRIDES is empty. An in-memory check proved
  BACK filtering retains it, but compiler section suppression loses it. Keeping
  the description also correctly filters its face-only eye facts. Source hash
  remained `0afb2c8cdbd2bfaf1a9a136934a8ae2076dcf00ecca7836d1266ca45001f5643`.
- Syn's PRESERVE independently contains an untagged neck fact. Omitting the
  description's tagged neck line does not negate that independent statement.
  Tags govern individual lines, not global semantic prohibitions.
- Generation's `head_image_edit_v2.md` references both old sections; analysis
  omits FRONT_DESCRIPTION. Container compiled-section review requirements and
  local `packet_facts.selected_sections` inherit section selection.
- Exact-name consumers include Wizard section/session handling, source groups,
  Container template-review section lists, local ranking guidance, metadata,
  shared authoring instructions and an HTML wizard input. The existing Wizard
  E2E scenario and seed also use the old key.
- Read-only current-master discovery found **8 Live and 11 Test Character.md
  files**, all with both old sections and none with HEAD_EDIT_DESCRIPTION. Five
  Live overrides contain actual prose, including detailed Tsaeytte view guidance;
  Test overrides contain no emitted prose. All 19 parsed successfully. Final
  read-only migration reports still contain 8 Live and 11 Test files, no blocked
  rows and unchanged library bytes. Their exact manifests are retained outside
  the libraries; their digests are recorded below.
- `character_template_layout_service.py` owns layout conversion and shared AI
  authoring guidance. `character_template_migration_service.py` and
  `migrate_character_templates.py` already own report/apply/resume/restore,
  exact-byte backups, hashes, inventory checks, writer fences and atomic-write
  journals. Their current role-equivalence validator rejects renamed/merged
  sections, so the new transformation needs an explicit equivalence policy.

## Architecture and desired behavior

### Canonical authoring contract

1. New and migrated templates contain one `HEAD_EDIT_DESCRIPTION` section headed
   Description. Neither old section remains in new output or migrated masters.
   Rename actual marker identifiers and payload keys, not just visible labels.
2. Put general head/hair facts first, followed by the old view-note content in
   its original order. Preserve wording, resource tokens, spatial annotations,
   effective visibility and intentional duplicate statements. Do not retain a
   General/View overrides subdivision that recreates the retired split.
3. Use the shared bracket-tag grammar. Untagged facts apply to all views;
   FRONT-only facts need `[f]` or the appropriate visibility group. Do not infer
   visibility from prose or introduce a second tag parser.
4. This does not remove all `ZET:` syntax. Boundary markers still delimit
   sections; meaningful spatial/domain and other supported controls remain
   supported. Materialize inherited view defaults into equivalent explicit tags
   where needed during merging. Remove redundant controls only after proving
   applicability is preserved; do not indiscriminately strip comments.
5. Retain PRESERVE, REFERENCE_GUIDANCE, EXPRESSION_GUIDANCE, PHASE_CHANGES and
   REVIEW_CRITERIA because they have distinct operational responsibilities.
   PRESERVE does not become a second view-description store or acquire global
   precedence over description tags.

### Shared conversion and compatibility

Extend the existing layout owner with one authoritative head-description
conversion and legacy-source projection, reused by migration and runtime
consumers. Avoid independent compiler, Wizard and migration merge rules.

Legacy projection retains description/override fragments with their own original
section identities, source lines and directive scopes until each is conditioned.
Combine emitted facts under the canonical description afterwards. Raw concatenation
must not leak VIEW_DEFAULT or CANON_ONLY state between former sections. Source maps
must represent actual fragment provenance, not a fictitious contiguous source span.

Keep raw parsing/editing faithful to physical source. Compatibility reads do not
rewrite files. Editing legacy source or accepting a saved proposal performs
existing span/revision checks against its original baseline before conversion at
the accepted write boundary. Canonical and legacy sections with competing nonempty
content are a collision to report, not a precedence decision to guess.

Support old current masters during rollout and retained sessions/template
snapshots afterwards. New output is canonical only. Update Wizard keys, source
discovery and prompt-review/ranking consumers. Retained Wizard sessions/attempts
and pending proposals must still accept their original response keys and anchors
at existing versioned boundaries, preserving attempt ownership and conflict
checks. Do not recursively migrate workflow JSON or alter frozen requests.
Document the specific surviving legacy readers and writers.

### Compilation and production records

- Compile HEAD_EDIT_DESCRIPTION for all eight head views in generation and
  analysis. Existing packet/Container review projections inherit applicable facts.
- Preserve FRONT mode policy: text-only suppresses PRESERVE; reference without
  phase change retains it; enabled phase change uses PHASE_CHANGES and suppresses
  PRESERVE. Non-FRONT views omit phase rules and require a valid source image.
- Resolve supplemental resources after filtering. Keep the edit canvas first,
  applicable guides ordered afterwards, and citations/provenance accurate.
- Apply the change to fresh compilations. Captured prompts, retries, ordered
  input bytes, selected/locked images and published assets retain their records.
  Saved-source differences remain FYI under ADR 0045.

## One-time migration and rollout

Extend the existing migration service/CLI with an explicitly selected, versioned
head-description transformation, for example `--migration head-edit-description`.
Keep its current grouped-template migration and recovery working. Do not apply
unrelated grouping/reordering as a side effect or weaken the old validator
universally. New reports record transformation identity and verify it on apply,
resume and restore; old manifests retain their established interpretation.

Create a separate read-only report for each root, stored outside the libraries:
resolved root, exact inventory, before/after hashes, original/proposed bytes,
diffs, collisions/blocked rows and manifest digest. Only canonical
`<universe>/Characters/<character>/<phase>/Character.md` masters are targets.
Leave Costume files and all unrelated bytes alone. Exclude saved sessions,
proposals, PipelineCandidates, backups, archives, deleted sources, transport
asks/answers, generated artifacts and published images.

Rename the description and merge nonempty overrides; remove their obsolete
marker pairs and headings. Preserve unmarked notes or block ambiguous placement.
Handle absent/empty sections, already migrated masters and mixed layouts
explicitly; do not fabricate missing authoring. Preserve encoding/BOM and newline
convention. Verify conversion idempotence.

Compare the merged description against independently conditioned old description
plus overrides for every view, retaining fragment order, prose, reference tokens
and spatial behavior. Also verify unaffected sections remain unchanged. Compare
against the intended all-view description contract, not the old compiler's buggy
non-FRONT omission. Scope/default/canonical-only cases need proven conversion or
an actionable blocked report, never silent loss.

Roll out compatible readers/writers before applying either report. Joe's merge
and deployment authority remains in force. Verify each deployed instance's actual
runtime-state/queue lock paths from configuration at rollout time. Quiesce
writers, acquire existing template-change/promotion locks, review the concrete
manifest/diffs and preflight every target before writing. Stale inventory,
changed masters, wrong root or incompatible runtime block apply.

Apply **Test first**, verify hashes/content and deterministic fresh compilation,
then apply Live using its separate reviewed manifest. Use each reviewed manifest's
approved digest. Approval of this plan covers this transformation in the named
roots; only concrete out-of-scope or ambiguous effects require a new decision.
No inference or job dispatch is part of migration. Atomic writes and existing
journals support interruption recovery; resume rechecks hashes and reruns are
no-ops. Restore uses verified backups and refuses later human edits. Retain both
reports, backups and journals outside the libraries. Keep the plan active if
rollout is held; record code validation and library rollout separately.

## Impact analysis and documentation

- Layout/provenance: existing `character_template_layout_service.py` and scoped
  parser/conditioning/source-map integration where needed. Raw-source editing
  remains authoritative.
- Compilation: `Scripts/Run_Head_Image_Edit_Jobs.py`,
  `Config/Prompt_Templates/head_image_edit_v2.md`,
  `zet/services/local_head_image_edit_service.py`.
- Authoring/consumption: `zet/services/character_wizard_sections.py`,
  `character_wizard_service.py`, `character_source_service.py`,
  `character_container_template_service.py`, `zet/web/templates/index.html`,
  `Config/Prompt_Section_Metadata.json` and shared Character template/manual.
- Migration: existing `character_template_migration_service.py` and
  `zet/scripts/migrate_character_templates.py`, reusing their apply/journal owner.
- Existing test maintenance: `tests/library/Test/Characters/Traveler/Adult/Character.md`
  and `tests/e2e/workflow-character-wizard.spec.mjs`, for canonical key changes
  within their approved purpose. Inspect dynamic fixture builders too.
- Knowledge: `Docs/COMPONENTS/PROMPTS.md`, `Docs/COMPONENTS/LOCAL_CHARACTERS.md`,
  `Docs/DATA_MODEL.md`, `Docs/CODE_MAP.md` and shared authoring manual. Add a short
  ADR refining ADRs 0054/0062 for the canonical description/legacy-read boundary.
  Record observed checks in `Docs/Testing.md` and migration evidence in this plan.

Section IDs and new Wizard/source payloads change; bounded compatibility is
required. No catalog, image, queue or library path-format migration is proposed.
Exclude unrelated Body/Costume restructuring.

## Luna-sized implementation packets

### WP1 - Canonical conversion and legacy interpretation

- Dependencies: approval of this revised plan.
- Files/interfaces: existing layout owner and scoped provenance integration.
  Establish canonical IDs, source-fragment projection and conversion once.
- Work: implement lossless rename/merge, scope preservation, collision handling
  and idempotence. Do not disguise separate physical spans as one editable span.
- Acceptance: old/new layouts yield equivalent intended facts in eight views;
  ambiguous mixed layouts fail clearly; new output contains no retired sections.
- Validation: disposable conversion checks under `.codex_tmp/issue-156/` for
  empty/nonempty overrides, defaults, canonical-only, spatial/resource notes,
  malformed markers, mixed layouts, BOM/newlines and repeat conversion.
- Status: complete. Shared conversion and fragment-aware view conditioning keep
  old scopes and original line provenance independent. Safe empty/mixed cases,
  idempotence and unsupported-scope rejection passed disposable checks.

### WP2 - Canonical all-view compilation and review

- Dependencies: WP1 interfaces.
- Files/interfaces: Head Edit compiler/task template and local ranking guidance;
  inherited Container/local preview and captured review requirements.
- Work: use HEAD_EDIT_DESCRIPTION for every view in generation/analysis; remove
  FRONT suppression and separate override substitution. Reuse WP1 for old inputs.
- Acceptance: Syn BACK includes hidden ears; face-only facts remain scoped; old
  overrides survive; source maps identify original lines and review agrees.
- Validation: disposable compiler checks for eight views, three FRONT modes,
  uploaded/published input variants and one view-scoped supplemental image.
- Status: complete. Prompt generation and analysis use the canonical description;
  legacy fragments are independently conditioned. Existing authoring requirements
  and all-view evidence are covered by disposable checks and the approved suite.

### WP3 - Canonical authoring and retained workflow compatibility

- Dependencies: WP1 and WP2.
- Files/interfaces: Wizard services/HTML, source groups, Container review lists,
  metadata, shared template/manual, existing Wizard scenario and seed.
- Work: emit only the new key/heading; remove override authoring and FRONT-only
  guidance. Handle retained session keys/attempts and proposal anchors at existing
  boundaries. Preserve original frozen asks, conflict checks and saved records.
- Acceptance: create/edit/save/reopen uses canonical output. An old Wizard session
  and pending old-section proposal remain usable or report a real master conflict;
  stale responses cannot apply to a new attempt or recreate retired sections.
- Validation: existing Wizard/Template Editor scenarios and disposable retained
  session/proposal checks. Repair key assertions without expanding coverage.
- Status: complete. New Wizard keys, fixtures, labels, manuals and source selection
  use the canonical name. Existing Wizard and upstream-image journeys pass; old
  line-review snapshots retain their recorded physical keys.

### WP4 - Extend the reviewed migration workflow

- Dependencies: WP1 conversion and validated readers/writers from WP2/3.
- Files/interfaces: existing migration service/CLI; explicit transform selection,
  purpose-aware manifests/validation and shared apply/resume/restore.
- Work: add Character-only reporting and scoped equivalence checks. Preserve the
  existing grouped migration and recovery. Exercise fences with disposable roots.
- Acceptance: reports do not mutate targets; no unlisted files change; stale or
  ambiguous reports cannot apply; resume/idempotence/guarded restore work.
- Validation: disposable report/apply/resume/restore, changed-master/inventory,
  wrong-root/transform, backup/proposed hash and old-manifest recovery checks.
  Record exact CLI commands after implementation; proposed flags are not current.
- Status: complete. The existing report/apply/recovery owner now supports an
  explicit Character-only transform and records its identity in each manifest.
  Toy-root report/apply/resume/restore checks are recorded below.

### WP5 - Isolated integration validation and rollout documentation

- Dependencies: WP2, WP3 and WP4.
- Files/interfaces: disposable `.codex_tmp/issue-156/` or `test-results/issue-156/`
  artifacts, existing fixture, affected knowledge and new ADR.
- Work: compile copied real masters before/after conversion. Verify fresh
  Container BACK preparation, frozen transport prompt, scoped guide order,
  review facts and source mapping. Check one completed candidate retains its
  prompt/references, frozen retry and selection/locking after a fixture edit.
- Acceptance: fresh transport captures the fix; saved images/requests remain
  valid; regression checks use no live/test execution or normal queues.
- Validation: commands below, named disposable checks and final diff review.
  Record code validation separately from WP6's actual library migration.
- Status: complete. Affected prompt, local-character, data-model, code-map and ADR
  documentation is updated. The approved twenty-scenario validation and final
  diff review are recorded below.

### WP6 - One-time Test then Live master cleanup

- Dependencies: WP5 passes; compatible runtime deployed through the established
  authorized process; instance paths verified and writers quiesced.
- Files/interfaces: manifest-listed Character.md masters beneath the two named
  roots; retained reports/backups/journals and this plan.
- Work: generate/review separate reports; resolve blocked rows within scope or
  ask about concrete ambiguity. Apply Test and verify, then Live and verify with
  each manifest digest and actual lock paths. Preserve recovery evidence.
- Acceptance: eligible masters contain HEAD_EDIT_DESCRIPTION and neither retired
  marker; no instruction is lost and unrelated files remain unchanged.
- Validation: migration verification, independent read-only inventory, all-view
  equivalence, deterministic compilation and idempotence. Record counts, hashes,
  evidence paths and blockers. Complete/archive only after both rollouts finish.
- Status: complete. Test's 11 and Live's 8 reviewed masters were migrated and
  verified. Both compatible deployments are healthy.

## Validation to run during implementation

- `npm.cmd run test:e2e -- --grep "character-to-costume"`: S2 Container production
  and publication journey, not direct tag coverage.
- `npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs`: captured
  Body/Head source ownership and FRONT phase-change intent.
- `npm.cmd run test:e2e -- workflow-template-edit.spec.mjs workflow-character-wizard.spec.mjs`:
  existing template save/conflict behavior and Wizard authoring.
- `npm.cmd run test:e2e`: final approved twenty-scenario isolated baseline.
- Disposable checks above fill the named conversion, compatibility, compiler,
  transport and migration gaps. No new permanent tests, dependencies or live
  model calls. Final `git diff --check` and diff review check unintended changes
  and legacy names outside documented compatibility.

## Risks and alternatives

- Five Live overrides contain actual instructions. Removing their markers without
  merging their bodies would lose creative data. Scope resets at old boundaries
  make raw concatenation unsafe.
- Applicable untagged description facts newly reach derived views by design.
  Existing FRONT-only prose needs tags; do not guess visibility or silently
  rewrite contradictory facts. Report concrete ambiguity in migration evidence.
- PRESERVE may repeat description facts. Do not add semantic deduplication,
  global prohibitions or unrelated restructuring.
- The earlier cosmetic rename/retained override approach is superseded by Joe's
  request for actual identifier cleanup, consolidation and library migration.
- Saved sessions/proposals justify narrow legacy readers after master cleanup;
  they do not justify exposing two authoring systems or writing old keys anew.

## Progress and decisions

- 2026-12-07: read-only Syn reproduction confirmed section suppression; original
  source/filter assertions passed. No implementation or library writes.
- Joe approved the revised plan and authorized implementation and the named
  Live/Test migration. Merge and deployment were held until separately approved.
- Implementation completed for WP1-WP5. The compatibility reader independently
  conditions old physical fragments and carries their source line maps. The CLI
  emits a versioned Character-only report. The shared template and new authoring
  use only `HEAD_EDIT_DESCRIPTION`.
- Final read-only reports are at
  `C:/Users/Joe/Projects/Zet_Runtime/template-migrations/issue-156/review5-live/`
  and `.../review5-test/`. Both have zero blocked rows; each includes exact backups,
  proposed bytes and diffs. Live digest:
  `d4106eba75877f3f93a72158254d0bf65bc901d340973b86a43318b2b92de40e`.
  Test digest:
  `7389add568aa80f080b6f3c0065664dd97aa7884e7101005e072b79cac891181`.
- Test and Production deployed revision `5f648fdb7b8be39d06632ad31c638837f1068228`
  through their documented updaters. Production config resolved Live, runtime-state
  and queue paths as `E:/Zet/Zet_Library_v5`,
  `C:/Users/Joe/Projects/Zet_Runtime/state` and `D:/Zet/AI_Queue`; Test paths were
  verified separately. The Live pre-apply report exactly matched its reviewed
  manifest. Writers were quiesced for both applies.
- The reviewed Test migration completed 11 targets using digest
  `7389add568aa80f080b6f3c0065664dd97aa7884e7101005e072b79cac891181`. The Live
  migration completed 8 targets using digest
  `d4106eba75877f3f93a72158254d0bf65bc901d340973b86a43318b2b92de40e`. Fresh
  reports found all 19 targets unchanged with zero blocked rows. Test is healthy on
  port 8082; Production is healthy on port 8081.
- PR [#158](https://github.com/Joebok/Zet/pull/158) merged as
  `5f648fdb7b8be39d06632ad31c638837f1068228`; it references rather than closes #156.
  The issue remains open.
- Board synchronization Action
  [run 47904456543](https://github.com/Joebok/Zet/actions/runs/47904456543)
  completed successfully. After Test deployment, Status was moved to `On Test`.
  Saved board values were verified as Status `On Test`, Horizon `Now`, Attention
  `None`, with label `in-progress`.

## Observed validation and final results

Observed validation:

- `npm.cmd run test:e2e`: final approved isolated baseline passed all 20 scenarios
  after the migration marker-format and old-master availability fixes (2.3 minutes).
- Existing Wizard and template editor scenarios passed together after that fix
  (2 tests, 11.7 seconds).
- Focused Head upstream and Character Wizard scenarios: 2 passed after the
  required-section compatibility change.
- A private development fixture copied the old-format Syn master and compiled
  generation plus analysis for all eight views. The scoped BACK ear fact appeared
  in BACK and stayed out of FRONT; source maps retained the physical legacy
  section and original line number.
- Migration reports compared old and proposed descriptions for all eight views
  across 8 Live and 11 Test masters. All rows are ready, none blocked; original
  source hashes and unrelated files remain unchanged. The proposed files use
  `## Description`, contain only `HEAD_EDIT_DESCRIPTION`, and are idempotent.
- Disposable migration lifecycle passed read-only report, apply, replay, restore,
  and changed-master rejection. Conversion checks passed empty, override-only,
  canonical-empty, idempotent and unsupported-default cases.
- `python3 -m json.tool Config/Prompt_Section_Metadata.json` and
  `git diff --check` passed. No permanent test scenario or dependency was added;
  no live model call or render was used. The only library writes were the two
  reviewed Character-master migrations recorded below.
- Issue-worker revision validation passed on `bf3876aa` and recorded its
  `git diff --check` result.

- Test deployment E2E passed the approved twenty-scenario release baseline.
  Migration applied to all 11 reviewed Test masters; an immediate read-only report
  found all 11 `unchanged` with zero blocked rows. The migration journal records
  action `apply`, the approved digest and the exact 11 completed paths.
- Using deployed code and the migrated Test Syn Adult master, all eight configured
  head views compiled in non-renderable analysis-preview mode. No render was
  dispatched. Test restarted healthy on revision `5f648fdb7b8be39d06632ad31c638837f1068228`
  with boot `df1d35eb2cdd492fba9bcf41629ae1f3`.

- Production deployment E2E passed all 20 approved scenarios. Live migration applied
  all 8 reviewed masters; the post-apply report found 8 unchanged with zero blocked
  rows. The journal records action `apply`, the approved digest and all 8 paths.
- Using the deployed Production compiler and migrated Live Syn Adult template, all
  eight configured views compiled in non-renderable analysis-preview mode. The
  tagged ear-visibility rule appears for BACK and not FRONT. Production restarted
  healthy on revision `5f648fdb7b8be39d06632ad31c638837f1068228` with boot
  `2d682830430642588f4290d622986d8e`. No render was dispatched.

The first full-suite run exposed two failures because its already-running server
had imported the old required-section tuple. Retained error context showed the
canonical section in the template but the old key in the validation error. The
required-name fix made focused scenarios pass. Disposable legacy Wizard probes
then found and fixed old-master availability and marker placement during conversion.
The focused Wizard and template editor scenarios and all 20 approved baseline
scenarios passed after both fixes. Fresh all-view reports again contain zero
blocked rows. Code delivery and both library rollouts are complete. Issue #156
remains open for Joe's review; no production render was dispatched.
