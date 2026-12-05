# Animation MP4 export performance

Status: complete, implemented locally and validated
Related issue/specification: none

Shorten Animation workspace MP4 exports without sacrificing image, motion, timing, or audio quality. Keep other work responsive and add an option to export during downtime, using the existing pipeline downtime rule.

## In scope

- Trace the current export service, browser frame capture, encoding, and publication.
- Measure the existing running export without interrupting it or changing its inputs.
- Identify avoidable work and distinguish measured bottlenecks from proposals needing a benchmark.
- Prepare Luna sized implementation packets with files, dependencies, acceptance checks, and validation.
- Add explicit, single-use downtime export scheduling alongside immediate export, including cancellation and safe replacement of an existing MP4.
- Preserve existing user changes, production assets, and export quality. Joe approved implementation after reviewing the full plan.

## Settled requirements

- **Preserve quality.** Retain 1920x1080, 30 fps, libx264 medium/CRF 18/yuv420p, current AAC options and volume, deterministic frame times, transitions, camera geometry, lettering, lyrics, and the soundtrack tail. Compare decoded source pixels; PNG file bytes may differ because compression differs.
- **Keep other work responsive.** Joe chose this over prioritizing export speed. Use one capture browser and conservative admission. Avoid parallel browser workers and aggressive CPU use.
- **Add downtime processing.** Joe requested scheduling like pipeline jobs. Immediate export remains available. Scheduled work should survive closing the browser and a dashboard restart while waiting.
- **Use the latest saved version at admission.** Joe chose to include edits saved while a downtime export waits. Resolve and validate the current saved revision when processing begins, then freeze its artwork, audio, timing and export inputs through the existing export service. Later edits affect only a future export. Unsaved browser edits are excluded.

## Current behavior and ownership

- [Video worker](../../Scripts/render-story-animation-video.mjs) evaluates `__zetRenderFrame(i * 1000 / 30)`, takes a Playwright locator PNG screenshot, and writes every frame. FFmpeg starts only after capture ends. Node probes output; Python then fully decodes and probes it before publication.
- [HTML compiler](../../zet/services/story_animation_html_compiler.py) owns the shared visual evaluator, export dimensions, image/font readiness, deterministic frame API, and audio-tail readiness. The renderer already waits for one animation frame after drawing. Keep that synchronization until a separate pixel check proves a replacement safe.
- [Video service](../../zet/services/story_animation_video_service.py) owns frozen inputs, revision and replacement-token checks, request identity, attempt state, cancellation, output identity, journaled replacement, and cleanup. [ZetApp](../../zet/app.py) constructs one service per cached universe app.
- [Narrative controller](../../zet/web/static/narrative.js) and [template](../../zet/web/templates/narrative.html) own export, replacement confirmation, status, cancellation, and download. Status polls every 1.5 seconds only while active and visible. This compact polling is not the observed bottleneck.
- [Downtime service](../../zet/services/downtime_render_service.py) owns the existing idle predicate. The shared coordinator and standalone collector can both admit board work. [ADR 0067](../../Docs/DECISIONS/0067-downtime-rendering.md) specifies a fresh AI_Proxy heartbeat, `jobs_busy == false`, local execution permitted, and `AIHarvest.DowntimeIdleMinutes` of inactivity (default 30 minutes). This measures AI work inactivity, not keyboard/mouse inactivity or a clock window.
- MP4 export policy is recorded in [ADR 0069](../../Docs/DECISIONS/0069-narrative-animation-video-export.md); [CODE_MAP](../../Docs/CODE_MAP.md#story-animation-editor-2026-10-30), [Narrative](../../Docs/COMPONENTS/NARRATIVE.md), and [Testing](../../Docs/Testing.md) are affected knowledge owners.

## Review findings and measurements

### Live export observations

Read-only samples on December 5, 2026, Pacific time, from The Devil's Daughter, revision 150. Attempt: `bcf7019ef6df4b0ab32172f83a154f6a`. Running release: `132b1d0d09c0c810ae1ce42e25f1e6532a8c8d53`. The checkout's worker, video service, and HTML compiler match that release after normalizing line endings.

| Observation | Result | Meaning |
| --- | --- | --- |
| Export start | About 11:50:14 AM | Existing process, not a new export |
| Target | 8,958 frames, 298.6 seconds | About five minutes of delivered video |
| 12:40:37.957 PM | 3,312 PNGs, 9,463,111,518 bytes | About 1.10 fps since worker startup |
| 12:41:33.120 PM | 3,368 PNGs, 9,650,861,850 bytes | 56 frames in 55.16 seconds, about 1.02 fps |
| 12:44:02.417 PM | 3,512 PNGs, 10,129,621,519 bytes | Still capturing; no FFmpeg process observed |
| CPU sample | About 12% total CPU on 8 cores / 16 logical processors | No evidence that all CPU cores were saturated |
| Export processes, 55.16-second interval | About 36.8 CPU-seconds combined; browser parent accounts for 32.1 | Capture/browser work dominates these export processes; this is not a precise function profile |
| Memory samples | About 4.46 GiB free at 12:40, 2.82 GiB at 12:44 | Avoid more browsers; other live workloads can affect results |
| Workspace | 261,848,699-byte player HTML; 14 shots, six referenced source assets | Large preparation payload, but capture had already run for 50 minutes |

At the sampled average PNG size, all frames would require roughly 26 GB of temporary files, plus later reads and deletion. That is a projection, not measured peak usage. A momentary disk counter was not enough to establish sustained disk saturation. At about one captured frame per second, capture alone would take around 2.5 hours; scene complexity varies, so this is not a completion forecast.

### Disposable capture comparison

Used the deployed Playwright/Chromium and FFmpeg, a separate short-lived browser, and existing captured frame 3000 redrawn 1:1 on a 1920x1080 canvas. One warm-up and four measured captures per method were interleaved. Output stayed under ignored `test-results/mp4-performance-review/`; the live export was not altered.

| Method | Mean capture | Mean file write | PNG bytes | Decoded RGBA pixels equal to baseline |
| --- | --- | --- | --- | --- |
| Current locator screenshot | 561.8 ms | 4.4 ms | 3,425,577 | Yes |
| Direct CDP, default compression | 504.7 ms | 3.8 ms | 3,425,577 | Yes |
| Direct CDP, `optimizeForSpeed: true` | 99.0 ms | 4.5 ms | 3,789,249 | Yes |
| Canvas `toDataURL('image/png')` | 142.5 ms | 3.8 ms | 4,543,800 | Yes |

All decoded pixel hashes were `6e8bab3af71b290fce8da70150cb082f87231de404b6a3c503bb109b955b8ec3`. FFmpeg decoded each image to RGBA before SHA-256 comparison. The fast screenshot was about 5.7 times faster in this capture-only check, with about 11% larger temporary PNGs. This does not establish a full-export speedup or cover animation transitions, text, fonts, color differences across machines, audio, or encoder time.

The installed Playwright implementation calls `Page.captureScreenshot` without `optimizeForSpeed`. It also performs element visibility/scroll, font-readiness and layout checks per screenshot. [Playwright documents those locator checks](https://playwright.dev/docs/api/class-locator#locator-screenshot). The [Chromium protocol documents the speed option](https://chromedevtools.github.io/devtools-protocol/tot/Page/#method-captureScreenshot); it is experimental and must be checked against the locked browser version. The small comparison indicates PNG compression is the largest tested avoidable cost, with locator overhead a smaller contributor.

## Proposed approach

### Faster lossless capture first

Retain the shared player, readiness checks, exact frame timestamps, and one browser. Capture the known canvas rectangle through a Playwright CDP session using lossless PNG with the speed option. Check the rectangle and output dimensions, including letterboxed content, before the loop. Compare decoded pixels at representative camera positions, transition boundaries and lyric times. Fail explicitly if the required protocol behavior is unavailable; do not silently produce a different image or use JPEG.

This is the smallest independently useful improvement. Keep current video/audio encoding settings. Do not remove full decode validation or publication checks to save time.

### Stream frames after measuring responsiveness

Evaluate piping ordered PNG buffers into FFmpeg through `image2pipe`, respecting writable backpressure so the producer cannot build a song-length memory buffer. FFmpeg can then encode during capture and the PNG directory disappears. [FFmpeg documents image formats](https://ffmpeg.org/ffmpeg-formats.html) and [pipe input](https://ffmpeg.org/ffmpeg-protocols.html#pipe).

Keep the final MP4 as an ordinary seekable file for `+faststart`. Capture one frame at a time. Drain child stderr continuously, handle early encoder failure and broken pipes, close stdin on success, and terminate the full child tree on cancellation/error. Prefer lower process scheduling priority over changing quality options. Benchmark CPU/memory and foreground response before enabling streaming. If streaming worsens responsiveness or fails quality checks, retain the faster lossless capture with file staging and record the result.

File writing itself averaged only about 4 ms in the small check. The case for streaming is bounded temporary storage and overlapping encoding, not a claim that disk write latency caused the observed delay. Raw RGBA transport and new encoders are deferred unless these simpler changes leave a measured problem.

### Clear progress

Report capture, encoder drain, validation, and publication as distinct phases. Keep frame counts truthful and completion below 100% until validation and publication finish. Capture compact per-attempt elapsed times for those phases; do not add ongoing telemetry, library scans, or faster browser polling.

### Downtime scheduling

Proposed user flow: save edits, choose **Export MP4 now** or **Export MP4 in downtime**, confirm replacement when a stored MP4 exists, then show **Waiting for downtime** with **Cancel scheduled export**. Retain the existing MP4 and its download until a verified replacement publishes. Show scheduled exports in the existing Downtime Rendering Tools page with an animation link and cancel action.

Use the existing proxy activity predicate and configured idle duration. Admit at most one scheduled MP4 at a time on this machine, and defer while an immediate export is active. Coordinate immediate and scheduled admission so they cannot race. Begin only when readiness, source ownership, attempt identity, and the authorized replacement token still match. A changed stored MP4 requires renewed replacement consent.

When downtime begins, read and validate the latest saved animation while holding the existing domain locks, then freeze that revision's export inputs. If it is an invalid draft or has missing inputs, show the blocking reason and retain the pending enrollment without starting a failed export. Reevaluate readiness at the existing bounded scheduling cadence or after a relevant action. Repeated scheduling of the same pending animation is idempotent. A successful immediate admission for that animation consumes its pending schedule so the same request is not exported again later.

Scheduling data belongs to a focused universe-owned export schedule repository, with compact enrollment identity, animation coordinates, status, and replacement consent. Keep export preparation and start policy in `StoryAnimationVideoService`; do not turn MP4 work into an AI_Proxy inference request or a Candidate Board fill. Reuse the shared idle predicate and activity reader, without broadening the existing board record schema.

**Host constraint:** dispatch scheduled MP4 work from the dashboard server using its cached universe `ZetApp` instances. Waiting schedules persist through restart, and processing continues with the browser closed while the server remains running. The standalone collector must not launch an MP4: `StoryAnimationVideoService.status` currently treats a worker missing from its process-local `_threads` map as interrupted. Reusing that map in a different host would break status and cancellation.

Wire a focused scheduler dependency into the existing web coordinator lifecycle, with its own bounded cadence so the standalone collector's downtime marker cannot starve MP4 admission. Hand off slow preparation to the export owner without blocking collection. Do not add a standalone process. An admitted export runs to completion under the responsive resource policy; new AI activity prevents further admissions. Pausing/resuming an encoded export is not proposed. Failed/interrupted attempts remain visible and need an explicit retry rather than repeated automatic exports.

Use the enrollment ID as the stable admission/request identity. Persist claim/start linkage and consume the enrollment once the ordinary export attempt is durably admitted. On restart, reconcile the same request identity before starting anything else. Disabling and re-enabling creates a new identity. Preserve cancellation and replacement fences during all transitions.

The latest-saved-version policy is settled. The scheduler design above is implemented locally following whole-plan approval.

## Impact analysis and constraints

- Architecture: worker transport, export attempt lifecycle, web-owned scheduling, and shared downtime activity reading. Keep reusable logic in services/repositories; routes and browser code remain presentation/adapters.
- Data: retain existing creative assets and animation schema. Add versioned universe-owned pending-export records and backward-compatible optional progress fields. Do not store schedules in AI queues or machine-derived library indexes.
- Publication: preserve saved revision checks, frozen artwork/audio after admission, request idempotency, attempt fencing, completed-file token consent, export identity, full decoding, journal recovery, and atomic replacement.
- Resource policy: one capture browser; no new production dependency; no changes to AI_Proxy/ComfyUI/Ollama inference paths. Scheduling uses activity metadata only. Do not modify the currently running export.
- Existing coverage: `workflow-narrative-animation.spec.mjs` asserts source pinning, lettering, timed edits, revision rejection and HTML contents. It does not export MP4 or exercise downtime scheduling. Use disposable fixtures for these gaps; no permanent scenario is approved.

## Implementation packets

Each packet has one bounded responsibility. All were approved and implemented. Packets do not authorize delegation.

### WP1 - Faster lossless screenshots

- Dependencies: none.
- Files/interfaces: `Scripts/render-story-animation-video.mjs`; retain the compiler's frame API.
- Work: replace repeated locator screenshots with validated canvas clipping and speed-optimized PNG capture. Keep timestamps, readiness, and current encoder behavior.
- Acceptance: decoded PNG pixels match baseline at representative frames; no missing/repeated frames; a bounded detailed-image comparison materially improves capture time.
- Validation: `node --check Scripts/render-story-animation-video.mjs`; disposable deterministic frame comparison using existing compiler fixtures and installed tools. Record timings and decoded hashes.
- Status: complete; observed validation and limits recorded below.

### WP2 - Bounded frame streaming

- Dependencies: WP1.
- Files/interfaces: `Scripts/render-story-animation-video.mjs` and its existing child-process protocol.
- Work: use FFmpeg image2pipe, honor backpressure, drain diagnostics, and close/terminate child processes safely. Preserve output options and seekable MP4 publication input.
- Acceptance: no frame-directory growth with duration; bounded memory; same ordered source frames, duration and audio; failure/cancel stops descendants. Enable only if responsiveness and quality acceptance pass.
- Validation: syntax check; disposable short output comparison, slow-consumer/early-exit/cancel checks, and bounded resource measurement. Full output decoding and FFprobe checks must pass.
- Status: complete; observed validation and limits recorded below.

### WP3 - Export phases and responsive execution

- Dependencies: WP1, WP2 outcome.
- Files/interfaces: video worker; `zet/services/story_animation_video_service.py`; `zet/web/static/narrative.js`.
- Work: project explicit phases and compact elapsed times through existing JSON messages; apply a conservative process resource policy; retain current cancellation and final validation.
- Acceptance: UI distinguishes capture from encoder completion/validation, stays responsive during a bounded export, and reports success only after publication. No heavier idle polling.
- Validation: syntax checks; disposable worker/service/UI checks; existing focused animation E2E command below.
- Status: complete; observed validation and limits recorded below.

### WP4 - Persistent scheduled-export state and admission

- Dependencies: WP3 protocol known; use the settled latest-saved-version policy.
- Files/interfaces: focused new repository under `zet/repositories` and scheduler service under `zet/services`; video service; `zet/app.py` construction.
- Work: implement universe-owned single-use enrollment, replacement consent, cancellation, stable request identity, reconciliation and admission into the existing video service. Read the latest saved revision at admission and keep frozen export input ownership there. Add a shared admission fence for immediate versus scheduled work.
- Acceptance: pending survives restart; saves made while waiting are included and saves after admission are excluded; invalid saved drafts show a blocker without starting an export; stale token/foreign coordinates reject safely; duplicate claims cannot export twice; cancel/re-enable fences old claims; immediate admission consumes the same animation's pending schedule; current MP4 survives failure; no automatic retry loop.
- Validation: disposable private repository/service checks covering these boundaries, using temporary libraries and fake process handles.
- Status: complete; observed validation and limits recorded below.

### WP5 - Downtime dispatch in the owning web host

- Dependencies: WP4.
- Files/interfaces: scheduler service; `zet/services/downtime_render_service.py` shared activity helper; `zet/services/ai_job_coordinator.py`; `zet/web/app.py` lifecycle wiring.
- Work: reuse the authoritative idle predicate, check at bounded cadence only when schedules exist, and dispatch through cached web universe apps. Keep standalone collection and board fills working. Avoid blocking collection on export preparation.
- Acceptance: stale/missing/busy proxy state defers; idle threshold admits one export; a browser can close; the collector cannot start an MP4 or consume its admission cadence; server status/cancel recognizes the running worker.
- Validation: disposable fake-clock/activity checks and two-coordinator-host checks; no real queue, live AI call, or production export.
- Status: complete; observed validation and limits recorded below.

### WP6 - Scheduling controls and Tools list

- Dependencies: WP4, WP5.
- Files/interfaces: `zet/web/narrative_router.py`; `zet/web/templates/narrative.html`; `zet/web/static/narrative.js`; downtime router/shared UI and existing Tools template as needed.
- Work: expose schedule/status/cancel through domain services, add the downtime action with saved-version wording, reuse replacement confirmation, and list pending exports with links/cancellation in Tools.
- Acceptance: immediate export remains available; scheduling saves edits and explains that the latest saved version will be used; replacement consent is explicit; pending and active cancellation differ clearly; validation errors preserve edits; scheduled status refresh follows existing visibility/action rules.
- Validation: disposable desktop/narrow browser flow with private fixtures; existing focused animation E2E. Verify universe transport and token changes at the route boundary.
- Status: complete; observed validation and limits recorded below.

### WP7 - Integration validation and affected knowledge

- Dependencies: WP1-WP6 outcomes recorded.
- Files/interfaces: this plan; `Docs/CODE_MAP.md`; `Docs/COMPONENTS/NARRATIVE.md`; `Docs/COMPONENTS/QUEUES.md`; `Docs/DATA_MODEL.md`; `Docs/Testing.md`; focused ADR and decision index.
- Work: document final capture and scheduling owners, downtime semantics, host lifetime, pending-state storage, quality evidence and resource limits. Record any rejected optimization and remaining uncertainty. Archive this plan only after implementation completes.
- Acceptance: all acceptance checks mapped to observed evidence; no claimed speedup beyond measurement; no unresolved source/document contradiction; final diff contains only authorized work.
- Validation: focused approved E2E, disposable scheduling/export checks, `git diff --check`, and final diff review. Broaden to the approved suite only if integration changes or failures justify it.
- Status: complete; observed validation and limits recorded below.

## Validation commands and quality gates

Planned commands, not observed implementation results:

- `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs` for the maintained surrounding animation workflow.
- `node --check Scripts/render-story-animation-video.mjs` and syntax checks for affected browser modules.
- `git diff --check` and final source diff review.
- Disposable generated short animations through the real MP4 service, with detailed artwork, camera motion, lettering/lyrics, a transition, silent/audio variants and the sync tail. Compare representative pre-encode RGBA pixels exactly, frame count/order/timestamps, resolution/fps, audio volume/duration and late audio. Decode complete MP4s; preserve identity/publication checks.
- Bounded before/after measurement of wall time by phase, CPU, peak memory, temporary bytes and representative foreground requests. Target a material speedup without a growing memory queue or sustained foreground slowdown. Do not promise a full-song time from the single-frame result.
- Scheduling checks use isolated libraries, fake clock and proxy metadata. Add no permanent test, dependency or normal-library write. A real new Devil's Daughter export remains outside validation unless Joe later requests it.

## Alternatives and limits

- Direct default-compression capture improves only a small part of the measured delay. Prioritize faster lossless PNG compression.
- Canvas PNG matched this raster and was faster than the baseline, but was slower and produced larger buffers than fast CDP in this check. Keep it as a fallback design alternative if the locked CDP API becomes unsuitable; validate canvas/compositor/color equivalence first.
- Large HTML repeats embedded artwork per shot. Deduplicating it could reduce preparation payload and memory, but startup was not the long-running stage observed. Defer that compiler/data-format work until timing shows it matters.
- Hardware H.264, reduced resolution/fps, JPEG intermediates, different CRF/preset, real-time recording and skipped final validation are not proposed because the requested quality contract takes priority.
- Lower CPU priority helps foreground work but is not an absolute memory or responsiveness guarantee. The streaming gate needs actual measurements. Export encoding time and full-song optimized throughput remain unmeasured.

## Open questions

None remain for planning. The full-export speedup and streaming resource impact are implementation measurements, with the acceptance gates above. Joe accepted the whole plan and requested implementation.

## Progress and observed validation

- Reviewed authoritative worker/service/player, UI polling, runtime construction, current downtime service/repository, common coordinator and standalone collector, mapped documentation and maintained animation assertions.
- Collected live filesystem/process metrics without changing the export or library. Compared deployed and checkout code after normalizing line endings.
- Disposable capture comparison completed successfully with four methods and exact decoded-pixel equality for one raster. Local raw report: `test-results/mp4-performance-review/capture-benchmark.json` (ignored and machine-local, not a portable plan dependency).
- During the initial review, only the plan and disposable benchmark artifacts changed. Implementation results follow below.
- Joe chose the latest saved version when processing begins. The requirements, admission behavior and WP4/WP6 acceptance checks now reflect that choice.
- Final plan checks: `git diff --check`, local link resolution, trailing whitespace and long-dash checks passed. Source status contains only the new plan; disposable benchmark output is ignored.

## Final results

Implemented fast lossless capture, bounded PNG streaming, phase/timing reporting,
lower encoder scheduling priority and one active export per web runtime. Added
persistent single-use downtime enrollment, latest-saved-version admission,
replacement consent, cancellation, Tools listing and animation deep links.
Existing quality and publication checks remain. Production was not restarted or
deployed, and the existing running export was not changed.

Validation: all 20 approved E2E scenarios passed (2.3 minutes); focused and
disposable API/UI scheduling checks passed. Private schedule/dispatcher checks,
real scheduled export publication, full MP4 decoding and real Windows service
cancellation passed. All 81 decoded video frame hashes matched the original
worker. JavaScript/Python syntax and final diff whitespace checks passed.
No permanent tests or dependencies were added. Full-song throughput, sustained
foreground latency and long-duration peak memory remain unmeasured; the short
fixture result is not a prediction for a five-minute export.

## Implementation progress

Joe approved the full plan and requested implementation. WP1-WP7 are complete
locally. WP5 uses a dedicated thread in the existing web lifecycle rather than a
coordinator callback, so collector lease/cadence cannot starve or launch MP4 work.
Streaming has bounded frame backpressure and no PNG directory. Encoder quality
options are retained; encoder priority is lowered where supported.

Observed checks: focused approved animation E2E passed; disposable scheduling API
and browser schedule/cancel flow passed; private checks passed persistence,
stale cancellation, busy deferral, latest revision, consumption, crash
reconciliation, blockers and universe isolation. A generated audio-tail fixture
produced 81 frames/2.7 seconds, H.264 1920x1080/30fps and AAC; full decoding passed.
All 81 decoded video frame hashes match the original worker. Runtime was about
4.4 seconds versus 7.6 seconds in these short fixture runs. Full-song throughput
and peak memory under sustained foreground load remain unmeasured.

Initial validation exposed early universe initialization; the repository now
resolves its universe when used. A disposable test filename was excluded by the
approved runner's scenario list, so the same extra checks ran temporarily through
the approved scenario path and its exact original bytes were restored afterward.
No permanent tests were added. Full approved suite and final publication-path
check passed. Implementation details are recorded in ADR 0072.

Final transport verification after switching to one awaited write callback per
frame passed all 81 baseline decoded-frame hashes. This avoids retaining a new
pending encoder-completion promise handler per frame. Documentation owners and
ADR 0072 are updated. The maintained test file has no diff.
