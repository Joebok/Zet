# Label-driven project board synchronization

Joe wants the Zet project board to show when issue work has started, including
planning, and which started issues have a plan awaiting his approval. A GitHub
Action will use issue labels to maintain the corresponding project fields.

## Plan acceptance

Joe accepted this plan as a whole on 2026-12-07 and explicitly requested
implementation. Implementation and rollout are complete. PR #151 is merged,
the corrected Actions secret passed hosted read/write checks, and all 14
issue-triggered verification runs succeeded. This plan is archived with the
observed results below.

## Required user outcomes

- Joe can look at the existing Status board and identify every issue awaiting his
  plan approval, answer, or implementation review without opening each issue.
  Configure the board cards to show Attention and Labels. `Needs Joe` and
  `plan-ready` must be visible in the saved board view, including on cards in
  manual stages. Updating hidden fields alone does not meet this requirement.
- Joe does not have to change Status or Horizon to keep them synchronized as an
  issue moves through the process. The Action must own routine field transitions
  and verify their saved values. Started work, including approval waits, should
  set Horizon `Now`; closure sets `Done`; reopening changes `Done` to `Next`.
  The accepted mapping covers active work as well as closure and reopening.

Joe confirmed that `Ready to ship` and `On Test` remain manual stage decisions.
All other routine Status and Horizon synchronization is automatic. Moving an
issue into either manual stage must not require a separate Horizon edit.

## In scope

- Plan an Action for Joebok/Zet and the Zet project owned by Joebok.
- Show started issue work as Status `In Progress`, including investigation and planning.
- Identify plans awaiting approval with the distinct `plan-ready` label and link each plan from its issue. Joe can filter the board's Labels field for this label.
- Define authentication, label and board mappings, event handling, recovery, and validation before implementation.
- Keep implementation work in Luna sized packets with named files, dependencies, acceptance checks, and validation once the design is settled.

## Current context

The connected GitHub tools and Zet's restricted worker bridge do not expose
project-field writes. The host's authenticated GitHub CLI has the `project` scope
and supports project edits. The worker currently changes workflow labels without
synchronizing board fields.

The existing board has Status `Todo`, `In Progress`, `Ready to ship`, `On Test`,
and `Done`; Attention has `None`, `Blocked`, and `Needs Joe`. The current workflow
uses `needs-input` for both plan approval and other decisions. Joe chose a distinct
`plan-ready` label for plans awaiting his approval. Those issues retain Status
`In Progress` and Attention `Needs Joe`.

The worker's `transition` method replaces a fixed set of workflow labels and
preserves other labels. The plan must account for applying and removing
`plan-ready` across approval, requested revisions, resumption, and completion;
creating a label and Action alone would leave stale labels. The existing
`needs-input` checkpoint and trusted-comment resumption are relevant integration
points in [issue_worker_service.py](../../zet/services/issue_worker_service.py).

## Board ownership

Joe chose to keep `Ready to ship` and `On Test` manual. The Action must preserve
either stage on open issues when handling workflow labels or repairing drift.
It must not infer these stages from PR readiness or deployment events. The Action
may still update Attention on those issues. Started work sets Horizon `Now`
before those manual stages; it remains `Now` through both stages and becomes
`Done` on closure. Validate that sequence without manual Horizon edits.

All closed issues move to Status and Horizon `Done`, including issues closed
without completing the work. Preserve GitHub's closure reason so cancelled work
is not reported as implemented.

## Authentication

For this personally owned project, use a dedicated personal access token in a
repository Actions secret for project-field writes. The default `GITHUB_TOKEN`
cannot access Projects. Verify the required token permissions and repository
access during setup, and keep the token out of chat and source files. Joe must
provide or authorize the credential setup during implementation.

[GitHub's Actions guide](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/automating-projects-using-actions)
documents this authentication path. Credential provisioning is a required
setup step. Joe created `ZET_PROJECT_TOKEN`; its presence was verified through
secret metadata. Its value was not read; successful hosted project reads and
writes verified the corrected secret's permissions.

## Recovery

Joe chose to repair existing mismatches once during rollout. Preview the affected
issues and proposed changes before applying that repair. Preserve manual stages
and only write values that differ. Use the same mapping for the initial repair
and later label and issue-state events.

Provide a manually invoked repair for missed events after rollout. There will be
no scheduled reconciliation. Failed event runs must remain visible in Actions
with the affected issue and failed operation so a manual repair can be targeted.

## Closure behavior

Joe chose to move every closed issue to Status and Horizon `Done`. Remove stale
workflow labels, including `codex-ready`, `in-progress`, `needs-input`,
`needs-review`, and `plan-ready`, and set Attention to `None`. Preserve unrelated
labels and GitHub's actual closure reason, such as completed, not planned, or
duplicate. `Done` on the board means the issue is closed; it does not claim that
cancelled work was implemented.

## Reopening behavior

On reopening, reset Status to `Todo`, change Horizon from `Done` to `Next`, and
clear stale attention and workflow labels. Preserve an already active Horizon
value chosen by Joe. Joe chose this return to later pickup. A reopened issue waits
for explicit work authorization. The Action does not add `codex-ready`, claim it,
or reset the worker's retained completion records. A later explicit authorization follows the existing retained
work inspection and requeue rules; this Action does not bypass them.

## Open questions

None remain. Joe confirmed the two manual stage decisions with automatic routine
field synchronization and accepted the revised plan as a whole. Credential
provisioning and the concrete rollout preview remain setup requirements.

## Setup prerequisite

Provisioning a dedicated token and repository secret is required before activation; Joe must
complete or authorize that setup during implementation. Token availability is a
rollout prerequisite, not an unresolved choice about issue behavior.

## Architecture

Use one GitHub Actions workflow as the board writer. Issue labels and open/closed
state are its inputs. Preserve manual `Ready to ship` and `On Test` stages on open
issues. The existing Zet worker continues to own claims, comments, approval
requests, and PR readiness. It does not gain project credentials or new bridge
permissions.

The flow is: issue work changes labels, GitHub starts the Action, the Action reads
the latest issue and project item, and a shared synchronization service computes
and applies the required field changes. The same service supports the initial
repair and manually requested repairs. No background reconciliation is added.

Put reusable rules and API orchestration in `zet/services` and a small command
entry point in `zet/scripts`. Extend the existing `GitHubClient` transport only
where needed for project GraphQL requests and pagination. The command must run
without constructing ZetApp, reading production configuration, installing Zet
dependencies, or opening the library or worker state database.

### Mapping and precedence

Evaluate closed state first, then manual stages and current workflow labels.
Treat a project item as the issue's item, not its linked PR's item.

| Current issue condition | Status | Attention | Horizon and labels |
| --- | --- | --- | --- |
| Closed for any reason | `Done` | `None` | Set Horizon `Done`; remove only workflow labels. |
| Reopened and awaiting new authorization | `Todo` | `None` | Change Horizon `Done` to `Next`; clear stale workflow labels. |
| `plan-ready` | `In Progress` unless a manual stage applies | `Needs Joe` | Set Horizon `Now`; retain the issue's linked plan and approval request. |
| `needs-input` | `In Progress` unless a manual stage applies | `Needs Joe` | Set Horizon `Now`. |
| `needs-review` | `In Progress` unless a manual stage applies | `Needs Joe` | Set Horizon `Now`; a ready PR is not completion. |
| `in-progress` | `In Progress` unless a manual stage applies | `None` | Set Horizon `Now`. |
| `codex-ready`, without started-work labels | Set `Todo` if Status is empty; otherwise preserve it | Preserve existing attention | Preserve Horizon; authorization alone is not started work. |
| No workflow labels on an open issue | Preserve existing Status | Preserve existing attention | Preserve Horizon. |

An open issue in `Ready to ship` or `On Test` has Horizon `Now` even if its old
workflow label has been removed. Preserve deliberate queue planning for unstarted
issues (`Now`, `Next`, or `Later`); routine processing must not require Joe to
repair a leftover `Done` or move started work out of `Next` himself.

For open issues, preserve a manually assigned Attention `Blocked` unless a
current approval/question/review label requires `Needs Joe`. Closure and reopening
clear attention. The Action owns attention derived from workflow labels; arbitrary
manual `Needs Joe` on an actively labeled issue can be replaced by a later work
transition. Document that ownership so it is predictable.

Removing `plan-ready` alone must not mark work resumed or complete. Recompute from
remaining labels. When workflow attention is removed, clear its former `Needs Joe`
value if no remaining label requires it. Unrelated label changes must not clear
manual attention on otherwise untracked issues.

Do not regress an open issue's manual `Ready to ship` or `On Test` stage when labels
change. Closure overrides those stages. Reopening starts a new waiting period;
do not restore the former manual stage or automatically add `codex-ready`.

### Label lifecycle and approval integration

Use `plan-ready` alongside `needs-input` for helper-owned plans. Keep the existing
local `needs-input` state and trusted-comment resumption contract. This preserves
the dashboard's current attention list and avoids adding a parallel local state.

Add an optional `--plan-ready` flag on the existing `checkpoint` command,
valid only with `--state needs-input`. The service validates that combination and
publishes both labels in one label update. The message file contains the accessible
plan link, the decision requested, and the statement that implementation has not
started. This interface is implemented; hosted board updates still need activation.

Keep the full workflow-label set in one small shared module so the worker and
board service use the same names and cleanup rules. Worker transitions remove a
stale `plan-ready` label on actual resumption or another checkpoint. If a trusted
reply asks a question or requests plan edits, the worker handles that response and
reestablishes the approval wait when the revised plan is ready. A trusted comment
alone is never approval to implement. Preserve claim fencing and quota checks.

For directly requested work without a helper claim, instructions require applying
the same labels through the existing connected issue-label tools and linking the
plan. The Action handles board fields in both environments. Update the previous
instructions requiring each restricted worker to write project fields directly;
workers verify the Action result or report its failure rather than bypassing the
bridge. A verified label write alone is not a verified board update.

### Event processing, repair, and limits

- Trigger on issue `opened`, `labeled`, `unlabeled`, `closed`, and `reopened`, plus
  manual dispatch for one issue or the one-time repair. Do not add a schedule.
- Reuse one calculation and application path for events and repairs. Read current
  issue state and labels before writes; event payloads identify what to inspect.
- Serialize writers, including manual repairs. Use a strategy that does not drop
  pending issues when several runs queue; verify current Actions concurrency
  behavior during implementation rather than assuming every queued run survives.
- On reopening, distinguish old labels from later authorization or work labels.
  Inspect the relevant timeline when needed and avoid replaying a stale reset over
  newly authorized work. A newer closure takes precedence over an old reopen event.
- Read fields back after writes. Project updates span separate mutations; partial
  success must produce an actionable failure and be repairable on rerun.
- Discover project, item, field, and option IDs from configured owner/project and
  field names. Paginate issue/project results. Add missing items for workflow
  issues; do not create project items for every unrelated repository issue.
- The initial repair covers existing Zet project issue items in Joebok/Zet and
  repository issues carrying workflow labels. Leave unrelated project items,
  draft items, PR items, repositories, and archived history outside the repair.
- Preview issue numbers and before/after values. Do not guess that an unmarked
  issue has started or that an arbitrary comment means a plan is ready. Flag
  ambiguous records for manual review instead.
- Use targeted label removal so unrelated labels survive concurrent updates.
  Reject attempts by a local worker to create active-work labels on a closed issue.
  The Action never closes or reopens an issue and never edits local claim records.
- Check native project automations during rollout for competing writes. Align
  them with these rules before enabling the new Action, including any native
  issue-status synchronization that could reopen or close issues indirectly.

### Authentication and workflow safety

Configure a dedicated Actions secret named `ZET_PROJECT_TOKEN`. Use the
documented personal-project token path with project write access and the repository
access needed for private issue/project queries. Verify the credential by reading
the configured project before permitting writes. Record token ownership, expiry,
and replacement steps without exposing its value.

Use repository `GITHUB_TOKEN` with `issues: write` for issue-label cleanup, and the
dedicated token for project access. Finish board updates in the same run as cleanup
instead of waiting for cleanup-generated events. GitHub suppresses ordinary events
created with `GITHUB_TOKEN`; external labels applied through the existing host
credential or connected tools must be verified to trigger the Action.
[GitHub's event guidance](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow)
describes this behavior.

Run only trusted workflow code from the default branch. Do not interpolate issue
titles, bodies, or comments into shell code, execute code from issue attachments,
or expose secrets to pull request code. Use standard Python and the existing gh
transport; no new production packages, test frameworks, or AI services are needed.

## Implementation packets

These are Luna sized work packets for one implementer. Finalize the shared label
contract in WP1 before other packets consume it.

### WP1 - Shared labels and plan approval checkpoint

- Dependencies: plan accepted and implementation explicitly requested.
- Files: new `zet/services/issue_workflow_labels.py`, existing
  `zet/services/issue_worker_service.py`, and `zet/scripts/issue_worker.py`.
- Work: centralize the existing label set plus `plan-ready`; add the optional
  plan-ready checkpoint flag and paired labels; clear stale markers on transitions;
  retain existing claim, validation, trusted-reply, and quota behavior.
- Acceptance: a reviewable plan waits as local `needs-input` with both labels;
  resumption and completion do not leave stale plan labels; no new claim state.
- Validation: disposable Python checks with fake GitHub/store inputs for a plan
  handoff and resumption; check CLI help and invalid flag combinations; syntax
  checks and `git diff --check`. Use a verified Python 3 interpreter.
- Status: complete. Shared labels, checkpoint flag, lifecycle checks, and CLI validation passed disposable checks.

### WP2 - Project synchronization service and command

- Dependencies: WP1 shared label contract.
- Files: new `zet/services/project_board_sync_service.py` and
  `zet/scripts/sync_project_board.py`; extend `zet/services/github_client.py`
  only as required by its existing transport contract.
- Work: implement the precedence table, project discovery, pagination, preview,
  targeted apply, read-back verification, and rerunnable partial-write recovery.
  Provide modes for one issue and the bounded repair inventory.
- Acceptance: the same code handles event updates and repair; manual stages are
  preserved; closed and reopened issues follow the agreed rules; unrelated data
  and local worker state are untouched.
- Validation: disposable fake-API checks for start, plan approval, manual-stage
  preservation, closure/reopening, and partial failure/rerun. Check preview makes
  no mutations, importing the command does not load ZetApp/config, and pagination
  crosses a page boundary. No permanent tests are added.
- Status: complete. Service/CLI implemented; disposable checks and read-only real-project discovery/preview passed.

### WP3 - GitHub Action and operating guidance

- Dependencies: WP1 and WP2 contracts.
- Files: new `.github/workflows/sync-project-board.yml`; existing `AGENTS.md`,
  `.github/CODEX_WORKFLOW.md`, `.github/SCHEDULED_PICKUP.md`, `plans/README.md`,
  `Docs/GitHub_Task_Workflow.md`, and the relevant route in `Docs/CODE_MAP.md`.
- Work: wire events and manual dispatch, concurrency, credential separation,
  default-branch code execution, previews, error summaries, and result verification.
  Document field ownership, plan-ready lifecycle, manual repair, and token renewal.
  Specify the saved Status board card fields needed to show Attention and Labels.
- Acceptance: issue-label tools are sufficient for restricted workers; the Action
  owns project writes; manual repair is available and no periodic job is present.
- Validation: inspect workflow syntax using existing tools or a disposable check;
  exercise event inputs through the command with fake transport; inspect secrets
  handling, changed links, final diff, and `git diff --check`.
- Status: complete. Workflow and operating guidance implemented; YAML structure checked locally and hosted GitHub execution verified.

### WP4 - Credential setup, one-time repair, and rollout verification

- Dependencies: WP1-WP3 reviewed, workflow merged to the default branch by Joe,
  dedicated credential provisioned, and rollout writes authorized.
- Files/settings: repository Actions secret and project configuration; retained
  preview and observed results in ignored `test-results/project-board-sync/`.
  This packet is operational setup, not a new Zet runtime service.
- Work: confirm project access and existing automations; create `plan-ready`;
  configure the existing saved Status board to show Attention and Labels on cards;
  preview the bounded existing-issue repair and resolve ambiguous cases. Present
  the concrete batch for authorization if the implementation request has not
  already authorized it. Apply the one-time repair and verify saved fields.
- Acceptance: one representative approved issue shows started work, plan-ready
  attention, and preserved manual stage through real label events. Verify closure
  and reopening using an authorized disposable issue. Confirm a repeat repair
  produces no further changes and manually invoked repair reports failures clearly.
- User acceptance: inspect the actual Status board and confirm that plan approval,
  a question, and PR review are visibly marked `Needs Joe`, and that plan approval
  also shows `plan-ready`. Walk a representative issue through start, approval
  wait, resumption, closure, and reopening using labels and issue actions only.
  Verify automatic transitions without manual field edits. Manually move the
  started issue through `Ready to ship` and `On Test` and confirm Horizon remains
  `Now` without a separate edit. Retain visual
  evidence and saved field reads; API checks alone do not prove board visibility.
- Validation: check Actions run results and independent gh project reads. Exercise
  cleanup on the authorized disposable issue and record resulting values. No live
  AI calls, normal-library edits, scheduled jobs, or unrelated issue changes.
- Status: complete. Visible board fields, initial repair, direct API checks, hosted preview, and all 14 issue-triggered runs verified. The initial rejected secret was corrected by Joe. Both disposable issues are closed, unlabeled, and archived from the project.

## Validation and completion

The approved E2E baseline has no maintained project-automation scenario. Use the
disposable checks above for the new contract. After shared worker/client changes,
run `npm.cmd run test:e2e` in the isolated existing fixture and `git diff --check`.
Do not expand permanent coverage or run the live Narrative check.

Observed implementation checks on 2026-12-07:

- `npm.cmd run test:e2e`: all 20 approved scenarios passed in 2.2 minutes.
- `python3 -B test-results/project-board-sync/check_sync.py` with repository
  PYTHONPATH: 47 disposable checks passed, including partial-write repair,
  plan checkpoints, manual-stage races, pagination, and stale reopen events.
- Python syntax checks and YAML parsing/structure checks passed. These do not
  replace GitHub's hosted workflow validation.
- Read-only real-project preview inspected 86 issues without errors and proposed
  updates for 74. It includes 26 missing workflow items under the agreed repair
  inventory; archived items are excluded. Original preview is retained under
  ignored `test-results/project-board-sync/initial-preview.jsonl`.
- Created `plan-ready`. Saved Status board now shows Title, Assignees, Attention,
  and Labels; API read-back and browser screenshot/AX confirmed both fields.
- Updated the In Progress and Done column descriptions to match the accepted
  planning and all-closures policy, preserving every option ID and manual stage.
- Disposable issue #152 verified real API plan wait, resumption, both manual
  stages with Horizon `Now`, cancellation, reopening to Todo/Next, and a no-op
  rerun. The actual board visibly showed `Needs Joe`, `needs-input`, and
  `plan-ready` on its card. The issue is closed with no workflow labels and its
  project item is archived. These were direct service checks, not hosted Action
  event checks.
- The live check exposed a timestamp guard that treated the service's own
  project-membership writes as conflicting issue changes. It was corrected to
  fence current state and labels. The original repair had 60 successes and 26
  guarded partial writes; the partial writes retained their fields and were
  repaired through the same service. All 26 retries passed without errors;
  evidence remains in `initial-apply.jsonl` and `initial-retry.jsonl`.
- Independent batched read-back verified all 86 nonarchived project issues with
  zero mismatches and no writes (`verified-saved.json`). A service preview of
  #144 was a no-op with no stale labels. The 12 open issues without workflow
  labels retain their existing planning fields; the repair does not guess that
  unmarked historical work has started.
- Native status-writing project workflows are disabled; only automatic sub-issue
  addition is enabled. No existing workflow settings were changed.
- Initially no repository Actions secrets were listed. Joe subsequently created
  `ZET_PROJECT_TOKEN`, and `gh secret list --repo Joebok/Zet` confirmed its presence
  (updated 2026-12-07T17:00:54Z). The token value was not read and its project
  permissions were unverified at that point. Joe corrected the secret at
  2026-12-07T17:12:17Z; the hosted checks below subsequently passed. The host
  credential was not copied.
- `git diff --check` passed. The unrelated untracked character-overview plan is
  preserved and excluded from delivery.

Implementation uses GitHub's documented `queue: max` with a shared writer group;
the queue holds at most 100 pending runs. Overflow requires manual repair. The
Action deliberately has no scheduled reconciliation, as Joe requested.

See [ADR 0076](../../Docs/DECISIONS/0076-label-driven-project-board.md) for the durable
ownership decision. Hosted registration, authentication, and event-driven field
updates are verified.

Delivery: draft [PR #151](https://github.com/Joebok/Zet/pull/151) on
`codex/label-driven-board-sync`. Joe merged it on 2026-12-07 at 17:05:00Z as
`f47921c57317ff652027a566ded019d91c122652`. The repository secret was provisioned by
Joe; the shared host credential remains local. The Sync project board workflow
is registered and active (workflow ID 444450862).

### Hosted authentication failure

Manual read-only preview of issue #144:
[run 47874529526](https://github.com/Joebok/Zet/actions/runs/47874529526).
Checkout and Python setup succeeded. The first project-discovery query failed
with the client's authentication error (401 classification). No board writes
were requested or attempted. Failure log is retained in ignored
`test-results/project-board-sync/hosted-preview-failure.log`; the watch result is
in `hosted-preview-watch.log`.

The initial secret was present but rejected. Its value could not be read back,
and the host's working credential was not substituted. Joe corrected the secret
before the successful retry below. The initial run's generic "sign in on the Zet
host" message came from the shared transport's 401 wording; this run used the
Actions secret, so signing in locally would not have repaired it.

## Final rollout results

Joe merged PR #151 and corrected `ZET_PROJECT_TOKEN`. Manual read-only preview
[47875970803](https://github.com/Joebok/Zet/actions/runs/47875970803) succeeded on
the default branch using the hosted credentials.

Disposable issue #153 exercised actual issue events. No local synchronization
was used to set its lifecycle fields; local project writes were limited to the
two manual stage choices and archiving the fixture after the checks.

| Trigger | Verified Status | Verified Horizon | Verified Attention |
| --- | --- | --- | --- |
| `needs-input` plus `plan-ready` | In Progress | Now | Needs Joe |
| Resume with `in-progress` | In Progress | Now | None |
| Manual Ready to ship, then `needs-review` | Ready to ship | Now | Needs Joe |
| Manual On Test, then `in-progress` | On Test | Now | None |
| Close as not planned | Done | Done | None |
| Reopen for later pickup | Todo | Next | None |
| Final cleanup closure | Done | Done | None |

All 14 issue-triggered runs completed successfully, including the final cleanup
[47877492039](https://github.com/Joebok/Zet/actions/runs/47877492039). The initial
plan-ready run was
[47876353716](https://github.com/Joebok/Zet/actions/runs/47876353716); reopening was
[47877349042](https://github.com/Joebok/Zet/actions/runs/47877349042). Saved fields
and issue labels were read independently after the relevant runs settled.

A premature reopening observation still saw Done while its run was in progress.
Waiting for that actual run and rereading confirmed Todo/Next. The disposable
wait helper was tightened to require settled runs and the expected saved fields,
rather than relying on event counts alone. No application change was required.

The fixture is closed with no workflow labels and its project item is archived.
A final independent batched read verified all 86 nonarchived project issues with
zero mismatches and no writes. Evidence is retained under ignored
`test-results/project-board-sync/`: `hosted-final-runs.json`,
`hosted-lifecycle.jsonl`, `hosted-cleanup.json`, `verified-after-hosted.json`, and
the preview/plan-ready/resumption logs. No periodic repair or permanent test
scenario was added. Implementation and rollout have no outstanding blockers.

## Planning boundaries

This brief is the planning artifact. Changes to workflows, labels, secrets,
project settings, and existing issues remain implementation work requiring Joe's
instruction to proceed. New permanent tests require separate approval under
[AGENTS.md](../../AGENTS.md).

The implementation plan will update the owning guidance in
[CODEX_WORKFLOW.md](../../.github/CODEX_WORKFLOW.md),
[SCHEDULED_PICKUP.md](../../.github/SCHEDULED_PICKUP.md),
[AGENTS.md](../../AGENTS.md), and
[GitHub_Task_Workflow.md](../../Docs/GitHub_Task_Workflow.md) as needed.
