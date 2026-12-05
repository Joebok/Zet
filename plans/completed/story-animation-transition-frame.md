# Story animation transition frame

Status: complete. Implemented locally and validated on 2026-12-05.
Related report: Joe's screenshot of The Devil's Daughter at about 1:03.

Transitions between images with different dimensions should cover the whole output frame. Where the incoming image leaves black bars, the outgoing image should transition to black with the same effect and timing as the overlapping image area.

## In scope

- Correct the uncovered edges for every supported transition style in dashboard preview, downloaded HTML, and MP4 export.
- Use black, matching the frame bars, for areas outside the incoming image.
- Use The Devil's Daughter at about 1:03, between scene 2 (Iron Throne) and scene 3 (Emo Performance), as the reported example. The screenshot establishes the symptom; source inspection identifies its rendering cause below.
- Prepare an implementation plan in Luna sized work packets after inspecting the relevant player and export paths.

## Current behavior

- [The HTML compiler](../../zet/services/story_animation_html_compiler.py), in `renderShot` and `draw`, fits and draws each image directly onto the output canvas. During dissolve, the outgoing image stays opaque and the incoming image is drawn with increasing opacity. Its bars draw no pixels, so those areas retain the outgoing image until the transition ends.
- [The Narrative HTML route](../../zet/web/narrative_router.py) serves the same compiled player for dashboard preview and download. [StoryAnimationService._compiled_html](../../zet/services/story_animation_service.py) also supplies the video player. [The video renderer](../../Scripts/render-story-animation-video.mjs) captures that canvas at fixed times for MP4 encoding.
- Black and white fades already fill the output canvas with the transition color, but each shot's bars are absent from the shot being faded. The shared fix must account for those bars during fades as well as dissolves. Cuts must retain their existing instantaneous switch and timed hold.

## Agreed approach

Compose each shot as a complete output frame: an opaque black background, then the existing camera-transformed artwork and scene text. Apply transition opacity to that completed frame as a unit. A reusable offscreen canvas can supply this intermediate frame without changing saved animation data or the export pipeline.

| At the dissolve midpoint | Current behavior | Proposed behavior |
| --- | --- | --- |
| Area covered by both images | Images blend. | Images blend at the existing progress. |
| Old image outside the incoming image | Old image remains fully visible. | Old image blends halfway to black. |

Preserve fade-through-white's white midpoint, fade-through-black's black midpoint, opening/closing durations, transition anchors, camera clipping, scene text timing, and global lyric rendering after scene composition. Resize intermediate surfaces with the output canvas and reuse them between draws. Avoid an extra full-frame allocation per animation frame.

The implementation should remain within the HTML compiler unless validation reveals a direct dependency. Additional draw work and memory use are the main tradeoff; a short 1080p export will check that the existing capture path still works.

## Desired behavior and acceptance

- During dissolve, all pixels of the incoming complete frame participate. At 50% progress, an outgoing pixel outside the incoming artwork blends 50% toward black; no old edge remains at full brightness and then disappears abruptly.
- At the end of each internal transition, the complete incoming frame matches that shot rendered by itself, including black bars. Check both a wider outgoing image followed by a narrower image and the reverse, including horizontal and vertical bars. Opening fades end on the first complete scene; closing fades end on their configured fade color.
- Black and white fades preserve their current two-stage progress and midpoint colors. The black bars participate in the same fade as their scene. Opening and closing fades follow the same complete-frame rule where those types are supported; opening and closing dissolves remain unsupported.
- Cuts switch the complete scene at the existing boundary, including any existing outgoing hold. No transition duration, lyric anchor, camera path, image placement, or text opacity key changes.
- Dashboard preview, newly downloaded HTML, and newly exported MP4 show the same transition behavior at equivalent output dimensions and times. Allow normal MP4 compression differences.
- A representative scene with camera target clipping and separable lettering retains its geometry and text opacity track. Global lyrics remain an output overlay drawn after scene transitions.

## Impact and constraints

- Production edit owner: [story_animation_html_compiler.py](../../zet/services/story_animation_html_compiler.py), specifically shot composition and transition drawing. Keep reusable rendering behavior in this service, following its existing ownership.
- Callers to verify: `StoryAnimationService.html`, `_compiled_html`, and `scene_preview`; the Narrative HTML route; `StoryAnimationVideoService` and the fixed-time frame worker. Their contracts should remain unchanged.
- No storage migration, saved source changes, new user controls, new dependencies, or permanent tests are planned. Preserve universe isolation and pinned artwork/text assets. Do not change normal library or queue data or invoke live AI services.
- Documentation owner: [Narrative's Story animation section](../../Docs/COMPONENTS/NARRATIVE.md#story-animation-initial-implementation-2026-10-30). Update the code map only if responsibilities or significant entry points actually move; none are expected to move. A new ADR is not expected for this localized renderer correction.
- Use one agent. Packets define bounded work and checkpoints, not delegation.

## Implementation packets

### WP1 - Compose and transition complete scene frames

- Dependencies: Joe accepts this plan and explicitly requests implementation.
- Files/interfaces: `zet/services/story_animation_html_compiler.py`; disposable fixture generator and browser probe under ignored `test-results/animation-transition-frame/`. Do not add a maintained test file.
- Work: factor shot artwork/text drawing so it can target a reusable intermediate canvas; fill that surface with opaque black before drawing artwork and separable text; composite it once onto the output at the requested transition opacity. Preserve the existing timeline branches and camera calculations. Keep the bar fill outside the artwork-only target clip. Apply per-text opacity inside the scene, then apply transition opacity once to the completed scene. Keep global lyrics outside scene composition.
- Sizing and lifecycle: keep scratch dimensions aligned with the output backing pixels and device pixel ratio; reset drawing state and clipping between shots; reuse surfaces and only resize when dimensions change. Keep the non-transition path pixel equivalent and avoid unnecessary composition when practical without duplicating camera/text logic.
- Acceptance: the dissolve edge probe fails on the old renderer and passes on the new one; start, midpoint, and completion samples match the complete-frame rule for every transition type. Representative black/white opening and closing fades, cut holds, reverse aspect changes, a same-ratio control, seek/resize, camera clipping, and scene text remain correct.
- Validation: create a short deterministic fixture and a disposable Chromium pixel probe. Planned commands, for scripts created during implementation: `python3 -B test-results/animation-transition-frame/make_fixture.py` and `node test-results/animation-transition-frame/check_frames.mjs`. Run the existing focused regression: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`. Verify Python 3 before using any fallback interpreter. Record exact fixture paths and results.
- Status: complete.

### WP2 - Verify preview, standalone HTML, and MP4 agreement

- Dependencies: WP1 passes.
- Files/interfaces: disposable verification scripts and artifacts under `test-results/animation-transition-frame/`; exercise the Narrative HTML route, `StoryAnimationService._compiled_html`, `StoryAnimationVideoService`, `AnimationVideoRuntime`, and `Scripts/render-story-animation-video.mjs` against disposable storage. No production changes are expected in those callers.
- Work: compile the same small synthetic animation for normal playback and fixed-time video capture; compare pixels at matching dimensions and representative timestamps. Exercise the preview/download transport using the isolated fixture, then encode a short 1920 by 1080, 30 fps MP4 through the production capture worker and inspect decoded transition frames with compression tolerance. Include an unchanged single-scene preview because it shares the drawing code.
- Acceptance: preview and downloaded HTML show matching edge progress; video-mode source frames agree with the normal player; the encoded MP4 has H.264 video at the existing resolution and rate, decodes successfully, and shows the edge fading into its black bar instead of remaining opaque. Existing saved output files remain untouched.
- Validation: run `node test-results/animation-transition-frame/check_outputs.mjs` and `python3 -B test-results/animation-transition-frame/check_video.py`, created during implementation and using the runtime's discovered encoder/probe paths. Record commands, decoded frame samples, and inspected screenshots. Use the existing locked browser tools and host FFmpeg/FFprobe; if a required host tool is missing, report the export check as blocked and retain the successful canvas evidence. Do not install a substitute dependency.
- Status: complete.

### WP3 - Document and close the local change

- Dependencies: WP1 and WP2 evidence is recorded; any failure is resolved or explicitly reported as an unmet acceptance check.
- Files/interfaces: `Docs/COMPONENTS/NARRATIVE.md`; this plan, moved to `plans/completed/story-animation-transition-frame.md` only after the implementation goal is met. Update `Docs/CODE_MAP.md` only if the actual implementation moved ownership or significant entry points.
- Work: describe complete-frame transitions and the need to regenerate existing standalone outputs. Record changed files, observed checks, limitations, and any deviation from the intended single-file production change. Review the compiler diff for unchanged framing/timing logic and unintended edits.
- Acceptance: the documentation describes the implemented behavior, the plan distinguishes observed results from pending checks, and no unrelated source or creative data changed. If a required output check remains blocked, keep the plan active and report the limitation.
- Validation: `git diff --check`; `git diff --stat`; focused review of the production diff and the full updated plan. Rerun the focused regression only if later source changes justify it. Do not broaden the suite without a concrete integration concern.
- Status: complete.

## Validation plan

- Run the existing approved scenario: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`. It covers pinned assets, saved camera/text timing, stale revisions, and embedded HTML assets. It does not assert transition pixels.
- Use disposable synthetic images in isolated storage to check unequal image ratios in both directions at transition start, midpoint, and end for dissolve, black fade, white fade, and cut. Include representative opening/closing fades, target clipping, scene text, seek/resize, and unchanged non-transition framing.
- Compare representative normal-player and video-player pixels, then encode and inspect a short MP4 through the production capture path. Account for compression tolerance in decoded video pixels. Use existing runtime tools; do not add dependencies or permanent tests.
- Update the owning Story animation section in [Narrative documentation](../../Docs/COMPONENTS/NARRATIVE.md) and record observed results in this plan. Update the code map only if ownership or significant entry points move.
- Review the final diff and run `git diff --check`.

## Open questions

No unresolved product or design questions. Joe authorized implementation.

## Risks and alternatives

- Intermediate rendering adds a canvas copy and backing storage. Reuse buffers and check a short 1080p export; this check establishes capture compatibility, not full-song performance.
- Device pixel ratio, context alpha, and target clipping can cause subtle visual differences if state leaks. Compare deterministic output pixels at normal and increased pixel density, and after a resize.
- Filling the main canvas with translucent black and then drawing the incoming image with the same opacity would apply blending twice in the overlapping area. Compose the scene first so transition opacity is applied once.
- Previously saved HTML embeds the old player and previously exported MP4 stores old frames. Regeneration uses the corrected renderer; replacing an existing MP4 still follows the existing explicit replacement confirmation. This plan does not authorize replacing Joe's saved outputs.
- The reported production sequence has not been replayed. Synthetic pixels provide a deterministic check of the cause; exact visual review at 1:03 can follow through Joe's normal preview after implementation without editing the story.

## Progress and decisions

- Joe requested black as the transition destination wherever the incoming image leaves frame bars.
- Joe confirmed all transition styles across preview, downloaded HTML, and MP4 export.
- Source inspection identified the shared compositor and confirmed that export samples the same canvas.
- Joe accepted preparing Luna sized implementation packets around complete-frame composition. Joe subsequently requested implementation. All three packets are complete.

## Investigation results and limits

- Source inspection confirms that preview, HTML download, and MP4 share the affected renderer. No router, storage format, timeline, or encoder change is expected.
- Planning used source inspection only. Implementation checks used isolated synthetic assets; the production library was not accessed. Existing saved HTML and MP4 files will retain their embedded rendering until the user regenerates them through the existing actions.
- Planning validation: source and existing-test inspection completed; `git diff --check` passed after preparing the packets. The new plan was read back for scope, dependencies, acceptance checks, and the planning boundary. Observed implementation results are recorded below.

## Final results

- Changed `zet/services/story_animation_html_compiler.py`: artwork and text paint into a reusable black-backed scene surface for fractional transition opacity. Fully opaque scenes use the existing direct path with a black background. Camera and timeline calculations are unchanged.
- Updated the owning Story animation section of `Docs/COMPONENTS/NARRATIVE.md`. No ownership moved, so no code-map update or ADR was needed.
- `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"` passed after the final source change: 1 test, 8.3 seconds.
- `node test-results/animation-transition-frame/check_frames.mjs` passed 86 pixel assertions each at DPR 1 and 2. It first reproduced the opaque edge using the HEAD renderer, then checked all four transition styles in both aspect directions, opening/closing black and white fades, target clipping, resize, and exact normal/video 1080p frame equality. The first probe exposed white bars at full opacity in the direct path; adding its black background corrected this and the rerun passed.
- `node test-results/animation-transition-frame/check_extra.mjs` passed horizontal bar, scene lettering opacity, and seek repeatability checks.
- Production `Scripts/render-story-animation-video.mjs` encoded the synthetic 900 ms animation: 27 H.264 frames, 1920 by 1080 at 30 fps. Full FFmpeg decoding passed. Decoded frame 14's outgoing edge was RGB (111, 0, 0), within tolerance of the expected fading red level (113, 0, 0). The midpoint canvas screenshot was inspected.
- `git diff --check` passed and the production diff was reviewed. No permanent test, dependency, normal-library data, or live AI call was added.
- Validation used inline Python fixture generation and decoding commands plus two disposable browser scripts instead of the four proposed helper script names. The MP4 check invoked the production capture/encode worker directly rather than creating a stored export through `StoryAnimationVideoService`. Existing E2E verifies the HTML download transport; preview uses that same route with only disposition differing. Scene-card UI playback was not separately repeated. No full-song performance or replay of Joe's 1:03 production scene was claimed.

## Remaining action

Reload preview to use the corrected player. Previously downloaded HTML and MP4 must be regenerated through existing actions if Joe wants updated copies. Existing creative data and stored exports were left intact.
