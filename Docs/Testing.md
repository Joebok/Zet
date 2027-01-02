## Library backup checks (issue #300)

Issue #327 disposable fault injection verified that a persistent read failure on
the first prior blob does not prevent a later file from being captured. The
published partial manifest passed verification, and files-only restore recovered
the later file byte for byte. No permanent test or E2E scenario was added.

The sharing error follow-up used disposable fixtures to verify universe-relative
Narrative render inputs, omission of `NarrativeBoardBackups`, retry after a
temporary blob-install sharing violation, and verify/files-only restore. The
approved fast E2E baseline passed 20/20. No permanent scenario was added.

The live backup follow-up used disposable Python 3 fixtures to reproduce the
extensionless PNG failure, verify partial capture and the issue log, recover
verified files from an interrupted first run, and capture a catalog while a WAL
writer committed rows. The approved fast E2E baseline passed 20/20 during this
work. These checks use temporary libraries and destinations.

Disposable fixtures verified selection-based image inclusion, SQLite snapshot
integrity, capture/verify/restore, failure preservation of the prior manifest,
rejection of a corrupted blob, selected-candidate pruning and path rebasing,
empty Fitting Room restore state with template retention, selected Image
Generation job filtering, and animation artwork/lettering/soundtrack retention.
Saved Identity Key and locked Turnaround image inclusion was checked with a
disposable fixture. Unchanged-file reuse, changed-file recapture and concurrent
destination locking passed disposable checks. Auxiliary resource image
inclusion, eligible-file-set race rejection and selected Image Generation child
projection passed disposable fixtures. A two-universe selected-image round trip
passed. Simulated capture interruption preserved the previous manifest, while
simulated restore interruption left no published partial directory. Pipeline
candidate and repository backup metadata exclusion passed a disposable fixture.
An unselected Image Generation job's prompt and metadata subtree were omitted.
Selected Image Generation request metadata is included only when its selected
child has a completed image inside that request directory. A disposable fixture
confirmed incomplete request metadata is omitted and request-path traversal is
rejected.
Drive-relative restore paths were rejected in a disposable manifest. Restore
rebased registered selected-image paths while leaving matching prose unchanged,
and rejected an unavailable arbitrary image field. Two restored universes kept
their path fields scoped to their own root.
Quick Character sessions retained selected candidate images and inputs while
dropping unselected candidates and interview history. Character/Costume Wizard
sessions, Image Catalog AI drafts and Recent Renders history were excluded.
Selected Character and Minor Character render requests retained their required
reference files while clearing queue-attempt metadata.
Narrative selected-record projection retained its render input and removed
interview/job/review data and dangling candidate slots.
The installed CLI capture, verify and restore commands passed a disposable
subprocess round trip. E2E workflow records were captured, restored to a
different path and opened through `ZetApp.from_config` with general-chat
recovery disabled. Owner reads exercised a locked Character selection, Costume
template, Minor Character, empty Fitting Room, Narrative targets, authored
Animation, and Inventory asset, set and logical reference. Complete
history-replay exclusions remain unverified. Disposable restores injected
stale Character retry fields, Narrative job/interview records, a Fitting Room
attempt and Animation interview history. Restore cleared the sampled fields
and dangling Narrative candidates, and retained records reopened through Zet
services.
An owner-projection fixture injected stale history fields into Character, Minor
Character, Narrative target and Animation records, then checked selected image
bytes after restore. A second fixture exercised Quick Character, Image Generation
and Fitting Room projection, including removal of unselected child bytes and
transient job state. The Quick Character check exposed an unrecognized top-level
`history` field. Restore now omits unsupported top-level and board-level
`history` fields across projected owner workspaces. These fixtures cover sampled
current owner fields and do not prove arbitrary unknown fields in legacy records
are free of AI history.
Source discovery omitted the Minor Character `interviews/` directory, including
text and evidence files, while retaining a selected locked STYLE image.
Narrative Study assistance requests, results and session archives were omitted
while authored study notes/questions remained. Narrative Story Wizard and Image
Reconstruction draft AI folders were omitted from a disposable fixture.
An outstanding `.inventory-journal` blocked capture and left the prior manifest
verifiable.
An Inventory row committed in WAL mode remained in the restored catalog with
its eligible image.
Another relocated fixture reopened a selected subscene and locked lettered
assembly, verified original and finished image files, retained a pinned
soundtrack, compiled the animation HTML and resolved the zine source.
A disposable animation fixture retained only the soundtrack bound by the saved
spec and removed an obsolete unreferenced audio asset and index entry after
relocated restore.
An earlier approved E2E run passed all twenty scenarios using temporary port
8775 because 8765 was occupied. The isolated server logged one transient
storage-maintenance lock warning during startup. A later run after the current
owner-projection and source-discovery updates also passed all twenty scenarios.
Owner-schema projections and authored-dependency retention were exercised with
disposable restore fixtures and the existing E2E baseline. Every saved record
shape and production recovery remain unverified. See the
[completed plan](../plans/completed/issue-300-library-backup.md).

## Fitting Room design references (issue #299)

The maintained fast suite passed all 20 scenarios. Two disposable Playwright
checks used the isolated queue and prepared answers. They exercised file
upload, paste, Inventory, save and reload, stale and foreign reference
rejection, reference-only and candidate-backed attachment order, captured
captions, compiled previews and private base and outerwear saves. They also
covered corrupt snapshots and fit removal during a queued review. Python
syntax, JavaScript syntax and the Git whitespace check passed.

Joe subsequently accepted the image-guided review on Test. A disposable
follow-up check verified automatic saving for images, caption edits and
removals. Analysis waits for overlapping saves, and closing the dialog
persists a pending caption.

## Fitting Room updates (issue #263)

The approved E2E baseline passed all 20 scenarios. Planner checks covered reusable, regenerated, required and empty FRONT selections. Python compilation, Fitting Room JavaScript syntax and git diff --check passed. The maintained scenarios do not cover Fitting Room Try it on selection or promotion history. Disposable browser and promotion-service checks remain unverified. No live renders or Test deployment were run.

# Local testing

## Idle collection and storage health (issue #294)

The approved E2E suite passed all 20 scenarios after changing collection wake and
idle cadence, healthy storage polling, and library reconciliation. A disposable
temporary-root check verified routine health reads reuse verified availability
without creating another writable probe. The maintained suite does not verify
five-minute wall-clock fallback, cross-process discovery, a fifteen-minute disk
baseline, or the offline library capacity report's full-drive performance. A disposable tree verified parent and
child logical totals. A disposable browser check confirmed healthy storage status
does not poll after its initial read, known outage retries continue until recovery,
and task attention polls only while its dialog is open. A second disposable browser
check confirmed the AI Queue keeps its short entry window for newly published
jobs, settles to a 10-second cadence while idle, and returns to fast status polling
while a server-side activity refresh is in progress or pending work is visible. The maintained suite was not
expanded. A disposable service check verified the server-side queue activity
projection wakes on endpoint queries and remains asleep between them; a separate
temporary-process check verified cross-process coordinator lease exclusion and
release. A disposable Task Status service check verified status requests wake the
GitHub refresher and it remains asleep between requests. Disposable service checks
confirmed an inventory-journal-only change
and atomic session replacement invalidate cached records, routine healthy storage
checks avoid probes, injected storage loss enters pause and two spaced successful
probes recover it, and coordinator start after stop restores its wake registration.
Additional disposable storage fault checks verified that replacing a previously
verified library root is paused and a corrupt SQLite catalog requires recovery.
The isolated Moonsea Minor Character collection check read eight session records
once, including 53,193,606 logical bytes. The prior cache reopened seven unchanged
retired records on each following sweep. The revised cache read zero unchanged
records across three subsequent sweeps. There were no eligible pending records. A
disposable cross-process atomic-replacement check confirmed a changed session becomes pending
immediately, remains visible on the following sweep, and is not reopened. Negative cache
expiration was forced to verify a rejected record is retried after its bounded
delay. The approved suite passed all 20 scenarios after this collection change.
Separate temporary universe roots with the same session ID retained independent
pending eligibility. A disposable queued render that completed after discovery
was collected through `get_character()`, persisted through a stubbed review
handoff, and removed from pending discovery. A receipt-backed Inventory journal
changed the cached record during recovery and applied its committed contents.
An isolated child process published a complete queue folder without the collector's
process-local wake call; the sleeping collector adopted it on the next fallback
sweep. A scaled 250 ms idle interval produced detection in 244 ms. This verifies
the bounded fallback path without waiting five minutes or dispatching a provider.
Disposable coordinator scheduling checks covered future collection-retry due
times, a retry already due, and manual retry. The idle loop woke at a scaled retry
deadline rather than waiting for its five-minute fallback.
Disposable workflow recovery fixtures selected queue-backed and local-only
continuations while ignoring settled, foreign-universe and cancelled records. A
saved RUNNING Fitting Room attempt was selected for resume, while a settled fit
was ignored. Another disposable record had FRONT in `completed_views` and BACK
still pending. Restart discovery requeued that attempt without changing its
checkpoint. These fixtures stubbed continuation execution and provider work.
An isolated coordinator collection check confirmed a receipt-backed pending
Character-container application still reaches its registered domain handler.
After full discovery was separated from routine collection, a disposable sweep
counter confirmed the known-job path skips receipt-wide enumeration, workflow
directory scans, and all-universe discovery. A targeted continuation fixture
resumed only the named active workflow and rejected settled and unsafe IDs.
An isolated coordinator-loop check confirmed full discovery repeats at five
minutes while known work continues to hold the two-second cadence.
The Costume Wizard E2E scenario passed after a workflow-owned local render ask
began carrying its continuation ID through the render manifest.
An isolated usage fixture replayed a pending consumer marker, verified the
authoritative Entity Library usage row, and confirmed that the full filesystem
index snapshot and its source fingerprints remained identical.
Two separate processes calling `AIJobCoordinator.sweep()` against one temporary
queue root confirmed that the first holds the lease and the overlapping second
returns without entering its sweep. A disposable coordinator loop check confirmed
a wake raised during an idle sweep schedules the next sweep immediately. Forced
checks on separate monitors for the same temporary queue root shared one successful
probe and one injected failed probe. Replacing the root invalidated the shared
result and performed a fresh probe. Shared results expire after 250 ms, preserving
the five-second interval between distinct recovery successes.
A same-root overlapping fixture comparison observed two independent probes in the
reference path and one in the coalesced path.
A simulated stalled directory probe marked its resource paused after the timeout
threshold without spawning another probe. Releasing the original call let it
settle. An injected read-only probe write failure paused the affected resource
and left no partial probe file. These checks used temporary roots and did not
wait five real seconds for the simulated stall.
Two read-only Library Index snapshots of the same staged Moonsea universe
returned identical 62 source fingerprints and identical story, scene, target,
catalog, relationship, work and history rows. Both reused 61 parsed source
payloads and parsed none. They took 1.73 and 2.29 seconds. This checks unchanged
single-universe equivalence only. Changed-input, multi-universe and mid-scan
equivalence remain open.
Disposable index fixtures verified unchanged snapshots across two universes,
isolated atomic Narrative changes, missing-scene reporting and restoration, and a
write during reconciliation followed by the requested immediate rescan. A catalog
record and a queue answer-history manifest were also changed independently, and
the next snapshots reflected the new label and answer status. A simulated
unavailable library rejected reconciliation and preserved the last good
generation. An empty image-usage drain read no consumer rows and wrote no state.
A disposable usage repository retained a failed synchronization marker, then
replayed the consumer update and cleared the marker after recovery. Usage-to-index
equivalence and broader changed-input cases remain open.
Disposable lock-publication checks confirmed a successful catalog/container
transaction requests an immediate coalesced index refresh. A temporary Entity
Library/index fixture confirmed the published lock changes the indexed Inventory
list projection and dashboard source fingerprint. The approved focused
character-source-consumption scenario passed after this refresh hook was added.
The read-only library breakdown also passed disposable checks for parent/child
totals, modification-age band totals, same-tree hard-link identity accounting,
and bounded truncation. On the isolated Moonsea copy it completed in 4.3 seconds
over 31,358 files with no errors or truncation. The Moonsea child contained
31,357 files and 39,249,224,145 logical bytes. It reported 7,492 files under 30
days, 23,542 from 30 to 90 days, and 323 from 90 to 365 days. No hard-linked
identities were found in the scanned copy. These staged-copy timestamps are not
production retention signals, and equal-content frozen references are a separate
hash-based analysis. The scan also reported 12.97 GB in `_state`, 12.33 GB in
`PipelineCandidates`, 9.67 GB in `NarrativeStories`, and 3.24 GB in
`NarrativeBoardBackups`. These logical totals overlap with the containing
universe total.
Another read-only report completed over 31,358 files in 5.8 seconds with no
errors, truncation or hard-linked identities. A separate directory-stat summary
of the staged `_state` tree attributed 7.20 GB to Image Generation, 2.58 GB to
Character Asset Containers, 1.87 GB to Fitting Rooms, 0.62 GB to Quick Character
Wizard, 0.43 GB to Image Reconstruction, and 0.17 GB to Minor Character
Collections. These are logical sizes of staged workflow-owned data. Each has a
domain owner. Some have explicit cleanup or publication paths, while some retain
immutable source evidence. No blanket retention rule was identified, and the
report does not establish deletion safety.
Matched 35-second idle-page traces against baseline `9f6b4556` and the final
follow-up used the same staged copy with no active jobs. API requests fell from
31 to 20 overall. AI Queue fell from 16 to 9, storage status from 4 to 1, and
Task Status from 2 to 1. In a disposable synthetic-job check after the queue
page settled, detection and collection took 10.2 and 3.0 seconds on the follow-up,
compared with 4.0 and 2.5 seconds on baseline. These are single short samples,
not route response timing or a representative real-provider job benchmark.
One instrumented idle coordinator sweep with no pending jobs took 1.35 seconds
at baseline and 1.36 seconds on the follow-up. Both collected zero results and
reported no pending work. The sweep cost is effectively unchanged and was a
single call per revision on the isolated staged copy.
Twelve warmed direct HTTP reads per route on the same staged copy measured
`/api/ai/jobs` at 3.5 ms baseline median and 4.9 ms follow-up median, and
`/api/storage/status` at 2.4 ms and 3.3 ms. Baseline/follow-up p90 values were
13.1/16.8 ms and 2.9/5.2 ms, respectively. These short sequential samples include
local HTTP/client overhead, show no reliable material difference, and do not
measure route-owner work separately.
An isolated post-change Dev session was run from the generated Moonsea config and
then stopped. Fifteen sequential requests per route returned HTTP 200 with medians
of 16.16 ms for `/api/ai/jobs`, 15.82 ms for `/api/storage/status`, and 62.29 ms
for `/api/context`. The first request was included. These are post-change
references without a matched baseline and do not isolate route-owner work.
After these polling and report changes, `npm.cmd run test:e2e` passed all 20
scenarios. A matched passive 15-minute run on the same Moonsea Dev copy recorded
18,522 MiB Zet logical reads before and 456 MiB after (97.5% lower).
Average E: active time was 28.7% before and 5.6% after, with large unrelated
whole-drive bursts in both runs. Post-change reads advanced about 152 MiB at each
five-minute fallback. A cold browser shell load recorded 134 ms load and 2.05 MB
transferred, and warm cached shell loads recorded 55-64 ms and about 7.8 KB. These
browser values lack a pre-change comparison and exclude SPA readiness. The corrected
release was deployed before Joe stopped production for this test window. No live
render or permanent test scenario was added during follow-up.
With production stopped, the existing isolated 31,357-file Moonsea Dev session was
run against baseline `9f6b4556` and branch `63778d73` in two alternating rounds.
Each round warmed five requests, then measured 15 sequential requests for each
route. All returned 200. Baseline medians across rounds were 15.29-15.55 ms for
`/api/ai/jobs`, 15.36-15.69 ms for `/api/storage/status`, and 78.39-78.68 ms for
`/api/context`. Branch medians were 15.28-15.87 ms, 13.98-15.54 ms, and
74.34-79.50 ms, respectively. The differences are small and inconsistent, so no
material route-latency improvement is established. Valid targeted Windows process
counters showed zero read bytes and read operations for both Zet and private proxy
processes during separate 60-second idle windows. The branch index database
modification time advanced near its five-minute fallback. Whole-drive counters
were highly variable, including higher read bursts while Zet was stopped, so they
do not isolate Zet's contribution. An initial `Get-Process` I/O sample was
discarded because this runtime returned blank I/O fields. The Dev session was
stopped after sampling, and its staged library and queue remain isolated.
See the [completed plan](../plans/completed/294-disk-efficiency.md) for scope and recorded limits.

## Fitting Room run recovery and Stop (issue #265)

The approved fast E2E baseline passed all 20 scenarios. Python compilation,
Fitting Room controller syntax, and `git diff --check` passed. The run lifecycle
changes were validated with source-level disposable probes. Provider execution,
browser interaction with the live fit, and the Fitting Room lifecycle are not
covered by the maintained E2E scenarios. No live renders or deployment were run.

## Fitting Room recipe and view dependencies (issues #232 and #233)

The approved fast E2E baseline passed all 20 scenarios on the implementation branch.
Disposable Python and Playwright checks passed FRONT plus BACK ordering, no-reference
selection, settings persistence, promotion preview, cycle rejection, and immediate
promotion progress feedback while the request is pending. Python compilation, Fitting Room JavaScript syntax, and
`git diff --check` passed. The maintained suite does not cover Fitting Room settings,
run reset, Resume reconciliation, or promotion commit and recovery. Those feature-specific checks
remain outstanding. No live renders or Test deployment were run.

## Fit view prompt and Dressing references (issue #228, 2026-12-13)

The approved character-to-costume scenario passed (1 test), and the full approved
fast E2E suite passed all 20 scenarios. Disposable normalization checks confirmed
valid `LIB:REF` tags survive labeled and plain Dressing bullets, including the
reported Paladin line and prose colons. Python compilation, Fit controller
JavaScript syntax, and `git diff --check` passed. No maintained tests or live
renders were added. Full image-backed Dressing compilation, Fit run restart and
browser display checks remain unverified. See the [completed plan](../plans/completed/issue-228-fit-view-prompts.md).

## Fitting Room (issue #225, 2026-12-13)

The approved isolated `npm.cmd run test:e2e` baseline passed all 20 scenarios after
implementation. A temporary browser/API smoke check passed creation and copy-only
promotion of two named private fits, eight view boards, Source Editor loading, the
two-panel overview, FRONT's all-view selection rule, navigation to an empty private
board, empty-side comparison against live Original, no Downtime Fill in fit panels,
and no page overflow at 600 px. A partial run without selected FRONT was rejected
with no board revision change. The disposable spec was removed; no maintained scenario
was added. Python AST parsing, changed JavaScript syntax checks, and `git diff --check`
passed. No renders were dispatched. The full Try it on/Luna sequence, restart/late
answer behavior, candidate-backed Template Improvement, selected/locked-image clear,
and interrupted promotion remain unexercised. See the [completed implementation
plan](../plans/completed/issue-225-fitting-room.md) for validation boundaries.

## Fitting Room recoverable run Resume (issue #282)

The approved fast baseline remains unchanged. A disposable service fixture covered
failed-run eligibility, legacy storage diagnostics, dependency skips, missing source
blockers, frozen candidate retry classification, and snapshot integrity. JavaScript
syntax and Python compilation passed. The maintained suite does not cover Fitting
Room Resume, and a full disposable service replay or browser interaction was not
run. No live provider work or Test records were changed. See the
[active plan](../plans/completed/issue-282-fitting-room-recovery.md) for validation
boundaries.

## Fitting Room follow-up (issue #225, 2026-12-13)

The approved E2E baseline passed all 20 scenarios on the follow-up branch and in
the Test deployment at `03f545605e1341a2b1cd9c2be1e654877035c503`. A disposable
Playwright check confirmed four rows of two view tiles at desktop width, a single
column at 390 px, no horizontal dialog overflow, and the workspace-only controls
hidden on its route. JavaScript syntax, Python AST parsing, and `git diff --check`
passed.

Test fit `Follow-up 4cef765a` completed four FRONT Drafts, completed Luna Review,
selected winner `5e845076ec2943a3bf8f1ad82d28c0ed`, and advanced to
`FRONT_LEFT_3_4`. A stale container revision then failed candidate preparation.
A bounded retry was added and deployed, but the full run was not repeated on that
revision. Test's Qwen Character Assembly board has selected published references
for FRONT and both front 3/4 views only. LEFT PROFILE, RIGHT PROFILE, BACK LEFT
3/4, BACK RIGHT 3/4, and BACK cannot be dressed until those source views are
published. The failed follow-up fit and earlier `First` fit remain available, with
no active render candidates after Test restart. Full eight-view and partial-run
acceptance wait for the remaining source images. See the [active follow-up plan](../plans/active/issue-225-fitting-room-test-follow-up.md).

## Narrative prompt diagnostics (issue 186, 2026-12-11)

The approved 20-scenario fast baseline passed on the implementation branch,
including Narrative prompt/render/retry, unified AI queue, finishing, animation
and zine workflows. The focused Narrative prompt/render/retry regression passed
again after adding successful output identity and upscale request retention.
Python compilation and changed JavaScript syntax checks passed. A disposable
actual-service Ask envelope check verified captured ordered binding markers,
evidence versioning and an explicit output-provenance limitation for a legacy
candidate. The diagnostic consultation instruction profile loaded its registered
resource. `git diff --check` passed.

The new diagnostic open/attachment UI, explicit journal non-recovery fixture,
real provider usefulness and finished-image byte comparison remain unverified.
The unchanged approved E2E suite covers surrounding Narrative prompt/retry,
rendering, selection/locking, finishing, animation and zines. No maintained
scenario, live provider/render request or Test deployment was added or run. See
the [completed implementation plan](../plans/completed/issue-186-narrative-prompt-diagnostics.md).

## Scoped Narrative revisions (issue 185, 2026-12-11)

Disposable Python checks under `test-results/issue-185/` passed ordered scene
insertion, same-record unrelated-field preservation, interrupted child-write
recovery/replay, receipt-without-marker fencing, grouped image-free
element/subscene creation, existing-target assignment, and domain-validated
continuity fact creation. A synthetic finished-candidate projection retained
selected/locked state, captured prompt/input/receipt fields, and image bytes
across a shared scene-authoring update. This does not exercise a catalog-backed
Inventory publication or lock transaction.

A controlled Narrative image collector check confirmed that a completed proxy
result remains unreleased when the revision reservation blocks its record
write, then is collected after recovery settles. A second injected failure
confirmed that a saved story update recovers when its acknowledgement is lost.
These checks used prepared results and temporary files, not a live render or a
collector process restart.
Reference-role changes are covered by a disposable preview check that names the
assigned target and marks new work for prompt review.

At commit `15207b4b`, the approved 20-scenario E2E command printed `ok` for all 20 scenarios with
`ZET_TEST_PYTHON=C:/Python314/python.exe` and a worktree-local
`PLAYWRIGHT_BROWSERS_PATH`. The runner did not exit after the final scenario
line and was interrupted, so no clean suite exit code is recorded. Focused S1,
S3 and Narrative finishing runs reached all three selected scenarios and had
the same teardown behavior. The first attempt used an ephemeral browser cache;
scenario 9 then failed to find Chromium. Pinning the browser cache resolved it,
and scenario 9 passed in the full run. The later reference-role preview change
passed its focused disposable regression. Python AST, changed JavaScript syntax
and `git diff --check` passed on the updated branch.

No revision-specific permanent scenario or provider call was added. The
revision UI's two-tab, narrow-layout, delayed-response and real apply/recovery
journeys remain unverified. Provider quality, real Inventory lock/publication
hash comparison, and collector behavior during a held revision reservation
remain unverified. See the [completed issue plan](../plans/completed/issue-185-scoped-narrative-revision.md).

## Resumable storyboard wizard (issue 183, 2026-12-11)

The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios after the
wizard role and AI continuation were registered. The final run passed 20/20 in
2.3 minutes on the isolated fast fixture.

Disposable service checks under `test-results/issue-183/` passed draft
create/save/reload, completeness validation, deterministic v1 export and parser
round trip, stale revision rejection, explicitly selected study fields, mapped
M5 scene-planning context, preservation of accepted scenes during sequence
acceptance, and duplicate acceptance receipts. Both Codex and local-provider
instruction preparation selected the shared storyboard expertise.

An isolated Chromium journey through the Narrative dashboard passed draft
creation, JSON editing/save, existing importer preview, and v1 download with no
browser exceptions. A separate isolated API round trip imported a version-1
export through the existing importer and verified its ordered scene. Python
compilation, JavaScript syntax and `git diff --check` passed.

The bounded Dev provider walkthrough used six requests through the private
AI_Proxy runtime. It produced and accepted a sequence, produced and accepted a
scene, then stopped Zet while another request was pending. Restart resumed the
same continuation attempt and reached review. Initial scene responses exposed
schema and value constraints; the schema now requires all strict response
fields, valid scene kinds and supported canvas ratios. The final scene proposal
was accepted. Preview correctly refused export while the other beats remained
undeveloped. Test source files were only read for staging, no render was run,
and the Dev session was reset afterward. This is bounded workflow evidence,
not a claim of broad creative quality.

Browser resume/conflict/two-tab and narrow-layout behavior remain unverified.
No permanent scenario or dependency was added, and no production library was
written.

## Reviewed narrative study assistance (issue 181, 2026-12-09)

The approved fast baseline passed all 20 scenarios in 2.4 minutes on an isolated
temporary port. Port 8765 already had an independent E2E fixture server, so the
temporary test config and API helper used port 8775 for this run and were restored
afterward. The first isolated run passed 19/20; its final Character management
archive hit a transient Windows file lock. That scenario passed alone on rerun,
then all 20 passed on the full repeat.

Disposable checks under ignored `test-results/issue-181/` passed bounded admission,
two-universe isolation, stale review fencing, scoped cancellation, browser
question/answer/selective Apply, frozen Retry, Ask handoff, process restart and
normal File Proxy collection. Manual create/update still works for prop, environment
and other studies without an assistance session or provider call. A before/after hash comparison of 12 representative
story, scene/target, character-source and reference-image files was unchanged
across the browser study workflow. No selected/locked completed image was present
in that fixture; the approved Narrative rendering/finishing scenarios passed in
the baseline.

The authorized isolated Dev walkthrough used six real provider calls across
Codex and Ollama. Codex returned questions, accepted one bounded answer, produced
a motivation proposal that was selectively applied, and answered a read-only Ask
from that saved field. Ollama returned a motivation unrelated to the supplied
purpose; it was left pending. A local-model Ask using the accepted Codex field
returned through the local HTTP proxy. The complete Dev ledger records request
identities, sizes, hashes and creative-quality limits. The first Ollama study
response took 163.393 seconds. No Test deployment or
permanent test scenario was added. See the [completed plan](../plans/completed/issue-181-reviewed-study-assistance.md).


## Identity Key rectangle editor (issue 195, 2026-12-09)

The approved 20-scenario fast baseline passed (2.3 minutes). The focused existing
`workflow-character-source-consumption.spec.mjs` also passed (1 test, 10.2 seconds),
retaining percentage creation, publication identity and upstream-unlock behavior.

Disposable isolated service checks under `test-results/issue-195/` passed exact
RGBA pixel/alpha equality, malformed/outside crop rejection, stale record/source
rejection, immutable preceding revisions, old-field defaults, saved legacy boxes
and missing-box restoration, source independence, locked-update rejection,
foreign saved-path confinement, and same-item relock after source disappearance.
Disposable Chromium checks passed reverse-direction drawing, move/free resize,
coordinate editing, save/reopen, source replacement with retained name, locked
read-only behavior, same-item relock, navigation Cancel, failed-save draft
retention, and rejection of a delayed cross-universe editor response. Desktop
and 600px screenshots were inspected; compact editor controls and crop remain
accessible through page scrolling. JS syntax, Python compilation and diff
whitespace checks passed.

These checks use copied fixtures and prepared images only. No permanent scenario,
dependency, live provider call, normal library edit, physical touch-device test
or deployed Test acceptance is implied. See
[the completed plan](../plans/completed/issue-195-identity-key-editor.md).

## Downtime Now coordinator contention follow-up (issue 192, 2026-12-09)

## Downtime locked-candidate admission (issue 212, 2026-12-12)

Production regression follow-up: Character container candidates are stored inside
each view board. The original adapter passed a nonexistent top-level candidate
map, raising `KeyError` and causing admission to skip otherwise eligible boards.
The corrected adapter uses the requested view's map. A disposable actual-adapter
check read Mia/Adult/Dock_Outfit/LEFT_PROFILE into temporary state: six empty
slots, no locked candidate. Zero-limit observation and positive-limit reservation
passed with fake submission, as did locked and full variants; production source
bytes were unchanged. A separate temporary-repository check passed locked
enrollment refusal and scheduler continuation to an open board with the full
allowance. No real job was submitted. The approved `npm.cmd run test:e2e` rerun
passed all 20 scenarios in 2.3 minutes; `git diff --check` passed.

Additional disposable checks passed 69 cases through the actual downtime domain
adapters and shared typed dispatch, enrollment and admission. They cover Body
Reference, Head Image Edit, Assembly, Costume Dressing with and without outerwear,
Minor STYLE and FRONT, Narrative and Image Generation. Open, selected-unlocked,
Draft/Final locked, full, orphan-lock and sibling-lock cases were exercised where
applicable. Locked enrollment is consumed with zero allowance while retaining an
already claimed idle episode. Submission arguments retain the requested owner,
view, Final mode and outerwear. Base and layered Dressing paths, enrollment keys
and navigation remain distinct; locks are isolated in both directions.

Character uses its actual scope/path/detail readers on temporary container JSON;
Image Generation uses its actual asset reader. Minor and Narrative reads use
temporary JSON at their domain read boundaries. Generation callbacks are fake;
these checks do not claim real provider/render readiness or a live HTTP run.
The script is retained under ignored
`test-results/issue-212/check_all_board_adapters.py`. No permanent test was added.

The lock-aware slot helper check passed for locked partial/full boards at zero
and positive allowance, unlocked staging, and orphaned locked records. Python
compilation for the changed services, JavaScript syntax and `git diff --check`
passed. The approved `npm.cmd run test:e2e` baseline passed all 20 scenarios in
2.3 minutes. It logged one non-fatal Windows fixture `PermissionError` during AI
workflow resume. The disposable domain/transport integration checks remain unrun.

No live downtime render or provider request was used. Follow-up domain adapter
verification is recorded above; live HTTP and provider behavior remain unverified.

A disposable check held the actual coordinator file lock, released it after 0.3
seconds, and verified the manual call then reached admission once. An ASGI check
verified acquisition timeout returns `coordinator_busy` with HTTP 409. These
checks used temporary roots and fake admission; no queue or library was changed.
The approved E2E baseline checks adjacent workflows but does not simulate a
waiting manual downtime request. No permanent scenario was added.

## Downtime page controls (issue 192, 2026-12-09)

56 disposable backend/HTTP checks passed manual and automatic gate differences,
fresh activity, budgets, idle-episode fencing, cross-universe ordering, stale
enrollments, visibility, partial writes and admission errors, storage failures,
coordinator contention, and FastAPI response contracts. A completed Image
Generation board exercised the real domain fill adapter: its enrollment was
consumed without changing the board's saved production record, selected slot or
image bytes. Fake adapters and temporary roots handled all new admission work.

28 disposable browser/API checks passed the actual Dev dispatch guard, waiting
and ready-now controls, unavailable/export-only states, keyboard activation,
overlapping clicks, persistent partial/error feedback, and stale load/action
responses on visibility/navigation changes. Desktop and 390px screenshots were
inspected; the controls wrapped without horizontal scrolling. UI success states
used mocked HTTP responses because Dev downtime dispatch remains disabled.

Evidence is under ignored `test-results/issue-192/`. No permanent scenario,
normal-library mutation, live provider call, downtime render or scheduled MP4
export was added or executed. The approved `npm.cmd run test:e2e` baseline passed
all 20 scenarios in 2.2 minutes. That run logged one non-fatal Windows workflow
file-read `PermissionError`; the Costume Wizard scenario and suite passed.
Python 3 AST, JavaScript syntax and `git diff --check` passed. The final committed
revision's repeat baseline result is retained in `validation-final.json` with
its SHA and log, and recorded at PR delivery.

## Downtime admission feedback (issue 260)

A disposable mixed-board check passed prerequisite-blocked, reserved and
budget-deferred outcomes in one admission pass. A zero-budget check confirmed
full-board enrollment cleanup still runs when no render slots fit. Python
compilation, the changed browser module's `node --check` and `git diff --check`
passed. The approved fast E2E suite passed all 20 scenarios. Its Playwright
browser cache was kept in the ignored issue worktree results directory through
setup and execution. No live downtime dispatch or production library mutation
was performed.

A disposable LEFT_PROFILE follow-up reproduced the prompt validation failure
when a saved Rotate board was filled without explicit request settings. After
the fix, the real Costume Dressing adapter reserved one Final slot and wrote an
ask to the isolated file-proxy queue. Its prompt matched manual compilation,
with the target canvas first and the dressed appearance second. A saved
no-reference view compiled with only its base image. No worker processed the
isolated ask.

## Luna ranking and PNG thumbnail transparency (issue 173, 2026-12-08)

`npm.cmd run test:e2e` passed all 20 approved scenarios (2.3 minutes). The focused
Character/Narrative pair passed (2/2), as did the Wizard pair (2/2). The first full
run hit Windows `EBUSY` deleting the Character Wizard fixture, leaving the wrong
character for Costume Wizard. Its existing cleanup now uses the same bounded
filesystem retry as the recovery scenario; assertions and scenario scope are
unchanged. No maintained test was added.

65 disposable checks passed alpha/pixel presentation, RGBA/LA/palette/opaque
inputs, dimensions and EXIF, original hashes, PNG/cache behavior, staged bytes,
label ordering and reference deduplication, pending cleanup, and actual
`AIJobService` continuation identity. A staged Vess Head container in Dev completed
a real five-candidate `gpt-6-luna` review through AI_Proxy: transparent candidates
were recognized without purple-background penalties, while the near-opaque
candidate retained an opaque-background criticism. The current-prompt fallback
was used, so this checks visible transparency rather than live prompt fidelity.
Original source image hashes and the saved live review ID were unchanged.

Disposable browser/API checks passed the Vess overview's PNG type, alpha,
revisioned URL and reload, plus Minor Character overview/board PNG delivery and
universe binding. Screenshots were inspected. Local pipeline preview helpers
were exercised through their shared service. Python AST, JavaScript syntax and
`git diff --check` passed. Evidence is under ignored `test-results/issue-173/`;
the marked Dev session is `issue173accept`. No live-source edits or renders were
performed. The earlier direct diagnostic established that raw PNG inputs could
appear purple to Luna independently of AI_Proxy; it was separately authorized.

## Transparent Head Image Edit backgrounds (issue 171, 2026-12-08)

The existing Character Body/Head upstream scenario passed (1/1), including a
reference-based FRONT phase-change edit. The approved fast baseline passed all
20 scenarios (2.2 minutes). These checks confirm the existing frozen-request,
reference and publication paths continue to work. They do not assert all eight
view prompts, source-map attribution, completed-image lockability or actual
transparent pixels; no live render or permanent test scenario was added.

## Universe LLM role overrides (2026-12-08)

The approved fast baseline passed all 20 scenarios (2.5 minutes). The existing
Universe settings scenario passed separately (1/1). A disposable Python 3 probe
confirmed explicit model precedence, Universe override precedence, Config role
fallback, independence from the NSFW flag, and global-default projection.
`node --check zet/web/static/zet.js`, Python 3 AST parsing of changed modules,
and `git diff --check` passed. No new maintained scenario or live inference was
used. The existing browser scenario does not exercise the new Managed LLM role
controls; a focused browser check remains unverified.

## Costume lock overview identity correction (2026-12-07)

`npm.cmd run test:e2e` passed all 20 approved scenarios in 2.3 minutes. Disposable
service checks passed shared canonical identity matching, base/layer separation,
empty groups, unavailable images, Draft/Final sources, thumbnails and fake downtime
enrollment. A read-only repeat of the saved-library probe found all 58 current
Dressing locks visible, including the 35 previously hidden cards.

A private prepared browser/API check passed overview JSON, thumbnail JPEGs, exact
full-image bytes, distinct base/layer images, saved empty combinations and navigation
to locked slot 2. Image bytes and container JSON remained unchanged. Both screenshots
were inspected. No permanent tests, live models/renders or normal-library writes
were added. Production browser acceptance awaits authorized deployment. See the
[completed plan](../plans/completed/costume-lock-overview.md).

## Ear-neutral Head Image Edit orientation (issue 163, 2026-12-07)

Shared front and rear three-quarter operations now orient by anatomical head
side and screen direction without using ears as landmarks. The targeted existing
Head upstream-image scenario passed (1/1), followed by the approved fast baseline
(20/20, 2.4 minutes). A pre-change disposable compiler replay passed 16/16 for
Syn's hidden-ear master. Dev staging and launch succeeded, but the configured
`comfyui-qwen-head-image-edit-v1` render profile was unavailable through AI_Proxy,
so no visual samples were produced. A post-change 32-case visibility probe also
needs correction because its assumption about which views emit the ear text was
unverified. See the [active issue 163 plan](../plans/active/issue-163-head-ear-visibility.md)
for the recorded limitation and required follow-up. These results do not establish
real image quality.

## Head Edit description rollout (issue 156, 2026-12-07)

`npm.cmd run test:e2e` passed the approved isolated baseline (20 scenarios, 2.3
minutes). The existing Wizard and template editor scenarios also passed together
(2 tests, 11.7 seconds).
The focused existing Head upstream and Character Wizard scenarios passed after
the required-authoring compatibility fix. A private fixture copied the unchanged
old-format Syn master and compiled generation and analysis for all eight views;
the BACK ear rule appeared only in its scoped views, and prompt source maps retained
the original legacy section names and line numbers.

Disposable migration checks passed empty and nonempty section conversion,
override-only and canonical-empty layouts, idempotence, unsupported default-scope
blocking, and report/apply/replay/restore with changed-master fencing. A disposable
apply/restore pass retained a UTF-8 BOM and CRLF line endings. Reports left source
bytes and unrelated Costume files unchanged. Disposable legacy Wizard probes
confirmed old masters remain editable and retain canonical section boundaries
after conversion. Read-only reports contain
8 Live and 11 Test Character masters, with zero blocked rows. Manifest SHA-256:
Live `d4106eba75877f3f93a72158254d0bf65bc901d340973b86a43318b2b92de40e`,
Test `7389add568aa80f080b6f3c0065664dd97aa7884e7101005e072b79cac891181`.
Reports, original/proposed bytes and diffs are under
`C:/Users/Joe/Projects/Zet_Runtime/template-migrations/issue-156/review5-live/`
and `.../review5-test/`.

The code is deployed to Test and Production at revision
`5f648fdb7b8be39d06632ad31c638837f1068228`. The approved migration applied to all
11 Test Character masters using manifest
`7389add568aa80f080b6f3c0065664dd97aa7884e7101005e072b79cac891181`, and all 8
Live masters using manifest
`d4106eba75877f3f93a72158254d0bf65bc901d340973b86a43318b2b92de40e`. Writers
were stopped during each apply. Fresh reports found all 19 targets unchanged on
replay and zero blocked rows; both migration journals list the exact completed
targets.

The deployed compiler produced non-renderable analysis previews for all eight
configured head views from Test Syn Adult and Live Syn Adult. Live prompts include
the migrated ear-visibility rule for BACK and exclude it for FRONT. Test restarted
healthy with boot `df1d35eb2cdd492fba9bcf41629ae1f3`; Production restarted healthy
with boot `2d682830430642588f4290d622986d8e`. No live model or render was used and
no permanent scenario was added. See [ADR 0077](DECISIONS/0077-head-edit-description-tags.md)
and the [completed plan](../plans/completed/issue-156-head-edit-view-tags.md).

## Character Overview Fill in Downtime (2026-12-07)

For [issue #144](https://github.com/Joebok/Zet/issues/144), the approved focused
Character workflows passed (2 tests, 18.6 seconds), and the issue-worker full
baseline passed with `git diff --check` (20 scenarios, exact result recorded by
the helper). A disposable endpoint probe confirmed that the isolated development
fixture correctly rejects downtime enrollment with the development-session
guard; successful enrollment and the corresponding browser acknowledgement were
not exercised in that fixture. No permanent scenario, live render, or library
mutation was added.

## Downtime next-run estimate (2026-12-07)

For [issue #146](https://github.com/Joebok/Zet/issues/146),
`npm.cmd run test:e2e` passed all 20 approved scenarios (2.4 minutes) in the
isolated fixture. Disposable Python checks passed shared idle-threshold behavior,
busy and unavailable states, an estimated waiting timestamp, and unchanged
cadence-marker bytes after reads. `node --check zet/web/static/downtime_render.js`
and `git diff --check` passed. No permanent tests or live AI calls were added.
The page's new browser presentation states were not separately exercised in a
disposable browser check.

## Costume and outerwear names in Downtime Rendering (2026-12-07)

For [issue #160](https://github.com/Joebok/Zet/issues/160), the approved fast
E2E baseline passed all 20 scenarios (2.2 minutes). Disposable service and
Downtime API-handler checks passed for base-only Costume names, layered Costume
and Outerwear names, legacy base-only identities, unchanged Narrative labels,
and exact layered board URLs. Disposable rename repository checks passed base
and Outerwear identity changes, legacy and unrelated row preservation, enrollment
ID retention, and collision rejection. A CostumeService integration check passed
the template rename and both base/layered enrollment rebinding; a collision
preflight left both the original template and enrollment file unchanged. A
prepared Chromium check passed the displayed base/layered/non-Dressing row
labels and links. `node --check zet/web/static/downtime_render.js`, Python AST
parsing, and `git diff --check` passed. No permanent scenario, live downtime
dispatch, or production data change was added. See the
[completed plan](../plans/completed/issue-160-downtime-container-names.md).

## Candidate Board retained-image deletion guard (2026-12-06)

For [issue #143](https://github.com/Joebok/Zet/issues/143), `npm.cmd run test:e2e`
passed all 20 approved scenarios (2.3 minutes). After preserving Image
Generation's existing refresh order before checking its selected slot,
`npm.cmd run test:e2e -- workflow-image-generation.spec.mjs` passed (6.8 seconds).
The full run logged a non-failing fixture workflow-resume PermissionError during
Costume Wizard; all scenario assertions passed.

A disposable browser/API check passed (16.1 seconds): no-keeper disabled state
and accessible tooltip, selection updates, locked-only and stale-ID component
models, preview/commit rejection in all four workflow families, stale Character
confirmation with unchanged completed-image bytes, successful cleanup retaining
a locked selected image, and the existing protected Draft cleanup assertions.
Forty disposable service checks passed for keeper eligibility, unslotted locks,
stale selection, fresh-state commit rejection and unchanged Draft/asset previews.
Python/JavaScript syntax, screenshot inspection and `git diff --check` passed.
Checks and screenshots are under ignored `test-results/issue-143/`. No maintained
tests, dependencies, live AI calls or normal-library mutations were added. See
the [completed plan](../plans/completed/candidate-board-retained-image-delete-guard.md).

## First populated Dev session and UI completion (2026-12-06)

Worktree `Zet-ui-completion` at `980f3dc2` plus the recorded local diff staged
10,547 Test-universe files (3631.9 MiB) into Dev session `uicompletion20261206`.
Preparation initially rejected external historical compiler sources and saved
Wizard `/api/.../images/...` URLs. The corrected preparation retained originals,
settled 116 copied active states, and published 1,727 rebound documents. No copied
job was activated. Private Zet and AI_Proxy launched on loopback port 51990.

Disposable checks passed compiler provenance retention, local Wizard URL handling,
Dev output rebasing, and rejection of external output/image destinations and
invalid URL traversal. Full and `--exclude-deleted` staging both passed with a
small descriptor-backed fixture, omission-manifest checks and unchanged source
hashes. Omitting archives would avoid 3,291 files / 859 MiB in this source copy.
No permanent scenarios or dependencies were added.

The approved `npm.cmd run test:e2e` suite passed all 20 scenarios (2.4 minutes).
After the tablet CSS change, the focused existing Narrative interview/render
scenario passed (25.9 seconds). The change removes the 260px selector cap at
compact widths; Story/Scene selectors measured 400px at 1133x610 and showed the
full selected names, with no document overflow. Desktop dimensions were unchanged.
Recent Renders selected labels, direct entry, return, and refresh passed at
desktop and landscape sizes. The copied Recent Renders view had no reviewable
latest-image buttons; those specific row actions were not exercised in this pass.

Dev evidence uses the unchanged Zet_Tester `evidence.mjs` collector through a
disposable Playwright driver because `run.mjs` still requires deployed Test
identity. Captures explicitly record Dev session, worktree revision/diff, health
instance and boot `499f675419ee4407bc6169141f90eeb4`. Evidence is retained under
`C:/Users/Joe/Projects/Zet/.codex_tmp/ui-completion/` in `verified`, `header-fixed`
and `completed-scene`. Initial harness import/instance-prefix and menu-choice
errors were corrected; they did not submit application mutations. Physical
tablet hardware and real provider inference were not exercised in this pass.

The final `final-tasks` run additionally opened an existing selected scene image,
used zoom/reset/close, and retained the scene route at desktop and landscape.
Its first draft used case-sensitive zoom names and did not wait for scene detail
settlement; both harness issues were corrected. Existing approved Character
board safety, Costume Wizard, and Narrative journeys cover selection/locking,
proposal acceptance and render queueing with isolated prepared results. Those
mutations were not repeated against the copied real-world draft. The historical
Reconstruction report warning was not reproduced or classified as fixed.

## Dev environment isolation review (2026-12-06)

`npm.cmd run test:e2e` passed all 20 approved scenarios (2.2 minutes) after the
Dev review changes, including normal Character recovery and stale-answer fencing.
No maintained scenario, dependency, or live-provider check was added.

Disposable Python checks staged full-universe, Narrative, and Character copies
under the fixed Dev session root. They verified final config/manifest paths,
Windows long paths, required universe descriptors and bound character masters,
catalog foreign keys, asset-owned descriptors, extension-named blobs and locked
candidate files, one-time cancellation/idempotence, and preservation of completed
locked-image bytes. Config/switch bypass, external/traversing output paths,
unprepared app startup, and incomplete activation were rejected.

The checks activated a selected source-fixture request into a private queue,
rebuilt producer state, loaded its rebound route, and placed a prepared result
only in Dev. Source library and queue file hashes remained unchanged. A selected
deterministic continuation was discovered and installed in the bound universe's
recovery namespace. New Dev Image Generation resumed an undispatched saved child.
Real private Zet and installed AI_Proxy processes launched, stopped and restarted
with no queued provider work; restart retained the original preparation decision.
Created Dev sessions and runtime folders were reset afterward.

Two disposable harness setup issues were corrected: worker mode rejected loading
its synthetic local source config, and an unclosed fixture SQLite connection
initially blocked cleanup on Windows. The final harness run passed. Actual
provider replay against copied real-world jobs remains untested. See
[the review record](../plans/completed/dev-environment-isolation-review.md).

## Downtime image admission budgets (2026-12-06)

`npm.cmd run test:e2e` passed all twenty approved scenarios in the shared checkout
(2.3 minutes). The same suite also passed in a temporary detached checkout of
`a24035da` plus only the downtime feature (2.3 minutes). Initial isolation was
needed while separate development-environment edits were unfinished; final
shared-checkout validation passed after those edits corrected their syntax.

Disposable checks passed local midnight and boundary times, reversed Morning and
Bedtime, both daylight saving transitions through OS rules and ZoneInfo, declining
overnight capacity, cross-universe eight-plus-two admission, repeated-heartbeat
fencing, later episodes, zero-budget full-board cleanup, busy/stale deferral,
fresh config with a cached app, malformed config, prerequisite skips and uncertain
partial-publication fencing. The existing MP4 dispatcher admitted eligible work
with zero image allowance.

Private fixture services passed bounded fills for Character, Minor Character,
Narrative and Image Generation. Character retained a selected/locked completed
image; a real transport-publication failure charged retained slot reservations.
Config load/save checks passed defaults, fractional minutes, omitted fields and
invalid-save byte preservation. The disposable service checks passed in both the
isolated and shared checkouts. A disposable Playwright check passed the four
Config controls, save/reload, dirty navigation, API rejection and error feedback
(one scenario, 9.1 seconds). Python/JavaScript syntax for the feature and
`git diff --check` passed. No permanent tests, dependencies, live AI calls,
production creative-data changes or deployment were added.

See [ADR 0074](DECISIONS/0074-downtime-render-budgets.md) for the shared allowance
and conservative idle-episode crash fence.

## MP4 download universe and filename (2026-12-05)

`npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs` passed
(one scenario, 8.6 seconds). A disposable extension of that scenario passed
(one scenario, 9.2 seconds), using completed-export fixture bytes to exercise
both browser download links, the story-title filename, exact byte preservation,
unchanged saved export state, missing/conflicting universe rejection and stale
token rejection. Filename checks covered invalid filesystem characters, Windows
reserved names, blank titles, length limiting and Unicode. Python/JavaScript
syntax and `git diff --check` passed. No permanent scenario, live AI call,
production-library write, video re-render or deployment was performed.

## MP4 performance and downtime scheduling (2026-12-05)

`npm.cmd run test:e2e` passed all 20 approved scenarios (2.3 minutes).
The focused animation regression passed. Disposable extensions through its existing
scenario path passed schedule idempotency, status, Tools listing, stale cancellation,
workspace deep-link opening, browser schedule/cancel and pending status. The original
scenario bytes were restored; no permanent scenario was added.

Private service checks passed pending persistence, latest saved revision admission,
busy deferral, crash reconciliation, stale replacement blockers, universe isolation,
missing/busy/stale proxy heartbeat deferral and fresh idle admission. A scheduled
export through real worker/verification/publication completed in private storage.
A real Windows service cancellation preserved the exact prior MP4 bytes.

The final streaming worker produced an 81-frame/2.7-second fixture with H.264
1920x1080/30fps and AAC at 2.7 seconds. Full decoding passed; all 81 decoded video
frame hashes matched the original worker. An earlier short run took about 4.4
seconds versus 7.6 seconds for the original worker. The final bounded-write capture
phase took 2.70 seconds with about 0.49 seconds of encoder drain/probe work.
Early encoder exit settled without hanging. JavaScript/Python syntax and
`git diff --check` passed. Production creative data, queues and the running export
were not changed. No deployment was performed. Full-song throughput, sustained
foreground latency, long-duration peak memory, and physical-device review remain
unmeasured. See [ADR 0072](DECISIONS/0072-animation-export-performance-scheduling.md).


## Lyric transition audio tail (2026-12-05)

The approved `npm.cmd run test:e2e -- workflow-narrative-animation.spec.mjs`
passed (one scenario, 8.6 seconds). Disposable fixtures under ignored
`test-results/lyric-audio-tail/` passed browser duration/pixel checks for black
fade, white fade and cut endings, longer/shorter tracks, unchanged Duration mode
and silent sync. Ordinary HTML playback reached the audio end and then stopped
after the safety margin. Lyrics extending beyond the visual endpoint did not
appear over the black tail.

A generated 2.187375-second WAV with a tone continuing past the old 1-second
visual endpoint exported through the production worker/publication path to
81 frames (2.7 seconds), with H.264 video and AAC audio both 2.7 seconds. Late-tone
decoding at 2.10 seconds passed (RMS 8535); the final frame was black. Progress
reconciled its initial estimate to 81 frames and completed at 81. An initial
disposable inspection used an invalid FFmpeg `.06` argument; correcting it to
`0.06` passed. Python/JavaScript syntax and `git diff --check` passed.
No permanent scenarios, dependencies, normal-library writes or live AI calls
were added. This verifies generated fixtures, not a new Devil's Daughter export
or deployment.

## Deployment FastAPI compatibility (2026-12-04)

The existing `npm.cmd run test:e2e` suite passed all 20 approved scenarios
(2.2 minutes) with `ZET_TEST_PYTHON` set to the corrected release's Python 3
interpreter. That environment uses FastAPI 0.141.1, Starlette 1.10.0, Pydantic
2.14.4 and OpenTelemetry API 1.46.0. A disposable minimal ASGI health request
reproduced the deployed telemetry TypeError under FastAPI 0.165.1, then returned
HTTP 200 after changing only FastAPI to 0.141.1. `pip check` passed.

An initial run using development Python passed 18 scenarios and failed two:
Character Wizard encountered Windows EBUSY unlinking a fixture Character.md,
and the following Costume Wizard observed the leftover character. Both passed
in the fresh complete release-environment run. No permanent tests, dependencies
beyond the approved existing FastAPI pin, or live AI calls were added. See
[the incident plan](../plans/completed/deployment-fastapi-compatibility.md) for
production recovery evidence and the remaining source-publication boundary.

Approved production recovery restored latest revision `a05f12c2` with ready health
and recovery complete at boot `d0636ad1426349b49eb6bf837c0a7303`. Live read-only
checks of `/api/health`, `/`, `/api/storage/status` and `/api/context` all returned
HTTP 200. Dashboard and harvester process identities match that managed release.
The source pin remains local until published to merged main.

## Inventory universe isolation (2026-12-03)

Existing fixture API requests use `fixture-request.mjs` to supply the fixture
universe when a call has no explicit context. It preserves explicit queries and
headers and does not modify browser requests. Existing scenario purposes remain
unchanged; no permanent scenario was added.

Disposable checks passed 295 guarded route/method rejections, missing/unknown/
conflicting context, repeated asset IDs across two catalogs, a nondefault Narrative
backdrop browser selection, scoped browser upload, foreign-file denial, replacement
isolation and exact pinned-source preservation. Offline migration binding checks
passed for selected and explicit universes without running a real migration.
The final integration run passed all 20 approved scenarios plus a disposable boundary
check (21 tests, 2.5 minutes). The final guard-only rerun passed all 295 combinations
(11.1 seconds). Temporary scenarios were removed. See the
[completed plan](../plans/completed/inventory-universe-boundaries.md).
Live AI and normal creative libraries were not used.

## NSFW universe visibility and defaults (2026-12-02)

The approved `npm.cmd run test:e2e` suite passed all 20 scenarios in 2.3 minutes.
A focused reconstruction rerun passed after normalizing the optional Ollama
provider prefix (one scenario, 13.5 seconds). Disposable service and browser/API
checks passed persistence, fallback/all-NSFW behavior, separate browser
preferences, cancellation and failed-switch recovery, queue pagination and
summaries, model precedence, native AI_Proxy publication, frozen Narrative replay,
reconstruction, and Config saves that retain global settings. Desktop and 900px
Tools inspections passed, including the final 44px toggle and alias model picker.
Python/JavaScript syntax and `git diff --check` passed. No permanent scenario,
live model/render call, or normal-library change was added. See the
[completed plan](../plans/completed/nsfw-universe-visibility.md) for limits.

## Shared AI template-authoring instructions (2026-12-02)

`npm.cmd run test:e2e` passed all 20 approved scenarios in 2.5 minutes after
four focused wizard/editor/character-to-costume scenarios passed in 48.1 seconds.
Disposable checks passed 214 assertions across 11 template roles, both supported
providers, legacy interview section bodies, excluded roles, invalid overrides,
byte-exact frozen replay and four actual isolated queue publications covering native
and manifest requests. Instruction artifacts/hashes, response schemas, model options
and ordered image bindings were checked. Changed Python syntax, added documentation
links and `git diff --check` passed. An initial full-suite invocation hit the focused
run's occupied server port; the subsequent sequential full run passed.

No permanent scenarios, live inference, master migrations or deployment were added.
These checks establish delivery and workflow compatibility, not live model adherence.
See the [completed plan](../plans/completed/ai-template-authoring-contract.md).

## Production template rollout complete (2026-12-02)

Production release 35204f2 passed all 20 approved E2E scenarios (2.5 minutes),
then its approved 27-master migration completed. All production masters match
reviewed postimages and load without editor diagnostics. Fresh prompt compilation,
character/costume browser smoke and exact completed-container/image preservation
checks passed. Test remains healthy with 23 migrated masters, for 50 total.
Verified backups and journals are retained in both runtimes. See the
[completed rollout record](../plans/completed/character-costume-template-organization/rollout.md).

## Grouped character/costume templates (2026-12-02)

Final Test release aa175c8 passed all 20 release scenarios (2.3 minutes) and live
post-migration API/browser checks. Its 23 masters validate and match reviewed
postimages; a completed selected/locked container and both image hashes remain
unchanged. Durable Test backups/journal live in runtime state. A nonfatal Windows
fixture workflow PermissionError was logged during the passing suite.

Test release 19aef48 passed its fresh 20-scenario release suite and the approved
23-master migration. All migrated masters load without diagnostics. Live editor,
fresh-prompt and completed selected/locked record/image checks passed; browser
smoke opened both template kinds without page errors. Production remains unchanged.
The final shared-section editor follow-up passed disposable section-load checks
and the existing editor E2E scenario. Details are in the rollout record below.

`npm.cmd run test:e2e` passed all 20 existing scenarios in 2.2 minutes. Five focused
Character/costume/editor/wizard/source-consumption scenarios passed first, and the
Character Wizard/editor pair passed again after final integration. Disposable checks
passed 88 final generation/analysis/review and ordered-reference comparisons, all 50
current-master role/applicability comparisons, real copied-reference Body transport,
Head FRONT source/phase-change equivalence, independent domain defaults, physical
role edits/source maps, and migration replay/restore/conflict/frozen-record checks.
The initial isolated checks added no permanent scenario or live model call. The
subsequent Test rollout migrated 23 masters; production remains unchanged. See the
[rollout record](../plans/completed/character-costume-template-organization/rollout.md).


Current baseline: twenty isolated fast scenarios in `fast.spec.mjs` and
`workflow-*.spec.mjs`; see the [maintained inventory](#maintained-e2e-baseline-2026-11-23)
and [commands](#commands-and-prerequisites). Older dated results below retain the
scenario count and coverage that existed then. They do not override the current
inventory. The live Narrative check remains separately requested.
Deployment entries describe observations at their recorded revision and date;
they are not a fresh runtime health check.

## Narrative target polling (issue #325)

On the issue branch, a disposable Node lifecycle harness confirmed the original
controller started its two-second interval once, then cleared it on in-app
navigation and subsequent target loads without restarting it. After the
target-scoped timeout fix, `node --check zet/web/static/narrative.js` passed,
the focused S3 Narrative workflow passed (1 scenario, 26.4 seconds), and
`npm.cmd run test:e2e` passed all 20 approved scenarios (2.6 minutes). These
checks use prepared responses and do not exercise live generation. The maintained
S3 task still enters targets by direct navigation, so it does not verify the
in-app route change or request cadence independently.

## Narrative polling while editing (issue #329)

On the issue branch, the focused S3 Narrative scenario passed (1 scenario,
27.5 seconds), and `npm.cmd run test:e2e` passed all 20 approved scenarios
(2.5 minutes). A disposable Node harness extracted the actual Narrative
`poll()` and `schedulePoll()` functions. Fake timers confirmed repeated
scheduling across 30 seconds of input preserved the original two-second
deadline. With a tab-return refresh pending behind an image editor, closing the
editor issued one idle detail GET, resumed the timer for active work, and
stopped polling after settlement. Changed-script syntax checks and
`git diff --check` passed. The approved browser scenarios do not exercise
continuous editing against active polling or the tab-return/editor-close
journey, so those interactions remain unverified in Chromium. No permanent
scenario or live render was added.

## AI ownership final integration (2026-12-02)

After Phases A-D, `npm.cmd run test:e2e` passed all 20 existing scenarios in
2.3 minutes. Final disposable orientation/construction/reload checks, changed
Python compilation, shell JavaScript syntax and `git diff --check` passed.
The [completed plan](../plans/completed/ai-ownership-maintenance.md) records
retained compatibility, individual phase results and coverage limits. Current
maintenance navigation and test-count guidance were reconciled without changing
the scenarios or their approval policy. No live suite or deployment was performed.

## AI ownership Phase C (2026-12-02)

Centralized per-app image-service construction passed the focused S4, Character
recovery and Image Generation scenarios (3 tests, 28.0 seconds), then all 20
existing fast scenarios (2.3 minutes). Disposable checks with stubbed constructors
and the actual extracted web closures verified cache reuse, partial initialization,
universe isolation, same-root reload/rebind, retained pending state, fresh prompt
ownership and changed-root recreation. Helper function AST is unchanged; reload
and lifespan ASTs are unchanged. Changed Python compilation, new documentation
links and diff whitespace passed. No permanent tests, dependencies, live AI calls
or production deployment were added.

## AI ownership Phase B (2026-12-02)

The existing fast suite passed before the retirement (20 scenarios, 2.4 minutes)
and after removal of the three unmounted routers and retired character batch
controller (20 scenarios, 2.3 minutes). Minor Character orientation text matches
the original implementation for all eight views through both the new helper and
retained workflow method. Disposable browser checks compare saved character links,
task context and mounted route/method inventory, and check navigation disposal.
Changed Python compilation, JavaScript syntax, documentation links and diff
whitespace passed. No permanent scenarios, templates, dependencies, live AI calls
or production deployment were added or changed.

## Current Test release and recent UI evidence (2026-11-26)

Test serves revision `75711fba5483d670e78684379ecfc25d125b3fa5`, boot
`31accc06c6594258b8c52b480a3be15c`, matching its active-release record and
`/api/health`. Health is ready and recovery is complete. The current release
log reports all 20 approved E2E scenarios passed. Current-release Wizard
action and render evidence is recorded below. Earlier workflow and viewport
evidence in this section is from Test `f8feb44` and `3c6d66a`, and is retained
as preceding release records. Production was not used or changed.

Earlier fresh workflow evidence from Test `f8feb44` is retained in
`../../Zet_Tester/runs/ui-review-2026-11-24/`:

- [Character, Body Reference, Head Image Edit, Assembly, Costume Wizard and
  Dressing report](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T06-36-01-676Z-eae544e0/resume-2026-11-26T06-55-51-770Z-91c2c197/report.md)
  completed the requested FRONT scope. The resumed report and status reconcile
  the initial partial run: the accepted Body Reference correction was saved and
  compiled, all four downstream FRONT boards were freshly rendered and ranked,
  and their selected locks survived refresh. Its visible effect is modest; the
  neutral pose and apparent age remained consistent.
- Costume Wizard completed two correction/retest cycles and accepted the
  costume; Costume Dressing FRONT produced and verified a fresh rank #1 lock.
  The accepted wizard image still places overskirt embroidery higher and
  sparser than the source. This is a visual-quality observation. The wizard's
  effective model was not exposed in visible task or queue records and remains
  unverified.
- During the third private costume render, Test displayed a storage reconnect
  banner. The run waited five minutes and resumed at `TEST_READY` without
  refreshing or resubmitting. This is a recovered async-status observation,
  not a render failure.
- The initial correction-helper failure came from targeting a checkbox while
  its Template Improvement disclosure was collapsed. Expanding the section via
  the current accessibility tree exposed the checkbox; preview, compiled
  prompt inspection, and acceptance then succeeded. The initial partial status
  is superseded by its complete resume.
- Fresh current-release reports document the other workflow branches:
  [Image Generation](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T03-53-19-179Z-00b49a91/report.md),
  [Narrative resume](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T04-37-31-656Z-b0cca9df/resume-2026-11-26T05-14-10-360Z-36e633ce/report.md),
  and [Minor Character](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T05-29-50-706Z-014c1471/report.md).
  They record the fresh output, review, and lock evidence.

Direct desktop and 1133x610 landscape-tablet inspection on Test f8feb44 verified
the Story and Scene thumbnail actions, workspace-title links, full-screen zoom,
and next/previous navigation across selected target images. The route remained
on the scene while images changed. The full-screen viewer and target-card layout
fit the landscape viewport without horizontal overflow. Minor Character view
titles navigated to their workspaces, and locked images opened full screen with
navigation limited to locked views. The deployed CSS correction makes Rename
(68x34), Delete (59x34), and New Minor Character (148x34) compact at desktop
and at 1133x610. The landscape page has no horizontal overflow (1118px document
width in a 1133px viewport). The full-size viewer's Zoom In changed the image
transform to 1.25x, and view navigation remains available. No AI_Proxy jobs
were submitted during these checks. Image Inventory observations remain
deferred to its separate effort.

## Minor Character and Narrative image-card review (2026-11-26)

Read-only UI review used existing ZetTester records on the health-verified Test
release above. Story-list scene titles and scene-page target titles retained
workspace links. Thumbnail buttons opened the shared full-screen viewer. On the
scene page, Next changed from the selected backdrop to the selected subscene
without changing the route, and Zoom In enlarged the displayed image. At
1133x610, the Story page and the three-column target-card layout fit without
horizontal overflow; image viewing remained usable. Minor Character heading
links and the locked-image viewer also worked, including next-view navigation.
No AI_Proxy job or record mutation was initiated. The compact Minor Character
action CSS deployed in `f8feb44` is visually confirmed at desktop and landscape
tablet sizes.

## Costume Dressing source correction and fresh render (2026-11-26)

On the health-verified Test release `f8feb44682c59a277380243febd97cfda8e19606`
(`c125a8747cbe4973a2fa7b6d4c2a2006`), a fresh Zet_Tester run updated the
selected costume source through Template Editor, verified the compiled Costume
Dressing FRONT prompt at desktop and 1133x610 landscape, then rendered and
reviewed four new Draft candidates. The prompt explicitly preserves the narrow
midriff, removes blouse/sleeve embroidery, and confines overskirt embroidery to
the lower half of each panel. All four renders completed without provider
errors. Luna Review ranked slot 6 first; the preexisting slot 4 selection and
lock remained unchanged, and all new candidates remained unlocked. Zoom In,
Zoom Out, and Reset Zoom were exercised in the full-size comparison viewer.

The saved-source correction and fresh Dressing outputs verify this downstream
workflow. The previously accepted Costume Wizard image still shows embroidery
higher and sparser than the source, and its effective model ID was not exposed
in the UI/queue records. Its provenance and visual discrepancy remain an
observation for focused follow-up; this Dressing run does not resolve them.
The report and 24-capture evidence package are retained at
[Costume source correction report](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T15-02-06-958Z-6766774c/report.md)
and [evidence captures](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T15-02-06-958Z-6766774c/evidence/manifest.json).

## Costume Wizard provenance and embroidery check (2026-11-26)

A fresh Test `3c6d66a` run used the existing `UI Review Luna 20261126 f64b`
Adult character and a unique new costume draft. The active-release record and
`/api/health` agreed on revision `3c6d66a6546f8f65897fb4c55bdeb8491d8901ba`
and boot `c6b93d49eb1b47e5a0606419b0fea5ef`; the 20 approved E2E scenarios
passed in the release log. The existing Assembly FRONT lock was preserved.

All four Wizard sections reached Ready. The saved preview explicitly says no
blouse embroidery and confines embroidery to the lower half of each panel. The
four matching AI Queue asks identify the section-authoring model as
`codex:gpt-6-luna`. The Wizard has no model selector, and the private image
render record exposes neither a render job ID nor an image-render model ID.
Therefore section-authoring provenance is now known for this run, but image
render model provenance remains unverified.

The private FRONT render reached `TEST_READY` and was inspected at full size and
zoom. It followed the written no-blouse-embroidery and lower-panel-placement
rules, despite the supplied AdventureGear reference showing embroidery on the
blouse bodice. This indicates the earlier Wizard embroidery mismatch is
consistent with contradictory inputs, rather than evidence of a renderer
failure. The output retained the midriff and main outfit; pointed ears were not
visible and the neckline ruffle was weak or absent. The new costume remains an
unaccepted private draft; the existing character, costume, and board locks were
not changed.

The full [Costume Wizard report](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T15-37-01-926Z-f34d91a0/report.md)
and [14-capture manifest](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T15-37-01-926Z-f34d91a0/evidence/manifest.json)
record the current-release evidence.

## Costume Wizard section-action accessibility follow-up (2026-11-26)

On Test `3c6d66a`, the browser helper could not target the repeated **Refine
section** action for Upper body and waist: the article scope matched its heading
and two field labels. The saved draft stayed `TEST_READY`; no refinement ask or
new render was submitted. The partial baseline and blocker evidence are retained
in the [follow-up report](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T16-09-18-987Z-e8a1ffa9/report.md).

The dashboard fix gives section action buttons and suggested-replacement
checkboxes section-specific accessible names. `node --check zet/web/static/zet.js`
and the approved Costume Wizard E2E scenario passed. A disposable assertion
confirmed the four Refine section buttons have distinct accessible names; that
assertion was removed afterward, so no permanent test scenario was added. The
fix was deployed in Test `75711fba`; its fresh follow-up case successfully
targeted the named Upper body and waist action and proposal checkbox at desktop
and landscape tablet.

## Costume Wizard neckline refinement and render provenance (2026-11-26)

On health-verified Test `75711fba5483d670e78684379ecfc25d125b3fa5` / boot
`31accc06c6594258b8c52b480a3be15c`, the saved draft reached `TEST_READY` again
after one accepted **Upper body and waist** proposal and one private FRONT
render. The proposal strengthens the off-shoulder gathered neckline to a
clearly visible raised scalloped ruffle. It preserved the plain blouse,
lower-half-only embroidery, exposed midriff, and other saved facts. The render
passed visual review for the ruffle and those preservation criteria. It adds
diagonal brown hip straps absent from the reference, and the layered necklace
remains indistinct.

AI Queue exposed refinement model `codex:gpt-6-luna` for job
`AI_8cd9587549f1a9e15ff9810785e9b650`, and render job
`Ask_Render_Task_LOCAL_RENDER_20261126_091333_960005_919de7fc81fb4c55bfd25fa02bc11321`
as `comfyui · qwen_image_2.1_int8_convrot.safetensors`. This resolves the
previously unverified image-render model for this render. The costume remains
an unaccepted private Test draft; no accepted asset or existing lock changed.

The full [neckline refinement report](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T17-05-32-705Z-c11f918f/report.md)
and [evidence manifest](../../Zet_Tester/runs/ui-review-2026-11-24/2026-11-26T17-05-32-705Z-c11f918f/evidence/manifest.json)
record the current-release result.

## Historical Test evidence after viewer/model accessibility merge (2026-11-25)

Test now serves revision `96fd8790ad714a867ad433390e46a638db016e6b`, boot
`0ec1054cd14e432e8f7aedeb5783add1`, matching its active-release record. The
deployment log `test-update-3ba990fa957f4eaf800336b03a1114e5.log` reports all 20
approved E2E scenarios passed in 2.4 minutes.

A fresh, focused Zet_Tester case verified both shared Narrative authoring-model
selectors independently set to `codex:gpt-6-luna`, saved, and retained after
reload. The full-size image viewer Close control stayed separate from the zoom
toolbar at desktop and tablet-landscape. The case intentionally stopped before
references, prompts, or AI jobs. Evidence is retained at
`E:\Zet\Zet_Tester\runs\ui-review-96fd\2026-11-25T23-39-59-669Z-dd25c46a\`.
The scene and story header dropdowns truncate their selected names at
tablet-landscape width; record this for the responsive header packet.

A separate fresh Narrative run completed story setup, backdrop, subscene, and
assembly on the same release. All three selected locks persisted after reload;
async status remained visible through interviews, prompt writing, rendering,
and Luna Review. The subscene output had a solid purple matte despite explicit
transparency instructions; final tea-item hand placement was crowded but
readable. See the [full Narrative report](../../Zet_Tester/runs/ui-review-96fd-full-narrative/2026-11-25T23-53-15-866Z-2c54d219/report.md)
and [evidence manifest](../../Zet_Tester/runs/ui-review-96fd-full-narrative/2026-11-25T23-53-15-866Z-2c54d219/evidence/manifest.json).

A fresh Reconstruction run verified the selected-candidate entry path, the
`image-analysis:latest` role, source analysis and prompt adoption, a no-input
text-to-image reconstruction, universe-style continuation, and Compare and
Correct. The comparison first surfaced a Permission denied message while the
page remained RUNNING; its report later reached COMPLETE on disk and the live
dashboard. Two major findings were returned. One selected correction rendered
successfully with its baseline as the ordered input. The tester's final
attempt to invoke a repeated Recent Renders `Review latest` action was a
full-screen preview action, not a Luna ranking step; it was outside the case's
Compare and Correct acceptance. Direct dashboard follow-up selected the
corrected draft in Slot 4 and confirmed it remained selected after reload; no
lock or Inventory publication was made. Desktop and landscape-tablet captures
are retained in the [initial run report](../../Zet_Tester/runs/ui-review-96fd-reconstruction/2026-11-26T00-41-37-454Z-09b3dc96/report.md)
and [resume report](../../Zet_Tester/runs/ui-review-96fd-reconstruction/2026-11-26T00-41-37-454Z-09b3dc96/resume-2026-11-26T01-21-49-509Z-a7a55f53/report.md). The latest runner status remains partial because it treated that unrelated preview action as required.

A fresh Costume Wizard and Costume Dressing workflow reached an accepted
template, a private FRONT test render, initial Draft 4, Luna review, and accepted
Template Improvement edits. The saved Dressing prompt still contained older
embroidery-near-hem wording and a separate blouse-embroidery instruction, so no
corrected render was submitted. The existing baseline stayed intact and
unlocked. The wizard exposed one configured model and no section-level
suggestion checkboxes; direct keyboard/touch targeting of its section actions
remains unverified. See the [Costume workflow report](../../Zet_Tester/runs/ui-review-96fd-costume/2026-11-26T01-51-36-444Z-38d8ec08/report.md).

## Historical pre-merge UI consolidation Test evidence (f9fc, 2026-11-25)

This section records the pre-merge baseline and is superseded by the successful
96fd deployment and focused verification above.

The active Test dashboard and release record both identify revision
`f9fc7b0e1c60c5e76800c4629fb55ed6b1137440`, boot
`bb4e7d0b15344574a598b70494ada5af`. The Test updater log records all 20 approved
E2E scenarios passed for this release. This evidence pass did not rerun the E2E
suite; Zet_Tester used fresh case runs because earlier captures used other
releases. Their manifests all match the verified revision and boot. No
Production action or permanent test change was made.

Fresh Zet_Tester evidence is retained under
`C:\Users\Joe\Projects\Zet_Tester\runs\ui-consolidation-f9fc-20261125\`:

- Character creation, Body Reference correction, Head Image Edit and Assembly
  FRONT/quarter views completed. Costume Wizard reached its first private FRONT
  render, but a correction action was not uniquely addressable by the helper;
  Costume acceptance and Dressing are incomplete.
- Minor Character completed Style plus Front, Front Left 3/4 and Front Right 3/4
  publication and verified those outputs after refresh. The landscape tablet
  emulation remained usable with vertical scrolling. A reversed first left-angle
  result was corrected and replaced.
- Image Generation completed txt2img, img2img and canonical/environmental style
  cases. Reconstruction and compare/correct were not run because the test case
  did not select a completed candidate before expecting the Reconstruction
  action. Source inspection confirms that selecting a completed candidate enables
  that action; correct the case prerequisite before retrying.
- Narrative verified fresh reference catalog entries and created a story and
  scene shell, but no AI work ran. Both model selectors remained at
  `general:latest`; six recovery waits, refreshes and a resumed field-scoped
  attempt did not permit choosing `codex:gpt-6-luna`.

The runs surfaced a full-size viewer close/zoom overlap, unnamed Inventory card
scopes that prevent per-card Details targeting, repeated Narrative model-button
names, and a Costume Wizard section-action locator ambiguity. Screenshots,
manifests and reports are linked from the [UI evidence review](../plans/completed/ui-consolidation/review.md).
These are newly observed UI/accessibility or automation findings, not E2E
failures. The test-created uniquely named workspaces and render outputs remain in
the Zet Test universe as retained evidence; no reset was performed.

The checkout now places the shared viewer Close control in a separate, safe-area-
aware corner from zoom tools and gives replacement AI model buttons a field-specific
accessible name. These changes are local and have not yet been deployed or
browser-verified on Test.

PR 84 containing those changes was merged as `7d78bc1c73f83fcbd0d9da8a54325c8c0559e3b7`.
The subsequent `Update_Test.ps1 -Action Deploy` attempt stopped while loading the
Test config because `ZET_WORKER_MODE=1` rejects non-development config loads. It
stopped before staging or stopping Test; `/api/health` and
`state/active-release.json` still match revision `f9fc7b0e1c60c5e76800c4629fb55ed6b1137440`
and boot `bb4e7d0b15344574a598b70494ada5af`. Retained log:
`C:\Users\Joe\Projects\Zet_Runtime_Test\state\test-update-8732278e12df4369a132d90986ef8153.log`.
Do not clear the worker guard to retry from this session.

## UI consolidation implementation checks (2026-11-25)

Follow-up deployment: Test revision `3254602ce7f2b9b02ee67875f7769099be3f05f3`
/ boot `3b880b6502b24ddfa6ac836c8ef11b3a` is health-verified against its active
release record. The deployment log records 20/20 approved E2E scenarios passed.
It includes WP02/WP03 focus and confirmation-message fixes. Production was later
updated to the same revision and is live at boot
`f965e194f87a47db9799f1cb3c90eecf`. Its active-release record identifies the
revision but does not include a boot ID.

A read-only 1133x610 browser check on Test activated Minor Characters, Recent
Renders, Universes and Universe Settings without page errors or horizontal
overflow. No settings or workflow records were changed.

A disposable Python service check for WP10 confirmed duplicate field proposals
and incomplete decision maps are rejected, while an explicit rejection is valid.
Another disposable check confirmed a stale accepted proposal is rejected without
writes, and rejecting it permits another proposal to apply without losing the
newer field edit. A disposable Narrative browser workflow also verified the
conflict message, preserved editor value, and successful application of the
remaining proposals after rejecting the stale one. No permanent test was added.

A disposable Node check rendered the shared WP06 unknown operation status with
visible recovery context and without styling it as a definitive failure. This
does not exercise adapter-specific unknown-outcome reconciliation.

A disposable WP04 service check repeated import for a candidate with an existing
scene association and confirmed it returned that scene without repository writes.
An isolated Markdown source integration check used a temporary library and the
real Narrative repository: first import created its scene and three targets;
repeat import returned the completed scene without changing its bytes. The
temporary fixture was removed; no Test or Production records were written.

Disposable Character and Narrative browser checks committed a candidate lock,
dropped the successful HTTP response, and verified the board refreshed to the
locked state with a visible “Status unknown” message. An Image Generation check
did the same for candidate selection. Temporary interception code was removed;
no permanent scenario was added. A disposable Minor Character browser check
saved aspect-ratio settings in a new isolated workspace, allowed the server
mutation to commit, dropped its response, and verified the board refreshed to
the saved setting with “Status unknown”. No AI_Proxy job was submitted and no
permanent scenario was added.

After the WP06 adapter changes, `npm.cmd run test:e2e` passed all 20 approved
scenarios in 2.2 minutes. The checkout changes have not been staged to Test;
`Update_Test.ps1` requires a clean checkout and stages merged `origin/main`.

The four approved fast E2E journeys passed (4/4) through
`npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render|character-to-costume workflow|unified AI queue"`.
Staged Test revision `1cec0a6e9261fe9e27420bd95403d1c9eec46a1d` / boot
`63142226cd5943658cbda8d077305b29` was health-verified. The final route sweep
captured 22 pages at desktop 1920x911 and landscape tablet 1133x610 (44 captures),
with zero activation errors and zero horizontal overflow. Fresh Zet_Tester runs
completed the Character/costume, Minor Character, Image Generation, and Narrative
workflows. Image Generation included txt2img, img2img, universe-style rendering,
and reconstruction comparison. The comparison report is COMPLETE and records
three major and one minor source-design drift findings. The comparison UI also
reported an initial `Permission denied` writing its report; the report later
appeared complete on disk, so this observed write failure still needs disposition.
Read-only ACL inspection found inherited Modify access on the report directories;
no ACL changes were made, and the tester process identity was not reproduced.

The fresh Minor Character run found a form-ownership bug when opening Style. The
workspace mount now remains inside `#mc-authoring`; its fresh rerun completed on
the staged release. Production remained on its prior revision. Tablet captures
use landscape viewport emulation, not a physical device. See the [completed UI
consolidation implementation](../plans/completed/ui-consolidation/implementation.md)
and retained evidence at E:/Zet/Zet_Tester/runs/ui-review-2026-11-24/.

WP02 and WP03 follow-up: a disposable isolated Playwright check exercised the real
scene-text save, preview and confirm endpoints against a file-backed fixture with
two completed candidates. Finishing the unselected candidate preserved the locked
selection and image bytes; explicit selection of that second candidate was rejected.
Failed confirmation left the saved draft available and allowed Escape to exit.
A successful draft save followed by preview failure reported both outcomes and
allowed Close. Focus returned to the invoking control. Earlier disposable checks
passed dirty Close/Escape discard/continue and rejected-save recovery. No live AI
was called. The focused check passed after the focus/error-message fix (1/1),
JavaScript syntax passed, and the temporary spec was removed. These follow-up
source changes were subsequently staged to Test revision `3254602ce7f2b9b02ee67875f7769099be3f05f3` and passed its 20-scenario approved suite.

## Update diagnostics and release validation cleanup (2026-11-24)

Read-only inspection of the two latest retained Test update failures identified
`EBUSY` while removing the Character recovery scenario's disposable fixture.
Its existing cleanup now retries transient Windows locks for a bounded period;
the scenario's workflow assertions and failure behavior are unchanged.

`npm.cmd run test:e2e -- --reporter=line`, invoked through the shared release
runner with the verified venv Python, passed all 20 scenarios in 2.1 minutes.
The recovery scenario also passed two repeated focused executions. The retained
diagnostic transcript is `test-results/update-diagnostics-validation.log`.
Node emitted its existing conflicting color-environment warning.

Disposable checks passed live Windows hidden-process stdout/stderr streaming,
query stdout preservation, nonzero error details, heartbeat, timeout and owned
descendant listener termination, Test/offline transcripts, incremental controller
log tailing, health/startup failure details, skip-test command isolation, prepared
success/rollback/recovery outcomes and actual copied standalone-controller
failure/status/traceback reporting. Python/JavaScript syntax and `git diff --check`
passed. No permanent scenario, live AI call or deployed-instance restart was
added or performed. These results validate local changes; staged release tests
still come from merged `origin/main`.

## Testing process review (2026-11-23)

Reviewed commit `b1f1166` and the completed coverage plan. Fixed a Windows
image-usage marker read/delete race, retained fixtures for browser-error assertion
failures, and selected the selector loop for the Windows fast fixture. Final
`npm.cmd run test:e2e` passed all 20 scenarios in 2.0 minutes without the prior
usage-maintenance warning or socket-reset traceback. Node still printed its
harmless conflicting color-environment warning. Discovery listed 20 tests in
17 files; Python/JavaScript syntax and `git diff --check` passed.

Disposable checks verified marker lock ordering and concurrent deletion, browser
failure fixture/trace retention, Character/phase rename controls through reload,
and release-output buffering/streaming/exit propagation. The browser-error probe
failed intentionally and retained evidence under ignored `test-results/e2e-review-probe`.
No maintained scenarios were added. Live AI/rendering and production deployment
were not invoked. See the [review plan](../plans/completed/e2e-process-review.md).

## Image previews and asset startup (issues 238 and 237)

The approved fast suite passed 20 scenarios. The Narrative Story card assertion
now checks the 960 px working preview and opens the original in fullscreen.
Disposable checks covered concurrent preview writes, transparency, source version
rejection, missing sources and conditional responses. An isolated browser check
held the asset list response, verified Add asset remained enabled, then verified
a 480 px preview and a 1344 px clipboard image. A saved completed job loaded
without reading image bytes and resolved its original for publication on demand.

A synthetic 150-asset fixture with 150 KB of input text per asset measured the
previous list scan at 1258 ms, the new cold scan at 65 ms and the warm scan at
9 ms on this machine. These timings describe the fixture and do not measure the
production library or live provider startup.

## Maintained E2E baseline (2026-11-23)

The approved suite now has twenty fast scenarios. The runner forwards Playwright
arguments, so `npm.cmd run test:e2e -- --grep "character-to-costume"` runs a
focused scenario. Fast discovery includes `fast.spec.mjs` and future
`workflow-*.spec.mjs` files while keeping the separately invoked live spec out of
the fast suite. Scenarios no longer navigate through Narrative in a shared
setup hook, and browser journeys with page-error guards fail on uncaught browser exceptions.
Those guards retain the fixture before failing their final assertion.
On Windows, the prepared-response fast fixture uses a selector event loop to
avoid Proactor socket-shutdown tracebacks during browser navigation. Live and
inspection servers retain their normal Uvicorn loop selection.

S1 verifies appearance notes after reload. S3 verifies a failed render retry
retains its prompt, seed and dimensions. S4 verifies completed jobs retain their
universe ownership. Additional journeys cover Minor Character lifecycle,
Image Generation setup and prepared Draft publication, universe and species
revision fencing, Character template save/conflict, and Inventory reference
editing with byte preservation. Image Generation verifies queued render
cancellation clears the slot and withdraws the ask. Reconstruction preserves
analysis-only evidence, applies an edited prompt, compares a prepared result and
retains correction ancestry after reload. Character Wizard resumes a
prepared section interview after reload, previews the resulting canonical
template, and publishes it only after explicit acceptance. Costume Wizard completes
a prepared interview, privately renders against a published Assembly FRONT, confirms
the ordinary Dressing board remains untouched, accepts the costume, and opens its
new Dressing board. Narrative finishing crops a pinned backdrop, renders a 16:9
Final assembly at its frozen dimensions, rejects stale lettering confirmation,
and verifies locked lettering survives reload without changing original artwork.
Published Body Reference locks feed an Identity Key and partial Turnaround; after
unlock the source leaves new choices while the saved Inventory key still resolves.
Narrative animation pins a locked lettered assembly, saves timed camera/text tracks,
rejects stale revisions, and verifies its HTML export embeds the pinned assets.
Narrative zines assign a finished locked source to pages, persist and regenerate the
print layout, and leave the source bytes unchanged. The shared Character board checks
multi-candidate review, queued upscale cancellation, and stale/incomplete/fresh protected
Draft cleanup confirmation. A separately owned server process recovers queued work from
the same fixture and fences a late response from a failed retry attempt. Upstream Body
and Head candidates retain published source identities, including a non-FRONT binding
and cross-phase Head source. The cross-phase source path had an undefined-variable
failure; a localized guard fix unblocks the workflow and is covered by that scenario.
Character and phase rename verifies the overview and Body container remain available, then restores the
fixture names. The same Character management scenario then blocks archive during
active work, requires explicit image confirmation versions, and verifies the
archived template. This destructive scenario runs last. `npm.cmd run test:e2e`
passed all 20 scenarios in 2.1 minutes. Windows logged two non-fatal image usage
maintenance file-sharing warnings. `npm.cmd run test:e2e -- --list` listed 20 tests;
`git diff --check` passed. The separately invoked live check was not run.

## Image Generation Candidate Board controls (2026-11-22)

The approved fast suite passed all four scenarios (42.4s). An isolated fast-mode
browser fixture inspected the Image Generation generation and reconstruction
views, including compact setup, prompt, aspect-ratio, slot, and disclosure layout.
JavaScript syntax and `git diff --check` passed. No live AI/render request or
normal-library change was made.

## Narrative Candidate Board initialization (2026-11-22)

The fast suite reproduced S3 timing out before the first interview job existed;
the board adapter called the controller-scoped `boardRatio()` and aborted target
initialization. The adapter now reads its supplied detail and draft values.
`npm.cmd run test:e2e` passed all four approved scenarios (40.5s).
Disposable adapter checks passed saved/edited subscene ratios and read-only scene
ratios for backdrops and assemblies. JavaScript syntax and `git diff --check`
passed. No permanent test, live AI/render call, or normal-library change was added.

## Minor Character management controls (2026-11-15)

Python compilation, Minor Character controller JavaScript syntax, and
`git diff --check` passed. `npm run test:e2e` passed all four approved scenarios
(48.8 seconds). The baseline does not cover Minor Character rename or deletion.
No live workspace was modified. Disposable API coverage of image preservation,
stale previews, and cleanup retry remains unverified.

## Head Image Edit line review and Construct retirement cleanup (2026-11-14)

The saved Luna proposal and Codex response were replayed read-only. Both old
excerpts still fail exact-text validation, while the new line map resolves all
12 editable bullets, including repeated description and preservation bullets, to
their exact frozen-source offsets. Current wizard authoring fields and Luna's
master contain only Head Image Edit sections. Python compilation, JavaScript
syntax checks, batch-status import, active pipeline registry checks, and
`git diff --check` passed. `npm run test:e2e` passed all four approved scenarios
(46.8 seconds). No live inference, render, or edit to Luna's saved proposal,
master, or candidate board was performed. Fresh model output, preview acceptance,
and an actual master-revision conflict remain unverified.

## Container template review diagnostics (2026-11-07)

A disposable read-only replay of the two saved Valindia Head Image Edit model
responses verified view-tag normalization and per-finding ownership checks. The
first response yields zero valid and two rejected findings; the second yields one
valid FRONT finding and four rejected findings. `character_assembly` is rejected
as a view label. Empty findings remain valid. The saved FAILED proposals were not
changed, and no live model or render was invoked. Browser and fast-suite results
are recorded in the completed plan. An isolated Chromium check rendered an
all-rejected failure and a mixed review: the failure stage and rejected reason
were visible, and the valid correction remained selectable. `npm run test:e2e`
passed all four approved scenarios (44.6s). Python compilation, JavaScript
syntax, and `git diff --check` passed.

## Character Asset Container current-source continuity (2026-11-06)

A disposable browser/API check verified that a published Draft lock appears in
current local source choices, disappears after unlock, and remains resolvable by
its saved Inventory key to the permanent image bytes. It used the isolated fast
fixture library; no live library or permanent scenario was changed.

A second isolated API check verified Phase Comparison and Turnarounds include
the Draft lock while it is current and stop listing it after unlock.

A third isolated API check created an Identity Key preview from the current
Draft source, then confirmed preview rejects that source category after unlock.

A temporary assertion in the isolated Assembly-to-Dressing browser journey
verified the Costume's `asset_count` changes from one published FRONT to zero
after unlock, while the Inventory record remains available. The assertion was
removed after the check; the four approved scenarios passed (35.3s).

A disposable browser check opened a finished Dressing candidate's
template-improvement control, answered the structured request with an unchanged
Character.md, displayed the proposal, and restored it after reload. The full
ordered suite initially exposed that the earlier onboarding upload produced
CRCRLF when writing an already-CRLF template on Windows. Template uploads now
normalize CRCRLF/CRLF/CR before writing. The temporary proposal interaction then
passed with the full four-scenario suite (36.3s); the assertion was removed.

## Source-changed badge path correction (2026-11-03)

The approved fast suite passed 4/4. A disposable read-only check classified
Tsaeytte RockStar FRONT F-031 as changed and F-032/F-038 as current after
resolving library-relative template paths from the owning universe. Saved Head
Image Edit, Assembly, and Dressing records contained relative template paths.
Python compilation and `git diff --check` passed. No live render ran.
Before the approved cleanup of saved flags, the RockStar costume master changed
again; all F-032 through F-039 captured hashes then differed from the current
master, so no flags were cleared.

## Aspect ratio sizing (2026-11-03)

The approved fast suite passed 4/4 (43.1s) after the Narrative prepared image
fixture was updated to its Draft scene ratio. Isolated API checks changed a
scene to 16:9 and verified a new Final backdrop request and assembly composite,
snapshot, and job detail used 2720 × 1536 while an older selected backdrop
remained selected. Python compilation, JavaScript syntax, and diff checks passed.
No live AI render or permanent scenario was added.

## Captured-input regeneration correction (2026-11-03)

A disposable real Dressing journey changed the costume master, submitted durable
FRONT regen, verified the new text in its captured prompt and absolute decoded
source provenance, and queued successfully. The same fixture exercised real FRONT
preparation for Body, Head and Head Edit, plus Assembly generation (17.9s). Head
Edit required authoring sections added only to the disposable character fixture;
the initial attempt failed on their absence. A real reservation check accepted
commit after deleting the original source and refused damaged captured bytes;
selected/locked target protection was checked. Frozen Retry reused saved inputs
with its original source missing. No live renders or maintained tests were added.
The approved fast suite passed 4/4 (43.2s), with a nonfatal usage-maintenance
file-lock message. Python AST and diff checks passed. The source-stability checks
described below were removed by this correction.

## Character regen input checks (2026-11-03)

The approved four-scenario fast suite passed. A disposable isolated Assembly
journey submitted a durable view regen through the operation API, waited for
successful preparation, and verified ordered Body and Head bindings. Separate
stubbed checks covered target contexts, changed and missing reference files,
pre-commit rechecking, and frozen Retry across five pipeline identities and
both modes. Those stubbed checks do not establish real compiler behavior for
every pipeline. No live render or maintained test was added.

## Simplified guards and polling (2026-11-02)

The approved `npm run test:e2e` suite passed 4/4 after the current-master,
finished-image, FYI, protected-effect and polling changes. Disposable isolated
checks passed source-hash/reference-identity comparisons and state-bound
protected-effect refusal, changed-state preview and approved character deletion.
An isolated Chromium check exercised the shared two-effect dialog, including
disabled confirmation and Approve all, and observed zero Narrative detail reads
over 4.5 idle seconds. A completed isolated Assembly batch and view made zero
scoped reads over 4.8 idle seconds each. During simulated active work its view
made three summary and one initial detail request; after settlement it made one
additional detail request. Six summary responses took 22–26 ms in that fixture.
An isolated Body review accepted a changed master, then refused a concurrent
master edit with a diff and incomplete acceptance. Prepared Draft FRONT prompts
were ready for Body, Head, Head Edit, and Assembly; Final FRONT prompts were
ready for Body, Head, and Head Edit, while Assembly Final named its missing
locked Final Body source. The approved S2 scenario exercises Assembly and
Dressing publication. Python compilation, changed JavaScript syntax checks and
`git diff --check` passed. No live Narrative/model/renderer check ran. The fast
suite does not prove populated render inputs for every pipeline. A disposable
asset-store fixture confirmed that Draft and Final locks retain the exact prompt
and currently selected bytes after a manual image edit. A separate journal
fixture confirmed committed publication recovery restores the lock and prompt,
while uncommitted recovery restores the prior state. Older guard
results below describe the behavior at their recorded revision, including checks
that intentionally refused historical source differences.

Follow-up isolated checks on 2026-11-03 verified that an explicitly selected
source batch reads the selected image's current bytes after a manual edit, and
that changing an upstream selection leaves a finished downstream image lockable.
The approved fast suite passed 4/4 again after removing the remaining downstream
staleness propagation and FRONT selection evaluation invalidation (42.6s). A final rerun after lock-protection fences passed 4/4 (43.7s), with a nonfatal usage-maintenance file-lock message.
The approved fast suite passed 4/4 after the final deletion change (43.6s). An isolated asset-store fixture refused incidental reselection and clearing of a
locked legacy image. An isolated Character-Assembly deletion fixture, using an
external runtime lock path, confirmed that deleting its batch retains the locked
copy and prompt. The fixture did not exercise an active queue or the browser dialog.

## Character batch/view pages (2026-11-02)

The approved fast E2E suite passed 4/4 after scoped page integration and again
after current-master and Final snapshot checks. Disposable fixture checks covered
ten summary/view projections (five pipelines in Draft and Final), bounded
thumbnail output and changed/missing-source refusal, and explicit prompt/reference
comparison. A prepared Assembly browser check observed summary-only batch traffic,
summary plus FRONT-detail traffic on a view page, one rendered gallery, and
current-view thumbnails. Re-evaluate remained clickable in an empty Final view;
its submitted operation returned the current refusal. An isolated Assembly
`use-current-masters` HTTP call returned a ready FRONT prompt and two frozen
reference identities. No live renderer, model, normal library, or production
volume was used. The prepared browser checks do not establish all five populated
view layouts or live-scale responsiveness.

Further isolated browser checks opened Body-Reference, Head-Image Construct and
Assembly in both modes. Each batch loaded summary only (plus an explicitly open
prompt-review panel for Body/Head), and each view loaded summary plus FRONT detail,
with one gallery and an enabled Re-evaluate action. There were no page errors.
Current-master HTTP checks passed Draft and Final FRONT for Body/Head and Draft
FRONT for Assembly; Assembly Final correctly named its missing locked Final Body
reference. These checks used prepared empty runs, not rendered Final candidates.
Additional isolated fixture work supplied Head-Edit authoring text and a
published Assembly FRONT for Dressing. Head-Edit and Dressing each opened batch
and FRONT pages in both modes with only summary/current-view requests, one gallery,
enabled Re-evaluate, and no page errors. Draft master preparation reported ready;
Dressing Final named the missing locked Final Assembly input. The isolated
Assembly publication used a copied fixture image, not a renderer.
Its populated Draft FRONT batch card and view card requested `/thumbnails/F-001`
successfully; opening review requested `/images/F-001` (the original). The batch
made no view-detail request, and the view made no other-view request.
An isolated fabricated Assembly Final FRONT candidate exercised the actual
selection and publication routes. Locking refused a removed frozen reference,
then refused changed selected output bytes; after restoring both, Final lock
succeeded. This checks action-time byte guards, not a real Final render.
Isolated legacy Assembly and Dressing lock previews accepted a saved run-owned
source snapshot after the upstream current selection and lock moved to different
image bytes. Corrupting the frozen Body or Assembly snapshot produced a specific
400 refusal; restoring it allowed the preview. An isolated Head-Edit Final
nonfront candidate captured an earlier FRONT guide. Locking refused a missing
guide, then succeeded with the guide restored even though a different Final
FRONT was current. These records and image files were created only in the test
library; catalog behavior under a live render was not exercised.
Disposable service checks also refused a saved reference outside its batch root
and a self-referential Costume source cycle before attempting publication.
Final integration rerun after the active-poll cadence and view-response isolation
adjustments passed all four approved fast scenarios (42.2s). Python compilation,
changed JavaScript syntax, and `git diff --check` passed. The view endpoint now
returns selection IDs for its own view only; the batch summary carries the
page-wide selection map. Active image work is polled every 3 seconds only while
the character page is visible; open prompt review refreshes about every 30
seconds. Populated non-FRONT navigation, live render completion, and production
volume remain unverified.

## Character pipeline operations (2026-11-01)

Disposable isolated checks exercised real Draft and Final FRONT compilers for all
five pipelines, Body and Head-Image Edit multi-view preparation, handoff replay,
Stop during held preparation, and a worker-process interruption after one commit.
Collectors were mocked; no live model or renderer was called. Held-preparation
in-process HTTP checks measured duplicate admission p95 4.6 ms and status p95
2.2 ms over 30 requests. Chromium checks covered immediate submission feedback,
page deactivation, Activity and lost-response reconciliation. These are not new
maintained scenarios and do not establish production deployment or live rendering.
The approved E2E baseline and remaining gaps are recorded in the
[completed plan](../plans/completed/character-pipeline-operations.md).

Additional disposable checks exercised slot generation, replacement and frozen-input
retry with all five real compilers, plus protected-slot partial view regeneration
and failed-only retry for Assembly. Browser checks covered queued slot and view
actions; a subprocess interruption during multi-slot preparation resumed saved IDs
and seeds. The collector was mocked in these checks.

Start/Resume disposable checks covered paused Resume and replay in real fixtures
for all five pipelines, Body-Reference cancellation-marker consumption and later
Stop, cross-process interruption before mocked wakeup, and Stop during held
Assembly detail loading. An isolated HTTP Resume and Chromium submitting-state
check passed. These do not establish live rendering or production restart.

Candidate-review retry disposable checks covered all five pipeline identities with
fake workflows, artifact detach and commit, cancellation and failed-validation
restoration, and cross-process replay after interruption. A prepared Chromium
check covered submission fields and immediate feedback on all five pages. The
All five pipeline real fixture checks passed candidate reset and scoped handoff
after staging an isolated failed candidate. Head-Image Edit used test-only
authoring sections; Costume-Dressing used test-only locked prerequisites.
The first Assembly fixture had an unopened FRONT stage; after opening the stage,
it exposed an operation-owned image projection change, which was masked only
after capturing the raw candidate and spec guards. The runner was mocked;
live rendering and deployment remain unverified.
Additional isolated checks passed a changed Body proxy outcome before reservation,
Stop restoration of a recovery-required uncommitted retry, and cross-process
replay with the raw-state guard after a detach interruption.

Costume-Dressing refresh/regeneration (2026-11-02): disposable checks passed
targeted ComfyUI cancellation against a fake HTTP server, verifying the exact
prompt ID is sent to `/interrupt` and replacement cannot proceed until history
settles. The existing S2 scenario and full S1–S4 baseline passed. This does not
exercise a live ComfyUI backend, cross-process shared-queue cancellation, or a
browser confirmation with master drift; those remain unverified.

## Command-line release update progress (2026-11-23)

The updater follows the per-operation controller log and prints Playwright scenario
start and result lines while the approved 20-scenario suite runs. The suite timeout
is 15 minutes; the outer updater waits up to 45 minutes for staging, promotion, or
rollback. `-SkipTests` bypasses the complete npm E2E invocation, including pretest
browser setup, while the other release validation remains active.

## Command-line release update (2026-11-01)

Disposable temporary-state checks passed terminal initiation, ready/boot/config/
revision mismatch rejection, managed-dashboard ownership, existing dashboard
self-PID checks, concurrent-operation fencing, local controller copying and
active-release containment. Prepared controller states passed stage-only/success,
failure/rollback/recovery-required exit codes, waiting through intermediate
failure until rollback completed, premature exit and timeout handling. CLI
argument forwarding, Python syntax, PowerShell parsing and help passed. A copied
wrapper in a temporary project passed both Windows PowerShell 5 and PowerShell 7
from another working directory, including paths with spaces and zero/nonzero
exit propagation. The focused checks passed again after status polling was ordered
to observe process exit before reading the final status.

`npm.cmd run test:e2e` passed all four approved fast scenarios (48.5s).
`git diff --check` passed. No permanent scenarios, production update/restart or
live AI calls were added or performed; production deployment remains unverified.

## Deployment Node discovery on Windows (2026-11-01)

Disposable subprocess checks reproduced the updater's exact missing-Node error
with an npm shim on PATH and Node omitted. The repaired controller passed npm
pretest/test lifecycle scripts and nested Node execution, retained the selected
npm, recovered both tools from the standard installation when absent from PATH,
and reported explicit missing-Node/npm failures. Python syntax and
`git diff --check` passed. `npm.cmd run test:e2e` passed all four approved fast
scenarios (49.1s). The suite logged a storage-maintenance lock timeout and a
Windows connection-reset callback without failing any scenario. These checks
do not establish production recovery; no production restart or deployment was
performed. No maintained scenarios were added.

## Completed-view re-evaluation (2026-10-31)

Post-deployment follow-up exposed a second batch-wide guard in the outer action
dispatcher. The initial disposable service check called `reevaluate` directly and
missed that wrapper. The corrected disposable check passes through `action` and
the FastAPI route: completed Final LEFT_PROFILE succeeds with unrelated slot work
pending, while active RIGHT_PROFILE remains blocked. The live request was rejected
before creating an evaluation; the running release needs the dispatcher correction.
ConfigService also blocked a direct production recovery command in worker mode;
that safeguard was preserved.
The follow-up `npm.cmd run test:e2e` passed all four scenarios (45.5s); the
disposable full-route check, Python syntax and `git diff --check` also passed.

All four approved fast E2E scenarios passed (`npm.cmd run test:e2e`, 45.6s).
Disposable service checks covered scoped eligibility, mode isolation, detail
projection, action dispatch, existing protection calls and retained human review.
Prepared Chromium checks covered all five pipeline pages: completed-view enablement
while another view renders, disabled batch/active-view actions, Final request scope,
missing/queued/completed ranking messages, Draft/Final advice isolation and
eligibility updates through polling. No page errors occurred. Python/JavaScript
syntax and `git diff --check` passed. No permanent scenarios were added.

Read-only inspection of the reported Head-Image Edit batch found eight available
Final LEFT_PROFILE images and no Final evaluation/ranking, with other views still
rendering. The original missing handoff remains unproven. These checks do not
establish hosted deployment or live Luna execution; both require separate approval.

## Long-running render queues (2026-10-31)

The approved fast Zet scenarios passed (four scenarios, 42.3 seconds) and the existing AI_Proxy file-job, dashboard and ComfyUI settlement scenarios passed (three scenarios). Disposable checks exercised queued and retained-answer reattachment, successful-image recovery, missing evidence, repeated recovery, stopped and detached candidates, deletion and replaced attempts. Isolated checks exercised ready, busy, unresolved, recovered and stale heartbeat status. Disposable Chromium checks exercised candidate status labels, unavailable proxy, 30-second polling, hidden-page suspension and refresh on return. These checks used prepared local fixtures; they did not deploy or run live models. The affected production batch requires reconciliation after a separately authorized update.

## Bulk render lock contention (2026-10-31)

All four approved fast E2E scenarios passed (`npm.cmd run test:e2e`, 42.2s).
The disposable `test-results/check_bulk_lock.py` reproduced a concurrent read
timeout with the previous collector and passed with the fix: concurrent reads,
pause between candidates, detached-candidate skipping, retained new pending work,
completion bookkeeping, and deferred ranking. Isolated router checks passed busy
409 responses for all five pipelines and retained missing-run 404 behavior.
Python syntax and `git diff --check` passed. No maintained scenarios were added.

Read-only production inspection confirmed both reported Final actions saved
pending work, and one subsequent Body image completed. The Body detail 404 carried
a workflow lock timeout. These observations do not establish completion of every
render or deployment of the local fix; no render submissions or queue edits were made.

## Mode-aware local batches (2026-10-31)

Disposable isolated checks exercised FRONT bulk submission in all five local
character pipelines, Body Final predecessor gates, Head-Image Edit's seven
remaining Final views, configured counts and duplicate submission, strict Final
source gates, and a restarted server reattaching its existing ask when the shared
Draft status was Complete. A Chromium journey exercised Run front, pause/resume,
Final status, and both mode badges and the Final deep link on Batches. These checks use prepared fixtures;
they do not establish live model execution or image quality. No maintained
scenario was added.

## Locked draft review comparisons (2026-10-31)

The four approved fast E2E scenarios passed (45.7s). A disposable scoped projection check and syntax checks passed. Disposable Chromium checks exercised the chooser across all five pipelines, view changes, unsaved decision retention, failed-image fallback, and the Minor Character review and STYLE comparison. A temporary-store check covered costume isolation, other-batch locks, unlocked records, and missing snapshots. Browser checks used prepared responses and instrumented controller access.

## Locked Draft comparison and mode-scoped rankings (2026-10-31)

All four approved fast scenarios passed (`npm.cmd run test:e2e`, 43.8s).
Disposable prepared checks exercised Draft/Final candidate isolation, Body
rejection, Head and Assembly comparison attachments, qualifier matching, image
deduplication, Final recovery dispatch, and stale-result fencing. An isolated
Chromium check displayed a Final rank, sent Re-evaluate with Final mode and hid
that ranking after switching to Draft. These checks use prepared images and do not
establish live model quality or full restart recovery.

## Animation transitions and refresh (2026-10-31)

The four approved fast E2E scenarios passed (`npm.cmd run test:e2e`, 44.3s). Disposable Chromium checks exercised text endpoint visibility, transition controls and a white-fade midpoint, ordering, refresh, preview and download. A resolver probe checked overlapping and boundary timing. The converted Celestial Sphere document was read and compiled to standalone HTML. Physical-device behavior and live image quality were not checked. No permanent scenario or live model call was added.

## Animation preview and timing (2026-10-30)

The four approved fast scenarios passed (`npm.cmd run test:e2e`, 41.1s).
A disposable Chromium check exercised percentage timing, short duration clamping,
responsive preview sizing, camera transforms, export and revision conflicts.
These checks do not establish physical-device behavior or live image quality.

## Animation editor enhancements (2026-10-30)

The four approved fast scenarios passed (`npm.cmd run test:e2e`, 40.5s).
An isolated disposable Chromium check under `test-results/animation-editor/`
exercised lettered source binding, target selection and cancellation, keyboard
movement, revision conflict, timed text keyframes and interpolation, zoom
keyframes, preview, offline export, reload, custom-track preservation and narrow
card containment. It does not establish
physical-device behavior or live image quality. No permanent scenarios were added.

## Story animation playback (2026-10-30)

All four approved fast scenarios passed (`npm.cmd run test:e2e`, final 40.1s).
Disposable Chromium checks under ignored `test-results/celestial-animation/`
exercise three actual scene images in a private Narrative library: add/re-add by
source identity, retained unsaved duration across addition/removal, save-before-
preview/download, inline preview versus attachment responses, invalid-save status,
and offline playback. The standalone Celestial Sphere artifact embeds its three
frozen artwork images and four separable lettering layers; all seven images decoded
offline. Play, restart, previous/next and exact shot-boundary pixels passed without
page errors; screenshots of all three scenes were inspected. The boundary check
exposed and verified the compiler's exclusive shot-end correction.

Python AST, JavaScript syntax and `git diff --check` passed. No maintained tests,
dependencies, live AI calls, production story writes or deployment were added.
The production API was read only to obtain the already-pinned source snapshots;
local verification does not establish hosted deployment.

## Story animation lettered source binding (2026-10-30)

A disposable temporary-library check reproduced the reported UTF-8 error when
PNG bytes were passed to Pillow as a filename. After switching to the resolved
finished-image path, plain and lettered bindings, persisted text layers, revision
updates and original-byte preservation passed. The disposable Chromium journey
under `test-results/animation-open/` passed real lettered-source addition,
save/reopen and prepared bind-error display/retry without uncaught page errors
(7.5s including startup). All four approved fast scenarios passed (`npm.cmd run
test:e2e`, 38.4s). JavaScript syntax and diff checks passed. No permanent tests,
dependencies, live AI calls, production-library writes or deployment were added.

## Story animation opening (2026-10-30)

All four approved fast scenarios passed (`npm.cmd run test:e2e`, 38.4s).
A disposable Chromium check under ignored `test-results/animation-open/` passed
animation creation, ID-bearing list/read/save responses, reopening without a
duplicate, export-link identity, and opening-error display/retry (6.7s including
startup). No undefined-ID requests or uncaught page errors occurred. JavaScript
syntax and `git diff --check` passed. No permanent tests, live AI calls or normal
library writes were added; the hosted site was not deployed or exercised.

## Character pipeline bulk locks (2026-10-27)

`npm.cmd run test:e2e` passed all four approved scenarios (40.1s). Disposable
checks under ignored `test-results/bulk-locks/` exercised all five real adapters
against temporary catalogs: selected-only publication, already-locked no-op,
other-batch/out-of-view unlock, phase/pipeline/costume isolation, retained
Inventory files, changed-selection rejection and partial-failure reporting.

Two disposable Chromium journeys passed (23.7s), using prepared Assembly/Dressing
responses and imported Body/Head/Head-Image Edit overrides. All five pages passed
single-dialog lock/unlock/relock, cancellation without writes, disabled completed
actions and retained publication checks; the three reference pipelines exercised
two selected views per action. No page errors occurred. Initial disposable runs
needed fixture/import/assertion corrections; the final focused run passed.
Python/JavaScript syntax and `git diff --check` passed. No maintained tests,
dependencies, live AI calls or production-library writes were added.

## UI compliance pass (2026-10-27)

`npm.cmd run test:e2e` passed four approved scenarios (43.2s). Disposable
Overview checks passed local pending/error retention, duplicate submission fencing,
unchanged-poll focus and four viewport bounds; prepared Refinement checks passed
analysis pending/error retention through polling. Syntax and final diff checks
passed. No permanent tests or dependencies were added. The 26-destination capture
reported no overflow at five sizes, but Pipeline Controls failed activation because
the isolated fixture lacks Pipelines.json. See [review register](UI_COMPLIANCE_REVIEW.md)
for page-specific evidence, legacy references and remaining acceptance gaps.

## Minor Character view true-ups (2026-10-27)

`npm.cmd run test:e2e` passed all four approved scenarios (44.1s). Disposable
checks under ignored `test-results/minor-true-ups/` used a private fixture with
prepared render completion. Service checks passed all five view transitions,
explicit preview versus existing selection, revision/current-slot/view/rendered
eligibility, preserved feedback and suggestions, custom-only failed-review
refinement, selected fallback, immutable input bytes and retained Inventory locks.

Chromium reproduced the former disabled controls on an unselected Front image,
then exercised the real service/router with the updated controller for all five
views: Continue enabled from the preview, retained edits, Try these changes,
single-canvas render payloads, carried selection, reload and unchanged direct
Style refinement. No page errors occurred. The 390px guidance screenshot was
inspected; this focused fixture does not establish full shell/device acceptance.
Python AST, JavaScript syntax and `git diff --check` passed. No maintained tests,
dependencies, live AI calls, production-library writes or deployment were added.

## Character pipeline template edit routing (2026-10-27)

`npm.cmd run test:e2e` passed all four approved scenarios (44.5s). A disposable
Chromium check with prepared responses passed five master-edit actions across
Body Reference, Head Image, Head Image Edit and Costume Dressing: each called the
shared Template Editor entry with the current canonical source path rather than
the saved proposal path, without popups or page errors. JavaScript syntax checks
for both changed controllers and `git diff --check` passed. No permanent tests,
dependencies, live AI calls or production-library writes were added.

## Minor Characters status recovery (2026-10-27)

`npm.cmd run test:e2e` passed all four approved scenarios after the final controller
changes (43.0s). A disposable Chromium check under ignored `test-results/` passed
failed-poll retry/error clearing, rejected-mutation refresh without repeating the
write, and delayed-poll fencing against newer mutations. The controller also
passed these checks with local/session storage and IndexedDB access denied; no
uncaught page errors occurred. JavaScript syntax and `git diff --check` passed.

Production inspection found a workspace-lock timeout during autosave and an
interrupted submission. The reported browser storage error was not reproduced
or attributed. Prepared-response checks establish browser recovery behavior,
not resolution of the underlying lock contention or live rendering. No permanent
tests, dependencies, live AI requests or deployment were added.

## Minor Characters console errors (2026-10-27)

`npm.cmd run test:e2e` passed all four approved scenarios (37.4s). A disposable
Chromium check under ignored `test-results/minor-character-console/` reproduced
the reported line-428 null listener with the previous controller's removed
`mc-side` binding. The current controller passed list/create/rename/reload and
six-tab checks against the private fixture without `Assets.json`, legacy asset
requests or page errors. Both controller syntax checks and `git diff --check`
passed. No maintained tests, live AI calls, production-library writes or deployment
were added.

## Character and costume template editor (2026-10-26)

`npm.cmd run test:e2e` passed all four approved scenarios (38.6s). Python AST checks for the changed compiler/service/routes and `node --check` for `zet.js` and `template_editor.js` passed. Disposable checks under ignored `test-results/template-editor/` used private copies of the approved fixture and no live AI calls.

Service checks passed canonical full-file loading, repeated-line view addressing, inherited defaults, canonical-only/exclusion/head-domain/spatial rules, rendering-mode union and validation, valid/malformed image-reference syntax, located diagnostics, invalid-save byte preservation, stale-master rejection, current-disk/final-newline diff, CRLF preservation, foreign-template rejection and plain-source compatibility. Chromium checks passed the actual character/costume entry points, dimmed-line edits, case-insensitive search, literal HTML-like content, native caret/undo across controls, read-only diff/full-file switching, invalid/conflicting saves, reload protection, edits made while Save is pending, stale analysis response fencing, and desktop/narrow textarea/decoration width/height/wrapping/scroll alignment without page errors. Screenshots were inspected; an inherited global `pre` height cap was found and corrected before the final browser pass.

These checks establish editor/software behavior. They do not validate live render quality, referenced-image availability, every pipeline-specific input or production deployment. No maintained tests/scenarios, dependencies, seed files or production-library data were changed.

## Costume suggestion source binding (2026-10-26)

`npm.cmd run test:e2e` passed all four approved scenarios (41.9s). Disposable
prepared-response checks under ignored `test-results/suggestion-binding/` passed
section/line/digest addressing, repeated lines within/across sections, protected
head/resource/scene content, stale IDs, prose-only and spatial validation,
24 view/mode scope cells, asymmetric mirror defaults, one repair attempt,
partial success/provider failure, empty findings, cancellation/supersession before
repair, legacy findings and shared Character.md validation.

The existing disposable costume lifecycle check was adapted to return catalog IDs
and passed all-view mode preparation, two four-seed private rounds, render and
assessment retry, diff/revision approval, costume-only save and replay. An isolated
Chromium check passed source section/line labels, scope controls, desktop/narrow
containment and existing trial/checklist/mode/staging controls without page errors.
Changed Python AST, JavaScript syntax and `git diff --check` passed. No permanent
tests, dependencies, live inference or production-library writes were added.
These checks establish software contracts, not live model/image quality or
production deployment. See [ADR 0035](DECISIONS/0035-costume-suggestion-source-binding.md).

## Character Asset Container render options (2026-11-07)

The approved `npm.cmd run test:e2e` suite passed all four scenarios (42.8s),
including the character-to-costume workflow. Python AST parsing, JavaScript
syntax validation, and `git diff --check` passed. The suite exercises default
container Dressing behavior. Alternate Dressing modes and Head phase-change
combinations were not exercised through a live renderer.

## Costume-Dressing modes and source adjustments (2026-10-26)

`npm.cmd run test:e2e` passed all four approved scenarios after integration (37.8s and 39.6s). A final focused invocation of the approved character-to-costume scenario passed (13.0s) after the staging provenance and pre-normalization mode-filter fixes. Changed Python AST checks, three JavaScript syntax checks and `git diff --check` passed. No permanent test, scenario or dependency was added.

## Post-render criteria and suggestion feedback (2026-10-26)

Trial-viewer follow-up: all four approved fast scenarios passed (41.1s). Disposable
prepared-response Chromium checks passed image expansion, button/keyboard navigation,
end boundaries, per-trial frozen prompt display, Escape/Close, thumbnail focus restoration,
and 390px layout containment. The narrow screenshot was inspected. Python AST,
JavaScript syntax and `git diff --check` passed; no permanent tests or live AI calls were added.

`npm.cmd run test:e2e` passed all four approved fast scenarios (38.2s). Disposable service checks verified two-item persistence/reload, row-specific validation and atomic rejection. A prepared-response Chromium check verified blank-new-row omission, retained input and invalid-row marking after a server error, unsaved-criteria guidance, suggestion progress/empty/error states, and a delayed poll not overwriting a newer criteria save. Changed JavaScript syntax and `git diff --check` passed. No permanent test or dependency was added. No live inference or production-library write occurred.

Ignored disposable checks under `test-results/costume-adjustments/` verified all supported view/mode compiles and ordered inputs; independent readiness; explicit-source blocking; view/mode line partitioning and production compiler annotation filtering/source maps; shared criteria/revisions; two four-seed rounds with stable seeds; render and assessment failure/selective retry; exact diff approval; costume-only master save/replay; retained earlier trial images; unchanged gallery counts; existing Assembly Character.md analysis; costume rename; staging alternatives and failed-stage workspace preservation; frozen slot/runner retries; circular lineage rejection; cancelled sessions; and retired continuation dispatch fencing.

Isolated Chromium exercised real mode saving/reload, the staging menu, criteria saving and the review/diff/four-image controls with prepared responses. Desktop and 390px screenshots were inspected; there were no uncaught page errors or page-width overflow. The fixture server used port 8767 and was stopped afterward. These checks establish software contracts, not live model quality, production deployment or physical-device acceptance. No live inference or normal-library writes occurred. See [the implementation plan](../plans/completed/costume-post-render-adjustments.md) and [ADR 0033](DECISIONS/0033-costume-post-render-adjustments.md).

## Prompt Generator rotation modes (2026-10-25)

`npm.cmd run test:e2e` passed all four approved scenarios twice (39.1s, final
39.6s). Changed Python AST checks, both changed JavaScript syntax checks and
`git diff --check` passed. Existing disposable guided-cycle checks also passed
five rounds for Doll-dressing and Head-Image Edit, including reassessment,
selective retries, stale revisions and late-result fencing.

Disposable isolated checks passed all eight existing Stage Rotation handoffs and
source/overlay guards, then compared a Rotate Pilot baseline with the staged prompt
and ordered image hashes. Pilot checks covered compiler facts, reference roles,
separate mode sessions, legacy file/hash preservation, invalid modes, frozen resume
after recipe changes, failed/successful restart, concurrent opens, prepared baseline
and trial cycles for both modes, replay, adoption provenance and corrupt-byte rejection.
An actual rotation template declaration survived source-map extraction and froze
analysis-only bytes without changing renderer bindings. Isolated catalog publication
retained Rotate mode, edit-base/orientation roles and source-view identity.
No live AI/render execution or normal-library writes were used.

Isolated Chromium exercised the actual batch mode dialog with an unrendered target,
Doll-dressing default, cancellation, source label, mode-specific resume, reload,
history and Rotate restart. Screenshots were inspected at desktop and narrow widths;
dialog containment passed and there were no uncaught page errors. Disposable evidence
is under ignored `test-results/pilot-rotation/`. No permanent scenario was added.

## Guided Prompt Generator Pilot (2026-10-24)

`npm.cmd run test:e2e` passed all four approved fast scenarios (39.6s) after the guided-cycle integration, using a verified Python 3 interpreter via `ZET_TEST_PYTHON`. The approved scenarios remain regression coverage rather than pilot-quality coverage. No permanent tests or scenarios were added. Changed Python compilation, both changed JavaScript syntax checks and `git diff --check` passed.

Disposable prepared-response checks exercised both pilot pipelines through five rounds, criteria reassessment without replacement rendering, separate saved human corrections, direction/draft/image/evaluation failures and selective retries, exact prompt history, stale revision rejection, archive/restart, adoption without selection/locking, and a deliberately blocked evaluator returning after archive. A read-only copy of the real Tsaeytte legacy session retained all four images/reviews/notes and its failed-draft diagnostic; the source file remained unchanged.

Isolated Chromium exercised setup through baseline/evaluation/review, autosave and reload, immediate busy feedback, read-only prompt popup, criteria reassessment/history, next-round direction approval, draft rejection/regeneration/approval, the next image round and archive/restart. Screenshots were inspected at 1440×900, 1920×1080 and 390×844; image-left/review-right proportions and page-width containment were asserted. The new browser page had no uncaught JavaScript errors. Evidence is disposable under ignored `test-results/guided-pilot/`.

These checks use temporary library records and prepared responses, not live AI/render execution. They do not establish artistic success or production deployment. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#prompt-generator-pilot-2026-10-24) and [ADR 0032](DECISIONS/0032-guided-prompt-generator.md).

## Tsaeytte costume rear-view improvement (2026-10-24)

`npm.cmd run test:e2e -- --grep character-to-costume` ran and passed all four
approved fast scenarios in 38.8 seconds. A private text-only compile passed for
all eight Tsaeytte Costume-Dressing views with the updated library source,
template, orientation text, and compiler guidance. Its audit found no conditional
visibility clauses in the emitted image prompts. Python syntax, JSON parsing,
and `git diff --check` passed. The private evidence packet verified 44 frozen
controls before source edits and all 41 unchanged controls afterward. Diagnostic
AI_Proxy renders and Joe's visual review are recorded in the
[active plan](../plans/active/tsaeytte-costume-fix.md); these checks do not
constitute a selected or locked production image.
The completed diagnostic screen used all 36 authorized renders (30 AI_Proxy,
six imagegen). Two direct BACK renders of the updated compiled prompt still
ended above the boot cuffs. The final BACK source clarification requiring full
cuff coverage passed text compilation but has no live render check under this cap.

## Independent Head-Image Edit (2026-10-22)

`npm.cmd run test:e2e` passed all four approved scenarios; the final run took
39.3s. S2 remains legacy Assembly/Dressing regression coverage. No maintained
scenario, dependency, live inference or deployment was added.

Disposable checks passed 16 new all-view generation/analysis compiles and eight
byte-identical legacy prompts before/after separate authoring. Isolated services
verified independent runs/locks, FRONT-based progression, accepted operation
source maps, slot/staging bindings, both locked and selected-batch Assembly source
choices and refresh, guided finishing/adoption/ancestry, text-only follow-up and
stale-guide refusal. Isolated AI_Proxy preparation covered text FRONT and two-image
BACK; no worker executed these requests. Actual Chromium checks verified both
pages, Assembly selectors, guided finishing click/reload, 1280px/390px containment
and no page errors. Screenshots were inspected. Changed Python/JSON/JavaScript
syntax and `git diff --check` passed.

Adult Tsaeytte's appended block preserves the original bytes and all 26 legacy
sections. These checks establish implementation contracts, not live image quality.
See [the completed plan](../plans/completed/head-image-edit.md) for observations,
resolved disposable-check issues and limits, and
[Local Characters](COMPONENTS/LOCAL_CHARACTERS.md#independent-head-image-edit-2026-10-22)
for operator behavior.

## Repo-managed Qwen guidance and LLM roles (2026-10-22)

`npm.cmd run test:e2e` passed all four approved scenarios initially (44.4s) and after final integration changes (40.8s). The final run emitted the existing nonfatal Windows usage-maintenance file-sharing warning. An intervening invocation correctly refused the disposable browser fixture's occupied port; the owned fixture was stopped before the successful final run. No maintained scenario was added; the queue fixture now supplies an explicit skill-free role.

Disposable checks passed 371 request cases across role/provider/operation/publication variants, imported-source hashes, original request/schema/options/image preservation, appropriate modules despite analysis-only attachments, missing-file/invalid-role/operation failures, updated versus frozen instructions, role-model inheritance, Config TOML save/clear, complete cards and AST caller inventory. Actual isolated Chromium controls verified all 25 cards, Qwen indicators, popup selection, override save/reload/clear, Template Editor loading, no browser errors and containment at 1280px and 390px. Screenshots were inspected under ignored `test-results/qwen-ui/`. Changed Python AST, JavaScript syntax and `git diff --check` passed.

These checks establish prepared-request integration and UI behavior, not live model adherence, image quality, production deployment or physical-device behavior. No live inference, normal-library writes, dependencies or permanent tests were added. See [LLM roles](COMPONENTS/LLM_ROLES.md) and the [completed plan](../plans/completed/qwen-llm-roles.md).

## Costume rotation staging (2026-10-21)

`npm.cmd run test:e2e` passed all four approved scenarios (41.5s). Disposable
isolated checks passed all eight Dressing rotation handoffs, ordered labels and
bytes, single edit-base contract, accepted template overlays, source-batch file
immutability, no inference, invalid/missing/rejected/foreign/self sources,
unsupported pipelines, universe isolation and unchanged generator board on failure.
Chromium clicked the actual BACK_LEFT Stage Rotation button and verified prompt,
45-degree source note, reference labels, img2img mode, 832x1216 dimensions, empty
board and persistence after reload. Python AST, both changed JavaScript syntax
checks and `git diff --check` passed. No maintained tests or dependencies changed.

Read-only preparation of Joe's Tsaeytte example resolved the selected LEFT_PROFILE,
matching BACK_LEFT Assembly, embroidery and rear jewelry in order. The source
image's shorter rear hem differs from the authored ankle-length specification;
the new prompt gives authored construction precedence. These checks establish
staging/compilation behavior, not live rendered fidelity. No production restart,
deployment, live inference or modification of the existing generator session was
performed. See the [completed plan](../plans/completed/costume-rotation-staging.md).

## Costume Dressing no-reference staging (2026-10-25)

`npm.cmd run test:e2e -- --grep "character-to-costume"` passed all four approved
fast scenarios (38.7s). Disposable compiler checks exercised all eight view prompts
with a prepared active template revision, confirming the matching Assembly image
was attached and no previous costume view was added. A disposable BACK staging
service check verified Image Generator reference packaging and rejection of
conflicting modes before workspace replacement. The new browser click path and
missing-snapshot failure path were not exercised in Chromium. Python AST, both
changed JavaScript syntax checks, and `git diff --check` passed. No permanent tests,
live AI calls, or normal-library writes were used. See [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md) and the
[completed plan](../plans/completed/stage-no-costume-ref.md).

## Character review latency checks (2026-10-20)

The approved four-scenario suite passed in 42.5s after the shared path-conversion
and character projection changes. Disposable checks verified complete before/after
response equality for the reported 64-candidate Assembly batch, review save/reload
in a temporary copy, portable-path guards and per-walk freshness, Body BACK recipe
defaults, and asset-filter behavior with denied browser storage. Python/JavaScript
syntax and diff checks passed. A symlink retargeting check was unavailable because
Windows denied symlink creation. No maintained scenarios were added. See the
[completed plan](../plans/completed/character-review-latency.md) for measured service
timings and limits; production browser click timing and the exact reported console
error remain unverified.

## Template-edit publication and deployment recovery (2026-10-20)

`npm.cmd run test:e2e` passed all four approved scenarios twice (51.2s and
47.9s). The final run emitted a nonfatal Windows fixture usage-maintenance
file-sharing warning. No maintained scenario or dependency changed.

Disposable repositories and mocked GitHub delivery verified snapshot/stale-preview
fences, staged/unstaged and unrelated blockers, CRLF handling, three-way upstream
preservation/conflicts, uncertain PR responses with one retained branch/PR,
validation checkpoint reuse, normal/squash merges, local/target changes, later
release receipts, final pre-stop rejection, and startup rollback preserving old
template bytes. Route-wiring checks verified request/error codes; a copied
controller loaded outside the repository and a second process could not acquire
the promotion fence. These checks do not publish to GitHub or stop real processes.

Prepared-response Chromium checks exercised diffs, selection, publication progress,
close/reopen, PR links, merge refresh, unrelated blockers and ready actions at
1280/800/390px. Mounted dashboard checks at 1280/390px used the actual controls and
prepared deployment responses; actual isolated development APIs rejected every
publication endpoint. Screenshots were inspected under ignored
`test-results/template-publication/`. A pre-checkout clone check, mobile dialog
overflow and CRLF diff-check handling were corrected during disposable validation.
Python/JavaScript syntax and `git diff --check` passed. Live host credentials,
actual GitHub delivery, physical iPad use and production promotion remain
unverified; the first-install handoff is documented, not performed. See
[the recovery workflow](GitHub_Task_Workflow.md#accepted-template-edits-and-update-recovery).

## Character Image Generator staging (2026-10-20)

`npm.cmd run test:e2e` passed all four approved scenarios (45.9 seconds).
Disposable isolated checks compared all 32 Body/Head/Assembly/Dressing view inputs
and eight FRONT/BACK matched-seed workflow graphs, including prompt text, ordered
reference bytes and render settings. They also checked uploaded Head FRONT,
unchanged run spec/state, selected/pending result detachment, reference-limit/missing
image failures, cross-universe rejection, no inference on staging and Retry retaining
the saved configuration/seed. Chromium checks passed on all four source pages for
both modes, replacement of old content, reload persistence, return-to-source button
availability, navigation cancellation and delayed-upload fencing. An initial browser
check exposed the return-to-source disabled button; it was fixed and the check
passed. Two JavaScript syntax checks, six Python AST checks and `git diff --check`
passed. No maintained tests, dependencies or live inference were added. These checks
establish prepared-job equivalence, not live rendered image quality.

## Compact image cards and review (2026-10-20)

`npm.cmd run test:e2e` passed all four approved scenarios in 42.6 seconds after the
presentation changes. Six changed JavaScript files passed `node --check`;
`git diff --check` passed. No maintained scenario, dependency or backend contract
was added. An initial passing run emitted a nonfatal Windows fixture
usage-maintenance sharing warning; the final run did not.

Disposable Chromium checks used isolated fixture storage/prepared responses and
browser projections: actual three-candidate Assembly review/polling and Narrative
render/select/reload; all four character pipeline card states, image-less details,
long/missing/stale/failed Luna advice, prompt defaults and focus; Inventory
copy/fullscreen, Generation controls, Minor Character comparison and standalone
refinement. Desktop, 1133x560 and 390x844 checks included coarse-pointer sizing,
control/overflow bounds and inspected screenshots. A representative desktop card
shrank from 583.7px to 491.9px against identical data. Physical iPad acceptance and
separate populated journeys through every shared fullscreen consumer remain
unverified. See the [completed plan](../plans/completed/site-wide-image-cards.md)
for actual checks, corrected disposable-check setup errors and scope limits.
No live inference, production data writes or deployment occurred.

## Governing-template review UI (2026-10-20)

`npm.cmd run test:e2e -- --grep character-to-costume` passed the approved S2
scenario (20.4 seconds including startup). Disposable service/API/Chromium checks
verified eight-view master skips for Body, Head and Assembly without model calls;
separate-window proposal saving and refreshed diffs; unchanged active inputs and
master bytes until explicit use/promotion; current-master restart without the old
overlay; checkbox-column layout, selected acceptance and bottom FRONT continuation.
Stale editor/version saves and stale active-version skip requests were rejected.
Polling preserved editor text; desktop, 800px and 390px bounds passed and screenshots
were inspected. A follow-up changed button rows to wrap at their natural widths.
Python AST, both changed JavaScript syntax checks and `git diff --check` passed.

These checks used the private fixture library/queue and prepared text responses.
Only the fixture character master was promoted; project templates and normal
library data were unchanged. No maintained scenarios, dependencies, live inference
or production deployment were added. Early disposable-check failures exposed
fixture limitations (FRONT-only prerequisite locks, newline normalization, retained
source/job state) and a transient-message assertion; the corrected check passed.
See the [completed plan](../plans/completed/governing-template-review-ui.md).

## Responsive dashboard and image input (2026-10-19)

The local implementation and acceptance limits are tracked in the
[active UI plan](../plans/completed/ipad-responsive-ui-and-style-consistency.md);
[Dashboard UI](COMPONENTS/DASHBOARD_UI.md) owns the conventions and capture command.
The existing four fast scenarios passed in 41.1 seconds after repairing S1's
navigation to use the visible compact selector or desktop tabs. Scenario count and
authoring purpose are unchanged. The initial S1 timeout on the now-hidden desktop
Overview button was retained in ignored `test-results/ui-responsive`; S2–S4 passed
in that initial run. A later passing run emitted a nonfatal Windows file-sharing
warning for fixture usage-maintenance state; no warning suppression or backend
change was made.

Disposable Chromium checks used only isolated fixtures and prepared responses:

- Twenty-five destinations at five viewport sizes had no horizontal overflow in
  the final capture reports. Pipeline Controls had an activation error because
  the fixture lacks legacy `Pipelines.json`; its captures establish only partial
  layout. Several other pages had empty/prerequisite data, not populated journeys.
- Three actual local candidates exercised review at 1133×610, 1133×560, 390×844,
  and 1440×900: viewport bounds, gallery return, candidate navigation, and polling
  with unsaved decisions and expanded details preserved.
- Prepared Narrative synthesis/render/selection, reloaded image-first viewing,
  direction disclosures, and review bounds passed. Image Generation viewer
  layout/protection messaging used browser-only prepared board responses at three
  sizes; standalone refinement checks inspected HTML/CSS, not adoption/model work.
- Mocked clipboard image/empty/denied reads passed through actual Head source and
  generation-reference handlers. Browser helper checks covered nested file inputs,
  disabled controls, and discarding reads after context changes. Shell/menu bounds
  passed at 1100/1101/1133/1360/1361/1440 pixels with long labels and visible utilities.

Native iPad clipboard permission/Photos behavior and physical-device viewport
acceptance remain unverified. A prepared Image Generation backend submission hit
an existing `AdHocImageGenerationService._preset` AttributeError (`self.app`);
that backend file is unchanged, and no render success is claimed for that check.
No new maintained scenarios, dependencies, live inference, production-library
writes, external submissions, or deployment were added.

## Character prompt review and image refinement (2026-10-18)

Ordering follow-up: disposable checks verified that all four character preview lists follow the actual progression stages and every declared same-batch reference precedes its target. Review guidance contains the authoritative stage schedule. All 33 preview/render comparisons and reference-validation checks still passed; the approved character-to-costume S2 scenario passed in 15.8 seconds including startup. Python AST and `git diff --check` passed. The runtime scheduler was already correct; no live AI execution or maintained test additions were needed.

Conditioning follow-up: disposable isolated checks passed exact preview/render prompt comparisons for all 32 Body/Head/Assembly/Dressing pipeline/view combinations, uploaded Head FRONT, alternative rear-right BACK inputs in all four pipelines, future inputs before batch images exist, and an accepted costume edit with a separate snapshot path. New body proposals upgraded an inherited obsolete input clause while preserving another edit and the original parent bytes. Production compilers rejected missing/declared references; traditional Body compilation rejected images; the frozen-input guard rejected preview references. `npm.cmd run test:e2e -- --grep "character-to-costume"` passed S2 (18.6 seconds). Python AST and `git diff --check` passed. No maintained tests, live inference or production data changed. See the [conditioning fix plan](../plans/completed/body-reference-preview-conditioning.md).

`npm.cmd run test:e2e` passed all four maintained scenarios in 48.9 seconds. S2 now supplies a prepared text-only prompt report, accepts the batch version and explicitly opens FRONT before its existing Assembly/Dressing render/select/lock task. Front-only runs use one seed per actual candidate. No maintained scenario or dependency was added.

Disposable isolated prepared-response checks passed all 32 pipeline/view text previews; five-stage generation and exact same-side references for all four pipelines; no-change/selective acceptance, rejected/overlapping corrections, stale master refusal and unchanged masters; image-only comparison choices, custom-only edits after failed advice, one-base correction payloads, frozen render replay/retry, occupied-slot adoption, unchanged published bytes, retained attempt history and warning-only downstream choices. AI Queue refinement navigation was checked separately. Desktop and 800px Chromium journeys passed prompt-checkbox persistence/reload, feedback preservation, acceptance/Continue readiness, and FRONT/front-left/front-right refinement, chosen comparisons, adoption and reload. Screenshots were inspected; narrow layout had no horizontal overflow. Python AST, changed JavaScript syntax and `git diff --check` passed.

These checks used disposable libraries, queues, indexes, prepared images and model answers. They did not run live inference, render real artwork, deploy production code or establish image quality. Broader real-model fidelity remains an operator trial.


AI job repair validation (2026-10-16): the four maintained fast scenarios passed
in 33.4 seconds. The shared prepared-envelope helper now uses protocol terminal
status `SUCCEEDED`; its scenario purpose is unchanged. Disposable isolated checks
passed for read-only inspection, disk discovery by an existing collector, two OS
processes collecting one answer, interrupted image/receipt commits, transport vs.
worker failure, image/cancellation admission, deterministic follow-up identity,
reconstruction replay, a render waiting beyond its caller deadline, and mixed
Image Generation/Assembly/Minor Character work. An intentionally failing legacy
collector did not block a registered handler. No live inference or production
deployment was performed, and no permanent scenario was added.

Zet maintains **twenty fast Playwright task scenarios** and **one separately invoked live Narrative check**. This is the validation owner for the agent knowledge base. The recovered commits `b3d695a`, `3f6acbe`, and `257fdeb` retired the former Python/browser suites and GitHub Actions gates in favor of representative local tasks. See [AGENTS.md](../AGENTS.md) and the [delivery workflow](../.github/CODEX_WORKFLOW.md). Old test paths in tickets refer agents to this baseline; they are not instructions to recreate deleted tests.

Fast fixtures keep operational storage in a process-unique temporary root outside
the Git checkout, as the production TaskWorkflow guard requires. The E2E server
removes only that exact temp directory at shutdown; it never uses normal Zet
AppData, queue or index roots.

Minor Characters (2026-10-15) were verified with disposable prepared-response service/browser journeys, including selected versus locked views, nonblocking advisory review, source/candidate comparison and Inventory handoffs. Those checks are not maintained scenarios. All three approved scenarios passed (26.7s); see the [completed plan](../plans/completed/minor-characters-workspace.md) for evidence and scope limits.

Scene and story coverage uses `/narrative`, `/api/narrative`, and `NarrativeStories`. Scene Builder and local scene-batch execution are retired; their offline archive has no maintained scenario. Passing the baseline is not evidence of every subsystem contract or live rendering quality.

## Minor Character alignment validation (2026-10-15)

Historical alignment-workflow evidence follows; current collection ownership is in [Local Characters](COMPONENTS/LOCAL_CHARACTERS.md).

The current style alignment -> selected style -> independent view alignment -> selected view -> true-up workflow passed disposable prepared-response service/API and Chromium journeys. Checks cover one-reference short prompts, selection/lock gates, same-slot repeated carry, recipe-only undo and alternate corrections, regeneration after undo, reload, review failure, immutable publication, stale revisions/late results, excluded retired records, comparison looping, main navigation and feedback edits during an in-flight autosave. Desktop and 800px screenshots were inspected. These scripts/artifacts remain ignored under `test-results`; no maintained scenarios were added.

`npm.cmd run test:e2e` passed all three existing scenarios in 27.7 seconds. Python AST checks, `node --check` for the changed dashboard scripts, and `git diff --check` passed. This establishes isolated software behavior, not live image quality; no live model/render calls or production deployment were performed. See [ADR 0015](DECISIONS/0015-minor-character-alignment.md) and the [completed plan](../plans/completed/minor-character-alignment.md).

## Approved fast scenarios

The twenty approved scenarios are implemented in [fast.spec.mjs](../tests/e2e/fast.spec.mjs) and `workflow-*.spec.mjs`. The S1-S4 names below describe the original four; the additional sixteen are described in the maintained-baseline section above. Some workflows exercise APIs and persistence directly rather than every dashboard control.

| Label / exact test title | User task and assertions | Scope limit |
| --- | --- | --- |
| S1 — `library and narrative authoring save and reload through the dashboard` | Upload/restore the Traveler character template; edit/restore costume name; save story title, scene setting, and element appearance; reload and display the reference image; inspect persisted source files | Uses seeded library images/records. Does not cover every catalog operation, merge, migration or universe lifecycle |
| S2 — `character-to-costume workflow uses manual container boards and publishes outputs` | Seed locked Body/Head outputs. Generate Draft and Final Assembly FRONT candidates in Chromium, inspect frozen inputs in Review, select and lock Final, and check its approved Inventory record. Choose a costume and generate and lock Dressing using the published Assembly input. Verify the Dressing deep link and retired endpoints. | Prepared image responses. Browser polling applies Character results. Recovery and representative upstream views have maintained workflow scenarios |
| S3 — `narrative interview, prompt, render, retry, and final assembly persist` | Dashboard interview proposals, review/Apply and synthesis; render backdrop/subscene; fail and retry a subscene render; select/lock sources; add assembly layers, synthesize/render/select/lock final assembly; reload and verify story summary/image availability | Prepared text/image answers exercise persisted job/application flow, not actual LLM synthesis, image quality, or every provenance/protection case |

S4 — `unified AI queue collects all universes in the background and shares model selection`
was explicitly approved on 2026-10-16. It submits prepared Codex/Ollama work across
Test/TestOther universes, verifies automatic queue loading and filtering, leaves
source pages while collection runs, checks durable history after reload, and verifies
popup mutual exclusion/vision filtering plus server-side capability rejection.
No real AI execution occurs. Fixture envelopes preserve original request bytes and
include terminal output inventories.

The suite mixes browser actions, API calls, and filesystem assertions. S2 uses browser actions for generation, review, selection, and locking. It uses the API to observe queued candidates and verify persisted state. [CODE_MAP.md](CODE_MAP.md) maps capabilities to these scenarios and their gaps.

## Commands and prerequisites

Run the default suite with:

```powershell
npm run test:e2e
```

On Windows, `npm.cmd run test:e2e` avoids PowerShell script-policy restrictions. Its pretest setup uses `npm ci` when the locked Playwright packages are missing and installs Chromium only when the matching browser executable is absent. Browser downloads use Playwright's shared user cache, while npm packages are installed into the current checkout or worktree. [package.json](../package.json) calls [run-e2e.mjs](../Scripts/run-e2e.mjs) and [playwright.config.mjs](../playwright.config.mjs), which discover `fast.spec.mjs` and `workflow-*.spec.mjs` on Chromium with one worker, a 90-second scenario timeout, 8-second default assertion timeout, and port **8765**. Each run writes to a unique folder under the system temp directory's `Zet-test-results/<checkout-name>/`; `ZET_TEST_RESULTS_ROOT` overrides that parent path. Successful runs delete their folder; failed runs retain it for diagnosis. The local-front helper has a bounded 70-second poll. Reuse of an existing server is disabled; keep suites serial across worktrees and resolve port conflicts before rerunning.

The bootstrap removes only the lifecycle-exported `npm_config_allow_scripts`
override (including case and hyphen variants) from its nested `npm ci`
environment, allowing npm to read script policy directly from `.npmrc` or
`package.json`. It preserves the remaining environment, including `userconfig`,
cache, registry, and other script controls. npm 11.16 rejects that environment
override for project installs even when the original setting came from `.npmrc`;
see [npm's lifecycle export bug](https://github.com/npm/cli/issues/9912).
Do not work around this failure by enabling all scripts, editing allowlists, or
changing locked dependencies.

On 2026-10-13, disposable clean projects running npm 11.16.0 reproduced the old
helper's `EALLOWSCRIPTS` failure. The repaired helper passed cold and warm lifecycle
bootstraps with user `.npmrc`, project `.npmrc`, and `package.json` policies, plus
an uppercase/hyphen environment override. Package manifests, lockfiles, and
configuration files stayed unchanged. The approved `npm.cmd run test:e2e`
baseline then passed all three scenarios in 28.2 seconds using verified Python
3.14.6 through `ZET_TEST_PYTHON`. These bootstrap checks are disposable, not new
maintained scenarios. Issue #46's worker validation receipt at `1c21be2` remains
failed until the repair is integrated into that worktree and its helper validation
is rerun; the passing checkout baseline does not replace that receipt.

On 2026-10-13, directly bootstrapping the failed staged release `8917920` also
passed; its approved `npm.cmd run test:e2e` baseline then passed all three scenarios
(26.3 seconds). This validated staging only; production promotion was not retried.

Use an existing verified Python 3.11+ runtime, project packages, Node, Playwright and Chromium. The configs call `python3 -B tests/e2e/server.py`; verify that interpreter before running. The pretest setup restores only dependencies pinned by `package-lock.json` and the required Chromium browser; it does not change dependency declarations. There is no routine pytest, coverage, lint/type-check, or GitHub Actions test command in the current baseline.

## Fixture and response boundaries

[server.py](../tests/e2e/server.py) copies [tests/library](../tests/library/README.md) into the selected results root's `narrative-e2e/<mode>/` at process startup. The seed owns `Test/universe.json`, `seed.json`, Traveler character/costume sources, reference images, and prepared response images. It is never written back from a run. App construction seeds Narrative records through real services; S2 seeds available Body/Head container candidates and locks them through the container board service. Fixture-only `/__test/*` routes are added by this server, not production routes.

Before each fast scenario, `/__test/reset` replaces the Narrative story and resets the Traveler container/legacy fixture state and File Proxy folders, then reseeds S2 prerequisites. The app, Test universe, and entity catalog persist within the run; this is **not a full database rebuild per scenario**. S1 restores the source template/costume edits it makes. Library/queue paths are disposable; the derived index uses a separate temporary directory outside Git with exit cleanup. Producer-local queue routes/receipts are keyed by the disposable queue path, distinct from the normal queue.

The server suppresses Ollama catalog refresh and supplies prepared local-prompt observations. Fast helper functions deliver prepared envelopes and images into the private File Proxy folders. Narrative envelopes include proxy-result inventory and an external-consumer harvest marker; local-pipeline answers use their own reconciliation path. This exercises packaging, persistence and supported result application without running the external dispatcher, Ollama, Codex, or ComfyUI. It does not independently prove all readiness, ownership or stale-result rejection branches.

Failure traces are retained under the failed run's `playwright` folder. `/__test/retain-failure` copies the Test library, queue, and fixture config to its `narrative-e2e/failures/scenario-<number>-<title>/`. Inspect these plus terminal output before rerunning; another run uses a separate folder.

To inspect the seed in a separate dashboard process and port, run:

```powershell
npm run test:library
```

This opens `http://127.0.0.1:8766/narrative` against an inspection copy. Stop the server with `Ctrl+C`.

Inspection uses the selected results root's `narrative-e2e/inspection`, not the normal library. It shares port 8766 with the live check; do not run both at once.

## Optional live Narrative check

The live check is separate and is never part of the fast suite:

```powershell
$env:ZET_LIVE_TEST_ENABLED = "1"
$env:ZET_LIVE_TEST_NARRATIVE_MODEL = "your-installed-ollama-model"
$env:ZET_LIVE_TEST_CHECKPOINT = "your-installed-comfyui-checkpoint"
# Optional when ComfyUI is not at its default address:
$env:ZET_LIVE_TEST_COMFYUI_URL = "http://127.0.0.1:8188"
npm run test:e2e:live
```

It preflights the Zet and AI Proxy Python runtimes, the configured Ollama model, and the ComfyUI service/checkpoint. It starts AI Proxy with a run-local registry, runtime configuration, and private queue; normal AI Proxy configuration and queues are not changed. Prepared backdrop and subscene inputs keep the live portion focused on real final-assembly prompt synthesis and rendering. Its overall timeout defaults to 20 minutes and can be changed with `ZET_LIVE_TEST_TIMEOUT_MS`. Missing prerequisites block the live check; Joe reviews artistic quality.

[playwright.live.config.mjs](../playwright.live.config.mjs) selects only [live.spec.mjs](../tests/e2e/live.spec.mjs), port **8766**, one worker, 30-second assertions, and the selected results root's `playwright-live`. The server expects sibling `AI_Proxy` with its existing `.venv` runtime; it starts a private File Proxy process with external ComfyUI and records `narrative-e2e/live/ai-proxy.log` under that root. The check verifies final synthesis/render completion, selection/lock, reload and displayed/published image. It skips when the explicit enable flag or preflight requirements are absent; **skipped means unverified, not passed**. Run only when Joe requests this live check, and follow the existing ComfyUI operating instructions.

## Coverage policy

Joe explicitly approves each new test, scenario, or material coverage expansion. The approval must identify the user task and why the existing scenarios are insufficient. Existing tests can be repaired to preserve their approved purpose. Do not add exhaustive cases, snapshots, coverage targets, test frameworks, or dependencies without that approval.

Shared reconstruction/true-up (2026-10-15) has no maintained scenario. Ignored disposable prepared-response checks exercise intent-aware reports, original-source render exclusion, corrections/retry, three-view wizard publication, front replacement, selected-result ancestry and stale selection. A disposable browser check exercises both new controls and resume/dirty-field behavior. These checks use isolated storage/prepared models and images; Freydis's actual identity/style quality requires separate visual acceptance. Maintained S1–S3 remain unchanged.

For a change, locate the relevant existing assertions in S1-S4 and the workflow scenarios, run the focused selection and required integration checks, and inspect uncovered contracts in authoritative code. Do not add tests for retiring Scene Builder/local scene-batch workflows. Plan/test references must distinguish scenario coverage from source-only verification. [DEVELOPMENT.md](DEVELOPMENT.md) records actual command outcomes; [ADR 0004](DECISIONS/0004-local-task-testing-baseline.md) records the policy change.

The existing `/narrative` test links redirect into the mounted dashboard editor. The approved S1–S3 scenarios retain their purpose. The 2026-10-12 retirement used separate disposable/manual migration and Candidates checks; these are not additional maintained tests. No live rendering was performed.

## Narrative interview review checks (2026-10-13)

S3 now verifies that a prepared interview leaves the narrative unchanged until Apply, then
continues its existing prompt/render/assembly journey. The maintained scenario count and
purpose are unchanged. Disposable backend checks used a copy of Group Photo JSON records,
checking review validation, old-reply normalization and exact replay schema, selected apply/
reject/override/Shared behavior, repeat application and first-mention reference bindings.
Original source record hashes remained unchanged. Prompt prose checks used prepared text;
they do not establish live LLM fidelity or rendered height/pose accuracy.

Disposable Chromium checks covered row defaults, explicit choices versus all three bulk actions,
pending-review reload/polling/close/reopen, Shared override clearing, override Save inputs and
collapsed indicators. Prompt comparison checks included unsaved edits, reversion, generated
replacement, reload, an open image review, missing prompts, local crop/reuse and line endings.
Desktop/narrow screenshots were inspected; comparison text contrast was checked after correcting
an inherited code-block color. These scripts/screenshots are ignored `test-results` artifacts,
not additional maintained scenarios. No live model or render services were used.

## Approved disposable slot-fix checks (2026-10-12)
Joe approved four one-time check groups for reported issues: costume batch-link restoration, card containment, current-prompt/Recompile behavior, and overlapping slot actions. The disposable fixture used a separate Test library/private queue, prepared images and rankings, and no live models. All groups passed, including Image Generation containment at 1365/850/640 pixels and preserving an unsaved review choice while images arrived. Scripts/results are ignored `test-results` artifacts, not new maintained scenarios. The approved S1–S3 suite remains unchanged and passed afterward (3 tests, 23.0 seconds). See the [completed plan](../plans/completed/standard-render-slots.md) for limits and exact observations.

## GitHub workflow validation (2026-10-13)

The maintained S1–S3 purpose and count are unchanged. Fixture configuration explicitly
uses Runtime.Role=development. ZET_TEST_PYTHON optionally selects a verified staged
release interpreter for the same baseline. Disposable checks cover capture/retries,
claims/trusted replies/quota, browser attention and two-instance deployment recovery;
these do not create a permanent suite. Worker validation and deployment staging share
a fixed-port check lock outside Git. No live check was run. See the active workflow
plan for exact observed results and remaining real pilot/promotion gates.

Worker validation streams directly to its ignored log. Its timeout stops only the
owned command process tree, avoiding a descendant-held output pipe blocking recovery.
A disposable parent/child timeout check verified retained output and a failed
revision checkpoint. Windows sandbox cleanup may require the saved automatic review
for this exact isolated check; three printed scenario successes without successful
runner completion are insufficient to mark a PR ready.

The real sandbox pilot exposed physical queue-state and compiler-config leaks in
the old fixture. build_app now sets the active fixture config and a fixture-only
queue-state root. Compiler script helpers honor that active config; normal queue
state paths remain unchanged without the test override. Worker validation keeps
locked npm/browser caches inside ignored test-results and selects its own verified
Python environment. These repair the approved scenarios without adding coverage.

## Recovery fixture state (2026-10-17)
Fast/live fixture configurations set Runtime.Root to the disposable fixture's
Runtime directory. Storage-health identities, recovery leases and continuation
metadata therefore do not share normal application recovery state. The existing
local-response helper copies the original ask's attempt ID; scenario purposes and
counts are unchanged. Disposable outage checks are recorded in
[Development](DEVELOPMENT.md#storage-recovery-verification-2026-10-17).

## Simplified Assembly validation (2026-10-20)

`npm.cmd run test:e2e -- --grep "character-to-costume"` passed S2 (11.6 seconds including setup); `npm.cmd run test:e2e` passed all four maintained scenarios (37.8 seconds; final rerun after compiler/error-message adjustments: 38.2 seconds). Python AST, changed JavaScript syntax and `git diff --check` passed. The existing S2 helper bypasses governing-template review for Assembly and still exercises that review for Dressing. No maintained scenarios or dependencies were added.

Disposable isolated checks passed all eight Assembly compile/preview/prepare contracts, replacement of legacy three-image manifests and accepted overlays, preservation of current prompt edits and frozen Retry inputs, suppression of supplemental tags, two-image Image Generator staging, all five Continue stages without acceptance/recipes, and BACK publication with only body/head dependencies while FRONT is unselected. Captured multi-candidate Luna requests verified ranking-only FRONT numbering/guidance and portable provenance, plus absent/rejected/missing FRONT cases. Chromium checks verified enabled Assembly Continue, hidden governing/anchor/recipe/BACK controls, rejected template-write API, retained Body review UI and no browser errors. These prepared checks establish software behavior, not live artistic quality; no live model/render calls or production data were used.

## Assembly Run all views validation (2026-10-20)

Focused S2 passed (`npm.cmd run test:e2e -- --grep "character-to-costume"`, 13.3 seconds); all four approved fast scenarios passed (`npm.cmd run test:e2e`, 41.1 seconds). Disposable checks used the real Assembly runner with prepared render completion and evaluation dispatch: all eight views ran without selections, an old FRONT-only stage queued seven missing views, interrupted resume skipped the existing FRONT image, explicit single-view execution stayed bounded, whole-batch rerun targeted all requested views, and stop/other-pipeline review fences remained. Chromium verified that Run all views dispatches all eight targets in one action and Assembly's batch picker contains no stage/prompt-review labels, with no browser errors. Python/JavaScript syntax, final diff review and `git diff --check` passed. No permanent tests, dependencies, production data or live AI calls were added.

## Assembly front ranking validation (2026-10-20)

This supersedes the earlier same-day Run all views behavior. Focused S2 passed
(`npm.cmd run test:e2e -- --grep character-to-costume`, 13.7s); all four approved
fast scenarios passed (`npm.cmd run test:e2e`, 40.2s), using verified Python 3.14.6.
Changed Python AST, JavaScript syntax and `git diff --check` passed.

Disposable isolated checks exercised the real Assembly runner with prepared render
completion: FRONT-only dispatch, the required human selection pause, then seven
remaining views with exactly the matching body/head render inputs. Captured Luna
requests verified comparison numbering after reference deduplication, proportionality
priority and FRONT provenance. Invalid/missing/rejected/outside-run FRONT images
were refused; selection changes retained downstream choices while staling advice;
late results could not commit against a changed FRONT. Legacy recovery, advice
without comparison provenance and FRONT-only whole-batch restart were checked.
Mounted Chromium verified Run front, disabled Run remaining before selection,
polling after API selection and seven-view dispatch with no page errors.

No maintained tests, dependencies, production library writes or live AI calls were
added. These checks verify software behavior; improved artistic proportionality
ranking remains subject to live human review. See the
[completed plan](../plans/completed/assembly-front-ranking.md).

## Code review remediation (2026-10-22)

All four approved fast scenarios passed after the remediation (`npm.cmd run
test:e2e`, 38.7 seconds). Changed Python files compiled, `node --check
zet/web/static/zet.js` passed, and `git diff --check` passed. Disposable checks
covered valid/malformed universe selection plus failed-write preservation; allowed,
traversal, absolute-outside and foreign-universe path resolution; descriptive
Head-Image Edit lock labels; one-row inventory paging; bounded two-query entity and
variant descriptor projections; pre-commit catalog rollback; committed and
uncommitted publication recovery; and duplicate continuation enqueue suppression.
These checks used temporary directories/catalogs and prepared data. They did not
exercise live model/render services or add permanent scenarios.

## Narrative scene text (2026-10-29)

The four approved fast scenarios passed (43.8s) after correcting an initially invalid browser event handler. Disposable Python checks under ignored `test-results/scene-text/` passed persistence/reload, stale save/confirmation rejection, formatting/shapes/overflow and original-byte preservation. A disposable Chromium journey passed manual candidate dragging, saved placement, keyboard resize, fullscreen entry/exit, tablet/narrow image bounds, confirmation, finished-image retrieval, lock and universe-style preview/save (9.5s including startup). Screenshot inspection covered the candidate editor and formatted bubble. No maintained tests, dependencies, live models or normal-library writes were added. Physical touch/pen input, fullscreen denial and exhaustive failure injection remain unverified.

Final scene-text integration rerun: all four approved scenarios passed (42.2s); final disposable Chromium journey passed (7.8s including startup). Changed Python/JavaScript syntax and diff checks passed. See plans/completed/narrative-scene-text.md for earlier corrected failures and verification limits.

## Character container workflow cutover (2026-11-06)

The approved `npm run test:e2e` baseline passed all four scenarios (35.4 seconds)
after S2 moved Assembly and Dressing to manual container boards. S2 now checks
container preparation/dispatch, selection, immediate Inventory publication,
ordered downstream references, costume source availability, the Assets deep link,
and that legacy batch and Overview automation API/UI actions are unavailable. It uses one FRONT candidate
per board with prepared responses; it does not cover polling network lifecycle,
template improvement, cancellation, or recovery. No live render services were used.

A separate disposable Playwright trace, removed after execution, verified Character
container polling while idle, while a candidate was queued, on settlement, and on
idle tab return. Idle generated no progress calls; active work used compact progress
without repeated detail reads; settlement and tab return each refreshed detail once;
settled work stopped polling. Two additional disposable scenarios confirmed compact
progress continues while the review dialog is open and stops after navigation away
from the active container. A separate disposable scenario passed Assets entry to all
five pipelines through both the compact Character Development selector and desktop
Assets menu, including explicit costume selection for Dressing. A prepared-response
browser attempt for template proposal review did not settle and is inconclusive; the
proposal's service/compiler and shared editor paths were checked separately in
isolated fixtures. A separate disposable API/browser scenario verified that an
AI_Proxy error answer settles the candidate as failed, retry preserves candidate
identity, slot, seed and frozen request, a prepared retry can be harvested, and the
eight-slot capacity is enforced. That check exposed and verified the fix for error
answers remaining queued. These traces added no permanent tests; process-restart
recovery after service reconstruction and stale prior-attempt results were also
verified in a separate disposable scenario: the matching recovered ask harvested,
and a late answer from attempt one left attempt two queued and unchanged. Full process
termination and stale clear-confirmation checks remain unverified. A final disposable
browser check verified the manual Draft 1, Draft 4, Final 1 and Final 4 controls each
submitted exactly its requested quality and count. Those temporary browser tests were
removed; the controls invoke the existing AI_Proxy staging and AIJobService result APIs.
A disposable review check selected multiple Final comparison images from other views
and verified the selected/locked Draft FRONT image was omitted. Its temporary test was
also removed.

## Finished scene-text editing and universe settings (2026-10-29)
All four approved fast scenarios passed (38.8s). Disposable service checks passed persistence, stale confirmation, original-byte preservation, locked mutation rejection and all available four-face fonts. Disposable Chromium passed draft/final saving, lock/unlock/re-edit, overflow recovery, clean view and combined universe-settings save/reload with Comic Sans MS (9.5s). Python AST, JavaScript syntax and diff checks passed. No permanent tests, live AI calls or production data writes were added. See plans/completed/scene-text-finish-settings.md for limitations.
# Character Asset Container authoring preparation (2026-11-06)

A disposable isolated browser/API fixture prepared requests through Body
Reference, Head Image Construct, Head Image Edit, Character Assembly, and
Costume Dressing compilers. It checked non-FRONT Head and Body source binding,
Assembly's ordered Body/Head inputs, and Costume Dressing's Assembly input and
costume provenance. The first Head non-FRONT request exposed missing source-view
metadata in the resolved reference; after correction the fixture passed. The
temporary fixture and config were removed. `npm run test:e2e` passed all four
approved scenarios; Python AST parsing, JavaScript syntax checks, and
`git diff --check` passed. Costume-specific reference recipes were not covered
by this fixture. No live library or renderer was used.

## Character phase-change source mapping (2026-11-06)

A disposable isolated browser/API fixture created a second character phase,
locked and published an Adult Head Construct FRONT and a separate Adult Head
Edit FRONT, then saved them as the Youth container's Draft and Final phase-change
sources. Prepared Youth Head Construct requests captured the matching source
candidate in each quality and retained phase-change provenance. Required Head
Edit sections were added only to the disposable master. The fixture/config were
removed after passing; no live library or renderer was used.

## Character saved view reference recipe (2026-11-06)

A disposable browser/API fixture changed the Body Reference `BACK_LEFT_3_4`
recipe to its selected same-container FRONT, then prepared a request. Its frozen
input retained the selected candidate identity, source view, and
`body_reference_front_anchor` role. The fixture/config were removed after
passing. No live library or renderer was used.

## Character Costume master reference (2026-11-06)

A disposable browser/API fixture added a logical image reference inside the
Costume Description section, then prepared Dressing from a locked Assembly
FRONT. The frozen request ordered the matching Assembly input before the
Costume master's entity-library reference and retained its logical key and
Costume provenance. A tag outside the selected prompt sections was ignored, as
expected; the active Costume Description tag was captured. Temporary fixture
and config were removed. No live library or renderer was used.

## Shared image production transport (2026-11-06)

The approved `npm run test:e2e` suite passed all four scenarios after Character
and Narrative image requests were routed through `ImageProductionService`. A
disposable isolated recovery fixture dropped the persisted Character ask ID,
recovered the matching attempt by its source identity and owner manifest, then
harvested a prepared image into the candidate. Python AST parsing and
`git diff --check` passed. A separate disposable fence follow-up verified stale
clear confirmation and ignored a late success from a prior failed attempt after
retry. A separate disposable fixture initialized a fresh Zet process from the
same isolated config and recovered a SUBMITTING candidate with a lost ask ID;
the first server then harvested the prepared answer. A final disposable harness
terminated and restarted the isolated HTTP server using the same library and
queue, recovered the ask, and harvested the prepared result after restart. The
generated harness/config and isolated output root were removed. No live renderer
was used.

## Image Generation asset container (2026-11-11)

All four approved fast scenarios passed (39.9s). Disposable browser and service fixtures covered shared Draft/Final slots, migration with two legacy selections, stale revisions and publication, second-client reload without Image Generation browser storage, 390px gallery management, Inventory actions on cards and in review, analysis-only reconstruction with edited-prompt dispatch, Draft cancellation and late-result fencing, Character Assembly staging, and Inventory Modify. The fixtures used prepared images and analysis. Physical multi-host storage and live AI were outside this validation.

## Costume Wizard published Assembly FRONT handoff (2026-11-13)

The approved `npm.cmd run test:e2e` baseline passed all four scenarios in 40.8s.
Disposable Wizard-to-Dressing replays used the failed Princess draft, Gia's
published Assembly FRONT, prepared render results, and mocked Wizard review and
Luna ranking. Both Draft and Final Assembly locks reached `TEST_READY`, costume
acceptance, a four-candidate Dressing FRONT review, and publication of the
top-ranked candidate with an approved Inventory record. Requests retained the
published Assembly candidate and checksum. Replay verified preparation remained
inside the private run, and the private Wizard render did not populate the
normal Dressing board. Python syntax and `git diff --check` passed. No permanent
tests, live AI, or live rendering were used. The browser flow and visual quality
of generated images remain outside this prepared-response validation.

## Costume Dressing default and prompt freshness (2026-11-13)

The approved `npm.cmd run test:e2e` baseline passed all four scenarios in 41.8s.
A disposable service check verified that freshness recalculation clears a prior
marker when the prompt is unchanged under captured render settings and sets it
when current masters produce a different prompt. Python syntax, JavaScript
syntax and `git diff --check` passed. The ZetTester browser remained on release
`a836628bb5a0e0665e59449dd8ff8745526514de` after its current-version restart,
so the revised controls were not active there and no live Dressing renders were
queued. No permanent test scenario or live AI/render call was added.
## Template input formatting (2026-11-14)

A disposable replay confirmed the formatter splits Gemma's packed Character.md sections into 7 Body Facts bullets and 10 bullets in each Head Edit description and preservation section. It also verified idempotence, explicit view-tag separation, literal inline asterisk preservation, newline normalization including legacy CRCRLF, platform CRLF serialization, and wizard response splitting. Python compilation, JavaScript syntax and git diff checks passed. The approved four-scenario E2E suite passed (46.5 seconds). No library templates, permanent tests, frozen prompts, live inference or renders were changed. The E2E suite did not directly exercise packed-bullet save/proposal acceptance or master conflict handling.

## Character overview management (2026-11-22)

The approved `npm.cmd run test:e2e` suite passed all four scenarios (42.0s) after
removing a stale responsive-header reference to the moved Delete Phase control.
The first run timed out all four scenarios in the Narrative readiness hook for
that same stale reference. JavaScript syntax, Python AST parsing and
`git diff --check` passed. The existing scenarios do not directly exercise
overview rename, archive, or fullscreen-card actions; no permanent scenario or
live model/render call was added.

## Narrative full-screen preparation editors (2026-12-01)

Focused S1 authoring, S3 Narrative generation/retry/assembly, and Narrative finishing passed (3 scenarios). A disposable browser extension of the finishing fixture passed assembly and crop Save/Cancel, viewport width, saved composite visibility, active-layer depth/opacity/visibility, and reselecting a hidden active layer. It was removed after verification. Placement edits correctly require prompt adoption/update before another render. Disposable service checks passed initial inclusion, locked fallback, skip/reselect, frozen prompt-basis agreement, and snapshot omission across all three assembly modes without reading skipped files. JavaScript syntax, Python compilation and git diff whitespace checks passed. No permanent scenarios were added and the live pipeline was not run.

A final disposable control check also passed opening group mask corrections and invoking crop Fit inside the viewport editor. Moved controls remain in the dashboard action root so action cleanup restores their enabled state.

## Animation lyrics (2026-12-02)

The approved 20-scenario `npm.cmd run test:e2e` suite passed on 2026-12-04,
including the existing Narrative animation workflow. A disposable one-second
fixture compiled through the production animation HTML compiler produced a
1920 by 1080 H.264 MP4 at 30 fps. A generated half-second WAV produced AAC audio
padded to the visual duration. FFprobe metadata and full decoding passed. These
checks do not measure full-song rendering performance or verify an actual
release staging operation. No permanent test or live media was added.

The focused existing regression passed: `npm.cmd run test:e2e -- --grep
"Narrative animation pins a lettered assembly and persists timed edits"`
(1 passed, final 8.4s). Disposable checks under ignored
`test-results/animation-lyrics/` validated draft/complete contracts, legacy spec
versions, real save/reload and stale revisions, and audio upload/detach preserving
version 4 and lyrics. Chromium checked continuous positions across cut, dissolve,
black/white fade boundaries, an empty verse gap, seek repeatability and dialog
paste/mark/End verse/save using a generated WAV. A player screenshot was visually
inspected. Python compilation, JavaScript syntax and diff whitespace checks
passed. No permanent scenario, dependency, live inference or production data was
added. Real-song pacing and physical-device audio remain unverified.

## Costume Wizard response repair (2026-12-03)

The existing Costume Wizard private-test/accept scenario passed (21.4 seconds), and the existing unified AI queue scenario passed (13.1 seconds). Commands: `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs` and `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"`, with ZET_TEST_PYTHON set to the verified project Python 3 interpreter. Disposable checks passed AI fact bounds, malformed/empty equipment, truncation wording, valid JSON at a length stop, HTTP error preservation and wizard option forwarding for Ollama sections versus Codex and non-section calls. No permanent scenarios were added.

The initial replay attempt was rejected by the ordinary issue-worker production-config guard before submission. The corrected harness used the documented `ConfigService.load(..., worker_render_root=...)` opt-in with copied inputs under `test-results/costume-wizard-live-20261203/`, preserving the guard and retaining AI_Proxy transport. Four diagnostic jobs completed normally: Upper body used 34 and 55 output tokens; both Equipment responses returned empty facts in 6 tokens. No truncation or HTTP 500 recurred. The harness confirmed unchanged saved session/template hashes. Full evidence is in that directory's `results.json`. The second Upper body response included an ambiguous Fleece material fact; review suggestions before application. These results establish representative response validity and budget headroom, not universal model accuracy or the original HTTP 500 cause.

## Lyric transition sync (2026-12-04)

The existing focused Narrative animation regression passed. Disposable checks under ignored `test-results/lyric-transition-sync/` exercised four transition types, duration round trips, invalid draft save/reopen and recovery, rejected initial conversion without mutation, stale revisions, and 80 matching cases compared with exhaustive valid assignments. A disposable browser journey passed mode selection, read-only derived durations, preview, invalid draft diagnostics, blocked preview, and duration recovery; screenshots were inspected. The temporary scenario was moved out of the maintained test directory afterward.

Deterministic canvas pixel checks confirmed cut, dissolve, black fade and white fade complete at their selected 300 ms mark. A generated 600 ms animation exported through the production MP4 service with 18 frames and passed its H.264/1920x1080/30fps, export identity and full decoding checks. The MP4 attempt inside the longer E2E temporary-library path failed with Chromium `ERR_FILE_NOT_FOUND` on the generated player; a shorter temporary root passed. This check does not establish long-path MP4 support or full-song rendering performance.

Python compilation, JavaScript syntax and whitespace checks passed. No permanent scenario, dependency, live inference, or normal-library write was added.

The full approved `npm.cmd run test:e2e` baseline passed: 20 scenarios in 2.3 minutes.


## Scene zoom preview validation (2026-12-04)

The focused approved animation E2E passed. Disposable isolated checks reused its locked lettered fixture and verified scene preview requests, stale/foreign binding rejection, unchanged saved document/revision, compact versus normal renderer pixel equality at start/midpoint/end for center and target camera modes, Play/Pause/Replay, current zoom edits, and equal viewport/thumbnail sizes at 1400 px and 600 px. Desktop and narrow screenshots were inspected. The first browser check exposed a missing universe header on the HTML request; the header was added and the check passed. No maintained scenarios were added, and no normal library or live inference was used.

## Lyric waveform timer (2026-12-05)

The focused existing Narrative animation E2E passed (one scenario, 8.0 seconds).
Disposable `node test-results/lyric-timer-waveform/check.mjs` passed generated
180-second WAV decoding (about 0.3 seconds locally), marker dragging and neighbor
clamping, zoom without mark mutation, clear-from-Next, reset, undo, paused
placement, save/cancel reopen through the dialog callback, and close disposal
without browser exceptions. Desktop and 700px screenshots were inspected.
JavaScript syntax and diff whitespace checks passed. No permanent test or
dependency was added. The callback adapter is not a new API persistence test.
Waveform-to-transition-sync integration, loading failure, physical touch/audio,
and maximum MP3 memory remain unverified.

## FLAC audio support (2026-12-05)

The existing focused Narrative animation E2E passed (one scenario, 7.6 seconds).
Disposable `node node_modules/playwright/cli.js test --config
test-results/flac-audio/config.mjs` passed real scoped API upload/download with
byte/hash/MIME preservation despite a wrong filename extension, malformed-input
and stale-revision rejection, real lyric Save through the existing PUT route,
waveform decoding and reset/undo, offline HTML playback, and production-path
MP4 export (one scenario, 18.9 seconds). FFprobe confirmed 1920x1080 H.264 and
AAC, both 2.4 seconds; full FFmpeg decoding passed and volume detection confirmed
non-silent output. A populated offline player screenshot was inspected.

`python3 -B test-results/flac-audio/service-check.py` passed original FLAC/WAV/MP3
byte preservation, unknown FLAC sample count, malformed and over-50-MiB rejection
without mutation, and detachment preserving lyrics. Disposable waveform and
high-resolution scripts passed generated three-minute stereo FLAC editing
(including drag, clamps, zoom, clear/reset/undo and paused placement) and short
96 kHz/24-bit stereo FLAC decoding. Three-minute waveform preparation took about
0.35 seconds locally. Python/JavaScript syntax and diff whitespace checks passed.
No permanent scenario, dependency, real library, or live model call was added.
Physical Safari/iPad, peak decoded-memory limits, FLAC-specific transition-sync
retiming and long-audio clipping were not separately exercised.

## Lyric editor controls and navigation (2026-12-05)

The focused approved Narrative animation E2E passed (one scenario, 8.1 seconds).
Disposable `node test-results/lyric-timer-waveform/controls-check.mjs` passed
inline sidebar/waveform label matching across verses, paused and playing marker
jumps including verse ends, unavailable-direction disabling, unchanged saved
marks, and waveform visibility after sidebar selection at 1400px and 700px.
The existing disposable waveform drag, clamp, clear/reset/undo, placement,
save/cancel reopen and disposal checks also passed. `git diff --check` passed.
No maintained scenario, dependency, normal library or live model was used.
Physical device and speaker output were not checked.

## Lyrics editor improvements (2026-12-05)

The focused approved Narrative animation E2E passed (1 test, 10 seconds). Disposable `node test-results/lyric-timer-waveform/improvements-check.mjs` passed production-style desktop/700px layout, caption matching, marker line geometry, selection centering and preceding-marker seek, pan/click/Escape behavior, playing-state preservation, marker drag/undo, unchanged marks, and delayed save acknowledgment/duplicate prevention/failure/retry. Screenshots were inspected. JavaScript syntax and diff whitespace checks passed. No permanent scenario, dependency, normal library or live model was added. Physical touch/audio and selection before audio decoding were not separately exercised.


## Animation endpoint images and insertion (2026-12-05)

The focused approved Narrative animation E2E passed (one scenario, 7.6 seconds). A disposable isolated scenario passed (one scenario, 10.9 seconds), exercising visible artwork-only endpoint canvases, saved and unsaved previews, stale revision and foreign-asset rejection, picker cancellation, middle/final insertion, 8000 ms defaults, Cut/0 ms boundaries, duration save/reopen, and Transition sync insertion with an unset anchor, immediate diagnostics, preserved later marker, blocked full preview, draft save/reopen, and working static crops. Desktop and 600 px screenshots were inspected. JavaScript syntax and diff whitespace checks passed. No maintained test, dependency, normal-library access, or live inference was added. Exact pixel comparisons across target-camera configurations and physical touch were not separately exercised.

## Reusable outerwear verification (issue #147, 2026-12-07)

The approved twenty-scenario fast baseline passed twice during integration. The
final `npm.cmd run test:e2e` run passed 21 checks in 2.6 minutes: the unchanged
20 maintained scenarios plus one temporary prepared-response outerwear journey.
The disposable file was then moved back under ignored `test-results/issue-147/`;
no permanent test or scenario was added. After final grouping/count changes,
`npm.cmd run test:e2e -- workflow-character-source-consumption.spec.mjs workflow-z-character-management.spec.mjs`
passed both checks (9.1 seconds).

The disposable Wizard journey authored Outerwear, captured published base Dressing
FRONT privately, accepted the template, opened its combined board, then generated,
selected and published a combined candidate with three captured template sources.
Service checks passed two-base reuse, distinct categories and overview/Compare/
Turnaround grouping, all non-FRONT modes, frozen preparation, shared outerwear
rename, old/new downtime identity normalization, protected deletion admission,
missing-base rejection and locking a completed image after upstream unlock.

Desktop (1365 px) and narrow (390 px) Chromium screenshots were inspected; layered
deep links/reload, absence of browser exceptions and absence of page-width overflow
passed. Python AST, changed JavaScript syntax and `git diff --check` passed.
Initial failures in navigation, Wizard section iteration and disposable harness
requests were diagnosed and repaired before the passing runs. No production data,
real inference, downtime render or scheduled video export was used. These checks
do not establish live model garment-fitting quality or every lifecycle permutation.
See [the completed plan](../plans/completed/issue-147-outerwear.md).

Final completed-image checks also passed with the former Outerwear master missing. The final ordinary Dressing S2 rerun passed (14.9 seconds including setup).

Final lifecycle review added an explicit refusal for selected unpublished images when deleting a template. The disposable protection check and character-management E2E both passed after that guard. Published images continue through the existing confirmation preview.

## Narrative reference image editor (issue #210, 2026-12-11)

The maintained `npm.cmd run test:e2e` baseline passed all 20 scenarios. A
disposable browser flow also opened **Modify reference**, changed blur, saved an
Inventory copy through the production HTTP routes, and committed it with **Save
element**; the saved scene points to the returned copy. Disposable service checks
passed RGBA identity, flips, expanded rotation bounds, alpha opacity, crop,
preview, provenance receipt replay and changed-source rejection. The service checks
preview and save use the same transform function. Python AST and changed
JavaScript syntax checks passed. The disposable browser spec was removed; no
permanent scenario, dependency, live render or normal-library write was added.

After the final alpha-aware rotation/blur and pre-allocation rotation bound changes,
the focused disposable browser flow, transparent-edge checks and pixel/service
checks passed. The browser flow also delayed the copy request and verified that
label, crop controls, Reset and Cancel remain locked until its outcome is known.
Desktop (1365 px) and narrow (600 px) screenshots were inspected; both editor
dialog and page content had no horizontal overflow. Full maintained baseline was
rerun on the completed diff: 20 passed.

## Template visibility review (issue 288)

The approved fast E2E baseline passed all 20 scenarios in both implementation
and final settled-source runs (2.7 and 2.6 minutes). Python/JavaScript syntax and
git diff --check passed. Disposable checks replayed Kat's actual responses through
all eight full prompt compilers, verified combined selection, persisted preview,
isolated acceptance and stale-master rejection, and exercised mixed findings for
Body, Head, Assembly and Dressing. Chromium executed both actual review renderers
with prepared records, including escaped rejected evidence and old-record fallback.
Related checks verified Fitting Room private/canonical binding, Minor Character
canonical tags, costume scope partitioning and malformed/control guards. No new
permanent tests, live inference/render or deployment was used. Complete Fitting
Room promotion and artistic image quality were not exercised. See the
[completed plan](../plans/completed/issue-288-template-improvement.md).


## Dashboard issue capture removal (issue #298)

The approved 20-scenario E2E baseline passed after removing dashboard task capture and issue attention polling. The baseline still exercises Narrative, character review, Image Generation and Zines. It does not cover the retained loopback worker protocol or production release recovery. Browser scripts passed Node syntax checks. Python compile checks passed for active changed modules. The archived Scene Builder integration excerpts are historical snippets and are not standalone runnable modules.

## Pose workspace changes (issue #339)

The approved E2E baseline passed all 20 scenarios in 2.0 minutes. The run logged a non-fatal storage-maintenance lock contention warning at startup. JavaScript syntax, Python compilation and git diff --check passed. Disposable isolated checks passed body-view planner skips and stale approvals, four-candidate preparation and ordered inputs, approved lock-clear journal/receipt recovery, interrupted prepared-slot recovery, Recent Renders grouping/replay/destination, and browser overview/dialog defaults/empty four-slot board. Wide and narrow board screenshots were inspected. These checks use prepared data and stubbed provider boundaries. Live rendering quality, Test acceptance and Production deployment remain unverified. No permanent test scenarios were added.

The approved Test release for Pose workspace issue #339 staged commit `900554e56c57f3f811f6c3ebd4d5eef9acb8731e`. Its independent 20-scenario E2E suite passed (2.2 minutes), release diff check passed, and `/api/health` reported the selected revision. Test is serving at `127.0.0.1:8082`. No live Pose render was submitted.

## Standard Pose candidate board alignment (issue #339, revised plan)

The maintained `npm.cmd run test:e2e` baseline passed all 20 scenarios in 2.1 minutes on the completed source. Python compilation for the changed Pose and Recent Renders services and router, JavaScript syntax checks for the Pose adapter and shared candidate board, and `git diff --check` passed. Disposable checks passed the accepted-run lifecycle and skip reporting, dispatch of prepared candidates, four-slot review and candidate-specific Luna details, original-image review and navigation, captured-input comparisons, selected-candidate confirmation, deletion, render cleanup and Recent Renders invalidation. No permanent test scenarios were added. Test release `636aed80ed88ff08f64c968819d5ead5f13b8ffd` passed its independent 20-scenario E2E validation and is serving at `127.0.0.1:8082`. After deployment, the one-time Test cleanup removed four displaced completed candidates from Fashion Test / Foxy / Adult / Crop_Top_and_Skirt / FRONT:LEFT_PROFILE. The current four slots and selection were preserved. No historical candidate records, render trees, or Recent Renders entries remain. Live rendering quality and user acceptance remain unverified.

## Pose follow-up verification (issue #339)

The follow-up maintained E2E baseline passed 20/20 in 2.3 minutes. Test release `c591d2bd9482509dec0fcc4d25a607ea6f82660c` passed independent release validation 20/20 and is serving at `127.0.0.1:8082`. The saved run-input comparison endpoints returned both captured images with HTTP 200 and Playwright loaded each comparison image. The Body and supported Head selectors navigated directly between pair pages. The To-do UI showed an unlocked selected Pose reminder with an Open workspace URL to its exact pair. Disposable service checks passed input digest validation, reminder idempotency, board route projection, and clearing. No permanent test scenario was added. No new image render was submitted.

## Pose bulk deletion and admission feedback (issue #339)

The maintained `npm.cmd run test:e2e` baseline passed all 20 scenarios in 2.5 minutes. Python compilation, JavaScript syntax validation and `git diff --check` passed. Disposable service checks passed selected and locked Draft deletion approval, Inventory archive/unbind, Delete Non-Selected keeper preservation, and stale-revision rejection. No permanent test scenario or live render was added.

## Pose partial run confirmation (issue #339)

Disposable service checks passed mixed selected-pose skip and unselected-pose admission, and rejected unknown protected-effect approvals. A disposable Playwright check confirmed Run Poses stays enabled for partial approval and the run list updates when a pose checkbox changes. The maintained E2E suite passed all 20 scenarios in 2.6 minutes. No permanent test was added.

## Pose Draft and Final slot alignment (issue #343)

The approved E2E baseline passed all 20 scenarios in 2.7 minutes. Python compilation for `costume_pose_service.py`, JavaScript syntax validation for `costume_poses.js`, and `git diff --check` passed. The maintained scenarios exercise shared Candidate Board and Character Draft/Final behavior. They do not execute Pose Draft/Final controls. A disposable Pose render interaction check remains unperformed. No Test deployment or live Pose render was run.

## Costume Pose prompt update (issue #341)

The approved 20-scenario E2E baseline passed on the issue branch. Disposable compiler checks covered all 32 supported body/head pairs, direction, rear cues, provenance and invalid inputs. Test releases `823ff98d89f498bdc2dac47abb16db7f60166ac7` and `aa1ad7b4365cd56285fde49769a1a0ab208c6c4d` each passed their independent 20-scenario suite. Test serves the latter at `127.0.0.1:8082`. Test prompt previews for the four reported pairs and two 45-degree controls returned v2 instructions as expected. A visual review of Body BACK / Head RIGHT_PROFILE led to explicit feet, legs, hips, and stance anchoring, with follow-through limited to above the waist. The deployed prompt preview verified the updated wording across the four reported pairs and two controls. No Test universe data was copied and no Pose candidate was replaced. Matched-seed rendered comparisons and saved-v1 retry/selection checks remain unverified because the public Test generation route has no seed input and Pose runs replace working slots.

## Costume Pose proportion follow-up (issue #341)

Joe observed full-body rotation and oversized heads on Test. The candidate input inspection found that Image 2 is a close-up head portrait paired with a full-body Image 1. The revised v2 master uses Image 2 for head identity, hairstyle and angle while preserving Image 1 body pose, head scale and placement. It removes screen-left/right instructions based on circular view offsets. The 32-pair disposable prompt matrix and approved 20-scenario E2E suite passed. Test release `eb33f3085da03a4f09e96d2407d184118c3e13da` passed its 20-scenario suite on retry and serves the follow-up prompt. Live previews verified strict full-body anchoring, head scale from the body reference and removal of screen-direction wording across the four reported pairs and two controls. No Test candidates were replaced. Visual acceptance of newly generated results remains pending.

Joe reviewed two prompt variants in a saved Fashion Test generation asset and requested a simpler direction. The follow-up v2 master names the lower-body pose and facing, target head view, natural transition, and proportionate head scale. A disposable compiler matrix verified all 40 supported pairs and invalid-pair rejection. The approved E2E baseline passed 20/20. Test release `d2feedc978ba7ee1cba4b53cf59df26690e868c0` passed its release validation suite 20/20 and is serving the simplified prompt. Existing saved candidates were inspected only and remain unchanged. New visual acceptance is pending Joe's review.
