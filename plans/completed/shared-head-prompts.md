# Shared head orientation, hair framing and Character Assembly

Status: completed
Related issue: none supplied. Base ad9899e5 on codex/shared-head-prompts.

## Goal and current behavior

Reduce angle and crop variation in new Head-Image Edit requests. Keep incidental shoulders from influencing Assembly. Joe confirmed that correcting Tsaeytte's template already worked well. Leave both character files and existing images alone.

Syn candidate 1b518e29c2ab45c9bb7be1932438c99c shows a right-facing head with a differently turned upper torso. The single reviewed front assembly cannot establish how angled joins behave. Current operations give angles and direction. Both compiler guidance and the image template ask to frame complete hair. Assembly already assumes matching views and permits limited blending.

## Desired behavior and boundaries

Use visible shape cues alongside the current angles. Hair may hide any landmark. Never reveal an eye or ear to prove a view. Preserve anatomical sides, gaze, reference order, alpha, style and frozen retries. Keep all changes in shared prompt wording and affected documentation. No character migration, new fields, validators, automatic cropping, ranking changes or new permanent tests.

Follow [ADR 0036](../../Docs/DECISIONS/0036-long-hair-head-and-assembly.md). A crop can leave length uncertain. Only an explicit Assembly requirement permits completing hair to a named landmark. No inferred hem or new permission to extend hair.

## Implementation packets

### WP1 - View cues (complete, independent)

Edit Config/Prompt_Templates/head_image_edit_operations.md. Keep shared generation and analysis operations consistent.

| View | Cue to add |
| --- | --- |
| Front, including source and phase changes | Center the facial midline with equal underlying cheek exposure despite asymmetric hair. |
| Front left and right quarters | Offset the nose toward the requested screen side and foreshorten the far cheek. |
| Left and right profiles | Keep the far eye, brow and cheek behind the facial contour. |
| Rear left and right quarters | Show mostly the back of the skull with limited near-side facial contour. Allow full concealment. |
| Back | Keep facial features out of sight. |

Use a disposable Python 3 replay of Scripts/Run_Head_Image_Edit_Jobs.py in isolated storage. Inspect generation and analysis across all eight views plus both extra front operations. Check mirrored directions, concealed features, operation tags and unchanged reference bindings.

### WP2 - Hair framing (complete, follows WP1 for combined checks)

Make Config/Prompt_Templates/head_image_edit_v2.md the single owner of framing. Remove conflicting crop instructions from both edit guidance branches in Scripts/Run_Head_Image_Edit_Jobs.py. Retain the distinction between source crop and actual length. Align the RGBA silhouette wording with the visible crop.

Keep the head prominent. Align any visible neck, shoulders and torso with the head. Show complete short hair. For unspecified long hair, minimize shoulder context and allow strands to leave the lower frame naturally. For an authored endpoint such as mid-back, show only the context needed to reach it. Preserve the extreme-length fallback and head detail.

Replay fresh front, ordinary edit and phase change prompts with short, unspecified long and explicit mid-back examples. Inspect the final text for one consistent rule, natural occlusion, transparent background and no forced torso or invented cut ends. Use natural language conditions without adding a hair parser.

### WP3 - Assembly ownership (complete, verified with WP2)

Clarify Config/Prompt_Templates/character_assembly_v2.md. Image 1 controls shoulder placement, torso, clothing and pose. Use Image 2 for head and hairstyle only. Ignore its incidental body context. Preserve supplied head angle and gaze, natural neck blending, hair overlap and explicit lower-hair limits. Leave legacy v1 unchanged.

Check compiled front and angled prompts against style guidance in zet/services/pipeline_compiler_support.py with and without an explicit Assembly endpoint. Verify the image order and that no wording invites rotating the head, importing shoulders or guessing missing length.

### WP4 - Verify and deliver (complete, requires WP1-WP3)

Update the long-hair sections of Docs/COMPONENTS/PROMPTS.md and LOCAL_CHARACTERS.md. Review the diff and run npm run test:e2e and git diff --check with ZET_WORKER_MODE=1. Use the existing upstream image scenario and disposable compiler checks. Keep tests isolated.

For visual evidence, compare fresh isolated dev samples through AI_Proxy where available. Prioritize Syn's right quarter and matching assembly, then a Tsaeytte profile with concealed features. Compare cheek width, shoulder direction, crop, hair continuity and clothing against prior examples. Record sample size and any unavailable checks. Prompt checks alone cannot establish lower variation.

Record results and limitations, archive this plan in plans/completed/, commit and push the feature branch, and open a draft PR against main. Include validation and remaining visual uncertainty. No merge or deployment.

## Progress

Implemented shared prompt refinements, documentation updates and validation. No live visual samples were generated, so reduced variation remains unverified visually.


## Results

- Updated ten Head Image Edit operation prompts with clearer visible orientation cues.
- Moved crop ownership into the shared prompt and shortened duplicate compiler guidance. Long hair with no endpoint can continue outside the crop. Visible body context follows the head.
- Clarified Assembly body and head source roles.
- Updated PROMPTS and LOCAL_CHARACTERS documentation. Existing character templates remain unchanged.
- python3 -m py_compile Scripts/Run_Head_Image_Edit_Jobs.py passed.
- Disposable operation/framing/Assembly checks passed for ten operations.
- 
pm run test:e2e passed, 20/20.
- git diff --check passed.
- No live rendering samples were produced. Visual variation improvement remains unverified.

