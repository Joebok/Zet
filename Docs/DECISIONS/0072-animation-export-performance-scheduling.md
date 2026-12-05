# 0072 - Animation export performance and downtime scheduling

Accepted: 2026-12-05 through the approved implementation plan.

## Decision

Preserve fixed-time rendering, 1920x1080 at 30 fps, libx264 medium/CRF 18,
yuv420p and current AAC settings. Use fast lossless PNG capture through the locked
Chromium CDP API and stream frames into FFmpeg, honoring backpressure. Keep full
output decoding and journaled replacement. Retain a single browser and lower
encoder scheduling priority where supported.

Keep single-use pending exports in a universe-owned repository. Reuse the existing
AI_Proxy downtime predicate, with a separate bounded dispatcher hosted by the web
lifecycle. Resolve cached universe apps so status and cancellation see the owning
worker. The standalone collector must not launch MP4 work because the video
service's attempt liveness is process-local.

Use the latest saved revision at admission, then freeze inputs. Fence replacement
with the explicitly approved completed-file token. Consume pending work after
durable admission and reconcile retained enrollments by stable request identity.
Immediate admission consumes the same animation's pending enrollment. Failed or
interrupted attempts do not automatically retry.

## Consequences

The server must run for scheduled exports; browser tabs may close. Only one MP4
runs in the web runtime. This does not introduce a cross-machine worker system,
a clock scheduler, OS user-idle tracking or pause/resume. Pending invalid drafts
remain visible with a blocker. Compact pending records are checked at most once
per minute; completed libraries are not scanned.

A single detailed raster capture benchmark improved from 562 ms to 99 ms with
identical decoded pixels. An isolated 81-frame audio fixture encoded in about
4.4 seconds versus 7.6 seconds through the original worker, with identical decoded
video frames. These measurements do not predict full-song throughput or peak
resource use on other workloads. No production export was restarted or deployed.
