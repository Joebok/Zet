# Omit the fantasy-species bullet from Human Body Reference prompts

Status: complete

Issue: [Zet #292](https://github.com/Joebok/Zet/issues/292)

## Goal

Omit the built-in `Fantasy-species features.` bullet from every newly compiled Human Body Reference prompt. The reported example is Veyra, Adult, in Space at `FRONT_LEFT_3_4`. Apply the rule through the shared compiler so previews, prepared renders and analysis variants agree.

## Current behavior

- Veyra's current phase master in the configured Space library declares `Species: human` (stored with backticks). Space has no `_state/Species.json` at that library root, so it inherits the bundled Human definition. This was checked read-only.
- [The bundled catalog](../../Config/Species_Render_Rules.json) supplies the literal as a Human Body Reference negative rule. The reported wording is emitted as a list item. [SpeciesCatalog](../../zet/services/species_service.py) resolves canonical IDs, labels, aliases and legacy metadata. An empty field defaults to Human. Edited universes load a complete saved catalog, so an existing override can still carry the old default after a seed update.
- [body_reference_species](../../zet/services/pipeline_compiler_support.py) converts catalog guidance to prompt metadata and source-map pointers. [The Body Reference compiler](../../Scripts/Run_Body_Reference_Jobs.py) passes the negative metadata to both [current](../../Config/Prompt_Templates/body_reference_v2.md) and [compatibility](../../Config/Prompt_Templates/body_reference_v1.md) wrappers. The wrappers already support an empty value.
- [The container prompt service](../../zet/services/character_container_prompt_service.py) applies the Qwen formatting used for Body Reference. The preview and candidate preparation both call it through [CharacterAssetContainerService.compile_prompt](../../zet/services/character_asset_container_service.py). Retries dispatch the existing candidate's captured request. The literal has a single tracked source in the bundled catalog.

## Desired behavior

- Newly compiled Human prompts omit the obsolete bullet in every view, including the reported three-quarter view. The rule follows the resolved `human` ID, covering aliases, legacy field names and the blank legacy fallback.
- Human ear geometry, view guidance and other custom negative instructions still compile. Non-Human positive, negative and per-view guidance still compile with their catalog provenance. Empty negative guidance produces clean prompt text and no source-mapped prose for the omitted rule.
- Existing universe catalog files and previously captured candidate prompts, retries and locked-image records retain their stored content.

## Impact and constraints

Keep the default in `Config/Species_Render_Rules.json` and compatibility handling at the Body Reference species projection in `zet/services/pipeline_compiler_support.py`. Keep catalog resolution, validation, editing and persistence with `SpeciesCatalog`. The compiler drives both active container callers and compatibility consumers without changes to their interfaces, the static wrappers, or queue and render services.

Follow the [universe catalog contract](../../Docs/DECISIONS/0053-universe-species-catalog.md), [character prompt documentation](../../Docs/COMPONENTS/PROMPTS.md#species-in-body-reference), and [finished-image source policy](../../Docs/DECISIONS/0045-finished-image-source-policy.md). The storage schema, universe selection and ordered image bindings are unaffected. This issue covers catalog-generated wording. Independently authored template prose stays under the existing source-editing workflow.

## Implementation packets

### WP1 - Remove the default and handle existing catalog copies

- **Dependencies.** Plan approval.
- **Files and interface.** `Config/Species_Render_Rules.json` and `body_reference_species` in `zet/services/pipeline_compiler_support.py`.
- **Work.** Make the bundled Human negative list empty. After resolving the catalog ID and before formatting the negative metadata, omit only the legacy `Fantasy-species features` entry for `human`. Compare the whole trimmed line case-insensitively, allowing the old sentence's optional final period. Use a filtered list for compilation so the catalog's stored data and other guidance remain intact. Let the existing renderer handle the empty metadata.
- **Acceptance.** The Human generation and analysis outputs omit the bullet while retaining ear geometry. A saved override containing the obsolete entry plus a distinct custom rule emits the custom rule with its original catalog pointer. A non-Human control retains its negative and view guidance. Explicit unknown species still raises the existing compile error.
- **Validation.** Run a disposable verified-Python-3 compiler check with `ZET_WORKER_MODE=1`, a development fixture config and temporary output. Cover explicit Human, blank Human fallback, a Human alias in a saved catalog, and an Elf alias as control. Use `FRONT_LEFT_3_4` and FRONT as representative views across local generation, local analysis and compatibility generation, with the reported view also checked after Qwen formatting. Check prompt and source map, then verify the override file bytes remain identical.
- **Status.** Complete.

### WP2 - Verify the container workflow and record the change

- **Dependencies.** WP1.
- **Files and interfaces.** `Docs/COMPONENTS/PROMPTS.md` and this plan. Exercise the existing container compile and prepare paths with the isolated fixture.
- **Work.** Compare a fresh Human preview and a newly prepared candidate for the reported view. Check the saved request at the transport boundary and use a fixture with a pre-fix prompt to confirm existing candidate reads and retry preserve the captured text. Document the Human rule in the prompt component, record the actual checks and archive the plan when complete.
- **Acceptance.** Fresh preview and candidate requests omit the old bullet. A completed fixture candidate can still be selected and locked with its captured prompt. The existing retry and species settings flows continue to work.
- **Validation.** Run `npm.cmd run test:e2e -- workflow-character-upstream-images.spec.mjs workflow-character-recovery.spec.mjs workflow-universe-species.spec.mjs` and `git diff --check`. The approved upstream scenario generates, selects and locks a Body candidate with an ordered source. The recovery scenario covers retained requests and retry fencing. The species settings scenario covers catalog save and revision fencing. Use disposable assertions for the precise Human text, source-map and captured-prompt checks because those existing scenarios do not assert them.
- **Status.** Complete.

## Validation and decisions

Planning used fetched `origin/main` at `8ae1bc7a` in the isolated branch `codex/issue-292-human-species-prompts`. A disposable compiler probe reproduced the bullet and its negative-rule provenance in local generation, local analysis and compatibility generation, and confirmed it survived Qwen formatting. The same probe reproduced the issue with a saved catalog containing an additional Human negative rule. The Elf alias control retained its negative guidance and far-ear view instruction. The probe used a temporary development fixture and made no render requests.

A seed update fixes Space's current fallback case. Filtering the one legacy entry at the compiler boundary also covers previously copied catalogs while preserving their authored guidance without migrating them. A broad text filter would also affect authored template text and lose the rule's species context.

The Human seed, existing-catalog filter, and component documentation are implemented. A disposable compiler check confirmed the Human rule is absent from local generation, local analysis, the blank-field fallback and compatibility compilation. The existing scenario checks passed for upstream Body candidate generation/locking, recovery/retry fencing, and species settings revision fencing. A focused override probe confirmed that the custom Human negative instruction and catalog provenance remain, while the original universe catalog bytes stay unchanged. The [approved testing baseline](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) supplies the existing scenarios. No permanent tests or scenarios were added, and no live render was requested or run.

## Final results

The bundled Human negative list no longer contains the obsolete fantasy-species instruction. Fresh compilation filters the legacy line from saved Human catalogs and preserves other species guidance. Plan packets WP1 and WP2 are complete. The requested existing E2E scenarios and disposable compiler checks passed. No permanent test, dependency, deployment or live render was added or performed.
