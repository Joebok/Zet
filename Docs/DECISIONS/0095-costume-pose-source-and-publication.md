# Costume Pose source and publication policy

**Status** Accepted for issue #335

## Context

Head-turn poses depend on an exact Costume Dressing lock and a Head Image Edit lock. Replacing either source should be visible to operators without invalidating finished creative work or adding byte scans to routine Poses refreshes. Explicitly locked pose images need stable Inventory identities for Narrative bindings. Unlock must preserve saved bindings while removing the retired pose from new approved picks.

## Decision

Every new render request resolves the current published Dressing and Head locks in that order. Saved candidates retain their captured sources and prompt as production evidence. The Poses workspace compares source lock identities with its saved identities using existing board and catalog metadata. **Ref image changed** is an informational Poses-only notice on affected finished images. It does not block review, selection, Lock or existing Narrative use.

Pose state is owned by a versioned per-outfit repository. The shared image production service owns queue admission, attempt ownership and result collection. The shared workflow-lock publication records pose metadata and catalog receipts. The local pose record is staged through the Inventory journal and recovered only when its publication receipt is present. Unlock preserves the image bytes and concrete asset ID, then archives the asset from new approved picks. Saved Narrative bindings continue to resolve the concrete ID.

## Consequences

Routine source-change advice reads no image bytes or hashes. A retry uses current locks when their lock identities changed and opens a fresh pair run, keeping differently sourced candidates out of one review cohort. Matching lock identities allow retry to reuse the original captured inputs. New workflows do not depend on historical template or source freshness.

Character and phase rename move Pose workspace data with other character state and refuse active renders, reviews or pending publication journals. Costume and outerwear rename, archive, template-rule lifecycle, and full isolated visual-quality validation remain part of the active issue plan.

## Issue #339 replacement policy

An approved body-view run replaces the admitted pair's four working slots and selection. Once the replacement commits, the displaced candidate records, render bytes and captured inputs are discarded. Individual deletion follows the same cleanup rule. `cleanup_pending` keeps committed file removal recoverable after interruption. Missing source locks and retained Pose locks cause that pair to be skipped. Explicitly clearing a Pose lock requires image-specific approval and uses the existing preservation and Inventory receipt journal. Published Inventory copies keep their concrete asset IDs and bytes so saved Narrative bindings continue to resolve.
