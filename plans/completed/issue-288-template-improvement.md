# Reviewable template visibility improvements

Status: complete - implementation validated and ready for review
Related issue: [Zet #288](https://github.com/Joebok/Zet/issues/288)
Branch: `codex/issue-288-template-improvement`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-288/Zet`
Investigation baseline: `35af0950` on fetched `origin/main`.

## Goal

Allow useful template improvements to reach human review when they change valid
view applicability. Keep accepted templates compilable and retain explicit
selection, preview and save. Apply the same policy to other workspaces where
their contracts match, as Joe requested during investigation.

Joe approved implementation with "Go go go" after the planning handoff.
No source-library writes, deployment, permanent tests or dependencies are proposed.

## Current behavior and evidence

The reported Space / Kat / Adult / Head Image Edit review is proposal
`378f3c4ba7e54b6a998401a25b7cdc03`, created December 23, 2026. Its direction asks
for rear hairstyle descriptions, facial details excluded from rear prompts, and
ears hidden in rear and rear-quarter views. The saved proposal contains zero
findings and sixteen rejections: fifteen tag-preservation failures and one
unchanged replacement. The master still matches the review's frozen source hash.

Read-only investigation recovered the actual responses from the two retained
StructuredResults records named by the completed workflow:
`AI_a51f79cc87d6a7e95ce3b956baea437f` and
`AI_3a4f27d6eadce3831dff80469666fa95`. The proposal itself discards rejected
replacement text; it cannot reconstruct those suggestions alone.

Three independent problems are confirmed:

1. `CharacterContainerTemplateService._head_edit_line_finding` rejects adding,
   removing or changing any leading view tag before compilation. Adding tags to
   untagged facial facts is essential to the reported request. The model prompts
   also tell it to preserve tags, conflicting with that request.
2. All fifteen changed replacements use full view names such as `FRONT`.
   `view_conditioning_service._expand` accepts short tokens and groups, but rejects
   those canonical names. The Character Template Instructions explicitly claim
   support for explicit view tokens. Simply removing the preservation check would
   still reject every changed suggestion.
3. The L012 and L019 hairstyle replacements put a second rear tag inside the same
   bullet. Only a leading tag controls a line. With names translated to equivalent
   short tokens for inspection, the rear instructions leak into FRONT as literal
   bracketed text and do not reach BACK. The single-line replacement rule prevents
   expressing the needed separate front/rear bullets.

The disposable replay at `test-results/issue-288/investigate.py` passed. It checks
the real saved edits against structure/ownership validation and section conditioning
for an empty context and all eight orientations, without starting Zet or writing
sources. Results:

| Saved suggestions | Assessment |
| --- | --- |
| 13 facial/preservation edits | Structurally valid with equivalent supported tags; suitable for human review, not automatic acceptance |
| 2 hairstyle edits, L012 and L019 | Useful proposed content, but require separate tagged bullets; replay verified the split reaches BACK correctly |
| 1 hair-color/style edit, L010 | Exactly unchanged; omit from selectable corrections |

This proves section applicability, not full production prompt compilation or image
quality. Those checks belong to implementation validation below. Some suggestions
also narrow complexion/freckle/age applicability, which is a human judgment call.

A read-only inventory also inspected 83 saved container/Fitting Room proposals
across Moonsea, Space and ZetTester. The fifteen immutable-tag rejections were
confined to Kat's report. Other Costume and Fitting Room rejections mostly report
non-unique or absent `before` text. In particular, the 23 saved Fitting Room
proposals contain nineteen exact-source-match rejections. Those are placement
protections, not evidence that artistic judgments are being overruled. Representative
older raw responses/workflows were no longer available in the inspected cache;
their replacement content therefore cannot be classified from rejection records
alone. Improve their retained diagnostics through the shared service, but do not
replace exact addressing with fuzzy matching or claim those edits were safe.

### Workspace and consumer inventory

| Workspace/path | Current owner and appropriate treatment |
| --- | --- |
| Body Reference directed text review | Same line-review service and version-3 response path; allow valid tag changes and bounded bullet expansion here too |
| Head Image Edit directed text review | Primary defect; frozen line identity, source ownership, compiler validation and human decisions remain authoritative |
| Head/Body candidate-backed and undirected reviews | Same service, exact-text findings; align instructions and diagnostics, retain exact unique source matching and pipeline ownership |
| Character Assembly Asset Container | Shared container service exposes reviews; keep its own source/compile contract, with no Head-specific ownership imposed |
| Costume Dressing and Outerwear containers | Same service with selected Character/Costume sources; allow valid applicability edits while preserving source selection, spatial, mode and reference contracts |
| Fitting Room | `FittingRoomTemplateService` subclasses the same service and substitutes one private source; fixes must reach its separate `fitting_room.js` review UI and preserve private writes/promotion |
| Minor Character | `MinorCharacterService.text_action` uses field proposals and explicit accept/dismiss, plus template-hash fencing. No immutable-tag comparison found. Shared parser compatibility applies; retain field and intake contracts |
| Retained local template and post-render jobs | `LocalTemplateRevisionService`, `LocalPostRenderPromptService`, and `LocalCostumePostRenderService` survive via workflow/continuation callers although old web routers are unmounted. They lack the container's immutable-tag gate. Shared parser fixes apply; do not revive retired UI or replace their lifecycle |

The costume post-render specialization already partitions source lines through
`costume_mode_conditioning_service.scoped_replacement`, owns view/mode scopes,
preserves spatial annotations, and keeps valid suggestions when a bounded repair
fails. Its prose-only response rule is a legitimate contract. Do not substitute
Head's raw tagged-bullet response for it or weaken anatomical-side protections.

## Desired behavior and architecture

- Compiler syntax and template integrity determine whether an edit is usable.
  A changed view scope is a visible review note, not a rejection or automatic save.
- Extend the existing `_expand` parser to accept exact canonical `VIEW_ORDER`
  names case-insensitively alongside short tokens/groups. Keep existing domain,
  exclusion, empty-match and malformed-expression checks. Do not add fuzzy aliases
  or create a second parser in an improvement service.
- The existing container service owns review admission, source-range replacement,
  affected-view compilation and diagnostics. Extend it rather than introducing a
  parallel template-review service or a workspace-specific fix.
- Permit a frozen editable prose bullet to become a bounded block of independently
  tagged bullets in that same section. Every output line must be a valid bullet;
  preserve indentation/bullet structure and reject inserted section/directive/
  heading/reference contracts. Validate the entire overlay with existing owners.
  Reject a recognizable extra inline visibility expression with an actionable
  "use separate tagged bullets" reason; do not silently reinterpret arbitrary prose.
- Keep frozen line IDs/source offsets stable. The current catalog includes directive
  lines; exclude these from advertised/editable prose without renumbering historical
  IDs or invalidating saved version-1/2/3 reviews.
- Compute affected views from before/after compiled prompts and review criteria,
  including views that lose a fact. Show before/after and the applicability change;
  let Joe decide semantic and artistic value.
- Validate findings independently so malformed siblings do not hide valid edits.
  Preserve rejected before/after, source/line identity and specific reasons when
  available. Unchanged output is informational, not a usable correction. Keep
  response-size limits and current no-usable-results messaging truthful.
- Selection validates the combined overlay; preview precedes acceptance; acceptance
  rechecks source conflicts and existing publication protections. No "accept anyway"
  path for invalid compiler structure or reference bindings.
- Keep schema-2 proposals readable using optional diagnostic/review-note fields.
  Old records missing replacement evidence show their existing reasons. Re-run
  analysis after the fix for new selectable suggestions; do not migrate historical
  records or couple the UI to machine-local StructuredResults caches.

## Impact, invariants and documentation

Primary files: `zet/services/view_conditioning_service.py`,
`zet/services/character_container_template_service.py`,
`zet/web/static/character_asset_container.js`, and
`zet/web/static/fitting_room.js`.
Reuse `LocalTemplateRevisionService._validate_text/_validate_owned`,
`TemplateValidationService`, `CharacterContainerTextPreviewService`,
`TemplateSourceService`, and the existing selection/publication methods.
Change those supporting owners only where needed by their existing contracts.

Shared parser consumers include character, costume and Minor Character conditioning,
Template Editor applicability/validation, source overlays, scoped costume replacement,
and retained workflow continuations. Preserve all existing token semantics.
No new persistent library format, queue protocol, render input version or reference
order is required. No existing rendered image, lock, frozen ask or retry is rewritten.
Fitting Room acceptance writes its private template; promotion remains separate.

Documentation owners: `Docs/COMPONENTS/LOCAL_CHARACTERS.md` for review behavior,
`Docs/COMPONENTS/PROMPTS.md` and
`Shared_Library/Characters/_Shared/Character_Template_Instructions.md` for grammar,
`Docs/CODE_MAP.md` for current shared ownership, and `Docs/Testing.md` for actual
validation. Update the live entries rather than duplicating historical rollout notes.
ADR 0077 already establishes tagged all-view Head authoring; this is a correction
to that contract, not a new architectural subsystem.

## Implementation packets

### WP1 - Reconcile the shared visibility grammar

- Dependencies: none.
- Files/interfaces: `view_conditioning_service._expand` and its documented tag grammar.
- Work: accept exact canonical view names through the existing token lookup. Keep
  short/group/domain/exclusion behavior and errors. Feed authoring guidance from
  existing `VIEW_ORDER`, `VIEW_SHORT` and group definitions rather than copied lists.
- Acceptance: full names and equivalent short expressions select identical views;
  unknown tokens, mixed domains and empty selections still fail.
- Validation: disposable Python comparison using `_expand` and `condition_section`
  for canonical/short/domain/negated expressions; include Character, Costume and
  Minor Character sections. Run existing Template Editor scenario in WP5.
- Status: complete.

### WP2 - Admit safe visibility edits and bullet blocks in the shared review service

- Dependencies: WP1.
- Files/interfaces: `character_container_template_service.py`, especially
  `_head_edit_line_candidates`, `_head_edit_line_finding`, `_review_findings`,
  `_review_job`, `_selected`, `decide`, and `accept_review`.
- Work: replace immutable-tag policy with structural validation and compilation;
  support same-section bullet blocks; preserve line identities and alternatives.
  Check source/section ownership and reject compiler controls or packed inline
  scope expressions. Retain bounded rejected evidence, stable suggestion numbering
  and optional applicability notes. Skip exact no-ops without losing valid siblings.
  Update directed and general review instructions to allow justified view changes,
  describe valid tag syntax, and request separate bullets for separate scopes.
  Verify block edits apply at original offsets and combined selections still pass
  existing validation and conflict checks.
- Acceptance: the thirteen real tag-only/applicability suggestions can reach review;
  corrected two-bullet hairstyle proposals reach rear views; the raw packed forms
  remain blocked with useful evidence. Head cannot modify other character sections;
  Body keeps its own section catalog. No automatic source save or cache migration.
- Validation: disposable service replay with prepared responses and all-eight-view
  `CharacterContainerTextPreviewService.compile`; selection/preview/accept against
  isolated copies, including stale master, conflicting alternatives and malformed
  tag/control cases. No live inference is necessary.
- Status: complete.

### WP3 - Show review notes and blocked evidence consistently

- Dependencies: WP2's optional public finding/diagnostic fields.
- Files/interfaces: `character_asset_container.js` and `fitting_room.js`; shared
  review presentation helper only if it meaningfully removes duplication of the
  changed rendering. Keep business validation in the backend service.
- Work: display before/after, computed affected views and view-scope notes for
  selectable findings; display rejected replacement text/reason when available.
  Explain separate-bullet format failures. Keep rejected edits unselectable,
  existing preview/accept controls, escaped DOM text and old-record fallbacks.
- Acceptance: users can evaluate a valid visibility change and understand a blocked
  proposal in both interfaces; checkbox changes require a fresh combined preview;
  scope navigation and pending-only polling retain their current behavior.
- Validation: `node --check` for affected scripts and disposable fixture browser/API
  checks with mixed valid, malformed, unchanged and historical diagnostic records.
- Status: complete.

### WP4 - Verify related workspace contracts and apply matching adjustments

- Dependencies: WP1-WP3.
- Files/interfaces: shared container review service and Fitting Room adapter;
  `minor_character_service.py`, `minor_character_templates.py`,
  `local_template_revision_service.py`, `local_post_render_prompt_service.py`,
  `local_costume_post_render_service.py`, and
  `costume_mode_conditioning_service.py` for focused caller verification.
- Work: exercise Body, Head, Assembly container, ordinary Dressing, Outerwear and
  private Fitting Room review with representative prepared findings. Confirm shared
  instructions/diagnostics reach text-only and candidate-backed jobs. Trace retained
  continuations before any supporting change; keep valid scope changes possible
  where already supported. Apply only demonstrated equivalent instruction or
  validation fixes. Preserve costume prose-only/view-mode partitioning and Minor
  Character field acceptance. Do not add automatic repairs/provider requests or
  rebuild retained workflows merely to unify superficially similar formats.
- Acceptance: matching workspaces receive the shared fix without independent policy
  copies; Fitting Room cannot write its production source; costume spatial/mode
  safety and Minor Character accept/dismiss/template-hash behavior remain correct.
  Record paths needing no additional change and why.
- Validation: disposable prepared-response service/transport checks for the named
  workspaces and direct shared-parser checks for retained callers. Reuse existing
  Minor Character and character-to-costume journeys in WP5.
- Status: complete.

### WP5 - Validate, document and publish for implementation review

- Dependencies: WP1-WP4.
- Files/interfaces: affected documentation listed above; this active plan and
  eventual `plans/completed/issue-288-template-improvement.md` archive.
- Work: record the final workspace matrix and evidence, run existing checks, review
  the diff for unrelated changes, finish/archive the plan, commit/push, and deliver
  the issue PR through the normal workflow after implementation approval.
- Acceptance: baseline passes and new contracts have disposable direct evidence;
  validation limitations are explicit. No merge or deployment without Joe's request.
- Validation: `npm.cmd run test:e2e` (approved twenty scenarios), `git diff --check`,
  Python syntax/import checks and `node --check` on changed scripts. Use focused
  existing Template Editor, character-to-costume, upstream Body/Head and Minor
  Character journeys during development where useful; do not repeatedly run the
  full suite without changes or failures warranting it.
- Status: complete.

## Validation and limits

Observed during planning: read-only issue/source/response inspection; saved-source
hash comparison; disposable replay of sixteen real suggestions with section
conditioning across eight views plus empty context, structure and ownership checks.
The replay intentionally translates canonical names to existing short tokens only
in memory to isolate the parser mismatch; no application patch was made.

The maintained suite covers Template Editor save/conflict, character board tasks,
upstream identities, Minor Character authoring and general publication. It does
not directly cover these template-improvement decisions or private Fitting Room
review. The packet-specific disposable checks fill those gaps without expanding
permanent coverage. Do not claim artistic quality from prepared responses or
section-only conditioning. No E2E run is needed for the planning document itself.

For implementation, prepare the existing isolated fixture with verified Python 3
and `ZET_WORKER_MODE=1`. A staged Kat dev copy may be used if production compilation
needs real context; follow `Docs/DEV_ENVIRONMENT.md`, keep the source read-only and
use prepared responses first. No live model/render request or Test acceptance is
required by this plan. Any separately requested Test operation needs the explicit
deployment workflow.

## Risks and alternatives

- Relaxing only the preservation comparison is insufficient: full-name syntax and
  packed scopes are independent confirmed failures.
- Valid syntax cannot determine artistic correctness. View changes remain visible
  and optional, and combined compiler/persistence validation remains mandatory.
- Bullet expansion can shift offsets and complicate alternatives. Apply replacements
  against frozen original ranges in reverse order, preserving overlap checks and
  one choice per source-line alternative group.
- Widening shared parser syntax reaches many consumers. Limit it to exact existing
  canonical names and check equivalence, avoiding broad parser rewrites.
- Historical rejected text is missing from proposals. Do not promise old reviews can
  be made selectable after upgrade; a fresh analysis is the supported recovery.
- Costume post-render scopes intentionally differ from whole-line Head authoring.
  Retain that owner and its protections; broad workflow consolidation is unnecessary.

## Progress and decisions

- Investigation confirms changes are warranted and identifies the actual rejected
  edits, including two useful but incorrectly scoped hairstyle replacements.
- Joe requested equivalent fixes across other workspace template-improvement jobs;
  the workspace inventory and WP4 incorporate that scope.
- Isolated issue branch established before the first plan/evidence write. Primary
  checkout and source library remain unchanged by authored work.
- Joe approved the plan; implementation and isolated validation are complete.

## Final results

Implementation complete. Shared service/parser and both review interfaces are updated.
Both approved baseline runs passed all 20 scenarios (2.7 and 2.6 minutes), including
the final run against settled product source. Disposable compiler, acceptance,
workspace and browser checks passed as recorded below. No live data or deployment
was changed. Delivery is a draft PR for Joe; merge and Test require authorization.

## Implementation checkpoint

WP1-WP4 implemented. Shared canonical token parsing, container bullet admission,
model guidance and bounded diagnostics are updated. Both review interfaces show
notes and rejected replacement text. General exact-text reviews validate view
syntax independently so a malformed sibling does not hide a valid finding.

Observed disposable checks passed:

- Actual Kat responses through all eight full prompt compilers: 13 findings and
  3 blocked originals; corrected hairstyle blocks produce 15 findings and 1 no-op.
- Combined selection and eight-view preview, persisted decisions, stale-master
  rejection and explicit master acceptance on the isolated fixture copy.
- Mixed valid/invalid generic findings for Body, Head, Assembly and Dressing.
- Actual container/Fitting Room render functions in Chromium: review notes,
  rejected before/after, historical fallback, escaped text and valid sibling selection.
- Fitting Room private/canonical source binding, Minor Character canonical tags,
  costume view/mode partitioning, canonical/short equivalence and malformed-token
  rejection; bounded bullet, inline-scope and control insertion guards.

Existing related owners needed no separate implementation: Fitting Room inherits
review policy and preserves its write_path; Minor Character uses the shared parser
and explicit field acceptance; retained local review jobs use the shared grammar;
costume post-render retains its authoritative prose-only scoping contract.
No retirement, automatic repair calls or parallel persistence was introduced.

The first full-compiler replay failed because the disposable process omitted
ZET_CONFIG_PATH. Setting the existing fixture config selector resolved it without
changing configuration guards. The first E2E run passed 20/20; a final run checks
the settled source after small edits made during that first run. Python/JavaScript
syntax checks and git diff --check passed.

Limits: no live model/render, Test deployment or live/template migration. The
Fitting Room check proves private source binding, not a full promotion transaction.
The browser check executes the real review renderers with prepared records; it
does not exercise a live model request. Saved historic rejections are not rewritten.

Final validation: npm.cmd run test:e2e passed 20/20 against settled source; Python/JavaScript syntax and git diff --check passed. Final diff review found only issue-related service, UI and documentation changes.
