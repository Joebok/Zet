# 0092 - Remove dashboard issue capture and attention
Status: accepted
Date: 2026-12-25

## Context
Dashboard issue capture and polling duplicated direct GitHub issue and review workflows. Capture depended on a broad browser context and screenshot publication surface. The scheduled issue worker already owns issue pickup, scoped updates, delivery and board synchronization.

## Decision
Remove issue creation, evidence upload, task context providers, queue/status polling and task controls from the dashboard. Users create and review GitHub issues directly. Retain the authenticated loopback worker protocol, machine-local claims and delivery receipts, quota reads, project-board synchronization and production release recovery. Preserve existing local data without migration or deletion. Remove the pre-Narrative story Git transport excerpts.

## Consequences
The dashboard no longer publishes user-authored reports or displays issue attention. Issue and PR review occurs directly in GitHub. Browser task-context restoration is retired. Runtime release identity remains local and does not depend on dashboard GitHub polling.

## Verification
The approved 20-scenario E2E baseline covers dashboard workflows. Disposable checks verify removed browser routes, retained worker bridge authentication and unchanged story listing.

## Related sources
- [Issue #298](https://github.com/Joebok/Zet/issues/298)
- [GitHub task workflow](../GitHub_Task_Workflow.md)
