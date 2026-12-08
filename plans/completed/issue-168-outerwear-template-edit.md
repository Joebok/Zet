# Fix Outerwear template editing on Dressing boards
Status: complete
Related issue/specification: https://github.com/Joebok/Zet/issues/168

## Goal

Make **Edit Outerwear template** on a Costume-Dressing combination board open the selected Outerwear master. The issue reports that the control currently shows “The Outerwear template is unavailable.” Scope is limited to source discovery for the board's selected combination and its verification.

## Current behavior

`character_asset_container.js` includes the selected `outerwear` in its query and the click handler requests `/template-sources`, then looks for `Costume_<outerwear>.md`. The route in `character_asset_container_router.py` accepts the outerwear query but calls `CharacterAssetContainerService._scope` without forwarding it. `CharacterContainerTemplateService._sources` therefore receives a base-only scope and returns the base Costume master; the browser cannot find the selected Outerwear source and raises the reported message.

`CharacterContainerTemplateService._sources` already resolves the Outerwear master when its scope contains `outerwear`. `CharacterAssetContainerService._scope` validates the combination and `governing_template` already accepts the optional outerwear slug. No storage or template-editor change appears necessary.

The route is shared with template source discovery/review for other pipelines. Omitting the optional parameter preserves existing behavior for non-Outerwear boards. The approved Costume-Dressing path is exercised by E2E scenario S2; its recorded purpose does not cover opening an Outerwear source from the editor.

## Desired behavior

For a Costume-Dressing request with an outerwear slug, `/template-sources` returns the selected Outerwear master as its costume source, and the existing editor action opens that exact source path. Base-only Costume-Dressing and all other pipeline source discovery remain unchanged. Missing or invalid combinations continue to produce the existing controlled error response.

## Impact analysis

- `zet/web/character_asset_container_router.py`: forward the accepted `outerwear` query when constructing the source-discovery scope.
- `zet/services/character_asset_container_service.py`: existing `_scope` validation and outerwear-aware API are the authoritative scope boundary; no change expected unless inspection during implementation disproves this.
- `zet/services/character_container_template_service.py`: existing `_sources` resolves the source path from scope; no change expected.
- `zet/web/static/character_asset_container.js`: already sends the selected outerwear and selects its source by filename; no change expected.
- `tests/e2e/fast.spec.mjs`: S2 is the maintained neighboring workflow scenario. `Docs/Testing.md` owns its exact boundaries. No persistent test/scenario expansion is proposed without approval.
- Documentation: no product behavior or architecture ownership changes are expected, so no lasting docs update beyond this plan is anticipated.
- No serialized data, library content, queue state, or external dependency changes.

## Invariants and constraints

Preserve universe binding, `_scope` combination validation, existing source path containment checks, and base Costume behavior. Do not modify live/test library files. Do not add permanent tests or scenarios without explicit approval. Use only the isolated E2E baseline and focused disposable verification; no live AI or render calls.

## Implementation steps

### WP1 — Preserve Outerwear identity through source discovery
- Dependencies: none.
- Files/interfaces: `zet/web/character_asset_container_router.py`; route query parameter `outerwear` and `_scope(..., outerwear=...)`.
- Work: pass the already accepted Outerwear slug into `_scope` in the `/template-sources` handler. Keep the existing `_sources` and browser source-selection contracts unless implementation evidence shows a separate defect.
- Acceptance: a combination source-discovery response identifies the exact selected `Costume_<slug>.md` path; a base-only Costume-Dressing response still identifies its base Costume template; a request with no matching combination retains controlled error handling.
- Validation: focused disposable route/service check against isolated fixture templates, then `npm.cmd run test:e2e -- --grep "character-to-costume"` (S2). Run `git diff --check`. Do not create or broaden a maintained scenario.
- Status: complete.

## Validation

Observed checks:

- A disposable Playwright API check created an Outerwear template in the isolated E2E library and confirmed `/template-sources` returned `Character.md` plus the exact selected Outerwear path. The same check confirmed base-only Costume-Dressing still returned the base Costume path. The temporary scenario was removed.
- `npm.cmd run test:e2e -- --grep "character-to-costume"` passed S2 (1 test).
- `git diff --check` passed after implementation.
- Final review confirmed the route forwards the parsed query into the existing `_scope` validation and `_sources` uses the resulting scope; no UI or persistence change was needed.

## Risks and alternatives

The symptom could appear at the UI, but the existing UI already includes `outerwear` in the request and filters the returned source by the matching filename. The route dropping that identity explains the exact error and is the smallest durable fix. The focused check must use a correctly typed Outerwear template so it validates the normal combination path rather than an unrelated template eligibility failure.

## Progress and decisions

- Confirmed the issue report and traced the browser action through `/template-sources`, route scope construction and `_sources`.
- Joe approved implementation with “Go go go.”
- Updated the `/template-sources` route to preserve the selected Outerwear slug through scope construction.
- The focused disposable API check and maintained S2 passed; no permanent test or product documentation change was needed.

## Final results

Implemented in `zet/web/character_asset_container_router.py`: template source discovery now forwards the optional Outerwear slug into the validated scope. Both the selected Outerwear and base-only discovery paths passed focused verification; maintained S2 passed. No live AI/render checks, dependencies, permanent scenarios, or library data changes were involved.
