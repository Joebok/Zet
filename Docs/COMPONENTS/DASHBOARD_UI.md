# Dashboard presentation and image input

## Identity Key editor (issue 195, 2026-12-09)

`image_crop_editor.js` owns image-relative draw/move/free-resize interactions,
integer coordinate fields and alpha-preserving local preview. `zet.js` owns the
Identity Key draft, scoped asynchronous loading, dirty navigation, Save/Update,
and read-only publication state. Saved-source editor data comes through
`/api/identity-keys/{id}/editor`; domain rules remain in `IdentityKeyService`.
New selections stage immediately. Controls freeze while loading/saving so late
responses cannot overwrite new edits; disposed image handlers cannot affect a
replacement source. Entry and tab return refresh compact lists without a timer,
preserving an open draft. Compact layouts show the active editor before the list;
the editor uses page scrolling rather than a clipped nested review panel.

Save/Update persists the named private crop. Lock publishes it to Inventory;
Unlock enables editing. See [Local Characters](LOCAL_CHARACTERS.md) for workflow
and [Data Model](../DATA_MODEL.md#identity-key-source-modes) for saved geometry.

## Shared presentation and image input

At compact widths, context selectors fill their allocated header columns without
the desktop 260px cap. Desktop sizing remains capped. This keeps long Story and
Scene names visible at the 1133x610 landscape review size.

Inventory pickers require the owning workspace's universe. Shared image inputs
pass it to the picker; `inventory_client.js` retains it through image reads and
imports. Dialogs and bridge callbacks check their captured owner before applying
results. See [Library](LIBRARY.md#explicit-inventory-universe) and
[ADR 0066](../DECISIONS/0066-explicit-inventory-universe.md).

Inventory detail (2026-12-02): name, preferred reference key, Tags, and Save share
the initial editing area with a compact image preview. Prompt/identity,
notes/status, and references/usage use disclosures. On narrow screens the primary
fields precede the image. The detail view hides organizer navigation until Back
to search. Manual entity/set/facet controls and the Minor Character handoff are
removed; stored relationships and workspace source pickers remain available.

Replace image exposes labeled Browse/Paste controls using `ZetImageInput` with
`textControls`. `image-card-text-control` also keeps Edit in Image Generation,
Archive readable through shared button decoration. Generated Inventory actions
use explicit compact content: a plus followed by the Inventory SVG for Add, and
the Inventory SVG followed by Replace. Both card and review actions retain full
accessible names and tooltips. `ZetImageInventoryPicker.reviewReplacement` presents the current and
new images, retained name/key, explicit confirmation, and refresh/retry feedback.
Its replacement picker mode uses paged entity Inventory search; default picker
behavior remains available to Narrative and other image inputs. Image Generation
offers Add to Inventory and Replace Inventory image separately for every
completed result, then reports success locally with Open Inventory image.
[Library](LIBRARY.md#inventory-replacement-and-detail-editing) owns the commit and
protection rules.

Character batch navigation compatibility (2026-12-02): the shell translates
`local-body-reference`, `local-head-image-edit`, `local-character-assembly` and
`local-costume-dressing` links into the current Character Asset Container,
preserving pipeline, view and costume scope. The old batch controller and its
script load were removed; remaining legacy markup is retained pending a separate
consumer inventory. Current container lifecycle owns polling and disposal.

Compare presents independent universe, character, phase and pipeline/costume
selectors. Paired locked images share local view navigation; image bytes remain
cached in memory only while the page is open.

The [Candidate Board specification](CANDIDATE_BOARD.md) defines the shared UI
standard for Render Controls, candidate cards, and review. This page records
implementation details.

## Downtime rendering controls

The Config page controls whether image Downtime Fill runs, its idle wait, and the
quality requested. The image fill switch defaults off and does not disable the
separate scheduled video exports. To-do board reminders follow the selected
quality threshold. Supported Character, Minor Character and Narrative board
reminders offer Luna Review. Image Generation reminders link to their workspace.

The Tools page offers **Downtime Now**, **Turn All Off**, and Refresh. Actions
apply to the listed image-board snapshot and captured universe visibility;
scheduled MP4 exports retain their separate cancellation controls. Downtime Now
is enabled only when the server can project image admission and the current
allowance fits an image. A ready-now projection is eligible even without a future
timestamp. The server rechecks status under the coordinator lease.

Page mutations disable all page action buttons while pending. Progress and
results appear beside the controls and survive the subsequent list refresh.
Changing universe visibility or leaving the page invalidates stale feedback;
the request itself can still complete. Entry, tab return, explicit refresh and
action completion refresh the list without a new timer or automatic replay.

Turn All Off preserves replacement enrollments added after the displayed snapshot
and does not cancel queued jobs or alter selected/locked images. Per-universe
failures and uncertain partial admission are reported without claiming rendering
has completed. See [AI jobs](AI_JOBS.md) for backend ownership and constraints.

## Transparent thumbnail delivery (issue 173, 2026-12-08)

`ImageThumbnailService` produces bounded, alpha-preserving PNG previews for
Character Overview, local pipeline preview helpers, and Minor Characters.
Resampling retains alpha instead of exposing hidden RGB through JPEG conversion.
All shared thumbnails use PNG, including opaque sources. The service's presentation
revision participates in disk cache identity and active thumbnail URLs, separately
from original-image versions. Existing cached JPEGs are bypassed on request;
no source rewrite, library-wide regeneration, or cache purge is needed. Overview
and Minor Character endpoints return PNG, while full-image endpoints retain the
original bytes and format.

## NSFW universe visibility (2026-12-02)

New Universe and Universe Settings expose an NSFW checkbox. Show NSFW is the
last Tools item, including when responsive utilities move into that menu. It
starts unchecked and remembers its value in the browser. `universe_visibility.js`
shares preference access and universe lookup across the shell, Narrative, and
auxiliary context restoration; `UniverseService` owns eligibility and fallback.
The header, Universes page, Narrative selector, and Compare selectors filter
NSFW choices. Full descriptors remain available for the current universe's style.

Disabling Show NSFW switches an NSFW current universe to the first non-NSFW
universe in discovery order. Startup, linked context, and flag saves use the
same rule. If all universes are NSFW, keep the current workspace and content,
with empty universe choices. Existing editor guards and flushes protect pending
changes; a failed visibility switch restores the prior preference. Fallback
clears route context that belongs to the previous universe.

AI Queue sends the browser preference with its requests. Rows, filters, counts,
recent harvests, and summaries exclude hidden universes. The preference does not
stop background collection or add authentication. See
[AI jobs](AI_JOBS.md#nsfw-activity-visibility-2026-12-02) and
[ADR 0064](../DECISIONS/0064-nsfw-universe-defaults.md).

## Expandable production workspace shell (2026-11-24)

`production_workspace.js` supplies a context row, per-scope Preparation
disclosure, operation summary, and results area. The Character Asset Container
is the first integration. A selected base Candidate Board opens with preparation
collapsed by default; costume and Outerwear boards open with preparation expanded.
The overview opens with preparation available. Explicit
disclosure choices persist in session storage by pipeline and costume, and
viewport changes do not rebuild the board. The operation summary remains
outside the disclosure so messages stay visible when preparation is closed.

The Character pilot passed the Character-to-costume and candidate-board safety
scenarios. A disposable Playwright inspection passed at 1920x1080 and
1133x610. Minor Character, Narrative target boards, and Image Generation now use the shell too.
Narrative keeps shared scene direction, local target preparation, the operation
message and the board in one route. Its Preparation disclosure and nested Shared
scene direction and Target preparation panels expand across the available width
above Render Controls. Expanded preparation grows with its content and uses page
scrolling, including on narrow or short viewports. Other production workspaces
retain the shared responsive layout. Its disposable landscape-tablet inspection
passed at 1133x610. These checks use CSS viewports, not physical tablet input or
device-browser behavior. Image Generation keeps direct prompt rendering and its
reconstruction flow in the same shell, with ordered Browse, Paste and Inventory
reference inputs and named asset forms. Character Wizard reference slots now
use the same Browse, Paste and Image Inventory controls. Costume Wizard private
test renders also open through the shared full-size zoom viewer. The isolated
input/viewer checks and approved Image Generation, Character Wizard, and Costume
Wizard scenarios passed.

## Current Character image production workflow (2026-11-06)

The Assets menu opens Body Reference, Head Image Construct, Head Image Edit,
Character Assembly or a selected Costume Dressing container. Its overview has
shared settings and one selected or locked output card per view, each linking
to a mixed-quality eight-slot Candidate Board. Header changes reload the same
pipeline and valid view for the committed character and phase. Operators prepare
and run images from that board. The Batches page, Run All Remaining, Activity
staging, and legacy character batch endpoints are retired. Old pipeline page
links redirect to the matching container when their pipeline can be identified.
Character Overview remains a separate read-only page.
Legacy batches are neither resumed on startup nor included in current-output
source listings. While the visible board has active renders, the page polls only
compact progress and refreshes full detail after the work settles. Idle views
refresh on entry, tab return, relevant actions or explicit refresh. Finished
candidates can open the optional template-proposal action; accepting a reviewed
proposal updates the governing Character.md for future requests. See the
[completed migration plan](../../plans/completed/character-image-production-workflow.md).

## Head-turn Poses workspace (issue #335)

Costume Dressing opens Poses for a selected costume and optional Outerwear. The
workspace presents the supported head/body pairs under eight Dressing body groups,
with both current locked source previews, direct links for missing prerequisites,
and pair or grouped runs. Candidate cards and fullscreen alt text identify the
Body view, Head view and quality. A rerun keeps the prior selected pose visible
until a replacement is selected. **Ref image changed** appears only on affected
Pose candidates and in their Poses fullscreen viewer. It does not affect review,
selection or publication. Progress
polls only while visible Pose work is active. Guidance scopes progress from the
universal default and canonical Species type through character, phase, exact outfit
and exact body/head pair. Matching `Feature` keys use the most specific scope, and
view tags filter body- and head-specific instructions. The editor has an on-demand compiled-prompt preview
and scope revision provenance. Written-direction and candidate-backed improvement
reviews show captured evidence, upstream source findings, and compiled before/after
prompts. Saving a suggestion checks the selected scope revision. Lock publishes a concrete Inventory pose and
Unlock preserves its saved Narrative asset binding. See
[Local Characters](LOCAL_CHARACTERS.md#head-turn-poses-issue-335) and the
[Pose data model](../DATA_MODEL.md#head-turn-poses-issue-335).
## Pipeline diagnostics and controls

Pipeline Inspection is read-only. It lists current Character Asset Container
records and Narrative story folders from the selected library, alongside any
files found under the legacy pipeline root. Current workflow files are resolved
only within their owning storage roots; file lists and previews load after a
diagnostic is selected. Legacy pipeline configuration remains visible for
reference, but the batch reset control is not offered for current container work.
Use the owning workspace board to queue or manage current candidates.

Character and Narrative use the same responsive Candidate Board grid, action
glyphs, and desktop review layout with controls on the right. Character review
places comparison images on the left and the candidate under review on the right,
using its existing slot and publication guards for select, lock, retry, regen,
and clear.
The character board's View selector opens any view in the current container.
Conditional render settings sit above the action bar with their save controls
and feedback. Aspect ratio and Prompt precede the Character generation buttons.
Both board types group the delete actions at the right edge of the action bar,
which wraps on narrow screens.
Completed candidate cards show the elapsed render time in whole seconds after
their status. Timing begins when Zet submits the render and ends when the image
is collected and placed; older completed candidates without saved timing retain
their existing status display.

## Retired batch-era presentation notes

The following notes describe the former character batch UI and are retained as
historical behavior only.

The dashboard shell initially shows a blank page with the requested route's
heading while context loads. A Final route applies the Final canvas color
immediately. The retired legacy Assets section is never the initial page, and
startup no longer reads legacy assets before activating the requested route.

Identity Key source choices identify Draft or Final source locks in the option text, alongside pipeline, view and costume, so the available mode is clear before previewing a crop. Saved rows continue to use `source_render_mode` for their mode color.

Character Overview view titles link directly to the matching Asset Container workspace, while thumbnails open the shared full-screen viewer. Turnaround missing views link to the corresponding local source workspace for eligible Local rows. A full turnaround remains unavailable until all eight source views are locked; partial sheets remain available from a ready full row.

Minor Character asset cards follow the same separation: each view heading links to
its workspace, while a locked thumbnail opens the shared full-screen viewer with
zoom and previous/next navigation across that character's locked views. Unlocked
views are omitted from the viewer sequence. Collection Rename/Delete and New
Minor Character actions remain content-sized on desktop and keep touch-sized
targets on coarse pointers.

Character Run available, slot generation/retry, view regeneration, Re-evaluate,
batch Start/Resume and candidate-review retry show immediate submission feedback.
The shared Activity menu lists in-progress preparation and undismissed actions
needing attention, including blocked and partial outcomes. Entries name the action
and view; active work and recent attention appear first. Attention items can be
dismissed without changing their operation checkpoint. Activity refreshes on
navigation, menu open, tab return, submission or explicit request, with no timer.
An unconfirmed browser request retains its operation ID. Activity tracks preparation
and handoff, not render completion. See the [completed plan](../../plans/completed/character-pipeline-operations.md)
for validation limits.

The Assets menu lists Head-Image (Edit) after Body-Reference and before Head-Image (Construct). Pipeline identifiers and source defaults remain unchanged.

Character pipeline batch creation uses a modal with an optional name. An existing
batch opens on a summary page with one selected or locked card per requested view;
its view links open mode-scoped galleries, ranking, review, references and render
tools. Draft/Final, batch, universe and costume remain in the page URL. Batch
and view pages keep the Costume-Dressing selector visible; changing costume opens
that costume's batch summary. Summary and view polling use separate projections;
card images use bounded thumbnails,
while the review viewer requests originals. Master preparation and comparison
reports run only on explicit clicks. Create and Re-evaluate report authoritative
validation after an attempt instead of disabling the controls from a preview.
Batch card view names remain readable links, and selected/locked images open the
review pane with previous/next and Left/Right navigation across available views.
View review offers selected FRONT, the selected opposite side, and the matching
locked Draft as side-by-side comparisons when available.
Each view places its Luna ranking pill below the gallery, followed by separate
Render tools, override image, and Observations disclosures with dividers.
Stage opens an overlaid menu, and successful action acknowledgements quiet after
five seconds. The [completed plan](../../plans/completed/character-pipeline-ui.md)
records restart behavior and validation.

Local character batches show Draft and Final progress separately. The shared
pipeline page offers Run front and Run available, and the Batches page labels
and links each actionable render mode. Pause batch pauses slot collection;
already submitted renders can finish at the proxy and are collected after Resume.
Batches cards reuse the pipeline canvas colors for Draft and Final, with outlined
Mode pills alongside the pipeline pills. Candidate review actions include selection, protection and recovery. Dashboard task capture was retired in issue #298.

The summary carries compact progress for both modes. A view request contains one
mode and one view; navigation and request generations prevent older responses from
replacing the current page. Missing Final prerequisites are reported when a render
action is attempted. The batch's Draft images and empty Final cards remain visible
in their respective modes.

Final mode uses the shared `--canvas-final` muted green background and a teal
**Final** pill before each character view heading. Minor Characters, Image
Generation and Narrative Scenes reuse the treatment for their image workspace
and slot headings, including empty slots. Controllers expose their current mode
through `data-render-mode`; shared CSS limits the canvas cue to the active page,
so switching to Draft or navigating elsewhere restores the usual background.
Disposable Chromium presentation checks verified scrolled visibility and mode/
navigation resets; physical-device appearance was not checked.

The [UI style guide](../UI_STYLE_GUIDE.md) owns the target visual and interaction
standards, including button/glyph roles, card anatomy, review dialogs, immediate
action acknowledgement, and feedback beside its initiating action. Adoption is
partial; this component document records implemented behavior and verification limits.

## To-do

The To-do page presents saved reminders in Job, Workspace, State, and Actions
columns. Character and Fitting Room captions identify character, phase, outfit,
view, and fit as applicable. Narrative captions use the saved Story, scene, and
target IDs for targeted read-only title lookup. Rows preserve Open workspace,
Clear, and eligible Luna Review actions. The table scrolls within its own region
on narrow screens. Loading occurs on page entry, explicit Refresh, or after
dismissal and accepted Luna Review requests without periodic requests. Reminders are ordered oldest first. A review action stays pending across list redraws and removes its row after the server accepts the request. Failed submissions retain the row for retry. The [data model](../DATA_MODEL.md#to-do-reminders-issue-264)
owns reminder storage and projection behavior.
Completed selected Poses add an advisory row whose Open workspace action returns
to the exact body/head pair. Regeneration, retry, unselection, selected-candidate
deletion, and locking clear that pair's reminder.

## Recent Renders

Recent Renders lists one row per board with a saved thumbnail, image count,
**Review latest**, and **Open board** actions. The local implementation keeps
the visible review label short and includes the board label in its accessible
name so repeated actions can be identified independently. Release verification
of this accessible-name change is pending. Rows with no saved thumbnail disable
review and explain why.

## Optional legacy context (2026-10-28)

`zet.js:loadAssets` uses onboarding's `assets_exists` flag to skip an absent
legacy Assets.json and clear stale selection. Local character readiness does not
require that file; explicit asset API reads still report missing/invalid storage.
`PipelineControlService.snapshot` exposes global settings when Pipelines.json is
absent, with empty legacy stage rows and an unavailable message. Invalid pipeline
configuration still raises an error. `PhaseComparisonService` orders local rows
by stable source key when legacy asset IDs are absent, retaining numeric legacy
ordering and canonical view ordering.

The shared shell's production summary clears counts and timestamps when its
workspace query changes. A same-context refresh failure retains the last
successful counts with a local timestamp and retry action; retry activation is
shown in that notice, and an older request failure cannot replace the new
context's status. A disposable browser check covered success, failure, pending
retry feedback, recovery and a context change during an older in-flight failure.

The approved S1 authoring scenario reopens setup after successful template upload
before restoring its fixture. All four fast scenarios passed (41.6s); disposable
service/browser checks covered missing/invalid files, null IDs and direct loads.
These checks used isolated storage and no live AI calls.

## Dashboard Overview (2026-10-27)

## Character Overview Hub

Character cards use a title link for the owning Asset Container and open locked
images in the shared fullscreen viewer. Character template editing is available
beside the Base Images summary. Character and phase rename/archive actions live in
the overview; phase deletion is no longer in the global header. See the
[Local Characters component](LOCAL_CHARACTERS.md#character-overview-hub) and
[ADR 0055](../DECISIONS/0055-character-overview-management.md).

Rename shows local progress while files and saved references are updated, then
refreshes the character/phase selectors and selects the server-returned scope
without reloading the page. The shell also updates the URL and stored selection.
Rename/delete actions and the universe/character/phase selectors are disabled
until the request and refresh settle. A persistent success message confirms
completion and survives ordinary overview refreshes. If the rename succeeds but
the dashboard refresh fails, the message reports that distinction and asks for a
page refresh. Page navigation does not cancel the rename request.

Character Overview is the selected character/phase hub. Setup retains draft,
upload and validation controls until Character.md is valid, then exposes the
character template editor. Base Images and each costume show eight view cards for
current published locks in front, front left/right 3/4, left/right profile, back
left/right 3/4, back order; cards link directly to their Asset Container view and
show an empty state when no lock exists. Thumbnails are bounded cached PNGs that preserve alpha.
Each group with a missing lock has a **Downtime Fill** action. It enables the
existing per-view enrollments for currently unlocked views and shows local save
feedback. The server refreshes lock state and initializes unopened containers;
ordinary downtime admission handles render prerequisites later.
Base Images starts collapsed and remembers its open or closed state per universe,
character and phase, like the other disclosures. Data refreshes
on entry/context change without recurring or tab visibility polling. The former
`local-overview` page and `/local-character-overview` URL map to this hub.

When startup restores Character Development as the selected workspace, and when
switching back from Story Telling, the dashboard opens Character Overview
regardless of the last Character Development page saved in workspace preferences.
The selected character and phase context is preserved; explicit page routes
continue to open their requested page.

Dynamic proposal controls have unique accessible names that include their action,
row position, and affected field or correction. Nested image review scope choices
identify their parent correction, and replacement actions identify their section.
The dashboard uses the existing palette in [zet.css](../../zet/web/static/zet.css).
The [2026-10-27 compliance register](../UI_COMPLIANCE_REVIEW.md) records current
page reachability, bounded alignment changes and unverified states. Local Character
Overview uses the shared light tokens and current-output cards. Refinement shows
request acknowledgement and errors beside each action group.
Shared preview wells use subtle-surface tokens. These changes do not establish
complete style-guide or physical-device compliance.
Primary teal identifies the main action and selected images. Selection also has a
text label and stable inset border; it does not mean that an image is locked.
Published images retain a separate Locked label. Success, warning, and danger
tokens describe completion, attention, and errors. Clear slot uses an outlined
danger action. Backend services still own every protection and state transition.

## Character and costume template editor (2026-10-26)

## Fitting Room

Character Overview's **Fitting Room** action opens an overview-style workspace for a
costume or costume-plus-outerwear combination. Each named fit has a distinct bounded
panel with status, actions, and eight selected-image cards. Workspace controls,
per-fit actions, private-board return controls, and candidate actions align left. The
workspace omits its duplicate Character Overview link because the shell provides it.
The room overview's **Outfit** selector lists each phase costume alone and with
available outerwear templates, including combinations with no existing fit. Changing
the outfit opens that room, and browser navigation restores the prior selection. A
named fit's private view board offers its private costume or outerwear template editor
and **Improve Template** alongside its board controls. Candidate-level **Improve**
continues to open the same dialog with that finished image selected.
Try it on uses four rows of two view tiles on desktop and one column on narrow screens,
with vertical scrolling instead of overlapping controls. View titles open the fit's
private Candidate Board. Thumbnails open full-size images in the shared fullscreen
viewer, where the arrows cycle through the available selected views. Each panel
offers the appropriate private template editor, **Improve Template** with optional finished-image evidence,
**Try it on**, and promotion controls. The run dialog selects views (all by default), offers Select all, reuses an available FRONT unless selected for regeneration, and includes each selected view's required reference chain, and shows selected images that
will be replaced. Per-view modes and reference views use the same three choices as
Costume Dressing. No-reference views add no dressed prerequisite. Fit board pages can
also save view settings after approving any selected image that will be cleared.
The private view page shows captured input thumbnails below each submitted prompt,
in binding order. Slots share a prompt group when their ordered captures and
labels match. Missing captures are identified in place.
Promotion history appears in a collapsed room-wide list beneath the fit panels. Each new promotion records its fit name and local time and marks the row when the fit template changed afterward. Promotion acknowledges the action while details load, then shows a progress indicator
and disables duplicate submission while template, settings, and requested board updates
finish.
The promotion dialog shows the destination and expandable, individually listed Dressing
settings. Clear and preserve options refresh the protected-image previews. Check each
affected image to approve removal. Missing approvals, loading failures and promotion
results appear beside the dialog actions. A stale or unconfirmed submission requires
review refresh before another attempt.
Compare supports two fits or one fit
against live Original and leaves empty sides visible. Production groups retain the
**Downtime Fill** action; fit panels and private boards do not show it. See [ADR 0089](../DECISIONS/0089-fitting-room-test-fits.md).

Costume Dressing links to the Fitting Room from the container and its board settings.
Recent Renders names the fit alongside the board title. Open board opens its exact
view board, and Fitting Room opens the named fit's room card.
Template Improvement uses the same light previews in the room and in Costume Dressing,
with a lighter background and muted text for Before. The Template Editor identifies the
named private template. The back-arrow **Fitting Room** button returns to that fit's card through the unsaved-change guard.
Eligible interrupted fits offer **Resume** with the original run template. **Try it on**
starts a new attempt with the latest saved fit template.
Fit view boards show one **Render prompt** block beneath the image cards, grouping
matching frozen prompts and attributing different prompts or missing records by slot.

Character Asset Container overviews show Container Settings and Template
Improvement as separate disclosures. The latter offers current-prompt analysis
or a finished-candidate picker, optional direction/model, editable governing
source choices, per-finding selection, diffs and compiled prompt previews.
Candidate cards link to this panel with their evidence selected. Dressing also
shows an Edit governing Costume template action beside Character.md.

Character and costume template edit actions, including the pipelines' **Edit master template**, character setup's **Edit character template**, Costumes table's **Edit Template**, and asset template buttons, open the current canonical master in the Template Editor. Each Costumes row also has a **Costume Dressing** button opening that costume's Asset Container. Costume templates show Costume Dressing in the scrolling controls, using the loaded template's character, phase and costume in the selected universe. Navigation retains the existing unsaved-change guard. Pipeline edits do not open proposal popups; saved batch versions retain their frozen sources. Use **Restart from current masters** to review edited masters for a batch. [template_editor.js](../../zet/web/static/template_editor.js) keeps one native textarea draft with an inert, escaped decoration layer. **View: Off** shows raw text normally; the eight orientation choices dim inapplicable prose without disabling editing. One selector sets matching head/body orientations. Applicability follows compiler view rules, independently of pipeline section selection; costume mode annotations retain their union without another selector.

The **Choose a template** dialog lists the current character's `Character.md` and
costume templates with Open template, Reload choices, and Cancel, with an explicit empty/loading/error state. Search, Save, and the contextual Fitting Room return stay in the compact sticky toolbar. Display, View, Reload, and other controls scroll with the page. It uses
the selected header character and phase. The editor remains disabled until a
source is loaded; a failed switch keeps the previous draft visible. Template
manual selection updates the local page status, and copy/download feedback stays
beside the manual controls.

Costume navigation validation (2026-12-01): the existing authoring and
character-to-costume E2E scenarios passed. A disposable browser check verified
both Dressing links, the costume-scoped overview route, editor template
switching, and Cancel/Discard handling for unsaved edits. No permanent scenario
was added.

Literal case-insensitive Search highlights all occurrences, including dimmed text. **Full file** is editable; **Diff** is a read-only contextual master-on-disk/current-edits comparison with line numbers. Its search count covers displayed diff rows. Switching controls preserves the draft, selection and undo history. Refresh diff checks the latest disk master; Reload master uses existing unsaved-change protection. Save rejects validation errors or changed masters, retaining edits. New typing while a save is pending remains dirty after the submitted version succeeds. Invalid syntax temporarily leaves affected sections neutral until analysis succeeds. Config's existing plain-source editor remains available without template-specific controls. See [prompt contracts](PROMPTS.md#character-and-costume-source-editing-2026-10-26) for backend validation and batch-overlay limits.

## Responsive shell and viewing

Header Help opens the loaded Character or Costume template manual from
`TemplateManualService` without leaving Template Editor. Wider viewports show a
nonmodal pane beside the source editor. Compact viewports show a modal dialog.
Other dashboard contexts show a dismissible “Help not yet available, you are on
your own.” message. The legacy Template Instruction Manuals page and its manual
picker remain available. `zet.js` owns contextual help selection and presentation.

[index.html](../../zet/web/templates/index.html) owns the shared shell.
[zet.js](../../zet/web/static/zet.js), `syncResponsiveChrome`, moves infrequent
utilities into Tools at 1360 CSS pixels and below, restoring their original
locations above that boundary. Task attention stays visible. The section selector
includes all four character pipelines. Header selectors retain current context;
native selectors expose full choices when labels are long. Coarse pointers receive
touch sizing even above the compact breakpoint.

In an Apple Home Screen web app, the dashboard supplies a fixed, opaque
top edge in the header's color for WebKit to sample. The header leaves that
strip clear of controls. This layout addresses the [system status bar blur
reported in issue #247](https://github.com/Joebok/Zet/issues/247).

Between 761 and 1360 CSS pixels, the header places workspace navigation and
context selectors on separate rows, with wider columns for universe and current
subject or scene. This is intended to make selected Story and Scene names more
readable in landscape tablet layouts. Test visual confirmation remains pending.

Character batch settings and Image Generation settings use disclosures. Existing
batches collapse new-batch settings on compact screens; pages without a batch
open those settings. Toggling disclosures preserves form controls and drafts.
Overview exposes its existing image viewer on compact screens when a preview is
available. Narrative targets use the production shell at every viewport, with
shared scene and target preparation in a per-target disclosure. The board takes
priority when a target already has images; empty targets open preparation.
Disclosure choices persist by target and the operation message stays visible.

Review dialogs use fixed viewport positioning and dynamic height with a `vh`
fallback. Local candidate review preserves originating gallery position/focus,
offers reference/candidate comparison, and removes the empty reference column
when no comparison exists. Decisions, selection, close, and navigation stay outside
scrolling details. Polling preserves the current candidate, unsaved decision,
comparison choice, details expansion/scroll, and focus.
The shared [review zoom helper](../../zet/web/static/review_image_zoom.js)
provides cursor-centered wheel zoom from fit to 4×. Character Asset Containers
register both candidate and comparison images. Narrative and Image Generation
register the candidate image. Minor Characters attaches the helper without
synchronizing its rendered images, so wheel zoom is unavailable there. The
Candidate Board specification defines the common comparison and zoom behavior.

The shared full-screen image viewer also uses this helper for mouse-wheel zoom
from fit to 4x. Zoom resets when the image changes or the viewer closes.
`review_image_zoom.js` retains labeled zoom controls in Candidate Board review.
Both full-screen viewers use shared glyph buttons with accessible labels and
tooltips for zoom, Copy, Download, navigation and Close. Close sits at the upper
right, beside the toolbar. Copy puts the complete image on the clipboard as a
full-resolution PNG. Download saves the original image file without conversion.
Both actions report success or failure beside the controls.
Clipboard access requires browser support and HTTPS or localhost.
Character Overview supplies the available locked images in each base-image or
costume group, preserving view order. Left/right buttons and arrow keys move
within that group and stop at the first and last available views.

Task-capture evidence and Pipeline Inspection previews use the dashboard viewer.
The Character refinement and post-render adjustment pages use the helper's
standalone viewer with the same zoom, pan, reset, and close controls. Gallery and
comparison images have keyboard-accessible full-screen actions. Cross-phase
Character FRONT references use the shared Browse, Paste, and Image Inventory
controls; task attachments remain evidence files rather than workflow inputs.
The shared zoom/viewer and phase-source selection were checked in disposable
browser fixtures; the Character-to-costume and candidate-board safety journeys
passed. Physical tablet touch behavior remains unverified.

Shared candidate review disables candidate/view navigation while saving a review
decision and gives the pending action local status. Short-height, narrow review
dialogs reserve a minimum image area while keeping decision controls reachable.
These source changes still require populated-state browser inspection at the
captured compact viewport.

The Batches summary uses candidate view/status data already available in adapter
summaries to show running views; it does not load each full run detail. Refresh
shows pending feedback while retaining populated rows. A failed refresh keeps rows
from the same universe and labels them as the last successful results; a universe
change clears old rows before loading. Three-second polling and its in-flight guard
are unchanged. An isolated prepared browser check covered populated refresh and
failure retention; populated keyboard and long-label behavior remain unverified.

Minor Characters groups six horizontally arranged image cards under each
collection, following the Character Overview card layout. Cards show locked
Draft or Final previews and link to the asset's Candidate Board even when the
image is unavailable. The Style board is labeled “Style”; other cards use their
view name. The same cards appear beneath Container Settings and Template
Improvement on the collection page. A character-only link opens the collection.
Adding `view` opens the named board, which owns image generation and asset
authoring.

On a Minor Character asset page, the title identifies the character, an Asset
selector switches among its boards, and Back to Asset Container returns to its
collection. Asset inputs and Interview are separate collapsed sections above
the Candidate Board.

Direct Minor Characters links skip the shell's legacy `/api/assets` startup load;
these universe-local workspaces do not require a selected phase's `Assets.json`.
The overview reads collection summaries without polling individual boards.

Post-render trial thumbnails open a viewing-only dialog with Previous/Next buttons,
left/right arrow keys, and Close/Escape. Navigation includes ready images in the
current round and preserves the displayed trial while polling. Each trial card and
the viewer offer a read-only generation prompt dialog, sourced from the frozen
trial input exposed by `LocalPostRenderPromptService.detail`, rather than the
current proposed template. Closing the image viewer restores thumbnail focus.

## Compact image cards and review (2026-10-20)

Candidate Board aspect ratio remains visible above render shortcuts for every
subscriber. Narrative backdrops and assemblies show their inherited scene canvas
ratio as read-only. Image Generation owns generation mode, universe style, and
reference management in page setup; reconstruction is an asset-scoped subview.

Character view action rows retain the text button **Stage in Image Generator**,
including on completed views. `local_asset_pipeline.js` supplies the batch, view,
costume and Recompile context; `zet.js` initializes Image Generation, applies the
validated handoff and navigates there. It replaces prompts, reference slots,
result/selection bindings, inventory-update associations, reconstruction and true-up
drafts, including universe-scoped browser persistence. Inputs remain editable;
render count is retained and Generate is explicit. Reference bytes/metadata and
the staged render settings survive reload. Mode changes and other generator entry
workflows clear the pipeline render settings. Context checks prevent stale responses
from applying after navigation, universe changes or a newer content replacement.

[image_card_ui.js](../../zet/web/static/image_card_ui.js) owns the scoped SVG
action decorator (`ZetImageCardUI.decorate/scan`). It preserves existing controls,
handlers, IDs, links and workflow eligibility while supplying accessible action
names, hover/focus labels and stable action keys for polling focus restoration.
It observes rendered image controls and dynamic labels; it does not dispatch work.
Shared styles use 32px desktop controls and at least 44px coarse-pointer targets.
Image action rows wrap naturally; page-level navigation/forms retain text.

Character, Narrative and Minor Character cards show render status once. Character
and Narrative Prompt and source disclosures live in review, collapsed on opening
or changing candidates and preserved by same-candidate polling. Occupied pending
and failed slots can open details without images; image-dependent decisions remain
unavailable. Narrative review retains prompt copy, source provenance, assembly
layer labels and raw-composite links. Image Generation follows the same disclosure
default and groups navigation, close and render controls into compact toolbars.

Character review displays the existing distinct Luna advisory panel below the
title/context and above Human decision. Available findings remain expanded;
stale/failed advice is labeled, and absent advice has no empty placeholder. Long
advice scrolls independently while decisions/actions stay reachable. Prompt/source
details include recorded inputs, ordered source labels and generation metadata.
The former Image details and render actions wrapper is removed.

Character Asset Container and Narrative candidate boards expose on-demand Luna
Review beside Draft/Final generation actions. Review criteria opens beside the
action, successful ranks appear in card metadata without moving slots, and the
full assessment appears in image review. The disclosure shows the saved prompt
after a run.

Inventory copy feedback, shared fullscreen viewers (including Overview, identity,
turnaround, costume, phase comparison and Zine images), Minor Character comparison
controls and standalone refinement image actions use the same decorator. Workflow
forms and retired generation/Render Console code retain their existing ownership.

See the [completed plan](../../plans/completed/site-wide-image-cards.md) for isolated
validation and device limits. No API, storage, queue or publication contract changed.

## Image input

[image_input.js](../../zet/web/static/image_input.js), `ZetImageInput.attach`, adds
Paste image and Choose image beside an existing paste target and file input. It
reads image clipboard data directly from a tap and passes the File to the existing
file-input change handler. It does not upload independently, parse clipboard HTML,
fetch copied URLs, or change save timing. Keyboard paste/drop handlers remain in
their original modules. Choose image does not force camera capture.

The helper explicitly assigns the shared `paste`, `choose` and `inventory` SVG
actions, so acquisition controls have the same icons and sizing in every host.
An `onInventory` adapter uses the shared Inventory picker; `inventoryButton`
moves an existing workflow picker button into the toolbar, preserving its ID,
explicit accessible label and handlers. Narrative retains its current-costume reference
picker, and Minor Character sources retain their existing binding behavior.
Reconstruction uses the same toolbar. Inventory ingestion offers Paste and Choose.

Adapters cover Head source input, Image Generation references/reconstruction,
Inventory import/add/replacement, Minor Character references, costume references,
Page/universe/character/phase changes during a pending read discard its result.
Disabled inputs/targets disable both buttons. Unsupported, denied, or non-image
reads offer a file-picker alternative. Existing server type/size validation remains
authoritative.

Image Generation's `image_generation.js:renderReferences` restores thumbnail
sources and labels from the asset's ordered reference inputs on entry and tab
return. Reference previews do not require another paste after reloading.
Inventory selections may be entity assets with an `asset_id` or catalog entries
with only an `image_path` and tag. Image Generation reads entity details when an
asset ID exists and otherwise captures the catalog image through `/api/file`.
Reconstruction retains entity bindings or captures catalog-only source bytes.

The shared `ZetImageEditor` owns one modal's transform recipe, server previews,
crop controls, stale-preview fencing and copy-save retry. `image_crop_editor.js`
owns the pixel-coordinate crop rectangle and exact crop preview used by the
Identity Key and whole-image editors. `narrative.js` supplies a captured universe
and the current element reference, then installs a saved Inventory asset only
into that still-current draft. Its separate **Save element** action commits the
reference. Editor styles are scoped in `image_editor.css`; no second browser
pixel-processing path produces the saved image.

Reads require a secure context and can show native Paste approval UI. Actual
behavior depends on the browser and copied representation; see
[WebKit clipboard documentation](https://webkit.org/blog/10855/async-clipboard-api/)
and [Zet HTTPS setup](../LAN_HTTPS.md). Chromium adapter checks do not establish
iPadOS permission behavior. Physical-iPad acceptance is tracked in the
[implementation plan](../../plans/completed/ipad-responsive-ui-and-style-consistency.md).

## Inspection and validation

The [capture script](../../Scripts/capture-dashboard-ui.mjs) is a UI inspection
aid. It requires an explicit dashboard URL, visits active destinations, and writes
screenshots/JSON without deleting older captures. Default output is timestamped
under ignored `test-results/ui`. Metadata includes revision, route, dimensions,
browser, activation errors, and horizontal overflow. Run the structural sweep
against a selected dashboard; it does not submit workflow actions:

```powershell
# Set these from the verified Test active-release record and /api/health.
$env:ZET_DASHBOARD_URL = "http://127.0.0.1:8082/"
$env:ZET_EVIDENCE_COLLECTOR = "C:/Users/Joe/Projects/Zet_Tester/evidence.mjs"
$env:ZET_TEST_RELEASE_REVISION = "<release revision>"
$env:ZET_TEST_BOOT_ID = "<boot id>"
$env:ZET_UI_OUTPUT = "C:/Users/Joe/Projects/Zet_Tester/runs/<campaign>/direct-page-sweep"
npm.cmd run capture:ui
```

`ZET_UI_PAGES` optionally selects comma-separated destinations. Profiles are
1920 × 911 desktop, 1133 × 610 tablet landscape, and 810 × 1080 tablet portrait.
Each profile has a manifest; a run manifest and coverage ledger join them.
Activation errors remain explicit coverage blockers.

Cross-repository UI review evidence uses the opt-in Zet_Tester `--evidence` mode
and its named `capture` browser command. It records a viewport PNG, compact
accessibility snapshot, visible node geometry, selected styles, viewport details
and bounded browser errors beneath the run's `evidence/` folder. Each manifest
must identify the actual Test release revision and boot ID. Reuse the same fresh
workflow's outputs across desktop and tablet captures; do not combine bundles
from different release revisions. This does not replace the broader page sweep
above or establish physical iPad behavior. See the
[Zet_Tester instructions](../../../Zet_Tester/README.md).

The release-pinned, visible-navigation journeys are defined in
[Zet_Tester/ui-review/direct-journeys.json](../../../Zet_Tester/ui-review/direct-journeys.json)
and implemented by its `direct-journeys.mjs`. They cover Character Overview,
Minor Characters, Identity Keys, Turnarounds, Costumes, Compare, and Recent
Renders. They record the current visible state and navigation action; their
captures do not certify that displayed library outputs were generated in that
campaign. Tablet captures resize the already open page after desktop navigation,
because the narrow layout presents navigation in a select control.

## Managed LLM Roles (2026-10-22)

Config now renders the shared role registry, with active and compatibility/retired groups, separate model defaults, per-role inherited/overridden model choices, provider/capability requirements, Qwen applicability indicators and collapsible Template Editor links. [LLM roles](LLM_ROLES.md) owns the inventory and semantics. Disposable fixture checks cover actual override/save/reload/clear and source opening at 1280px/390px; physical-device and live-model behavior remain unverified.

Config groups related settings by image sizing, background work, scene
automation, render service, model purpose and output dimensions. Section status
shows which groups differ from the last loaded/saved values; the page-level Save
Project Settings action saves the single supported settings form. Process rows
show Running/Stopped, additional process count and collapsed process details.
Start/stop/restart follow the reported capability and current state, with
pending/error feedback on the affected row. Process actions were checked only
with mocked requests; physical production process behavior was not exercised.

## Costume-Dressing controls (2026-10-26)

`local_asset_pipeline.js` presents saved per-view render mode/reference choices and one three-action Stage menu. FRONT only offers its supported mode. Independent mode readiness supplies disabled reasons and Run ready views. Dressing's progression summary reports completion, names ready views, or directs the operator to a blocked view's prerequisite when saved settings make no view ready. Completed runs also receive completed-state control guidance, so Assembly no longer says to render FRONT after every view is already selected. These copy changes are implemented locally; populated mode/save-state and Assembly journey acceptance remain open. The existing post-render page/controller presents persistent accomplished/in-progress criteria, suggestion view/mode checkboxes, a cumulative source diff, four private target-view images, advisory assessments and earlier rounds. Criteria errors and save progress appear beside the checklist; suggestion blocking reasons, progress, empty results and failures appear beside Suggest. Unsaved checklist changes block analysis/trial/save actions. Other character pipelines retain their Character.md workflow. Prompt Generator Pilot entry points and pages are retired. Domain behavior belongs to [Local Characters](LOCAL_CHARACTERS.md#costume-dressing-modes-and-adjustments-2026-10-26).

## Universe Species settings

Open Universe Settings and use Species to add or edit a definition. Species IDs
are set when entries are added. For a save conflict, Reload Species refreshes
the catalog and keeps the form's unsaved text for review. The Character Wizard
and Manual Setup use the universe's saved choices. Loading and saving report
their current state in the page status area. A failed save highlights the
affected field while preserving the draft; a failed catalog reload keeps the
existing choices and leaves available actions usable. Universe changes fence
older settings responses from updating the current form.

## Universe creative settings
The header Universe Settings action is available in both workspaces. Creation
and settings use matching art-style headings and action rows. Settings save
canonical art style and all lettering defaults, with a preview,
unsaved-navigation protection, loading/saving feedback and read-only
identity/storage/layout details. Story lettering overrides take precedence;
changes do not rewrite previously finished images. Settings requests are
fenced by universe so an older response cannot replace a newer selection.

## Backdrop source controls (2026-10-29)

Narrative places source linking before authoring. Linking mode selectively exposes local unchanged reuse, Reference crop/adaptation, or Regenerate seeding. Crop supports exact numeric coordinates, pointer movement and lower-right resizing, independent of output size. Existing image cards remain accessible in all modes.


## Environmental universe style (2026-10-30)

Universe settings and creation expose Environmental style. In Universe Settings, Style help opens alongside the two drafts and stacks on narrow screens. Each Suggest button reviews both drafts with the shared task model picker and puts the requested field first. Apply either proposed style to its draft, then use Save Settings to persist it. Image Generation persists a canonical/environmental choice with its form; Add Universe art style uses that choice. Minor Characters and character batch creation expose independent universe-style selectors.

Character and Narrative Candidate Boards share review position, candidate actions,
and captured input links. The current Character review offers selected view
images and has a separate status area for candidate actions. Narrative offers
the target's selected image in a chooser. Minor Characters automatically
displays the selected image beside a different candidate when available.

## Recent Renders

Recent Renders appears between Story Telling and Universe when the selected
universe has recorded harvests. Each activity row shows the latest harvested
image when its file was captured, a full-screen Review latest action, an Open
board link, and the number of qualifying images harvested there. Older saved
rows without an image path still link to their board and mark the preview
unavailable. The latest image on a board sets its position. The saved snapshot keeps the newest eight images plus any
others under 24 hours old when the latest harvest was recorded. The server
sends the saved snapshot on connection and pushes updates after successful
harvests, including those collected while the dashboard is on another page.

## Image Generation rewrite controls (2026-12-01)

`image_generation.js` supplies Rewrite instructions and prompt actions through the existing Candidate Board adapter. In generation view, Rewrite instructions and rewrite actions share a collapsed Rewrite prompt disclosure below Negative prompt and above Reconstruct selected image. Inputs stay editable while rewriting; changed inputs hold results for review. Pending state polls only while visible, and refreshes on entry/return. The controller fences navigation and preserves local dirty inputs during result application. See [prompt rewriting](PROMPTS.md#image-generation-prompt-rewriting-2026-12-01).
# General question chat

The global **Ask** header button opens a modal on the current page. On open it
captures the current supported editor or selected Narrative target, and offers
**No workspace context**, **Saved values** and **Editor snapshot**. Refresh replaces
only the pending preview. The dialog shows the exact supplied context before Send;
when text is selected in Source Editor before opening Ask, the selection is kept
as an explicit line range. Every user turn displays its context basis and scope.
Changing a template or its draft invalidates the pending snapshot. No new workspace
context leaves prior chat history in place until Clear.

The modal also shows a persistent usage strip for replies, characters, images and
estimated local context. Send is disabled while the context preview is stale or a
turn is active. Status distinguishes queue submission from waiting for AI. The UI
polls only while this dialog is open with an active turn and rejects responses from
an earlier dialog/universe lifetime. Clear chat stays reachable when Send is
blocked. It reuses shared model and Image Input controls, including upload, paste
and Inventory selection. Backend storage, budget rules and async recovery belong
to [AI Jobs](AI_JOBS.md#general-question-chat).

# Downtime page controls

**Downtime Now** may wait for background collection to release the shared
coordinator lock. Its pending message explains the wait; persistent lock
contention and image activity have distinct responses. The request rechecks
current eligibility after acquiring the lock and does not replay automatically.
See [AI Jobs](AI_JOBS.md#shared-ai-jobs).

Answers preserve line breaks and provide a Copy action. Close and Clear stay in
the dialog header while content scrolls. Informational context and limit messages
use labeled status treatments. Explicit Narrative scene/target and study image
bindings can be chosen for attachment after a fresh context preview; opening Ask
does not attach images automatically. See [AI Jobs](AI_JOBS.md#general-question-chat)
for source and snapshot rules.

## Contextual Ask

Header Ask opens the general conversation. Template Editor, Narrative and a
selected Narrative Study open the shared conversation beside the workspace on
wide screens using 30% of the workspace, and in a dialog on compact screens.
The attachment, model, context and settings controls sit below the question.
Opening one control closes the previously expanded panel. Template Ask starts
with the whole current draft, offers named sections and links to the matching
Help pane. The attachment picker lists completed renders from the originating
board, including unselected renders. A standalone editor launch can have an
empty picker. The existing two-image conversation limit applies.

## Head-turn Poses (issue #335)

The Poses page is entered from the exact Costume Dressing outfit. It groups supported body/head turn pairs, offers lazy previews of the current locked inputs in render order, and opens inputs or finished candidates in the shared fullscreen viewer. Operators can select eligible pairs across the outfit for grouped render submission, approve each previous selection with its image preview, and use pair-level Luna Review, Stop, retry, Select, Lock and Unlock actions. Candidate cards identify both views, quality, selection history and the Pose-local **Ref image changed** advisory. Older finished candidates remain available in a collapsed history list. Polling is active only while a pair has unfinished renders or review work.

## Pose overview and boards (issue #339)

Character Overview offers Pose beside Fitting Room for each outfit. Poses shows four locked-image cards per body view, with links to dedicated body/head candidate boards and transparent previews. Boards retain Pose guidance, candidate review and publication actions and a return link. Delete Drafts and Delete Non-Selected use a current board preview, with individual approval for selected and locked images. Removed working candidates are cleared from Recent Renders, while approved Inventory copies are archived. Run Poses opens body-view and quality selection with Clear locked images initially unchecked, shows progress while previewing and queueing, and closes after pair work is durably accepted. Its protected-image confirmation lets operators choose which selected poses to clear and rerun. Unchecked selected poses are skipped, and the confirmation lists all poses that will run. Newly harvested Pose attempts appear in Recent Renders with a direct pair-board link.
