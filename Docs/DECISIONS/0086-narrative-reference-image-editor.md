# ADR 0086: Narrative reference image editor

Status: accepted for issue #210

## Decision

The reusable raster editor publishes each explicit edit as a new approved
Inventory PNG. It resolves sources through the selected universe's
`EntityLibraryService`, verifies the selected binding and byte hash during
preview/save, and computes preview and saved bytes through the same versioned
Pillow recipe. Its source limits, recipe validation, crop coordinates and
provenance belong to `ImageEditService`; the browser does not submit output pixels.

Recipe v1 normalizes EXIF orientation and RGBA, applies flips, expanded arbitrary
rotation, saturation, alpha-aware blur, opacity, then an integer crop. Crop is in
the transformed raster's native pixels; geometry changes reset it to the full
image. Transparent pixels remain transparent. A fresh save UUID creates a fresh
copy, while retrying that UUID returns only a copy whose source, recipe and label
match its provenance. Existing catalog origin keys and provenance hold this
receipt; no second persistence table is introduced.

Narrative's **Modify reference** action starts with the selected concrete or
logical reference. A successful copy save changes only the still-current element
draft and clears its logical key. **Save element** remains the commit point for
the shared scene element; every assigned subscene then resolves the new concrete
Inventory binding through the existing ordered reference path. An outer Cancel
does not remove an explicitly saved Inventory copy. Existing job snapshots and
completed images retain their prior pixels and evidence.

## Consequences

The editor needs no Narrative or catalog schema migration, alias transfer,
pipeline lock publication, render orchestration, or per-subscene override store.
Source integrity, explicit Inventory save semantics and the two-step Narrative
authoring boundary are visible to the user. A later edit opens the currently
selected raster with neutral controls; the original recipe is not reconstructed.

The existing `ZetImageCropEditor` owns crop interaction and remains shared with
Identity Key editing. `ImageEditService` owns the combined pixel recipe and
Inventory-copy policy. `ZetImageEditor` owns browser preview lifecycle and passes
its saved asset to a workflow adapter. The Narrative adapter owns only the
element-draft handoff.
