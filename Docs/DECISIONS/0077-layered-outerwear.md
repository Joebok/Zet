# ADR 0077 - Reusable outerwear on Dressing containers

Status: accepted by approved issue #147 plan, 2026-12-07.

## Decision

Keep phase-local outerwear in the existing costume library with explicit optional
Costume Type metadata and a separate Outerwear instruction section. Extend current
Dressing identity with one optional outerwear slug. Preserve base-only paths and
version 1 reads; version 2 combinations live beneath their base costume directory.
A pure identity helper owns paths, enumeration and category serialization.

New layered renders resolve the base-only Dressing publication for the requested
view. Ordinary Dressing still resolves Assembly. The current compiler, frozen
render request, queue fencing and publication transaction remain authoritative.
Prompts add outerwear while preserving the existing outfit. Wizard uses the same
source admission with private captures and a temporary test-base choice; accepted
templates have no base pairing. Existing Inventory IDs remain stable.

The layered compiler takes garment and fitment instructions from the Outerwear
master; the published base Dressing image carries the base outfit. Character
Overview enumerates saved combination containers whether or not an image is locked.
Optional Fitment content uses the normal body view and render-mode conditioning.

## Consequences

All source grouping, navigation, lifecycle and downtime consumers carry the full
combination. Separate combination boards avoid overwriting the base outfit or
another outerwear choice. Old masters and base-only boards need no migration.
Unlimited stacking, cross-character sharing and arbitrary source overrides are
outside this change. Prepared-response checks establish software behavior, not
live model garment-fitting quality. Completed-image policy remains ADR 0045.

## Evidence

See [issue #147](https://github.com/Joebok/Zet/issues/147) and the implementation
plan for inspected owners, disposable checks and final baseline results.
