# Scene import and authoring skill

Status: complete; implementation and verification finished 2026-12-01.
Related issue/specification: none.

Create a reusable authoring skill and a Zet import workflow for a music video storyboard. The output should create a story with ordered scenes, break each scene into a backdrop and groups of interacting characters or objects, and preserve the staging inputs for further work in Narrative Scenes.

## In scope

- Plan a scene import format and workflow for stories containing multiple scenes.
- Plan an associated skill or rules that produce that format from storyboard work.
- The authoring skill or rules produce a portable file. The user selects that file in Zet to review and import it; direct submission from a local Codex skill is not the chosen handoff.
- Preserve each scene's component breakdown and authored staging inputs.
- Populate the full scene and subscene authoring inputs on import, including direction, subjects, action, staging, physical context, and framing. The user selected full authoring inputs rather than an outline; visual references are reviewed before prompt generation.
- Allow import with unassigned image references. Preserve element names, appearance descriptions, target memberships, and staging; flag unassigned references for review in Zet.
- Import a revised storyboard file as a separate story, leaving the earlier story untouched. Importing the identical file again opens its existing destination instead of duplicating it.
- Store final composition as written staging instructions, including relative positions, scale, depth, and overlap. Arrange actual image layers later in Zet.
- Investigate reuse of the Adventure Log candidate importer without assuming its older contract meets this need.
- Use the active Narrative workflow and universe-scoped NarrativeStories storage.

## Out of scope

- Music timing, timecodes, lyric cues, and musical cues. The user selected visual authoring only.
- Numerical layout plans and automatic layer placement before images exist.
- Updating an existing story from a revised file, creating missing visual assets, and automatically generating prompts or images during import.

## Current behavior

- [Narrative records](../../zet/models/narrative.py) already represent ordered story scenes, scene elements, and backdrop, subscene, and assembly targets. Target inputs include narrative, staging, physical context, framing, membership, and visual overrides.
- [The candidate importer](../../zet/services/narrative_candidate_import_service.py) imports one Markdown candidate into an existing story. It creates a backdrop, one combined subject subscene, and a final assembly. It preserves provenance and review notes, and resumes interrupted imports without dispatching generation.
- The importer combines subject groups into staging text. It does not create a separate subscene for each authored interaction group.
- Story animation is a separate existing workflow with ordered shots, durations, transitions, and locked image snapshots. This import covers visual authoring only.
- [The source parser](../../zet/services/scene_candidate_source_service.py) reads configured Adventure Log Markdown sources; [the existing API](../../zet/web/narrative_router.py) imports a selected candidate from one of those sources. A portable storyboard file or paste workflow would need its own input boundary.
- `NarrativeSceneService.save_element` permits named subjects, props, and environments with appearance text and no image binding. New explicit asset bindings are validated; an import can therefore preserve descriptions while leaving reference choices for review. Repeated participants are represented by scene-local elements and target memberships.
- `NarrativeAssemblyService.bind_layers` requires an available element image or a completed target candidate for every bound layer. Planned placement before image creation cannot be imported as an ordinary bound layer without changing that contract.
- [Narrative documentation](../../Docs/COMPONENTS/NARRATIVE.md) owns this workflow. `NarrativeSceneService.create_scene`, `save_element`, and `create_target` own current authoring validation and defaults; `NarrativeRepository` owns atomic record writes and usage tracking. Atomic individual writes do not make an entire story import atomic.
- The Narrative overview in `narrative.js:loadPageContent` already offers New Story. `narrative.html` supplies its dialogs, and `zet/app.py` constructs the focused Narrative services. These are the proposed integration points.
- [Testing](../../Docs/Testing.md) now documents twenty approved fast E2E scenarios, superseding older four-scenario descriptions in some guidance. The named Narrative authoring and interview/prompt/render journeys in `tests/e2e/fast.spec.mjs` cover surrounding behavior; there is no maintained storyboard file import scenario.

## Open questions

None remain. Joe accepted the complete plan on 2026-12-01. Routine serialization, request naming, and UI details may be adjusted during implementation within these boundaries.

## Agreed design

### Authoring file and skill

Use a versioned UTF-8 JSON file, with a story title and brief and an ordered list of scenes. Use file-local keys for element membership and component identity; the server assigns Zet record IDs. Reject unsupported versions, duplicate keys or identities, invalid memberships, unsupported fields, wrong types, and invalid canvas values with errors that identify the affected field. Do not silently drop authoring input.

| File content | Narrative destination |
| --- | --- |
| Story title, brief, ordered scenes | Story record and scene order |
| Scene title, intent, setting, camera, perspective, lighting, style, canvas and style inheritance | Existing scene authoring fields |
| Named subjects, props and environments with appearance descriptions | Scene-local elements |
| Backdrop description and staging | A backdrop target |
| Each group of interacting subjects or objects, with explicit members | A separate subscene target |
| Action, emotion, pose, gaze, arrangement, contact, framing, transparency, subscene aspect ratio and optional visual overrides | Existing target authoring fields |
| Written final composition and staging | Final assembly target authoring fields, with no bound image layers |

The authoring skill must explain how to split a scene into renderable parts. Keep subjects that touch, exchange objects, or require coordinated poses in the same group; use separate groups for independent action. Keep appearance in element descriptions and pose/action in target fields. Distinguish visible participants from people mentioned only for continuity. Preserve continuity constraints in the applicable intent, appearance, narrative, or staging field.

Keep the skill and portable rules together in a repository-owned `Config/LLM_Skills/scene-storyboard/` folder with `SKILL.md`, a format reference, and a complete example file. Make the rules usable as instructions in another assistant and as a Codex skill. They must not depend on access to Zet or invent library IDs. Personal installation is a separate user action; the importer itself is deterministic and makes no AI calls.

### Dashboard review and import

1. Open Narrative Scenes in the desired universe and choose Import storyboard beside New Story.
2. Select the JSON file. Show its title, ordered scenes, component groups, authored inputs, and unassigned-reference notes in an expandable review.
3. Validate on the server before creating records. Cancellation leaves the library unchanged. Clear field errors prevent import; unassigned image references remain review notes.
4. Confirm import to create the story, scene elements, backdrop and group targets, and one final assembly target per scene. Preserve written composition; leave image bindings and assembly layers empty for later work.
5. Open the imported story and keep reference review notes accessible on the relevant scene. Existing editing, reference selection, prompt writing, rendering, and assembly controls continue the workflow.

Treat file content as data and display it as escaped text. The input contract contains no executable actions, arbitrary filesystem paths, candidate records, locks, source snapshots, or jobs. Client filenames are display metadata only.

### Identity, repeat imports and recovery

Use the exact source bytes' SHA-256 digest as the import identity within the selected universe. The same bytes reopen the associated completed story even after edits in Zet. Changed bytes, including formatting changes, create a separate story. The preview must explain whether it will create or reopen a story.

Retain the original source file and a small import receipt containing the digest, format version, status, and created-record associations. Resolve associations within the current universe. If the completed destination was deliberately deleted, treat the receipt as stale and allow a fresh import rather than reporting success against a missing story.

Validate the entire file before writing. During commit, hold the Narrative workflow lock and reserve stable destination identities before creating records. Record progress so the same file can resume after an I/O failure or restart. Never report success for a partial import or recreate an already completed element or target. Stop for review if an incomplete destination has been changed outside the import; do not overwrite intervening edits. Partial imports must have an explicit incomplete state and a retry action through the import dialog.

Use Narrative authoring validation and `NarrativeRepository` persistence. Reuse the old candidate importer's reservation/provenance ideas where helpful; keep its Markdown source discovery and existing behavior intact. Do not create a second shared import framework unless actual duplication requires a small helper.

## Acceptance checks

- Import a disposable storyboard with two ordered scenes. At least one has a backdrop, two separate interaction groups, and final assembly instructions.
- After reload, every supplied scene/element/target authoring field, group membership, and composition instruction remains available and editable in its expected place.
- Unassigned image references do not prevent import. Their names and appearance text remain intact, and review notes remain accessible.
- Preview and cancel create no story. Invalid input produces actionable errors without creating records.
- Importing identical bytes again opens the original story and preserves later local edits and images. Revised bytes create a separate story and leave the earlier story unchanged.
- An interrupted import resumes without duplicate records; a modified incomplete destination produces a reviewable conflict. Imports remain isolated between universes.
- Import creates no AI work, generated images, selections, locks, or invented image layer sources. Existing Narrative workflows remain usable afterward.

## Impact and constraints

Backend ownership is a focused import service exposed through `ZetApp`; routes and browser code handle transport and presentation. Format parsing and import transitions stay outside `zet/web`. Store import receipts and source artifacts with universe-owned Narrative workflow data, using portable references and existing atomic write helpers.

Affected knowledge owners are [Narrative](../../Docs/COMPONENTS/NARRATIVE.md), [Data model](../../Docs/DATA_MODEL.md), and [Code map](../../Docs/CODE_MAP.md). Add a short ADR for the durable file contract, create-only revision policy, and import identity/recovery decision, following [the ADR convention](../../Docs/DECISIONS/README.md). Update architecture or invariants only if their existing rules need clarification. Follow the [UI style guide](../../Docs/UI_STYLE_GUIDE.md) for review controls and local feedback.

Preserve universe isolation, image ownership, existing selections/locks, and ordered bindings. New import data must not expose arbitrary library paths. Use existing dependencies and Python 3; verify any fallback Python interpreter before using it. No production dependencies or permanent test coverage additions are authorized.

## Implementation work packets

Packets WP1-WP5 are implemented in the current working tree and awaiting verification and review. WP6 documentation is updated; final verification remains. These are Luna sized units for one implementer; they do not authorize delegation. Proposed filenames were retained.

### WP1 - File contract and validation

- Dependencies: accepted plan.
- Files/interfaces: new `zet/services/narrative_storyboard_format.py`; `Config/LLM_Skills/scene-storyboard/references/import-format.md`.
- Work: define version 1 fields, required inputs, bounded file/text/collection sizes, defaults, and scene-local key rules. Parse and validate with existing dependencies; reuse canvas and authoring constraints. Return a normalized authoring payload and field-addressed errors.
- Acceptance: preserve all supported authoring fields and order; reject unknown or invalid input without touching storage. Do not accidentally coerce strings, booleans, or numeric values into unrelated types.
- Validation: disposable parser checks for a representative multi-scene input and malformed inputs; no permanent tests. Verify validator and format reference agree.

### WP2 - Durable import and recovery

- Dependencies: WP1.
- Files/interfaces: new `zet/services/narrative_storyboard_import_service.py`; new `zet/repositories/narrative_storyboard_import_repository.py`; `zet/services/narrative_scene_service.py`, `zet/repositories/narrative_repository.py`, and `zet/app.py` only where integration or shared validation requires changes.
- Work: implement read-only preview and confirmed import, digest identity, universe-local receipts/source preservation, stable record associations, incomplete status, retry fencing, and exact-byte reopen behavior. Reuse authoring defaults/validation and repository writes; keep existing candidate imports working.
- Acceptance: all acceptance checks concerning stored fields, duplicates, revisions, recovery, existing edits, and universe isolation pass. No protected image data is altered.
- Validation: disposable isolated-service checks using a temporary library and prepared fixture configuration; inject one mid-import failure and resume. Use the verified Python 3 interpreter. Do not construct an app against the normal library.

### WP3 - HTTP import boundary

- Dependencies: WP2.
- Files/interfaces: `zet/web/narrative_router.py`; focused routes under `/api/narrative` for preview and commit.
- Work: transport the selected file and its expected digest to the focused service. Revalidate bytes, selected universe, destination status, and preview consistency at commit. Return structured field errors, warnings, and the created/reopened story ID. Bound request size and do not accept a client filesystem path.
- Acceptance: preview is read-only; stale or changed input requires a fresh preview; request ownership cannot cross universes. Errors preserve actionable field locations.
- Validation: disposable HTTP checks through the isolated existing FastAPI fixture, covering preview/cancel, valid import, malformed data, stale preview and one universe boundary case.

### WP4 - Narrative import review UI

- Dependencies: WP3.
- Files/interfaces: `zet/web/static/narrative.js`, `zet/web/templates/narrative.html`, and `zet/web/static/narrative.css` only for necessary presentation.
- Work: add Import storyboard beside New Story, file selection, expandable preview, local errors and progress, confirmation/cancel, retry or reopen, and navigation to the destination. Render persistent reference/incomplete-import notes with the affected story or scene.
- Acceptance: review exposes group membership and all authored inputs; cancel is harmless; successful import opens the story; duplicate submit creates no duplicate story. Review remains usable with keyboard controls and the existing responsive shell.
- Validation: disposable browser walkthrough on the isolated E2E fixture; syntax check using the repository's established JavaScript check method. Run `npm.cmd run test:e2e -- --grep "library and narrative authoring|narrative interview, prompt, render"` for surrounding maintained regressions.

### WP5 - Authoring skill and portable rules

- Dependencies: WP1; verify against WP2-WP4 before completion.
- Files/interfaces: `Config/LLM_Skills/scene-storyboard/SKILL.md`, its format reference, and `examples/`.
- Work: package the rules, component grouping guidance, continuity discipline, required field explanations, export instructions, and a complete two-scene example. Explain unassigned references and how to import the result in Zet. Keep one format reference shared by the skill and portable instructions.
- Acceptance: another assistant can produce the expected file using these instructions without inspecting the repository or knowing library IDs; example output validates and imports with the intended groups and staging. Do not generate unsupported render prompts or timing data.
- Validation: validate and import the example through the isolated workflow. Review the skill using the applicable skill-creator guidance during implementation; any smoke output uses prepared authored data rather than live model calls unless separately requested.

### WP6 - Documentation and final verification

- Dependencies: WP2-WP5.
- Files/interfaces: `Docs/COMPONENTS/NARRATIVE.md`, `Docs/DATA_MODEL.md`, `Docs/CODE_MAP.md`, one new ADR and its index, and this plan.
- Work: document the file import entry point, data ownership, receipt/recovery behavior, skill location, known limits, and verified commands. Record results and review the complete diff for unintended changes.
- Acceptance: the plan and owning docs match observed behavior; no unrelated source, production library, queue, dependencies, or permanent test scenarios changed. Archive the plan only after implementation is complete.
- Validation: `git diff --check`; focused approved scenarios from WP4; disposable acceptance checks from WP1-WP5. Broaden the test run only if failures or new concerns justify it. Do not run the optional live Narrative check.

## Validation

Observed: `git diff --check`, `node --check zet/web/static/narrative.js`, Python compilation for changed service/router/app modules, and the skill creator's `quick_validate.py` passed. Disposable service verification imported the two-scene example, checked persisted scene/group records, confirmed identical bytes reopen the same story, confirmed changed bytes create a separate story, and injected a mid-import write failure before successfully resuming without duplicates. Additional disposable checks rejected invalid versions, duplicate properties, and invalid aspect ratios; verified universe isolation; and confirmed edits to an incomplete import stop recovery. The existing focused E2E scenarios `library and narrative authoring save and reload through the dashboard` and `narrative interview, prompt, render, retry, and final assembly persist` both passed (2/2). A temporary isolated browser scenario passed file selection, preview, confirmation, navigation, and reference-note review, then was removed. Recovery checks story title/brief and owned scene, element, target, and image-work fields before resuming; malformed receipts stop with an actionable error. Choosing a different file clears the previous preview and disables import.

Existing authoring and production scenarios cover regressions around this feature. Disposable checks cover the new import behavior; no permanent coverage expansion is proposed. Importing the example alone will verify compatibility, not the quality of arbitrary assistant-authored storyboards.

## Risks and implementation latitude

- Narrative storage commits individual files atomically. Multi-record recovery needs explicit ownership and progress tracking; do not assume a successful first write means a complete import.
- Exact-byte identity is intentionally simple. Reformatting JSON creates a separate story, and review must make that consequence clear.
- External assistants can still produce invalid or incomplete files. The format reference, complete example, actionable errors, and review step make corrections possible; import must not silently fill missing creative decisions.
- A readable import preview does not prove every field survived persistence. Verify a representative imported scene after reload and check its stored authoring fields.

## Progress and decisions

- Interview choices: full authoring inputs; visual authoring only; file selected through Zet; unassigned references allowed; changed files create separate stories; final composition stored as written instructions.
- Research: verified Narrative records, candidate import/parser, authoring CRUD, assembly binding constraints, repository persistence, app wiring, overview UI, and approved testing guidance. Older documentation counts differ; current testing ownership documents twenty fast scenarios.
- Joe accepted the complete plan on 2026-12-01. WP1-WP5 and documentation are implemented. Service import, retry, identity, format validation, skill structure, static checks, and surrounding Narrative E2E scenarios passed.
- The accepted implementation and validation scope is complete. The temporary browser scenario was removed; no maintained test scenario or dependency was added. Final diff review and `git diff --check` passed.
