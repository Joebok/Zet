# FLAC audio support

Support FLAC throughout Zet's existing audio workflows, and make it the preferred format where appropriate. Keep the choice of a default explicit so upload guidance, stored sources, playback, and export agree.

## In scope

- Inventory current audio entry points and consumers, then plan FLAC support across upload, storage, duration probing, playback, lyric timing, waveform editing, animation preview, standalone HTML, and MP4 export.
- Recommend FLAC for new source audio and preserve each uploaded file's original bytes and format. Continue accepting existing MP3 and PCM WAV soundtracks unchanged.
- Preserve existing lyric marks, soundtrack ownership, revision fencing, and universe isolation when adding a format.
- Keep the current 50 MiB upload limit. Joe's approximately 26 MiB Devil's Daughter FLAC fits this limit; no production file needs to be read for planning or fixture validation.

## Current evidence

The [code map](../../Docs/CODE_MAP.md#animation-soundtrack) identifies `StoryAnimationAudioService` as the soundtrack owner. Its [upload validation](../../zet/services/story_animation_audio_service.py) currently accepts MP3 and PCM WAV, retains immutable source bytes, and exposes pinned audio through the existing scoped endpoint.

The [dashboard](../../zet/web/static/narrative.js) filters uploads and displays MP3/WAV guidance. The [waveform view](../../zet/web/static/animation_lyrics_waveform.js) decodes soundtrack bytes in the browser. The [HTML compiler](../../zet/services/story_animation_html_compiler.py) embeds the pinned soundtrack, and the [MP4 worker](../../Scripts/render-story-animation-video.mjs) encodes output audio as AAC. Searches across product Python/JavaScript and pipeline scripts locate existing audio functionality in these animation paths; there is no separate audio creation or audio-only download feature to extend.

## Open questions

No product questions remain. Joe approved this plan and explicitly requested implementation. Device acceptance and representative resource measurements are verification work, not settled compatibility claims.

## Agreed default policy

FLAC is the recommended source format. Importing an MP3 or WAV will not convert it to FLAC or alter existing stored soundtracks. No saved-data migration is implied.

## Playback and export design for review

| Stage | Proposed format behavior |
| --- | --- |
| Upload and pinned source storage | Accept native `.flac`, label it `audio/flac`, and preserve its exact bytes/hash. Keep MP3/WAV support. |
| Dashboard playback, duration probe, lyrics, waveform | Decode the original FLAC with existing browser audio paths; verify both media-element and Web Audio decoding. |
| Animation preview and downloaded HTML | Embed the original FLAC using the existing data URL flow; retain lyrics, seek, speed, volume, and synchronization behavior. |
| MP4 download | Read the FLAC source through existing FFmpeg input handling and retain the current AAC delivery encoding. Do not change the original FLAC. |

The [browser codec guide](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Audio_codecs#flac_free_lossless_audio_codec) lists FLAC support across current major browsers. That is evidence for the proposed native path, not proof of Zet's media-element, Web Audio, seek, or embedded-data behavior. The project has desktop browser automation and an existing physical-iPad acceptance boundary; plan automated Chromium checks plus Safari/iPad acceptance, reporting any unavailable physical check explicitly. Do not claim browser emulation establishes physical iPad audio support.

Use a bounded native FLAC admission check in the audio service, based on [RFC 9639](https://www.rfc-editor.org/rfc/rfc9639.html#section-8). Recognize file content rather than trusting the filename or request MIME. Check the mandatory first STREAMINFO block, its fixed length and legal fields, metadata block boundaries and termination, and the presence of an audio frame header after metadata. Permit optional metadata such as comments, cover art, padding, and seek tables without rewriting it. Handle the format's legal unknown sample count rather than mistaking it for proof of an empty file.

This admission check validates structure, not every compressed frame or its checksum. Browser decoding and FFmpeg export retain responsibility for actual decode failures, with useful errors that include FLAC as a supported option. Reject clearly malformed metadata, header-only files, and detectable truncation before attachment. Do not write a new FLAC decoder or promise that metadata inspection proves every frame is playable.

The current upload service does not require FFmpeg. Preserve that boundary by using Python's standard library for admission. The existing video runtime continues to require its existing Node, Playwright, FFmpeg, and FFprobe tools for MP4. Reuse its existing source-copy and codec handling; no new upload runtime, dependency, or transcoding cache is needed.

### User-facing defaults and compatibility

- Update the soundtrack picker to include `.flac` and `audio/flac` alongside existing MP3/WAV choices. Treat MIME aliases from browsers as hints; the server uses content inspection and serves the canonical MIME.
- Use guidance such as: "FLAC recommended. MP3 and PCM WAV also supported, up to 50 MiB." Apply the same format list to upload failures and generated-player errors. File picker filter order alone cannot guarantee operating-system default selection.
- Keep MP4 output as H.264 with AAC audio using its current duration padding, volume, and frame-rate behavior. FLAC is the preferred source; this request does not add a separate FLAC audio export or change the established video preset.
- Keep original bytes, extension, filename metadata, content-derived asset ID, existing serialization version behavior, and source-scoped serving. No migration, new metadata schema, automatic conversion, or change to existing source identity is planned.
- Preserve duration probing, zero offset, short-audio silent tails, long-audio clipping, seek, speed, volume, and pause/resume. Lyric line IDs, integer timestamps, End verse marks, Clear marks from Next, Reset all marks, Undo, and transition anchors keep their current semantics.
- Keep native FLAC playback in the supported browser path. On an actual browser decode failure, keep the lyric draft and corrections and report the failure locally. No automatic lossy fallback is planned. Check actual decoding rather than relying only on `canPlayType`.

## Impact analysis

- Primary implementation owner: [`story_animation_audio_service.py`](../../zet/services/story_animation_audio_service.py), adding native FLAC structural validation and MIME/suffix selection without changing attachment policy.
- Presentation: [`narrative.js`](../../zet/web/static/narrative.js) picker and guidance; [`story_animation_html_compiler.py`](../../zet/services/story_animation_html_compiler.py) supported-format error messages. Change lyric or waveform modules only if a demonstrated FLAC-specific integration defect requires it.
- Verify unchanged consumers: [`narrative_router.py`](../../zet/web/narrative_router.py) bounded upload and scoped FileResponse; [`story_animation_service.py`](../../zet/services/story_animation_service.py) save/preview; lyric dialog and waveform; [`story_animation_video_service.py`](../../zet/services/story_animation_video_service.py), video runtime and render worker.
- Update affected knowledge during implementation: [Narrative soundtrack/lyrics](../../Docs/COMPONENTS/NARRATIVE.md), [source audio data model](../../Docs/DATA_MODEL.md#animation-soundtrack-version-3), [audio maintenance route](../../Docs/CODE_MAP.md#animation-soundtrack), and [observed testing evidence](../../Docs/Testing.md). Preserve source ownership and invariants; a new ADR is needed only if a durable contract change emerges beyond adding the format.

## Luna sized implementation packets

Execute sequentially with one agent. Each packet is a bounded implementation responsibility.

### WP1 - Admit and pin FLAC originals

- Dependencies: none.
- Files/interfaces: `StoryAnimationAudioService.update` and a private structural validation helper in the same service file. Inspect the existing soundtrack router boundary; no route change is expected.
- Work: add bounded native FLAC recognition/metadata checks, choose `audio/flac` and `.flac`, and update service format errors. Keep the 50 MiB limit, byte preservation, locking, revision fencing, and attachment/detachment behavior.
- Acceptance: generated FLAC uploads and downloads through the existing scoped API with the same SHA-256 and exact bytes. Wrong extensions do not override valid content; fake magic/header-only and malformed metadata fail without document mutation. Existing MP3 and WAV still attach unchanged. Stale revisions and foreign-universe requests retain their protections.
- Validation: disposable service/API checks in the isolated fast fixture, with generated FLAC and a few malformed byte variants; verify response MIME, persisted metadata, revision and hash. Compile the changed Python file using the verified Python 3 runtime.
- Status: complete.

### WP2 - Recommend FLAC and exercise lyric editing

- Dependencies: WP1.
- Files/interfaces: `narrative.js` picker/guidance; lyric dialog and waveform only where necessary for an observed integration defect.
- Work: show FLAC as the recommendation while retaining MP3/WAV. Update upload guidance and format errors consistently. Exercise the real upload UI, duration probe, playback, and decoded waveform with the pinned FLAC URL.
- Acceptance: a user uploads FLAC, sees the correct duration and waveform, seeks/zooms, places and drags line/verse markers, clears/resets/undoes, then saves and reopens exact marks. Numeric correction and Cancel remain usable on a waveform failure. Replacing a soundtrack keeps the existing timing/source-difference policy.
- Validation: disposable browser journey against the real isolated Narrative API, with a generated stereo song-length FLAC and one higher-resolution short fixture. Inspect one populated screenshot. Use module syntax checks for changed JavaScript.
- Status: complete.

### WP3 - Verify preview, HTML, and MP4 from FLAC

- Dependencies: WP1 and WP2.
- Files/interfaces: HTML compiler error copy; existing animation compiler, video service/runtime, and `Scripts/render-story-animation-video.mjs` as verification targets. Change their format handling only if a focused check exposes an actual failure.
- Work: compile an actual fixture animation using the FLAC source; verify embedded MIME and source bytes, preview timing, and downloaded HTML offline playback. Export a short production-path MP4 from the same fixture using existing tools. Preserve source bytes and attempt/revision fencing.
- Acceptance: preview and offline HTML decode the FLAC and retain lyric timing across a seek. A representative stable-ID transition anchor resolves after a lyric edit. MP4 contains expected H.264 video and AAC audio with correct duration and non-silent content; the original FLAC remains unchanged. Missing/failed export tools produce useful errors without blocking upload or lyric editing.
- Validation: disposable production-service/compiler/worker checks, headless Chromium player checks, FFprobe stream metadata, and full FFmpeg decode. Check one shorter-audio silent tail and one clipped audio endpoint using short generated fixtures. Existing maintained animation E2E remains unchanged.
- Status: complete.

### WP4 - Record compatibility, regression results, and documentation

- Dependencies: WP3.
- Files/interfaces: affected knowledge documents named above and this plan; no permanent scenario or new testing dependency.
- Work: run the existing focused animation regression after the final code change. Check one existing MP3 and PCM WAV path still works; verify just-over-50-MiB rejection. Record FLAC media-element and Web Audio results separately. Attempt supported Safari/iPad acceptance when that environment is available; otherwise identify the exact unverified device boundary. Record generated song-length waveform preparation time and memory considerations without claiming a 50 MiB compressed cap bounds decoded memory.
- Acceptance: current workflows remain usable, no stored creative data is migrated, documentation recommends FLAC consistently, and validation limits are explicit. Review the complete diff for unrelated changes. Archive this plan only after implementation and observed checks are recorded.
- Validation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`; disposable checks from WP1-WP3; syntax checks; `git diff --check`; final source/diff review.
- Status: complete.

## Validation boundaries and commands

Use the [approved isolated fast fixture](../../Docs/Testing.md), Test universe, and existing locked Playwright tools. Keep generated media, temporary checks, browser evidence, and command logs under ignored `test-results/flac-audio/`. Use prepared creative fixtures; do not start the normal library or live model/render services. Local FFmpeg video encoding of disposable inputs is in scope for implementation validation.

The existing maintained animation scenario covers pinned sources, revision fencing, saved camera/text timing, and HTML embedding. It does not establish FLAC support. The disposable journey must use the actual soundtrack API and production preview/export path rather than only a mocked Save callback. Do not expand permanent test coverage without approval.

For changed JavaScript, use `Get-Content -Raw <changed-file> | node --input-type=module --check`. Verify the Python 3 interpreter before using a fallback and set `ZET_TEST_PYTHON` consistently for the existing E2E runner. Disposable harness commands must be recorded when created; do not invent results from future commands.

## Risks and acceptance limits

- Native browser decoding can differ by browser, file parameters, and delivery form. Test the scoped audio URL, waveform array buffer, and embedded data URL individually. Physical Safari/iPad behavior cannot be inferred from Chromium automation.
- A compressed FLAC can expand substantially in memory. Keep the current waveform lifetime/cleanup rules and measure representative generated audio; any need for a new proxy, cache, dependency, or stricter admission limit is a plan deviation to resolve before adding it.
- Metadata acceptance is not full frame validation. Report decode failures clearly and preserve draft marks and source bytes. Avoid a broad custom codec implementation.
- The local capability probe below is narrow evidence, not proof that all FLAC files, the live dashboard, or the complete MP4 pipeline already work.

## Planning constraints

- This is a fresh plan, separate from the completed waveform feature. No implementation is authorized by this planning request.
- Use one agent and the repository's local plan convention. After the design is settled, break implementation into Luna sized work packets with files, dependencies, acceptance checks, and validation commands.
- Prefer existing media tools and declared dependencies. New dependencies and permanent test scenarios require Joe's approval.
- Preserve existing creative files and saved source bytes; any migration or conversion policy must be an explicit decision.

## Validation evidence

Read-only searches across `zet` and `Scripts` found current product audio behavior in the animation soundtrack, lyric/waveform, HTML compiler, and MP4 pipeline. Inspected dependency declarations, video worker/runtime, source-copy path, and current iPad support guidance. Confirmed FFmpeg and FFprobe are discoverable locally.

A disposable planning probe generated a one-second mono FLAC with existing FFmpeg. `node test-results/flac-planning/probe.mjs` passed Chromium Web Audio decoding, media-element data URL duration (1 second), and seeking to 0.5 seconds. FFmpeg converted that file to AAC; FFprobe reported AAC and 1 second. These checks did not modify or exercise Zet upload, lyric persistence, production video export, Safari, or any normal-library file. Evidence remains under ignored `test-results/flac-planning/`. No application code was changed.

## Decisions and next step

- Joe chose recommending FLAC while preserving all original uploads.
- Joe chose keeping the existing 50 MiB cap; the approximately 26 MiB example fits it.
- The implementation plan uses native browser decoding and current AAC video delivery, adding no production dependency or conversion policy.
- Joe approved the plan and authorized implementation; all four implementation packets are complete with validation limits recorded below.

## Final results

Implemented FLAC structural admission and canonical MIME/suffix handling in the
audio service; picker/default guidance in narrative.js; and player error copy
in the HTML compiler. Existing browser and MP4 pipelines handle FLAC unchanged.
Updated Narrative, code map, audio data model and testing evidence. No migration,
new runtime dependency, transcoding cache, or permanent test was added.

Observed validation and exact disposable commands are recorded in
[Testing](../../Docs/Testing.md#flac-audio-support-2026-12-05). The focused maintained
scenario passed (7.6 seconds), and the disposable production API/player/MP4
journey passed (18.9 seconds). Service checks, FLAC waveform editing, high-resolution
decoding, syntax, full exported-video decode, non-silent audio and whitespace
checks passed. A player screenshot was inspected. The one-second source also
verified the existing padded output tail to 2.4 seconds.

Unverified: physical Safari/iPad, peak decoded memory, a separate FLAC transition-sync
retiming case, long-source endpoint clipping, and runtime-tool failure paths.
No real creative files were accessed. Evidence is under ignored
`test-results/flac-audio/`.
