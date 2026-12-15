# Make template improvement report what actually happened

Status: complete

Related issue: [Zet #245](https://github.com/Joebok/Zet/issues/245)

## Goal

When someone asks Zet to improve a template, show whether it found edits they can review, found no edits, could not produce usable edits, or saved the edits they approved. Give them a way to continue the same task when there is nothing they can accept.

## What happens today

The [report and screenshot](https://github.com/Joebok/Zet/issues/245) show the Green and Blue fit with `REVIEW_READY`, a claim that a fuchsia spaceship logo was added, no correction rows, and disabled Preview. Analyze is visible, but the direction is blank and the dialog gives no explanation or recovery action.

`CharacterContainerTemplateService._review_job` stores the model's summary and usually marks the result `REVIEW_READY` even when validation leaves zero findings. The Fitting Room shows that summary and omits the rejection reasons already shown by Character Asset Containers. The screenshot cannot distinguish an empty model answer from all findings being rejected. Both paths can produce the reported state. Fitting Room also keeps polling when the proposal is still `PROPOSING` but its continuation has already stopped.

The shared service already freezes the request, validates each finding, compiles selected corrections in a preview, and checks source revisions before writing. It records `ACCEPTED` after a successful save. The public result and the two review screens need to reflect those boundaries.

## Proposed behavior

| What Zet verifies | What the user sees and can do |
| --- | --- |
| At least one correction passed validation | Review and preview the available changes. Show how many corrections were rejected and why, when applicable. |
| A valid blank-direction review found no edits | “No corrections suggested. No changes saved.” Review again with a direction if desired. |
| A directed review produced no edits, or every proposed edit failed validation | “No usable corrections were produced. No changes saved.” Show the reason Zet knows. Keep the direction and eligible image evidence available for another attempt. |
| Analysis or its continuation failed | Show the failure and a way to retry. Stop polling terminal work. Keep the storage pause resumable while the dialog is visible. |
| Preview produces a source change | Offer Save for that exact previewed selection. A changed selection requires another preview. A preview that produces no source change explains why Save is unavailable. |
| The save succeeds | Confirm that the selected edits were saved to this fit or to the governing masters, as appropriate. On failure or an uncertain response, display the error and let the user recover from the persisted result. |

Use Zet's observed proposal and save data for user-facing status. The model can explain individual findings, but its free-text summary never represents a write. A directed empty answer is neither proof the request was fulfilled nor proof it was impossible. Retry is user initiated, uses current source revisions, and keeps the original request available to edit. The retry must never save or promote edits automatically.

## Implementation packets

### WP1 - Derive the review outcome in the shared service

- **Dependencies** None.
- **Files and interfaces** [CharacterContainerTemplateService](../../zet/services/character_container_template_service.py), especially `_review_job`, `_public`, `_with_progress`, `decide` and `accept_review`. Review start, detail, latest, preview, and accept responses serve both [Fitting Room](../../zet/web/fitting_room_router.py) and [Character Asset Containers](../../zet/web/character_asset_container_router.py).
- **Work** Define the browser-facing outcome from findings, validation reasons, stored direction, terminal workflow state, and the recorded save result. Use the same interpretation for new and existing schema-v2 records so reopening a stuck review works without a migration. Preserve the legacy full-replacement proposal contract. Keep exact-text, ownership, revision and preview validation, including the existing partial-save retry behavior. Use the existing workflow state to distinguish terminal failure from storage pause. Keep model guidance consistent with proposing edits and preserve usable findings from a mixed result.
- **Acceptance and validation** Run a disposable Python 3 scenario with prepared answers for directed empty, undirected empty, all rejected, mixed, and valid findings. Check an old saved proposal through latest and detail, terminal versus paused continuation, and a preview followed by a successful save or rejected stale source. Assert source bytes and fit isolation.

### WP2 - Make recovery available in the review screens

- **Dependencies** WP1 response contract.
- **Files and interfaces** [fitting_room.js](../../zet/web/static/fitting_room.js), [character_asset_container.js](../../zet/web/static/character_asset_container.js), and the Fitting Room dialog markup if needed.
- **Work** Render the shared outcome and useful rejection details. Restore saved direction and eligible evidence when reopening a failed or empty review, without replacing text the user has already typed. If the saved evidence is unavailable, ask the user to choose evidence or template-only analysis. Refresh the scoped revision before retrying and retain the draft if refresh fails. Prevent an old poll or response from replacing a newer review, avoid duplicate browser submissions during a request, and bind Save to the last successful preview. After an uncertain save, reload the same proposal before offering another save.
- **Acceptance and validation** Run disposable Playwright checks against the fixture server and `node --check` on both controllers. Recreate the spaceship-logo screenshot using a prepared answer with the same summary and zero usable findings. Check the recovery message and restored inputs after reopening. Retry with a valid edit, verify Preview and Save, then reload to verify the private fit changed and Original did not. Exercise the shared Character Asset Container rendering and an interrupted status request.

### WP3 - Verify and record the change

- **Dependencies** WP1 and WP2.
- **Files** [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Code Map](../../Docs/CODE_MAP.md) if entry points change, and this plan.
- **Acceptance and validation** Run `npm run test:e2e` and `git diff --check` with the approved isolated baseline. Its character-to-costume scenario provides adjacent container regression coverage. The disposable checks cover the empty-review and retry paths that the maintained suite does not exercise. Record results and archive the plan once the implementation is validated.

## Boundaries and current evidence

Planning inspected the issue screenshot and traced the shared service, routes and both browser consumers. The stored proposal for the reported fit was not inspected, so the exact empty-result cause remains unverified. Implementation validation uses prepared responses and disposable storage. Keep private-fit saves separate from explicit promotion to Original. Existing rendered candidates, their captured prompts, and the live library are outside this change.

## Final results

The shared public response now derives its summary from the recorded outcome. Both screens show usable corrections and recovery information, and the Fitting Room restores the direction and eligible evidence. Save failures offer a reload of the same review. A changed selection requires another preview before saving.

The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios. Disposable Playwright checks passed for an empty directed review, interrupted polling, retry and preview, shared rejection display, and saving a private fit while preserving Original. Direct Python outcome checks, both JavaScript syntax checks and `git diff --check` passed. The disposable checks used prepared responses and isolated storage. The reported live proposal and live model output remain unverified.
