# Animation video export for YouTube

Status: complete; implementation and local validation finished.
Related issue: none.

Create a Zet capability that exports an existing Zet animation as a video file suitable for uploading to YouTube.

## In scope

- Export an existing Zet animation as authored, using its saved content and timeline.
- Produce widescreen 1920 by 1080 output at a fixed 30 frames per second. Fit animations with other aspect ratios inside that frame with black bars, preserving their full composition without stretching or cropping.
- Keep one finished MP4 per animation workspace, available for later download.
- When an MP4 already exists, show a confirmation dialog with Cancel, Download existing MP4, and Export and replace actions. Joe preserves versions outside Zet when needed; Zet does not need an export history manager.
- Use the current Animation workspace and its pinned assets, soundtrack volume, lettering, lyric timing, camera motion, and transitions.

## Current behavior

- The Animation workspace provides Save, Preview, and Download HTML in [narrative.js](../../zet/web/static/narrative.js). Preview and HTML download save pending edits through the revision-checked path.
- [StoryAnimationService.html](../../zet/services/story_animation_service.py) resolves pinned image and text assets, validates enabled lyric timing, and passes the resolved animation and pinned soundtrack to the HTML compiler.
- [The HTML compiler](../../zet/services/story_animation_html_compiler.py) renders the animation on a browser canvas, including camera motion, transitions, lettering, and lyrics. The scoped [Narrative router](../../zet/web/narrative_router.py) exposes its HTML output.
- The player uses browser animation callbacks and elapsed time rather than a saved fixed frame rate. A video export therefore needs an explicit frame rate and rendering at fixed timestamps.
- Soundtrack playback uses saved volume. A short soundtrack leaves a silent visual tail; a long soundtrack stops at the visual endpoint. See [Narrative soundtrack documentation](../../Docs/COMPONENTS/NARRATIVE.md#animation-soundtrack-2026-12-01).
- The lyric renderer changed during planning. Current ownership is documented in [ADR 0068](../../Docs/DECISIONS/0068-adaptive-animation-lyrics.md). Recheck the current compiler before implementation and preserve its adaptive scrolling and fades.
- Local tool inspection confirmed FFmpeg exposes `libx264` and AAC encoders; FFprobe reports version 9.0.1. Node can resolve the declared Playwright package, and its Chromium executable exists. No rendering or browser launch was performed. Zet declares Playwright as a development dependency in [package.json](../../package.json); deployment availability still needs verification because a development dependency does not establish a supported production rendering runtime.
- The maintained [animation scenario](../../tests/e2e/workflow-narrative-animation.spec.mjs) covers pinned lettered assets, timed edits, revision fencing, and HTML export. It does not establish video rendering or audio/video synchronization; use disposable isolated checks for those gaps unless permanent coverage is approved.

## Proposed approach

- Add video export to the existing Animation workspace and reuse the saved animation's rendering rules, including soundtrack and enabled lyrics.
- Offer a simple 1080p, 30 fps YouTube export preset.
- Produce the agreed 1920 by 1080 video with black bars when the saved animation has another aspect ratio.
- Use MP4 with H.264 video and AAC-LC audio when a soundtrack is present, subject to implementation feasibility. These formats follow [YouTube's recommended upload settings](https://support.google.com/youtube/answer/1722171), checked on 2026-12-04. This is a proposal, not an approved dependency choice.
- Save pending animation edits, freeze the export inputs, render frames at fixed timestamps, and encode the result locally. Keep the current browser drawing rules as the visual authority to avoid recreating camera, transition, lettering, and lyric behavior in another renderer.
- Run export work in the background on the Zet machine, show progress and a Cancel action, and allow navigation away while it runs.

## Single stored MP4 and replacement

**One stored video.** Each animation workspace exposes one completed MP4. It does not accumulate finished versions or provide version management.

**Explicit replacement confirmation.** If a completed MP4 exists when export is requested, offer Cancel, Download existing MP4, and Export and replace. Cancel closes the dialog without starting an export. Download serves the existing file and leaves the dialog open so Joe can choose whether to proceed. Export and replace starts a new export.

**Safe publication, proposed.** Keep the existing MP4 available while rendering into a temporary attempt location. Replace the stored MP4 only after successful encoding and validation. Failure or cancellation preserves the existing MP4. Remove temporary attempt files after their worker exits; temporary files are not retained export versions.

**Concurrent requests, proposed.** Bind confirmation to the completed file's identity and validate it on the server before accepting replacement. Reject stale confirmation if another export changed that file. Permit only one active attempt per animation and fence late completion from cancelled or obsolete workers. A running attempt uses frozen inputs so later animation edits cannot change its result.

**Publication completion, proposed.** Cancellation and publication share the same commit lock. Once the validated MP4 has replaced the stored file, publication has succeeded; a later cancellation reports that it is already complete. If the final status write is interrupted, recover completed metadata from the publication journal and embedded file identity rather than reporting a failed export or trying to restore an older version.

## Technical design proposal

**Rendering owner.** Extend the current HTML compiler with a controlled rendering interface that waits for images and fonts, then draws a requested timeline time at a fixed output size. The normal HTML player and export must call the same drawing rules, including the current adaptive lyric behavior. Export advances time explicitly at 30 fps; browser playback speed, loop, visibility, and audio playback do not drive export time.

**Local encoder.** A Node worker uses the existing Playwright package and Chromium to obtain canvas frames and passes them to FFmpeg with bounded buffering. FFmpeg creates an MP4 with H.264 video and AAC-LC audio when a soundtrack exists. Apply saved audio volume, pad a short soundtrack with silence, and trim a long soundtrack at the animation endpoint. A silent animation remains exportable. Round output duration up to a whole frame, with less than one frame of padding.

This approach follows the documented [Playwright page evaluation interface](https://playwright.dev/docs/evaluating), [FFmpeg image inputs and MP4 output](https://ffmpeg.org/ffmpeg-formats.html), and [audio padding filter](https://ffmpeg.org/ffmpeg-filters.html#apad). The combination is a proposed design, not a tested Zet renderer. Implementation must establish visual agreement, audio alignment, and practical rendering time with a small isolated sample before completing integration.

**Backend owner and lifetime.** A focused service under `zet/services`, constructed through `ZetApp`, owns export input capture, state, subprocesses, cancellation, and final publication. The Narrative router exposes start/status/cancel/download operations and the browser renders controls. Bind each attempt to its universe, story, animation, source revision, and attempt ID before background execution; do not recover scope from an expired HTTP request context.

**Progress and interruptions.** Keep a durable current attempt record plus one completed MP4, rather than a version history. Report rendering and finalizing stages, completed frame count, and errors. Poll compact progress only while the workspace is visible and work is active; refresh on return and completion. Cancel stops the owned processes before cleaning temporary data. After a service restart, mark unfinished work interrupted and permit an explicit fresh export; do not add frame-level resume in the first version. The old completed MP4 survives every unsuccessful attempt.

**Deployment dependency discovered.** [deploy_release.py](../../zet/scripts/deploy_release.py) removes release `node_modules` after E2E validation. Local Playwright availability therefore does not prove availability in a deployed release. The implementation plan must include a supported runtime location for the existing locked Playwright/Chromium tools and FFmpeg/FFprobe discovery, including releases staged with tests skipped. Do not silently rely on this developer checkout. Missing tools should prevent starting export with an actionable error while leaving the dashboard usable.

**Runtime setup.** Release staging keeps the release's locked npm dependencies and prepares matching Chromium independently of whether E2E tests run. `ensure-video-runtime.mjs` shares the existing locked setup logic. It discovers FFmpeg and FFprobe without hardcoded developer paths; missing host encoders leave Zet usable and produce an export preflight error.

**Approval boundary.** Whole-plan acceptance should explicitly include the proposed production use of existing Playwright/Chromium and FFmpeg. Restoring already declared locked tools belongs to runtime setup; adding a different package, binary, or dependency still requires approval. No tools have been installed and no runtime or application code has been changed while planning. Release staging, deployment, and writes to the normal creative library require their applicable authorization when implementation reaches those actions.

## Acceptance checks

- Export a saved animation as a playable 1920 by 1080, 30 fps H.264 MP4. Include AAC-LC audio when attached, starting at zero with saved volume, and retain the visual timeline's duration within one video frame.
- Match the current player at representative camera, transition, lettering, and lyric times. Render only the animation canvas; playback controls do not appear in the MP4. Fit other aspect ratios without changing their composition.
- Save pending workspace edits before starting export. Capture one revision and immutable input bytes; later edits do not change a running export.
- Show progress and cancellation while rendering. Navigation away does not stop the server worker; returning refreshes status. Failure, cancellation, or restart interruption leaves the prior MP4 downloadable and permits a fresh attempt.
- Keep one completed MP4. If it exists, require the three-action confirmation dialog. Downloading the existing MP4 does not start an export. Cancel does not alter that MP4. Publish a validated replacement only under current confirmation and attempt ownership.
- Keep requests scoped to the selected universe, story, and animation. Reject stale confirmation, stale animation revision, duplicate active attempts, and late publication from a cancelled worker.
- Work in a staged release without access to the developer checkout's `node_modules`, including the setup path used when E2E tests are skipped. Missing tools report a useful export error while the rest of Zet remains usable.

## Implementation packets

The detailed [implementation breakdown](youtube-animation-export/implementation.md) names files, contracts, dependencies, acceptance checks, and validation for every packet. All packets are pending; they are units of work for one implementer, not authorization to delegate.

| Packet | Bounded result | Depends on |
| --- | --- | --- |
| WP1 | Shared browser-tool setup and export preflight | None |
| WP2 | Fixed-time rendering through the current player | None |
| WP3 | Frame worker, audio encoding, and isolated feasibility evidence | WP1, WP2 |
| WP4 | Frozen inputs, one completed MP4, and safe replacement storage | WP2, WP3 |
| WP5 | Background execution, cancellation, and interruption handling | WP3, WP4 |
| WP6 | Scoped export API and download transport | WP5 |
| WP7 | Workspace controls and replacement dialog | WP6 |
| WP8 | Release integration, final validation, and affected documentation | WP1, WP3-WP7 |

WP3 establishes rendering accuracy and measures cost before the rest of integration. If the approach fails that check, record the evidence and revise the plan before substituting another renderer or expanding dependencies.

## Validation and knowledge maintenance

Use the existing animation E2E as regression coverage, then the full approved fast suite after integration. Add disposable isolated checks for MP4 encoding, audio alignment, replacement safety, scoped transport, and the dialog; no permanent test expansion is authorized by this plan. Do not invoke live AI services or use the normal creative library for checks.

Update the current owners in Docs/COMPONENTS/NARRATIVE.md, Docs/CODE_MAP.md, Docs/DATA_MODEL.md, Docs/DEVELOPMENT.md, and Docs/Testing.md. Record the durable single-MP4 publication and shared-renderer decision in a short ADR using the next available number at implementation time. Update architecture or invariant documentation only where the new runtime lifecycle or publication contract needs it.

Observed checks: Python 3.14 verified; FFmpeg H.264/AAC encoders and FFprobe discovered; release runtime helper check passed locally; the real compiler generated a 30-frame one-second H.264 1920 by 1080, 30 fps MP4; a generated half-second WAV produced AAC audio padded to the one-second timeline; FFprobe metadata and full decode passed. JavaScript syntax, Python AST parsing, `git diff --check`, and the approved 20-scenario E2E suite passed. Production release staging, deployment, full-animation render performance, and actual authored-media visual comparison were not performed.

## Risks and alternatives

- Rendering every frame through Chromium may take longer than the animation's playback time. WP3 records elapsed time, peak working storage, and memory observations on an isolated sample; no performance promise has been established.
- Browser fonts and decoding affect lettering and lyrics. Wait for resources and compare representative frames on the supported machine. Encoding may soften fine text; inspect decoded output as well as raw canvas frames.
- Windows may temporarily lock the old video during download. Use the existing atomic replacement helper and bounded retries; a persistent publication failure must preserve the old file and report the error.
- File publication and JSON metadata are separate writes. Use a small publication journal and embedded export identity so interruption between them can be reconciled without retaining old video versions.
- An alternate renderer or browser recording path would change visual or timing tradeoffs. Revisit it only if the isolated frame-worker check rules out the proposed approach.

## Progress and decisions

- Joe selected an existing Zet animation, 1080p, 30 fps, saved output, and fixed widescreen framing.
- Joe replaced the initial export-history proposal with one stored MP4 and an explicit opportunity to cancel or download it before replacement.
- Joe accepted the plan and requested implementation.
- Implemented the export service, scoped API, workspace controls, renderer worker, release runtime preparation, data documentation, and ADR. Local implementation and approved regression checks are complete.

## Open questions

- Full-animation rendering time and appearance on Joe's authored animations remain unverified; the isolated fixture verifies the production compiler and encoder path only.
- Staged release preparation has not been run. Production deployment remains separate.

## Planning constraints

- Follow the repository's architecture, creative-data protection, and testing boundaries.
- New permanent tests, dependencies, external writes, and material scope expansion require approval.
- No production deployment, normal-library export, new permanent test scenario, or additional dependency was part of this implementation.

## Final results

Implemented files include the video service/runtime, Node frame worker, HTML compiler export hook, ZetApp construction, Narrative API and workspace controls, and staged release browser-tool setup. Updated Narrative, code-map, data-model, testing, and ADR documentation.

Validation passed: the approved 20-scenario `npm.cmd run test:e2e`; one real-compiler, one-second silent MP4 smoke export; one real-compiler export with a generated half-second WAV; FFprobe stream/metadata checks and full decode; JavaScript syntax checks; Python AST parsing; runtime helper preflight; and `git diff --check`.

Not verified: a staged release run, a full-length authored animation's visual quality/render time, shutdown while rendering, or cancellation under load. No production deployment or normal creative library write was performed.
