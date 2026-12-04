# Deployment FastAPI compatibility
Status: complete
Related issue/specification: none

## Goal and verified cause
Restore the latest managed dashboard and make the FastAPI version reproducible.
Release `a05f12c2a9f004f54e53a8d7fe56f90fb52e232c` installed FastAPI 0.165.1
and OpenTelemetry API 1.46.0 from unpinned requirements. Every request fails in
FastAPI native telemetry: `get_logger()` receives positional version/provider
arguments that this OpenTelemetry API only accepts by keyword. A disposable
minimal ASGI health request reproduces that exact exception without Zet or its
library. The same request returns HTTP 200 using development FastAPI 0.141.1.
Latest deployment request explicitly skipped E2E and is waiting for health.

## Impact and constraints
Affected source: `requirements.txt`. Documentation owners: Development and
Testing. Existing deployment controller, routes, storage and compatibility
contracts remain unchanged. No new dependency, permanent test, live inference,
creative-data edit, Git push or deployment of unmerged source is needed.
Dependency change and production recovery approval requested explicitly under
AGENTS.md. Wait for that approval before changing installed packages or restarting.

## Luna sized work packets
### WP1 - Pin and validate the known working FastAPI version
- Dependencies: approval of dependency change.
- Files: `requirements.txt`.
- Work: pin existing FastAPI dependency to 0.141.1; retain other requirements.
- Acceptance: minimal ASGI request and existing isolated E2E suite pass.
- Validation: verified `.venv/Scripts/python.exe`, `npm.cmd run test:e2e`,
  `git diff --check`.
- Status: complete. Joe approved dependency pin and recovery. Pin applied;
  all 20 existing scenarios passed using the corrected release environment.

### WP2 - Recover managed runtime and record evidence
- Dependencies: WP1 and production recovery approval; deployment controller must
  settle before manual recovery so two controllers cannot race.
- Files/interfaces: approved failed release Python environment, managed dashboard
  process, `Docs/DEVELOPMENT.md`, `Docs/Testing.md`, this plan.
- Work: inspect final active release and process identity, preserve prior package
  evidence, install approved FastAPI pin, validate the release environment, restart
  only the verified dashboard, and verify ready health/revision plus dashboard GET.
  Preserve/start its configured harvester only after checking existing processes.
- Acceptance: managed dashboard serves HTTP 200 and expected ready identity;
  no creative library, queue, or unrelated process changes.
- Validation: minimal ASGI probe, package consistency, HTTP health/root/storage
  observations, listener/process identity and final scoped diff.
- Status: complete. Approved corrected release is serving ready health; dashboard
  and configured harvester identities match the latest managed release.

## Risks and alternatives
Pinning only FastAPI prevents recurrence of this specific telemetry incompatibility;
it does not lock the entire dependency graph. The deployment may automatically
roll back while approval/validation is pending. Re-read its status before acting.
Do not overwrite release source or fabricate successful deployment status.

## Progress and validation
- Initial runtime log and isolated deployed-environment probe reproduce identical
  telemetry TypeError. Development FastAPI 0.141.1 probe returns HTTP 200.
- Repository working tree was clean at investigation start.
- Joe explicitly approved the dependency pin and production recovery. Only FastAPI
  changed in the failed release environment (0.165.1 to 0.141.1); package inventories
  and disposable probe/recovery scripts are in ignored
  `test-results/deployment-fastapi-20261204/`. `pip check` passes and the corrected
  release environment returns HTTP 200 for the minimal probe while retaining
  OpenTelemetry API 1.46.0, Starlette 1.10.0 and Pydantic 2.14.4.
- Original deployment settled as `rolled-back`, with previous revision `4e0f12c7`
  serving ready health at boot `d7621406c7534b39becbe3241a9df20b`. Its source
  remains unchanged. Recovery will reuse existing guarded promotion and maintain
  a separate recovery record rather than rewriting the failed deployment history.
- Development-environment suite: 18 passed, 2 failed (2.0 minutes). Character
  Wizard failed on Windows EBUSY while unlinking a fixture Character.md; Costume
  Wizard then observed the leftover character. A fresh full run using corrected
  release Python passed all 20 scenarios (2.2 minutes). No test or product
  workaround was added.
- Recovery script first invocation exited before doing work because running its
  file directly omitted the project import path. Invoking it with `runpy` from
  the project root corrected that. Normal guarded promotion began at 10:11 PST;
  target source has no tracked edits and saved-template guards passed.

## Final results
- Source change: `requirements.txt` pins FastAPI 0.141.1. Development and Testing
  documentation record the failure, validation and recovery. No route, controller,
  test source, creative file or queue record was manually changed.
- The approved recovery reused normal `promote`, master-write fencing, saved
  template guards, exact command-line process checks, active-release persistence,
  health identity verification and configured harvester startup. Recovery succeeded
  at 10:11:58 PST on 2026-12-04. Revision is `a05f12c2a9f004f54e53a8d7fe56f90fb52e232c`,
  boot is `d0636ad1426349b49eb6bf837c0a7303`; `/api/health` is ready with recovery
  complete. `/`, `/api/storage/status` and `/api/context` all returned HTTP 200.
- TCP 8081 listener and dashboard/harvester command lines match the latest release
  config. Windows launcher/core Python pairs were observed for each managed
  command; no old release or deployment controller processes remained.
- Recovery request, status and transcript are retained at
  `C:/Users/Joe/Projects/Zet_Runtime/state/fastapi-recovery-20261204*`.
  Original deployment history remains truthfully `rolled-back`. Package inventories,
  disposable scripts and final HTTP observations are under the ignored incident
  directory named above.
- Validation: all 20 approved scenarios passed in the corrected release Python
  environment (2.2 minutes), minimal ASGI probe passed, `pip check` passed,
  `git diff --check` passed and final scoped diff was reviewed. Initial development
  run failures and their successful fresh rerun are recorded above.
- Source-publication boundary: the pin and incident docs remain local and
  uncommitted. They must reach merged main before a fresh future release can pick
  up the source pin. The existing latest release environment is already repaired;
  no Git push, external write or broader dependency lock was authorized/performed.
