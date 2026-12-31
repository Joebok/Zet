# Library backup

`python3 -B -m zet.scripts.backup_library capture --source <library-or-container> --destination <backup-folder>`
creates a marked `ZetLibraryBackup` directory in the chosen destination.
Keep the destination outside the source library. The command rejects overlapping
paths to prevent the backup from being captured into itself.
`verify --backup <destination>/ZetLibraryBackup` verifies each content-addressed
file. `restore --backup <destination>/ZetLibraryBackup --destination <new-empty-folder>`
restores the snapshot into a new directory. Use an installed Python 3 interpreter.

The capture command copies authored JSON, Markdown, text and SQLite records,
Inventory images, locked Final images recognized by the legacy image manifest,
and image paths selected by current Character, Minor Character, Narrative and
Image Generation workspace records. On restore it retains selected and locked
Character, Minor Character and Narrative board candidates, removes other
candidate references, rebases library-rooted absolute paths, and clears
Fitting Room image references while preserving the fit template and recipe.
Character and Minor Character selected work keeps its frozen request bindings
and required reference images while clearing retry/queue state.
Narrative targets retain selected/locked candidates and required render inputs,
while removing interview, LLM job and review history and dangling slots.
Restore uses Zet's registered library path fields within each owning universe
and fails if an included record points to an unavailable library dependency
after pruning.
Bound animation artwork, lettering layers and soundtrack files are included
from the saved animation specification. Image Generation jobs without a selected
result are excluded. A selected job is projected to its selected child results
and frozen prompts/seeds, with submission payloads and other child images
removed. The restored board keeps its selected slot.
Pipeline candidate runs, attempt/history folders and repository `_backup`
directories, Character/Costume Wizard sessions, and Image Catalog AI drafts are
excluded, along with Recent Renders history. Selected Quick Character candidates
retain only their selected image, frozen prompt, and required references.
Unselected Image Generation job subtrees, including their prompt documents, are
omitted.
Animation interview history is cleared. Narrative Study assistance requests,
results and session archives are omitted while authored study content remains.
Narrative Story Wizard and Image Reconstruction draft AI workspaces are omitted.
Historical `NarrativeBoardBackups` migration snapshots are omitted.
SQLite catalogs are captured through the
SQLite backup API and checked for structural integrity. Existing
verified content-addressed files can be reused across captures when their source
fingerprint is unchanged. Changed content is staged and hashed. Windows sharing
violations on the destination are retried up to three times with increasing
delays. Logs identify the operation and whether blob bytes
were saved. A cleanup lock after verified blob installation leaves the blob
available and is logged as a saved copy. Each verified copy or reused blob is
recorded in `ZetLibraryBackup/progress.jsonl` during capture.
Progress appends are retried
too, and a persistent append failure is logged while capture continues with its
in-memory entry. A completed run publishes `manifest.json` and removes that
progress file. Temporary-file and stale-blob cleanup failures after publication
are logged without invalidating the published manifest. Missing or changing
files are reported in `backup-errors.log` while other files continue copying.
If a prior blob cannot be read, capture tries to stage that file from the source.
An unreadable prior entry is omitted when it cannot be recovered, and other files
continue into a verifiable partial manifest. Readable prior entries are retained
only after their digest and size are checked.
Exit code 0 means a clean capture, 2 means a usable partial capture, and 1 means
the capture could not publish a usable manifest. An extensionless referenced PNG
is eligible. Captures can run while Zet is active. Files published after their
owner is scanned can appear in a later capture.

If a first capture stops before publication, use `verify --backup
<destination>/ZetLibraryBackup --checkpoint` to inspect its recorded files.
Use `restore --backup <destination>/ZetLibraryBackup --destination
<new-empty-folder> --files-only --checkpoint` to extract them. For a published
backup whose workspace records need repair, `restore --files-only` extracts the
verified files for manual recovery.
Checkpoint file recovery reports any unavailable blobs and exits with code 2 when
it skips them.

Configure Windows Task Scheduler to run `python.exe` with `-B -m
zet.scripts.backup_library capture --source <library-or-container> --destination
<backup-folder>` as arguments. Use absolute paths, select a quiet period when
possible, and set Task Scheduler's **Start in** directory to the Zet checkout
so the module resolves. Check the process exit code and `backup-errors.log`
after each run. Destination storage must have room for the snapshot and newly changed
files. Keep Dropbox synchronization enabled and wait for sync to settle before
using a remote copy. Run `verify` after synchronization.

Restore to a new, empty destination and verify that directory before pointing
Zet at it. Rebuild derived machine-local indexes using the storage maintenance
commands in [Development](DEVELOPMENT.md). Do not point a production runtime at
the restored library until the restore has been inspected.

## Current coverage boundary

Restore projects Character containers, Minor Character, Quick Character,
Narrative story/scene/target/study, Image Generation, Fitting Room, and Animation
records through their current owner schemas. Unsupported legacy fields are
dropped while current authored content and retained selection metadata remain.
This policy may remove data written by older workflow versions. The disposable
restore drill and existing E2E baseline validate representative owners, but do
not cover every owner's authored dependency or every saved record shape. Treat
the snapshot as an additional recovery copy until the documented restore drill
has been run against the intended library and destination. See the
[completed implementation plan](../plans/completed/issue-300-library-backup.md).
