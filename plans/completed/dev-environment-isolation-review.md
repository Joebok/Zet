# Dev environment isolation review
Status: complete
Related: [original implementation](../completed/worktree-dev-environment.md)

## Goal
Review and fix the uncommitted Dev environment implementation. Keep source data
read-only, contain all Dev outputs, cancel copied work once, and preserve normal
production dispatch and recovery. Unrelated worktree changes remain in place.

## Current behavior
Stagers publish configs with temporary paths. Activation validates the runtime
identity but not all destinations or session readiness. Copied pending work is
held through repeated manifest reads in several production workflow owners.
Only static validation was recorded by the original implementation.

## Desired behavior
Published sessions use final paths and a validated private storage boundary.
Copied execution state is cancelled before first launch, except work explicitly
activated beforehand. New Dev work uses normal recovery and collection. Source
jobs and completed/locked images remain untouched.

## Impact analysis
Owners: dev_environment_service, config_service, Dev CLI, and the existing
Dev hold additions in coordinator and domain services. Knowledge owners:
DEV_ENVIRONMENT, QUEUES, DATA_MODEL, INVARIANTS, CODE_MAP, Testing, ADR 0075.
No permanent tests, dependency changes, deployment, or external writes.

## Invariants and constraints
Preserve queue namespaces, universe ownership, ordered inputs, attempt fencing,
receipts, source bytes, and selected/locked image integrity. Use disposable
fixtures and approved fast E2E checks. Do not change AI_Proxy or live services.

## Implementation steps
### WP1 - Publish and enforce private destinations
- Dependencies: none.
- Files: dev_environment_service.py, config_service.py.
- Work: fix publication paths, focused owner dependencies and activation
  validation; reject unsafe output paths and incomplete/running sessions.
- Acceptance: staged config reloads and all write roots remain private.
- Validation: disposable source/session fixtures and config rejection checks.
- Status: complete.

### WP2 - Settle copied work before launch
- Dependencies: WP1.
- Files: dev_environment_service.py and existing hold additions in domain services.
- Work: one-time cancellation of copied execution state, explicit activation
  before preparation, normal runtime recovery for new Dev work; remove redundant
  recurring hold lookups where persisted cancellation owns the decision.
- Acceptance: repeated reads do not resubmit copied work; new work recovers;
  source jobs and completed images do not change.
- Validation: disposable owner/transport fixtures, approved recovery scenarios.
- Status: complete.

### WP3 - Validate and document
- Dependencies: WP1 and WP2.
- Files: affected documentation listed above and this plan.
- Work: run approved E2E baseline, disposable isolation checks, compilation and
  diff review; record findings and operational limits.
- Acceptance: local changes are ready for commit and subsequent deployment.
- Validation: npm.cmd run test:e2e; git diff --check; disposable Python harness.
- Status: complete.

## Risks and alternatives
Cancellation must follow execution-owner schemas and retain immutable evidence.
The ordinary queued-slot cancel API requires a published owned Ask bundle;
copied owners have no such bundle. Never invoke cancellation against source
transport to satisfy that precondition. Activation selection closes before first
launch so subsequent restarts cannot restore cancelled copied work.

## Progress and decisions
- Review confirmed stale temporary config destinations and missing activation
  destination validation. Production and Test services have not been changed.

## Findings fixed

- P1: published configs and copy manifests retained temporary staging paths.
  All three stagers now publish final paths and validate before readiness.
- P1: activation trusted runtime identity without checking all write roots.
  Managed config validation now fixes library, queue, storage and runtime roots,
  rejects disabling preparation, and prevents unprepared application startup.
- P1: Image Generation used the live/test temporary workspace and cleanup root.
  Dev scratch files and copied workspace references now use private runtime storage.
- P1: recurring hold filters changed ordinary recovery, missed owners without
  source transport, and the Narrative hold scan used the wrong folder depth.
  One-time preparation cancels copied execution owners except selected work,
  retains original evidence, and writes normal continuation cancellation markers.
  Coordinator and domain hold filters were removed. New Dev work recovers normally.
- P1: partial activation could leave an installed Ask without its final selection
  marker. Publication now marks the session incomplete before writes and restores
  readiness only after successful completion. Launch rejects partial sessions.
- P2: continuation discovery/activation used the container recovery hash instead
  of the bound universe hash, and rejected valid deterministic workflow IDs.
  Both now match AIWorkflowService's actual namespace and identifier contract.
- P2: activated producer records could reuse stale source harvest/retry metadata
  and old inventory. Activation now registers a fresh private execution record.
- P2: focused staging omitted universe descriptors, resolved character masters
  from the container instead of the bound universe, misnamed extension-backed
  blobs, omitted locked candidate paths, and pruned asset/variant descriptors
  before their typed owner pass. The focused dependency copies now match owners.
- P2: launcher defaults assumed sibling linked worktrees; failures between process
  starts could leak an unrecorded proxy. Defaults now use the common Git checkout,
  process starts share one cleanup guard, and Windows stop includes owned children.
- P2: inspect raised KeyError for unstaged ID lists in focused sessions. Optional
  manifest lists now default to empty.

## Validation observed

- `npm.cmd run test:e2e`: 20 passed in 2.2 minutes on the final integration run.
- Disposable `.codex_tmp/dev-review/checks.py`: passed full/focused staging,
  long paths, catalog closure, cancellation, protected-image preservation,
  destination rejection, private activation and prepared-result placement,
  source library/queue hash preservation, continuation activation, new Dev child
  recovery, partial-activation fencing and actual private process lifecycle.
- The fixture harness initially needed its synthetic source Config constructed
  without loading a local config in worker mode, and explicit SQLite close before
  Windows cleanup. These were harness defects; the final run and cleanup passed.
- Python compilation: all 16 changed Python modules passed. Dev CLI help,
  Dev documentation links/whitespace/dash checks, new-source whitespace checks,
  and `git diff --check` passed. Git reported only the existing Windows
  line-ending notice for downtime_render_service.py.
- No real source data, provider request, production service, shared AI_Proxy code,
  permanent test, or dependency was modified. Unrelated worktree edits remain.

## Final results

The local implementation and affected documentation are ready for commit and
subsequent deployment. No commit, push or production deployment was performed.
The operator completes source selection and activation before first launch;
other copied execution state is cancelled once. To select different source work,
stage another session. Raw originals remain available in evidence. Live provider
replay against real source jobs remains a first-use operational check.
