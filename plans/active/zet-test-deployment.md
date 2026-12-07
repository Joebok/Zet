# Zet Test deployment
Status: active
Related issue/specification: none

## Goal
Provide a separately managed Zet release at 127.0.0.1:8082 using a dedicated library and machine state. Zet Test shares the single machine AI_Proxy process and queue with production under a separate subscriber. Zet_Tester must verify Test release identity before it launches an agent.

## Current behavior
Production releases are staged under Zet_Runtime/releases and run on 8081. Zet_Tester currently starts the development checkout with config.toml on 8081. Production and that config both select ZetTester. AI_Proxy runs against the production queue.

## Desired behavior
Update_Test.ps1 deploys merged origin/main, starts the last Test release, and stops only Test processes. Test config, data, state and AI_Proxy queue are isolated. Zet_Tester validates exact active release identity before a live run.

The original main-only source selection above is superseded by the
[branch-deployment follow-up](#branch-deployment-follow-up-2026-12-07).

## Implementation steps
### WP1 - Isolated Test data and config
- Dependencies: none.
- Files/interfaces: Runtime_Test/config.test.toml, Zet_Library_Test, Zet_Test.
- Work: Create an isolated library and machine state, seed a fresh ZetTester descriptor using existing style settings, and point Test at the shared production AI queue.
- Acceptance: resolved Test paths are disjoint from production paths and universe selection is ZetTester.
- Validation: load config with release Python and inspect effective paths without constructing ZetApp.
- Status: complete. Separate library, config and AI_Proxy storage were provisioned. Proxy subscriber validation passed.

### WP2 - Release updater
- Dependencies: WP1.
- Files/interfaces: Update_Test.ps1 and a standard-library Test release controller/launcher.
- Work: fetch and stage merged main, run the approved four-scenario release checks, validate library compatibility, start/stop verified processes on port 8082, atomically record active release only after health identity checks, and restore the prior release on startup failure.
- Acceptance: Deploy, Start and Stop operate only on Test and preserve production health identity.
- Validation: syntax checks and disposable first/repeat deploy, rollback and listener ownership checks.
- Status: in progress. Test is running on 8082 at revision 662a386a4d33e421d8afca7f1f0b691a3185ee0d. The approved release E2E suite passed (4/4). Startup failure/rollback was not induced.

### WP3 - Zet_Tester release identity
- Dependencies: WP2.
- Files/interfaces: Zet_Tester/run.mjs and tester.toml.
- Work: Read active-release.json and require revision, release config path, and selected universe to match before browser or agent startup. Do not start a development server in managed mode.
- Acceptance: configured Test accepted; production or unavailable/mismatched service rejected.
- Validation: existing character-RZ.md --validate.
- Status: in progress. The runner verifies release config path, revision, boot ID and selected universe before live work. Its existing case validation passed. Live Codex work was not started.

### WP4 - AI_Proxy and operational docs
- Dependencies: WP1, WP2.
- Files/interfaces: private proxy registry/runtime and Zet/Talker documentation.
- Work: Add the Test subscriber registration to the existing AI_Proxy registry, configure the Test release to use its subscriber ID, and document lifecycle, logs, and shared-backend live-run constraints.
- Acceptance: both subscribers validate through the same proxy process and receive answers under separate queue folders.
- Validation: AI_Proxy validate-subscriber and git diff --check.
- Status: in progress. The private registry and runtime are configured. `validate-subscriber zet` passed. Development documentation was added. The C: journal requirement was met while retaining the queue on D:.

## Validation
Run the four approved npm E2E scenarios during release staging. Run Zet_Tester character-RZ.md with --validate. Check health and config path on ports 8081 and 8082 and compare production revision and boot ID before and after.

## Risks and alternatives
Both proxy instances use the same Ollama and ComfyUI backends. Test live inference must be scheduled while production inference is idle.

## Progress and decisions
Latest merged origin/main is the selected release source. A dedicated updater is used to keep Test actions separate from production.

## Final results
The active Test release now lists only ZetTester. The one existing AI_Proxy process was restarted with its Test subscriber registration loaded. Zet now supports a configured subscriber ID, and Test config points to the shared production queue under `zet_test`; these latest Zet changes are in the working tree and still need a release. The two asks already in the former isolated Test queue remain there and should be resubmitted after Test is updated. `npm.cmd run test:e2e` passed all four approved scenarios; Tester `--validate`, both subscriber validations, and `git diff --check` passed. Production dashboard identity remained unchanged. Live Tester execution and deployment of the shared-queue Test config remain outstanding.


## Current survey checkpoint (2026-12-06)

Active: reconcile residual operational acceptance; initial rollout is delivered.

Development.md documents the shared-queue zet_test setup, later Test releases have exercised real Wizard/reconstruction work, and the read-only active-release record now identifies aa175c8a2f6a0897b0f2981fe7cbe47427c3ba46 on port 8082. October claims that Test is still on 662a386 or awaits its first shared-queue rollout are obsolete. Remaining packets: inspect retained evidence for startup-failure rollback and listener ownership rejection, validate any uncovered path with disposable processes, and determine the disposition of the two historical isolated-queue asks without resubmitting them. The active-release file is not a fresh health check; this survey did not start/stop/deploy Test or touch AI_Proxy configuration.

## Branch deployment follow-up (2026-12-07)

Status: implemented; deployment and live Test run not performed. The owning
[delivery workflow](../../.github/CODEX_WORKFLOW.md#branch-testing-before-pr-delivery)
defines acceptance ordering, branch freshness and authority.

### Architecture and constraints

`Update_Test.ps1` calls `zet.scripts.manage_test_release`; its `deploy` builds a
request for the same `zet.scripts.deploy_release.stage` used by online/offline
production. That shared stage currently fetches main unconditionally. Extend
this owner with explicit source selection rather than creating another release
stager. Test should default to the invoking worktree's committed HEAD, resolving
it once to a full SHA. It must also support an explicitly selected worktree or
commit without requiring a remote push. Reject uncommitted candidate changes
using the existing tracked-edit/config policy; clearly report excluded untracked
files so operators do not mistake them for deployed source. Stage a separate
immutable release and retain existing dependency, validation, compatibility,
process identity, health and rollback checks.

Production entry points must continue to select fetched `origin/main` and reject
branch overrides. Record source worktree/branch when available and the resolved
SHA in Test diagnostics and the active-release receipt. Existing health revision
and config identity must match that SHA and the Test runtime. No new persistence
owner, worker state, GitHub closing setting, proxy configuration or dependency
is needed. Fetch/divergence review belongs to candidate preparation; deployment
must not silently pull, merge or rebase the source worktree.

### WP5 - Shared release source selection and Test entry point
- Dependencies: existing WP2 staging; implementation authorization.
- Files/interfaces: `Update_Test.ps1`, `zet/scripts/manage_test_release.py`, shared `zet/scripts/deploy_release.py:stage`; inspect `zet/scripts/update_release.py` and `zet/services/deployment_service.py` production callers before extending the request contract.
- Work: choose and resolve the local committed Test candidate, materialize it through the shared staging owner, print/store exact source identity, and keep production main-only. Preserve Start/Stop behavior and Test config isolation. Document the actual CLI options once implemented.
- Acceptance: a local unpushed issue commit can be staged without a PR; running from its worktree selects that commit rather than main; candidate guards explain omitted/dirty content; production cannot select an issue branch; no source checkout or branch history is changed.
- Validation: disposable local Git repositories with divergent main/issue commits, dirty content and untracked files; focused source-selection and production-caller checks without starting Test/production or contacting live providers.
- Status: complete. Test accepts a local committed HEAD or selected revision/worktree. No live deployment performed.

### WP6 - Candidate receipt, acceptance and operator documentation
- Dependencies: WP5.
- Files/interfaces: Test active-release receipt and health checks in `manage_test_release.py`; `Docs/DEVELOPMENT.md`, `Docs/GitHub_Task_Workflow.md`, `.github/CODEX_WORKFLOW.md`, and this plan.
- Work: verify selected SHA/config/boot identity, retained logs and rollback; map any receipt additions to existing Zet_Tester consumers before changing them. Replace the documented tooling gap with verified commands and results.
- Acceptance: receipt and serving revision identify the selected candidate; wrong runtime/revision is rejected; failed startup retains/restores the prior Test release; production remains untouched. Any real Test deployment or provider check is separately authorized and recorded rather than implied by disposable checks.
- Validation: disposable process/health checks for candidate identity and rollback, the existing `npm run test:e2e` baseline and `git diff --check`; no new permanent tests. Use the current baseline in `Docs/Testing.md`, not the historical four-scenario count above.
- Status: complete. Operator and issue workflow docs now describe the local source selection and its limits. No live deployment performed.
