# Narrative full-screen editing

Status: complete. Implemented and validated locally.

Make backdrop crop editing and final assembly placement use the full dashboard viewport, with the image taking most of the space. Keep saved previews and assembly source management in the sidebar.

Source navigation: [Narrative component](../../Docs/COMPONENTS/NARRATIVE.md), [code map](../../Docs/CODE_MAP.md), [testing policy](../../Docs/Testing.md), [scene authoring service](../../zet/services/narrative_scene_service.py), [assembly service](../../zet/services/narrative_assembly_service.py), and [dashboard controller](../../zet/web/static/narrative.js).

## In scope

- Show the previously saved backdrop crop or zoom in the sidebar, with an Edit button that opens a full-screen editor.
- Show the previously created raw assembly composite in the sidebar, with an Edit button that opens a full-screen editor.
- Keep adding and removing sources, choosing candidate slots or the current selection, and assigning layer roles in the sidebar.
- Use the full-screen assembly editor for sizing and placement. Active Layer selects the layer whose controls are shown, including X, Y, size, and depth.
- Make depth, opacity, and visibility immediately convenient. Keep the Visible checkbox beside its caption.
- Save assembly edits and refresh the raw composite, or cancel the editing session.
- At initial final assembly creation, automatically add only existing subscenes with a selected or locked image. Skip subscenes without either; do not create unassigned layers or silently choose another completed candidate. Subscenes created later must be added manually.
- Automatically skip an existing assembly layer in new previews and generation whenever its source subscene has no selected or locked image, even if the assembly still has a pinned copy. Retain the saved layer and placement so skipping is reversible. Submitted jobs, retries, completed images, and their selection/lock eligibility keep their captured inputs.
- Remove the Download raw composite button and its download behavior.

## Current behavior verified

- `zet/web/static/narrative.js` renders crop controls and the assembly placement canvas in target preparation. Assembly layer cards currently combine source selection, role, geometry, visibility, opacity, and cutout controls.
- The Active Layer selector currently includes only visible layers. The new editor must allow selecting a hidden layer so its visibility can be restored.
- Raw composite preview and download share an action handler. Removal must preserve composite preview generation and other production consumers.
- `NarrativeSceneService.create_target` owns assembly creation. `NarrativeAssemblyService` owns source discovery, layer binding, and composite production.
- Assembly creation returns an existing assembly unchanged. It currently binds the supplied layer list without automatically seeding subscenes. Preserve this idempotent behavior and existing assembly contents.
- `NarrativeAssemblyService.bind_layers` currently rejects a missing candidate. The revised creation rule can reuse bound layers and omit ineligible subscenes without introducing an unassigned-layer storage format.
- Existing layers own independent image copies. Binding an unchanged layer currently uses that copy without requiring a current source selection; source changes and even source deletion do not currently remove its assembly image. The agreed skip rule changes eligibility for new work only. It does not delete these copies or change historical frozen jobs and completed images.
- Layer and crop controls currently update shared page state and schedule or trigger saves. A real Cancel action requires editor drafts isolated from that autosave state and from polling merges.
- Raw composite previews are generated on demand by `NarrativeAssemblyService.preview`; the existing preview is a browser blob rather than a saved working-composite artifact. Frozen composites for generated candidates are separate production records.
- The composite route also accepts `download=true`. Remove this attachment response behavior along with the browser download action while keeping inline preview and historical candidate-composite routes.
- The existing scene-text editor provides modal focus restoration, viewport fitting, and unsaved-close patterns to follow. Its own workflow remains outside this change.

## Creation and source eligibility

| Situation | Required result |
| --- | --- |
| First creation; existing subscene has a selected or locked available image | Add one group layer using that image in stored scene order. |
| First creation; existing subscene has neither | Skip it, including when other completed candidates exist. |
| Assembly already exists; creation is requested again | Return the existing assembly without adding or resetting layers. |
| A new subscene is created, or a previously omitted subscene gains a selection | Add it manually through the sidebar. |
| An included source subscene loses its selection/lock, or no longer exists | Exclude its layer from new previews, prompt source groups, and generation. Keep its saved membership, pinned bytes, and placement. Show a concise skipped reason in the sidebar. |
| That source later has a selected/locked image again | The existing layer is eligible again and uses its pinned image. Candidate changes remain an explicit sidebar action. |
| Source selection changes to another image | Keep the layer's chosen candidate until changed in the sidebar or through Use current selection. |
| A submitted job is retried after a source change | Use its original frozen layer set and bytes. |
| A completed image is selected or locked after a source change | Apply finished-image ownership, availability, and protection rules; do not block it because current source eligibility differs. |

The automatic source-selection gate applies to subscene layers. Preserve existing backdrop/base and scene-element rules. An assembly still needs its valid visible base backdrop; skipping subscenes does not remove that requirement.

Resolve eligibility from direct, same-universe scene metadata at page entry, relevant actions, and new-request preparation. Do not add recurring lineage scans, new idle polling, automatic deselection, or persistent edits to a source because it is skipped. If source bytes fail validation, keep the existing owned-source validation rather than disguising corruption as an unselected source.

## Proposed editor layout

The following is an illustrative layout, subject to review. Full screen means the dashboard viewport is occupied immediately when Edit opens.

```text
Final assembly       Active Layer [Traveler v]       Cancel   Save
Depth [- 2 +]   Opacity [slider 100%]   [x] Visible   More controls
+--------------------------------------------------------------+
|                                                              |
|                 Largest fitted assembly canvas                |
|                 Drag to move; handles to resize                |
|                                                              |
+--------------------------------------------------------------+
```

- Keep the three frequent controls in a compact toolbar. Show exact X/Y/size, backdrop fit, and extraction controls in an expandable panel for the active layer only. The panel can collapse to recover image space.
- Include hidden layers in Active Layer so their visibility can be restored. Do not add empty entries for subscenes skipped at creation.
- Keep saved layers that are temporarily skipped selectable and identify their state. The placement preview and generated composite must agree about which layers are currently included.
- Keep source membership, slot/selection, and role controls in the sidebar. Changing sidebar choices can mark the displayed saved composite as needing refresh; editing must not silently present it as current.
- Create a separate editor draft on open. Save persists only the editor-owned fields and refreshes the sidebar preview. Cancel discards the session draft. A failed save leaves the editor open; a preview failure after a successful save reports those two outcomes separately.
- Finish pending sidebar saves before opening the editor. Prevent backdrop clicks from changing membership during the modal session. Poll responses must not overwrite the draft or cause its values to autosave. Escape follows Cancel; restore focus to Edit when the session closes. Ignore late preview responses after close, a newer draft, or navigation.
- Use the same draft, Save, and Cancel pattern for backdrop crop editing. Keep fit-to-scene-ratio, zoom, drag, and corner resizing convenient; exact source-pixel fields can be expanded when needed. Preserve existing crop output semantics.

## Impact analysis

- Backend ownership: `zet/services/narrative_scene_service.py`, `zet/services/narrative_assembly_service.py`, `zet/services/narrative_generation_service.py`, and `zet/services/narrative_prompt_service.py` for creation, effective layer projection, prompt freshness, and frozen new requests. Do not introduce an unassigned-layer model or migration.
- Presentation ownership: `zet/web/static/narrative.js`, `zet/web/static/narrative.css`, and, if needed, `zet/web/templates/narrative.html`. A focused editor module is an option if required to keep draft state separate; avoid an unrelated controller rewrite.
- Transport ownership: `zet/web/narrative_router.py`, including the composite download query and any new draft-preview contract required by the chosen implementation.
- Affected knowledge: `Docs/COMPONENTS/NARRATIVE.md` owns workflow/editor behavior; update `Docs/DATA_MODEL.md` only if saved-preview metadata changes storage; `Docs/INVARIANTS.md` owns frozen-source and crop contracts. Update `Docs/CODE_MAP.md` for the effective-layer entry point and `Docs/Testing.md` with observed validation. Add a short ADR for the agreed source-selection gate on new work, explicitly distinguishing it from frozen-job and finished-image policy. Existing architecture boundaries stay the same.

## Review status

No unresolved product questions remain. The layout and implementation below are ready for review as a whole. Backdrop crop Save/Cancel uses the same session model as assembly editing. Exact styling and whether a small editor module is needed are implementation choices within this scope.

## Implementation steps

These are Luna sized work packets for one implementer. WP1-WP6 are complete. Joe explicitly requested implementation.

### WP1 - Seed eligible subscenes once

- Dependencies: none.
- Files/interfaces: `NarrativeSceneService.create_target` and a focused helper in `NarrativeAssemblyService`.
- Work: seed same-scene subscenes once in stored scene order, binding selected/locked available images. Omit subscenes without a selection or lock, including those with other completed candidates. Preserve supplied explicit layers without accidental duplication. Keep the existing backdrop/manual-source workflow. Do not auto-add later subscenes or backfill existing assemblies.
- Acceptance: initial creation includes eligible subscenes exactly once and omits others without placeholders or errors. Repeating creation returns the existing assembly unchanged. Later subscenes and newly selected previously skipped subscenes require manual addition. Existing server-owned source binding and universe isolation remain enforced.
- Validation: disposable isolated API checks for selected/locked/unselected creation, repeated creation, later additions, and wrong-scene identifiers; `git diff --check`.

### WP2 - Apply source eligibility consistently to new work

- Dependencies: WP1.
- Files/interfaces: effective-layer helper in `NarrativeAssemblyService`; `NarrativeSceneService.target` source-group/eligibility projection; `narrative_prompt_service.prompt_input_basis`; `NarrativeGenerationService` new-request freezing and relevant preview/reference consumers.
- Work: compute one effective set of visible layers, excluding subscene layers whose source has no selected/locked available image. Keep authored layer records intact and project skipped IDs/reasons for presentation. Use the same effective set for placement preview, raw composition, prompt groups, ordered references, and new job snapshots. Resolve once under the existing repository lock when preparing a job. Ensure changes to effective membership participate in prompt freshness and fence late prompt results. Replay/retry uses frozen eligibility and sources.
- Acceptance: clearing a subscene selection skips its saved layer without deletion or a missing-source blocker; normal prompt freshness still applies when effective composition changes. Reselecting makes the retained layer eligible again. All assembly modes omit it consistently. Existing base requirements hold. Source changes after submission cannot change job inputs. Completed-image review, selection, and locking remain unaffected.
- Validation: disposable isolated API checks for clear/reselect, all assembly modes, prompt freshness after effective membership changes, frozen retry, and one representative completed-image selection/lock; `git diff --check`.

### WP3 - Open a full-screen assembly editor with isolated drafts

- Dependencies: WP2.
- Files/interfaces: assembly rendering, interaction handlers, save/poll integration in `narrative.js`; editor styles in `narrative.css`; focused dialog/module files if needed.
- Work: leave source membership/candidate/role controls in the sidebar. Move placement into the viewport editor. Make Active Layer drive one set of controls; keep depth, opacity, and correctly paired visibility controls convenient. Preserve drag/resize, exact geometry, manual backdrop fit, and cutout/mask editing. Isolate all editor-owned mutations from autosave and polling, including extraction changes. Restore focus and release pointer/listener state on close.
- Acceptance: dragging and changing fields affects only the editor draft. Hidden and skipped layers remain selectable. Cancel leaves saved placement unchanged, including mask corrections. Save commits the draft once. The image fits the available space after resize; toolbar and collapsed controls do not obscure its working area. Escape, navigation, and pending preview responses cannot leak a cancelled draft into autosave.
- Validation: `node --check zet/web/static/narrative.js` and any added module; disposable isolated browser exercise of Save, Cancel, active-layer switching, visibility, depth, opacity, and resize.

### WP4 - Refresh and retain saved assembly previews; remove download

- Dependencies: WP3.
- Files/interfaces: `NarrativeAssemblyService.preview`, composite route, and sidebar preview lifecycle in `narrative.js`; preview metadata/storage only if needed.
- Work: refresh the raw composite after editor Save, retain it across editor reopen/page entry, and show the last successful saved preview while a replacement is pending or fails. Identify when sidebar or effective-membership changes make it stale; refresh on relevant actions or re-entry. Prefer reconstruction from saved inputs if it satisfies the retained-preview behavior; otherwise keep one bounded last-successful artifact per assembly. Keep working previews separate from immutable production composites. Remove the download button, blob-download branch, and attachment-query behavior while retaining inline and historical production previews.
- Acceptance: Save refreshes the sidebar preview; Cancel does not change it. Reload presents the saved result. Empty/incomplete composition shows a clear state. A failed refresh does not misreport persistence. The removed download path has no remaining UI or server attachment behavior.
- Validation: disposable isolated browser/API checks including save success plus preview failure; `node --check zet/web/static/narrative.js`; `git diff --check`.

### WP5 - Move backdrop cropping into the full-screen editor

- Dependencies: WP3 editor lifecycle patterns; independent of assembly preview storage after that.
- Files/interfaces: crop panel and interactions in `narrative.js`, editor CSS/dialog structure, existing `NarrativeReferenceService` crop preview boundary. Add a service-backed draft preview only if required; retain crop geometry rules.
- Work: show the saved crop in the sidebar with Edit. Move fit/zoom/drag/resize and optional exact coordinates to a viewport editor. Use a separate draft so live preview does not persist cancelled crops. Save the crop and update the sidebar image. Keep backdrop source/mode/adaptation authoring in its existing context.
- Acceptance: reopen starts from the saved region; Cancel retains it. Save yields the same source-pixel crop in sidebar preview, local crop reuse, and generated references. Viewport size does not change crop coordinates or resample stored crop bytes.
- Validation: focused existing Narrative finishing scenario plus disposable browser checks for fit, zoom, drag, Save/Cancel, and viewport resize; JavaScript syntax check.

### WP6 - Run focused regressions and synchronize knowledge

- Dependencies: WP1-WP5.
- Files/interfaces: affected documentation named above; existing E2E files only when selectors must be repaired to preserve their approved purpose; this plan.
- Work: run the existing authoring/assembly and Narrative finishing scenarios. Record new editor and automatic-inclusion/skip behavior through disposable checks, with no permanent coverage expansion. Update affected knowledge and record exact outcomes; archive the plan only when implementation and required checks are complete.
- Acceptance: existing production, retry, dimensions, lettering, and publication behavior remains valid. New workflow acceptance checks pass. Final diff contains only requested changes and required documentation.
- Validation: `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render, retry, and final assembly persist|Narrative finishes a cropped Final assembly"`; `git diff --check`; review `git diff --stat` and `git diff` plus newly added files.

## Constraints

- Joe approved implementation after accepting the plan through his request to proceed.
- Use one agent. Preserve universe isolation, pinned image bindings, existing saved assemblies, and production records.
- Reuse existing dependencies. Use approved isolated E2E scenarios and disposable checks; new permanent tests require approval. Do not run the live Narrative pipeline without an explicit request.

## Planning validation

- Initial working tree was clean.
- No application files changed and no application tests run during this planning draft.
- `git diff --no-index --check -- /dev/null plans/active/narrative-full-screen-editing.md` passed. Git reported only its configured LF-to-CRLF normalization warning. Working-tree review showed only this new plan. Implementation commands above are planned checks, not observed passing test results.
- Static inspection mapped the existing S1/S3 authoring/assembly scenarios and `workflow-narrative-finishing.spec.mjs`. The finishing scenario exercises crop behavior through the API, so it does not establish the new editor interactions; disposable browser checks are required.
- `Docs/Testing.md` currently records twenty maintained fast scenarios, superseding older four-scenario references elsewhere. Use that document as the validation owner.

## Progress and decisions

- 2026-12-01: Joe revised the inclusion rule to only subscenes with selected or locked images, superseding the earlier every-subscene choice. Skip subscenes with neither automatically. Removed the unassigned-layer model and its implementation packet from the current design.
- 2026-12-01: Joe confirmed that clearing a source selection must skip an existing pinned assembly layer from new work. Preserve its stored layer/copy and all already frozen production inputs. The implementation must update effective prompt inputs as well as composite rendering.
- Repository inspection, workflow/layout proposal, and six Luna sized implementation packets are ready for plan review. Application implementation remains pending an explicit request after plan acceptance.

Implementation progress: initial focused S1/S3/finishing regressions passed. Disposable inclusion/lock-fallback/skip/reselect/prompt-basis checks passed. The first editor browser check exposed missing initial selection for a base-only assembly; fixed before rerunning.

## Final results

Implemented full-viewport assembly and backdrop crop dialogs, isolated from autosave and polling, with Save/Cancel and sidebar saved previews. Source management remains in preparation. Active Layer includes hidden/skipped layers, with frequent controls beside the image and expandable detailed controls. Raw composite download is removed from browser and route.

Creation seeds selected/locked subscenes once. New preview/prompt/snapshot preparation skips source subscenes lacking selections or locks while retaining authored bindings. Existing frozen inputs and completed-image rules remain intact. No record migration, preview storage schema, or new dependency was required.

Validation: focused S1/S3/finishing passed, then the disposable editor journey passed (including group depth/opacity/visibility and hidden active-layer recovery). Disposable service checks verified inclusion/lock fallback/skip/reselect and frozen prompt basis; snapshots passed all three assembly modes without opening skipped files. JavaScript syntax, Python compilation and final diff whitespace checks passed. Screenshots were inspected locally. The disposable browser file was removed.

The first disposable run exposed a base-only initial Active Layer issue, fixed before successful reruns. Subsequent check adjustments opened existing collapsed preparation panels and adopted the prompt after intentional placement edits. The separate live check was not requested or run. UI/API checks used only the isolated test library and queue.

Implementation detail: viewport editors reuse and temporarily move existing controls, protecting the page draft while modal editing is active. Working previews are reconstructed from saved inputs on entry/Save rather than adding a persisted preview format. Scene-text editing remains unchanged.

Final follow-up: moved editor controls into the existing action root so opening Edit restores moved buttons correctly. A disposable browser check confirmed group mask editing opens and crop Fit is enabled and operational. It passed and was removed.
