# Animation workspace endpoint images and scene insertion

Status: complete

## Goal

Show how each scene's zoom and crop begin and end at a glance. Let Joe insert a story scene directly after any existing scene, then adjust its timing in place.

## In scope

- Replace each card's zoom player with two static artwork-only images, labeled Start and End, with Start on the left. Omit scene lettering and global lyrics. Use the current camera settings and animation aspect ratio. Keep the existing source thumbnail and full animation preview available.
- Put Refresh, Replace, and Remove on one row and remove "scene" from those button labels.
- Add an Add Scene After button immediately after Move down. Open a picker limited to eligible locked sources from the current story, following existing scene addition eligibility.
- Insert the selected source immediately after the clicked scene. Preserve the remaining scene order.
- Use the existing new-scene defaults: 8000 ms duration, centered camera at zoom 1, and empty text tracks.
- Insert the existing default transition, Cut with 0 ms, between the clicked scene and the new scene. Preserve the former outgoing transition after the inserted scene, including its lyric marker. Preserve the closing transition when inserting after the final scene.
- In Transition sync mode, leave the new internal transition's lyric marker unset. Surface the existing missing-marker validation error and allow draft saving so Joe can repair it manually. Do not assign or shift lyric markers automatically.

## Open questions

None. Joe accepted the plan and authorized implementation.

## Current behavior and evidence

- `zet/web/static/narrative.js`, animation workspace: `card`, `collectShot`, `render`, and the source binding handler own card controls, draft collection, per-scene playback, and append behavior. The append handler creates an 8000 ms shot and a zero-duration Cut transition.
- `zet/web/static/narrative.css`: `.animation-shot`, `.animation-shot-actions`, and `.animation-scene-preview` own layout and preview sizing.
- `zet/services/story_animation_service.py:scene_preview` validates revision, shot membership, and pinned source binding and compiles a single-scene draft without saving.
- The existing preview requires a saved shot ID. Source binding pins an asset and increments the revision but does not save the browser's shot list. The endpoint preview must therefore support newly inserted, unsaved shots against their already pinned assets without forcing an animation save.
- `zet/services/story_animation_html_compiler.py:compile_html`, `camera`, and `paintShot` own production camera geometry and lettering composition. Endpoint images must match its center and target camera modes, including custom camera endpoints.
- `zet/services/story_animation_timing.py:materialize` already reports an unset internal transition marker as "Choose a marked lyric marker." Invalid sync drafts remain saveable; playback and export require repair.
- The maintained scenario `tests/e2e/workflow-narrative-animation.spec.mjs` covers pinned lettered sources, timed edits, stale saves, and HTML export. It does not assert the new layout or insertion behavior.

## Constraints and documentation owners

- Joe accepted the plan and authorized implementation.
- Preserve universe isolation, pinned sources, revision fencing, existing unsaved edits, and the saved camera/text tracks of other scenes.
- Reuse existing source binding and rendering owners. Avoid a second camera geometry implementation in the web layer.
- Do not add dependencies or permanent tests without approval. Use isolated fixtures and disposable checks for the new behavior; do not use the normal library or live inference.
- Affected knowledge owners are `Docs/COMPONENTS/NARRATIVE.md` (scene preview and transition sync), `Docs/CODE_MAP.md` (scene zoom preview ownership), and `Docs/Testing.md` (observed validation only).

## Proposed implementation packets

These are Luna sized work packets for one implementer. Joe chose artwork-only endpoint images. The proposed rendering approach reuses the production camera renderer to draw two stationary views, omitting lettering and playback controls. It must work while a sync draft has an unset marker, because endpoint crops do not need a resolved full timeline.

Insertion example: `A -> existing transition -> B` becomes `A -> Cut/0 ms, no marker -> New -> existing transition -> B`. The existing transition and its marker remain intact. Joe chooses the new marker and adjusts existing timing as needed.

### WP1 - Static camera endpoint rendering

- Dependencies: none.
- Files/interfaces: `zet/services/story_animation_html_compiler.py`, `zet/services/story_animation_service.py:scene_preview`, and the existing shot preview route in `zet/web/narrative_router.py`, only as needed.
- Work: provide two stationary artwork-only endpoint renders from current draft inputs, reusing production camera geometry. Extend the service preview boundary to handle an unsaved shot only against an asset already pinned to this animation; retain revision checks and matching source validation for existing saved shot IDs. Preserve full animation rendering.
- Acceptance: Start and End match the production camera framing at scene time 0 and duration, including target clamping, custom camera tracks, and animation aspect ratio. No preview saves the draft, depends on lyric-marker completion, or includes scene lettering.
- Validation: disposable isolated renderer checks against production artwork-only endpoint frames; reject stale revisions, foreign/unpinned assets, and saved shot/source mismatches. Check an unsaved inserted shot and an invalid sync draft.
- Status: complete.

### WP2 - Endpoint images and compact actions

- Dependencies: WP1.
- Files/interfaces: animation workspace in `zet/web/static/narrative.js` and related rules in `zet/web/static/narrative.css`.
- Work: replace per-card playback with the labeled static pair; refresh images when current zoom/target settings change; prevent stale renders from replacing newer edits. Align and shorten the three action buttons.
- Acceptance: both crops are visible together, Start precedes End, and Refresh/Replace/Remove share one row. Check desktop and narrow layouts. Keep the main Preview action working.
- Validation: JavaScript syntax check and disposable isolated browser inspection with screenshots.
- Status: complete.

### WP3 - Insert a story scene after the selected card

- Dependencies: WP2 for final action layout; existing source pinning remains the backend boundary.
- Files/interfaces: animation source addition and picker handlers in `zet/web/static/narrative.js`; adjust a domain owner only if code investigation establishes a missing contract.
- Work: reuse new-shot defaults and the story source picker pattern; insert the shot and new transition at the clicked position. Collect and preserve unsaved edits before pinning. Handle cancellation, failed binding, and duplicate confirmation without inserting an extra scene.
- Acceptance: middle and final insertion preserve neighboring shots and existing transitions; the new preceding transition is Cut/0 ms. Duration mode gets 8000 ms. Sync mode gets no new marker and displays the existing repair error immediately, using domain validation without automatically resolving anchors. Save/reopen preserves the intended draft. Cancel and failed binding leave shot order unchanged; selecting an already used eligible source remains allowed as in current append behavior.
- Validation: disposable isolated browser/API checks for duration and sync modes, cancellation, ordering, and save/reopen.
- Status: complete.

### WP4 - Regression validation and affected knowledge

- Dependencies: WP1-WP3.
- Files/interfaces: the documentation owners listed above and this plan.
- Work: run the focused approved animation scenario, review the final diff, and update only affected documentation. Record results and archive the plan after implementation is complete.
- Acceptance: existing pinned-source, camera/text, stale-save, and HTML export assertions pass; documentation describes the delivered behavior and known gaps.
- Validation: `npm run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`, `node --check zet/web/static/narrative.js`, and `git diff --check`. The focused command's argument forwarding is confirmed in `Scripts/run-e2e.mjs`.
- Status: complete.

## Observed validation

Planning research only. No implementation or application tests have run. `git diff --check` passed on the initial brief; repeat it after subsequent edits.


## Final results

Implemented the static artwork-only pair, compact actions, and story-scoped Add Scene After picker. Both append and insertion now use domain-owned defaults and timing diagnostics through the source-binding service. Binding pins the asset but returns the modified timeline as an unsaved draft, preserving existing Save behavior. The endpoint preview accepts unsaved shots only against already pinned assets and retains saved-shot source and revision guards.

Updated Narrative and code-map ownership descriptions and recorded validation in Docs/Testing.md. The approved regression passed (one test, 7.6 seconds); the disposable browser/API check passed (one test, 10.9 seconds), including sync draft persistence and preserved later anchors. Desktop and narrow screenshots were inspected. The disposable scenario was moved out of the maintained test directory into ignored test-results/animation-endpoints/. JavaScript syntax and git diff whitespace checks passed. No normal library, live model, dependency, or permanent test was used or added.

Validation limits: exact pixel comparison against production across target-camera configurations was not separately run; production camera functions are reused directly. No physical touch check was performed. No unresolved implementation blocker remains.
