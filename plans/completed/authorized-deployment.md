# Explicit deployment from protected coding shells

## Goal and architecture

Keep ordinary coding and validation under `ZET_WORKER_MODE=1`, while allowing
Joe-authorized Production and Test management through their existing wrappers.
Both wrappers will accept `-AuthorizedDeployment` and use one shared, stdlib-only
launcher. It can run only the existing Production or Test manager, with the worker
marker removed from the child's environment. The calling environment and
`ConfigService` remain unchanged. Existing deployment identity, data-root,
compatibility, template, validation and rollback checks remain authoritative.
The flag records the operator's explicit intent; it does not authenticate Joe or
grant filesystem permissions. Workflow instructions own authorization.

## Verified ownership and constraints

- `.codex/config.toml` sets the marker for coding shells; `ConfigService.load`
  rejects non-development configs, with its existing private-render exception.
- `Update_Release.ps1` calls `zet.scripts.update_release`; `Update_Test.ps1` calls
  `zet.scripts.manage_test_release`. Both need non-development config reads.
- `deploy_release.py` already removes the marker from production startup and
  validation children. No general configuration-loader exception is needed.
- Instructions belong in `AGENTS.md` and `.github/CODEX_WORKFLOW.md`; command
  details belong in `Docs/GitHub_Task_Workflow.md` and `Docs/DEVELOPMENT.md`.
- Existing E2E scenarios do not exercise deployment initiation. Disposable
  launcher/wrapper checks will exercise the changed boundary without touching
  normal libraries, queues, runtime state or services. No permanent tests or
  dependencies will be added. This request authorizes implementation, not a
  deployment, merge, push or external write.

## Luna sized work packets

### WP1 - Explicit child-process entry point

- Dependencies: none.
- Files: `zet/scripts/authorized_deployment.py`, `Update_Release.ps1`,
  `Update_Test.ps1`.
- Work: add the fixed-target launcher and wrapper opt-in, with an actionable
  refusal for protected shells missing that opt-in. Preserve existing arguments,
  normal-terminal behavior and exit codes.
- Acceptance: only the selected manager child loses the marker; ordinary config
  loads still reject production; wrapper arguments reach the intended manager;
  no arbitrary command target is supported.
- Validation: disposable process and wrapper probes, Python/PowerShell parsing.
- Status: complete.

### WP2 - Authorization guidance and final validation

- Dependencies: WP1.
- Files: `AGENTS.md`, `.github/CODEX_WORKFLOW.md`, `Docs/GitHub_Task_Workflow.md`,
  `Docs/DEVELOPMENT.md`, affected deployment entry in `Docs/CODE_MAP.md`, this plan.
- Work: document Joe's authorization requirement, supported commands and child
  scope; prohibit global marker removal and improvised bypasses. Record observed
  validation and complete the plan.
- Acceptance: future agents can find and use the supported path without first
  hitting the generic config error; no standing deployment authority is added.
- Validation: final diff/links review and `git diff --check`.
- Status: complete.

## Results

Completed 2026-12-07 in `codex/authorized-deployment`. Both wrappers accept the
explicit opt-in and otherwise reject protected-shell initiation with actionable
guidance. Their shared launcher passes only the fixed Production or Test module
to Python, forwards manager arguments and exit codes, and changes only the child
environment. No configuration-loader or project environment-policy change was
needed. Workflow and command documentation now describe authorization and scope.

Observed validation:

- Verified the existing project `.venv/Scripts/python.exe` is Python 3, then ran
  its absolute path with `-B test-results/authorized-deployment-probe.py` from
  this worktree: 37 disposable assertions passed. The probe uses a temporary
  stdlib venv, copies the real wrappers/launcher and substitutes stub managers.
  It checks missing-opt-in refusal, Production options, Test Deploy/Start/Stop,
  paths containing spaces, normal-terminal compatibility, nonzero exit codes,
  arbitrary-target rejection, unchanged calling environments, spawn/interruption
  handling, and the real config guard against temporary local/production configs
  with a successful development-config load. The reported spawn/interruption
  messages were deliberately injected, not observed deployment failures.
- PowerShell parser checks passed for both wrappers. Python AST parsing passed
  for the new launcher. `git diff --check` passed. Reviewed the complete diff,
  including the new launcher, and checked affected documentation links.
- The full E2E baseline was not run: application behavior is unchanged and the
  approved scenarios do not cover deployment initiation. The disposable process
  checks exercise the affected boundary without production access.

No permanent tests, dependencies, external writes, live deployment, service
restart, creative-data access or runtime-state changes were performed. Real
deployment remains unverified and requires its own explicit request. Changes
remain in the isolated worktree for review and integration; main is unchanged.
