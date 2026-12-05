# Lyrics timing UI

Status: complete (2026-12-04).

Make the desktop Lyrics dialog usable for marking every lyric line's start while listening. Keep the full lyrics visible beside stable playback controls so marking can continue entirely by keyboard.

## In scope

- Space records the current Next line's start time, pauses playback, and advances Next to the following timing step.
- After the last line of each verse, show `Next: <end verse>`. Right Arrow resumes playback; Space records the verse end after the last sung word, pauses, and advances to the next verse's first line. The final verse also needs its end mark.
- Right Arrow starts or resumes playback. Space does not also start playback.
- Left Arrow rewinds playback by three seconds and plays, whether previously playing or paused. Clamp the destination to zero. Keep the Next timing step and all marks unchanged.
- Show the full lyrics in a scrollable pane on the left. Keep the Next line approximately centered vertically as marking advances, with earlier and upcoming lyrics visible where space permits.
- Display each recorded timestamp and a clear completion cue, plus a distinct highlight on the Next line. Use text or an icon alongside color.
- Make `Next: ...` easy to spot at a glance in a prominent, fixed area beside playback controls. Use a large bold label and lyric text, strong text/background contrast, and a distinct border or background from existing theme tokens. Keep the entire next lyric readable by wrapping long lines. Give `Next: <end verse>` the same prominence.
- Allow mouse selection of a starting line only when its preceding line already has a mark. Selecting it seeks to the preceding line's mark and makes the selected line Next. The first line starts from zero without a prerequisite.
- Restarting preserves all existing timestamps. Recording a new mark replaces only the current line's timestamp; later marks remain until individually replaced.
- Keep marking, starting playback, and rewinding usable without a mouse. Selecting a starting line may use the mouse.
- Preserve existing lyric editing, correction, draft saving, and soundtrack handling unless a settled workflow decision requires a focused adjustment.

## Out of scope

- Mobile interaction design for this feature.
- Live model calls, production-library changes, dependencies, or new permanent test scenarios.

## Current behavior and evidence

- [animation_lyrics.js](../../zet/web/static/animation_lyrics.js) owns the dialog, local draft, Next cursor, marking, correction, and audio lifetime. Its `mark()` stores the playing audio time and advances the cursor, but does not pause playback.
- Its keyboard handler excludes focused audio, button, and input elements. Native audio keyboard behavior can therefore consume Space as playback control instead of invoking the marking action. This explains a plausible path to the reported symptom; the live UI has not been reproduced during planning.
- The current Mark from here action allows every row and seeks to that row's own timestamp. It does not enforce the preceding-line prerequisite.
- The current mark sequence includes an End verse entry after each verse. [story_animation_lyrics.py](../../zet/services/story_animation_lyrics.py) validates line starts and verse ends. [Narrative component](../../Docs/COMPONENTS/NARRATIVE.md#animation-lyrics-2026-12-02) owns the operator documentation; [code map](../../Docs/CODE_MAP.md#animation-lyrics) owns implementation navigation.
- [narrative.css](../../zet/web/static/narrative.css) owns the dialog layout. The animation mounting and save integration are in [narrative.js](../../zet/web/static/narrative.js).

## Open questions

None remain. Joe accepted the plan and requested implementation on 2026-12-04.

## Verse workflow

After marking a verse's last line start, Next shows `Next: <end verse>`. Right Arrow resumes playback; Space records the end after the last sung word, pauses, and advances Next to the first line of the next verse. The lyrics pane shows verse-end entries with their timestamps and completion state. After the final verse end, show that all marks are recorded. This retains the existing verse-end data needed for lyric playback and instrumental gaps.

## Interaction design

Use a desktop dialog with a bounded, independently scrollable lyrics pane on the left and stable playback, Next, and correction controls on the right. Keep paste/edit controls available without requiring the lyric list or playback controls to scroll off screen. Follow existing Zet tokens; the sketch below illustrates placement rather than exact dimensions or wording.

```text
Lyrics                                  Playback and marking
+---------------------------------+     +-------------------------------+
| [done] 00:12.300 Earlier line     |     | Audio controls / current time |
| [done] 00:16.100 Previous line    |     | Next: The coming lyric line   |
| > NEXT          Coming line      |     | Space: mark, pause, advance   |
|                 Following line   |     | Right: play                   |
|                 <end verse>      |     | Left: rewind 3 seconds, play  |
|                 Next verse line |     | Corrections / Save / Cancel   |
+---------------------------------+     +-------------------------------+
```

### Marking and keyboard ownership

- Keep the prominent Next area visible as lyrics scroll. Match it with an explicit NEXT label and highlight on the active lyric row; do not depend on color alone or confuse completion cues with the current target. Updating the target must not move the Next area out of view.
- Keep the current timing step explicit and separate from playback time. Seeking and rewinding never change it. Initial marking begins at the first line; selecting an eligible line explicitly changes the target.
- While audio is playing, Space captures the current audio time in integer milliseconds, pauses, records one mark, advances one step, and updates the timestamp, completion cue, Next label and centered scroll together.
- Space while paused leaves marks and Next unchanged and gives guidance to press Right Arrow or Left Arrow to play. Ignore repeated Space keydown events so a held key cannot mark several steps.
- Handle unmodified shortcuts within the dialog, including focus on native audio controls and marking buttons. Prevent native audio/button activation from also toggling playback or recording a second mark. Preserve normal typing, cursor movement and numeric editing inside editable fields.
- Center the active row on dialog entry, target selection and advancement; clamp naturally near the start/end of the list. Do not repeatedly recenter during idle playback or steal keyboard focus when scrolling.
- Display playback loading/failure beside the controls. A failed play request must leave timestamps and Next unchanged. On close or tab hiding, retain the existing audio cleanup/pause behavior.

### Restarting and corrections

- Clicking an eligible lyric row pauses playback, seeks to the preceding lyric line's recorded start, and makes the clicked line Next. The first lyric line is always eligible and seeks to zero. Right Arrow or Left Arrow then starts listening.
- Show an unavailable state and reason on a row whose preceding lyric line is unmarked. Do not change playback, Next or timestamps when it is selected.
- Preserve every timestamp when choosing a row. Replacing a mark changes only that timing step; do not automatically delete or shift subsequent marks or verse ends.
- Require a replacement to fit the existing ordering contract. On a conflicting timestamp, pause and explain the conflict, preserve the previous saved draft mark, and keep Next on the attempted timing step so it can be retried.
- Preserve correction controls and make Undo restore the prior local timing data and target consistently. Timestamp input editing must retain ordinary field keyboard behavior.

## Impact and boundaries

- Browser interaction and layout owners: `zet/web/static/animation_lyrics.js` and the lyrics rules in `zet/web/static/narrative.css`.
- Integration boundary: `editAnimationLyrics(...)` in `zet/web/static/narrative.js` and its existing `apply` callback. Retain the existing soundtrack URL, universe scope, revision-fenced save and dialog lifetime.
- Data boundary: retain version-4 lyrics, stable line IDs, integer millisecond line starts and verse ends, existing draft/complete validation, and export behavior. No schema migration, API endpoint or backend ownership change is planned.
- Documentation owners: the lyrics section of `Docs/COMPONENTS/NARRATIVE.md`, this plan, and `Docs/CODE_MAP.md` only if significant entry points or responsibilities move. ADR 0061 remains the owner of the existing global lyric track design; these UI controls do not require a new architecture decision.

## Implementation steps

These Luna sized packets are ordered for implementation after Joe accepts the whole plan and explicitly requests implementation. Each packet has one bounded responsibility; packets do not authorize delegation.

### WP1 - Timing controls and restart state

- Files: `zet/web/static/animation_lyrics.js`.
- Dependencies: plan acceptance and explicit implementation request.
- Work: define the Next cursor, mark/pause/advance action, Right Arrow playback, Left Arrow rewind, restart eligibility and seek, and scoped keyboard handling that preserves text/number editing.
- Acceptance: marking a short passage requires only the agreed keys; each action produces exactly one visible state transition and timestamp. `Next: <end verse>` appears after each verse's last line and uses the same mark/pause/advance sequence. Restarting and replacing one mark leave every other timestamp unchanged. Left Arrow rewinds and plays from both paused and playing states, clamping at zero without changing Next.
- Validation: `Get-Content -Raw zet/web/static/animation_lyrics.js | node --input-type=module --check`; disposable browser interaction check with generated audio, including focus on audio controls and buttons, held Space, paused Space, editable fields, playback rejection, and restart from a marked predecessor.
- Status: complete; disposable generated-audio keyboard and correction checks passed.

### WP2 - Lyrics pane and visible feedback

- Files: `zet/web/static/animation_lyrics.js`, `zet/web/static/narrative.css`.
- Dependencies: WP1's cursor and mark state.
- Work: create the left lyric list and stable control area; show recorded times, completion cues, a prominent fixed Next area and matching row highlight, unavailable restart feedback, and centered scrolling.
- Acceptance: mark a passage longer than the pane and keep earlier/upcoming lyrics and playback controls visible; start again from an eligible selected line. Recorded timestamps, completion cues and Next highlight remain distinct, including when replacing a previously marked line. `Next: ...` is immediately identifiable at a glance, stays visible during scrolling, wraps long lyrics without clipping, and gives verse-end targets equal prominence.
- Validation: reuse the disposable browser check for a passage longer than the pane; inspect desktop screenshots for Next prominence, long-line wrapping, verse-end display and first/last row scroll behavior; run `git diff --check`.
- Status: complete; centered scrolling and long Next wrapping passed; desktop and verse-end screenshots inspected.

### WP3 - Integration verification and documentation

- Files: affected lyrics section in `Docs/COMPONENTS/NARRATIVE.md`; this plan. Update `Docs/CODE_MAP.md` only if responsibilities or significant entry points change.
- Dependencies: WP1 and WP2.
- Work: verify draft save/reopen, corrections, End verse, export completion rules, and dialog cleanup; document the final keys and restart behavior.
- Acceptance: saved times survive reopening and existing animation integration remains intact.
- Validation: `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`; reuse disposable checks for keyboard marking, save/reopen, replacement conflicts and verse completion; run the JavaScript syntax command above and `git diff --check`. Permanent coverage expansion requires Joe's approval.
- Status: complete; focused existing animation scenario passed (1 test, 7.5 seconds), backend lyric/export checks passed, and operator documentation updated.

## Validation and acceptance

The existing animation scenario, `Narrative animation pins a lettered assembly and persists timed edits`, protects animation integration but does not cover these lyric controls. Use a disposable Chromium check with generated local audio and isolated fixtures for the new interactions; do not add a permanent test. The npm command above forwards its file filter through the repository runner and retains the approved isolated setup.

The disposable acceptance journey will paste at least two verses, mark line starts and both verse ends using only the agreed keys, exercise three-second rewind, select an eligible earlier line, replace one mark while retaining all others, reject an unavailable row and conflicting time, then save and reopen the draft. Inspect a longer lyric list to verify visible past/future context and stable controls. Verify missing verse-end marks still prevent complete enabled export under the existing service contract.

During implementation, write disposable checks only under an ignored test-results directory and record their exact invocation and results here. Run the focused existing scenario serially under the repository's verified Python 3 setup. Broaden to the full approved `npm.cmd run test:e2e` suite only if changes or failures expose a wider concern.

Observed planning checks: authoritative dialog, CSS, validation, mounting, documentation, package runner, Playwright config and existing animation test were inspected. `git diff --check` passed during planning. No runtime interaction or application test has been run.

## Constraints and validation status

- Retain the existing persistence and validation owners. Source inspection indicates this can stay within browser interaction and layout; investigate and report any unexpected backend dependency before materially expanding scope.
- Existing validation requires recorded times to increase across line starts and verse ends, including in drafts. Preserving later timestamps means replacements must respect neighboring recorded times or give actionable feedback without silently clearing or shifting those timestamps.
- Use existing UI tokens and focus conventions from [UI style guide](../../Docs/UI_STYLE_GUIDE.md).
- Preserve unrelated existing changes, including `Docs/DEVELOPMENT.md`, `plans/active/animation-replace-scene.md` and `plans/completed/lossless-png-investigation.md`.
- Planning initially inspected source and documentation only. Implementation and observed validation are recorded below; no production data was changed.

## Final results

- Updated `zet/web/static/animation_lyrics.js` with mark/pause/advance, Right Arrow playback, Left Arrow rewind/play, verse-end targets, restart prerequisites and preceding-line seek, preserved timestamps, local conflict feedback, consistent Undo, and keyboard focus handling.
- Updated the lyrics rules in `zet/web/static/narrative.css` with the desktop left lyric pane, completion/timestamp cues, centered active row, and prominent Next area. Screenshot inspection found the shared dialog maximum width still constrained the layout; the lyrics-specific maximum width now permits the planned desktop layout.
- Updated the operator instructions in `Docs/COMPONENTS/NARRATIVE.md`. Existing service, API, schema, code-map ownership, and ADR 0061 remain applicable.
- `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs` passed: one existing test, 7.5 seconds.
- `node test-results/lyrics-timing-ui/check.mjs` passed using a disposable localhost harness, generated WAV, and Chromium. Covered keyboard and native-audio focus, paused/held Space, all verse ends, rewind from playing/paused, zero clamp, restart eligibility/seek/preservation, conflict rejection, Undo, editable-field focus, save callback/reopen, centered long-list scrolling, first/final targets, long Next wrapping, play rejection and close cleanup. Inspected `desktop.png` and `verse-end.png` under that ignored directory. The first harness run could not seek because its WAV server lacked range support; adding byte-range responses fixed the harness, after which the interaction checks passed.
- A disposable Python 3 stdin check validated the browser-produced serialized track through `validate_lyrics`, accepted an incomplete draft, and confirmed `StoryAnimationService.html` rejects an enabled track missing its final verse end. No repository or production storage was used by that check.
- `Get-Content -Raw zet/web/static/animation_lyrics.js | node --input-type=module --check` and `git diff --check` passed. Final diff reviewed for scope and unintended edits.
- No permanent tests, dependencies, live model calls, production-library writes, commits, or deployment. Real-song subjective timing and physical keyboard/browser combinations beyond Chromium remain unverified; mobile was excluded by request.
