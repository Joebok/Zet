# Character and costume template organization

Simplify character and costume templates so Joe and AI tools can edit them more easily. Preserve the generated prompts that already work well.

## In scope

- Reorganize and simplify the shared character and costume templates.
- Include a brief editing guide in each template covering tags and section formatting.
- Plan a one-time migration of all current canonical character and costume masters in both production and test libraries, preserving authored content. Archives, deleted sources, and frozen job inputs are excluded, as Joe chose.
- Investigate compiler-added view wording, including JSON configuration, and recommend where each kind of guidance belongs.
- Preserve every generated instruction and its applicability. Whitespace and instruction order may change to support a simpler template layout.
- Break implementation into Luna sized work packets with files, dependencies, acceptance checks, and validation after the design is settled.

## Current evidence

- [Prompt compilation documentation](../../Docs/COMPONENTS/PROMPTS.md) identifies marked sections, view conditioning, generation/analysis variants, and ordered image bindings as compilation inputs.
- [View wording configuration](../../Config/Prompt_View_Text.json) has per-view rules for Body Reference, Assembly, and Dressing. [Shared compiler support](../../zet/services/pipeline_compiler_support.py) adds screen/near/far-side terminology and mannequin head/body alignment wording in Python. [Costume compiler](../../Scripts/Run_Costume_Dressing_Jobs.py) adds further orientation/reference rules. These rules are shared by task and view rather than authored for an individual character.
- Shared sources live in [Characters/_Shared](../../Shared_Library/Characters/_Shared/), including character/costume templates, editing manuals, and retired-section files.
- [Section parser](../../Scripts/Compile_Character_Template.py) selects named sections independently of the surrounding Markdown headings. [View conditioner](../../zet/services/view_conditioning_service.py) supports tags within general fact sections, but section defaults and head/body domains must survive any consolidation.
- [Character Wizard](../../zet/services/character_wizard_service.py) validates marker names and order against its saved baseline. Both authoring manuals also require preserving marker order. A structural change must account for saved interviews and review/edit consumers.
- Repository configuration identifies production as `E:/Zet/Zet_Library_v5/`; Test's `Zet_Runtime_Test/config.test.toml` and [release management](../../zet/scripts/manage_test_release.py) both identify `E:/Zet/Zet_Library_Test/`. Active production release configuration still needs confirmation before migration apply.
- Read-only inventory on 2026-12-02 found 8 character and 19 costume masters in production, and 11 character and 12 costume masters in Test: 50 current files across all immediate universe character-phase directories. These counts must be refreshed during implementation. Broad filename discovery also found frozen pipeline inputs and deleted archives; those are not current masters.
- [CharacterSourceService](../../zet/services/character_source_service.py) groups facts and overrides separately from suppression, and has a separate view/orientation selection. [Costume compiler normalization](../../Scripts/Run_Costume_Dressing_Jobs.py) treats fact and view sections differently when deriving equipment and visibility rules. [Container template review](../../zet/services/character_container_template_service.py) has explicit editable-section lists. A merge must preserve these contracts rather than concatenate section bodies blindly.
- [Minor Character templates](../../zet/services/minor_character_templates.py) have an independent schema under `MinorCharacters/`, and do not use the character/costume shared templates. Their inclusion would need a separate scope decision.
- [PathService](../../zet/services/path_service.py) resolves shared character/costume templates from the release's repository `Shared_Library`, not from each universe. Update that source once, and migrate current universe masters separately. The disposable [E2E seed](../../tests/library/README.md) is also separate from the persistent Test library and must be kept compatible with existing scenarios.

## Settled output contract

Joe permits changes to whitespace and instruction order. Preserve every instruction, its scope by task/view/render mode, and its reference meaning. Reordering attachment bindings is not authorized by this decision.

The comparison must account for instructions and their applicability rather than compare whole prompt strings. Treat missing instructions, added generation instructions, lost visibility restrictions, changed side translations, and altered image citations as failures. Preserve repeated instructions unless a later decision permits removing them.

## Agreed simplification

**Consolidate related sections.** Joe chose consolidation over keeping the current section structure. Reduce the number of places an author must edit while preserving every instruction and its workflow applicability. Update affected compiler, wizard, validation, source-selection, and review consumers as needed.

Use workflow-oriented headings and a brief editing guide outside emitted sections. The proposed merge candidates are body descriptions, costume descriptions, equipment descriptions, and Assembly requirements/general/view instructions. Preserve separate sections when they serve distinct operations, such as Head Edit phase changes and review criteria. Exact merge groups depend on the consumer audit: approval to consolidate is not approval to broaden instruction applicability or eliminate repeated instructions.

The guide must explain one fact per bullet, general versus tagged applicability, the supported view aliases and head/body domains, anatomical sides and spatial annotations, costume render modes, section formatting, and where shared workflow wording lives. Keep it brief and link the full manuals. Literal reserved marker examples can be parsed even inside Markdown examples, so author the guide without introducing extra executable controls or emitted prompt prose.

## Agreed shared guidance ownership

**Keep generic instructions centrally owned.** Joe chose shared ownership for camera, orientation, and reference-binding guidance. Character/costume facts and exceptions belong in the editable masters. The brief editing guides will explain this boundary. Any ownership moves within the shared sources require comparison evidence.

Head Image Edit has its own operation/task wording in [the compiler](../../Scripts/Run_Head_Image_Edit_Jobs.py), [task template](../../Config/Prompt_Templates/head_image_edit_v2.md), and [operation template](../../Config/Prompt_Templates/head_image_edit_operations.md). The JSON is not the sole owner of all active view instructions. Catalog species rules and global pose/modesty/style inputs must also retain their existing scope.

[Body Reference's final wrapper](../../zet/services/local_body_reference_service.py) adds a shared full-body/anchor instruction after the static compiler runs. [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py) calls that wrapper for active requests, and the declared preview service calls it too. Compare these final prompts as well as static compiler artifacts; do not assume the compiler output file is the complete production prompt.

| Guidance | Observed owner | Agreed ownership |
| --- | --- | --- |
| Camera/view definitions and workflow orientation locks | View JSON plus shared compiler helpers | Central shared configuration/helpers |
| Head rotation operations and common crop constraints | Head operation/task Markdown and compiler input guidance | Central task Markdown and compiler contract |
| Body render/anchor instructions | Body service wrapper | Shared service, included in the audit |
| Ordered image roles, citations and reference interpretation | Pipeline compilers and shared prompt contract | Compiler/service boundary |
| Character anatomy, hairstyle, garment design, visibility and exceptions | Character/costume masters | Consolidated editable templates |

The audit should document active consumers and provenance for each injection. Relocating universal prose from Python to existing shared Markdown/configuration is optional only when it directly clarifies ownership within this task and passes the same instruction comparison; no general compiler refactor or invented universal rule is implied.

## Migration boundary and safeguards

**Current masters only.** Joe chose all present `Characters/<character>/<phase>/Character.md` and sibling `Costume_*.md` sources in every universe of the production and persistent Test libraries. Refresh discovery using configured universe roots and existing path/discovery rules rather than recursively changing matching filenames.

Leave archived/deleted sources, saved wizard baselines, accepted overlays, pending-review evidence, frozen job inputs/retries, completed prompts, images, Inventory/catalog data, and queue state unchanged. Old-format saved work needs compatibility at its read/accept boundary; acceptance must retain current-master revision checks and must not restore the old file layout. Independent Minor Character templates are outside the named shared character/costume schema.

Propose a dry-run CLI backed by a focused service. It should produce per-file diffs, preimage hashes, a manifest of changed/no-op/blocked files, and instruction comparison results. Before applying, verify a byte-for-byte backup and recheck the reviewed preimages under existing template write fences. Stop on concurrent edits, unsupported source structures, or unexplained instruction changes.

Apply to Test first, verify it, then apply the separately reviewed production manifest. Use atomic per-file writes and a durable journal because a multi-file library update is not atomic. A repeat apply must be a no-op for completed files; resume or restore only verified journal entries, and never overwrite a subsequent human edit. Runtime release and library schema must remain compatible through rollout and rollback.

## Constraints

- The plan itself did not authorize execution. Joe subsequently approved implementation, code publication, Test deployment and the Test migration. Joe subsequently approved production rollout; both migrations are complete.
- Follow [the project plan convention](../README.md), [prompt ownership](../../Docs/COMPONENTS/PROMPTS.md), and the [existing validation policy](../../Docs/Testing.md).
- Preserve custom content, universe isolation, ordered image bindings, frozen requests and retries, and completed-image production records.
- Use existing approved E2E scenarios and disposable checks. Permanent tests or new scenarios require Joe's explicit approval.
- Research stays in this chat using one agent, as requested by the repository instructions.

## Implementation status

Joe approved short role subheadings. Local implementation and isolated validation are complete. The shared reader preserves logical compiler roles and source locations; wizards and section editing use physical role spans. Shared templates, manuals and the existing E2E seed use the grouped layout. No generic view wording was moved or changed.

The [rollout record](character-costume-template-organization/rollout.md) contains concrete manifests, verified backup/diff locations and validation. All 20 existing E2E scenarios passed, along with 88 final-prompt comparisons and disposable migration checks. Compatible code is deployed to both runtimes. The approved migrations completed for all 23 Test and 27 production masters. Live editor, fresh-prompt, completed-image and browser checks passed on both. All work packets are complete.

## Target template layout

The following layout is proposed for whole-plan review. Metadata stays at the top, followed by a short editing guide. Put active workflow material first and retained supporting material afterward. Preserve authored content in older sections; this task does not authorize deleting legacy facts or rewriting their wording.

| File | Editing order | Consolidation rule |
| --- | --- | --- |
| Character | Identity metadata and guide; Body; Head Edit; Assembly; supporting identity/expression/scene material | Combine Body description groups and Assembly instruction groups where their consumer scopes are preserved. Keep Head front description, preservation, phase changes, reference guidance, expression guidance and review criteria separate when their operations differ. |
| Costume | Identity metadata and guide; Costume description; Equipment/jewelry/props; supporting identity/scene material | Combine related fact/view description groups. Include anti-drift lines in the same description only when normalization, review and source-selection roles can be retained. |

Prefer existing section identifiers for surviving groups. Keep distinct sections where a different generation, analysis, normalization, or source-selection role makes a merge unsafe. Do not combine all identity or Head Edit text merely because it describes the same feature. WP1 records the exact old-to-new mapping and any necessary retained boundaries before code changes.

Illustrative costume content within a consolidated description, using existing supported tags:

```markdown
* The coat is dark green wool with brass buttons.
* [rearish] The rear hem covers the belt.
* [b] Do not reveal the front closure in the rear view.
```

This example demonstrates the editing style; it is not text to insert into existing masters. Every existing instruction remains independently traceable. Preserve directive state at former section boundaries: head/body domain, visibility defaults, canonical-only state, render modes, and generation/analysis variants must not leak into the next merged fragment. Preserve image-binding order even when prose moves.

## Compatibility and rollout

Read both existing and consolidated templates during rollout. Keep format recognition and conversion in one focused backend owner used by compilation, validation, authoring and migration; do not scatter alias maps through web routes. Update source maps to point to actual post-migration lines and retain enough provenance to verify old instruction roles. Keep the strict section parser's malformed/duplicate marker checks.

Saved interviews and reviews retain their original evidence and baselines. Translate supported old-format edits at the existing accept/save boundary, then validate the consolidated result against the current master and revision. A proposal based on an outdated master must use the existing conflict/rebase/restart behavior rather than overwrite migrated text. Unknown or ambiguous old structures produce a located blocker, not guessed content.

Ship compatible runtime code before migrating persistent libraries. The migration does not automatically deploy code. Test and production must each be running compatible code when their manifest is applied. A rollback must either use code that reads the consolidated schema or restore the verified matching source backups before starting an older runtime; do not alter the library path-format version for this Markdown-only change.

## Implementation steps

The [Luna sized work packets](character-costume-template-organization/work-packets.md) specify ownership, dependencies, acceptance checks, and validation for WP1-WP10. They are units for sequential work by one agent.

| Packet | Result |
| --- | --- |
| WP1 | Exact merge/consumer map and a private comparison baseline |
| WP2 | One shared format/conversion boundary with preserved directive scope and source provenance |
| WP3 | Body and Assembly adapters preserve final generation and analysis instructions |
| WP4 | Costume adapters preserve normalization, all dressing modes, and ordered references |
| WP5 | Editing, wizards, source selection and reviews handle the consolidated schema and saved work |
| WP6 | Shared templates, brief guides, manuals and existing E2E seed use the approved layout |
| WP7 | Dry-run, apply, resume and restore tooling for current masters |
| WP8 | Isolated validation and completed-image checks pass |
| WP9 | Approved Test migration, then separately approved production migration |
| WP10 | Affected knowledge, validation record and completion accounting |

## Validation and acceptance

**Instruction comparison.** Capture baseline output before any compiler/template change. For every discovered master, compare applicable instruction occurrences and effective scopes before/after on private copies. Normalize whitespace and allow block reordering; retain wording, negation, qualifiers and repeated occurrences. Compare complete generation and analysis/review outputs, including the final Body wrapper, with the same metadata, runtime modes and declared or copied references. An unordered bag of words or an AI judgment alone is insufficient.

Use all eight views where supported for source applicability. Exercise Body text/anchor modes, Head FRONT text/source/phase-change and derived views, Assembly, and the three costume render modes. Include a disposable case with different head/body directions when that input is supported. Compare image roles, order and citations separately. Use source-map spans and an explicit instruction mapping when a paragraph is split or a heading moves; review every unmatched instruction. Report inapplicable/blocked cases explicitly. Never generate missing source content to make a comparison pass.

**Current records.** Use a disposable copy containing one representative completed candidate/publication. Verify its stored prompt, inputs, selected/locked state and publication behavior survive the master migration without recompilation or a lineage gate. Test stale saves, saved interviews/reviews, interrupted migration, second-run no-op, and restore after a subsequent human edit. All test outputs stay outside the normal library and queue.

**Existing checks.** Run the focused approved Character/costume, template editor, Character Wizard, Costume Wizard, and source-consumption scenarios after their respective packets. Run `npm.cmd run test:e2e` once for integration and `git diff --check` after edits. Repair fixtures/assertions only to preserve their approved purpose. Existing E2E does not prove all-view prompt equivalence or migration recovery, so use disposable checks for those gaps. The optional live Narrative/model/render check remains separately requested.

**Completion.** All discovered in-scope current masters are changed or already compliant, every blocker is resolved, comparisons pass, and Test/production manifests and verified backups are recorded. Brief guides are excluded from model prompts. Existing shared generation/analysis instructions, reference bindings, saved attempts and finished records are preserved. Record a blocked or partial rollout honestly; do not mark implementation complete after dry-run alone.

## Impact and knowledge owners

Affected backend areas are shared section loading/conditioning, the four active character compilers and final Body wrapper, source selection, onboarding validation, wizard assembly, template review/edit acceptance, and migration tooling. `zet/web` should only need a small presentation adjustment if a surviving section label changes; reusable conversion and file discovery belong in services/scripts.

Update [Prompts](../../Docs/COMPONENTS/PROMPTS.md) for syntax and ownership, [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md) for authoring/review compatibility, [Data Model](../../Docs/DATA_MODEL.md) for schema/migration boundaries, [Invariants](../../Docs/INVARIANTS.md) for preserved contracts if affected, and [Code Map](../../Docs/CODE_MAP.md) for the new owner/CLI. Keep shared authoring manuals authoritative for detailed syntax and brief template guides concise. Add a short ADR if the shared format boundary or persisted schema choice is a durable design change; update Testing only with observed results.

## Risks and boundaries

- Merging differently scoped sections can change which instructions a consumer sees. WP1 must preserve these roles or retain a meaningful boundary; adding a new tag language requires a separate scoped decision.
- Costume normalization currently removes or rewrites selected lines based on source section, labels and equipment presence. Compare effective output after normalization, including existing suppression behavior; moving text must not reactivate or discard instructions.
- Generic rules may contradict or repeat current authored text. Preserve observed behavior and report contradictions. Deduplication, paraphrasing and prompt-quality tuning are outside this plan.
- Preserve custom metadata, unmarked authored notes, compatible older sections, unknown text, line-ending conventions, and reference tokens. Unsupported structure blocks the affected apply rather than losing content.
- Source hashes and line numbers will change. Existing revision conflicts remain real; finished-image source differences follow ADR 0045's persistent FYI policy.
- No new production dependency, permanent test scenario, live model call, broad compiler refactor, independent Minor Character redesign, or automatic deployment is included.

## Verification record

Planning used read-only code/configuration inspection and a current-master inventory. Implementation and Test verification are recorded in the rollout document. Existing E2E, disposable prompt/applicability, migration recovery, transport and live Test checks passed to the extent recorded there. The final plan remains active for the outstanding production rollout, rather than treating Test completion as completion of both libraries.

## Final results

Completed on 2026-12-02. Shared character/costume templates use consolidated physical groups and brief editing guides while compilers retain logical roles and instructions. Generic view instructions remain centrally owned. Source editing, section links and wizard assembly preserve the grouped layout.

All 50 current masters are migrated: 23 Test and 27 production. Both libraries' postimages match their reviewed manifests. The production release suite passed all 20 approved E2E scenarios, and earlier disposable checks passed 88 final-prompt/reference comparisons plus migration recovery and transport checks. Live API/browser checks passed; representative finished records and image bytes were preserved. No permanent scenario or live model check was added.

Production is running `35204f2`; Test is running `aa175c8`. Verified backups, diffs and completed journals are retained in each runtime's `state/template-migrations/character-costume-layout-20261202` directory. The rollout record owns exact hashes, boot IDs and evidence locations. No outstanding work or blockers remain.
