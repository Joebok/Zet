# Crop long hair in Head and finish it in Assembly

[Issue #315](https://github.com/Joebok/Zet/issues/315) · [Draft PR #319](https://github.com/Joebok/Zet/pull/319) · [Planning brief](https://chatgpt.com/space/page_ba80ab128b808191a1238cd3f0e63ee3)

## Goal and evidence

Head Image Edit should make a compact, reusable identity reference for hair longer than shoulder length. The supplied Kyth LEFT_PROFILE image shows the intended crop. The full head and top of the near shoulder are visible, and the hair continues through the bottom of the frame. Treat the attachment as visual evidence for framing.

Character Assembly should complete the hair using the matching Head and Body images. Author the endpoint and shape there, where the body supplies visible landmarks. For example, Kyth's hair could follow the back to the shoulder blades and end in a softly rounded curve.

The earlier trials widened Head to show the hem. Seven follow-up LEFT_PROFILE drafts failed to show a clear strip beneath the hem while keeping the head and torso in profile. Keep those results in the [prior plan](issue-315-hair.md). The new direction changes the Head framing decision in [ADR 0036](../../Docs/DECISIONS/0036-long-hair-head-and-assembly.md) and builds on its existing Assembly completion contract.

## Proposed behavior

| Hairstyle | Head Image Edit | Character Assembly |
| --- | --- | --- |
| Continues past the shoulders | Show the full head, neck and shoulder tops as visible in the requested view. Continue visible long strands through the crop. Keep the part, texture, volume, asymmetry and visible direction. The crop conveys continuation, so the Head prompt omits the endpoint, lower silhouette and hem shape. | Preserve the visible hairstyle and continue it naturally to the authored endpoint and shape. Use the Body for the pose, proportions, shoulders and framing. |
| At or above the shoulders | Use normal framing and show the complete silhouette where visible. | Preserve the supplied silhouette under the existing completion rules. |
| Hair length unspecified | Keep existing fallback behavior. | Use existing requirements and source preservation rules. |

Propose a single optional authoring choice for Head that states the hair continues past the shoulders. Replace the experimental endpoint field on the draft branch. Keep exact endpoints and lower shapes in the existing Assembly Requirements, with its existing view notes for visibility or overlap. Newly authored descriptions and preservation text should keep lower-hair details in Assembly. For the Test copies, move conflicting endpoint and hem prose explicitly. Existing free text may need author review, so avoid automatic rewrites or guessing a length from source pixels.

For profiles, the crown, neck and visible shoulder share one side-on angle. For BACK and obliques, retain the corresponding shoulder orientation. FRONT can keep hair naturally hidden behind the shoulders. The crop request must never force strands forward to demonstrate length. Treat the transparent frame edge as a crop through continuing strands. Preserve natural occlusion and usable face detail.

Assembly uses the existing ordered, matching-view Body and Head bindings. The Body establishes pose, geometry, clothes and framing. The Head establishes the face and visible hairstyle, with its cropped edge serving as a continuation point. Assembly joins and extends only the lower hair as explicitly authored, with natural overlap and gravity. A front-facing Assembly can keep rear hair hidden. When an exact endpoint is absent, use existing source-preservation behavior and provide clear authoring guidance. The crop alone does not authorize a made-up endpoint.

Clip instructions and completion requirements apply to new prompts. Preserve saved attempt inputs and retry behavior, prompt provenance, review of previously captured prompts, selections, locks, and existing creative files. Test copies retain separate ownership. The draft PR stays unmerged until Joe reviews the new comparison.

## Luna-sized work packets

### 1. Head crop and review

- **Files and ownership**. Update the authoring metadata and shared starter template, 'character_template_layout_service.py', 'Run_Head_Image_Edit_Jobs.py', and the Head prompt template. The compiler owns the crop and alpha rules. Update current candidate review in 'character_asset_container_service.py' to judge crop, visible continuity and shoulder angle using captured instructions. Preserve the ability to review older endpoint-based candidates according to their captured task.
- **Acceptance**. In disposable compiled fixtures for every view, assert that new long-hair prompts ask for a compact crop and omit hidden length or hem instructions supplied by generated authoring. Include a tagged authoring example with lower details moved to Assembly. Check a short style, an unspecified legacy template and a mixed review board. Confirm unchanged input bindings and retries.

### 2. Assembly completion and Wizard authoring

- **Depends on packet 1**. Reuse Wizard starter review and the existing Assembly requirements role. Update 'character_wizard_sections.py', 'character_assembly_v2.md' and its review wording where needed. Check the active 'Run_Character_Assembly_Jobs.py' caller and extend it only where the existing authoring path cannot express the contract.
- **Acceptance**. Show in paired prompt previews that the crop heading and endpoint have distinct ownership. The Assembly prompt preserves visible hairstyle and body pose, carries the hair beyond the crop to the authored landmark and contour, and avoids inventing hidden hair in FRONT. Preview short and unset cases. Check exact body/head bindings, frozen source evidence and review requirements. Run the existing Wizard, character upstream images and character source consumption scenarios, then run the approved fast baseline.

### 3. Test Hair comparison and documentation

- **Depends on packets 1 and 2**. Use separate Kyth and Hub copies on the reviewed candidate. Start with Kyth LEFT_PROFILE and BACK, compiling and rendering the Head, publishing the chosen Head on the copy, and running matching-view Assembly with the equivalent published Body. Continue to FRONT and one rear oblique if the first pair succeeds. Use Hub for short-hair behavior.
- **Acceptance**. Review the full Head-to-Assembly pairs. Head passes when the crop preserves face detail and view alignment and a visible continuation exits frame without a false hem. Assembly passes when body alignment and face hold, hair continues without a join seam, and the visible endpoint and shape match the authored requirements. A view with natural occlusion is judged on the visible result. Record every candidate and any variability. Check the original boards and files against their snapshot.
- **Handoff**. Update the relevant Head and Assembly prompt documentation and supersede the conflicting Head framing guidance in ADR 0036. Record offline and Test results separately. Post the copy board links and comparison to the existing draft for Joe before merge. Existing scenarios and disposable checks cover validation.

## Checkpoint

Implemented and deployed to Test at d0e93d11. The draft is awaiting visual review before merge.

## Test/Hair comparison

The Test updater passed all 20 approved E2E scenarios before starting d0e93d11. Sixteen disposable Head compiler previews covered all eight views with the crop choice on and off. The captured review check covered cropped, historical endpoint and short hairstyles. Each rendered Assembly captured the ordered matching Body and Head bytes from its copy. The original Kyth and Hub files matched their snapshot.

| View | Head result | Assembly result |
| --- | --- | --- |
| Kyth LEFT_PROFILE | Three fresh drafts. Published slot 1 with one side-on shoulder and hair exiting the image edge. Slots 2 and 3 have flatter cutout edges that can read as an abrupt end. | Two drafts retain the side-on Body and finish the hair behind the shoulder. Slot 2 runs lower than slot 1. [Head](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) · [Assembly](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=LEFT_PROFILE) |
| Kyth BACK | Three fresh drafts carry the hair to the bottom of the crop. Published slot 2 for its compact shoulder framing. | Two drafts extend the hair across the upper back and produce a finished lower edge. The hem varies in length and curvature. [Head](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) · [Assembly](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=BACK) |
| Kyth FRONT | Two new drafts plus the copied baseline in slot 1. Published fresh slot 3, with shoulder tops and visible strands through the crop. | One draft keeps the lower hair naturally hidden behind the shoulders. The freshly generated Head has some likeness variation from the original. [Head](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=FRONT) · [Assembly](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=FRONT) |
| Kyth BACK_LEFT_3_4 | Two fresh drafts preserve usable rear oblique framing. Published slot 2. Both cutout boundaries can still read like an abrupt hem. | One draft continues and rounds the hair over the upper back while retaining the rear oblique body pose. [Head](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK_LEFT_3_4) · [Assembly](http://localhost:8082/?universe_id=Hair&character=Kyth315Crop&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=BACK_LEFT_3_4) |
| Hub LEFT_PROFILE | One new draft shows the entire bob. Published slot 1. | One draft preserves the short silhouette. [Head](http://localhost:8082/?universe_id=Hair&character=Hub315Crop&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) · [Assembly](http://localhost:8082/?universe_id=Hair&character=Hub315Crop&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=LEFT_PROFILE) |

The initial Kyth view trials and rear oblique used the copied original FRONT. FRONT Assembly used the newly rendered FRONT. Kyth and Hub copies have separate publications and files. The small batches demonstrate the workflow, with exact endpoint and contour agreement still subject to visual review. Draft PR #319 is unmerged.

## Authoring follow-up

- Add the crop setting and placement guidance to the Character Template Instructions, shared prompt rules, Wizard and Ask. Keep Ask scoped to suggestions and validate edits through the existing editor save.
- Teach the Wizard to review a proposed scalar alongside Head prose. Teach Head improvement to include the scalar in its existing selective review, including addition on older templates with no crop section. Preserve read-only sections and the current source hash and acceptance checks.
- Verify set, clear, invalid values and older templates with disposable checks through each response path. Run the approved fast E2E baseline. This follow-up requires no new render comparison because it edits how the existing crop option is authored.

Implemented the authoring follow-up. The shared help documents the scalar, canonical section placement, and Assembly's role. The Wizard accepts a reviewed set or clear from Head observations and from its structured interview. Head template improvement can propose the same edit with the existing selection and conflict checks. Ask offers the edit for the operator to save through the Template Editor. Missing and blank sections both leave the crop off, including a legacy template that only has the experimental endpoint field.

Validation passed. The 20-scenario fast suite passed. Disposable checks covered 32 compiled Head prompts with set, blank, missing, and endpoint-only cases, both Wizard response forms, applied Head improvement findings, and invalid values and unrelated text. Both Ask providers composed the character guidance. No render or creative files changed during this follow-up.
