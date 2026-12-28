# Hair landmarks for Head Image Edit and Assembly

Active | [Zet #315](https://github.com/Joebok/Zet/issues/315) | Planning baseline e0faf38f | Implementation in progress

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

### WP1 - Head authoring contract (in progress, no dependencies)

- In Config/Prompt_Section_Metadata.json, zet/services/character_template_layout_service.py and character_container_template_service.py register the optional section through existing layout and revision handling. Own normalization in the layout service. Keep legacy split descriptions and tagged conditioning intact. Keep structured values out of free-form line rewrites.
- Verify with a disposable Python 3 round trip through existing template loading and editing for absent, blank, both landmarks and invalid input. Confirm unrelated edits preserve the value and legacy templates require no new section. Run git diff --check.

### WP2 - Compile one framing instruction per view (in progress, WP1)

- In Scripts/Run_Head_Image_Edit_Jobs.py compile_head_image_edit_job and Config/Prompt_Templates/head_image_edit_v2.md separate the current conditional framing and transparent silhouette clauses from common identity rules. Select the existing wording unchanged when unset. For a landmark replace both clauses together. Retain source diagnostics and selected packet facts.
- FRONT and front obliques establish shoulder scale without bringing hair forward to show a hidden hem. Profiles show the near shoulder and posterior contour down past the endpoint. Rear obliques and BACK show oriented shoulder outlines and enough upper back below the hem to locate it. Allow that context inside the alpha silhouette. Preserve usable face scale, natural ear coverage, and the source hairstyle without copying its crop.
- Disposable preview and prepared-prompt comparison across all eight views with and without a value, including a phase reference. Check no contradictory short-crop fallback, no changed bindings and identical unset prompts. Run npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs for upstream capture.

### WP3 - Author matching Assembly details (in progress, WP1)

- Update zet/services/character_wizard_sections.py and character_wizard_service.py to propose the supported landmark only for an explicit or clearly visible endpoint, subject to existing acceptance. Use the same normalized landmark wording in the accepted Head field and the existing Assembly requirements when starting a new template. Preserve unknowns and manual requirements. Do not introduce automatic synchronization after creation.
- Verify Scripts/Run_Character_Assembly_Jobs.py and Config/Prompt_Templates/character_assembly_v2.md still authorize only explicit lower-hair completion. Inspect disposable new, cropped, and manually authored previews for one consistent endpoint, unchanged pose and no extra references. Run npm.cmd run test:e2e -- workflow-character-wizard.spec.mjs for resume and acceptance.

### WP4 - Make Luna distinguish evidence from inference (in progress, WP2 and WP3)

- Trace zet/services/character_asset_container_service.py luna_review into local_image_ranking_service.py. Use captured candidate instructions for the applicable target. Keep review guidance aligned with the Head review variant in head_image_edit_v2.md. Avoid applying a current template target to older candidates. Preserve existing ranking and response schema.
- Ask for visible landmark evidence and a verdict of matches, short, long or unverifiable in existing review prose. Penalize missing required framing in profile and rear views. Allow genuine frontal occlusion. Do not reward exposed ears. Keep Hub's unset rubric unchanged.
- Inspect disposable review payloads for a head-only BACK, naturally hidden FRONT and mixed-revision board. Run git diff --check. No additional live calls during fast checks.

### WP5 - Visual acceptance and documentation (pending, WP2-4)

- Run visual acceptance in the Hair universe on Test (port 8082) so Joe can compare characters side by side. Confirm Test runs the candidate revision first. If deployment is needed, obtain explicit authorization and follow the [Test handoff](../../.github/CODEX_WORKFLOW.md#authorized-deployment-from-a-coding-shell).
- Treat original Kyth and Hub as read-only baselines throughout. Record template and render hashes, board selections, locks and reviews before staging. Create distinct Adult copies named Kyth315 and Hub315 in Test/Hair. If a name is occupied, choose an unused suffix. Verify independent character, board, asset and output ownership before editing. Establish copy-owned published references equivalent to the originals and verify image content. Never redirect writes to original records or shared files.
- Target only the copies for template changes, render jobs via AI_Proxy, selections, publications and Luna reviews. Set Kyth315 to shoulder blades and remove redundant endpoint prose while retaining routing and hem. Leave Hub315 unset as the short-hair control. Preserve the manual Assembly requirements. Record prompt, model, settings, input IDs, seeds where supported and slot outcomes.
- First compare eight BACK and eight LEFT_PROFILE drafts on Kyth315 using its equivalent published FRONT against saved baselines. If settings or source differ, rerun matched controls on separate Test/Hair copies only. For a failure, compare a refreshed FRONT before attributing it to the prompt. Stop expansion if neither produces usable context. Separate missing context from a visibly wrong hem.
- If promising, publish the new FRONT on Kyth315 and check both profiles and all three rear boards with eight candidates each. Inspect front obliques for draping. Compare same-view Assembly using unchanged bodies and requirements, first BACK and one profile. Check Hub315 FRONT, profile and BACK through both stages using identical prompts and saved images where equivalent.
- Proposed gate: at least 6/8 visually assessable and on target per affected Kyth profile/rear board, fewer short or unverifiable results than baseline, and no loss of face scale or Hub crop. Compare Assembly on-target counts and hem spread against the matched baseline. Use copy-owned boards for any baseline re-scoring. Record Luna top choice and agreement with visual judgments under the same rubric for both sets. Report ear visibility separately. If results diverge or Assembly regresses, report the failing comparison before widening scope.
- Recheck the original templates, renders, selections, locks and reviews against the recorded baseline. Report any discrepancy. Leave both comparison characters and results available on Test. Give Joe direct dashboard links to each original and copy for Head and Assembly, with the views and slots compared.
- Update Docs/COMPONENTS/PROMPTS.md, Docs/CHARACTER_WIZARD_GUIDE.md and Docs/COMPONENTS/LOCAL_CHARACTERS.md. Record decisions and results here. Run npm.cmd run test:e2e and git diff --check, review the diff and archive on completion. Existing scenarios cover workflow integrity, not visual quality. Keep automated checks isolated from Test. No new permanent tests.

## Progress and results

Implemented the optional validated endpoint value, view-specific prompt framing and wizard authoring guidance. Added initial Luna wording and documentation. `python3 -m compileall` and the endpoint normalization smoke check passed. `npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs` passed (1 test). `git diff --check` passed.

Remaining before handoff: complete captured-candidate Luna target handling and review checks; verify wizard composition and prompt previews; finish WP1-WP4 validation. Test/Hair visual validation, baseline-copy preservation check, exact visual gate results and direct dashboard links remain pending. Joe authorized Test deployment and merge on 2026-12-28. Do not merge until the Test comparison and the branch validation are complete. No render submissions or Test library changes have occurred.

The endpoint now replaces framing and alpha context together. Luna reads the captured Head endpoint per candidate, including mixed-revision boards. The wizard exposes an optional endpoint in the existing starter review and uses it to populate new Assembly requirements when that section is empty. Test acceptance remains pending.

Twenty-four disposable Head previews passed across all eight views with either landmark and with the field absent. A mixed-revision Luna payload check passed. The first full suite passed 17 of 20 scenarios. The template editor exposed a compatibility error where onboarding treated the new shared section as mandatory. The missing section also left the character in Setup incomplete during both costume scenarios. Registered the field as optional in the existing metadata and prepared a fresh full validation through the Test updater. The first deployment attempt stopped during validation because the local E2E run occupied port 8765.
