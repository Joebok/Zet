# Continuous animation lyrics
Status: complete - implemented and validated.
Related specification: [Shared planning brief](https://chatgpt.com/space/page_21ca74bbe1548191aec6a6204441fef9)

## Goal

Add lyrics that move right to left across the bottom of a Narrative animation, approximately paced to its soundtrack. Keep one continuous lyric track across scene cuts, dissolves, fades and camera movement. Joe chose one tap per lyric line and an End verse tap to clear the strip during instrumental breaks.

## Agreed behavior

- Paste lyrics with one line per sung phrase. Play the soundtrack and tap as each line begins.
- Use End verse when singing stops. The remaining words scroll away and the strip stays clear until the next verse approaches.
- Keep lyric timing independent of scene order and scene durations. Scene changes must not restart, hide or fade the lyrics.
- Approximate phrase timing is sufficient. Keep setup simple and allow small corrections after listening.

## Proposed design for review

### User workflow

1. Open the existing Animation workspace and attach a soundtrack.
2. Open Lyrics, paste the song in order, and choose Time lyrics. Blank lines can divide verses; repeated choruses appear in playback order.
3. A focused dialog plays the existing soundtrack using its scoped media URL. Show the next unmarked line and a large Mark line button. Space marks a line while the timing controls have focus; do not intercept typing in text fields or existing player shortcuts. Record the media element's currentTime, never a separate stopwatch.
4. Tap End verse after the final sung words. Finish the final verse the same way. Support Undo last mark, pause/seek, resume from a selected line, direct timestamp corrections and shifting all marked times by a small amount. Recording from an earlier line replaces only that line's mark until the user continues; later marks are retained and validated.
5. Save and Preview through the existing animation save/export path. Show incomplete or out-of-order marks beside the affected line. Drafts can save incomplete timing; enabling lyrics for preview/export requires complete, valid times. Disabling lyrics leaves the existing animation usable.

Only one soundtrack instance should play at a time. Stop/unload the preview before opening the timing dialog, and pause the dialog audio on close or page departure. The timing dialog is browser interaction; persistent rules stay in the animation service. Reuse existing dialog and form styles with a readable next-line label, elapsed time and keyboard focus.

### Continuous motion

Build one text strip per verse, with modest fixed spacing between pasted lines. Measure the text at the player's logical canvas size. Each saved line time places that line's first word at a reading position near the horizontal center. Between two marks, interpolate the strip's horizontal position from their measured text offsets. Position stays continuous; speed may change between phrases. This avoids timing every word or running recognition software.

The End verse mark places the end of the last phrase at the reading position. Then the remaining text exits, with a short tail capped around one second. Give a verse a short entrance, capped around one second before its first mark. Use non-overlapping entrance/exit windows between adjoining verses; shorten those tails when necessary. A long instrumental interval is empty after the exit and before the next entrance. A first mark at time zero can begin already at the reading position.

Draw lyrics after all scene artwork, existing scene text, camera transforms and transitions, resetting canvas transform and alpha as necessary. Use a clipped bottom band, white text with dark outline or shadow, and a subtle dark background for contrast. Size font and padding relative to the canvas, with safe side/bottom margins. Lyrics remain the same screen size during zoom and remain visible over black/white fades. Existing scene lettering is retained, so Joe may need to reposition existing captions if they occupy the same bottom area.

Use the existing player's global t for every draw. It follows audio.currentTime while audio is active and already coordinates pause, seek, speed, restart and loop. Do not accumulate a separate lyric clock or attach lyrics to individual shots. Calculate the visible verse and strip position directly from t so seeking, resizing, fullscreen and reopening are repeatable.

### Storage and compatibility

Propose specification version 4 with optional lyrics alongside the existing optional audio. Keep versions 2 and 3 readable with no write on read; upgrade only when lyrics are saved. Give ResolvedAnimation an optional trailing lyrics field with a default, preserving existing constructors.

The lyric data needs an enabled flag, the soundtrack asset ID used during timing, stable line IDs and text, each line's start_ms, and each verse's end_ms. Unmarked draft times can be null. Keep the schema small; precise field names are an implementation detail. Validate types, bounded text/collection sizes, finite nonnegative integer times, line ordering and verse boundaries on the server. A verse end must follow its last line start, and the next verse cannot start before that end. Do not require lyric completion when saving a disabled or draft track; enforce completion when exporting an enabled track.

Reuse the existing revision-checked PUT animation endpoint. Store lyrics with the animation specification, not in artwork, source snapshots, the entity catalog or a separate queue. No new endpoint is expected. Scene refresh, reorder, duration changes and soundtrack upload/remove must preserve lyric data and marks.

StoryAnimationAudioService.update currently forces version=3 on upload. Change it to retain version 4 when lyrics exist, while preserving legacy behavior for older specifications. Preserve lyric timing when audio is replaced or removed. Compare the current audio asset ID with the timing source and show a persistent Check lyric timing note after a replacement; allow correction or explicit adoption of the current track. This note does not block export. Timing capture requires attached playable audio; an existing timed lyric track can still render on the player's silent clock if audio is detached.

Keep the current visual endpoint authoritative: shorter visuals cut off later music/lyrics, and a shorter soundtrack leaves the existing silent tail. Preserve absolute lyric marks when scene timing changes. Display a useful timing note for lyric marks beyond the animation endpoint; do not silently stretch scenes or rewrite the marks.

### Scope boundaries and tradeoffs

The proposed first version uses supplied lyric text and manual phrase marks. It introduces no model calls, forced alignment, word highlighting, audio editing, subtitle import, MP4 export, new dependency or new permanent test scenario. These are proposed boundaries for whole-plan review. Font/layout customization can follow only if the simple default is insufficient.

Long lines and rapid singing can produce fast scrolling. Split the pasted text into shorter phrases and retap if necessary. No exact word synchronization or constant scroll velocity is promised. A disposable visual check must establish that the chosen default is readable before declaring the feature done.

## Current behavior and evidence

Inspected on 2026-12-02:

- [Compiler](../../zet/services/story_animation_html_compiler.py): one canvas, a global player time, scene composition in draw(), audio-driven frame(), and shared playback controls. Preview and standalone HTML use the same compiled player.
- [Animation service](../../zet/services/story_animation_service.py): validate_spec accepts only versions 2 and 3 with restricted top-level fields. resolve_animation resolves absolute shot times; save checks document revision under the repository lock; html resolves and embeds assets.
- [Audio service](../../zet/services/story_animation_audio_service.py): pinned audio, revision-fenced attachment/detachment, and an upload path that sets version 3.
- [Model](../../zet/models/story_animation.py): ResolvedAnimation has no global text track.
- [Dashboard](../../zet/web/static/narrative.js): Animation workspace, soundtrack controls, revision-checked save, preview and Download HTML. [Router](../../zet/web/narrative_router.py) delegates these paths to the services.
- [Existing E2E](../../tests/e2e/workflow-narrative-animation.spec.mjs): Narrative animation pins a lettered assembly and persists timed edits. It checks persistence, source pins, revision conflicts and exported text assets; it has no lyric or soundtrack timing assertions.
- [Test runner](../../Scripts/run-e2e.mjs) forwards the grep argument to Playwright. [Config](../../playwright.config.mjs) uses the isolated fast test server and refuses reuse of an existing server.

## Impact and documentation owners

Primary implementation: zet/models/story_animation.py, zet/services/story_animation_service.py, zet/services/story_animation_audio_service.py, zet/services/story_animation_html_compiler.py, zet/web/static/narrative.js and zet/web/static/narrative.css. Keep the router and ZetApp unchanged unless an inspected interface requires a small adjustment.

Update Docs/COMPONENTS/NARRATIVE.md for the workflow, Docs/DATA_MODEL.md for version 4, Docs/CODE_MAP.md for significant lyric entry points and Docs/Testing.md for observed validation. Record the versioned global lyric-track decision in the next available short ADR using Docs/DECISIONS/README.md. Docs/ARCHITECTURE.md and Docs/INVARIANTS.md describe existing boundaries that remain unchanged; do not rewrite them routinely.

## Invariants and constraints

Preserve universe-scoped story ownership, revision checks, atomic saves, locked image bytes and existing snapshot/lettering behavior. Plain lyric text must remain data: use textContent in the editor, canvas text rendering in playback and safe JSON embedding in HTML. No raw lyric HTML execution.

Use only the isolated fast fixtures and disposable scripts. Do not open the normal library, queues, indexes or live model/render services for validation. Permanent coverage expansion needs Joe's explicit approval. Use a verified Python 3 interpreter for any Python checks and reuse it; verify a fallback before using it. Preserve unrelated changes by other work.

## Implementation steps - Luna sized work packets

### WP1 - Persist and resolve a global lyric track

- Dependencies: whole-plan approval and an explicit request to implement.
- Files/interfaces: zet/models/story_animation.py; validation, save, resolve_animation and html in zet/services/story_animation_service.py; version retention in zet/services/story_animation_audio_service.py.
- Work: add version-4 lyrics and draft/complete validation; preserve versions 2/3; project the optional global track to the compiler; retain lyrics during image/source/audio mutations. Bind timing to its source soundtrack for the replacement note.
- Acceptance: complete and partial timing save/reload; stale revisions fail; invalid enabled tracks cannot export; old animations compile unchanged; replacing audio never downgrades a version-4 spec or drops lyrics; scene edits do not retime lyrics.
- Validation: create and run a disposable Python contract probe under test-results/animation-lyrics/ using the verified Python 3 interpreter. It should use temporary storage and exercise validation, revision conflicts, compatibility and the real soundtrack mutation path. No maintained test changes.
- Status: complete.

### WP2 - Draw lyrics using the existing player time

- Dependencies: WP1.
- Files/interfaces: zet/services/story_animation_html_compiler.py and resolved lyric payload from WP1.
- Work: measure verse text, derive positional anchors and bounded entrance/exit windows, render after scene composition, and compute each frame directly from t. Keep all existing controls and self-contained export.
- Acceptance: no position reset across cuts, dissolves or black/white fades; no lyric zoom with the artwork; an instrumental gap clears; seeking/restarting/looping reproduces position; resizing preserves relative layout; disabled or absent lyrics leave prior behavior intact.
- Validation: create a disposable generated HTML fixture with a synthetic WAV and two scenes, then run node test-results/animation-lyrics/check-player.mjs with existing Playwright. Probe positions immediately before/after one scene boundary, during a verse gap, after seek/restart, and at a changed speed; inspect representative screenshots for readability. No network media.
- Status: complete.

### WP3 - Add paste, tap and correction controls

- Dependencies: WP1 and WP2.
- Files/interfaces: animation workspace in zet/web/static/narrative.js and scoped zet/web/static/narrative.css. Reuse existing GET soundtrack, PUT animation and GET HTML interfaces.
- Work: add lyric text entry with verse grouping, timing dialog, currentTime capture, End verse, undo, selected-line resume, timestamp corrections, global timing shift and enable toggle. Preserve draft input and existing scene controls through render/save. Show the current track comparison and endpoint notes. Stop the other audio instance before starting a timing session.
- Acceptance: one listening pass can mark a short multi-verse song; an accidental tap is reversible; corrections retain other marks; save/reopen retains input; incomplete timing receives specific guidance; preview and downloaded HTML agree; keyboard typing and existing player shortcuts remain usable.
- Validation: node --check zet/web/static/narrative.js and node test-results/animation-lyrics/check-editor.mjs, a disposable isolated browser probe with a generated WAV. Check capture against media time, End verse, undo/edit/save/reopen and soundtrack replacement. Inspect the dialog at the supported desktop layout.
- Status: complete.

### WP4 - Integrate, document and review

- Dependencies: WP1-WP3.
- Files/interfaces: the affected documentation named above, the next available ADR and this active plan. No new maintained test scenario.
- Work: run the existing animation regression, complete the disposable checks, inspect the final code diff, update only affected knowledge and record actual results. Once implemented and validated, complete this plan and move it to plans/completed/.
- Acceptance: the approved existing animation task still passes; disposable checks demonstrate global timing and verse gaps; documentation matches actual interfaces; no unrelated changes or live library writes.
- Validation: npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"; git diff --check. Inspect final diff and report all unverified real-song/device behavior. Broaden checks only if failures or touched shared behavior justify it.
- Status: complete.

## Validation status and remaining uncertainty

This is a plan, not an implemented feature. Read-only source/test inspection is complete. No application tests, model calls or live media checks were run during planning. The implementation commands above are planned checks; disposable scripts do not exist yet.

A real-song listening review will determine whether manual phrase marks and the default type size/scroll speed feel close enough. Synthetic checks can prove clock agreement and scene continuity but cannot prove that subjective result. No additional product question blocks review; all technical details above remain proposals until Joe accepts the whole plan.

## Progress and decisions

- Joe selected Tap once per lyric line.
- Joe selected Clear the strip between verses, using End verse.
- Found the soundtrack-upload version downgrade hazard; included its fix in WP1.
- Planning uses one agent. No implementation, dependency, permanent test or production-data change is authorized by this document.
- Whole-plan review is pending. The plan remains in plans/active/ through implementation.

## Final results (2026-12-02)

Implemented WP1-WP4. Validation and the dialog use focused modules
`story_animation_lyrics.py` and `animation_lyrics.js` to keep existing owners
small. All planned user controls are available. A persistent source comparison
appears in the dialog, and saving explicitly adopts the current soundtrack.

The existing animation E2E passed (final 1/1, 8.4s). Disposable Python checks
passed validation, old spec support, real revision-fenced saves and audio
upload/detach preservation. Disposable Chromium checks passed transition
continuity, verse gaps, repeatable seeking and phrase/end marking with a generated
WAV. The playback screenshot was inspected. Syntax and whitespace checks passed.
Initial disposable harness failures were corrected (secure origin for browser
UUIDs and explicit empty space between verse entrance/exit windows).

No permanent tests, dependencies, live AI or production library changes.
Real-song listening and physical-device playback remain unverified. The shared
brief remains the planning record; this file records the completed implementation.
