# 0075 - Worktree dev staging and explicit activation

Status: accepted locally by Joe on 2026-12-06. Isolation review and disposable
operational checks completed the same day; real provider replay remains untested.

## Decision

Worktree reproductions use an agent-owned dev session rooted beneath
`E:/Zet/Zet_Library_Dev`. Source discovery reads the selected live/test TOML
configuration without starting Zet against source data. The session has a
separate creative library, queue, application storage, and generated private
AI_Proxy runtime. Recovery state stays under the matching C: runtime directory.

Prefer focused owner staging for supported workflows. A full selected-universe
copy is an authorized fallback when ownership or dependencies cannot yet be
proven; its exclusions remain limited to known generated or transient files.
Every copied item carries source, destination, reason, size, and SHA-256 data in
the session manifest. Known machine artifacts are regenerated; unknown files
are not excluded by filename alone.

Pending Ask/Running bundles are stored as inert evidence. Explicit activation
copies one selected task and its producer route into the private dev
transport, rebases typed outputs to the dev universe, and adds its ID to the
persistent selection record. Fresh producer metadata uses the private inventory.
The source ID remains within the isolated queue namespace. Source Answer data is
never copied. Before first launch, preparation cancels other copied execution owner state
once and saves changed originals as evidence. It writes ordinary continuation
cancellation markers into the bound universe's private recovery namespace.
Selection closes at preparation; choosing other source work requires a new
session. This replaces recurring Dev eligibility filters in production owners
and the coordinator. New Dev submissions retain ordinary collection/recovery.

The queued-slot cancellation API requires an owned published Ask. Invoking it
against source transport would affect source jobs; copied owners intentionally
have no such bundle in Dev. Preparation therefore settles only copied owner
records offline. Completed image bytes and bindings remain intact. Typed paths
are rebound before use, including missing outputs; unsafe external paths fail
preparation. Every managed config destination is validated, and Image Generation
scratch work and cleanup use a private runtime workspace.

Agents may discard any dev content, including selected and locked copies. The
live/test source library and queue remain read-only. Existing AI_Proxy provider
processing is authorized for dev work. Editing the AI_Proxy checkout or shared
service configuration requires a separate discussion.

## Consequences

First populated use (2026-12-06) distinguishes compiler source provenance from
executable paths. External paths in known compiler fragments and source-hash
records are retained as `dev_source_reference` with an empty active path and
noneditable fragments; original records remain under session evidence. They do
not grant access to edit former release files. Fresh compilation uses the selected
worktree. Saved local Wizard image URLs are URL references, while other external
filesystem destinations and traversal remain rejected. An explicit
`stage-universe --exclude-deleted` option avoids copying archived deletions for
active UI work; full-copy behavior remains the default.

- Disposable checks cover staging, cancellation, activation, output placement,
  source preservation, and private launch/stop/restart. Real provider replay
  remains operational follow-up. The 20 approved fast E2E scenarios pass.
- Full-universe fallback may be slow. Same-session appends avoid recopying the
  universe and report copy progress.
- The known filename-length failure from live-to-test copying has not been
  diagnosed. Dev file operations use Windows extended paths and report path
  errors; system-wide path settings and the separate copy workflow are outside
  this decision.

See [the operational guide](../DEV_ENVIRONMENT.md), [data model](../DATA_MODEL.md),
and [completed implementation plan](../../plans/completed/worktree-dev-environment.md).
