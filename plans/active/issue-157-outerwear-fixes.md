# Outerwear visibility and image-led prompt compilation

Status: active - implementation complete; review handoff prepared.
Related issue: [Zet #157 - Outerwear Fixes](https://github.com/Joebok/Zet/issues/157).
Prepared: 2026-12-07.
Branch: `codex/issue-157-outerwear-fixes`.
Worktree: `C:/Users/Joe/.codex/worktrees/issue-157/Zet`.
Inspected base: `b243f6544ad1828a8ba6f30189317d78751dcde8` (`origin/main`).

## Goal and scope

Show existing Costume/Outerwear containers on Character Overview even before an
image is locked. Compile layered Dressing prompts as an edit of the published
costumed image: that image carries the underlying outfit, while the outerwear
master supplies added garments and optional, view-conditioned fitment instructions.

This is a correction to issue #147's existing combination workflow. Reuse its
identity, reference admission, boards, compiler and publication path. Include
production generation, analysis/text previews, prompt-source reviews, Image
Generator staging and private Costume Wizard trials where they consume this
behavior. Preserve ordinary Dressing and all three supported rendering modes.
Do not add arbitrary layering, a new render workflow, every possible costume/layer
pair, permanent tests, dependencies, migration of creative masters, or deployment.

Joe requested planning only. Approval of this plan is required before implementation
under [the issue workflow](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review).
Packets are sequential work units for one agent, not delegation authorization.

## Verified current behavior

- `LocalCharacterOverviewService.overview` creates ordinary Costume groups from
  templates, but creates combinations only from `LocalAssetSourceService.list_sources`.
  That source service intentionally returns available, approved locked images.
  Consequently a saved combination with no published image has no Overview group.
  Discovered combination groups also lack `template_path`, although
  `character_hub.js:renderGroup` always offers an Edit costume template action.
- `character_container_identity.py` already owns normalized identities, bounded
  `container_paths` traversal, canonical paths and category keys. Combination paths
  are `<base>/outerwear/<layer>/container.json`; schema versions 1 and 2 are read.
  `CharacterAssetContainerService.detail` creates missing records and can recover
  publication state, so it is unsuitable for a read-only listing of possible pairs.
- `CharacterAssetContainerService.dressing_base_reference` already resolves the
  approved, published base-only Dressing image for a layered request. Ordinary
  Dressing resolves Assembly. `resolve_references` also handles no-reference,
  design-reference and Rotate modes with ordered bindings. The missing image-source
  switch is therefore not the primary defect.
- `Scripts/Run_Costume_Dressing_Jobs.py:compile_costume_dressing_job` first calls
  `load_costume_dressing_section_data` with the underlying Costume master, then
  appends `COSTUME_OUTERWEAR` and layer equipment. Base costume description,
  view notes, equipment and metadata such as Footwear Contact remain available
  to the prompt. The existing layered edit task already says to preserve the outfit,
  but this does not prevent competing base-template instructions.
- `costume_dressing_v2.md` and `costume_rotation_v1.md` contain shared wording
  and construction/finish instructions that need a layered interpretation.
  Compiler analysis guidance, review checklists and dependency notes also contain
  Assembly-specific wording. Changing only the opening sentence is insufficient.
- `CharacterContainerPromptService.compile` hashes Character.md, the base Costume
  master and Outerwear master. `CharacterContainerTemplateService._sources` exposes
  the same three editable sources. Text preview builds a similar compiler job.
  These callers must agree on which master actually governs a layered prompt.
- The shared Costume template has `COSTUME_OUTERWEAR`, combining garment and fitting
  prose, but no separate Outerwear Fitment section. `CostumeService` validates
  templates against the shared section inventory; adding a section without optional
  compatibility handling would reject older masters.
- `CostumeWizardService._render_job` freezes a base master and base Dressing FRONT
  into its private workspace; the retained `LocalCharacterAssetPipelineService`
  adapter passes both master paths to this same compiler. The Wizard assembles its
  outerwear interview into `COSTUME_OUTERWEAR`.
- The existing mode-conditioning and view-conditioning services already handle
  `COSTUME_` sections as body-domain prose, including tagged bullets and source
  locations. No independent fitment tag parser is needed.

Relevant owners: [local characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#reusable-outerwear-issue-147),
[prompts](../../Docs/COMPONENTS/PROMPTS.md#outerwear-composition-issue-147),
[data model](../../Docs/DATA_MODEL.md#optional-outerwear-containers-issue-147),
[ADR 0077](../../Docs/DECISIONS/0077-layered-outerwear.md),
[finished-image policy](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
The older issue #147 plan is historical context, not a substitute for these inspected callers.

## Architecture and desired behavior

### Overview membership belongs to containers, image availability to sources

Add a focused read-only saved-scope listing on `CharacterAssetContainerService`,
using the existing identity/path helper. Validate record version, universe,
character, phase, pipeline, complete scope and canonical location. Do not create
containers, recover publications, inspect every candidate's lineage, or require
an approved image just to list a saved scope. Skip malformed or out-of-scope
records safely. Reuse existing scope comparison rather than inventing parallel
identity rules.

Overview unions ordinary costume-template groups with saved Dressing scopes,
deduplicating by the full normalized identity. Existing locked-source rows supply
thumbnails and lock flags, not group eligibility. A combination shows all configured
views, including empty boards, under current display names such as
`Travel Outfit + Rain Cape`. Slugs remain URL identity. Missing/renamed masters
must not hide a surviving finished-image container; use safe slug labels when no
current display name exists.

Keep board links, image URLs and Fill in Downtime actions scoped to both slugs.
For combinations, label and bind template editing explicitly to the Outerwear
master. Omit/disable that edit action with a clear reason when its master is
unavailable. Ordinary costume editing remains bound to its Costume master.
Do not create a Cartesian product of every base and outerwear template.

### One compiler, an explicit effective instruction source

Within the existing Dressing compiler, choose the effective instruction master
before loading renderable sections. Ordinary Dressing retains its present Costume
master path. Layered Dressing reads added garment instructions from the Outerwear
master, optional fitment, and its equipment sections only. Do not load base Costume
prose, equipment, footwear/contact values, auxiliary-reference declarations, or
preservation rules into the layered section set and then try to remove them later.
Base identity/type admission may still validate the selected ordinary Costume;
that does not make its content a prompt input.

Keep the approved matching base Dressing image as `base_costume`, with no Assembly
fallback. Preserve the existing attachment order and shared prompt contract.
Character/configuration metadata needed for identity, view and transport remains
available; do not add descriptive repainting of the person or underlying outfit.
Layer equipment describes added items only. Existing mixed garment/fitting prose
inside `COSTUME_OUTERWEAR` continues to work unchanged.

Expose the effective governing master paths from `CharacterContainerPromptService`
and reuse that decision for its provenance and
`CharacterContainerTemplateService._sources`. For layered scope, Character.md
remains the existing character context and the Outerwear master is the editable
garment source; the underlying Costume master is excluded from prompt-source
hashes and improvement proposals. Keep combination identity and frozen base-image
provenance for ownership/publication. Update declared text previews and the private
Wizard adapter to exercise the same compiler branch; avoid a separate outerwear
compiler or new persistence model.

Review generated prompts, analysis criteria, dependency descriptions and source
maps together. No layered instruction may claim that its actual canvas is
Character-Assembly or direct removal of the base outfit. Rotate remains a viewpoint
change of a selected combined image, with the base-only target-view Dressing image
as the existing orientation reference. It must not discard the combination's
outerwear, import base-template prose, or describe its target reference as Assembly.

### Outerwear Fitment authoring and Qwen prompt contract

Add an optional `# Outerwear Fitment` section bounded by
`COSTUME_OUTERWEAR_FITMENT` markers to the shared Costume template and register it
in `Config/Prompt_Section_Metadata.json` as optional content. Update CostumeService's
missing-section compatibility check explicitly. Leave it empty by default. Absence and
empty content are valid for older masters. Meaningful content requires Costume
Type outerwear, consistent with `COSTUME_OUTERWEAR`. Do not rewrite saved masters.
The existing source editor exposes it through ordinary Markdown editing.

Run fitment through the existing render-mode conditioning, body-view conditioning,
normalization and source-map path, then emit it after outerwear design instructions.
For example, an untagged instruction applies to all views, `[f]` applies to FRONT,
and `[rearish]` applies to the supported rear group. Authored defaults, supported
mode annotations and line locations retain their existing semantics. No raw
view directives or empty section heading should reach the model.

New Wizard-generated masters include the optional empty section. Preserve explicit
fitment through draft edit/save/load, private test and acceptance. Keep the existing
Outerwear interview compatible; this change does not add a new mandatory interview
step or automatically split old creative prose into guessed categories.

The requested [Qwen prompting skill](C:/Users/Joe/.codex/skills/qwen-image-2-1-prompter/SKILL.md)
and its `references/edit_rules.md` support an operation-first instruction, explicit
canvas roles, a blanket preservation clause, and appearance detail only for the
added garments. Proposed single-image opening:

> Add the outerwear described below to the dressed person in the supplied image.
> Use the image as the canvas. Preserve the person's identity, anatomy, underlying
> outfit, footwear, equipment, pose, body and head direction, camera, framing,
> background and rendering style, except where the added outerwear naturally
> occludes them or the Outerwear Fitment instructions explicitly adjust garment
> placement. Fit the added garments to the existing body and clothing with the
> specified cut, ease and drape.

Follow with the compiled Outerwear design, optional added equipment and optional
Fitment instructions. Fitment authorizes clothing adjustment, not identity/anatomy
changes. Use natural image wording for one attachment and `<imageN>` for multiple
attachments, derived from actual ordering. Supporting combination images guide
outerwear construction only; they do not replace the target-view canvas. Rotate
uses its existing distinct camera/view contract. Keep pixel sizing in existing
render settings, not prose. Avoid duplicated quality/material boilerplate and
base-outfit descriptions. This is a prompt design proposal, not observed model
quality evidence; no actual issue image was supplied for visual evaluation.

## Impact and constraints

- No container schema, category key, Inventory relationship or queue protocol
  changes. Version 1 and 2 saved boards and existing base-only paths remain valid.
- New renders use current effective masters and eligible same-universe images.
  Retries retain frozen prompts, attachments, dimensions and attempt fencing.
- Completed images retain their exact prompts, selection eligibility and lock
  publication rules even when current masters change or disappear. Source
  differences remain an on-demand persistent FYI, never a lock blocker or new poll.
- Do not loosen `LocalAssetSourceService` into returning unpublished images to
  Narrative, Compare, Turnarounds or other reference consumers to fix Overview.
- Preserve ordinary Costume Wizard behavior and the private trial boundary.
  Do not expand the retired traditional character workflow.
- Documentation updates belong in the current local-character/prompt/data owners,
  shared Costume instructions, Code Map for the new listing/source decision, and
  Testing for actual validation. Update ADR 0077's affected contract rather than
  introducing a second competing outerwear decision record.
- Live/Test libraries are read-only. Dev copies and AI_Proxy jobs may use the
  authorized dev workflow; no downtime dispatch or scheduled exports in Dev.
  Test/Production deployment and new permanent scenarios require separate approval.

## Luna sized implementation packets

### WP1 - List saved combinations in Overview

- Dependencies: plan approval.
- Files/interfaces: `character_asset_container_service.py` saved-scope listing;
  `character_container_identity.py` existing traversal/scope helpers;
  `local_character_overview_service.py:overview`; `character_hub.js:renderGroup`.
- Work: add the bounded read-only listing; union and deduplicate groups; resolve
  display names and explicit Outerwear edit target; retain full-scope navigation,
  image routes and downtime enrollment.
- Acceptance: empty, generated/unlocked and published combinations all appear
  once with eight view links; base-only groups remain; no listing-created files;
  corrupt/foreign records are excluded; missing masters do not hide saved images.
- Validation: disposable isolated service/API/browser probe under
  `test-results/issue-157/`; `node --check zet/web/static/character_hub.js`;
  existing `npm.cmd run test:e2e -- workflow-z-character-management.spec.mjs`.
- Status: complete.

### WP2 - Add compatible Fitment authoring

- Dependencies: plan approval; interface established above, independent of WP1.
- Files/interfaces: shared `Costume_Template.md` and
  `Costume_Template_Instructions.md`; `Config/Prompt_Section_Metadata.json`;
  `costume_service.py` validation; `costume_wizard_service.py` assembly/draft
  round-trip and `costume_wizard_sections.py` only where existing mapping needs it.
- Work: add the optional marked section, compatibility validation and editing
  guidance; preserve Wizard draft content without new mandatory interview stages.
- Acceptance: old ordinary and outerwear masters still validate; new empty section
  is valid; malformed tags are rejected by existing validation; authored fitment
  survives save/load and private test/acceptance.
- Validation: disposable old/new template and Wizard round-trip checks;
  `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs workflow-template-edit.spec.mjs`.
- Status: complete.

### WP3 - Compile image-led outerwear instructions in every mode

- Dependencies: WP2.
- Files/interfaces: `Scripts/Run_Costume_Dressing_Jobs.py` section loading,
  metadata, edit task, analysis/review artifacts and dependency manifest;
  `Config/Prompt_Templates/costume_dressing_v2.md` and `costume_rotation_v1.md`;
  `character_asset_container_service.py:resolve_references` only for layered
  role wording/ignore semantics that still assume Assembly.
- Work: choose the effective instruction source before loading; omit base master
  prompt contributions; compile optional Fitment using existing conditioning;
  apply the Qwen contract and mode-specific reference language consistently.
- Acceptance: distinctive base-template sentinel text and referenced assets never
  appear in layered prompts, selected sections, review criteria or attachments;
  outerwear and applicable fitment do. Source maps point to the real layer lines.
  Single-image, design-reference and Rotate bindings remain ordered and valid.
  Ordinary Dressing keeps its existing behavior.
- Validation: disposable compiler fixtures for FRONT, a scoped non-FRONT view and
  all three non-FRONT modes, including generation and analysis/text preview;
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume"`.
- Status: complete.

### WP4 - Align prompt provenance, reviews, previews and Wizard trials

- Dependencies: WP3.
- Files/interfaces: `character_container_prompt_service.py` effective master
  paths/provenance; `character_container_template_service.py:_sources`;
  `character_container_text_preview_service.py`; `costume_wizard_service.py` and
  `local_character_asset_pipeline_service.py` retained private adapter.
- Work: reuse one effective-source decision; exclude base Costume from layered
  template proposals/hashes; ensure current previews and staged Image Generator
  requests use the same compiler and full combination identity. Keep any base
  admission snapshot only as identity evidence, not editable prompt content.
- Acceptance: base master text edits do not alter the layered prompt or its
  effective template hashes/proposal sources; layer edits do. Replacing the base
  published image changes the next request's captured image. Existing frozen
  retries and completed-image selection/locking remain usable. Private Wizard
  requests carry only outerwear instructions and the captured base Dressing image.
- Validation: disposable service/transport checks covering proposal preview,
  Image Generator staging, private Wizard compile and one completed-image case;
  `npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs workflow-costume-wizard.spec.mjs`.
- Status: complete.

### WP5 - Validate the complete task and synchronize knowledge

- Dependencies: WP1-WP4.
- Files/interfaces: affected documentation listed above; this plan and its eventual
  completed archive. No permanent test additions.
- Work: inspect Overview and compiled prompts in the isolated fixture; run the
  approved baseline serially; review final diff; record exact commands, revision,
  results and limitations. Update documentation only for verified behavior.
- Acceptance: all issue criteria below have evidence, baseline passes, no unrelated
  changes, and plan is archived only after implementation/validation complete.
- Validation: `npm.cmd run test:e2e`; `git diff --check`; syntax checks of changed
  Python/JavaScript files. Real render quality may be assessed in an authorized Dev
  copy through AI_Proxy if needed, with source libraries unchanged. Live Test
  acceptance/deployment is not assumed or required by this planning request.
- Status: complete.

## Validation mapping and approval boundaries

The maintained S2 scenario covers ordinary Dressing preparation, manual boards and
publication. Character management covers Overview availability and rename/archive
safety. Costume Wizard covers ordinary private-test/accept handoff; template edit
covers source conflict handling. Character source consumption covers published
source ownership and saved reference retention. These scenarios do not prove empty
outerwear visibility, absence of base-template text, or Fitment scoping.

Use disposable fixtures for those gaps: one base costume plus two outerwear
containers with different lock states; distinct base/layer text and auxiliary
references; all-view plus FRONT-only and rear-group Fitment bullets; a scoped
mode annotation; a frozen failed retry and a completed published image. Exercise
the API boundary and browser navigation, not just direct compiler calls. Retain
results under ignored `test-results/issue-157/`. Do not add these to the permanent
scenario inventory without Joe's explicit approval.

Final acceptance:

1. Overview lists the existing combinations before any image is locked and opens
   the exact requested combination/view. Locked thumbnails still resolve correctly.
2. Every new layered request uses the published same-view base Dressing source
   with no Assembly fallback and no underlying Costume template prompt content.
3. Outerwear Fitment is optional, editable, view/mode conditioned and attributable
   to its source lines; old masters continue to work without migration.
4. Prompt previews, reviews, Wizard trials and staged requests agree with production
   compilation; reference order, ordinary Dressing and frozen/completed behavior hold.

## Risks and alternatives

- Do not enumerate combinations from published sources alone, and do not broaden
  shared image-source eligibility. Both confuse workspace existence with image use.
- Removing base text only after rendering the prompt can leave declarations,
  metadata and review inputs behind. Select the effective source before loading.
- A separate outerwear compiler would duplicate binding and conditioning contracts.
  Use an explicit layered branch in the existing compiler and template substitutions.
- Older Outerwear prose may already contain fitment. Keep it executable as written;
  the new section is an optional clearer authoring location, not a migration demand.
- Rotate intentionally changes viewpoint. Apply its existing contract rather than
  blindly using the stationary edit preservation sentence in every mode.
- Software checks establish source exclusion, scoping and transport, not actual
  Qwen garment-fitting quality. Report any real provider evaluation separately.

## Progress and decisions

- 2026-12-07: Read original issue and comments (none), current workflow and relevant
  documentation/code/tests. Applied `in-progress`; board Action
  [47941767155](https://github.com/Joebok/Zet/actions/runs/47941767155) succeeded.
  Read-back showed Status `In Progress`, Horizon `Now`, Attention `None`.
- Verified no existing issue-157 branch/worktree before setup. The retained worker
  claim names issue 156; it was not recovered, changed or reused for this direct task.
- Created and attached this issue worktree from fetched `origin/main`; verified
  root and branch before the first repository write. Primary checkout is unchanged.
- Applied the requested Qwen skill's edit rules to the proposed prompt design.
- Joe approved implementation. Committed code/docs as `c697c746`; pushed the issue
  branch and updated draft PR #162. Board remains In Progress; no merge/deployment.

## Observed planning validation and final results

`python3 -m py_compile` passed for the changed Python modules; `node --check`
passed for `character_hub.js`; `git diff --check` passed. The focused
`npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume"` passed.
The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios in 2.2
minutes. During Costume Wizard, the fixture logged a non-failing AI workflow
resume `PermissionError`; all assertions passed. No permanent tests, dependency,
live model/render, or deployment was added. The full suite does not specifically
prove empty outerwear Overview membership or view-tagged Fitment compilation; those
remain limited by the absence of a dedicated disposable fixture in this pass.
The issue branch is pushed and PR #162 is draft for review. `git status` and board
readback remain the last handoff checks; archive this plan after merge/completion.
