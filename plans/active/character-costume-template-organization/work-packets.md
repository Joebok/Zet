# Character and costume template work packets

This supports the [canonical plan](../character-costume-template-organization.md). These are Luna sized packets for one implementer. Implementation began after plan approval. Existing files named below are ownership entry points; new files are explicitly proposed.

## WP1 - Freeze the consumer map and comparison baseline

- Dependencies: plan acceptance and explicit instruction to begin implementation.
- Files: `Scripts/Compile_Character_Template.py`; `zet/services/{prompt_template_service,view_conditioning_service,character_source_service,character_container_template_service,character_container_text_preview_service}.py`; the four active compilers; final Body wrapper; `Config/Prompt_{Section_Metadata,Task_Bundles,View_Text}.json`; shared template/manual files. Record the merge table beside this plan and disposable baseline outputs under ignored `test-results/`.
- Work: refresh canonical discovery in both configured persistent roots and the E2E seed; verify runtime identities before choosing apply targets; trace each proposed section merge through generation, analysis, normalization, source selection, validation and AI review. Enumerate active view injections and their source/consumer. Do not treat unused historical constants as active rules without a caller.
- Work: capture pre-change instruction occurrences, effective task/view/mode scope and ordered bindings using read-only sources and private output directories. Include static artifacts and actual final Body prompt wrapping. Record existing invalid/unavailable cases rather than filling missing facts.
- Acceptance: exact old-to-new section mapping, retained role boundaries, compatibility cases and comparison inputs are recorded. Assembly consolidation is a clear candidate; body/costume/equipment merges require consumer evidence. Any need for new authoring syntax or changed supported operations returns for a scoped decision.
- Validation: inspect the mapping against source callers; run disposable source applicability and baseline compiler checks with a verified Python 3 interpreter. Record the actual script/command and outcomes. Do not run app construction against production simply to collect previews.
- Status: complete.

## WP2 - Implement one shared format boundary

- Dependencies: WP1.
- Files: proposed `zet/services/character_template_layout_service.py`; existing `Scripts/Compile_Character_Template.py`, `zet/services/prompt_template_service.py`, and `zet/services/view_conditioning_service.py` only at their required integration boundaries. Keep old/new mapping in one owner.
- Work: implement deterministic old/new format recognition, lossless structural conversion and shared normalized section access. Retain strict malformed/duplicate marker rejection. Carry actual source positions and former instruction roles through normalization; never make the editor display invented duplicate source text.
- Work: materialize or reset effective domain/default/canonical-only/mode state at merge boundaries using existing supported controls. Preserve metadata, notes, legacy content, placeholders and ordered image tokens. Retain a distinct section if preserving its role would otherwise require new syntax.
- Acceptance: old and consolidated inputs represent the same instruction occurrences and scopes, conversion is deterministic, and converting an already compliant file is a no-op. Ambiguous sources return located diagnostics.
- Validation: disposable old/new conversion and source-map checks on private copies, covering defaults, canonical-only text, mixed domains, mode annotations, repeated bullets, references and unsupported input. Run `git diff --check`.
- Status: complete.

## WP3 - Adapt Body and Assembly compilation

- Dependencies: WP2.
- Files: `Scripts/Run_Body_Reference_Jobs.py`, `Scripts/Run_Character_Assembly_Jobs.py`; related `Config/Prompt_Templates/{body_reference_v2,character_assembly_v2}.md`; `zet/services/{pipeline_compiler_support,character_container_prompt_service,character_container_text_preview_service,local_body_reference_service}.py` only where needed.
- Work: consume consolidated sections without changing generic view, pose, species, modesty, style, head/body join or anchor rules. Preserve the final Body wrapper. Apply the shared format boundary to any retained producer that consumes these changed sections.
- Acceptance: before/after generation and analysis instruction comparisons pass for all supported views, Body text/anchor inputs and Assembly inputs; citations/order are unchanged. Existing old sources still compile.
- Validation: disposable WP1 comparison checks and `npm.cmd run test:e2e -- --grep "character-to-costume"`; inspect actual emitted text and source maps; `git diff --check`.
- Status: complete.

## WP4 - Adapt costume normalization and dressing modes

- Dependencies: WP2; WP1 costume role map.
- Files: `Scripts/Run_Costume_Dressing_Jobs.py`; `Config/Prompt_Templates/{costume_dressing_v2,costume_rotation_v1}.md`; `zet/services/{costume_render_mode_service,costume_mode_conditioning_service,costume_no_reference_service,local_costume_post_render_service}.py` only where changed section access requires it.
- Work: preserve current label/equipment/visibility normalization and suppression while consuming consolidated descriptions. Preserve render-mode filters, head/body direction handling, source/target rotation wording and reference contracts. Do not change the view JSON's working instructions as incidental cleanup.
- Acceptance: all three modes retain their applicable generation/review instructions and actual ordered image meanings. Moved lines do not activate suppressed stubs or disappear. Required and optional section behavior is preserved.
- Validation: disposable before/after checks for every costume master and supported view/mode with declared references where appropriate; one real copied-reference transport case; `npm.cmd run test:e2e -- --grep "character-to-costume|Costume Wizard"`; `git diff --check`.
- Status: complete.

## WP5 - Preserve editing, authoring and review operations

- Dependencies: WP2-WP4.
- Files: `zet/services/{source_editor_service,template_validation_service,character_onboarding_service,costume_service,character_wizard_service,character_wizard_sections,costume_wizard_service,costume_wizard_sections,character_source_service,character_container_template_service,local_template_revision_service,local_post_render_prompt_service}.py`; `Config/Prompt_Section_Metadata.json`. Inspect retained private-trial consumers before changing their shared inputs. Web labels only if necessary.
- Work: use the shared format boundary for schema checks, wizard assembly, explicit editable-section lists and selected-source groups. Preserve Head Edit's operation-specific sections. Handle saved old baselines/proposals without rewriting their evidence or bypassing current-master conflicts. New/accepted master text uses the consolidated layout.
- Acceptance: create/edit/save, source selection, wizard resume/publication and review/correction operations retain their purpose. No operation restores removed section layout, accepts a stale review, broadens a selected source group, or changes frozen requests.
- Validation: `npm.cmd run test:e2e -- --grep "Character template editor|Character Wizard|Costume Wizard|Character workflows consume"`; disposable old-session, stale-review, Head Edit operation and scope-selection checks; `git diff --check`. Repair existing assertions only to retain their approved purpose.
- Status: complete.

## WP6 - Publish the source-controlled template layout

- Dependencies: WP3-WP5. Keep this coherent with their consumers; do not leave a shared template/schema mismatch.
- Files: `Shared_Library/Characters/_Shared/{Character_Template,Costume_Template,Character_Template_Instructions,Costume_Template_Instructions}.md`; the existing Traveler character/costume seed under `tests/library/Test/Characters/Traveler/Adult/`; named existing E2E response fixtures/assertions only if needed for unchanged tasks.
- Work: apply the WP1 mapping, put active workflows first, simplify labels/examples, and include a concise editing block in each shared template. Explain existing tags, section boundaries, one fact per bullet, domains/sides, costume modes and shared guidance ownership. Link the full manuals. Preserve existing source content during conversion and keep repeated instructions.
- Acceptance: guides are readable without opening another file for basic edits, compile to no model instructions, and contain no accidental reserved controls. New wizard/onboarding templates and accepted edits use the same shape. Existing seed tasks remain valid.
- Validation: template parser/validator checks and disposable guide-exclusion/placeholder checks; focused authoring scenarios from WP5 and `git diff --check`.
- Status: complete.

## WP7 - Build the one-time migration tool

- Dependencies: WP2 and settled WP6 format.
- Files: proposed `zet/services/character_template_migration_service.py` and `zet/scripts/migrate_character_templates.py`; reuse existing configured discovery, atomic-write and template-lock helpers. Reuse the converter from WP2 rather than copying its logic.
- Work: design read-only report/dry-run, explicit apply, resume and guarded restore operations. The report names resolved library/universe paths, every in-scope master, schema state, hashes, per-file diffs, comparison results and blockers. The tool must not recurse into archives, pipeline inputs, drafts or unrelated Markdown.
- Work: require reviewed manifest identity and verified backups; recheck all preimages and runtime compatibility under the appropriate existing locks. Stage all proposed content before writes. Journal atomic per-file commits, verify resulting bytes, and retain resumable state. An apply/restore must refuse to replace a later human edit.
- Acceptance: Test/production manifests cannot be mixed, a changed file invalidates its reviewed apply, repeated apply is a no-op, interrupted work can resume, and guarded restore reproduces the verified originals. Blocked files are counted and never silently skipped as complete.
- Validation: use the new CLI's documented help/report/apply/resume/restore commands on disposable library copies, including a forced interruption and concurrent edit. Record exact command syntax once implemented. `git diff --check`.
- Status: complete.

## WP8 - Complete isolated integration validation

- Dependencies: WP3-WP7.
- Files: disposable checks under ignored `test-results/`; existing approved E2E scenarios and seed. No new permanent test/scenario.
- Work: run the WP1 instruction comparison against every inventoried master and applicable contexts using private copies. Verify the final prompt boundary, source maps, mode/domain conditioning, ordered bindings and absent guide prose. Validate one representative completed candidate/publication without changing its prompt, inputs, lock or selectability.
- Work: cover saved old work, conflict handling, partial failure/resume, no-op reapply and guarded restore. Read back the full changed-file diff for unrelated changes.
- Acceptance: no unexplained added/missing instruction, changed scope, binding difference, lost authored text or unresolved current-master blocker. Existing workflows pass. Explicitly name any unavailable compiler/input case; it must be resolved before claiming full migration success.
- Validation: disposable comparison/migration checks; `npm.cmd run test:e2e`; `git diff --check`. No live inference or optional live Narrative check. Broaden or repeat checks only for new changes/failures.
- Status: complete.

## WP9 - Apply reviewed Test and production manifests

- Dependencies: WP8, compatible approved runtime rollout for each target, and Joe's explicit approval of the concrete target manifest before any persistent-library apply.
- Files: only discovered current character/costume masters in `E:/Zet/Zet_Library_Test` first, then `E:/Zet/Zet_Library_v5`; backup/journal/report locations chosen outside scanned masters and recorded in manifests.
- Work: refresh target discovery and hashes, produce final diffs, verify backups and coordinate a brief pause of template authors/writers. Use separate manifests and approvals. Apply Test, verify current-master counts and representative editor/preview/finished-record behavior, then prepare production for review. Keep model services idle for these checks.
- Acceptance: every target master is migrated or already compliant; excluded historical and production records are untouched; post-apply checks pass and rollback data is verified. A Test failure prevents production apply. If a target lacks compatible code, stop its apply and report the required runtime action.
- Validation: the implemented CLI's final report/verification commands and representative read/preview checks on the approved target. Keep write effects confined to approved masters and migration bookkeeping. Record actual outcomes for both libraries.
- Status: pending - compatible release and target-manifest approval required.

## WP10 - Synchronize knowledge and close implementation

- Dependencies: update documentation as its owning packet lands; final closure requires WP9.
- Files: `Docs/COMPONENTS/{PROMPTS,LOCAL_CHARACTERS}.md`, `Docs/{DATA_MODEL,INVARIANTS,CODE_MAP,Testing}.md` only where affected; a short ADR if warranted; this plan and supporting records.
- Work: document the canonical section/conversion owner, concise-guide/full-manual boundary, shared injection sources, compatibility behavior, CLI and migration/rollback limits. Record exact observed commands, manifest counts, blockers and remaining caveats. Avoid duplicating complete schemas.
- Acceptance: a reader can locate authoring rules, compiler owners and migration evidence without this chat. Claim complete only after every scoped master is accounted for and all required validation passes. Move the plan and its supporting directory to `plans/completed/` together and verify their relative links.
- Validation: Markdown link/whitespace checks, final diff review and `git diff --check`. Do not commit, push, deploy or create a PR without separate authorization.
- Status: in progress - knowledge updated; final closure waits for WP9.
