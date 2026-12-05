# Lyrics editor improvements

Make lyric timing easier to adjust with aligned waveform markers, reliable centering and mouse panning, separate sidebar marker captions, compact playback controls, and visible save progress.

## In scope

- Keep all marker labels at the top of the zoomed display, as L4 appears in the supplied screenshot.
- Draw marker indicator lines through the full height of the zoomed display.
- Clicking a lyric centers that lyric's saved marker, even when already visible. Preserve the existing behavior where clicking a lyric pauses and seeks playback to the previous marker.
- Allow dragging the zoomed waveform from any area outside marker labels to move the visible time window.
- Move each sidebar marker caption, such as L4 or End, outside the clickable lyric text box. Show it as a small, bold caption immediately after the marked checkmark area and to the left of the lyric text box.
- Change the visible playback seek label from Playback position (seconds) to Position, reduce its input width, and place the four playback buttons on the same row after the input.
- Show an immediate visible Saving lyrics... message while a valid save is in progress so the user knows the click registered.

## Planning status

Accepted by Joe. Implementation and focused validation are complete; see Final results.

## Current behavior

- `zet/web/static/animation_lyrics_waveform.js:render` deliberately staggers labels using `i % 3 * 27`. `zet/web/static/narrative.css` draws each marker line with a fixed 85px pseudo-element below the label. These choices explain the uneven labels and short or overflowing lines in the screenshot.
- `animation_lyrics_waveform.js:update(focus)` only centers a selected saved marker when it is outside the window. A visible off-center marker therefore stays off-center. `animation_lyrics.js` separately owns the sidebar's pause and previous-marker seek, so centering can change without changing that seek.
- Empty detail-surface pointer gestures currently pause and seek playback, including while dragging. Label drags adjust saved times, constrained by neighboring marks, and commit through the dialog's undo history.
- Playback updates repaint the current time indicator without moving the zoom window. There is no continuous playback-follow behavior to untangle.
- `animation_lyrics.js` currently prefixes the marker caption directly to the lyric selection button text. The heading has only a marked-state span and that button. `narrative.css` gives dialog number inputs a shared 8rem width.
- `animation_lyrics_waveform.js` currently renders the full Playback position (seconds) label and creates the four transport buttons in a separate block group below it.
- `animation_lyrics.js` awaits `apply(value)` in the Save lyrics handler without a pending message or duplicate-submit guard. Success closes the dialog; failure reports an error and leaves it open. `narrative.js` supplies the callback that awaits the existing animation save and restores the previous spec on failure.

## Agreed behavior and proposed implementation details

- A horizontal waveform drag moves the waveform with the mouse: dragging right reveals earlier time, and dragging left reveals later time. It changes the visible window only and preserves saved timestamps. Preserve playback position and whether audio is playing during a pan.
- A simple click outside marker labels still pauses and seeks playback. Distinguish a click from a drag with a small movement threshold and seek only on release when no pan occurred. The threshold is an implementation detail to validate with mouse gestures.
- Clamp the window at the start and end of the audio. Exact marker centering near those boundaries is limited by keeping the window within the audio.
- Marker labels remain the handles for adjusting saved times. Marker indicator lines do not intercept background panning.
- Sidebar headings read left to right as marked-state area, small bold marker caption, and clickable lyric text box. Use the existing shared caption values so sidebar captions still match waveform labels across verses. Preserve the lyric button's selection behavior and accessible identification.
- The compact playback row reads Position, narrow numeric input, Previous, Pause, Play, Next. Keep numeric values in seconds with three-decimal editing and retain the buttons' tooltips, accessible names and disabled states. Keep volume separate. At normal desktop and 700px dialog widths, the row fits on one line; permit wrapping only when available space cannot fit usable controls.
- After existing local save validation passes, show Saving lyrics... beside the Save lyrics button before awaiting persistence. Keep the message visible for the whole pending operation and disable Save to prevent duplicate requests. On success, close the dialog as today. On failure, clear the pending state, show the error, retain the draft and enable Save for another attempt. No automatic retry or artificial success delay is proposed.

The user explicitly chose centering on the clicked lyric's marker and retaining click-to-seek alongside drag-to-pan. The panning direction, playback preservation, boundary handling and gesture safeguards below are implementation proposals included for whole-plan review.

| Action | Zoom window | Playback | Saved times |
| --- | --- | --- | --- |
| Click a lyric in the sidebar | Center its saved marker, even if already visible | Pause and seek to the preceding lyric marker, as today | Unchanged |
| Click an empty waveform area | Keep the window | Pause and seek to the clicked time on release | Unchanged |
| Drag an empty waveform area | Move the waveform with the mouse, clamped to audio bounds | Preserve play/pause state; playing audio continues normally | Unchanged |
| Drag a marker label | Keep the window stable during the gesture | Pause, as today | Adjust that mark within its neighbors; retain undo |

For example, if a clicked lyric is saved at 20 seconds and its preceding lyric is at 16 seconds, a 10-second zoom window becomes 15 to 25 seconds while playback seeks to 16 seconds. Close to the audio start or end, the bounds take priority over exact centering. If the clicked lyric has no saved time, preserve the window and existing restart behavior because there is no saved marker to center.

## Technical approach and impact

- Keep this change in the existing browser presentation owners: [animation_lyrics_waveform.js](../../zet/web/static/animation_lyrics_waveform.js), [animation_lyrics.js](../../zet/web/static/animation_lyrics.js), and [narrative.css](../../zet/web/static/narrative.css). No backend, endpoint, storage format, queue, audio decoder or new dependency changes are needed.
- Put marker lines in a layer sized to the full detail surface, with their horizontal positions tied to actual timestamps. Keep label buttons aligned at the top and retain selected/end styling. Lines are decorative and allow pointer events through; labels remain interactive and keyboard accessible. Do not use label height to determine line height.
- Give sidebar selection an explicit centering intent instead of making every focus/render call recenter. Existing marking, undo and visibility behavior should retain their purposes. Marker selection during a drag must not move the window under the pointer. Honor an explicit selection made before waveform decoding finishes once dimensions and duration are available.
- Model background gestures separately from marker adjustment. Capture the initial pointer position, window start and span. Decide panning from movement relative to that original state; do not seek or pause on background pointer-down. After a pan, suppress click-to-seek even if the pointer returns close to its origin.
- Use pointer capture so movement can continue outside the waveform. Cancel/Escape/lost capture must finish cleanly without seeking or committing a marker change; canceled pans restore the initial window. Keep the current marker ordering and undo ownership in the dialog. Release capture and avoid stale drag state when the dialog closes.
- Retain the current stationary window during ordinary playback. Previous/Next, overview navigation, zoom controls, numeric seek, keyboard shortcuts and fallback native audio keep their existing roles.
- Separate the sidebar caption into a sibling span between the state indicator and lyric selection button. Style the caption through a focused rule; keep lyric text wrapping in the button and preserve accessible names. Align the saved-seconds field with the lyric text area after adding the caption column.
- Wrap Position and its transport group in one compact flex row. Scope the reduced input width to the waveform seek field so Saved seconds fields and other number inputs do not change. Preserve keyboard shortcut exclusions for waveform inputs and controls.
- Keep save progress state in `animation_lyrics.js`, with a dedicated visible live status beside Save so ordinary playback and editing messages cannot overwrite the pending acknowledgment. Set progress and the duplicate-submit guard synchronously before awaiting the existing `apply` callback; clear pending state on failure. Do not change the persistence callback or backend save contract.
- Update the Animation lyrics section in [Narrative](../../Docs/COMPONENTS/NARRATIVE.md#animation-lyrics-2026-12-02) and the waveform ownership summary in [the code map](../../Docs/CODE_MAP.md#animation-lyrics). Record observed validation in [Testing](../../Docs/Testing.md). The UI style guide remains applicable; no new architecture or data-policy ADR is expected.

## Implementation steps

These are Luna sized work packets for sequential implementation by one agent. Each packet has one bounded responsibility; the packets do not authorize delegation.

### WP1 - Align labels and draw full-height lines

- Dependencies: none.
- Files/interfaces: waveform `render` in `animation_lyrics_waveform.js`; marker/detail rules in `narrative.css`.
- Work: remove the stagger, anchor labels at the top, and render independent full-height marker lines. Preserve selected/end distinctions and usable label hit areas.
- Acceptance: visible label tops align; lines extend from the top to the bottom of the detail display without overflowing below it, before and after zoom/resize. Label drags move the corresponding lines.
- Validation: disposable browser geometry checks and desktop/narrow screenshot inspection; `node --check zet/web/static/animation_lyrics_waveform.js`; `git diff --check`.
- Status: complete.

### WP2 - Center sidebar selections independently of playback

- Dependencies: WP1 for final marker geometry.
- Files/interfaces: sidebar selection/render in `animation_lyrics.js`; waveform update/focus contract and initial decoding completion in `animation_lyrics_waveform.js`.
- Work: request unconditional centering for sidebar clicks on saved lyrics; keep the previous-marker restart calculation. Preserve the view during marker grabs and handle selection before audio peaks are ready.
- Acceptance: a visible off-center marker and an offscreen marker both center on click when bounds allow. The audio seeks to the same preceding marker as before; unsaved lyrics retain restart behavior. Grabbing a marker does not recenter it or change its time without movement.
- Validation: disposable browser checks for the 20-second/16-second example, audio boundaries, unsaved selection, selection before decode, and marker grabs; syntax-check both changed JavaScript files.
- Status: complete.

### WP3 - Separate click seeking from waveform panning

- Dependencies: WP1 and WP2 so line hit areas and selection cannot interfere with gestures.
- Files/interfaces: detail pointer handlers, gesture state, disposal in `animation_lyrics_waveform.js`; grab/grabbing feedback in `narrative.css`.
- Work: recognize click versus pan, derive window movement from the original pointer/window values, retain label adjustment, and handle capture/cancel/Escape/close cleanup.
- Acceptance: click seeks once; drag pans in either direction without changing timestamps or playback state. The view clamps at audio bounds. Panning over indicator lines works. Cancellation does not seek or commit a mark. Neighbor clamping and undo still work for label drags.
- Validation: disposable mouse journeys with generated audio at paused and playing states, both boundaries, a pan returning to its origin, capture outside the surface, and cancellation; `node --check zet/web/static/animation_lyrics_waveform.js`; `git diff --check`.
- Status: complete.

### WP4 - Separate sidebar captions and compact the playback row

- Dependencies: WP2 and WP3 for the final selection and transport structure.
- Files/interfaces: sidebar heading creation in `animation_lyrics.js`; Position/transport markup in `animation_lyrics_waveform.js`; scoped sidebar and playback-row rules in `narrative.css`.
- Work: separate L-number/End captions from the lyric buttons, place them after the checkmark column, and use small bold styling. Rename Position, narrow only its input, and align its label/input and four playback buttons in one row.
- Acceptance: marker captions appear outside the lyric text boxes in the requested order, with matching waveform captions across verses. Lyric selection, disabled eligibility and saved-seconds fields still work. Position and all playback buttons share one row at 1400px and 700px viewport widths without clipping; input editing and keyboard behavior remain usable.
- Validation: disposable DOM/layout assertions and desktop/narrow screenshot inspection, including wrapped lyric text and End captions; exercise numeric seeking and playback buttons; syntax-check both changed JavaScript files; `git diff --check`.
- Status: complete.

### WP5 - Acknowledge pending lyric saves

- Dependencies: none for behavior; integrate after WP4 for the final dialog layout.
- Files/interfaces: Save lyrics handler and adjacent status markup in `animation_lyrics.js`; focused status styling in `narrative.css` if existing styles are insufficient. Inspect the existing `narrative.js` callback without changing its persistence contract.
- Work: show Saving lyrics... immediately for valid saves, retain it until the promise settles, and prevent duplicate saves. Preserve close-on-success and draft/error recovery on failure.
- Acceptance: a deliberately delayed save leaves a visible pending acknowledgment beside Save, including after an ordinary render. Repeated clicks produce one save. Success closes normally. Rejection leaves the draft open, displays the error, removes the pending state and permits a retry. Local validation errors do not leave a false saving state.
- Validation: disposable browser checks using a controlled pending/rejected/resolved apply callback, a repeated-click check and a local-validation failure; inspect a pending-state screenshot; `node --check zet/web/static/animation_lyrics.js`; `git diff --check`.
- Status: complete.

### WP6 - Verify the combined task and synchronize documentation

- Dependencies: WP1 through WP5.
- Files/interfaces: disposable checks under ignored `test-results/lyric-timer-waveform/`; affected sections of `Docs/COMPONENTS/NARRATIVE.md`, `Docs/CODE_MAP.md`, `Docs/Testing.md`; this plan.
- Work: exercise click lyric, pan, click to seek, adjust a label, undo, numeric Position seeking, transport buttons and save/cancel using synthetic audio, including pending save feedback and error recovery. Adapt disposable caption assertions to read the separate caption rather than a prefix inside the lyric button. Inspect screenshots at 1400px and 700px. Update affected knowledge with the actual behavior and observed results; review the final diff.
- Acceptance: all requested behaviors pass without browser errors or unintended timestamp changes. Existing playback controls and draft behavior remain usable. Report any failed or unverified checks. Mark packets complete and move this plan to `plans/completed/` only after implementation meets the goal.
- Validation: disposable browser checks plus `npm run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`; syntax-check changed JavaScript; `git diff --check`; final source/documentation diff inspection.
- Status: complete.

## Validation approach

- The approved `tests/e2e/workflow-narrative-animation.spec.mjs` scenario is the closest maintained regression, but it does not assert these waveform interactions.
- Use disposable isolated Playwright checks with generated audio for alignment, full-height lines, centering, background gestures, unchanged timestamps and marker drag regression. Existing disposable scripts under `test-results/lyric-timer-waveform/` can be adapted, including assumptions about window position that centering changes.
- Check sidebar caption placement and matching, a smaller seek field, and the shared Position/transport row through DOM geometry and screenshots. Retain functional checks for seeking, playback and sidebar selection after the markup changes.
- Use controlled async save callbacks to verify immediate pending feedback, persistence through ordinary rendering, duplicate-submit prevention, failure recovery and success closure. The callback check establishes dialog feedback behavior; the focused approved scenario remains the existing persistence regression.
- Inspect desktop and narrow screenshots. Run the focused approved animation scenario and `git diff --check` during implementation. No new maintained tests, dependencies, normal library access, or live inference is needed.

## Constraints and validation limits

- Preserve existing changes and keep validation isolated from the normal library, queues and live model services. No permanent tests or new scenarios are authorized.
- All labels will share the top edge. Closely spaced labels can overlap; keep the selected label prominent and verify marker access through sidebar selection and zoom. A separate collision-layout feature is outside this change.
- Browser checks cover mouse behavior and simulated audio. Physical speaker output and device-specific touch behavior are not established by those checks.

## Progress and decisions

- Research will use one agent, following the repository instructions.
- Current ownership is indexed under Animation lyrics in [the code map](../../Docs/CODE_MAP.md#animation-lyrics). The two JavaScript controllers, marker CSS, maintained regression and disposable browser checks were inspected.
- Joe chose centering on the clicked lyric's marker, with the preceding-marker playback restart preserved.
- Joe chose click-to-seek and drag-to-pan for empty waveform areas.
- Joe added separate small bold sidebar captions after the marked-state area, and a compact row with Position, its smaller input and the playback controls.
- Joe requested visible save progress because the existing save delay makes click acknowledgment unclear.
- Joe accepted the plan and authorized implementation. All six packets are complete.
- Validation initially caught incomplete pointer-handler edits and a narrow-row wrap; both were corrected and browser checks rerun successfully. Save failure checking exposed the ambiguous status selector, now scoped to the dialog error area.

## Final results

Implemented the three browser files and synchronized Narrative, code map and testing notes. The focused approved animation scenario passed (1 test, 10 seconds). Disposable generated-audio browser checks passed alignment/full-height geometry, sidebar caption matching, centering with previous-marker restart, pan/click/cancel with paused and playing audio, marker drag/undo, unchanged timestamps, compact desktop/narrow layout, and delayed save duplicate prevention, failure and retry. Screenshots at 1400px and 700px were inspected with production styles. Syntax and whitespace checks passed. No permanent tests, dependencies, normal library or live models were used. Physical touch/audio, selection before decoding, and exhaustive boundary/cancellation permutations were not separately exercised.
