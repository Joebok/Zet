# Faster candidate board loading

Help Joe open a Dressing view quickly even with many costumes and few finished images. This completed plan for [issue #269](https://github.com/Joebok/Zet/issues/269).

## Findings and scope

[Board activation](../../zet/web/static/character_asset_container.js) waits for costumeOptions before loadDetail. The picker uses only name, slug and costume_type. [GET /api/costumes](../../zet/web/app.py) calls _costume_payload for every template. Each call asks for turnaround rows and sorted Dressing sources to find previews. With 20 costumes that means 20 calls to each provider even on an empty board. Actual elapsed time remains unmeasured.

[The container route](../../zet/web/character_asset_container_router.py) also receives prompt_view. [prompt_freshness](../../zet/services/character_asset_container_service.py) reads detail and compiles once per distinct set of eligible prompt options under the container lock before returning. Empty boards skip compilation. One finished image can trigger it. This affects other character containers too.

## Proposed design

- Add an opt-in choices projection to GET /api/costumes using ZetApp.list_costumes and the existing CostumeService ordering. Skip preview construction entirely. Keep the default response for the gallery and source editor. Preserve name and slug resolution, optional outerwear and invalid selection handling. Avoid a cache that could hide edits.
- Measure the remaining wait before changing prompt checks. Prefer removing redundant work while preserving when Earlier prompt appears. If that requires changing notice timing or persistence, bring measurements and a revised proposal back for review.
- Follow [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md). Keep stored notices advisory, captured prompts intact and selection and locking independent of source drift. Preserve scope, publication recovery, revision and abort guards, progress rules and action validation. No schema changes or new dependencies.

## Implementation packets

### WP1 - Establish the baseline (complete)

No dependencies. Use a disposable isolated fixture following [Testing](../../Docs/Testing.md). Trace character_asset_container.js through app.py and character_asset_container_service.py. Compare empty, partly filled and full views with the same wardrobe, then vary wardrobe size. Record first open and median of five repeat opens from click to usable controls, first visible thumbnail when present, request durations, response sizes, preview provider calls and prompt compile counts.

Inspect mountCandidateBoard callers in web/static including candidate_board.js, minor_characters.js, image_generation.js and narrative.js, plus Fitting Room delegation. Check direct entry and in-app switches. Record which share each slow step. Validate with browser Network and Performance traces and disposable server timings. Accept when the delay can be assigned to specific requests or browser work.

### WP2 - Remove picker preview work (complete)

After WP1, implement the choices contract in zet/web/app.py and request it in costumeOptions in zet/web/static/character_asset_container.js. Apply to other board pickers only where the same fields suffice. Keep the current lookup before detail so an invalid layer cannot open a different board silently.

Validate with isolated GET requests for both projections and repeat WP1. Require zero preview provider calls for choices, identical ordered options, unchanged default previews and correct base and layered navigation. Test an absent costume and a rapid scope switch.

### WP3 - Address any measured shared delay (complete)

After WP2, compare detail with and without prompt_view on the same disposable data. Trace compile_prompt and nested detail reads in zet/services/character_asset_container_service.py. If repeated reads dominate, reuse already validated data within the same locked request only where scope and recovery semantics match. Keep distinct inputs separate. Skip this change if no safe measurable gain exists. Avoid changing the shared candidate_board_component.js unless traces implicate it and the plan is revised.

Repeat WP1 on Dressing and a non-Dressing character board. Check equal and changed prompts, unavailable sources, review, selection, locking and active job settlement. Require identical notices and saved prompts with no additional polling.

### WP4 - Verify and document (complete)

After WP2 and the WP3 decision, run npm run test:e2e including the character-to-costume workflow in tests/e2e/fast.spec.mjs and git diff --check. Use disposable checks only for extra cases. No live jobs or permanent scenarios.

Report before and after timings on the same fixture. Require a repeatable improvement beyond run variability and investigate regressions before delivery. If the picker improves but opening remains slow, report the remaining measured bottleneck. Update Docs/COMPONENTS/LOCAL_CHARACTERS.md and Docs/COMPONENTS/CANDIDATE_BOARD.md only for changed contracts. Record results and move this plan to plans/completed when complete.

## Planning validation

Reviewed source paths and the approved workflow scenario at 8c43927d. No runtime measurements or implementation yet.

## Implementation record

Joe approved implementation in chat. WP1 and WP2 used an isolated Playwright
fixture with one costume and with 20. The 20-costume fixture had the same board
contents in both runs. The costume picker now skips preview construction and
requests the existing template list without scanning local assets for counts.

WP3 also applied the template listing without asset counts to Dressing prompt
compilation and Fitting Room template lookup. The prompt compiler uses one list
for both layers. Body, Head, Assembly, Minor Characters, Image Generation and
Narrative do not use this Dressing picker. The shared component, prompt
comparison, and stored notice behavior needed no changes. With one completed
image and one costume, the final measurements put median detail at 9 ms for
Dressing and 8 ms for Assembly. With prompt_view those became 116 ms and 198 ms
respectively. The remaining check still compiles once per distinct set of
eligible options. It supplies the comparison used by the Earlier prompt notice.

### Isolated timings

Times are milliseconds. Medians use five opens after the first measured open.
Board timing includes Playwright click and visibility checks. The thumbnail
measurement waits for the first image to finish loading.

| Wardrobe and board | First measured open before / after | Median open before / after | Median first thumbnail before / after |
| --- | ---: | ---: | ---: |
| 1 costume, empty | 192 / 138 | 183 / 146 | N/A |
| 20 costumes, empty | 952 / 195 | 976 / 180 | N/A |
| 1 costume, one completed image | 362 / 387 | 317 / 275 | 342 / 309 |
| 20 costumes, one completed image | 1038 / 298 | 1492 / 273 | 1530 / 333 |

For the empty board and 20 costumes, the median picker request dropped from
447 ms to 9 ms and its response from 12879 to 1276 bytes. For the 20-costume
board with one image the median detail request dropped from 245 ms to 124 ms.
These browser observations cover empty and partially filled boards.
In a separate server-side check with 20 costumes and eight copied candidate
records sharing the same prompt options, median picker work fell from 641 ms
to 3 ms and prompt freshness detail from 167 ms to 40 ms. Both paths compiled
once per request. This check used the former enriched listing for comparison.
Browser opening with eight candidates and independent rapid-scope timing were not sampled.

Disposable checks confirmed ordered picker parity, no asset scan on the choices
path, a preview in the default response, navigation by costume and outerwear
name, and handling an unavailable costume. The existing workflow exercised
generation, review, selection, publication and opening a saved board.

Final validation passed. npm run test:e2e ran all 20 approved isolated scenarios and git diff --check reported no whitespace errors.
