# Distinguish Costume Wizard resume drafts
Status: complete
Related issue/specification: [Zet/189](https://github.com/Joebok/Zet/issues/189)

## Goal

Make every resumable Costume Wizard draft distinguishable in the **Resume a
draft** picker so a user can select the intended session, including when two
drafts share the same name and status. Preserve the existing session identity
and resume behavior. Do not merge, hide, or delete legitimate duplicate drafts.

## Current behavior

- The recorded run completed a private FRONT test render, then stopped because
  two options both appeared as `Croptop · TEST_READY`. The selector helper could
  not choose either option and a fresh accessibility snapshot showed no other
  distinguishing text. The report records no provider error.
- `CostumeWizardService.list_sessions` returns every non-accepted,
  non-abandoned session for the selected character and phase, sorted by most
  recently updated. Each returned session has its unique `session_id`,
  `created_at`, `updated_at`, name, and status. The public session projection
  retains these fields.
- `loadCostumeWizardSessions` in `zet/web/static/zet.js` currently labels each
  option only with `name · status`, while storing `session_id` as its option
  value. `resumeCostumeWizard` fetches by that selected ID. The defect is the
  non-unique visible label, not an ambiguous server lookup or a provider failure.
- The existing approved E2E scenario in
  `tests/e2e/workflow-costume-wizard.spec.mjs` covers one private test and
  acceptance. It does not cover resuming among same-name, same-status drafts.

## Desired behavior

- Every resumable option exposes enough saved-session identity to distinguish
  same-name, same-status drafts at a glance. Show the saved creation time and a
  short stable suffix from the session ID alongside the existing name and
  status; retain the full session ID as the option value.
- A missing or malformed creation time still leaves a stable ID discriminator.
- Selecting an option resumes exactly the session represented by that option.
  Duplicate drafts remain independently available.

## Impact analysis

- `zet/web/static/zet.js`: format the option label from existing session fields;
  keep selected values and the resume request unchanged.
- `zet/services/costume_wizard_service.py`: expected to need no change because
  the list response already exposes `created_at` and `session_id`. Revisit only
  if inspection during implementation contradicts this.
- `zet/web/app.py`: no route contract change expected.
- `tests/e2e/workflow-costume-wizard.spec.mjs`: existing scenario is the closest
  maintained workflow check, but does not presently cover duplicate options.
- Knowledge owner: update the Costume Wizard section of `Docs/CODE_MAP.md` and
  the operator resume guidance in `Docs/COSTUME_WIZARD_GUIDE.md` only if the
  visible resume behavior or instructions warrant a durable documentation
  change.

## Invariants and constraints

- Preserve universe, character, and phase scoping in the existing list route.
- Preserve the `session_id` option value and exact-session GET on Resume.
- Keep duplicate drafts visible; do not infer that equal names mean duplicate
  data that can be removed or deduplicated.
- Do not change AI, rendering, costume acceptance, or Costume Dressing behavior.
- Permanent test additions or material expansion of the maintained E2E scenario
  require Joe's explicit approval. Use disposable checks for the duplicate
  session case unless that approval is given.

## Implementation steps

### WP1 - Make resume labels distinguishable

- Dependencies: none.
- Files/interfaces: `zet/web/static/zet.js`; existing `/api/costume-wizard`
  response fields only.
- Work: add a small label formatter that includes the costume name, status,
  creation timestamp, and a short session ID suffix. Provide a stable fallback
  when the timestamp is absent or invalid. Preserve ordering, option values,
  and the exact-session resume request.
- Acceptance: two sessions with equal name and status produce visibly distinct
  option labels; choosing each option requests and loads its own session ID.
- Validation: run the existing Costume Wizard E2E scenario and a disposable
  browser/API check with two same-name, same-status sessions. Do not add a
  maintained test without separate approval.
- Status: complete.

### WP2 - Record the changed resume guidance if needed

- Dependencies: WP1.
- Files/interfaces: `Docs/CODE_MAP.md` and/or
  `Docs/COSTUME_WIZARD_GUIDE.md`, only if the final behavior changes their
  maintained ownership or operator instructions.
- Work: update the primary owning documentation concisely and avoid duplicating
  implementation details.
- Acceptance: affected guidance accurately describes selecting among drafts.
- Validation: review documentation diff and links.
- Status: complete.

## Validation

- Existing approved check: `npm run test:e2e -- workflow-costume-wizard.spec.mjs`.
- Disposable regression: create or fixture two resumable sessions with the same
  name/status, verify their labels differ, select each, and verify the loaded
  session ID matches the option value.
- Final review: `git diff --check` and inspect the scoped diff. Record exact
  commands and outcomes during implementation.

## Risks and alternatives

- Short session ID suffixes make otherwise identical drafts scannable without
  exposing a full opaque ID. If implementation evidence shows suffix collisions
  in a single picker, extend only the colliding suffixes until labels are unique.
- Timestamp-only labels were rejected because sessions may be created within
  the same second; ID-only labels are less useful to scan.

## Progress and decisions

- 2026-12-08: issue report and source paths inspected. Cause is the picker label
  omitting identity fields that the API already returns.
- 2026-12-08: the picker now includes creation time and an ID suffix, extending
  suffixes only for collisions. Option values and resume requests still use the
  full session ID. The operator guide and code map now describe the visible
  distinction.

## Final results

Implemented in `zet/web/static/zet.js`; updated `Docs/CODE_MAP.md` and
`Docs/COSTUME_WIZARD_GUIDE.md`. No permanent test scenario or dependency was
added. A disposable Playwright scenario with two same-name, same-status sessions
passed, including selection and exact-ID resume, and was removed afterward.

Validation observed:

- `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs`: passed (1).
- Disposable `workflow-costume-wizard-resume-disposable.spec.mjs`: passed (1);
  the file was removed after the check.
- `npm.cmd run test:e2e`: passed all 20 scenarios on the final run (2.4 min).
  A prior full run passed 19/20; Character Management then passed in isolation
  after a transient Windows file-lock error. The final full run logged one
  non-failing fixture workflow-resume `PermissionError` and still passed all
  scenarios.
- `node --check zet/web/static/zet.js` and `git diff --check`: passed.
