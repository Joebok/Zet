# Remove Fitting Rooms when removing a costume

Status: active, awaiting approval

Related issue: [Zet #256](https://github.com/Joebok/Zet/issues/256)

## Goal and acceptance

- **Delete** and **Put in Closet** remove the same active Dressing and Fitting Room data for the chosen universe, character and phase. Archive the affected rooms, named fits, private templates, boards and workspace images with the rest of the costume removal.
- When removing a base costume, include its base-only room and every room pairing that base with outerwear. When removing outerwear, include each room using that layer across bases in the selected phase. Preserve other rooms, shared source templates, and matching slugs in other phases or universes.
- The Closet receives only the canonical Markdown template. Taking a copy from the Closet, even under the old name, starts with no prior fits or Dressing workspace images.
- Review the affected fits and protected images before removal. Cancel or stale approval leaves active files, the catalog and the Closet intact. If affected work is running, ask the user to stop it or let it finish before attempting removal again.

## Current behavior

- Both choices use `DELETE /api/costumes/{costume_slug}` in `zet/web/app.py`. `ZetApp.delete_costume` stages the optional Closet copy and delegates to `LibraryDeletionService.delete_costume`. The service verifies the canonical template, checks production boards through `template_containers`, confirms catalog image IDs and versions, and archives costume data under `deleted`.
- `FittingRoomService` stores rooms separately at `_state/FittingRooms/<universe>/<character>/<phase>/<base>/<outerwear-or-_>`. The current removal service never visits that tree. The private fit API exposes selection and cancellation, with private images outside the ordinary Inventory confirmation flow. Startup recovery can resume saved fit runs.
- The costume dialog calls `confirmedImageMutation`, whose current confirmation payload lists Inventory images. Reuse its existing catalog confirmation for costume removal and extend only the costume flow to show and bind the additional effects.

## Design and constraints

`FittingRoomService` owns room identity, verified discovery and private work checks. `LibraryDeletionService` owns the combined removal, confirmation recheck and recoverable archive. Wire them through the existing application service construction. Keep the route and browser limited to transport and presentation.

Scan only the relevant phase's room directories using the existing encoding and containment rules. Match exact path identities in both base and layer positions, including rooms created without a production Dressing container. Verify stored scopes against their locations before moving anything. Preserve full room subtrees and archive relative paths so copies remain recoverable. Verify where fit images are written and include any exclusively owned workspace files outside the room through their authoritative storage owner. Never follow reference-image paths as deletion targets.

Use an operation fence that is stable across directory moves. Coordinate fit creation and mutating paths that can admit work, select images, write fit state, or publish changes with removal. Recheck under the fence before any archive move, including the canonical costume and layer where applicable. Follow existing lock order and attempt fencing. Reject active fits, renders, review work and pending publications with a clear retry message. Guard late harvest and recovery against recreating moved state. Keep current production image and Inventory protections.

Use the existing deleted archive for soft removal. Bind confirmation to disposition, costume identity and revision, and the reviewed room and protected-image effects. Use recorded metadata for the check and identify each selected private image by fit and view. Extend costume-specific confirmation compatibly while preserving the shared helper's other callers. Keep fit moves within the same removal operation and make partial failure recoverable. This issue covers removal from the Costumes page. Existing orphan cleanup, character or phase deletion, and rename migration are separate work.

## Luna sized implementation packets

### WP1 | Discover and fence affected rooms

- Dependencies: none.
- Files and interfaces: `zet/services/fitting_room_service.py`, with narrow changes to fit-bound board or workflow entry points if needed for the operation fence.
- Work: expose read-only discovery and protected-effect inspection and a scoped removal fence. Reuse the fit and board identity readers where their contracts match. Verify fit images, active work, proposals and recovery entry points.
- Acceptance: discovery finds base-only and layered scopes and reverse layer matches with no production board. An active or unreadable affected scope fails safely. Neighboring data stays outside the result.
- Validation: disposable isolated fixture with base A, base B, layer L, an unrelated layer, and matching names in another phase and universe. Exercise active-work and concurrent creation or admission cases.
- Status: pending.

### WP2 | Archive rooms through shared costume removal

- Dependencies: WP1.
- Files and interfaces: `zet/services/library_deletion_service.py`, `zet/app.py`, and the existing image confirmation interface where applicable.
- Work: build and recheck the combined effects before moving files. Add room moves to the existing archive flow, preserve catalog checks, and coordinate with the Closet staging path. Track the new moves in failure handling so ordinary exceptions can restore them when safe. If interrupted or restoration fails, retain recoverable files and report the archive location and partial outcome. Preserve existing catalog and Closet recovery behavior.
- Acceptance: both choices remove exactly the reviewed scopes. Stale or missing approval causes no moves. A pre-commit failure during room archiving has a recoverable outcome. Taking the Closet copy under the original slug yields a fresh workspace.
- Validation: disposable service checks for both dispositions, a costume with no fits, a selected private image with no Inventory row, a published Dressing image with usages, and injected move failure.
- Status: pending.

### WP3 | Show and confirm the full effects

- Dependencies: WP2.
- Files and interfaces: `zet/web/app.py`, the costume removal controls in `zet/web/static/zet.js` and `zet/web/templates/index.html` if needed.
- Work: expose the fit summary and selected-image effects through the costume route. Identify the chosen action, affected layers or bases, fit names, and any selected or locked images and recorded usages. Use the reviewed payload on submit. Show a stale review as requiring fresh approval and actionable busy errors without reporting success.
- Acceptance: both buttons preview the same affected data, and Put in Closet explains the template copy. Cancellation, changed effects and blocked work leave active records intact. Success refreshes the Costumes and asset state.
- Validation: disposable browser and HTTP check using prepared images. Run `node --check zet/web/static/zet.js`.
- Status: pending.

### WP4 | Verify and document

- Dependencies: WP1-WP3.
- Files and interfaces: this plan, `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, `Docs/DATA_MODEL.md` and `Docs/CODE_MAP.md` where ownership or lifecycle changed.
- Work: document the archive and scope contract, record observed validation, and archive this plan after implementation is complete.
- Validation: run `npm.cmd run test:e2e -- --grep "character-to-costume|library and narrative authoring"` for the maintained Dressing and costume authoring paths, plus `git diff --check`. Those scenarios do not cover room removal, so use the disposable checks above for acceptance. Keep `ZET_WORKER_MODE=1` and use an isolated library, catalog and queue with prepared results. Review the final diff for unintended changes.
- Status: pending.

## Review decision

Approve archiving the affected Fitting Room data alongside the costume for both actions, with active work blocking removal until it settles or is stopped. This follows the existing recoverable costume removal workflow and keeps the Closet template-only.

## Planning record

Reviewed the merged Closet implementation and fit storage at `ea94ba82`. The plan is ready for review. Implementation and runtime validation are pending.
