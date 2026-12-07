# Ear-visibility-neutral Head Image Edit operations

Status: implementation ready for review; isolated image-quality acceptance blocked
Related issue: [Zet #163 - Head Image Ears](https://github.com/Joebok/Zet/issues/163)
Planning base: `b243f654` (`origin/main`, fetched 2026-12-07)
Branch: `codex/issue-163-head-ear-visibility`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-163/Zet`

## Goal

Remove the conflict between shared head-orientation instructions and authored
ear visibility, while retaining reliable anatomical left/right and rear
three-quarter orientation. Keep this a shared prompt-wording change. No
character-template migration, per-character exception, visibility parser, UI
control, compiler branch, dependency, or maintained-test expansion is needed.

Joe requested planning only. Approval of this plan is required before implementation.

## Current behavior and evidence

- [Head operation Markdown](../../Config/Prompt_Templates/head_image_edit_operations.md)
  is the authoritative shared owner. Both front three-quarter instructions name
  the near cheek and ear. Both rear three-quarter instructions locate the near
  ear on screen and explicitly reproject attached ears. The file already states
  that character-specific visibility and anatomy belong in character sections.
- [compile_head_image_edit_job](../../Scripts/Run_Head_Image_Edit_Jobs.py) selects
  `HEAD_EDIT_OPERATION_<view>`, substitutes it into the static template, and
  records its original section and source lines. Operation prose is included in
  both generation and analysis prompts. Rear operations also contain analysis-only
  `ZET:PROMPT_PACKET` declarations for the selected FRONT reference.
- [head_image_edit_v2.md](../../Config/Prompt_Templates/head_image_edit_v2.md)
  already preserves intentional hair occlusion and forbids exposing hidden
  features. Its framing requirement applies to **exposed** ear tips; it does not
  require ears to be visible. Retain this existing shared policy.
- [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py)
  calls this compiler for current Asset Container generation.
  [CharacterContainerTextPreviewService](../../zet/services/character_container_text_preview_service.py)
  uses the same compiler for non-renderable previews. The legacy local Head Edit
  adapter also reuses it. Change the shared Markdown, not individual callers.
- The live Syn Adult master was inspected read-only. Its current canonical
  `HEAD_EDIT_DESCRIPTION` contains
  `* [pl,pr,br,bl,b] Ears are covered by hair. Ears are not visible.`
  This confirms a shared-operation conflict, rather than missing view conditioning.
- A disposable copy of that unchanged master compiled all eight views for
  generation and analysis with declared inputs and `text_preview=True`: 16/16
  compiles passed. Both rear three-quarter views contain the hidden-ear rule
  alongside ear-based orientation in both prompt variants. Source bytes were
  SHA-256 checked unchanged. Evidence: ignored
  `test-results/issue-163/baseline.json` and adjacent prompt/source-map artifacts.
  These are non-renderable compiler checks, not image-quality evidence.

## Desired behavior and proposed wording

Use the anatomical **side of the head**, rather than an ear, as the orientation
anchor. Keep whole-head reprojection and explicitly retain authored visibility.
Do not make visibility conditional on detecting words in the character template.

Proposed replacement operation bodies:

| Section suffix | Complete proposed text |
| --- | --- |
| `FRONT_LEFT_3_4` | Edit Image 1 to show the same head from its anatomical left side in front three-quarter view, approximately 45 degrees from front. The nose points screen-left; the anatomical-left side of the head is nearest the camera on screen-right. |
| `FRONT_RIGHT_3_4` | Edit Image 1 to show the same head from its anatomical right side in front three-quarter view, approximately 45 degrees from front. The nose points screen-right; the anatomical-right side of the head is nearest the camera on screen-left. |
| `BACK_LEFT_3_4` | Edit Image 1 to show the same head from behind and on its anatomical left side, a rear-left three-quarter view approximately 135 degrees from front. The back of the head is the dominant surface; the near anatomical-left side of the head is on screen-left. Reproject the entire head, hairstyle and attached features together, preserving authored visibility and natural hair occlusion. |
| `BACK_RIGHT_3_4` | Edit Image 1 to show the same head from behind and on its anatomical right side, a rear-right three-quarter view approximately 135 degrees from front. The back of the head is the dominant surface; the near anatomical-right side of the head is on screen-right. Reproject the entire head, hairstyle and attached features together, preserving authored visibility and natural hair occlusion. |

Acceptance:

- None of these four shared operations implies that an ear must be exposed.
- Anatomical sides, screen directions, 45/135-degree targets, and Image 1 binding
  remain explicit. Rear views emphasize the back of the head rather than drifting
  toward a front three-quarter portrait.
- Authored hidden-ear and visible-ear descriptions both survive unchanged in
  generation and analysis prompts for the applicable views.
- FRONT, both profiles, BACK, FRONT_SOURCE and FRONT_PHASE_CHANGE operation
  bodies remain byte-for-byte unchanged. Markers and prompt-packet JSON remain
  unchanged in every operation.
- New requests receive the revised prose. Saved candidate prompts, queued jobs,
  retries, selected/locked images and publication eligibility retain their existing
  production records and behavior.

## Impact, ownership and constraints

Implementation edits belong in the operation Markdown. Update the existing Head
Edit section of [Prompts](../../Docs/COMPONENTS/PROMPTS.md) with the orientation/
visibility ownership rule and [Testing](../../Docs/Testing.md) with observed
verification. The code map, data model, architecture and invariants were considered:
no responsibility, interface, schema, storage or invariant changes are proposed,
so no changes to those documents or new ADR are needed.

Preserve operation source mapping, analysis-only reference declarations, reference
order, universe ownership and frozen-request behavior. Do not edit live/test
masters, retry records or captured prompts. Any real image checks use only the
documented isolated [Dev environment](../../Docs/DEV_ENVIRONMENT.md) through
AI_Proxy; disable downtime rendering and scheduled exports there. No deployment
or live/test rendering is authorized by plan approval.

## Implementation packets

### WP1 - Revise shared orientation prose

- Dependencies: Joe approves this plan.
- Files/interfaces: `Config/Prompt_Templates/head_image_edit_operations.md` only;
  existing `HEAD_EDIT_OPERATION_*` section names are unchanged.
- Work: replace the four bodies above. Keep all other bodies, section controls and
  reference metadata intact. Leave compiler guidance and the shared final wrapper
  unchanged because they already protect natural occlusion.
- Acceptance: exact scoped diff; symmetric left/right phrasing; no ear-dependent
  landmark or forced visibility. Camera and whole-head reprojection remain clear.
- Validation: `git diff --check`; inspect the complete operation-file diff and
  parse it with the existing `load_template_sections_with_sources` function.
- Status: complete. The four shared operation bodies were revised; their section
  markers and prompt-packet declarations were preserved.

### WP2 - Verify compiled behavior, render acceptance and document results

- Dependencies: WP1.
- Files/interfaces: ignored disposable checks/artifacts under
  `test-results/issue-163/`; `Docs/COMPONENTS/PROMPTS.md`, `Docs/Testing.md`, and
  this plan. No permanent test changes.
- Work: created a disposable check using the existing compiler and an explicit
  development fixture config via `ZET_CONFIG_PATH`. Use a private Syn copy and
  a private authored visible-ear fixture. Compile all eight views for generation
  and analysis. Compare authored visibility and reference ordering, confirm
  operation provenance and retained packet declarations, and ensure controls
  do not leak into emitted prompts. Compare untouched operation bodies and metadata
  against the planning base. Check one representative completed candidate remains
  unchanged and selectable/lockable under existing publication rules.
- Acceptance: 16/16 baseline non-renderable fixture compiles passed before the
  wording change. The targeted E2E and full approved baseline passed after the
  change. A second 32-case visibility assertion did not pass because the test
  assumption that the selected text appears verbatim in every compiled view was
  false; that probe did not finish. Inspect its saved prompt fragments or
  conditioning behavior and rerun a corrected disposable check before claiming
  the proposed all-view visibility assertion. The representative existing S2,
  source-consumption and upstream-image assertions passed; no new freshness gate
  or persistent behavior was added.
- Visual acceptance: stage read-only source copies into isolated Dev, then render
  one candidate for each rear three-quarter side with Syn's hidden-ear description
  and with an existing visible-ear character, four outputs total. Inspect rear
  orientation, anatomical side, coherent head/hair attachments, and authored ear
  visibility. Use normal generation through AI_Proxy, never downtime admission.
  Record inputs, prompts and observed output, including any remaining model failure.
  This remains blocked: Dev staging succeeded and the isolated Zet/AI_Proxy
  session launched, but candidate preparation failed with `Render profile is
  unavailable: comfyui-qwen-head-image-edit-v1`. No image was rendered or
  visually assessed. ComfyUI/profile configuration is shared AI_Proxy state,
  outside this issue's authorization. Do not change it; Joe must restore/approve
  the required profile or decide whether to accept a text-only handoff. Refine the same operation prose if needed and rerun affected checks; material
  changes in approach require review. Deterministic checks alone cannot establish
  image quality, and four samples cannot establish universal model reliability.
- Validation commands: run the disposable Python 3 check; run
  `npm.cmd run test:e2e -- tests/e2e/workflow-character-upstream-images.spec.mjs`
  for the existing upstream-source task, then `npm.cmd run test:e2e` and
  `git diff --check` before delivery. Keep E2E runs serial across worktrees.
- Documentation: record actual results and limitations, complete this plan and move
  it to `plans/completed/` only when acceptance is met. Follow the normal issue
  delivery workflow. Test deployment is not required unless Joe requests it.
- Status: partial. Targeted upstream-image E2E passed (1/1); approved fast
  baseline passed (20/20 in 2.4 minutes); `git diff --check` passed. Real-image
  acceptance remains blocked as recorded above; corrected 32-case probe remains
  to be rerun.

## Validation coverage and alternatives

The maintained upstream-image scenario verifies captured published Head FRONT
inputs and phase-change behavior. S2 verifies downstream Assembly/Dressing and
publication. Neither asserts rear-view ear visibility or real model orientation;
the disposable compile checks and isolated Dev samples address those gaps without
adding permanent scenarios. No permanent tests or dependencies are requested.

Deleting only the rear ear sentence would remove a conflict but weaken orientation
and leave the same ear landmark in front three-quarter instructions. Adding
"if visible" would retain ears as an emphasized landmark. The proposed head-side
wording preserves geometry without making any feature's exposure the goal.
Character-specific toggles or compiler heuristics would duplicate the authored
visibility policy and are unnecessary for this issue.

## Progress and decisions

- 2026-12-07: issue and all comments inspected; no comments or competing issue-163
  claim found. Created and attached the isolated issue branch from fetched main.
- The start Action succeeded and saved board values were read back as Status
  `In Progress`, Horizon `Now`, Attention `None`.
- Inspected code, relevant prompt/local-character documentation, invariants and
  maintained upstream assertions. Confirmed the live Syn rule read-only.
- Initial disposable compilation was stopped by the worker's production-config
  guard. Repeated with an explicit temporary development config; all 16 baseline
  compiles passed without loading the production config or starting a server.
- Joe approved implementation. WP1 complete. Targeted scenario and approved E2E
  baseline passed. Dev session staged and launched, but the configured image
  profile was unavailable through the authorized AI_Proxy path.
- One disposable visibility assertion failed on an unverified expectation about
  per-view conditioning. Inspect its retained output and correct the probe before
  using it as evidence; no product failure was established by that assertion.
- The E2E helper installed pinned npm dependencies in the issue worktree as part
  of its approved setup. No dependency manifests changed.

## Final results

WP1 is implemented and the branch is ready for review. Prompt-provenance and
corrected all-view visibility checks, plus real image-quality acceptance, remain
unfinished. The image-render blocker requires Joe's decision on the shared
AI_Proxy profile. Keep this plan active until those checks are resolved or Joe
accepts the documented limitation.
