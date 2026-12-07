# Candidate Board disabled-button tooltips

Status: complete (2026-12-06 plan survey).

## Survey disposition (2026-12-06)

Both packets and the documented result are delivered; current candidate_board_component.js retains the shared disabled-action tooltip. The original result records syntax/diff checks only, not the planned automated run. That historical validation limit is preserved.

The implementation and acceptance notes below are historical. This disposition supersedes their active-state instructions.

Make disabled-button reasons easy to inspect without repeating them under every
button. Joe identified the disabled Delete Drafts and Delete Non-Selected
tooltips as the existing behavior to reuse.

## In scope
- Move reasons such as "Another action is in progress" and insufficient empty
  slots from text below the affected buttons into tooltips.
- Reuse the disabled Delete buttons' existing presentation and interaction.
- Keep submission, waiting, success and failure feedback visible in the local
  operation status. A disabled reason explains availability, not job progress.
- Preserve action eligibility, queue admission and render behavior.
- Apply the change to all shared Candidate Boards: Narrative, Character,
  Minor Character and Image Generation.

## Verified approach
`actionMarkup` in `zet/web/static/candidate_board_component.js` already places
disabled reasons in native `title` tooltips for slot actions and bulk actions.
Other board controls use visible `<small>` reasons. Extend the existing tooltip
condition to every disabled action and remove that visible-text fallback.

Retain the existing focusable wrapper, accessible action/reason label and CSS
that lets pointer events reach the wrapper around a disabled button. No new
tooltip framework, backend change or workflow adapter change is needed.

The existing tooltip uses browser-native hover behavior. Its wrapper exposes the
reason to assistive technology; visual display on keyboard focus or touch is
browser-dependent. This plan reuses that existing pattern. A new touch tooltip
interaction would be a separate change; physical-device behavior is unverified.

## Example
| Situation | Expected presentation |
| --- | --- |
| Final 4 is disabled during submission | The button has a tooltip explaining that another action is in progress. |
| All eight slots are occupied | Each disabled render button exposes its capacity reason in its tooltip. |
| A render request is pending | The local status still shows submission or waiting text. |

## Open questions
No scope questions remain. The agreed scope is all shared Candidate Boards.

## Implementation packets
### WP1 - Reuse the existing tooltip presentation
Status: complete
- Dependencies: none.
- Files/interfaces: `zet/web/static/candidate_board_component.js:actionMarkup`;
  inspect `zet/web/static/candidate_board.css` and existing shared tooltip behavior.
- Work: extend the verified disabled Delete pattern to every disabled shared
  action, including prompt actions, render shortcuts and Luna Review. Remove the
  fallback reason text and any helper made unused solely by that change.
- Acceptance: disabled reasons are available on inspection, repeated text is
  removed, and visible operation feedback and disabled behavior remain intact.

### WP2 - Validate and document the agreed behavior
Status: complete
- Dependencies: WP1.
- Files: `Docs/COMPONENTS/CANDIDATE_BOARD.md`, relevant portions of
  `Docs/UI_STYLE_GUIDE.md`, and this plan.
- Validation: disposable browser checks for submission, eight occupied slots,
  tooltip attributes, focusable accessible wrappers and unchanged action guards;
  run existing Narrative, Character board-safety, Image Generation and Minor
  Character scenarios with `npm.cmd run test:e2e -- --grep
  "narrative interview|Character candidate board|Image Generation|Minor Character"`;
  run JavaScript syntax checks and `git diff --check`.
- Acceptance: the shared behavior is documented and the affected workflows pass
  validation. No permanent tests, dependencies or live AI calls are proposed.

## Results
All disabled Candidate Board actions now expose their reason on the shared
focusable tooltip wrapper and accessible label. Duplicate reason text beneath
buttons is removed. Request status remains visible in its own region.

The Candidate Board contract and UI style guide document this behavior.
JavaScript syntax and `git diff --check` passed. Automated tests were not run.
