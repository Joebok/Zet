# Body-Reference Fitment Override

**Status** Complete, ready for review
**Issue** [Zet #322](https://github.com/Joebok/Zet/issues/322)
**Base** `origin/main` at `1f478fb5`

## Goal

Let an operator set technical fitment clothing per character phase in the governing `Character.md`. The Android case in #322 should compile a Body-Reference prompt with no fitment-clothing section. Use the existing Body-Reference **Edit governing Character.md** action and the existing prompt preview and generation paths.

## Current behavior

- `load_body_reference_section_data` in [pipeline_compiler_support.py](../../zet/services/pipeline_compiler_support.py) selects `TECHNICAL_MODESTY_LAYER` from [Prompt_Global_Sections.md](../../Config/Prompt_Global_Sections.md). Youth takes precedence. Recognized adult feminine and masculine presentations have their own defaults. Elder and other cases use the general default.
- [Run_Body_Reference_Jobs.py](../../Scripts/Run_Body_Reference_Jobs.py) consumes the selected section. The V2 template emits a fixed Fitment clothing heading in generation and analysis. Generation also writes a V1 compatibility artifact with a fixed heading. The static checklist and generated review notes assume default clothing.
- Container prompt compilation, container template-review previews, and local Body-Reference callers all share the same compiler. Local Qwen generation also passes the result through `LocalBodyReferenceService._qwen_prompt`, which independently requests a fitment shell. This affects the submitted prompt as well as previews. Non-FRONT renders can use a published Body-Reference as an identity and proportion anchor.
- The [Source Editor](../../zet/services/source_editor_service.py) validates complete marked Character files using the onboarding schema. [Prompt_Section_Metadata.json](../../Config/Prompt_Section_Metadata.json) already supports optional sections, so older masters can continue to open and save without adding a block.

## Acceptance criteria

| Fitment Override in the governing character phase | New Body-Reference prompt |
| --- | --- |
| Section absent, empty, or whitespace only | All three forms pass template validation and compile the same phase/presentation default with its existing global source attribution. |
| Authored clothing instructions | Emits the authored clothing in place of the entire default. The prompt source map points to the override in the actual Character source. |
| Standalone `none`, ignoring surrounding whitespace and case | Omits the heading and clothing instructions. The sentinel does not appear in rendered prose. |

A valid legacy `Character.md` can be loaded, validated, and saved with no Fitment Override markers. The editor preserves their absence. Users can keep using the compiler default without editing or migrating an existing template.

These rules apply to FRONT and anchored views, the container preview and submitted prompt, the V2 analysis prompt, and the V1 generation artifact. A locked or previously prepared candidate keeps its captured prompt and bindings. Editing the current master affects the next new compilation. The override is explicit per character phase, including for Androids. Head, Assembly, Dressing and species settings retain their existing contracts.

## Implementation packets

### 1. Expose the optional Character section

- **Dependencies** None.
- **Files** `Shared_Library/Characters/_Shared/Character_Template.md`, `Character_Template_Instructions.md` in the same directory, and `Config/Prompt_Section_Metadata.json`.
- **Work** Add an empty `BODY_REFERENCE_FITMENT_OVERRIDE` block under Body Reference, with a Fitment Override heading and instructions outside the markers. Set `optional_section: true` and `required_content: false` in section metadata. Keep the shared onboarding and Source Editor validators as the authority for accepting templates that omit it. Document the three values and show the block for manual insertion into an older master. Use regular section authoring and the existing Source Editor with its save and conflict checks. Read new shared-template copies and saved Wizard drafts through their existing paths.
- **Acceptance** A fresh shared template exposes the section. An otherwise valid older master passes Analyze and Save without the markers, and inserting or clearing the section works in the existing editor.
- **Validation** Run `npm.cmd run test:e2e -- --grep "Character template editor saves|Character Wizard resumes"`. Use a disposable editor check to analyze, save, and reload an otherwise valid older master with no Fitment Override block. Confirm there is no missing-section diagnostic and Save adds no markers. Then add and clear the section through the same editor.
- **Status** Complete.

### 2. Resolve fitment once in the Body compiler

- **Dependencies** Packet 1.
- **Files** `zet/services/pipeline_compiler_support.py`, `Scripts/Run_Body_Reference_Jobs.py`, and `Config/Prompt_Templates/body_reference_v1.md` and `body_reference_v2.md`.
- **Work** Resolve the marked section from the same parsed Character source or captured template overlay as the remaining Body sections. Keep the existing `TECHNICAL_MODESTY_LAYER` prompt slot and use the override's source record for authored text. Use the existing static prompt substitution and source-map path. Derive heading presence from the selected fitment text for each compiled view, including a view with no applicable override lines. Keep the standard view conditioning for prose, and interpret only a whole-section `none` as the omission control. Remove the unconditional clothing references in V2 style guidance so the fitment section supplies the clothing directions.
- **Acceptance** The acceptance table holds for the compiler and its source maps. An absent or blank override resolves to the default. A standalone `none` leaves no heading, clothing text, marker or unresolved placeholder. Other Body sections keep their existing output.
- **Validation** Compile disposable fixture copies with an absent block, blank block, authored prose, and mixed-case `none`. Assert that the absent and blank fixtures compile identical fitment text and global source attribution for all four default selections. Verify generation plus analysis, FRONT and BACK, V1 output, and source spans.
- **Status** Complete.

### 3. Honor the resolved prompt through generation and review

- **Dependencies** Packet 2.
- **Files** `zet/services/local_body_reference_service.py`, `zet/services/character_asset_container_service.py`, `Scripts/Run_Body_Reference_Jobs.py`, and `Config/Prompt_Review_Checklists.json`. Verify the callers in `character_container_prompt_service.py`, `character_container_text_preview_service.py`, and the local render-slot adapter.
- **Work** Use the compiled prompt as the sole clothing specification in the Qwen wrapper. Keep anchors scoped to identity and proportions, with the compiled target controlling fitment. Replace clothing assumptions in generated checklists and Body QA with checks against the supplied specification, keeping the existing stance and anatomy checks. For container Luna Review, use the existing per-candidate requirements input for captured Body specifications so a current master edit cannot apply its fitment to older images. Keep the existing visual criteria for historical candidates with no captured prompt.
- **Acceptance** Preview and prepared request agree for equivalent Body inputs. An anchor with default clothing cannot create a clothing requirement for a target using `none`. Mixed-generation candidates are reviewed against their respective captured specs. Retry and selection/locking continue to use the existing frozen request and publication paths.
- **Validation** Run `npm.cmd run test:e2e -- --grep "Character Body and Head candidates capture"`. In a disposable fixture with prepared responses, change fitment after preparation and verify a fresh preview and request, the frozen retry, and review with candidates from both settings. Verify an existing completed candidate can still be selected and locked after changing the master.
- **Status** Complete.

## Validation and documentation

Validation passed with `npm.cmd run test:e2e -- --grep "Character template editor saves|Character Wizard resumes|Character Body and Head candidates capture"` (3 scenarios). A disposable Python 3 compiler-support check covered absent, blank, custom, and mixed-case `none` values, source attribution, and all four default variants. The first focused E2E attempt caught invalid JSON after the checklist edit. The trailing comma was corrected and the rerun passed. The current-master versus mixed-generation Luna review path was updated but its model interaction was not exercised. `git diff --check`, Python compilation for the changed compiler and service modules, and JSON parsing for the changed configuration files passed. No permanent tests or dependencies were added.

Updated [Prompts](../../Docs/COMPONENTS/PROMPTS.md) with the source and compiler contract. The existing code-map ownership remains accurate, so it needed no change.

## Risks and decisions

- The heading and Qwen wording follow the compiled selection. V1 and V2 templates use a conditional heading placeholder.
- Adding a phase-specific marked section uses the current template format and avoids a library migration or per-species policy. Existing masters gain the override when the operator adds it through the editor.
- Frozen prompts, ordered inputs, and existing saved-image policy remain authoritative. Follow [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md) for changes to finished-image handling.
- Keep the change within template authoring, Body prompt compilation and fitment-specific review. Reuse the approved test scenarios and disposable fixtures.

## Progress and results

Implementation and documented validation are complete. Existing templates without the optional section continue to validate by the existing optional-section policy. Fitment compilation uses global defaults for absent or blank sections, Character source text for authored overrides, and omits fitment for standalone `none`. Approved E2E scenarios and disposable compiler checks passed. A live Luna review was not run. The plan is archived for review.
