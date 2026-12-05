# Soundtrack replacement
Status: complete (local implementation and validation; deployment and existing-data cleanup pending approval)
Related issue/specification: user report for Moonsea story 57fbe9169add50db9257fd99e6a22412.

## Goal and current behavior
Lyrics and duration probes reuse a mutable soundtrack URL. The saved story points
to v7 FLAC, including its lyric track, but retains an unused 11,874,284-byte v6 MP3.
`StoryAnimationAudioService.update` retains all replaced/detached blobs by design.
Preview and HTML embed current bytes; video preparation copies its own soundtrack.

## Desired behavior and constraints
Replacement immediately updates Lyrics, waveform, duration and preview sources.
Explicit future replacement/removal cleans only obsolete animation-owned audio,
after committing the new attachment. Preserve lyric timing/provenance, images,
exported files and unrelated files. Do not clean the normal library or deploy
without approval. No dependencies or permanent test scenarios.

## Impact analysis
Owners: audio service, Narrative soundtrack GET, narrative.js animation workspace.
Documentation: Narrative component, audio data model, code map, ADR 0058 follow-up.
Serialized audio format and version remain compatible; obsolete metadata is pruned
only by explicit soundtrack mutations. Failed cleanup must be visible and retryable.

## Implementation steps
### WP1 - Playback identity
- Dependencies: none.
- Files: zet/web/static/narrative.js, zet/web/narrative_router.py,
  zet/services/story_animation_audio_service.py.
- Work: share asset-keyed playback URL, reject mismatched requested assets,
  prevent HTTP caching and dispose stale metadata probes.
- Acceptance: opening Lyrics after replacement uses the new bytes without reload.
- Validation: isolated disposable browser/transport check and JavaScript syntax.
- Status: complete.

### WP2 - Obsolete audio lifetime
- Dependencies: WP1.
- Files: audio service and workspace feedback; affected knowledge documents.
- Work: commit attachment first, clean only canonical obsolete audio entries,
  preserve failed cleanup entries for retry and surface a warning.
- Acceptance: replacement/removal releases obsolete bytes; failed/stale uploads
  preserve the current track; lyric provenance does not retain obsolete bytes.
- Validation: disposable private-storage mutation/failure checks.
- Status: complete.

### WP3 - Integration and knowledge
- Dependencies: WP1, WP2.
- Files: affected Docs and this plan.
- Acceptance: existing animation scenario passes, final diff is scoped, no normal
  library writes, deployment or permanent tests.
- Validation: npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs;
  git diff --check; record disposable checks and archive plan.
- Status: complete.

## Risks and decisions
Deletion requires canonical animation-local audio names and confinement checks.
Export preparation and HTML audio resolution also need the existing repository
lock while capturing bytes, so replacement cannot remove a source mid-capture.
Files: story_animation_service.py and story_animation_video_service.py. This is
a required dependency of WP2; export workers keep their independent copies.
Windows may hold a file open; warn and retain metadata for retry on the next
explicit soundtrack action. Reads never perform cleanup. Existing MP3 cleanup
requires Joe's approval. No live AI/render calls are needed.

## Validation and final results
- Existing animation E2E passed before and after integration.
- Final focused command: `npm.cmd run test:e2e -- workflow-disposable-soundtrack.spec.mjs workflow-narrative-animation.spec.mjs`:
  2 passed in 9.9 seconds. The disposable scenario was then removed.
- Browser/API checks: prime MP3 playback, replace with FLAC without refresh,
  assert current asset URL/duration/waveform, exact stored FLAC bytes, range 206,
  no-store and MIME, stale asset 400, exact HTML-embedded FLAC, obsolete MP3
  deletion, detach deletion and no-track 404.
- Disposable Python checks passed: stale/invalid upload and commit-failure
  preservation, blocked unlink warning and retry, canonical path protection,
  lyric provenance preservation and independent MP4 soundtrack copies.
- Initial disposable browser run used streaming FLAC with unknown sample count,
  so its duration assertion saw Infinity. Regenerated a seekable FLAC fixture;
  the subsequent focused and final combined checks passed. No product workaround.
- Python AST parsing, JavaScript module syntax and `git diff --check` passed.
- Final diff reviewed; no permanent tests, dependencies, normal-library changes,
  live AI/render calls or deployment. The full 20-scenario suite was not run.
- Updated soundtrack service, export snapshot locking, scoped route, workspace
  playback and the owning Narrative/data-model/code-map/decision documentation.

## Existing-data cleanup manifest (requires approval)
Animation: `Moonsea/NarrativeStories/57fbe9169add50db9257fd99e6a22412/animations/b097849e900f4960ac33ea396858290e`.

- Remove only `E:/Zet/Zet_Library_v5/Moonsea/NarrativeStories/57fbe9169add50db9257fd99e6a22412/animations/b097849e900f4960ac33ea396858290e/audio-0a1b7c80b965cd30ec44a3514f822c9d76b7aa4f7ca1f316198b3d9cbcfdcac6.mp3`
  (The Devils Daughter v6.mp3, 11,874,284 bytes) and its obsolete `audio_assets`
  entry in that animation's `spec.json`.
- Preserve current FLAC asset
  `a0ee3e7f03284ddacd1b04b05bea83c2c2c6d7d7239a6ed237f3bc382fd3e8fc`,
  current audio/lyrics, images and exports. Recheck current attachment and
  provenance immediately before any approved cleanup.
- Production deployment and this existing creative-data deletion remain pending.
