# LLM and image-generation prompt review

Status: implementation in progress; approved on 2026-12-05.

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

Joe approved this plan and explicitly asked for implementation on 2026-12-05. That authorizes the bounded source and documentation changes in these packets. It does not authorize live model calls, production-data edits or publication. Work packets are sequential units for one agent.

## Out of scope

- Recipe Lab QA, as Joe identified this process as no longer in use. Its remaining script, configuration and role entries do not bring it into this review.
- Other retired or unreachable processes, including Scene Builder, the traditional character-generation path and pilot prompt-generator workflows.

## Current behavior and evidence

### Dressing and Assembly reviews

The linked investigation completed sixteen fresh AI_Proxy calls. Visible image headers plus distinct text labels gave a positive pilot signal on Vess Dressing; text-only changes still produced a reference substitution. Syn Assembly's earlier error did not reproduce. Production integration remains pending, and a later-slot Draft remains untested.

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
- Status: reachable producer-to-packet ownership is inventoried below and in WP02-WP17. Static request-field decisions are recorded with each packet; actual composed-request captures remain pending there.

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
- Status: in progress; new requests now receive a semantic projection of routing context. Publication captures and workflow regressions remain.

### WP03 - Clean Image Generation rewrite context

- Dependencies: WP01-WP02.
- Files/interfaces: `prompt_rewrite_service.py`, `image_generation_prompt_rewrite_service.py`.
- Work: separate the complete private rewrite snapshot/basis from explicit model context and semantic reference labels. Remove hashes, seeds and unrelated settings from instructions without changing apply/discard/Undo admission.
- Acceptance: txt2img and img2img captures retain the existing prompt, relevant intent and ordered bindings; stale-input conflict checks still use full private state. Retries use frozen inputs.
- Validation: D1/D3 for both modes, prepared replacement and Undo, stale-basis rejection; E3.
- Status: in progress; model context now omits reference hashes, copied board fields and unrelated render settings. Workflow verification remains.

### WP04 - Integrate Dressing and Assembly review attribution

- Dependencies: WP01-WP02; implement before changing their generation compilers in WP16 so the initial comparison remains interpretable.
- Files/interfaces: `local_image_ranking_service.py`, `character_asset_container_service.py`, `character_container_prompt_service.py`; focused review-brief/header helpers if needed.
- Work: implement the linked identity plan's pending WP4 once under this packet: resolved stand-alone criteria, short labels, private mapping, visible headers and strict response conversion. Preserve other shared-ranking callers until their own audit. Trace Assembly/Dressing resolved compiler sections rather than inventing a review-brief API.
- Acceptance: no UUID, slot, filename, hash, batch history or competing image numbering in model instructions/schema. Complete custom criteria survive. Sparse slots, mixed quality, non-FRONT comparisons and unavailable evidence have defined behavior; late-slot Draft is checked. UI/saved entries keep existing candidate identities.
- Validation: D1-D3 with saved Vess/Syn evidence in disposable copies, one later-slot Draft and one non-FRONT case; inspect header readability and scale. E1 plus Character board-safety. No repeat of the completed sixteen-call experiment is authorized.
- Status: in progress; Dressing and Assembly now receive temporary, header-labeled copies with distinct output/reference labels. The review receives compiler-selected section requirements with generated render-only Image 1/Image 2 binding sections removed, plus plain-language reference roles. Original images remain authoritative for hashes and saved evidence. Synthetic request capture/mapping and header readability passed; saved Vess/Syn request checks and real-image scale inspection remain.

### WP05 - Review remaining Character candidate assessments

- Dependencies: WP01-WP02 and WP04's shared-ranking compatibility contract.
- Files/interfaces: `local_body_reference_service.py`, remaining active `local_image_ranking_service.py` callers and their domain adapters identified in WP01.
- Work: audit Body/Head review instructions, comparison roles and schemas for the same unnecessary identifiers, conflicting generation commands and irrelevant evidence. Preserve each task's legitimate criteria; apply aliases where response correlation requires them.
- Acceptance: both Body provider paths retain anatomy, requested view and uncertainty rules. Shared ranking consumers keep correct image ownership; no automatic visual-header rollout based only on the Dressing pilot.
- Validation: D1-D3 using one representative completed candidate per changed contract and prepared response mappings; E1 and Character upstream-images.
- Status: in progress; shared Luna ranking now uses consecutive Image labels and privately maps responses to candidate IDs, removing IDs and board slots from its generated mapping text/schema. Non-header callers receive an explicit output/attachment order contract, and file-like reference labels are not copied into review text. Visible headers and specialized review-context minimization remain scoped to Dressing/Assembly.

### WP06 - Review Character Wizard requests

- Dependencies: WP01-WP02.
- Files/interfaces: `character_wizard_service.py`, `character_wizard_sections.py`.
- Work: audit section creation/refinement, manual instructions and legacy interview context. Send only relevant facts, reference roles, current section intent and necessary prior decisions.
- Acceptance: Body/Head/Hair authoring retains source authority and grouped-template semantics; plain-text and saved legacy structured responses still resolve correctly.
- Validation: D1/D3 for a new section and a legacy continuation; Character Wizard scenario.
- Status: audited current and legacy section creation/refinement paths. Requests use selected images in attachment order, captions, current section intent, and saved direction/history; no image slot is included in the model context. Prepared captures remain.

### WP07 - Review Costume Wizard requests

- Dependencies: WP01-WP02.
- Files/interfaces: `costume_wizard_service.py`, `costume_wizard_sections.py`.
- Work: audit observations, section interviews, legacy drafting, evidence review and private-render correction. Remove repeated snapshots and operational fields; retain selected source contributions and latest revision intent.
- Acceptance: captions match attachment order, private test renders remain comparisons, costume facts and protected template structure survive, and human criteria/acceptance remain unchanged.
- Validation: D1-D3 for one section refinement and prepared evidence/render review; Costume Wizard scenario. Split legacy whole-template adaptation if its contracts require separate changes.
- Status: audited current section interviews, legacy drafting/review, test-render review and refinement. Requests contain ordered image captions, design facts, explicit user notes and current section/draft direction; saved filenames, paths and hashes stay private. No additional prompt change identified. Prepared captures remain.

### WP08 - Review governing-template edits

- Dependencies: WP01-WP02.
- Files/interfaces: `character_container_template_service.py`, reached `local_template_revision_service.py` compatibility paths, `character_template_layout_service.py` only for shared edit contracts.
- Work: replace unnecessary operational source identities with request-local section/line labels while retaining exact frozen-source matching. Remove redundant compiled/source representations only after checking the review's actual needs.
- Acceptance: duplicated source bullets, literal structural markers and view-specific findings still target the exact intended occurrence. Old continuations and proposals remain readable; no change to promotion approval.
- Validation: D1/D3 with repeated bullets and stale-source rejection; E5. Split compatibility adaptation if WP01 reveals a distinct producer contract.
- Status: in progress; active and reached compatibility reviews now ask for request-local `Source N` labels. Saved edits and findings map labels back to the frozen source identities before existing exact-source checks. Character Asset Container previews contain only prompt text, view, and reference roles. Request capture and old-continuation checks remain.

### WP09 - Review post-render source correction prompts

- Dependencies: WP01-WP02 and WP08 if shared source-edit aliases change.
- Files/interfaces: `local_prompt_improvement_service.py`, `local_post_render_prompt_service.py`, `local_costume_post_render_service.py`.
- Work: audit observations, selected source-edit proposals and four-image trial evaluation. Send the current unfinished criteria and needed evidence once; retain attempts, seeds and acceptance history privately.
- Acceptance: edits remain source-scoped; advisory assessment cannot change human criteria status. Each trial image and response maps correctly without exposing operational IDs.
- Validation: D1-D3 for one Character correction and one Costume trial contract; prepared source selection/trial collection, E5 and Costume Wizard as surrounding regressions. Split Character and Costume fixes if both require substantial edits.
- Status: in progress; post-render evidence uses image numbers instead of candidate IDs, Costume line/criterion references use local labels, and four-image assessment maps criterion labels back before storage. Unknown criterion labels are rejected. Render-reference context contains roles/views only. Disposable response and retry checks remain.

### WP10 - Review Minor Character requests and final prompts

- Dependencies: WP01-WP02.
- Files/interfaces: `minor_character_service.py`, `minor_character_workflow_service.py`, `minor_character_templates.py`, reached `quick_character_wizard_service.py` compatibility calls.
- Work: audit intake, field interview, prompt writing, advisory review and the final reference/alignment wrappers. Preserve current accepted intent and needed correction history without serializing workspace state.
- Acceptance: STYLE/current candidate/reference roles remain distinct; native render bindings and intentional edits survive. Saved workspaces and old response contracts still resolve, and review remains advisory to locking.
- Validation: D1-D3 for one authoring/review sequence and its final render text; Minor Character scenario. Record that its maintained lifecycle assertions do not prove prompt quality.
- Status: audited current intake, field-authoring, prompt-writing and review builders. Their model context contains task fields, user descriptions, captions and image order; saved candidate/workspace identity remains in ownership and persistence records. No separate prompt change identified in the inspected path. Prepared captures remain.

### WP11 - Review reconstruction and image refinement

- Dependencies: WP01-WP02.
- Files/interfaces: `image_reconstruction_service.py`, `image_true_up_service.py`, `local_character_refinement_service.py`.
- Work: audit target contracts, source observations, comparison context and deterministic correction prompts. Keep analysis-only images separate from actual render references and retain only prior changes still governing the result.
- Acceptance: explicit removed equipment stays intentional; source pose/style cannot override current intent. Corrections retain selected suggestions and operator feedback, and final render text has no operational ancestry dump.
- Validation: D1-D3 for one reconstruction correction and reached Character refinement contract; reconstruction scenario. Split the refinement adapter if its active continuation requires a separate change.
- Status: in progress; model-facing target briefs now project source records to semantic roles/captions and style text, omitting source filenames, UUIDs and hashes. Comparison context sends only view, image roles and task wording. New Head-Image Edit render records capture compiler-resolved review criteria with image references translated to semantic roles; refinement analysis no longer receives the full numbered production prompt and clarifies that render-role descriptions do not add analysis attachments. Older saved records without the projection state that authored criteria are unavailable. Disposable reconstruction/refinement captures remain.

### WP12 - Review Inventory descriptions and image-to-prompt drafts

- Dependencies: WP01-WP02.
- Files/interfaces: `image_prompt_generation_service.py`, `image_catalog_service.py` metadata request builder.
- Work: audit stable identity extraction, catalog metadata and prompt drafting. Ensure private asset identity and source filenames do not become descriptive content; preserve actual visual observations and relevant drafting intent.
- Acceptance: factual identity/catalog fields keep their existing schemas and meaning, and drafting returns usable positive/negative prose without extra provenance.
- Validation: D1/D3 for all three roles with prepared responses; Inventory edit and Image Generation scenarios as surrounding regressions. Model adherence is unverified without live calls.
- Status: audited clean for the inspected producers. Inventory metadata requests contain category-specific task text and the image attachment; catalog/job IDs stay in the private ask manifest. Image-to-prompt drafting sends the image with task instructions and no asset identity or source path. No prompt change needed.

### WP13 - Review Narrative authoring requests

- Dependencies: WP01-WP02.
- Files/interfaces: `narrative_prompt_service.py:llm_request`, `narrative_generation_service.py` prompt/interview preparation and collection.
- Work: select semantic element, backdrop and assembly context. Use local element labels and deterministic conversion for editable appearances. Keep current saved intent, relevant unresolved questions and latest direction; remove superseded proposals and repeated operational snapshots from model context.
- Acceptance: interview edits map to the exact original element despite duplicate names; current overrides, transparency, exclusions, height relationships, crop authority and no-image limitations survive. Prompt freshness still uses the full private basis. Source groups and placed composites keep distinct meanings.
- Validation: D1/D3 captures for interview, subscene synthesis, cropped backdrop and both assembly modes; E2. Split any mode that requires an independent response adapter before implementation.
- Status: in progress; new requests now use schema-enumerated local element labels, reduced reference metadata, text-only interview history and projected source-group/backdrop context. File-like backdrop titles are replaced by a semantic role. Response conversion preserves saved element IDs and rejects unknown labels. Prompt captures and existing-workflow verification remain.

### WP14 - Review Body and Head final render prompts

- Dependencies: WP01 and WP05-WP06 for their requirement inventory.
- Files/interfaces: `Scripts/Run_Body_Reference_Jobs.py`, `Scripts/Run_Head_Image_Edit_Jobs.py`, `Config/Prompt_Templates/body_reference_v2.md`, `head_image_edit_v2.md`, `head_image_edit_operations.md`, reached Body wrapper in `local_body_reference_service.py`.
- Work: inspect emitted local-generation sections, final wrappers and ordered binding prose. Remove irrelevant metadata/repetition at its producer while preserving authored sections, view locks, mannequin rules, head operations and hair/framing requirements.
- Acceptance: actual compiled prompts contain only applicable visual instructions and defined references. Source maps retain full provenance; saved original prompts remain untouched.
- Validation: D1/D2 isolated compilation for the changed operation and a relevant non-FRONT/phase-change case; Character upstream-images. Review shared compiler changes against WP16 before landing them.
- Status: audited compiled Body/Head final prompts and their source-map boundary. Prompt prose is drawn from selected semantic sections, view instructions and explicit reference roles; job IDs and source paths remain in artifacts/manifests. No template wording change identified. Isolated prompt captures remain.

### WP15 - Review Assembly and Dressing final render prompts

- Dependencies: WP04; WP14 if shared helpers change.
- Files/interfaces: `Scripts/Run_Character_Assembly_Jobs.py`, `Scripts/Run_Costume_Dressing_Jobs.py`, `Config/Prompt_Templates/character_assembly_v2.md`, `costume_dressing_v2.md`, `costume_rotation_v1.md`; reached `pipeline_compiler_support.py` and `chatgpt_prompt_contract.py` render helpers.
- Work: audit final emitted task/subject/preserve/change instructions, rendered target labels and notes. Reduce duplicate provenance and conflicting instructions, retaining natural head joins, authored hair completion, garment ease, equipment exclusions and mode/view rules.
- Acceptance: Assembly, reference/no-reference Dressing and rotation keep their own attachment contracts. Reviewer wording and temporary headers do not reach rendering. Generic shared changes do not alter unrelated or saved requests.
- Validation: D1/D2 representative compilation per changed contract, including one non-FRONT view; recheck WP04 review-brief completeness against final resolved requirements; E1 and Character source-consumption.
- Status: final reference wrappers now use ordered semantic roles without user/file labels; Costume Qwen detail guidance uses role labels. Assembly/Dressing generation instructions remain compiler-owned and separate from review headers. Representative compilation and source-consumption checks remain.

### WP16 - Review Narrative final render composition

- Dependencies: WP14.
- Files/interfaces: `narrative_prompt_service.py:assemble_prompt`, `narrative_generation_service.py` render construction; assembly/reference owners only when their model-facing projection needs correction.
- Work: audit prose plus deterministic image bindings, placement constraints, crop instructions and harmonization wrappers. Resolve internal target IDs to unambiguous semantic/local labels while leaving placement and source membership private and authoritative.
- Acceptance: exact subject counts, actor ownership, equipment exclusions, target canvas, transparency, crop boundaries and source rectangle placement remain correct. No repeated source-generation records or internal IDs appear in final prose.
- Validation: D1/D2 capture subscene, crop and both assembly paths; E2 plus Narrative finishing. Keep lettering/publishing behavior outside prompt cleanup.
- Status: image-input prompt rendering no longer falls back to `applies_to_element_id`; the final wrapper uses ordered image roles and only an explicitly supplied semantic target. Narrative's separate assembly prompt continues to describe placement while IDs and source membership remain private. Capture checks remain.

### WP17 - Review Image Generation final preparation

- Dependencies: WP03, WP10-WP12 and earlier final-prompt packets where shared preparation is affected.
- Files/interfaces: `ad_hoc_image_generation_service.py`, `ai_request_preparation_service.py`, `comfyui_prompt_compiler.py`; `image_production_service.py` only if its verified prompt projection is involved.
- Work: audit appended reference labels, positive/negative globals and text-encoder inputs in prepared native graphs/requests. Remove app-generated metadata at its source. Preserve literal operator prose and required sampler/render controls.
- Acceptance: no preparation stage reintroduces private metadata into model text. Generation/edit modes and their ordered image inputs retain supported behavior. Existing globals retain intended meaning; no machine-configuration rewrite occurs implicitly.
- Validation: D1/D2 native render captures with globals enabled/disabled and text/image modes; E3, then E4 if shared native preparation changes.
- Status: filename-shaped Image Generation reference labels are excluded from appended final prompt text, using a semantic reference role or generic image number. Operator-authored descriptive labels remain. Native seed/settings stay in render controls. Prepared renderer captures remain.

### WP18 - Reconcile documentation and complete the review

- Dependencies: WP01-WP17 or recorded evidence that a named family needs no change.
- Files/interfaces: this plan, the linked image-identity plan's integration status, affected documentation owners above and [ADR 0073](../../Docs/DECISIONS/0073-llm-prompt-context-projections.md).
- Work: close every inventory row as changed, verified clean or explicitly deferred with reason and next action. Summarize input reductions, preserved criteria, mapping/compatibility checks and visual-quality limits. Do not claim model-quality improvement from prepared responses.
- Acceptance: all active model inputs are accounted for, no unexplained operational fields remain in captures, production records/creative data remain intact and the linked identity plan does not retain a duplicate pending implementation packet.
- Validation: E4 once after integration, D3 new-versus-frozen request comparison, link checks, `git diff --check` and final diff review. Archive only after implementation meets the goal; acceptance of this planning document alone is not completion.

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

Use Python 3 for disposable scripts. Prefer `python3`; verify any fallback interpreter per AGENTS.md. No new permanent tests, dependencies, coverage targets, model changes or live calls are approved. Any later live check needs a separate explicit request, named cases and a call cap through AI_Proxy. The prior identity experiment's sixteen-call cap is already exhausted.

## Risks and alternatives

- A small prompt may omit a custom requirement. Keep a requirement-to-input audit and treat an unresolved source as an explicit limitation; never silently trim it to a size target.
- A clean task prompt can still receive metadata through guidance, reference captions, schemas or renderer additions. Validate the final composed request at each actual boundary.
- Labels can fix response ownership while visual attribution remains wrong. Preserve the limited pilot evidence and distinguish human visual inspection from label-set validation.
- Interview history can contain still-binding creative intent. Retain current accepted decisions and unresolved facts deterministically; keep full history privately instead of blindly truncating it or paying for a new summarization call.
- Shared helpers can affect compatibility consumers. Use opt-in domain changes first where contracts differ; extend an existing owner only after verifying the shared semantics. Avoid a new universal prompt framework.
- Header copies can change image scaling. Inspect effective artwork scale and readability before rollout; return to the design if acceptable detail cannot be preserved with existing Pillow capabilities.

## Open questions

No product-scope question remains. Joe selected both LLM requests and final image-generation prompts. This draft recommends the existing visible-header pilot for Dressing/Assembly production integration; acceptance of the whole plan settles that recommendation. Exact field inventories and any required packet splits are explicit WP01/domain investigation work.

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
- Remaining: composed transport captures for every changed request family, later-slot Draft review check, real-image header-scale inspection using the workspace's header projection, and the remaining mapping/retry checks are not complete. The live dashboard can read the saved Vess/Syn boards and replace reviews; direct repository access to `E:/Zet/Zet_Library_v5` remains unavailable. Live board runs used deployed build `1d1ee591`, so validating the current workspace changes through the dashboard requires running those changes in an environment connected to the library and AI_Proxy. Keep the plan active; no further live calls are needed unless the updated implementation is running.

## Validation observed during implementation

- Inspected active prompt producers and their model-visible construction paths across the in-scope packets. No live model call, renderer, normal-library service method or production queue action was run.
- `npm.cmd run test:e2e` passed all 20 approved isolated scenarios in 2.2 minutes. The live Narrative scenario was not run.
- A disposable fixture under ignored `test-results/llm-prompt-review/` passed the scoped capture/mapping checks described above. It used synthetic images, fake model responses and no AI_Proxy submission; the source images' hashes remained unchanged. The visible header copies were inspected but their effect on real artwork scale remains unverified.
- `git diff --check` passed after implementation edits. Existing LF-to-CRLF notices were reported for several working files. E4 passed all twenty approved scenarios, including the existing Dressing/Assembly and board-safety journeys. Targeted E2 passed 2 scenarios, E3 passed 2 scenarios, and E5 passed 1 scenario. Remaining disposable captures, saved Vess/Syn and later-slot Draft checks, real-image scale inspection, and mapping/retry checks are incomplete. No model-quality result is claimed.
- Python 3.14.6 was verified; AST syntax parsing passed for all 21 changed Python files. This is a syntax check, not an application test.
- Updated this plan, the linked image-identity plan's implementation status, the affected Prompts, Local Characters and Narrative component docs, and ADR 0073. Local links in both active plans resolve. A broader check of modified component docs surfaced four stale links already present at HEAD; no link changes were added in those locations. Complete integration-level validation remains before closing the plan.
