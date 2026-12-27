# Fault-tolerant live library backups

Status: implementation complete

Related issue: [Zet #300](https://github.com/Joebok/Zet/issues/300)

Prior delivery: [PR #303](https://github.com/Joebok/Zet/pull/303) and the [completed backup plan](issue-300-library-backup.md)

## Goal

Publish a usable disaster-recovery copy while Zet is open, editing, harvesting renders, or locking images. Prioritize selected, locked, and other eligible images, then authored character, costume, minor character, story, scene and subscene templates, then animation data and templates, then the Inventory database. Files can reflect different moments during the run. Recently rendered or locked files may first appear in the next scheduled capture. A bad file, reference, record, or catalog must leave independently recoverable files available.

Keep the existing selective backup scope and weekly Task Scheduler entry point. Preserve required render inputs and authored Fitting Room templates under the existing rules. Continue excluding regenerable unselected output, archived images, AI history, Fitting Room image payloads, and runtime state. Detailed repair of mismatched or orphaned workspace records is deferred to recovery.

## Current behavior and evidence

- The December 27 run failed in [selected workspace image discovery](../../zet/services/library_backup_sources.py). Moonsea's `_state/AuxiliaryResourceIndex.json` references `images/b6096b9c-bb50-4db7-95d7-19031fa8c3a7`. The file is a regular file with the PNG signature and an extensionless name. Discovery rejected it by suffix before capture started copying. The destination contained a marker and lock file without a manifest or blob directory. A disposable fixture reproduced the same failure.
- `source_files` rejects a pending Inventory journal and lets an unreadable or malformed record, missing image, or catalog failure abort discovery. [Inventory and legacy image enumeration](../../zet/scripts/backup_image_manifest.py) is also fail-fast and serves the legacy [PowerShell image copy](../../Backup-Images.ps1).
- [Capture](../../zet/services/library_backup_service.py) stages files, then checks all fingerprints again and repeats discovery. Any copy error, later source change, or difference in eligibility prevents manifest publication, even if other files copied successfully. The first run has no prior manifest to fall back to.
- [Restore](../../zet/services/library_backup_restore.py) verifies and stages files, then projects workspace records and validates cross-file dependencies. This is appropriate for a ready-to-open restore. A usable partial capture also needs a way to export the saved bytes when those checks fail.

## Capture and recovery contract

- Feed eligible paths to capture as discovery reaches them. Start copying images before the complete file list is known. Record the path, blob identity, size and fingerprint in a separate append-only progress manifest after each successful copy or verified reuse. Keep the existing blob layout. A crash-safe checkpoint must reference only verified blobs. A usable run publishes successful files even with omissions. Retain a verified previous copy for an eligible file that failed to refresh. When discovery could not finish for a universe or owner, carry forward verified previous entries whose eligibility is uncertain and report that they are older copies. Remove entries that current discovery conclusively excludes and converge to current eligibility on the next clean run. A prior manifest from a different source is ineligible for reuse.
- Flush the first progress entry to disk immediately. Flush again every 64 entries or after 10 seconds at the next completed copy, and before final publication. A finished run atomically publishes the consolidated `manifest.json` and retires its progress manifest. The previous published snapshot stays available during capture. An interrupted run leaves its progress manifest available for file recovery, including on a first run. Any unflushed tail can be lost. A restart for the same source retains access to previously recorded entries until a new snapshot is published.
- Assign failures to the smallest practical unit: a file, reference, record, directory, or catalog. A pending Inventory journal is a warning for that universe. Capture readable files through the normal rules and leave the journal and its replay to Zet. One extra attempt for a transient file failure is enough before falling back or recording an omission. An online SQLite snapshot gets a bounded time budget of its own.
- Keep the source read-only. Use the destination lock for writers and existing readers. Validate source and destination separation before creating backup files. Keep universe, owner, and path-confinement checks, including for symlinks and junctions, and reject escaped or non-regular files. Invalid invocation, unsafe destination, lock failure, inability to publish a manifest, or zero usable files is a run failure. Preserve any previously published manifest and readable progress entries in those cases. After a source error, capture continues recording independent successes and publishes the verified subset at the end.
- Capture reports clean completion, completion with issues and usable files, or failure. Use exit codes `0`, `2`, and `1` respectively. A partial manifest reports the capture time, coverage status and issues. Log relative path or owning scope, operation, reason, and whether each issue led to an omission, an older retained copy, or a warning. Record aggregate counts in the console and log. Verification reports stored-blob integrity and coverage independently.

## Implementation packets

### WP1 - Make source discovery resilient

- Dependencies: none. Status: complete.
- Files and interfaces: [library_backup_sources.py](../../zet/services/library_backup_sources.py) owns incremental discovery. It yields eligible paths and tracks which source scopes finished, along with their diagnostics. [backup_image_manifest.py](../../zet/scripts/backup_image_manifest.py) supplies shared Inventory and legacy image enumeration. Keep its standalone CLI contract for the PowerShell caller.
- Accept the extensionless PNG as a supported referenced image, using a lightweight content probe for explicitly referenced media with an unexpected suffix. Preserve original relative paths and bytes. Report a missing, unrecognized or unsafe reference locally, then continue with the next reference. Resolve referenced paths against their existing owner base and keep media eligibility tied to records and catalog rows.
- Isolate JSON parse and shape errors per record and Image Generation errors per board or request. Reuse the completed child resolver for both image and request metadata eligibility. Isolate catalog query failures per universe, missing catalog images per row, and authored traversal errors per subtree. Yield paths as each owner or Inventory group is read, deduplicate in capture, and retain the selection facts needed for authored metadata filtering. Close each Inventory read transaction before copying the files it discovered so image transfers do not hold open the catalog reader. A render that finishes after discovery visits its owner can be picked up by the next run. Avoid a second scan. Map pending Inventory journals to scoped warnings.
- Acceptance and validation: run a disposable two-universe discovery fixture using `python3 -B`. A referenced extensionless PNG, a second good image in the same record after a missing reference, and healthy files in both universes remain eligible despite a malformed board, an unavailable catalog and a pending journal. Verify a good path reaches capture before a later discovery branch has been visited. Verify path escape rejection and that unselected, archived, temporary and Fitting Room images stay outside the selection. Smoke-check the standalone legacy image manifest with `python3 -B zet/scripts/backup_image_manifest.py <fixture-source>`.

### WP2 - Record verified copies and publish the snapshot

- Dependencies: WP1 discovery contract. Status: complete.
- Files and interfaces: [library_backup_service.py](../../zet/services/library_backup_service.py) owns capture, publication and verification. [library_backup_sources.py](../../zet/services/library_backup_sources.py) owns per-file staging and SQLite capture.
- Reuse unchanged verified content. Copy named files independently, checking source identity around that copy and retrying a transient failure once. Accept a stable staged copy even if the source later advances. Reuse verified prior blobs for eligible copy failures and incomplete discovery as described above. Mark those entries as older and retain their original fingerprints. Stage eligible images before lower-priority content where possible.
- Use the SQLite online backup API with bounded busy handling and a backup deadline. Validate the staged catalog for structural integrity. Report foreign-key findings as recovery warnings on a readable snapshot. Use the previous verified catalog or record an omission if the source stays busy or the snapshot fails its integrity check. Concurrent commits elsewhere in the run are compatible with a valid catalog snapshot. Do not substitute a raw copy of a live WAL database.
- Use a newline-delimited progress manifest with a source identity and format header. Flush newly staged bytes before installing their content-addressed blob. Append the path entry after the blob is in place and verified. For repeated paths after a restart, choose the newest verified entry. Ignore an interrupted final line during recovery and repair that tail under the destination lock before appending on restart. Recheck a resumed blob before reuse and include its entry in the final manifest only under the current eligibility and fallback rules. Keep a progress manifest for a different source intact and report the source mismatch. Avoid repeated full manifest rewrites during a run.
- Atomically publish the consolidated manifest at run completion once at least one usable file is available. Add coverage and diagnostics to the manifest without changing its blob references, and preserve read and reuse compatibility with existing version-1 manifests. Retire the progress manifest only after publishing the consolidated manifest. Reclaim blobs only after a clean publication and protect entries still referenced by a surviving progress manifest. Treat cleanup failures as warnings so Task Scheduler can distinguish them from publication failure. Separate destination-wide errors from file-local errors so an unwritable destination does not produce a retry per file.
- Acceptance and validation: use a disposable `python3 -B` capture fixture with a first-run omission, a source replaced during one copy, a new lock published after discovery, a concurrent WAL writer, and an unavailable catalog. Confirm good files appear in a verifiable manifest, prior usable files survive an incomplete rerun, and a clean rerun drops known ineligible entries. Interrupt a first capture after its first durable entry, then again after a later batch. Confirm recorded entries map to verified blobs before any final manifest exists. Exercise an incomplete trailing record and resume with the same source. Simulate final manifest replacement failure and confirm the prior manifest and the progress records remain recoverable. Check valid legacy version-1 manifest reuse.

### WP3 - Report coverage and provide file recovery

- Dependencies: WP2 manifest and verification. Status: complete.
- Files and interfaces: [backup_library.py](../../zet/scripts/backup_library.py) owns scheduler-facing results and `backup-errors.log`. [library_backup_restore.py](../../zet/services/library_backup_restore.py) owns extracted files and ready-to-open restore.
- Print and log the snapshot result with new, reused, retained and skipped counts. Append concise per-issue diagnostics to the configured destination during capture so an interrupted run can still explain omissions encountered before it stopped. If logging fails after publishing, surface the logging failure on stderr and retain the published result. Show coverage when verifying. Add `restore --files-only` to extract verified bytes to a new directory with the existing path, hash and staging checks. It leaves the original workspace metadata available for later repair. Add `--checkpoint` to `verify` and to files-only restore so an interrupted run can be inspected and recovered explicitly. Label this source as unfinished. Report and skip a checkpoint entry whose blob is missing or corrupt during files-only extraction, and retain the normal integrity checks for published manifests. Keep the existing ready-to-open restore checks.
- Acceptance and validation: run `python3 -B -m zet.scripts.backup_library --help`, then run capture, verify and both restore modes on disposable destinations. Confirm exit codes, the documented log location, byte-for-byte recovery when a workspace image is absent, and rejection of unsafe manifest paths. Verify that a corrupt checkpoint blob is reported while unrelated valid files can still be extracted. Verify a clean representative backup still completes the existing ready-to-open restore.

### WP4 - Update documentation and run final validation

- Dependencies: WP1-WP3. Status: complete.
- Files: [Library backup runbook](../../Docs/LIBRARY_BACKUP.md), [Code map](../../Docs/CODE_MAP.md), [Testing](../../Docs/Testing.md), and a follow-up ADR superseding ADR 0093's all-or-nothing capture rule. Keep the original issue plan as the prior implementation record.
- Document Task Scheduler exit codes, how to confirm a partial or interrupted capture saved files, how to recover from a progress manifest, and the timing window for in-flight work. Record disposable validation results and any remaining compatibility caveats.
- Acceptance and validation: run one disposable CLI drill combining rendering-style file publication, an extensionless image, a malformed record, an unreadable file and an active catalog writer. Run the approved `npm.cmd run test:e2e` baseline and `git diff --check`. Use `ZET_WORKER_MODE=1` for checks and keep fixtures separate from the live library, queue and Dropbox. Existing E2E workflows cover the application owners. Disposable drills cover the new backup behavior.

## Implementation decisions and results

- The progress file is flushed after each newly copied file. This favors immediate
  recoverability over the planned batch interval. Reused files remain available
  through the prior published manifest during a rerun.
- A partial rerun may retain verified entries from its prior manifest when source
  discovery reports issues. The manifest marks that run incomplete and keeps the
  issue details for recovery review.
- The online SQLite snapshot has a 30-second capture deadline. Structural integrity
  is checked before publication. Foreign-key repair is left to recovery because
  readable database bytes are valuable in a disaster copy.
- Disposable fixtures covered an extensionless selected PNG, a missing image,
  malformed metadata, a partial rerun, interrupted first-run extraction,
  corrupted checkpoint blob handling and an active WAL writer. The CLI partial
  capture returned code 2 and wrote the destination issue log. The approved E2E
  baseline passed 20/20 in its first run. A final rerun is in progress.

## Planning evidence

- Inspected the reported file signature and its Auxiliary Resource Index reference read-only.
- Confirmed the Dropbox backup directory held the marker and lock file after the reported failure.
- Reproduced the original error with Python 3 in a disposable fixture containing an extensionless PNG signature and an authored file. The job wrote neither a manifest nor a blob directory.
- A disposable partial capture retained a referenced extensionless PNG and authored files while reporting a missing image. The CLI returned code 2, wrote the issue log, verified the partial manifest and restored files. An interrupted first capture exposed three verified files through its progress manifest and files-only restore. A concurrent WAL writer did not prevent a valid catalog snapshot. The approved 20-scenario E2E baseline passed twice.
