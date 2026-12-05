# Catalog rollback recovery
Status: complete
Related specification: [Storage recovery](../../Docs/COMPONENTS/STORAGE_RECOVERY.md)

## Goal and current behavior
Restore initialization after an interrupted SQLite transaction without recreating
catalogs or bypassing SQLite recovery. The production Space catalog has a hot
rollback journal; a read-only SELECT fails with SQLITE_READONLY_ROLLBACK (776).
File attributes and ACLs permit writes. StorageHealth's read-only probe prevents
EntityLibraryRepository's read/write-existing connection from recovering it.

## Impact and constraints
The owner is zet/services/storage_health_service.py. Existing catalog probing,
corruption classification, resource identities and recovery debounce remain.
No schema, queue, image or serialization changes. A missing catalog must never
be created. Documentation owner: Docs/COMPONENTS/STORAGE_RECOVERY.md.
Live catalog recovery is an external write requiring Joe's approval. Permanent
test expansion and deployment are outside the authorized local change.

## Luna sized work packets
### WP1 - Recover only a hot rollback journal
- Dependencies: none.
- Files: zet/services/storage_health_service.py and owning component document.
- Work: retain read-only probing; retry the same query using mode=rw only for
  SQLITE_READONLY_ROLLBACK, allowing SQLite to recover under its own locks.
- Acceptance: ordinary probes stay read-only; both connections always close;
  other failures retain classification; missing catalogs are never created.
- Validation: disposable SQLite and StorageHealth checks, copied production
  catalog integrity check, existing core E2E scenarios, git diff --check.
- Status: complete.

### WP2 - Back up and recover the live catalog
- Dependencies: WP1.
- Files/interfaces: live Space catalog and its rollback journal, read-only checks.
- Work: verify recovery on a disposable copy; obtain approval, create a verified
  paired backup, and perform SQLite-managed live recovery using mode=rw and SELECT.
- Acceptance: explicit approval before live writes. Never delete the journal by
  hand. Verify live health after approved recovery; deployment is separate.
- Validation: copied integrity_check and read-only live status.
- Status: complete. Joe explicitly approved the paired backup and live recovery.

## Validation and results
- `npm.cmd run test:e2e -- fast.spec.mjs`: four existing core scenarios passed
  in 47.0 seconds, using the verified production-release Python 3.14.6 interpreter
  against the isolated fixture. No live AI calls or permanent tests were added.
- Disposable checks passed ordinary read-only access, closed connections on both
  paths, missing-catalog protection, unrelated-error propagation, corruption
  classification, recovery debounce, and a real interrupted transaction preserving
  100 committed rows with integrity_check=ok.
- A disposable paired copy of the live Space catalog and hot journal reproduced
  the error and recovered with the new probe. integrity_check=ok; 62 catalog assets.
  Live catalog and journal SHA-256 hashes were unchanged before/after the check.
- Python AST syntax and git diff --check passed. Reviewed the focused source/doc
  diff. Updated the owning storage recovery documentation.
- Joe approved live recovery on 2026-12-04. Verified byte-for-byte backups of the
  catalog and hot journal were saved under
  `C:/Users/Joe/Projects/Zet_Runtime/state/CatalogRecovery/Space-20261205T033003726200Z/`.
  `manifest.json` records source paths, sizes, SHA-256 hashes and recovery results.
  Source bytes were rechecked for stability before recovery.
- SQLite recovered the live catalog using a closed mode=rw connection and SELECT.
  No manual journal deletion was performed. A separate read-only integrity_check
  returned ok; the catalog contains 62 assets.
- Production resumed without a restart: /api/storage/status returned available=true,
  initialized=true and an empty initialization_error; /api/health returned HTTP 200,
  ready=true and recovery.status=complete at boot f0037d764e114fc0ad3797370fae6b26.
  Background catalog reconciliation was active with no reported error.
- The preventative source fix remains local and is not deployed. The existing
  deployed release 0df6fdba22028d4420677bd008531d0109e869ce recovered after the
  one-time SQLite recovery. Deployment is separate from the approved incident work.
