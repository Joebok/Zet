# Reusable outerwear for Costume Dressing

Status: complete - implemented and validated for review handoff; merge/deployment require Joe.
Related issue: [Zet #147 - Outerwear Option](https://github.com/Joebok/Zet/issues/147)
Review copy: [plan and approval request on the issue](https://github.com/Joebok/Zet/issues/147#issuecomment-7490812183).
Prepared: 2026-12-07. Source baseline: `f47921c5` (`main`).

## Goal

Fit a reusable outerwear costume, such as a coat, jacket, or scarf, over an
existing dressed character. A Dressing container identifies a base costume and
an optional outerwear template. The same outerwear template can be used over
several base costumes without copying or permanently pairing the templates.
Costume Wizard must author, privately test, and accept an outerwear template.

Joe approved implementation through review handoff on 2026-12-07. Implementation uses one agent. Each work packet below is Luna sized,
with one bounded responsibility and explicit dependencies.

Scope includes current container boards, compiler and review inputs, Wizard,
dashboard navigation, published-source consumers, and affected lifecycle paths.
It excludes multiple stacked outerwear layers, cross-character/phase template
sharing, revival of retired batch UI, bulk migration of masters, new dependencies,
new maintained tests, and live production rendering.

## Current behavior and evidence

- [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py)
  owns scope validation, paths, boards, preparation, frozen requests, collection,
  publication journals, selection, and locks. `_scope` identifies Dressing by
  universe/character/phase/pipeline/costume. `_path` ends at
  `<pipeline>/<costume>/container.json`; records currently use schema version 1.
- `resolve_references` always obtains the matching published Character Assembly
  view for Dressing. FRONT uses that image alone before authored auxiliary
  references. Other views support `doll-dressing-ref`, `doll-dressing-no-ref`,
  and `rotate`, with a selected different view from the same Dressing board.
- [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py)
  loads one costume template and calls the production compiler. In
  [Run_Costume_Dressing_Jobs.py](../../Scripts/Run_Costume_Dressing_Jobs.py),
  `_dressing_edit_task`, reference validation, manifests, review text, and
  [costume_dressing_v2.md](../../Config/Prompt_Templates/costume_dressing_v2.md)
  assume Assembly and replacement of generic fitment clothing. Rotate has its
  own [template](../../Config/Prompt_Templates/costume_rotation_v1.md).
- [CostumeService](../../zet/services/costume_service.py) lists phase-local
  `Costume_*.md` files and validates exact logical section membership against the
  shared template. Adding a required section without compatibility handling would
  invalidate existing masters. Costume Role is descriptive free text, not a type
  discriminator. [Costume](../../zet/models/costume.py) has no outerwear field.
- [Costume Wizard](../../zet/services/costume_wizard_service.py) persists an
  interview with overview, upper, lower, and optional equipment sections.
  [costume_wizard_sections.py](../../zet/services/costume_wizard_sections.py)
  maps those facts into the shared template. `_render_job` captures published
  Assembly FRONT and uses the retained private FRONT pipeline adapter. Acceptance
  creates a template; it does not publish private test images to production boards.
- [Template review](../../zet/services/character_container_template_service.py)
  captures Character.md and one Costume template; its
  [text preview](../../zet/services/character_container_text_preview_service.py)
  independently declares an Assembly input. Both need the same effective
  composition as production compilation.
- [LocalAssetSourceService](../../zet/services/local_asset_source_service.py)
  enumerates one directory level and deduplicates by pipeline/costume/view.
  Character Overview, Compare, Turnarounds, Identity Keys, and Narrative reference
  choices consume those published sources. Rename/delete services and downtime
  identities also assume one Dressing container per costume.
- Existing S2 covers ordinary Assembly-to-Dressing generation and publication.
  Maintained Costume Wizard, Character board-safety, recovery, upstream-image,
  source-consumption, and character-management scenarios cover their named
  surrounding tasks. None establishes outerwear behavior. The current approved
  inventory is owned by [Testing](../../Docs/Testing.md), not older plan results.

## Desired behavior and acceptance

1. An ordinary costume still renders against matching published Assembly images.
   Existing URLs, boards, selections, locks, and saved Inventory references work.
2. Choosing base costume A and outerwear O opens a separate Dressing container.
   Its same-view primary input is the published lock from A's base-only Dressing
   container. Choosing base B and the same O opens another independent container.
   A, A+O, B, and B+O cannot overwrite or borrow each other's boards or settings.
3. Layered rendering adds only the specified outerwear and its explicitly authored
   adjustments. It preserves the underlying outfit, footwear, equipment, identity,
   anatomy, pose, and framing except where outerwear naturally covers them or an
   explicit fitting instruction requires an adjustment. Hidden base details are
   not moved or exposed to demonstrate their existence.
4. The Outerwear section describes new garments, fit, layering, openings, drape,
   and permitted adjustments in reusable terms. The template stores no base
   costume pairing. View/mode conditioning and image-reference syntax retain
   their existing meaning and ordered binding.
5. A missing published base view blocks a new layered render with a precise
   message and a link to that base board. It never silently uses Assembly or a
   different costume/view. Either current published quality is eligible under
   existing container rules.
6. All three existing non-FRONT modes remain available. Their optional dressed
   reference comes from the same A+O container. Rotate uses that combined dressed
   image first and A's matching base-only image for target orientation second.
7. Wizard offers ordinary costume or outerwear authoring. Outerwear interviews
   produce garment/fitting instructions without inventing a replacement outfit
   or footwear. A private test selects an existing base costume and captures its
   published Dressing FRONT. Changing that test choice does not bind the accepted
   template to that costume or modify production boards.
8. Reloads, deep links, Image Generator staging, review, retry, publication,
   downstream source choices, rename/delete previews, Recent Renders, and downtime
   enrollment retain the complete combination identity.

## Architecture and shared contracts proposed for approval

### Template ownership and compatibility

Keep outerwear in the existing costume library and service. Add optional metadata
`Costume Type: [costume]` or `[outerwear]`; absence means `costume`. Do not infer type
from a name, Costume Role, or AI prose. Unknown types are validation errors.

Add a marked `COSTUME_OUTERWEAR` section presented as **Outerwear**. It is the
authoritative description of added garments and fitting instructions. The existing
overview/identity fields identify the outerwear; enabled equipment facts describe
only additions. Ordinary garment facts remain owned by the base costume and its
published image. Do not merge identically named sections from two files or copy
the base outfit into the reusable outerwear template.

CostumeService owns type-aware validation: ordinary templates retain current
requirements and may omit the new empty section; outerwear templates require
non-placeholder Outerwear content and do not require replacement-outfit facts or
footwear. Keep all existing structural, view, mode, and reference validation.
Source Editor and Wizard use that same validator. Existing masters require no
rewrite; source editing must not insert sections as a side effect of a read.

### Container identity and serialization

Extend the normalized identity with optional `outerwear` (canonical costume slug,
empty for ordinary Dressing and all other pipelines). A base costume must be an
ordinary costume; an outerwear choice must be an outerwear template in the same
character/phase. Do not allow self-reference or a layered container as a base.

Keep the existing base-only path. Layered containers use:

```text
_state/CharacterAssetContainers/<character>/<phase>/costume-dressing/
  <base-costume>/outerwear/<outerwear-slug>/container.json
```

Use URL-encoded components and existing root-containment checks. Version 2 records
write explicit `outerwear`; version 1 base-only records and old journal scopes
normalize to empty outerwear. Unknown versions fail clearly. No bulk relocation
or catalog migration is needed. A normal subsequent save can upgrade a record.

Put pure identity normalization, path derivation, bounded container enumeration,
and source-category/route serialization in one focused
`zet/services/character_container_identity.py` module. Current path construction is
duplicated across container, source discovery, rename, and deletion owners. This
module handles identity only; CostumeService owns template eligibility and
CharacterAssetContainerService owns boards, source admission, and persistence.

Preserve positional service callers by adding an optional keyword argument where
appropriate. HTTP and browser routes carry `outerwear` separately from `costume`.
Do not concatenate display names to recover identity. Base-only source category
keys remain unchanged; layered category keys include an explicit `outerwear`
segment and both canonical slugs. Saved `inventory:<asset_id>` keys stay unchanged.

### Source admission, compilation, and publication

Extend the existing container reference resolver with a reusable Dressing-base
resolution method. Ordinary Dressing resolves Assembly; layered Dressing resolves
the base-only Dressing container. Production preparation and Wizard testing use
this owner for eligibility, including same universe/character/phase/view and an
available approved publication. Wizard stages private copies through its existing
capture path. Do not create another source-selection or persistence framework.

Give the layered source an explicit semantic role, such as `base_costume`, mapped
to the existing prompt `edit_base` role. Keep `character_assembly` for ordinary
jobs. Compile optional outerwear inputs through the current compiler, with the
base Costume Path and explicit Outerwear Path. Compiler source maps identify both
files, and a distinct Outerwear section prevents logical-section collisions.
Scope, template type, and source role must agree before submission.

Use shared composition data for preview, generation, staging, and template review.
Frozen requests capture the effective settings, both template identities/hashes,
ordered references, selected source candidate/Inventory IDs, and prompt. Retry
uses that request. Existing queue ownership, attempt fencing, and publication
transactions remain authoritative. Do not invent a second transport schema.

Retain container-ID/view lock ownership and existing Inventory transactions. Extend
publication classification to link both base costume and outerwear using existing
costume entities/relationships, with distinct labels and source categories. Do not
reclassify existing published images or change their IDs. Any legacy logical
reference key used for a layered output must also include outerwear.

### Completed images, lifecycle, and background work

Former source/template changes never block selecting or locking an already
harvested candidate. Preserve its prompt and frozen inputs; observed differences
are persistent FYIs under [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).

Rename must discover all containers using a template as base or outerwear, fence
active work/publication/proposals, preflight collisions, and update mutable
identities/paths using existing lifecycle behavior. Frozen production evidence
must not be regenerated from current sources.

Deletion preview must enumerate every affected combination and its protected
images. Keep explicit per-effect approval and server-side recheck before archive
or deletion. A shared outerwear template cannot disappear through the old
single-container deletion path. Published images and saved Inventory references
retain existing preservation rules; record surviving images' captured provenance
even if an approved operation removes their authoring workspace.

Extend downtime identity normalization so old enrollments mean empty outerwear
and new enrollments distinguish combinations. New combinations start unenrolled.
Dev verification must not dispatch downtime renders or scheduled video exports.
Polling stays compact and limited to visible active work.

## Implementation work packets

WP1-WP10 are complete. The listed files own each responsibility; touch callers
only as needed to carry the established contracts. Checkpoints do not authorize
delegation or require repeated approval after this plan is approved.

### WP1 - Costume type and Outerwear authoring contract

- Dependencies: plan approval.
- Files: `zet/models/costume.py`, `zet/services/costume_service.py`,
  `zet/services/template_validation_service.py`,
  `Shared_Library/Characters/_Shared/Costume_Template.md`,
  `Shared_Library/Characters/_Shared/Costume_Template_Instructions.md`,
  `Config/Prompt_Section_Metadata.json`; reuse the existing grouped-layout parser.
- Work: expose type in costume summaries; add optional section and type-aware
  validation. Preserve legacy ordinary templates. Define section conditioning and
  source attribution before compiler/UI work.
- Acceptance: unchanged fixture master validates; ordinary and outerwear uploads
  save through the same owner; invalid type, placeholder outerwear, malformed
  controls, and foreign paths fail without modifying source files.
- Validation: disposable parser/service checks under `test-results/issue-147/`;
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative authoring"`.

### WP2 - Shared combination identity and container persistence

- Dependencies: WP1.
- Files: new `zet/services/character_container_identity.py`,
  `zet/services/character_asset_container_service.py`,
  `zet/services/character_container_migration_service.py` only for default-empty
  compatibility with its existing callers.
- Work: implement normalized identity, base/layered paths, bounded enumeration,
  route/category serialization, and version handling. Thread optional outerwear
  through board reads/writes, locks, journals, owner metadata, recovery and cleanup.
  Do not run a migration or copy existing boards.
- Acceptance: old base-only records and pending journals recover; A, A+O, B+O,
  and A+P have separate state; stale revisions and wrong-scope candidates reject;
  unsupported record versions and path escapes reject.
- Validation: disposable persisted-record/journal checks;
  `npm.cmd run test:e2e -- workflow-character-board-safety.spec.mjs workflow-character-recovery.spec.mjs`.

### WP3 - Layered source admission and frozen render requests

- Dependencies: WP1-WP2.
- Files: `zet/services/character_asset_container_service.py`;
  existing frozen-input/image-request helpers only where contract propagation needs it.
- Work: extend Dressing-base resolution and ordered references for FRONT and the
  three non-FRONT modes. Capture full combination, actual effective settings,
  source IDs and both template sources. Preserve request-based retries and
  terminal-image selection/lock policy.
- Acceptance: A+O uses A's matching published lock; unavailable base view fails
  without Assembly fallback; wrong universe/phase/view cannot enter preparation;
  rotate order is combined source then matching base-only view; replacing a source
  after submission does not alter retry or block completed-image locking.
- Validation: disposable preparation/retry/completed-image cases;
  `npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs`.

### WP4 - Production compiler and shared prompt semantics

- Dependencies: WP1-WP3.
- Files: `Scripts/Run_Costume_Dressing_Jobs.py`,
  `zet/services/character_container_prompt_service.py`,
  `zet/services/chatgpt_prompt_contract.py`, `Config/Prompt_Task_Bundles.json`,
  `Config/Prompt_Templates/costume_dressing_v2.md`,
  `Config/Prompt_Templates/costume_rotation_v1.md`.
- Work: accept explicit base/outerwear composition, validate semantic source
  roles, emit Outerwear requirements and correct preservation language. Remove
  replacement/fitment/bare-foot assumptions only for layered jobs. Update manifests,
  source maps, guidance and review criteria. Keep auxiliary bindings ordered across
  both template sources and retain the ordinary compiler contract.
- Acceptance: preview and frozen production prompts agree; layer instructions
  preserve the base outfit and omit unrelated outerwear wardrobe defaults. An
  authored fitting exception is visible in prompt and review. Normal dressing and
  rotation retain their established inputs and behavior.
- Validation: disposable compile checks for FRONT plus representative non-FRONT
  dressing/rotation, view/mode filtering and cross-template image citations;
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume"`.

### WP5 - Template review, text previews, and Image Generator staging

- Dependencies: WP2-WP4.
- Files: `zet/services/character_container_template_service.py`,
  `zet/services/character_container_text_preview_service.py`,
  `zet/services/image_generator_staging_service.py`.
- Work: carry combination identity, include Character/base/outerwear sources with
  distinct IDs, reuse effective compiler composition, and route findings/diffs to
  the actual source file. Preserve accepted-source and revision fences. Stage the
  exact same prompt/references as the board.
- Acceptance: an outerwear-only proposal edits that template, never the base by
  accident; separate requested base edits remain explicit. Stale source approval
  fails safely. Captured evidence, review and staged inputs name the full combination.
- Validation: disposable source-map, accepted-diff/conflict and staging checks;
  `git diff --check` plus the existing Character source-consumption scenario at WP9.

### WP6 - Costume Wizard outerwear workflow

- Dependencies: WP1-WP4.
- Files: `zet/services/costume_wizard_sections.py`,
  `zet/services/costume_wizard_service.py`, retained private FRONT preparation in
  `zet/services/costume_render_mode_service.py` and
  `zet/services/local_character_asset_pipeline_service.py` only as needed.
- Work: persist type and optional test base; ordinary saved sessions default to
  ordinary. Add an outerwear interview and type-aware assembly/review mapping;
  skip irrelevant replacement-outfit questions. Extend the private adapter to
  carry the layered source and compiler inputs using WP3 admission. Fence test
  source changes by revision, retain prior private render evidence, and keep
  acceptance independent of the chosen test base.
- Acceptance: an outerwear draft can be tested over A then B and accepted once;
  no production board changes; missing base FRONT gives an actionable error;
  resumed ordinary sessions, model choice, section apply/save and late-result
  fencing keep their existing behavior.
- Validation: disposable prepared-answer Wizard checks;
  `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs`.

### WP7 - Dashboard routes, selectors, and review presentation

- Dependencies: WP1-WP6; WP8 source listings complete before final acceptance.
- Files: `zet/web/character_asset_container_router.py`, `zet/web/app.py`,
  `zet/web/static/character_asset_container.js`, `zet/web/static/zet.js`,
  `zet/web/templates/index.html`, existing scoped CSS only if required.
- Work: pass optional outerwear through every affected endpoint, image/input URL,
  source setting, action, history route and restore path. Add base and optional
  outerwear selectors, a visible combination label, and an upstream-board link.
  Add Wizard type/test-base controls and the Outerwear interview. Edit Template
  actions identify which source will open. Keep the shared Candidate Board adapter
  and its current visible-work polling policy.
- Acceptance: direct links/reload/back navigation preserve A+O; switching
  combinations cancels stale UI responses and preserves separate settings; saved
  review shows captured source/type instead of current selectors; old links open
  base-only boards. Desktop and narrow layouts show feedback beside the action.
- Validation: `node --check` on changed JavaScript and disposable isolated Chromium
  journeys/screenshots; run S2 and the existing Wizard scenario serially.

### WP8 - Published source discovery and downstream consumers

- Dependencies: WP2-WP4.
- Files: `zet/services/local_asset_source_service.py`,
  `zet/services/local_character_overview_service.py`,
  `zet/services/entity_library_service.py`, `zet/services/phase_comparison_service.py`,
  `zet/services/turnaround_service.py`, `zet/services/identity_key_service.py`,
  `zet/services/story_reference_service.py`, affected model/browser fields.
- Work: enumerate via the common identity owner; expose canonical base/outerwear
  fields and readable labels; deduplicate and group by the full identity. Extend
  Inventory classification within the existing publication transaction. Compare,
  overview, sheets and source pickers distinguish combinations and retain their
  exact deep links. Preserve existing ordinary category and Inventory keys.
- Acceptance: A and A+O are independently discoverable with correct views; a
  Turnaround cannot mix their images; Identity Key and Narrative choose the
  intended publication. Saved Inventory references resolve after source-board
  unlock/removal. Existing publication recovery remains atomic.
- Validation: disposable combination/source/publication cases;
  `npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs`.

### WP9 - Rename, deletion, and background identities

- Dependencies: WP2, WP7-WP8.
- Files: `zet/services/costume_service.py`,
  `zet/services/library_deletion_service.py`,
  `zet/services/downtime_render_service.py`,
  `zet/services/character_asset_container_service.py`, relevant route callers.
  `recent_render_service.py` changes only if its generic route grouping needs it.
- Work: use common enumeration for all base/outerwear dependencies; preflight
  lifecycle changes across affected containers; carry complete identity through
  Recently Rendered routes, downtime status/list/fill and cleanup. Preserve old
  enrollment identity semantics. Extend existing protected-image previews and
  revision checks instead of adding a parallel confirmation mechanism.
- Acceptance: renaming O updates A+O and B+O; renaming A preserves A+O continuity;
  collision or busy work fails before mutation. Deletion preview includes every
  affected protected image, and unapproved/stale effects cannot commit. Background
  enrollment and Recent Renders never open or fill a sibling combination.
- Validation: disposable lifecycle and enrollment checks with fake dispatch only;
  `npm.cmd run test:e2e -- workflow-z-character-management.spec.mjs`.

### WP10 - Integrated acceptance and owning documentation

- Dependencies: WP1-WP9.
- Files: this plan; `Docs/DATA_MODEL.md`, `Docs/COMPONENTS/LOCAL_CHARACTERS.md`,
  `Docs/COMPONENTS/PROMPTS.md`, `Docs/COSTUME_WIZARD_GUIDE.md`, `Docs/CODE_MAP.md`,
  `Docs/Testing.md`; a short ADR and its index entry for combination identity,
  source admission, optional template compatibility, and frozen-image policy.
- Work: run acceptance checks below, inspect the final diff and screenshots,
  record actual results/gaps, update only affected knowledge, and archive the plan
  after implementation is complete. Source-map/type/identity interfaces must have
  one documented owner each.
- Acceptance: one scarf or coat template works over two distinct base costumes;
  ordinary Dressing remains usable; reviewable evidence demonstrates exact input
  capture, state isolation and preserved saved references. No approval boundary
  or existing creative data is bypassed.
- Validation: `npm.cmd run test:e2e`, `git diff --check`, changed-file syntax checks,
  and final acceptance review against the original issue.

## Validation and environment

Use the verified Python 3 runtime (or the prepared worktree `.venv` under the
documented setup) and isolated fixture/private queues. Follow
[Development](../../Docs/DEVELOPMENT.md) and
[Testing](../../Docs/Testing.md). Implementation starts in an attached isolated
worktree under `C:/Users/Joe/.codex/worktrees/` with a `codex/` branch. If dev data
is needed, follow [DEV_ENVIRONMENT.md](../../Docs/DEV_ENVIRONMENT.md); source
libraries remain read-only. No live check or real inference is required to prove
these software contracts.

Run the packet-specific existing scenarios as changes settle, then the full fast
suite once after integration. Repair existing tests only to retain their approved
purpose. Do not add permanent outerwear scenarios without Joe's separate approval.

Disposable checks will live under ignored `test-results/issue-147/`, with commands
and evidence recorded during implementation. They must cover these gaps:

- One O over A and B, plus base-only and a second outerwear P: independent IDs,
  paths, settings, requests, lock ownership and publication discovery.
- FRONT and representative non-FRONT reference and rotate requests, supported
  quality, missing/foreign sources, view/mode-conditioned Outerwear text, and
  ordered citations from both files.
- Frozen retry after upstream relock/template edit; late answer fencing; select
  and lock a completed image after its former base source becomes unavailable.
- Outerwear Wizard draft/refine/save/resume, private test over two bases, source
  revision conflicts, acceptance without stored pairing, ordinary-session replay.
- Template review source routing, Image Generator parity, downstream grouping,
  rename/delete preview effects, preserved Inventory references, and route/enrollment
  compatibility. Dev background dispatch remains disabled.
- Desktop/narrow selector and review screenshots, stale-response navigation, and
  absence of browser errors or page-width overflow.

## Risks and alternatives

- This crosses identity consumers. Shipping only a selector/compiler change could
  hide or conflate outputs; WP2's shared identity contract precedes every consumer.
- Giving an outerwear template an ordinary replacement-outfit prompt could remove
  the base costume. Type-aware validation and explicit compiler preservation rules
  are required together. Model quality is separate from prepared-response proof.
- Reusing current compiler/private-trial infrastructure keeps one prompt path.
  Limit legacy adapter changes to the active Wizard consumer; do not resurrect
  retired production batch workflows.
- Deriving outerwear type from nonempty prose or overloading Costume Role would
  save a field but make eligibility ambiguous. Explicit optional type metadata is
  the recommended design. A generic arbitrary-source override or unlimited layer
  stack is unnecessary for the requested single optional outerwear layer.
- No bulk source migration is proposed. If implementation reveals a necessary
  source rewrite, catalog migration, or material contract change beyond this plan,
  stop at that specific approval boundary with concrete evidence.

## Progress and decisions

- 2026-12-07: read issue #147 and all current comments (none); inspected current
  ownership, compiler/reference contracts, Wizard private handoff, consumers,
  lifecycle paths, relevant knowledge, and maintained scenario assertions.
- Applied `in-progress`. Sync project board Action run `47881093141` succeeded;
  read-only board preview verified Status `In Progress`, Horizon `Now`, Attention
  `None`, with no pending changes.
- Plan recommends explicit costume type, optional Outerwear section, backward
  compatible base paths, one optional outerwear identity, and shared source
  admission. Implementation was subsequently approved in chat and all packets are complete.
- Approval requested: approve this plan's product behavior and implementation
  scope, especially the single optional layer and Wizard's temporary test-base
  choice. Planning authority does not start implementation.
- Published the complete review copy on issue #147 and applied `needs-input`
  plus `plan-ready`. Sync Action run `47882230999` succeeded. Saved board fields
  were verified as Status `In Progress`, Horizon `Now`, Attention `Needs Joe`.

## Final results

Completed WP1-WP10 in the isolated `codex/issue-147-outerwear` worktree based on
`f5b30a22`. Added type-aware optional Outerwear authoring, version 2 combination
identity with version 1 compatibility, shared source admission, layered compiler
contracts, private Wizard tests, multi-source reviews/staging, dashboard controls,
publication discovery/classification, typed Compare/Turnaround identities, lifecycle
handling, background collection and complete Recent Renders/downtime routes.

The legacy migration writer needed no change: it continues to create base-only
records that the normalized reader accepts. Derived consumers retain existing
Inventory IDs; new layered targets use explicit combination tokens. No master
migration, new dependency or permanent test was introduced. Source/type validation
and lifecycle preflight were tightened as implementation revealed affected callers.

Validation observed:

- `npm.cmd run test:e2e`: approved 20-scenario baseline passed twice; final run with
  a temporary disposable outerwear journey passed 21 checks in 2.6 minutes.
- After final source grouping/count adjustments, source-consumption and character
  management scenarios passed (2 checks, 9.1 seconds).
- Disposable service checks passed two bases with one outerwear template, all three
  non-FRONT modes, independent categories, captured three-source requests, shared
  outerwear rename, overview/Compare/Turnaround grouping and counts, typed token
  collision avoidance, old/new downtime identities, protected deletion admission,
  missing-base rejection and completed-image locking after upstream unlock.
- The temporary browser journey passed outerwear authoring/private rendering/
  acceptance, combined-board rendering and Inventory publication with prepared
  responses. The test file lives under ignored `test-results/issue-147/` only.
- Desktop/narrow screenshots were inspected; deep-link reload, no browser errors,
  and no horizontal page overflow passed. Evidence remains under the same ignored
  results directory. Changed Python/JavaScript syntax and `git diff --check` passed.

Navigation initialization, interview-loop and disposable harness failures were
fixed and rerun successfully. The original issue and approval remain acceptance
inputs. Documentation owners and ADR 0077 were updated. No production data was
modified. No real inference, downtime render or scheduled video export was run;
prepared checks do not establish live model garment-fitting quality. Merge and
Test deployment are deliberately pending Joe's approval.

Final completed-image checks also passed with the former Outerwear master missing. The final ordinary Dressing S2 rerun passed (14.9 seconds including setup).

Final lifecycle review added an explicit refusal for selected unpublished images when deleting a template. The disposable protection check and character-management E2E both passed after that guard. Published images continue through the existing confirmation preview.
