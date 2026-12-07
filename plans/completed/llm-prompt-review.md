# LLM and image-generation prompt review

Status: complete; local implementation and authorized Dev review completed on 2026-12-06.

Wrap-up revision: approved by Joe on 2026-12-06. R01-R09 record the isolated Dev execution and closure; WP01-WP18 retain the original implementation scope and evidence.

Related evidence: [Dressing and Assembly image-identity investigation](luna-review-image-identity.md).

## Goal

Review and update active Zet LLM requests and final image-generation prompts so each model receives clear, complete instructions and only the information needed for its task. Keep UUIDs, board slots, filenames, hashes, seeds, batch history and repeated provenance in Zet's operational records.

Improve task clarity and image attribution while preserving creative intent, reference bindings and saved production evidence. Prompt length is a diagnostic, not a target that justifies losing requirements.

## In scope

- Review authoring, interviews, observations, template edits, image assessments, ranking and Inventory metadata in workflows with current reachable producers. Include system instructions, task text, response schemas, captions and any context appended at publication.
- Review final positive and negative image prompts, deterministic reference/placement instructions and configured prompt additions across active Character, Costume, Minor Character, Narrative, reconstruction and Image Generation workflows.
- Start production review improvements with Dressing and Assembly, using the completed investigation. Review other domains on their own contracts; the two-board experiment does not establish their visual-label needs.
- Review a compatibility producer only when a current workflow or supported saved continuation reaches it. Exclude processes Joe identifies as no longer used, even if scripts, role cards or configuration remain. Do not revive retired processes.
- Apply changes to newly prepared requests. Preserve saved prompts, captured inputs, pending jobs, frozen retries and creative source files.

Joe approved this plan and explicitly asked for implementation on 2026-12-05. The 2026-12-06 AGENTS instructions additionally authorize staging Live/Test data into isolated dev sessions, running the selected checkout there, provider processing through AI_Proxy, and cleanup of dev copies including selected/locked images. Live/Test source data remains read-only. Joe approved implementation on 2026-12-05 and the Dev wrap-up on 2026-12-06. Work packets are sequential units for one agent; merging, publication and Live/Test deployment remain separate actions.

## Out of scope

- Recipe Lab QA, as Joe identified this process as no longer in use. Its remaining script, configuration and role entries do not bring it into this review.
- Other retired or unreachable processes, including Scene Builder, the traditional character-generation path and pilot prompt-generator workflows.

## Current behavior and evidence

### Dressing and Assembly reviews

The linked investigation completed sixteen fresh AI_Proxy calls. Visible image headers plus distinct text labels gave a positive pilot signal on Vess Dressing; text-only changes still produced a reference substitution. Subsequent deployed-build reviews reproduced both attribution errors on build `1d1ee591`, before these prompt changes. The authorized Dev review in R02 validated four copied-board cases against the current worktree, including later Draft candidates. Results are scoped to those cases, not a broad reliability claim.

[`review_images_with_luna`](../../zet/services/local_image_ranking_service.py) currently puts candidate IDs and slots in the prompt, embeds the current generation prompt, and appends captured and current reference evidence. Its response schema requests candidate IDs. These are verified construction paths, not proof that every field caused the observed errors.

### Shared instructions can reintroduce metadata

[`llm_skill_service.compose_request`](../../zet/services/llm_skill_service.py) appends repository guidance and serializes caller `llm_context` into the system instructions. It also retains module hashes and request provenance outside the instruction text. Audit the final composed request because a clean producer prompt alone cannot establish a clean model input.

The repository [contract adapter](../../Config/LLM_Skills/qwen-image-2.1/adapters/contract.md) currently instructs models to preserve source IDs and metadata. Clarify which structural tokens actually serve an editing task and which operational identities Zet should resolve privately. Imported guidance and its recorded provenance have separate ownership.

### Concrete producer paths to review

- [`PromptRewriteService._run`](../../zet/services/prompt_rewrite_service.py) sends reference hashes and serializes captured render context. [`ImageGenerationPromptRewriteService.context`](../../zet/services/image_generation_prompt_rewrite_service.py) copies board inputs; the review must select necessary rewrite context explicitly while retaining the full private basis for conflict checks.
- [`narrative_prompt_service.llm_request`](../../zet/services/narrative_prompt_service.py) includes element IDs/reference objects, source groups, source-backdrop inputs and interview history in applicable branches. Some history carries real creative decisions; operational history and repeated snapshots need separate treatment.
- [`CharacterContainerPromptService.compile`](../../zet/services/character_container_prompt_service.py) dispatches four active compilers and returns prompt text, ordered references and a source-map path. [`chatgpt_prompt_contract`](../../zet/services/chatgpt_prompt_contract.py) renders semantic input labels, targets and notes while also building private manifests. Trace both outputs before changing shared behavior.
- [`ai_request_preparation_service`](../../zet/services/ai_request_preparation_service.py) applies configured prompt globals during native render preparation. Final checks must inspect the prepared renderer text, beyond dashboard previews or template files.

These findings define review targets. A complete producer inventory, all field decisions and final transport captures remain implementation work in WP01 and the domain packets.

## Desired behavior

### Information boundary

| Information | Model input | Zet records or native controls |
| --- | --- | --- |
| Intended result, applicable requirements and latest operator direction | State clearly and completely. | Retain exact source/captured intent. |
| Reference role, visible comparison criterion and attachment binding | Define every supplied image and its task. | Retain original source identity, order and hashes. |
| UUID, job/candidate ID, original board slot, source path/filename or hash | Omit operational values from instructions and response choices. Use a local label when the model must refer to an item. | Keep full ownership, source maps and reversible label mappings. |
| Seed, sampler, checkpoint, queue state or batch provenance | Keep out of prompt prose unless a specific semantic need is demonstrated. | Preserve required native renderer parameters and transport metadata. |
| Earlier creative decisions | Include only decisions, unresolved intent or corrections still needed for this task. | Retain the complete conversation and accepted/rejected proposal history. |
| Literal text intended to appear in an image | Preserve exactly, even when it resembles a filename, identifier or number. | Retain the authored source. |
| Geometry, framing, scale, canvas or transparency | Preserve task-relevant constraints and renderer-required placement instructions. | Keep numeric controls in their existing owners; avoid repeating them without purpose. |

Use explicit field selection in each owner. Do not introduce a queue-wide text scrubber, regex deletion pass, token quota, automatic LLM summary or runtime provenance scan. De-duplicate only when authority, scope and meaning are unchanged.

### Stand-alone task contracts

Every request must explain its expected output, relevant source authority and image roles without assuming board, file, workflow or prior-chat knowledge. Retain all applicable custom requirements; when evidence is unavailable, identify the affected judgment rather than inventing facts or silently omitting a criterion.

For Dressing and Assembly review, use consecutive `Image 1`, `Image 2` output labels and `Reference A`, `Reference B` comparison labels. Keep a private bijection to candidates and original image hashes. Validate the exact submitted output-label set and map back before the existing board validator/persistence. Reject missing, duplicate, unknown and reference labels.

Use the supported visible-header variant for this scoped pilot integration, subject to acceptance of this plan. Headers belong on temporary reviewer copies outside the original artwork. Preserve artwork bytes, detail and effective scale; define temporary artifact lifetime and retain the private evidence needed for diagnosis. Labels do not prove that the model looked at the right image.

For final image-generation prompts, retain the renderer's native binding convention, such as `<image1>`, and its established single-image wording. Reviewer labels and headers must not leak into render inputs. Derive review requirements from authoritative resolved sections; do not embed unbounded generation commands with conflicting image numbering.

### Compatibility and safety

- Separate model-facing aliases from saved/UI identities, including Narrative element edits and exact template-line edits. Preserve current response consumers through deterministic conversion, not UUID echoing.
- Preserve exact source-edit targeting, grouped template headings, view/mode conditioning, ordered references, source maps, literal rendered text, exclusions, anatomical sides and intentional edits.
- Preserve universe ownership, attempt fencing, image availability checks, locks, human selection and publication. Completed-image provenance remains its production record; current source differences remain FYIs under [ADR 0045](../../Docs/DECISIONS/0045-finished-image-source-policy.md).
- Keep required hashes, seeds and IDs in manifests, receipts, native render parameters and private mappings. Removing them from prose does not remove their validation or transport responsibilities.
- Recovered or retried requests retain their original prepared instructions and schema/mapping contract. Read old records without reinterpreting them under a new label scheme. Version only new persisted structures that require it.

## Impact and documentation owners

The likely changes are prompt/context builders, model-facing schemas, deterministic response adapters and reviewer-only image preparation. Domain services retain eligibility, persistence and retry policy; shared instruction composition remains at the existing publication boundary. Web and board response shapes should remain stable.

Use [LLM roles](../../Docs/COMPONENTS/LLM_ROLES.md), [pipeline requirements](../../Docs/PIPELINE_LLM_REQUIREMENTS.md), [prompt contracts](../../Docs/COMPONENTS/PROMPTS.md), [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md), [Narrative](../../Docs/COMPONENTS/NARRATIVE.md), [AI Jobs](../../Docs/COMPONENTS/AI_JOBS.md) and [Library](../../Docs/COMPONENTS/LIBRARY.md) as the documentation owners for affected behavior. Update the [code map](../../Docs/CODE_MAP.md) only when responsibilities or significant entry points change. Record the durable model-input/private-record boundary in a short ADR during implementation using the [ADR convention](../../Docs/DECISIONS/README.md).

No library migration, rewritten master templates, new dependency, model/default change, permanent test scenario, polling change or direct local-model integration is included. If inspection exposes an AI_Proxy worker issue, record the exact boundary and seek scope approval before changing that repository.

## Luna sized implementation packets

Each packet owns only the named responsibility and any necessary domain-local adapter. Audit a family first and change only demonstrated issues; an already clean producer can finish with recorded evidence. A packet that grows beyond one bounded responsibility must be split in this plan before coding.

Validation references below point to the command table and disposable-check contract in the next section. Update affected documentation alongside each packet; WP18 reconciles the final result.

### WP01 - Inventory actual model inputs

- Dependencies: accepted plan and explicit implementation request.
- Files/interfaces: this plan; read `llm_role_service.py`, registered producers, `ai_job_service.py`, `file_proxy_client.py`, `llm_skill_service.py`, `ai_request_preparation_service.py`, `Config/Prompt_Task_Bundles.json` and final-render callers.
- Work: build a field-by-field inventory in this plan or a linked support file. Record role/caller, lifecycle, model-visible fields, guidance modules, schema, attachments, final wrapper, private metadata and response consumers. Trace dynamic callers and saved continuations for compatibility paths.
- Acceptance: every active role and active final-render entry has an owner and packet; each retained field/image has a task reason. Identify clean paths, concrete leaks, contradictions and gaps. Add bounded packets for uncovered active owners before changing them.
- Validation: read-only call tracing and isolated prepared-request captures with fake collaborators; confirm nothing publishes to a live queue. `git diff --check`.
- Status: complete. Active producers and dispositions are mapped below. Final composed-request, native renderer, board-review and render evidence is summarized in R01-R09 and ignored disposable captures.

| Active request family | Current owners | Packet | Initial finding or disposition |
| --- | --- | --- | --- |
| Shared guidance and request publication | `llm_skill_service.py`, `ai_request_preparation_service.py`, role/context producers | WP02 | Shared guidance was forwarding full routing context; now projects semantic routing fields. Frozen requests stay unchanged. |
| Prompt rewrite and Image Generation final preparation | `prompt_rewrite_service.py`, `ad_hoc_image_generation_service.py`, `ai_request_preparation_service.py`, `comfyui_prompt_compiler.py` | WP03, WP17 | Rewrite context carried copied settings/reference fields; now task-projected, and filename-shaped saved labels are replaced in model context. Renderer controls remain private. Filename-shaped appended labels use a semantic role or generic image number. |
| Candidate comparison and ranking | `local_image_ranking_service.py`, `character_asset_container_service.py`, `local_body_reference_service.py`, Minor Character review callers | WP04, WP05, WP10 | Shared output mapping used IDs/slots. New responses use local output labels; visible headers are opted in only for Dressing and Assembly. |
| Character and Costume authoring | `character_wizard_service.py`, `costume_wizard_service.py`, their section helpers | WP06, WP07 | Image captions and relevant section/user direction are task-facing; saved slots, paths and hashes remain private. |
| Governing-template and post-render corrections | `character_container_template_service.py`, `local_template_revision_service.py`, `local_post_render_prompt_service.py`, `local_costume_post_render_service.py`, `local_prompt_improvement_service.py` | WP08, WP09 | Source, candidate, line and criterion identities now use request-local labels where model response correlation is required. |
| Minor Character and reached Quick Wizard continuation | `minor_character_service.py`, `minor_character_workflow_service.py`, `quick_character_wizard_service.py` | WP10 | Inspected prompts carry creative descriptions, captions, explicit edits and reference order; no prompt change identified. |
| Reconstruction and image refinement | `image_reconstruction_contract.py`, `image_true_up_service.py`, `image_reconstruction_service.py`, `local_character_refinement_service.py` | WP11 | Target/source projections contained operational ancestry; current model projection keeps semantic roles, captions and task context. |
| Inventory identity/metadata and image-to-prompt drafting | `image_catalog_service.py`, `image_prompt_generation_service.py` | WP12 | Inspected requests already separate asset/job identity into private manifests. |
| Narrative interview, prompt writing and final composition | `narrative_prompt_service.py`, `narrative_generation_service.py` | WP13, WP16 | Interview context included stable element IDs and repeated source records; new requests use semantic projections and enumerated element labels. Final placement data stays in the deterministic assembly owner. |
| Character final render prompts | `Run_Body_Reference_Jobs.py`, `Run_Head_Image_Edit_Jobs.py`, `Run_Character_Assembly_Jobs.py`, `Run_Costume_Dressing_Jobs.py` | WP14, WP15 | Resolved prompt content is selected visual sections and role bindings; artifact IDs and paths remain in source maps/manifests. Image wrappers now omit user/file labels and ID fallback. |

Recipe Lab, Scene Builder/local scene batches, Prompt Generator Pilot and traditional character generation are excluded as requested or documented retired paths. Compatibility code is included only where a current workflow or supported saved continuation reaches it.

### WP02 - Make shared guidance task-specific

- Dependencies: WP01.
- Files/interfaces: `llm_skill_service.py`, `llm_role_service.py`, `character_template_layout_service.py`, `Config/LLM_Skills/qwen-image-2.1/adapters/`; inspect imported source modules without rewriting their preserved imports.
- Work: select only semantic routing context for composed instructions; retain full provenance privately. Resolve overlapping/conflicting adapter rules and unnecessary instruction-file labels while preserving applicable authoring guidance and response contracts.
- Acceptance: hashes, paths and source IDs do not return through system instructions. Codex/Ollama and native/manifest request paths retain their supported behavior. Existing frozen guidance is unchanged.
- Validation: D1/D3 captures for an authoring role and skill-free template role; check existing frozen versus new requests. Run E4 because this is a shared publication change.
- Status: complete. Final composed authoring and skill-free review captures preserved task instructions while excluding sentinel IDs, paths and hashes; approved E4 passed after the shared compiler fix.

### WP03 - Clean Image Generation rewrite context

- Dependencies: WP01-WP02.
- Files/interfaces: `prompt_rewrite_service.py`, `image_generation_prompt_rewrite_service.py`.
- Work: separate the complete private rewrite snapshot/basis from explicit model context and semantic reference labels. Remove hashes, seeds and unrelated settings from instructions without changing apply/discard/Undo admission.
- Acceptance: txt2img and img2img captures retain the existing prompt, relevant intent and ordered bindings; stale-input conflict checks still use full private state. Retries use frozen inputs.
- Validation: D1/D3 for both modes, prepared replacement and Undo, stale-basis rejection; E3.
- Status: complete. Text/image rewrite context retains prompt, mode, operator direction and ordered semantic references while filename labels are projected; surrounding E3 passed.

### WP04 - Integrate Dressing and Assembly review attribution

- Dependencies: WP01-WP02; implement before changing their generation compilers in WP16 so the initial comparison remains interpretable.
- Files/interfaces: `local_image_ranking_service.py`, `character_asset_container_service.py`, `character_container_prompt_service.py`; focused review-brief/header helpers if needed.
- Work: implement the linked identity plan's WP4 under this packet: resolved stand-alone criteria, short labels, private mapping, visible headers and strict response conversion. Preserve other shared-ranking callers until their own audit. Trace Assembly/Dressing resolved compiler sections rather than inventing a review-brief API.
- Acceptance: no UUID, slot, filename, hash, batch history or competing image numbering in model instructions/schema. Complete custom criteria survive. Sparse slots, mixed quality, non-FRONT comparisons and unavailable evidence have defined behavior; late-slot Draft is checked. UI/saved entries keep existing candidate identities.
- Validation: D1-D3 with saved Vess/Syn evidence in disposable copies, one later-slot Draft and one non-FRONT case; inspect header readability and scale. E1 plus Character board-safety. No repeat of the completed sixteen-call experiment is authorized.
- Status: complete for the scoped pilot. Four copied-board reviews covered Vess and Syn, FRONT and non-FRONT, and later Draft entries. Exact labels mapped to candidates; visible outfit/face details matched outputs; selections and locks stayed unchanged. Submitted header copies were visually inspected.

### WP05 - Review remaining Character candidate assessments

- Dependencies: WP01-WP02 and WP04's shared-ranking compatibility contract.
- Files/interfaces: `local_body_reference_service.py`, remaining active `local_image_ranking_service.py` callers and their domain adapters identified in WP01.
- Work: audit Body/Head review instructions, comparison roles and schemas for the same unnecessary identifiers, conflicting generation commands and irrelevant evidence. Preserve each task's legitimate criteria; apply aliases where response correlation requires them.
- Acceptance: both Body provider paths retain anatomy, requested view and uncertainty rules. Shared ranking consumers keep correct image ownership; no automatic visual-header rollout based only on the Dressing pilot.
- Validation: D1-D3 using one representative completed candidate per changed contract and prepared response mappings; E1 and Character upstream-images.
- Status: complete. Four Dev reviews verified candidate mappings and visible attribution; shared label projection was also checked locally. Header processing remains scoped to Dressing/Assembly.

### WP06 - Review Character Wizard requests

- Dependencies: WP01-WP02.
- Files/interfaces: `character_wizard_service.py`, `character_wizard_sections.py`.
- Work: audit section creation/refinement, manual instructions and legacy interview context. Send only relevant facts, reference roles, current section intent and necessary prior decisions.
- Acceptance: Body/Head/Hair authoring retains source authority and grouped-template semantics; plain-text and saved legacy structured responses still resolve correctly.
- Validation: D1/D3 for a new section and a legacy continuation; Character Wizard scenario.
- Status: complete. Current and legacy contracts were source-audited; the approved Character Wizard E2E passed. Captions, attachment order and direction/history remain task-visible while slots and file identity stay private.

### WP07 - Review Costume Wizard requests

- Dependencies: WP01-WP02.
- Files/interfaces: `costume_wizard_service.py`, `costume_wizard_sections.py`.
- Work: audit observations, section interviews, legacy drafting, evidence review and private-render correction. Remove repeated snapshots and operational fields; retain selected source contributions and latest revision intent.
- Acceptance: captions match attachment order, private test renders remain comparisons, costume facts and protected template structure survive, and human criteria/acceptance remain unchanged.
- Validation: D1-D3 for one section refinement and prepared evidence/render review; Costume Wizard scenario. Split legacy whole-template adaptation if its contracts require separate changes.
- Status: complete. Current and legacy contracts were source-audited; the approved Costume Wizard E2E passed. No additional prompt change was identified.

### WP08 - Review governing-template edits

- Dependencies: WP01-WP02.
- Files/interfaces: `character_container_template_service.py`, reached `local_template_revision_service.py` compatibility paths, `character_template_layout_service.py` only for shared edit contracts.
- Work: replace unnecessary operational source identities with request-local section/line labels while retaining exact frozen-source matching. Remove redundant compiled/source representations only after checking the review's actual needs.
- Acceptance: duplicated source bullets, literal structural markers and view-specific findings still target the exact intended occurrence. Old continuations and proposals remain readable; no change to promotion approval.
- Validation: D1/D3 with repeated bullets and stale-source rejection; E5. Split compatibility adaptation if WP01 reveals a distinct producer contract.
- Status: complete. Disposable exact-occurrence alias mapping passed, and unknown labels were rejected. Existing source occurrence validation and saved record shapes remain in force; retired producers remain excluded.

### WP09 - Review post-render source correction prompts

- Dependencies: WP01-WP02 and WP08 if shared source-edit aliases change.
- Files/interfaces: `local_prompt_improvement_service.py`, `local_post_render_prompt_service.py`, `local_costume_post_render_service.py`.
- Work: audit observations, selected source-edit proposals and four-image trial evaluation. Send the current unfinished criteria and needed evidence once; retain attempts, seeds and acceptance history privately.
- Acceptance: edits remain source-scoped; advisory assessment cannot change human criteria status. Each trial image and response maps correctly without exposing operational IDs.
- Validation: D1-D3 for one Character correction and one Costume trial contract; prepared source selection/trial collection, E5 and Costume Wizard as surrounding regressions. Split Character and Costume fixes if both require substantial edits.
- Status: complete. Costume Line/Criterion schema enums, private conversion and unknown-label rejection were source-verified; candidate IDs remain private and criterion status remains human-owned. Existing approved workflow regressions passed.

### WP10 - Review Minor Character requests and final prompts

- Dependencies: WP01-WP02.
- Files/interfaces: `minor_character_service.py`, `minor_character_workflow_service.py`, `minor_character_templates.py`, reached `quick_character_wizard_service.py` compatibility calls.
- Work: audit intake, field interview, prompt writing, advisory review and the final reference/alignment wrappers. Preserve current accepted intent and needed correction history without serializing workspace state.
- Acceptance: STYLE/current candidate/reference roles remain distinct; native render bindings and intentional edits survive. Saved workspaces and old response contracts still resolve, and review remains advisory to locking.
- Validation: D1-D3 for one authoring/review sequence and its final render text; Minor Character scenario. Record that its maintained lifecycle assertions do not prove prompt quality.
- Status: complete. The inspected Minor Character/Quick Wizard path is clean under its shared contracts; no prompt change or new scenario was warranted.

### WP11 - Review reconstruction and image refinement

- Dependencies: WP01-WP02.
- Files/interfaces: `image_reconstruction_service.py`, `image_true_up_service.py`, `local_character_refinement_service.py`.
- Work: audit target contracts, source observations, comparison context and deterministic correction prompts. Keep analysis-only images separate from actual render references and retain only prior changes still governing the result.
- Acceptance: explicit removed equipment stays intentional; source pose/style cannot override current intent. Corrections retain selected suggestions and operator feedback, and final render text has no operational ancestry dump.
- Validation: D1-D3 for one reconstruction correction and reached Character refinement contract; reconstruction scenario. Split the refinement adapter if its active continuation requires a separate change.
- Status: complete. Synthetic prepared captures verified reconstruction preservation/change instructions, semantic source roles, duplicate Narrative labels, cropped-backdrop source prompt omission, assembly group projection and deterministic placements. Older Head Edit records without saved criteria remain readable without inferred criteria; E2/E3 passed.

### WP12 - Review Inventory descriptions and image-to-prompt drafts

- Dependencies: WP01-WP02.
- Files/interfaces: `image_prompt_generation_service.py`, `image_catalog_service.py` metadata request builder.
- Work: audit stable identity extraction, catalog metadata and prompt drafting. Ensure private asset identity and source filenames do not become descriptive content; preserve actual visual observations and relevant drafting intent.
- Acceptance: factual identity/catalog fields keep their existing schemas and meaning, and drafting returns usable positive/negative prose without extra provenance.
- Validation: D1/D3 for all three roles with prepared responses; Inventory edit and Image Generation scenarios as surrounding regressions. Model adherence is unverified without live calls.
- Status: complete. Source audit confirmed task-specific requests and private catalog/job ownership; no prompt change was needed.

### WP13 - Review Narrative authoring requests

- Dependencies: WP01-WP02.
- Files/interfaces: `narrative_prompt_service.py:llm_request`, `narrative_generation_service.py` prompt/interview preparation and collection.
- Work: select semantic element, backdrop and assembly context. Use local element labels and deterministic conversion for editable appearances. Keep current saved intent, relevant unresolved questions and latest direction; remove superseded proposals and repeated operational snapshots from model context.
- Acceptance: interview edits map to the exact original element despite duplicate names; current overrides, transparency, exclusions, height relationships, crop authority and no-image limitations survive. Prompt freshness still uses the full private basis. Source groups and placed composites keep distinct meanings.
- Validation: D1/D3 captures for interview, subscene synthesis, cropped backdrop and both assembly modes; E2. Split any mode that requires an independent response adapter before implementation.
- Status: complete. Disposable Narrative captures covered duplicate element names, cropped backdrop context, semantic source groups and preserved native placements. Existing interview mapping preserves saved IDs; E2 passed.

### WP14 - Review Body and Head final render prompts

- Dependencies: WP01 and WP05-WP06 for their requirement inventory.
- Files/interfaces: `Scripts/Run_Body_Reference_Jobs.py`, `Scripts/Run_Head_Image_Edit_Jobs.py`, `Config/Prompt_Templates/body_reference_v2.md`, `head_image_edit_v2.md`, `head_image_edit_operations.md`, reached Body wrapper in `local_body_reference_service.py`.
- Work: inspect emitted local-generation sections, final wrappers and ordered binding prose. Remove irrelevant metadata/repetition at its producer while preserving authored sections, view locks, mannequin rules, head operations and hair/framing requirements.
- Acceptance: actual compiled prompts contain only applicable visual instructions and defined references. Source maps retain full provenance; saved original prompts remain untouched.
- Validation: D1/D2 isolated compilation for the changed operation and a relevant non-FRONT/phase-change case; Character upstream-images. Review shared compiler changes against WP16 before landing them.
- Status: complete. Character compiler sources and the staged Dressing render confirm semantic sections and ordered bindings; IDs/paths remain in private artifacts.

### WP15 - Review Assembly and Dressing final render prompts

- Dependencies: WP04; WP14 if shared helpers change.
- Files/interfaces: `Scripts/Run_Character_Assembly_Jobs.py`, `Scripts/Run_Costume_Dressing_Jobs.py`, `Config/Prompt_Templates/character_assembly_v2.md`, `costume_dressing_v2.md`, `costume_rotation_v1.md`; reached `pipeline_compiler_support.py` and `chatgpt_prompt_contract.py` render helpers.
- Work: audit final emitted task/subject/preserve/change instructions, rendered target labels and notes. Reduce duplicate provenance and conflicting instructions, retaining natural head joins, authored hair completion, garment ease, equipment exclusions and mode/view rules.
- Acceptance: Assembly, reference/no-reference Dressing and rotation keep their own attachment contracts. Reviewer wording and temporary headers do not reach rendering. Generic shared changes do not alter unrelated or saved requests.
- Validation: D1/D2 representative compilation per changed contract, including one non-FRONT view; recheck WP04 review-brief completeness against final resolved requirements; E1 and Character source-consumption.
- Status: complete. The compiled Vess costume job rendered from one Character Assembly reference in the expected order; reviewer headers did not enter production inputs.

### WP16 - Review Narrative final render composition

- Dependencies: WP14.
- Files/interfaces: `narrative_prompt_service.py:assemble_prompt`, `narrative_generation_service.py` render construction; assembly/reference owners only when their model-facing projection needs correction.
- Work: audit prose plus deterministic image bindings, placement constraints, crop instructions and harmonization wrappers. Resolve internal target IDs to unambiguous semantic/local labels while leaving placement and source membership private and authoritative.
- Acceptance: exact subject counts, actor ownership, equipment exclusions, target canvas, transparency, crop boundaries and source rectangle placement remain correct. No repeated source-generation records or internal IDs appear in final prose.
- Validation: D1/D2 capture subscene, crop and both assembly paths; E2 plus Narrative finishing. Keep lettering/publishing behavior outside prompt cleanup.
- Status: complete. Wrapper behavior and deterministic Narrative placement were captured; image indices, placement and source membership remain in their respective renderer/private owners.

### WP17 - Review Image Generation final preparation

- Dependencies: WP03, WP10-WP12 and earlier final-prompt packets where shared preparation is affected.
- Files/interfaces: `ad_hoc_image_generation_service.py`, `ai_request_preparation_service.py`, `comfyui_prompt_compiler.py`; `image_production_service.py` only if its verified prompt projection is involved.
- Work: audit appended reference labels, positive/negative globals and text-encoder inputs in prepared native graphs/requests. Remove app-generated metadata at its source. Preserve literal operator prose and required sampler/render controls.
- Acceptance: no preparation stage reintroduces private metadata into model text. Generation/edit modes and their ordered image inputs retain supported behavior. Existing globals retain intended meaning; no machine-configuration rewrite occurs implicitly.
- Validation: D1/D2 native render captures with globals enabled/disabled and text/image modes; E3, then E4 if shared native preparation changes.
- Status: complete. Text-to-image globals and compiled character-edit requests were inspected at native renderer input; descriptive intent and ordered references remain while seed/settings stay controls.

### WP18 - Reconcile documentation and complete the review

- Dependencies: WP01-WP17 or recorded evidence that a named family needs no change.
- Files/interfaces: this plan, the linked image-identity plan's integration status, affected documentation owners above and [ADR 0073](../../Docs/DECISIONS/0073-llm-prompt-context-projections.md).
- Work: close every inventory row as changed, verified clean or explicitly deferred with reason and next action. Summarize input reductions, preserved criteria, mapping/compatibility checks and visual-quality limits. Do not claim model-quality improvement from prepared responses.
- Acceptance: all active model inputs are accounted for, no unexplained operational fields remain in captures, production records/creative data remain intact and the linked identity plan does not retain a duplicate pending implementation packet.
- Validation: E4 once after integration, D3 new-versus-frozen request comparison, link checks, `git diff --check` and final diff review. Archive only after implementation meets the goal; acceptance of this planning document alone is not completion.
- Status: complete. Inventory families have changed, verified-clean or scoped evidence dispositions; the linked image-identity plan now records implementation completion.

## Dev environment wrap-up: completed R01-R09

### Outcome and route

R01-R09 closed the existing implementation using copied cases, composed-request captures, native renderer evidence and the approved regression scenarios. No Live or Test deployment was performed. Source data stayed read-only; all reviews, generated images and cleanup occurred within marked Dev sessions.

The Dev launch used worktree revision `d2516fd9e1d9c93b208c3d...` with prompt-review changes present and AI_Proxy revision `cc841ffbf58ccb05288b406a1c3831dbc7309842` clean. The full Space session had 3,710 files, 7,826.3 MiB, no missing dependencies, and no activated copied jobs. Health and inspect confirmed the intended worktree.

```text
Live/Test universe and catalog (read-only)
  -> documented dev stager and copy manifest
  -> Dev session library + private storage/queue/runtime
  -> selected Zet checkout + private AI_Proxy process
  -> request capture, provider result, board inspection
  -> evidence report and plan completion
```

Use the dev guide as the command owner. It describes a generated private registry and private proxy process using the installed AI_Proxy code. Do not repoint the Live/Test app, copy source Answer bundles into Dev, change the shared service/registry, or invoke ComfyUI directly. Development sessions must reject downtime image admission and scheduled video exports.

The approved provider check allowed four ranking requests and two image renders, with up to two additional retries after a diagnosed, corrected defect. Eight submissions were used: four Luna reviews and four image renders. The prior sixteen-call experiment was not repeated. No provider calls remain in this review.

### R01 - Stage real cases and verify isolated launch

- Dependencies: acceptance of this revision and an instruction to proceed.
- Files/interfaces: `zet/scripts/dev_environment.py`, `zet/services/dev_environment_service.py`, `zet/services/dev_environment_preparation.py`, `Docs/DEV_ENVIRONMENT.md`; disposable evidence under ignored `test-results/llm-prompt-review/`. This packet uses the dev feature and does not redesign it.
- Work: verify a Python 3 interpreter; resolve the current source config and selected checkout. Prefer separate focused `stage-character-container` sessions for Space/Vess/Adult/costume-dressing/Sleepwear and Space/Syn/Adult/character-assembly. Inspect each manifest before launch, including missing dependencies and rebased destinations. A focused container copy can lack an upstream board needed for fresh compilation; if that happens, use `stage-universe --exclude-deleted` for Space rather than manually joining partial copies. Use Moonsea staging only when R05 requires a real Narrative case.
- Work: use fresh requests against completed copied boards. No copied pending-job activation is needed for those rankings. If a specific frozen pending request becomes necessary, stage and activate it before the first launch following the guide; preparation closes that window. Never replay an old request to measure the new prompt builder.
- Acceptance: `inspect` and launch identity show the chosen checkout, development config, session-owned library/storage/queue/runtime and private proxy. All dependencies needed for each case resolve within Dev or the worktree's allowed shared templates. Copied in-flight owners settle without resuming source work; completed images remain available. R02 confirms provider processing through private AI_Proxy.
- Validation: documented `stage-character-container`, `inspect` and `launch` commands; inspect `session.json`, private logs and `/api/health`. Compare copied source file hashes against the current source files after staging. Do not require an unchanged whole-universe digest while unrelated source work continues. The focused Vess and Syn manifests were rechecked before reset; all 105 copied files remained present and matched their source hashes except each expected SQLite backup serialization hash.
- Status: complete. Full Space was staged, inspected and launched in the selected worktree Dev environment; copied owners settled and health/revision showed the intended checkout. Focused Vess/Syn manifests confirmed 105/105 copied source files remain present and match their source hashes, aside from expected SQLite backup reserialization.

### R02 - Verify real Dressing/Assembly attribution and image scale

- Dependencies: R01.
- Files/interfaces: `local_image_ranking_service.py`, `character_asset_container_service.py`, `character_container_prompt_service.py`; the copied boards and private request evidence.
- Work: run one new Luna review each for Vess Sleepwear FRONT and Syn Assembly FRONT. Capture final system/task/schema and ordered reviewer images from the private transport before consumption, together with the private label map. Inspect actual header copies at the submitted resolution, output detail and label readability. Compare results directly to each candidate and its references.
- Work: use one existing copied non-FRONT board and one later-slot Draft in two further ranking requests. Prefer existing candidates; if no later-slot Draft exists, construct a disposable copied board using an existing Draft's image and consistent copied owner records, clearly marking it synthetic placement. Preserve sparse occupied slots and mixed Draft/Final quality. No new render is needed solely to fill a board.
- Acceptance: required authored criteria survive, reference roles are explicit, and operational IDs/slots/filenames/hashes do not appear in model text/schema. Exact output labels map to candidate IDs, including last output and late Draft; reference labels cannot become candidates. Artwork detail and header readability remain usable. Vess's costume and Syn's face/hair are attributed to the actual outputs. Selections, locks, production prompts and original image hashes stay unchanged while copied reviews may be replaced.
- Validation: four bounded Dev provider submissions; visually inspect their returned descriptions and ordered attachments. Verify private queue publication, provider completion, harvest and board persistence. A correct label set alone is insufficient. Record any wrong-image description as failure and make only a localized fix within the original prompt scope; repeat only within the shared retry allowance.
- Status: complete. Four Luna reviews completed through private Dev AI_Proxy. No AI_Proxy code or shared configuration changes were needed.

### R03 - Close guidance, rewrite and authoring context captures

- Dependencies: R01; independent of the visual verdict in R02.
- Files/interfaces: shared `llm_skill_service.py`/AI publication boundary, `prompt_rewrite_service.py`, current Character/Costume Wizard callers; WP02, WP03, WP06 and WP07.
- Work: use disposable prepared-response captures at the final composed request boundary for an authoring role, a skill-free review role, text/image rewrite modes and the changed Wizard caption contract. Reuse the same capture harness for identical shared contracts. Record required creative facts as well as omitted metadata; compare a new request with byte-preserved frozen instructions. Check rewrite apply/Undo and stale basis through the existing surrounding workflow checks.
- Acceptance: guidance does not reintroduce source identities or paths; exact operator prose and needed creative history remain; image captions match attachment order; frozen requests retain their original contract.
- Validation: prepared requests only, no provider submissions. Store system/task/schema/attachment inventories, retained facts and pass/fail results in the disposable evidence report. Existing E3 and Wizard regression results remain valid unless code changes.
- Status: complete. Final composed request captures and local projections are recorded under ignored `test-results/llm-prompt-review/prepared-boundaries/`; approved Wizard/E3 regressions passed.

### R04 - Close edit aliases, ranking mappings and compatibility

- Dependencies: R01 and captured contracts from R02/R03 as applicable.
- Files/interfaces: `character_container_template_service.py`, `local_template_revision_service.py`, `local_costume_post_render_service.py`, `local_post_render_prompt_service.py`, `local_prompt_improvement_service.py`, shared ranking consumers; WP05, WP08-WP10.
- Work: prepared responses exercise one template Source alias and exact repeated-line edit, Costume Line/Criterion aliases and repair, and one non-header ranking caller. Reject unknown, duplicate, missing and reference labels where their contracts require exact sets. Check a saved continuation and frozen retry without reinterpreting its old schema under new aliases. Trace current callers before including compatibility code; retired workflows stay excluded.
- Acceptance: private mappings preserve the intended source occurrence, candidate ownership and criterion identity. Rejected edits cannot target another source. Human criterion status and selected/locked images remain independent of advice. Minor Character's audited clean path has a recorded request capture or a source-linked explanation of its unchanged shared contract.
- Validation: disposable prepared-response checks, no live calls or permanent scenarios; use existing template-editor/Minor Character regressions only if further code edits affect them.
- Status: complete. Source-label and repeated-occurrence conversion passed; unknown source labels fail. Costume alias enums and response rejection were inspected. Saved prompts and historical records were not reinterpreted.

### R05 - Close Narrative, reconstruction and refinement projections

- Dependencies: R01.
- Files/interfaces: `narrative_prompt_service.py`, `narrative_generation_service.py`, `image_reconstruction_contract.py`, `image_true_up_service.py`, `local_character_refinement_service.py`, `local_head_image_service.py`; WP11-WP13.
- Work: capture prepared Narrative interview proposals with duplicate element names and local label mapping, cropped-backdrop context and assembly source groups. Use `stage-narrative-target` only if a real saved target is needed to establish a completed-image contract. Capture reconstruction/refinement source roles, preserved/change intent and Head Edit frozen criteria; verify old records without new criteria remain readable. Record Inventory metadata and image-to-prompt paths as clean with their actual owner and relevant capture.
- Acceptance: required creative decisions, counts, framing and uncertainty survive; file-like backdrop titles and operational ancestry stay private. Duplicate names remain distinct, invalid aliases fail, and old continuation schemas are preserved.
- Validation: prepared responses and final composed captures; representative completed-image prompt/reference checks in Dev. Existing E2/reconstruction regression results remain valid unless code changes.
- Status: complete. Narrative, reconstruction and refinement projections were captured; old Head Edit records without criteria retain the explicit unavailable-criteria behavior.

### R06 - Inspect final renderer inputs and ad hoc staging

- Dependencies: R01 and applicable R03/R05 projections.
- Files/interfaces: current Body/Head/Assembly/Dressing compilers, `chatgpt_prompt_contract.py`, `narrative_prompt_service.py:assemble_prompt`, `image_generator_staging_service.py`, `ad_hoc_image_generation_service.py`, `ai_request_preparation_service.py`, `comfyui_prompt_compiler.py`; WP14-WP17.
- Work: capture resolved final prompts and native text-encoder inputs after wrappers and configured positive/negative additions. Include text/image modes, enabled/disabled globals, one cropped Narrative composition and its assembly paths. Reuse shared preparation captures while documenting each caller's differing creative constraints.
- Work: stage one compiled Character job as ad hoc Image Generation inside Dev using the existing handoff when available. Otherwise use the documented editable prompt and ordered-reference intake and record the exact comparison to the compiled request. A successful ad hoc render verifies that prompt/reference combination; it does not prove the originating workflow's transport or response mapping. Preserve that distinction in evidence.
- Acceptance: native binding order, canvas, crop, transparency, anatomical sides, literal text and placement stay correct. Reviewer headers never become render references. Seeds/settings remain renderer controls. At least one completed candidate's frozen production prompt and captured images remain exact after inspection.
- Validation: private prepared render captures, no provider call in this packet. Keep staged text/reference evidence for R07, including any manual substitutions and limits.
- Status: complete. A compiled Vess Character job was staged as ad hoc generation; final prepared and native renderer requests are captured. The common Qwen compiler fix ensures configured globals are included unless disabled.

### R07 - Run two representative Dev renders

- Dependencies: R02 establishes working private provider transport; R06 prepares the requests.
- Files/interfaces: Dev Image Generation dashboard/API and private AI_Proxy queue; existing production and harvest owners.
- Work: submit one text-to-image request and one image edit with ordered references, using the worktree's final prompt preparation. Prefer the R06 Character handoff for the edit. Inspect provider completion, harvest and displayed image; retain exact submitted prompt and image inventory with each result.
- Acceptance: both jobs complete in the session and the finished images are inspectable. Confirm the stated subject, main composition and reference roles visually; record creative discrepancies without claiming broad prompt-quality improvement. Selection/locking, if needed for the completed-image check, affects Dev copies only.
- Validation: two Dev renders within the six planned/eight maximum shared submission budget. No optional Narrative live suite or new artistic campaign. Do not use model-generation calls to exercise simple response rejection cases.
- Status: complete. Two planned Dev renders completed; two additional submissions diagnosed and verified the renderer correction after restarting Dev.

### R08 - Fix evidenced defects and run affected regressions

- Dependencies: R02-R07 results; fix a blocking localized defect when discovered rather than waiting for every packet.
- Files/interfaces: only original WP01-WP17 owners with a demonstrated failure, corresponding component docs and ADR 0073. New reusable infrastructure, AI_Proxy changes or wider workflow redesign require a separate scope decision.
- Work: make the smallest coherent correction, update the failed evidence and rerun the affected prepared check. Run the smallest relevant approved E2E selection after a code change; run the full baseline once at final integration if fixes touch shared publication/preparation or multiple workflows. Reuse already passing results when the code has not changed; do not repeat suites solely to fill packet status.
- Acceptance: no unresolved correctness failure is labeled passed. Unavailable external services get their concrete blocker and next action. No permanent test, dependency, master migration or source-library edit is added.
- Validation: focused existing commands E1-E5 as affected, verified Python syntax and `git diff --check`; full E4 when the integration condition above applies. All fast tests retain their separate disposable storage and prepared answers.
- Status: complete after final E4 baseline and diff review; no permanent tests or dependency changes were added.

### R09 - Reconcile evidence, stop Dev and close both plans

- Dependencies: R01-R08 and original WP acceptance checks accounted for.
- Files/interfaces: this plan, `luna-review-image-identity.md`, affected Prompts/Local Characters/Narrative docs and ADR 0073; disposable evidence report; `dev_environment stop/inspect/reset`.
- Work: map each inventory family and WP to its capture, shared-contract evidence or explicitly justified unchanged disposition. Record original-versus-final size where both are available without a size target. Replace stale pending statements with measured results. Keep the prior experiment and deployed-build observations distinct from the worktree Dev results. Stop all owned Dev processes; retain a compact report and required screenshots/capture excerpts before optionally resetting only the marked sessions.
- Acceptance: all original scope families have an evidence-backed disposition; required mappings, frozen records, real headers and native render inputs pass; completed Dev calls are tied to the checkout used. No unresolved attribution or transport defect is hidden by documentation deferral. If a required check fails or is blocked, keep the affected plan active with the exact next action. A completed plan does not claim production rollout or general model reliability.
- Validation: final diff, relative links in both plans and the prompt component, `git diff --check`, Dev process stop/inspect, and focused source-file hash comparison. Both plans are archived under `plans/completed/`; deployment remains a separate release decision.
- Status: complete after final E4, Dev stop/inspection, source-manifest comparison and plan archival.

## Validation contract

### Disposable checks for implementation

- **D1 - Effective request capture.** Use isolated fixtures/fake collaborators and inspect the final system text, prompt, schema, captions and ordered attachments after guidance/preparation. Use distinct sentinel operational values and confirm they survive privately but do not appear in model-visible text. Assert required creative facts and literal text remain; a blacklist alone is insufficient. Store disposable evidence under ignored `test-results/llm-prompt-review/`. Record size before/after without a required reduction percentage.
- **D2 - Final image prompt inspection.** Capture the text actually reaching the renderer/text encoder, including wrappers, positive/negative globals and reference bindings. Check relevant section/view/mode selection and one representative completed-image production record. Confirm no output artwork or frozen prompt is rewritten.
- **D3 - Mapping and preservation.** Inject prepared responses to check exact output sets, duplicate/unknown/reference labels, sparse slots or duplicate element names as applicable. Verify private conversion, old schema/continuation readability, frozen retries, unchanged source hashes and selection/lock independence. No new recurring validation or polling is introduced.

Build a disposable check only for a contract that changes, and reuse it within the packet. Document gaps rather than expanding to exhaustive permutations or permanent suites.

### Existing approved commands for implementation

Run the smallest command that covers a packet's affected behavior. The commands below are planned, not observed test results from this planning task.

| Key | Command from the repository root | What it establishes |
| --- | --- | --- |
| E1 | `npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume"` | Existing Assembly/Dressing board and publication journey. |
| E2 | `npm.cmd run test:e2e -- fast.spec.mjs --grep "library and narrative authoring|narrative interview, prompt, render"` | Saved Narrative authoring, prompt/render lifecycle and frozen retry behavior. |
| E3 | `npm.cmd run test:e2e -- workflow-image-generation.spec.mjs workflow-image-reconstruction.spec.mjs` | Existing Image Generation/reconstruction setup, correction and publication. |
| E4 | `npm.cmd run test:e2e` | The twenty approved isolated regression scenarios; no live inference. |
| E5 | `npm.cmd run test:e2e -- workflow-template-edit.spec.mjs` | Existing canonical source save/conflict behavior, not full LLM edit correctness. |

Named Character board-safety, upstream-images, source-consumption, Character Wizard, Costume Wizard, Minor Character, Inventory edit and Narrative finishing scenarios use the corresponding existing `tests/e2e/workflow-*.spec.mjs` file: `npm.cmd run test:e2e -- <filename>`. The [maintained inventory](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) owns their exact purpose. Prepared-answer tests establish transport and workflow behavior; they do not establish visual attribution or prompt-writing quality.

Use Python 3 for disposable scripts. Prefer `python3`; verify any fallback interpreter per AGENTS.md. No new permanent tests, dependencies, coverage targets or model-default changes are included. The authorized Dev workflow and approved R01-R09 validation budget governed provider calls on copied data. The prior identity experiment's sixteen-call cap was not repeated. Live/Test source data, queues and shared service configuration remain read-only.

## Risks and alternatives

- A small prompt may omit a custom requirement. Keep a requirement-to-input audit and treat an unresolved source as an explicit limitation; never silently trim it to a size target.
- A clean task prompt can still receive metadata through guidance, reference captions, schemas or renderer additions. Validate the final composed request at each actual boundary.
- Labels can fix response ownership while visual attribution remains wrong. Preserve the limited pilot evidence and distinguish human visual inspection from label-set validation.
- Interview history can contain still-binding creative intent. Retain current accepted decisions and unresolved facts deterministically; keep full history privately instead of blindly truncating it or paying for a new summarization call.
- Shared helpers can affect compatibility consumers. Use opt-in domain changes first where contracts differ; extend an existing owner only after verifying the shared semantics. Avoid a new universal prompt framework.
- Header copies can change image scaling. Inspect effective artwork scale and readability before rollout; return to the design if acceptable detail cannot be preserved with existing Pillow capabilities.

## Open questions

No product-scope question remains. Joe selected both LLM requests and final image-generation prompts and authorized the isolated Dev workflow. R01-R09 are complete. The approved maximum of eight Dev submissions was used: four Luna reviews and four image renders, including two retries to diagnose and verify the renderer correction. No deployment was performed. All task-owned Dev sessions were stopped and removed.

## Progress and decisions

- 2026-12-05: Created a fresh repository planning brief and linked the completed image-identity experiment.
- 2026-12-05: Joe included final image-generation prompts as well as LLM requests. Expanded the review to the actual composed and prepared model inputs.
- 2026-12-05: Joe excluded Recipe Lab and other retired or unreachable processes. Its remaining CLI script, configuration presets and role registration do not place it in this review.
- 2026-12-05: Inspected the role registry, shared guidance/publication construction, Dressing/Assembly ranking construction, rewrite context, Narrative context/final assembly builders, active compiler dispatch, image-input rendering and maintained test inventory. Identified concrete construction paths for investigation without changing application behavior.
- 2026-12-05: Joe approved the plan and asked for implementation. Began WP02-WP03 and bounded implementation to active workflows.
- 2026-12-05: Updated shared guidance projection, Qwen adapter wording, rewrite context and candidate labels. No application tests or model calls have been run.
- 2026-12-05: WP04 adds scoped temporary headers and distinct reference labels for Dressing/Assembly. WP05 maps candidate review labels privately before existing persistence. WP06/WP07 remove board slot numbers from model-facing image labels. WP11 projects reconstruction source records and review context. WP13 projects Narrative context and converts new element labels back to saved IDs. Initial WP12/WP16/WP17 inspection found no direct metadata leak requiring a prompt change.
- 2026-12-05: WP08 adds request-local source labels to active/reached template reviews; WP09 removes candidate/source/criterion identities from post-render model context and maps local labels back privately. WP10, WP14 and the inspected reconstruction, Inventory and Minor Character producers were audited clean without additional prompt changes. WP15/16/17 remove nonsemantic image labels and target-ID fallback from final wrappers, and filename-shaped Image Generation reference labels from appended prompt text.
- 2026-12-05: Image Generation rewrites now project filename-shaped reference labels to generic numbered labels while retaining original labels in Zet's frozen records.
- 2026-12-05: Shared renderer guidance now also replaces file-like reference labels/tags with numbered labels and retains semantic roles and view fields.
- 2026-12-05: Dressing/Assembly review requirements now omit only the generated render-binding guidance sections whose Image 1/Image 2 numbering conflicts with review labels. The actual source roles are provided by the review's private reference mapping and plain-language criteria.
- 2026-12-05: Continued static review clarified output-to-attachment numbering for non-header ranking callers, filtered file-like reference labels there, and made Costume post-render criterion-label conversion reject unknown values.
- 2026-12-05: Narrative backdrop request context now preserves descriptive authored titles but projects file-like titles to `backdrop source`; full source identity remains in the private prompt basis.
- 2026-12-05: Head-Image Edit refinement analysis now uses a frozen, semantic projection of compiler packet facts instead of appending the numbered final render prompt. New render inputs preserve the exact prompt and additionally retain operation, selected authored sections, style and review criteria; reference-number text maps to source roles. Old sessions retain their saved records and omit unavailable criteria.
- 2026-12-05: Refinement analysis instructions explicitly distinguish original render reference roles from the images actually attached to the advisory review.
- 2026-12-05: The approved E2E baseline passed all 20 scenarios in 2.2 minutes. A disposable prompt-boundary capture passed ranking-label mapping, private-identifier omission, compiler binding-section filtering, shared routing-context projection, rewrite-label projection and Head Edit criteria projection. Temporary candidate/reference headers were visually inspected; labels were readable, source dimensions were unchanged, and original source hashes matched.
- 2026-12-05: Targeted E2 passed both Narrative authoring/interview scenarios, E3 passed both Image Generation/reconstruction scenarios, and E5 passed the template editor save/conflict scenario. No live calls were made.
- 2026-12-06: Continued saved-case validation found the configured `E:/Zet/Zet_Library_v5` library is unavailable in this runtime. Only synthetic prompt-review images are present under ignored `test-results/llm-prompt-review/`; Vess/Syn replay and real-artwork scale inspection need that library mounted or otherwise made available read-only.
- 2026-12-06: Joe clarified that Luna reviews can be run from the live candidate boards and that replacing prior reviews is acceptable. The dashboard successfully re-reviewed Vess Dressing FRONT (8 candidates) and Syn Assembly FRONT (5 candidates, including Draft slot 1). Both jobs completed and harvested. Candidate-to-rank associations remained attached to their board slots. Vess slot 8 was again described as a beige bandeau/short bottoms/bare feet despite the visible yellow tee, lavender pants and tan moccasins. Syn slot 6 was again described as a featureless mannequin despite the visible pink hair and face. The dashboard reports build `1d1ee591`; the workspace prompt changes are uncommitted and were not active in these live runs. The results reproduce the attribution failures on that deployed build, not a verdict on the workspace implementation.
- 2026-12-06: Updated the completion route for the new authorized Dev feature. R01-R09 replace the former deployment/access prerequisite with documented staging and worktree launch. The authorized Dev feature staged the full Space universe, launched the selected worktree, and completed four Luna reviews and four image renders. Focused Vess and Syn source hashes were rechecked before reset; no deployment or Live/Test write was performed.
- 2026-12-06: R03-R05 prepared-boundary captures passed for composed authoring/review, source alias mapping, duplicate Narrative names, cropped backdrops, source groups and reconstruction projections. Results are in ignored `test-results/llm-prompt-review/prepared-boundaries/`.
- 2026-12-06: Four Dev Luna reviews completed on Vess and Syn (FRONT/non-FRONT, Assembly/Dressing, later Draft). Submitted image copies and responses were inspected; candidate mapping and board selection/lock preservation passed.
- 2026-12-06: R06-R07 completed the ad hoc costume handoff, one compiled Character edit render and text-to-image render. Native text-encoder inspection exposed missing enabled prompt globals in the shared Qwen body-reference compiler. The compiler now applies positive/negative globals; after restarting Dev, the final text-to-image job confirmed the configured suffix in its saved native workflow.
- 2026-12-06: R08 reran the approved isolated E2E baseline after the renderer fix (see final result below). Dev sessions are stopped and copied sessions removed after retaining this report and the ignored captures.

## Validation observed during implementation

- `npm.cmd run test:e2e` passed all 20 approved isolated scenarios after the shared Qwen compiler fix. The live Narrative scenario was not run. The existing E2/E3/E5 targeted passes and the renderer-specific E3 pass are recorded in the implementation history; no permanent tests were added.
- Disposable request evidence is under ignored `test-results/llm-prompt-review/`: four copied-board Luna requests and responses; composed authoring/review requests; source and Narrative alias checks; renderer preparation/provider captures; and the compact [Dev report](../../test-results/llm-prompt-review/summary.md). The final text-to-image native workflow includes configured positive globals after restarting the Dev process.
- Four Luna reviews covered Vess and Syn on FRONT, Vess on a non-FRONT view, and Mia's later Draft candidates. The exact saved board selections and locks remained unchanged. Header readability and visual attribution passed for the inspected candidates. This is limited evidence and does not establish broad model reliability.
- Four renderer submissions used the approved cap: the compiled Vess costume edit, a text-to-image teapot, a stale-process rerender, and the final post-restart rerender. The compiler fix applies positive and negative globals using the existing helper and honors disabled globals. The provider run confirms the final native positive text reached the encoder.
- Focused source manifests for Vess and Syn covered 105 files. Every source file remained present and matched its staging hash except each `catalog.sqlite3`, whose SQLite backup serialization is expected to differ. No missing dependencies were reported in either focused manifest. The full Space Dev session and both focused sessions were stopped and reset; the unrelated Dev session was preserved.
- Python 3.14.6 was verified. Python syntax checks, local relative-link checks and `git diff --check` passed. No Live/Test deployment, Live/Test application write, AI_Proxy code/config change, dependency, or permanent test was made.
- Updated this plan, the linked identity plan, [Prompts](../../Docs/COMPONENTS/PROMPTS.md), and ADR 0073. Other domain documentation already records its relevant request contracts.
