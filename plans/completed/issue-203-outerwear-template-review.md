# Preserve outerwear scope throughout template improvement

Status: implementation complete; draft PR ready for review
Related issue: [Zet #203](https://github.com/Joebok/Zet/issues/203)
Planning date: 2026-12-10
Branch: `codex/issue-203-outerwear-template-review`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-203/Zet`
Inspected base: `063f18a5` from fetched `origin/main`

## Goal

Allow Template Improvement on a Costume Dressing combination to analyze a
finished candidate and its captured inputs, review suggestions, and explicitly
save accepted changes to the correct governing masters. Preserve the combination
identity throughout the existing workflow.

Joe's report is the acceptance input: Syn / Adult / Space,
Crop_Top_and_Skirt + Space_Coat, finished candidate in Slot 4, and the persistent
"The container changed. Refresh before analyzing templates" error after either
dashboard or browser refresh. The report does not specify the candidate's view;
retain that view when reproducing it rather than assuming FRONT.

This is a scoped transport fix. No new service, dependency, schema, migration,
maintained test scenario, polling, or changes to revision/evidence policy are
needed. Do not repair or rewrite saved creative data as part of this issue.

## Current behavior and diagnosis

- `zet/web/static/character_asset_container.js` includes `outerwear` in its shared
  query builder. Analyze submits the displayed container revision, candidate ID,
  view, selected sources, direction, and model.
- `CharacterAssetContainerService._scope` and the existing container identity
  helpers distinguish base-only Dressing from each base/outerwear combination.
  Revisions and boards belong to those separate containers.
- `zet/web/character_asset_container_router.py` parses `outerwear` but drops it in
  six service calls across five endpoints:

  | Endpoint | Service calls missing `outerwear=outerwear` |
  | --- | --- |
  | POST `template-reviews` | `start_review` |
  | PUT `template-proposals/{id}/decisions` | `decide` |
  | POST `template-proposals` | legacy `propose` |
  | GET `template-proposals` | `latest` |
  | POST `template-proposals/{id}/accept` | `accept_review` and legacy `accept` |

- Individual proposal GET, the acceptance pre-read, template-source GET, and
  governing-template GET already forward outerwear. Preserve that consistency.
- `CharacterContainerTemplateService` already accepts outerwear for all affected
  operations. Its scope selects storage, governing sources, candidate ownership,
  previews, and confirmed master publication. `_sources` already chooses
  Character.md and the outerwear master for a combination. Existing text and
  production preview compilers already consume the combined scope.
- `start_review` therefore checks a combination's displayed revision against a
  base-only container revision. A refresh repeats the same mismatch. If revisions
  happen to match, later source or candidate checks can fail instead. Proposal
  reload, decisions, and acceptance would remain broken after fixing only Analyze.
- A disposable Python 3 probe executed the actual extracted route body with a
  service spy: a combination revision of 7 and base revision of 2 returned the
  exact reported HTTP 409, with no outerwear forwarded. AST inspection confirmed
  all six omitted calls and the correctly scoped detail calls. This establishes
  the transport defect; it is not a reproduction against Joe's saved Slot 4.

## Desired behavior and acceptance

1. After loading a combined Dressing container, Analyze accepts its current
   revision and finished Slot 4 candidate in the selected view. The proposal's
   scope, container ID, candidate request, and evidence belong to that combination.
2. Current-masters analysis uses the same combined scope. The source selector
   continues to offer Character.md and the governing outerwear master.
3. Proposal polling, latest/reload, selected findings, prompt previews, and
   explicit acceptance all resolve the same proposal and combination.
4. A disposable accepted outerwear correction changes the intended outerwear
   master only, leaving the base costume and other unselected sources untouched.
   Outerwear is a shared master, so its existing cross-combination effect remains.
5. A genuinely stale revision still returns 409. A candidate/proposal from the
   base-only board or another combination is rejected, including when revisions
   coincide. Universe validation and explicit save confirmation remain enforced.
6. Base-only Dressing and the other supported template-review pipelines preserve
   their existing empty-outerwear behavior. Legacy proposal creation/acceptance
   remains callable with the same identity as its detail read.
7. Reviewing templates does not replace candidate images, select/deselect slots,
   change locks, or rewrite captured prompts/inputs.

## Impact analysis and architecture

- Production change owner: `zet/web/character_asset_container_router.py`, solely
  forwarding the existing optional keyword on the six calls above.
- Existing domain owners remain `CharacterContainerTemplateService`,
  `CharacterAssetContainerService`, `CharacterContainerTextPreviewService`, and
  `CharacterContainerPromptService`. Inspect them for validation; no implementation
  changes are expected there. Investigate any demonstrated downstream failure
  before deciding whether a small supporting correction is necessary.
- Browser contract and request/response formats remain unchanged. Reuse the
  current query builder and UI actions; no parallel context helper is warranted.
- Serialized records and paths retain existing combination identities. No
  migration or automatic recovery of unrelated old proposals is planned.
- Documentation owner: `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, in its Asset
  Container/template improvement or outerwear discussion. Record the corrected
  scope contract briefly. Update `Docs/CODE_MAP.md` only if ownership or significant
  entry points change; no such change is expected. No new ADR is needed for
  restoring an existing contract.
- Regression references: S2 in `tests/e2e/fast.spec.mjs` checks Assembly/Dressing
  generation and publication; `workflow-template-edit.spec.mjs` checks master
  saves and conflicts. Neither covers combined-outfit template-review transport.
  Use disposable checks for that gap, without expanding maintained scenarios.

## Invariants and constraints

- Follow `Docs/INVARIANTS.md`, the existing container identity contract, and
  ADR 0045. Keep revision, universe, candidate membership/ownership, frozen
  production evidence, source baseline, publication, and confirmation guards.
  Do not bypass the revision check or auto-retry against a different scope.
- Keep `ZET_WORKER_MODE=1`. Tests use isolated fixture storage, copied templates,
  prepared responses, and private queues. Production/Test data stays read-only;
  no live model call or deployment is required for implementation validation.
- Do not broaden captured-input validation or historical lineage policy here.
- Implementation followed Joe's explicit "Go go go" approval of the reviewable
  plan. Merge and deployment remain separately authorized actions.

## Implementation steps

### WP1 - Restore template-review transport identity

- Dependencies: Joe approved the plan with "Go go go".
- Files/interfaces: the five affected route handlers in
  `zet/web/character_asset_container_router.py`.
- Work: add `outerwear=outerwear` to all six existing service calls. Inspect every
  template-review/proposal route, preserving already-correct detail reads and
  both acceptance branches. Keep service policy and browser requests unchanged.
- Acceptance: all review lifecycle operations receive the same combination
  identity; omitted outerwear still resolves the ordinary container.
- Validation: Python 3 AST/syntax check and a disposable route spy covering all
  six calls, both acceptance schemas, and empty/nonempty outerwear.
- Status: complete. All affected routes forward outerwear, including both
  acceptance schemas.

### WP2 - Verify the actual scoped review lifecycle

- Dependencies: WP1.
- Files/interfaces: disposable files only under ignored `test-results/issue-203/`;
  existing isolated fixture setup and actual router/domain services.
- Work: prepare the fixture with
  `python3 -B -m zet.scripts.prepare_issue_workspace`; use its verified worktree
  interpreter for subsequent Python checks. Seed a base outfit and outerwear
  combination with different revisions and a finished candidate in Slot 4.
  Exercise the real HTTP boundary and services with prepared AI responses.
- Acceptance: every service call receives the same combination scope. Existing
  service-side revision and ownership guards remain in place. Full prepared
  candidate-to-save behavior and exact saved Syn Slot 4 acceptance remain
  unverified.
- Validation: disposable extracted-route invocation with a service spy covered
  all six call sites across current/legacy acceptance and nonempty/empty
  outerwear (20 route invocations passed). The reported differing-revision 409
  was reproduced before the fix and its call received no outerwear. After the
  fix, AST/source inspection confirms `start_review` receives the combination
  keyword; the actual service fixture lifecycle was not run. The prepared
  inspection fixture exists at the temp path printed by
  `zet.scripts.prepare_issue_workspace`.
- Status: complete with the noted runtime coverage limit.

### WP3 - Record the contract and complete regression validation

- Dependencies: WP2.
- Files/interfaces: `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, this plan, and the
  `plans/completed/issue-203-outerwear-template-review.md` archive.
- Work: document the scope contract and observed evidence, review the final diff
  for unrelated changes, and archive the plan only when implementation is done.
- Acceptance: disposable route checks and the approved twenty-scenario baseline
  pass; unchanged coverage limits are explicit in the handoff.
- Validation: `npm.cmd run test:e2e` and `git diff --check`, serial with other
  worktrees' checks. No permanent test addition or optional live check.
- Delivery after approved implementation: commit/push the scoped change, open a
  draft PR, and update workflow labels under the existing issue workflow. Do not
  merge or deploy. Report validation, remaining limitations, and the next decision.
- Status: complete.

## Risks and alternatives

- Fixing only Analyze leaves later actions pointed at base-only storage. Covering
  the complete existing lifecycle is the smallest coherent fix.
- Disabling revision fencing or refreshing repeatedly cannot correct a dropped
  identity field and would weaken concurrent-edit protection.
- Keep legacy schema dispatch intact. Do not convert or remove old proposal
  support to simplify this patch.
- The exact saved Syn candidate has not been inspected or reproduced. If its
  copied Dev fixture exposes another failure after scope forwarding, diagnose
  that concrete failure before expanding scope. Do not claim live acceptance
  from prepared fixtures. A Test deployment or production walkthrough is optional
  and requires separate authorization.

## Progress and observed validation

- 2026-12-10: read issue #203 (no comments at pickup), applied `in-progress`,
  fetched main, and checked retained worker ownership. The retained helper claim
  belongs to issue #156; it was not changed or bypassed for #203.
- Created and attached the issue worktree from `063f18a5`; verified its root and
  branch before the first plan write. Primary checkout remains unchanged.
- Inspected authoritative routes, browser calls, service scope/source/preview/save
  code, relevant documents, and approved test purposes.
- Disposable extracted-route probe reproduced the exact 409 using distinct
  simulated revisions. No Zet app, library, provider, or queue was opened by it.
- Implemented the six missing keyword forwards in
  `zet/web/character_asset_container_router.py` and updated the outerwear
  workflow contract in `Docs/COMPONENTS/LOCAL_CHARACTERS.md`.
- The issue worktree `.venv` passed Python 3 AST parsing and compileall. The
  disposable route spy passed current and legacy acceptance routing with and
  without an outerwear value. `npm.cmd run test:e2e` passed all 20 approved
  scenarios in 2.5 minutes. `git diff --check` passed after the change.
- No permanent scenario, live model call, Test deployment, production data
  access, or exact saved Syn Slot 4 walkthrough was performed. Existing E2E does
  not cover combined-outfit template review; the route probe directly covers the
  changed boundary.

## Final results

Implementation and documentation are complete. The work is committed and pushed
on the issue branch, and a draft PR is ready for review. No merge or deployment
has occurred.
