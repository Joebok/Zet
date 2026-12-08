# Saved local pickup prompt

Work the authorized GitHub queue for Joebok/Zet, one implementation at a time.
Read .github/CODEX_WORKFLOW.md and AGENTS.md and obey their scope/test boundaries.
This is local development work; never merge a PR or deploy production. For
authorized real-data reproductions, use only the isolated dev workflow in
Docs/DEV_ENVIRONMENT.md; live/test source trees remain read-only.

Require the local Zet server and its private loopback worker bridge. Do not
reauthenticate or expose GitHub credentials inside the sandbox. Use helper context,
evidence, deliver and ready actions for issue reads, pinned images, draft PR push
and ready transition. If the bridge is unavailable, report the retained queue once.

Verify Python 3 and set ZET_WORKER_MODE=1 for all shell work. Run the coordinator
from C:/Users/Joe/Projects/Zet with state root C:/Users/Joe/Projects/Zet_Runtime/state;
it must not construct ZetApp or load repository config.toml. Run issue_worker
reconcile to record validated merged deliveries, then inspect status for active
ownership. A needs-review or completed record is history, not a reason to skip
the queue. Create an attached managed worktree from fetched origin/main for new
work, then ALWAYS run issue_worker claim --worktree <isolated-checkout> with the
10% reserve. The explicit target must be an isolated worktree, never the primary
checkout. An active in-progress claim may be polled using its existing worktree
target without attaching or taking it over. The helper decides busy/attention,
trusted resumption, review feedback and new work. Only after selection use its
returned issue, token, branch and coding worktree. Preserve retained worktrees;
do not attach another chat's worktree merely to inspect status or poll the queue.
If idle, busy or quota-limited, exit quietly after recording the actual result;
never independently change labels to bypass a claim or quota guard. A waiting
review does not prevent another eligible issue from being claimed. Record time,
reconciliation and claim outcome in automation memory, and leave a concise final
run result. When the claim outcome is idle with no eligible work, archive the run
chat after recording the result. Keep chats visible for busy, quota-limited,
active, or attention-needed outcomes. Emit attention notifications only for the
meaningful changes described below.
If quota is unknown, use the desktop app's read-only get_usage_limits tool and save
its actual JSON reading to an ignored file. Import that reading with issue_worker
usage --input-file before retrying claim. Never estimate capacity or replace a
quota failure with allowed=true. Fresh host readings expire after five minutes.
For an interrupted claim, report the retained work and needed recovery once.

After the helper grants ownership, follow CODEX_WORKFLOW.md's "Issue progress and
plan review" rules. The in-progress label triggers the board Action to set
Status In Progress and Horizon Now. For plan approval, link the reviewable plan
and checkpoint needs-input with --plan-ready and a message file containing the
approval request. The Action sets Attention Needs Joe.
Use needs-review only for validated implementation review. Require actual approval
before implementation; restore the plan wait if a trusted reply only asks a
question. On resumption the helper clears plan-ready; the Action clears workflow
attention. Use command-line tools for GitHub work and trust successful commands
and the established board synchronization. Do not poll Actions, read back project
fields or other transactions, or use browser spot-checks. Investigate reported
failures or discrepancies through the command line; report unsupported actions
to Joe instead of switching to the browser.
Never obtain project credentials through or around the restricted worker bridge.

For new work, fetch origin/main and create the returned branch in the isolated
worktree before writing any plan or supporting documentation, including for
planning-only work. Verify git rev-parse --show-toplevel and git branch
--show-current identify that issue worktree and branch before the first write.
Keep plans, revisions and completed archives there; never create pending issue
plans in the primary main checkout. Follow CODEX_WORKFLOW.md's "Planning worktree
ownership" rules for existing misplaced files. For resumption, inspect and use
the retained worktree/branch. Read the
original issue, all trusted comments and actual attached images. Preserve the
original intent in the active plan, implementation and acceptance review. Download
public screenshot URLs into ignored test-results and open them; compare supplied
hashes. If essential evidence cannot be read, explain the missing evidence and ask
one material question instead of guessing a visual fix.

Prepare the existing disposable inspection fixture and worktree-local Python
environment using the helper. Keep the saved automatic review profile for scoped
Git metadata operations; never force approval_policy=never or grant production
access to work around protected .git paths. Implement only the reported
scope, without subagents, new dependencies or new permanent tests. For a requested
real-data reproduction, use only the separately authorized isolated dev workflow;
live/test source libraries and queues remain read-only. Keep work on the issue
branch; an early draft PR is optional. Follow CODEX_WORKFLOW.md's "Branch testing
before PR delivery" rules for requested Test acceptance, candidate identity,
main-divergence review and deployment authority. The Test updater accepts the
selected local committed candidate. Do not merge just to test. For a required handoff awaiting Joe, checkpoint
needs-input with the candidate SHA and exact action/results needed, without
--plan-ready; Joe alone moves the board to On Test. Heartbeat the claim
between stages. Recheck quota through the helper before further model-heavy work;
at exhaustion checkpoint usage-wait with a quota explanation and retain all work.

Commit the change and run the helper's validate command. A failed test starts a
diagnosis/repair cycle; keep the claim in-progress rather than ending the run.
Follow CODEX_WORKFLOW.md's "Validation failures and escalation" rules: inspect
retained logs/artifacts and implicated code, record an evidence-backed diagnosis,
attempt a minimal scoped repair, and rerun the approved checks. Continue from new
failure evidence while supported scoped next steps and quota remain. Do not mask
product defects by weakening/skipping tests or changing timeouts without evidence.
Before escalating, at least one scoped repair must have been attempted unless a
demonstrated access, authority, prerequisite, or quota constraint prevents it.
Every escalation must provide a retained message file with the failed command and
revision, evidence paths, diagnosis, attempted repairs and results (or why an
attempt was impossible), the exact blocker and why authorized alternatives cannot
resolve it, and the action needed to resume. Use needs-input for a specific missing
decision/access/authority, usage-wait for quota, and stopped only for an execution
or prerequisite failure that cannot be repaired within scope. A test failure,
unknown cause, or failed first repair alone does not justify stopping or requiring
operator recovery. Never end with only "validation failed" or "investigate next".
On Windows, the restricted process job can prevent Playwright from cleaning up its
own generated server. If needed, request the saved automatic review for the exact
disposable helper validation command; do not add writable roots or bypass a failed
result. Validation streams to a retained log and bounds its own process tree.
Review the final diff and show that the original reported behavior is corrected;
agent-authored criteria and passing baseline tests are supporting evidence.
Resolve required Test feedback, synchronize affected documentation, and complete
and archive the implementation plan only when its acceptance criteria are met.
Make final commits and validate the exact clean revision. Create the PR at this
point with Closes #N, or update an existing draft. Use helper deliver for the
validated commit, then helper ready to
mark the PR ready and checkpoint needs-review with its PR number and a concise
issue comment. If blocked on a material decision, checkpoint needs-input with one
question, choices, recommendation and impact; trusted replies are picked up later.

Only notify Joe on a new ready PR, real blocker, required recovery or meaningful
failure. Do not emit repetitive progress summaries when the queue is unchanged.
