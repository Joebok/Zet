# 0061 - Global animation lyrics
Date: 2026-12-02
Status: accepted

## Context
Lyrics should approximately follow music and continue through scene changes.
Joe chose one mark per phrase and an End verse mark to clear musical gaps.

## Decision
Use optional version-4 global lyric data, with null times allowed in drafts.
Validate complete enabled tracks at HTML export. Use the existing media-driven
player time and draw a clipped verse strip after all scene composition. Phrase
marks anchor measured text offsets; interpolate position between marks.
Preserve versions 2/3 on read and prevent soundtrack uploads downgrading version 4.

## Consequences
No recognition model, new dependency or endpoint is required. Phrase velocity can
change between marks; real-song review determines subjective quality. Scene edits
retain absolute marks, and changing the music requires reviewing the timing.
