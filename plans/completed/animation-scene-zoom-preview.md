# Animation scene zoom preview

Status: complete
Brief: https://chatgpt.com/space/page_66861f6aa0f881918a61d564d7840e87

## Goal and settled requirements

Preview one scene's camera motion inside its animation card while adjusting zoom.

- Move Start zoom, End zoom, and the target button below Scene duration.
- Rename the card button from "Choose zoom target" to "Zoom target".
- Add a preview viewport with the same rendered width and height as that card's thumbnail. Playback controls sit outside that viewport.
- Play on click, once for the scene's duration, with replay afterward.
- Include artwork and scene text, including its opacity timing, without audio.

## Current behavior and evidence

- `zet/web/static/narrative.js:mountNarrative` owns animation cards, draft collection, target selection, save, and full-animation preview. `card()` places duration and zoom controls together. `collect()` updates every shot and preserves custom tracks unless the relevant controls change.
- The existing full preview calls `save()` and loads the HTML export in an iframe. Its height listener currently selects the first iframe in the panel, so adding card iframes requires explicit identification of the full preview.
- `zet/web/static/narrative.css` gives cards a thumbnail column up to 210 px, with a separate layout below 650 px. Thumbnail height follows the source artwork.
- `StoryAnimationService` owns saved specifications, pinned snapshots, revision checks, validation, and resolution. `story_animation_html_compiler.py` owns target clamping, camera interpolation, canvas framing, and attached text opacity. HTML and MP4 use that compiler.
- `tests/e2e/workflow-narrative-animation.spec.mjs` is the approved animation scenario. It covers source pinning, timed edits, stale revisions, and embedded export assets. It does not establish the new card preview's layout or playback.
- `Docs/COMPONENTS/NARRATIVE.md` contains a historical claim that no maintained animation scenario exists. Current source and `Docs/Testing.md` establish that one exists; correct that affected paragraph when documenting this feature.

## Proposed behavior for whole-plan review

- Keep the thumbnail and scene actions on the left. Put duration and zoom controls in the middle and the preview on the right. Preserve the text timing controls below. Stack regions at narrow widths as needed without horizontal overflow.
- Play uses the selected card's current duration, zoom, target, and text timing. Preview does not save or change the animation revision. Existing Save, target-picker Save, full Preview, and export behavior remain unchanged.
- Start from the first frame, offer Pause while playing, hold the last frame when complete, and offer Replay. Starting another card stops the previous preview. Edits invalidate the previous playback so the next Play uses current values.
- Show the scene's local timeline only. Omit boundary transitions, adjacent scenes, soundtrack, and the global song-lyrics overlay. Keep scene text attached to the artwork.
- Preserve the animation's output aspect ratio within the thumbnail-sized viewport, adding bars where needed rather than stretching or changing the exported crop.
- Preserve custom camera and text tracks when controls are untouched. Previewing must not convert a custom track into the simple start/end form.
- Validate the selected scene and report errors in its card. Unrelated unfinished fields should not block a usable scene preview. In transition-sync mode, use that card's current displayed duration; the preview does not resolve or repair the global timeline.
- Stop playback and cancel pending requests on rerender, scene removal/replacement, navigation, or tab hiding. A late response must not replace a newer preview or attach to a different card.

## Proposed technical approach

Reuse the production HTML compiler with a compact scene-player mode. Build a temporary one-shot timeline with zero-duration cut boundaries and no audio or global lyrics. Keep the production camera and text rendering functions shared rather than copying their calculations into the editor.

Add a focused non-persisting service operation and POST route beneath the existing story/animation/shot scope. The request carries the animation revision and the selected shot's draft instructions; the response is compact HTML. The service checks revision, stored shot membership, and the pinned source binding, normalizes and validates the temporary scene, and loads only that snapshot's artwork and text layers. Do not discover current library sources or read all animation images to preview one scene.

Keep request construction, iframe lifecycle, labels, and sizing in the browser. Reuse selected-shot collection within the existing whole-animation collector, preserving its save behavior and custom-track rules. Identify the main full-preview iframe explicitly before adding scene frames. Sandbox card frames with script execution only; guard messages by their source window and a request generation, and retain safe data serialization in the compiler.

No storage migration, new production dependency, model call, or saved creative-data modification is required by this design.

## Luna sized implementation packets

### WP1 - Compact scene compilation

- Dependencies: accepted plan and implementation authorization.
- Files/interfaces: `zet/services/story_animation_html_compiler.py`, using its existing `compile_html` entry point.
- Work: add an explicit compact mode that uses the existing drawing path, omits full-animation controls, starts only on command, supports pause/replay, and fits its viewport without changing normal HTML or MP4 rendering.
- Acceptance: an isolated one-shot fixture renders the same camera framing and text opacity at start, midpoint, and end as the normal compiler; no audio is created and no automatic playback occurs.
- Validation: disposable isolated compiler/browser check with pinned artwork and text fixtures, plus the existing focused animation regression after WP2.
- Status: complete.

### WP2 - Non-persisting scene preview service

- Dependencies: WP1.
- Files/interfaces: `zet/services/story_animation_service.py`, `zet/web/narrative_router.py`; a focused POST action under the existing shot route family.
- Work: accept one draft shot and revision; enforce scope, saved membership and pinned ownership; validate a temporary scene; compile only its pinned artwork and scene text in compact mode.
- Acceptance: current valid draft values produce silent scene HTML; stale revisions and foreign sources fail; preview leaves saved bytes and revision unchanged. Invalid unrelated shots and global lyric/timing drafts do not enter the scene-only validation path.
- Validation: disposable isolated service/HTTP checks for a valid preview, stale revision, foreign binding, unchanged persistence, and selected-scene isolation.
- Status: complete.

### WP3 - Card layout and playback lifecycle

- Dependencies: WP1 and WP2.
- Files/interfaces: `zet/web/static/narrative.js`, `zet/web/static/narrative.css`; the new focused preview route and compact-player controls.
- Work: split the controls beneath duration; shorten the target label; add the equal-sized viewer; collect only the selected shot for preview; handle play, pause, replay, invalidation, cancellation, and frame identity without changing whole-animation save/export.
- Acceptance: artwork and timed text move together using current edits. Only one card plays; editing and navigation stop stale playback. Thumbnail and viewer have equal outer dimensions on desktop and narrow screens, with animation framing preserved inside. Full preview still targets its own iframe and height messages.
- Validation: disposable Chromium journey against isolated fixture storage, screenshots at desktop and narrow widths, and the approved animation scenario.
- Status: complete.

### WP4 - Regression review and affected knowledge

- Dependencies: WP1 through WP3.
- Files/interfaces: `Docs/COMPONENTS/NARRATIVE.md`, `Docs/CODE_MAP.md`, `Docs/Testing.md`, and this plan. Update only the paragraphs and entry points affected by this feature.
- Work: document scene preview versus full preview, renderer ownership, and observed validation. Correct the affected historical coverage statement. Review the final diff and archive this plan only after implementation and validation finish.
- Acceptance: documented behavior matches the UI and service; validation results identify any remaining gaps.
- Validation: `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`; `git diff --check`; focused diff review. Broaden to the full approved suite only if shared-renderer changes expose a specific unresolved concern.
- Status: complete.

## Validation boundaries

Use the isolated approved test environment. Do not launch the normal library or use live AI/image services. Do not add or expand permanent tests without Joe's approval. Use disposable checks for new card playback, pixel/framing parity, request fencing, revision preservation, and responsive sizing; the maintained animation scenario remains the regression baseline.

Planning validation: authoritative code, current test source, documentation, and the E2E argument-forwarding script were inspected. No application tests or preview experiments were run during planning.

## Decisions and remaining review

- Joe selected Play on click and Artwork and scene text.
- The exact right-hand placement and the proposed draft-preview behavior are presented for whole-plan review.
- Joe accepted the whole plan and requested implementation. All four packets are complete.


## Final results

Implemented compact scene compilation, a revision-fenced non-persisting preview route, and per-card draft collection/playback with equal thumbnail dimensions. Preview includes scene lettering and fades, has no soundtrack, and preserves output framing. Existing whole-animation preview targets its own iframe.

Validation: the approved focused animation regression passed (9.3 seconds initially). Disposable isolated checks passed for center mode (12.8 seconds) and target mode (12.5 seconds), including transport ownership/revision rejection, unchanged saved document, renderer pixel parity at three times, current edits, pause/replay, and equal dimensions at desktop/narrow widths. The final combined target-mode disposable check plus approved regression passed, 2 tests in 15.7 seconds. Screenshots were inspected after fixing thumbnail action wrapping. JavaScript syntax, Python AST parsing, and git diff whitespace checks passed. No permanent tests or dependencies were added; no live services or normal library were used.

The first disposable UI attempt failed because its HTML fetch omitted the universe header; this was corrected before successful reruns. The disposable check source and screenshots are retained only under ignored test-results. No outstanding implementation blockers.
