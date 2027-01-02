# More natural Costume Pose head turns

**Status** Complete. Joe accepted the simplified prompt for now.

**Issue** [Zet #341](https://github.com/Joebok/Zet/issues/341)

## Goal

Make Costume Pose prompts clearer about lower-body facing and target head view, while letting the model integrate the turn naturally and keep the head proportionate.

## Current behavior and ownership

- `CostumePoseTemplateService.compile()` validates supported pairs and applies scoped guidance.
- `Config/Prompt_Templates/costume_pose_v2.md` is the shared master for preview and new request compilation.
- New requests save their compiled prompt and provenance. Existing candidates retain their saved production prompt.

## Desired behavior

- Use the Dressing image as the guide for lower-body pose and facing.
- Use the Head image for target angle and appearance.
- Add only a light natural-transition and proportionate-scale cue.
- Keep the master free of redundant character/outfit facts, rigid body-part instructions, and negative direction.

## Implementation packets

### WP1 - Simplify shared prompt compilation

- **Dependencies** None.
- **Files** Pose master, template compiler, relevant component/code-map documentation.
- **Work** Replace detailed body/head clauses with the concise shared direction while retaining pair validation, scoped guidance, and v2 provenance.
- **Acceptance** All supported pairs compile with their correct body/head labels and the same concise core wording.
- **Validation** Disposable compiler matrix across all 40 supported pairs and invalid-pair rejection. `python3 -B -m py_compile zet/services/costume_pose_template_service.py`. `npm.cmd run test:e2e`. `git diff --check`.
- **Status** Complete.

### WP2 - Deploy and review the Test prompt

- **Dependencies** WP1.
- **Files** Test release and issue plan/testing documentation.
- **Work** Deploy the committed candidate to the existing Fashion Test universe without copying universe data. Leave occupied generation slots unchanged.
- **Acceptance** Release validation passes and Joe accepts the prompt direction.
- **Validation** Test release `d2feedc978ba7ee1cba4b53cf59df26690e868c0` passed the approved 20-scenario suite and health check. Joe accepted the prompt for now.
- **Status** Complete.

## Constraints and deferred comparison

The saved candidates in the referenced generation asset were inspected but not changed. A matched render comparison was omitted because rerunning Pose work would replace occupied candidate slots, and the public Test generation flow does not provide the fixed-seed comparison path from the earlier plan. Joe accepted the simpler prompt without requiring new candidate renders. No universe data was copied.

## Final results

The master now reads: “Use image 1 as the guide for the character's lower-body pose and facing ({body_view}). Turn the head toward {head_view}, using image 2 as a guide to its angle and appearance. Blend the turn naturally into the pose, keeping the head in proportion to the figure.” The 40-pair disposable compiler matrix, invalid-pair check, local E2E suite (20/20), Test release suite (20/20), health check, and diff check passed. Joe accepted the prompt for now. Existing Test candidates remain intact.
