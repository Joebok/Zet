# Inventory operation ledger

The HTTP guard runs before route dependencies, service construction, or body handling. Every route below requires explicit, consistent universe context. The disposable OpenAPI-driven check exercised all 295 mounted guarded route/method combinations without context and observed JSON HTTP 400 responses. This static source listing also preserves retained endpoints and their callbacks.

## Browser actions

| Action family | Callers and owner | Evidence / result |
| --- | --- | --- |
| Search, paging, thumbnails, selection | image_inventory_picker.js and image_input.js; ZetInventory client | Explicit owner required; selection generation and workspace predicate checked before callbacks. Nondefault backdrop browser journey passed. |
| Character/Costume/phase reference intake | character_wizard.js, Costume Wizard in zet.js, character_asset_container.js | Shared imageFile conversion preserves file-input events; phase references use state.scope.universe_id (not absent state.universeId). Existing wizard and source workflows pass. |
| Reconstruction and generated references | image_generation.js | Shared scoped asset lookup and imageFile; existing scope token checks retained. Reconstruction and generation workflows pass. |
| Narrative elements and Minor Character intake | narrative.js, minor_characters.js | Shared importImage; owning mount/draft/epoch checked. Save-element and bind-source policies retained. |
| Inventory editor, organizer, aliases, usage, archive | zet.js fetchJson and confirmedImageMutation | Existing request owner/selection fencing retained; supplied owner cannot be overwritten with a different current owner. Server guard covers all entity-library methods. |
| Imported/generated Add and Replace | zet.js, image_generation.js, reviewReplacement | Import owner captured on open; replacement versions/operation IDs and current-context checks retained. Disposable replacement and pinned-source preservation passed. |
| Minor Character and retained picker bridges | zetQuickCharacterWizard.openLibraryPicker | Callback captures owner; existing entity filters and source eligibility retained. |
| File, download, Compare and full-size previews | inventory client, fileUrl/downloadFileUrl and Compare URL builder in zet.js | URLs include universe; Compare intentionally supplies each side's own explicit universe. Foreign-file HTTP check returns 404. |

## Backend and offline ownership

| Consumer | Existing owner / conclusion |
| --- | --- |
| Entity catalog, metadata, organization, references, locks | ZetApp.from_config binds UniverseService config before constructing EntityLibraryRepository/EntityLibraryService. IDs and keys resolve against that catalog; no global asset lookup. Repeated-ID isolated update left the other catalog unchanged. |
| Record catalog and derived discovery | ImageCatalogService retains its PathService and separate model. LibraryIndexService constructs paths from bound config; LibraryIndexRepository keys its database by resolved library root. No catalog/model merge. |
| File and saved workflow references | PathService.resolve_served_path confines browser reads to selected root or permitted Shared_Library. EntityLibraryService._asset_path rejects absolute/outside lock paths; imported paths use managed basenames. LibraryReferenceService retains typed portable path rules. No new source-lineage blockers. |
| Narrative source pins and finished images | NarrativeReferenceService resolves Inventory through author.app, then pins independent bytes. Disposable replacement retained the original pinned source; the maintained finishing/source workflows remain regressions. |
| Character, Minor Character and identity publication | Current service owners retain their bound app/PathService and existing lock/publication transaction. Their HTTP families now require explicit context before service selection. Existing publication/source-consumption scenarios passed. |
| Image Generation and prompt generation | image_service_runtime caches on the bound app. AdHocImageGenerationService forbids rebind across universe roots and checks captured job ownership; ImageGenerationWorkspace.publish retains slot/assignment fencing. |
| Background collection / recovery | AIJobCoordinator caches/resolves apps by recorded universe, groups jobs by universe and uses bound domain handlers. Browser selection is not its owner. Existing recovery and multi-universe queue scenarios passed. |
| migrate_image_catalog CLI | Defect corrected: previously constructed PathService on container config. Now binds through UniverseService using --universe or configured selection before constructing migration service. Disposable mocked command checks passed for both choices; no actual migration run. |
| backfill_costume_references CLI | Already constructs ZetApp.from_config with optional --universe, otherwise configured selection. Kept existing interface. |
| reconcile_inventory_locks, migrate_minor_character_collections, repair_archived_reference | Offline tools use explicit universe roots/descriptors, confinement and reviewed manifests. Retained as offline consumers; not executed against creative data. |
| catalog/index/universe migration and release tooling | Separate authority and derived-cache paths retained. Root-level universe conversion and release management are not image-selection APIs and remain outside the HTTP guard. |

## Exact guarded source routes

Multiplexed operation routes protect every operation, including Inventory Add/Replace/metadata, selection, lock/unlock and cleanup. Related workflow routes share the same explicit request contract so a read or prerequisite cannot silently use a different default.

| Method | Route | Source callback |
| --- | --- | --- |
| GET | `/api/assets` | `app.py:assets` |
| POST | `/api/assets/advance-all` | `app.py:advance_all_assets` |
| GET | `/api/assets/{asset_id}` | `app.py:asset_detail` |
| POST | `/api/assets/{asset_id}/keep-locked` | `app.py:keep_locked` |
| POST | `/api/assets/{asset_id}/promote-to-locked` | `app.py:promote_to_locked` |
| POST | `/api/assets/{asset_id}/regenerate` | `app.py:regenerate` |
| POST | `/api/assets/{asset_id}/regenerate-and-clear-references` | `app.py:regenerate_and_clear_references` |
| POST | `/api/assets/{asset_id}/run-current-worker` | `app.py:run_current_worker` |
| POST | `/api/assets/{asset_id}/run-housekeeping` | `app.py:run_housekeeping` |
| DELETE | `/api/character` | `app.py:character_delete` |
| GET | `/api/character-containers/{pipeline}` | `character_asset_container_router.py:detail` |
| PUT | `/api/character-containers/{pipeline}/render-settings` | `character_asset_container_router.py:save_render_settings` |
| PUT | `/api/character-containers/{pipeline}/sources/phase-change-upload` | `character_asset_container_router.py:upload_phase_source` |
| PUT | `/api/character-containers/{pipeline}/sources/{source_name}` | `character_asset_container_router.py:save_source` |
| GET | `/api/character-containers/{pipeline}/template` | `character_asset_container_router.py:governing_template` |
| GET | `/api/character-containers/{pipeline}/template-proposals` | `character_asset_container_router.py:latest_template_proposal` |
| POST | `/api/character-containers/{pipeline}/template-proposals` | `character_asset_container_router.py:propose_template` |
| GET | `/api/character-containers/{pipeline}/template-proposals/{proposal_id}` | `character_asset_container_router.py:template_proposal` |
| POST | `/api/character-containers/{pipeline}/template-proposals/{proposal_id}/accept` | `character_asset_container_router.py:accept_template_proposal` |
| PUT | `/api/character-containers/{pipeline}/template-proposals/{proposal_id}/decisions` | `character_asset_container_router.py:decide_template_review` |
| POST | `/api/character-containers/{pipeline}/template-reviews` | `character_asset_container_router.py:start_template_review` |
| GET | `/api/character-containers/{pipeline}/template-sources` | `character_asset_container_router.py:template_sources` |
| POST | `/api/character-containers/{pipeline}/views/{view}/candidates` | `character_asset_container_router.py:prepare_candidates` |
| GET | `/api/character-containers/{pipeline}/views/{view}/candidates/{candidate_id}/image` | `character_asset_container_router.py:candidate_image` |
| GET | `/api/character-containers/{pipeline}/views/{view}/candidates/{candidate_id}/inputs/{index}` | `character_asset_container_router.py:candidate_input` |
| POST | `/api/character-containers/{pipeline}/views/{view}/candidates/{candidate_id}/retry` | `character_asset_container_router.py:retry_candidate` |
| POST | `/api/character-containers/{pipeline}/views/{view}/candidates/{candidate_id}/submit` | `character_asset_container_router.py:dispatch_candidate` |
| POST | `/api/character-containers/{pipeline}/views/{view}/candidates/{candidate_id}/{action}` | `character_asset_container_router.py:board_action` |
| POST | `/api/character-containers/{pipeline}/views/{view}/delete-drafts` | `character_asset_container_router.py:delete_drafts` |
| POST | `/api/character-containers/{pipeline}/views/{view}/delete-drafts/preview` | `character_asset_container_router.py:preview_delete_drafts` |
| POST | `/api/character-containers/{pipeline}/views/{view}/delete-non-selected` | `character_asset_container_router.py:delete_non_selected` |
| POST | `/api/character-containers/{pipeline}/views/{view}/delete-non-selected/preview` | `character_asset_container_router.py:preview_delete_non_selected` |
| POST | `/api/character-containers/{pipeline}/views/{view}/generate` | `character_asset_container_router.py:generate` |
| POST | `/api/character-containers/{pipeline}/views/{view}/image-generation-stage` | `character_asset_container_router.py:stage_image_generation` |
| POST | `/api/character-containers/{pipeline}/views/{view}/luna-review` | `character_asset_container_router.py:luna_review` |
| GET | `/api/character-containers/{pipeline}/views/{view}/progress` | `character_asset_container_router.py:progress` |
| POST | `/api/character-containers/{pipeline}/views/{view}/prompt` | `character_asset_container_router.py:compile_prompt` |
| DELETE | `/api/character-phase` | `app.py:character_phase_delete` |
| GET | `/api/character-wizard` | `app.py:character_wizard_options` |
| POST | `/api/character-wizard` | `app.py:character_wizard_create` |
| GET | `/api/character-wizard/{sid}` | `app.py:character_wizard_detail` |
| GET | `/api/character-wizard/{sid}/images/{slot}` | `app.py:character_wizard_image` |
| GET | `/api/character-wizard/{sid}/progress` | `app.py:character_wizard_progress` |
| POST | `/api/character-wizard/{sid}/{action}` | `app.py:character_wizard_action` |
| GET | `/api/compare/side` | `app.py:compare_side` |
| GET | `/api/costume-wizard` | `app.py:costume_wizard_sessions` |
| POST | `/api/costume-wizard` | `app.py:costume_wizard_create` |
| GET | `/api/costume-wizard/{session_id}` | `app.py:costume_wizard_status` |
| POST | `/api/costume-wizard/{session_id}/abandon` | `app.py:costume_wizard_abandon` |
| POST | `/api/costume-wizard/{session_id}/accept` | `app.py:costume_wizard_accept` |
| POST | `/api/costume-wizard/{session_id}/answers` | `app.py:costume_wizard_answers` |
| PUT | `/api/costume-wizard/{session_id}/draft` | `app.py:costume_wizard_update_draft` |
| POST | `/api/costume-wizard/{session_id}/generate` | `app.py:costume_wizard_generate` |
| GET | `/api/costume-wizard/{session_id}/images/{index}` | `app.py:costume_wizard_image` |
| PUT | `/api/costume-wizard/{session_id}/model` | `app.py:costume_wizard_model` |
| GET | `/api/costume-wizard/{session_id}/progress` | `app.py:costume_wizard_progress` |
| POST | `/api/costume-wizard/{session_id}/refine` | `app.py:costume_wizard_refine` |
| POST | `/api/costume-wizard/{session_id}/render` | `app.py:costume_wizard_render` |
| PUT | `/api/costume-wizard/{session_id}/sections` | `app.py:costume_wizard_sections` |
| POST | `/api/costume-wizard/{session_id}/sections/{section}/{action}` | `app.py:costume_wizard_section_action` |
| GET | `/api/costume-wizard/{session_id}/test-image` | `app.py:costume_wizard_test_image` |
| GET | `/api/costume-wizard/{session_id}/test-images/{render_id}` | `app.py:costume_wizard_test_image_history` |
| GET | `/api/costumes` | `app.py:costumes` |
| POST | `/api/costumes` | `app.py:costume_create` |
| DELETE | `/api/costumes/{costume_slug}` | `app.py:costume_delete` |
| PUT | `/api/costumes/{costume_slug}` | `app.py:costume_update` |
| GET | `/api/entity-library/assets` | `app.py:entity_library_assets` |
| POST | `/api/entity-library/assets` | `app.py:entity_library_import` |
| POST | `/api/entity-library/assets/generated` | `app.py:entity_library_import_generated` |
| DELETE | `/api/entity-library/assets/{asset_id}` | `app.py:entity_library_asset_archive` |
| GET | `/api/entity-library/assets/{asset_id}` | `app.py:entity_library_asset` |
| PATCH | `/api/entity-library/assets/{asset_id}` | `app.py:entity_library_asset_update` |
| PUT | `/api/entity-library/assets/{asset_id}/facets` | `app.py:entity_library_facets_save` |
| POST | `/api/entity-library/assets/{asset_id}/generate-identity` | `app.py:entity_library_generate_identity` |
| POST | `/api/entity-library/assets/{asset_id}/generate-prompt` | `app.py:entity_library_generate_prompt` |
| PUT | `/api/entity-library/assets/{asset_id}/image` | `app.py:entity_library_asset_replace` |
| POST | `/api/entity-library/descriptors` | `app.py:entity_library_descriptor_save` |
| GET | `/api/entity-library/entities` | `app.py:entity_library_entities` |
| POST | `/api/entity-library/entities` | `app.py:entity_library_entity_create` |
| DELETE | `/api/entity-library/entities/{entity_id}` | `app.py:entity_library_entity_delete` |
| PUT | `/api/entity-library/entities/{entity_id}` | `app.py:entity_library_entity_update` |
| POST | `/api/entity-library/entities/{entity_id}/variants` | `app.py:entity_library_variant_create` |
| GET | `/api/entity-library/facets` | `app.py:entity_library_facets` |
| POST | `/api/entity-library/facets` | `app.py:entity_library_facet_create` |
| DELETE | `/api/entity-library/facets/{facet_id}` | `app.py:entity_library_facet_delete` |
| PUT | `/api/entity-library/facets/{facet_id}` | `app.py:entity_library_facet_update` |
| GET | `/api/entity-library/logical-references` | `app.py:entity_library_logical_references` |
| POST | `/api/entity-library/logical-references` | `app.py:entity_library_logical_reference_create` |
| PUT | `/api/entity-library/logical-references/{reference_key}` | `app.py:entity_library_logical_reference_update` |
| POST | `/api/entity-library/merges/{kind}` | `app.py:entity_library_merge` |
| POST | `/api/entity-library/merges/{kind}/preview` | `app.py:entity_library_merge_preview` |
| GET | `/api/entity-library/picker` | `app.py:entity_library_picker` |
| GET | `/api/entity-library/prompt-generation/{job_id}` | `app.py:entity_library_prompt_generation_status` |
| DELETE | `/api/entity-library/relations` | `app.py:entity_library_relation_delete` |
| GET | `/api/entity-library/relations` | `app.py:entity_library_relations` |
| POST | `/api/entity-library/relations` | `app.py:entity_library_relation_create` |
| GET | `/api/entity-library/sets` | `app.py:entity_library_sets` |
| POST | `/api/entity-library/sets` | `app.py:entity_library_set_create` |
| DELETE | `/api/entity-library/sets/{set_id}` | `app.py:entity_library_set_delete` |
| PUT | `/api/entity-library/sets/{set_id}` | `app.py:entity_library_set_update` |
| DELETE | `/api/entity-library/sets/{set_id}/assets/{asset_id}` | `app.py:entity_library_set_asset_remove` |
| POST | `/api/entity-library/sets/{set_id}/assets/{asset_id}` | `app.py:entity_library_set_asset_add` |
| GET | `/api/entity-library/usages` | `app.py:entity_library_usages` |
| POST | `/api/entity-library/usages/check` | `app.py:entity_library_usages_check` |
| POST | `/api/entity-library/usages/rebuild` | `app.py:entity_library_usages_rebuild` |
| GET | `/api/entity-library/variants` | `app.py:entity_library_variants` |
| DELETE | `/api/entity-library/variants/{variant_id}` | `app.py:entity_library_variant_delete` |
| PUT | `/api/entity-library/variants/{variant_id}` | `app.py:entity_library_variant_update` |
| GET | `/api/expressions` | `app.py:expressions` |
| POST | `/api/expressions` | `app.py:expression_create` |
| PUT | `/api/expressions/{asset_id}` | `app.py:expression_update` |
| GET | `/api/file` | `app.py:local_file` |
| GET | `/api/identity-keys` | `app.py:identity_keys` |
| POST | `/api/identity-keys` | `app.py:identity_key_save` |
| POST | `/api/identity-keys/preview` | `app.py:identity_key_preview` |
| DELETE | `/api/identity-keys/{identity_key_id}` | `app.py:identity_key_delete` |
| GET | `/api/identity-keys/{identity_key_id}` | `app.py:identity_key_detail` |
| PUT | `/api/identity-keys/{identity_key_id}/lock` | `app.py:identity_key_lock` |
| GET | `/api/image-catalog` | `app.py:image_catalog` |
| PATCH | `/api/image-catalog/bulk` | `app.py:image_catalog_bulk_update` |
| POST | `/api/image-catalog/imports` | `app.py:image_catalog_import` |
| GET | `/api/image-catalog/organization` | `app.py:image_catalog_organization` |
| POST | `/api/image-catalog/organization/{kind}` | `app.py:image_catalog_organization_create` |
| DELETE | `/api/image-catalog/organization/{kind}/{entry_id}` | `app.py:image_catalog_organization_delete` |
| PUT | `/api/image-catalog/organization/{kind}/{entry_id}` | `app.py:image_catalog_organization_update` |
| GET | `/api/image-catalog/reference-sets` | `app.py:image_catalog_reference_sets` |
| POST | `/api/image-catalog/reference-sets` | `app.py:image_catalog_reference_set_create` |
| DELETE | `/api/image-catalog/reference-sets/{reference_set_id}` | `app.py:image_catalog_reference_set_delete` |
| PUT | `/api/image-catalog/reference-sets/{reference_set_id}` | `app.py:image_catalog_reference_set_update` |
| DELETE | `/api/image-catalog/{catalog_id}` | `app.py:image_catalog_delete` |
| GET | `/api/image-catalog/{catalog_id}` | `app.py:image_catalog_detail` |
| PATCH | `/api/image-catalog/{catalog_id}` | `app.py:image_catalog_update` |
| POST | `/api/image-catalog/{catalog_id}/ai-description` | `app.py:image_catalog_queue_description` |
| POST | `/api/image-catalog/{catalog_id}/ai-description/approve` | `app.py:image_catalog_approve_description` |
| POST | `/api/image-catalog/{catalog_id}/ai-description/harvest` | `app.py:image_catalog_harvest_description` |
| POST | `/api/image-catalog/{catalog_id}/ai-description/reject` | `app.py:image_catalog_reject_description` |
| PUT | `/api/image-catalog/{catalog_id}/content` | `app.py:image_catalog_replace_content` |
| GET | `/api/image-generation/assets` | `ad_hoc_image_generation_router.py:assets` |
| POST | `/api/image-generation/assets` | `ad_hoc_image_generation_router.py:create_asset` |
| GET | `/api/image-generation/assets/{asset_id}` | `ad_hoc_image_generation_router.py:asset_detail` |
| GET | `/api/image-generation/assets/{asset_id}/progress` | `ad_hoc_image_generation_router.py:asset_progress` |
| GET | `/api/image-generation/assets/{asset_id}/rewrite` | `ad_hoc_image_generation_router.py:rewrite_status` |
| POST | `/api/image-generation/assets/{asset_id}/{operation}` | `ad_hoc_image_generation_router.py:asset_action` |
| POST | `/api/image-generation/comparisons` | `ad_hoc_image_generation_router.py:compare_selected` |
| POST | `/api/image-generation/corrections` | `ad_hoc_image_generation_router.py:correct_selected` |
| POST | `/api/image-generation/jobs` | `ad_hoc_image_generation_router.py:submit` |
| DELETE | `/api/image-generation/jobs/{request_id}` | `ad_hoc_image_generation_router.py:clear` |
| GET | `/api/image-generation/jobs/{request_id}` | `ad_hoc_image_generation_router.py:status` |
| DELETE | `/api/image-generation/jobs/{request_id}/images/{index}` | `ad_hoc_image_generation_router.py:clear_image` |
| GET | `/api/image-generation/jobs/{request_id}/images/{index}` | `ad_hoc_image_generation_router.py:image` |
| POST | `/api/image-generation/jobs/{request_id}/images/{index}/apply` | `ad_hoc_image_generation_router.py:apply_image` |
| POST | `/api/image-generation/jobs/{request_id}/images/{index}/import` | `ad_hoc_image_generation_router.py:import_image` |
| GET | `/api/image-generation/jobs/{request_id}/references/{index}` | `ad_hoc_image_generation_router.py:captured_reference` |
| GET | `/api/image-generation/options` | `ad_hoc_image_generation_router.py:options` |
| POST | `/api/image-generation/reconstructions` | `ad_hoc_image_generation_router.py:reconstruct` |
| GET | `/api/image-generation/reconstructions/options` | `ad_hoc_image_generation_router.py:reconstruction_options` |
| GET | `/api/image-generation/reconstructions/{job_id}` | `ad_hoc_image_generation_router.py:reconstruction_status` |
| GET | `/api/image-generation/reconstructions/{job_id}/reports/{report_id}` | `ad_hoc_image_generation_router.py:comparison_status` |
| GET | `/api/image-generation/reconstructions/{job_id}/sources/{index}` | `ad_hoc_image_generation_router.py:reconstruction_source` |
| GET | `/api/image-generation/sizing` | `ad_hoc_image_generation_router.py:sizing` |
| GET | `/api/local/assets` | `app.py:list_locked_local_assets` |
| GET | `/api/local/assets/{asset_key}/image` | `app.py:locked_local_asset_image` |
| GET | `/api/local/character-overview` | `app.py:local_character_overview` |
| GET | `/api/local/character-overview/image/{pipeline}` | `app.py:local_character_overview_full_image` |
| POST | `/api/local/character-overview/rename` | `app.py:local_character_overview_rename` |
| GET | `/api/local/character-overview/thumbnail/{pipeline}` | `app.py:local_character_overview_image` |
| GET | `/api/minor-characters` | `minor_character_router.py:characters` |
| POST | `/api/minor-characters` | `minor_character_router.py:create` |
| GET | `/api/minor-characters/owner/{asset_id}` | `minor_character_router.py:owner` |
| DELETE | `/api/minor-characters/{sid}` | `minor_character_router.py:delete` |
| GET | `/api/minor-characters/{sid}` | `minor_character_router.py:character` |
| PATCH | `/api/minor-characters/{sid}` | `minor_character_router.py:update` |
| POST | `/api/minor-characters/{sid}/assets/{view}/authoring/{action}` | `minor_character_router.py:author` |
| POST | `/api/minor-characters/{sid}/assets/{view}/bulk/{kind}` | `minor_character_router.py:bulk` |
| POST | `/api/minor-characters/{sid}/assets/{view}/bulk/{kind}/preview` | `minor_character_router.py:preview` |
| GET | `/api/minor-characters/{sid}/assets/{view}/candidates/{cid}/image` | `minor_character_router.py:image` |
| GET | `/api/minor-characters/{sid}/assets/{view}/candidates/{cid}/inputs/{index}` | `minor_character_router.py:input_image` |
| GET | `/api/minor-characters/{sid}/assets/{view}/candidates/{cid}/thumbnail` | `minor_character_router.py:thumbnail` |
| POST | `/api/minor-characters/{sid}/assets/{view}/candidates/{cid}/{action}` | `minor_character_router.py:action` |
| POST | `/api/minor-characters/{sid}/assets/{view}/generate` | `minor_character_router.py:generate` |
| GET | `/api/minor-characters/{sid}/assets/{view}/locked-image/{cid}` | `minor_character_router.py:locked_image` |
| GET | `/api/minor-characters/{sid}/assets/{view}/locked-thumbnail/{cid}` | `minor_character_router.py:locked_thumbnail` |
| GET | `/api/minor-characters/{sid}/assets/{view}/progress` | `minor_character_router.py:progress` |
| POST | `/api/minor-characters/{sid}/delete-preview` | `minor_character_router.py:delete_preview` |
| GET | `/api/minor-characters/{sid}/intake` | `minor_character_router.py:intake_progress` |
| POST | `/api/minor-characters/{sid}/intake` | `minor_character_router.py:intake` |
| GET | `/api/minor-characters/{sid}/source` | `minor_character_router.py:source` |
| GET | `/api/narrative/candidate-sources` | `narrative_router.py:candidate_sources` |
| GET | `/api/narrative/candidates` | `narrative_router.py:candidate_list` |
| POST | `/api/narrative/candidates/{source_key}/{candidate_id}/import` | `narrative_router.py:candidate_import` |
| POST | `/api/narrative/candidates/{source_key}/{candidate_id}/passed` | `narrative_router.py:candidate_passed` |
| POST | `/api/narrative/candidates/{source_key}/{candidate_id}/review` | `narrative_router.py:candidate_review` |
| GET | `/api/narrative/legacy-location` | `narrative_router.py:legacy_location` |
| GET | `/api/narrative/library` | `narrative_router.py:library` |
| GET | `/api/narrative/library/{asset_id}/image` | `narrative_router.py:reference_image` |
| GET | `/api/narrative/options` | `narrative_router.py:options` |
| GET | `/api/narrative/scene-text-style` | `narrative_router.py:text_style` |
| GET | `/api/narrative/scene-text-style/backdrop` | `narrative_router.py:text_style_backdrop` |
| POST | `/api/narrative/scene-text-style/preview` | `narrative_router.py:text_style_preview` |
| GET | `/api/narrative/sources` | `narrative_router.py:source_options` |
| POST | `/api/narrative/sources/preview` | `narrative_router.py:source_preview` |
| GET | `/api/narrative/stories` | `narrative_router.py:stories` |
| POST | `/api/narrative/stories` | `narrative_router.py:create_story` |
| DELETE | `/api/narrative/stories/{story}` | `narrative_router.py:delete_story` |
| GET | `/api/narrative/stories/{story}` | `narrative_router.py:story_detail` |
| PATCH | `/api/narrative/stories/{story}` | `narrative_router.py:update_story` |
| GET | `/api/narrative/stories/{story}/animation-sources` | `narrative_router.py:animation_sources` |
| GET | `/api/narrative/stories/{story}/animations` | `narrative_router.py:animations` |
| POST | `/api/narrative/stories/{story}/animations` | `narrative_router.py:create_animation` |
| GET | `/api/narrative/stories/{story}/animations/{animation_id}` | `narrative_router.py:get_animation` |
| PUT | `/api/narrative/stories/{story}/animations/{animation_id}` | `narrative_router.py:save_animation` |
| GET | `/api/narrative/stories/{story}/animations/{animation_id}/html` | `narrative_router.py:animation_html` |
| POST | `/api/narrative/stories/{story}/animations/{animation_id}/shots/{shot_id}/refresh` | `narrative_router.py:refresh_animation_source` |
| DELETE | `/api/narrative/stories/{story}/animations/{animation_id}/soundtrack` | `narrative_router.py:detach_soundtrack` |
| GET | `/api/narrative/stories/{story}/animations/{animation_id}/soundtrack` | `narrative_router.py:soundtrack_file` |
| POST | `/api/narrative/stories/{story}/animations/{animation_id}/soundtrack` | `narrative_router.py:upload_soundtrack` |
| POST | `/api/narrative/stories/{story}/animations/{animation_id}/sources` | `narrative_router.py:bind_animation_source` |
| POST | `/api/narrative/stories/{story}/scenes` | `narrative_router.py:create_scene` |
| DELETE | `/api/narrative/stories/{story}/scenes/{scene}` | `narrative_router.py:delete_scene` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}` | `narrative_router.py:scene_detail` |
| PATCH | `/api/narrative/stories/{story}/scenes/{scene}` | `narrative_router.py:update_scene` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/elements` | `narrative_router.py:create_element` |
| DELETE | `/api/narrative/stories/{story}/scenes/{scene}/elements/{element}` | `narrative_router.py:delete_element` |
| PATCH | `/api/narrative/stories/{story}/scenes/{scene}/elements/{element}` | `narrative_router.py:update_element` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/legacy-image` | `narrative_router.py:legacy_image` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/references` | `narrative_router.py:import_reference` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets` | `narrative_router.py:list_targets` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets` | `narrative_router.py:create_target` |
| DELETE | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}` | `narrative_router.py:delete_target` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}` | `narrative_router.py:target_detail` |
| PATCH | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}` | `narrative_router.py:update_target` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/backdrop-source` | `narrative_router.py:backdrop_source_action` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}` | `narrative_router.py:candidate_action` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}/composite` | `narrative_router.py:candidate_composite` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}/finished-image` | `narrative_router.py:finished_image` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}/image` | `narrative_router.py:candidate_image` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}/inputs/{index}` | `narrative_router.py:candidate_input` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/candidates/{candidate}/inventory` | `narrative_router.py:publish_candidate` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/composite` | `narrative_router.py:composite` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/crop-preview` | `narrative_router.py:crop_preview` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/delete-draft-images` | `narrative_router.py:delete_draft_images` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/delete-draft-images/preview` | `narrative_router.py:preview_draft_delete` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/delete-non-selected` | `narrative_router.py:delete_non_selected` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/delete-non-selected/preview` | `narrative_router.py:preview_delete_non_selected` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/interview-review` | `narrative_router.py:apply_interview_review` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/jobs` | `narrative_router.py:start_job` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/layers/{layer}/image` | `narrative_router.py:layer_image` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/luna-review` | `narrative_router.py:target_luna_review` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/progress` | `narrative_router.py:target_progress` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/scene-text` | `narrative_router.py:text_state` |
| POST | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/scene-text/{operation}` | `narrative_router.py:text_action` |
| GET | `/api/narrative/stories/{story}/scenes/{scene}/targets/{target}/source-image` | `narrative_router.py:pinned_source_image` |
| POST | `/api/narrative/storyboards/import` | `narrative_router.py:storyboard_import` |
| POST | `/api/narrative/storyboards/preview` | `narrative_router.py:storyboard_preview` |
| GET | `/api/phase-comparison` | `app.py:phase_comparison` |
| POST | `/api/pipeline-controls/batch-render-reset` | `pipeline_controls_router.py:batch_render_reset` |
| GET | `/api/pipeline-controls/batch-render-reset/preview` | `pipeline_controls_router.py:batch_render_reset_preview` |
| GET | `/api/render-console/publications` | `app.py:render_console_publications` |
| POST | `/api/render-console/publications/{ask_id}/recover` | `app.py:render_console_recover_publication` |
| GET | `/api/render-console/refinement-metrics` | `app.py:render_console_refinement_metrics` |
| GET | `/api/render-console/tasks` | `app.py:render_console_tasks` |
| GET | `/api/render-console/tasks/{ask_id}` | `app.py:render_console_task_detail` |
| POST | `/api/render-console/tasks/{ask_id}/answer-image` | `app.py:render_console_answer_image` |
| POST | `/api/render-console/tasks/{ask_id}/fail` | `app.py:render_console_fail_task` |
| DELETE | `/api/render-console/tasks/{ask_id}/local-test-render` | `app.py:render_console_clear_local_test_render` |
| POST | `/api/render-console/tasks/{ask_id}/local-test-render` | `app.py:render_console_local_test_render` |
| GET | `/api/render-console/tasks/{ask_id}/local-test-render/api-params` | `app.py:render_console_local_test_render_api_params` |
| POST | `/api/render-console/tasks/{ask_id}/recompile` | `app.py:render_console_recompile_prompt` |
| GET | `/api/render-review/tasks` | `app.py:render_review_tasks` |
| GET | `/api/render-review/{asset_id}` | `app.py:render_review_detail` |
| POST | `/api/render-review/{asset_id}/comment` | `app.py:render_review_save_comment` |
| POST | `/api/render-review/{asset_id}/discard-candidate` | `app.py:render_review_discard_candidate` |
| POST | `/api/render-review/{asset_id}/fail-to-regenerate` | `app.py:render_review_fail_to_regenerate` |
| POST | `/api/render-review/{asset_id}/fail-to-render` | `app.py:render_review_fail_to_render` |
| POST | `/api/render-review/{asset_id}/promote-to-locked` | `app.py:render_review_promote_to_locked` |
| GET | `/api/scene-appearances` | `app.py:scene_appearances` |
| POST | `/api/scene-appearances` | `app.py:scene_appearance_create` |
| PUT | `/api/scene-appearances/{appearance_id}` | `app.py:scene_appearance_update` |
| GET | `/api/scene-image-picker` | `app.py:scene_image_picker` |
| GET | `/api/stories` | `app.py:stories` |
| GET | `/api/stories/{story_slug}/scenes` | `app.py:story_scenes` |
| GET | `/api/turnarounds` | `app.py:turnaround_rows` |
| DELETE | `/api/turnarounds/partials/{partial_turnaround_id}` | `app.py:turnaround_delete_partial` |
| PUT | `/api/turnarounds/partials/{partial_turnaround_id}` | `app.py:turnaround_update_partial` |
| GET | `/api/turnarounds/{turnaround_id}` | `app.py:turnaround_detail` |
| POST | `/api/turnarounds/{turnaround_id}/generate` | `app.py:turnaround_generate` |
| POST | `/api/turnarounds/{turnaround_id}/partials` | `app.py:turnaround_save_partial` |
| POST | `/api/turnarounds/{turnaround_id}/promote` | `app.py:turnaround_promote` |
| GET | `/api/zines` | `app.py:zine_list` |
| POST | `/api/zines` | `app.py:zine_create` |
| GET | `/api/zines/story-scenes/{story_slug}` | `app.py:zine_story_scenes` |
| DELETE | `/api/zines/{slug}` | `app.py:zine_delete` |
| GET | `/api/zines/{slug}` | `app.py:zine_detail` |
| PUT | `/api/zines/{slug}` | `app.py:zine_update` |
| POST | `/api/zines/{slug}/regenerate` | `app.py:zine_regenerate` |
