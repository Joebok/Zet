# Worktree dev environment

Status: active planning brief. Implementation has not started.
Related issue/specification: Joe's request in this chat, 2026-12-06.

## Goal

Let Codex run Zet code from a worktree against cloned dev universes under
`E:\Zet\Zet_Library_Dev`. Agents can reproduce live or test jobs with the files,
database records, and assets those jobs need, then use normal AI_Proxy processing
to test and review their changes.

## In scope

- Build reusable staging code for live and test library content, including the
  dependencies needed to reproduce any supported saved job. Determine the exact
  workflow inventory and storage owners from code before defining the packets.
- Run the selected worktree's Zet code against dev data with separate runtime
  state and explicit configuration.
- Give Codex standing authorization, recorded in agent instructions and relevant
  operator documentation, to copy any live/test content into dev and run dev
  workflows through the existing AI_Proxy interfaces without another permission
  request for each use.
- Treat dev data as agent-owned, disposable working material. Agents may remove,
  replace, or restage anything there as their testing needs require, including
  selected and locked copies. No cleanup after use is required.
- Preserve live/test source data. Authorization to copy from these libraries does
  not authorize modifying or deleting their contents.
- Include a Luna sized implementation breakdown with named files, dependencies,
  acceptance checks, validation, and affected documentation updates.

## Out of scope

- Changes to AI_Proxy code or its operational configuration. If dev testing needs
  such a change, discuss its scope and authorization with Joe when it arises.
- Implementing the environment while this planning discussion is in progress.

## Current behavior verified so far

- `zet/services/universe_service.py` discovers universes and binds their creative
  roots. Its binding deliberately leaves the configured queue and shared
  templates external; changing the library root alone does not isolate a run.
- `zet/services/config_service.py` rejects ordinary production configurations in
  issue-worker mode and requires development library/queue roots to sit inside
  the fixture config directory. The new persistent dev layout must work with
  these guards through an explicit supported configuration.
- `npm run test:library` opens an inspection fixture on port 8766. Fast E2E runs
  use isolated fixture state on port 8765. Neither is yet established as the
  requested persistent dev environment.
- The entity library's `catalog.sqlite3` is authoritative. The machine index is
  derived. Staging must preserve that distinction.

## Decisions

**Copied pending jobs wait for the agent.** Joe selected this behavior on
2026-12-06. Preserve copied state and frozen inputs for inspection, but opening
dev Zet, visiting a detail page, startup recovery, continuations, and downtime
rendering must not launch copied pending work. Once the agent chooses a dev
job, its normal downstream processing can proceed through AI_Proxy.

**Dev remains disposable.** Selected and locked copies in dev do not need Joe's
preservation approval before agent cleanup. This exception applies only to
verified dev destinations; source library protections remain in force.

## Proposed approach

Create a dev copy that preserves saved production evidence. Give newly submitted
dev attempts their own request identity and destination routing so dev work
cannot harvest, cancel, or publish a source library's jobs. Keep original source
identity in staging provenance rather than reusing executable queue envelopes.

Use separate library, queue, machine storage, and runtime directories for each
worktree session. Short session roots under the dev directory can contain a
config, library container, queue, storage, and runtime as siblings. This layout
can satisfy existing development config guards without weakening them.

The existing live test helper demonstrates running the installed AI_Proxy code
with a generated registry, private queue, and private runtime configuration.
Native `ai_ollama`, `ai_codex`, and `ai_comfyui` workers process requests prepared
by the selected Zet worktree. Consider this supported launch mechanism for dev;
do not change the AI_Proxy checkout, shared registry, or running production
service. Provider lifecycle and endpoint compatibility still need verification
before implementation chooses exact launch settings.

For initial staging, consider accepting a source job or universe selector and
copying the whole owning universe plus its relevant machine-local job evidence
and external assets. This is simpler and less likely to omit indirect references
than separately implementing a minimal dependency collector for every workflow.
It uses more disk and copying time. Selective copies can be an optimization later
if Joe accepts full-universe staging as the initial reliable fallback.

```mermaid
flowchart LR
    source[Live or test universe and saved job inputs] --> stage[Read-only source snapshot]
    stage --> dev[Disposable dev session]
    worktree[Selected Zet worktree] --> dev
    dev --> held[Copied pending jobs held]
    held --> choose[Agent chooses a job]
    choose --> proxy[Existing AI_Proxy code with dev queue]
    proxy --> result[Results published only into dev]
```

### Additional current behavior verified

- `zet/web/app.py` starts recovery, the AI coordinator, and video downtime work.
  The coordinator also runs recovery and downtime rendering during sweeps.
  Simply omitting copied queue folders cannot guarantee copied jobs stay held.
- `zet/services/ai_workflow_service.py` persists resumable continuations outside
  the creative universe and derives child request identities from workflow IDs.
  Staging needs those saved inputs when reproducing continuation failures, and
  new executions need a dev identity.
- `FileProxyClient` namespaces transport by subscriber ID; output routes and job
  receipts live in machine-local state. Copying a universe directory alone does
  not capture every saved job dependency.
- The AI_Proxy registry has native provider workers and retained compatibility
  workers that can launch Zet code through `ZET_PROJECT_ROOT`. Dev must prepare
  native requests from its chosen worktree, or explicitly bind any required
  compatibility worker to that worktree and dev config.
- Repository config currently selects `D:/Zet/AppData` and `D:/Zet/AI_Queue` on
  Windows. Some documentation still records E: locations. Discover source roots
  from the selected source config, rather than assuming either documentation or
  the available workspace root list establishes the current source paths.

## Open questions

- Is copying the whole owning universe acceptable when staging a single job,
  or must the initial implementation copy only that job's dependencies?

## Reported filename-length issue

Joe reports that copying a live universe into the test library fails because
filenames would be too long. The failed command and paths have not been
inspected, so the cause is unverified. Include long-path support and actionable
copy failures in dev staging; track any broader live-to-test copying repair as
separate work unless it becomes a required dependency of dev staging.

## Remaining investigation

- Trace configuration, runtime state, process leases, worker guards, and queue
  registration so a worktree runs independently without changing AI_Proxy.
- Inventory saved workflow jobs and their typed references, SQLite stores,
  templates, completed outputs, and frozen inputs. Compare full-universe copying
  with focused job staging before selecting the smallest reliable design.
- Check source snapshot consistency and read-only copying, path rebasing,
  universe ownership, cloned job recovery, and destination deletion guards.
- Identify affected architecture, component, data, invariant, workflow, code-map,
  testing, and agent documentation. Define validation using existing scenarios
  and disposable checks; permanent coverage expansion still requires approval.

## Progress and decisions

- 2026-12-06: Created this fresh local brief under the repository's required
  `plans/active/` convention. Inspected knowledge navigation, plan conventions,
  universe binding, development config guards, and testing entry points.
- 2026-12-06: Recorded Joe's choice to hold copied pending jobs until the agent
  chooses to execute them. Traced automatic recovery, continuation identity,
  machine-local routes and receipts, and the existing private-proxy launcher.
- Planning changes are confined to this brief. Existing unrelated edits remain
  untouched. No library copy, dev startup, AI submission, or test run performed.
