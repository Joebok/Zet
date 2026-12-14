# Retire stale claims for closed issues

Status: active
Related issue: [Zet #156](https://github.com/Joebok/Zet/issues/156)

## Goal

Allow an operator to clear an interrupted local worker claim after its issue was
closed by the validated merged PR, while preserving the retained delivery history.

## Current behavior

The issue worker's general reconciliation handles `needs-review` claims only.
`recover` transitions an issue to `needs-input`, which fails for a closed issue.
The dashboard therefore continues to show an interrupted claim and the claim
blocks new pickup.

## Implementation

- Add targeted `reconcile --issue N --confirm-stopped`.
- Verify matching active and history records, successful validation, closed issue,
  and merged PR base, branch, and SHA before atomically marking local records
  completed.
- Document the recovery command.

## Validation

Run the existing targeted repository checks and inspect the final diff.

## Progress

The old worker was confirmed stopped. The retained claim was reconciled locally
against closed issue #156 and merged PR #158 before code changes. Implementation
is in progress.
**Progress and results**

The old worker was confirmed stopped. Reconciled issue #156 locally after
verifying its active claim and history matched, issue closure, successful
validation at the retained revision, and merged PR #158 branch, main base, and
head SHA. The targeted CLI now requires explicit issue selection and
`--confirm-stopped`, validates those same delivery records, then atomically marks
both local records completed. Existing broad reconciliation remains unchanged.

Validation passed: CLI help exposes the new arguments, Python compile checks for
both changed modules, and `git diff --check`. No permanent tests were added or
run. The end-to-end reconciliation guards still need disposable scenario
verification before delivery.
