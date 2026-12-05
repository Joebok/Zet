# Lyric editor controls and navigation

Status: complete
Approved brief: https://chatgpt.com/space/page_d87d8db2cc188191860e7e2453b9d070

## Goal and constraints

Show existing waveform tags inline in compact sidebar rows. Replace waveform Pause with Previous, Pause, Play, Next glyphs. Marker jumps preserve playback state, skip unset marks, include verse ends and disable unavailable directions. Sidebar selection returns the right pane to the top. Preserve saved timing and existing marking semantics. No new dependencies or permanent tests.

## Current behavior and impact

`animation_lyrics.js` owns sidebar draft and selection; `animation_lyrics_waveform.js` owns waveform transport. `.lyrics-controls` in `narrative.css` owns right-pane scrolling. Selection focused a lower marking button without preventing scroll. Only browser presentation changes; persistence and service contracts remain unchanged. Documentation owners: Docs/CODE_MAP.md animation lyrics and Docs/Testing.md.

## Luna sized packets

1. Inline tags: animation_lyrics.js supplies common labels to sidebar and waveform. No dependencies. Accept matching tags without extra rows. Validate with disposable browser assertions.
2. Transport: animation_lyrics_waveform.js and dialog play callback. Depends on marker contract. Accept nearest earlier/later saved markers, state preservation and accessible glyphs. Validate paused/playing and boundary cases in disposable browser checks.
3. Scroll and validation: animation_lyrics.js selection focus and scroll position. Depends on combined UI. Accept visible waveforms after selection at desktop and narrow widths. Run focused approved animation E2E, disposable browser checks, git diff --check and review final diff.

## Progress

All three packets complete. Shared labels remain inside the existing row button. Transport uses the dialog's existing playback error handling. Selection prevents focus scrolling and resets both right-pane and outer-dialog scroll positions. No maintained tests added.

## Validation results

- Focused approved E2E: `npm run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"` passed (1 scenario, 8.1 seconds).
- Existing disposable waveform check passed: drag/clamps, clear/reset/undo, placement, save/cancel reopen and disposal.
- Disposable `node test-results/lyric-timer-waveform/controls-check.mjs` passed matching inline tags across verses, previous/next while paused and playing, verse-end navigation, boundary disabling, unchanged marks, and visible overview after sidebar selection at 1400px and 700px widths. It also reran the existing waveform checks.
- `git diff --check` passed; final code diff reviewed. Physical device/audio output was not checked.
