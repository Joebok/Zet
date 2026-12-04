# Copy Narrative scenes

Let the operator create a scene by copying an existing scene into the story they are viewing. Reuse the scene's editable setup so the operator can revise it and create a new final assembly when ready.

## In scope

- Add a copy action in the New Scene box on a story page.
- Allow a source scene from any story in the current universe, with the current story selected by default.
- Default the new title to `Copy of <old name>`.
- Copy all other fields, elements, and scene setup, except rendered images and final assembly.
- Require the operator to create the final assembly through the usual workflow.
- Keep the image references assigned to elements. Joe confirmed this on 2026-12-03.
- Keep the source scene unchanged and preserve universe isolation.

## Current behavior

- [NarrativeSceneService.create_scene](../../zet/services/narrative_scene_service.py) creates a fresh scene and appends its ID to its parent story. Scenes contain elements and an ordered list of target IDs.
- [Narrative models](../../zet/models/narrative.py) separate backdrops, subscenes, and assembly targets. A target contains authored fields, prompts, interview text, references, jobs, candidates, and selection state.
- The story branch of [narrative.js](../../zet/web/static/narrative.js) renders the New scene box with a title field and Create scene button. Its submit handler saves the story, creates the scene, and opens it.
- [NarrativeRepository](../../zet/repositories/narrative_repository.py) constrains IDs and provides the universe workflow lock, atomic record writes, and entity usage registration.
- [NarrativeReferenceService](../../zet/services/narrative_reference_service.py) owns saved backdrop reference bytes and crop settings. Saved inputs are independent snapshots; selecting a new working-image source in another story requires a locked, published image.
- [NarrativeAssemblyService](../../zet/services/narrative_assembly_service.py) already creates assembly layers through the usual workflow. A scene copy can omit assembly targets entirely.

## Proposed behavior for review

### Operator flow

Keep the existing blank-scene form. Add a Copy scene action within the same New scene box that reveals a source story selector, source scene selector, editable title, and Copy scene submit button.

```text
New scene
  Scene title [                         ] [Create scene]
  [Copy scene]

  Source story [Current story          v]
  Source scene [Choose a scene         v]
  Scene title  [Copy of <source title>  ] [Copy scene]
```

This is an illustrative layout. Reuse the current dashboard controls and accessible field labels; implementation may use an equivalent disclosure within the box.

- The destination is always the story page currently open. The source story defaults to that story; other choices come only from the selected universe.
- Select a source scene explicitly. Changing the source story resets the scene choice. An empty story shows a local empty state and allows choosing another story.
- Choosing a scene fills `Copy of <source title>`. Allow editing before submission. A later source change updates an untouched suggested title while preserving an operator-edited title.
- Save pending destination-story edits before copying, following the existing scene-creation flow. Copy the source's persisted state.
- Append the new scene to the destination story and open its scene page. Do not submit AI jobs or create an assembly automatically.
- Disable repeat submission while the request is pending. Show actionable errors beside the copy controls, retain choices on failure, and do not automatically retry a mutation whose outcome is unknown.

### Copy boundary

| Data | Result in the copy |
| --- | --- |
| Scene intent, setting, camera, perspective, lighting, style, canvas, universe-style choices, and model choices | Preserve saved values. A cross-story copy uses the destination story for story-level inheritance. |
| Elements | Preserve names, kinds, appearance, roles, direct asset IDs, logical reference keys, and order. Give copied elements fresh IDs and remap target membership. |
| Backdrop and subscene targets | Preserve order, names, prose, framing, transparency, aspect ratio, saved dimensions, visual overrides, model choices, and adaptation settings. Give targets fresh IDs. |
| Saved prompt and interview text | Preserve authored text. Remove executable job links and pending review/apply state tied to the source. Rebuild prompt input metadata for the copied record rather than retaining source job ownership. |
| Pinned backdrop reference input | Preserve the already captured input bytes and saved crop/mode settings as independent destination-owned snapshots. Do not refresh from a source candidate. These bytes are inputs, not copied candidate-board outputs. |
| Imported subscene source context | Preserve descriptive captured input context where needed for authoring; retain historical source identity as provenance rather than a live dependency or executable link. |
| Candidate boards and output files | Start with eight empty slots, no candidates, no selected or locked image, no output/lettering files, no render requests, no jobs, no active job, and no Luna results. |
| Final assembly | Omit the entire assembly target, including layers, placement, masks, composite snapshots, assembly prompts, and assembly lettering. The operator creates it later through the existing action. |
| Legacy image and migration/import identity | Do not attach a legacy rendered scene image or register the copy as the original migration/import destination. Retain useful source description as provenance without duplicating import reservations. |
| Identifiers and bookkeeping | Generate a new scene ID and fresh owned record/snapshot IDs. Preserve the source unchanged. Register copied element/reference usages through ordinary repository writes. |

Inherited values continue to inherit. For example, a scene using universe style follows the same universe style; the operation does not freeze a new custom style. Destination story lettering defaults apply when an assembly is later created.

## Proposed technical design

**Copy ownership.** Add `NarrativeSceneService.copy_scene(destination_story, data)` through the existing `ZetApp.narrative_scene_service` facade. Let the service read stored records, construct independent copies, and publish the scene. Keep discovery, copy rules, identity mapping, and rollback out of the web layer.

**HTTP interface.** Add `POST /api/narrative/stories/{destination_story}/scenes/copy` accepting `source_story_id`, `source_scene_id`, and optional `title`. Return the new scene record with its ID. Missing title uses `Copy of <source title>`; an explicitly empty title follows normal title validation. Declare the static route before conflicting dynamic routes. Reuse existing universe binding and error translation.

**Source choices.** Reuse story/scene listing data from `/api/narrative/stories` for the first version. Load it on opening the copy controls, not through recurring polling. The server independently checks source scene membership and destination story existence inside its universe-bound repository.

**Storage publication.** Under the existing workflow lock, read and validate all required source records and captured reference files before publishing destination membership. Build the new scene, element mappings, non-assembly targets, and any independent input snapshots. Publish the destination story membership last. On a confirmed failure, remove only newly created artifacts and their usage records; source data and existing destination scenes must remain unchanged. Follow the repository's existing atomic-write patterns without introducing a new general transaction framework.

**Reference ownership.** Extend the existing reference owner with a focused operation for cloning a captured backdrop input if needed. Validate containment and copy saved bytes without resolving a newer source selection. Retain original source identity as evidence and rewrite snapshot destination identity. Already pinned inputs remain usable under the existing captured-input contract; new source selections continue to use existing lock/publication checks.

**Prompt and interview metadata.** Use current prompt-input metadata helpers after ID remapping. Preserve saved prompt text and readable conversation, but do not offer Apply, Retry, replay, or historical prompt adoption against source jobs. Inspect actual conversation metadata during implementation and remap element references where applicable. This is copy-specific bookkeeping, not a change to generation or review policy.

## Impact analysis and documentation

- Primary implementation: [narrative_scene_service.py](../../zet/services/narrative_scene_service.py), [narrative_reference_service.py](../../zet/services/narrative_reference_service.py) if needed for pinned inputs, [narrative_router.py](../../zet/web/narrative_router.py), and [narrative.js](../../zet/web/static/narrative.js).
- Reuse [narrative.py](../../zet/models/narrative.py), [narrative_repository.py](../../zet/repositories/narrative_repository.py), and [narrative_prompt_service.py](../../zet/services/narrative_prompt_service.py). No new persistent schema or dependency is expected.
- Update [Narrative component documentation](../../Docs/COMPONENTS/NARRATIVE.md) for the action and exact copy boundary. Update [DATA_MODEL](../../Docs/DATA_MODEL.md) only if additive copy provenance or snapshot conventions need documenting. Existing architecture ownership remains unchanged; update [CODE_MAP](../../Docs/CODE_MAP.md) only if a significant entry point needs navigation.
- Preserve [Narrative invariants](../../Docs/INVARIANTS.md#11-narrative-owns-its-records-and-frozen-job-inputs), universe isolation, captured input semantics, and entity catalog authority. No Scene Builder, live model, animation, or zine changes are part of this work.

## Implementation packets

These are Luna sized units for one implementer. They do not authorize delegation or implementation before plan acceptance and an explicit request to proceed.

### WP1 - Copy scene records and independent reference inputs

- Dependencies: none.
- Files/interfaces: `NarrativeSceneService.copy_scene` in `zet/services/narrative_scene_service.py`; a focused captured-input copy helper in `zet/services/narrative_reference_service.py` if needed. Reuse repository writes, model defaults, and prompt basis helpers.
- Work: implement the copy matrix, regenerate owned IDs, remap element membership, retain prompts/conversation, clear execution state, copy only required input bytes, omit assemblies, and publish story membership last.
- Acceptance: same-story and cross-story copies have equivalent editable setup and empty boards; editing either scene does not change the other. Already captured inputs remain usable after changing/removing the original source. A source with running jobs yields an idle copy.
- Validation: disposable checks in a temporary library for the copy matrix, ID/reference ownership, unavailable element bindings, an injected write failure, and unchanged source records/image hashes. Verify missing required pinned input files fail without a listed partial scene. Use a verified Python 3 interpreter; no normal-library or live AI calls.
- Status: complete.

### WP2 - Expose the copy action through the Narrative API

- Dependencies: WP1.
- Files/interfaces: `zet/web/narrative_router.py`, the proposed destination-scoped POST route, and existing universe-bound service lookup.
- Work: validate request shape and dispatch to the service; return the new scene ID through the existing response/error conventions. Check source parent membership on the server rather than trusting picker values.
- Acceptance: copy works for any persisted scene in the selected universe; unknown, malformed, foreign-universe, or mismatched story/scene IDs cannot create a scene. Optional title and default title behave consistently.
- Validation: disposable isolated HTTP checks for same-story/cross-story copy, title behavior, universe isolation, and failure responses. Inspect source/destination records after each mutation.
- Status: complete.

### WP3 - Add source selection and copy submission to New scene

- Dependencies: WP2.
- Files/interfaces: story rendering and form/action handling in `zet/web/static/narrative.js`; existing styles and navigation. Touch `zet/web/templates/narrative.html` or shared CSS only if the existing controls require it.
- Work: add the in-box disclosure, source selectors, title suggestion/editing, empty/error states, pending-state guard, and successful navigation. Reuse existing save/navigation lifecycle and escape all source labels.
- Acceptance: current story is the default source; another story can be selected; title overrides survive; blank creation still works. Successful copy opens the new scene with no assembly and empty boards. UI remains usable at desktop and tablet widths with keyboard labels.
- Validation: `node --check zet/web/static/narrative.js`; one disposable browser journey using the isolated E2E fixture for same-story and cross-story selection, empty story, title editing, failure feedback, and resulting persisted state. Inspect the resulting form at desktop and tablet widths.
- Status: complete.

### WP4 - Verify the complete workflow and update owning documentation

- Dependencies: WP1-WP3.
- Files/interfaces: owning documentation above, this plan, existing approved E2E scenarios, and disposable checks only.
- Work: verify the whole copy boundary, create a final assembly on a copied scene through the usual action after preparing its sources, document behavior and observed results, and review the final diff.
- Acceptance: the source remains unchanged, the copied setup can produce new images through the existing prepared-response path, and a fresh final assembly can be created normally. No permanent tests or scenarios are added without Joe's separate approval.
- Validation: run existing S1/S3 and Narrative finishing with `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render, retry|Narrative finishes a cropped Final assembly"`. Use disposable checks for copy-specific assertions those scenarios do not cover. Run `git diff --check` and inspect tracked and untracked changes. Do not run the separately invoked live check.
- Status: complete.

## Validation coverage and observed results

- Existing S1 checks saved/reloaded scene and element authoring. S3 checks prompt/interview application, prepared renders, retry, selections/locks, assembly, and story image display. Narrative finishing checks cropped assembly and confirmed lettering.
- Those maintained scenarios do not directly exercise scene copying, independent IDs, copied input bytes, failure publication, or cross-story source selection. Disposable service/API/browser checks cover those gaps within the existing testing policy.
- Observed so far: repository/model/service/router/browser and approved test assertions were inspected. No application code changed and no application tests ran during planning.

## Open questions

None. Joe accepted the plan and authorized implementation. All packets are complete.

## Progress and decisions

- 2026-12-03: Joe requested copying any scene from any story within the universe, defaulting source selection to the current story, preserving all setup except renders and final assembly.
- 2026-12-03: Joe confirmed that element image references should remain assigned.
- 2026-12-03: inspected current Narrative ownership, separate assembly storage, reference snapshots, prompt input basis, creation UI, and maintained regressions. Planning only; all implementation packets remain pending.

## Final results

Implemented locally on 2026-12-03. The copy service, POST route and New scene disclosure preserve authored setup and references with new ownership, independent pinned backdrop bytes, empty boards and no assembly. Updated Narrative and data-model documentation. The implementation reuses the existing reference snapshot owner directly; no new helper, schema migration, dependencies or maintained tests were needed.

Validation observed:
- Existing S1, S3 and Narrative finishing: 3 passed (37.8 seconds).
- Disposable API/browser journey: passed (final 7.4 seconds). Covered source-story default, empty-story feedback, cross-story picker, title override/default, independent IDs and membership, prompt/interview retention, pinned byte equality, empty execution state, source preservation, same-story copying, mismatched source membership rejection and normal assembly creation.
- Disposable service checks: injected write failure removes unpublished artifacts and leaves story/source unchanged; missing pinned files fail before publication. Passed. The first harness run passed assertions but failed Windows cleanup because its working directory was inside the temporary fixture; rerun passed after restoring the project directory.
- Initial browser assertion expected prompt state `current`; authoritative state is `ready`. Corrected the disposable assertion, then passed twice.
- Python syntax, JavaScript syntax and diff whitespace checks passed. Reviewed desktop/tablet screenshots and final diff.

No live model/render services or normal creative-library data were used. Rendering a copied scene with a live model and physical tablet input remain unverified. Temporary browser coverage was removed after execution; diagnostic scripts/screenshots remain ignored under test-results/scene-copy.
