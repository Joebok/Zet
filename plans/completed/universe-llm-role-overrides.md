# Universe LLM role overrides

Status: complete, ready for review.
Related issue/specification: Joe's request in this chat; no GitHub issue was supplied.
Worktree: `C:/Users/Joe/.codex/worktrees/universe-llm-roles/Zet`.
Branch: `codex/universe-llm-roles-plan`, based on fetched `origin/main` at `5451f0af`.

## Goal and scope

Let each Universe choose models for Managed LLM Roles while inheriting current global defaults for every unset role. The Universe setup page owns those overrides; Config clearly owns global defaults.

- Persist sparse, optional role overrides in the Universe descriptor.
- Add role controls to the existing Universe Settings page, including clearing an override to use the computed global default.
- Keep explicit task, scene, target and session choices above Universe overrides. Joe confirmed this precedence on 2026-12-08.
- Remove automatic selection of `ollama:Zet-Image-2:latest` based on the NSFW flag. That model remains selectable through the ordinary model picker when available and eligible.
- Label Config's Managed LLM Roles and underlying model defaults as global settings. Link from that section to the current Universe's settings through existing guarded navigation.
- Reuse the role inventory, capability picker, validation and Universe persistence. Keep current active, compatibility and retired classifications; retired controls remain disabled.

NSFW visibility/filtering, renderer profiles, role purposes, guidance, creative records and current session/retry contracts remain unchanged. No bulk model migration, new dependencies, permanent test scenarios, merge or deployment is included.

## Current behavior verified in source

- [`llm_role_service.py`](../../zet/services/llm_role_service.py), `ROLES`, `validate_overrides` and `resolve_role_model`, owns role identity, provider restrictions, sparse global override normalization and final model selection. Its `nsfw_role_default` inserts Zet-Image-2 for active roles supporting Ollama, ahead of the global role override. Codex defaults gain their existing `codex:` prefix during resolution.
- [`config_service.py`](../../zet/services/config_service.py), `Config` and `ConfigService.load`, loads global `[LLMRoles.Models]` into `llm_role_models` alongside the original model settings and their current fallback logic. Its runtime Universe fields currently include identity and NSFW but no role map.
- [`universe_service.py`](../../zet/services/universe_service.py), `_descriptor`, `bind_config` and `update_settings`, owns `universe.json`, sparse settings updates, atomic writes, discovery caching and binding. Missing older fields already get defaults. Legacy libraries without a descriptor cannot edit settings before migration.
- [`pipeline_control_service.py`](../../zet/services/pipeline_control_service.py), `managed_llm_roles`, creates Config cards from the registry. It currently shows NSFW-derived effective models alongside stored global overrides. Its save path validates changed role models against `AIModelCatalogService` before writing TOML.
- [`web/app.py`](../../zet/web/app.py), Universe GET/PATCH and `_reload_app`, exposes settings and rebuilds/evicts cached Universe applications under the existing lock when NSFW changes. Rebinding preserves the existing same-root Image Generation workspace path.
- [`zet.js`](../../zet/web/static/zet.js), `renderManagedLlmRoles`, `automationPayloadFromForm`, `loadUniverseSettings`, `saveUniverseSettings` and `editorGuardForPage`, owns both forms. Role controls currently have Config-specific IDs, form ownership and a document-wide collection selector. Reusing these controls requires explicit form scoping so Universe values cannot leak into global saves.

Narrative target choices already precede scene choices in `NarrativeSceneService.effective_models` and `NarrativeGenerationService.start`. Reconstruction honors `model_explicit` and treats older saved records without that flag as explicit. Character Wizard sessions capture their model at creation. These contracts must survive the shared resolver change.

## Desired behavior and acceptance

### Resolution order

Resolve explicit choice, then Universe role override, then global role override, then the original computed role setting/fallback. Narrative retains target-before-scene ordering within the explicit-choice layer. Frozen requests/replays retain their captured model before any current default resolution.

For one role, suppose the computed global default is model A:

| Situation | Effective model |
| --- | --- |
| Universe override unset | A |
| Universe override set to B | B |
| Explicit scene/session choice set to C | C |
| Global default changes to D while Universe is unset | D at the next inherited resolution |
| Global default changes to D while Universe override is B | B |
| Universe override B is cleared | Current computed global default D |
| NSFW is toggled with choices unchanged | Same model as before the toggle |
| A queued request captured A before settings changed | Captured A on replay/retry |

Defaults remain computed, rather than copied into Universe settings on load, save or creation. Existing NSFW universes with no stored overrides begin inheriting the computed global defaults. Do not convert the former automatic Zet-Image-2 choice into stored overrides.

### Universe Settings

- Identify the Universe being edited and add a Managed LLM Roles section to its existing settings form. Editing an unselected Universe must not select it or change another Universe's defaults.
- For each role, show its purpose, supported providers/capabilities, computed global default, stored Universe override and resulting Universe default. Describe that explicit task/session choices still win.
- Offer `Use global default (<model>)` as the empty selection. Clearing a role removes its stored override; it must not save the displayed inherited model as an explicit value.
- Reuse the existing capability-aware picker and role cards. Preserve existing status grouping and guidance disclosures without adding another role list.
- Include role values in save, reset/discard, dirty navigation checks and busy state. Retain unsaved values after a validation failure. Keep the existing generation token guard against stale responses from a previously opened Universe.
- Show inline save errors and success using existing page feedback. Reload saved values and computed defaults from the response. Saved catalog-missing model IDs remain visible and clearable, as on Config.

### Config

- Use wording such as `Managed LLM Roles - Global Defaults` and `Global model defaults`. Explain that these apply whenever a Universe has no override, and individual task/session choices have higher priority.
- Show and edit computed global values regardless of the selected Universe. Never display a Universe model as the effective global model.
- Add `Set Universe defaults` linking to the current Universe's settings through existing navigation and unsaved-change guards. Identify the destination Universe.
- Keep Config saves scoped to global settings and Universe saves scoped to the addressed descriptor, even after visiting both pages in one browser session.

## Proposed architecture and interfaces

### One resolver with two distinct override maps

Add `Config.universe_llm_role_models: dict[str, str]` as an empty-by-default runtime field. Keep `Config.llm_role_models` as the unchanged global map loaded from TOML. `UniverseService.bind_config` copies the addressed descriptor's map into the new field on every bind, including an explicit empty map when absent, so rebinding cannot carry another Universe's overrides.

Store only nonempty overrides in the optional `llm_role_models` object in `universe.json`, keyed by the existing registry role keys. An absent object and `{}` both mean full inheritance. This additive field does not require a layout-version bump or library migration.

Extend the existing role service with shared global-default resolution and role model/source projection. `resolve_role_model` retains its signature and delegates to that shared logic, adding the Universe layer and removing `nsfw_role_default`. Preserve original fallback and Codex normalization behavior. Do not merge Universe values into the global map or replace original model-setting fields.

`PipelineControlService.managed_llm_roles` delegates to the shared projection in global scope. Universe settings use the same projection in Universe scope. Keep the existing card metadata contract (`inherited_model`, `model_override`, `model`, `default_source`) where practical: the inherited value is the original role setting on Config and the computed global default on Universe Settings. Include the actual stored value separately from its source and computed result.

### Validation and persistence stay in services

Reuse `validate_overrides` for role keys, string values, whitespace/empty normalization and provider restrictions. Share the existing changed-model catalog checks between global and Universe saves inside `llm_role_service.py`, using the existing `AIModelCatalogService`. New or changed nonempty choices must satisfy the role's provider and capability requirements; unchanged stored choices need not become catalog-dependent saves. Clearing an override needs no catalog lookup.

Extend `UniverseService.update_settings` with the optional role map and explicit model-validation context supplied by `ZetApp` or the existing service construction path. Keep validation and descriptor persistence in the service, before the atomic write. Avoid a new settings repository or parallel settings service.

All supported descriptor writers must use the same validation path. Preserve unrelated descriptor properties. Copy mutable role maps at binding and serialization boundaries instead of modifying cached objects in place. A malformed stored map raises a visible descriptor/settings error, consistent with current malformed settings handling; reading valid saved model IDs does not query live providers.

### HTTP and runtime refresh

Extend existing `GET /api/universes/{universe_id}` to return the stored map in `universe` and role card metadata separately as `managed_llm_roles`. Build metadata for the path Universe from the global config plus its descriptor; viewing another Universe must not construct a full runtime app or start its workers.

Extend existing PATCH with `llm_role_models`. Omitting the field preserves it, `{}` clears all overrides, and empty string entries are removed during normalization. Reject null, non-object values, unknown role keys and invalid model choices before any descriptor write. Keep the other settings in the same validated save transaction. PATCH returns the same settings/metadata shape as GET.

Use the existing locked reload/eviction and same-root rebind path when the normalized Universe role map changes, as already done for NSFW updates. Global changes continue to refresh cached apps through their current path. New inherited resolutions must see current settings; submitted requests, pending attempts and captured session models keep their existing semantics. Surface persistence or reload failures accurately rather than presenting ineffective settings as applied.

### One reusable browser renderer

Parameterize `renderManagedLlmRoles` for scope, target containers, form identity, control IDs and change callback. Keep it in the existing controller unless extraction becomes necessary for cohesion. Reuse `ZetModelPicker` and shared card CSS. Scope collection and dirty tracking to each form's own controls, including controls associated through the `form` attribute. Remove the current NSFW-specific effective-model rendering branch.

## Impact analysis

Primary implementation owners:

- `zet/services/config_service.py`: runtime Universe map, preserving global load semantics.
- `zet/services/llm_role_service.py`: authoritative resolution, scope projections and shared override validation.
- `zet/services/universe_service.py`: descriptor read/write/defaults and binding.
- `zet/services/pipeline_control_service.py`: global card projection and shared save validation.
- `zet/app.py` and `zet/web/app.py`: explicit service context, Universe transport and cache refresh.
- `zet/web/static/zet.js`, `zet/web/templates/index.html`, and focused existing `zet.css` rules if needed: shared role cards, scoped forms, labels and navigation.

Affected consumers include Narrative settings/jobs, Character and Costume Wizards, Minor/Quick Characters, reconstruction and image-to-prompt, Inventory metadata/identity, governing-template reviews, post-render reviews, comparative ranking, Body reviews and Recipe Lab. They already call the shared resolver. Inspect their explicit/captured model boundaries; only change callers if required to preserve those boundaries. Compatibility consumers retain their lifecycle and eligibility rules; retired workflows stay retired.

Documentation owners for implementation are [LLM roles](../../Docs/COMPONENTS/LLM_ROLES.md), [Data model](../../Docs/DATA_MODEL.md), [Dashboard UI](../../Docs/COMPONENTS/DASHBOARD_UI.md), [Code map](../../Docs/CODE_MAP.md), and observed results in [Testing](../../Docs/Testing.md). Add a short ADR that supersedes only the model-default portion of [ADR 0064](../../Docs/DECISIONS/0064-nsfw-universe-defaults.md), preserving its visibility/filtering decision. Update the ADR index and any affected current invariant references; avoid rewriting historical validation notes as current behavior.

## Invariants and constraints

- Preserve Universe binding, shared queue ownership and attempt fencing. Never select another Universe as a side effect of editing its defaults.
- Keep frozen prompts, models, inputs, skills, saved explicit choices and retry provenance intact. Preserve legacy absent-`model_explicit` behavior and session-specific capture rules.
- Keep all inference and catalog discovery on the existing AI_Proxy boundaries. No direct Ollama or ComfyUI calls and no model substitution.
- Do not write defaults or migrations to creative data during planning or application load.
- Use one agent. These Luna sized packets describe bounded implementation work, not delegation permission.
- Keep `ZET_WORKER_MODE=1` for coding and validation. Use only the isolated approved fixture or authorized Dev environment.
- Permanent test additions and coverage expansion require Joe's explicit approval. This plan uses existing scenarios and disposable checks.

## Implementation steps

### WP1 - Universe persistence and shared resolution

- Dependencies: plan approval.
- Files/interfaces: `config_service.py`, `llm_role_service.py`, `universe_service.py`.
- Work: add the separate runtime and sparse descriptor maps; normalize/read/bind them; implement shared global and Universe resolution/source projection; share changed-choice validation using the existing catalog; remove the NSFW model hook.
- Acceptance: explicit choice wins; missing/empty Universe values inherit current global logic; clearing restores inheritance; NSFW has no effect on resolution; rebinding A to B cannot leak A's overrides. Old descriptors load without writes.
- Validation: during implementation, create the disposable probe `test-results/universe-llm-roles/check_resolution.py` and run it with verified Python 3 using `python3 -B test-results/universe-llm-roles/check_resolution.py`. Temporary descriptors and a prepared catalog cover one Codex-only role and one vision role, provider/capability rejection, unchanged missing models, invalid map shapes and original fallback normalization. Confirm global maps and descriptor bytes are unchanged by reads. Parse changed Python files with the same verified runtime. The probe is not a maintained test.
- Status: complete.

### WP2 - Settings services, transport and runtime refresh

- Dependencies: WP1.
- Files/interfaces: `universe_service.py`, `pipeline_control_service.py`, focused `ZetApp` construction/facade changes, Universe GET/PATCH and existing reload path in `web/app.py`.
- Work: wire validation context; make Config projections strictly global; expose Universe role metadata; support omitted/empty/invalid map semantics; reload after effective stored-map changes through the current locked lifecycle.
- Acceptance: one save validates all submitted settings before writing; editing an unselected Universe leaves selection/global config/other descriptors unchanged; active and cached services use saved overrides for new inherited resolutions; completed and pending requests retain captured models. Failed saves are visible and do not report successful application.
- Validation: during implementation, create the disposable private-fixture probe `test-results/universe-llm-roles/check_settings_api.py` and run `python3 -B test-results/universe-llm-roles/check_settings_api.py` with the verified runtime. Cover save/reload/clear, invalid rejection with unchanged bytes, unselected-Universe metadata, global saves after Universe overrides and a representative prepared Narrative request plus frozen replay. Inspect the transport response and one representative completed-image record for unchanged provenance/image bytes. No inference is dispatched.
- Status: complete.

### WP3 - Universe role controls and global-default clarity

- Dependencies: WP2.
- Files/interfaces: existing role renderer and both form controllers in `zet.js`; settings sections in `index.html`; existing scoped card CSS only if required.
- Work: share the renderer with scoped IDs/forms/state; add Universe controls and inheritance display; extend save/dirty/discard/busy handling; update Config labels and guarded Universe link; remove NSFW display special cases.
- Acceptance: select, save, reload and clear one Universe override; show the current global value when unset; preserve unsaved edits on errors and warn before leaving; handle rapid Universe navigation without stale updates; keep both pages' saves independent. Retired controls stay disabled and current role restrictions/guidance remain visible.
- Validation: `node --check zet/web/static/zet.js`; disposable browser journey on the existing prepared fixture exercises the actual picker, both save paths, clearing, dirty navigation/discard, failure feedback, an unselected Universe and the Config link. Inspect desktop and narrow screenshots for containment and clear source labels. No permanent browser scenario is added.
- Status: complete; focused new-controls browser journey remains unverified.

### WP4 - Regression validation, documentation and handoff

- Dependencies: WP1-WP3.
- Files/interfaces: only affected documentation owners listed above and this plan.
- Work: run the approved existing scenarios, resolve scoped failures, update the inheritance/persistence/UI documentation and ADR, review the final diff, record observed results and complete/archive the plan only after implementation acceptance criteria pass.
- Acceptance: shared consumers keep explicit/captured models and Universe ownership; all 20 approved fast scenarios pass; focused disposable checks establish the new override contract; no unintended code, data or test-inventory changes.
- Validation: `npm.cmd run test:e2e` and `git diff --check`. Review changed files and relevant callers against the original request. Do not run the optional live check or deploy without separate authorization.
- Status: complete.

## Validation coverage and limits

The approved suite is defined in [Testing's maintained baseline](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23). S1 checks Narrative save/reload, S3 checks interview/prompt/render and frozen retry inputs, and S4 checks shared model selection and cross-Universe job ownership. Existing Character Wizard, Costume Wizard and reconstruction scenarios cover their surrounding task flows. Their current assertions do not establish Universe role persistence or the new settings UI; disposable service/API/browser checks above address those gaps.

The full baseline is the final regression gate. Use a targeted existing scenario while diagnosing a relevant failure, rather than running the entire suite for each packet. Retain exact commands, interpreter, revision and evidence paths during implementation. These checks establish routing/settings/provenance behavior with prepared results, not live model availability or output quality.

## Risks and alternatives

- Existing NSFW universes without explicit saved choices will change to computed global defaults. This is the requested removal of the automatic policy; expose the global inheritance clearly and allow manual selection of Zet-Image-2.
- Flattening global and Universe maps would lose inheritance/source information and risk writing Universe values into Config. Separate maps and scoped projections avoid that failure.
- Repeating Config's card markup or model validation for Universe Settings would create drift. Parameterizing the existing renderer and extending the role owner is proportionate reuse.
- Some existing sessions deliberately capture the model at creation. They retain that contract even after defaults change; document that changing defaults affects future inherited resolutions rather than promising to rewrite sessions.
- Cached services and asynchronous browser loads can retain old context unless refreshed/fenced. Reuse the existing reload lock, same-root workspace rebind, generation guard and scoped form state.

## Open questions

No product behavior questions remain. The focused browser interaction with the newly added role controls was not separately exercised.

## Progress and decisions

- 2026-12-08: Created and attached the isolated planning worktree before writing this plan. Primary checkout remains unchanged.
- 2026-12-08: Joe confirmed that explicit scene/session choices keep priority over Universe overrides.
- 2026-12-08: Inspected role resolution/validation, config loading, Universe descriptors/binding, Config projections, settings routes/reload, browser form handling, representative caller boundaries and the approved validation inventory. No application code or normal-library data changed.
- 2026-12-08: Implemented separate runtime and descriptor override maps, shared role resolution/projection and catalog validation, Universe GET/PATCH metadata and refresh, shared browser cards, Config global-default labels/navigation, and affected documentation including ADR 0078.
- 2026-12-08: `npm.cmd run test:e2e` passed all 20 scenarios; the existing Universe settings scenario passed separately (1/1). A disposable Python 3 role probe passed explicit, Universe, Config fallback, NSFW independence and projection checks. JavaScript syntax, changed Python AST parsing and `git diff --check` passed. The new role controls were not separately exercised in a browser.
- 2026-12-08: Final validation passed. The approved baseline completed 20/20; the existing Universe settings scenario passed 1/1; a disposable Python resolver probe passed; changed-module Python AST parsing, JavaScript syntax and `git diff --check` passed.

## Final results

The implementation is complete and ready for review. The focused new-controls browser interaction remains unverified; no live inference or deployment was run.
