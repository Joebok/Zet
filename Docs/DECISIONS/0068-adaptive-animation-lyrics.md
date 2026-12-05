# 0068 - Adaptive animation lyrics
Date: 2026-12-04
Status: accepted

## Context

The verse strip introduced by ADR 0061 moved an incoming verse half a viewport
in at most one second. Devil's Daughter's 10.073-second instrumental opening
exposed the resulting entrance sprint. Joe chose adaptive display, stationary
fitting lines, and single-row scrolling for overflow.

## Decision

Supersede ADR 0061's concatenated verse movement with a time-based line evaluator
in the existing HTML compiler. Keep ADR 0061's track, validation, and storage
contracts. Center fitting lines; scroll overflowing text only by its excess width
over its saved line interval, preserving font size and strip height.

Complete a 300 ms entrance fade at a verse start following a long gap. Hold text
through verse gaps shorter than one second; replace adjacent lines at their saved
starts. For longer gaps, fade out over up to 250 ms, leave an empty middle, and
fade in before the next start. Fade the background with the text. Clip the final
fade to the visual endpoint; show time-zero lyrics immediately.

## Consequences

The common preview/export player needs no new marks, schema, endpoint, dependency,
or model service. Position and opacity derive from the media time and viewport,
so seeking and replay do not depend on previous frames. Very long phrases with
short intervals can still need fast scrolling; preserve all text and timing
rather than cap speed and lose the ending. Authors can split and retime phrases
with the existing dialog. Old standalone HTML files require a fresh export.
