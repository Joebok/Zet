# ADR 0088 - Narrative authoring state and study review

Accepted for issue 177 on 2026-12-12.

## Decision

Keep wizard authoring in universe-bound files. Read versions 1 and 2. On an
explicit edit, store version 2 with stable scene keys, scopes for pending turns
and an archive for removed scenes. Reading a draft does not create one or
rewrite its record. Requests have durable attempt identities and a captured
scope. The browser polls compact progress when visible. It refreshes the
result region when the turn settles.

Each draft and each published story owns accepted study values. A separate
last-reviewed source value per field allows a later source edit to be
reviewed without prompting again for the same rejected change. Legacy draft
baselines can come from matching captured requests. Other missing baselines
require an explicit field review. The continuity service still applies
scene, audience and viewpoint rules.

Publication records reviewed study values as a recoverable binding step
alongside the existing Inventory and continuity operations. Portable
storyboard files retain the version 1 visual format. Captured render
evidence and frozen retries keep their original information.

## Consequences

An older build may reject upgraded wizard files. Keep older records backed
up before deployment and preserve later edits when rolling back. Deleting a
scene or draft is reversible through the collection. Deleted scene data
counts toward the wizard record size limit.
