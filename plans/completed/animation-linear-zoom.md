# Smooth linear animation zoom
Status: complete
Related specification: [Zoom targets](../../Docs/DECISIONS/0038-animation-zoom-target.md)

## Goal and current behavior
The HTML player's `renderShot` clamps target centers independently on every frame.
An off-center zoom crosses each axis's image boundary at a different time, causing
direction changes. Coordinate rounding is not the cause. Preview and HTML export
share this compiler. Existing center-mode tracks use a separate interpretation.

## Desired behavior and impact
Clamp each target keyframe to safe framing, then interpolate its rendered
translation and zoom together. Linear segments must follow straight paths, with
fractional positions, unchanged endpoint framing, attached lettering and no exposed
image edges. Preserve explicit easing, custom keyframe times and center-mode motion.
Only the compiler and its Narrative/ADR documentation need changes. Stored camera
coordinates, schemas, source images and API contracts remain unchanged.

## Implementation steps
### WP1 - Correct target interpolation
- Dependencies: none.
- Files: `zet/services/story_animation_html_compiler.py`.
- Work: reproduce with a disposable compiled-player browser check; interpolate
  clamped keyframe centers multiplied by zoom, rather than clamping each frame.
- Acceptance: linear zoom-in/out translations match endpoint interpolation;
  camera/text transforms agree and the fitted image stays covered.
- Validation: disposable Chromium checks under ignored `test-results/animation-zoom/`.
- Status: complete.

### WP2 - Verify and document
- Dependencies: WP1.
- Files: `Docs/COMPONENTS/NARRATIVE.md`, `Docs/DECISIONS/0038-animation-zoom-target.md`, this plan.
- Work: document endpoint framing; run the existing animation scenario, Python
  syntax and diff checks. No permanent tests, dependencies, live services or normal
  library writes are authorized or needed.
- Acceptance: existing persistence/export workflow passes and final diff is scoped.
- Validation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`; `git diff --check`.
- Status: complete.

## Risks and validation gaps
Existing target animations intentionally receive smoother intermediate framing;
their endpoints are retained. Check multi-keyframe easing and legacy center mode
with disposable cases because the existing scenario only covers center-mode export.

## Progress and final results
The disposable browser check reproduced nonlinear translation before the fix.
After the fix it passed 55,539 assertions over target and center modes, zoom-in/out,
edge/center targets, fractional viewport sizes, tiny zooms, empty/single/custom
tracks, easing, endpoint holds, fitted-image coverage and text/art transforms.
An initial harness error for the empty-track expectation was corrected before the
reproduction run. Documentation now describes keyframe clamping and interpolation.
The existing animation E2E passed (1 scenario, 8.5s) using the command above.
Python AST parsing and `git diff --check` passed; final diff review found only
the compiler, affected documentation and this plan. No permanent test scenario,
dependency, normal-library write, live model call or deployment was added.

## Final results
Target camera translation and scale now interpolate between safely clamped
keyframe poses, preserving endpoint framing, image coverage, text alignment and
explicit easing. Center-mode behavior and saved specifications are unchanged.
Browser math/render checks passed; the user's particular animation and physical
display pacing were not inspected. Existing exported HTML must be regenerated
to include the corrected player.
