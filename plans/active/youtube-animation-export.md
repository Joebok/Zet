# Animation video export for YouTube

Create a Zet capability that exports an existing Zet animation as a video file suitable for uploading to YouTube.

## In scope

- Export an existing Zet animation as authored, using its saved content and timeline.
- Support 1080p output at a fixed 30 frames per second in the first version.
- Keep one finished MP4 per animation workspace, available for later download.
- When an MP4 already exists, show a confirmation dialog with Cancel, Download existing MP4, and Export and replace actions. Joe preserves versions outside Zet when needed; Zet does not need an export history manager.
- Ground the design in Zet's current services, interfaces, and approved validation once the intended workflow is clear.
- Break the implementation plan into Luna sized work packets with named files, dependencies, acceptance checks, and validation.

## Current behavior

- The Animation workspace provides Save, Preview, and Download HTML in [narrative.js](../../zet/web/static/narrative.js). Preview and HTML download save pending edits through the revision-checked path.
- [StoryAnimationService.html](../../zet/services/story_animation_service.py) resolves pinned image and text assets, validates enabled lyric timing, and passes the resolved animation and pinned soundtrack to the HTML compiler.
- [The HTML compiler](../../zet/services/story_animation_html_compiler.py) renders the animation on a browser canvas, including camera motion, transitions, lettering, and lyrics. The scoped [Narrative router](../../zet/web/narrative_router.py) exposes its HTML output.
- The player uses browser animation callbacks and elapsed time rather than a saved fixed frame rate. A video export therefore needs an explicit frame rate and rendering at fixed timestamps.
- Soundtrack playback uses saved volume. A short soundtrack leaves a silent visual tail; a long soundtrack stops at the visual endpoint. See [Narrative soundtrack documentation](../../Docs/COMPONENTS/NARRATIVE.md#animation-soundtrack-2026-12-01).
- The HTML compiler has an existing local modification from other work. Preserve that work and inspect its current contract again before finalizing implementation packets.
- Local tool inspection confirmed FFmpeg exposes `libx264` and AAC encoders; FFprobe reports version 9.0.1. Node can resolve the declared Playwright package, and its Chromium executable exists. No rendering or browser launch was performed. Zet declares Playwright as a development dependency in [package.json](../../package.json); deployment availability still needs verification because a development dependency does not establish a supported production rendering runtime.
- The maintained [animation scenario](../../tests/e2e/workflow-narrative-animation.spec.mjs) covers pinned lettered assets, timed edits, revision fencing, and HTML export. It does not establish video rendering or audio/video synchronization; use disposable isolated checks for those gaps unless permanent coverage is approved.

## Proposed approach

- Add video export to the existing Animation workspace and reuse the saved animation's rendering rules, including soundtrack and enabled lyrics.
- Offer a simple 1080p, 30 fps YouTube export preset.
- Produce a 1920 by 1080 video. Proposed handling for a saved animation with another aspect ratio is to fit its full canvas inside that frame with black bars, without stretching or cropping. This framing choice remains open.
- Use MP4 with H.264 video and AAC-LC audio when a soundtrack is present, subject to implementation feasibility. These formats follow [YouTube's recommended upload settings](https://support.google.com/youtube/answer/1722171), checked on 2026-12-04. This is a proposal, not an approved dependency choice.
- Save pending animation edits, freeze the export inputs, render frames at fixed timestamps, and encode the result locally. Keep the current browser drawing rules as the visual authority to avoid recreating camera, transition, lettering, and lyric behavior in another renderer.
- Run export work in the background on the Zet machine, show progress and a Cancel action, and allow navigation away while it runs.

## Single stored MP4 and replacement

**One stored video.** Each animation workspace exposes one completed MP4. It does not accumulate finished versions or provide version management.

**Explicit replacement confirmation.** If a completed MP4 exists when export is requested, offer Cancel, Download existing MP4, and Export and replace. Cancel closes the dialog without starting an export. Download serves the existing file and leaves the dialog open so Joe can choose whether to proceed. Export and replace starts a new export.

**Safe publication, proposed.** Keep the existing MP4 available while rendering into a temporary attempt location. Replace the stored MP4 only after successful encoding and validation. Failure or cancellation preserves the existing MP4. Remove temporary attempt files after their worker exits; temporary files are not retained export versions.

**Concurrent requests, proposed.** Bind confirmation to the completed file's identity and validate it on the server before accepting replacement. Reject stale confirmation if another export changed that file. Permit only one active attempt per animation and fence late completion from cancelled or obsolete workers. A running attempt uses frozen inputs so later animation edits cannot change its result.

## Open questions

- Should all exports be 1920 by 1080 with padding for other saved aspect ratios, or should output dimensions follow the saved aspect ratio?
- Confirm the proposed background progress, cancellation, failure, and replacement publication behavior during design review.

## Planning constraints

- Planning only. Implementation requires a separate request after the plan is accepted.
- Follow the repository's architecture, creative-data protection, and testing boundaries.
- New permanent tests, dependencies, external writes, and material scope expansion require approval.
- Inspect relevant documentation, authoritative code, and existing tests before specifying implementation files or claiming current behavior.
