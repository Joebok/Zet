# 0093 - Selective library backup snapshot

Status accepted for issue #300.

The backup is a single current manifest over immutable SHA-256-addressed blobs.
Capture stages new content and atomically replaces the manifest after all
required files are available. Restore verifies the manifest and blobs, builds an
isolated destination, validates Inventory catalogs, and only then publishes the
restored directory. SQLite catalogs use SQLite's backup API. Current board
selections and locks determine retained image payloads, while restore removes
candidate references to omitted images and clears private Fitting Room images.
Workflow projections retain selected/locked records and their image dependencies
while clearing retry state. Restore uses Zet's registered path migration within
each universe and rejects unresolved retained references.

This keeps one recoverable snapshot without requiring a database or runtime
service at restore time. A failed capture leaves the prior manifest usable.
Derived machine-local indexes are rebuilt after restore. The backup is not a
history archive and is stored separately from its source library.

The current validation boundary and remaining coverage work are tracked in the
[active issue plan](../../plans/active/issue-300-library-backup.md).
