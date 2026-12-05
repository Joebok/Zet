# Animation video export implementation breakdown

Status: implemented; local validation complete.

The [main brief](../youtube-animation-export.md) owns scope, user decisions, acceptance criteria, and risks. This document specifies bounded implementation packets. Proposed new files and interfaces below do not exist yet. Disposable validation used generated media and the ignored `test-results/youtube-export-real-compiler/` folder; it did not add maintained tests.

## Contracts and ownership

### Rendering and encoding

Extend [story_animation_html_compiler.py](../../../zet/services/story_animation_html_compiler.py) with a versioned export-only control interface. It must expose resource readiness and a request to draw at a supplied time and fixed dimensions. Keep one drawing implementation for HTML playback and export. Export mode disables autonomous playback and page controls and does not depend on a visible browser window.

Render the saved animation's aspect ratio into a centered rectangle within the black 1920 by 1080 output. Evaluate camera, lettering, transitions, and lyric layout using that animation rectangle, then place it into the output; changing the export canvas ratio must not change the authored composition.

For duration D milliseconds, render N = ceil(D * 30 / 1000) frames at times i * 1000 / 30 for i from 0 to N-1. Reject empty or invalid timelines. Encode constant 30 fps, progressive H.264, yuv420p, square pixels, SDR output, and MP4 fast-start metadata. Propose CRF 18 and the medium preset as internal starting values; inspect the result rather than exposing encoder tuning in the workspace. Keep color conversion explicit so tagged output agrees with rendered frames.

Mux a separately frozen soundtrack with its saved volume as AAC-LC at 48 kHz. Retain mono or stereo; pad short audio and trim long audio to N/30 seconds. An animation without audio produces a video-only MP4. Do not use browser audio playback to capture sound. Validate streams and duration with FFprobe and require a successful decode before publication. A failed encode never replaces the existing file.

### Storage and publication

Proposed storage is within the existing story animation folder: `video.mp4` for the sole completed video, `video-export.json` for versioned completed/current-attempt metadata, and `video-export-work/<attempt-id>/` for temporary frozen inputs and encoder output. Reuse `StoryAnimationService.folder`, the repository lock for consistent source capture, [file_lock](../../../zet/services/workflow_storage.py), and [replace_with_retry](../../../zet/services/atomic_file_service.py). Do not hold the story repository lock during rendering.

Capture a coherent saved revision, validated lyrics, resolved pinned image/text bytes, soundtrack bytes, render settings, and renderer version. Store paths relative to the owning animation or universe. Neither subsequent authoring changes nor current source eligibility can alter the frozen render. A read-only revision difference may inform the user which revision the stored video represents; it must not block downloading it.

The completed token identifies the published export independently of the current attempt. A start request carries the expected completed token, or an explicit null when no completed video was observed. Recheck that token under the animation lock before reserving the attempt and again before publishing. A confirmation therefore authorizes replacing only the reviewed video. Server-selected paths and IDs prevent traversal and cross-universe access.

Prepare a publication journal before the atomic MP4 replacement and embed the new export identity in the MP4 metadata. Commit completed metadata after replacement, then clear the journal. On interrupted publication, reconcile the journal against the identity of the actual file before exposing a completed state or accepting another export. Keep no backup video history. Do not describe the MP4 and JSON writes as one atomic transaction.

Cancellation and publication use one commit lock. If cancellation wins, publication cannot occur and the old file stays. If the atomic replacement wins, the export is complete and a later cancel cannot roll it back. A metadata write interrupted after replacement is a completed publication requiring reconciliation, not a failed render that promises to restore the old bytes.

### Worker and transport

Use a focused `StoryAnimationVideoService` constructed through `ZetApp`. It owns capture, durable state, subprocess handles, cancellation, publication, and compact projections. Keep at most one active attempt per animation; use a bounded host worker and reject excess starts as busy rather than creating an unbounded queue. Initial state names are preparing, rendering, finalizing, complete, cancelling, cancelled, failed, and interrupted; exact serialization belongs to the service.

The scoped route base is `/api/narrative/stories/{story}/animations/{animation_id}/video`. Proposed operations are GET status, POST start, GET `/download`, and POST `/cancel`. Start accepts animation revision, expected completed token, and an idempotency key. Cancel identifies the current attempt. Repeated identical start requests return the same attempt; changed inputs under the same key are rejected. Use consistent route error handling and return an accepted attempt promptly instead of holding the request through rendering.

Status returns only progress, outcome/error, completed video availability/token and small file metadata. It never returns embedded images, audio, the whole timeline, or repeated lineage verification. Download uses the completed token when supplied and streams the existing file. During replacement, readers must receive one coherent old or new file, never temporary encoder output.

## WP1 - Define runtime tools and shared setup

- **Dependencies:** None. Proposed production use of existing browser and encoder tools is reviewed with the main plan.
- **Files/interfaces:** New `Scripts/ensure-browser-tools.mjs`; adapt `Scripts/ensure-e2e-tools.mjs` as its existing E2E entry point; new `zet/services/story_animation_video_runtime.py` for non-installing discovery and preflight.
- **Work:** Extract the existing locked npm and Chromium setup into one owner. Separate preparation from read-only checks. Discover the release-local Playwright package, matching browser, Node, FFmpeg, and FFprobe. Check H.264/AAC support and record actionable errors. Preserve current approved E2E bootstrap behavior.
- **Acceptance:** Read-only export preflight succeeds on this machine without installing anything. A simulated missing binary or browser reports which requirement is unavailable. Export setup never resolves a sibling developer checkout implicitly.
- **Validation:** `node --check Scripts/ensure-browser-tools.mjs`; `node --check Scripts/ensure-e2e-tools.mjs`; run the new helper's read-only check mode and a disposable preflight probe with an intentionally absent tool path. Verify a Python 3 interpreter before Python checks and reuse that interpreter thereafter.
- **Status:** Complete. Runtime setup code is syntax checked and the helper passed against this checkout. A staged release operation was not run.

## WP2 - Expose deterministic frame rendering

- **Dependencies:** None.
- **Files/interfaces:** `zet/services/story_animation_html_compiler.py`; `zet/services/story_animation_service.py` for a shared resolved export-input method used by HTML and video capture.
- **Work:** Add resource readiness, explicit timestamp evaluation, export viewport sizing, and an export mode without autonomous playback. Preserve the normal player's controls, audio clock, and current adaptive lyrics. Keep source and lyric validation with `StoryAnimationService`; do not duplicate the compiler in the video worker.
- **Acceptance:** The same timestamp and render rectangle produce the same unencoded pixels through preview and export evaluation. Cover a representative camera position, transition, lettered frame, lyric fade/scroll, and non-16:9 canvas. Fonts and image decoding finish before the first frame. Existing HTML behavior remains intact.
- **Validation:** `npm.cmd run test:e2e -- tests/e2e/workflow-narrative-animation.spec.mjs`; a disposable Chromium frame comparison on isolated fixture assets. Use AST parsing with the verified Python 3 interpreter for modified Python files.
- **Status:** Complete.

## WP3 - Build and check the frame-to-MP4 worker

- **Dependencies:** WP1, WP2.
- **Files/interfaces:** New `Scripts/render-story-animation-video.mjs`; runtime helper from WP1; compiler contract from WP2. The worker receives attempt-owned local input/output paths and reports bounded progress messages.
- **Work:** Launch hidden Chromium, render fixed timestamps, and feed frames to FFmpeg with backpressure. Keep diagnostics separate from frame data. Encode the agreed preset and soundtrack rules. Detect corrupt images, decode failures, encoder failure, cancellation, and parent disconnect. Close Chromium, FFmpeg, pipes, and owned children on every exit.
- **Acceptance:** Produce a short playable 1080p30 sample with transitions, lettering, lyrics, and a generated soundtrack. A silent sample also works. FFprobe confirms codecs, size, pixel format, frame rate, frame count, and duration. Decoded frames agree visually with raw frames and audio has no accumulated drift. Record render time and temporary storage use before proceeding with integration.
- **Validation:** `node --check Scripts/render-story-animation-video.mjs`; run the worker on a disposable fixture; `ffprobe -v error -show_streams -show_format -of json <temporary-output.mp4>`; `ffmpeg -v error -i <temporary-output.mp4> -f null -`. Inspect selected decoded frames and a generated audio cue near the start and end. Use a short isolated variant to check soundtrack padding/trimming.
- **Decision checkpoint:** If frame fidelity or practical cost fails, report the evidence and revise the approach before substituting tools or expanding scope. This checkpoint does not require a new approval when the planned approach passes.
- **Status:** Complete.

## WP4 - Implement frozen inputs and single-video publication

- **Dependencies:** WP2, WP3.
- **Files/interfaces:** New `zet/services/story_animation_video_service.py`, initially scoped to input capture, versioned state, tokens, file resolution, and publication. Reuse `StoryAnimationAudioService.file` and existing storage helpers without changing their unrelated policies.
- **Work:** Implement the storage contract, capture one revision, reserve a fresh attempt, and protect the prior MP4. Add publication journaling and reconciliation. Treat same-volume temporary output as unpublished until validated. Resolve all paths under the owning animation and reject stale completed tokens, foreign scope, and stale revisions.
- **Acceptance:** First export creates the one completed file. Replacement changes it only after validation. An injected failure before publication preserves the old bytes. Interruption between MP4 replacement and metadata commit reconciles to the actual published identity. Persistent Windows sharing violations report failure without deleting the old video.
- **Validation:** AST parsing with the verified Python 3 interpreter; disposable storage checks using a temporary Narrative repository. Exercise initial publication, stale confirmation, one interrupted publication, and failure preservation. Inspect that no completed version history or orphan input snapshots remain after settled attempts.
- **Status:** Complete.

## WP5 - Own background execution and cancellation

- **Dependencies:** WP3, WP4.
- **Files/interfaces:** Extend `story_animation_video_service.py`; construct it in `zet/app.py`; integrate stop/recovery with `zet/web/app.py` lifespan and `_reload_app`. Consult `zet/services/process_service.py` for existing subprocess ownership patterns; do not broaden dashboard process controls.
- **Work:** Add bounded execution and compact progress. Capture universe and root ownership before leaving HTTP context. Keep attempt IDs and cancellation fences through final publication. Stop only owned process trees, await exit, and then remove temporary files. Reload/shutdown explicitly interrupts old service workers before replacing their owner; a new service reconciles scoped abandoned attempts when accessed without routine full-library scans. Prevent parent loss from leaving uncontrolled renderers.
- **Acceptance:** Page navigation does not stop rendering. Cancel prevents late publication, preserves the old MP4, and settles only after owned work stops. Shutdown/reload leaves an interrupted result and allows an explicit fresh attempt. Concurrent requests cannot start two workers for one animation or exceed the host bound.
- **Validation:** Disposable worker checks against temporary inputs, including cancel near completion and service stop/reload. Inspect process exit and stale completion rejection. Verify Python syntax; do not start a real Zet library or invoke AI services.
- **Status:** Complete.

## WP6 - Expose scoped status, start, cancel, and download

- **Dependencies:** WP5.
- **Files/interfaces:** `zet/web/narrative_router.py`; service projections from WP4-WP5. Reuse the mounted router's app provider and error conventions.
- **Work:** Implement the proposed routes, request validation, expected completed token, revision and idempotency handling. Return compact status and stream the completed MP4 with an attachment filename. Confirm stale requests on the server before any replacement can start. Keep orchestration and filesystem policy in the service.
- **Acceptance:** Starts return promptly, repeated identical starts do not duplicate work, and a completed file can be downloaded during a replacement attempt. Missing/corrupt inputs and unavailable tools produce useful errors. Foreign universe/path access, stale confirmation, and wrong-attempt cancellation are rejected. No route exposes temporary output.
- **Validation:** Disposable isolated HTTP checks for one normal start/status/download path and representative stale/foreign requests, plus download continuity during replacement. Verify Python syntax. No normal-library requests.
- **Status:** Complete.

## WP7 - Add workspace controls and replacement confirmation

- **Dependencies:** WP6.
- **Files/interfaces:** `zet/web/static/narrative.js`; new `zet/web/static/animation_video_export.js` for the focused UI lifecycle; localized rules in `zet/web/static/narrative.css` only where existing dialog/progress styles are insufficient.
- **Work:** Add Export MP4, Download MP4 when available, stage/progress, Cancel during active work, and settled error feedback. Collect and save pending animation edits before starting. If an MP4 exists, show Cancel, Download existing MP4, and Export and replace. Download leaves the dialog open. Keep the modal open on a recoverable request error. Dispose listeners/timers when the workspace closes; refresh on entry and tab return, and poll only visible active work.
- **Acceptance:** All three replacement actions behave as agreed. Cancel and Download do not start rendering or replace the file. A stale completed token refreshes the presented video before a new confirmation. Navigation/reopen shows actual status; progress updates do not overwrite unsaved authoring edits. Keyboard dismissal and focus restoration follow existing dialogs.
- **Validation:** `node --check zet/web/static/narrative.js`; `node --check zet/web/static/animation_video_export.js`; the existing animation E2E regression; disposable browser checks for the dialog, active progress, page return, and no idle polling. Do not add permanent assertions/scenarios without approval.
- **Status:** Complete.

## WP8 - Integrate release setup and finish validation/documentation

- **Dependencies:** WP1, WP3-WP7.
- **Files/interfaces:** `zet/scripts/deploy_release.py`; shared setup from WP1; affected owners `Docs/COMPONENTS/NARRATIVE.md`, `Docs/CODE_MAP.md`, `Docs/DATA_MODEL.md`, `Docs/DEVELOPMENT.md`, `Docs/Testing.md`, and a short ADR plus its index. Update `Docs/ARCHITECTURE.md` or `Docs/INVARIANTS.md` only for changed lifecycle/publication contracts.
- **Work:** Prepare declared npm/browser tools in the staged release independently of test execution and retain them after validation. Keep FFmpeg/FFprobe host requirements explicit and fail export preflight usefully if absent. Validate the release-local path without the developer checkout. Record the tested commands, measured sample results, and remaining limits. Synchronize this plan and archive only after implementation meets acceptance criteria.
- **Acceptance:** Normal and skip-E2E staging paths both provide supported browser runtime setup. Browser preparation failure leaves the existing production release untouched. Export from an isolated staged copy works using its own locked modules and host tools. The complete existing fast suite passes and the final diff contains only authorized work.
- **Validation:** Disposable staging exercise using an isolated release copy and prepared deployment collaborators; do not deploy/restart production or invoke the live deployment script against its real root without authorization. Run one short export from that copy. Run `npm.cmd run test:e2e` serially with other worktrees, then `git diff --check` and review the full changed-file diff. Record exact observed outcomes.
- **Status:** Complete.

## Execution boundaries and handoff

- Read the current brief and source before each packet. Other edits may have landed since planning, especially the lyric compiler; preserve them and adjust the bounded implementation accordingly.
- Use one implementer. No packet authorizes subagents, external writes, production deployment, normal-library rendering, new permanent scenarios, or additional dependencies.
- Before Python commands, verify a Python 3 interpreter as required by AGENTS.md and reuse it. The discovered `python3.exe` path may be a Windows alias, so discovery alone is not verification.
- Create disposable validation scripts only when their packet is implemented. They are planned checks, not runnable files or observed successes today. Use the approved Test fixture or a temporary repository and generated media.
- Approval of the complete plan settles its design. Begin code changes only after Joe explicitly requests implementation. Keep the plan in completed records; authored-media performance and production staging remain unverified.
