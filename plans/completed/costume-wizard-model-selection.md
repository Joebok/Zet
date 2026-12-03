# Costume wizard model selection

Let the user choose a vision model for a costume's wizard process and keep that choice until they change it. The choice follows the costume through drafting and revision until final acceptance.

## In scope

- Start every new costume with the configured Costume Wizard default, as chosen by Joe on 2026-12-03. Resolve and save the actual model for the session rather than inheriting later configuration changes.
- Show a vision model picker above **Create Costume Draft**.
- Save the selected model with the costume wizard draft so returning to that draft restores its choice.
- Show one shared model picker during revision, governing all section refinements.
- Allow model changes at different wizard stages; retain the new choice for subsequent wizard work until changed again.
- Keep prompt refinement in the Costume-Dressing workspace governed by its existing settings.

## Current behavior and implementation owners

- [CostumeWizardService](../../zet/services/costume_wizard_service.py) owns saved sessions, drafting, section refinement, private test review, and acceptance.
- Sessions live in the selected universe's `_state/CostumeWizard/<session_id>/session.json`; `create_session`, `get_session`, and `_public` own creation and restoration. Sessions currently have no model field.
- `_ask` already accepts an explicit model override and calls AI_Proxy through the shared role resolver. Current callers omit the override. Active section drafting/refinement uses `costume_observation`; private test review uses `costume_render_review`. Older saved sessions also use template and evidence-review roles.
- [Web routes](../../zet/web/app.py) expose `/api/costume-wizard` creation and saved-session actions. [zet.js](../../zet/web/static/zet.js) owns the browser controller, section cards, and polling; [index.html](../../zet/web/templates/index.html) owns intake and workspace markup.
- [ZetModelPicker](../../zet/web/static/ai_model_picker.js) already supports `required: ["vision"]` through `/api/ai/models`. [AIModelCatalogService](../../zet/services/ai_model_catalog_service.py) owns cached catalog validation for Codex and Ollama. Discovery and inference continue through AI_Proxy.
- The [operator guide](../../Docs/COSTUME_WIZARD_GUIDE.md) describes initial drafting, saved draft resumption, section refinements, private FRONT tests, and acceptance.
- The existing [Costume Wizard E2E scenario](../../tests/e2e/workflow-costume-wizard.spec.mjs) covers drafting, a private FRONT test, and acceptance. It does not establish model selection or persistence across revision and resume.

## Accepted behavior

- Show the concrete selected model above **Create Costume Draft**, using the existing shared picker filtered to vision-capable models.
- At the top of the revision workspace, show one picker above all interview sections. It controls every wizard AI operation, including retries, all section refinements, older-session refinement, and private test image review.
- Persist a change immediately on the server when the picker is applied. Restore it after close/reopen, reload, server restart, and resume in another tab. Each costume session keeps an independent choice.
- Changes apply to subsequent jobs. Disable model changes while a job or its continuation is active, matching existing wizard editing rules. A submitted job and replay retain their captured model.
- Changing the model preserves manual edits, directions, pending proposals, existing test images, and their association with the costume text revision. It does not regenerate content or make earlier test images stale by itself.
- For older saved sessions without a model, display the effective configured wizard default and capture it on the next explicit mutation before further AI work. Reading a session does not rewrite it. Once captured, it follows the same persistence rule.
- Preserve unavailable saved choices and surface the existing catalog error when work needs that model. Require an explicit compatible choice rather than silently switching models.
- Accepted and abandoned sessions cannot change models. Keep the saved model as session history; do not publish it as a Costume-Dressing setting.
- The picker chooses the vision model for wizard reasoning. Existing image generation settings and Costume-Dressing prompt refinement remain unchanged.

### Example lifecycle

| Stage | Selected model | Result |
| --- | --- | --- |
| Start a new costume | Configured default A | Initial interviews use A. |
| Choose B before refining | B | All subsequent section refinements and private test reviews use B. |
| Close and resume | B | The same costume restores B. |
| Choose C later | C | Future wizard work uses C; existing text and images remain. |
| Accept the costume | C retained in wizard history | Costume-Dressing retains its existing model governance. |

## Open questions

No product questions remain. Joe accepted the plan and authorized implementation.

## Constraints and affected documentation

- Keep universe binding, session locks, revision checks, terminal-state guards, and pending-workflow fencing in the service. Browser controls do not replace server checks.
- Add a model field without rewriting all saved sessions or changing their existing format. Keep model-setting concurrency separate from costume text revisions so a model change alone does not invalidate render evidence.
- Reuse current services, model catalog, provider validation, and AI_Proxy transport. Add no dependencies or permanent tests.
- Update the Costume Wizard guide and its owning section in [Local Characters](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#costume-wizard-test-renders-and-batch-creation-2026-11-03). Add a concise session model entry in [Data model](../../Docs/DATA_MODEL.md). Existing architecture and code-map ownership remain valid unless implementation moves an entry point.

## Implementation work packets

Joe authorized implementation on 2026-12-03. Work uses one agent.

### WP1 - Persist and apply the wizard model

- Dependencies: acceptance of this plan.
- Files/interfaces: `zet/services/costume_wizard_service.py` and the Costume Wizard routes in `zet/web/app.py`. Reuse `AIModelCatalogService` and `resolve_role_model` without changing their global policies.
- Work: expose the resolved initial default through the wizard API; accept a model during creation; add a guarded model update action; persist and return the selected model; apply it to all wizard `_ask` paths, including older saved sessions. Keep existing role identities and request contracts.
- Acceptance: sessions retain independent choices through edits, retry, test review, and resume; server checks reject invalid, busy, stale, and terminal mutations; outgoing wizard requests use the saved model.
- Validation: disposable isolated service/API checks with stubbed inference and captured outgoing requests. Check old-session fallback, role precedence, unavailable selection, and frozen continuation behavior. Run `git diff --check`.
- Status: complete.

### WP2 - Add the shared wizard pickers

- Dependencies: WP1.
- Files/interfaces: Costume Wizard markup in `zet/web/templates/index.html` and controller in `zet/web/static/zet.js`; reuse `window.ZetModelPicker` with the vision requirement. Use existing styles unless a localized adjustment is needed.
- Work: show the intake picker immediately above the draft button and a shared workspace picker above the sections; submit and restore the saved model; persist picker changes immediately; display save errors and disable changes during work.
- Acceptance: both stages show the same costume-scoped model; reload and resume restore it; a failed save does not falsely display an unsaved selection as persisted. Model changes preserve current edits, directions, and proposals.
- Validation: `node --check zet/web/static/zet.js`; disposable browser/API checks against isolated fixtures for selection, revision changes, reload/resume, busy state, and save failure.
- Status: complete.

### WP3 - Validate and update affected documentation

- Dependencies: WP1 and WP2.
- Files/interfaces: this plan, `Docs/COSTUME_WIZARD_GUIDE.md`, the Costume Wizard section in `Docs/COMPONENTS/LOCAL_CHARACTERS.md`, and `Docs/DATA_MODEL.md`.
- Work: verify the model lifecycle and Costume-Dressing boundary; document the resulting behavior.
- Acceptance: checks pass, the final diff contains only intended changes, and affected documentation matches verified behavior.
- Validation: `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs` and `git diff --check`; inspect disposable model-lifecycle evidence and final diff. Broaden to the approved suite only if changes to shared behavior warrant it. Permanent test additions require Joe's approval.
- Status: complete.

## Validation observed

- Existing `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs`: 1 passed (27.3 seconds).
- Disposable browser/API workflow: 1 passed (25.6 seconds); expanded outgoing-request and refinement checks: 1 passed (26.8 seconds). Checked intake selection, actual queued model on all initial sections and a refinement, busy rejection, model change, text/proposal preservation, stale-model and text-only rejection, fresh-default intake, saved-session resume, private review queued model, and acceptance. Removed the disposable scenario after use.
- Disposable isolated service checks passed for legacy read without disk mutation, persisted model, independence from later config changes, unchanged revision/content/proposals, and busy/terminal guards.
- `node --check zet/web/static/zet.js`, Python AST parsing for changed Python files, and `git diff --check` passed.
- Final source diff reviewed. No dependencies or permanent tests added. No live inference, normal-library operation, or deployment performed. Browser page reload/server restart and simulated network save failure were not separately exercised; disk persistence and failure-path code were inspected.

## Progress and decisions

- 2026-12-03: Joe chose the configured wizard default for each new costume. Model choices do not carry between costumes.
- This local brief follows the repository's `plans/active/` convention. Investigation used one agent, as required by Joe's working agreements.
- 2026-12-03: Joe accepted the plan and authorized implementation. All three packets are complete.

## Final results

Implemented and validated the saved per-session vision model, intake and shared revision pickers, and explicit model use across wizard AI calls. Updated the operator guide, owning component documentation, and data model. Costume-Dressing settings and image generation controls remain unchanged. No blockers remain.
