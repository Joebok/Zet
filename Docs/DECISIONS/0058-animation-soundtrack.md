# 0058 - Pinned animation soundtrack
Date: 2026-12-01
Status: accepted

The retention policy below is superseded by
[ADR 0071](0071-soundtrack-replacement-lifetime.md) for explicit soundtrack mutations.

## Context
The approved music-video plan needs one soundtrack synchronized with reusable
locked scene assemblies and distributable in existing standalone HTML.

## Decision
Use version 3 for optional audio instructions, retaining version-2 support.
Pin content-derived local audio files per animation and fence attachment changes
by revision. Embed audio only at compilation, once per exported player. Use media
time while audio is active and the existing wall clock for a silent tail. Keep
visual duration authoritative, clipping longer audio. Offset is zero.

## Consequences
No new dependencies, external media hosting or audio editor are required.
Detached/replaced files remain available on disk; this feature performs no blob
garbage collection. Browser decoding determines media playability after basic
server format checks. No original file changes affect the presentation.
