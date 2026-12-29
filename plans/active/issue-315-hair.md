# Hair landmarks for Head Image Edit and Assembly

Active | [Zet #315](https://github.com/Joebok/Zet/issues/315) | Planning baseline e0faf38f | Prior approach and Test evidence

The proposed replacement path is in [Crop long hair in Head and finish it in Assembly](issue-315-cropped-head-assembly-hair.md). The trials below document the earlier approach.

## Goal and evidence

Give Kyth a consistent shoulder-blade endpoint behind the shoulders, with enough visible anatomy to judge it. Preserve Hub's compact short cut. Implement a targeted compiler change, then verify the visual effect. There is already evidence of an instruction gap independent of render randomness.

Read-only inspection of Test Hair, Adult, saved container boards, candidate prompts, images and Luna entries:

- Kyth FRONT names shoulder blades but the eight images mostly terminate around the neck or shoulder line. Both selected profiles describe routing without the landmark. LEFT_PROFILE Luna's first choice describes a shoulder-level finish.
- The three selected rear prompts say both shoulder blades and the less precise upper back. Seven of eight BACK images show no shoulder context and slot 7 has only slivers. Luna ranked slot 4 first for symmetry and silhouette despite an unverifiable endpoint. Rear three-quarter and profile boards also vary in visible neck, shoulder and hem. A missing landmark makes length uncertain, not necessarily short.
- Kyth Assembly already specifies shoulder blades in the sampled profile and BACK prompts. The eight BACK assemblies have visible shoulders and varying hems across the upper back. Luna recognizes the landmark here. This supports retaining the existing completion path. It does not isolate the effect of the manual edit.
- Hub's eight BACK heads consistently show a short lavender bob and neck. Production Space/Syn's selected BACK shows shoulders and a long silhouette. Its older prompt explicitly allows back context. Different character, iterations and render history make Syn illustrative only.

## Design and constraints

Follow [ADR 0036](../../Docs/DECISIONS/0036-long-hair-head-and-assembly.md). Introduce an optional phase-local HEAD_EDIT_HAIR_ENDPOINT section in Character.md. Initially support shoulder blades and mid-back as distinct named landmarks. Missing or empty retains current behavior including short, cropped and unspecified hair. No prose inference, default long length, retroactive migration or character-specific branches. Keep routing, texture, hem shape and occlusion in authored description. Use existing section editing and provenance. Reject unsupported explicit values at preparation with actionable feedback.

One normalized Head value drives all eight views, framing, transparency and review. Assembly stays independently authored. At authoring time offer the same landmark as an explicit Subject Details instruction through CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS. Never read live Head prose during Assembly compilation or silently replace manual text. Existing characters can opt in through template edits. Keep source order, same-view publication, retry snapshots, locks, selection rules and saved review formats unchanged. No new render inputs, body references, aspect ratios or ear redesign.

## Luna-sized work packets

### WP1 - Head authoring contract (implemented)

- In Config/Prompt_Section_Metadata.json, zet/services/character_template_layout_service.py and character_container_template_service.py register the optional section through existing layout and revision handling. Own normalization in the layout service. Keep legacy split descriptions and tagged conditioning intact. Keep structured values out of free-form line rewrites.
- Verify with a disposable Python 3 round trip through existing template loading and editing for absent, blank, both landmarks and invalid input. Confirm unrelated edits preserve the value and legacy templates require no new section. Run git diff --check.

### WP2 - Compile one framing instruction per view (implemented)

- In Scripts/Run_Head_Image_Edit_Jobs.py compile_head_image_edit_job and Config/Prompt_Templates/head_image_edit_v2.md separate the current conditional framing and transparent silhouette clauses from common identity rules. Select the existing wording unchanged when unset. For a landmark replace both clauses together. Retain source diagnostics and selected packet facts.
- FRONT and front obliques establish shoulder scale without bringing hair forward to show a hidden hem. Profiles show the near shoulder and posterior contour down past the endpoint. Rear obliques and BACK show oriented shoulder outlines and enough upper back below the hem to locate it. Allow that context inside the alpha silhouette. Preserve usable face scale, natural ear coverage, and the source hairstyle without copying its crop.
- Disposable preview and prepared-prompt comparison across all eight views with and without a value, including a phase reference. Check no contradictory short-crop fallback, no changed bindings and identical unset prompts. Run npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs for upstream capture.

### WP3 - Author matching Assembly details (implemented)

- Update zet/services/character_wizard_sections.py and character_wizard_service.py to propose the supported landmark only for an explicit or clearly visible endpoint, subject to existing acceptance. Use the same normalized landmark wording in the accepted Head field and the existing Assembly requirements when starting a new template. Preserve unknowns and manual requirements. Do not introduce automatic synchronization after creation.
- Verify Scripts/Run_Character_Assembly_Jobs.py and Config/Prompt_Templates/character_assembly_v2.md still authorize only explicit lower-hair completion. Inspect disposable new, cropped, and manually authored previews for one consistent endpoint, unchanged pose and no extra references. Run npm.cmd run test:e2e -- workflow-character-wizard.spec.mjs for resume and acceptance.

### WP4 - Make Luna distinguish evidence from inference (implemented)

- Trace zet/services/character_asset_container_service.py luna_review into local_image_ranking_service.py. Use captured candidate instructions for the applicable target. Keep review guidance aligned with the Head review variant in head_image_edit_v2.md. Avoid applying a current template target to older candidates. Preserve existing ranking and response schema.
- Ask for visible landmark evidence and a verdict of matches, short, long or unverifiable in existing review prose. Penalize missing required framing in profile and rear views. Allow genuine frontal occlusion. Do not reward exposed ears. Keep Hub's unset rubric unchanged.
- Inspect disposable review payloads for a head-only BACK, naturally hidden FRONT and mixed-revision board. Run git diff --check. No additional live calls during fast checks.

### WP5 - Visual acceptance and documentation (gate missed)

- Run visual acceptance in the Hair universe on Test (port 8082) so Joe can compare characters side by side. Confirm Test runs the candidate revision first. If deployment is needed, obtain explicit authorization and follow the [Test handoff](../../.github/CODEX_WORKFLOW.md#authorized-deployment-from-a-coding-shell).
- Treat original Kyth and Hub as read-only baselines throughout. Record template and render hashes, board selections, locks and reviews before staging. Create distinct Adult copies named Kyth315 and Hub315 in Test/Hair. If a name is occupied, choose an unused suffix. Verify independent character, board, asset and output ownership before editing. Establish copy-owned published references equivalent to the originals and verify image content. Never redirect writes to original records or shared files.
- Target only the copies for template changes, render jobs via AI_Proxy, selections, publications and Luna reviews. Set Kyth315 to shoulder blades and remove redundant endpoint prose while retaining routing and hem. Leave Hub315 unset as the short-hair control. Preserve the manual Assembly requirements. Record prompt, model, settings, input IDs, seeds where supported and slot outcomes.
- First compare eight BACK and eight LEFT_PROFILE drafts on Kyth315 using its equivalent published FRONT against saved baselines. If settings or source differ, rerun matched controls on separate Test/Hair copies only. For a failure, compare a refreshed FRONT before attributing it to the prompt. Stop expansion if neither produces usable context. Separate missing context from a visibly wrong hem.
- If promising, publish the new FRONT on Kyth315 and check both profiles and all three rear boards with eight candidates each. Inspect front obliques for draping. Compare same-view Assembly using unchanged bodies and requirements, first BACK and one profile. Check Hub315 FRONT, profile and BACK through both stages using identical prompts and saved images where equivalent.
- Proposed gate: at least 6/8 visually assessable and on target per affected Kyth profile/rear board, fewer short or unverifiable results than baseline, and no loss of face scale or Hub crop. Compare Assembly on-target counts and hem spread against the matched baseline. Use copy-owned boards for any baseline re-scoring. Record Luna top choice and agreement with visual judgments under the same rubric for both sets. Report ear visibility separately. If results diverge or Assembly regresses, report the failing comparison before widening scope.
- Recheck the original templates, renders, selections, locks and reviews against the recorded baseline. Report any discrepancy. Leave both comparison characters and results available on Test. Give Joe direct dashboard links to each original and copy for Head and Assembly, with the views and slots compared.
- Update Docs/COMPONENTS/PROMPTS.md, Docs/CHARACTER_WIZARD_GUIDE.md and Docs/COMPONENTS/LOCAL_CHARACTERS.md. Record decisions and results here. Run npm.cmd run test:e2e and git diff --check, review the diff and archive on completion. Existing scenarios cover workflow integrity, not visual quality. Keep automated checks isolated from Test. No new permanent tests.

## Progress and results

The Head compiler validates the optional landmark and replaces the normal crop and alpha context together when set. The Character Wizard exposes the field in the existing starter review, where the operator can enter a supported value. A new template gets corresponding Assembly requirements if they are empty. Luna applies each saved Head candidate's endpoint separately on mixed-revision boards.

The first full run passed 17 of 20 scenarios. Onboarding treated the new shared template section as compulsory and left existing characters in Setup incomplete. The optional section metadata resolved that compatibility issue. The Test updater passed all 20 E2E scenarios and its release whitespace check, then deployed 0ae79fa9. Twenty-four disposable previews passed across all eight Head views (unset, shoulder blades and mid-back). A mixed-revision Luna payload check also passed.

### Test/Hair evidence

Test served 0ae79fa9 for these comparisons. Kyth315 and Hub315 have separate character paths, board identities, rendered files and published assets. A snapshot of the originals matched after staging. Draft PR [#319](https://github.com/Joebok/Zet/pull/319) records the implementation.

| Character | Head Image Edit | Assembly |
| --- | --- | --- |
| Kyth baseline | [BACK](http://localhost:8082/?universe_id=Hair&character=Kyth&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) / [LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) | [BACK](http://localhost:8082/?universe_id=Hair&character=Kyth&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=BACK) |
| Kyth315 | [BACK](http://localhost:8082/?universe_id=Hair&character=Kyth315&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) / [LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth315&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) | [Assembly boards](http://localhost:8082/?universe_id=Hair&character=Kyth315&phase=Adult&page=character-asset-container&pipeline=character-assembly) |
| Kyth315Front | [BACK](http://localhost:8082/?universe_id=Hair&character=Kyth315Front&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) / [LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth315Front&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) | |
| Hub baseline | [BACK](http://localhost:8082/?universe_id=Hair&character=Hub&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) | [BACK](http://localhost:8082/?universe_id=Hair&character=Hub&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=BACK) |
| Hub315 | [BACK](http://localhost:8082/?universe_id=Hair&character=Hub315&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) | [BACK](http://localhost:8082/?universe_id=Hair&character=Hub315&phase=Adult&page=character-asset-container&pipeline=character-assembly&view=BACK) |

- Kyth315 BACK and LEFT_PROFILE used eight 1024 x 1024 Draft candidates per view, Qwen Image 2.1 and 40 steps, with the same settings and identical ordered reference digests as their saved counterparts. The LEFT_PROFILE carries the same Iris supporting image. Each board retains the captured prompt and actual seed for every candidate.
- Shoulder context in BACK increased from slivers in 1/8 baseline images to visible shoulders in 8/8. The hem still ends at or below the cropped bust boundary, or just above a narrow strip of skin. No candidate showed enough back below the hem to verify placement at the shoulder blades confidently. LEFT_PROFILE 1-8 also show more shoulder context, with the posterior contour ending around the hem. The target remained unverifiable. Natural ear coverage remains inconsistent.
- Luna ranked BACK slot 6 first and called six BACK images matches, including images where the back crop made the endpoint ambiguous. It ranked LEFT_PROFILE slot 3 first and called its endpoint unverifiable, in agreement with visual inspection. It confused slot 8 with a frontal image in both reviews. The saved Luna rankings used the older rubric. The 6/8 gate is based on visual inspection.
- Hub315 FRONT, LEFT_PROFILE and BACK Head prompts matched the saved Hub prompts exactly. The unchanged short style could be inspected using the published FRONT and saved profile and BACK outputs copied to Hub315. The sampled Assembly prompts differ from the older saved Assembly text in general handling of optional detail references. Three new Assembly samples (one per view) preserve the short bob.
- Kyth315Front uses a copy of Kyth315 FRONT slot 3. Its shoulders gave the broadest readable contour among the fresh FRONT candidates. It keeps the same BACK and LEFT_PROFILE prompt and settings as Kyth315. Only the FRONT input changed. All six candidates completed. BACK slots 1-3 and LEFT_PROFILE slots 1-3 still crop the back at or above the hem. The broader FRONT anchor alone did not make the endpoint verifiable.

The original Kyth and Hub files, including templates, saved boards, candidate images and published images, matched the pre-staging snapshot again after the comparisons were staged. The planned visual gate was missed. The comparison stopped before the remaining views and Kyth Assembly. The Test release and all comparison boards remain available. The PR stays draft and merge is deferred. A narrower follow-up would test whether explicitly requiring a visible strip of back between the hem and the bottom of the portrait improves these two views.

### Wider crop follow-up

Kyth315Wide uses a copy of Kyth315's published FRONT. Two view-scoped template instructions request a crop below the shoulder blades and a visible strip of upper back between the lowest hair point and the bottom of the subject crop. The four Draft candidates per view used the same ordered image digests and settings as Kyth315, with new seeds. The Test revision is still 0ae79fa9. The experiment changed only the new copy's template and boards.

| View | Kyth315 slots 1-4 with a clear strip | Kyth315Wide slots 1-4 with a clear strip | Test board |
| --- | --- | --- | --- |
| BACK | 0/4 | 3/4. Slot 2 has a sliver. | [Kyth315Wide BACK](http://localhost:8082/?universe_id=Hair&character=Kyth315Wide&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=BACK) |
| LEFT_PROFILE | 0/4 | 4/4. The head and face remain readable. | [Kyth315Wide LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth315Wide&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) |

In BACK, slot 4 provides the strongest balance of readable back context and a plausible endpoint. Luna picked it first and judged the exact shoulder-blade placement uncertain. It found the first candidate likely long and the third likely short. Visible back makes the endpoint easier to assess. Hem position still varies, and this four-candidate screen does not establish the eight-candidate visual gate. Original Kyth and Hub files matched the pre-staging snapshot after all eight renders completed. The copy-only experiment is ready for Joe's comparison, with the PR still in draft.

### LEFT_PROFILE shoulder alignment follow-up

The wider-crop count measures back visible below the hem. The wider LEFT_PROFILE samples turn the shoulders and torso away from true profile even when the head faces left, so those samples do not meet the combined framing and orientation requirement.

| Trial | Result | Test board |
| --- | --- | --- |
| Kyth315Side | The single near shoulder reads more clearly in profile in all four drafts. No draft shows a continuous strip of back beneath the hem. | [LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth315Side&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) |
| Kyth315SideLow | A crop below the near armpit shows more torso. In slots 1 and 2 the torso is side-on, but its rear edge disappears under the hair. Slot 3 exposes back below the hem by turning the torso slightly rearward. | [LEFT_PROFILE](http://localhost:8082/?universe_id=Hair&character=Kyth315SideLow&phase=Adult&page=character-asset-container&pipeline=head-image-edit&view=LEFT_PROFILE) |

None of the seven follow-up drafts satisfies both conditions. The copies used the same ordered input image digests and settings as Kyth315Wide, with new seeds. The original Kyth and Hub files matched the snapshot. The Test revision and the source code are unchanged. A separate experiment could compare a same-view body framing guide with the current FRONT-only edit base, allowing the guide to control torso pose and crop while the Kyth FRONT controls identity.
