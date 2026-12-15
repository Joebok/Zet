# Preserve Outerwear equipment and image references

Status: complete
Related issue: [Zet #242](https://github.com/Joebok/Zet/issues/242)

## Goal

A layered Dressing prompt should carry the Outerwear template's authored equipment, placement and design references in every view where they apply. Authors should be able to distinguish fixed attachment from asymmetric shape and use Template Improvement to review the compiled result.

## Current behavior

The saved Rapier fits put the design reference and the fixed anatomical-left attachment in Equipment General. The saved FRONT and FRONT_LEFT_3_4 previews show the belt and the conditioned Outerwear placement, but omit the design reference and detailed Equipment General text. The Dressing compiler classifies normal-costume equipment by legacy labels before view conditioning. A leading spatial annotation hides the inventory label from this check, so it can discard the whole section, including a separate reference bullet. Dedicated Outerwear equipment slots already exist in the prompt templates.

The saved Improve Fix review returned zero findings with blank direction. Fitting Room uses the shared container template reviewer with its private editable source and the same Dressing compiler for declared views. The reviewer receives generic template guidance and cannot repair a compiler-side omission by changing the creative design.

## Design and acceptance

- Load Equipment General and View notes from the selected Outerwear source into the existing dedicated Outerwear equipment roles before the ordinary costume compaction rules. Preserve the authored source metadata and use the shared visibility, render-mode and reference binding stages.
- Preserve the base canvas first and bind the library design reference only when its authored declaration survives conditioning. FRONT, BACK and left/right quarter views translate the fixed left hip into screen or depth language. The excluded RIGHT_PROFILE retains the belt with no rapier reference.
- Repair the ordinary-costume label lookup for spatially annotated inventory lines while retaining its existing equipment suppression rules. Keep the existing behavior for unannotated templates and the underlying base outfit.
- Give layered Template Improvement the equipment section and spatial rules plus an explicit review objective for blank direction. Keep normal proposal validation and selection. Document a view-tagged fixed attachment and its design-only image reference alongside an asymmetric geometry example.

## Work packets

### WP1 - Reproduce and repair the Dressing compiler

- Dependencies: none.
- Files and interfaces: Scripts/Run_Costume_Dressing_Jobs.py, existing Dressing and rotation prompt roles and reference binding.
- Acceptance: grouped and legacy equipment source roles compile, visible authored references bind once in order, and hidden views neither describe nor attach the reference. Plain ordinary Dressing retains its current contract.
- Validation: disposable compiler regression with copied fit text, a local reference fixture and ordinary Dressing comparison.
- Status: complete.

### WP2 - Ground Template Improvement and the authoring guide

- Dependencies: WP1.
- Files and interfaces: character_container_template_service.py, shared Costume Template Instructions and template editing note, and the Prompts component guide.
- Acceptance: blank layered reviews receive an evidence-based review objective and reference bindings, targeted requests retain precedence, and returned corrections follow the existing review and preview path.
- Validation: prepared-response check through the shared reviewer for a fit-owned template.
- Status: complete.

### WP3 - Validate and deliver

- Dependencies: WP1 and WP2.
- Files and interfaces: this plan, recorded validation and the draft PR.
- Acceptance: focused cases and the approved isolated E2E baseline pass, the final diff is clean, and the plan is archived.
- Validation: npm.cmd run test:e2e and git diff --check.
- Status: complete.

## Constraints

Saved fit templates, frozen prompts, candidate images and live/test creative data remain read-only. Reference order and universe isolation stay under the existing compiler, catalog and transport contracts. Checks use disposable data and prepared answers. Rendering quality is outside deterministic prompt validation.

## Progress and validation

- The disposable check reproduced FRONT with only the base canvas before the fix. The Moonsea catalog confirmed that the reported reference key is active and resolves to an approved image file.
- After the fix, the copied First try source supplied the image reference and translated hip placement in FRONT, BACK and the tested quarter and profile views. RIGHT_PROFILE retained only the belt. The check also covered plain equipment prose, legacy section markers, rotation input order, prompt source attribution and ordinary Dressing.
- The prepared Fitting Room review received the per-view reference tags for both blank and explicit directions. The proposed wording change could be previewed and accepted in the isolated private fit. The source master and live fit bytes were preserved.
- Render preparation froze the base canvas and design image in order and verified their hashes. After integrating main at `f120dde0`, the captured-reference thumbnail path returned the frozen image bytes and the published base lock remained valid.
- The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios in 2.2 minutes on the final code. The initial port conflict cleared when the independent E2E process exited. Python compilation and `git diff --check` passed.

## Final results

Fresh Dressing prompts bind the reported design reference when its authored view
scope allows it. Layered Template Improvement compares placement and references
against the compiler output. The authoring guide covers fixed attachment,
asymmetric shape and view-tagged design images.

Template Improvement was verified with a prepared response. Live inference,
render quality and deployed acceptance remain unverified.
