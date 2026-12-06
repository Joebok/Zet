# Temporary validation cleanup

## Goal

Remove the retained downtime validation checkout when convenient, while preserving the main Zet checkout, its dependencies, and its current edits. Provide Joe with a short procedure and, if implemented, a guarded one-time PowerShell script.

Cleanup is optional housekeeping. The retained detached checkout uses disk space and has a Git worktree registration; it does not block a branch or affect ordinary Zet operation. It can remain until the conditions below are met.

Related work: [completed downtime implementation](../completed/downtime-render-limits.md).

## Exact scope

| Item | Approved target or required survivor |
| --- | --- |
| Validation checkout to remove | `C:/Users/Joe/AppData/Local/Temp/Zet-downtime-implementation-ccce59119af24d58a83563c683596ebe` |
| Dependency junction to unlink first | The checkout's `node_modules` junction |
| Shared dependency directory to preserve | `C:/Users/Joe/Projects/Zet/node_modules` |
| Primary checkout to preserve | `C:/Users/Joe/Projects/Zet` |
| Stale local pointer to remove after success | Primary checkout's `.codex_tmp/downtime-worktree-path.txt`, only if it still names this target |

Keep cleanup limited to these named artifacts and the matching Git worktree registration. Other historical worktrees and temporary fixture directories are outside this plan. Production libraries, queues, application data and running production services are unaffected by this procedure.

## Current evidence

Read-only inspection on 2026-12-06, repeated before cleanup execution, confirmed:

- The directory exists, is an ordinary directory, and is registered as a detached linked worktree at `a24035dacba20c4e300fa47104ff2204bf8bd3f2`. Its common Git directory is `C:/Users/Joe/Projects/Zet/.git`.
- The worktree has eleven modified tracked files and no staged changes or non-ignored untracked files. The current comparison has seven files byte-identical, one line-ending-only difference, and three content differences: `config_service.py`, `downtime_render_service.py`, and `zet/web/app.py`. The latter two contain later development-session guards; the older checkout does not contain those guards and must not be launched.
- The eleven modified files are `config.toml`; `zet/services/character_asset_container_service.py`, `config_service.py`, `downtime_render_service.py`, `image_generation_workspace_service.py`, `minor_character_service.py`, `narrative_generation_service.py`, `pipeline_control_service.py`; `zet/web/app.py`; `zet/web/static/zet.js`; and `zet/web/templates/index.html`.
- The validation checkout's ignored `.codex_tmp` contains three disposable helpers: `downtime.config.mjs`, `downtime.spec.mjs`, and `downtime_checks.py`.
- The checkout also contains two ignored, completed local ImageGeneration fixture records under `_state`, each with a 75-byte fixture image and an 874-byte `job.json`. Their prompts identify them as the disposable red-marble-mask check, and their workspace paths point to a separate temp fixture directory. Back up these exact four files without traversing or modifying those external workspace paths. Stop if this exact inventory or record content has changed.
- The ignored `Logs` directory contains one 366-byte `Source_Edits.jsonl` record referring to an E2E workspace outside this checkout. Back up the exact file, and do not follow or edit the referenced path. The ignored-artifact inventory was checked with Git's ignored-status view; `node_modules` remains the known junction.
- Its `node_modules` is a Junction targeting the primary checkout's dependency directory. Removing the junction itself must preserve that target.
- No other process command line referenced the validation path during this inspection. This is a point-in-time observation and does not prove that every terminal's working directory or open file handle is discoverable.
- The feature's approved E2E suite passed in both the validation checkout and the primary checkout. The main implementation no longer needs the temporary checkout.
- The current primary checkout explicitly disables downtime image staging and scheduled video dispatch in development sessions before budget/config reads or job admission. Any cleanup validation must leave the checkout stopped: do not launch the old validation checkout, run a render, dispatch a scheduled video, or touch live/test queues. Verify the guard from source only if needed.

Recheck these facts immediately before applying cleanup. Do not use this historical inventory as proof that the directory has remained unchanged.

## When to run it

Run cleanup at a convenient point after the validation work is finished. Close editors, terminals, test servers and agent tasks using this exact temporary checkout, and run the procedure from the primary checkout. Zet production does not need to be stopped for this cleanup.

The main feature does not need to be committed first if the preservation checks and recovery backup succeed. Keeping a small recovery bundle makes the dirty validation copies recoverable while removing the much larger linked checkout.

| Observed condition | Action |
| --- | --- |
| Expected target, expected repository/HEAD, known files and link target, no active use | Preview, back up, then apply the named cleanup. |
| A process or task uses the temporary checkout | Stop or close that specific work, then repeat the preview. Do not kill all Python or Node processes. |
| New edits, a new commit/branch, unexpected files, lock, submodule or link | Stop and review the difference. Preserve any new work before changing the cleanup manifest. |
| Checkout and matching registration are both absent | Report already cleaned; remove the pointer only if it still names this target. |
| Directory and Git registration disagree | Stop normal removal. Inspect the mismatch before choosing a repair; do not run an unconditional global worktree prune. |
| A removal reports a file lock or access error | Leave remaining artifacts intact, close the identified user of the target, and repeat the preview. No automatic elevation or ownership changes. |
| Agent execution is rejected by automatic policy | Stop agent deletion attempts. Joe can use the reviewed procedure in his own PowerShell session, or leave cleanup for later. |

## Proposed procedure and script contract

Use one one-time script, `.codex_tmp/Cleanup-DowntimeValidation.ps1`, plus the instructions in this plan. The helper is implemented and uses only the installed PowerShell and Git. Its real-target preview has passed; no real-target apply has run.

### 1. Preview and preserve

The default invocation reports only. It checks the resolved absolute target against the exact named path, verifies that it is separate from the primary checkout, and validates the common Git directory, detached HEAD, registration and current inventory. Read the junction without traversing it and confirm its exact target. Inventory other reparse points without following them; stop if unexpected ones exist.

Report detected users of the target and ask Joe to close any terminal/editor task whose use cannot be detected automatically. Do not treat process discovery as a complete open-handle check.

Before an apply run, record primary-checkout status and hashes of the affected implementation files and a shared-dependency marker such as `node_modules/@playwright/test/cli.js`. Save a small recovery bundle outside the directory being removed, under the primary checkout's ignored `.codex_tmp/validation-cleanup-backup/<timestamp>/`. Include the validation HEAD, Git diff, exact copies and hashes of its eleven modified files, the three disposable helpers, the four fixed fixture-state files, the source-edit log, and the preview report. Verify the copies before removal. Do not copy the junction's target or follow any fixture/log-record external paths.

Unexpected files or changes require review rather than being silently added to the deletion set. Keep the recovery bundle after cleanup; Joe can discard it later after the relevant implementation is safely preserved or committed.

### 2. Apply the named removal

Require an explicit `-Apply` switch. Recheck the target, current file hashes and junction immediately before mutation. Apply the following operations in order in one PowerShell session:

1. Unlink only the exact `node_modules` junction with native PowerShell. Use its literal path and do not recurse into the shared target. Confirm that the junction is absent and the primary dependency marker still exists with the same hash.
2. Ask Git to remove only the exact validation worktree. A single `--force` is needed for the eleven known disposable modified copies after they have been backed up. Do not use a second force to override a worktree lock.
3. Verify that the validation directory and its registration are absent.
4. Remove the primary checkout's pointer file only when its current contents still equal the removed validation path.
5. Record completion and the recovery-bundle path in the report and related downtime implementation plan.

Proposed core removal commands, shown for review only, are:

```powershell
Remove-Item -LiteralPath 'C:\Users\Joe\AppData\Local\Temp\Zet-downtime-implementation-ccce59119af24d58a83563c683596ebe\node_modules' -Force
git -C 'C:\Users\Joe\Projects\Zet' worktree remove --force -- 'C:\Users\Joe\AppData\Local\Temp\Zet-downtime-implementation-ccce59119af24d58a83563c683596ebe'
```

These lines are the apply step, not a substitute for the preview, verified backup and junction checks. They have not executed successfully in the agent environment. If any operation fails, stop before later operations and inspect the resulting state before retrying. A retry must accept the expected already-unlinked junction state while still validating the checkout and shared dependency target.

### 3. Manual fallback for Joe

After the script has been implemented and verified, the intended usage from the primary checkout is:

```powershell
Set-Location -LiteralPath 'C:\Users\Joe\Projects\Zet'
& '.\.codex_tmp\Cleanup-DowntimeValidation.ps1'
# Read the preview and resolve any reported blocker first.
& '.\.codex_tmp\Cleanup-DowntimeValidation.ps1' -Apply
```

The script must also document the equivalent step-by-step manual procedure so Joe can inspect each operation. Run in an ordinary PowerShell terminal; this plan requires no administrator session, execution-policy bypass, or changes to machine permissions. If normal local policy prevents running the script, use the reviewed manual procedure within the existing policy rather than weakening it.

The app archive tool was previously attempted after attaching this Git-created worktree, but reported that it was not attached to the current task. The attachment was removed again. Do not depend on that route for this cleanup.

## Luna sized work packets

### WP1 - Prepare the one-time cleanup script and runbook

- Dependencies: this reviewed plan. Joe has already authorized removal of the named temporary validation checkout; do not ask again for that same scope.
- Files/interfaces: new ignored `.codex_tmp/Cleanup-DowntimeValidation.ps1` and this plan's procedure.
- Work: implement default preview, explicit apply, exact-path/repository/HEAD guards, current inventory checks (including the four fixture-state files and source-edit log), verified recovery bundle, junction-only unlinking, Git-owned checkout removal and a completion report. Keep the scope fixed to the named checkout. The old checkout must not be launched and no downtime job may run during validation.
- Acceptance: preview performs no deletion; unexpected state stops apply; a manual fallback explains each action and its stop conditions.
- Validation: parse using PowerShell's built-in language parser and inspect the generated preview on the real target. No real-target apply during script validation.
- Status: complete. PowerShell parser validation and the real-target read-only preview passed. The preview made no changes.

### WP2 - Verify with disposable files and a tiny Git worktree

- Dependencies: WP1.
- Files/interfaces: disposable fixtures outside the real checkout, the script and its report.
- Work: exercise preview and apply against an explicitly isolated fixture using a private test copy of the helper; the delivered script must retain its exact real-target allowlist. These are filesystem/Git cleanup fixtures, not Zet application jobs.
- Acceptance: apply removes the fixture worktree and junction, preserves the junction target and source checkout, and verifies the recovery bundle. Wrong paths, unexpected edits and locked/in-use targets stop safely. Repeated runs and a retry after junction removal report their state without widening deletion.
- Validation: small disposable PowerShell/Git checks and `git diff --check`. No permanent test, dependency, application E2E run, live render or normal-library use is needed for a housekeeping script.
- Status: complete with validation deviation. Automatic approval review rejected the disposable fixture apply command before it ran. Joe then ran the exact-target helper manually; the complete apply, recovery bundle, junction preservation, worktree removal, and postconditions succeeded on the approved target. Separate wrong-path/lock fixture cases were not run.

### WP3 - Perform and verify cleanup at a convenient time

- Dependencies: WP1-WP2 and the conditions under "When to run it".
- Files/interfaces: the exact target and pointer named above, this plan, and the cleanup note in `plans/completed/downtime-render-limits.md`.
- Work: run preview, verify the backup, apply through the agent only if permitted or have Joe run the reviewed manual route. Inspect results after any failure before retrying.
- Acceptance: target directory and matching Git registration are gone; primary source and shared dependencies remain; relevant implementation edits are preserved; the pointer is removed when appropriate; recovery files remain available. Record concurrent primary edits rather than reverting them to force a hash match.
- Validation: exact-path existence checks, `git worktree list --porcelain`, primary `git status --short`, source/dependency marker comparisons, and `git diff --check` for documentation changes. No deployment or application restart is needed.
- Completion: update the prior retained-artifact note, record what was actually removed and any leftovers, and move this plan to `plans/completed/` only after cleanup succeeds.
- Status: complete. Joe ran the helper after the line-ending warning fix. The target directory, matching registration, and pointer are absent; the shared dependency marker and primary checkout remain intact.

## Decisions and remaining uncertainty

The recommended first version is a bounded one-time script and runbook. A general worktree cleanup command, automatic schedule, broad temporary-directory sweep and unrelated worktree retirement would expand scope and are deferred.

Joe approved carrying out this cleanup plan. The helper is under implementation and validation; apply remains gated on a clean preview, verified recovery bundle, and exact-target checks. Agent-side deletion may still be blocked by policy. The manual route avoids depending on that tool capability; it does not require changing security settings.

An agent command to run the disposable fixture apply harness was rejected by automatic approval review as "blocked by policy" before it executed. Joe later ran the exact-target helper manually after the safe-CRLF warning fix. This completed the approved cleanup and verified its actual apply path without weakening policy. Isolated negative-path tests for wrong targets and locks were omitted; this one-off helper will not be reused for other worktrees.

## Execution validation and completion

The cleanup helper passed the built-in PowerShell parser, and the real-target preview validated the worktree/inventory/junction/dependency marker and found no process command line referencing the target. The current dev-mode downtime and video-dispatch guards were checked from source; no application or render job was launched. The disposable apply harness was rejected before execution.

Joe's first local `-Apply` run stopped while capturing `git diff`: Git emitted a safe-CRLF warning to stderr, and PowerShell's `Stop` preference treated it as terminating. The helper was updated to run that read-only diff with `core.safecrlf=false`; parser and preview checks passed again.

Joe's subsequent run completed at `2026-12-06 12:21:18 -08:00`. The target directory, Git registration, and pointer are absent. The shared Playwright dependency marker remains with its original SHA256 `79E23E6A249176295B8490567DAA7717448A75866D6EA6F6B296FF3D23305C69`. The recovery bundle at `.codex_tmp/validation-cleanup-backup/20261206-122108-865/` contains all nineteen expected files plus the preview, diff, manifest, and completion report; every backed-up file and both report hashes passed verification. The primary checkout's two documentation changes were present both before and after cleanup. One empty directory from the failed first attempt remains at `.codex_tmp/validation-cleanup-backup/20261206-121754-023/`; it contains no files and was left untouched.

`git diff --check` passed. No application, render, scheduled video, E2E suite, deployment, or live-library operation was run as part of cleanup. The plan is complete; only the empty failed-attempt directory and ignored helper remain as harmless local artifacts.
