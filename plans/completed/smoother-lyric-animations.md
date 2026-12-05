# Smoother lyric animations

Status: complete. Joe accepted the plan and authorized implementation; all three packets are complete.

## Goal

Make lyrics comfortable to follow through instrumental gaps and quick phrases. Use Devil's Daughter as the concrete timing example and preserve synchronization with the soundtrack.

## In scope

- Investigate the current scrolling strip and the saved Devil's Daughter lyric timing without changing creative data.
- Use adaptive motion, as chosen by Joe: treat entrances after gaps separately from movement during a phrase, and adapt movement to readable space and phrase duration.
- Hold fitting lines still and scroll overflowing lines within one row, as chosen by Joe. Keep the existing strip height and font sizing.
- Implement the accepted design in the three Luna sized work packets below after Joe explicitly requests implementation.

## Current evidence

- [HTML compiler](../../zet/services/story_animation_html_compiler.py), `drawLyrics`: verse entrances travel half the viewport width in at most 1,000 ms. A long opening instrumental does not provide a longer entrance. Every line start is aligned to the viewport center; positions interpolate between line starts and the verse end. Speed can change at these anchors.
- [Track validation](../../zet/services/story_animation_lyrics.py): saved timing contains line starts and a verse end, without individual line ends or word timing. A next line start does not establish when the preceding singing stopped.
- [Narrative component](../../Docs/COMPONENTS/NARRATIVE.md#animation-lyrics-2026-12-02) and [code map](../../Docs/CODE_MAP.md#animation-lyrics) own the affected behavior. [ADR 0061](../../Docs/DECISIONS/0061-animation-lyrics.md) records the current phrase-mark model.
- [Netflix timing guidance](https://partnerhelp.netflixstudios.com/hc/en-us/articles/360051554394-Timed-Text-Style-Guide-Subtitle-Timing-Guidelines) recommends avoiding brief flashing gaps and maintaining comfortable reading time. These are useful principles for this custom lyric animation, rather than a requirement to adopt broadcast subtitle rules.

## Devil's Daughter evidence

Read-only inspection on 2026-12-04 used Moonsea story `57fbe9169add50db9257fd99e6a22412`, animation `b097849e900f4960ac33ea396858290e`, revision 15. The saved track contains 22 verses and 86 lines. Library records and audio were not changed.

| Case | Saved interval | Implication |
| --- | --- | --- |
| Opening instrumental | First phrase starts at 10.073 s | No need to traverse the screen during the last second of the introduction. |
| First phrase | 10.073-15.037 s, 4.964 s until the next start | An entrance fade and stationary hold have ample time. |
| Verse return | Previous verse ends at 73.838 s; next begins at 77.570 s | Preserve a genuine empty interval during the 3.732 s gap. |
| Quick phrase | 242.005-243.996 s, 1.991 s until the next start | Avoid spending much of the interval entering or exiting. |
| Short verse break | 252.040-252.396 s, 0.356 s | Repeated fade-to-empty transitions would risk a flash. |

Chromium canvas measurements at 1200 x 675 with the current `600 4.5%-of-height system-ui` font found that every line fits inside the existing 95% width strip. The longest measured line was 583.23 px; 1140 px were available. This finding is specific to that aspect ratio and font environment. An adaptive rule that scrolls only overflowing lines would hold this entire song still.

The reported entrance is therefore a rendering-policy problem, with no evidence that Devil's Daughter needs to be retimed to resolve it.

## Agreed direction

**Use adaptive motion.** Treat entrances after gaps separately from movement during a phrase, and adapt display behavior to available space and duration.

**Hold fitting lines still.** Joe chose stationary fitting lines after comparing them with gentle drift. Center the whole fitting line in the lyric area, without requiring its first word to pass through a read mark. At the inspected 16:9 size, every saved Devil's Daughter line qualifies.

**Scroll overflowing text within one row.** Joe chose this over wrapping. Keep the current lyric area height and font sizing, and reveal excess text with the least horizontal travel needed. There is no full-screen entrance or exit journey.

## Accepted transition defaults

Joe accepted these defaults with the whole plan. Fine tuning can follow visual review of the representative passages.

- After a long gap, fade a line into its readable position over 300 ms, completing the fade at its saved start. For the opening, the first line appears from 9.773 s and is fully visible at 10.073 s, without traversing the viewport.
- Between adjacent lines in a verse, replace the text at the next saved start without fading to an empty strip. Keep each line readable for its available interval. A fade for every short phrase is unnecessary.
- For a verse gap shorter than 1 second, hold the outgoing line until the incoming line replaces it. In the 252.040-252.396 s example, this bridges 356 ms rather than flashing an empty area.
- For a verse gap of at least 1 second, fade out over up to 250 ms after the saved verse end and fade the next line in over up to 300 ms before its start. Clamp windows to the available gap, prevent overlap, and leave the middle empty. After the final verse, fade out even when no next verse exists, respecting the animation endpoint.
- Fade the strip background with the lyrics so a vacant dark rectangle does not remain during instrumental gaps.
- Use current line starts and verse ends. A line's interval ends at the next line start in the same verse, or at the saved verse end for the final line. These marks handle the reported opening and verse gaps. They cannot reliably discover pauses within a verse; keep the line visible through those intervals. Exact word highlighting and new end marks are unnecessary for this change.
- Keep rendering tied to the existing media clock. Seeking, pause, speed changes, replay, and resizing must evaluate the same position and opacity from time, without a history of previous animation frames.
- If a phrase begins at time zero, show it immediately because there is no time available for a preceding fade. Do not move or postpone the saved mark to make room for a transition.

## Overflow design

Measure text in the actual canvas font. Reserve small padding for the text stroke inside the existing clip. Let W be the measured text width, U the usable strip width after that padding, and L the usable left edge.

- When W is no greater than U, center the complete line and hold its position.
- When W exceeds U, begin with the leading text at L. Move left by only W - U across the saved interval, with the last text reaching the usable right edge at its end. Use linear progress while singing; keep position fixed during entrance and exit fades.
- Evaluate progress as `clamp((time - start) / (end - start), 0, 1)`. The overflowing line's left edge is `L - (W - U) * progress`.
- During a short verse-gap hold, keep the final position reached at the verse end. At the next line start, replace text and evaluate that new line from its own start.

For an illustrative 1500 px line in a 1140 px usable area over 3 seconds, the total travel is 360 px, or 120 px per second. The fitting Devil's Daughter lines travel zero pixels.

**Accepted extreme-overflow tradeoff:** keep all authored text and its existing interval, even if a very long, short-duration line still needs to scroll quickly. Do not introduce an arbitrary speed cap that prevents the ending from becoming visible, automatic wrapping, or a font change. An author can split such a phrase and mark the resulting lines in the existing Lyrics dialog. Minimum travel reduces avoidable speed; it cannot guarantee a comfortable speed for every possible text and duration.

The original moving read mark was considered. A line of width W following a target from R to L would need to move W + R - L, which adds travel. The selected layout removes the center-word timing constraint and reduces the movement needed. Text progress still estimates timing within a phrase rather than identifying the exact word being sung.

## Impact and constraints

- Implementation owner: `zet/services/story_animation_html_compiler.py`. Keep the lyric evaluator and canvas drawing in the generated standalone player that already owns this presentation behavior.
- Preview and downloaded HTML use the same compiler. Newly generated previews/exports receive the improvement; previously downloaded self-contained HTML files keep their embedded player and need a fresh export.
- No lyric schema, service endpoint, editor, soundtrack, scene, locked source, or saved creative-data changes are needed. Preserve the version-4 track and existing version compatibility.
- Keep the overlay after scene composition and use its existing clip, typography, and background treatment. Scene lettering can already occupy the same lower area; this change does not resolve those authored overlaps.
- Keep one agent and existing dependencies. Validation uses isolated data and prepared media, without live AI calls or production-library writes. No permanent test expansion is authorized.

## Interactive comparison

The [editable silent comparison](C:/Users/Joe/.codex/visualizations/2026/12/05/01a244a7-672b-7760-9bdc-a1ed6c9704bb/lyric-motion-comparison.html) compares a stationary hold with gentle drift using saved opening, verse-gap, and fast-passage marks. Joe selected the stationary option. Keep this comparison as decision context; it has simplified typography and no soundtrack or scene artwork, and does not depict all proposed transition defaults. It is not a dashboard change.

## Implementation packets

### WP1 - Define adaptive layout and timing

- Dependencies: whole-plan acceptance and an explicit implementation request.
- Files/interfaces: `zet/services/story_animation_html_compiler.py`, the existing generated-player lyric evaluator.
- Work: introduce a small time-based evaluator in the generated player for the active line, opacity, and measured position. Implement the proposed verse-gap windows, stationary fitting rule, and minimum-travel overflow rule. Keep policy with the compiler owner and existing saved marks.
- Acceptance: evaluation is independent of playback history; every representative timestamp returns the chosen line, position, and opacity. Guard time-zero starts, last-verse completion, and stroke padding at clip edges.
- Validation: disposable Chromium checks against the generated evaluator, covering the named opening/gap/fast cases and one synthetic overflow at its start, middle, and end. Do not add a maintained test file.
- Status: complete.

### WP2 - Integrate the adaptive strip

- Dependencies: WP1.
- Files/interfaces: `zet/services/story_animation_html_compiler.py`, `drawLyrics` and its invocation after scene composition.
- Work: make `drawLyrics` paint the evaluated single line and fade its background with it. Remove the superseded concatenated verse movement. Preserve the current audio clock, canvas state restoration, and shared preview/export compiler.
- Acceptance: the first line is fully readable at 10.073 s with no horizontal entrance; a fitting line has identical horizontal position throughout its interval. The short verse break stays readable; the longer gap clears completely. Overflow reveals the leading and trailing text within its interval. Pause, seek, replay, resize, and speed changes produce consistent lyric state. Lyrics remain independent of scene camera motion; disabled lyrics and existing animations retain their supported behavior.
- Validation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"` for the existing surrounding task; disposable lyric checks for the behavior that scenario does not cover.
- Status: complete.

### WP3 - Validate representative passages and update knowledge

- Dependencies: WP2.
- Files/interfaces: affected animation-lyrics sections of `Docs/COMPONENTS/NARRATIVE.md`, `Docs/CODE_MAP.md`, a short superseding ADR if the durable rendering policy changes, and this plan.
- Work: record the final policy and actual results. Validate with isolated data copied from the representative timing, without changing the production animation or invoking live AI services. Inspect generated-player screenshots and playback of the representative passages. Keep lyric text and timing unchanged.
- Acceptance: opening, long gap, short break, fast phrase, overflow, and final-verse playback match the accepted rules. Record subjective timing uncertainty for Joe's visual review, without treating it as authority to change saved marks. Complete and archive this implementation plan only after implementation and required validation finish.
- Validation: representative disposable browser checks, final diff inspection, and `git diff --check`. No new permanent scenarios or dependencies are authorized.
- Status: complete.

## Open questions

None. Joe accepted the plan and requested implementation.

## Progress and decisions

- Investigated the current rendering owner, track contract, existing animation regression, and real saved timing.
- Joe selected adaptive motion, stationary fitting lines, and single-row scrolling for overflow.
- WP1-WP3 are complete. The compiler and affected knowledge are updated.
- Transition durations and the short-gap threshold are proposed tuning values. Fine tuning after representative playback review must preserve the agreed layout and saved marks.

## Validation

Discovery inspected source, documentation, and the saved track. A disposable Chromium check passed for the comparison's instrumental interval, full visibility at a saved start, line replacement, verse gap/reentry, drift, 320 px layout, and playback, with no browser exceptions. Its rendered initial state was visually inspected. This verifies the planning comparison only; the application E2E has not run and application files remain unchanged. The comparison does not validate the final overflow rule or the newly specified gap policy.

Planning validation: reread the updated brief, reviewed the local change inventory, and ran `git diff --check`. Implementation validation is recorded below. Permanent coverage expansion requires Joe's approval.


## Final results

- Updated only the HTML compiler, owning Narrative/code-map documentation, and [ADR 0068](../../Docs/DECISIONS/0068-adaptive-animation-lyrics.md), plus the ADR index and this plan.
- Fitting lines stay centered; overflow scrolls its excess width. Accepted fades and gap holds use the existing media clock and saved track.
- `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`: 1 passed, 8.9 seconds including setup. Used the verified Python 3.14 interpreter through `ZET_TEST_PYTHON`.
- Disposable Chromium checks passed opening opacity/position at 9.773, 9.923 and 10.073 seconds, exact phrase replacement, long/short verse gaps, final fade, time-zero start, overflow start/middle/end, frozen exit position, seek repeatability, canvas state restoration, disabled lyrics, visual endpoint clipping, playback speed/pause and resize. No browser exceptions occurred.
- Generated-player screenshot with the real first-line text/timing was visually inspected. The disposable player used no scene artwork or live soundtrack; subjective full-song audio pacing remains for Joe's review.
- Python AST parsing passed; final diff and whitespace checks passed. No permanent tests or dependencies were added. Production lyrics, timing, audio and creative data were not changed.
- Re-export previously downloaded HTML to receive the new embedded player. An already-running server may need a restart to load the changed Python module.
- The unrelated active YouTube-export plan was preserved.
