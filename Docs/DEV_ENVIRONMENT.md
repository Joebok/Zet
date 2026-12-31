# Worktree dev environment

Staging, private launch/stop/restart, source preservation, selected-job activation,
and prepared-result placement were verified with disposable data on 2026-12-06.
The approved 20-scenario E2E suite also passed. No provider job or real source
Answer was used for those checks. Provider execution against copied real-world
jobs remains a first-use check.

Coding agents are authorized to stage data from a live or test library into
`E:/Zet/Zet_Library_Dev`, run Zet from an isolated worktree, submit ordinary
dev requests through the installed AI_Proxy service, review results, and delete
dev session data. The source library and its queue remain read-only.

AI_Proxy runs with a generated registry and private queue/runtime. The registry
includes native `ai_ollama`, `ai_codex`, and `ai_comfyui` workers plus the
worktree's `ollama` and `local_image` compatibility adapters for pending legacy
envelopes. This does not authorize changes to the AI_Proxy checkout or its shared
registry/service setup.
Stop if the work requires either change and discuss that concrete need with Joe.

## Stage, launch, and use

Session library copies live at `E:/Zet/Zet_Library_Dev/sessions/<id>/lib/<universe>`.
Staging first uses a hidden `.<id>.staging` directory under the same sessions root.
The code worktree is separate, and process logs/runtime live beneath
`%LOCALAPPDATA%/Zet/Dev/<id>`. Session IDs contain 1 to 24 ASCII letters or digits;
omit the ID to generate one.

For active workflow review, `stage-universe --exclude-deleted` omits the source
universe's top-level archived `deleted` directory. The omission is recorded in
`excluded_entries`; the source archive is untouched. The default still copies
archives. Prefer focused stagers when their dependency scope fits the task.

Preparation recognizes saved local Costume Wizard image URLs separately from
filesystem destinations. External compiler template references, project Config
source entries and source-hash records become inert evidence: their original text remains in
`dev_source_reference`, their active source field is empty, and compiler fragments
are noneditable. Original JSON documents remain in `evidence/owners`. Fresh
compilation uses worktree templates. Absolute references in retired Narrative
local-batch evidence are likewise inert because those workspaces are not launched
in Dev. External historical `original_path` values also remain inert evidence
when their source is outside the staged roots. References to legacy library
images omitted from the staged image set remain inert evidence when no equivalent
image exists in the copy. Other external filesystem destinations and path
traversal remain errors. Preparation prints validation and publication progress
for large copies.

Copied Costume Pose workspaces and prompt guidance are included in the execution
state settlement pass. Active copied renders, reviews and guidance proposals are
cancelled before the Dev app starts. Authored prompt rules remain available.

Copied typed paths can also refer to an earlier checkout or library location.
Preparation rebinds these only when the saved path contains the selected worktree
or source-library root name and the equivalent target exists inside that selected
root. Unmatched external destinations remain launch errors. This keeps stale
machine paths from blocking isolated sessions without accepting arbitrary paths.

Run from the selected Zet worktree with its verified Python 3 environment:

```powershell
python3 -B -m zet.scripts.dev_environment stage-universe --source-config <live-or-test-config> --universe <universe-id>
python3 -B -m zet.scripts.dev_environment stage-job --source-config <live-or-test-config> --universe <universe-id> --job-id <pending-job-id>
python3 -B -m zet.scripts.dev_environment stage-workflow --source-config <live-or-test-config> --universe <universe-id> --workflow-id <workflow-id> [--session <session-path>]
python3 -B -m zet.scripts.dev_environment stage-narrative-target --source-config <live-or-test-config> --universe <universe-id> --story <story-id> --scene <scene-id> --target <target-id>
python3 -B -m zet.scripts.dev_environment stage-character-container --source-config <live-or-test-config> --universe <universe-id> --character <character-id> --phase <phase-id> --pipeline <pipeline> [--costume <costume-slug>]
python3 -B -m zet.scripts.dev_environment launch <session-path> --worktree <selected-worktree>
python3 -B -m zet.scripts.dev_environment inspect <session-path>
```

The source config is read as TOML without starting Zet or migrating source data.
Development-role configs and source library/queue paths beneath the dev root are
rejected to prevent copying a prior dev session as live/test input.
Staging writes only beneath the dev session and its C: runtime directory. It
uses SQLite backup for `catalog.sqlite3`, hashes copied files, rejects symbolic
links and Windows junctions, and records the copy manifest in `session.json`.
Known derived Python caches, runtime lock/PID files, and SQLite WAL/SHM sidecars
are omitted with per-path reasons. Linked entries are also reported as missing
dependencies because their targets are not followed. Other files are kept unless
their specific disposable role is known. File reads and writes use Windows extended
path prefixes, including UNC conversion, to support deeply nested asset paths.
A copy failure reports its source and destination and distinguishes an
overlong component from a full-path limit when possible. `inspect` reports copy
totals, missing references, held and activated job/workflow IDs, worktree and
AI_Proxy revisions/dirty states, and process status.

The generated config keeps source model-role and render settings, including the
configured ComfyUI upstream, while replacing library, queue, application storage,
and runtime roots. The private AI_Proxy runtime config leaves queue-wait and
generation-settlement settings at the installed proxy's normal defaults. It
omits GitHub settings, external scene candidate sources, and the source AI queue
archive destination. Absolute custom prompt/instruction
file paths are omitted and reported as missing dependencies; relative paths
resolve from the selected worktree.

Complete all staging and activation before the first launch. Launch prepares
copied owner state once and closes that selection window. To choose different
copied jobs later, stage another session. The private proxy sees only the
selected bundles:

```powershell
python3 -B -m zet.scripts.dev_environment activate --config <session-path>\config.toml --job-id <copied-job-id>
python3 -B -m zet.scripts.dev_environment launch <session-path> --worktree <selected-worktree>
```

For a continuation, stage its pending request jobs into the same session with
`stage-job --session <session-path>`, activate each request ID, then activate
the workflow ID before launch. A continuation with an unstaged request ID is
blocked from activation. Add more continuation records to that session with the
stage-workflow --session option; this does not recopy the universe. Staging
commands report copy progress to stderr and keep their JSON result on stdout.

The launch command validates the generated development config, validates a
private AI_Proxy registry against the installed proxy, allocates a loopback
port, and starts Zet from the selected worktree. The generated logs and process
IDs are in the session runtime. Staging, activation, launch, stop, and reset
serialize through a per-session lock; retry if another
management command owns that session. Check the logs if startup fails.

Copied pending jobs stay held in evidence and are not copied to the private
transport until activation. Activate a copied job or continuation only when
choosing to run it:

```powershell
python3 -B -m zet.scripts.dev_environment activate --config <session-path>\config.toml --job-id <copied-job-id>
python3 -B -m zet.scripts.dev_environment activate --config <session-path>\config.toml --workflow-id <copied-workflow-id>
```

Before starting either process, launch settles copied executable owner records:
requests, candidate attempts, authoring/review jobs, and unselected continuations
become `CANCELLED`. Completed/selected/locked images retain their saved bytes and
bindings. Changed original JSON records are kept under `evidence/owners/`.
`session.json` records `prepared_at`, `cancelled_state_count`, and the number of
changed owner documents. Restart does not repeat the copy scan or eligibility
decisions. The coordinator and domain readers use their normal recovery and
collection paths, including for newly submitted Dev work.

The ordinary queued-slot cancel API requires an owned published Ask. Copied
owners have no source bundle in the private transport, so preparation settles
the local copied state without invoking that API against the source queue.
Source jobs continue normally. Copied continuation IDs also receive durable
cancellation markers in the bound Dev universe's recovery namespace, preventing
read-time reattachment. Explicitly activated work keeps its runnable state.

Config loading verifies all session write roots, including application storage
and recovery state. The copied-job preparation switch cannot be disabled for a
config inside the fixed sessions directory. Direct application startup refuses
an unprepared session. Activation refuses running, incomplete, and previously
prepared sessions. Failed activation or owner publication leaves the session
incomplete so a partially installed Ask cannot start later.

Typed paths are rebased before launch, even when the former output does not
exist. External absolute paths and path traversal are rejected with the offending
field and path; inspect that dependency and restage rather than starting the
app against a source destination. Image Generation scratch work and cleanup use
the private runtime's `image-workspaces/`, separate from the shared live/test
temporary workspace. Do not copy live/test queue folders or answers into Dev.

Downtime-based image admission and scheduled video exports are disabled in a
development session. The web lifecycle and service entry points
skip or reject downtime dispatch there; copied enrollments cannot start
automatically.

## Limits and cleanup

`stage-job` copies a descriptor-backed universe and one pending source Ask or
Running bundle into inert session evidence. It verifies the saved file inventory,
copies its producer record and route when present, and does not place the task in
the active dev queue. On explicit `activate --job-id`, the task is copied and fresh producer state
is registered in the private dev queue and its copied output routes are rebased to
the dev universe. Source Answer jobs are not accepted by this pending-job command.

`stage-workflow` copies one active continuation record as held evidence with a
universe fallback. It reports request IDs still present in the source Ask or
Running folders separately from earlier request IDs. Stage and explicitly
activate every pending request before activating its continuation. Earlier
requests are regenerated by the continuation in the private dev queue from the
copied owner state; no source Answer bundle is imported. If the copied owner
state lacks inputs needed to regenerate an earlier request, inspect the reported
lineage and treat that continuation as unsupported rather than claiming exact
historical reproduction.

`stage-narrative-target` copies one story, scene, target, typed file references,
and referenced catalog image blobs. `stage-character-container` copies the
selected Character Asset Container, its current phase template, typed file
references, and catalog image blobs referenced by that container. The catalog
subset keeps linked assets, entities, variants, sets, logical references,
usage, tags, facets, and provenance, then verifies SQLite foreign keys.
Focused copies include the universe descriptor, ID-addressed blobs, and retained
locked-candidate paths. Character masters use the bound universe character root.
Other workflow families currently use the full-universe stager. Cross-file JSON/image
changes are checked per file, not as one atomic snapshot. Missing dependencies
are listed in the session manifest.

Narrative target staging records active source jobs as evidence. To reproduce
one, append its pending request with `stage-job --session`, then activate it
before the first launch. Unselected copied jobs are cancelled during preparation.

Reset removes only a marked session beneath the fixed dev sessions directory
and the matching runtime directory. A failed first copy leaves a marked hidden
`.<session-id>.staging` folder that can be passed to the same reset command. If
an append, activation, or preparation publication fails after writes begin, the
existing session remains marked incomplete and cannot be launched or appended
to again. Validation errors before publication leave the original data intact.
Reset that session and restage it; automatic append recovery is not supported.

```powershell
python3 -B -m zet.scripts.dev_environment reset <session-path>
```

If the session is running, reset first verifies the recorded process command
lines and stops only those matching the session's config and proxy runtime file,
including their child processes on Windows.
Use `stop <session-path>` to stop the processes while keeping the session data.
If a PID has been reused, stop refuses and preserves the session for inspection.

Dev data needs no retention or cleanup schedule. Agents may discard selected or
locked dev copies. Never pass a live or test path to reset.

The separately authorized optional Narrative live suite is not part of this
workflow. Normal fast E2E runs remain isolated and use their prepared answers.
