# Shared AI jobs

Downtime admission uses the existing background coordinator and sweep lease.
`DowntimeRenderService` reads the proxy's compact activity status at a separate
60-second cadence while boards are enrolled. It queues ordinary Final requests
through domain services and adds no result tracking. See
[ADR 0067](../DECISIONS/0067-downtime-rendering.md) for the contract and failure rules.

The Downtime rendering page's **Downtime Now** waits up to the normal 30-second
workflow lock bound for routine collection, then uses
`AIJobCoordinator.run_downtime_now` under that same lease and the shared service
admission loop. Automatic sweeps retain their short fail-fast lock attempt. The
manual action skips the idle wait and minute cadence for a captured snapshot
of listed image boards, retaining fresh idle status, current budgets, enrollment
IDs, storage guards and idle-episode fencing. **Turn All Off** conditionally removes
the captured enrollments through their universe repositories; it leaves queued
jobs and creative records intact. Partial writes/admissions remain visible, and
uncertain admission retains its episode claim. Scheduled MP4 exports keep their
independent dispatcher and cancellation controls.

Local render slots preserve queued requests across long waits. Historical slot wait-timeout errors are reconciled against current slot ownership, the original request identity, transport evidence and successful receipts. A retained result is not a new execution. AI_Proxy's additive execution status includes a 30-second heartbeat and distinguishes active ComfyUI work from a held backend; Zet treats status older than 90 seconds as unavailable. Older proxies without a heartbeat display unavailable until updated.

This document owns the unified creative AI request, collection, activity and model
selection interfaces introduced on 2026-10-16. [Queues](QUEUES.md) owns envelope
transfer and retention; workflow components own interpretation of their outputs.

## Costume post-render continuations

`AIWorkflowService` registers `post_render_costume` analysis, render and evaluation continuations owned by `LocalCostumePostRenderService`. Human analysis requests authorize source suggestions; accepting the reviewed diff authorizes four private target-view renders and advisory evaluation through the shared AI_Proxy services. Four fixed session seeds and frozen prompt/reference/profile bytes support matched iterations. Failed renders or assessments have selective retries; cancellation, round/trial identities and source/revision checks fence obsolete work. No workflow directly calls a local model or renderer.

Persisted `prompt_generator` continuations and Costume-Dressing's historical `post_render_prompt` Character.md continuations are marked terminal before handler dispatch. Their deleted services cannot resume new AI work. Session/image files and adopted-image provenance are preserved. Other pipelines retain the existing character post-render continuations. See [Local Characters](LOCAL_CHARACTERS.md#costume-dressing-modes-and-adjustments-2026-10-26).

## NSFW activity visibility (2026-12-02)

Dashboard activity/history requests pass `show_nsfw` from the browser preference.
The routes obtain hidden universe IDs from `UniverseService` and pass them to
`AIQueueQueryService.query`. It filters the cached snapshot before calculating
rows, pagination, totals, counts, filter options, recent harvests, and stale
status. Snapshot refresh errors use a generic message when universes are hidden
so an error cannot expose a hidden path. The shared snapshot and collector remain
unfiltered; different browsers can choose different visibility. Records without
known universe ownership retain existing handling. Raw callers that omit the
display preference retain their previous unfiltered API behavior.

`ai_queue.js` clears cached display data and invalidates in-flight responses on
visibility changes. [ADR 0064](../DECISIONS/0064-nsfw-universe-defaults.md) owns
the display/default policy.

## Ownership and entry points

### General question chat

`GeneralChatService` and `GeneralChatRepository` own one short conversation per
universe under `_state/GeneralChat`. They persist the chosen model, ordered text
turns, private image snapshots, one outstanding turn and Clear generation. The
header dialog calls the explicit-universe `/api/general-chat` routes and reuses
the shared model and image pickers. Visible exchange/text/image budgets apply to
both providers; Ollama adds a conservative estimated 8,192-token admission budget
and sends fixed `num_ctx=8192`, `num_predict=1024` through the configured
`[AIProxy].HttpBaseURL`. Token usage is a heuristic including image, reply and
safety allowances, not a provider tokenizer or available-VRAM estimate. Limit
are available in the composer settings. Server admission is authoritative.

Codex uses existing text file jobs and coordinator collection with the registered,
skill-free `general_chat` role. Ollama uses AI_Proxy HTTP chat in a bounded host
executor independent of dialog lifetime. Config's editable `[AIProxy].HttpBaseURL`
must point to the proxy listener (for example, `http://127.0.0.1:11433`), not
directly to Ollama. The General Question API reports whether this address is
configured and blocks local Send and Retry before storing a new turn when it is
missing. Config saves preserve existing chat service instances so pending turns
can finish using the address captured at dispatch. Test deployments carry the
saved address forward from the prior Test release.

Workspace Ask previews a read-only projection of a Narrative selection or
canonical Character or Costume template. Template context defaults to the whole
editor draft. The context menu offers saved text and named sections. Ask checks
the workspace identity and preview digest at Send. Template renders must belong
to the originating board, and a fit uses its own private render board. The
server rechecks ordered image references and snapshots their pixels before
dispatch. Header Ask uses general context, and only contiguous turns in the
current scope enter the model input. See [ADR 0090](../DECISIONS/0090-ask-workspace-context.md).

The Narrative workspace can also offer **Narrative prompt evidence**. This uses
`NarrativeDiagnosticService` and the target repository's non-recovering
`revision_read` path. Current inputs and a captured candidate are separate
bases. The fixed diagnostic consultation profile requires evidence IDs for
recorded claims and labels missing history; only a separately selected candidate
image supplies pixels. Ask retains the submitted projection, profile and image
through its existing per-turn attempt snapshot and retry boundary.

No-context turns add no authoring projection or consultation skill. Earlier
conversation history remains until Clear. The local model budget uses a UTF-8
estimate with prepared instructions, serialized provider messages, image,
output, safety and framing allowances; it is not an Ollama tokenizer. Send and
Retry build the bounded prefix for their exact turn, validate it before accepting
the active attempt, and save its instructions, message content, context and image
hashes under `GeneralChat/attempts`. Retry uses that failed turn's prefix and
frozen context with a new attempt and the currently selected model. It does not
include later turns or reread current authoring state.

Codex submission records a stable job ID and attempt owner before publishing the
file request. It passes the registered `general_chat` role and its already
prepared guidance through `AIJobService`; the service checks that the frozen
role, context, system and prompt match the submission before preserving that
guidance in the manifest and request. `FileProxyClient` can then publish without
composing the instructions a second time. The short submission worker returns
after publication; the existing
`AIJobCoordinator` alone applies results or failure receipts and marks late results
superseded. It does not keep a second waiter consuming the chat executor while
the coordinator collects the answer. Ollama uses the same prepared instructions
once, sends its frozen messages through `AIProxyHttpService`, and records hashes
of the actual wire body before I/O. AI_Proxy's wire protocol is unchanged.
HTTP bodies are not durably retained by AI_Proxy, so a hosting-process crash after
dispatch may lose an unsaved reply; ambiguous requests are not replayed. Shared
library storage enables sequential cross-machine viewing after sync, not
distributed locking or automatic takeover. The Dev launcher gives each session
a private loopback HTTP listener; copied chat state is held during Dev staging.
HTTP bodies are not durably retained by AI_Proxy, so a hosting-process crash
after dispatch may lose an unsaved reply; ambiguous requests are not replayed.
Shared library storage enables sequential cross-machine viewing after sync, not
distributed locking or automatic takeover. The Dev launcher gives each session
a private loopback HTTP listener; copied chat state is held during Dev staging.

- `local_image_ranking_service.py` prepares ranking attachments before submission:
  original alpha measurements accompany full-resolution PNG copies composited
  onto a neutral gray matte. Temporary copies survive staging and are cleaned up
  on success, errors, or pending continuation exits; deterministic prompt/image
  bytes keep replay identity stable. Candidate/evidence ownership and original
  source hashes remain domain-owned. `AIJobService` copies the supplied bytes
  unchanged; AI_Proxy transport applies no subscriber-specific image conversion.
- [image_service_runtime.image_services](../../zet/services/image_service_runtime.py)
  owns per-app lazy construction of Image Generation and prompt-analysis services.
  Web startup and providers, the coordinator and workflow consumers use this same
  cache. The coordinator retains a compatibility export. Callers keep existing
  universe locks; the helper does not start workers or manage shutdown. Settings
  reload still rebinds a retained generation service only for the same library
  root and creates a fresh prompt service for the replacement app.
  Reconstruction's generator-owned analyzer remains separate from this app cache.
- [AIJobService](../../zet/services/ai_job_service.py) submits text and structured requests,
  verifies identities/inventories, drains answers into the local Inbox, exposes
  results, copies validated artifacts and records completion. Compatibility
  synchronous callers wait here; resumable workflows yield rather than wait.
  Structured callers also settle from a matching durable failed receipt after
  answer cleanup, so continuations do not wait forever for a removed payload.
  For structured Ollama responses, a JSON parse failure with worker
  `done_reason=length` is reported as output-limit truncation with the generated
  token count when available; other parse errors retain their original detail.
- [AIJobRepository](../../zet/repositories/ai_job_repository.py) stores compact
  request identities under configured `[Storage].Root/AI_Queue/<queue-hash>/<producer>/Jobs/`.
  The shared queue owns execution state. Durable local records/receipts own Zet
  application state; the library index is not required to display activity.
- [AIJobCoordinator](../../zet/services/ai_job_coordinator.py) owns two-second
  checks for registered pending work and a five-minute full-discovery fallback for
  external queue publication and saved recovery records. Full discovery also runs
  at startup. Known result records and workflow IDs receive targeted service reads
  between discovery cycles. An OS-backed lease serializes sweeps across dashboard
  and standalone hosts. Recorded universe ownership determines the bound app,
  including universes without an open browser page.
- [AIWorkflowService](../../zet/services/ai_workflow_service.py) stores registered
  continuation methods/arguments in `Workflows/`. Text requests yield `AIPending`;
  resume reuses a stable task/request identity and compact `StructuredResults/`.
  Only registered service/method pairs can be resumed. Revision and source checks
  remain with domain services. A process-wide active-task registry prevents repeated
  sweeps from enqueueing the same lifecycle/universe/task concurrently; cross-process
  task locks and recurring recovery remain authoritative.
- [AIRequestPreparation](../../zet/services/ai_request_preparation_service.py)
  freezes text options/schema/ordered images and compiled ComfyUI graphs. It does
  not call model or render backends. Managed ComfyUI can be stopped during graph
  compilation; its actual node set is checked by the proxy after admission.

## Wire contract and compatibility

`ai_request.json` version 1 is inventoried inside the existing protocol-v1 File
Proxy envelope. It carries provider/model, prompt/system or workflow/bindings,
schema/output contract, execution options and opaque owner metadata. Inspect
the preparation service and proxy `file_proxy/ai_worker.py` for the authoritative
fields. New envelopes use trusted `ai_codex`, `ai_ollama` and `ai_comfyui` workers.
AI_Proxy owns invocation, upstream configuration, settlement and terminal output.
Zet retains prompt composition, reference preparation, provenance and application.

### ComfyUI temporary output

All active Zet image compilers emit `PreviewImage`, producing lossless full-size
temporary PNGs rather than a permanent ComfyUI output collection. This applies
to native file requests and the retained HTTP adapters. Previously published
envelopes and saved workflow graphs remain frozen.

Native AI_Proxy workers save the image atomically and publish their successful
result before removing the matching managed temporary file. HTTP proxy jobs
archive artifacts and history before cleanup, so `/history` and `/view` continue
working from the proxy cache. The retained Zet file worker's HTTP capture uses
[comfyui_output_service.py](../../zet/services/comfyui_output_service.py) only
when AI_Proxy supplies a trusted managed temp root and matching upstream.
Cleanup checks containment, link paths and captured bytes; failures retain the
original and do not invalidate a saved result. It never sweeps an output folder.

Managed ComfyUI must start with `--force-output-rerun`: otherwise an identical
later graph could return a cached filename whose temporary file was removed.
AI_Proxy's runtime example and Joe's local runtime configuration include this
flag. Restart Zet and AI_Proxy to load the changed code and configuration after
active work settles. Unowned/external backend files are not deleted by these
managed cleanup paths. External runtimes still require the output rerun flag.
See [ADR 0056](../DECISIONS/0056-comfyui-temporary-output.md).

New text requests without a schema use `answer.txt`; structured requests use
`answer.json`. Zet advertises the same filename in the ask and request envelopes
and collects the filename advertised for that attempt. AI_Proxy validates `.json`
files as JSON, so plain text must use a different extension.

The proxy keeps old `ollama`/`local_image` registrations for published envelopes
without the new request payload. New submissions never use those registrations.
Old Narrative Codex attempt files can be imported only for their matching attempt;
missing/ambiguous execution is not rerun. Removed historical payloads cannot be
reconstructed. Existing receipts remain readable.

Collection verifies the producer, universe, original request identity and complete
output inventory, copies the payload locally, applies through a domain handler,
writes a receipt, then removes transport files/routes. Copy/application failures
retain evidence. `HARVEST_FAILED` is retried explicitly through Harvest AI Answers;
it does not become a new execution. Incomplete/missing transport transitions remain
visible as transferring/reconciling. Worker launch/interruption failures are
normalized locally from terminal proxy outcomes. Application remains idempotent
under domain and common job locks.

Completed local details are retained for seven days by default, based on the
original completion/harvest timestamp. A daily coordinator maintenance pass prunes
only old records with a verified successful receipt; missing-receipt jobs,
failures, unknown ownership and persistent locks remain. Old successful receipts
are compacted to replay identity and required image-admission proof. The derived
index also keeps only recent deduplicated summaries; the request/receipt store is
the activity source, not a history archive.

### Collection and dependent-image admission

`AIJobService.inspect()` is read-only: it distinguishes transport location,
execution/worker outcomes, collection failure, and blocking reason without draining
an answer or reading image payloads. Full hash verification occurs during collection;
local Inbox admission is reused after successful transfer. `HARVEST_FAILED` remains visible to Image Generation; missing routes or
owner metadata use `RECOVERY_REQUIRED`, while incomplete inventories use
`TRANSFERRING`. Job diagnostics record the failure stage, exception type, affected
path and failure timestamp. A transport success requires `SUCCEEDED`; worker
success independently requires `SUCCESS`.

New filesystem collection failures schedule collection-only retry with a bounded
2–30 second delay (`collection_retry_at`); provider execution is never replayed.
Missing saved requests and ownership/identity errors still require explicit
recovery. A temporarily unavailable library volume is not treated as an orphaned
request. Successful receipts clear the active collection error.
Structured execution failures remain available from their durable receipt after
answer cleanup; receipt identity and universe are checked before exposing the
error to a continuation.

Image Generation loads requests from disk under its process-shared collection
lock. Startup cleanup considers only answer manifests owned by the bound universe;
the shared queue can contain requests from several universes. File Proxy route
ownership is checked before decoding library paths, so scanning another
universe's answer does not decode it against the current library. Atomic image and
child-state commits precede the receipt; restart can finish a saved child whose
receipt was interrupted. `copy_result(image=True)` records the
applied image checksum as write-time metadata. Local and Minor Character review
use current owned files, independently of old receipts or saved checksums; admission still rechecks
current candidate/attempt, cancellation and evaluation under the domain lock before
request publication. See [ADR 0021](../DECISIONS/0021-file-based-local-image-availability.md).
Producer-local `Followups/` reservations and deterministic Minor review workflow
IDs reuse published work after interrupted state commits. See
[ADR 0017](../DECISIONS/0017-image-harvest-admission.md).

Known queued/running/uncollected jobs outlive subscriber wait deadlines; AI_Proxy
owns execution deadlines. A caller stopping its wait does not create a new attempt.
Collection isolates legacy/run failures from other consumers and bound universes.
Legacy Minor Character collection eligibility reuses decoded records by file
identity, revision, and Inventory journal signature. Unsupported retired-workflow
records and structurally invalid records are negatively cached for five minutes. A changed
or atomically replaced file bypasses that cache immediately, while transient I/O
errors remain eligible for the next sweep.

`AIJobRecoveryService` reports retained answers without application changes.
Its explicit per-job retry invokes the owning registered handler only for verified
current requests; it never reconstructs missing routes or republishes execution.
The read-only CLI is `python3 -B -m zet.scripts.inspect_ai_recovery --queue-root
<queue> --library-root <universe-root> --universe <id>`. Live repair and deployment
are separate operator actions; historical-job repair is not required for rollout.

## Activity APIs and UI

`GET /api/ai/jobs` accepts `universe_filter`, `provider`, `workflow`, `status`,
`cursor` and `limit`. One background refresher per physical queue builds the activity
snapshot. Requests filter, count and paginate that in-memory snapshot; a saved local
snapshot is available during startup. `AIQueueMetadataService` shares incremental
job/receipt metadata across bound universes, rereads changed JSON after directory
metadata changes, and keeps prompts, requests and input inventories out of compact
job projections. Cross-process updates are observed on the two-second refresh
cadence. These caches are display/collection discovery aids only; targeted mutation
and execution checks still read authoritative files. A refresh failure retains the
last complete rows and reports `refresh_error`; storage pauses are reported
separately with unknown counts. Activity cache files are rewritten only when rows
change. Active work is ordered before terminal history. All local-producer universes
are included by default. Workflow links use the recorded universe and target
identifiers. Manual tasks are labeled separately.

[ai_queue.js](../../zet/web/static/ai_queue.js) loads on page activation, uses a
short two-second entry window, and polls settled activity every ten seconds.
Visible queued or collecting work returns to two-second updates. Hidden pages stop
the timer, and return or navigation triggers a refresh. Errors preserve previous rows
and display an unavailable message. Queue counters
and recent harvests use the same durable feed, independent of index reconciliation.
The process-local queue activity projection wakes on each query and otherwise waits
five minutes between refreshes, preserving bounded discovery of externally published
work when no queue page is open. When a visible query finds stale projection data,
the page briefly returns to two-second reads until the projection catches up.
The legacy queue/history fetch and renderers are removed from this page; process
controls remain on their existing endpoint. During startup the UI distinguishes a
refresh in progress from storage being unavailable.
The activity table displays Universe, Status, Workflow / target, Mode, Model,
Created, Details and ID, in that order. Status labels distinguish current
activity, completed history and retained failures. The workflow/target cell
opens the recorded owning workflow when a safe route is available. Created shows
relative age with the precise local timestamp on focus/hover. Details expands
the saved failure stage, exception type, affected path, recovery identifiers,
message and guidance without exposing full request prompts in the table.
Character rows use saved character,
phase, costume and view metadata. Narrative rows use the title snapshot captured
when the job was submitted, with a status-link fallback for older rows. Mode is
projected from saved render sizing. The precise Created timestamp uses the
browser's local date and time. ID copies the queue identifier to the clipboard. These are
compact projections of metadata already read by queue discovery. The former
Body-Reference-only Codex panel is removed.

Visible polling retains the current row DOM while keyboard focus is within the
table, then applies the refreshed rows after focus leaves. Facet options are
replaced only when the available values change. Retained-failure deletion shows
pending and failed states in the affected row and preserves the recovery item
after a rejected delete.

<a id="deleting-retained-failures"></a>

### Cancelling jobs and deleting retained failures

`DELETE /api/ai/jobs/{job_id}`, through `ZetApp.delete_failed_ai_job`, delegates
to [AIJobCleanupService](../../zet/services/ai_job_cleanup_service.py). AI Queue
offers **Cancel job** for locally owned active rows, regardless of age, and
**Delete job** on `HARVEST_FAILED` and `RECOVERY_REQUIRED` rows. Both confirmed
actions discard the answer using the same durable deletion fence. No age timeout
automatically cancels a job. The service commits intent without rechecking workflow
status or waiting for collection locks and returns `cleanup_pending` separately.
The confirmation explains that an already running provider may finish but its
answer will not be applied. No global interrupt or Running-folder deletion occurs.
Cleanup rejects explicit foreign-producer metadata,
conflicting job identities and linked/junction paths, and removes only known
job-scoped transport/local-state files. Missing ownership metadata does not prevent
deletion. Missing files are harmless.

A superseded operation can leave an Answer or Inbox payload displayed as requiring
recovery. Its supersession fence stops application, and deletion can remove its
retained payload. The deletion marker also fences late answers from active work.

Cleanup includes Answer, Inbox, Debug, manual queue payloads, matching archived
payloads, staging/partial transfers, Jobs, Routes, Receipts, StructuredResults and
parent Followup reservations/queue markers. It never follows output destinations
into the library or deletes domain workflow records, images or shared lock files.
The row disappears as soon as deletion is committed; the local recovery journal
also records DELETED. Coordinator sweeps settle matching pending Character,
Minor Character, Narrative, Image Generation and General Question owners through
their existing collectors/failure handling before removing request metadata.
Obsolete attempts do not alter replacements or completed candidates. Registered
continuations encounter the existing terminal execution error on resume.
The request remains available for retrying a blocked owner settlement.

`FileProxyClient.withdraw_queued` atomically renames an owned Ask to its hidden
withdrawn sibling, sharing the transport primitive with Candidate Board queued
cancellation. A dispatcher claim race leaves Running work fenced until it exits.
Replacement execution attempts are also fenced using verified logical ownership.
Coordinator sweeps remove pending payloads under the coordinator and common job
locks, acquiring domain locks before job locks; busy locks/files
are retried automatically, including after restart. Cleanup errors stay in the
deletion marker for diagnostics and never restore the queue row. Late synced
transport payloads are eligible for cleanup even after an earlier cleanup finished.
Disk cleanup
requires the coordinator to be running and storage to be available.
Shared `Superseded` markers are validated against `Zet_File_Proxy_State` under
the shared queue; producer-local markers use the configured local lifecycle root.

A saved request with no receipt, Ask/Running/Answer/Inbox folder, staging publication
or active replacement attempt becomes `RECOVERY_REQUIRED` with reason
`MISSING_JOB_EVIDENCE` only after two complete, storage-available observations.
Storage unavailability and transient evidence gaps remain `PAUSED_STORAGE` or
`RECONCILING`; age alone never triggers this classification. The row gives explicit
recovery/deletion guidance; no request is automatically removed or replayed.

A minimal hashed `DeletedJobs` marker is committed before payload removal. Queries,
collection, adoption and publication fence the deleted identity, including late
synced answers and deterministic continuation replay. Start a new workflow attempt
to request replacement work. See [ADR 0019](../DECISIONS/0019-failed-ai-job-deletion.md)
and [ADR 0034](../DECISIONS/0034-immediate-ai-job-deletion.md).

## Model catalog and shared control

AI_Proxy publishes `File_Proxy/Control/model_catalog.json` and serves
`/_proxy/models`. Its background metadata refresh does not take the GPU slot.
Zet's [AIModelCatalogService](../../zet/services/ai_model_catalog_service.py) keeps
a producer-local last-known-good copy. `GET /api/ai/models` reads it; `POST` requests
a proxy refresh through `Control/refresh-models.json`. The compatibility Ollama
options API uses the same catalog. No selector discovers models directly. ComfyUI
metadata is best-effort while its managed process is stopped; render preparation
does not require a checkpoint to appear in that catalog. Registered Qwen profiles
are checked locally, then AI_Proxy admits the render and reports any actual
missing-model or backend failure as a job result.

[ai_model_picker.js](../../zet/web/static/ai_model_picker.js) exposes `open` and
`attach` with `value`, `providers`, `required`, `allowDefault` and compatibility
`bareCodex` options. Call `sync(control)` after restoring a backing field programmatically
so the popup button reflects the saved selection. Minor Characters does this after
loading its workspace, including saved models missing from the current catalog.
Its Codex and Ollama dropdowns are mutually exclusive; Apply
commits, Cancel/Escape preserve the original, and inherited fields have an explicit
default action. Vision restrictions use catalog capabilities and are validated
again on submission. Unknown/unavailable saved choices are retained visibly, not
silently replaced. ComfyUI profile/checkpoint controls read cached render metadata;
the catalog is not treated as proof that a render checkpoint is currently
available.

Dashboard collection always runs while the dashboard runs. `AIHarvest.AutoEnabled`
and its interval control the optional standalone host; its default interval is now
two seconds, while existing configured intervals are preserved. The standalone
host reuses its app/coordinator rather than rebuilding them on every sweep.

## Validation boundary

The approved fourth fast scenario covers two-universe queue visibility, page-away
collection, history/reload and shared selector capability/mutual exclusion. S1-S3
remain representative domain regressions. Disposable prepared-response checks
cover continuation restart, duplicate collection, partial transfers, retained
application failures/retry and ownership fencing. These do not establish live
model availability, artistic quality or production deployment.

## Migration inventory

| Requesters | Native adapter | Registered application/continuation | Capability |
|---|---|---|---|
| Narrative interview, synthesis and images | Codex/Ollama/ComfyUI | Narrative generation through `zet-narrative-scenes` | text, vision when attachments, or image generation |
| Image Generation and image-prompt/identity analysis | ComfyUI and Codex/Ollama | `zet-image-generation`, durable `image_prompt` methods | image generation or vision |
| Reconstruction/true-up, Quick Character and Costume Wizard | Codex/Ollama plus render children | durable `reconstruction`, `minor`, `costume` methods and shared structured results | vision |
| Minor Character stages and advisory reviews | Codex/Ollama/ComfyUI | common coordinator plus durable minor continuations | vision or image generation |
| Body/Head/Assembly/Dressing, supplemental slots | ComfyUI plus Codex/Ollama | generic AI harvester with domain attempt/slot fences | image generation or vision |
| Ranking, prompt improvement | Codex/Ollama | common structured/result delivery and existing domain application | vision where images are supplied |

Character prompt review registers `template_revision._review_job` with `AIWorkflowService`; `_propose_job` remains for historical pending image-evidence revisions. Dedicated image refinement registers `character_refinement._analysis_job` and `_render_job`, retaining immutable attempt/request identities and frozen correction inputs. Namespaced refinement ownership distinguishes these sessions from Minor Characters and links AI Queue rows back to the dedicated refinement page. Their batch-local revision records retain frozen evidence, proposed text and compiler results independently of request retention. Requests carry normal character batch/costume ownership for AI Queue navigation; [local characters](LOCAL_CHARACTERS.md#prompt-review-staged-generation-and-image-refinement-2026-10-18) owns review, trial activation and explicit master promotion.

Character Asset Container template review continuations retain submitted structured
AI request IDs across pending yields. Proposal detail projects workflow/request status
without exposing prompts and reports when a continuation ends without saving its
result. Disposable checks verified request identity reuse after interrupted collection.
An end-to-end storage-root outage/reconnect scenario remains unverified.

Every row publishes through `FileProxyClient`; no new request uses the legacy app
workers. Those workers remain solely for immutable envelopes already published.
Their runtime evidence lookup is compatibility execution metadata; model selectors
and the compatibility `list_models()` API read the proxy-owned catalog. Repository
coding automation and Codex quota inspection are outside creative job execution.

## Storage pauses and fresh attempts (2026-10-17)
`PAUSED_STORAGE` and `RECOVERING` are nonterminal. Logical request IDs resolve through fenced replacement transport attempts for verified interruption/storage failures. Collection retry never replays execution. Registered continuation intent is journaled locally before its normal application copy, and queue activity can show explicitly stale local metadata with unknown counts during an outage. Missing frozen inputs and genuine content/provider errors remain actionable failures. See [storage recovery](STORAGE_RECOVERY.md).

Generic legacy harvest cleanup must not complete a registered domain's answer merely
because it carries a shared harvest marker. The owning handler applies and commits
its receipt before payload cleanup. This was verified with a disposable race check
and the existing S3 retry journey. See [ADR 0023](../DECISIONS/0023-streamlined-image-integrity.md).

## Role-aware text preparation (2026-10-22)

New text producers name an explicit LLM role and downstream render context. FileProxyClient applies the repo-owned Qwen modules after native request preparation and before inventory/publication, covering prebuilt requests too. The frozen request retains effective instructions and guidance hashes; continuation identity, recovery, provider execution and collection remain with their existing owners. [LLM roles](LLM_ROLES.md) owns classification, model inheritance and provenance details.

Image prompt and identity analysis starts and polls through the request-bound
universe app. Its durable `_state/ImagePromptJobs/<job-id>.json` record carries
`universe_id`; status reads only that record, rejects foreign ownership and keeps
checksums/drafts on disk. State locks protect transitions, while model work happens
outside the prompt-job lock. Historical drafts are retained without loading an
unbounded in-memory history.

## Draft cleanup and durable continuations

`AIWorkflowService.cancel_matching` writes a local cancellation marker for each
matching resumable workflow. New structured requests carry the workflow ID;
matching queued or running requests are superseded, and cancelled continuations
do not resume or submit more requests. Older in-flight requests without workflow
attribution cannot be individually identified; their continuation is fenced.

For file-queue work already executing, superseding fences late results but does
not physically interrupt the provider; the file queue has no per-job stop.

## Prompt rewrite continuation (2026-12-01)

`AIWorkflowService` registers `prompt_rewrite._run` on `PromptRewriteService`. Frozen universe-owned request records retain model, context, ordered reference snapshots and collected output. Shared jobs retain effective Qwen guidance provenance. Collection does not apply the editable prompt; the workflow adapter checks current ownership and input basis before publishing. See [prompt rewriting](PROMPTS.md#image-generation-prompt-rewriting-2026-12-01).

## Structured truncation diagnostics (2026-12-03)

`AIJobService._structured_error` formats explicit length-stop failures using runtime metadata and generated token counts, independent of JSON error wording. Payload decoding, failed ready answers, durable receipts and coordinator collection share that logic. Valid JSON still decodes successfully even with a length-stop marker. Errors without length-stop evidence retain their original messages. Newly cached failures preserve the formatted message; existing receipts, caches and session errors are not rewritten on read. Collection does not start a fresh provider attempt.

When Ask previews an eligible Narrative scene/target or selected study, it may
also list explicitly bound images outside the textual context digest. A separate
universe-bound request revalidates the preview, membership and image checksum
before returning bytes. The user must select an image and confirm replacement of
an existing attachment. Ask then treats those bytes like a manual upload: the
pending file is the snapshot sent and retained for Retry. Story-wide context,
source text and unbound identity links do not discover images.

## Story wizard proposal jobs (issue 183)

`AIWorkflowService` registers `narrative_story_wizard.run_turn` and resolves the
universe-bound wizard service on recovery. The session records the current
attempt ID and scope before submission; immutable attempt files retain the full
prepared model, instructions, schema, prompt, source digest and result. The
registered text role uses the shared scene-storyboard expertise. Admission and
result commit recheck the session/attempt. Edits stale an active proposal;
cancellation fences only its session attempt, and explicit Retry copies the
frozen request into a new attempt. Questions and proposals remain review evidence
until accepted. See [Narrative story wizard](NARRATIVE.md#story-wizard-drafts-issue-183).
