# Transparent backgrounds for Head Image Edit

Status: complete
Related issue: [Zet #171](https://github.com/Joebok/Zet/issues/171)

## Goal

Make newly compiled Head Image Edit generation prompts explicitly request a
transparent background in every view and FRONT mode. Use the Qwen Image 2.1
editing guidance and the working Narrative subscene transparency language.

Scope is deterministic prompt compilation and its documentation. No new setting,
template migration, output conversion, render-profile change, dependency, or
permanent test is needed. Existing creative data is retained.

## Current behavior and evidence

Inspected fetched `origin/main` at `311aac5e` on 2026-12-08.

- `Scripts/Run_Head_Image_Edit_Jobs.py:compile_head_image_edit_job` owns all
  Head Image Edit compilation. FRONT supports text-only creation, a reference
  without phase change, or a reference with phase change. Other views require
  one primary edit canvas. Both reference guidance branches currently say to
  preserve the background.
- `Config/Prompt_Templates/head_image_edit_v2.md` owns the common generation
  wrapper and a separate analysis wrapper. Generation places the operation
  first, then input guidance, authored sections, shared framing, and style.
  It contains no transparency requirement.
- `zet/services/narrative_prompt_service.py:TRANSPARENT_BACKGROUND_RULE` and
  `final_prompt` establish the relevant precedent: a deterministic final
  constraint requests RGBA, zero alpha outside required content, and excludes
  scenery, opaque mattes, gradients and painted checkerboards.
- The installed Qwen skill's `references/edit_rules.md` advises explicit
  operations, targeted attribute changes, and preservation of other attributes.
  This change targets the background while retaining the existing operation and
  identity/view/framing contracts. The task does not call for rewriting the
  entire compiler output into the skill's standalone response format.
- `CharacterContainerPromptService.compile`, `LocalHeadImageEditService`,
  `LocalPromptPreviewService`, and `CharacterContainerTextPreviewService`
  consume this compiler. A common wrapper change reaches them without new
  web-layer logic. `CharacterAssetContainerService` freezes compiled prompts
  on new candidates and retries the saved request.
- The approved `workflow-character-upstream-images.spec.mjs` scenario exercises
  captured Head inputs and phase-change prompt content. Its assertions do not
  establish transparency wording or real alpha output.

## Desired behavior and acceptance

1. Every newly compiled generation prompt includes exactly one common
   transparency constraint: all eight views, including each of the three FRONT
   modes. Draft and Final use the same compilation policy.
2. Reference guidance retains identity, expression where applicable, hair
   asymmetry, skin, style, anatomical attachments and requested view behavior,
   but no longer instructs preservation of the source background.
3. The constraint follows authored content, shared framing and rendering style
   at the end of the generation wrapper, giving it the same final-constraint
   role as Narrative. It explicitly takes precedence over conflicting background
   wording in source images or authored prose.
4. Proposed wording, subject to minor clarity edits during implementation:

   > Render the head portrait against a transparent background. Generate a
   > transparent RGBA image with zero alpha outside the head, complete authored
   > hairstyle, and any neck, shoulders, back or clothing required by the framing
   > instructions above. This background requirement takes precedence over
   > background instructions elsewhere and backgrounds in reference images. Do
   > not depict scenery, a floor plane, a solid-color matte, a gradient or a
   > checkerboard transparency pattern. Preserve the subject's shading and
   > natural hair edges without adding an opaque backdrop.

5. Generation source maps identify the constraint as shared task-template text.
   Analysis keeps its separate wrapper and gains no generation-only paragraph.
6. Ordered image bindings, prompt diagnostics, view conditioning, phase-change
   selection and reference eligibility retain their current contracts.
7. Previously prepared requests, retries, completed images and lock prompts keep
   their captured contents. There is no automatic regeneration or new blocker.

## Architecture and impact

- Change `Scripts/Run_Head_Image_Edit_Jobs.py` only to remove background from the
  two compiler-owned preservation clauses.
- Add the single common paragraph to the generation block in
  `Config/Prompt_Templates/head_image_edit_v2.md`. Keep view operations in
  `head_image_edit_operations.md` unchanged.
- Follow Narrative's language without importing its domain service or extracting
  a generic framework: Head framing and Narrative props/supports have different
  contracts, and no runtime dependency between the workflows is needed.
- Primary documentation owner: `Docs/COMPONENTS/PROMPTS.md`. Record observed
  validation and limits in `Docs/Testing.md`; archive this plan when complete.
  No ownership, API, data schema or invariant changes are proposed, so no ADR or
  code-map change is expected.

## Invariants and boundaries

Preserve universe isolation, frozen ordered references, queue attempt fencing,
locked-image integrity and the finished-image policy in ADR 0045. Keep
`ZET_WORKER_MODE=1`. Use disposable fixtures and existing declared dependencies.
Do not run permanent-test expansion, normal-library writes, live checks, merge,
Test deployment or Production deployment under this plan approval.

## Implementation packets

### WP1 - Apply the shared Head background policy

- Dependencies: Joe approved this plan on 2026-12-08.
- Files: compiler and generation wrapper named above.
- Work: remove both source-background preservation instructions; append the
  Head-specific RGBA constraint once at the end of the generation wrapper.
- Acceptance: all new generation modes request transparency without contradictory
  compiler-owned preservation language; analysis and other pipelines retain
  their established behavior.
- Validation: disposable Python 3 compiler replay from a private fixture for the
  eight views plus the two additional FRONT reference modes. Inspect generation
  and analysis artifacts, source maps, diagnostics and ordered reference manifests.
  Compare pre/post output for existing orientation, description and phase rules.
- Status: complete.

### WP2 - Verify capture and existing workflow behavior

- Dependencies: WP1.
- Files/interfaces: disposable checks under ignored `test-results/issue-171/`;
  existing container compilation, frozen request and retry interfaces. No new
  maintained scenario.
- Work: inspect one newly captured container render request for the constraint
  and unchanged reference order. Check a representative already completed
  candidate remains selectable/lockable with its saved prompt, and a retry keeps
  its frozen prompt rather than recompiling. Use only private fixture data and
  prepared responses.
- Acceptance: the constraint crosses the compilation/capture boundary; old
  production records and finished-image actions remain valid.
- Validation: run the disposable checks; run
  `npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs`, then
  `npm.cmd run test:e2e` serially for the approved twenty-scenario baseline.
  Run `git diff --check`. Repair scoped failures before delivery.
- Status: complete.

### WP3 - Document and hand off for review

- Dependencies: WP1 and WP2.
- Files: `Docs/COMPONENTS/PROMPTS.md`, `Docs/Testing.md`, this plan.
- Work: document the unconditional new-generation background policy and frozen
  request boundary, record actual validation and remaining limits, complete and
  move the plan to `plans/completed/`, review the final diff, commit/push and
  deliver a draft PR linked to #171. Update workflow labels for review.
- Acceptance: reviewable implementation and evidence; no unmet criterion marked
  complete. No merge or deployment before Joe authorizes it.
- Validation: final `git diff --check`, clean scoped commit, and final approved
  baseline at the delivered revision according to the issue workflow.
- Status: complete.

## Risks and alternatives

- A prompt requirement does not prove the render backend produces real alpha.
  Fixture checks establish emitted wording and transport only. Actual render
  quality and alpha output remain unverified unless separately exercised in an
  authorized isolated dev run; a backend limitation would be reported rather
  than silently adding image processing or changing shared AI_Proxy settings.
- Authored preserve/style prose can mention a background. The explicit final
  constraint resolves policy without rewriting character masters or saved jobs.
- Hair silhouettes and useful shoulder/back context must survive background
  removal. The wording deliberately retains the existing framing contract.

## Progress and decisions

- 2026-12-08: Read #171 (no comments or attachments), relevant prompt/component
  documentation, Qwen editing rules, compiler and callers, Narrative transparency
  implementation, and approved testing boundaries.
- Checked retained worker ownership: the active worker record belongs to #156,
  not #171. Created and attached the direct-request worktree
  `C:/Users/Joe/.codex/worktrees/issue-171/Zet` on
  `codex/issue-171-transparent-head-edit` from fetched `origin/main`.
- Applied `in-progress` when investigation began. Joe approved with `Go go go`
  on 2026-12-08; workflow labels resumed `in-progress` and cleared plan approval.
- Joe approved the plan with `Go go go` on 2026-12-08. Updated issue workflow
  labels to resume `in-progress` and removed plan approval labels.
- WP1: removed the two compiler-owned source-background preservation clauses
  and added one final generation-only RGBA/zero-alpha constraint.
- WP2: issue workspace fixture preparation succeeded using locked requirements.
  The focused Head upstream scenario passed (1/1); the approved E2E baseline
  passed (20/20, 2.2 minutes). `git diff --check` passed. Tests do not verify
  real alpha pixels or every prompt mode. No live model, render or permanent
  scenario was used.
- WP3: updated prompt ownership and testing documentation; final results below.

## Final results

Newly compiled Head Image Edit generation prompts carry a final transparency
requirement; reference guidance leaves the background to that constraint.
Updated `Scripts/Run_Head_Image_Edit_Jobs.py`,
`Config/Prompt_Templates/head_image_edit_v2.md`, `Docs/COMPONENTS/PROMPTS.md`,
and `Docs/Testing.md`. Focused E2E passed 1/1; approved baseline passed 20/20;
diff check passed. Actual alpha output and all eight view/mode prompts remain
unverified. No live inference or permanent scenario was used.
