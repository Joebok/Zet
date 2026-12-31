# Zet project instructions

## Project and knowledge entry point

Zet is a local creative-production dashboard for character references, illustrated scenes, and zines. FastAPI presents Python services over universe-scoped files and an entity image library; AI work is dispatched through filesystem queues or the Narrative Codex integration.

- Before significant changes, consult [Docs/INDEX.md](Docs/INDEX.md), select the relevant documents, then inspect authoritative code and tests. Documentation is a navigation aid; investigate contradictions rather than assuming either old notes or filenames describe current behavior.
- Start from [current maintenance routes](Docs/CODE_MAP.md#current-maintenance-routes) for implementation ownership and related tests before using dated implementation notes. Historical plans and validation records describe their recorded revision; they do not establish current behavior or unresolved failures. Do not read the entire knowledge base for every task or make speculative changes based on undocumented assumptions.
- Essential commands from the repository root: `npm run test:e2e`; `git diff --check`. The approved testing baseline and live-check boundaries are in [Docs/Testing.md](Docs/Testing.md). Run the dashboard with `python3 -B -m zet.web.app --config config.toml --host 127.0.0.1 --port 8081` when authorized to use that library. Setup and command verification are in [Docs/DEVELOPMENT.md](Docs/DEVELOPMENT.md).

## Scope

- Apply the global Coding Ethos and working agreements. Zet-specific requirements establish additional architectural, operational, and approval boundaries.
- Treat the request's intended outcome, relevant context, constraints, and success criteria as the scope boundary.
- Codex owns technical investigation, implementation choices within the authorized scope, validation, and affected documentation. Resolve routine engineering decisions from repository evidence. Ask Joe for product intent, creative judgment, or decisions that cross an established approval boundary.
- Related refactoring, consolidation, and supporting changes are authorized when they directly contribute to a durable solution and remain proportionate to the requested work.
- Exclude unrelated cleanup, modernization, renaming, reformatting, warning fixes, and refactoring.
- Use the code map, symbol searches, and authoritative callers to investigate implementation ownership, existing capabilities, and related workflows. Expand investigation when evidence warrants it; do not read or summarize unrelated code.
- Ask one concise question only when a material ambiguity or blocker cannot be resolved from the repository. Do not invent APIs or add unapproved placeholders.
- Do not use subagents unless the user explicitly requests them.
- When starting authorized issue work, including investigation or plan preparation, apply `in-progress`; the board Action owns Status/Horizon synchronization. Use command-line tools for GitHub work and trust successful command results without browser spot-checks, Action polling, or separate transaction read-backs. Investigate reported failures or discrepancies through the command line; report unsupported actions to Joe instead of switching to the browser. For required plan approval, link the reviewable plan and apply `needs-input` plus `plan-ready` (helper checkpoint `--plan-ready`). Follow [issue progress and plan review](.github/CODEX_WORKFLOW.md#issue-progress-and-plan-review), including approval, resumption, visible attention, and synchronization failure rules. Joe's `Ready to ship` and `On Test` stage decisions remain manual.
- When working issues, setting a GitHub project item's Status to `Done` also requires setting its Horizon to `Done` as part of normal completion processing. Follow [issue completion](.github/CODEX_WORKFLOW.md#issue-completion); trust successful commands and the board Action without separately reading back saved values.
- Follow [branch testing and delivery](.github/CODEX_WORKFLOW.md#branch-testing-before-pr-delivery): requested Test acceptance precedes final PR delivery and does not require merging the issue branch. Complete the implementation plan and final validation before delivery; production uses merged main. That workflow records the current Test updater limitation and deployment authority.

## Testing

- Zet is a personal application run on one machine. Prefer a few representative end-to-end task tests over extensive unit coverage.
- Reuse the approved end-to-end scenarios. Do not automatically add a test for every change or defect.
- Get Joe's explicit approval before adding permanent tests, introducing scenarios, or materially expanding coverage. State which user task the proposed test covers and why existing scenarios are insufficient.
- Disposable tests are allowed.
- Approval applies only to the named tests or scenarios. [Docs/Testing.md](Docs/Testing.md#maintained-e2e-baseline-2026-11-23) owns the current approved scenario inventory, recorded expansion, and separately invoked live Narrative check.
- Repair existing tests when needed to preserve their approved purpose.
- Do not add coverage targets, exhaustive permutations, snapshot suites, test frameworks, or dependencies without approval.
- Exercise story and scene workflows through the Narrative Scenes dashboard, `/api/narrative`, and `NarrativeStories` storage. Do not add tests for the retiring Scene Builder or local scene-batch workflows.
- Keep fast test runs isolated from the normal library, queue, machine indexes, and live model/render services. Run the optional live check only when Joe requests it.
- Get Joe's explicit approval before copying full Universe data to the DEV or other environments.

## Architecture

- Put reusable Zet behavior in `zet/services`, `zet/repositories`, `zet/models`, or pipeline scripts.
- Before adding reusable behavior, locate its current owner through the code map and authoritative callers. Extend that owner where the contracts match. Keep workflow-specific eligibility and persistence policy with the domain service. Centralize service construction while keeping instance lifetime, universe binding, and locking explicit.
- Keep `zet/web` limited to FastAPI routes, presentation, browser interaction, and calls into backend services. Do not place file discovery, pipeline transitions, prompt review, render orchestration, or other reusable business logic there.
- Expose new dashboard workflow actions through `ZetApp`, `AssetRef`, or a focused service before calling them from the web layer.
- The Streamlit dashboard and standalone Render Console are retired; do not add functionality to them.
- Preserve universe isolation, queue ownership and attempt fencing, locked-image integrity, serialization versions, and ordered image bindings; see [Docs/INVARIANTS.md](Docs/INVARIANTS.md).
- Traditional character generation is retired. Active local character workflows reuse compilers but have independent run/selection storage. Narrative scenes are independent of Scene Builder. Follow the relevant component document before crossing these boundaries.
- The entity library's `catalog.sqlite3` is authoritative; the machine-local library index is derived. Never treat their rebuild or migration procedures as interchangeable.
- Do not infer that code is unused from its filename, age, or an unmounted route. Before retirement, trace direct and dynamic callers, startup/recovery, browser entry points, migration tools, and saved-record consumers. Record what will be removed, what must remain, and why. Keep compatibility adapters narrow and document their surviving consumers.
- Before creating a new service, helper, workflow handler, validator, or persistence mechanism, investigate equivalent or substantially similar behavior elsewhere in Zet. Reuse or extend its authoritative implementation when appropriate.
- When implementing behavior that applies to multiple workspaces or workflows, consider shared ownership and consistent behavior across those consumers. Do not create independent implementations solely because the current request names only one workspace.
- Distinguish genuinely shared behavior from superficially similar behavior with different domain contracts. Consolidate the former without erasing the legitimate distinctions of the latter.

## Pipeline guards and polling

- Apply strict validation while preparing, queuing, harvesting, and placing an image: preserve universe isolation, ownership, attempt fencing, ordered bindings, and harvest receipts. New character requests use current governing masters and eligible same-mode references; retries use their frozen inputs.
- Treat a harvested image’s prompt and captured inputs as its production record. Do not block selection or locking because its former sources, templates, rankings, or image hash differ from current values. Require ownership, slot membership, an available image, lock protection, and the publication transaction. Retain the exact prompt with a new lock.
- Report an observed saved-source difference only as a persistent FYI on the affected image. Do not turn it into an error, work item, automatic deselection, or lock blocker.
- Preview every selected or locked image affected by a bulk destructive action. Require explicit approval for each effect and recheck the effects on the server before committing.
- Poll compact progress only while visible work is active; refresh detail when it settles. Refresh idle views on entry, relevant actions, tab return, or explicit request. Avoid routine completed-image lineage scans and full-library checks.
- When changing these paths, validate the transport boundary and one representative completed-image case with the smallest approved or disposable checks. Do not add recurring validation, polling, or permanent test scenarios by default. Follow [ADR 0045](Docs/DECISIONS/0045-finished-image-source-policy.md) where older lineage guidance conflicts.
- Follow [ADR 0091](Docs/DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes) for monitoring, indexing, and background polling. Reuse the owning service's wake and recovery paths, and account for disk work when adding timers or status reads.

## Miscellaneous

- Do not use em dashes. Repalce with a standard hyphen when encountered.
- Do not use en dasehs. Replace with a standard hyphen when encountered.

## Runtime and dependencies

### Explicitly authorized deployment

- Keep `ZET_WORKER_MODE=1` for coding, tests and dev sessions. After Joe explicitly authorizes a Production update or Test deployment/start/stop, invoke the wrapper in the primary Zet checkout (`C:\Users\Joe\Projects\Zet`) with `-AuthorizedDeployment` on the first attempt. For Test deployments, pass the issue worktree and full candidate SHA with `-SourcePath` and `-Revision`. Use the commands in [the deployment handoff](.github/CODEX_WORKFLOW.md#authorized-deployment-from-a-coding-shell).
- Do not clear the marker in the calling shell, change the project environment policy, or improvise configuration-loader bypasses. Issue pickup, plan approval, implementation, PR delivery and merge do not themselves authorize deployment. An explicit deployment request authorizes the supported command without a second confirmation; the switch does not grant filesystem access or waive other deployment checks.

### Authorized worktree dev environment

- Coding agents may stage live or test library data into `E:/Zet/Zet_Library_Dev`, run Zet from their selected worktree against the isolated dev session, and submit dev jobs through the installed AI_Proxy service without per-use approval. This includes provider processing and cleanup of dev copies, selected images, and locked images. Live/test source data stays read-only.
- Follow [Docs/DEV_ENVIRONMENT.md](Docs/DEV_ENVIRONMENT.md) for documented commands and boundaries. Never direct a dev run at live/test queues, storage, runtime, or library paths.
- Development sessions must never dispatch downtime-based image renders or scheduled video exports.
- AI_Proxy code, shared registry, and shared service configuration are outside this authorization. Stop and discuss the specific change if dev work depends on them.

### Python Runtime

- All Python scripts must run under Python 3.
- Prefer `python3` when available.
- If `python3` is unavailable, locate a Python 3 interpreter using `python`, `py -3`, or an explicit executable path.
- Before using a fallback interpreter, verify it with:
  `<candidate> -c "import sys; assert sys.version_info.major == 3"`
- Reuse the verified interpreter for all subsequent Python commands.
- Never run an unverified `python` command, because it may resolve to Python 2.

### Dependencies

- Install, restore, or update packages already declared by the project's lockfile when needed for the requested work or approved checks. Do not add, replace, or work around dependencies without Joe's approval.
- The approved `npm run test:e2e` baseline may bootstrap its locked npm dependencies and required Playwright browser automatically through the repository setup script.

## Changes and validation

- Preserve existing style, unrelated behavior, architectural invariants, and established domain boundaries.
- Prefer focused, durable changes over narrow patches or unnecessary rewrites.
- Avoid introducing parallel implementations of existing behavior. Consolidate relevant duplication when doing so is proportionate and supports the requested outcome.
- When modifying shared behavior, identify affected consumers and account for their contracts and expected behavior.
- Run the smallest sufficient set of relevant existing tests or checks under the Testing rules. Report the commands and results; if none can run, state why.

## Planning and knowledge maintenance

- Before creating or editing an issue plan, establish the issue's feature branch in an isolated worktree, including for planning-only requests. Verify the working directory and branch before the first repository write; keep the plan, supporting documentation, implementation and eventual plan archive in that worktree. Do not write issue plans as pending changes in the primary `main` checkout. Follow [planning worktree ownership](.github/CODEX_WORKFLOW.md#planning-worktree-ownership).
- Before substantial features, complex bug fixes, cross-component changes, or refactors, write or update a plan in `plans/active/` using [plans/README.md](plans/README.md). Break implementation into Luna sized work packets with files, dependencies, acceptance checks, and validation. Trivial edits do not require a formal plan. Writing a plan does not itself authorize implementation or delegation.
- Before implementation, identify affected architecture, component, data, invariant, workflow, and code-map documentation after inspecting code/tests.
- During implementation, synchronize the active plan with progress; record discovered dependencies, constraints, deviations, and unresolved contradictions. Avoid unrelated documentation changes.
- After implementation, update only affected knowledge. Update the code map when responsibilities or significant entry points move; add a short ADR for significant durable design choices using [Docs/DECISIONS/README.md](Docs/DECISIONS/README.md). Record observed validation, complete the plan, and move it to `plans/completed/` when done.
- Documentation maintenance is part of significant code changes. Prefer source links and one primary owner per concept; mark uncertainty and untested commands explicitly. Do not duplicate complete schemas or invent historical rationale. Report any documentation that could not be verified or updated.
- Keep AGENTS.md focused on working agreements and durable constraints. Link to the owning documentation for changing inventories, commands, and compatibility details.
- During planning, investigate existing capabilities, implementation ownership, shared behavior, related workflows, and the underlying problem before selecting an implementation approach. Consider whether a modestly broader solution would avoid duplication or foreseeable rework.
- Establish architectural decisions and shared interfaces at the plan level before dividing work into implementation packets. Assign responsibility for shared functionality explicitly so that separate packets do not independently implement equivalent behavior.

## Review and refactoring authority

Routine, task-related refactoring does not require a separate refactoring request or approval when it is a proportionate part of authorized implementation work. This includes extracting reusable behavior, extending existing shared services, consolidating relevant duplication, and correcting implementation ownership.

Broad architectural changes, independent cleanup initiatives, migrations, and substantial refactoring beyond the needs of the current task remain subject to the planning and approval requirements below. All existing project-specific approval boundaries continue to apply.

- `architecture_reviewer`: when the user explicitly requests a deep review, cleanup assessment, architectural review, or refactoring plan, it may inspect broadly; identify dead or duplicate code; compare data models; and propose deletions, migrations, abstractions, or staged refactoring. This is analysis only unless implementation is explicitly authorized.
- `refactoring_implementer`: approval to implement a written plan authorizes its stated implementation scope unless Joe limits approval to particular phases. Plans must identify any required approval gates before implementation. Treat other phase boundaries as progress checkpoints. Request approval for material scope changes and actions outside existing authorization. Keep each phase testable, use relevant validation under the Testing rules, and exclude unrelated cleanup.
- Requirements for destructive actions, external writes, dependencies, and creative-data protection still apply. Approval of a concrete source-deletion manifest authorizes deletion of those named source files; it does not authorize deletion of saved creative data or waive protected-image approval requirements.

## Workflow Command Aliases

The following phrases are shorthand for established workflow instructions. When issued as a standalone command by the user, interpret them as though the user had supplied the full associated instruction. Do not require additional confirmation unless the workflow itself requires it.

### Go go go

The plan is approved. Implement the approved plan through the review handoff. Complete all implementation packets, run the approved validation, fix failures, update affected documentation, commit and push the changes, open or update a draft PR, and update the board.

Continue until the result is ready for my review or you encounter a blocker requiring my decision.

At the handoff, summarize the result, validation, remaining limitations, and recommended next action. Ask whether to proceed with merge or deployment to Test.

Do not merge or deploy until I approve.

## Ollama, Local LLMs, Local Image Generation

- All Zet useage of ollama, ComfyUI, and other local LLM calls needs to go through AI_Proxy and use common services and interfaces within Zet.

## ComfyUI

- Normally ComfyUI is only available via AI_Proxy. If needed to run directly, stop and ask to have ComfyUI Desktop started.

## Final response

- State the result, validation performed, and any blocker or required next action. Omit filler, repeated rationale, and unrelated detail.
