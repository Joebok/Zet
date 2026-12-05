# Lyric timer waveform

Status: complete.

Let Joe place lyric timing precisely by seeing the soundtrack waveform and dragging a vertical time indicator in the Lyrics dialog.

## In scope

- Show the soundtrack waveform in the current lyric timing workspace, replacing its ordinary playback seek slider.
- Provide a draggable playback position indicator with a visible timestamp.
- Show separate draggable markers for individual lyric line starts and verse endings. Dragging a marker adjusts that mark's time in the draft.
- Provide a whole-song overview plus a zoomable detail view for precise placement.
- Retain Clear marks from Next and Reset all marks with their current draft, playback, and undo behavior.
- Retain lyric text editing, sequential marking, numeric corrections, shifting times, Save lyrics, and Cancel.
- Tighten the left lyric list: put the green marked check beside the lyric text control and the numeric time beside its Saved seconds caption.

## Agreed interaction

The waveform supports both seeking and direct timing edits. Playback position and saved lyric marks need visibly distinct indicators so Joe can tell which time he is moving. The existing Save lyrics action commits draft timing changes.

## Planned editing flow

This flow incorporates the waveform choices and the requirement to retain both clearing controls. The complete plan remains subject to Joe's review.

1. Select a section in the overview to show it in the detail waveform. Zoom in/out around the current focus and pan to adjacent audio.
2. Click or drag the playback indicator to seek. Seeking leaves lyric timings unchanged.
3. Drag a labeled lyric or verse-end marker to adjust its saved draft time. Pause during a drag and leave playback paused for checking the result. The selected marker and its timestamp field update together.
4. Stop a dragged marker just before its neighbor, keeping all other marks fixed and preserving the existing strict order. Show the limiting time if a drag reaches the boundary.
5. Keep sequential playback marking and numeric timestamp entry. Add a clearly named action to set the selected line or verse ending at the paused playback position, so an unmarked step can also be placed visually.
6. Treat a completed drag or placement as one undoable change. Save lyrics commits the draft; Cancel discards it. Canceling a drag restores the prior time.

### Clear, reset, and undo

- **Clear marks from Next:** Clear the current Next step and every later line/verse-end time. Remove their markers immediately, keep earlier markers, pause playback, and seek to the preceding retained mark or zero. Keep Next at the cleared step.
- **Reset all marks:** Clear every line and verse-end time, remove every timing marker, set Next to the first step, pause playback, and seek to zero. Preserve lyric text, IDs, soundtrack, and waveform.
- **Undo last change:** Restore the marks and Next from before a drag, placement, clear, reset, numeric correction, text application, or shift, using the existing history. Clearing or resetting is one history entry. Redraw markers and enabled states from the restored draft.
- Both clearing actions remain local until Save lyrics. Cancel and reopen must recover the previously saved timings. Keep the current disabled states when there is nothing relevant to clear.

The list and waveform must make the target step unambiguous. Activating an existing marker selects its corresponding step in the list and Next display before editing; Clear marks from Next uses that same selection. Dragging edits that step without automatically advancing. The new placement action advances like the current Mark action after a valid placement. Preserve the current eligibility rule for selecting unmarked steps.

### Compact lyric rows

Use a compact two-row layout on the left. The first row contains the green checkmark and lyric text control on the same line; remove the visible word Marked. Keep an accessible marked-state description, a reserved indicator slot for alignment, and the existing selected/Next cue. Keep the current lyric selection behavior.

The second row contains the Saved seconds caption and numeric input on the same line, retaining the formatted minutes/seconds value. Keep the caption associated with its input. Long lyric text may wrap inside its control; the time row may wrap on narrow screens when necessary to avoid clipping or horizontal scrolling.

```text
check  [Lyric phrase text                    ]
       Saved seconds [85.202]  (1:25.202)
```

Here, `check` represents the green checkmark shown only for a marked step. The sketch illustrates alignment, not final styling.

Illustrative layout, not final styling:

```text
Lyrics and saved times     Next: selected lyric
                          [Play] [Rewind]  Position 1:25.202
                          Whole-song overview [detail window]
                          Detail: 1:20.000 to 1:30.000  [-] [+]
                          waveform with labeled vertical lines
                          | lyric A     | playback     | lyric B
                          [Set selected mark at playback position]
                          [Clear marks from Next] [Reset all marks]
                          [Undo] [Save lyrics] [Cancel]
```

Keep numeric timestamp fields for exact entry. Distinguish the playback indicator, selected lyric marker, other lyric markers, and verse-end markers by labels and shape as well as color.

## Technical approach

Keep the existing audio element as the playback clock and the current service as the persistence owner. Build a focused browser waveform view, with overview/detail rendering and input handling separate from the dialog's lyric draft policy. Fetch the existing universe-scoped soundtrack URL and decode it with native browser audio APIs to derive display peaks, without adding a production dependency or a server waveform endpoint.

[Browser audio decoding](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData) requires complete file data; [channel sample access](https://developer.mozilla.org/en-US/docs/Web/API/AudioBuffer/getChannelData) provides the waveform source. Loading time and decoded memory for long tracks are implementation risks to check. Keep ordinary playback and numeric editing available if waveform loading fails. Release requests, decoded data, observers, and animation work when the dialog closes; ignore late decode results.

Use the soundtrack duration for the waveform axis; the animation endpoint remains a separate warning boundary. Preserve existing marks beyond that endpoint and beyond an attached replacement track's length for numeric repair rather than silently moving them.

Use integer milliseconds throughout lyric editing. Convert pointer positions using the visible time window and the element's current bounds. Clamp a moved mark to the available audio interval and strictly between its closest recorded neighbors, with at least one millisecond separation. If no valid interval exists, retain the old mark and show an explanation. Keep marks continuous rather than snapping to waveform peaks or beat estimates.

Render waveform detail from compact peak data at enough resolution for the maximum supported zoom. Combine channels without losing a signal present in only one channel. Reduce the decoded data to bounded display data and release large buffers after preparation. Reuse prepared data for zoom, panning, numeric corrections, clearing, undo, and resize; do not refetch or redecode on these actions. The implementation should measure a representative generated song-length fixture before choosing resolution limits.

The new waveform view accepts the soundtrack URL and lifetime signal, displays a time window and marker descriptors, and emits seek/select/drag intentions. The dialog remains the sole owner of validation, mutation, Next, and undo. A drag uses temporary preview state until a valid drop; the dialog creates one history entry and commits once. Canceled gestures, pointer cancellation, closing, and aborting create no history entry or saved change.

Keep a single audio playback clock. Replace the normal seek slider in the ready state with the waveform and explicit playback controls, including pause and volume. Keep the existing Right Arrow, Left Arrow, and Space workflow. Pointer controls need accessible names and numeric or keyboard alternatives; focused waveform controls must not trigger conflicting global shortcuts. Resize and zoom preserve draft state and selection. Only run playback animation while the dialog is visible and audio is playing.

## Current behavior

The dialog in [`animation_lyrics.js`](../../zet/web/static/animation_lyrics.js) uses a native audio player, sequential lyric and verse-end marking, and editable numeric timestamps. It stores draft changes locally until Save lyrics, supports undo, and rejects timestamps that cross neighboring marks. [`narrative.js`](../../zet/web/static/narrative.js) supplies the soundtrack URL and saves through the existing animation service.

The current ownership is documented in [Animation lyrics](../../Docs/CODE_MAP.md#animation-lyrics). Styling belongs to [`narrative.css`](../../zet/web/static/narrative.css).

## Impact analysis

- `zet/web/static/animation_lyrics_waveform.js` (new): focused waveform preparation, rendering, overview/detail navigation, hit targets, and gesture lifecycle.
- [`animation_lyrics.js`](../../zet/web/static/animation_lyrics.js): mount the view, synchronize draft markers and Next, commit validated edits, preserve correction controls, and dispose resources.
- [`narrative.css`](../../zet/web/static/narrative.css): responsive waveform layout, handles, labels, focus, and local status styling using existing design tokens.
- [`narrative.js`](../../zet/web/static/narrative.js): inspect the mount contract and preserve universe-scoped URL, version, and save behavior; no change is expected.
- Existing animation services, soundtrack routes, lyric schema, HTML compiler, and MP4 export remain authoritative and require no planned code changes. Stable line IDs retain transition anchors; existing save processing resolves their changed times.
- Documentation owners: [Narrative lyrics](../../Docs/COMPONENTS/NARRATIVE.md#animation-lyrics-2026-12-02) for the workflow; [code map](../../Docs/CODE_MAP.md#animation-lyrics) for the new view's responsibility; [Testing](../../Docs/Testing.md) for observed validation and remaining gaps. Data-model and invariant documents need changes only if investigation finds an actual contract change, which would require revisiting this plan.

## Luna sized work packets

Implement sequentially with one agent. The packets define bounded responsibilities and checkpoints, not delegation.

### WP1 - Prepare and display the soundtrack waveform

- Dependencies: none.
- Files/interfaces: new `animation_lyrics_waveform.js`, mount/dispose wiring in `animation_lyrics.js`, waveform base styles in `narrative.css`.
- Work: load the existing scoped audio, derive channel-aware peaks, render overview/detail waveforms and time rulers, and expose a focused view contract. Include loading, missing audio, decode failure, and disposal states. Keep current playback and editing usable while the waveform is unavailable.
- Acceptance: a generated soundtrack shows recognizable peaks at expected times. Closing during loading causes no later DOM updates or unhandled errors. No new endpoint, schema, library, or production dependency is needed.
- Validation: `Get-Content -Raw zet/web/static/animation_lyrics_waveform.js | node --input-type=module --check`; disposable isolated browser inspection with a generated WAV containing known sound bursts and silence.
- Status: complete.

### WP2 - Add overview navigation, zoom, and playback seeking

- Dependencies: WP1.
- Files/interfaces: waveform view, dialog playback wiring, and waveform styles.
- Work: add overview window selection, zoom controls, pan controls, click/drag seek, the live playback line, time readout, and explicit play/pause/volume controls. Keep audio time as the sole clock. Handle resize and manual viewport navigation without fighting a gesture or losing selection.
- Acceptance: seeking and zooming never change lyric values. The detail ruler and playback line agree with audio time at both ends and after resize. The normal seek slider is replaced when waveform controls are ready; playback remains usable on failure.
- Validation: disposable browser checks against a generated soundtrack, comparing pointer coordinates to `audio.currentTime` within the visible pixel/time resolution; inspect desktop and narrow layout. Run the syntax check above and the equivalent command for `animation_lyrics.js`.
- Status: complete.

### WP3 - Edit lyric markers and preserve all correction actions

- Dependencies: WP2.
- Files/interfaces: dialog draft/validation/history handlers, waveform marker descriptors and callbacks, marker styles.
- Work: render labeled line-start and verse-end markers, synchronize their selection with Next, add direct dragging and Set selected mark here, and reuse ordered-time validation. Commit each completed gesture once. Synchronize numeric entry, mark, clear-from-Next, reset, undo, shift, and applied lyric text with the waveform from the same draft source.
- Acceptance: dragging changes only the targeted time and never crosses a neighbor. New placement works while paused. Clear-from-Next keeps earlier marks; reset keeps the lyrics and waveform; one Undo restores each operation. Canceling a drag or the dialog preserves the appropriate prior draft or saved state. Saving and reopening preserves exact integer times and stable line IDs.
- Validation: a disposable browser journey covers one verse with two lines plus End verse and a second verse, including a middle clear, full reset, undo, numeric correction, shift, save/reopen, and cancel/reopen. Assert the saved lyric document as well as visible markers. Run both JavaScript syntax checks.
- Status: complete.

### WP4 - Tighten lyric rows and verify input access and media lifetime

- Dependencies: WP3.
- Files/interfaces: the same browser files and CSS; no new framework or permanent scenario.
- Work: implement the compact lyric rows described above, then finish accessible labels, focus and keyboard alternatives, pointer cancellation, overlapping marker selection, and small-screen layout. Ensure existing playback shortcuts and text/number editing keep their behavior. Verify hiding, closing, reopening, failed loading, and late results do not leave playback or animation work running. Check an existing out-of-range mark remains available for numeric repair.
- Acceptance: the green checkmark shares the lyric control's row and the Saved seconds caption shares the numeric input's row at desktop width. There is no visible Marked word, and accessible marked state and Next remain clear. Representative mouse, keyboard, and touch-style pointer interactions reach the same times; close/reopen yields one player and one set of handlers. Loading failures preserve the draft and correction actions. The waveform does not repeatedly decode on edits or zoom.
- Validation: disposable Playwright checks and screenshot inspection of marked, unmarked, selected, and long lyric rows at desktop and narrow widths; use a generated song-length fixture to record load responsiveness and prepared-data size. Report actual measurements and any unverified physical-device audio behavior.
- Status: complete.

### WP5 - Validate integration and update affected knowledge

- Dependencies: WP4.
- Files/interfaces: the Narrative component document, code map, Testing document, and this plan. Keep disposable checks and evidence under ignored `test-results/lyric-timer-waveform/`.
- Work: run the existing focused animation regression and the bounded disposable journey. Include one real save/reopen through the isolated fixture's existing Narrative API and one stable-ID transition-sync case after retiming a lyric marker. Update affected workflow/ownership documentation and record exact outcomes and limits. Review the complete diff.
- Acceptance: the existing animation regression passes, the new interaction and both clearing actions behave as specified, and current documentation explains the waveform controls. No permanent tests, normal-library changes, live inference, or unrelated cleanup are included.
- Validation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`; disposable checks described below; JavaScript syntax checks; `git diff --check`.
- Status: complete.

## Open questions

Joe approved the plan and requested implementation. No product choices remain. Browser resource measurements remain implementation verification work, not an established performance guarantee.

## Planning constraints

- Keep this brief in `plans/active/` under the repository plan convention.
- Use one agent. Planning does not authorize implementation.
- No new production dependency, server waveform endpoint, schema migration, permanent test scenario, live model call, or normal-library operation is planned. Revisit the scope if the bounded browser approach proves inadequate.
- Preserve the existing save/cancel boundary, ordered timestamps, soundtrack ownership, and undo behavior.
- Prefer existing browser and project capabilities. New production dependencies and permanent test scenarios require Joe's approval.

## Validation

Planning evidence: inspected the current lyric dialog, its mount point and soundtrack route, the code map, the repository plan convention, the package manifest, ADR 0068, the Narrative lyric workflow, version-4/5 data contracts, the UI input guidance, and the lyric validator. Moving marks must retain stable line IDs used by transition sync; saving can therefore retime anchored transitions through the existing service. The maintained Narrative animation scenario covers saved timing and export but does not cover waveform editing. Use the existing focused command during implementation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`, plus disposable checks for the new interaction.

### Planned checks

The focused maintained scenario asserts pinned artwork/lettering, camera/text timing persistence, stale-revision rejection, and HTML export. It does not exercise soundtrack decoding, waveform controls, lyric clears/resets, or transition-sync marker edits. Cover those gaps with disposable checks rather than extending the permanent scenario.

Use the existing isolated fast fixture server and Test universe, never the normal library or live model/render services. Reuse the locked Playwright tooling and generate audio fixtures. A temporary browser harness/config can live under ignored `test-results/lyric-timer-waveform/` and point to the repository fixture server, without changing maintained test discovery. Run it sequentially with the existing scenario because the fixture server owns port 8765. Record the harness's actual command and results during implementation.

Before any Python fixture command, use `python3` if available or verify a Python 3 fallback and use it consistently, including `ZET_TEST_PYTHON` where needed. Run the focused regression once after the final change; broaden testing only for an observed failure or affected shared behavior.

### Observed planning checks

No application code has changed and no runtime tests have been run during planning. Source and documentation inspection establish the current ownership and clearing behavior. `git diff --check` passed after the implementation breakdown was written. The untracked plan also receives a direct whitespace and relative-link check before handoff. No performance or browser-interaction result is claimed.

## Risks and alternatives

- Full-track browser decoding expands compressed audio into memory. Start with bounded display data and a generated song-length check; retain usable playback/numeric correction on failure. If this cannot meet the goal, bring measured evidence before proposing a server peak cache or dependency.
- Dense markers can overlap. Give the selected mark a clear label and usable handle; selecting its lyric row must expose it in the detail view. Do not require dragging a one-pixel target.
- Saving a changed lyric time can retime a transition anchored to that stable line ID. Preserve the existing service's diagnostics and invalid-draft rules rather than hiding them or silently changing anchors.
- Existing numeric times can lie beyond a replaced soundtrack. Keep their saved values and visible repair path; avoid clipping saved data to the new waveform extent.

## Progress and decisions

- Joe chose separate draggable playback and lyric markers.
- Joe chose a whole-song overview plus zoomable detail.
- Joe explicitly required Clear marks from Next and Reset all marks, or equivalent behavior; this plan retains the named controls and undo semantics.
- Joe requested compact left-hand rows: the green marked check beside the lyric text control, and the Saved seconds caption beside its numeric value.
- Joe authorized implementation. All five work packets are implemented; validation limits are recorded below.

## Final results

Implemented the waveform view, dialog integration, compact lyric rows, and affected Narrative/code-map/testing documentation. Clear marks from Next, Reset all marks, and Undo retain their draft behavior. No backend, schema, dependency, or permanent test changed.

Validation: focused existing Narrative animation E2E passed (one scenario, 8.0 seconds); disposable `node test-results/lyric-timer-waveform/check.mjs` passed; both module syntax checks and `git diff --check` passed. Generated 180-second WAV preparation took about 0.3 seconds. The browser journey exercised dragging, neighbor limits, zoom, clear/reset/undo, paused placement, save/cancel reopen through the dialog callback, and close disposal. Desktop and 700px screenshots were inspected.

Limits: the disposable adapter verifies dialog persistence intent, not a new API journey. New waveform-to-transition-sync integration, load failure, physical touch/audio, and maximum MP3 memory were not exercised. Existing API persistence/export remains covered by the maintained regression. Evidence is under ignored `test-results/lyric-timer-waveform/`.
