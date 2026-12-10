# Candidate Board preparation and render layout

Status: complete
Related issue: [Zet #199](https://github.com/Joebok/Zet/issues/199)
Planning baseline: `origin/main` at `fb066a07`, inspected 2026-12-10.
Branch: `codex/issue-199-candidate-board-preparation`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-199/Zet`

## Goal

Reduce scrolling and redundant information on Candidate Boards while making the
inputs and actions used most often immediately accessible. Apply common layout
rules through the existing shared components. Give Narrative subscene, backdrop
and final assembly preparation deliberate layouts for their different tasks.

Joe approved implementation with “Go go go” on 2026-12-10. Joe accepted the final
Test deployment and authorized production deployment after merge.
## Current behavior and ownership

- [production_workspace.js](../../zet/web/static/production_workspace.js) owns
  the Preparation disclosure, scope-specific session state and results placement.
  [zet.css](../../zet/web/static/zet.css) switches expanded preparation into a
  sidebar and caps its scrolling height. Character containers, Minor Characters,
  Image Generation and Narrative all consume this shell. Narrative overrides the
  shell in [narrative.css](../../zet/web/static/narrative.css) to stack vertically.
- [candidate_board_component.js](../../zet/web/static/candidate_board_component.js)
  owns Render Controls, field markup, shortcuts, feedback and candidate review.
  It hides adapter fields and settings actions in `Prompt and render settings`
  and presents `promptDetails` in a second `Saved prompt details` disclosure.
  `candidate_board.js` is a re-export, not another implementation.
- [downtime_render.js](../../zet/web/static/downtime_render.js) owns the persistent
  enrollment toggle and its local feedback. The shared component mounts it after
  the controls rather than between Final 4 and Luna Review.
- [narrative.js](../../zet/web/static/narrative.js) owns `renderTarget`,
  `scenePreparationHtml`, `label`, `refreshVisualContext`, `save`, `sourcePanelHtml`,
  `assemblyHtml`, `renderLayers` and `openImageEditor`. Shared scene editing already
  works from target pages through `data-scene-field`, `sceneDirty` and `saveChain`.
  The page currently repeats shared/effective visual text above local overrides;
  Interview follows the other preparation cards. `label` emits separate label,
  role, control and help siblings, causing the visual association problem.
- [narrative_candidate_board.js](../../zet/web/static/narrative_candidate_board.js)
  supplies prompt authoring, saved prompt provenance, aspect ratio and assembly
  mode. Assembly mode currently follows the prompt inside collapsed settings.
- `NarrativeSceneService.effective_models` and target PATCH already support target
  `interview_model` and `prompt_model` overrides. The target interview UI shows
  only the effective model. Scene settings already use the shared model picker.
- `NarrativeSceneService._effective_ask_visuals` resolves local overrides, scene
  inputs and universe style. Transparent subscenes additionally suppress visible
  scenery. These domain rules must remain authoritative.
- Character adapters expose reference-view and costume settings rather than an
  editable synthesized prompt. Minor Characters supply prompt text and a text-job
  model. Image Generation supplies its prompt through `promptFields`, with its
  own optional negative-prompt and rewrite disclosures. Those distinctions matter.

Documentation owners: [Candidate Board](../../Docs/COMPONENTS/CANDIDATE_BOARD.md),
[integration contract](../../Docs/COMPONENTS/CANDIDATE_BOARD_INTEGRATION.md),
[Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md),
[Narrative](../../Docs/COMPONENTS/NARRATIVE.md), and, if its preparation description
changes, [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md).
The [UI guide](../../Docs/UI_STYLE_GUIDE.md) governs field grouping and spacing;
[Testing](../../Docs/Testing.md) owns validation scope.

## Confirmed decisions and desired behavior

Joe confirmed in chat on 2026-12-10: **shared scene inputs are editable beside the
local inputs**, rather than read-only with a scene-settings link.

### Shared workspace and Render Controls

1. All four board families stack full-width Preparation, Render Controls and the
   candidate grid vertically. Expanded preparation uses page scrolling at all
   viewport sizes. Retain the existing scope-specific disclosure defaults and
   remembered choices, visible activity summary and board/review state.
2. Show aspect ratio and the main prompt/settings directly, without the generic
   `Prompt and render settings` disclosure. Keep authoring models and Write/Update
   Prompt above the prompt. Character reference/costume settings and save actions
   remain available using their existing contracts.
3. Remove `Saved prompt details`. Put known saved author attribution beside the
   prompt caption, for example `Final Qwen prompt by codex:gpt-6-luna`, plus a
   concise manually edited marker when applicable. Keep the input's accessible
   name stable and put attribution in adjacent caption/help text. Do not infer
   saved authorship from the current model choice or a failed/running request.
   Preserve useful proposal/readiness guidance near authoring, separate from
   live progress. Do not invent an author for compiled or manually supplied text.
4. Keep optional Image Generation negative-prompt and Rewrite prompt disclosures;
   these have distinct purposes and are not the removed generic settings wrapper.
5. Give the action row 12px of clear space above it. Order its shared actions as
   Draft 1, Draft 4, Final 1, Final 4, Fill in downtime, Luna Review, followed by
   workflow-specific actions and the existing separate destructive group.
   Wrap in that order on narrow screens. Keep downtime saving/error feedback next
   to its toggle and retain its mounted instance across board updates.
6. Final assembly's Assembly mode is always visible above Update/Write Prompt.

### Narrative preparation hierarchy

```text
Preparation (full width)
  Interview: model picker, effective model, conversation, direction, actions
  Target preparation
    Backdrop only: compact Backdrop source card
    Assembly only: compact Sources and placement cards + Saved composite card
    Target direction                    | Shared scene direction
      moment/environment fields         | scene title, intent, canvas,
      participants where applicable     | universe-style controls
    Shared visual context (collapsed initially, full width when expanded)
      local target input                | editable shared scene input
      one aligned row for each of Setting, Camera, Perspective, Lighting, Style
    Remaining target-specific actions, including assembly Scene text
Render Controls
Candidate grid
```

- Interview is the first content inside outer Preparation. Unique backdrop and
  assembly inputs are first inside Target preparation. This satisfies both order
  requirements without hiding the interview behind source-management cards.
- At desktop width, target direction is on the left and shared scene direction
  on the right. At compact widths, stack local before shared, retaining explicit
  labels. No fixed-height nested preparation scroller.
- Shared visual context starts closed on initial target entry. When opened, align
  local overrides on the left with the corresponding editable shared values on
  the right. Render each scene field once; move its existing editor rather than
  adding a second editor in the old shared section. Mark the shared column
  `Applies to all targets in this scene`.
- Remove the separate repeated effective-value list, nested Local overrides
  disclosure, `(blank inherits)` labels and repeated inheritance paragraphs.
  Empty local controls alongside shared text communicate normal fallback. Keep
  a concise source indication only for exceptions: effective universe style and
  transparency suppressing Setting. Show the authoritative resolved style when
  it differs from the editable saved scene style; never imply an inactive scene
  style edit changes universe-owned text. Retain existing style-source controls.
- Wrap each label, role cue, input and help in one spaced field group. Put a small
  text badge next to its label for `Interview input` and whether proposals can
  change it. Retain field-purpose help and accessible descriptions. Use shared
  tokens, borders and spacing, not color alone. Keep Title's edited-here-only
  distinction. Scope target layout changes so scene/element editors keep working.
- Make Framing a multiline, vertically resizable input with at least three visible
  lines. Persist the same string through the existing field contract.
- Add the target Interview model picker beside the interview heading/actions,
  with effective model and `Use inherited model`. Reuse `ZetModelPicker` and
  existing target save/model-resolution paths. Future turns use the saved choice;
  rerun/retry retains existing frozen-input semantics and proposals still need Apply.

### Backdrop and assembly cards

- Backdrop source uses a bounded source/saved-crop thumbnail on the left and its
  mode, operation, direction, source-change and crop-edit controls on the right.
  Retain applicable unmodified/reference behavior and existing crop dialog. With
  no attached source, keep source attachment accessible without an empty image well.
- Each assembly source is a compact card: thumbnail left, source title, candidate
  choice, `Use current selection`, role and removal controls right. Retain
  skipped-source and pinned-image information and existing Add source/element actions.
- Place the saved composite in its own compact card below the source cards, with
  a thumbnail matching their 240 by 180 image well and `Edit composite` plus
  `Refresh raw composite` to its right. Keep its availability/progress/error
  feedback in that card. Do not change the meaning of refreshing, repin sources
  automatically or add a new bulk refresh action.
- Source cards flow into two columns when the viewport has room. Put each image on
  the left and its controls on the right; make the thumbnail open at full size.
  Stack candidate selection above `Use current selection`, with Role and the red
  `Remove layer` action stacked in a separate column beside those controls.
- Keep precise placement, depth, opacity, visibility and masking in the existing
  full-viewport editor. `openImageEditor` moves and restores the actual controls;
  update its CSS/DOM assumptions for the new card wrappers so Save, Cancel,
  active-layer selection and focus return remain correct. Narrow cards stack.

## Architecture, impact and constraints

Use the existing production shell for outer layout and Candidate Board component
for common controls. Workflow adapters supply content and provenance. Narrative
owns its preparation, scene saves and image editor. Do not create alternate boards,
parallel editors, new service layers or new persistence.

Use the existing `promptFields` ordering to place assembly mode before prompt
authoring actions. Add a small optional field-caption property for attribution,
handled once by shared field markup and documented in the integration contract.
Narrative already stores the saved prompt model. Minor Character must retain the
effective model alongside an LLM-written prompt and mark a changed prompt as edited;
Image Generation rewrite receipts must retain their model. Never infer authorship
from the currently selected model or an unrelated text job. When an LLM-authored
prompt is manually changed, replace its author caption with ` - manual edits`.

Preserve universe isolation, selection and lock protection, ordered bindings,
frozen production records, prompt freshness/readiness, attempt fencing and existing
bulk-action confirmation. Layout cannot make a stale prompt renderable. Source
differences remain nonblocking FYIs on completed images. Preserve dirty drafts,
focus, disclosure choices and scroll position during active progress refreshes.
Keep existing compact active-only polling and downtime enrollment semantics.

No dependency, permanent scenario, normal-library write, live model/render call,
downtime dispatch, Test deployment or source-data migration is part of this plan.
Use one implementation agent. Packets below are execution units, not delegation.

## Implementation packets

### WP1 - Full-width shared production shell

- Dependencies: plan approval.
- Files: `zet/web/static/zet.css`, `production_workspace.js` only if markup needs
  adjustment, `narrative.css` for superseded shell overrides.
- Work: make stacking and unrestricted preparation page scrolling the shared
  default; remove redundant Narrative shell exceptions once shared rules cover them.
- Acceptance: expanded Character, Minor Character, Image Generation and Narrative
  preparation occupies full width above Render Controls; collapsed views and
  per-scope state still work without reconstructing the board.
- Validation: disposable isolated browser layout inspection at 1920x1080,
  1133x610 and 600x900; `git diff --check`.
- Status: implemented; validation recorded below.

### WP2 - Shared Render Controls and adapter presentation

- Dependencies: WP1.
- Files: `candidate_board_component.js`, `candidate_board.css`,
  `narrative_candidate_board.js`, `minor_characters.js`; `downtime_render.js` only
  for a focused mount/placement interface adjustment. Inspect Character and Image
  Generation adapters; change them only where the shared contract requires it.
- Work: remove generic settings/details disclosures, add inline attribution,
  retain useful authoring guidance, place assembly mode before prompt actions,
  and put the existing downtime control in the spaced action row. Use a stable
  toolbar mount so component patching does not recreate its state or listeners.
- Acceptance: visible prompt/settings and action order on all four families;
  truthful saved attribution; existing optional rewrite/negative-prompt controls,
  feedback and settings save actions remain functional.
- Validation: `node --check` on changed JS; existing focused Character, Narrative,
  Image Generation and reconstruction scenarios, after WP6 selector repairs;
  disposable downtime toggle/update and caption inspection.
- Status: implemented; validation recorded below.

### WP3 - Narrative field layout, shared editing and interview

- Dependencies: WP1; coordinate captions/authoring with WP2's contract.
- Files: `narrative.js`, `narrative.css`.
- Work: restructure preparation with Interview first; paired local/shared cards
  and collapsed visual rows; single field groups and badges; multiline Framing;
  target interview picker with inherited reset. Reuse scene/target dirty tracking,
  saves and effective-model projection. Update selectors in `sourceVisibility`,
  `refreshVisualContext`, model refresh and draft collection for the new structure.
- Acceptance: editable scene values persist and affect other scene targets;
  local overrides remain target-scoped; clearing one uses shared resolution;
  universe style/transparency stay clear; changing interview model saves before
  dispatch and resetting restores inheritance. No duplicated field IDs/editors.
- Validation: focused existing S1/S3 plus disposable prepared-response checks for
  shared/local save/reload, universe-style and transparent-Setting cases, target
  picker/inheritance, proposal Apply, active refresh and unsaved field retention;
  `node --check zet/web/static/narrative.js`; `git diff --check`.
- Status: implemented; validation recorded below.

### WP4 - Compact backdrop source management

- Dependencies: WP3.
- Files: `narrative.js` (`sourcePanelHtml`, visibility and editor selectors),
  `narrative.css`.
- Work: put the Backdrop source card first within target preparation; align
  thumbnail and controls; preserve source attachment, link modes, crop and adaptation.
- Acceptance: source operations are accessible without scrolling past environment
  inputs; unmodified mode hides only the same inapplicable controls; crop editor
  opens, cancels, saves and restores its controls correctly in the new layout.
- Validation: existing `workflow-narrative-finishing.spec.mjs`; disposable browser
  inspection of no-source, attached-source, unmodified and reference layouts,
  saved-crop preview, Save/Cancel and compact stacking; JS syntax/diff checks.
- Status: implemented; validation recorded below.

### WP5 - Compact assembly sources and saved composite

- Dependencies: WP3 and WP2 assembly-mode placement.
- Files: `narrative.js` (`assemblyHtml`, `renderLayers`, `openImageEditor`,
  `refreshSavedComposite`), `narrative.css`.
- Work: source cards and composite action card; update editor hiding/moving rules
  for wrappers; preserve source operations, existing placement tools and Scene text.
- Acceptance: `Use current selection` is adjacent to each thumbnail; composite
  preview/Edit/Refresh form one card; sources lead Target preparation; adding,
  repinning, removing and skipping layers work; editor Save/Cancel/focus and active
  layer tools remain correct; assembly mode is visible above Update Prompt.
- Validation: existing S3 and Narrative finishing; disposable multi-layer browser
  check including pinned/skipped sources, selection refresh, composite refresh,
  edit Save/Cancel and compact layout. Inspect screenshots; JS syntax/diff checks.
- Status: implemented; validation recorded below.

### WP6 - Regression repairs, visual acceptance and documentation

- Dependencies: selector repairs accompany WP2 as needed; final checks follow WP1-WP5.
- Files: `tests/e2e/fast.spec.mjs` and `live.spec.mjs` only to repair obsolete
  disclosure clicks while preserving their approved purpose; affected component
  documentation named above; this plan. Update code map only if an ownership or
  significant entry point actually changes.
- Work: remove clicks that open the retired generic settings disclosure, retaining
  the prompt/edit/render assertions. Record screenshots and disposable checks under
  ignored `test-results/issue-199/`. Update shared layout/field contract and Narrative
  hierarchy docs, record observed results, and archive this plan after implementation.
- Acceptance: original issue requirements all verified, no unrelated product change,
  all approved fast scenarios pass, final diff reviewed. No new maintained tests.
- Validation: `npm.cmd run test:e2e`; `git diff --check`; changed-JS syntax checks;
  visual acceptance matrix below. Do not execute the optional live scenario.
- Status: implemented; validation recorded below.

### WP7 - Assembly card and prompt attribution follow-up

- Dependencies: WP1-WP6.
- Files: `narrative.js`, `narrative.css`, `candidate_board_component.js`,
  `candidate_board.css`, `narrative_candidate_board.js`, `minor_characters.js`,
  `minor_character_service.py`, `image_generation.js`, and
  `image_generation_prompt_rewrite_service.py`.
- Work: move source/composite cards into the requested order and responsive layout;
  add full-size image buttons, match thumbnail wells, arrange selection and role
  controls, style Remove Layer, and distinguish the composite card with a green
  background. Show model attribution beside prompt labels and switch authored
  prompts to the manual edits caption after edits. Align the shared shortcut column
  with the bottom of Render Controls on desktop, retaining full-width compact flow.
- Acceptance: assembly displays image-left/control-right cards in up to two
  columns when space permits, followed by the matching composite preview card;
  image buttons open full size; controls stack as requested; prompt author captions
  reflect saved prompt provenance in each prompt-editing board.
- Validation: approved E2E baseline, changed-file syntax checks and
  `git diff --check`; inspect desktop and compact Narrative layouts.
- Status: implemented; validation recorded below.

### WP7 validation (2026-12-10)

- `npm.cmd run test:e2e`: 20/20 approved scenarios passed in 2.2 minutes.
- `node --check` passed for changed Narrative, shared Candidate Board, Minor
  Character and Image Generation JavaScript modules. Python 3 AST parsing and
  `git diff --check` passed.
- Inspected generated desktop (1920px) and compact (600px) assembly card previews.
  Cards use two columns at desktop width, stack at compact width, and keep 240 by
  180 thumbnails with the requested controls. The previews use representative
  markup; Joe accepted the Test result after reviewing the deployed UI.
- Joe requested a stronger green background on the composite card and bottom
  alignment for the shared render shortcut column. The CSS updates were inspected
  in generated 1600px desktop and 600px compact previews; shortcuts align with
  the Render Controls card bottom on desktop, and compact controls remain full width.

## Validation and acceptance matrix

The existing approved suite provides surrounding workflow regression, not complete
layout proof. S1 covers shared Narrative authoring/save/reload. S2 and
`workflow-character-board-safety.spec.mjs` cover Character render/review/protection.
S3 covers interview proposals, prompt editing, render/retry, selection/locking and
assembly persistence. Narrative finishing covers crop/assembly/lettering workflow.
Image Generation/reconstruction scenarios cover their distinct prompt/reference
flows. Minor Character's maintained scenario covers workspace lifecycle, not its
full prompt/render UI. Use disposable prepared-response/browser checks for gaps.

Inspect desktop, 1133x610 landscape and 600px compact screenshots for:

| Surface | Required evidence |
| --- | --- |
| All four board families | Preparation spans full width; controls/grid follow below; page scrolling; visible settings; padded action row and correct downtime order |
| Narrative subscene | Interview first; picker; local/shared columns and editable shared fields; collapsed visual context; grouped labels/badges; multiline Framing |
| Visual inheritance | Blank/nonblank local values, saved shared edits, universe style, transparent Setting and reload agree with server context; no repeated effective list |
| Backdrop | Source card first; thumbnail/control alignment; no-source and link modes; crop Save/Cancel and saved preview |
| Assembly | Several compact sources; current-selection updates; saved composite/Edit/Refresh card; mode before Update Prompt; editor move/restore/Save/Cancel |
| State preservation | Active refresh keeps edits/focus and disclosure state; navigation scopes the picker; downtime feedback survives board updates |

Do not claim physical-device acceptance from viewport emulation. These checks use
isolated fixture data and prepared answers, not live provider quality. Required
deployment or additional product decisions must be separately authorized.

## Risks, alternatives and progress

- Moving fields can break DOM-dependent selectors and image-editor node restoration.
  Update the identified callers with the layout rather than adding duplicate controls.
- Editable shared fields affect every target in the scene. Joe chose this behavior;
  label the scope and retain the existing save path and feedback.
- Universe style can replace saved scene style, so the editable stored value alone
  is insufficient to explain effective input. Retain a concise resolved-source cue.
- Full-width preparation can be tall. Closed outer preparation, initially closed
  visual context, compact source cards and visible render controls address this;
  do not restore a clipped sidebar or discard useful inputs to reduce height.
- 2026-12-10: read the issue and current code/docs/tests; applied `in-progress`;
  fetched main and established the attached issue worktree before repository writes.
  No retained worker claim for #199 was found; the separate #156 claim was untouched.
- 2026-12-10: Joe resolved the shared-input editing decision and approved
  implementation. The initial candidate passed the approved 20-scenario suite and
  was deployed to Test as `8bfda5eb`; this later feedback changes the branch again.
- 2026-12-10: Joe requested Target preparation before Shared scene direction, a wider
  Scene title, removal of Interview input role captions, a wide left prompt with
  stacked render actions at the right, and a bottom row for Luna/delete actions.
  Rename every existing downtime enrollment button, including Character overview,
  to Downtime Fill and use the shared Upscale purple tokens. Joe confirmed there
  was no additional downtime button beyond Candidate Boards and Character overview.
- The assembly-card and prompt-attribution revision `b3c9eccb` was deployed to Test;
  its updater-required E2E baseline passed 20/20 scenarios in 2.3 minutes.
- Joe requested the darker green composite-card background and bottom alignment
  for the Draft/Final shortcut column. Desktop and compact previews were inspected.
- The final candidate `209900ccb120d58e4fb4932c078131e94b64fda0` was deployed from this
  worktree after fetching `origin/main`; this branch was seven commits ahead and
  contained all fetched main changes. The Test updater passed all 20 approved E2E
  scenarios in 2.4 minutes, `git diff --check` passed, and health passed at
  `127.0.0.1:8082` with boot ID `540d95a4b5dd4962b5c05b7e8523066d`. Joe accepted
  the Test result after reviewing the deployed UI.
## Final results

Shared Render Controls place prompt/settings on the left, the four Draft/Final
shortcuts and Downtime Fill on the right, and Luna Review/delete actions below
review criteria. Downtime Fill uses the Upscale purple style across Candidate Boards
and Character overview. Narrative preparation order, Scene title width and field
captions match the request. Assembly source cards use responsive two-column layout,
full-size clickable thumbnails and right-side controls; the saved composite card is
green-tinted. Prompt captions show saved model attribution and switch to the manual
edits label after direct edits. The approved E2E baseline passed 20/20 on the final
Test candidate; visual previews were inspected at desktop and compact widths, and
Test health passed. Joe accepted the Test result. No live model/render check was run.
