# Replace scene in the animation workspace

Status: complete
Related issue/specification: this chat

## Goal

Replace one scene in an animation without changing its duration, position, or adjoining transitions. Reset its camera and scene text settings to the defaults for the replacement.

## In scope

- Add a Replace scene button that opens a picker using locked sources from the current story only, consistent with Add scene.
- Keep the replaced scene's duration and position.
- Reset start zoom, end zoom, zoom target, and camera mode to the normal defaults for a newly added scene.
- Clear all old scene text animation settings and use the replacement scene's text entries with their normal defaults, when present.
- Preserve both transitions before and after the replaced scene, including opening and closing transitions.
- Save the replacement immediately, together with any other pending animation edits, using revision fencing like Refresh scene.
- Place Refresh scene, Replace scene, and Remove scene horizontally in that order, above Move up and Move down.

```text
[          scene image           ]
[Refresh scene] [Replace scene] [Remove scene]
[Move up] [Move down]
```

## Current behavior

- `zet/web/static/narrative.js` owns animation cards, Add scene controls, camera/text collection, and positional transitions. The Add controls list locked assembly sources from the current story, labeled Draft or Final and lettered when applicable.
- Newly added shots use zoom 1 at the centered target (x=0.5, y=0.5), the default center camera mode, and empty explicit text tracks. Replacement must retain the old duration instead of the Add action's 8000 ms default.
- `zet/services/story_animation_service.py` owns source eligibility, pinned artwork/text snapshots, revision checks, and refresh. Refresh preserves matching text tracks, so replacement needs distinct reset behavior.
- `zet/web/static/narrative.css` owns animation card layout.
- `tests/e2e/workflow-narrative-animation.spec.mjs` is the existing approved animation scenario. Replacement-specific checks can be disposable; permanent coverage additions require approval.

## Open questions

None. The plan awaits review and acceptance as a whole; implementation has not started.

## Design for review

**Save immediately.** Joe chose immediate saving, like Refresh scene. Confirming the picker also persists pending duration, transition, camera, text, and other animation edits collected from the workspace. Opening or cancelling the picker does not save anything.

Add a focused StoryAnimationService replacement action and a thin `POST /api/narrative/stories/{story}/animations/{animation_id}/shots/{shot_id}/replace` route alongside refresh. The browser collects current edits and sends `{revision, spec, source_id}` with the full edited spec and chosen source identity. The service validates the story-scoped locked source, pins its artwork and confirmed lettering through the existing snapshot owner, and commits the replacement with the submitted edits under revision fencing. It keeps the shot ID, duration, order, other shots, and all transitions, while resetting camera and text animation settings. Return the updated animation document through the existing read path so the UI receives the new revision and pinned presentation assets.

The picker can follow the existing native-dialog pattern, with labeled source choices, Replace scene, Cancel, keyboard dismissal, local error feedback, and focus restoration. Do not offer the currently bound source identity as its own replacement. Reuse existing Draft/Final and lettered labels so sources with the same scene title can be distinguished. Sources used elsewhere in the animation remain eligible, matching existing addition behavior.

**Reset camera and scene text animation settings.** Set start and end zoom to 1, target to the image center (50%, 50%), and camera mode to center. Clear custom camera motion. The replacement's scene text content, placement, and appearance come from its pinned confirmed source; old text animation tracks are discarded even when entry IDs match.

Text timing must use the editor's normal defaults at the retained duration. Its empty-track display defaults to fade-in start 0% and fade-out start at `100 * (duration - min(300, floor(duration / 2))) / duration`; collection materializes tracks using the existing fade envelope rules. The compiler instead treats an absent track as fully visible. Materialize the replacement's default tracks before saving so its export and displayed defaults agree. For a source without separate text entries, save an empty text map. Keep any shared helper extraction limited to the default envelope needed by replacement.

**Preserve timeline boundaries.** For a middle shot, preserve both adjoining internal transitions. For the first or last shot, also preserve the opening or closing transition. Replacing the sole shot preserves both opening and closing transitions. Keep every transition's type and duration as submitted, including current unsaved edits.

**Keep failure recoverable.** The server must reject a stale revision, missing shot, or unavailable source without committing the replacement. Keep the current shot, pending form values, and transitions available on error, show the error beside the picker, and allow retry or cancellation. If there are no eligible alternatives, show an empty state with Cancel. Prevent duplicate submissions while the replacement request is running.

## Impact and boundaries

- Backend ownership: extend StoryAnimationService; keep the route limited to transport and delegation.
- Browser ownership: extend the existing animation controller and scoped animation styles; reuse native-dialog and theme patterns.
- Persistence: retain existing animation versions and source snapshots. No schema migration, dependency, render job, source unlock, or asset deletion is required.
- Documentation: update the animation component description and code-map entry for the new action. No architecture or data-model change is planned; confirm this remains true during implementation.

## Luna sized implementation packets

### WP1 - Replacement state and persistence

- Dependencies: acceptance of this plan and an explicit request to implement.
- Files/interfaces: `zet/services/story_animation_service.py`, `zet/web/narrative_router.py`; the replacement request/response contract above, consumed by WP2.
- Work: implement immediate replacement saving with existing source snapshot and validation ownership. Preserve duration, stable shot identity, positional transitions, unrelated shot edits, soundtrack, lyrics, and other spec fields. Reset the entire camera track and old text tracks; initialize the new text entries with normal defaults at the retained duration. Preserve prior pinned assets; do not delete production files.
- Acceptance: the submitted spec changes only the chosen shot's source, camera, and text settings, and advances the saved revision. Stale revisions and unavailable sources do not commit a replacement.
- Validation: a disposable isolated service/API check using temporary storage for text and camera resets, preserved transitions and duration, and rejected stale revision. Verify Python 3 before running a disposable Python script. Do not create permanent tests.
- Status: complete.

### WP2 - Picker and action layout

- Dependencies: WP1.
- Files/interfaces: `zet/web/static/narrative.js`, `zet/web/static/narrative.css`.
- Work: add the current-story replacement picker and wire its confirmation to the immediate-save contract. Preserve current form edits and update the displayed image, title, camera controls, and text rows after success. Keep the current shot on cancellation or failure. Add an action row for Refresh scene, Replace scene, Remove scene above the Move controls; adjust the card's action area as needed to keep the three labels horizontal without obscuring controls.
- Acceptance: picker choices are story-scoped; cancellation makes no change; errors are visible and allow retry; replacement shows the retained duration and reset settings. The requested button order and two-row grouping work on desktop and tablet widths.
- Validation: disposable browser checks against the isolated fixture. Use a representative middle-shot replacement with edited duration, camera, text, transitions, and an unrelated shot edit; verify reset settings and exact preserved values after reload and in export. Check a text-free replacement, matching text IDs, opening/closing boundaries, cancel/error paths, and desktop/tablet action layout. No live library or AI services.
- Status: complete.

### WP3 - Regression check and affected knowledge

- Dependencies: WP1 and WP2.
- Files/interfaces: `Docs/COMPONENTS/NARRATIVE.md`, `Docs/CODE_MAP.md` if a new route or significant entry point is introduced, this plan. No permanent test additions.
- Work: document replacement behavior and its save contract. Record the existing approved scenario's actual scope and disposable verification evidence. Review the final diff for unrelated changes.
- Acceptance: the feature behavior and validation evidence are recorded; only authorized files changed; no dependencies or serialization migration added.
- Validation: `npm run test:e2e -- workflow-narrative-animation.spec.mjs`; `git diff --check`; final diff review. The approved animation scenario checks source pinning, timed persistence, stale revisions, and HTML export but has no replacement UI assertions, so disposable checks supply that evidence.
- Status: complete.

## Constraints and validation

- Implemented after Joe accepted the plan and explicitly asked to proceed.
- Preserve universe isolation, locked source integrity, pinned production records, and revision fencing.
- Cancellation or a failed replacement must preserve the shot and its transitions.
- Preserve unsaved edits elsewhere in the animation and persist them with the confirmed replacement.
- Use the existing animation E2E scenario for regression checks and disposable checks for replacement, cancellation, persistence, text resets, and transition preservation. Do not call live AI/render services.
- During implementation, update the animation section of `Docs/COMPONENTS/NARRATIVE.md` and `Docs/CODE_MAP.md` only if their responsibilities or significant entry points change.
- `python3 -c "import sys; assert sys.version_info.major == 3"` and `python3 -m py_compile zet/services/story_animation_service.py zet/web/narrative_router.py` passed.
- `npm run test:e2e -- workflow-narrative-animation.spec.mjs` passed the existing animation scenario (1 test). It verifies source pinning, timed persistence, stale revisions, and HTML export; it does not exercise the new replacement UI.
- `git diff --check` passed. Final review found only the requested implementation and its documentation, alongside pre-existing user changes in `Docs/DEVELOPMENT.md` and unrelated untracked plans, all preserved.

## Progress

- 2026-12-04: Inspected the repository knowledge entry points, plan convention, animation UI, source service, and existing animation test. Saved this fresh brief under the repository's required plan location.
- 2026-12-04: Joe chose current-story sources only. Inspected collection, saving, source snapshots, router ownership, compiler text defaults, and the approved E2E runner. Identified the existing distinction between Refresh persistence and Add/Remove persistence; awaiting the replacement choice. Implementation has not started.
- 2026-12-04: Joe chose immediate saving. Completed the proposed API, picker behavior, reset rules, Luna sized packets, and isolated validation plan for whole-plan review. `git diff --check` passed during planning; application tests have not run because no implementation has begun.
- 2026-12-04: Implemented replacement route, service behavior, picker, action layout, and documentation. Python compilation, the existing animation E2E scenario, and whitespace checks passed. No additional permanent tests were added.
