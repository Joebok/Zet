# 0071 - Soundtrack replacement and audio lifetime
Date: 2026-12-05
Status: accepted

## Context
Replacing an MP3 with FLAC updated saved audio and lyric provenance, but browser
playback reused a mutable media URL. The original soundtrack policy also retained
replaced files indefinitely, consuming library space without an undo workflow.

## Decision
Use the current audio content ID in Lyrics, waveform and duration-probe URLs.
Serve soundtrack responses with no-store and reject mismatched requested IDs.
Explicit upload/replacement/removal commits the new attachment before deleting
obsolete canonical animation-owned audio copies and pruning their metadata.
Keep failed-deletion entries for retry on the next explicit soundtrack mutation,
and show a warning. Reads do not clean up. Lyric timing provenance does not retain
the historical audio blob. No serialization-version change is needed.

HTML resolution and MP4 preparation hold the repository lock while capturing
audio bytes. MP4 workers retain private input copies. Preserve the existing
video-lock-before-repository-lock acquisition order.

## Consequences
Replacement takes effect without reload and no longer accumulates obsolete
copies during successful explicit mutations. No global scan or background
collection is introduced. Existing creative-library cleanup requires approval;
this code change does not delete the reported MP3 or rewrite existing exports.
This supersedes only the replaced/detached blob retention in ADR 0058.
