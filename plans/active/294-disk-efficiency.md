# Reduce Zet dashboard latency and library I/O

Active - implementation in progress, partial delivery for review. [Issue #294](https://github.com/Joebok/Zet/issues/294). Base 79d71584.

## Outcome and ownership

Make repeat navigation and idle operation inexpensive as libraries grow. Separate E: activity from capacity. Keep catalog.sqlite3 authoritative, the per-universe discovery index disposable, and all serialized creative data unchanged. Use existing services and browser preview helpers. No new database, watcher, production telemetry, dependency, permanent test, migration or deletion. Keep recovery, publication, lock, attempt, binding and receipt checks intact. Apply ADR 0045 to finished images.

## Evidence and limits

Read-only investigation with instances and AI_Proxy stopped. No endpoint timings or attribution of drive saturation. Measurements below are logical work, which Windows can serve from cache.

- zet/web/app.py starts LibraryIndexReconciler for started universe apps. In zet/services/library_index_service.py the loop waits 60 seconds after each cycle or wakes on demand. Even unchanged reconcile calls snapshot before comparing fingerprints. It forces two storage polls, scans stories, catalog and queue, builds ZetApp._indexed_list_rows and checks dependencies. _read_json reads bytes before reuse. Image dependencies already use availability or managed metadata. Avoid assuming repeated image checksums everywhere.
- _indexed_list_rows calls EntityLibraryService.list_assets without pagination. _hydrate_asset_rows resolves and checks each file. A disposable read-only SQLite and pathlib replay of just that path check on non-archived eligible rows found all files. Moonsea 266 rows took 452 then 28 ms, Space 203 took 172 then 43 ms, ZetTester 3, Tarot 0. The inventory walk was concurrent. These are sample costs, not page timings. ImageCatalogService._discover_character_images also rereads the same canonical sections per image.
- /api/context discovers all phases, validates templates and calls _header_preview_payload for each. It loads every Edit view to select FRONT_LEFT_3_4. LocalAssetSourceService queries approval per lock and hashes only when the saved digest is absent. zet.js reads the selected phase. character_hub.js also needs the complete phase list for archive confirmation.
- /api/image-catalog already pages indexed rows. ImageCatalogService supplies the original as thumbnail_path. renderImageCatalog and the label-only picker use fileUrl directly while other cards use ZetImageCardUI.previewUrl. The existing ImageThumbnailService keys previews by resolved source, revision, size and version. Check actual reachability before changing legacy UI.
- storage_status.js requests status every 10 seconds. storage_bootstrap_service also gates dynamic requests through poll. StorageHealth coalesces ordinary probes for ten seconds per monitor, then directory checks write, fsync, read and unlink. Full probes are important for outage detection. Stray probe filenames alone do not establish significant space loss.

## Luna work packets

### WP1 - Establish a repeatable baseline (pending, independent)

Use Docs/DEV_ENVIRONMENT.md and disposable instrumentation outside tracked code with a representative staged universe. No live queue, provider, render or scheduled export. Follow the same sequence before and after each packet. Record revision, drive and dataset counts, cold app entry then five warm visits to character, inventory and Narrative views, switch universe, revisit and leave idle for three minutes. Capture browser request counts, bytes, first usable view, slow routes, process I/O, E: active time and scan durations. Separate idle, active job and cache-hit work. Count reads, opens, probes, SQL calls, parsed/reused sources and generations at the owners above. Compare warm median and range. Confirm actual card URLs and distinguish background contention from request time. Stop profiling before measuring final latency. Rank remaining changes by measured cost and skip unsupported hypotheses.

### WP2 - Bound foreground work (partial, WP1 incomplete)

In zet/web/static/zet.js route reachable original-sized card requests through image_card_ui.js previewUrl, preserving full review, download and copy. Verify cache hits and invalidation on replacement in zet/web/image_preview.py and zet/services/image_thumbnail_service.py. If context is material, keep complete discovery and archive semantics but request selected phase details on entry/switch via ZetApp and existing onboarding and local source owners. Audit all /api/context consumers before narrowing responses, preserve compatibility for unscoped callers, guard stale replies and refresh on publication. Filter view before catalog/file work, preserve final preference and pending publication checks. Avoid a long-lived template cache. Check network traces, selection, missing images, draft/final, switching and same-path replacement. Require fewer original bytes and no unrelated phase detail reads on optimized paths.

### WP3 - Avoid repeated discovery (pending, WP1)

In zet/services/image_catalog_service.py reuse canonical sections by path and section within one discovery call. In local_asset_source_service.py batch status reads through the existing repository where repeated, retaining universe containment and approval rules. Compare ordered output against the baseline including archived, missing and pending rows. Count one template read per distinct section and bounded status queries. Recheck edits on the next call.

### WP4 - Keep idle index work proportional (pending, WP1 and WP3)

Trace ZetApp.request_library_index_refresh, repository callbacks, worker writes, queue transitions, imports, lock/replace/archive and recovery against each snapshot input. First separate expensive dashboard discovery from the existing queue/history, dependency and usage maintenance cadence. Reuse unchanged dashboard rows only when all contributing inputs are covered. Use existing refresh signals plus cheap universe-scoped revision evidence for cross-process changes. Never trust a parent directory timestamp for nested edits. Keep unsupported sources on normal reconciliation. Preserve the last good generation and errors on failure, never publish a partial empty result. Retain startup, explicit repair, recovery and bounded fallback scans. Coalesce bursts without losing changes during a scan. No new persistent invalidation protocol without review.

Validate in zet/services/library_index_service.py, zet/app.py and zet/repositories/library_index_repository.py with disposable counters and a forced full comparison. Require unchanged cycles to avoid covered per-image work, equivalent rows/cursors and no delayed job or usage updates. Exercise concurrent writes, restart, external rename, missing file, outage and reconnect. Keep normal detection bounds for Zet writes. Document any proposed change to external detection time for approval before shipping.

### WP5 - Reduce redundant probes only where measured (pending, WP1 and WP4)

In zet/web/static/storage_status.js avoid hidden-tab requests with immediate return refresh. In zet/services/storage_bootstrap_service.py and storage_health_service.py measure ordinary versus forced probes per resource. Retain per-resource identity, writable checks, synchronous failure fencing, recovery polling and waiting-page startup. Do not remove snapshot integrity boundaries to improve a benchmark. Verify hidden/visible request counts and simulate unavailable storage with temporary roots, checking pause, 503, reconnect and catalog protection. If probes are negligible, leave backend policy alone.

### WP6 - Capacity and growth (pending, independent)

The 2026-12-24 metadata walk skipped links and junctions. E: showed 1,028.44 GiB used and 834.58 GiB free. E:/Zet accounted for about 104.61 GiB of logical lengths. v5 was 59.71 GiB across 50,366 files, Test 22.99, older Zet_Library 10.17, Dev 6.86 and Zet_Tester 4.88 GiB. Other drive contents were outside scope. Logical sizes may count shared allocations twice and do not establish recoverable space. The separate runtime preview cache on C: held 2,726 files totaling 1.33 GiB.

Within v5, Moonsea and Space account for 37.08 and 22.24 GiB. Their _state trees total 27.23 GiB, including about 9.88 in CharacterAssetContainers, 9.12 in ImageGeneration and 6.60 in FittingRooms. Moonsea PipelineCandidates adds 11.48 GiB including 10.37 under Character-Pipeline. NarrativeStories totals 14.35 GiB across both, **including** 2,947 snapshot files totaling 11.14 GiB. Moonsea NarrativeBoardBackups adds 3.01 GiB and both deleted trees total 2.17 GiB.

Extend the bounded reporting in zet/services/storage_maintenance_service.py and zet/scripts/manage_storage.py with an explicit offline, read-only library breakdown. Separate roots, report partial scans, file counts, ages, bytes and unknown ownership. Keep it out of startup, page loads and cleanup --apply. Check existing migration, fitting room, ad hoc generation and backup consumers before classifying retention. Never infer abandonment from age. Validate against a disposable tree with links, inaccessible and shared files and compare pre/post manifests.

Prioritize NarrativeGenerationService in zet/services/narrative_generation_service.py. It freezes ordered references per job. Snapshot sizes showed only 257 distinct lengths in Moonsea and 62 in Space. Equal lengths do not prove equal bytes. On staged data group by size, exclude shared file identities and hash repeated sizes once offline. Quantify potential savings versus actual allocations. If substantial, present a separate design and approval decision for immutable per-universe reuse with retry, restore, export, concurrency and lifetime guarantees. No hard-linking mutable sources, pruning, archive moves or creative data changes. Report other retention options by owner and protection status for Joe's decision.

### WP7 - Verify and document (pending, WP1-WP6)

Repeat WP1 without instrumentation, compare before/after per view and idle interval, and revert ineffective optimizations within this change. Run npm.cmd run test:e2e and git diff --check. Existing tests/e2e/fast.spec.mjs covers authoring reload and queue behavior, workflow-inventory-edit.spec.mjs checks bytes and aliases, workflow-character-board-safety.spec.mjs covers board protections. Timing, idle reads, cache invalidation, retention accounting and fault injection need disposable checks. No live Narrative run. Update Docs/COMPONENTS/LIBRARY.md, STORAGE_RECOVERY.md where affected, Docs/CODE_MAP.md for changed ownership and maintenance command guidance. Record results, limitations and approved deviations before archiving.

## Progress and decision

Approved implementation started. Two original-sized image-card routes in zet/web/static/zet.js now use the existing preview URL helper. zet/web/static/storage_status.js now skips its periodic request while hidden and refreshes immediately on return. The approved 20-scenario E2E suite passed. Full staged baseline and most packets remain incomplete. A representative Moonsea stage was interrupted after 2 GiB because its full 37 GiB copy was impractical for this pass. The partial staging directory was removed, and live sources remained read-only. The requested full stage later exposed old absolute project and library paths in saved owner JSON. Dev preparation now maps a matching named root to an existing file under the selected worktree or staged library. The UTF-16 migration JSON and stale references in the disposable stage were normalized so validation could complete. The dev session launched after preparation. Its storage gate continued to report probe timeouts, so request timing remains unmeasured. Keep this plan active and the issue open for remaining measured work. No retention changes were made.


