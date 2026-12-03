# Candidate Board status messaging
Status: complete
Related specification: [UI style guide](../../Docs/UI_STYLE_GUIDE.md#every-action-has-a-visible-lifecycle)

## Goal and current behavior
Prompt submission currently returns generic success before the asynchronous job
finishes. The shared board displays that result beside independent job/readiness
messages and disabled-button hints. Render submissions have the same premature
completion wording. Existing UI guidance already requires local acknowledgement,
persistent progress and confirmed outcomes.

## Impact and constraints
Browser presentation only: shared Candidate Board, Narrative, Image Generation,
Minor Character adapters, shared operation-status rendering, shared CSS and
Candidate Board docs. Character uses the changed shared component without an
adapter change.
No storage, backend admission, queue ownership, prompt inputs or polling cadence
changes. No permanent tests, dependencies, live AI calls or normal-library writes.

## Implementation packets
### WP1 - Shared status presentation
- Dependencies: none.
- Files: `candidate_board_component.js`, `candidate_board.css`, `operation_status.js`.
- Work: one prompt feedback region, lifecycle precedence and consistent styling;
  track accepted render candidates through their existing model updates.
- Acceptance: immediate submission acknowledgement, waiting until actual result,
  persistent failure, no simultaneous stale completion or duplicated busy hints.
- Validation: JavaScript syntax and disposable isolated browser checks.
- Status: complete.

### WP2 - Workflow lifecycle projections
- Dependencies: WP1.
- Files: `narrative_candidate_board.js`, `narrative.js`, `image_generation.js`,
  `minor_characters.js`; inspect Character's existing adapter contract.
- Work: project actual prompt job state; return queued acknowledgements for async
  actions; keep saved prompt metadata outside the live progress message.
- Acceptance: Narrative and Image Generation waiting/success/failure reflect their
  jobs; Minor Character uses the same shared presentation; renders never report
  complete on admission.
- Validation: existing approved fast E2E scenarios and disposable lifecycle checks.
- Status: complete.

### WP3 - Documentation and final review
- Dependencies: WP1 and WP2.
- Files: `Docs/COMPONENTS/CANDIDATE_BOARD.md`, this plan.
- Work: document lifecycle projection/precedence, record observed validation,
  review final diff and archive plan.
- Acceptance: affected contract documented with validation limits.
- Validation: `git diff --check` and final diff inspection.
- Status: complete.

## Validation and risks
Use the existing isolated E2E suite. Disposable browser checks must cover slow
admission, waiting, terminal success/failure, unchanged polls, retry and navigation.
Readiness and saved-model information must not falsely imply that a pending
replacement is complete. Network failures retain existing unknown-outcome advice.

## Progress and decisions
- Reused the existing UI guide's info, success, warning and error treatments.
  No additional style policy or durable architecture decision was needed.
- Kept errors/unknown results local through polling, and avoided rewriting an
  unchanged live-region message on each update.
- Shared render admission now follows accepted results. Image Generation swaps
  its Draft assignment for a different upscale Final ID, so that adapter supplies
  the expected `renderResultId`; slot feedback follows only the matching result.
- No service construction, storage, queue protocol, prompt preparation,
  eligibility, model dispatch or polling cadence changed.

## Observed validation
- `npm.cmd run test:e2e`: all 20 approved scenarios passed (2.4 minutes).
- Focused Narrative, Character board-safety, Image Generation, reconstruction and
  Minor Character rerun: 5 scenarios passed (51.7 seconds).
- Final Character board-safety, Image Generation and reconstruction rerun after
  replacement-result handling: 3 scenarios passed (24.0 seconds).
- Disposable Chromium checks: 31 assertions passed for immediate submission,
  waiting, confirmed success/failure, repeat-poll announcements, request failure,
  retry, navigation fencing, render failure/completion, regeneration and
  upscale replacement IDs, plus actual Narrative adapter projections.
- Disposable Image Generation controller check passed slow admission, waiting,
  automatic rewrite application, terminal model error and retry using stubbed
  responses with actual page markup and controller/component modules.
- Waiting-state screenshot inspected with actual shared styles; feedback is one
  blue local message with saved-model details in a disclosure.
- JavaScript syntax and `git diff --check` passed during implementation.
- Initial disposable harness failures were corrected: Unicode module encoding
  and localhost secure-context requirements for `crypto.randomUUID`.

## Validation limits
No permanent tests or dependencies were added. No live inference/render services,
normal-library data, external writes or deployment were used. Approved E2E
scenarios cover surrounding workflows; prompt-status permutations were checked
with disposable browser fixtures.

## Final results
Shared Candidate Board controls show a single prompt lifecycle and track render
acknowledgements through actual candidate completion. Narrative, Image Generation
and Minor Character project their saved prompt-job outcomes. Saved-model details
are separate from progress, and repeated disabled-button wait text is suppressed.
The owning Candidate Board contract was updated. Final syntax, whitespace and
diff review passed; changes are limited to the named browser files and docs.
