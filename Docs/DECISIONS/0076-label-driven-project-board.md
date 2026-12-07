# 0076 - Label-driven project board synchronization

Accepted and implemented: 2026-12-07. Hosted activation and event updates verified.

## Context

Restricted workers can edit issue labels and comments but cannot write project
fields through the connector or Zet bridge. A worker claim or `in-progress` label
therefore did not establish a board Status. Joe needs visible attention indicators
and automatic Status/Horizon upkeep, with two manual release-stage decisions.

## Decision

One GitHub Action owns project-field writes, using current issue state and shared
workflow labels. It runs a focused service/CLI without ZetApp, library access, or
local claim storage. A dedicated project token stays in repository Actions secrets.
The worker keeps its existing local `needs-input` state and adds `plan-ready` to
distinguish plans awaiting approval. Status board cards show Attention and Labels.

Preserve Joe's manual `Ready to ship` and `On Test` stages. Set active Horizon to
`Now`; every closure sets Status/Horizon `Done`; reopening resets to later pickup.
Use the same mapping for event updates, one initial repair, and manually requested
repairs. There is no scheduled reconciliation. Read fields back and report partial
failures rather than treating label or mutation success as synchronization.

## Consequences

Both direct and scheduled workers can use existing issue-label tools. No project
credentials or broader API permissions are added to the local worker bridge.
Hosted activation depends on the secret and default-branch workflow. Missed events
or expired credentials require a manual repair. Board visibility must be verified
in the actual saved view in addition to checking the API values.

[Workflow instructions](../../.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review)
own operating rules and setup. The
[completed plan](../../plans/completed/label-driven-project-board-sync.md) records
the initial repair, credential correction, and successful hosted lifecycle checks.
