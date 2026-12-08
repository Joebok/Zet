# ComfyUI 0.47.3 compatibility and coordinated update

Status: plan ready for approval; implementation and runtime update not started.
Related issue: [Zet #145](https://github.com/Joebok/Zet/issues/145).
Investigated: 2026-12-07. Zet planning base: `3e71fc39`.

## Goal

Keep Zet image generation working while moving the AI_Proxy-owned ComfyUI
backend from 0.46.4 to a pinned, validated 0.47.3. Fix only demonstrated
compatibility failures, in the repository that owns the failing contract, and
coordinate any necessary Zet/AI_Proxy releases with the backend update.

No breaking Zet call change has been found. This is a validation and rollout
plan with a conditional repair packet, not evidence that an API rewrite is
needed. GPU execution and dependency compatibility remain unverified.

## Verified current behavior

- The installed checkout is `D:/Comfy-Desktop/ComfyUI/ComfyUI`, clean at
  `4fcb66254e833ef1f22a81f8bcdd033b57579618` (`v0.46.4`). Desktop's installation
  record agrees; its cached stable update offer is `v0.47.3`. Its separate
  latest-channel offer is `v0.47.3+30`, which is not this plan's target.
- AI_Proxy source is clean at `c38166364798ede733d61570159f07b238159854`.
  `runtime-config.local.json` selects that ComfyUI checkout and its own `.venv`,
  shared input/output directories, loopback port 8188, shared model paths, and
  `--force-output-rerun`. Record the actual running proxy revision at rollout;
  a clean source checkout does not prove which revision its process loaded.
- Zet's request preparation functions in
  [ai_request_preparation_service.py](../../zet/services/ai_request_preparation_service.py)
  freeze graphs and ordered upload bindings in `ai_request.json` before queue
  publication. [comfyui_workflow_registry.py](../../zet/services/comfyui_workflow_registry.py)
  and [narrative_qwen_workflow.py](../../zet/services/narrative_qwen_workflow.py)
  own active Qwen graph construction. Native execution belongs to AI_Proxy's
  `file_proxy/ai_worker.py:run_comfyui`, not the dashboard or Desktop graph editor.
- AI_Proxy checks node availability, uploads references, records submission
  identity before `/prompt`, waits for keyed terminal `/history`, captures
  `/view`, publishes the result, then cleans the captured managed temp artifact.
  `file_proxy/backend.py`, `http_proxy.py`, `comfyui_artifacts.py` and
  `model_catalog.py` own lifecycle, retained HTTP execution, cleanup and metadata.
- Zet's retained HTTP worker uses
  [comfyui_render_service.py](../../zet/services/comfyui_render_service.py),
  including prompt-specific `/interrupt` and pending `/queue` deletion. Preserve
  this consumer alongside native queued rendering.
- Active Qwen graphs use ComfyUI core nodes `TextEncodeQwenImage21` and optional
  `QwenImage21Cache`. These are in `comfy_extras/nodes_qwen.py`, not third-party
  custom-node packs. Installed ControlNet/IPAdapter packs are not required by
  these active Qwen graphs; their Desktop usability is outside Zet acceptance.

## Upstream assessment

Target: `v0.47.3`, commit `e99239bf30d448c613b640a05e352dfe41d3834f`.
Use that exact tag/SHA; inspect the incremental diff and revise this plan before
selecting a later version. Do not substitute moving `master` or Desktop's latest
channel. Core, frontend and Desktop have separate version numbers.

Sources:

- [Official 0.47.0 notes](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.47.0).
- [Exact installed-to-target comparison](https://github.com/Comfy-Org/ComfyUI/compare/v0.46.4...v0.47.3).
  GitHub's three-dot diff uses a merge base because the release branches diverge;
  the conclusions below use local two-endpoint `git diff v0.46.4 v0.47.3`.
- [Target requirements](https://github.com/Comfy-Org/ComfyUI/blob/v0.47.3/requirements.txt)
  and [release process](https://github.com/Comfy-Org/ComfyUI/blob/v0.47.3/CONTRIBUTING.md#release-process).

The exact tag comparison and disposable AST checks found:

- `execution.py`, `comfy/cli_args.py`, `comfy_extras/nodes_qwen.py`, and
  `comfy_api/latest/_io.py` are byte-identical between installed and target tags.
  Output rerun support and the Qwen dynamic `images.image_N` schema remain.
- Ten relevant HTTP handlers are AST-identical: image upload/view, object info
  and per-node info, history and keyed history, queue GET/POST, prompt POST,
  and interrupt POST. Eight core loader/sampler/image classes are AST-identical.
  The server diff adds a user CSS route, not a changed render API.
- Release notes include partner-node removals/router migrations. Zet's active
  local Qwen graphs do not call those cloud partner nodes.
- There are shared inference changes, including Qwen cache cleanup ordering,
  VRAM/prefetch/casting and quantized operations. A static match cannot establish
  generation success, memory consumption, repeated-run behavior or visual quality.
- Target requirements change frontend `1.59.6 -> 1.59.15`, templates
  `0.11.121 -> 0.11.126`, embedded docs `0.5.17 -> 0.5.18`, PyAV minimum
  `17.0.0 -> 17.1.0`, comfy-kitchen `0.2.41 -> 0.2.42`, and Manager pin
  `4.2.2 -> 4.5`. Check actual installed packages during preparation. Do not infer
  installed versions from requirements, or replace the working Torch/CUDA stack.

Joe's exact displayed warning was not recovered from available logs. The
evidence does not establish which warning he saw. The release policy warns that
commits outside stable tags can break custom nodes; it does not establish a
Zet-specific defect in 0.47.3.

## Desired behavior and acceptance

The pinned backend accepts Zet's unchanged active text and ordered-reference
graphs through AI_Proxy. Native settlement, output download and durable capture
work; repeating a graph regenerates its cleaned temporary output. Prompt-scoped
cancellation and retained HTTP capture keep their existing contracts. A refreshed
catalog contains the actual target model/node metadata. Existing completed and
locked images remain usable independently of current sources and backend version.

## Impact, ownership and constraints

Zet owns graph compilation, reference preparation, frozen bindings and result
application. AI_Proxy owns transport, execution, scheduling, managed process
ownership, catalog refresh and cleanup. ComfyUI owns node implementations and its
Python environment. Keep these boundaries; do not add a second client, generic
compatibility framework, schema migration or version gate without a demonstrated
need. No persistent Zet format change is currently proposed.

Relevant documentation owners: Zet [AI jobs](../../Docs/COMPONENTS/AI_JOBS.md),
[Queues](../../Docs/COMPONENTS/QUEUES.md), [Code map](../../Docs/CODE_MAP.md),
[Testing](../../Docs/Testing.md), [Dev environment](../../Docs/DEV_ENVIRONMENT.md),
and AI_Proxy's provider, managed-runtime, HTTP-transport and development documents.
Update only owners affected by an actual repair or changed operating procedure.

Plan approval authorizes the bounded implementation work below. Before altering
AI_Proxy source, its shared registry/config, dependencies, or the installed backend,
obtain explicit approval for the concrete change and coordinated maintenance
window. Existing Zet dev authorization does not cover these shared changes.
Do not stop services, run Desktop's update, or dispatch live renders while this
plan awaits approval. No permanent tests or new dependencies are requested here.

## Luna sized work packets

### WP1 - Freeze a reproducible candidate and rollback bundle

- Dependencies: plan approval; explicit authorization to prepare the target
  ComfyUI environment and install its declared dependency changes.
- Files/interfaces: this plan and ignored issue evidence; ComfyUI candidate copy,
  environment manifest and Desktop snapshot; AI_Proxy runtime config read-only.
- Work: record full Zet/proxy revisions, installed Python/package/Torch/CUDA
  versions, custom-node revisions, launch argv, model-path file and Desktop
  snapshot ID. Verify 0.47.3 SHA. Stage a separate candidate backend/environment
  with shared model weights read-only and isolated input/output/temp/user paths.
  Preserve a usable old environment, not just its Git tag. Record restore steps
  and snapshot contents; confirm whether Desktop rollback includes packages.
- Acceptance: exact old/new manifests and rollback locations are reviewable;
  normal backend, queues, models and creative files are unchanged.
- Validation: candidate/installed `git status`, `git rev-parse`, interpreter major
  check, package inventory and `pip check`; no backend execution in this packet.
- Status: pending.

### WP2 - Validate the target through an isolated AI_Proxy

- Dependencies: WP1; approval for the candidate proxy runtime/config. Use one
  backend owner and a private queue/runtime; never run competing managed proxies.
- Files/interfaces: ignored candidate config/registry/evidence; existing Zet dev
  session commands and AI_Proxy provider/catalog interfaces.
- Work: stage representative copied Character and Narrative inputs under
  `E:/Zet/Zet_Library_Dev`; launch only through the proxy-owned candidate setup.
  Refresh its catalog. Exercise one text-only render and one ordered two-image
  edit, then a Narrative reference render. Repeat one frozen request graph to
  check PreviewImage regeneration after capture cleanup. Inspect exact prompts,
  binding order, history status, nonempty captured images, receipts and cleanup.
  Exercise prompt-targeted cancellation via the retained HTTP path with private
  work only. Inspect one copied completed/locked image in the dashboard.
- Acceptance: real target execution settles and captures correctly; visual
  output is reviewable; completed-image selection/locking is not source-gated.
  No downtime rendering, scheduled exports or production creative writes occur.
- Validation: retained prompt/history/result evidence and image inspection;
  AI_Proxy's existing isolated settlement/handoff/cache scenario:
  `.venv/Scripts/python.exe -m pytest tests/test_e2e.py::test_comfyui_settlement_handoff_and_cached_result_survive_restart -q`.
  The fake-backend scenario alone cannot establish target GPU compatibility.
- Status: pending.

### WP3 - Repair a demonstrated failure at its owner, if needed

- Dependencies: WP2 evidence; explicit approval before AI_Proxy source/config
  changes, dependencies, or any material departure from these contracts.
- Files/interfaces: Zet compilation in `comfyui_workflow_registry.py` or
  `narrative_qwen_workflow.py`, packaging in `ai_request_preparation_service.py`,
  or retained HTTP transport in `comfyui_render_service.py`; alternatively
  AI_Proxy's `ai_worker.py`, `model_catalog.py`, `backend.py`, `http_proxy.py` or
  `comfyui_artifacts.py`, selected by the demonstrated cause, not all by default.
- Work: reproduce and record the exact rejected input, missing capability,
  failed settlement, or runtime error. Make the smallest durable correction at
  that owner. Preserve immutable queued requests and attempt fencing; never
  mutate/replay an ambiguous submission to make an update pass. Avoid rewriting
  both repositories when only one contract needs correction.
- Acceptance: previously failing task passes with retained before/after evidence;
  same-mode references, ordered bindings and protected-image policy survive.
  If WP2 passes, record this packet as not needed and ship no compatibility code.
- Validation: repeat the affected disposable check and WP2 task; run Zet's
  approved `npm.cmd run test:e2e` for Zet code changes and the relevant existing
  AI_Proxy scenarios for proxy changes; `git diff --check` in changed repositories.
  No permanent coverage additions without separate approval.
- Status: pending, conditional.

### WP4 - Publish the coordinated maintenance candidate

- Dependencies: WP2 passes; WP3 complete or explicitly not needed.
- Files/interfaces: this plan, affected owning docs, issue #145 and any actual
  Zet/AI_Proxy candidate branches/PRs.
- Work: publish exact tested revision tuple, package/snapshot manifest, observed
  results, rollback steps and maintenance sequence. If code changed, finish its
  approved validation and delivery; obtain required merge/deployment approvals.
  If unchanged, explicitly state no Zet/proxy release is necessary. Request
  approval for the pinned installed update and service interruption as one
  concrete coordinated operation. Joe chooses any Test acceptance requirement.
- Acceptance: Joe can approve the specific revisions and interruption; there is
  no placeholder release or unsupported claim of live acceptance.
- Validation: candidate hashes match evidence, plan review, `git diff --check`.
- Status: pending.

### WP5 - Perform the approved cutover and verify or roll back

- Dependencies: explicit installed-update/restart authorization from WP4 and any
  required code merge/deployment approvals. Do not infer this from plan approval.
- Files/interfaces: installed ComfyUI/Desktop snapshot, proxy-owned lifecycle,
  approved release/config tuple and issue rollout evidence.
- Work: prevent new render admission, including downtime work; let admitted
  jobs settle and durably harvest results before stopping the owning proxy.
  Verify no unresolved submission guard; if one exists, use documented owned
  recovery and retain evidence, never erase it. Apply the pinned backend update
  and required packages through the agreed Desktop procedure. Verify Desktop
  has not changed AI_Proxy's configured path/interpreter or left a competing
  backend running. Promote any approved Zet/proxy code/config, restart the owner,
  verify 0.47.3 and refresh the catalog. Run the agreed smoke through AI_Proxy;
  live rendering requires explicit approval, otherwise use dev inputs. Re-enable
  admission only after acceptance.
- Acceptance: exact promoted revision tuple, health/catalog and capture evidence
  recorded; rollback is available and queue ownership remains singular.
- Rollback: stop admission, settle or recover owned work, stop only owned
  processes, restore the saved backend environment and any changed code/config
  tuple, restart and refresh catalog, verify old behavior. Keep all published
  envelopes, terminal outcomes, harvested images and receipts; no automatic replay.
- Validation: owned health/queue checks plus agreed smoke and image review.
  On failure, leave admission held, report the failed condition and rollback
  result, and keep this plan active. Archive only after successful acceptance.
- Status: pending.

## Observed validation and progress

- Investigation only: 30 disposable checks passed under verified Python 3.14.
  Four core files were byte-identical, ten handlers and eight core node classes
  were AST-identical, and eight registered Qwen profiles compiled offline.
  Compiled edit/Narrative graphs preserved two ordered references, optional cache
  insertion and PreviewImage output. The old scene-preview entry has no registered prompt workflow and was not
  counted; the eight checks do not cover generic fallback graphs or legacy adapters.
- Evidence: `test-results/issue-145/compatibility_probe.py` and
  `compatibility.json` in the retained issue worktree. These are disposable,
  ignored artifacts, not permanent tests. Reference fixture bytes were not
  decoded. No backend imports, dependency installs, model calls, service restarts
  or runtime/creative-data changes were performed.
- Fast E2E and AI_Proxy execution suites have not been run for this planning-only
  change. They would not verify target inference without WP2.
- Issue start synchronization succeeded: Action run `47949990528`, saved Status
  `In Progress`, Horizon `Now`, Attention `None`. Set the plan approval labels and
  verify Attention `Needs Joe` when publishing this plan.

## Remaining decision

Approve WP1-WP4 preparation and validation for pinned ComfyUI 0.47.3, including
its isolated candidate environment and private AI_Proxy configuration. Shared
source/config edits, new dependencies beyond the target's declared requirements,
and WP5's installed update/service interruption require concrete approval before
execution. No Zet/AI_Proxy compatibility patch is currently justified.
