# 0065 - AI job deletion follows the confirmed command
Status: accepted locally
Date: 2026-12-03

## Context

The AI Queue shows Delete for `HARVEST_FAILED` and `RECOVERY_REQUIRED` rows.
Deletion then re-inspected the job and applied another status allowlist, which
could disagree with the displayed state. It also rejected Ask or Running folders
after the user had confirmed deletion. A saved job with a Superseded marker and
missing transport evidence demonstrated the status disagreement.

## Decision

The queue's displayed eligibility controls whether the UI offers Delete. Once the
user confirms the command, the cleanup service does not apply a second workflow
status gate. It commits the existing durable `DeletedJobs` marker immediately,
including when transport work has become active.

When Ask or Running folders remain, disk cleanup waits. Coordinator sweeps retry
after transport releases those folders. The marker immediately hides and fences
the deleted identity so late answers cannot be applied or republished.

Identifier validation, explicit foreign-producer rejection, folder identity checks,
path containment and link checks remain. Cleanup continues to target only known
job paths and preserves library images and domain workflow records.

## Consequences

A worker already executing may consume resources and finish after Delete. The
deletion marker prevents Zet from adopting or applying that job's result. Cleanup
completes when queue storage is available and transport releases active folders.
This decision supersedes the status allowlist and active-work refusal in
[ADR 0019](0019-failed-ai-job-deletion.md), while retaining immediate marker
commit and deferred cleanup from [ADR 0034](0034-immediate-ai-job-deletion.md).

## Validation

Implementation verification is recorded in the AI Queue deletion plan.
