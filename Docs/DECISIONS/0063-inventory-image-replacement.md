# 0063 - Inventory image replacement keeps the item
Status: accepted
Date: 2026-12-02

## Decision

File, clipboard, and completed Image Generation replacements update the existing
Inventory asset ID. Its name, keys and aliases, organization, status, notes, and
editable identity/costume descriptions remain attached. Future live references
resolve the new image; captured Narrative backdrop sources and completed renders
retain their saved bytes.

`EntityLibraryService` owns the replacement transaction. A reviewed target version
and operation ID fence the commit. The service stages a new file revision, checks
eligibility and version inside the catalog transaction, and commits the image row
with an `image_replacement` provenance receipt. Prior files remain available.
Identical retries reuse the receipt; a changed target or reused operation with
different inputs requires another review. No schema migration is needed.

Any owned completed generation result can replace an eligible target. Its original
Inventory source is only a suggested target. Preserve the exact generated prompt,
result identity, and frozen inputs; copy captured reference bytes into Inventory
revision files so generation-workspace removal cannot erase the production record.
Historical source changes do not block a finished result. Current candidate
assignment, target version, universe ownership, and workflow locks remain strict.
See [ADR 0045](0045-finished-image-source-policy.md).

## Interface and organization

The detail page emphasizes name, preferred reference key, Tags, and Save. Prompt
and identity, notes/status, and references/usage are expandable. Replacement uses
visible text labels and a preview of both images before confirmation.

Tags are the only manual organization field on this page. Existing entity,
variant, reference-set, and facet relationships remain internal workflow data and
continue contributing to search. Other organizer screens remain available.
The Minor Character handoff is removed from image details; its workspace retains
its own Inventory source picker and publication behavior.

## Boundaries and validation

Generic replacement rejects workflow-owned, pipeline, archived, or unavailable
images. It does not alter candidate selection, unlock images, migrate old records,
or delete prior creative data. Earlier replacement receipts remain historical.

The completed implementation plan records the focused E2E and disposable
service/HTTP/browser checks and their limits:
[Image inventory detail usability](../../plans/completed/image-inventory-detail-usability.md).
