# View-aware reference prompts

Help Zet produce the requested angle by describing what the camera can see. Track all work in [standalone issue #227](https://github.com/Joebok/Zet/issues/227). The [closed #177 roadmap](../active/zet-assistance-roadmap.md) is background only.

## In scope

- Improve costume prompts with and without outerwear and head image edits. Cover rear angles, front reference images and hair that hides details.
- Use Vess, Adult, Everyday in Space as the starting case. Joe reports three of four back candidates faced forward.
- Include wizard drafts and minor character creation and improvement, including cleanup without user instructions.
- Deliver one plan and one review handoff. No dependent issues or changes to #177.

## Visibility and operator direction

**Preserve the hairstyle by default.** Describe the visible hair and omit details it hides. An explicit instruction in an improvement round takes precedence for the requested change. A general request to fix the angle leaves the hairstyle intact.

**Allow conservative inference during template drafting and improvement.** Continue established fabric, fit and length onto undocumented surfaces where consistent with the evidence. A plain vest back is reasonable. Do not add distinctive seams, insignia or closures without support. Explicit design details take priority.

## Proposed approach

Extend the [shared instruction composer from #178](../completed/issue-178-shared-assistance-contracts.md) with one visibility skill for explicitly selected tasks. Start with [FittingRoomTemplateService](../../zet/services/fitting_room_service.py), which binds [CharacterContainerTemplateService](../../zet/services/character_container_template_service.py) to a private fit. The shared service owns the review request. The Vess example shows how a prohibition can still put front detail names in the generated prompt.

Use the [existing view tags](../../zet/services/view_conditioning_service.py) to keep front details in the views where they belong. Describe visible rear surfaces positively. Reserve a strict straight-back instruction for [b], since [rearish] also covers both rear quarters. Limit a front reference to the attributes it supplies, such as fit and color. Check the compiled prompts as well as the proposed edits.

[Minor characters](../../zet/services/minor_character_templates.py) have front, front quarter and profile views plus style alignment. Apply visibility and hair guidance to existing angles and preserve per-view refinement limits. No new views are needed.

The [Costume Wizard](../../zet/services/costume_wizard_service.py) currently omits optional unseen details. Keep image analysis factual. Apply conservative inference when drafting and distinguish inferred continuity from observed evidence during draft review. Preserve the Character Wizard restrictions on hidden anatomy and measurements.

## Integrated analysis and local models

**Use the existing call by default.** Keep visibility guidance in one reusable package. Pass an explicit task profile through [prepare_instructions](../../zet/services/llm_skill_service.py) alongside the existing Qwen modules. Limit it by role and operation so evidence extraction and unrelated tasks stay unchanged.

Keep the view description independent of the editing contract. Each caller supplies the relevant angle, available wording, ordered reference roles, known occlusions and operator direction where available. The skill asks what is visible, hidden or uncertain and which reference supplies which attributes. The caller retains its output schema, edit limits, approval and retry behavior.

Use the compiled views actually supplied. A candidate review can have just one saved request. Directed head review can send only editable lines per section. [Costume review after rendering](../../zet/services/local_costume_post_render_service.py) has actual evidence, unfinished criteria and permitted lines. [Character review after rendering](../../zet/services/local_post_render_prompt_service.py) has its own scope. Both post-render roles currently require Codex. Preserve [provider restrictions](../../zet/services/llm_role_service.py).

**Keep a separate analysis possible.** Compare supported Ollama and Codex tasks using the same inputs through AI_Proxy. Record missed occlusions, front detail leakage, invalid edits, latency and model identity separately. If a local model repeatedly misses visibility while following the edit contract, document the misses and recommend a future trial using the same package and view inputs in a separate read-only call. Return per-view visible and hidden attributes, uncertainty and reference conflicts as advisory evidence to the existing writer. Keep operator direction authoritative. A second call, routing changes and persistent new job state are outside the initial implementation.

## Example and acceptance criteria

For [Vess, Adult, Everyday](https://zet.schonbok.net/?character=Vess&phase=Adult&costume=Everyday&outerwear=&universe_id=Space&page=fitting-room&fit_id=5da1afcbe3124e8ea77ff84814cbff2a), check the saved source before assuming length or fit. These examples illustrate wording, not observed facts.

| View | Expected prompt behavior |
| --- | --- |
| Front | Retain the documented insignia, opening and pockets on the front. |
| Rear group | Describe the continuous vest back, visible hem and hair coverage. Omit names of front-only details even in prohibitions. |
| Straight back | Show the back of the head, shoulders and garment square to the camera. If needed, exclude frontal features generically. |
| Rear quarter | Show the appropriate side and back. Preserve anatomical asymmetry and any genuinely visible edge. |

Keep a front costume guide useful for color, pattern and fit without borrowing its pose. Respect the actual canvas and any selected side or back guide. For layered clothing, name exposed portions of the inner garment only. Use decisive wording when visibility is established. Omit uncertain details instead of claiming a feature is visible conditionally. Preserve intentional occlusion unless directed. Distinguish repeated errors from an isolated bad render.

## Implementation packets

All packets belong to #227. Paths below are in zet/services unless otherwise noted. Use disposable Python 3 checks from the issue checkout with ZET_WORKER_MODE=1. Run each described probe with the verified Python 3 interpreter using standard input and temporary fixtures. Record the exact invocation and result during implementation. Run git diff --check after each packet.

### 1. Compose the shared skill and prove the Fitting Room path

No dependencies. Capture baseline requests before editing. Add Config/LLM_Skills/reference-visibility/SKILL.md and a narrowly allowed task profile in llm_skill_service.py. Use llm_role_service.py for role policy. Check pipeline_control_service.py disclosure and instruction hashes. Bind the profile in character_container_template_service.py for costume review. Reuse fitting_room_service.py scope and existing ordered inputs.

The container resolves character_prompt_review for ordinary reviews but dispatches template_revision. Verify both model resolution and the actual dispatched role. Scope by explicit profile and pipeline, avoiding global changes to compatibility requests. Preserve existing Qwen guidance, template contracts and captured retries. Keep one reusable description of angle, reference purposes and occlusion separate from the writer's response format. No new job, database, settings or provider dependency.

Check prepare_instructions and a captured fit request with a fake job sink. Verify exactly one visibility package, bounded composition, unchanged schema and image order, rejected invalid profiles and unchanged Body Reference and Narrative requests. Confirm a fit edit stays private after acceptance. Run the Vess comparison below before spreading the wording.

### 2. Cover costume variants and review after rendering

Depends on 1. Trace the dashboard actions through local_template_revision_service.py, local_prompt_improvement_service.py and local_costume_post_render_service.py. Apply the same profile at active costume authoring and correction calls, including repair requests. Keep diagnostic observations factual. Use actual reference roles from the saved request or planned preview. Inspect costume_render_mode_service.py for alternate guides. Preserve editable source selection and outerwear ownership. Leave historical replay and unrelated workflows alone.

Capture text-only cleanup with blank direction and a candidate correction with outerwear. Compile before and after and verify stable bindings, accurate layer visibility, preserved front features and no edits to read-only sources. Check stale proposals still fail acceptance and rejected findings can be repaired without repeating accepted edits.

### 3. Cover Head Image Edit, including section requests

Depends on 1. In character_container_template_service.py supply compact applicable angle and occlusion context to each directed section call as well as the whole review. Check blank direction and candidate modes. Reuse the same profile for applicable head calls in the local review services from packet 2 and local_post_render_prompt_service.py. Limit edits to HEAD_EDIT_* and retain existing line IDs, prefixes, tags, provider limits and validation. Do not expose other sections as editable.

Capture one directed and one undirected request. Compile a straight back and a rear quarter with asymmetric hair. Verify default coverage and an explicit hair override, no mirrored side, no invented facial details and unchanged Body Reference requests through the shared service.

### 4. Apply the skill during wizard drafting

Depends on 1 and the wording checks in 2 and 3. In character_wizard_service.py, costume_wizard_service.py and costume_wizard_sections.py separate factual source extraction from drafting instructions. Apply inference only to relevant drafting fields. Where a request combines tasks, scope the guidance within that request. Reconcile draft evidence review with allowed continuity while retaining checks against unsupported additions. Keep camera ownership, trial renders and approval unchanged.

Probe a front-only source through draft, review and undirected improvement. Confirm a plausible plain back survives, invented insignia fails review, extraction stays factual, and character hair guidance leaves Body Reference intact. Check the existing Character and Costume Wizard scenarios for resume, private trial and publication behavior.

### 5. Apply the skill to Minor Characters

Depends on 1. In minor_character_service.py check _intake_result and _authoring_result. Keep source intake factual. Apply continuity to drafting and visibility to interview proposals and prompt writing. Use minor_character_templates.py for filtered fields and minor_character_orientation.py for the correct anatomical side. Preserve STYLE as angle-free and retain its separate edit limits. Keep the locked style reference distinct from optional evidence.

Capture a profile prompt and a front quarter correction. Verify hidden features are omitted, a requested hair adjustment is honored, only the allowed refinement changes and STYLE gets no forced angle. Check empty changes and stale baselines. No rear boards or new wizard screens.

### 6. Verify and document the combined change

Depends on 2 through 5. Run npm run test:e2e and git diff --check. Inspect tests/e2e/fast.spec.mjs and the existing workflow-character-wizard, workflow-costume-wizard, workflow-minor-character and workflow-template-edit specs. They exercise publication, lifecycle and conflict handling. They cannot establish model quality or prove the actual Fitting Room prompt. Use disposable checks for those gaps. No permanent scenarios or live Narrative check.

Update Docs/COMPONENTS/LOCAL_CHARACTERS.md and the existing shared assistance documentation as affected. Update Docs/CODE_MAP.md for new entry points and document the profile contract if it changes durable architecture. Check Docs/INVARIANTS.md and Docs/Testing.md. Record results and limitations here, then archive in plans/completed only when complete.

## Render and provider validation

Use the authorized Test case or a private dev copy following [dev isolation](../../Docs/DEV_ENVIRONMENT.md). Preserve the original pending suggestions, selections, locks and masters. Keep dev jobs in dev through AI_Proxy. Never deploy or start Test as part of this plan.

1. Capture original source, selected guide roles, compiled prompt and direction. If the fit is unavailable, record that gap and use a comparable private fixture. Treat Joe's three failures in four as reported evidence.
2. Compare blank cleanup and Joe's directed correction. Inspect actual compiled front, back and rear quarters. Check that only justified changes are proposed. Compare matched batches of four straight-back images before and after, holding model, references, settings and seeds fixed where supported.
3. Count true backs, front-facing failures, misplaced details and hair or identity changes. Inspect all candidates before ranking. Require correct prompt scope and an improvement in orientation without losing continuity. If baseline performance is already strong or results are ambiguous, repeat a matched comparison before claiming improvement. If needed, compare a generic straight-back exclusion with positive wording alone. Investigate guide conditioning separately when clean text still fails.
4. Compare identical supported review inputs on Codex and Ollama. Distinguish invalid output, missing context and visibility mistakes. Report unavailable providers and inconclusive comparisons explicitly. Preserve universe isolation, attempt fencing, frozen inputs and explicit acceptance throughout.

## Review status

Approved by Joe on 2026-12-14 with Go go go. All six packets are complete with the validation limits below. Integrated Codex comparison, eight-view compilation and matched renders passed. The Ollama comparison is inconclusive. Body Reference, scene behavior, model routing and a dedicated second call stay outside this change.

## Implementation evidence

- Shared package composed once for all 12 allowed roles, retained Qwen instructions, rejected an invalid role and stayed absent without explicit opt-in.
- Disposable probe invoked the real container review method with a captured Vess proposal and fake transport. Costume/fit and head requests carried the profile, Body Reference did not. Directed head section requests included BACK context and explicit hair direction, with unchanged edit schemas.
- Codex gpt-6-luna produced paired improvements through the private AI_Proxy. Baseline rear wording named front features in prohibitions. Visibility guidance removed those names and separated straight back from rear quarters.
- Both generated templates were compiled in the private dev session across all eight views. Baseline front-detail terms remained in all rear prompts. The revised version retained them in front and profiles and removed them from all rear prompts.
- The full replacement experiment used a disposable schema. The baseline returned an invalid ending marker in an unrelated scene section. For the render comparison, only the COSTUME_DESCRIPTION block from each response was applied to the original source. Actual dashboard edits retain existing structural validation. This comparison measures wording, not full proposal acceptance.
- Eight matched renders use the same copied BACK Assembly and FRONT costume guide, profile snapshot, 40 steps and seeds 227000 through 227003. No source creative data or pending proposals were modified.
- Approved E2E suite passed 20/20 before final scope review. Final rerun also passed 20/20 (2.7 minutes). Python compilation and git diff --check passed. No permanent tests were added.
- Disposable scripts and outputs are in test-results/issue227. The isolated session is E:/Zet/Zet_Library_Dev/sessions/issue227.

- Full-template Ollama comparison on general:latest did not return after roughly 13 minutes. Both disposable requests were fenced through AIJobCleanupService. Restarting the private dev session recovered the interrupted request as failed. No Ollama quality claim is made.
- The dev relaunch helper inserted a duplicate HttpBaseURL in the generated session config. Removing that generated entry before relaunch restored the session. No project environment policy or shared AI_Proxy configuration was changed.
- Render answers for the disposable consumer are retained in the dev inbox because it has no production result handler. The comparison collector verifies admitted-envelope identity, universe, candidate and output filename before reading and validating the PNG. This is disposable evaluation handling only.

## Final validation and limitations

Completed 2026-12-14. Both npm run test:e2e runs passed 20/20. Python compilation, final git diff --check, all-role composition and disposable real-dispatch checks passed. Fetch of origin/main succeeded and showed no commits ahead of the issue base at that check.

Matched render results using seeds 227000 through 227003 were 1/4 true backs for the baseline and 4/4 for the initial visibility package. The initial revised template incorrectly scoped the entire pink underlayer to front views, removing sleeves. The package now requires feature-level visibility, preserving exposed sleeves and other all-angle properties. A fresh Codex rewrite compiled across all eight views without rear front-detail leakage and retained pink short sleeves. One additional same-seed render was a true back with pink sleeves restored. The final refinement has one rendered sample, not a repeated four-image batch.

The back panel in these renders remains shorter than the written knee-length target, consistent with the supplied front guide. These experiments support improved orientation; they do not establish complete garment accuracy or guarantee every seed. No production template, selected image, lock or pending proposal was changed.

Ollama full-template latency prevented a quality comparison. A dedicated second call is still deferred, with the shared package and caller view context ready for reuse. Live head, outerwear, wizard and Minor Character model quality beyond these disposable transport/compilation checks and existing E2E assertions remains unverified. No new permanent tests were introduced.

The nine render artifacts, copied references, generated sources and contact sheets remain in the private issue227 dev session and test-results/issue227. The runtime is stopped after evaluation. Review is in draft PR #236. Merge and deployment require Joe's instruction.
