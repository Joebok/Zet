# ADR 0082: Reusable narrative study ownership

Status: accepted with issue #180 implementation.
Date: 2026-12-09.

Narrative studies are manually authored, versioned records owned by the
universe's `NarrativeStudies` directory. Stable record IDs and explicit
revision checks support independent editing and reuse. Character and other
subject links are optional selections of existing catalog entity IDs or Minor
Character collection IDs. A study remains useful before a source image exists.
Display names and Inventory assets do not establish subject identity.

Scene elements refer to a study by ID and keep their appearance and reference
bindings separate. Study prose is not duplicated into a scene. The visual
projection removes only study binding metadata before prompt freshness and
production capture. M3 therefore does not change render context or Ask context;
later milestones must add scoped study consumption explicitly.

This keeps study lifecycle independent of visual source lifecycle, avoids
automatic name-based rebinding, and preserves existing completed production
evidence. Missing source links remain visible and do not invalidate the study.
