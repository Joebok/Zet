# Library Backup disaster-recovery snapshot

Status is complete. Implementation is recorded on [Zet #300](https://github.com/Joebok/Zet/issues/300).

## Outcome

A weekly Windows Task Scheduler job can write a verified, selective snapshot of a
Zet library to a destination folder, including a locally synced Dropbox folder.
A restore command reconstructs a usable library under a new path. Preserve
completed selected and locked work first, then current character, costume,
Minor Character, story, scene, subscene and Fitting Room templates, animation
authoring data, and the authoritative image Inventory. Keep all four in each
successful snapshot. Preserve the last successful snapshot if any required item
fails, and give the scheduler a nonzero exit and a persistent diagnosis.

## What the code does today

- [Backup-Images.ps1](../../Backup-Images.ps1) recursively copies Markdown/text
  and calls [backup_image_manifest.py](../../zet/scripts/backup_image_manifest.py)
  for image paths. It misses active Character Asset Container boards and ordinary
  selected images, includes archived standalone Inventory rows, and omits JSON
  and SQLite. A failed enumeration prevents copying. Keep the existing script's
  interface and selective-copy behavior for its callers. Extract or share only
  compatible read-only discovery and path primitives.
- [UniverseService](../../zet/services/universe_service.py) owns the modern
  descriptor layout and legacy root discovery. [PathService](../../zet/services/path_service.py)
  and [LibraryReferenceService](../../zet/services/library_reference_service.py)
  own portable paths and registered legacy path fields. Dev staging already
  uses a read-only SQLite connection plus SQLite's backup and integrity APIs in
  [dev_environment_service.py](../../zet/services/dev_environment_service.py).
  Its data pruning and queue preparation serve a different purpose.
- The [entity repository](../../zet/repositories/entity_library_repository.py)
  and [entity service](../../zet/services/entity_library_service.py) own
  Inventory IDs, non-archived images, symbolic workflow locks, logical
  references, sets, usages and catalog publication receipts. Character and
  Narrative lock publication can span a catalog transaction and a JSON write.
  Follow [storage recovery](../../Docs/COMPONENTS/STORAGE_RECOVERY.md) for the
  receipt/journal boundary.

## Retention contract

Use an allowlist of authored stores and owner-specific saved references. A
required record or blob reported missing, unsafe or invalid makes the run fail
with its universe and owning record in the log. The planner continues inspecting
independent records and universes so one error yields a useful report. Staged
bytes can be reused on retry. Add each retained path once, preserving its
universe-relative location and the record identity that requires it.

| Owner | Preserve | Omit |
| --- | --- | --- |
| Universe and templates | Descriptors, including path format and style, current Character phase masters and costume/outerwear/expression sources, Minor Character `MinorCharacter.md` and saved workspace, current authoring settings and active accepted template revisions and their source bindings. Keep authored auxiliary/reference assets used by these records and species definitions. | Retired data archives, old source revisions with no active consumers, disposable previews and intermediate compiler output. |
| Character | [Active board](../../zet/services/character_asset_container_service.py) metadata, exact prompts and current recipes, completed selected image and current lock in either quality where the owner supports it, and authored inputs and frozen bindings required to keep that work usable. Include saved Identity Keys and locked Turnarounds via their owners. Inspect [legacy LocalAssets](../../zet/services/local_asset_store_service.py) per saved record for still-addressable locks and compatibility references. | Unselected gallery images, retry and review history, private refinement trials, recovery journals in the completed snapshot, and superseded locks unless independently retained as active Inventory assets. |
| Minor Character | [Template](../../zet/services/minor_character_templates.py) and [workspace](../../zet/services/minor_character_service.py), current Draft/Final selections, private STYLE locks or comparable local snapshots, and published lock bytes. Keep ordered saved authored references and selected image provenance. | Deleted workspaces, alternate renders, correction attempts and undo history. |
| Narrative | [Repository](../../zet/repositories/narrative_repository.py) story, scene and target documents, current authored layers, studies, continuity, pinned/imported visual inputs needed by those documents, and completed selections and locks in each supported board/quality. Keep both original artwork and any confirmed lettered PNG because [animation binding](../../zet/services/story_animation_service.py) uses the original to build layers. Keep authored zine layout metadata and its dependencies. Read supported legacy authored story sources and confirmed locks via existing ownership where present. | Other candidates, AI interview/revision attempts, obsolete pinned copies and reproducible zine outputs. Leave retired Scene Builder execution outside the restore. |
| Fitting Room | [Fit identity and scope, private template and authored render recipe](../../zet/services/fitting_room_service.py) so the named fit reopens with an empty board. | Every fit-owned image, including render outputs and design references. Remove the copied reference manifest entries, candidate and lock slots, and run/proposal state that would point at omitted payloads. Keep an independently saved Inventory asset under its Inventory identity. |
| Animation | [Editable animation specs](../../zet/services/story_animation_service.py), timings, labels, lyrics, bound artwork and separate lettering layers, referenced soundtrack bytes and other pinned assets still exposed for reuse. | Generated exports, MP4 worker state and AI attempt transcripts. |
| Image Generation | [Saved authoring boards](../../zet/services/image_generation_workspace_service.py), authored references, and completed selected results. Copy only the result fields and bytes the normal board reader requires from a selected job, including its real child index, prompt and seed. | Other child images, jobs with no retained result, AI request/retry payloads and queued work. |
| Inventory | A coherent copy of each authoritative SQLite catalog plus all non-archived standalone images and active workflow lock references. Preserve identities, aliases, set ordering, tags, usages and receipts. Keep archived tombstone rows when needed for relations or idempotency, with no archived blob. | Archived/OrphanedImages blobs, derived discovery indexes, previews, caches, and external queues or runtime state. |

Keep the metadata required to read or publish a retained item, including its
frozen prompt and ordered reference bindings. Exclude separate AI job history,
request envelopes, queues, scheduled renders/exports, and model/render caches.
When an included working document contains excluded candidates or history, make
a sanitized copy for the snapshot. Keep IDs, slot indices, ordering, settings,
and authored content represented by the current owner schema. Drop unsupported
legacy fields from projected AI-capable workflow records. Remove dangling
omitted entries and clear in-flight work through the owner's state contract. Rebuild derived
indexes after restore with the documented storage command. Source records and
images are read-only throughout.

## Snapshot and restore design

- A standard-library Python 3 CLI takes explicit `--source` and
  `--destination` paths. Support `capture`, `verify`, and `restore`. The
  source may be a universe or its container. A container archives all contained
  universes. Resolve both paths, reject overlaps and junction/symlink escapes,
  and use a marked, dedicated backup subdirectory within the supplied destination.
  Keep a bounded rolling log at the destination with record IDs, path and failure
  details. Send an unwritable log path to stderr. Run without constructing ZetApp or starting any workers.
- Store immutable blobs by SHA-256 and a single current manifest with a format
  version, capture times, source layout, and ordered relative-path, size and
  digest entries. Serialize capture, verify and restore for that destination
  using a local lock. Stage new files beside their final paths, stream and hash
  once while copying, then publish by atomic replace. Reuse present verified
  blobs. A prior matching file identity, size and high-resolution timestamps can
  avoid reopening an unchanged source under normal local filesystem use;
  rehash on ambiguous fingerprints and make full destination verification
  available. Metadata and required dependencies get consistency checks each run.
  After successful publication, reclaim only unreferenced blobs in the marked
  namespace. Failed runs never prune the current snapshot. This keeps one
  operator-visible snapshot, with no history interface.
- Begin with read-only SQLite snapshots and the owner records that determine
  eligibility. Query the copied catalog for Inventory and lock paths. Use
  SQLite's backup API with bounded retry and integrity/foreign-key verification
  on the copy. Compare catalog change markers on the same read-only connection
  and recheck source discovery, required metadata fingerprints and copied file
  identities before publishing. Handle an observed in-flight lock publication
  or inconsistent input with bounded retries, then a clear failure that leaves
  the previous snapshot available. Use the existing publication receipt and
  [workflow lock journal](../../zet/services/workflow_lock_journal.py) boundaries for these checks. Schedule during a quiet window.
  Consistency covers the supported writers and observed source changes, with no
  app-wide freeze or guarantee of a single filesystem transaction.
- Restore to a new empty path. Verify the manifest and blobs, materialize into
  sibling staging, run integrity and owner-reference checks, then publish the
  restored tree. Use the existing typed path serializer for recognised legacy
  fields; retain IDs, revisions, Inventory keys and relative paths. Run only
  deterministic, backup-specific orphan cleanup on copied records. If a
  required image is missing, do not clear its selection or lock to make the
  restore pass. Turn active attempts into the owner-supported inactive state so
  a restored workspace cannot replay work against an old queue.
- Sync is a separate step performed by the installed Dropbox client. Document
  the need to wait for sync and run `verify` against the recovered copy before
  relying on it. A cloud viewer may see out-of-order updates while syncing.
  The operator chooses the destination and schedule. The runbook records the
  Zet revision and compatible library format needed for a restore. A scheduler example and
  restore drill are part of delivery.

## Luna-sized implementation packets

### WP1 - Read-only capture inputs

- Dependencies are the retention and format decisions above. Own
  `zet/services/library_backup_sources.py` and compatible primitives shared
  with `zet/scripts/backup_image_manifest.py` and dev staging.
- Discover single-universe and container layouts. Resolve safe paths and load
  approved catalog versions with SQLite backup, change detection and integrity
  checks. Enumerate non-archived Inventory blobs using the catalog owner’s
  filename and symbolic lock rules. Reject any pending workflow lock journal
  before and during capture so an unresolved catalog receipt cannot be paired
  with an older owner record.
- Acceptance is a disposable mixed-layout fixture with a committed WAL row,
  standalone, symbolic and archived entries, archived-looking folders, and an
  out-of-root reference. Compare the copied database to the expected transaction
  and show that an invalid path or an unsettled publication has a scoped error.
- Validation uses disposable Python 3 fixtures and `git diff --check`. A
  committed WAL row and eligible Inventory image survived capture/restore, and
  a pending lock journal blocked capture while preserving the prior manifest.
  Status is complete.

### WP2 - Character, Minor Character and Image Generation records

- Depends on WP1's shared source and plan-entry contract. Use the Character,
  legacy local asset, Minor Character, Identity Key, Turnaround, Fitting Room
  and Image Generation owners in the retention table for path and state
  reference. Keep restore-only projections in the shared restore service because
  they have no live callers and must run together on staging copies.
- Select images by ownership and board membership, project only the retained
  records and add authored masters and required inputs to the plan. Fit entries
  project a usable empty private board. Freeze prompts, child indices and
  bindings that normal readers still use. Prefer existing pure owner helpers
  and introduce one only where the backup and live owner have the same contract.
- Acceptance is a mixed Draft/Final fixture with a working selection separate
  from a publication, a private STYLE lock, a supported legacy path, a selected
  child in a multi-child Image Generation job, and a named fit with no retained
  image. Compare bytes and assert omitted records cannot appear as live slots.
- Validation uses the disposable owner fixture plus the existing fast Character,
  Minor Character and Image Generation journeys during WP6. A selected locked
  STYLE candidate with a session-relative image path was captured, verified and
  restored, then reopened with its image bytes under the relocated session.
  Source discovery omitted the Minor Character `interviews/` directory while
  retaining the selected locked STYLE image.
  Image Generation request metadata was retained only for a completed selected
  child. A disposable fixture omitted incomplete request metadata and rejected
  request-path traversal.
  Status is complete.

### WP3 - Narrative and animation records

- Depends on WP1's shared source and plan-entry contract. Use the current
  Narrative repository, generation, scene-text and animation services for saved
  bindings. Keep restore-only projections in the shared restore service because
  they have no live callers and must run together on staging copies.
- Capture authored story/scene/subscene and study metadata and the selected,
  locked and pinned images on which it depends. Project candidates, zine
  layouts, and animation specs and referenced assets with their original IDs,
  timing, layering and soundtrack bindings.
- Acceptance is a selected subscene, a locked lettered assembly with original
  and finished bytes, and an animation with separate layers and a soundtrack.
  A disposable restore can read the restored workspace, compile animation HTML,
  and resolve the saved zine source after relocating the library.
- Validation uses the disposable fixture and the existing Narrative finishing,
  animation and zine journeys during WP6. A moved-library fixture reopened a
  selected subscene and locked lettered assembly, verified original/finished
  image bytes, pinned a soundtrack, compiled animation HTML and resolved the
  zine source. A separate animation fixture retained only the active soundtrack
  and removed an obsolete unreferenced audio asset on restore. Status is
  complete.

### WP4 - Publish and verify the snapshot

- Depends on WP1 for catalog capture and WP2/WP3 for the full plan.
  Own `zet/services/library_backup_service.py` and the capture/verify entry
  points of `zet/scripts/backup_library.py`.
- Implement the destination marker, lock, consistent planning/capture, immutable
  blob reuse, manifest replacement, safe reclamation, bounded retries and
  logging/exit codes suitable for Task Scheduler. Verify hashes and required
  catalog integrity on demand without changing the backup.
- Acceptance is an unchanged second run that writes no image bytes and a
  changed third run that transfers only new image bytes. Interrupt a copy or
  manifest replacement, simulate a mid-run source edit, and show the previous
  snapshot still verifies. Concurrency, read-only/unavailable destinations,
  missing blobs and digest mismatches produce actionable errors.
- Validation uses disposable CLI interruption and failure fixtures plus
  `python3 -B -m zet.scripts.backup_library --help`. Status is complete.

### WP5 - Restore to a different path

- Depends on WP4's format and WP2/WP3's owner projections. Own the restore command
  and `zet/services/library_backup_restore.py`.
- Materialize the verified manifest under a new, empty destination. Validate
  path containment, catalog and linked files before publishing. Use typed
  portability and owner-aware cleanup only on the staging copy. Preserve
  originals on any failure. Open the restored data with local fixture settings
  and no live queue or recovery services.
- Acceptance is a successful round trip of two isolated universes. Reopen
  Character, Costume, Minor Character, Fitting Room, Narrative and Animation,
  resolve working selections, lock images and Inventory aliases/sets, and
  confirm excluded history cannot be replayed. Reject a damaged blob, traversal,
  or occupied destination without publishing a partial restore.
- Validation uses a disposable full capture/verify/restore fixture and exact
  image digest comparisons. Status is complete.

### WP6 - Operator runbook and final checks

- Depends on WP1 through WP5. Own a new `Docs/LIBRARY_BACKUP.md`, links from
  [Index](../../Docs/INDEX.md) and the [Library component](../../Docs/COMPONENTS/LIBRARY.md),
  [Code map](../../Docs/CODE_MAP.md) and [Testing](../../Docs/Testing.md) updates,
  and a short ADR for the selective, resumable snapshot format.
- Document Windows Task Scheduler arguments using absolute paths and the
  verified interpreter, quiet-window behavior, logs and nonzero exit codes,
  Dropbox sync and verification, and restoring into an isolated library before
  any production cutover. Record observed checks in this plan and archive it.
- Run `npm.cmd run test:e2e` with `ZET_WORKER_MODE=1` on the existing isolated
  baseline, the disposable checks above and `git diff --check`. The baseline
  covers regular Character publication and source reuse, Minor Character
  lifecycle, Image Generation publication, Narrative lettering and animation,
  zine compilation and Inventory byte preservation. Snapshot contents, damaged
  destinations, interruptions and relocated restore require disposable checks.
  Use no permanent test expansion without Joe's approval.
- Acceptance is a documented fixture restore with known logs and exit codes, the
  existing baseline passing, and an operator able to configure the scheduled
  invocation with a chosen folder. Status is complete.

## Approved decisions

Use one current manifest with incremental local blob reuse, and make an explicit
restore command part of the feature. Keep current Draft selections as well as
Final work when a workflow allows them. Treat a separately saved non-archived
Inventory entry as retained work. Keep Fitting Room templates and setup, with the
room's image and reference slots empty after restore. A fault in a required
artifact retains the previous complete snapshot and reports the current run as
failed. Production backup runs, scheduling and restore cutover can be authorized
separately once the script is ready.

Planning was based on fetched main at `aeb6a294`, repository source and the
approved scenario inventory. The plan was implemented on the issue branch.

## Implementation checkpoint

The implementation keeps the approved service/CLI boundary. Owner projections
remain together in `library_backup_restore.py` rather than in separate
Character and Narrative adapters. No live workflow calls them and all are
applied to one staged restore tree, so splitting them further would add service
interfaces without independent ownership or callers.

The implementation adds `zet/services/library_backup_sources.py` for discovery
and file primitives, `zet/services/library_backup_service.py` for marked
destination setup, blob reuse by content hash, atomically published manifests,
locked capture and verification, and `zet/services/library_backup_restore.py`
for staged restore and workspace projection. `zet/scripts/backup_library.py`
is the command-line entry point. The services check integrity of restored Inventory
catalogs via the SQLite backup API, scoped restore paths, an empty-destination
check and bounded failure logging. The existing image manifest now omits archived
Inventory blobs. Selected and locked image discovery covers current Character
Asset Container, Minor Character, Narrative and Image Generation workspaces. A
restore rebases absolute paths inside the library, removes unselected candidate
references from Character, Minor Character and Narrative boards, keeps only the
selected Image Generation slot and its completed result, and resets Fitting Room
attempts, candidates and private references while preserving the fit template
and board recipe. Synthetic capture/verify/restore fixtures passed. The approved E2E baseline passed
all twenty scenarios and `git diff --check` passed after implementation changes.

Restore sanitizes retained workflow metadata through current owner schemas and
rebases registered library paths. A disposable fixture captured, verified and
restored workflow records to a different path, then opened them through
`ZetApp.from_config` with general-chat recovery disabled. The restored locked
Character selection, Costume template, Minor Character, empty Fitting Room,
Narrative targets, authored Animation, Inventory asset/set, and logical
reference were exercised through their owners. Capture is a file-level snapshot
rather than an app-wide transaction. Operators should verify a synced copy
before relying on it.
Additional disposable snapshots injected stale Character retry fields,
Narrative job/interview records, a Fitting Room attempt and Animation interview
history. Restore cleared these fields, removed dangling Narrative candidates,
and retained records reopened successfully. These checks exercise representative
projected records.
An extended owner-projection fixture also injected transient fields into Quick
Character, Image Generation, Fitting Room, Minor Character, Character, Narrative
target and Animation records. Selected image bytes survived, unselected Quick
Character and Image Generation bytes were omitted, and the injected job/history
fields were cleared. The fixture exposed an unrecognized Quick Character
top-level `history` field. Joe confirmed unsupported legacy data can be dropped.
Restore now projects Character containers, Quick Character, Minor Character,
Narrative story/scene/target/study records, Image Generation workspaces and jobs,
Fitting Room records, and Animation metadata through current owner schemas while
retaining authored fields in those schemas. Unsupported legacy fields are
intentionally dropped.
A source-discovery fixture confirmed the Minor Character transient `interviews/`
directory, including text and image evidence, is omitted while the selected
locked STYLE candidate image is retained.
Narrative Study assistance request/result folders and session/archive fields
are excluded while authored study text is retained. Narrative Story Wizard and
Image Reconstruction draft AI workspaces are excluded. Disposable fixtures
verified those directory and record boundaries.
Use the backup as an additional recovery copy. Follow the runbook to verify a
synced backup and inspect a restore before any production cutover.

WP1 image and SQLite capture has been exercised with disposable fixtures. WP2
selected workflow retention passed disposable Character, Minor Character,
Identity Key, Turnaround, Fitting Room and Image Generation checks, including a
session-relative locked Minor Character STYLE image round trip. WP3 animation
payload discovery is implemented. WP5 restore pruning and path rebasing are
implemented. A moved-library app startup and
disposable owner reads passed for a locked Character selection, Costume
template, Minor Character, empty Fitting Room, Narrative targets, authored
Animation, Inventory asset/set and logical reference.
WP4 source fingerprinting, verified blob reuse, successful-capture pruning,
SQLite consistency checks and destination locking are implemented. Disposable
checks confirmed incremental capture, writer serialization, mid-capture change
rejection and prior-manifest preservation. A second source enumeration now
rejects changes to the set of eligible files before manifest publication. Saved
auxiliary resource image paths are included through their owning index, with a
disposable fixture confirming capture. Source fingerprints include file
identity, and cached blobs are reused only for the same source root. A
disposable selected Image Generation fixture confirmed unselected child bytes
and submission payloads are removed while retaining the selected index, image,
prompt and seed. Simulated capture interruption retained the old manifest, and
simulated restore interruption left no published partial directory. A
two-universe selected-image round trip passed. Pipeline candidate runs and
repository `_backup` metadata are now excluded, confirmed by a disposable
fixture. Unselected Image Generation job subtrees, including prompts, are also
omitted. Quick Character sessions retain selected candidates and their required
references while removing unselected candidates and interview history. Character
and Costume Wizard sessions, Image Catalog AI drafts and Recent Renders history
are excluded. Restore now uses `migrate_library_document` for registered library
paths, rejects unresolved retained references and leaves untyped prose intact.
A disposable Character and Minor Character fixture confirmed selected frozen
request bindings retain their required reference images while queue attempt IDs
are cleared. A Narrative fixture confirmed selected input retention, interview
and job history removal, and candidate-slot cleanup.
A disposable selected-board fixture verified the relocation boundary. Container
restore encodes portable references under each owning universe, confirmed with
a two-universe fixture. The installed CLI capture, verify and restore commands
passed a disposable subprocess round trip. The approved E2E baseline passed all
20 scenarios after the latest code change, and relative links in the new
plan/runbook/ADR were verified. Unsupported legacy fields are removed by the
final owner projections. A disposable projection check confirmed representative
authored prose, prompts, saved-source FYI, selected image bytes, and inactive job
state survive while injected legacy fields are dropped. The approved E2E
baseline passed all 20 scenarios after the final projection change. One earlier
rerun hit a transient Windows file-read `PermissionError` in Image Reconstruction
with the other 19 scenarios passing. The following run passed all 20.
