# 0070: Lyric transition synchronization

Accepted 2026-12-04. Animations may use duration timing or phrase transition sync. Only existing phrase-start marks anchor internal transitions; each transition completes at its mark. Opening/closing remain duration based and conversion preserves the overall endpoint.

Use distinct ordered anchors with minimum total distance from current completion times, subject to transition feasibility. Initial conversion is atomic and fails when no assignment fits. Associations belong to positional transitions, preserving ADR 0040 ownership.

Later invalid edits remain savable drafts with computed diagnostics. Compilation requires valid sync. Retain materialized duration timing so recovery to Duration always remains available, including after lyric marks disappear. Keep matching and timing policy in services and use the existing overlap player rather than introducing a second playback clock.

2026-12-05 soundtrack follow-up: preserve the authored visual endpoint, but append
black in Transition sync when audio is attached. Playback ends at the longer of
the visual endpoint or decoded audio duration, plus 500 ms. This favors complete
audio over a shorter silent ending without accumulating timing corrections or
adding a saved setting. HTML and MP4 use the same player duration; MP4 rounds up
to whole frames. Duration mode retains its prior soundtrack clipping policy.
