# Zet agent knowledge index

Current character source and completed-image policy is in
[ADR 0045](DECISIONS/0045-finished-image-source-policy.md). It supersedes
conflicting batch-overlay and historical-lineage descriptions in older notes.

Read [AGENTS.md](../AGENTS.md) first. Select only the documents relevant to the task, then verify their source and tests. Current ownership and maintenance navigation were reconciled on **2026-12-02**. Dated component notes preserve earlier implementation/validation evidence and may describe retired behavior; use the current entry points in [CODE_MAP.md](CODE_MAP.md#current-maintenance-routes) first.

The V5 history recovery on 2026-10-11 restored the approved fast E2E suite and retired the former Python/browser suites and CI gates; S4 was added to the baseline on 2026-10-16. [Testing](Testing.md) owns the twenty approved scenarios, isolated fixture/reset behavior, optional live check, and coverage policy. Component/code-map verification now refers to that baseline and names uncovered contracts. Earlier results in completed plans and Git snapshots remain historical evidence, not current commands or outstanding failures.

## Task navigation

| Task/question | Read first | Follow with |
| --- | --- | --- |
| Stage saved work and run a worktree against dev data | [Dev environment](DEV_ENVIRONMENT.md) | [Data model](DATA_MODEL.md), [queues](COMPONENTS/QUEUES.md), [invariants](INVARIANTS.md) |
| Understand the system or add a subsystem | [Architecture](ARCHITECTURE.md) | [Code map](CODE_MAP.md), relevant component |
| Find a feature, its callers, and regression tests | [Code map](CODE_MAP.md) | Matching component and source |
| Maintain the active Character, Narrative or queue/recovery path | [Current maintenance routes](CODE_MAP.md#current-maintenance-routes) | Owning component, source and mapped existing scenario |
| Change identifiers, storage, or configuration | [Data model](DATA_MODEL.md) | [Invariants](INVARIANTS.md), [library](COMPONENTS/LIBRARY.md) |
| Change monitoring, indexing, polling, or idle disk access | [ADR 0091 guidance](DECISIONS/0091-idle-collection-and-storage-health.md#guidance-for-future-changes) | [Storage recovery](COMPONENTS/STORAGE_RECOVERY.md), [library](COMPONENTS/LIBRARY.md), [shared AI jobs](COMPONENTS/AI_JOBS.md) |
| Change character or scene prompts | [Prompts](COMPONENTS/PROMPTS.md) | [Narrative](COMPONENTS/NARRATIVE.md); [Scene Builder](COMPONENTS/SCENE_BUILDER.md) for historical structured-workflow context |
| Author reusable narrative studies | [Narrative](COMPONENTS/NARRATIVE.md) | [Data model](DATA_MODEL.md), [ADR 0082](DECISIONS/0082-narrative-study-ownership.md) |
| Create a character and run its first Body and Head jobs | [Character Wizard operator guide](CHARACTER_WIZARD_GUIDE.md) | [Local characters](COMPONENTS/LOCAL_CHARACTERS.md) |
| Create and operate a Minor Character workspace | [Minor Characters guide](MINOR_CHARACTERS_GUIDE.md) | [Local characters](COMPONENTS/LOCAL_CHARACTERS.md) |
| Draft, review and publish a Narrative storyboard | [Story wizard guide](STORY_WIZARD_GUIDE.md) | [Narrative](COMPONENTS/NARRATIVE.md#dedicated-narrative-authoring-pages) |
| Draft a costume and run a private FRONT test | [Costume Wizard guide](COSTUME_WIZARD_GUIDE.md) | [Local characters](COMPONENTS/LOCAL_CHARACTERS.md) |
| Change local character generation/review | [Local characters](COMPONENTS/LOCAL_CHARACTERS.md) | [Queues](COMPONENTS/QUEUES.md), invariants |
| Debug jobs, restart recovery, or missing images | [Queues](COMPONENTS/QUEUES.md) | [Development](DEVELOPMENT.md), owning workflow |
| Capture and restore a selective Zet library backup | [Library backup](LIBRARY_BACKUP.md) | [Library](COMPONENTS/LIBRARY.md), [fault-tolerant backup plan](../plans/completed/issue-300-fault-tolerant-library-backup.md) |
| Troubleshoot LAN/Tailscale HTTPS, DNS, certificates, or Caddy | [HTTPS troubleshooting](LAN_HTTPS.md) | [Development](DEVELOPMENT.md), deployment plans |
| Plan a substantial change/refactor | [Plan convention](../plans/README.md) | Architecture, relevant invariants, [decisions](DECISIONS/README.md) |
| Select an assistance, narrative study or story wizard milestone | [Assistance master roadmap](../plans/active/zet-assistance-roadmap.md) | Linked milestone issues, the [story wizard guide](STORY_WIZARD_GUIDE.md), LLM roles, Narrative, and the roadmap discovery log |
| Select validation, debug E2E, or inspect the seed | [Testing](Testing.md) | [Development](DEVELOPMENT.md), code-map scenario/gap references |
| Maintain scheduled issue worker or release recovery | [GitHub task workflow](GitHub_Task_Workflow.md) | Worker bridge, project board synchronization, deployment |
| Design or align dashboard visuals and interaction behavior | [UI style guide](UI_STYLE_GUIDE.md) | [Dashboard UI](COMPONENTS/DASHBOARD_UI.md), relevant controller and shared CSS |

## Document ownership

| Document | Primary purpose / questions answered | When to read |
| --- | --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Boundaries, initialization, communication, execution lifecycle | First system-level work |
| [CODE_MAP.md](CODE_MAP.md) | Where to change behavior, callers, tests, likely impact | Before locating implementation |
| [DATA_MODEL.md](DATA_MODEL.md) | Store ownership, formats, identifiers, configuration, compatibility | Any persistent/interface change |
| [INVARIANTS.md](INVARIANTS.md) | Supported contracts, consequences, verification | Before changing a shared assumption |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Setup/run/check commands, observed results, debugging and gaps | Environment or validation work |
| [LAN_HTTPS.md](LAN_HTTPS.md) | Installed LAN/Tailscale HTTPS pieces, diagnostic commands, renewal, credentials and recovery | HTTPS/DNS/certificate or host service troubleshooting |
| [Testing.md](Testing.md) | Approved fast scenarios, isolated fixtures, optional live check, coverage approval | Before selecting or changing tests |
| [GitHub_Task_Workflow.md](GitHub_Task_Workflow.md) | GitHub capture/evidence, worker/limits/attention, deployment and restoration | Dashboard task reporting and Kanban integration |
| [UI_STYLE_GUIDE.md](UI_STYLE_GUIDE.md) | Target palette, button/glyph vocabulary, cards, review dialogs, action acknowledgement and local feedback | Designing or aligning active dashboard pages; includes current foundations and aspirational standards |
| [COMPONENTS/CANDIDATE_BOARD.md](COMPONENTS/CANDIDATE_BOARD.md) | Shared Render Controls, cards, review dialog, comparison and zoom, and workflow adapter contract | Designing or changing a Candidate Board |
| [COMPONENTS/LIBRARY.md](COMPONENTS/LIBRARY.md) | Universe binding, authoritative images, derived discovery index | Library/reference/discovery work |
| [COMPONENTS/LOCAL_CHARACTERS.md](COMPONENTS/LOCAL_CHARACTERS.md) | Candidate generation, ranking, human review, selection, publication | Character pipeline work |
| [COMPONENTS/PROMPTS.md](COMPONENTS/PROMPTS.md) | Template compilation, view conditioning, attachment contracts | Prompt changes |
| [COMPONENTS/SCENE_BUILDER.md](COMPONENTS/SCENE_BUILDER.md) | Retiring structured scenes, targets, layout, render and review | Retired workflow, migration history and offline geometry archive; no maintained scenario |
| [COMPONENTS/NARRATIVE.md](COMPONENTS/NARRATIVE.md) | Independent narrative authoring, jobs, references and assembly | Narrative workflows |
| [COMPONENTS/AI_JOBS.md](COMPONENTS/AI_JOBS.md) | Shared AI request/collection, queue activity, cached capability catalog and model popup | Any active AI workflow |
| [PIPELINE_LLM_REQUIREMENTS.md](PIPELINE_LLM_REQUIREMENTS.md) | Pipeline LLM task inventory, image inputs, provider requirements, and context estimates | Selecting or testing pipeline models |
| [COMPONENTS/QUEUES.md](COMPONENTS/QUEUES.md) | File Proxy/manual protocol, harvesting, receipts, process recovery | Async work and integrations |
| [DECISIONS/README.md](DECISIONS/README.md) | ADR convention and evidence-backed decision records | Significant design choices |
| [plans/README.md](../plans/README.md) | Executable plans, Luna sized packets, active/completed lifecycle | Substantial implementation |

## Other documentation

- [Dashboard UI](COMPONENTS/DASHBOARD_UI.md): responsive shell, image review, card semantics, touch image input, and isolated screenshot inspection.
- [Character pipeline validation and polling inventory](CHARACTER_PIPELINE_VALIDATION_POLLING_INVENTORY.md): historical batch-workflow review; its removed browser/router sources are not active implementation entry points.
- [AI ownership maintenance results](../plans/completed/ai-ownership-maintenance.md): inspected retirement boundary, preserved compatibility consumers, completed refactors and validation limits.

- [README.md](../README.md) and [Tutorial.md](../Tutorial.md): installation/product usage. Some descriptions predate the current production renderer; verify against [local characters](COMPONENTS/LOCAL_CHARACTERS.md) and code.
- [.github/CODEX_WORKFLOW.md](../.github/CODEX_WORKFLOW.md): issue selection and delivery when that workflow is explicitly requested.
- `Docs-Joe/`: preserved design/research material. Useful intent sources include [V5 direction](../Docs-Joe/Zet%20V5%20Realignment.md), [library proposal](../Docs-Joe/Library%20Structure.md), [view tagging](../Docs-Joe/ZET_View_Conditioned_Template_Tagging_Spec.md), [Narrative phase 2](../Docs-Joe/Narrative_Scenes_Phase_2.md), and [reference caching](../Docs-Joe/ComfyUI_Reference_Cache.md). Proposals are not evidence that a feature is implemented; `Docs-Joe/archive/` is historical.

Keep links repository-relative, use stable module/symbol references, and maintain the document that owns the changed concept. See AGENTS for the before/during/after maintenance workflow and Development for known verification gaps.

## Removable storage recovery (2026-10-17)
[Storage recovery](COMPONENTS/STORAGE_RECOVERY.md) owns outage classification, local evidence, startup/polling reconciliation, fresh attempts, and verification limits.

## Repository-managed LLM roles (2026-10-22)

[LLM roles and Qwen guidance](COMPONENTS/LLM_ROLES.md) owns the complete call inventory, model inheritance, Config indicators, repo-owned skill updates and frozen guidance. Consult it for prompt-writing/review or Config role changes, then follow the linked source registry and shared AI-job boundary.
