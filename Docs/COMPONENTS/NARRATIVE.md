# Narrative dashboard scenes

Manual reusable studies are owned by `NarrativeStudyService` and stored under
`NarrativeStudies/<id>/study.json` in each universe. The Narrative Studies editor
supports standalone manual studies, optional explicit catalog/Minor Character
source links, revision-fenced edits, and scene-element study binding. Established
material remains separate from notes and questions. Element bindings do not
copy study prose into the scene. `narrative_prompt_service.visual_elements`
strips binding metadata from visual freshness and captured inputs; M3 does not
automatically supply study content to Ask or render prompts. See the
[completed issue #180 plan](../../plans/completed/issue-180-narrative-studies.md)
and [ADR 0082](../DECISIONS/0082-narrative-study-ownership.md).

Narrative provides prose-oriented authoring and generation independent of Scene Builder's templates, schemas, and pipeline records. It shares universe configuration, the image library, and infrastructure, not the structured-scene authoring lifecycle. [ADR 0002](../DECISIONS/0002-independent-narrative-workflow.md) records this boundary.

Narrative targets use one eight-slot board, one selection and one lock across
Draft and Final candidates. Quality belongs to each image. Draft and Final
toolbar actions fill empty positions; slot actions can replace an unprotected
image in either quality. Every new render freezes sizing, prompt, seed and
references; failed-image Retry reuses its saved request. Draft images may be
selected, locked and used downstream. Backdrop reuse/crop retains its source
image's quality, and scene-text confirmation selects the affected image.
Older two-board targets require the versioned dry-run migration before opening.
See the Narrative-specific decision following ADR 0039.

On Stories and story scene cards, selected assembly thumbnails open in the shared
zoomable full-screen viewer; scene titles remain the workspace links. On a scene's
target list, selected subscene and backdrop thumbnails open in the viewer while
their titles navigate to the target workspace. Previous/next stays within the
image set shown by the relevant story or scene list.

Narrative mounts the shared Candidate Board for Render Controls, slots, and review. The Narrative adapter supplies workflow actions, frozen evidence, and progress. Prompt authoring keeps the model picker and Write Prompt above the editable prompt and render settings. Target Preparation places Interview first and pairs local visual overrides with editable shared scene values in a collapsed-by-default Shared visual context. Target interview-model overrides use the existing scene/target inheritance rules. Assembly mode is shown with prompt authoring. Render Controls include
blue Draft 1/4, green Final 1/4, outlined Delete Drafts, and solid-red Delete
Non-Selected. Draft deletion retains its protected-effects preview. Delete
Non-Selected previews its exact slots and preserves selected/locked candidates;
non-selected deletion waits for affected renders to settle. Draft deletion cancels
matching Draft work using its existing job cleanup path.
Final assembly source cards flow into two columns when the viewport allows. Each
card places a full-size clickable thumbnail beside candidate selection and layer
controls. The saved composite card follows the source cards and uses a matching
thumbnail size. Remove Layer uses the destructive-action treatment.

After a failed mutation, the adapter reloads target detail before enabling a retry.
Transport failures show an unknown outcome so a committed action is not presented
as a definitive failure. Unsaved target fields remain in the editor during refresh.

Scene settings provide independent Interview and Prompt writing model choices.
Targets inherit these scene choices unless they have a target override. Empty
scene choices inherit the configured role model. Job records freeze the model
used for each submitted request, and the scene page shows the effective model.

Saved prompt changes set a permanent, advisory `source_change_fyi` on affected
finished candidates. The mounted target polls compact progress every two seconds
only while visible work is active. Routine edits preserve the active poll deadline.
Target navigation resumes polling when the destination has active work, and
settlement fetches detail so completed prompts, images and failures reach the open
board. Tab return triggers one reconciliation after a busy action or image editor
releases the board, then resumes polling when work remains. Draft cleanup requires
a state-bound preview and approval
for each selection or lock it would clear; protected target deletion uses the
same in-page dialog. See [ADR 0045](../DECISIONS/0045-finished-image-source-policy.md).
Candidate deletion records owned image and lettering paths before cleanup, so a
later target refresh can finish filesystem cleanup after an interrupted delete.

Candidate Board rules are shared through `image_candidate_board_service.py` for
allocation, membership, selection and lock transitions. Narrative retains target
ownership and persistence. Each new image candidate stores an `ImageRenderRequest`
with its prompt, ordered captured inputs, seed, sizing, effective Narrative render
profile settings and provenance. Retries dispatch that saved request. Older jobs
continue to recover from their parent job records. The `/progress` endpoint refreshes
queue state and returns compact job statuses. The target-scoped browser timeout
polls it during visible active work and fetches target detail when job state changes.

Prompt diagnostics are explicitly opened from **Explain prompt** or **Explain image**.
`NarrativeDiagnosticService` reads normalized story/scene/target records through
`NarrativeRepository.revision_read`, projects bounded evidence, and attaches to
Ask's existing digest and immutable attempt boundary. Current authoring and a
  candidate's captured prompt/request remain separate. Ordered input markers can be
  matched to captured reference labels; section spans identify deterministic
  bindings and constraints separately from model-written prose. These are
  construction boundaries, not model causation. New successful image jobs retain an output hash and candidate
job identity; successful upscales retain their captured request before temporary
input cleanup. Older candidates without these records show an availability limit.
  See [the completed issue #186 plan](../../plans/completed/issue-186-narrative-prompt-diagnostics.md).

Scene elements with an Inventory reference expose **Modify reference** through
the shared `ZetImageEditor`. Editing saves a new approved Inventory PNG and then
updates only the open element draft; **Save element** commits that binding for all
assigned subscenes. Cancelling the element form after saving the copy leaves the
Inventory item available and the saved element unchanged, matching other explicit
imports. Element JSON needs no edit recipe field: new requests resolve the bound
asset through the existing ordered reference path, while prior jobs and retries
retain their captured bytes. See [ADR 0086](../DECISIONS/0086-narrative-reference-image-editor.md).

The up arrow queues a Qwen upscale for a completed, unlocked Draft. Its sole
input is the raw Draft artwork. A successful render replaces the image in its
existing slot and retains the original generation prompt. Assembly lettering
placements carry forward and require confirmation on the Final before selection.

Locked Narrative candidates can be published to Inventory with an origin key
scoped to the candidate and the published image's digest. The candidate records the resulting Inventory asset ID, and publication
preserves prompt whitespace. New cross-Story source choices require that publication
and a current lock. Existing pinned inputs and saved `NARRATIVE` tags continue to
resolve from their captured records. Image Catalog discovery exposes only locked,
published Narrative assemblies and emits their `LIB:ASSET` reference tag.

## Implementation and interfaces

### Copy a scene

The story page's **New scene** box includes **Copy scene**. Choose a source story
and scene within the current universe; the source story defaults to the current
story. The editable title defaults to `Copy of <source title>`. The copy is
appended to the current story and opens immediately.

`NarrativeSceneService.copy_scene`, exposed through
`POST /api/narrative/stories/{story}/scenes/copy`, copies scene settings, elements
and their image bindings, backdrop/subscene authoring, saved prompts and readable
interview text. Owned IDs are regenerated and element membership is remapped.
Pinned backdrop inputs retain independent saved bytes and crop settings. Copying
does not refresh those inputs from another scene's current selection.

Copied boards contain no candidates, selections, locks, jobs or review results.
The final assembly target and all its layers, lettering and outputs are omitted;
create it through the usual scene action when ready. Legacy rendered scene images
and migration identities are omitted. Source description is retained under
`source_provenance.copied_from`; the destination story supplies story-level
inheritance. The original scene is unchanged. Failed writes remove unpublished
copy artifacts; destination story membership is written last.

Disposable isolated API/browser and failure-injection checks cover copying;
S1/S3 and Narrative finishing remain the maintained regression scenarios.

| Module | Responsibility |
| --- | --- |
| [models/narrative.py](../../zet/models/narrative.py), [NarrativeRepository](../../zet/repositories/narrative_repository.py) | Story, scene, element, target and candidate defaults; atomic JSON persistence, constrained IDs and repository workflow lock |
| [NarrativeSceneService](../../zet/services/narrative_scene_service.py) | Authoring CRUD, scene elements, targets, references, image selection/locking and protected deletion; `ZetApp.narrative_scene_service` |
| [NarrativeGenerationService](../../zet/services/narrative_generation_service.py) | `start`/detail polling, persisted interview/synthesis/render jobs, candidate slots, retry/replay and domain result application |
| [narrative_prompt_service.py](../../zet/services/narrative_prompt_service.py) | `llm_request`, `assemble_prompt`, structured request schemas and deterministic prompt/reference packaging |
| [narrative_interview_service.py](../../zet/services/narrative_interview_service.py) | Field purposes/authority, old-reply normalization and validated whole-field review proposals |
| [NarrativeProxyService](../../zet/services/narrative_proxy_service.py) | Narrative text-provider dispatch/collection and target identity; delegates image ask publication/result collection to `ImageProductionService` |
| [ImageProductionService](../../zet/services/image_production_service.py) | Shared AI_Proxy image ask publication and ownership-checked result collection used by Narrative and Character; `NarrativeGenerationService` still owns Narrative job state and slot placement |
| [NarrativeReferenceService](../../zet/services/narrative_reference_service.py) | Pinned backdrop inputs, local reuse/crop actions and independent imported subscenes |
| [ImageEditService](../../zet/services/image_edit_service.py), [image_edit_router.py](../../zet/web/image_edit_router.py) | Canonical raster transforms and explicit Inventory-copy publication; `narrative.js` adapts the reusable browser editor to the element draft |
| [NarrativeAssemblyService](../../zet/services/narrative_assembly_service.py) | Source/layer binding, editable extraction/cutouts, deterministic composition and frozen assembly snapshots |
| [narrative_router.py](../../zet/web/narrative_router.py), [narrative.html](../../zet/web/templates/narrative.html), [narrative.js](../../zet/web/static/narrative.js) | HTTP/browser presentation and calls into Narrative services; dashboard issue-context capture was removed in issue #298 |
| [StoryAnimationService](../../zet/services/story_animation_service.py), [story_animation_html_compiler.py](../../zet/services/story_animation_html_compiler.py) | Versioned story animation instructions, locked source snapshots, timeline validation/resolution and standalone HTML compilation |

Narrative controls use short accessible names for fields and element actions. Repeated element, target, source, and assembly layer controls include a record-specific name so dashboard automation can target them without relying on the first matching label. Help text remains associated through `aria-describedby`.

## Save a subscene image to Inventory (2026-10-30)

Narrative target boards offer on-demand **Luna Review** across completed images.
It assesses current prompt fidelity, story continuity, composition and visible
artifacts. The shared review request numbers finished outputs first and supplies
the current prompt with its ordered references. Captured render inputs remain
historical evidence, and prompt edits obsolete an active or completed review.
The target record retains rank, full
per-image review text, the submitted prompt and model. Results remain in slot
order and become obsolete after a newly generated image lands. The review is
available through the target `luna-review` API action.

Subscene image review offers **Save to inventory** for a selected or locked image.
The naming dialog defaults to the subscene title and preserves the rendered
candidate's prompt. `NarrativeSceneService.save_subscene_image_to_inventory`,
exposed through the candidate `/inventory` POST route, checks eligibility under
the Narrative workflow lock and copies bytes through `ZetApp.entity_library_import`.
Notes retain the saved story, scene and subscene titles as plain text.

Every explicit save creates a separate item, including identical images or names.
There is no source relationship, deduplication query or usage scan. Saving does
not write Narrative records or alter selection, locks, prompts or source images;
later source deletion leaves the Inventory copy available. Existing catalog
constraints and Image Generator import behavior are unchanged. Disposable private
fixture checks cover these contracts; S1/S3 remain the maintained regressions.

## Story animation (initial implementation, 2026-10-30)

The Animation workspace also supports a single stored 1920 by 1080, 30 fps MP4
per animation. Existing output requires confirmation before replacement, with
Cancel, Download existing MP4, and Export and replace actions. A replacement is
rendered to an attempt folder and atomically published after encoding succeeds;
cancelled or failed work leaves the current MP4 available. Browser canvas frames
are sampled at fixed times and encoded by local FFmpeg. Export status belongs to
the animation service; see `StoryAnimationVideoService` and the Narrative video
routes. Release staging now restores the locked npm browser tools and matching
Chromium after E2E validation, including when E2E is skipped. FFmpeg and FFprobe
remain host tools and export checks their availability before starting.

MP4 download links carry the workspace universe explicitly, including in the
replacement dialog. Status and download responses use the current story title
as a filesystem-safe `.mp4` filename. This also applies to completed exports
without re-rendering or rewriting their saved export records or video bytes.

Version 2 stores transitions by position, independently of scene order. Opening and closing fades hold the first or last scene during their timer; internal fades and dissolves overlap scenes, and timed cuts hold the outgoing scene. The workspace supports white fades, ordering, refresh from locked assemblies, and text visibility through the scene endpoint. The Celestial Sphere animation was converted once with a backup; there is no automatic migration.

Transitions composite complete scene frames, including opaque black bars around fitted artwork. Dissolves therefore fade uncovered outgoing edges to black; black and white fades apply to the bars with the scene. Camera geometry, text opacity tracks, and transition timing are unchanged. Preview, downloaded HTML, and MP4 capture share this renderer. Previously downloaded HTML or encoded MP4 must be regenerated to receive renderer corrections; existing MP4 replacement confirmation still applies.

Animations are persisted beneath a story in `animations/<id>/`; their versioned
specification references pinned source IDs and contains ordered shots, durations,
camera tracks, text opacity tracks and transitions. `StoryAnimationService`
owns story-scoped storage, revision checks, locked final-assembly source discovery,
source snapshots and timeline resolution. Refresh scene snapshots the current locked
image on the same assembly, including when a Final image replaces a Draft.
The compiler embeds image and text-layer
assets in a standalone HTML player; the persisted instructions contain no output
implementation. Confirmed scene text is separated only when rendering its frozen
entry/placement/style snapshot over the original artwork reproduces the finished
pixels. Flattened legacy text cannot be faded independently.

The story page exposes an initial editor and `/api/narrative/stories/{story}/animations`
routes support create/read/save/source bind and HTML download. The
list/create/read/save responses include the animation folder ID as `id`, which the
workspace uses for subsequent requests. Opening failures use the dashboard status
message and leave the Open button available for retry. Source-binding failures
also use the status message and permit retry. Lettered source binding opens the
resolved finished-image path for reconstruction checks. At this stage the
workspace provides scene cards, a visual zoom target, start/end zoom, and timed
text fades. Full keyframe editing, animation management controls and the optional
LLM interview are not implemented. The maintained animation E2E covers pinned sources, timed edits, stale revisions, and embedded export assets.

Target camera mode stores normalized image coordinates with start/end zoom in
version-2 keyframes. The player clamps each target keyframe to the fitted image,
then interpolates rendered translation and zoom together. Linear segments follow
straight paths without per-frame axis clamping; explicit easing is preserved.
Lettering stays attached to the artwork using the same camera transform. Older
camera-center tracks retain their camera interpretation.
Text timing is edited using percentage fade-in and fade-out start controls; fades use up to 300 ms. Existing custom tracks remain unchanged until edited.
The target picker saves the current animation through the revision-checked path.

Scene addition resolves the pinned asset by its source identity, including when a
previously pinned scene is added again. Replace scene offers other locked sources
from the current story, pins the selected production snapshot, preserves the shot
duration and both boundary transitions, resets camera and text timing defaults,
and immediately saves the collected timeline with revision fencing. Editor
controls are collected before adding/removing shots; Save, Preview and Download
HTML use the same revision-checked save path. Preview saves the current timeline and requests `?preview=1` for an
inline player; download saves it before fetching the HTML attachment. Both surface
errors through the dashboard status message. The standalone player embeds artwork
and text layers as data URLs. Shot intervals exclude their end time, so navigation
to the next shot's start displays that shot immediately.

## Shell route compatibility (2026-10-28)

The shared shell's story list projects native Narrative IDs as `slug`. When opening
Narrative from a `story_slug` route, `zet.js` recognizes those IDs directly and
translates them to `story`/`scene`. Only actual legacy locations need migration
lookup. `/api/narrative/legacy-location?optional=true` returns null for an absent
mapping; the shell displays a migration notice and opens Narrative without the
stale legacy parameters. Default/required lookups still return 404. Other storage
and migration errors propagate. No persisted format changes.

Disposable isolated browser/API checks passed native links, missing optional
mappings and strict lookup failures; the four approved fast scenarios passed.

## Data and job lifecycle

The target has one lock across Draft and Final. Locking also selects the candidate. Unlock the current image before selecting or locking a different image.

Responsive cards and image review follow [Dashboard UI](DASHBOARD_UI.md). Target
boards use the shared expandable production workspace: target selection and
results stay on the same page while shared scene and target preparation live in a
per-target disclosure. Preparation opens when no image exists and otherwise
defaults closed; explicit choices persist for that target. Preparation and its
nested Shared scene direction and Target preparation panels expand in place
across the available workspace width above Render Controls. Expanded content uses
normal page scrolling without a separate height limit or internal scrollbar.
Collapsing Preparation restores its compact header above the board. Async status
remains outside the disclosure. The shared scene panel edits direction and visual
defaults without leaving the board; target-local overrides remain available.
Scene intent is planning context, while target prompt writing uses the target's
moment and effective shared visual settings. These visual conventions preserve
Narrative's independent records and selection/lock lifecycle. Cards show quality, render time, and applicable status badges. The review disclosure holds the captured prompt, sources, and assembly provenance. Frozen raw composites are available in the comparison chooser. Pending/failed occupied slots can open details;
selection and locking still require an image.

Narrative JSON persistence uses the shared portable library-path codec for explicitly typed library-owned references, including frozen snapshots. Target-relative filenames and immutable job/transport artifacts keep their existing semantics. The offline updater excludes migration journals and historical free text; see [DATA_MODEL](../DATA_MODEL.md) and [ADR 0011](../DECISIONS/0011-portable-library-references.md).

Inputs include scene intent/visual settings, named elements/library asset IDs, target narrative/staging/physical context/framing, model selection, candidate slot controls, and assembly layers. Targets include backdrop/subscene/assembly behavior. Outputs are authored prose, generated prompts with provenance, durable job/candidate records, image files, selections and locked images. Storage is under universe `NarrativeStories/`; [DATA_MODEL](../DATA_MODEL.md) owns identifiers/formats.

Prompt provenance includes `input_basis`, a digest of effective shared and local
direction, target/source mode, style, element bindings and assembly placement.
Target reads report ready, stale, unknown or missing. Rendering is admitted only
when the saved prompt matches the current basis. Update Prompt writes a fresh AI
prompt; Save Prompt explicitly adopts the edited text for current inputs. Late
writer results are retained in job history but cannot replace a prompt after its
basis changes. Records predating the digest are unknown and must be saved or
updated before rendering. Retry continues to use the original frozen request.
See [ADR 0054](../DECISIONS/0054-narrative-prompt-freshness.md).

The element Image Inventory picker seeds its editable search from the current Name field, including unsaved edits. Scene elements can also Browse or Paste an image and explicitly import it into the image library before binding; the element record changes only when Save element is submitted. `NarrativeSceneService.library_options` queries at most ten approved catalog images before hydration and omits unavailable files; searches may return fewer than ten images.

1. Author creates a story, scenes, elements, and targets with stable IDs. Target visual settings combine scene defaults and target overrides.
2. `start` chooses interview/synthesis/generate/render or a supported replay action. All text/image work uses File Proxy; its trusted registration selects Codex, Ollama or ComfyUI execution. Jobs persist model/provider provenance and a baseline for result application.
3. Submission snapshots ordered reference bytes. Assembly submission binds server-owned source layers and freezes an assembly snapshot; replay uses saved job inputs. Backdrop crop/unchanged operations use local actions instead of requesting generation.
   Qwen Image 2.1 render references are prepared in the local render-job workspace under the configured per-image and aggregate pixel budgets. Prepared source hashes/order and effective machine settings accompany the saved graph; pending ComfyUI submissions resume that graph and its snapshots after configuration changes.
4. Proxy/Codex results advance jobs and candidate slots. Interviews store pending proposals without changing authored inputs; the user reviews and applies selected replacements. The shared AI coordinator collects in the background, including when this page/universe is not open. Published attempts survive dashboard restart; ambiguous execution is never silently replayed. Matching legacy Codex attempt outputs can be adopted without execution.
5. The user selects/locks outputs. Protected deletion and pinned sources prevent accidental removal/mutation of images used by the workflow.

## Interview review and field guidance

Appearance notes hold identity, anatomy, clothing, intrinsic size and equipment changes shared
across targets using an element. The moment holds the visible event, individual expression,
pose, gaze, gestures, interaction, arrangement and relative heights. Physical context describes
ground, contact, support and conditions affecting the action; framing describes cropping and
required visibility. These are prose guidance, not restrictions on editing.

The interview receives assigned elements, shared visual values, local overrides and their
effective values/sources. It proposes moment, assigned-element appearance and visual-context
replacements, with conflict findings and up to two questions. A local override intentionally
replaces shared context; that difference alone is not a conflict. Text requests receive
reference metadata, not images, and cannot verify visual anatomy, pose or height.

New interview requests name assigned elements with request-local `Element N` labels and
expose only semantic reference roles, not persistent element or asset IDs. The response
schema restricts labels to assigned elements, and collection maps them back to saved IDs.
Old frozen interview schemas keep their original `element_id` contract.
Backdrop context retains an authored title when it is descriptive; file-like titles
are replaced with the semantic `backdrop source` label. Source snapshots and asset
identity remain in Zet's saved job basis.

Subscene interviews may explicitly attach one completed candidate's original artwork
for a single turn. The service validates a vision-capable model, freezes candidate
bytes in the job snapshot, and sends them through AI_Proxy independently of render
references. Findings are recorded as historical text with the original slot label;
later turns do not resend pixels. Explicit re-run resends its frozen evidence, while
Restart clears the conversation and findings. Replacing a slot never changes a
submitted image. Existing text-only interviews retain their original behavior.

The Old/New review defaults moment/appearance rows to Accept and visual rows to Override.
Buttons select actions; Apply commits complete field replacements. Bulk Accept All (override),
Accept All (shared) and Reject All affect only rows without an explicit user choice. Shared
writes the scene value and clears the corresponding override on this target. Appearance
acceptance affects every target using that element. No extra confirmation or generation gate
is added. Closed pending reviews can be reopened; selections survive polling and close/reopen
within the mount. Reload keeps the pending review but resets uncommitted choices to defaults.

`POST /api/narrative/stories/{story}/scenes/{scene}/targets/{target}/interview-review`
delegates to `NarrativeSceneService.apply_interview`, taking `job_id` and proposal-ID/action
`choices`. It validates choices before writing selected current fields under the repository
lock. Accepted rows compare their captured old value with the current field; a stale value
returns a conflict and preserves all fields so the user can reject that proposal or rerun the
interview. Repeating a successfully applied request is harmless. Individual files use atomic writes;
multi-file updates are not a transaction. A failed write leaves the persisted review pending
for retry. Old completed interviews remain historical; newly received old-format replies become
review proposals. Superseded attempts cannot expose an applicable review.

Local overrides include Save inputs for all dirty target fields and a collapsed active-field
summary. Shared/effective visual values update after saves, polling and review application.

Completed image tiles and image reviews show a muted Earlier prompt FYI after a saved
prompt change differs from their recorded prompt. This marker persists if the text later
reverts; unsaved typing does not set it. Missing prompts show Prompt not recorded;
local crop/reuse is labeled separately. This is text comparison, not a reference, input or
render-quality check. See [ADR 0009](../DECISIONS/0009-narrative-interview-review.md).

## Restart interview

Restart interview saves current dashboard edits, clears the target's interview
conversation, supersedes pending interview proposals and starts a new interview
using current inputs and any newly entered direction. Applied edits, saved prompt,
references, candidates and image selections/locks remain intact. Historical job
snapshots remain as execution records; cleared interview jobs cannot be replayed
and their late responses cannot repopulate the conversation. Continue interview
retains history; Re-run last interview replays the latest uncleared interview.

## Assembly and reference boundaries

Final assembly can add an established scene element's available reference image as
a group layer. The image and element metadata are pinned when added; replacing a
reference requires removing and adding the layer again. Scene properties offers
subscene deletion with selected/locked image confirmation. Existing assembly
copies survive deletion of their source subscene or element.

**Use current selection** saves pending assembly edits, fetches the source target's
selected candidate, then updates the current layer object so an intervening poll
or save cannot discard the selection. It clears extraction corrections while
retaining placement; the saved layer remains pinned until explicitly changed.

Layer controls/identifiers come from the client, but filenames, metadata, and source-byte binding are server owned. Assembly modes influence prompt provenance; a prompt generated for one mode cannot silently render another. New final assemblies and older records without a saved mode default to `harmonize_composite` (Harmonize placed composite); other target kinds default to `finish_composite`. Extraction uses OpenCV/NumPy/Pillow and its own lock. Imported subscenes/backdrops retain independent snapshots; they are not live links to another target's changing candidate.

`harmonize_composite` (Harmonize placed composite) freezes the same placed image,
including extraction corrections, tolerance, scale, fit and depth. Qwen receives
only that composite; the entire dimension-validated output is retained, allowing
subject relighting, color changes, edge repair, shadows and foreground integration.
The frozen composite remains available for candidate comparison and retry; this
mode does not save finishing masks. Layout preservation is prompt guidance and can
drift. `finish_composite` instead restores original subject pixels and retains
generated changes only through its exterior edit mask. `assemble_references`
supplies original sources with text placement; extraction corrections are not sent.

Group layers have opacity from 0 (invisible) to 1 (fully opaque), defaulting to 1
for new and older layers. The placement preview and raw composite apply opacity
to the extracted alpha. Composite snapshots freeze the resulting image and layer
values. Reference assembly keeps original sources and requests opacity in the
written prompt; model compliance is approximate, and changes require Write Prompt
again. Zero-opacity groups are requested to be omitted.

## Subscene transparency

Subscenes show **Use transparent background**, checked by default, after Physical
Context. The boolean `use_transparent_background` persists with target inputs and
copies with imported subscenes. Missing fields on existing targets read as checked;
existing prompts/images and historical job snapshots are not rewritten.

Checked transparency intentionally overrides visible scenery in shared/local
Setting and other prose for interview and Write Prompt, without deleting those
inputs. Camera, perspective, subject lighting, physical relationships, required
props and supports remain relevant. The effective-context display explains the
suppression. Interviews receive the policy and must not erase shared Setting just
to obtain transparency or propose changing the checkbox. Write Prompt suppresses
visible scenery in its effective setting and appends explicit RGBA/zero-alpha
instructions, excluding painted checkerboards and opaque mattes/floors. These are
model instructions, not validation or a guarantee of actual transparent pixels.

Unchecked follows authored visual context, with no injected neutral-background
requirement. Changing the checkbox requires Write Prompt to update existing text;
Render continues sending the editable prompt exactly as entered. New text jobs
freeze the preference. A different preference, or an old job lacking the flag,
prevents automatic prompt replacement/current interview review on completion.
Existing completed history remains readable. See [ADR 0010](../DECISIONS/0010-narrative-harmonization-and-transparency.md).

The scene overview and scene-page target selector keep final assembly targets after backdrops and subscenes, even when a new target is added later. This is presentation ordering; stored target order remains unchanged.

Qwen reference sizing and prefix-cache placement are configured under
`[ComfyUI.QwenImage21]` in `config.toml`; see
[PROMPTS](PROMPTS.md) for limits and image handling. Pixel budgets are tunable
workload settings, not a prediction of VRAM fit or render duration. The metadata
records configured cache device/precision separately from ComfyUI's runtime status.

## Failure modes and extensions

Unknown record IDs, missing selected source files, stale jobs/results, occupied slots, protected images, unavailable proxy-side Codex executable, external proxy errors, invalid structured text results, and assembly-mode/provenance mismatch are relevant failure cases. Inspect persisted target job errors and text-attempt artifacts before retrying. An HTTP read can reconcile job state, so it is not necessarily a pure file read.

Add Narrative fields to model defaults, author patch/validation lists, prompt/job snapshots, result application and UI together. Keep queue protocol changes in shared infrastructure and Narrative-specific job semantics here. The retired Scene Builder staging facade has been removed; do not recreate it as a shortcut.

## Tests and design notes

[fast.spec.mjs](../../tests/e2e/fast.spec.mjs) S1 saves/reloads story, scene and element authoring; S3 runs interview proposal/review/Apply and synthesis, prepared backdrop/subscene renders, a failure/retry, source selection/locking and final assembly through persisted publication/display. The [live check](../../tests/e2e/live.spec.mjs) uses prepared prerequisites then real final-assembly synthesis/rendering. These scenarios do not exhaustively verify frozen-input rejection, protected deletion, source import or Codex restart branches. See [Testing](../Testing.md) for live opt-in and coverage approval and [DEVELOPMENT](../DEVELOPMENT.md) for results.

[Narrative approach](../../Docs-Joe/Narrative_Scene_Approach.md), [phase 1](../../Docs-Joe/Narrative_Scenes_Phase_1.md), [phase 2](../../Docs-Joe/Narrative_Scenes_Phase_2.md), and [references](../../Docs-Joe/Narrative_Scene_References.md) preserve intent and specifications; check code before treating recommendations as implemented behavior.

## Dashboard, migration and Candidates (2026-10-12)

The dashboard Stories workspace mounts the existing editor through
`mountNarrative` in [narrative.js](../../zet/web/static/narrative.js), with explicit
unmount/save, listener cancellation, polling cleanup and task-provider restoration.
Canonical URLs use `/?page=narrative&workspace=story` plus universe/story/scene/target
IDs. `/narrative` redirects for existing links and approved scenarios. Story navigation
contains Stories, Candidates and Zines; migration provenance maps old story/scene links.

The story detail page presents scenes in the persisted `scene_ids` order. Move earlier/later
updates that exact membership through the story PATCH endpoint. Scene cards show the selected
final assembly via the finished-image endpoint when one exists; the overview and detail page
share the same selection rule.

Scene defaults include service-owned `legacy_image`, `source_provenance`, and
`migration`; elements optionally use `reference_key` instead of `asset_id`. Scene
and target serializers resolve current logical references; stale/archived/missing
bindings show issues and cannot supply render references. Submitted jobs still freeze
resolved IDs, ordered files and bytes. [NarrativeSceneService](../../zet/services/narrative_scene_service.py)
updates only the changed consumer's recorded entity usages on reference changes. Legacy image assets survive scene deletion.

[NarrativeMigrationService](../../zet/services/narrative_migration_service.py) and its
[CLI](../../zet/scripts/migrate_narrative_scenes.py) consume the reviewed
[manifest](../../Config/Legacy_Narrative_Migration.json). Preparation/dry-run do not
write creative data. Apply/resume are offline, back up the destination, journal stable
IDs and preserve existing/edited destinations. Verification checks counts, order,
required targets, membership and image checksums. The image reviews seed prose staging,
not measured geometry or a functioning pipeline. Targets start without jobs, prompts,
selections, candidates or assembly layers. Full legacy scene documents/Markdown and
story settings remain in provenance. See the [archive guide](../../Archive/scene-builder/README.md)
for backup and rollback boundaries.

[SceneCandidateSourceService](../../zet/services/scene_candidate_source_service.py)
parses existing read-only Adventure Log Markdown. [NarrativeCandidateImportService](../../zet/services/narrative_candidate_import_service.py)
creates resumable stubs with provenance, exact visible participants, backdrop/subject/
assembly inputs and unresolved-reference notes. `/api/narrative/candidate-sources`
and `/api/narrative/candidates` own listing/import/passed/review actions. Default story
slugs resolve through migrated provenance. Passed/import reservations are universe-local.
Repeated imports open existing destinations; all three celestial-rift associations
remain distinct. Source review compares recorded/incoming briefs; acknowledgement
changes only provenance, preserving authored fields and target images.

### Portable storyboard import

`NarrativeStoryboardImportService` previews and imports version 1 JSON storyboard
files through `/api/narrative/storyboards/{preview,import}`. The Narrative Scenes
overview provides the file review and import action. Ordered scenes become
universe-local Narrative records with a backdrop, one target for each interaction
group, and final assembly staging instructions. Element reference images remain
unassigned and are called out for review. Import does not create prompts, jobs,
images, locks, or assembly layers. Identical source bytes reopen their story;
changed bytes create a separate story. Receipts and source copies live under
`_state/NarrativeStoryboards/`. An interrupted import resumes deterministic
scene, element, and target records; edits to an incomplete destination stop the
retry for review. The reusable authoring skill and format reference are in
`Config/LLM_Skills/scene-storyboard/`.

Selected final assemblies feed discovery, story summaries and zines through
`finished_sources`; `NARRATIVE` image tags bind an explicit candidate. Legacy images
are separately labeled and never count as newly completed assemblies.

Zine Maker keeps the saved source tag editable while offering a finished-scene
thumbnail picker for each cover/page slot. The page and spread groups report
assigned counts, the five required scenes are validated beside their fields, and
print output opens in the shared zoomable full-screen viewer. Partial page fills
remain possible as drafts; creating a print layout requires the front/back covers
and pages 1, 3 and 5.

## Universe-style adoption (2026-10-14)

Scene `use_universe_style` defaults true on creation; records missing the flag normalize false to preserve their saved style. Legacy scene migration also explicitly retains its authored style. The scene editor retains saved custom style and displays the universe alternative. When enabled, current universe style supplies inherited style; a nonblank target override replaces it. Target detail reports the effective source and universe style snapshot. Applying an interview style proposal to Shared explicitly chooses that custom scene style and disables universe inheritance.

Synthesis, including composite harmonization, receives the effective style. Job detail/provenance freeze that source and text; retries reuse frozen inputs. A Render job attributes style to its saved prompt provenance, rather than claiming to adopt newer settings. Write Prompt is required to adopt subsequent style changes. Rendering does not silently rewrite existing prompts. See [ADR 0012](../DECISIONS/0012-universe-style-and-reconstruction.md). Existing S1/S3 and disposable compatibility/override checks passed; live artistic fidelity is unverified.

Shared transport, receipts, foreground/background collection and model selection are owned by [Shared AI jobs](AI_JOBS.md).

## Interrupted submission recovery (2026-10-17)
Text request/schema intent is saved before publication. SUBMITTING jobs reattach to existing transport or resume publication using saved request/candidate identity; replacement execution stays behind the common logical AI job interface. Storage exceptions suspend work instead of becoming permanent provider/content errors. See [storage recovery](STORAGE_RECOVERY.md).

NarrativeRepository routes writes through incremental usage tracking, including
reference-bearing job snapshots; unchanged reference sets avoid derived writes.
Pending observations retry without invalidating committed authoring. Image
availability follows [ADR 0023](../DECISIONS/0023-streamlined-image-integrity.md);
required missing references fail only their dependent operation. Confirmed deletion
may leave authored references unresolved; it does not silently remove them.

## Prompt-writing role (2026-10-22)

Interview and prompt writing are separate model roles, preserving explicit per-target choices. Synthesis receives repo-managed Qwen guidance selected from planned downstream generation/edit/composite intent while keeping the existing scene/rendering response fields and deterministic reference binding. [LLM roles](LLM_ROLES.md) owns model inheritance, skill adapters and frozen request provenance.

## Manual scene text (2026-10-29)

Final assemblies have Scene text authoring and a full-viewport placement editor. Add/reorder entries, use restricted bold/italic markup, choose no tail or a straight tail, draw boxes and move/resize them. Tail tips stay in image space while the attachment can move around the bubble. Font size, padding, outline and tail width scale by the square root of actual image pixel count relative to the packaged 896x1184 draft preview backdrop. The shared universe/story style dialog previews against that backdrop; its sample bubble fits the sample text. Shrink box minimizes a candidate box while preserving its current wrapping. Overflow prevents confirmation. Full screen is optional; the viewport editor remains available without browser fullscreen.

The placement editor also exposes percentage-based left, top, width and height fields, so a box can be created, moved or resized without dragging. Scene tail and animation transition choices use labeled radio groups. Animation zoom targets can be clicked, nudged with arrow keys or set with percentage fields. These controls remain inside the editor's scrollable side panel at landscape tablet height; confirmed lettering and saved animation data contracts are unchanged.

In an empty raw placement editor, typing text, choosing a tail or dragging on the image creates the first entry automatically. Add scene text creates subsequent entries. Text typed before placement is saved with the entry even if no box has been drawn yet.

`NarrativeSceneTextService` owns revision-fenced drafts, candidate placements, preview and confirmation. `scene_text_render_service` uses Pillow for both previews and final PNGs. `scene_text_style_service` resolves universe settings and field-level story overrides; scenes/targets cannot override appearance. Installed approved font families must have all four faces. Universe Settings and the story editor expose style controls and previews.

Raw placement seeds freeze with assembly snapshots but never enter AI image inputs. Candidate placement changes are independent. Confirm and select validates current text/style/source identity and saves a new finished PNG before atomically changing the target's pointer/selection. Original artwork remains unchanged. Locked candidates require unlock to replace lettering; direct select/lock cannot bypass confirmation. Draft edits retain the preceding finished output and show pending changes.

The target `/scene-text` GET and `/scene-text/{save,preview,confirm}` POST actions take an optional candidate ID. `/candidates/{candidate}/image` retains artwork; `/finished-image` resolves the latest confirmed PNG, falling back to artwork for records with no confirmed revision. Story thumbnails, discovery, NARRATIVE references and zines use finished images. A missing confirmed PNG is an explicit error. Candidate deletion removes its owned lettering directory under the existing protection check.

Disposable checks cover persistence, stale confirmation, formatting/shapes/overflow, original-byte preservation, a Chromium placement/confirmation/lock journey, keyboard resizing, viewport fitting and fullscreen exit. Physical touch/pen devices and browser-fullscreen denial remain unverified. See ADR 0037.

### Finished scene-text editing
The primary Scene text action edits the selected rendered candidate; raw-composite drafts remain separate. Candidate drafts accept optional shared entries plus candidate placements in one revision-fenced save. Save and close (including Escape) saves the draft and confirms a new finished PNG; validation failures keep the editor open and retain the preceding finished output. Save draft does not publish lettering. Unlock permits re-editing over the original artwork, never over a lettered PNG. Review has a clean-image toggle; finished revision URLs refresh thumbnails.

## Backdrop linking and exact crops (2026-10-29)

Backdrops pin source bytes separately from `backdrop_link_mode`: `unmodified` reuses bytes locally, `reference` supplies the pinned full image or crop, and `regenerate` excludes source images and adaptation instructions. Copy-current/generation actions explicitly replace inputs and install local visual overrides; subsequent authoring uses normal scene/interview behavior. New backdrop links do not automatically seed inputs. Imported subscenes retain their independent-copy behavior.

**Detach and start fresh** confirms removal of the source pin and resets target authoring, element bindings, visual overrides, crop/adaptation, editable prompt, model overrides and interview state to new-backdrop defaults. The target keeps its identity, title and dimensions and inherits shared scene context. Generated images, frozen production records, selections, locks and publication bindings remain intact; image deletion is a separate action. Pending text results cannot restore discarded inputs. Already submitted image jobs retain their frozen inputs. Source snapshot files remain available to historical production records.

Backdrop source also accepts an Image Inventory selection through the shared
picker, with search and thumbnail requests bound to the Narrative workspace's
universe. Scene-element imports also use the common scoped Inventory client;
the reference still changes only on Save element. Missing or conflicting HTTP
context is rejected under [ADR 0066](../DECISIONS/0066-explicit-inventory-universe.md). `NarrativeReferenceService` resolves the asset in the current universe
and pins an independent byte copy and its saved prompt. Inventory sources have
no scene authoring inputs to copy; Refresh Inventory source explicitly replaces
the pin. When the same Inventory asset is also a target element, reference-mode
render and prompt bindings supply it once as the backdrop source, preserving
the crop instead of also attaching the full original through that element.

Enabling Crop fits the initial region to the scene ratio. Fit backdrop ratio
resets that fit; Zoom to backdrop ratio changes its size around the current
center, and dragging repositions it within the source. Corner resizing preserves
the current crop ratio; numeric source-pixel fields remain available for exact
regions. Preview crop and Use Unmodified Crop use the existing local crop path,
without an AI request or rescaling the source pixels.

Reference crops use integer source-pixel x/y/width/height after EXIF orientation. Preview, local reuse and generated attachments share the same lossless crop. Output dimensions never resize the rectangle. Changing source dimensions resets the crop to the full source; same-sized refreshes retain it. Apply operation writes a fresh prompt and generates one candidate. Generated edits can reinterpret pixels. Expand toward appears only for Expand.

Jobs freeze prepared crop bytes in the existing ordered reference snapshots. Retries retain those bytes. Mode/crop changes fence current prompt/interview application; historical candidates remain unchanged.

Cropped prompt/interview requests omit the original source prompt and source authoring/generation prose: those describe the full image and can reintroduce excluded objects. Text writers receive crop metadata and change instructions, with explicit direction to avoid inventing visible crop content. Render bindings identify the supplied image as the selected crop. Uncropped references retain historical source context. This improves instruction consistency; it does not enforce generated pixels.


## Environmental universe style (2026-10-30)

Scene and target style controls select canonical/environmental; targets can inherit shared direction. New backdrops explicitly select environmental. Missing scene variants resolve to canonical, including legacy records with empty values. Changing style affects newly authored prompts; saved render prompts retain their text.

## Final assembly output canvas (2026-10-30)

The placement editor uses the saved final assembly dimensions. The active layer can be moved and resized; backdrop Cover and Contain presets can be changed to manual placement. Manual backdrop and group coordinates are normalized to the output canvas. Uncovered regions are black. Composite snapshots freeze placement, and reference-assembly prompts receive manual backdrop coordinates. Existing snapshots remain unchanged.

### Initial canvas dimensions

New scenes default to **4:3**. `narrative_canvas_service.canvas_dimensions` retains
legacy initial target dimensions and compatibility behavior. Standard ratios use
[Qwen Image 2.1's recommended presets](https://github.com/QwenLM/Qwen-Image-2.1#supported-aspect-ratios):
4:3 is 2400 × 1792, 1:1 is 2048 × 2048, and 16:9 is 2752 × 1536.
Other ratios aim for 2048² pixels, round each side to the nearest multiple of 32,
and reduce area when needed to fit the existing 256–4096 dimension limits.
Ratios must be positive width:height values between 1:16 and 16:1.

Saved subscenes edit a persistent canvas size aspect ratio, initialized from the
destination scene canvas, including imported subscenes. Backdrops and final
assemblies inherit the current scene ratio for each new render. Draft and Final
pixel dimensions come from the shared image sizing policy; raw assembly
composite previews use Draft sizing while rendered snapshots use the request's
quality. Existing subscenes without a saved ratio
display the scene ratio when their saved dimensions match its former canvas size,
or their saved width:height otherwise. Existing images and frozen failed-job
retries keep their dimensions. Linked backdrop local reuse retains source/crop
bytes. Older scenes missing `canvas` continue to read as 16:9.

Narrative finished-source discovery uses the one selected assembly image, in
either quality.

A target's **Delete all Draft images** action confirms once, fences matching
active render jobs, and removes its Draft candidates, selection or lock, and
lettering artifacts. Final candidates and independent Inventory copies remain.

## Animation soundtrack (2026-12-01)

The Animation workspace accepts one FLAC, MP3 or PCM WAV soundtrack up to 50 MiB.
FLAC is recommended; uploaded audio retains its original bytes and content hash.
Native FLAC admission checks STREAMINFO, metadata bounds and an initial frame
header without requiring FFmpeg for uploads. Full frame decoding remains with
the browser and export tools. Preview, waveform/lyric timing, and downloaded HTML
use the original FLAC. MP4 delivery retains AAC audio.
Upload/replace saves pending shot edits first; Remove detaches the track. Volume
is saved with animation settings. Audio and visual durations and their difference
are displayed after media metadata loads. Audio starts at zero.

`StoryAnimationAudioService` pins bytes inside the animation and fences changes by
revision. Explicit upload/replacement/removal commits the attachment first, then
deletes obsolete canonical animation-owned audio files and prunes their metadata.
Failed deletions retain metadata for retry on the next explicit soundtrack action
and return a workspace warning. Reads never perform cleanup; historical lyric
audio IDs preserve timing provenance without retaining old audio bytes.
Ordinary reads return metadata; the scoped soundtrack GET uses
`Cache-Control: no-store`, accepts a current `asset_id` and rejects stale IDs. Lyrics, waveform
and duration probes share that asset-keyed URL, so replacement takes effect
without a page reload. Old probes are disposed on rerender and workspace exit.
The animation service owns export resolution. Preview and Download HTML embed the same pinned
track and use the same player. Playback follows audio time, including buffering;
a short track continues into a silent visual tail. In Duration mode a long track
stops at the visual endpoint; Transition sync preserves it with the black tail
described below. Pause, seek, restart, speed, loop and hidden-tab pause apply
to both. Decode/play failures appear in the player. Version-2 silent files remain
supported without migration on read. HTML resolution and MP4 input copying hold
the repository lock while capturing audio; running exports use private copies.
See [ADR 0058](../DECISIONS/0058-animation-soundtrack.md) and its
[replacement follow-up](../DECISIONS/0071-soundtrack-replacement-lifetime.md).

Validation: the existing animation E2E and disposable isolated soundtrack
transport/workspace checks passed. Generated-WAV standalone Chromium checks
covered clock agreement and playback controls. Real soundtrack alignment, actual
MP3 decoding and physical-device playback remain unverified. See the
[completed plan](../../plans/completed/animation-audio.md).

Replacement follow-up (2026-12-05): the existing animation E2E and a disposable
browser/API check passed together (2 tests, 9.9 seconds). Generated MP3-to-FLAC
replacement verified immediate Lyrics media/waveform switching, exact stored and
HTML audio bytes, no-store/range transport, stale-ID rejection and removal of old
copies. Private failure checks verified stale/invalid upload preservation,
commit-failure preservation of the current track, cleanup warnings/retry, path
confinement, lyric provenance and independent MP4 input copies. No permanent
scenario, live rendering, production-library write or deployment was performed.
See the [replacement plan](../../plans/completed/soundtrack-replacement.md).

## Full-screen preparation editors

Backdrop crops and final assembly placement open through Edit in a viewport dialog. Preparation retains saved previews and assembly source membership, candidate selection, and roles. The active layer controls show depth, opacity, and visibility together; More controls exposes geometry and extraction settings. Hidden layers stay selectable. Save commits edits and refreshes the inline preparation preview; Cancel and Escape discard the session, including mask edits. Editor changes do not autosave. Raw composite download is removed; inline and historical candidate previews remain available.

The saved composite in preparation is an aspect-preserving thumbnail bounded to
240 by 180 CSS pixels and the available width. Its source artifact retains full
Draft resolution. The editor keeps its large canvas, fitting both stage dimensions
without stretching on narrow screens; its layer controls wrap above the canvas.
Issue #94 acceptance used disposable geometry/snapshot replay and browser checks
for manual backdrop/group placement, black uncovered areas, Save/reload, desktop
and narrow layouts, and landscape/portrait thumbnails. Joe's final acceptance and
deployment remain separate from those isolated checks.

New final assemblies include existing subscenes with selected or locked completed images once. Later subscenes require manual addition. For new work, a subscene layer is skipped while its source has neither a selected nor locked image. Its pinned bytes and placement remain saved, and become eligible again if the source regains a selection. New previews, prompt source groups, and snapshots use the same eligibility. Retrying submitted jobs and selecting or locking completed images retain frozen production inputs. See the source-eligibility ADR.

## Animation lyrics (2026-12-02)

The lyric timer shows a whole-song waveform overview and a zoomable detail view.
Use the overview, Earlier/Later and Zoom controls to navigate; click in
the detail waveform to seek. Drag empty detail waveform areas to pan without changing playback or saved marks. Drag a labeled lyric or End marker to adjust its
time without crossing neighboring marks. Marker captions share the top edge and their lines span the full detail height. Playback pauses for marker editing. Set
selected mark here records the selected step at a paused playback position.
Numeric Saved seconds fields remain available, and a green check beside the
lyric indicates a recorded time. Clear marks from Next, Reset all marks, and
Undo retain their existing draft behavior and immediately update the markers.
Waveform loading failure keeps native playback and numeric editing available.

Lyric editor layout: small bold sidebar marker captions sit between the marked check and lyric button. Position and its compact seconds input share a row with playback controls. Save lyrics shows Saving lyrics... beside the button until persistence settles and prevents duplicate submissions; failures retain the draft and allow retry.


The Animation workspace's Lyrics dialog accepts one phrase per line and blank
lines between verses under Paste or edit lyrics. Apply text, then use Right Arrow
to play the attached soundtrack. Space records the Next line's start, pauses,
and advances Next. At `Next: <end verse>`, resume and press Space after the last
sung word. Left Arrow rewinds three seconds (clamped at zero) and plays from
either a paused or playing state without changing Next. Shortcuts work on audio
controls and buttons; editable text and number fields keep their normal keys.

The desktop dialog keeps a scrolling lyrics list on the left and a prominent
Next display beside playback controls. The current row stays near the middle;
timestamps and completion cues distinguish recorded marks. Click a lyric line
to restart only after its preceding lyric line is marked. Selection pauses and
seeks to the preceding line's mark; the first line seeks to zero. The clicked line's saved marker is centered in the zoom window, limited by audio bounds. Existing marks
remain until replaced individually. Conflicting replacement times identify the
neighboring saved times and leave the old mark and Next intact. If old times are
wrong, Clear marks from Next clears that step and every later line/verse-end mark;
Reset all marks clears every timestamp and restarts at the first line. Both pause
and seek back for retiming, preserve lyric text, and change only the local draft
until Save lyrics. Undo last change restores the marks and Next. Timing corrections
contains Shift times; timestamp fields also allow repairs. Space while paused
gives playback guidance.

The player position shows minutes, seconds and milliseconds plus total seconds.
Left-hand fields are saved timestamps, not the current playhead: their labels show
the same minutes/seconds format while the editable values remain total seconds.
For example, 85.202 saved seconds is 1:25.202. Playback and seeking do not change
these saved marks until a new mark is recorded.

Show lyrics enables playback; incomplete enabled timing blocks preview/export
with a verse/line message, while drafts can still save. Apply edited text before
saving. Saving after a soundtrack replacement adopts that track for timing.

The version-4 global track is independent of scene order and camera motion.
The compiler draws a bottom strip after scene composition, using the existing
player clock. Fitting lines remain centered and still. Overflowing lines scroll
only their excess width between the line start and the next start in that verse,
or the saved verse end for its last line. After an instrumental, a 300 ms fade
finishes at the next verse start; a time-zero start appears immediately.
Verse gaps under one second hold the outgoing line until replacement. Longer
gaps fade out over up to 250 ms and leave the middle empty. The background fades
with the text. Final fades are clipped to the visual endpoint. Seeking and resize
evaluate the same time-based state without accumulating movement.
Individual pauses within a verse cannot be inferred from the existing marks.
Extremely long phrases with short intervals can still scroll quickly; split and
retime them in the existing dialog if needed. Previously downloaded HTML needs
a fresh export to receive the new player.
Existing lettering is retained and may share the bottom area. Visual duration
still clips lyrics; the dialog flags marks beyond that endpoint. Transition sync
may extend audio playback over black after the visuals end, as described below.

`story_animation_lyrics.py` validates drafts and complete tracks;
`animation_lyrics.js` owns the timing dialog and media lifecycle. The existing
animation PUT and HTML routes remain the persistence/export boundary. See
[ADR 0061](../DECISIONS/0061-animation-lyrics.md) for storage and
[ADR 0068](../DECISIONS/0068-adaptive-animation-lyrics.md) for display policy.

## Story continuity (issue 182)

`NarrativeContinuityService` owns optional version-1 story continuity in the
existing `story.json` record. Participants may explicitly select established
fields from reusable studies and bind to scene-local elements. Anchored rows
separate accepted state, unresolved facts, notes and constraints. `scene_ids`
remains the sole ordering source. Legacy records are not rewritten.

The service validates writes and resolves bounded read-only snapshots for story
discussion, scene planning and assigned target authoring. Target requests receive
only accepted, visible rows for participants bound to assigned elements. The
existing target request builder retains the local visual and reference contract.
Ask accepts an explicit story offer, and continuity-scoped requests start a new
provider conversation segment so older broader turns are not automatically
replayed into narrower context. Review digests acknowledge scene order and
authored scene assumptions. Model quality and semantic spoiler detection are not
established by these structural boundaries.

Ask labels describe the supplied source: **Saved values** uses the last saved
values in the selected scene or target workspace; **Editor snapshot** uses its
current unsaved editor values; **Selected narrative study** includes only the
established fields selected for that study; and **Narrative story continuity**
is an author-level view of the whole story, including later scenes and restricted
facts. Story continuity is not spoiler-safe for a scene or target. The preview
shows the exact context; a scene or target check must use that workspace's own
context option. Ask context does not include reference pixels.

## Animation transition sync (2026-12-04)

The animation timing selector above the scene list offers Duration and Transition sync. Enabling sync assigns distinct lyric markers, including phrase starts and marked `<end verse>` entries, in chronological order using the closest valid overall assignment to the current transition completion times. It preserves total length and the opening/closing duration controls. A failed initial assignment leaves the saved animation unchanged. Each internal transition has a lyric marker selector with verse/line context and seconds; save to resolve changed selections. Scene durations are derived in sync mode. Verse-end anchors follow the end time of the verse containing their final line ID; replacing or removing that final line requires selecting another marker.

Transitions finish on their selected marks. A one-second dissolve anchored at 30 seconds runs from 29 to 30 seconds. Timed cuts retain their outgoing-frame hold and switch scenes at the mark. Camera and text tracks scale proportionally with scene durations. Invalid later edits save as drafts with boundary diagnostics, but preview and new exports fail until repaired. Returning to Duration retains usable timing, using the stored duration baseline when associations are broken.

`StoryAnimationService` owns revision-fenced conversion and persistence; `story_animation_timing.py` owns matching, materialization, diagnostics and fallback. Anchors stay with positional transitions on reorder. Existing Show lyrics and soundtrack policies remain applicable. See [ADR 0070](../DECISIONS/0070-lyric-transition-sync.md).

With an attached soundtrack, Transition sync appends pure black after the final
transition. Preview, new HTML exports and MP4 run until the longer of the visual
endpoint or decoded soundtrack duration, plus a fixed 500 ms safety margin.
Artwork and lyrics stop at the visual endpoint; authored durations and anchors
are unchanged. MP4 waits for soundtrack metadata, uses the player's extended
duration and rounds its frame count upward. Export progress adopts that count.
The saved/API duration remains the visual duration. Refresh the preview or export
again to receive this behavior; existing downloaded files are unchanged.


## Scene zoom preview

Animation cards place start/end zoom and Zoom target below duration. Each card shows stationary Start and End artwork crops side by side, without lettering, boundary transitions, soundtrack, or global lyrics. Crops use current unsaved card edits and the production camera geometry at time zero and scene duration, preserving the animation aspect ratio. The source thumbnail and full-animation Preview remain available. Refresh, Replace, and Remove share one row; Add Scene After follows Move down and opens a picker limited to locked sources from the story.

`StoryAnimationService.scene_preview` validates the revision and pinned source binding, then compiles a temporary single-shot timeline. The POST shot preview request uses `mode: "endpoints"` and `compile_html(endpoint_preview=True)` for stationary artwork crops. This mode also accepts a new unsaved shot backed by an asset already pinned to this animation; saved shot IDs must retain their saved source binding. The legacy scene player request remains supported. Endpoint rendering does not save edits or require complete lyric anchors. The browser debounces edits and discards stale crop responses; iframe height messages are matched to their source window.

`StoryAnimationService.bind` accepts an optional revision-fenced draft spec and insertion index. It pins the source, returns a draft with a new 8000 ms scene and Cut/0 ms transition before it, and runs domain timing diagnostics without saving the draft timeline. Append and Add Scene After share this path. Existing later transitions, lyric anchors, and the closing transition remain intact. In Transition sync mode the new internal boundary has no anchor and immediately displays the existing missing-marker error; Save preserves the invalid draft for manual repair.

## MP4 performance and downtime scheduling (2026-12-05)

The export worker samples the shared canvas at fixed 30 fps times, captures lossless
PNG with Chromium's speed option, and streams ordered frames to FFmpeg with
backpressure. No frame directory is created. Video and soundtrack options remain
unchanged; full output decoding, attempt identity and atomic replacement remain.
The encoder uses below-normal scheduling priority where supported.

Export MP4 now and Export MP4 in downtime share replacement confirmation. Downtime
exports use the latest saved revision when admitted, then freeze inputs for that
run. Unsaved edits are excluded. Waiting work survives restart and can be cancelled
from the animation or Downtime Rendering Tools list. Invalid saved drafts show a
blocker; changing the stored MP4 requires renewed replacement consent.

The dashboard server must remain running; the browser can close. The existing
AI_Proxy idle threshold controls admission, rather than keyboard activity or a
clock schedule. One MP4 runs at a time within the web runtime. New AI activity
prevents subsequent admissions and does not pause a running export. Failed or
interrupted attempts require explicit retry. See [ADR 0072](../DECISIONS/0072-animation-export-performance-scheduling.md).
## Study assistance (issue #181)

NarrativeStudyService remains the manual study authority. The focused assistance service uses the registered `narrative_study` role and shared AIWorkflowService/AIJobService continuation. It prepares and saves a bounded full request envelope before activating a turn; resume and Retry use the captured model, instructions, prompt, schema and options. Session revisions fence interview actions separately from the creative study revision. Questions and answer history remain evidence, not canon. Failures are visible and Retry creates a new attempt identity.

Interviews ask questions or return complete established-field proposals. Only explicit selected Apply mutates accepted prose; session proposals, dispositions and receipts stay in optional assistance state. Apply checks universe, captured study revision, session, attempt and operation receipt in one atomic study record write. Any authored study-field or metadata change stales an active review. Cancellation and supersede target only the owning session and attempt, and publication admission is rechecked under the study lock.

Ask receives only an explicit saved-study projection with selected established fields and revision. Scene binding does not attach study prose automatically. The study-edit and study-consultation profiles share study-development expertise while preserving separate mutation/read-only contracts. See [ADR 0083](../DECISIONS/0083-reviewed-study-assistance.md).

## Story wizard drafts (issue #183)

`NarrativeStoryWizardRepository` stores resumable, universe-bound drafts under
`NarrativeStoryWizards/<id>/`. `NarrativeStoryWizardService` owns revision-checked
edits, bounded AI sequence/scene proposals through `AIWorkflowService`, explicit
proposal acceptance/rejection, selected study/continuity previews, validation,
and deterministic version-1 export. Model attempts preserve their prepared
envelope and result outside the accepted draft. Scene planning uses M5 continuity
only for an explicitly mapped saved source scene; wizard-local keys never stand
in for Narrative IDs. A focused scene request excludes broad story discussion.

Story Telling opens the Story Wizards collection and its dedicated editors.
Use Active, Archived, Deleted and Published views to find drafts and their
published stories. Scene development can link an element to a study already
selected in Cast and context; publication review edits the same scene/element
mapping. Preview returns per-scene completeness findings with section targets,
while malformed session data remains a structural validation error. Narrative
study detail reads carry the explicit universe query required by the scoped
study API. Use a typed outline and development form. Review questions and individual
proposal changes in the corresponding outline or scene. Preview calls the
existing storyboard importer preview. Download contains only portable visual
authoring. Study and continuity provenance stay in saved authoring records.
Publication is a separate action described below. The initial session and
export contract is recorded in [ADR 0084](../DECISIONS/0084-resumable-storyboard-wizard.md).
Follow the [completed implementation plan](../../plans/completed/issue-183-story-wizard.md)
for review and validation limits.

## Publish a story wizard draft (issue 184)

`NarrativeStoryWizardService` validates and freezes a complete accepted draft; `NarrativeStoryboardImportService` materializes it with session-specific identity and a receipt under `_state/NarrativeStoryboards/`. Portable file imports retain raw-byte digest identity. The wizard API exposes publication preview, apply, status and keep-partial actions. Completed publication reopens the ordinary story; the wizard UI links to it. Creation writes image-free authoring records and applies only explicit, server-validated element Inventory/study mappings. Explicit participant, scene binding and fact continuity maps are translated from wizard-local keys and saved through `NarrativeContinuityService`. It does not dispatch prompts, jobs or image actions. See [ADR 0085](../DECISIONS/0085-wizard-story-publication.md) and [the operator guide](../STORY_WIZARD_GUIDE.md).

Review evidence includes selected image byte checksums, selected asset catalog-record digests, logical-reference resolution, study revisions/content digests and selected continuity study projections. Publication revalidates sources for bindings that have not yet been applied; completed binding operations resume from their receipt even if a source later changes. Importer story/scene/target record writes also carry expected JSON digests in the shared receipt; the source catalog's global revision is not captured.

Before saving a publication review, typed continuity is translated to its reserved destination identities and validated with `NarrativeContinuityService` against a virtual map of the planned scene elements. Apply uses the same translation helper and validator. Recovery rejects missing records or memberships whose creation was already acknowledged, before writing further records.

## Scoped revisions of existing stories (issue 185)

`NarrativeRevisionService` prepares bounded story, scene or subscene proposals
against captured IDs and saved authoring fields. `/api/narrative/stories/{story}/revisions`
and `narrative_revision.js` expose saved sessions, questions, group review,
selected-effect preview, apply and recovery from the ordinary story page. The
AI can propose allowlisted field updates, ordered scene creation, image-free
element/subscene creation, and validated story continuity facts. It cannot
write Narrative files, choose arbitrary record paths, alter assemblies, or
select or infer persistent source identities. The review UI can explicitly
choose an existing Inventory image, logical reference, or reusable study for an
element operation. Those choices are resolved by the current Inventory and
study owners and revalidated before Apply. New elements may remain unbound.

`NarrativeRevisionRepository` retains immutable attempts and `apply.json`
receipts under `_state/NarrativeRevisions/<story>/<revision>/`. Apply reserves
the story only while work is incomplete. `NarrativeRepository` serializes the
reservation check with every write/delete; its revision-specific read avoids
target journal recovery during preview. Selected scalar fields merge into
fresh records, child files precede membership, and deterministic IDs make
Resume idempotent. A missing marker with an applying receipt remains visible
and fenced. Keep applied work requires a completed dependency-group boundary.
See [ADR 0087](../DECISIONS/0087-reviewed-narrative-revisions.md).

Preview reports directly changed targets, targets affected by inherited scene
visuals or assigned element appearance, continuity review scenes, explicit
element binding effects, and whether new work needs prompt review. It does not
scan candidate images. Existing
candidate prompts, captured render inputs, selected/locked IDs and image bytes
are not part of revision writes. This preserves their completed production
record while new work is prepared against current authoring.

If the wizard pointer is durable but the importer receipt is absent, status is `reserved` and the UI offers resume to reconcile that write window. Keep-partial requires a materialized story and is idempotent after it reaches the terminal state.

## Dedicated Narrative authoring pages

Story Telling opens dedicated list and editor pages for Narrative Studies and
Story Wizards. Existing wizard bookmarks still resolve. Published records are
listed separately by their story link, while Archived and Deleted retain their
lifecycle views. Wizard sessions read
versions 1 and 2, with version 2 owning draft state, deleted scenes, approved
study fields and pending turns keyed by scope. The wizard publishes through the
existing receipt and review service and exports the same visual storyboard
format. See the [author guide](../STORY_WIZARD_GUIDE.md) for The Last Ferry.

Draft previews and new authoring requests use approved study values. Published
stories have independent approvals, including field-by-field updates for their
lifetime. Scoped continuity still controls temporal and participant visibility.
See [ADR 0088](../DECISIONS/0088-narrative-authoring-state.md).
