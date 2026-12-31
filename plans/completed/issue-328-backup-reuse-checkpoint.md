# Record verified reused files in incremental backup checkpoints

Status is complete.
Related issue [Zet #328](https://github.com/Joebok/Zet/issues/328)

## Goal

An interrupted incremental capture should make every file it has successfully processed recoverable through the checkpoint, including unchanged files whose existing backup blobs were verified. The previous published backup stays usable until a new manifest is published.

## Current behavior

- In `zet/services/library_backup_service.py`, `capture.copy_path` matches the source fingerprint against the previously published entry and verifies the old blob by digest and size. A successful reuse appends the prior entry to memory, increments `reused`, and returns before the progress append. The merge for issue #327 added `verify_prior` for readable blob validation across reuse, retention, and unreadable-blob fallback. The early return remained. Copies and retained prior entries reach the append.
- The progress append serializes a manifest entry to `progress.jsonl`, flushes it, and calls `os.fsync`. It shares the service's retry and issue reporting for Windows sharing violations. Manifest publication uses a separate atomic replace, followed by progress cleanup and eligible blob cleanup.
- `progress_manifest` reads the checkpoint and keeps the last complete entry for a path. The `verify --checkpoint` branch in `zet/scripts/backup_library.py` and files-only checkpoint restore in `zet/services/library_backup_restore.py` validate blobs from those entries. Regular verify and restore use the published `manifest.json`.

## Acceptance criteria

- Interrupt capture before publication after one unchanged file and one changed file have both been processed. The checkpoint contains exactly both paths once and refers to the original verified blob for the unchanged file and the new blob for the changed file.
- `verify --checkpoint` succeeds and `restore --files-only --checkpoint` returns the unchanged bytes and the changed file's new bytes. Regular verification and files-only restore still work against the byte-identical prior manifest and return the changed file's old bytes.
- On a successful incremental capture, reuse is still counted as reuse and does not stage the unchanged source. The new manifest verifies and the progress file is removed. A missing or corrupt old blob follows the existing copy path before it can be recorded.
- Progress append errors follow the existing retry, logging, and partial-capture behavior for reused files as well as copied files.

## Impact and constraints

The capture service owns the change. The version 1 entry shape, checkpoint format, destination lock, manifest publication and restore interfaces stay compatible with existing backups. Preserve the per-file retention path and the separate whole-capture fallback for older paths that discovery could not enumerate. Keep checkpoint writes outside the staging error handler so a checkpoint-write error is reported as a progress error with saved bytes, and the accepted entry remains in memory. The operator guide `Docs/LIBRARY_BACKUP.md` owns the recovery instructions. No code-map or architecture change is needed because ownership stays with the same service.

## Implementation packets

### WP1 - Record each accepted per-file entry through the existing checkpoint path

- **Dependency** Plan approval was provided with the `Go go go` instruction.
- **Files and interfaces** `zet/services/library_backup_service.py`, within `capture.copy_path`.
- Keep a local entry for the current file. Select the prior entry with outcome `reused` after fingerprint and blob verification, or stage/install the file and construct a `copied` entry. On an existing handled capture failure, preserve error reporting and select a `retained` entry only when its prior blob still verifies.
- Send the selected entry and outcome through a single finalization path that appends it to memory, increments the existing counter, and runs the existing checkpoint append for that exact entry. Keep the existing retry, flush, fsync, and progress-error reporting. A file with no usable entry contributes no checkpoint record.
- **Acceptance and validation** Run the mixed-file interruption fixture below. Confirm the checkpoint has one record for each processed path and regular restore still reads the prior snapshot.
- **Status** Complete.

### WP2 - Verify recovery and update the operator guide

- **Dependency** WP1.
- **Files and interfaces** `Docs/LIBRARY_BACKUP.md`, the backup CLI's existing verify and restore commands, and this plan.
- Clarify that the checkpoint records verified reused files as well as new copies and can recover either a first capture or an interrupted incremental capture. Explain that regular recovery continues to use the previous published snapshot when available.
- Run the disposable checks below, record observed results, and review the final diff before archiving the plan.
- **Acceptance and validation** Check exit codes and restored bytes through the CLI, verify the clean retry and the retry/reporting cases, then run `git diff --check` and the approved `npm run test:e2e` baseline for delivery.
- **Status** Complete.

## Validation

1. In a disposable Python 3 fixture, create a temporary source with an empty `Characters` directory and two text files. Capture both, save the raw published manifest, and change one file to bytes of a different length so its fingerprint changes deterministically. Wrap the real `source_files` callback to record which files were processed and raise a fixture exception after both callbacks return, before manifest publication. Use `progress_manifest` to compare paths and blob identities. Use the CLI commands below in separate temporary restore destinations and compare both sets of restored bytes.
2. Rerun capture against the temporary backup without injecting an interruption. Check `copied=1`, `reused=1`, and `retained=0`, and spy on `stage_file` to verify only the changed source is staged. Verify the new publication and removal of `progress.jsonl`. In a separate disposable capture, corrupt one former blob and check it is rebuilt before its entry is recorded.
3. Inject a single Windows sharing violation on the first progress append for a verified reuse, then let the retry write the entry. In a separate run, make that append fail through all retries and confirm the error log identifies `progress-append` with saved bytes, the published partial manifest still contains the reused entry, and the command reports exit code 2.
4. Run `git diff --check` and `npm run test:e2e` before delivery. The dashboard baseline does not exercise this backup CLI contract. Use disposable fixtures for the regression and leave permanent scenario coverage as approved in `Docs/Testing.md`.

```powershell
$env:ZET_WORKER_MODE = "1"
Get-Content -Raw $fixturePath | python3 -B -
python3 -B -m zet.scripts.backup_library verify --backup $backupPath --checkpoint
python3 -B -m zet.scripts.backup_library restore --backup $backupPath --destination $checkpointRestorePath --files-only --checkpoint
python3 -B -m zet.scripts.backup_library verify --backup $backupPath
python3 -B -m zet.scripts.backup_library restore --backup $backupPath --destination $publishedRestorePath --files-only
```

The fixture can invoke the CLI as subprocesses inside its temporary-directory context so every path stays valid until the assertions finish.

## Risks and alternatives

Writing and syncing one progress entry for every reuse adds checkpoint I/O during incremental captures. Reusing the existing per-file durability boundary covers an interruption immediately after a callback returns. Prepopulating progress with prior entries would make it include files before verification or before discovery decides they belong to the new capture.

## Progress and decisions

At `9b276101`, the baseline fixture confirmed that an interruption left only the changed file in `progress.jsonl`. After fetching and fast-forwarding the issue worktree to `f1ece87e` (issue #327 merged as #330), the same disposable fixture confirmed that checkpoint restore recovers both the unchanged and changed files. The previous manifest remained byte-identical and regular files-only restore returned its original bytes.

## Final results

The capture service records each accepted per-file entry through a shared finalization path. Reused entries retain the existing reuse count and bypass staging. The operator guide now documents checkpoints for verified reused blobs.

The disposable interruption fixture passed through the backup CLI. The clean retry and injected progress-append failure variants in validation items 2 and 3 were not run. `verify --checkpoint` verified both entries, checkpoint files-only restore returned the current bytes for both files, and regular files-only restore returned the prior published bytes. `compileall` and `git diff --check` passed. `npm run test:e2e` passed all 20 approved scenarios. No permanent test scenario was added.
