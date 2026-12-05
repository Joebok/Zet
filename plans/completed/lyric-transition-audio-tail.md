# Preserve lyric transition soundtrack endings
Status: complete
Related issue/specification: Joe's report of cropped Devil's Daughter audio.

## Goal and current behavior
Keep the full soundtrack in Transition sync playback and new HTML/MP4 exports.
The HTML clock and MP4 frame count currently stop at the resolved visual duration.
FFmpeg's output duration then clips any remaining audio. Preserve authored scene,
lyric-anchor and closing-transition timing; do not edit saved creative data.

## Desired behavior and impact
Append black after the final transition until the longer of the visual timeline
or decoded soundtrack, with a further 500 ms safety margin. No new input or
serialized setting is needed. Duration mode retains its existing behavior.
Policy belongs to story_animation_timing.py; StoryAnimationService passes it to
the HTML compiler. The video worker consumes that player's resolved duration,
and the export service reconciles progress totals. Documentation owners are
Docs/COMPONENTS/NARRATIVE.md, Docs/CODE_MAP.md and Docs/Testing.md.

## Implementation packets
### WP1 - Player black tail
- Dependencies: none.
- Files: timing policy, animation service, HTML compiler and narrative.js audio
  duration explanation.
- Work: pass the sync-only margin; keep a separate visual endpoint; extend playback
  from decoded audio metadata; render pure black after the final transition.
- Acceptance: artwork and lyrics stop at the visual endpoint, audio finishes, and
  duration-mode and scene previews retain their existing endpoints.
- Validation: disposable generated-audio browser checks and Python syntax checks.
- Status: complete. Five disposable browser fixtures passed for black/white/cut
  endings, shorter/longer audio, duration mode and silent sync. Ordinary playback
  reached the decoded audio end, then stopped after the margin.

### WP2 - Export and progress
- Dependencies: WP1.
- Files: Scripts/render-story-animation-video.mjs and video service.
- Work: wait for soundtrack metadata, render the player's resolved duration and
  reconcile frame totals reported by the worker.
- Acceptance: generated MP4 includes the late audio and black tail; progress ends
  at its actual total frames.
- Validation: disposable short MP4 with end tone, FFprobe/decode inspection and
  existing `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`.
- Status: complete. MP4 worker now consumes the player duration and reconciles
  its total frame count, including final publication. The approved animation E2E
  passed (one scenario, 8.6 seconds); Python/JavaScript syntax checks passed.
  A generated 2.187375-second WAV over a 1-second visual timeline exported to
  81 frames/2.7 seconds. Both streams covered the complete track; late-tone RMS
  was 8535, the final frame was black, and publication completed at 81/81 frames.

### WP3 - Documentation and review
- Dependencies: WP1-WP2.
- Files: affected documentation and this plan.
- Work: document the margin and refreshed-export requirement; record checks,
  review diff and move this plan to completed.
- Acceptance: code and documentation agree; no permanent scenarios, dependencies,
  normal-library mutations or live AI calls.
- Validation: `git diff --check` and final diff review.
- Status: complete. Component, code-map, testing and ADR 0070 follow-up agree.
  Final generated browser checks and diff whitespace checks passed.

## Risks and validation limits
Use browser-decoded audio duration for both outputs and round upward. The margin
covers small decoder/frame differences. Existing approved animation E2E covers
silent persistence/export only; disposable fixtures cover the new audio contract.
No production export replacement or deployment is authorized by this local fix.

## Progress and decisions
- The API duration remains the authored visual duration. Only player playback
  and MP4 frame counts include the tail, so mode conversion cannot accumulate it.
- MP4 waits for audio metadata only when a sync tail is required, preserving
  Duration mode's existing decoding requirements.
- The existing soundtrack duration explanation needed a mode-specific update.
- A disposable FFmpeg inspection initially rejected `.06`; `0.06` passed.
  No production implementation failure was observed in the focused checks.

## Final results
Local implementation and documentation are complete. Validation commands:
- `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`: passed.
- `python3 -B test-results/lyric-audio-tail/check.py --publication`: passed.
- `python3 -B test-results/lyric-audio-tail/check.py` followed by
  `node test-results/lyric-audio-tail/check.mjs`: passed against final compiler.
- Python AST syntax, `node --check Scripts/render-story-animation-video.mjs`,
  narrative.js module syntax and `git diff --check`: passed.

The original Devil's Daughter file was not re-exported, and no deployment was
performed. Existing downloaded files require a fresh export after rollout.
