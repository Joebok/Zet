# 0081 - Identity Key rectangle editing and saved-source restoration

Status: accepted
Date: 2026-12-09
Related issue: [#195](https://github.com/Joebok/Zet/issues/195)

## Context

Percentage cropping and ambiguous Create/Save controls made existing keys hard
to edit. Saved container sources use Inventory identity, whereas source picker
categories select current locks. Treating these as interchangeable both disabled
the editor and risked recropping from a different image.

## Decision

IdentityKeyService owns exact original-pixel rectangles, current-source
eligibility, saved-source restoration and write protection. Reopening restores
the source recorded on that key, with universe/path confinement; it does not
retarget an existing crop to the current category lock. New selections reuse
LocalAssetSourceService's eligible current sources. Rectangle requests carry
the displayed source hash/dimensions and updates carry the saved record version.

The browser provides one local rectangle control with immediate preview and
separate New/Edit/Read-only states. Save/Update creates a private immutable crop
revision. Update requires Unlock, rechecked under the phase write lock. Lock
publishes the saved crop/name through the stable catalog item/reference from
[ADR 0048](0048-identity-key-publication.md); unlock/update/relock keeps that ID.
This replaces ADR 0048's support for new locked edits, not its historical receipt
reader or stable publication contract.

Percentage API callers and old records remain supported. Saved geometry/analysis
restores their rectangles where possible; unavailable originals/bounds leave the
finished crop usable and require explicit replacement geometry to change pixels.
Lock does not revalidate historical upstream hashes or current category choices.

## Consequences

Exact crop output preserves source pixels and alpha, without automatic character
trimming. No catalog/record migration or new dependency is required. Turnaround,
Narrative crop and clipboard-snip contracts remain independent. New crop metadata
and validation ownership are documented in Data Model and Local Characters.
