# Lyric-synced animation transitions

Status: complete. Implemented and validated 2026-12-04.
Related specification: the decisions recorded in this brief.

Let Joe adjust animation subscene timing against timed lyrics. Each animation will use either its existing scene durations or a new transition sync mode.

## In scope

- Put an animation timing mode toggle above the scene list. Default to duration mode.
- In transition sync mode, associate transitions between subscenes with lyric timing events.
- Use only existing lyric phrase-start marks as transition anchors. Any marked phrase is eligible; words between marks are not separate events. Adding individual word timing is outside this plan.
- When switching from duration to transition sync, choose the closest events using the current duration calculations.
- Reject the switch with an explanatory error if a valid assignment cannot be determined, including when there are too few eligible lyric events. Keep the previous mode and timings intact.
- Always allow switching from transition sync to duration mode. Convert the current resolved timing into editable scene durations so playback stays the same; do not restore the older duration settings.
- Complete each synced transition exactly at its chosen phrase-start mark, with the next scene fully visible at that instant. Begin the transition earlier by its configured duration.
- After synchronization, save lyric or scene edits as drafts even when they invalidate sync. Flag the affected transitions and block preview/export until repaired or switched to duration mode.
- Sync only transitions between scenes. Opening and closing remain duration based. Preserve the current total length when converting to sync; the first and final scenes fill the remaining time.

## Open questions

No product questions remain. The technical design and implementation packets below are proposed for whole-plan review.

## Edits after synchronization

Link transitions to the existing lyric row IDs so a valid timestamp correction moves the linked transition with its phrase.

An edit could remove an anchor, clear its timestamp, or leave too little time for a transition. Preserve the edit as a draft, identify the affected boundaries, and block preview/export until repaired or switched to duration. Do not silently select a different lyric mark to hide a broken association.

Keep usable resolved timing from the last valid state so switching to duration stays possible even when lyric associations are broken. Implementation must account for scene additions/removals as well as lyric changes when retaining this fallback.

## Animation endpoints

Keep opening and closing transitions duration based, preserve the animation's current total length when converting modes, and let the first and final scenes fill the remaining time. Reject initial conversion if the available marks cannot fit inside those limits.

## Agreed transition timing

For a phrase-start mark at 30 seconds and a one-second transition, run the transition from 29 to 30 seconds. The incoming scene is fully visible at 30 seconds, when the marked phrase begins.

| Time | Visual result |
| --- | --- |
| Before 29 seconds | The outgoing scene is shown. |
| 29 to 30 seconds | The transition runs. |
| At 30 seconds | The marked phrase begins and the incoming scene is fully visible. |

## Current behavior verified during planning

- [Lyric validation](../../zet/services/story_animation_lyrics.py) stores verses with lyric rows containing `id`, `text`, and `start_ms`, plus a verse end timestamp. There are no separate timestamps for words within a row.
- [The lyric editor](../../zet/web/static/animation_lyrics.js) preserves IDs for unchanged text at the same verse/row position, but applying changed text can create a new ID and clear its timestamp. Clearing marks can also leave a lyric draft incomplete. Missing anchors therefore need an explicit repair policy.
- [Animation timing](../../zet/services/story_animation_service.py) resolves opening duration, shot durations, internal transition overlap or cut hold, and closing duration. Automatic matching must use this resolved timeline rather than simply adding scene durations.
- Internal fades and dissolves currently begin when the incoming shot's resolved interval starts, and finish when the outgoing shot ends. In transition sync mode, the chosen phrase mark anchors that completion time; the incoming shot can contribute to the transition before becoming fully visible at the mark.
- [The editor](../../zet/web/static/narrative.js) owns scene duration controls, proportional camera/text retiming, positional transition controls, and preview/export actions. [The HTML compiler](../../zet/services/story_animation_html_compiler.py) evaluates the resolved timeline.
- The existing Narrative animation E2E checks pinned artwork, timed edits, revision fencing, and HTML export. New sync behavior needs focused disposable checks unless permanent coverage is separately approved.
- [MP4 export](../../zet/services/story_animation_video_service.py) compiles through the same player, but currently reads `doc["duration_ms"]` even though the inspected animation `read` method does not return that field. This is a source-level inconsistency, not a runtime failure reproduced during planning. Resolve it within export integration by obtaining the duration from the shared resolved timeline.

## Proposed editor behavior

Place a labeled `Duration / Transition sync` toggle immediately above the scene list. Duration mode keeps the current duration controls. Sync mode shows derived scene durations as read-only and adds a phrase selector to each internal transition, while keeping transition type and transition duration editable.

Each selector shows the phrase text and its timestamp, including verse/line context to distinguish repeated phrases. Show the selected transition's start and completion times. Report missing, unmarked, reused, out-of-order, or too-close anchors beside the affected boundary and provide a concise status above the list.

Mode conversion collects current unsaved editor values first and uses a revision-fenced domain action. A failed conversion leaves the editor values, saved mode, and saved timing unchanged. A successful conversion returns the canonical timing and selected anchors. Selecting another anchor is an ordinary draft edit saved through the existing Save action.

Opening and closing rows have no phrase selector. Existing lyric editing and Show lyrics retain their purposes; hiding lyric display does not remove timing anchors. Sync can use recorded phrase marks from an otherwise incomplete lyric draft, while enabled lyric display retains its existing completion requirement for playback/export.

## Proposed timing and persistence design

### One domain owner

Keep orchestration, revision fences, universe binding, and persistence in `StoryAnimationService`. Add a focused `zet/services/story_animation_timing.py` helper for reusable matching, timeline conversion, diagnostics, and proportional track retiming. Routes present the service; browser code does not duplicate the matching algorithm.

Use one canonical resolved timeline for preview, standalone HTML, MP4 duration, and editor duration summaries. Reuse the existing player overlap semantics. For fades and dissolves, the outgoing shot ends at the selected mark and the incoming shot begins contributing one transition duration earlier. For a timed cut, its existing outgoing-frame hold ends at the mark and the incoming scene appears at the mark.

### Initial assignment

1. Resolve the current duration timeline, including opening, closing, overlaps, and timed-cut holds. Record its total duration and each internal transition's completion time.
2. Collect existing marked phrase starts, ordered by timestamp. Exclude unmarked rows and End verse marks.
3. Find distinct, increasing anchors for the internal transitions that minimize total absolute distance from their current completion times, subject to valid shot lengths, transition spacing, and the preserved endpoint. Break equal-cost ties deterministically using the earlier sequence of timestamps.
4. Validate the complete candidate before changing the mode. If no valid assignment exists, return an explanatory error without partial changes. Ten scenes need nine internal anchors; six marked phrases cannot satisfy them.
5. Materialize the derived durations and retime camera/text keys proportionally, preserving their values, order, endpoints, and existing rounding/collision rules.

An event is not eligible merely because it exists: its placement must leave enough time for the configured transition and adjacent scenes. A transition may not begin before the opening permits, extend beyond the closing boundary, or overlap another transition in a way that composes three scenes.

### Versioned settings and drafts

Introduce the next animation spec version, currently version 5, with explicit timing mode, internal phrase associations, and the preserved timeline endpoint. Store anchors with positional transitions, matching the existing boundary ownership in [ADR 0040](../../Docs/DECISIONS/0040-positional-animation-transitions.md). Reordering scenes leaves boundary settings and anchors in position.

Versions 2, 3, and 4 remain readable and retain duration behavior without migration on read. Saving lyrics must preserve a newer spec version rather than resetting it to 4. Audio attach/detach, refresh, and replacement must preserve timing metadata.

Separate structural validation from sync renderability. Invalid associations may be saved and reopened, but malformed instructions, invalid sources, ownership failures, and stale revisions still fail. Return computed sync diagnostics on reads/saves without requiring successful sync resolution or a recurring polling loop.

Retain a valid duration fallback as the draft is edited. With an unchanged scene list, this is the last successfully resolved timing. For edited scene lists, preserve retained scenes' usable durations, use the existing duration defaults for new scenes, and maintain the ordinary duration/transition constraints. A new boundary starts unassigned and requires repair; surviving boundary anchors follow existing insertion/removal behavior. Refresh and image replacement retain the boundary anchors.

Switching an invalid draft to duration uses that fallback and reports that the last usable timing was retained. There is no valid current synced playback to preserve in that case. Do not restore old scene membership or discard new artwork/text edits to recover timing. Keep fallback timing separate from invalid sync settings so the switch remains available.

Apply valid lyric timestamp changes through their saved row IDs. A missing or changed row ID stays visibly unresolved until reassigned; do not guess based on repeated text. Preserve current soundtrack replacement/FYI behavior rather than adding a new soundtrack blocker.

## Impact analysis and constraints

- Backend: `zet/services/story_animation_service.py`, new `zet/services/story_animation_timing.py`, and `zet/web/narrative_router.py`. Inspect all direct callers of validation, resolution, refresh, and replacement before changing signatures.
- Outputs: `zet/services/story_animation_video_service.py` must obtain its duration from shared resolution. Change `zet/models/story_animation.py` or `zet/services/story_animation_html_compiler.py` only if the final interface requires it; preserve player drawing behavior when resolved intervals are sufficient.
- Editor: `zet/web/static/narrative.js` and localized rules in `zet/web/static/narrative.css` if needed. `animation_lyrics.js` should change only if the existing apply contract needs to expose diagnostics; avoid a lyric editor redesign.
- Primary documentation: `Docs/COMPONENTS/NARRATIVE.md` for workflow, `Docs/DATA_MODEL.md` for versioning and draft/fallback state, `Docs/CODE_MAP.md` for the new timing owner, and a short ADR under `Docs/DECISIONS/` for completion anchors and fallback behavior. `Docs/Testing.md` records observed checks and their limits. The architecture and invariant documents need no broad rewrite because their existing boundaries remain applicable.
- Preserve universe isolation, locked artwork, pinned sources, revision checks, atomic writes, camera/text values, and positional transitions. No production dependency, live model call, library migration, protected image action, or unrelated cleanup is needed.

## Luna sized implementation packets

Joe accepted the full plan and authorized implementation. All five packets are complete, including the approved full regression suite and affected documentation. No delegation was used.

### WP1 - Define timing conversion and versioned contracts

- Dependencies: whole-plan acceptance and an explicit request to implement.
- Files/interfaces: new `zet/services/story_animation_timing.py`; timing validation/resolution portions of `zet/services/story_animation_service.py`; `zet/models/story_animation.py` only if required.
- Work: define the next-version contract, separate shape validation from sync diagnostics, implement ordered closest assignment and completion-time resolution, and reuse proportional track retiming for materialized durations.
- Acceptance: existing specs resolve identically; a 30-second anchor with a one-second transition completes at 30 seconds; assignment finds a valid ordered solution when one exists and rejects an impossible one without mutation.
- Validation: run planned disposable `test-results/lyric-transition-sync/check-timing.py` with the verified Python 3 interpreter and generated in-memory fixtures. Include a representative dissolve, timed cut, insufficient marks, and a nearest-choice collision with a valid alternative.

### WP2 - Persist modes, invalid drafts, and duration recovery

- Dependencies: WP1.
- Files/interfaces: `StoryAnimationService` read/save/conversion/refresh/replace methods; `zet/web/narrative_router.py` for a thin revision-fenced timing-mode action; `story_animation_audio_service.py` only if preservation changes are needed.
- Work: commit initial conversion only when valid; save and reopen invalid sync drafts with diagnostics; retain a valid duration fallback; recover duration mode; reconcile scene list edits; preserve timing metadata across lyrics, soundtrack, refresh, and replacement actions.
- Acceptance: failed initial conversion changes neither revision nor saved spec; invalid drafts reopen; stale writes still fail; broken lyric anchors never prevent duration recovery; saving lyrics does not downgrade the spec version.
- Validation: run planned disposable `test-results/lyric-transition-sync/check-persistence.py` with the verified Python 3 interpreter for save/reload, rejected conversion, stale revision, missing anchor, and recovery after a scene-list edit. Reuse temporary storage and the existing isolated harness; touch no normal library.

### WP3 - Add mode and anchor controls to the editor

- Dependencies: WP1 and WP2.
- Files/interfaces: animation editor in `zet/web/static/narrative.js`; localized `narrative.css` rules if needed; existing Lyrics apply callback.
- Work: add the toggle above the scene list, phrase selectors and resolved timing labels, read-only derived scene durations, local diagnostics, and Save/Preview/Export state. Keep opening/closing controls and duration mode behavior intact. Preserve unsaved inputs when a switch fails.
- Acceptance: choose a different phrase to adjust a boundary; see its transition finish time; save/reopen an invalid draft; repair it or return to duration; operate the new controls by keyboard. No recurring polling is added.
- Validation: `Get-Content -Raw zet/web/static/narrative.js | node --input-type=module --check`; run planned disposable `node test-results/lyric-transition-sync/check-editor.mjs` using generated audio and isolated artwork. Inspect a screenshot of the controls and inline error state.

### WP4 - Use shared timing for every output

- Dependencies: WP1 and WP2; WP3 for end-to-end interaction verification.
- Files/interfaces: `StoryAnimationService._compiled_html`, `story_animation_video_service.py`; compiler/model interfaces only where required.
- Work: enforce sync renderability for direct preview/HTML/MP4 calls and use canonical resolution for output duration. Resolve the observed MP4 duration lookup inconsistency as part of this boundary.
- Acceptance: valid preview and exports share the same transition completion times and total duration; invalid drafts cannot produce a new output through direct API calls. Existing completed videos remain available under their current lifecycle.
- Validation: run planned disposable `node test-results/lyric-transition-sync/check-output.mjs` for deterministic browser sampling immediately before and at an anchor, plus a short generated-fixture MP4 and duration/frame inspection if local encoding tools are available. If tools are unavailable, report the unverified encoding check explicitly.

### WP5 - Verify the approved workflow and update knowledge

- Dependencies: WP1 through WP4.
- Files/interfaces: affected documentation listed above, this active plan, and disposable checks under ignored `test-results/lyric-transition-sync/`.
- Work: run the existing focused animation scenario, record disposable sync checks, update only affected documentation, review the full diff, and archive this plan after implementation is complete.
- Acceptance: the approved existing animation workflow passes, the scoped acceptance cases have observed results, documentation matches the implemented contract, and no unapproved permanent tests or dependencies were added.
- Validation: `npm.cmd run test:e2e -- --grep "Narrative animation pins a lettered assembly and persists timed edits"`; `git diff --check`; final source/document diff review. Broaden to the approved full baseline only if failures or shared-contract changes justify it.

## Validation and completion

The disposable script names above are proposed validation artifacts to create during implementation, not existing repository commands. Verify `python3` before use; if unavailable, verify a Python 3 fallback and reuse that interpreter for every Python check.

The existing animation scenario covers pinned assets, timed edits, stale revisions, and HTML export. It does not cover lyric anchor assignment or recovery; disposable checks above cover that gap without expanding the permanent scenario inventory.

Success means Joe can convert a duration animation, see sensible nearest phrase assignments, change an assignment, preview the transition completing on that phrase, save/reopen drafts, and return to duration without a playback change when sync is valid. Initial conversion must fail cleanly when the marks cannot form a valid timeline.

## Progress and review status

- Follow the repository's local plan convention. Keep this brief in `plans/active/` during planning and implementation.
- Current animation timing, lyric storage, editor controls, save revision checks, HTML/MP4 compilation entry points, and the approved animation scenario description have been inspected. Both export paths use the same resolved animation and HTML compiler. Lyrics currently save through the animation PUT, so changing a linked mark will need to follow the chosen association policy at that boundary.
- Product choices are recorded above. Technical design and five Luna sized packets are ready for review.
- No application changes or tests have been run during planning. Brief readback and `git diff --check` have passed. Those checks do not validate the proposed feature.
- Implementation requires a separate request after whole-plan acceptance.

## Implementation results

Implemented version-5 timing metadata and the pure timing helper, revision-fenced timing-mode action, editor controls, computed draft errors, duration recovery, and shared output duration. Existing shot durations/tracks serve as the separate usable baseline while sync anchors are invalid; structural edits lengthen that baseline only as needed for normal duration constraints. No compiler or video-worker rewrite was necessary.

The focused existing animation regression passed. Disposable timing/persistence checks passed for all transition types, invalid drafts, recovery, stale writes, atomic rejection and 80 exhaustive assignment comparisons. Disposable browser mode/preview/recovery checks passed and screenshots were inspected. Pixel checks passed at the completion mark for all four transition types. A short-root 600 ms MP4 passed 18-frame production encode/decode checks; the longer E2E fixture-path attempt failed to load its player in Chromium, so long-path MP4 remains a documented limitation. Python compilation, JS syntax and whitespace checks passed.

The draft fixture initially used an invalid empty verse and was corrected; the pixel fixture initially omitted the video-export query and was corrected. The browser check found and fixed shared action cleanup re-enabling blocked output controls. These checks were disposable and did not add permanent coverage. Full approved regression results are recorded below when settled.

Final validation: `npm.cmd run test:e2e` passed all 20 approved scenarios in 2.3 minutes. `git diff --check` passed. The only remaining output limitation observed is Chromium loading of the long E2E temporary player path, documented above; the short-root production MP4 check passed.
