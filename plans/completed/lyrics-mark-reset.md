# Lyrics mark reset and time display

Status: complete (2026-12-04).

## Goal and verified cause

Old following marks prevent recording a later replacement in
`zet/web/static/animation_lyrics.js`. Apply text retains unchanged marks and there
is no reset action. Saved fields use seconds while native audio uses minutes and
seconds. Preserve strict ordering, line IDs, lyrics, soundtrack and existing save
contracts. Do not alter production data or automatically erase conflicting marks.

## Luna sized work packets

### WP1 - Reversible correction controls and comparable clocks

- Files: `zet/web/static/animation_lyrics.js`.
- Dependencies: none.
- Add visible Clear marks from Next and Reset all marks actions. Clear local
  timestamps only, pause/seek to restart, keep text and IDs, support Undo, and
  explain that Save lyrics persists the change.
- Show saved timestamps and event-driven player position in minutes/seconds with
  milliseconds, retaining editable seconds. Conflicts identify neighboring times
  and point to the reset controls. Keep valid individual replacements unchanged.
- Acceptance: the reported 91-second mark can be recorded after clearing old
  following marks; resetting and Undo preserve lyrics and allow full retiming.
- Validation: JS syntax, disposable generated-audio Chromium journey.
- Status: complete.

### WP2 - Integration and operator documentation

- Files: `Docs/COMPONENTS/NARRATIVE.md`, this plan.
- Dependencies: WP1.
- Document reset, Undo, saved versus playback times; verify save/reopen and Cancel
  isolation. Ownership, schema, architectural and invariant documents stay valid.
- Validation: `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`,
  disposable browser journey, final diff review and `git diff --check`.
- Status: complete.

## Constraints and validation gaps

The maintained animation scenario covers animation persistence/export, not lyric
correction controls. Use ignored disposable checks without adding permanent
scenarios or dependencies. No live model, renderer, library edits or deployment.
The previous completed lyrics UI plan required preserving later marks on ordinary
replacement; explicit reversible reset actions extend that workflow.

## Results

- Added visible reversible reset actions, actionable conflict limits, comparable
  saved/player clocks, and operator instructions. No schema or ownership change.
- `node test-results/lyrics-timing-ui/reset-check.mjs` passed the reported
  91-second conflict, clearing from Next, preserving earlier times, Undo, reset
  all, Cancel isolation, save callback/reopen, stable IDs/text/soundtrack and
  complete retiming. Inspected `conflict-times.png` to verify visible reset actions
  and saved/player time comparison. This generated-audio harness uses local
  callbacks, not production storage.
- `node test-results/lyrics-timing-ui/check.mjs` passed the earlier keyboard,
  restart, individual replacement, verse-end, scroll, save/reopen and cleanup
  journey unchanged.
- `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs` passed one
  maintained scenario (8.6 seconds). Used verified Python 3.14.6 at
  `C:/Python314/python.exe` through `ZET_TEST_PYTHON`.
- Disposable Python validation accepted the browser-produced complete track and
  cleared draft, and rejected the cleared draft as complete output.
- JavaScript module syntax and `git diff --check` passed. Final diff reviewed.
- No production data, deployment, dependencies or permanent tests changed.
  Physical audio timing and real-song subjective pacing remain unverified.
