# Use the target view to anchor Costume Rotation

**Status** - Complete

**Related issue** - [Zet #253](https://github.com/Joebok/Zet/issues/253)

**Reported evidence** - [Syn / Adult / Crop Top and Skirt / Rotation / BACK](https://zet.schonbok.net/?character=Syn&phase=Adult&costume=Crop_Top_and_Skirt&outerwear=&universe_id=Space&page=fitting-room-board&fit_id=274b06bf21a34af9b3028de207a2cdbc&view=BACK)

## Goal

Make new Rotate renders match the requested body and head orientation while preserving the selected dressed view's as-worn garment construction, accessories and rendering treatment. Solve this in the shared Dressing compiler so Image Generator staging, the regular Costume Dressing board and Fitting Room use the same prompt and binding contract.

## What the saved runs show

- The reported BACK job attached the selected `BACK_LEFT_3_4` dressed image as `<image1>` and the published BACK Character Assembly as `<image2>`. The dressed reference is visually close to a left profile. The Assembly is square to the camera from the rear, with a centered head and both heels visible.
- All four Rotation drafts used the same frozen prompt and identical reference bytes. Every output kept an oblique body and head angle, including slot 3, the selection. The saved prompt already contained the issue's `[b]` instruction for a straight rear view and the configured BACK orientation lock.
- All eight BACK drafts from the sibling Skirt Design and New Boots fits read as direct rear views. Their regular Doll-dressing jobs used the identical BACK Assembly bytes in slot 1 and a dressed FRONT design reference in slot 2. All three fits used the same Qwen Image 2.1 local edit profile, checkpoint and 832 x 1248 Draft dimensions. The sibling fits have different garment edits, source images and seeds, so this comparison supports a change in how the prompt assigns authority without isolating which change will improve Rotate.
- [The Rotation template](../../Config/Prompt_Templates/costume_rotation_v1.md) leads with an edit to the oblique source, repeats the requested change as a 45-degree arc between internal view tokens, and says to preserve multiple aspects of that source. It also emits the generic fitment-replacement contract and a shared “preserve the supplied” orientation lock. The generic construction block includes rear-quarter and open-garment examples in this direct BACK render of a closed skirt. The final target cues therefore compete with the choice of canvas and with other instructions. A canonical style block also asks for proportions and features to be redrawn after the prompt asks to keep the dressed source's treatment.

## Proposed design

Give the image already facing the target direction authority over the pose, crop and framing. Give the selected dressed image authority over the complete as-worn costume and visible finish. In the preferred version, use the target Assembly as `<image1>`, the geometry canvas, and the selected dressed source as `<image2>`, the appearance reference. For layered Outerwear, the matching published base-costume image supplies target geometry and the underlying outfit, and the dressed source supplies the as-worn outer layer. Rotate keeps its explicit source selection and captured lineage.

The Qwen Image 2.1 edit guidance recommends leading with the edit, assigning each image a specific role, making the requested change visually observable, and preserving untargeted content in a short clause. The opening should apply those rules directly. Representative wording for the ordinary BACK case:

> Reconstruct the dressed figure at the exact straight rear angle of <image1>. Use <image1> for full-body stance, head direction, camera and framing. The shoulders and hips are square to the camera, the back of the head is centered between the shoulders, and both heels face the viewer. Transfer the same costume, footwear, accessories and rendering treatment from <image2>, rebuilding each garment around the body from this angle and following the authored construction for newly visible surfaces. Preserve the character's identity and proportions. Return one full-length studio image with the entire figure and both soles inside the frame.

Use the same structure across supported targets, with view-specific observable cues drawn from [the existing view configuration](../../Config/Prompt_View_Text.json). Add a Rotate-specific field there only where existing target descriptions carry source-preservation wording or ambiguous geometry. Keep the shared view locks for ordinary Dressing. Keep the same-view body/head alignment and the intended handedness of profile and quarter targets. Compiler metadata retains the source and target tokens and can retain turn degrees where useful for diagnostics, while the render prompt describes the target image and endpoint in plain English. Keep the existing output sizing contract.

Use the Rotate-specific wardrobe clause in place of the generic Doll-dressing fitment contract, and keep authored Costume and Outerwear sections, mode/view filtering, equipment, footwear contact and ordered tagged references. Condense the generic rotation boilerplate to a short construction clause about attachment, openings, hem landmarks and newly visible surfaces. Keep actionable details from the authored sections, including the layered equipment and spatial references covered by [#242](../completed/issue-242-outerwear-spatial-references.md). Use concise source-fidelity language in Rotate where the current canonical style block competes with it. Retain the existing studio background policy.

The current Qwen local edit workflow feeds both ordered images into `TextEncodeQwenImage21` and samples an empty latent. Canvas here is a prompt and reference assignment. It requires no ComfyUI graph or model configuration change. Verify the recommendation with a matched comparison that includes prompt-only wording with the existing order. If both candidates meet the quality bar, ship the prompt-only change and retain the current order. If the existing order fails the bar and target-first passes, ship target-first. If neither passes, retain the evidence and raise the remaining quality problem before delivery.

## Acceptance

- On the reported source pair, at least three of four matched-seed Rotate outputs read as a true BACK view, with square shoulders and hips, rear-facing aligned head, and rear-facing boots. All accepted outputs preserve the visible costume construction, key materials and trim, stay full-length, and exclude Assembly fitment clothing. Record each seed's verdict, including failures. Treat the threshold as the acceptance bar for this reproduction.
- A second target, preferably an asymmetric rear quarter, follows its intended side and framing while preserving garment geometry. Check a layered Outerwear case for preservation of the base outfit, open construction and authored attachment placement.
- Fresh Rotate prompts and actual render bindings agree in Fitting Room, the regular board, and Image Generator staging. Each image marker identifies the exact frozen ref bytes at that index. Supplemental resources remain scoped and maintain their declared order after the primary pair.
- Front, referenced Doll-dressing and no-reference Doll-dressing keep their current outputs from the compiler on identical fixtures. An unavailable selected Rotate source still blocks preparation under the existing rules. Frozen prompts, input order, hashes, seeds, retries and saved selections continue to work for pre-change candidates.

## Implementation packets

### WP1 - Compare the two prompt approaches in isolated dev

- **Dependencies** - Saved read-only fit evidence and [the dev environment](../../Docs/DEV_ENVIRONMENT.md).
- **Files and interfaces** - The reported fit's saved render requests and input snapshots, a disposable work product under the isolated dev session, and Zet's existing Image Generator or render request service through that session's AI_Proxy.
- **Work** - Stage only the required evidence when possible. The focused character-container stager targets Original containers, so use copied frozen input bundles for the comparison or the documented universe stager if the full Fitting Room record is needed. Use the same two input files, exact saved integer seeds, profile and settings. Compare an endpoint-first prompt with current order against the same prompt intent with the target geometry first and all image markers rebound. Start with two saved seeds, then complete four for the viable variant. Compare with the four saved controls and replay an original request as a control if the dev renderer differs materially. Verify actual submitted prompt and input hashes so auto-added labels or preprocessing do not confound the result.
- **Acceptance** - Record per-seed pose, wardrobe transfer, framing and visible fitment results, with the difference between observed and proposed behavior explicit. Select the contract using the rule above.
- **Validation** - Inspect the frozen requests and resulting images in isolated dev. The initial planning evidence is already available for the baseline.
- **Status** - Complete.

### WP2 - Implement the chosen shared Rotate contract

- **Dependencies** - WP1.
- **Files and interfaces** - [Dressing compiler](../../Scripts/Run_Costume_Dressing_Jobs.py), [Rotation template](../../Config/Prompt_Templates/costume_rotation_v1.md), [view text](../../Config/Prompt_View_Text.json) as needed, and [rotation service](../../zet/services/costume_rotation_service.py). If the order changes, update the two reference-producing paths in [CharacterAssetContainerService](../../zet/services/character_asset_container_service.py) and [CostumeRenderModeService](../../zet/services/costume_render_mode_service.py) through one shared rotation reference assignment.
- **Work** - Compile the opening from the resolved image inputs and the target view cues. Keep template section selection and source-map attribution on the existing path. If using target-first, keep the domain roles `character_assembly` or `base_costume` and `costume_rotation_source`, assign the corresponding canvas and appearance prompt roles together with the order, and update compiler validation and manifest ordering. Derive markers from the assigned indices. Keep the provenance source view and verify the `reuse_saved_prompt` path in `CostumeRenderModeService.prepare` retains the order associated with the old saved text. Recompile fresh cached Rotate prompts if necessary while leaving durable requests as recorded. Preserve the two required primary refs and append any applicable auxiliary refs using existing binding logic.
- **Acceptance** - The same compiled authority and image mapping reach fresh prompts, staged requests and actual queue payloads. Existing requests retain their original prompt and reference mapping. Ordinary and layered comparisons pass on identical fixture data.
- **Validation** - Run disposable compiler/preparation checks for the reported BACK pair, the mirrored rear-quarter targets, a referenced layered case, both Doll-dressing variants and FRONT. Inspect source maps and the Qwen graph input bindings. Check one pre-change Rotate request through frozen retry and confirm its prompt, index, image hash and seed agreement. Run `git diff --check`.
- **Status** - Complete.

### WP3 - Verify the product path and record outcomes

- **Dependencies** - WP2.
- **Files and interfaces** - Fitting Room's normal prepare path, the board preview and Generate paths, Image Generator staging, [Prompts](../../Docs/COMPONENTS/PROMPTS.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md) and this plan. Update the code map if reference assignment ownership moves. Update the data model note only if it describes a changed role contract.
- **Work** - Check one newly compiled request through Fitting Room in isolated dev and inspect it against the selected WP1 prompt. Confirm the representative alternate view and layered safeguards. Record the observed visual and transport results. Review the final diff and archive this plan once acceptance is met.
- **Acceptance** - The compiled implementation meets the reported BACK and second-view checks, and the focused maintained regression and disposable transport checks pass. Note any remaining limitation explicitly.
- **Validation** - `npm.cmd run test:e2e -- --grep "character-to-costume"` exercises the maintained S2 Assembly and Dressing flow. It does not cover Rotate or live render quality. Use disposable checks for both, with rendering confined to the authorized worktree dev session. Run `git diff --check` on the final diff.
- **Status** - Complete.

## Constraints and planning status

Production and Test creative data stay read-only. Render trials use independent dev outputs and the installed AI_Proxy. Existing saved candidates are historical production records. The existing missing-source, ownership, queue, attempt-fencing and lock rules apply. Permanent scenarios, model or dependency changes and deployment are outside this plan.

Planning compared the frozen prompts, ordered input roles and hashes, both Rotation inputs, all four Rotation outputs, and eight sibling BACK Dressing outputs. Code inspection traced both reference producers, the shared compiler, prompt staging, request freezing and the Qwen local edit graph. Implementation and matched-seed comparison completed. See validation results below.

## Final validation and decisions

The isolated Qwen Image 2.1 comparison used the saved BACK source pair, Draft dimensions and exact saved seeds. Both input orders used the same revised endpoint wording with image markers rebound. The target-first variant produced four direct rear views. The source-first variant produced two direct rear views. All six showed the white top, patterned skirt and metallic boots with full-length framing. The geometric skirt motifs varied in placement and shape across outputs. The original four saved controls remained oblique. The plan's decision rule selected the existing source-first order after both variants passed the initial comparison. Only the target-first variant was run for all four seeds.

The shared compiler now uses the revised endpoint prompt, concise garment construction guidance and configured target orientation sentences. The original reference order and frozen retry contract remain intact. Fitting Room and regular boards share the reference assignment helper. No production data was changed.

`npm.cmd run test:e2e` passed all 20 scenarios. A disposable compiler check passed for the reported BACK pair and verified marker and role order. `git diff --check` passed. The maintained suite does not exercise Rotate. A second live target and layered Outerwear visual acceptance remain unverified. Full end-to-end Fitting Room and staging visual acceptance also remains unverified.


## Follow-up - Use the target image first

The Production Fitting Room rerun used the prompt from PR #254 and the newly selected BACK_RIGHT_3_4 dressed source. All four drafts followed that source's oblique angle even though the frozen BACK Assembly was square to the rear. The earlier source-first trial covered a different dressed input. Reproduce with the four saved Production seeds in isolated dev and put BACK Assembly first while rebinding the same prompt text to the new order.

- **Render comparison** - Use the frozen Fitting Room image bytes and Qwen profile through AI_Proxy. Check each output for the rear pose, garment continuity and full-length framing.
- **Compiler and cache** - Assign the canvas and appearance roles together with reference order. Version reusable Rotate prompt artifacts so a fresh request recompiles source-first cached text. Continue to replay candidate retries from their frozen requests. Verify prompt equality with the dev trial and inspect the resolved image markers, roles and hashes. Run the approved E2E suite.


With image bindings reversed and the deployed wording retained, two drafts were directly rear-facing, one retained a slight turn and one retained a clear rear-quarter pose. The final prompt identifies the target image as the in-place canvas and adds BACK landmarks for the shoulders, hips, head and boots. All four final dev drafts faced directly away and carried over the top, patterned skirt and boots. The confirmed Production baseline was 0 of 4 on the same source pair and seeds. The final compiler check verified the two source hashes and their bound roles and indices. A disposable cache check confirmed that the old source-first prompt recompiles once and the new artifact can be reused. All 20 maintained E2E scenarios passed, along with `git diff --check`. Live layered Outerwear and other target views remain unverified for this follow-up.
