# Inventory universe boundaries

Inventory operations should use the universe selected by the owning workspace throughout each action. Plan an audit, necessary fixes, and focused consolidation of common Inventory actions.

Status: complete. Joe approved implementation on 2026-12-03; all eight packets are complete.

## In scope

- Trace Inventory search, selection, previews, file reads, import, storage, metadata edits, replacement, publication, references, and removal through their active callers and backend owners.
- Check universe selection at the browser, request, service, and storage boundaries, including delayed responses and workspace switches.
- Include focused consolidation of common Inventory actions where it makes universe handling consistent and easier to maintain.
- Preserve existing image protection, publication, reference ordering, queue ownership, and completed-image rules.
- Plan validation using existing approved scenarios and isolated disposable checks. Permanent tests, live AI checks, production changes, and deployment retain their existing approval requirements.

## Starting evidence (before implementation)

These source checks recorded the starting defects and existing owners. Final behavior and evidence are recorded below and in the operation ledger.

| Area | Observed behavior | Consequence for the plan |
| --- | --- | --- |
| Shared picker | [image_inventory_picker.js](../../zet/web/static/image_inventory_picker.js) applies `universeId` to search and thumbnails only when supplied. [image_input.js](../../zet/web/static/image_input.js) opens it without that argument. | Require a workspace context in the common picker path and migrate every caller. |
| Direct selection | [narrative.js](../../zet/web/static/narrative.js) now passes the backdrop universe. [image_generation.js](../../zet/web/static/image_generation.js) still opens its reconstruction picker without one. | Preserve the Narrative correction and cover other direct callers. |
| Image imports | Narrative scene-element imports and [minor_characters.js](../../zet/web/static/minor_characters.js) source imports use raw `fetch` without a universe header or query. | Share an explicit, scoped upload action as well as scoped reads. |
| Reference file reads | [character_wizard.js](../../zet/web/static/character_wizard.js) and the Costume Wizard in [zet.js](../../zet/web/static/zet.js) read `/api/file` without a universe. The cross-phase reference reader in [character_asset_container.js](../../zet/web/static/character_asset_container.js) supplies a universe header. | Consolidate the repeated image lookup, file read, image validation, and file conversion where their contracts match. |
| Main dashboard transport | `fetchJson` in `zet.js` captures `state.universeId`, adds its header, and checks for a changed universe after awaiting. `fileUrl` uses the current dashboard state. | Reuse cancellation and error handling, but check that captured operation context cannot be replaced by later dashboard state. |
| Existing entity picker | `window.zetQuickCharacterWizard.openLibraryPicker` in `zet.js` is still used by Minor Characters and retained bridge consumers. Narrative elements also have a separate scoped library search. | Include these paths in the caller map. Do not remove their filters or assume the shared image-catalog picker is equivalent. |
| Request binding | `bind_universe` in [web/app.py](../../zet/web/app.py) chooses the header before the query. `_app` uses the server default when both are absent. | Replace fallback with rejection for Inventory operations and check conflicting header/query values. |
| Backend storage and publication | [ZetApp](../../zet/app.py) constructs bound entity repositories. [image_service_runtime.py](../../zet/services/image_service_runtime.py) already caches image services per app. [PathService.resolve_served_path](../../zet/services/path_service.py) confines reads to that universe or the permitted shared library. | Extend these owners where defects are proven; do not create competing catalog stores, service caches, or path rules. |

See [Library](../../Docs/COMPONENTS/LIBRARY.md) for the distinct roles of the authoritative entity catalog, record image catalog, and derived discovery index. Their IDs, search eligibility, and persistence contracts must remain distinct.

## Proposed technical approach

**Capture the owning workspace's universe for each action.** A picker, import dialog, editor save, replacement review, or source handoff carries that context through every request. If the workspace changes before a subsequent write, cancel that write and ask the user to reopen the action. An already submitted write stays bound to its original universe; its late response must not update another workspace.

**Share Inventory transport and common image actions.** Introduce a small browser adapter, provisionally `zet/web/static/inventory_client.js`, that requires an explicit universe and reuses existing transport conventions. It can own scoped URLs, Inventory asset lookup, image reads, raw image import, and common image-to-file conversion. Retain shared picker UI and replacement review in their current owner. Keep workflow eligibility, prompts, ordered references, protected-image approval, and publication rules in domain services.

**Require explicit context at the server boundary.** Joe chose to reject Inventory requests that omit a universe. Direct Inventory routes and indirect Inventory actions must resolve one agreed universe before selecting services or storage. Reject conflicting header/query values. Apply this contract to the audited Inventory surface and its consumers; preserve unrelated API behavior.

**Preserve deliberate sharing and background ownership.** Permitted repository `Shared_Library` reads remain available through the existing path resolver. Background jobs use the universe recorded by their producer, even when the dashboard selection changes. Offline tools must use their documented configured or explicit universe; they do not gain access to another universe through a global browser selection.

## Required HTTP behavior

| Request context | Required result |
| --- | --- |
| Valid universe header or query | Resolve services and storage within that universe. |
| Header and query name the same valid universe | Accept and use that universe. |
| Missing, blank, invalid, or unknown universe | Return HTTP 400 with a readable JSON error before Inventory access or mutation. |
| Header and query disagree | Return HTTP 400; do not prefer either value. |
| Valid universe with an unavailable or foreign image/reference | Preserve the existing not-found or domain error; never search another universe to satisfy the request. |

Apply this contract to `/api/entity-library`, `/api/image-catalog`, their descendant routes, and `/api/file`, plus workflow routes/actions that access or publish Inventory as identified in WP1. Enumerate exact route/method/action coverage so multiplexed endpoints and indirect publication cannot bypass validation. Image URLs must carry the universe query because an image element cannot supply a custom header.

Inventory must not infer a missing universe from a file path, record ID, global selection, or server startup default. Existing scripts and approved tests that call these HTTP endpoints must supply explicit context. Internal background and offline calls continue through their explicitly configured universe-bound app; they do not require an HTTP header.

## Scope boundaries

- Preserve both catalog models, serialization versions, workflow policies, eligible source filters, prompt evidence, ordered references, symbolic locks, and completed-image selection rules.
- Keep common transport and image handling small. Consolidation belongs where the action contracts match; workflow-specific eligibility and publication remain with their existing services.
- No saved-data migration, bulk creative-data cleanup, new dependency, retirement of compatibility consumers, production mutation, or deployment is included. Preserve explicitly allowed shared-library reads under the current resolver.
- Use one agent. Approval to implement this plan would authorize its local audit, corrections, focused consolidation, disposable validation, and affected documentation. Existing separate approval boundaries still apply.

## Proposed Luna sized work packets

Each packet has one bounded responsibility. A packet that uncovers several service defects must be split into smaller packets before edits, preserving the same scope and dependencies. Treat these as implementation checkpoints within one coherent change; do not deploy a partially migrated set of callers.

### WP1: Complete the operation and caller ledger

- Dependencies: None.
- Files/interfaces: `zet/web/app.py`, focused workflow routers, `zet/app.py`, the browser entry points above, and direct callers of entity-library and image-catalog services. Save the ledger in the supporting operation ledger beside this completed plan.
- Work: Trace search/paging, selection, thumbnails/downloads, imports, metadata, organization, reference keys, usage actions, replacement, generated publication, locks, archive/removal, and Inventory handoffs. Include identity keys, retained record-catalog APIs, maintenance scripts, dynamic bridge callbacks, startup/recovery, and saved-reference consumers. Record the source of universe context, exact route/method/action, backend owner, storage root, and evidence for each operation. Include all `/api/file` URL builders and users of that shared endpoint, including download/inspection consumers, before enforcing its new requirement.
- Acceptance: Each discovered entry point has a row marked verified, defective, or unresolved. Apparent legacy consumers are traced before any consolidation proposal removes an adapter.
- Validation: Targeted `rg` caller searches and route/service inspection against [CODE_MAP](../../Docs/CODE_MAP.md). No production writes or service calls.
- Status: Complete; see operation ledger and validation results.

### WP2: Establish the common scoped Inventory client

- Dependencies: WP1.
- Files/interfaces: Proposed `zet/web/static/inventory_client.js`, `image_inventory_picker.js`, `image_input.js`, and script loading in `zet/web/templates/index.html`.
- Work: Require an explicit workspace context, provide the common read/import/image-conversion helpers, and pass it through shared inputs and picker search, paging, previews, and selection. Capture per-open state so stale callbacks cannot use a newer picker handler. Keep entity-picker and record-catalog search semantics explicit.
- Acceptance: Common actions cannot issue an ambiguous Inventory request; a closed or superseded picker cannot select into another workflow.
- Validation: `node --check` on changed scripts and disposable browser probes of query, thumbnail, paging, close/reopen, and workspace changes with two isolated universes.
- Status: Complete; see operation ledger and validation results.

### WP3: Migrate reference intake and reconstruction readers

- Dependencies: WP2.
- Files/interfaces: `character_wizard.js`, the Costume Wizard handlers in `zet.js`, `character_asset_container.js`, and `image_generation.js`.
- Work: Replace duplicated Inventory file reads/conversion with the common helper, supply workspace context to shared inputs and direct reconstruction picking, and retain slot/reference ordering and existing file-input events.
- Acceptance: Each reference belongs to the chosen universe; a delayed read cannot populate a changed wizard or reference slot.
- Validation: `npm.cmd run test:e2e -- workflow-character-wizard.spec.mjs workflow-costume-wizard.spec.mjs workflow-character-source-consumption.spec.mjs workflow-image-reconstruction.spec.mjs`; disposable checks cover the picker paths those scenarios do not currently exercise.
- Status: Complete; see operation ledger and validation results.

### WP4: Bind explicit imports and source assignments

- Dependencies: WP2.
- Files/interfaces: `narrative.js`, `minor_characters.js`, their import dialogs, and the `openLibraryPicker` bridge in `zet.js`.
- Work: Use the common scoped import action for Narrative elements and Minor Character sources. Carry the same universe from picking/importing through source binding. Preserve Narrative's explicit Save element behavior and Minor Character's explicit import-and-bind workflow.
- Acceptance: Search, image import, and source assignment agree on the same universe. Changed context cannot assign a returned asset to another workspace.
- Validation: `npm.cmd run test:e2e -- --grep "narrative interview, prompt, render|Minor Character workspace"`; disposable nondefault-universe browser imports verify the target catalog changes and the other catalog does not.
- Status: Complete; see operation ledger and validation results.

### WP5: Bind Inventory management and generated handoffs

- Dependencies: WP2.
- Files/interfaces: Inventory editor/organizer/import handlers, `fetchJson`, `fileUrl`, `confirmedImageMutation`, and `openGeneratedInventory` in `zet.js`; publication/replacement callers in `image_generation.js`; replacement review in `image_inventory_picker.js`.
- Work: Carry the captured owner through detail edits, organization actions, import dialogs, generated Add/Replace, previews, confirmation retries, and navigation to the published image. Migrate remaining file/download URL builders identified in WP1 without changing their purpose. Preserve version tokens, operation IDs, slot identity, and local feedback. Reuse the existing replacement transaction instead of adding another mutation path.
- Acceptance: A staged dialog or confirmation cannot silently retarget after a universe change, including where the same record ID exists in both universes.
- Validation: `npm.cmd run test:e2e -- workflow-inventory-edit.spec.mjs workflow-image-generation.spec.mjs`; disposable metadata, upload/generated replacement, cancellation, and stale-confirmation checks in isolated catalogs.
- Status: Complete; see operation ledger and validation results.

### WP6: Enforce the agreed HTTP universe contract

- Dependencies: WP1 and migration of affected callers in WP3-WP5.
- Files/interfaces: Universe middleware/context in `zet/web/app.py`, direct Inventory and file routes, indirect Inventory actions in `ad_hoc_image_generation_router.py`, `narrative_router.py`, `character_asset_container_router.py`, and `minor_character_router.py` as identified by WP1. Existing HTTP consumers in `tests/e2e`, including `workflow-inventory-edit.spec.mjs` and `workflow-image-generation.spec.mjs`, need explicit context where missing.
- Work: Centralize validation of the supplied context, reject conflicting ownership signals, and reject missing or invalid context according to Required HTTP behavior. Enumerate guarded route/method/action combinations, including multiplexed publication actions; check before a route constructs its service provider. Update existing test setup or requests only as necessary to retain their approved purpose. Do not inject a fixed default header that masks missing browser context or overrides a second universe's explicit query.
- Acceptance: Requests cannot silently select another catalog through absent, invalid, or contradictory context. Explicit valid requests resolve the intended bound app. Unrelated APIs keep their documented behavior.
- Validation: Disposable HTTP probes across every guarded operation family and representative indirect actions; verify rejection occurs before writes, service creation, or index refresh. Run `npm.cmd run test:e2e -- workflow-inventory-edit.spec.mjs workflow-image-generation.spec.mjs`, plus affected existing workflow scenarios from the ledger.
- Status: Complete; see operation ledger and validation results.

### WP7: Verify domain, storage, and background ownership

- Dependencies: WP1 and WP6 for HTTP-dependent checks.
- Files/interfaces: `EntityLibraryService`, `EntityLibraryRepository`, `ImageCatalogService`, `PathService`, `LibraryReferenceService`, `ImageGenerationWorkspace.publish`, and publication/reference consumers identified in WP1. Relevant current owners include `narrative_reference_service.py`, `narrative_scene_service.py`, `local_asset_store_service.py`, `quick_character_publication_service.py`, `image_prompt_generation_service.py`, and `image_service_runtime.py`.
- Work: Verify per-universe instances, catalog paths, derived-index keys, IDs and logical references, foreign-path rejection, replacement/publication ownership, and delayed job collection. Correct proven gaps at their existing owners. Record any consumers whose behavior cannot be verified and why. Split independent fixes into bounded additions to this packet before implementation.
- Acceptance: Resolve asset IDs and logical keys only in the requested universe, including when the same ID/key exists in two catalogs. Reject foreign paths/jobs and avoid reusing another universe's index or cached service. Completed-image selection and locking remain valid under the existing finished-image policy.
- Validation: Disposable service/storage checks using two catalogs, including a deliberately repeated asset ID and reference key, plus one representative completed-image publication/reference case. Run `npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs workflow-character-recovery.spec.mjs` and the existing Narrative journey where relevant.
- Status: Complete; see operation ledger and validation results.

### WP8: Validate integration and update affected knowledge

- Dependencies: WP3-WP7.
- Files/interfaces: The operation ledger, this plan, `Docs/COMPONENTS/LIBRARY.md`, `Docs/COMPONENTS/NARRATIVE.md`, `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/CODE_MAP.md`, `Docs/INVARIANTS.md`, and `Docs/Testing.md` where behavior or evidence changes; a new ADR under `Docs/DECISIONS/` and its index.
- Work: Close every ledger row, record retained consumers, document the shared client and HTTP contract, and review the final diff. Add a short ADR for the explicit-universe requirement and replacement of the implicit Inventory HTTP fallback. Complete and archive the plan and its supporting ledger after implementation and validation.
- Acceptance: Every entry point has recorded evidence or an explicit unresolved blocker; no known universe defect is hidden by a passing aggregate test run. Common actions use one owner where contracts match.
- Validation: Run affected scenarios first, then `npm.cmd run test:e2e` once for integration and `git diff --check`. Check changed Python/JavaScript syntax and documentation links. Record actual commands, results, and limits.
- Status: Complete; see operation ledger and validation results.

## Validation boundaries

- Existing scenarios cover Inventory edits and aliases, Image Generation publication/reconstruction, Character/Costume Wizard workflows, source consumption/recovery, Minor Characters, and Narrative authoring/rendering/finishing. They do not establish all-universe correctness or every picker/import path.
- Disposable checks must isolate library, queue, index, and storage. Exercise a nondefault selected universe with a different startup default, both directions of switching, repeated IDs/keys, foreign paths, and delayed responses. Foreign references must never be repaired by copying into the other universe automatically.
- Include representative read, create, update, replacement, and protected archive/confirmation cases. Confirm that existing completed renders and pinned source bytes remain unchanged by context corrections.
- Commands above are planned checks. Select and run them after the complete affected caller set is migrated; do not rerun unchanged groups at every packet. Verify a Python 3 interpreter before Python commands under the repository runtime rules. Implementation validation uses isolated fixtures only; live validation remains separately authorized.

## Open questions

None. Joe approved the full plan and implementation on 2026-12-03.

## Decisions

- Joe chose to include focused consolidation of common Inventory actions on 2026-12-03.
- Joe chose to reject Inventory HTTP requests without explicit universe context on 2026-12-03.

## Done criteria

- Every discovered Inventory entry point appears in the ledger with evidence that its browser, HTTP, service, storage, and background context agree, or a specifically reported blocker. An unresolved route prevents claiming the audit complete.
- Missing or contradictory context is rejected at the defined HTTP boundary, and valid requests act only on their supplied universe. No guarded action silently falls back to the server default.
- Common picker, upload, asset lookup, and image-file operations use the shared owner where contracts match. Domain services retain their eligibility and persistence policy.
- Existing approved scenarios and the required disposable universe checks pass, documentation matches the final code, and the reviewed diff contains no unrelated changes.

## Planning verification

- Source inspection confirmed representative caller omissions, existing request fallback, bound service construction, and file containment. WP1 is complete in the linked operation ledger.
- `git diff --check` passed during plan authoring. Implementation results are recorded in Final results.

## Risks and limits

- A global change to `_app` or every route could affect unrelated workflows. Keep enforcement tied to the audited Inventory actions and explicit consumers.
- Header and query values can disagree today, and dashboard transport can replace a caller's header with current global state. Preserve one captured owner throughout a request and its retries.
- Do not merge the two catalog models, change serialized IDs, migrate saved creative data, remove compatibility consumers, or weaken shared-file containment as part of consolidation.
- Existing helpers already own replacement transactions, service construction, and file containment. Reuse them; broader architectural cleanup is outside focused consolidation.

## Planning constraints

Implementation is authorized by Joe's acceptance and instruction to proceed. Keep existing local changes intact. Follow [the plan convention](../README.md), [Testing](../../Docs/Testing.md), and [universe isolation invariants](../../Docs/INVARIANTS.md#2-a-universe-owns-its-library-not-the-shared-queue). Work remains with one agent under the repository's working agreement.

## Final results

- Completed the [operation ledger](inventory-universe-boundaries/operations.md), including 295 guarded source route/method combinations and retained browser, service, background and offline consumers.
- Added the shared browser Inventory client and explicit HTTP context guard. Migrated picker/reference reads, Narrative/Minor Character imports, reconstruction, import dialogs and Inventory handoffs. Preserved existing domain eligibility, protection and publication contracts.
- Corrected the offline image-catalog migration entry point to bind configured selection or explicit `--universe` before building paths. No real migration was run.
- Existing test API setup supplies explicit fixture context through `fixture-request.mjs`. Browser requests remain unmodified; existing scenario purposes are retained. Updated the optional live scenario's API setup without running it.
- Final `npm.cmd run test:e2e` passed all 20 maintained scenarios plus the disposable boundary check (21 tests, 2.5 minutes). The final guard-only rerun passed all 295 mounted combinations (11.1 seconds including setup). Earlier focused workflow checks also passed.
- Disposable two-universe checks passed repeated-ID isolation, browser backdrop selection and import, foreign-file denial, upload replacement isolation, exact pinned-source preservation, and delayed client-response rejection. Offline migration dispatch checks passed for selected and explicit universes.
- Changed Python/JavaScript syntax, documentation links, final diff review and `git diff --check` passed. Temporary scenarios were removed; no permanent scenario, dependency, production-data write or deployment was added.
- Updated Library, Narrative, dashboard UI, invariants, code map, testing notes and [ADR 0066](../../Docs/DECISIONS/0066-explicit-inventory-universe.md). No unresolved implementation blocker remains. Live AI, an actual catalog migration and production deployment were not exercised.
