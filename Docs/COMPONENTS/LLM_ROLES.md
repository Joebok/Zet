# LLM roles and Qwen Image 2.1 guidance

The opt-in `scoped-consultation-v1` profile on `general_chat` supplies bounded
read-only Narrative scene/target or Character/Costume source context. Ordinary
context-free questions remain skill-free. The consultation resource treats
source text as data and grants no mutation or retrieval capability; actual
reference pixels are included only through the existing explicit image picker.

## Costume post-render roles (2026-10-26)

`post_render_costume_template` uses review guidance and the configured Codex default/role override to propose single-line costume edits against unfinished visual criteria. `post_render_costume_evaluation` is a vision-capable, skill-free advisory assessment of the four private images. It cannot change human criteria status. Effective guidance is frozen at the common AI_Proxy publication boundary; image profiles/seeds and source snapshots belong to the adjustment session.

The three `prompt_generator*` roles are retired metadata retained so existing configuration overrides remain readable. Their producer services, pages and pipeline-specific authoring adapters have been removed. Retired role cards do not enable a workflow. See [Local Characters](LOCAL_CHARACTERS.md#costume-dressing-modes-and-adjustments-2026-10-26).

## Ownership and inventory

[llm_role_service.py](../../zet/services/llm_role_service.py) is the single inventory of roles, labels, default config bindings, provider/capability restrictions, lifecycle status, designated prompt fields and skill modules. Config's Managed LLM Roles cards use this inventory through `PipelineControlService.managed_llm_roles`; maintained producers identify their role explicitly. Split helpers distinguish observation, prompt fragments, template evidence review and render correction suggestions.

[Pipeline LLM requirements](../PIPELINE_LLM_REQUIREMENTS.md) owns the task-level inventory of maintained and compatibility producers, actual image attachments, response requirements, and context estimates. Update it when a producer, attachment, response schema, or role lifecycle changes.

Universe Settings uses `universe_style_suggestion` for text-only editorial advice through the shared structured job path. The task picker overrides the saved Universe role model for a suggestion. The Universe model inherits the global role override or configured Codex default. The role supplies its own editorial instructions.

Active roles cover Universe style suggestions; General Question chat (skill-free conversation); Narrative scoped revision, interview and prompt writing; Inventory identity/metadata and image-to-prompt drafting; reconstruction authoring/review; character description/review; Costume observation/template/evidence/render review; governing-template review; local prompt improvement and post-render Character.md improvement; dedicated character refinement; comparative ranking; the two Body assessment paths; and Recipe Lab QA. Historical template revisions and traditional asset/condensation producers are compatibility roles. Scene Builder and scene-prompt analysis are retired settings. Their cards do not enable workflows. CodexDefault is a shared model default, not a role.

## Narrative revision role

`narrative_revision` is a text-only proposal role for a saved story, one scene
or one subscene. The service supplies bounded captured authoring and the
explicit direction; the response schema permits only questions and
allowlisted Narrative operations. It receives no image attachments and has no
write authority. `NarrativeRevisionService` validates every operation and
creates a durable review proposal; only explicit user Apply mutates Narrative.
Requests are frozen per attempt and Retry reuses those saved inputs. See
[Narrative](NARRATIVE.md#scoped-revisions-of-existing-stories-issue-185) and
[ADR 0087](../DECISIONS/0087-reviewed-narrative-revisions.md).

Only prompt authors, reusable prompt fragments, and prompt reviewers receive the Qwen guidance. Identity/catalog facts, observations, pure ranking, Body compliance and rubric QA do not. Review guidance scopes existing correction suggestions; deterministic correction assembly does not acquire an LLM pass. Local character compilation remains deterministic. The Minor Character prompt-writing role receives Qwen edit guidance. Its interview role proposes field replacements. `minor_intake` makes source observations for blank shared template fields and inherits the Quick Character Wizard vision model unless overridden in Config. Character descriptions retain fragment guidance when they use shared reconstruction analysis.

## Shared template-authoring contract (2026-12-02)

[character_template_layout_service.authoring_contract](../../zet/services/character_template_layout_service.py)
owns the AI-facing layout rules and derives its physical/logical role mapping from
the parser's `GROUPS`. The role registry's `template_contract` selects facts,
section bodies, structured source edits, line edits or review findings. Current
Character/Costume wizard observations stay facts-only; the backend owns assembly.
Legacy Character interviews explicitly select section bodies without replacing
their saved manuals or baselines. Costume drafting, evidence/render reviews,
governing-template revisions and post-render template helpers share the same rules.
Minor/Quick Character schemas, image-only assessments and Narrative are independent.

The contract preserves role headings, independent view/domain defaults, scope,
metadata and reference meanings. Generic view/camera/binding instructions remain
compiler-owned. Complete-line and prose-only response fields keep their distinct
contracts; Zet reconstructs controls for prose-only costume corrections. Producers
retain task-specific evidence, ownership, schemas and validation.

Codex receives response-only proposal instructions, with no workspace writes,
commands or publication. Ollama receives literal structural-token/exact-span and
payload-only guidance. Both receive identical layout semantics through AI_Proxy;
model choices, capabilities, schemas and output budgets stay with existing callers.
These application rules also apply to skill-free observation/line-review roles
without enabling Qwen prompt-writing guidance.

## Repo-owned skill and update workflow

Shared instruction preparation lives in `llm_skill_service.prepare_instructions`.
Role metadata remains in `llm_role_service`; package manifests under
`Config/LLM_Skills/<package>/` declare repository-owned resources. Resolution is
ordered, dependency-aware and bounded; invalid references and cycles fail before
publication. File jobs adapt at the existing File Proxy publication boundary.
HTTP chat uses `AIProxyHttpService.prepare_chat` and persists its prepared
attempt evidence under the owning GeneralChat state. Neither transport changes
AI_Proxy's wire protocol. See [ADR 0080](../DECISIONS/0080-shared-llm-instruction-preparation.md).

The `narrative-staging-v1` profile is selected explicitly by new non-assembly
Narrative interviews. Assembly interviews and synthesis retain their specialized
instructions. The profile supplies staging technique only; schemas, current
inputs and proposal authority remain owned by Narrative. Narrative replay carries
the saved prepared instruction snapshot when present.

[Config/LLM_Skills/qwen-image-2.1](../../Config/LLM_Skills/qwen-image-2.1/README.md) contains unchanged imported skill/reference files, their import manifest, and independent Zet adapters. Runtime never reads the personal Codex skill installation. Source rules govern prompt wording, structure and length; generic concise/shortest prose restrictions and forced openings have been removed from affected authoring calls. Source templates remain protected by Zet markers, schemas, canvas choices, explicit intent and binding contracts.

The contract adapter keeps application JSON fields and source-document structure, literal user text, explicit subject counts/exclusions, transparency, anatomical asymmetry and latest operator direction. Authoring, fragment and review adapters target different responsibilities. Fragment/report outputs do not become full 400–500 word scenes. Complete prompt prose follows the applicable source writing rules within its existing fields, without invented content to fill a quota. See package README for the manual update procedure; no downloads or imported scripts run during requests.

## Preparation and replay

[llm_skill_service.py](../../zet/services/llm_skill_service.py) composes once at `FileProxyClient`'s publication boundary after native request preparation and before the inventory is frozen. Both prebuilt `AIJobService` requests and manifest-based producers pass through it. AI_Proxy's existing Codex and Ollama workers receive the composed `system` instructions; no proxy or provider-specific skill installation is needed.

The producer supplies `llm_role` and `llm_context`, including the intended operation. Module selection follows `generate`, `edit`, `composite` or `mixed` downstream intent, never analysis attachment count. Reconstruction originals remain analysis-only. Narrative supplies planned ordered render references, effective style, canvas and transparency; deterministic bindings retain their existing ownership and single-image convention. Character template review uses mixed guidance for compiled future tasks.

The native request and ask manifest retain `llm_guidance` with role, application, context, module hashes, integration/manifest identity and effective system/prompt hashes. Applicable jobs also inventory `llm_instructions.md`. Local job records retain that prepared request through the normal repository. Frozen requests, replayed attempts and collection retain their original instructions; an installed skill update affects newly prepared requests only. Existing continuation identity calculation remains unchanged. Missing required modules, invalid operations and unknown roles fail preparation visibly. Old already-published envelopes are not rewritten.

Template calls additionally retain `llm_guidance.template_authoring` with contract
version, response kind, provider and contract hash. Their effective instruction
artifact is inventoried even when Qwen guidance is off. The existing frozen-request
guard also preserves older requests that lack this new contract. Unsupported
response-kind overrides fail preparation; only the legacy Character interview may
override its role's facts default with section bodies.

## Model inheritance and Config

Role model precedence is explicit task/scene/session choice, Universe role
override, Config role override, then the original setting. Universe overrides
are optional role-keyed entries in `universe.json`; absent or empty values use
the current global default. Config shows global defaults. Universe Settings
shows the saved override and its global fallback. Clearing an override restores
inheritance. The NSFW flag no longer changes model selection; any eligible model,
including Zet-Image-2, can be selected manually. The catalog validates changed
choices and does not substitute models.

Changing Universe overrides refreshes bound runtime apps through the existing
cache/locking path. Captured requests, saved explicit choices and Narrative
replay retain their recorded model. See [ADR 0064](../DECISIONS/0064-nsfw-universe-defaults.md)
for NSFW visibility and [ADR 0078](../DECISIONS/0078-universe-llm-role-overrides.md)
for role inheritance.

Optional `[LLMRoles.Models]` TOML entries map registry role keys to global
defaults. Universe descriptors may separately store sparse `llm_role_models`.
Empty entries inherit. Existing saved sessions without `model_explicit` retain
their saved model as an explicit selection; new character/reconstruction records
distinguish operator selections from inherited defaults. Shared character reviews
retain their domain role even when using reconstruction's comparison engine.

Narrative scene records may override `narrative_interview` and
`narrative_prompt` independently. Resolution for a target is target override,
scene override, then shared role resolution as described above. Submitted
jobs retain the resolved model in their request provenance.

Config shows every registered role, purpose, effective and inherited model, provider/capability requirements, and a Qwen Yes—authoring/fragments/review or No indicator. Instruction-file disclosures open existing Template Editor sources. Selectors use the shared capability-aware popup. Provider restrictions are validated locally; changed overrides also validate against the existing proxy-owned model catalog. Unknown saved model choices remain visible. Model defaults and compatibility settings remain separately editable; no normal-library migration or model-setting rewrite happens on load.

Recipe Lab's CLI accepts `--config` and optional `--model`, binds the configured universe and common AI_Proxy paths, and resolves `recipe_qa` before requesting inference. It does not call a local model directly.

## Verification boundaries

The four approved E2E scenarios remain unchanged in purpose; the shared queue fixture now names its skill-free role explicitly. Disposable request checks cover both providers/publication formats, modules, source hashes, unknown roles, missing files, new-versus-frozen instructions, model inheritance and Config round trips. Isolated browser checks cover cards, actual override popup/save/reload/clear, source-editor loading and desktop/narrow containment. These establish integration behavior, not real model adherence or image quality. Live inference and production deployment require separate authorization.

## Character Wizard

The Character Wizard selects one vision-capable Codex or Ollama model at
intake and retains it for Body, Head, and Hair requests, retries, and section
refinement. New requests return plain text. Ollama starts with temperature 0.2,
thinking disabled, and a 768-token output cap. A saved legacy interview keeps
its structured response contract. The configured default remains Luna 6.

`character_template_line_review` is a skill-free text role for compact structured line selection in directed Head-Image Edit template reviews. Zet reconstructs exact source findings and performs ownership, source, and prompt validation after inference.

Five fresh queued Head-Image Edit template review calls per model validated the skill-free `character_template_line_review` path through selection and eight compiled previews. All ten saved findings affected FRONT only.

The Costume Wizard uses `costume_observation` for each enabled interview
section. Each request receives ordered, captioned source images. Section
refinement may append the private FRONT result for comparison. Zet assembles
the saved bullets; the whole-template drafting role remains available to
earlier sessions.

## Prompt rewriting (2026-12-01)

`prompt_rewrite` is an authoring role inheriting `ai_image_prompt_generation_model`, with the existing Config role override. Attached active references require vision capability; text-only requests require text capability. Its strict response field is `prompt`. Downstream mode selects generation or edit guidance, independently of the fact that text is being rewritten. See [prompt rewriting](PROMPTS.md#image-generation-prompt-rewriting-2026-12-01).
## Narrative study development (issue #181)

`narrative_study` is text-only and uses `study-edit-v1` with the repository-owned study-development expertise. General Question Ask may explicitly attach selected accepted study fields and uses `study-consultation-v1`, combining that expertise with the read-only consultation contract. Config disclosures resolve the role package through the same shared preparation owners. Frozen requests retain their captured instructions and Retry reuses the original prepared envelope. See [Narrative study assistance](NARRATIVE.md#study-assistance-issue-181).

`narrative_story_wizard` is text-only, inherits the Narrative scene model and
uses `storyboard-draft-v1` with the shared scene-storyboard resource. Each
sequence or selected-scene request is frozen and reviewed before acceptance.
The skill's external import instructions remain available; the task profile
adds in-app scope and proposal authority. See [story wizard drafts](NARRATIVE.md#story-wizard-drafts-issue-183).

## Narrative text defaults

The Narrative interview, study, story wizard, revision and prompt-writing
roles start on GPT Luna 6 (codex:gpt-6-luna). The inherited general:latest
setting resolves to Luna for backward compatibility with older config files.
Explicit role and per-request choices retain their normal precedence. General
Question starts on Luna for a new conversation configuration. Exact retries
continue to use the model stored with the original request. If the chosen
model is unavailable, the request reports the catalog error.

## Costume fidelity guidance (issue 274)

The reference-visibility profile optionally loads COSTUME.md when render_context.costume_guidance is true. Costume Wizard template and evidence roles, Dressing template review and local costume corrections opt in. The package resource version is 2. Other consumers continue loading SKILL.md alone. See [Prompts](PROMPTS.md#costume-fidelity-guidance-issue-274).
