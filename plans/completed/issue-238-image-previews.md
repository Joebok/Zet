# Faster image previews and Image Generation startup

Status: complete

Related issues: [#238 Thumbnails and full-sized Images](https://github.com/Joebok/Zet/issues/238) and [#237 Slow start on Image Generation Assets page](https://github.com/Joebok/Zet/issues/237)

## Goal

Make image-heavy Zet pages responsive as the library grows. Show compact previews on cards and larger previews where several images are used together. Keep the existing click destinations, review controls, and ability to copy the full-resolution image. On Image Generation, make the saved asset list and Add asset usable ahead of the selected-image gallery.

## Current behavior

- [ImageThumbnailService](../../zet/services/image_thumbnail_service.py) already makes bounded PNG previews for Character Overview, Minor Characters, legacy local pipeline previews, and Fitting Room. It preserves transparency, but reads and hashes the entire original before checking its disk cache, even on a hit. [Character Overview](../../zet/web/static/character_hub.js) already uses separate preview and full-image URLs.
- The [Candidate Board](../../zet/web/static/candidate_board_component.js) falls back from its thumbnail to its review image. [Character containers](../../zet/web/static/character_asset_container.js) and [Image Generation](../../zet/web/static/image_generation.js) supply the full URL for both. [Narrative's adapter](../../zet/web/static/narrative_candidate_board.js) supplies only the review URL. [Minor Characters](../../zet/web/static/minor_characters.js) already supply both. Narrative Story and Scene cards use the same URL for display and fullscreen, including finished artwork with confirmed lettering. [Narrative controller](../../zet/web/static/narrative.js)
- Image Generation gallery entry waits for one list response, then creates each name row and assigns its corresponding gallery image in the same loop. Images use native lazy loading but request the original with `Cache-Control: no-store`. The list does one scan of the asset JSON files per entry and reads each complete document under the workspace and generator locks. Saved documents can contain large encoded references. The list takes selection bindings from those documents. It does not poll jobs, search candidate images, or load result bytes on a warm list request. [Controller](../../zet/web/static/image_generation.js), [list service](../../zet/services/image_generation_workspace_service.py), [router](../../zet/web/ad_hoc_image_generation_router.py)
- Cold service construction is a separate cost. The startup universe constructs the generator during web startup. The first generation request for a universe without a cached generator can construct it under the universe lock. Initialization calls `_load_jobs()`, which materializes saved result bytes for historical jobs, then runs recovery cleanup. Measure these costs separately from the warm list scan and gallery. [Web app](../../zet/web/app.py), [service construction](../../zet/services/image_service_runtime.py), [generator](../../zet/services/ad_hoc_image_generation_service.py)
- Inventory cards and the shared picker can also receive the original as `thumbnail_path`. Recent Renders uses its saved display path for both the card and Review latest. Include these in the display audit and verify what the existing fullscreen action resolves before wiring it to a full source. [Entity library](../../zet/services/entity_library_service.py), [Inventory picker](../../zet/web/static/image_inventory_picker.js), [dashboard](../../zet/web/static/zet.js)

## Desired behavior

| Surface | Default display | Existing action to preserve |
| --- | --- | --- |
| Character Overview, Minor Character overview, compact lists, cards and pickers | Card preview | Open the current fullscreen viewer or keep the current navigation or selection action |
| Narrative Story and Scene workspaces and active Candidate Boards | Working preview | Open the current fullscreen viewer or candidate review, including navigation, zoom and comparisons |
| Image Generation Assets | Names and Add asset first, then card previews as gallery cards become visible | Keep asset links opening the asset |
| Fullscreen, review and Copy image | Full source resolved for that action | Keep the current reviewed image, finished lettering, full pixel dimensions and download behavior |

Start with the existing 480 px longest edge for card previews. Use 960 px as the starting point for working previews. Confirm or adjust that bound using existing card sizes, display density and transferred bytes. Preserve aspect ratio and transparency, and avoid upscaling small images. Copy image must use the full source even when invoked from a preview. Keep Copy separate from the primary click or selection action on interactive cards. A failed preview shows a placeholder without fetching the original automatically.

## Design and boundaries

- Extend `ImageThumbnailService` as the shared renderer and cache owner for both sizes. Give previews a separate URL or an explicit size on the existing authorized image route. Resolve and validate the domain image in the owning service before calling the renderer. Use server-owned IDs or existing confined lookups. Keep old image URLs and callers valid. Reuse the current full-image path where possible. Original mode and references for rendering, editing, export, publication and download retain their image bytes and existing ownership.
- Keep derivatives in the existing machine-local cache convention. Include resolved source identity, source version, size and renderer revision in cache identity. Use existing authoritative version values where available and a documented file revision for ordinary presentation reads. Preserve existing strict expected-version checks for callers that require them. Warm preview hits and conditional responses should avoid original byte reads and decoding. Check source consistency on cache misses, publish atomically, and avoid caching a derivative generated from a replaced source under its old identity. Revalidate mutable URLs and keep browser caching private and universe-scoped. An absent or unavailable original cannot be served from a stale derivative simply because its cache entry exists.
- Extend [shared image controls](../../zet/web/static/image_card_ui.js) and [viewer and Copy behavior](../../zet/web/static/review_image_zoom.js). Reuse the same full-source clipboard logic for the preview action and existing fullscreen controls. Request or decode the full image only on the action; preserve user activation and accessible success or failure feedback. Each workflow still supplies its original and preview identity and decides what a click opens. Candidate Board review uses its existing full-image descriptor.
- Publish Image Generation names in the DOM before attaching gallery image sources. Wire Add asset independently of list success. Defer gallery work until the list has rendered, keep native lazy loading, and guard late work by page and universe. Reuse the list's selected assignment as gallery input so gallery entry needs no per-asset detail request. Keep selection and mutation revisions authoritative. Protect migration and writes with the existing locks.
- Narrow the list read to name, ID, revision and selected assignment without materializing results or serializing reads against generator work. Reuse a small in-memory projection keyed by a reliable revision of each atomic asset file if repeated parsing is material. Existing documents remain authoritative. After the locked legacy migration check, use atomic snapshots for display reads if concurrent create, rename and delete checks confirm the contract. Keep the optimization local to this list. Consider a compact persisted projection only if isolated measurements show cold document reads are still a material problem. A separate persisted index or format change needs a revised plan.
- Record the full-path display exceptions in the code map. Pixel-sensitive work such as crop or placement, reconstruction input, animation and export retains its working or production sources. The display-only cards alongside those tools can still use previews. Retired pages retain compatible routes.

## Luna-sized implementation packets

### WP1 - Measure the two paths

- Dependencies: none.
- Files and interfaces: Image Generation list, gallery and service initialization. Use the isolated fixture and disposable inspection files under ignored `test-results`.
- Work: Prepare a many-asset fixture with selected results and some large saved reference inputs. Record cold startup or first universe access, warm list time, server reads and lock scope, time to usable names and Add asset, and gallery request count and bytes. Capture current click destinations for the surfaces above and inventory active display-only card callers.
- Acceptance and validation: A request trace and server timing separate list and initialization work from preview/image work. Keep the fixture size and execution conditions with the results so later comparisons are repeatable.
- Status: complete.

### WP2 - Make the Image Generation list usable first

- Dependencies: WP1. This packet can be checked before preview sizes change.
- Files and interfaces: `image_generation_workspace_service.py`, `ad_hoc_image_generation_router.py`, `image_generation.js` and the gallery in `index.html`.
- Work: Shorten the server path per the design above. Render the names and keep Add asset ready even when the list or image work is slow. Keep gallery links, scope fencing, ordering and selected-slot semantics. Use the shared card preview from WP3 when that route is ready.
- Acceptance and validation: In a disposable browser check delay the list, then hold or fail gallery requests. Add asset remains usable during the list delay, and names and asset links work before any preview completes. Refresh after another client creates, renames, selects or removes an asset. Return from a detail page and switch universes while responses are pending. Run the existing Image Generation workflow.
- Status: complete.

### WP3 - Extend the shared preview and Copy path

- Dependencies: WP1.
- Files and interfaces: `image_thumbnail_service.py`, existing route adapters, `image_card_ui.js` and `review_image_zoom.js`. First integration is the Image Generation result route and gallery.
- Work: Add named sizes, warm cache lookup and conditional preview responses. Reuse a domain result-path resolver for Image Generation original and preview access. Use the existing compact Character Overview and Minor Character routes as compatibility checks. Extend the shared Copy control to act on a full URL and use it from the gallery.
- Acceptance and validation: Disposable service and HTTP checks verify bounds, aspect ratio, alpha, version invalidation, cache reuse without an original content read, concurrent first access, and missing or foreign source behavior. A browser trace verifies gallery entry serves card-size bytes and Copy fetches and writes the full image's pixel dimensions.
- Status: complete.

### WP4 - Apply working previews in the active workspaces

- Dependencies: WP3.
- Files and interfaces: `candidate_board_component.js`, Character container, Minor Character, Narrative and Image Generation adapters and their existing media routers. Narrative Story and Scene display helpers use the same shared preview and Copy contract.
- Work: Give each populated board card its working preview and reserve the original for review, compare or Copy. Split Narrative display and fullscreen URLs and derive each from the same resolved finished artwork where lettering applies. Keep the card's primary action, page layout, change of reviewed candidate, current comparisons and focus behavior.
- Acceptance and validation: Run the approved Character board, Minor Character, Image Generation and Narrative finishing scenarios. Use disposable browser checks for preview-only network traffic until review, the correct full-size review and comparison, full-size navigation and Copy, and finished Narrative images retaining lettering after reload.
- Status: complete.

### WP5 - Bring the other active image cards onto the same contract

- Dependencies: WP1 audit and WP3.
- Files and interfaces: Character Overview, Inventory list and shared picker, Recent Renders, Fitting Room and other active display-only grids identified in WP1. Use existing authorized media routes and service owners.
- Work: Reuse already bounded previews where appropriate. Convert verified display uses that load full images or feed an ambiguous path into Copy or fullscreen. Preserve picker selection semantics and any legacy Recent Renders records without a full source. Keep Inventory metadata and source bindings portable, and avoid putting cache paths into stored records.
- Acceptance and validation: Check the updated surface entries in the network audit and preserve each primary action. Run the approved Character management and Inventory image edit scenarios. Inspect one existing saved record without preview metadata and one with a changed source.
- Status: complete.

### WP6 - Remove confirmed cold-load overhead and complete validation

- Dependencies: WP1 for diagnosis and WP2-WP5 for final acceptance. The cold-load fix can be verified independently.
- Files and interfaces: `ad_hoc_image_generation_service.py`, `image_service_runtime.py`, `image_generation_workspace_service.py`, and `image_reconstruction_service.py` if they consume changed job hydration. Update [code map](../../Docs/CODE_MAP.md), [Candidate Board](../../Docs/COMPONENTS/CANDIDATE_BOARD.md), [dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), and [testing notes](../../Docs/Testing.md) as affected. Add a short ADR for the shared preview contract.
- Work: If construction contributes materially, stop eager reads of terminal result files. Use saved metadata during construction and hydrate result bytes when a caller actually needs them. Keep active and unreceipted jobs recoverable, and trace `_jobs` consumers for clear, Inventory publication, retry, cleanup and correction rollback. If the eager path is outside the reproduced delay, record the measurement and limit the change to the proven list and display work.
- Acceptance and validation: Compare warm and cold measurements with WP1. Verify an existing saved result can still be reviewed and published after restart, and running or unreceipted work retains the correct owner and receipt handling. Run the approved suite and review the final diff. Update both issues against their own acceptance criteria and archive the plan after validation.
- Status: complete.

## Validation

- Focused runs can use `npm.cmd run test:e2e -- --grep "Image Generation|Character candidate board|Minor Character workspace|Narrative finishes|Character rename|Inventory image edit"`. Run the full `npm.cmd run test:e2e` serially for delivery and `git diff --check`.
- Existing scenarios cover workflow behavior with prepared results. The disposable checks cover the performance and image-delivery gaps. Compare list processing before and after with gallery work held, and measure transferred image bytes separately. Inspect warm cache traces for avoidable original reads. Keep measurements, fixture size and limits with the results.
- Use isolated fixture data and prepared responses. No permanent scenario expansion, production library checks, deployment, or live AI is required by this plan.

## Progress and decisions

- 2026-12-15: Traced both reports against `origin/main` at `d033fd87`. The warm list scan and first initialization have distinct costs. Gallery payload savings alone cannot remove work in the list response. How much each contributes on a large library remains to be measured in WP1. Use one implementation branch led by #238 and validate #237 independently.
- Implemented shared previews, full image Copy, scoped source reads and the asset list priority on the issue branch.
- Completed job records retain image metadata until original bytes are requested. Active jobs still load their existing working state.
- A Windows concurrent cache replacement failure was fixed using the existing replacement retry service.

## Final results

- Shared preview sizes are 480 px for cards and 960 px for working boards and Narrative Story and Scene cards. Full image actions retain the source dimensions.
- Image Generation shows names before gallery previews and caches asset summaries by file revision. Completed job startup avoids loading historical image bytes.
- `npm.cmd run test:e2e` passed 20 of 20. The focused rerun passed 8 of 8 after the final service changes. The first full run exposed an old Story thumbnail dimension assertion, which was updated to verify both preview and fullscreen dimensions.
- Disposable checks passed for alpha, concurrent writes, ETags, missing sources, saved-job publication and browser Copy. The browser check verified a 480 px preview and 1344 px clipboard image.
- The synthetic 150-asset list scan measured 1258 ms before, 65 ms cold and 9 ms warm after. Production timing remains unmeasured. See [Testing](../../Docs/Testing.md) and [ADR 0088](../../Docs/DECISIONS/0088-shared-image-previews.md).