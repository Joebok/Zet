# 0069 - Narrative animation video export

Status: accepted by the implementation plan, 2026-12-04.

## Decision

Render Narrative animations by sampling their existing browser canvas at fixed
times, then encode the frames locally with FFmpeg. This keeps camera, transition,
lettering and lyric drawing in the current compiler. The first export is 1920 by
1080 at 30 fps, with other animation shapes fitted inside a black widescreen
canvas. Attached audio starts at zero, uses its saved volume, pads a short track,
and ends with the visual timeline.

Keep one completed MP4 per animation. Render replacements in an attempt folder
and atomically publish only after validation. A failed or cancelled attempt keeps
the prior file. Require the user to cancel, download the current file, or confirm
replacement before starting when one already exists.

## Rationale

The player already defines the authored animation appearance. Reusing its canvas
rules avoids a second implementation for camera, transitions, lettering and
lyrics. A single stored file matches the workspace workflow and avoids adding a
version manager.

## Consequences

Video export requires the release-local locked Playwright and matching Chromium,
plus host FFmpeg and FFprobe with H.264 and AAC support. Release staging prepares
the browser tools after E2E cleanup. Missing export tools disable export with an
actionable error while leaving the dashboard available. Export attempts are
universe and animation scoped and retain frozen inputs until they settle.

This decision does not authorize new packages or binaries, production deployment,
or writes to the normal creative library.
