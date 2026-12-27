# Backup error recovery
Status: implementation complete
Related issue: [Zet #300](https://github.com/Joebok/Zet/issues/300)

## Goal
Reduce avoidable omissions in the selective backup while Zet and Dropbox are active. Resolve valid saved image paths and recover brief destination locks with bounded retries. Keep the existing scheduled command, destination, manifest and file scope.

## Current behavior
`zet/services/library_backup_sources.py` resolves captured render inputs from a per-workflow base. Narrative candidate images are target-relative, while the reported render inputs can be universe-relative. `library_backup_service.py` stages temporary blob files inside Dropbox and reports errors without identifying the operation. The December 27 log had 37 sharing violations on destination temporary blob files, 62 Narrative missing-image reports and three other missing references. The partial manifest contained 17,828 files. `NarrativeBoardBackups` is an output of the explicit migration script and is not a current workflow owner.

## Desired behavior
- Resolve selected Narrative inputs using the saved path that exists under their owning universe while retaining target-relative candidate image paths and session-relative Minor Character paths.
- Retry transient Windows sharing violations for a bounded time at destination operations. Preserve installed and verified blob bytes when temporary cleanup alone is blocked. Log operation, Windows error code and whether a usable blob was saved.
- Keep the existing partial manifest and files-only recovery behavior. Persistent per-file failures do not prevent other files from publishing.
- Exclude historical NarrativeBoardBackups from regular authored-data scanning.
- Report genuine absent references and retain recovery evidence without changing live library records.

## Implementation steps
### WP1 - Resolve saved image paths
- Dependencies: none. Status: complete.
- Files: `zet/services/library_backup_sources.py`, disposable fixture.
- Work: Resolve render inputs from candidate/record scope first, then the owning universe when the first path is absent. Keep source containment checks for both attempts. Inspect three other missing files under their owning records and record whether each is stale or simply absent.
- Acceptance: valid universe-relative Narrative input bytes are selected, true missing files are reported once, and traversal is rejected.
- Validation: disposable fixture with both relative forms, a missing reference and a traversal attempt.

### WP2 - Retry destination sharing violations
- Dependencies: WP1. Status: complete.
- Files: `zet/services/library_backup_service.py`, `zet/scripts/backup_library.py`.
- Work: Add short bounded retries only for Windows error 32 around temporary-file creation, blob installation, progress append, manifest publication and cleanup. Record operation, OS code and saved-byte status. A cleanup failure after verified installation is a warning while preserving the blob and in-memory progress entry. Post-publication cleanup failures are logged without invalidating the published manifest. Preserve partial capture and exit code 2.
- Acceptance: transient destination locks are retried, persistent locks leave a verifiable partial manifest, and file recovery still works after interruption.
- Validation: disposable injected locks at installation, cleanup and publication.

### WP3 - Exclude historical board migration backups and validate
- Dependencies: WP1 and WP2. Status: complete.
- Files: `zet/services/library_backup_sources.py`, `Docs/LIBRARY_BACKUP.md`, `Docs/CODE_MAP.md`, `Docs/Testing.md`, this plan.
- Work: Exclude `NarrativeBoardBackups` from regular source traversal while retaining active Narrative targets. Record disposable outcomes and operation-specific log behavior.
- Acceptance: active Narrative files remain eligible, migration snapshots are excluded, and valid or partial backup verify and files-only restore continue working.
- Validation: disposable capture/verify/restore fixture, approved `npm.cmd run test:e2e`, `git diff --check`.

## Boundaries
The live library is read-only. No new permanent E2E scenario or dependency. The saved destination and scheduler arguments remain unchanged. Bounded retries in the existing Dropbox folder are Joe's selected approach.

## Progress
Implementation completed. Render inputs resolve relative to their workflow base,
then to the owning universe when needed. Three absent historical image paths in
the local error log do not currently exist in the library. They remain logged as
missing source files rather than being synthesized.

Destination operations retry Windows sharing violations up to three times, with
increasing delays of 0.2, 0.4 and 0.6 seconds. Log entries identify the
operation and whether blob bytes were saved. Progress append locks are retried,
and persistent failures do not stop the in-memory capture. A lock during
temporary cleanup after verified installation is recorded while the installed
blob remains available. Post-publication cleanup failures are logged without
invalidating the manifest. The existing Dropbox staging location is unchanged.

Disposable fixtures confirmed Narrative input fallback, path traversal checks,
historical archive exclusion, blob-install and manifest-install retries, progress
append recovery, capture verification and files-only restore. `python3 -B -m
py_compile zet/services/library_backup_service.py
zet/services/library_backup_sources.py zet/scripts/backup_library.py` passed.
`npm.cmd run test:e2e` passed 20/20. `git diff --check` passed.

## Final results
The approved behavior is implemented and validated. No permanent E2E scenario
was added. The three absent image files remain omissions until their source
workflows recreate or repair those saved references.
