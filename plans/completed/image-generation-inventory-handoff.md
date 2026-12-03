# Image Generation inventory handoff

Status: complete. Implemented and validated on 2026-12-03.

Generated images should arrive in Image Inventory with the prompt that created the source image, including when a Draft was upsized to Final. Importing should also require less typing and use smaller action buttons.

## In scope

- Automatically stage the incoming image's original generation prompt for both Add to Inventory and Replace. Joe confirmed this also applies to replacement on 2026-12-03.
- For an upsized Final, use the saved prompt of the Draft it came from. A directly generated Draft or Final uses its own saved generation prompt.
- Default the new Inventory image name to the Image Generation asset name.
- Change Add to Inventory to a plus sign followed by the existing Image Inventory glyph.
- Change Replace Inventory Image to the Inventory glyph followed by `Replace`.

## Current behavior and evidence

- [`ImageGenerationWorkspace._start_upscale`](../../zet/services/image_generation_workspace_service.py) creates a separate img2img job with upscale instructions and saves the source assignment in `upscale_source`.
- [`AdHocImageGenerationService.library_result`](../../zet/services/ad_hoc_image_generation_service.py) returns the selected render job's prompt. Both publication paths consume it, so an upsized Final publishes upscale instructions into Inventory's prompt fields.
- [`openGeneratedInventory`](../../zet/web/static/zet.js) also displays the selected job's prompt and derives the initial image name from its first 80 characters. Its current prompt preview is read only.
- [`image_generation.js`](../../zet/web/static/image_generation.js) provides both card and review actions through the shared Candidate Board, with full text labels that opt out of icon decoration.
- [`image_inventory_picker.js:reviewReplacement`](../../zet/web/static/image_inventory_picker.js) already previews the current and incoming image. Replacement preserves the target's name, keys, and tags, and confirms its version on commit.
- Saved `job.json` records retain the original prompt and `upscale_source`. Reading source metadata does not require loading its image bytes.

## Proposed behavior for review

Example: asset `Forest portrait` generates Draft with prompt P, then upsizes it with instructions U. Add opens with name `Forest portrait` and prompt P. Replace stages P for the chosen Inventory target and keeps that target's existing name. Both actions save the prompt shown in their review.

- Stage the saved original positive and negative prompts together. Use captured job text, even if the workspace prompt has since changed.
- Keep the new image name editable. Make the staged prompt editable before confirming replacement, consistent with the option Joe selected. Use the same prompt staging controls for Add so the displayed and saved values agree.
- Default a new image's name from the current Image Generation asset name when opening Add. Existing duplicate-import and naming rules continue to apply.
- Keep the Final render's actual upscale prompt, seed, settings, and ordered inputs in its production evidence. Resolve Inventory prompt metadata separately so its display does not rewrite the generation record.
- Capture original prompt metadata when creating future upscale jobs, so their Inventory prompt does not depend on later availability of the Draft record. For existing upscales, resolve their saved source link within the current universe. Follow upscale links only, without tracing ordinary edits or reconstruction ancestry back past the prompt that generated the Draft being upsized.
- If an older upscale has neither captured original prompt metadata nor an available source record, stage empty prompt fields with a short explanation and allow manual entry. Do not silently label upscale instructions as the original prompt. Storage read failures remain errors under existing storage policy.
- Render Add as `+` followed by the existing Inventory SVG. Render Replace as that SVG followed by `Replace`. Apply both in cards and the review dialog, with compact spacing, full accessible names, and tooltips.
- Apply the behavior to future Add and Replace actions. Existing Inventory records remain unchanged until the user explicitly acts on one.

## Open questions

None. Joe accepted the full plan and requested implementation.

## Planning and implementation constraints

- Keep this canonical brief in `plans/active/` under the repository plan convention.
- Investigate with one agent, following Joe's instruction against delegation.
- Break the eventual implementation into Luna sized packets with named files, dependencies, acceptance checks, and validation.
- Preserve creative data, universe isolation, existing ownership checks, and generation production records. Retain replacement previews, target-version checks, operation receipts, and protected-image eligibility checks.
- Use existing approved checks or disposable checks. Permanent coverage expansion needs separate approval.
- Do not use the normal library, live AI services, or live render services for validation. Do not add dependencies or migrate saved creative data.

## Implementation packets

These are Luna sized work packets for sequential implementation by one agent.

### WP1 - Resolve Inventory prompts in the generation service

- Dependencies: accepted plan.
- Files/interfaces: `zet/services/ad_hoc_image_generation_service.py`, `zet/services/image_generation_workspace_service.py`, and the generation publication methods in `zet/app.py`. Change `zet/services/entity_library_service.py` only if needed to keep staged Inventory fields separate from captured render evidence.
- Work: add one domain-owned resolver for original prompt metadata; capture that metadata for new upscales; support saved source links for existing results; expose the same metadata to review and both publication actions. Keep ordinary `library_result` production semantics intact for other callers.
- Acceptance: an upsized Final supplies the source Draft's saved positive and negative prompts; direct generation supplies its own; current workspace edits cannot change the result; restart retains metadata; missing legacy sources follow the agreed fallback. Production evidence still describes the actual rendered Final.
- Validation: a disposable fixture with prepared Draft and Final records exercises resolution, publication through both actions, reload, missing source, and unchanged production evidence. Use a verified Python 3 interpreter if Python is needed. Run `npm.cmd run test:e2e -- --grep "Image Generation"` for existing generation and reconstruction regressions.
- Status: complete.

### WP2 - Stage import defaults and compact actions

- Dependencies: WP1 metadata contract.
- Files/interfaces: `zet/web/static/image_generation.js`, `zet/web/static/zet.js`, `zet/web/templates/index.html`, and `zet/web/static/image_inventory_picker.js`. Extend `zet/web/static/candidate_board_component.js` and its shared styles only as needed for explicit compact glyph/text presentation. Reuse the Inventory SVG from `zet/web/static/image_card_ui.js`.
- Work: pass the generation asset name and resolved prompts into Add; stage and submit editable prompts in Add and Replace; preserve replacement target identity; render the requested compact button contents on both Candidate Board surfaces. Keep full accessible action names independent of shortened visible text.
- Acceptance: Add defaults to the asset name, edits survive confirmation, Replace stages the incoming original prompt and retains the target name, and both actions show the requested glyph/text order. Other Candidate Board actions retain their presentation and behavior.
- Validation: disposable isolated browser checks with prepared responses inspect dialogs and committed fields for Draft and upsized Final. Inspect desktop and tablet screenshots, keyboard labels, and both card/review surfaces. Run `npm.cmd run test:e2e -- --grep "Image Generation"`; run the full approved baseline if shared Candidate Board rendering changes.
- Status: complete.

### WP3 - Finish validation and affected documentation

- Dependencies: WP1 and WP2.
- Files/interfaces: this plan; affected sections of `Docs/COMPONENTS/LIBRARY.md` and `Docs/COMPONENTS/DASHBOARD_UI.md`; `Docs/DATA_MODEL.md` if a durable metadata field is added; `Docs/UI_STYLE_GUIDE.md` if shared presentation vocabulary changes. Update `Docs/CODE_MAP.md` only if ownership or significant entry points change.
- Work: document original prompt versus render evidence, defaults, fallback behavior, and exact observed validation. Review documentation against the final implementation, then archive the completed plan under `plans/completed/`.
- Acceptance: the implementation and its documentation agree, validation gaps are explicit, and the final diff contains only authorized work.
- Validation: `git diff --check`; inspect the final diff and the approved existing scenario results. Record disposable results without adding permanent scenarios.
- Status: complete.

## Validation boundaries and known gaps

- Existing `tests/e2e/workflow-image-generation.spec.mjs` covers prepared Draft publication, persistence, and queued cancellation. `workflow-image-reconstruction.spec.mjs` covers reconstruction and correction ancestry. `Docs/Testing.md` owns the approved baseline.
- These existing scenarios do not establish original-prompt behavior for an upsized Final, import name defaults, or the compact labels. Cover those gaps with disposable checks under this plan.
- Planning changed no application code. Implementation validation results are recorded below.

## Progress

- Located current ownership in `Docs/CODE_MAP.md`: `ImageGenerationWorkspace`, `AdHocImageGenerationService`, and `zet/web/static/image_generation.js`.
- Confirmed both the UI preview and backend publication use the selected job prompt today, and that original source metadata can be read separately.
- Joe selected the incoming image's original generation prompt for replacement.
- Plan accepted; implementation authorized on 2026-12-03.
- WP1 and WP2 implemented. Focused scenarios: 2 passed. Disposable upscale publication, edited replacement, name defaults and compact SVG checks passed.
- Resolver checks passed: legacy source, frozen snapshot, missing source, cycle and explicit edits.
- Inspected Add dialog and compact card actions at 1280x720 and 1133x744. Lower dialog fields remain accessible by scrolling.
- Initial disposable checks needed fixture corrections for Final dimensions and pipe-based image reads; the corrected check passed.
- Python AST and JavaScript syntax checks passed. Full approved baseline: `npm.cmd run test:e2e` passed all 20 scenarios (2.2 minutes).

## Final results

- Implemented separate Inventory prompt resolution, new upscale snapshots, legacy lookup and missing-source fallback. Generation production records keep their render prompts and inputs.
- Add uses the asset name and editable original prompts; Replace stages editable original prompts and preserves the target identity. Card and review actions use the compact Inventory SVG presentation.
- Updated Library, Dashboard UI, data model, code map, and UI vocabulary documentation.
- `npm.cmd run test:e2e -- --grep "Image Generation"`: 2 passed.
- `npm.cmd run test:e2e`: all 20 approved scenarios passed.
- Disposable prepared-upscale/browser check: passed; verified import prompt/name defaults, compact SVG contents, edited replacement prompts and retained target name. Temporary scenario removed.
- Disposable resolver checks: passed for saved legacy source, retained snapshot without its source, missing source, cycle and manual overrides.
- Python AST and JavaScript syntax checks passed; `git diff --check` passed. Final diff reviewed for scope.
- Inspected desktop/tablet Add and card screenshots under ignored `test-results/`. Review actions use the same rendering path; no separate replacement/review screenshot was captured. Live AI services and normal creative data were not used.
