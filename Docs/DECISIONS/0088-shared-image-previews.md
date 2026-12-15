# ADR 0088: Shared image previews

Status: accepted for issues #238 and #237.
Date: 2026-12-15.

## Decision

Use `ImageThumbnailService` for bounded, alpha-preserving PNG previews. Cards
use a 480 px longest edge and working boards and Narrative scene cards use
960 px. Small images retain their original dimensions. Authorized image routes
resolve the source before requesting a preview.

The machine-local cache keys include the source path, file size and modification
time, any expected version, the size and the renderer revision. A cache miss
checks the source before publishing the derivative atomically. Preview responses
use private revalidation and an ETag. Source availability is checked even on a
cache hit.

The primary image action keeps its existing destination. Copy full image reads
the original on demand and writes a PNG at the original pixel dimensions.
Rendering, editing, publication and export retain their existing sources.

## Image Generation

The asset list reads atomic saved records and caches its display summaries by
file revision. Mutations retain their existing locks and revision checks.
Completed job metadata can be loaded without reading all historical image bytes.
The gallery attaches preview sources after the asset names have rendered.
