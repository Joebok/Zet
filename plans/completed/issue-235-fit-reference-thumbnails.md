# Fitting Room candidate reference thumbnails

Status: complete

Related issue: [Zet #235](https://github.com/Joebok/Zet/issues/235)

## Goal

On a private fit's view page, show the images used by each displayed render prompt. Place the thumbnails immediately below that prompt and below the candidate cards. Fit as many thumbnails as the available width allows before wrapping.

## Current behavior

- [`fitting_room.js`](../../zet/web/static/fitting_room.js) renders the private `fitting-room-board` view directly. It groups occupied slots by `render_request.prompt ?? candidate.prompt` and displays each group in **Render prompt** below the candidates. The group currently has no image previews. This is the submitted-prompt display added in [#228](../completed/issue-228-fit-view-prompts.md).
- [`CharacterAssetContainerService.prepare_candidates`](../../zet/services/character_asset_container_service.py) stores the prompt and its ordered image bindings in each candidate's `render_request`. [`frozen_input`](../../zet/services/render_slot_service.py) copies the image bytes into the candidate's own input directory and records a hash on each binding. Separate candidates can have identical prompt text with different images or identical images stored at different paths.
- `CharacterAssetContainerService.candidate_input` already resolves a captured image by board slot membership, candidate ID and one-based input index. [`FittingRoomBoardService`](../../zet/services/fitting_room_service.py) binds the same board implementation to a private fit. The [Fitting Room router](../../zet/web/fitting_room_router.py) currently serves candidate output images. The shared [`preview_response`](../../zet/web/image_preview.py) serves bounded previews after a route has authorized the source.

## Desired behavior

- An occupied slot with a recorded prompt shows its captured reference images in the order used by that prompt. Each thumbnail has an accessible label identifying its input position and role or view when recorded.
- Slots with matching prompt text and equivalent ordered bindings share one group. The same prompt text with different images, reference roles or input order has distinct slot attribution so a thumbnail cannot be mistaken for a different candidate's input.
- A prompt with zero recorded inputs has no thumbnail row. A missing capture has a compact unavailable label in its position, and other available references and the prompt stay visible. A missing prompt retains the existing slot message.
- Thumbnails sit side by side and wrap within the prompt panel on a narrow screen.
- Interpret “the prompt will use” as the references captured for the prompt shown on the candidate page. For a new or empty board the existing empty state applies. A preview of an unsubmitted future render would be a separate workflow.

## Impact and constraints

The browser continues using the existing fit detail response for prompt and binding metadata. The new image URL carries only fit scope, view, candidate ID and input ordinal. The endpoint serves the candidate's recorded snapshot after checking active universe, private fit and outfit, occupied slot, and containment in its captured-input directory. The board and render request schemas stay the same. Current source choices and templates can change independently of what these thumbnails show.

[ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md) and [ADR 0089](../../Docs/DECISIONS/0089-fitting-room-test-fits.md) govern historical input evidence and private fit ownership. Reuse the shared preview cache. Work from saved records and load only the visible view's thumbnails, with no extra polling, source scan, compilation or render dispatch. A missing preview is a local display state and has no effect on candidate actions.

## Implementation packets

### WP1 - Serve captured input previews for a private fit

- **Dependencies** - None.
- **Files and interfaces** - `zet/services/character_asset_container_service.py`, `zet/services/fitting_room_service.py`, `zet/web/fitting_room_router.py` and existing `zet/web/image_preview.py`.
- **Work** - Add `GET /api/fitting-rooms/fits/{fit_id}/views/{view}/candidates/{candidate_id}/inputs/{index}` as thumbnail delivery. Bind it through the existing universe and fit scope, including optional Outerwear. Share the candidate-input resolver with the existing production route. Extract the existing fit detail's private-container read for reuse so a thumbnail request can inspect a saved board without loading Original, reading the template, or initializing or recovering board state. Resolve the one-based ordinal from the saved request, require the candidate to occupy a slot in the requested view, and verify the resolved image is in the owned candidate input directory. Use the shared card preview response and return a controlled 404 for missing or out-of-scope inputs.
- **Acceptance** - Known private captures return bounded PNG previews. Wrong fit, view, universe or outfit, unslotted IDs, out-of-range ordinals and missing or out-of-directory files return 404. The production captured-input route continues to return its existing inline image response.
- **Validation** - Use a disposable isolated API fixture with distinct images and two fits to check image identity, response bounds, scope and missing-input cases. Run Python syntax checks on the edited modules. The maintained S2 scenario in WP3 checks the existing production caller.
- **Status** - Complete.

### WP2 - Render wrapped reference strips below prompts

- **Dependencies** - WP1's scoped URL and one-based ordering.
- **Files and interfaces** - `zet/web/static/fitting_room.js`, `zet/web/static/zet.css`, and the associated asset query versions in `zet/web/templates/index.html`.
- **Work** - Group by prompt plus the ordered captured image hashes and displayed binding metadata, including role and view. Ignore per-candidate snapshot filenames when comparing captures. Keep a candidate with inputs lacking reliable hashes in its own group. Render the group under its slot attribution and prompt, with a compact, wrapping row of lazily loaded images and no empty row for zero inputs. Use the existing fit query scope and the group's candidate IDs to construct URLs. If a shared group's representative copy is unavailable, try another slot with the same saved binding before showing the unavailable label. Preserve input order and the existing page activation guard.
- **Acceptance** - The ordinary four-slot run with equivalent inputs shows one prompt and one reference row. Identical text with changed images or binding order yields accurate groups. Thumbnails fit across desktop and wrap on narrow screens without horizontal overflow. A missing image leaves available siblings, the prompt and candidate controls usable.
- **Validation** - Run `node --check zet/web/static/fitting_room.js`. Use disposable Playwright checks on the real fit view route for layout, slot attribution, binding order, empty and missing states, and view navigation.
- **Status** - Complete.

### WP3 - Verify the affected workflows and document the result

- **Dependencies** - WP1 and WP2.
- **Files and interfaces** - [Dashboard UI, Fitting Room](../../Docs/COMPONENTS/DASHBOARD_UI.md#fitting-room) and [current maintenance routes](../../Docs/CODE_MAP.md#current-maintenance-routes). Record the route and file ownership where the code map covers Fitting Room and record observed check results here.
- **Work** - Run the approved baseline under `ZET_WORKER_MODE=1`. Review the final diff, update the Fitting Room documentation, and archive the plan after validation.
- **Acceptance** - Existing production Character review and Dressing still pass S2. Direct fit view checks cover the thumbnail behavior absent from S2. Record exact results and any validation gaps.
- **Validation** - `npm.cmd run test:e2e` and `git diff --check`. Confirm the isolated fixture uses prepared responses.
- **Status** - Complete.

## Validation

S2 covers the production Character review's frozen input links and the production Dressing journey. The [maintained baseline](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) does not cover private fit reference thumbnails. Use a disposable fit fixture to check captured base and dressed references with distinct images, Rotate's reversed binding order, grouping and slot attribution after a source changes, no recorded inputs, a missing snapshot, and a completed candidate that still displays when a former source is unavailable. Inspect a wide and a narrow viewport with enough thumbnails to demonstrate wrapping. Exercise both private API scoping and the actual view route. Use prepared data and the existing test stack.

## Risks and alternatives

Using current selections would make saved prompts display the wrong images after a source changes. Grouping by per-candidate paths would repeat the same four-slot prompt even when each capture has identical bytes. The ordered hashes and descriptive bindings allow compact grouping while retaining a reliable candidate-specific URL for each available copy.

## Progress and decisions

- Implementation complete. The preview route uses the existing card preview response and the shared candidate input resolver.
- Inspected the fit view, candidate preparation and capture, existing input resolver, shared thumbnail delivery and maintained baseline at `6562eac0`.
- The plan scopes the feature to the existing candidate prompt display. FRONT and Doll-dressing without a dressed reference can still have a captured base input, so display is driven by the saved list rather than by the mode name.

## Final results

Implemented the scoped preview endpoint, shared captured-input resolution, and responsive reference strips. Updated the Fitting Room dashboard documentation.

Validation passed: JavaScript syntax, Python AST and imports, git diff --check, and all 20 approved E2E scenarios (2.5 minutes). Disposable checks verified private capture resolution, invalid indices and views, out-of-directory rejection, 480-pixel preview bounds, browser image loading, distinct binding groups and narrow layout. The browser check used the actual page controller with mocked fit data and image delivery. A full live fit run was not dispatched. No permanent tests or dependencies were added.
