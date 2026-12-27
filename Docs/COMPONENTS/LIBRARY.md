# Library, universes, and discovery

## Explicit Inventory universe

Inventory HTTP operations require a universe header or query. Missing, blank,
unknown or conflicting context returns JSON HTTP 400 before route execution.
`zet/web/inventory_context.py` owns the guarded direct and consuming workflow
families, including file serving and retained publication/deletion paths.
Equal header/query values are accepted; no other catalog is searched as fallback.

`inventory_client.js` owns common browser URLs, image-file conversion, asset reads
and raw imports for a captured workspace owner. Shared inputs/pickers require that
context. Import dialogs and the entity-picker bridge check their captured owner.
Eligibility, protection and persistence remain with existing domain services.

Offline `migrate_image_catalog` accepts `--universe` or binds configured selection
through `UniverseService` before migration. Other offline tools retain explicit
roots or bound app configuration. No migration runs automatically. See
[ADR 0066](../DECISIONS/0066-explicit-inventory-universe.md).

`python3 -B -m zet.scripts.manage_storage --config <config.toml> --library-breakdown`
prints a bounded read-only inventory of the configured library root, its direct
child directories and their immediate subdirectories. Parent and child totals
overlap. It reports logical size,
modification-age bands, inaccessible and linked paths, and hard-linked file
identities found within the scanned tree. Truncated or inaccessible scans are
marked incomplete, and linked roots are not followed. Logical lengths do not
establish physical allocation. File identities detect hard links, not equal
content, and the report does not identify files as safe to remove.

Touch import/paste presentation follows [Dashboard UI](DASHBOARD_UI.md). Clipboard
images use existing file-input handlers and server validation; catalog ownership
and replacement protections remain unchanged.

## Image Generation prompt staging

Add and Replace stage the saved generation prompt and negative prompt, with editable
review fields. An upsized Final uses its source Draft's prompt. New upscale jobs
freeze these descriptions in `upscale_source.inventory_prompts`; older jobs follow
their saved upscale source link within the universe. Missing legacy source metadata
leaves empty fields with an explanation and permits manual entry. Storage errors
retain the existing error behavior. Actual render prompts and inputs remain in
production evidence separately from Inventory descriptions.

The workspace `inventory-metadata` action resolves these defaults on demand with
slot/assignment fencing. Add defaults to the current generation asset name;
replacement retains the target name, keys, tags, and existing confirmation guards.
Existing Inventory records are not backfilled.

## Inventory replacement and detail editing

The detail editor keeps name, preferred reference key, and Tags together. It omits
entity links, set membership, and facets from normal editor PATCH requests;
existing relationships and automatic workflow writes remain intact. These values
still contribute to scene search. The Minor Character workspace owns its own
Inventory intake; the former detail-page handoff is removed.

`EntityLibraryService.replace_asset` and `apply_generated_image` share
`_replace_image`: file/clipboard and generated replacements keep the same asset ID,
keys, and metadata. The service writes a new file revision and a catalog receipt,
retaining earlier bytes. Generated replacements adopt the reviewed Inventory prompt and retain
captured reference files independently of the generation workspace. File/clipboard
replacement retains editable descriptions without claiming a known render prompt.

Asset detail and list payloads expose `replacement.allowed`, `reason`, and `version`.
The paged asset route accepts `replacement_only` for the target picker. Image PUTs
require `expected_version` and `operation_id`, with optional `source` of `upload`
or `clipboard`. Generated `inventory-update` requests add `target_asset_id` and
the same version/operation fields to their slot and assignment. The retained
standalone job `/apply` adapter requires the same explicit target and confirmation.
Malformed confirmations fail; changed targets and protected workflows return a
conflict. Identical retries do not create another revision.

Publication checks the reviewed target, not the generation source's historical
checksum. Workflow-owned/pipeline images still change in their own workflow.
Direct/key references resolve the current revision; saved Narrative backdrop
snapshots retain their bytes. [ADR 0063](../DECISIONS/0063-inventory-image-replacement.md)
owns this decision; [Data model](../DATA_MODEL.md#inventory-replacement-records)
describes receipt storage.

This component owns library service interactions. [DATA_MODEL](../DATA_MODEL.md) owns store layouts and identifiers; [INVARIANTS](../INVARIANTS.md) owns isolation/integrity contracts.

## Entry points and responsibilities

- [UniverseService](../../zet/services/universe_service.py): discover/select/create universes and bind configuration. [ZetApp.from_config](../../zet/app.py) constructs the bound services. [create_app](../../zet/web/app.py) caches per-universe apps and binds requests through header/query context.
- [EntityLibraryService](../../zet/services/entity_library_service.py) and [EntityLibraryRepository](../../zet/repositories/entity_library_repository.py): authoritative images, entities/variants, reference sets, descriptors/facets/tags, stable logical references, usage, merge/archive/replace workflows. [LibraryDeletionService](../../zet/services/library_deletion_service.py) coordinates removal with local workflow sources and the entity catalog.
- [ImageCatalogService](../../zet/services/image_catalog_service.py) and [ImageCatalogRepository](../../zet/repositories/image_catalog_repository.py): a separate record-oriented catalog combining managed metadata and existing pipeline/story images. It remains wired into app/story reference services; entity SQLite has not replaced every catalog consumer.
- [LibraryIndexService](../../zet/services/library_index_service.py)/`LibraryIndexReconciler` and [LibraryIndexRepository](../../zet/repositories/library_index_repository.py): derived local generations for dashboard paging, source payload reuse, errors, work/history, and compilation dependency fingerprints. `ZetApp._indexed_list_rows` supplies additional list rows; record catalog writes request a coalesced background refresh.

`LibraryIndexRepository._run` validates the current schema/library metadata with
read-only queries before ordinary access. It runs schema creation/upgrades only
when metadata is absent or outdated; the index path remains a per-library derived
cache. This reduces avoidable writes during summary reads without changing
reconciliation transactions or the authoritative entity catalog.

## Inputs, outputs, and flow

Configuration selects a library container; a universe descriptor binds the creative root. Imports/publications validate image bytes and store image metadata/relationships. Logical references provide durable consumer bindings. Story reference resolution combines entity and record/pipeline sources into [ImageReferenceRow](../../zet/models/story.py) data, including availability/reason and source identity. Local approved character images are published through [LocalAssetStoreService](../../zet/services/local_asset_store_service.py).

Reconciliation scans authored/queue sources, fingerprints content, reuses cached parses, records malformed sources as errors, builds a generation, and publishes it for queries. Replacement snapshots become visible transactionally; successful publication retains the newly active generation and prunes obsolete parsed-source revisions and compilation dependencies. Completed summaries are deduplicated by job ID and limited to configured retention (seven days by default). Index file free pages are returned to the OS only by explicit offline compaction; ordinary publication bounds rows, while `manage_storage --compact-indexes` performs `integrity_check` and `VACUUM`. HTTP results retain cursor/generation/freshness behavior; rebuilding a cache is different from migrating the record catalog or backing up entity SQLite.

Workflow locks use one symbolic Inventory ID per asset slot. The entity catalog
stores its current candidate and a universe-relative path to the locked output.
Unlocking removes the current binding. Relocking the slot reuses its ID. Imported
images retain their own managed files. See [the Inventory lock ADR](../DECISIONS/0049-symbolic-inventory-locks.md).

## Failure modes and extension points

Library-owned typed JSON path fields are stored in portable format version 1 relative to the owning universe and resolved by the shared [LibraryReferenceService](../../zet/services/library_reference_service.py). The offline [normalizer](../../zet/scripts/normalize_library_references.py) applies explicit old-root mappings and verifies records without constructing `ZetApp`; run it only after compatible readers are deployed and Zet/harvesters are stopped. See [DATA_MODEL](../DATA_MODEL.md) and [ADR 0011](../DECISIONS/0011-portable-library-references.md).

- Wrong universe/request context can target the wrong store; queue/results must remain owned by the bound universe.
- Older or incomplete record catalogs fail validation with a migration instruction. Entity initialization can migrate an older database with a backup; it rejects a newer unsupported version.
- Archive/deletion shows recorded usages and requires confirmed image IDs plus managed-version tokens. Confirmed removal may leave unresolved authored references; no global usage scan precedes it. Merge/version conflicts keep their existing metadata checks.
- Explicit archival deactivates logical references transactionally. Discovery never infers archival from missing source files and does not revive explicit archives. `_sync_pipeline_assets` remains an explicit legacy discovery operation; inventory reads never invoke it.
- Explicit relocking can restore an existing publication and its still-bound references by identity and file availability. Body/Head/Assembly publications register character/phase classification directly; Costume-Dressing also maintains its logical view key.
- Inventory paging applies catalog filters, ordering, offset and limit in SQLite before relationship hydration and file checks. Matching catalog rows remain in `total` when a blob is unavailable; the page marks these rows unavailable. Entity/variant counts and descriptors use aggregate and batched queries. Browser file reads are separately confined to the selected universe or repository `Shared_Library`, with resolved links checked against those roots.
- Inventory text search selects the active preferred logical key first, then falls back to the first active key unless preference is explicitly empty. The SQL uses separate lookups because SQLite cannot resolve outer asset columns in a correlated subquery's `ORDER BY`.
- Inventory result counts and active filter chips remain visible outside the collapsible filter controls. Search text can be removed directly from its chip; long tags and filter chips wrap on narrow screens.
- Local publication chains stage image bytes, commit catalog metadata/classification/reference changes together with a receipt, and coordinate the local lock JSON through a recoverable journal. Reads recover pending journals before returning local lock state. New lock labels carry the batch label or a character/phase/pipeline/view fallback; existing catalog labels and publication identities are preserved.
- Workflow lock and unlock publication requests the coalesced derived-index refresh after the catalog/container transaction and publication recovery complete, so Inventory list rows reflect the authoritative Entity Library change without waiting for the periodic fallback.
- Phase/costume deletion confirms the affected images and recorded consumers, fences versions under the catalog transaction, then moves existing files to deleted storage. Authored references outside the removed scope remain available for repair.
- Derived index corruption or stale generations can affect discovery while authored files remain intact. Inspect error/freshness reporting before choosing a rebuild; the machine-local index lives under configured `Storage.Root/Indexes`, outside Git/Dropbox and the authored library. The rebuild CLI uses the configured universe binding; indexes remain disposable and are not copied during storage cutover.
- Add new reusable library actions in focused services and expose them through existing app/router patterns. Add indexed discovery kinds through source scanning and list providers; inspect pagination/freshness contracts in source and obtain approval for any new coverage. Do not make candidates searchable approved images merely by adding them to a folder scan.

Workspace deletion can preserve a workflow publication by copying and checksum
verifying its bytes into ID-addressed Inventory storage, then clearing workflow
ownership in the catalog while retaining the same asset row and references.

## Tests and design evidence

[Testing](../Testing.md#approved-fast-scenarios) owns current validation. S1 exercises source authoring and seeded Narrative image display; S2 consumes prerequisites and publishes local locks. Neither proves full entity import/merge/archive, usages, schema migration, universe lifecycle, or derived-index integrity. Disposable checks cover SQL paging, missing-blob display metadata, publication rollback/recovery and universe-bound serving; no maintained scenario was added.

[ADR 0001](../DECISIONS/0001-library-authority-and-derived-index.md) records store boundaries; [ADR 0006](../DECISIONS/0006-atomic-image-inventory-edits.md) records preferred-reference and atomic editor-save behavior. [Library Structure](../../Docs-Joe/Library%20Structure.md) is a preserved proposal, not a complete description of current implementation.

## Narrative consumers and legacy imports

Narrative scene/target JSON participates in entity usage discovery. Live element
asset IDs, logical keys and legacy-image bindings protect catalog images; archived
source documents in migration provenance are not live consumers. Authoring changes
refresh usages. Phase/costume deletion checks current Narrative consumers before moving files. Costume deletion selects literal costume-qualified local origins (slug or display name) and exact character/phase/costume catalog classifications; older checksum-only origins require classification and must never imply ownership of every costume in a phase. The same selected asset IDs govern protection and purge. A blocked costume delete includes each Story/Scene title, reference locator and a Narrative scene link when the authored records can be resolved; unreadable records retain their usage path and locator in the reported context.

The shared Inventory image editor resolves its source through the bound
`EntityLibraryService`, verifies the source bytes on preview/save, and imports
edited PNGs through `ZetApp.entity_library_import`. Each explicit save has a fresh
`image-edit:<save UUID>` origin key and `generated_from` provenance containing the
source selector/hash, versioned recipe and output hash. Retrying the same save
identity reuses only the matching receipt. Editing does not replace an asset, move
logical aliases, inherit pipeline classification or publish a lock. Narrative
element writes separately bind the new copy and continue to participate in normal
usage protection.

Migration imports use `legacy_scene` and `legacy_reference` origins and stable origin
keys; character pipeline reconciliation cannot obsolete them. Imports preserve bytes,
checksums and provenance. Scene deletion removes its usage, not the historical image
asset. The authoritative catalog is backed up before apply; the derived index remains
rebuildable and is not a substitute for that backup. Five old managed-image records
were found in old-library Git but their PNGs were absent from both working files and
Git; they remain visible migration review issues.

Image detail reads use targeted catalog queries. Search owns pipeline-image
synchronization; entity, variant, set, and facet option reads do not independently
repeat that scan. Editor PATCH saves supplied metadata, asset descriptors, and the
preferred reference together, preserving organization fields it omits, then
refreshes usages and the derived index once. Other organization editors can still
use the library's organization fields.
Preference changes retain prior active keys so existing consumers continue to resolve.

The [2026-10-14 reference audit](../../plans/completed/costume-reference-integrity.md)
records the costume deletion fix and read-only live catalog findings. Its two usage
tracking defects were addressed in the [entity usage integrity plan](../../plans/completed/entity-usage-reference-integrity.md): paired usages remain anchored
to their direct asset, and refresh reports invalid endpoints while retaining valid
ones. The audit also records an active key bound to an archived image in the live
catalog; that pre-existing record was not repaired by the code change.

## Reconstruction imports (2026-10-14)

Image Generation reconstruction imports use the existing new-asset flow. They retain analysis source identity/hash, model, extracted content, destination style, final render prompt and result seed. Analysis provenance does not set the editable-source/replacement binding and cannot update a pipeline lock through the source-update action. Existing checksum deduplication still applies. See [data model](../DATA_MODEL.md#style-and-reconstruction-records-2026-10-14).

V2 imports also retain target and correction ancestry. Quick Character publication keeps original evidence under its `source` set role and approved transformed images under explicit view roles; an axe-bearing original is not an approved axe-free output. Provenance records actual candidate correction/report/seed data. No automatic replacement, preferred-key update or pipeline lock mutation accompanies reconstruction/true-up.

Minor Character workspaces separate working selection from explicit per-view Inventory locking. A front can be locked without other views. Locking a replacement changes the current reference-set role association and preserves previous assets; selecting or editing workspace inputs does not change Inventory. Published assets retain their workspace association; open the workspace through Minor Characters navigation. Source evidence remains distinct from output views. See [ADR 0014](../DECISIONS/0014-minor-character-workspaces.md).

## Unavailable volume integrity (2026-10-17)
Root identity/availability checks and observed-catalog markers prevent replacing missing authoritative state. SQLite opens observed catalogs in existing-file mode. Derived index scans propagate unreadable directories/sources and retain the committed generation when a scan is incomplete. A missing/corrupt catalog requires restoration, independently of index rebuilds. See [storage recovery](STORAGE_RECOVERY.md).

## Incremental usages and maintenance

[ImageUsageService](../../zet/services/image_usage_service.py) owns per-consumer
replacement/removal and local recoverable pending markers. Narrative repository
writes observe reference changes (including generated snapshots); unchanged
reference sets skip bookkeeping. Source/template/costume writers track their
changed file or explicitly affected scope. Existing rows survive upgrades.
Inventory Where used displays recorded observations; Check references is report-only,
and Rebuild usage list updates only readable consumers. Audits do not change
images, authored bindings, or archive decisions.

The reconciler runs at startup, on coalesced local refresh requests with a 250 ms
debounce, and on a five-minute fallback for changes outside Zet. It keeps the
last successfully published generation when a scan fails. Pending usage
maintenance replays there, including after restart. Image dependencies use
availability/catalog version metadata; text/JSON dependency fingerprints remain.
Pending-marker replay takes the consumer lock derived from the marker filename
before opening the file, preventing Windows sharing conflicts with writer cleanup.
Primary saves return without synchronous index rebuilds. See
[ADR 0023](../DECISIONS/0023-streamlined-image-integrity.md) for usage ownership
and [ADR 0091](../DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes)
for refresh and discovery guidance.

## Selective image copy

The scheduler-oriented snapshot and restore CLI is documented in
[Library backup](../LIBRARY_BACKUP.md). It uses the same image manifest and
adds content-addressed metadata capture and restore into a new folder.

`Backup-Images.ps1` copies Markdown and text as before and obtains image paths
from `backup_image_manifest.py`. The manifest reads the authoritative Inventory
catalog and workflow locks: all Inventory images and locked Final character,
Minor Character and Narrative outputs are eligible. A Narrative lock uses its
confirmed lettered image when present. Drafts, unlocked work, working Image
Generator results and intermediate images are excluded unless in Inventory.
Missing eligible images and unreadable metadata fail enumeration before copying.
Discovery uses the supplied root and its immediate `universe.json` child folders,
reading only each root's catalog and canonical workflow metadata locations.
Archived catalogs and workflow snapshots under migration/backup folders are excluded.
This remains a selective copy, not a database or complete library backup; it
does not remove files from the destination.

Image Generator can delete all Draft workspace images after confirmation. It
cancels owned image requests and clears Draft reservations and selection; the
Final board and separately saved Inventory images remain.
