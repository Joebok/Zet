# Keep library backups running when a previous blob cannot be read

Status | Complete
--- | ---
Issue | [Zet #327](https://github.com/Joebok/Zet/issues/327)
Planning baseline | `9b27610131abf4341cfa2aba06e265b2586b4e6b`

## Goal

A read failure on one prior backup blob should affect only entries that depend on those bytes. Capture should try the current source, finish processing later files, and publish a verifiable partial manifest when at least one usable entry remains. The backup report should identify the affected file and operation.

## Current behavior

- [Capture](../../zet/services/library_backup_service.py) reuses a prior entry when its source fingerprint matches and the destination blob matches the recorded digest and size. An `OSError` from that read enters the source-copy exception handler, which immediately tries the same read again. The exception can leave the capture loop before later files are processed.
- The final retention sweep also reads prior blobs directly. A discovery error can reach this sweep with unvisited entries, so fixing the per-file handler alone would leave another route to aborted publication.
- Fresh staging uses [the existing file and SQLite copy primitives](../../zet/services/library_backup_sources.py). Installation checks for an existing blob at the staged digest. If it is the same unreadable blob, that read can stop the atomic install of verified staged bytes.
- [The backup CLI](../../zet/scripts/backup_library.py) returns 0 for a clean capture, 2 for a published manifest with issues, and 1 for a fatal failure. [Verify and files-only restore](../../zet/services/library_backup_restore.py) require every blob referenced by a published manifest to pass verification.

## Desired behavior

- A failed prior read falls through to fresh source staging. If the staged copy can be installed and verified, publish it as copied and log the recovered read failure. A fully recovered capture retains exit code 0 when there are no other issues.
- If the source copy, blob install, or read after repairing an unreadable destination fails, record the unresolved failure with the relative path and operation in the existing issue report and log. An unavailable prior entry is omitted. Any retained entry must have a readable blob whose digest and size match.
- Healthy files continue through capture and progress recording. If the run has usable entries and unresolved issues, publish `complete: false`, preserve the issue details and accurate counts, and return exit code 2 through the CLI. The published snapshot must pass verify and allow files-only restore of the usable entries.
- If the capture produces no usable entries, preserve the existing fatal result and leave the published manifest unreplaced.

## Impact and constraints

The capture service owns the change. Keep strict verification for published snapshots, the version 1 manifest and progress layouts, the destination lock, atomic publication, existing sharing-violation retry policy, and source discovery rules. Use the existing report and counters. Preserve cleanup semantics, including deferring stale-blob collection after a partial run.

Update [the operator guide](../../Docs/LIBRARY_BACKUP.md) and [the validation record](../../Docs/Testing.md). Ownership and entry points stay as documented in [the code map](../../Docs/CODE_MAP.md). The [library component](../../Docs/COMPONENTS/LIBRARY.md) already points to the operator guide. This is a capture correction within the current storage contract.

## Implementation steps

### WP1 - Make capture tolerate an unreadable prior blob

- Status is complete. This packet has no implementation dependencies.
- Files and interfaces are `zet/services/library_backup_service.py`, the existing `capture` entry point, and its private capture logic.
- Share one capture-local blob check across unchanged-source reuse, per-file fallback, final retention, and the existing-blob check during install. Keep digest and size verification authoritative. Distinguish expected filesystem read errors from an absent or mismatched blob and keep the strict public verify path separate.
- Route failed reuse into the current staging flow. When the staged digest already names an unreadable destination, try the existing atomic install with its sharing-violation retry. If the install succeeds, verify the repaired path before adding an entry. Apply that extra read to the repair case.
- Retain the last verified copy only when the shared check confirms its identity. Keep immediate verified retention eligible for the existing progress append and use the final sweep for unvisited prior paths after discovery trouble. Avoid re-reading a prior blob already rejected in the same file attempt unless repair changed it or an existing bounded retry applies.
- Report recovered reads through `backup-errors.log`. Report unresolved reads and failed recovery through the existing manifest issue path as well. Count, append, and publish only entries whose bytes qualify as copied, reused, or retained under the existing rules.
- Validate with `python3 -B <temporary-fixture.py>` against the persistent-read and same-digest repair cases below, then run `git diff --check`.

### WP2 - Verify recovery through the backup commands and document it

- Status is complete. This packet depends on WP1.
- Use the existing `zet.scripts.backup_library` capture, verify, and files-only restore commands with disposable fixtures. Update `Docs/LIBRARY_BACKUP.md` and `Docs/Testing.md` with the observed outcomes.
- Exercise both retention paths, assert that healthy files can be verified and restored byte for byte from the published manifest, and confirm the existing CLI exit codes. Record validation results in the plan and archive it after successful implementation.
- Run `python3 -B <temporary-fixture.py>` for fault injection and CLI assertions, `git diff --check` for the final patch, and `npm run test:e2e` for the approved delivery baseline. The dashboard baseline has no backup scenario.

## Validation fixtures

Use a verified Python 3 interpreter with `ZET_WORKER_MODE=1`. Use temporary source, backup, and restore directories and inject faults at the selected destination blob or discovery callback. Keep the fixture disposable.

| Case | Check |
| --- | --- |
| Persistent first-blob read failure | Start with a complete capture of two distinct files. Inject a persistent `PermissionError` for the first blob and record that fresh staging is attempted. Keep the read fault active through publication, verify, and files-only restore. Assert capture exits 2, the first path is reported and absent from the published manifest, retained count is zero, and the later file is restored with its original bytes. |
| Same-digest repair | Keep the first source unchanged and inject the read fault until atomic installation replaces the old blob. Assert that fresh staging and replacement occur, the replacement is readable, the first entry is counted as copied, the second remains usable, and the recovered read appears in the log. Check clean completion and successful verify. |
| Per-file retention | Force a source staging failure with a readable, matching prior blob. Assert verified retention, progress eligibility, and a usable partial manifest. The persistent first-blob case covers the unavailable prior in this path. |
| Final retention sweep | During discovery report a scoped error and leave one prior path unvisited while still capturing a healthy file. Exercise the unvisited blob with and without the persistent read fault. Assert verified prior bytes are retained when readable and omitted with a recorded issue otherwise. |
| No usable entries | Force all available copies and fallbacks to fail while still enumerating eligible files. Assert capture exits 1 and leaves the previous manifest bytes intact. |

## Progress and decisions

- Reproduced on the planning baseline using `python3 -B -` with two ordered text files in a temporary library. The initial capture succeeded. A targeted `PermissionError` on the next capture caused two reads of the first blob and escaped before the second blob was checked.
- The repair path distinguishes a successful replacement from a destination path that remains unreadable after replacement. This keeps the published manifest verifiable in both cases.
- Implemented a capture-local prior-blob verification helper. Failed reads are logged while fresh source staging proceeds. Retention paths now omit unavailable bytes and record a manifest issue. Same-digest replacement is verified after atomic install.
- Updated the backup operator guide and testing record. No permanent test or E2E scenario was added.

## Final results

- Changed `zet/services/library_backup_service.py`, `Docs/LIBRARY_BACKUP.md`, and `Docs/Testing.md`.
- A disposable two-file fixture held a persistent `PermissionError` on the first prior blob. Capture published a partial manifest, verification passed, and files-only restore recovered the second file byte for byte.
- A disposable same-digest fixture allowed fresh staged bytes to replace the unreadable blob. The clean manifest passed verification with one copied and one reused file.
- `npm run test:e2e` passed all 20 approved scenarios. `git diff --check` passed before delivery.
- No unresolved validation failures.
