# More natural Costume Pose head turns

**Status** Ready for review. Implementation awaits approval.

**Issue** [Zet #341](https://github.com/Joebok/Zet/issues/341)

## Goal

Improve Costume Pose head turns and keep generated heads proportionate to their full-body source. Preserve the complete Dressing body pose and orientation while turning only the head at the neck. Improve rear-facing head fidelity, especially when the Dressing canvas shows the face in profile.

## Current behavior

- [The Pose master](../../Config/Prompt_Templates/costume_pose_v1.md) requires the exact body pose and torso orientation, and tells Qwen to turn only the head. This is a plausible contributor to the stiff neck and shoulder transitions reported in #341. The issue also reports that every reviewed Head BACK result for Body RIGHT_PROFILE looks like a profile. The current prompt gives no specific rear-view silhouette cues.
- [CostumePoseService.pairs and prepare](../../zet/services/costume_pose_service.py) enumerate four turns for each of eight body views using the canonical circular view order. An offset of one or two steps gives a nominal 45-degree or 90-degree turn. New Draft, Final and grouped Pose requests compile once per admitted pair and freeze the prompt, provenance and ordered published references. Image 1 is the Dressing canvas and image 2 is the Head Image Edit lock for the requested angle.
- [CostumePoseTemplateService](../../zet/services/costume_pose_template_service.py) separately checks that a guidance pair is supported, then compiles the master and scoped guidance. The [preview route](../../zet/web/costume_pose_router.py), fresh renders and before/after guidance proposals share the compiler. A retry with matching source locks replays its saved request. A retry that starts a fresh run after a source change goes through current preparation.
- [Head Image Edit operations](../../Config/Prompt_Templates/head_image_edit_operations.md) already have useful silhouette language for BACK and both rear three-quarter views. Their editing instructions target a different input, so adapt the visual cues to the two-image Pose prompt.

## Desired behavior

- For every supported pair, keep the shoulders, torso, hips, legs, and feet in the pose and orientation shown in image 1. Rotate only the head at the neck. Image 2 supplies head identity, hairstyle and target view. Keep the head scale and neck position in proportion to image 1, and ignore the close-up crop as a size cue.
- For 45-degree pairs, retain the existing strict body-pose instruction. Apply rear head guidance independently of turn size.
- For Head BACK, the skull, hair and nape face the camera and the face points directly away. Facial features are out of view. For Head BACK_LEFT_3_4 and BACK_RIGHT_3_4, emphasize the rear silhouette and the requested side, with any facial contour limited to what image 2 shows and the character's hair or anatomy allows. A rear view can hide the face entirely. Keep the profile and front-facing instructions free of rear-only cues.
- Judge results pair by pair for natural neck and shoulders, correct head view, readable body view, costume and identity, and stable stance and framing. In particular, Body RIGHT_PROFILE / Head BACK should produce a clearly rear-facing head with the body still in profile. Record mixed results and source problems separately from prompt behavior.

## Impact and constraints

The Pose prompt compiler owns angle-dependent instructions and master provenance. Use the shared canonical view order and a single Pose-specific source for supported offsets and signed turn steps. Keep the existing order and meaning of the four published pairs per body view. Keep prose in the master and keep the angle policy independent of scope and render quality. Existing shared, type, character, phase, outfit and pair guidance retains its precedence. Inspect the actual compiled example prompts for any saved guidance that contradicts the new angle instructions.

Keep request, API and saved-record shapes stable. New requests carry the new master revision. Existing prompts, source capture, retries with matching locks, selections, publication, and finished-image source advisories are governed by their existing contracts. There is no data migration. Preserve universe scoping, attempt fencing and attachment order under [Pose source and publication policy](../../Docs/DECISIONS/0095-costume-pose-source-and-publication.md), [system invariants](../../Docs/INVARIANTS.md) and [finished-image source policy](../../Docs/DECISIONS/0045-finished-image-source-policy.md).

## Implementation packets

### WP1 - Compile turn-specific guidance

- **Dependencies** None.
- **Files and interfaces** [Pose template service](../../zet/services/costume_pose_template_service.py), the repo-owned Pose master, and [Pose service](../../zet/services/costume_pose_service.py) pair enumeration. Put the supported offsets and signed turn-step calculation in a small shared Pose view module, reusing [VIEW_ORDER](../../zet/services/view_conditioning_service.py).
- **Work** Use one turn calculation for pair admission and prompt branching. Make quarter-turn body instructions mutually exclusive with the strict-body instructions and keep the head target explicit in both cases. Add BACK and rear three-quarter silhouette guidance as a separate condition. Update the master path and provenance revision together when moving the v1 master to v2. Keep scoped rule matching, feature precedence, and exact-pair validation intact.
- **Acceptance** Preview and render compilation agree for supported pairs. Keep the complete body fixed for all 32 pairs. Avoid screen-direction wording derived from the circular view index. Use the appropriate rear-head cues for all 12 rear-facing targets. Preserve pair ordering, input roles and error handling for invalid pairs.
- **Validation** Run a disposable compiler matrix over all 32 pairs plus unsupported inputs. Include mirrored and wraparound turns, scoped guidance and feature precedence, and a proposal override. Compare an ordinary 45-degree nonrear prompt against the current policy. Compile changed Python modules and run `git diff --check`.
- **Status** Complete.

### WP2 - Compare prompt variants with isolated renders

- **Dependencies** WP1 previewable.
- **Files and interfaces** The existing Test deployment for the Fashion Test universe, [Pose source and candidate-input routes](../../zet/web/costume_pose_router.py), [ad hoc image generation service](../../zet/services/ad_hoc_image_generation_service.py) with its existing fixed-seed submit interface, and installed AI_Proxy. Keep the trial harness and generated images out of the commit.
- **Work** Use the existing Test Fashion Test universe for Tsaeytte / Adult / Iris. Do not copy the universe. Read the current published source locks and capture candidate inputs through the Pose routes. Keep trial renders scoped to Test. Read the reported candidates and their captured inputs if available to identify whether the failure came from the prompt or was already visible in the head reference. Confirm the locked BACK and rear three-quarter head references show their requested views before scoring a prompt. For each matched comparison, compile v1 and v2 with the same applicable authored guidance. Use identical ordered images, seeds, Qwen Pose profile, dimensions and quality across the two prompts. Disable automatic reference label appending for this comparison and verify the queued prompt text and attachment order. Use a small Draft sample, initially two matched seeds per pair. If needed, isolate the torso and rear-head clauses in a second trial so their effects can be judged separately.
- **Acceptance** Compare all four reported quarter-turn pairs plus a 45-degree rear three-quarter pair and a 45-degree nonrear control. Record baseline and revised outcome per seed for angle, shoulders and neck, body view, and visual preservation. Keep edits that improve the target cases without a clear regression in the controls. If the true rear angle remains unreliable, include the examples and limits in the review handoff.
- **Validation** Deploy the candidate revision to Test using the documented authorized wrapper from the primary Zet checkout. Run controlled renders against the existing Test Fashion Test universe through the Test app and queue. Do not copy the universe or point Dev at Test storage. Keep the run small and pair-scoped. If Test references or the provider are unavailable, report the blocked comparisons and complete WP3's prepared-request checks.
- **Status** Partial. Test prompt previews pass for all six pairs. Image comparison remains pending because the public Test Image Generation route does not accept fixed seeds and a Pose render replaces its working slots. No test candidate was replaced.

| Body view | Head view | What to check |
| --- | --- | --- |
| LEFT_PROFILE | BACK | Natural shoulder and neck transition with the back of the head visible |
| RIGHT_PROFILE | BACK | Reported persistent profile error and the mirror of the first case |
| BACK | LEFT_PROFILE | Natural shoulder lead while the body reads from behind and the head reads in profile |
| BACK | RIGHT_PROFILE | Opposite shoulder lead with the same rear-body and profile-head fidelity |
| BACK | BACK_LEFT_3_4 | Rear three-quarter head silhouette with the 45-degree body-pose policy |
| FRONT | FRONT_LEFT_3_4 | Ordinary 45-degree control for stable pose, framing and costume |

### WP3 - Verify Pose request behavior and record the outcome

- **Dependencies** WP1 and WP2 findings or a recorded render blocker.
- **Files and interfaces** Existing [Pose preview and run routes](../../zet/web/costume_pose_router.py), [Pose preparation and retry](../../zet/services/costume_pose_service.py), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#head-turn-poses-issue-335), [Code Map](../../Docs/CODE_MAP.md#current-maintenance-routes), [Testing](../../Docs/Testing.md) and this plan.
- **Work** Use a disposable prepared-response fixture to compare preview text and master provenance against one new Pose request and its captured inputs. Check that a same-lock retry from a v1 request keeps the saved prompt and references, and that a finished v1 candidate can still be selected and locked through the normal rules. Check that the grouped path continues through the same compiler. Document the final angle policy, updated master path, quality results and any cases still needing review.
- **Acceptance** The shipping prompt is the measured revision. A representative new request reaches the Pose transport with the correct v2 text and ordered Dressing/Head references. Prior candidate production records remain usable. The final diff is scoped to prompt policy, its owner and supporting documentation.
- **Validation** Run the disposable Pose checks, `npm.cmd run test:e2e` and `git diff --check`. The maintained suite covers shared Character and Candidate Board behavior. The disposable checks cover the Pose-specific transport and saved-candidate gap recorded in [issue #343 validation](../../Docs/Testing.md#pose-draft-and-final-slot-alignment-issue-343). Record the actual results before archiving the plan.
- **Status** Partial. The preview route and 32-pair compiler checks pass. The live prepared-request, saved-v1 retry, and v1 selection/lock checks remain pending.

## Risks and alternatives

Allowing torso follow-through caused visible full-body rotation in the Test example. Remove body-motion permission entirely and anchor the full figure to image 1. Image 2 is a close-up head portrait, so state that it supplies angle and identity while image 1 supplies head scale and placement. Rear guidance that hides the entire face on every rear three-quarter view can erase useful contour cues. Use the individual head reference as the visibility authority. Adding exact-pair guidance alone would leave the conflicting master language in place and require the same fix for other outfits. If controlled trials reveal a defective published Head lock, report that input finding and keep source replacement out of this prompt change.

## Progress and decisions

- Planning inspected the Pose compiler, preview and proposal callers, render preparation, retry, canonical view order, Test deployment workflow, and the maintained test inventory at base `4004af0c`. Joe directed controlled render validation against Test Fashion Test without copying the universe.
- Used the 90-degree rule for all supported quarter-turn pairs and scoped rear cues to BACK plus both rear three-quarter targets. The visual sample prioritizes the four pairs in #341.
- Test releases `823ff98d89f498bdc2dac47abb16db7f60166ac7` and `aa1ad7b4365cd56285fde49769a1a0ab208c6c4d` each passed their independent 20-scenario release suite. Test serves `aa1ad7b4365cd56285fde49769a1a0ab208c6c4d`. The live Test prompt preview returned master revision v2 and verified lower-body anchors for all six planned pairs. The 32-pair disposable compiler matrix, changed-module Python compilation, and diff check pass. The matched-seed visual comparison and saved-v1 compatibility checks remain unperformed. Joe directed testing against the existing Test Fashion universe without copying it. Pose regeneration changes existing working candidate slots, so no render was submitted without an approved non-destructive comparison path.

## Final results

The original implementation is merged and deployed. Follow-up work now holds the full body fixed and anchors head proportions to the full-body input. The follow-up compiler matrix and approved E2E baseline pass. Test release validation passed 20/20 after one retry. The live Test preview verifies the updated prompt. Visual acceptance of newly generated results remains pending.
