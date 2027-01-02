# Prompt compilation and reference contracts

## Grouped character and costume authoring (2026-12-02)

`character_template_layout_service.py` owns physical groups, logical role expansion,
conversion and physical role edits. Body/Costume groups contain General, View notes
and Avoid; Equipment contains General and View notes; Assembly contains Requirements,
General and View notes. Preserve these level-three headings; use level four for
additional content headings. Each role conditions independently. The strict section
parser exposes the original logical names with actual physical line provenance, so
compiler normalization and generation/analysis selection keep their existing inputs.
Old marked sections remain readable. Brief editing guides are outside emitted sections.
The full shared authoring manuals own detailed tag syntax. Generic view JSON, shared
helpers, Head operation Markdown and the final Body wrapper keep their shared ownership.

## Versioned shared templates (issue #350)

`shared_template_service.py` reads the version 1 Character, Costume, and Outerwear
Markdown marker and retains bullet source locations, roles, and selectors. It
provides context-based selection for consumers as they adopt the format. The
context distinguishes a missing wardrobe value from an explicit `@none`,
evaluates body and head orientations independently, and separates review and
Inventory Identity material from generation lines. Expression slot selectors
are restricted to Character `preserve` lines routed to Expression. The
reader retains exact source lines and returns inclusion or exclusion reasons.
Header fields keep physical locations and provide typed fitment (unset, none,
or text), hair-crop boolean, and named text/enum values for later compiler
adapters. Legacy field spellings resolve to these v1 settings:

| v1 setting | Accepted header names | Compatibility owner / behavior |
| --- | --- | --- |
| `character_name` | `Character Name` | Character identity; file title remains the display fallback. |
| `phase` | `Character Phase`, `Phase` | Phase-local Character and wardrobe ownership. |
| `species` | `Character Species`, `Species` | Character and species-rule resolution. |
| `presentation` | `Character Gender`, `Gender Presentation`, `Gender`, `Presentation` | Body Reference modesty default and gender-sensitive prompt settings. |
| `canonical_art_style` | `Canonical Art Style` | Character-wide render style when the consumer reads it. |
| `standing_barefoot_height`, `eye_height`, `shoulder_width`, `body_depth` | Same-named legacy labels | Body and Assembly geometry metadata. Values stay authored text with units. |
| `fitment` | `Fitment`, `Body Reference Fitment`, `Body Reference Fitment Override` | Missing/blank means the existing phase and presentation default, `none` omits fitment prose, and other text overrides it. |
| `head_edit_hair_crop` | `Hair Crop`, `Head Hair Crop`, `Long Hair Crop` | Optional Head Edit crop boolean. Only `yes` and `no` are valid. |
| `costume_name`, `costume_type`, `costume_role` | Same-named legacy labels | Wardrobe identity; a present Costume Type must agree with the Character/Costume/Outerwear marker. |
| `footwear`, `footwear_contact`, `footwear_grounding` | `Footwear`, `Footwear Contact` / `Footwear Contact Rule`, `Footwear Grounding` / `Footwear Grounding Rule` | Dressing contact and grounding inputs, retained as text. |

`Height`, `Weight`, `Dimensions`, and `Contact` remain typed text settings for
compatibility but have no new universal interpretation. Inventory Identity is a
separate heading, not header metadata. Downstream milestones own prompt insertion
and inherited identity projection. `CostumeService` updates exact Character v1
`costume` or `outerwear` selector keys when its existing wardrobe rename succeeds,
under the shared template-promotion lock. It leaves unrelated selectors and
legacy templates unchanged. The
existing compiler section reader rejects versioned sources so a v1 master cannot
silently compile as an empty legacy section map. Unmarked and grouped templates
keep their current reader and compiler behavior. Workflow prompt insertion and
review routing are owned by their downstream milestones.

Issue #350's disposable fixture is staged with
[`seed_template_exercise.py`](../../zet/scripts/seed_template_exercise.py). It
requires the Zet Test app on port 8082, reads the source catalogs in read-only
mode, and writes only the dedicated `Template Exercise` universe through the
Test app API. It recreates relevant entity roles and reference-set membership
with Test-local IDs, stages the source Moonsea Tsaeytte and Space Syn cases as
Test characters Elphy and Pinky, seeds an unlinked-subject Narrative control
with proposed contexts held for #353, and protects locally edited masters. Mira
and the three synthetic wardrobe templates use the active legacy format so the
resettable exercise remains runnable before migration and downstream v1 prompt
consumers are defined. The seed reapplies the accepted styles and assigns
`codex:gpt-6-luna` to every managed Test-universe LLM role. The
[legacy source hash and reference-order baseline](../../fixtures/template-exercise/legacy-baseline.json)
records the staged masters without copying their full prose. Codex selects Draft
for each generation job it submits while preparing this fixture. This operator
choice does not alter Zet render behavior or defaults.

## Body-Reference Fitment Override (issue #322)

The optional `BODY_REFERENCE_FITMENT_OVERRIDE` section in a character phase
replaces Body-Reference fitment clothing. Missing, blank, or whitespace-only
sections use the phase and gender-presentation default from
`TECHNICAL_MODESTY_LAYER`. A section containing only `none` omits both fitment
heading and clothing prose. Existing Character.md files can omit the optional
section and continue to validate. The Body compiler resolves this once for
traditional and local prompts, including V1 compatibility output and V2 analysis.
Source maps retain the character section attribution for authored overrides.
The Qwen wrapper uses the compiled selection, and container reviews apply each
candidate's captured prompt requirements independently. Prepared prompts and
existing finished images keep their captured inputs.

## Cropped Head references for long hair

For hair that extends past the shoulders, set `HEAD_EDIT_LONG_HAIR_CROP` to `yes`. Head Image Edit frames the head and shoulder tops and lets visible strands continue through the crop. An empty or missing setting leaves the crop off, including on legacy templates. Character Assembly uses its own Requirements for the final endpoint, shape and overlap over the matching body. The Wizard and Head template improvement can propose changing the setting. Ask can show the section edit, which the Template Editor validates when saved.

The same layout owner provides the shared AI authoring contract. The role registry
selects an output contract; common AI_Proxy publication composes it once for Codex
and Ollama, including skill-free wizard observations and line reviews. Helpers
preserve grouped roles and their independent scopes, while facts-only calls leave
template assembly to Zet. See [LLM roles](LLM_ROLES.md#shared-template-authoring-contract-2026-12-02)
for provider accommodations, legacy interviews and frozen-request provenance.

The [migration CLI](../../zet/scripts/migrate_character_templates.py) supports report,
apply/resume and restore. Report stages exact backups, proposed bytes, diffs and source
applicability checks outside the target library. Apply requires the reviewed manifest
SHA256, matching root, compatible runtime, quiesced writers and runtime/queue fences.
It preflights every master before journaled atomic per-file writes. Replay is a no-op;
restore refuses later human edits. Only current masters are discovered. See
[ADR 0062](../DECISIONS/0062-character-template-role-headings.md) and the
[implementation/rollout record](../../plans/completed/character-costume-template-organization.md).

Head Image Edit uses `HEAD_EDIT_DESCRIPTION`, `HEAD_EDIT_PRESERVE` and
`HEAD_EDIT_REVIEW_CRITERIA` for required authoring. The description is conditioned
for every requested head view by the shared view-tag service. Untagged facts apply
to all views; leading head-view tags scope individual lines. Optional reference
and expression guidance remain separate. Phase Change requires
`HEAD_EDIT_PHASE_CHANGES`. Existing masters with `HEAD_EDIT_FRONT_DESCRIPTION`
and `HEAD_EDIT_VIEW_OVERRIDES` are read through the shared layout adapter; the
reviewed one-time migration merges them into the canonical description. New
authoring writes only the canonical section. See [ADR 0054](../DECISIONS/0054-edit-only-head-images.md)
and the issue 156 rollout record in [Testing](../Testing.md).

Every newly compiled Head Image Edit generation prompt ends with a shared
transparent RGBA background constraint. It requires zero-alpha pixels outside
the framed head, hairstyle and needed context, and overrides conflicting
background prose and reference backgrounds. Reference-based compiler guidance
preserves subject identity and style while leaving the background to this final
constraint. Analysis prompts and previously frozen render requests are unchanged.

Character Assembly accepts optional `CHARACTER_ASSEMBLY_GENERAL_INSTRUCTIONS` and `CHARACTER_ASSEMBLY_VIEW_INSTRUCTIONS` in `Character.md`. Assembly requirements, general instructions and view notes use the body orientation for unqualified view tags, with explicit head/body domains available. Both optional sections compile under Subject Details after legacy assembly requirements; blank sections add no prose. Active Character Asset Container Assembly resolves applicable `LIB:REF` tags from its selected universe and appends their approved Inventory images after the matching Body and Head sources. Repeated citations share an input. Local generation prompts identify supplemental image numbers in the cited prose, and submitted requests freeze the ordered bytes for Retry. Dedicated text previews declare prerequisite inputs and remain non-renderable. Existing completed images and retained legacy batches keep their recorded inputs.

## Head Image Edit framing and Assembly source roles (2026-12-19)

Head Image Edit keeps the head prominent. It includes shoulder or back context
only when needed to show an explicitly authored hair endpoint. Unspecified long
hair may continue beyond the lower frame, and visible body context follows the
head's orientation. The source crop does not establish hair length. Assembly
takes body geometry and pose from Image 1 and the head and hairstyle from Image
2. Hair completion remains limited to an endpoint explicitly authored in
Character Assembly requirements. See [Local Characters](LOCAL_CHARACTERS.md#long-hair-framing-and-assembly-handoff-2026-10-27).

## Character and costume source editing (2026-10-26)

[TemplateValidationService](../../zet/services/template_validation_service.py) validates unsaved canonical phase templates. The shared section parser, existing character/costume schema and required-content checks, and concrete eight-view conditioning provide diagnostics and original-line applicability. It rejects malformed reserved controls, controls outside marked sections, invalid resource syntax and unresolved task-template placeholders in emitted prose. Optional legacy character sections remain optional. Validation is deterministic and does not require a batch, prerequisite images or AI services; resource existence and pipeline-specific runtime inputs remain compilation concerns.

[SourceEditorService](../../zet/services/source_editor_service.py) recognizes `Character.md` and `Costume_*.md` only under the selected universe's canonical character phases. Section links open complete files. Analyze/diff are read-only; Save repeats validation and checks the loaded disk digest under existing template change/promotion locks before an atomic replacement. Saving normalizes line endings for the current platform and separates recognizable packed bullets in marked sections. Each bullet should be on its own line. Diff compares the draft with current disk text, including formatting-only and final-newline changes. Refreshing Diff never updates the save baseline. Master edits leave accepted batch overlays, frozen asks/retries and image publications unchanged. Pipeline manual template editing opens the canonical master in Template Editor; saved batch proposals retain their separate acceptance/promotion workflow.

## Costume render-mode conditioning (2026-10-26)

`Run_Costume_Dressing_Jobs.compile_costume_dressing_job` takes a rendering mode independently of local/traditional pipeline mode. `CostumeRenderModeService` supplies the same ordered references to slots, staging and text previews. Rotate uses `costume_rotation_v1` to assign target geometry and dressed appearance to separate references. Mode settings and image profiles are captured with each prepared request.

Local generation prompts open with a single full-body figure. Dressing edits the person in Assembly in place. A dressed reference supplies garment appearance when attached, and authored costume details guide both dressing modes. Rotate uses the target Assembly or layered base costume as its in-place canvas and binds the selected dressed source second for appearance. The BACK prompt adds direct rear landmarks through `costume_rotation_target_cues` in the view configuration. In multi-image edits, `<imageN>` follows attachment order in the opening instruction and in authored citations. Supplemental references supply only the details cited in the costume specification. Saved requests retain their captured order.

Existing view bullets compose with an optional inline annotation, for example:

```markdown
- [bl,br] Preserve the continuous rear hem. <!-- ZET:RENDER_MODES rotate -->
```

Supported values are `doll-dressing-ref`, `doll-dressing-no-ref`, and `rotate`, comma-separated. Untagged prose applies across modes. The costume compiler filters modes before deriving normalized equipment/visibility facts; `ViewContext.render_mode` also supports mode-conditioned source lines. Compilation strips annotations and records mode decisions/source lines under `render_mode_conditioning` in the source map. Malformed/unknown annotations and annotation leakage fail compilation. Mode tags are for reusable source instructions whose applicability differs across modes, not for duplicating compiler-owned reference binding.

`costume_mode_conditioning_service.scoped_replacement` partitions an existing prose line into disjoint view/mode scopes. Unchecked cells retain original wording; checked cells receive the replacement. Source markers, placeholders, resource declarations and canonical metadata are protected. Costume post-render sessions propose source edits rather than replacing compiled image prompts. The complete session diff is approved before private tests and explicit master save. See [Local Characters](LOCAL_CHARACTERS.md#costume-dressing-modes-and-adjustments-2026-10-26) and [ADR 0033](../DECISIONS/0033-costume-post-render-adjustments.md).

Prompt Generator Pilot drafting/packet services are retired; historical adopted-image prompt provenance remains stored.

## Independent Head-Image Edit authoring (2026-10-22)

[Run_Head_Image_Edit_Jobs.py](../../Scripts/Run_Head_Image_Edit_Jobs.py) compiles
[head_image_edit_v2.md](../../Config/Prompt_Templates/head_image_edit_v2.md), with
source-mapped operation wording in [head_image_edit_operations.md](../../Config/Prompt_Templates/head_image_edit_operations.md).
It requires authored `HEAD_EDIT_DESCRIPTION`, `HEAD_EDIT_PRESERVE`, and
`HEAD_EDIT_REVIEW_CRITERIA`. Description lines use the shared head-view tag
grammar; untagged facts apply to every view. The Character Wizard emits the
canonical description. Reference, expression, and phase-change guidance retain
their separate optional sections.

The shared three-quarter operations orient by anatomical side of the head and
screen direction. They do not use ears as camera landmarks or imply that ears
must be visible; authored ear visibility and natural hair occlusion remain
character-specific. Rear three-quarter operations identify the back of the head
as the dominant surface and reproject the hairstyle and attached features
together. See [issue 163](../../plans/completed/issue-163-head-ear-visibility.md)
for verification and limits.

During rollout, the compiler reads old `HEAD_EDIT_FRONT_DESCRIPTION` and
`HEAD_EDIT_VIEW_OVERRIDES` as separate physical fragments. The shared conditioning
service applies each fragment's own directive state and preserves original source
lines in the prompt map before combining emitted text. Mixed nonempty canonical
and legacy sections fail with a clear conflict. The report/apply migration is
owned by the existing [template migration CLI](../../zet/scripts/migrate_character_templates.py)
and targets current Character masters only. It rejects default and canonical-only
scopes that need explicit review. Old sessions, captured prompts, retry requests,
and published assets are not rewritten. See [ADR 0077](../DECISIONS/0077-head-edit-description-tags.md)
and the [issue 156 rollout record](../Testing.md#head-edit-description-rollout-issue-156-2026-12-07).

Prompt selection keeps the primary edit canvas first and scoped guides afterwards.
FRONT text-only suppresses PRESERVE; a reference edit keeps it unless applying a
phase change, which uses PHASE_CHANGES instead. Non-FRONT views omit phase rules
and edit the target batch's selected FRONT. These compile-time choices are frozen
into each request; later master edits do not rewrite saved production records.

`ZET:PROMPT_PACKET` declarations in operation substitutions are analysis metadata.
The static renderer removes them before final marker validation and source-map
line construction, retaining declarations in `prompt_packet_declarations` alongside
those from the task template. Residual ZET marker errors identify the actual
marker text, final-prompt line, and mapped source file/section when available.
This also applies to declarations supplied by selected sections; it does not
relax the character/costume editor's authored-source validation rules.

Dedicated versioned presets use the trial checkpoint and 1024-square output,
empty negative text and disabled prompt globals. Staging disables reference-label
appending. Saved inputs retain ordered private bytes/hashes, recipe/template
revision and render settings. Optional `render_config.overrides` carries frozen
steps, CFG, sampler, scheduler, denoise, text encoder and VAE through Image
Generation submission/retry; absent overrides preserve existing behavior. Prepared
provider requests retain their immutable graph/reference policy. Scheduling and
human acceptance limits belong to [Local Characters](LOCAL_CHARACTERS.md#independent-head-image-edit-2026-10-22).

Prompt generation spans character templates, structured scenes, and independent Narrative prose. This document owns shared compilation and attachment mechanics; scene workflow details live in [SCENE_BUILDER](SCENE_BUILDER.md) and [NARRATIVE](NARRATIVE.md).

## Species in Body Reference

Body Reference resolves the Character.md Species field against the universe's
[catalog](../DATA_MODEL.md#species-catalog). Its prompt and source map use the
same catalog read. Legacy field labels and alternate names still resolve.
An empty legacy field uses Human. An explicit unknown value requires correction
before compilation. The Human definition omits the obsolete fantasy-species
negative rule, including when an existing universe catalog still contains it.
Other Human guidance and non-Human species rules remain catalog-driven. Prepared
renders keep their captured prompt and inputs.

## Character compilation path

Inputs are character/costume Markdown, job metadata/views/references, [Prompt_Task_Bundles.json](../../Config/Prompt_Task_Bundles.json), [Prompt_Templates](../../Config/Prompt_Templates/), and supporting section/view configuration.

1. [Compile_Character_Template.py](../../Scripts/Compile_Character_Template.py) `load_template_sections_with_sources` parses section markers with source provenance; `select_sections_for_prompt` resolves template-requested required/optional sections. Unknown/missing/invalid markers are compiler errors, not invitations to fabricate text.
2. [PromptTemplateService](../../zet/services/prompt_template_service.py) conditions sections through [view_conditioning_service.py](../../zet/services/view_conditioning_service.py), filters generation/analysis variants and local/traditional mode blocks, and passes selected text/metadata to the static renderer.
3. [Build_Static_Final_Prompt.py](../../Scripts/Build_Static_Final_Prompt.py) `render_static_prompt_with_source_map` resolves placeholders, metadata tokens and referenced-image citations. [Job_File_Utils.py](../../Scripts/Job_File_Utils.py) and [pipeline_compiler_support.py](../../zet/services/pipeline_compiler_support.py) centralize job/bundle/reference support.
4. `compile_*_job` functions in [Run_Body_Reference_Jobs.py](../../Scripts/Run_Body_Reference_Jobs.py), [Run_Head_Image_Edit_Jobs.py](../../Scripts/Run_Head_Image_Edit_Jobs.py), [Run_Character_Assembly_Jobs.py](../../Scripts/Run_Character_Assembly_Jobs.py), and [Run_Costume_Dressing_Jobs.py](../../Scripts/Run_Costume_Dressing_Jobs.py) produce artifacts used by active local services. [Run_Expression_Jobs.py](../../Scripts/Run_Expression_Jobs.py) and [Run_Scene_Appearance_Jobs.py](../../Scripts/Run_Scene_Appearance_Jobs.py) compiler files remain present; traditional generation retirement still applies.

Outputs include `Compiled_Sections.md`, final/analysis prompt variants where supported, `Prompt_Source_Map.json`, diagnostics, dependency manifests, and ordered image bindings. Source maps are the first tool for tracing unwanted text; edit canonical sources/templates rather than patching generated output as a lasting fix.

Costume-Dressing section normalization recognizes a label separator only outside
valid `LIB:REF` tags. Inline library references therefore remain intact in prose
bullets as well as labeled bullets and resolve through the shared reference lookup.

The final ChatGPT image-input wrapper names attachments by order and semantic role. It does not copy user/file labels or internal target IDs into prompt prose; exact paths, source identity, and ordered bindings remain in the private request manifest. Image Generation rewrites and final preparation retain authored descriptive labels, while filename-shaped labels are replaced by a generic numbered reference or the supplied semantic role. Frozen rewrite records retain original labels for provenance.

New LLM requests use task-specific semantic context projections and request-local response labels where correlation is required. Zet retains source identities and reversible mappings; frozen prompts and retries are not rewritten. See [ADR 0073](../DECISIONS/0073-llm-prompt-context-projections.md).

Local character template trials use [TemplateSourceService](../../zet/services/template_source_service.py): context-local source text overrides preserve canonical source paths in source maps without changing masters. The four adapters compile through `compile_with_revision`; final prompt artifacts receive a revision stamp, and source hashes identify the text actually compiled. Static templates, marked sections and metadata-field readers share this overlay. Library/project source IDs rebind across relocation/releases. [Local characters](LOCAL_CHARACTERS.md#prompt-review-staged-generation-and-image-refinement-2026-10-18) owns proposal, trial and promotion behavior.

Custom same-batch reference recipes preserve matching prerequisite inputs and replace only the optional anchor. Compilers label the actual source view and distinguish design continuity from target orientation; individual asks freeze ordered reference bytes. Generated compiler guidance lists visibility sets directly from the parser rather than relying on a missing historical guide. The [character authoring manual](../../Shared_Library/Characters/_Shared/Character_Template_Instructions.md#view-visibility-tags) provides the human-readable group list.

## View-conditioned source language

Use [shared templates/instructions](../../Shared_Library/Characters/_Shared/) and the authoritative parser for exact syntax. `ZET:VIEW_DOMAIN` chooses body or head context; `ZET:VIEW_DEFAULT` supplies visibility defaults; bullet view tags filter prose; `ZET:CANON_ONLY` and `ZET:SPATIAL` carry specialized semantics. Body and head can have independent orientations. `normalize_view` accepts supported aliases, while `resolve_anatomical_side` translates anatomical sides into screen/depth language for the requested view. Fixed spatial features require explicit visibility; unqualified left/right in spatial annotations can fail compilation.

Costume reference prompts are compiled for a known body and head view. Put visibility choices in view-tagged source lines so the emitted prompt states important visible or hidden details directly. The Tsaeytte rear-view repair uses this pattern for the overskirt, jewelry, and near-side earring; the local costume orientation text fixes the rear-quarter face contour and hides the eye.

Generation and analysis templates use `IMAGE_PROMPT_ONLY`/`ANALYSIS_PROMPT_ONLY` blocks; malformed/nested/unclosed variants fail. Consult the mode-filter implementation before changing local/traditional content. [View tagging specification](../../Docs-Joe/ZET_View_Conditioned_Template_Tagging_Spec.md) provides preserved design intent, but parser/tests own supported behavior.

For local Head-Image, place view-specific image instructions such as
`* [bl] Ear Reference Image, use for ear shape: {{LIB:REF:elf-ears-back-left}}`
inside `HEAD_DESCRIPTION_VIEW_OVERRIDES` under `ZET:VIEW_DOMAIN head`.
Source-backed prompts omit `HEAD_DESCRIPTION_FACTS` unless applying phase changes;
view overrides remain visible. Local Construct prompts also include the authored
Gender Presentation field for text-only targets, phase changes, and face-visible
views derived from a same-phase FRONT. The same-phase FRONT source remains the
presentation authority. Tags are filtered before image resolution, so only
the matching view's resource is appended. Static rendering replaces image tags
inside compiler-composed metadata text as well as ordinary marked sections.
Head compilation resolves resources in
the supplied universe, and both batch rendering and fresh/cached render slots
freeze the compiler's ordered references. Existing submitted inputs remain frozen.
An accepted batch template revision overrides subsequent master edits: make and
accept a manual child revision to bring those edits into an existing batch, then
recompile before generating new renders. Manual child edits may change valid
`LIB:REF` bindings; compiler placeholders and section markers remain protected,
and model-proposed edits retain the stricter reference-preservation rule. Acceptance
still recompiles all eight previews and validates the referenced image files.

Post-render Character.md trials use the same context-local source overlay and
ordered render-input freezer. Selected corrections affect only Character.md;
the compiled eight-view previews and two private renders per affected rendered
view do not change the batch prompt artifacts. Keep writes the accepted source
and active revision, then recompiles currently renderable batch prompts. Assembly
now consults an accepted post-render revision during future compilation while
continuing to skip pre-render prompt acceptance.

### Supplemental template images (2026-10-19)

Template image tags supplement pipeline prerequisites; their presence is not an
unexpected-reference error. Body-Reference validates its optional batch design
anchor separately, then appends images from the view-filtered template. Head and Dressing retain their required source roles. Local Assembly now excludes
supplemental images and tags, as described below. Supplemental resolution
uses the supplied universe; images never substitute for missing required sources.
Compilers and render slots preserve the complete ordered resource manifest for
fresh and cached prompts, including initial Body candidates. Retry still replays
the previously frozen prompt and images.

The shared Body/Head Qwen workflows bind every supplied image in citation order,
including a front Head render supplied only with a template anatomy image. They
validate files and the ten-image backend limit; prerequisite semantics belong to
the pipeline compiler. Reference-count cache metadata describes all bindings.
The historical text/edit profile names do not impose zero/one-image limits.

For anatomy references, put scope and exclusions in a section actually emitted by
the local prompt. Head view overrides survive source-backed compilation; the
local Head prompt does not emit the traditional-only source-rule and character-
requirement placeholders. Specify which anatomy the reference governs and which
reference background, material, framing or display geometry should be ignored.

## Scene and Narrative prompt paths

The structured scene compiler, Qwen scene prompt compiler, measured spatial guidance and cleanup are preserved in the [offline archive](../../Archive/scene-builder/README.md). They are not active producers. Shared character helpers and the Narrative/Qwen prompt path no longer import that geometry/compiler.

[narrative_prompt_service.py](../../zet/services/narrative_prompt_service.py) uses `llm_request` for structured interview/synthesis requests and `assemble_prompt` to combine coherent prose with deterministic image/reference bindings. It does not use the Scene Builder compiler as its authoring engine.

Active Narrative and local-character Qwen Image 2.1 renders use
[shared preparation service](../../zet/services/qwen_reference_preparation_service.py)
to prepare private reference snapshots. Machine settings in
`[ComfyUI.QwenImage21]` override the selected preset's per-reference and aggregate
pixel budgets. The default limits are 1,048,576 pixels per image and 6,291,456 total;
resizing preserves aspect ratio, alpha, reference order, and source bytes, aligns
dimensions down to multiples of 32, and never enlarges. Prepared graphs set
`TextEncodeQwenImage21.resolution=0`, so the encoder keeps the prepared reference
size instead of scaling it to the output canvas. Output latent dimensions remain
separate. Pending submissions recover their saved graph and prepared-image hashes;
they do not pick up changed settings. See [NARRATIVE](NARRATIVE.md) and
[DATA_MODEL](../DATA_MODEL.md) for settings and recovery details.
The registered Qwen Head-Image-Text and Local Character Edit compilers append
configured positive and negative prompt globals to the native text encoder,
unless prompt globals are explicitly disabled. The shared compiler records the
effective text in compilation metadata; changing the compiler affects only new
requests, while queued jobs keep their frozen workflow. See
[`comfyui_workflow_registry.py`](../../zet/services/comfyui_workflow_registry.py).
The same machine table configures the Qwen prefix cache (`cache_device` accepts
`auto`, `cpu`, `gpu`, or `off`; `cache_dtype` accepts `default`, `int8`, or
`int4`). Metadata records configured placement/precision separately from whether
ComfyUI inserted and ran the cache node.

Narrative text synthesis now uses the repo-owned Qwen skill to govern scene/rendering prose,
including length and structure. Generic shortest/concise instructions and forced openings no
longer compete with that guidance. It retains equipment exclusions, anatomy, gesture ownership
and relative-height comparisons. Action belongs in scene; rendering supplies visual treatment
without repeating action. [LLM roles](LLM_ROLES.md) owns skill adapters and routing. This is
model guidance, not a guarantee of live output.
Reference metadata does not establish physical height from source-image framing.

Subscene `use_transparent_background` controls interview/synthesis context and
deterministic final-prompt background constraints. Checked replaces the effective
visible setting with transparency, retains authored settings as labeled context,
and prioritizes genuine RGBA zero-alpha background over scenery prose. It retains
required subjects/props/supports and their lighting. Unchecked uses saved context;
neither branch imposes the former plain-neutral-background rule. Render does not
append or rewrite these constraints: users must use Write Prompt to update saved
text. Older frozen requests without the preference remain distinguishable.

Assembly `harmonize_composite` requests integration of the supplied placed image
while preserving layout, count, identities and complete groups. It refers to
pictured subjects/positions rather than individual names and supplies no separate
pair images. The full output survives; the finishing mode's prohibition on subject
redrawing is not used. [Narrative](NARRATIVE.md) owns mode/result handling and limits.

`_bind_reference_names` tags only the first mention of each reference label across scene then
rendering prose. The complete References section remains authoritative for frozen image order.
Case-insensitive duplicate labels still fail; longer names match before shorter ones, possessives
are preserved and backdrop-source offsets remain intact. Assembly/source-specific rules remain
separate. Interview proposal/review semantics are owned by [Narrative](NARRATIVE.md).

## Shared contract, failure modes, extension points

[chatgpt_prompt_contract.py](../../zet/services/chatgpt_prompt_contract.py) owns current prompt schema 2, valid render modes (`generate`, `edit`, `composite`), input roles, contract/diagnostic helpers, and reference mappings. Attachment order links prompt citations to exact frozen bytes; preserve it through compile, queue publication, and backend submission. See [INVARIANTS](../INVARIANTS.md).

Common failures: missing required sections/source images, unresolved placeholders, malformed view/mode/variant directives, stale reference descriptions/dependencies, and an attachment order that no longer matches citations. Extend the relevant compiler or source template plus consumers and relevant approved scenario assertions; new coverage requires approval; do not duplicate bundle selection or view conditioning inside a route. Prompt wording changes can affect automated analysis/review as well as rendering.

## Maintained verification

[fast.spec.mjs](../../tests/e2e/fast.spec.mjs) S2 compiles front Assembly/Dressing prompts; S3 exercises Narrative interview/synthesis and assembly packaging using prepared replies. This is not dedicated coverage for all markers, view domains, attachment permutations, structured-scene compilers or model wording quality. The [live check](../../tests/e2e/live.spec.mjs) exercises real Narrative final-assembly synthesis/rendering only when requested. See [Testing](../Testing.md) and [DEVELOPMENT](../DEVELOPMENT.md) for policy and observed results.

## Runtime configuration binding

Library_Paths reads ZET_CONFIG_PATH when the application/fixture supplies an active
configuration, and uses its explicit persistent universe-selection path. This
prevents code-relative config.toml from resolving production data during isolated
worker checks or ignoring config.runtime.toml in a release. Standalone scripts
retain their project-relative default when no active config is supplied.

## Shared visual style and reconstruction (2026-10-14)

`universe_style_service.py` reads the existing `canonical_art_style` and returns text/source/SHA-256; `compose_style` combines separate destination style, content and optional notes. The compiler adapter retains editable universe source-map attribution. Body/Head prompts establish dimensional form and material response, with mannequin-head/fitment simplification scoped explicitly. Assembly/Dressing preserve those details and assign supporting images to their stated design roles. Existing style modes and geometry/view contracts remain unchanged.

`image_reconstruction_service.py` extracts visible content without source rendering conventions and automatically dispatches Qwen txt2img. Codex analysis uses the Codex CLI; Ollama structured analysis is staged through [AI_Proxy](QUEUES.md#publication-and-answer-lifecycle) by `OllamaModelService`. Its frozen source snapshot is analysis-only. The Image Generation page offers a job-specific model, library/upload/paste sources, optional notes and optional text editing. No prompt-review gate precedes rendering. See [ADR 0012](../DECISIONS/0012-universe-style-and-reconstruction.md) and [data model](../DATA_MODEL.md).

Character view staging is a separate input handoff through
[ImageGeneratorStagingService](../../zet/services/image_generator_staging_service.py).
`POST /api/local/{pipeline}/runs/{run_id}/views/{view}/image-generation-stage`
accepts `recompile` and costume context and returns `inputs` plus the reset
`workspace`. Its compiled prompt already describes its ordered image bindings, so
Image Generation preserves those bytes/roles and does not append its usual label
paragraph. Optional `render_config` carries the validated preset/checkpoint and
prompt-global/label-appending policies through submissions and Retry. Character
prompt-document formatting is retained for equivalent shared AI_Proxy compilation;
ordinary ad hoc generation keeps its existing defaults. See
[Local characters](LOCAL_CHARACTERS.md#fixed-render-slots-2026-10-12).

Costume staging accepts `rotation: true` to use the alternate
[costume_rotation_v1](../../Config/Prompt_Templates/costume_rotation_v1.md) template
through `compile_costume_dressing_job(..., rotation=True)`. This mode is local
generation only. The matching Assembly or layered base costume is the first
reference with prompt role `edit_base`. The selected `costume_rotation_source`
follows with prompt role `subject_reference`. Existing view conditioning, accepted template sources,
auxiliary image resolution, citations and schema-2 edit validation remain shared.
The ordinary dressing/anchor contract is not appended. Temporary compilation does
not rewrite saved pipeline prompts or recipes. Authored costume construction takes
precedence over source-image mistakes; orientation comes from Assembly and finished
appearance from the dressed source. Generic opening/hem rules apply only to
garments actually specified, without adding a costume-specific master edit.

### Shared target and true-up

V2 reconstruction shares analysis/composition with the Quick Character Wizard. Source observations remain evidence; effective description/identity applies explicit preserve/change instructions before generation. Observations are not blindly appended into the intended result. Bound hair length using visible face/neck landmarks; unseen completions remain proposals. Universe style is composed separately and frozen for replay.

`ImageTrueUpService` compares candidate, source evidence and approved front when applicable. It distinguishes drift/missed edits from successful intentional edits and hidden details. Selected suggestions and custom feedback compose an edit directly, without a model compatibility gate. Latest operator feedback takes precedence over earlier artistic direction; unaffected details remain as rendered. Original pixels stay out of rendering; corrections use a styled candidate and wizard side views use the selected styled front. Initial Image Generation reconstruction stays automatic after analysis; unresolved source questions retain clarification guidance. See [ADR 0013](../DECISIONS/0013-shared-reconstruction-target-and-true-up.md). Prompt correctness and model reports do not establish rendered fidelity.

The live Freydis front trial exposed costume drift missed by a broad resemblance review. Comparison instruction version 3 explicitly checks garment coverage (midriff, thighs/trousers), knee guards/boot construction and clasp materials. A real re-evaluation found those mismatches while preserving axe removal as intentional. One correction pass repaired some details while leaving hair/midriff drift; further visual acceptance remains necessary.

The live trial exposed false compatibility conflicts, including restoring an exposed midriff. Instruction version 5 removes that model approval step: selected suggestions and operator feedback compose directly, with operator feedback taking precedence. Comparison receives wizard refinement context; Image Generation carries custom feedback into the next target. Automatic comparison can still miss or misjudge features.

Correction renders compose the scoped edit with the frozen universe style, earlier requested changes and view context. They do not prepend the initial analyzed appearance again: generic original wording such as a shoulder-fastened cloak can dilute a later specific correction to cover both shoulders. Earlier edits remain in effect unless operator feedback explicitly changes them. Custom-only edits can proceed without a successful comparison.

The shared workflow is an operator-driven loop: render, compare source and candidate, choose useful findings or supply custom feedback, render a new attempt, then review again. Findings are suggestions and may be incomplete or mistaken; approval does not require an empty report. The operator decides when a result is close enough to select or import. Freydis is a live example, not a set of character-specific rules; individual artistic polish may still require manual work.

Minor Character style reconstruction retains preserve/change intent, model choice and editable description/identity/proposals. Ordered references and primary identity inform analysis; comparison selection remains display-only. Style generation uses detailed target/universe style without enforcing an official view. View alignment bypasses full target composition: exactly one selected style image and a short orientation prompt. All views start independently from selected style. True-ups use only the candidate and frozen selected corrections/custom feedback, preserving unaffected details. Review retains detailed target, accepted direction and an explicitly labeled style anchor. Originals remain analysis/comparison evidence in universe reconstruction. Shared Image Generation behavior is unchanged. See [ADR 0015](../DECISIONS/0015-minor-character-alignment.md).


## Character prompt review previews (2026-10-18)

[LocalPromptPreviewService](../../zet/services/local_prompt_preview_service.py) runs the four character compilers for all eight orientations using explicit declared reference roles before generated anchors exist. The context-local `prompt_preview_compiler` boundary marks results and dependency manifests non-renderable; declared references fail normal validation and cannot enter frozen render inputs. Composition, source selection, view conditioning and source maps remain shared with real rendering. Preview source maps retain compact provenance without repeating every fragment's text. Actual generation recompiles the accepted batch sources with real ordered references. Template acceptance and staged/image refinement behavior belong to [Local characters](LOCAL_CHARACTERS.md#prompt-review-staged-generation-and-image-refinement-2026-10-18).

Preview and render inputs share stable selected-view descriptions, including preserve/ignore guidance, without candidate IDs in prompt prose. Body, Head and Dressing declare the same-side predecessor; Body-Reference BACK instead uses selected FRONT, while Head/Dressing BACK use the chosen rear quarter. Assembly declares only matching body/head inputs. Matching Body/Head/Assembly inputs and compiler-added costume resources retain their order. Preview `reference_inputs` come from the compiler result, including those additional resources. Head's uploaded FRONT remains an optional input. The reviewer is told that future inputs and `renderable: false` are intentional.

Preview listings follow the progression service's actual generation stages: FRONT, both front quarters, both profiles, both rear quarters, then BACK. Review guidance includes those same stages and identifies the general supported-view list as orientation order, not execution order. The clockwise view catalog must not be interpreted as a generation schedule. Assembly runs FRONT first, requires a selected FRONT for ranking comparisons, then runs the remaining requested views together; its previews remain a listing of independent matching-view body/head render tasks.

The local Body compiler accepts one explicitly supplied batch design reference, validates it at the normal file boundary, and compiles its image-input contract and dependency manifest before the shared Qwen wrapper is applied. Its task wording says no source image only when no reference is supplied. Traditional Body compilation still rejects image inputs. Saved reviews and frozen asks are not rewritten. New body proposals replace the former literal no-image clause in inherited task-template text with the compiler-controlled input placeholder, preserving other source edits; reanalyze and accept a new version to update an existing batch.

## Simple local Assembly prompt (2026-10-20)

`compile_character_assembly_job` limits local generation and previews to ordered `body_reference`/`head_image` inputs. The required head retains its existing internal `subject_reference` schema role. Additional anchor/subject references and embedded supplemental-image tags are omitted. The task template preserves supplied body, head, orientation, gaze and style, with a natural join and explicitly authored lower-hair completion as described below. No canonical-style restyling directive is added. Local Assembly no longer compiles through accepted governing-template overlays. Its ranking-only FRONT attachment is owned by the ranking service and is absent from render prompts/manifests. Traditional pipeline retirement remains unchanged.

## Prompt skill boundary (2026-10-22)

Qwen guidance is applied only to appropriate existing LLM authoring, fragment and review calls. Analysis-only reconstruction images do not make a prompt an edit. Existing schemas, source markers, canvas settings, ordered reference bindings and deterministic character/alignment/correction compilation remain authoritative. [LLM roles](LLM_ROLES.md) owns the integration and package update procedure.

Minor Character deterministic render prompts identify ordered multi-image style references with Qwen `<imageN>` tags while retaining their original bytes and order. One-image alignment and true-up prompts refer to the image naturally. Alignment changes viewpoint by visible anatomical side and keeps character design fixed; true-ups identify the input as the canvas and scope edits to selected corrections and operator feedback. The image service does not append its generic reference-label block to these prompts. Candidate payloads freeze the instruction for regeneration and retry.


## Long hair across Head and Assembly (2026-10-27)

The local Head task template and independent Head-Image Edit compiler/template
show the complete authored hairstyle where practical. Framing may expand through
shoulders, back or torso to establish a visible anatomical endpoint while keeping
usable head detail and natural head/neck proportions. Mid-back hair needs context
below the shoulder blades. Exceptionally long hair may continue beyond the crop
without an invented short hem; hidden hair is not pulled into view.

Assembly's existing `CHARACTER_ASSEMBLY_CHARACTER_REQUIREMENTS` is the source for
an explicit lower-hair endpoint on the assembled body. The task and both style
modes permit completing cropped or prematurely terminated hair to that landmark,
with natural overlap over shoulders/back/clothing and unchanged underlying body
geometry and clothing design. No authored endpoint means preserve supplied length,
including short styles. Identity, parting, texture, volume, asymmetry, camera and
natural occlusion remain source-controlled. No head-family sections are merged.
The compiler review checklist checks length against the assembled body.

`render_slot_service.ASSEMBLY_INPUT_VERSION` is 2. Fresh preparation upgrades older
cached prompts/manifests through the existing stamp check; current version-2 prompt
edits remain usable without explicit Recompile. Submitted requests and Retry keep
their frozen inputs. See [ADR 0036](../DECISIONS/0036-long-hair-head-and-assembly.md)
and the [workflow handoff](LOCAL_CHARACTERS.md#long-hair-framing-and-assembly-handoff-2026-10-27).


## Environmental universe style (2026-10-30)

Universe Settings describes the canonical and environmental fields as shared
rendering technique. Local Body Reference uses that finish on the exposed body
and takes proportions from Character.md while keeping technical staging. Local
Head Construct and text-only Head Edit use authored identity and view visibility
for facial features and use the style for surface treatment. For dramatic
lighting, pose, or composition, use the image's scene direction or prompt.
Narrative targets with saved style overrides keep them. Use Write Prompt when
an inheriting target should adopt revised universe settings.

The shared universe style reader accepts canonical/environmental variants. Character compilers read the batch-owned `Universe_Style.json` using the declared output directory; subsequent view compilation retains that batch snapshot. Source attribution points to the selected descriptor field.

# Current character master policy (2026-11-02)

Accepted character template improvements save the reviewed governing master
before acceptance completes. New character asks compile from those masters at
preparation and freeze prompt and ordered reference inputs per request. Prompt
improvement remains optional. The per-batch revision record remains readable as
review history, not a render source. Current-master previews have no activation
step. Existing queued asks and retries retain their frozen prompts. See
[ADR 0045](../DECISIONS/0045-finished-image-source-policy.md).

## Image Generation prompt rewriting (2026-12-01)

Image Generation offers Rewrite instructions, Rewrite prompt and one-step Undo in Prompt authoring. `PromptRewriteService` uses the `prompt_rewrite` authoring role and the repository-owned Qwen guidance through shared AI jobs. Text to image uses generation guidance and excludes inactive references; image to image snapshots active references in order and uses edit guidance. The latest direction overrides conflicting reference appearance. Only the positive prompt changes; rendering remains a separate action.

`ImageGenerationPromptRewriteService` owns admission, input-basis checks and atomic application receipts. Editing remains available while requests run. The visible UI applies a ready result only when saved inputs and local dirty state permit it; otherwise Review rewrite shows current and proposed text for explicit replacement or discard. Undo restores exact prior text only while the applied prompt is unchanged. Completed image records retain their original production prompts.

Jobs survive reload/restart through `AIWorkflowService`; the shared service collects results without publishing editable prompt text. Future workflow adapters can reuse the service and supply their own context and publication checks.

## Outerwear composition (issue #147)

Layered requests load renderable garment, equipment and optional
`COSTUME_OUTERWEAR_FITMENT` sections from the Outerwear master. The matched base
Costume master establishes identity eligibility, while the approved base Dressing
image supplies the existing outfit. Base Costume prose and metadata do not enter
the layered prompt. Older masters may omit Fitment. Its bullets use normal body
view tags and render-mode annotations. Ordinary Dressing retains its Costume master.

The existing Dressing compiler accepts an explicit Outerwear Path in addition to
the base Costume Path. It requires a `base_costume` image for layered requests;
ordinary requests retain `character_assembly`. Both map to the existing edit-base
transport role. Outerwear garments/fitting instructions and optional equipment
are separately sourced, view/mode conditioned and bound in attachment order.
Equipment General and View notes from the Outerwear template feed the dedicated
Outerwear equipment roles without requiring legacy inventory labels. Only
references in the selected, conditioned prose become attachments. See the
[Costume Template Instructions](../../Shared_Library/Characters/_Shared/Costume_Template_Instructions.md#outerwear-templates)
for fixed placement and a view-scoped design reference example.
Layered prompts preserve the base outfit instead of replacing fitment clothing.
Template reviews, declared previews and Image Generator staging use that compiler
and the full combination scope. Blank text reviews check placement, visibility
and reference binding against the authored Outerwear source. Source maps retain
the actual template locations.
See [ADR 0077](../DECISIONS/0077-layered-outerwear.md).

## Reference visibility guidance

The reference-visibility-v1 task profile loads
[reference-visibility/SKILL.md](../../Config/LLM_Skills/reference-visibility/SKILL.md)
through llm_skill_service.prepare_instructions. The allowed roles live in
llm_role_service.REFERENCE_VISIBILITY_ROLES. Callers opt in by workflow.
The package composes with Qwen guidance and existing instruction hashes and frozen
retry records. The role inventory exposes its task-scoped instructions.

Visibility analysis uses the existing request and response schema. It describes
visible surfaces and reference purpose, preserves hair unless explicitly directed
and allows conservative garment continuity during drafting. Visibility applies to
individual features so front details do not hide sleeves or other exposed surfaces. Source observations
remain factual. A future dedicated analysis call can reuse this package and the
caller-supplied view context. No second call or provider routing is introduced.

## Canonical view tokens (issue 288)

The shared parser accepts exact canonical orientation names case-insensitively
as well as short tokens and groups. `[head:FRONT,BACK]` equals `[head:f,b]`.
Existing domain, exclusion, unknown-token and empty-match checks remain. Use
separate bullets for separate view scopes; an inline tag does not scope prose.
## Costume fidelity guidance (issue 274)

Costume drafting and correction opt into COSTUME.md from the reference-visibility package using costume_guidance in render_context. It pairs familiar garment terms with supported physical targets, assigns each sleeve and edge to its garment, and preserves wearer sides. Source extraction remains factual. Head and other consumers keep their existing modules. Luna describes visible misses even for the best available candidate, using its existing schema and selection behavior.
