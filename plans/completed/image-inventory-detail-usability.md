# Image inventory detail usability

Make the image detail page quick to use for its main tasks: editing the name and setting the preferred reference key. Use the accepted compact layout, clear replacement actions, and Tags as the only manual organization field.

Status: complete. Joe accepted the complete plan and requested implementation on 2026-12-02. All six packets and their focused validation are complete; this record is archived in `plans/completed/`.

## In scope

- Put the name and preferred reference key near the top in a compact layout.
- Give different actions clear labels and consistent icons; remove ambiguous reuse of the same glyph.
- Make replacing the image easy to find and understand. Support files, clipboard input, and a direct Image Generation handoff. Clipboard currently serves as a workaround for the difficult generation handoff.
- Allow any completed Image Generation result to replace an eligible existing Inventory image. Let the user choose the target, with the original Inventory source preselected when available, then review and confirm.
- Make file, clipboard, and generated replacement all update the existing Inventory item. Retain its ID, name, preferred key, reference aliases, notes, and organization. Future live references resolve the new image; saved snapshots and completed renders remain unchanged.
- Remove the inventory detail page's Minor Character link/process because that work is available in the Minor Character workspace. Trace surviving consumers before proposing backend removal.
- Keep prompt access and Generate identity available as occasional tasks.
- Keep Tags as the only manual organization field on the detail page. Remove its entity, set, and facet editing controls while preserving stored relationships, automatic workflow metadata, and their search contributions. Existing Inventory organizer screens and storage are outside this page change.
- Preserve saved creative data, stable references, workflow ownership, and image lock protections.

## Open questions

No unresolved product questions. Joe accepted the compact layout, Tags-only detail controls, any completed generation result as a replacement source, replacement of the existing Inventory item, and the complete implementation plan.

## Research entry points

- [Current maintenance routes](../../Docs/CODE_MAP.md#current-maintenance-routes) identifies EntityLibraryService and LocalAssetSourceService as the library and reference owners.
- [Library](../../Docs/COMPONENTS/LIBRARY.md) describes catalog authority, atomic editor saves, preferred references, and workflow publication. Verify these contracts against code before design decisions.
- [UI style guide](../../Docs/UI_STYLE_GUIDE.md) owns the shared action and glyph vocabulary.
- [Testing](../../Docs/Testing.md) owns the approved validation scenarios. No new permanent tests are authorized.

## Behavior verified before implementation

- [Detail markup](../../zet/web/templates/index.html) puts the preferred reference key below organization and prompt fields. Entity and set controls reserve six and five visible rows. Replacement and Minor Character actions appear in a later Image actions section.
- [Inventory controller](../../zet/web/static/zet.js), `modifyEntityLibraryImageWithGenerator`, already stages an image into Image Generation with `source_asset_id` and `source_checksum`. Its button is hidden for pipeline and archived assets.
- [Image Generation controller](../../zet/web/static/image_generation.js) shows Update Image Inventory only when the candidate's job has `source_asset_id`. Its confirmation says it replaces the original image; the success result stays on the board. A result without that source binding does not receive this action.
- [EntityLibraryService](../../zet/services/entity_library_service.py), `replace_asset`, imports a replacement asset, transfers logical keys, and copies organization links. It retains the old asset for direct usages and otherwise marks it obsolete. `apply_generated_image` instead updates the existing asset after checking its captured checksum and rejects workflow locks, pipeline assets, and archived images. These are materially different replacement contracts.
- Entity Inventory text search includes the label, notes, preferred key, entity/variant names, set names, tags, and facets. Narrative's element-reference dialog calls `NarrativeSceneService.library_options` through `/api/narrative/library`, which uses this Entity Inventory search with approved status and ten results.
- [Shared picker](../../zet/web/static/image_inventory_picker.js), used for Narrative backdrop input, searches `/api/image-catalog` with one text query. That route calls `ZetApp.indexed_list("inventory", ...)`. `ZetApp._indexed_list_rows` indexes entity names, set names, facets, and tags for entity assets. Those fields therefore contribute to single-box searches too; their value is not confined to separate filters.
- The derived entity Inventory row's search text omits the preferred reference key and notes, unlike direct Entity Inventory search. Record this difference without expanding this plan into a general search rewrite. Preserve existing search contributions when simplifying manual organization.
- [Minor Character publication](../../zet/services/quick_character_publication_service.py) writes reference sets with source/view roles and maintains their current members. Removing the manual organization controls does not establish that the underlying reference-set model can be deleted.
- `effective_descriptors` defines entity/variant/set inheritance, but a repository symbol search found no caller beyond its definition. Do not present that helper alone as proof of active prompt inheritance; inspect the actual prompt readers.
- [Existing Inventory scenario](../../tests/e2e/workflow-inventory-edit.spec.mjs) checks atomic API edits, unchanged bytes, invalid-key rollback, and retained reference aliases. Its only browser assertion opens the Inventory page; it does not verify detail layout or replacement.
- [ImageGenerationWorkspaceService](../../zet/services/image_generation_workspace_service.py), `publish`, fences the selected slot assignment before calling [AdHocImageGenerationService](../../zet/services/ad_hoc_image_generation_service.py), `apply_to_source`. That method currently requires the generated job's original source ID and checksum. The agreed arbitrary-target flow needs an explicit target and a reviewed current target version in the service contract.
- [NarrativeReferenceService](../../zet/services/narrative_reference_service.py), `_pin` and `_store_snapshot`, copies an Inventory backdrop's bytes and records their checksum. Replacing Inventory must preserve such saved snapshots and completed renders; it must not promise to rewrite every existing scene use.
- [Shared image-button helper](../../zet/web/static/image_card_ui.js) includes Modify, Replace, and Archive among its standalone controls. `actionFor` maps Modify and Replace to `refine`, then `decorate` converts them to icons with a visually hidden label. Fix this page's controls explicitly rather than changing icon semantics across unrelated boards.
- [Minor Character controller](../../zet/web/static/minor_characters.js) owns the detail-page button handler. It calls the owner lookup and either opens the owning workspace or uses `entryAsset` to set up a new workspace source. The workspace's own Inventory source picker is separate and must remain. Remove the button, its handler, and state used solely for that handoff; retain workspace/publication/compatibility services.

## Accepted compact layout

Joe accepted this layout on 2026-12-02. Use existing Zet styles, visible text labels, and a modest preview beside the primary fields. On narrow screens, the fields appear before the image. Exact spacing and preview size are illustrative; preserve image aspect ratio and full-size viewing.

```text
Back to search       Image details

Compact image        Name
preview              Preferred reference key
                     Tags
Replace image...     Save changes   [local save feedback]
Edit in Image
Generation

> Prompt and identity
> Notes and status
> References and usage

Archive image...
```

- Keep name, key, Tags, and Save together at entry. Retain the explicit Save action, atomic saves, unsaved-change handling, and local success/error feedback.
- Replace image opens compact Browse/Paste controls followed by review of the old and new images. Keep Edit in Image Generation distinct and visibly labeled.
- Prompt and identity contains generation prompt, negative prompt, identity, costume text, Generate Prompt, and Generate Identity. These remain available without occupying the initial editing area.
- Notes and status, plus logical references and recorded usages, remain available in their respective disclosures. Usage maintenance stays on demand.
- Archive remains a separate labeled action using the existing protection/confirmation behavior. Workflow-owned images retain their eligibility rules and an explanation of where their lock must be changed.
- Remove the detail-page Minor Character action and manual entity/set/facet fields. Hidden organization must be omitted from normal editor PATCH payloads so a name/key edit cannot erase or flatten relationship roles, variants, or set order.

An editable local mockup and desktop/mobile preview captures are saved in this chat's visualization directory under `C:/Users/Joe/.codex/visualizations/2026/12/03/01a23939-12e3-7503-8834-ad644e466894/`. The mockup uses illustrative content and local interactions; it does not change Zet data.

## Replacement design

**Any completed result can replace an Inventory image.** Joe chose this on 2026-12-02. The flow is: completed result -> Replace Inventory image -> choose target, with its original source preselected when available -> review and confirm. Keep Browse and Paste near the Inventory detail image as additional replacement inputs.

**Replacement updates the existing Inventory item.** Joe chose this on 2026-12-02. Keep its asset ID, name, preferred reference key, reference aliases, notes, and organization. Future live reference resolution uses the new image. Preserve completed renders and captured input snapshots.

Generated replacement must retain the selected result's exact prompt and captured inputs as its production record. Preserve workflow lock protections, show the old and new images before confirmation, and recheck candidate identity and the reviewed target version on the server. Replacement must not silently overwrite another client's intervening update or relink an unrelated target on retry. Normal-library writes and destructive cleanup remain outside this implementation; validation uses isolated fixtures.

### Implementation design

- **One owner for byte replacement.** Extend the existing revision-based update in `EntityLibraryService` into a common replacement operation used by uploads and generated results. Keep reusable policy and file/catalog transactions behind `ZetApp`; routes only parse requests and translate domain errors.
- **Preserve metadata and history.** Stage new bytes at a revision-specific path, then atomically update the existing catalog row. Retain prior bytes and a provenance receipt describing the previous revision. Do not create another Inventory row, transfer keys, mark the current item obsolete, or delete old files as part of replacement. Names, status, notes, identity/costume descriptions, organization, and keys remain unchanged.
- **Keep production provenance accurate.** Generated replacement adopts the selected result's exact prompt and negative prompt without trimming or recompilation and preserves its frozen inputs/result identity. File/clipboard replacement retains editable descriptive text, records upload/clipboard origin without claiming a known generation prompt, and preserves previous production evidence with the previous revision. Do not regenerate identity or prompt automatically.
- **Fence the reviewed target.** Expose a replacement version and eligibility/reason with the asset detail. The commit must include that version and an operation ID. In the catalog transaction, recheck the asset ID, current version, availability, status, and workflow ownership. Reject a stale target with a conflict requiring a refreshed preview. Use the existing provenance JSON store for receipts; no catalog schema migration is expected.
- **Keep retries safe.** Bind the receipt to the operation ID, target ID, reviewed version, and replacement/result identity. A repeated submission cannot apply to another target, overwrite a later replacement, create another revision, or duplicate provenance. A failed catalog commit leaves the prior image current and removes only newly staged, unreferenced bytes.
- **Keep generated candidates independent.** Capture `slot` and `expected_assignment` when the action opens and retain them through target selection and review. Recheck the candidate at commit. Publishing a replacement does not select, clear, unlock, or otherwise change the generated candidate.
- **Use captured inputs, not source freshness, for a completed result.** The original Inventory source is a target suggestion. Its historical checksum must not block applying the completed image to a currently reviewed target. Preserve original source evidence; enforce the reviewed target's current version. This follows [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
- **Retain existing lock boundaries.** Workflow-owned and pipeline images cannot be overwritten through this generic flow. Explain that their image must be changed in the owning workflow. Keep normal image validation, universe isolation, and generated-result ownership checks. Do not bypass the workflow by copying into its lock path.
- **Acknowledge success in place.** Refresh the affected detail/thumbnail and derived index after commit. Show a local success message naming the target, with an Open Inventory image action from Image Generation. Leave Image Generation on its current board; offer retry after a failure while retaining the chosen target/input and draft edits.

Implemented interface extensions:

| Boundary | Planned extension |
| --- | --- |
| `GET /api/entity-library/assets/{asset_id}` | Add a replacement version and eligibility/reason for the reviewed target. |
| `GET /api/entity-library/assets` | Add a replacement-only filter for paged target selection, implemented by the library service. Keep ordinary search behavior unchanged. |
| `PUT /api/entity-library/assets/{asset_id}/image` | Retain the image body/content type; add required reviewed-version and operation-ID arguments. Commit through the common same-item replacement operation. |
| `POST /api/image-generation/assets/{asset_id}/inventory-update` | Retain slot/assignment fencing; add explicit target ID, reviewed target version, and operation ID. Validate against the chosen target rather than requiring the job's original source. |

Use one consistent field vocabulary for those additions during implementation. Existing upload and generated callers must be updated together with their adapters; do not deploy a partially converted replacement path.

## Organization audit and decision

**Tags are the only manual organization field on this detail page.** Joe chose this on 2026-12-02. Preserve existing relationships and automatic workflow metadata internally. The broader organizer screens and data model remain unchanged by this plan.

| Feature | Verified active effect | Agreed treatment |
| --- | --- | --- |
| Entity links and variants | Add names to both relevant search paths and supply classification. `LibraryDeletionService` uses entity/variant links to identify phase and costume images; Minor Character publication carries subject links from source images. | Preserve existing links and automatic workflow writes; remove manual detail-page controls. |
| Reference sets | Add names to search; Minor Character publication maintains source/view role membership. Logical references can also retain a set ID. | Preserve stored relationships and workflow writes; remove manual detail-page controls. |
| Facets | Add structured search terms such as `view:front`. Publication writes view, framing, and pipeline metadata automatically. | Retain automatic classification; use tags for manual labels. Do not flatten or delete existing facet records in this change. |
| Tags | Add free text to both scene-search paths and Entity Inventory search. | Keep as the primary manual organization control, with help stating that tags help find the image. |

This recommendation does not convert existing entity names, set names, or facets into tags. Existing search terms remain available through their stored relationships. A later model retirement would require a separate consumer/removal manifest and data-preservation plan; it is not needed to make this page simpler.

Also preserve entity/set descriptor data: it contributes to the catalog's descriptor-ready indicator. No caller of `effective_descriptors` was found, so shared prompt inheritance remains unproven rather than a reason to retain prominent manual controls.

## Impact and boundaries

The affected owners are the Inventory detail controller/markup, library replacement service/facade, Image Generation publication service/controller, and the existing picker. Reuse [ZetImageInput](../../zet/web/static/image_input.js) for file/clipboard behavior, including permission failures and file-picker fallback. Reuse the existing `image-card-text-control` opt-out for visible action labels; no global glyph rewrite is needed.

Remove only the detail-page Minor Character button, its browser handler, and state/callback wiring used exclusively by that handoff. Preserve its workspace's own source picker, main navigation, published-image opening, saved workspaces, owner services/routes, and compatibility readers. No source-file deletion or creative-data migration is required.

Preserve existing organization rows, links, role/order information, and automatic publication writes. The editor must stop sending `entity_links`, `set_ids`, and `facets` merely because its controls have been removed. Retain existing management screens and API contracts for other consumers. This plan does not retire entity/variant/set/facet storage or rewrite search.

Reuse existing dependencies. Use one implementer; packets do not authorize delegation. Local implementation and isolated checks require an explicit request after planning. Live library writes, live AI calls, destructive cleanup, external writes, new dependencies, and permanent test expansion retain their existing approval boundaries.

## Luna sized implementation packets

Each packet is one bounded responsibility. All six packets are complete. WP2-WP5 form one integrated replacement change and must not be deployed piecemeal.

### WP1 - Compact detail editing and remove the Minor Character handoff

- Status: complete.
- Dependencies: none.
- Files/interfaces: `zet/web/templates/index.html`, scoped rules in `zet/web/static/zet.css`, detail-editor code in `zet/web/static/zet.js`, and the handoff-only handler/state in `zet/web/static/minor_characters.js`.
- Work: implement the accepted layout; put name/key/Tags/Save together; retain prompt/identity, notes/status, and references/usage in disclosures. Remove manual organization controls and their snapshot/load/save dependencies. Remove the Minor Character handoff. Apply `image-card-text-control` to the detail actions to retain visible labels.
- Acceptance: name/key edits preserve bytes, aliases, all hidden relationships, and draft behavior; no null-element errors remain after control removal. Name and key are visible on entry at desktop and narrow widths. The Minor Character workspace still accepts its own Inventory sources.
- Validation: `node --check zet/web/static/zet.js`; `node --check zet/web/static/minor_characters.js`; `npm run test:e2e -- workflow-inventory-edit.spec.mjs workflow-minor-character.spec.mjs`. Inspect the real isolated detail page at 1280px, 768px, and 390px with short and long labels. Use a disposable browser check for the removed-control save boundary because the maintained Inventory scenario does not exercise it.

### WP2 - Shared same-item replacement transaction

- Status: complete.
- Dependencies: none; required by WP3 and WP4.
- Files/interfaces: `zet/services/entity_library_service.py`; existing repository transaction and provenance contracts in `zet/repositories/entity_library_repository.py` are consumers, with no schema migration planned.
- Work: generalize the existing revision-based generated update into the common library replacement owner. Add target eligibility/version and operation receipts; stage validated bytes, recheck inside the transaction, retain metadata/history, and handle retry/rollback without deleting prior bytes. Keep wrappers narrow until both adapters use the new contract.
- Acceptance: a replacement keeps the asset ID, all keys and metadata; direct and logical resolution see the same new bytes. Stale/replayed/conflicting requests cannot overwrite another change or a workflow lock. A transaction failure leaves the old image intact. Exact generated prompts and frozen production evidence survive independently of current source values.
- Validation: one disposable service fixture under ignored `test-results/` with an isolated catalog covers successful upload and generated replacement, one stale-target rejection, replay, workflow protection, and rollback. Reuse this fixture through WP4 rather than adding a test suite or a permanent test per branch. Run `npm run test:e2e -- workflow-inventory-edit.spec.mjs` for existing catalog contracts.

### WP3 - File and clipboard replacement with review

- Status: complete.
- Dependencies: WP1 and WP2.
- Files/interfaces: `ZetApp.entity_library_replace_asset` in `zet/app.py`; the image PUT/detail/list adapters in `zet/web/app.py`; replacement markup in `zet/web/templates/index.html`; `zet/web/static/zet.js`; scoped CSS only as needed.
- Work: wire the facade/routes to the common operation and expose the reviewed target version/eligibility. Use shared Browse/Paste controls. Preview the selected replacement alongside the current image; require explicit confirmation, retain drafts/input on failure, and clear pending replacement state when selecting another asset or universe. Keep backend eligibility and filesystem behavior out of the route/controller.
- Acceptance: Browse and Paste reach the same review/commit path. Cancel leaves catalog and bytes unchanged. Confirm updates the same item and refreshes its preview with no stale browser cache. Unsupported, unavailable, protected, and conflicting targets receive local explanations; they do not partially commit.
- Validation: `node --check zet/web/static/zet.js`; the WP2 disposable fixture through the actual HTTP boundary, plus a disposable browser journey using prepared files/clipboard data. Run `npm run test:e2e -- workflow-inventory-edit.spec.mjs`. Clipboard behavior must be checked in isolated Chromium; physical-device clipboard behavior must be reported as unverified if not exercised.

### WP4 - Generated result replacement of an explicit target

- Status: complete.
- Dependencies: WP2.
- Files/interfaces: `zet/services/image_generation_workspace_service.py`, `zet/services/ad_hoc_image_generation_service.py`, `ZetApp.entity_library_apply_generated_image` in `zet/app.py`, and the publication adapter in `zet/web/ad_hoc_image_generation_router.py` only where needed.
- Work: accept the explicit target/version/operation ID while retaining slot and assignment checks. Retrieve the owned completed result and its frozen production record server-side. Use the common replacement transaction. Preserve add-to-Inventory behavior, generation state, candidate selection, and reconstruction metadata.
- Acceptance: a completed result with no original Inventory source can replace a chosen eligible target. A completed result whose old source changed can replace a freshly reviewed target without a source-freshness blocker. Changed slot assignments and changed target versions are rejected. Repeated requests are safe.
- Validation: extend the same disposable service/HTTP journey from WP2 with a prepared completed result and the two representative conflicts. Run `npm run test:e2e -- workflow-image-generation.spec.mjs workflow-image-reconstruction.spec.mjs`; these preserve their existing publication and frozen-input purposes and do not prove arbitrary-target replacement on their own.

### WP5 - Generated result target picker and confirmation

- Status: complete.
- Dependencies: WP3 and WP4.
- Files/interfaces: `zet/web/static/image_generation.js`, replacement mode in `zet/web/static/image_inventory_picker.js`, related dialog markup in `zet/web/templates/index.html`, and scoped `zet/web/static/zet.css` rules. Use the library's paged replacement-only search from WP3; ordinary picker consumers retain their existing behavior.
- Work: offer the visibly labeled Replace Inventory image action for every completed result. Preselect an eligible original source when present, allow choosing another target, and show old/new images plus the retained name/reference before commit. Keep Add to Inventory distinct. Preserve result/target context through failures and acknowledge success with an Open Inventory image action.
- Acceptance: an independently generated result can replace a searched target without clipboard transfer. Starting from Inventory suggests its source without silently committing to it. Cancel changes nothing. A conflict retains context and offers refreshed review. Normal Narrative/Minor Character pickers still work.
- Validation: `node --check zet/web/static/image_generation.js`; `node --check zet/web/static/image_inventory_picker.js`. Use the same prepared-result browser journey for target search, preview, cancel, success, and conflict. Run the existing Image Generation and Minor Character scenarios; use a disposable check of one Narrative element search and one shared backdrop picker with a known tag to prove their two search paths still work.

### WP6 - Documentation, integrated validation, and handoff

- Status: complete.
- Dependencies: WP1-WP5.
- Files/interfaces: this plan; `Docs/COMPONENTS/LIBRARY.md` for replacement ownership/history; `Docs/COMPONENTS/DASHBOARD_UI.md` for the detail interaction; `Docs/DATA_MODEL.md` for the existing provenance store's revision receipts; `Docs/CODE_MAP.md` for significant replacement/picker entry points. Record the durable same-item replacement choice in a short ADR using the next available number and link it from `Docs/DECISIONS/README.md`.
- Work: update only affected knowledge after implementation. Correct stale replacement text, explain manual Tags versus internal relationships, and record observed commands/results and any validation limits. Keep the UI style guide as the existing vocabulary owner rather than duplicating it.
- Acceptance: implementation follows the accepted layout and replacement contract; data and source-removal boundaries remain intact. No unapproved dependencies, permanent tests, live operations, or unrelated cleanup appear in the final diff.
- Validation: run the focused combined command below once after integration, reuse the disposable checks above, inspect the final diff, and run `git diff --check`. Record actual results, then move the plan to `plans/completed/` only after implementation is complete.

## Validation plan and known gaps

Run from the repository root after implementation:

```powershell
npm run test:e2e -- workflow-inventory-edit.spec.mjs workflow-image-generation.spec.mjs workflow-image-reconstruction.spec.mjs workflow-minor-character.spec.mjs
git diff --check
```

The approved Inventory scenario proves atomic API edits, byte preservation on metadata edits, key validation, and alias retention. The Image Generation scenario covers ordinary Inventory publication; reconstruction and Minor Character scenarios retain their existing purposes. None is a maintained scenario for this new replacement interaction or compact layout. Disposable prepared-response service/HTTP/browser checks fill those named gaps without introducing permanent coverage.

Keep checks isolated from the normal library, shared queue, machine indexes, and live AI services. Run no optional live Narrative check. Verify one representative completed result through the transport boundary and one preserved Narrative backdrop snapshot; do not add polling, full-library lineage scans, or recurring validation. Scope screenshots to the accepted desktop/tablet/narrow layout and inspect errors, focus, local feedback, and long field values.

## Risks and implementation checkpoints

- The largest correctness risk is changing upload replacement from a new asset to the same asset. Land all replacement adapters together, retain prior bytes, and verify both direct and logical references.
- Removing controls while leaving snapshot/save references to them can crash the editor or erase relationships. WP1 owns all of those references together and verifies the actual browser PATCH payload.
- A target chosen after generation differs from the generation source. Keep candidate identity, source provenance, and reviewed target version separate. Historical source differences remain advisory; current target conflicts require another review.
- Existing organization storage remains useful to active workflows. Full model retirement and conversion of historical metadata are excluded; any later proposal needs its own consumer manifest and approval.
- If implementation reveals a required schema migration, new dependency, inability to retain production evidence, or a need to alter protected workflow images, stop that expansion and present the concrete issue. Routine local engineering choices within this plan remain with the implementer.

## Validation observed

Implementation results on 2026-12-02:

- WP1-WP5 implemented. The detail page uses the accepted layout and text actions; hidden organization is omitted from PATCH; the Minor Character button, handler, entry state, and handoff-only bridge callback are removed. The shared button decorator now honors its existing text-control opt-out for explicit callers too.
- Common replacement uses `replacement.allowed/reason/version`, `expected_version`, `operation_id`, and generated `target_asset_id`. The file PUT also records `source` (`upload` or `clipboard`). The retained standalone generated `/apply` route was found during implementation and updated to require the same reviewed target fields; it does not bypass the new contract.
- The existing provenance table stores receipts and captured-input paths; no schema migration or new dependency was required. The Data Model's stale schema number was corrected to the repository's existing version 5.
- The final integrated run of four focused approved scenarios passed (19.6s): Inventory edit, Image Generation, reconstruction, and Minor Character management. A disposable service fixture passed same-ID/alias/metadata/history preservation, safe replay, stale/cross-target operation rejection, workflow protection, rollback, exact prompts, and durable frozen references.
- A disposable isolated HTTP/Chromium journey passed actual detail PATCH preservation, long-name layout at 1280/768/390px, file cancel/conflict/refresh/confirm, prepared clipboard Paste, both Narrative search paths, independent generated target selection/publication, linked-result publication after source changes, assignment fencing/replay, and unchanged saved backdrop bytes. No browser exceptions were observed. The fixture data lives outside Git as required by TaskWorkflowRepository; scripts and captures are under ignored `test-results/inventory-detail/`.
- Desktop and narrow real-page captures were inspected. The duplicate long image title was replaced by Image details and organizer navigation hides while detail is open, keeping the primary fields near the top. The full system clipboard and physical devices remain untested; clipboard input was supplied through a prepared browser Clipboard API response.
- ADR 0063 and the affected Library, Dashboard UI, Local Characters, Data Model, and Code Map documents are updated. The ADR index has pre-existing non-UTF-8 bytes, so its ASCII entry was inserted without re-encoding the rest of that file.

- Final source checks passed: six changed JavaScript files passed `node --check`, six changed Python files parsed with the verified Python 3 interpreter, and `git diff --check` passed. The last browser run also checked replacement dialog fit at 1280/390px and malformed confirmation rejection. Desktop and mobile captures were visually inspected.
- The final diff review excluded concurrent Narrative changes in `Docs/COMPONENTS/NARRATIVE.md`, `zet/web/static/narrative.css`, a separate Narrative plan, and an unrelated line in Dashboard UI. Those edits were preserved.

Planning checks, before implementation:

- Read the repository knowledge index, plan convention, and relevant code-map/library references.
- The worktree was clean before creating this brief.
- No application changes or application tests have been run.
- Continued with source inspection only. Brief updates passed `git diff --check`; no application behavior has been exercised.
- Disposable checks of the standalone mockup passed at widths 1024, 736, 390, and 320 pixels, with no horizontal overflow or script errors. Local save feedback and prompt/replacement disclosures worked. Desktop and mobile preview captures were visually inspected. These checks do not validate the running dashboard or live clipboard/file input.
- Final plan review confirmed six bounded packets and 18 valid local documentation/source links, with no trailing whitespace or prohibited dash characters. `git diff --check` passed. Git status showed only this new plan file in the repository; no application files changed.

## Final results

The Inventory detail page now prioritizes name, preferred reference key, and Tags, uses compact image/text actions, and retains occasional tools in disclosures. The Minor Character handoff is removed while its workspace intake remains.

File, clipboard, and any completed generated result can replace an eligible existing item after old/new preview and explicit confirmation. The common library transaction preserves IDs, aliases, metadata, earlier bytes, and frozen production evidence; it fences candidate/target changes and receipts make retries safe. Captured Narrative backdrop bytes remain unchanged.

Application changes are in the existing library/facade/router owners and Inventory/Image Generation controllers, picker, shared input/button helpers, markup, and scoped CSS. No new dependencies, permanent tests, schema migration, normal-library mutation, or live model work were introduced. Physical-device and real system clipboard behavior remain unverified; prepared browser clipboard data was exercised. There are no implementation blockers.
