# Animation soundtrack
Status: complete

## Goal and current behavior
Implement the approved single-track soundtrack plan. Existing version-2 silent
animations use pinned images and a canvas HTML player. No model calls or new dependencies.

## Impact and constraints
Owners: story_animation model/service/compiler, focused audio service, Narrative
router/controller. Documentation: Narrative, DATA_MODEL, CODE_MAP and a new ADR.
Preserve universe isolation, pinned sources, revision fencing and existing timelines.
No permanent tests, live library writes, deployment, audio editing or multiple tracks.

## Work packets
1. WP1: model/service version-3 optional audio contract; depends on none.
   Accept version 2 unchanged and reject invalid audio. Validate with disposable probes.
2. WP2: focused audio storage service and thin transport; depends on WP1.
   Accept bounded MP3/WAV uploads, revision-fenced replacement/detach and pinned copies.
   Validate invalid input, conflicts and isolation with temporary storage.
3. WP3: HTML compiler synchronization and embedded export; depends on WP2.
   Coordinate all playback controls, buffering and silent tails. Validate disposable browser playback.
4. WP4: existing workspace upload/replace/remove, volume and duration comparison;
   depends on WP2/3. Preserve pending edits; validate isolated browser controls.
5. WP5: documentation and regression checks; depends on all packets.
   Run existing Narrative animation E2E, syntax checks and git diff --check.

## Playback decisions
Visual duration remains authoritative. Audio drives time while active; a short
track hands off to a silent clock and a long track stops at the visual endpoint.
Offset is zero. Version 2 is not migrated on read. Soundtrack bytes are embedded
only for export/preview, not in ordinary metadata responses.

## Progress
WP1-WP5 complete. Audio remains an optional compiler input rather than adding
binary media to ResolvedAnimation; ordinary animation reads retain only metadata.
Focused audio behavior lives in StoryAnimationAudioService, called through the
existing animation service boundary, without extra ZetApp wiring.

## Observed validation
- Existing Narrative animation E2E: 1 passed (15.5s).
- Disposable isolated transport/workspace E2E: final run 1 passed (12.0s).
  Covers pinned WAV upload/download, stale revision rejection, embedded HTML,
  duration display, volume save, UI replacement and detach. Source removed afterward.
- Disposable temporary-store probes passed: version 2/3, invalid uploads,
  pinned bytes, stale revisions, scope rejection and detach.
- Headless Chromium standalone HTML checks passed with generated silent WAV:
  audio clock agreement, pause, seek, silent tail, long-track clipping, restart,
  speed, loop and rejected-play error state.
- The first playback probe found end-event time regression after seeking into a
  silent tail; fixed and rerun successfully. One UI probe needed a narrower test
  locator; no application fix was required for that test failure.
- Python AST parsing, node --check and git diff --check passed.

## Limits
No production deployment or normal-library writes. No permanent test expansion,
new dependencies or live AI calls. Generated WAV checks do not establish audible
quality, actual finished-song cue alignment, real MP3 decoding or physical-device
playback. Buffering follows audio currentTime by construction; no network-stall
simulation was performed. Retained soundtrack blobs are not garbage-collected.

