# Finish and accept Zet assistance

Active | [#177](https://github.com/Joebok/Zet/issues/177) | 2026-12-11 | Awaiting Joe's approval

## Outcome and evidence

On fetched main 78754400, #178 through #186 are closed and PRs #218 and
#219 are merged. The original issue body describes kickoff. Use the
[master roadmap](zet-assistance-roadmap.md) for delivery history and the
[worked example](../../Docs/STORY_WIZARD_GUIDE.md#worked-example---the-last-ferry)
as the acceptance script. A successful author can return to one saved draft,
publish once, revise one interaction and explain a result without losing
earlier work. The individual milestone runs have yet to demonstrate this
whole journey on one build.

Retain the existing service boundaries. Shared preparation and Ask resolve
selected evidence. Studies own reusable material, continuity owns ordered
facts, the wizard owns proposals and publication receipts, and Narrative owns
published work. Revisions and diagnostics must respect that handoff. Keep
existing formats, roles, queues and storage. No new dependencies, migrations,
automatic renders, permanent tests or product expansion.

## Luna packets

All pending. Run serially. Record commit, isolated universe, actions, expected
and observed results, evidence and open defects per packet here. Fix reproducible
contract violations at their owner and rerun the failed path and adjacent handoff.
Stop for a decision on changed product intent or substantial extra work.

### 1. Bind wizard actions to the displayed draft (M6, independent)

In zet/web/static/narrative.js the resolve handler fetches the latest attempt
and revision just before sending the decision. A stale tab can therefore
authorize a replacement proposal. Context preview also saves sources against
a freshly fetched revision. Reproduce with disposable responses in two tabs.
Submit the displayed identity through the existing revision and attempt checks
in zet/services/narrative_story_wizard_service.py. Audit answer, retry, cancel
and preview for the same mismatch. Preserve unsaved text and explain reload
on conflict. Check that the current tab can still resolve and resume.

Validate with `Get-Content zet/web/static/narrative.js -Raw | node --input-type=module --check`
and the two-tab check. Replace A with
B in tab two, accept A in tab one and verify B remains pending and unchanged.

### 2. Verify the authoring context (M1-M5, independent)

Follow steps 1-5 in an isolated dev universe per [dev setup](../../Docs/DEV_ENVIRONMENT.md).
Trace narrative_studies.js through narrative_study_service.py,
narrative_study_assistance_service.py and ask_context_service.py under
zet/web/static and zet/services. Inspect the prepared request and saved study
before and after Ask, rejection and selective apply. Hold a disposable reply
while switching universes. No cross-universe answer, unselected field, private
note or visual template change may appear. Confirm the second study works
without an image. Validate via browser and captured /api/narrative requests
with disposable provider responses. Record transport separately from prose quality.

### 3. Complete and publish one draft (M6-M7, after 1 and 2)

Run steps 6-11 through narrative.js and story_wizard_publication.js. Inspect
narrative_story_wizard_service.py, narrative_storyboard_import_service.py and
narrative_continuity_service.py if results diverge. Reject one proposal, resume
after reload, accept two developed scenes and validate. Preview the downloaded
v1 file through Import storyboard without committing. Expect matching visual
order and no study or continuity payload. Save explicit links and the fog fact.
Change a chosen source in a dev copy and verify review is required again.
Interrupt publication once and resume. Check one destination, correct links,
no queued renders and a frozen draft. Inspect scene-scoped context at both
positions for the fact's first appearance. Compare against broad story context.
Validate by comparing browser, API receipt and reopened NarrativeStories records.

### 4. Review changes against finished evidence (M8-M9, after 3)

Run steps 12-13 through narrative_revision.js, narrative_candidate_board.js,
narrative_revision_service.py and narrative_diagnostic_service.py. Use a
disposable completed candidate with known ordered inputs. Record SHA-256 of
the output and input copies, saved prompt, selection and unaffected scene.
Reject one proposal, then preview and apply the narrow edit. Reopen and compare
those records and the wizard receipt. Inspect Explain prompt and Explain image
requests, including attachment order where available. Confirm captured evidence
survives edits, missing evidence is identified and diagnosis writes no creative
data. Validate with browser network capture and `Get-FileHash -Algorithm SHA256`
before and after. A changed current source must leave the completed image usable.

### 5. Regression and human review (after 4)

Run `npm run test:e2e` serially under ZET_WORKER_MODE=1 and `git diff --check`.
[Testing](../../Docs/Testing.md) owns the 20 approved scenarios.
tests/e2e/fast.spec.mjs checks dashboard persistence, prompt/render/retry,
assembly and shared queue behavior. workflow-narrative-finishing.spec.mjs
checks downstream lettering. These do not establish review identity, proposal
quality, continuity cutoff or diagnostic fidelity. Use the disposable checks
above for those gaps. Keep the separate live Narrative check opt-in.

Review the final diff against the service boundaries and repeat the guide
from a fresh session. Show Joe the two scenes, accepted and rejected edits,
context excerpts and explanation alongside captured evidence. Ask whether
Mara's voice is recognizable, the reveal is timed correctly and the proposed
edit is understandable before Apply. Mark model quality unverified with
simulated replies. For requested Test acceptance, deploy only an explicitly
authorized committed candidate per [workflow](../../.github/CODEX_WORKFLOW.md)
and record Joe's outcome before final PR delivery.

Block sign-off for data loss, leaked context, stale writes, duplicate stories,
changed production evidence, failed regression or an incomplete required journey.
Record lesser usability findings separately. Update the guide and affected
component docs, reconcile the roadmap and archive both plans together only
after acceptance. Leave merge, deployment and manual board stages to Joe.

## Progress and results

2026-12-11 - Planning only. Reviewed milestone status, service guards, browser
handlers and existing test scope. The stale-tab risk comes from source inspection.
No runtime reproduction, implementation, inference or finished-product sign-off yet.
