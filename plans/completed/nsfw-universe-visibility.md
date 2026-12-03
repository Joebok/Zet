# NSFW universe visibility and AI defaults

Status: complete, implemented and validated on 2026-12-02.

Let Joe mark a universe as NSFW and control whether NSFW universes appear in the dashboard. NSFW universes should default to Zet-Image-2 for every configurable AI task that supports it.

## In scope

- Add an NSFW toggle to a universe.
- Add a Show NSFW toggle at the bottom of the Tools menu.
- Remember Show NSFW in the current browser between visits. Start unchecked when no preference has been saved.
- Show NSFW universes when Show NSFW is checked and hide them when it is unchecked.
- Apply Show NSFW to AI Queue jobs, filters, counts, and activity summaries.
- When Show NSFW is unchecked and the current universe is NSFW, select the first available universe that is not NSFW.
- If every universe is NSFW, keep the current universe selected.
- Use Zet-Image-2 as the default AI for configurable tasks in NSFW universes.
- Allow a manual model choice for an individual task or scene to override the NSFW default.

## Current behavior and evidence

- `UniverseService` in `zet/services/universe_service.py` owns universe discovery, descriptors, saved selection, creation, settings, and configuration binding. Discovery sorts folders by name without regard to case.
- `zet/web/app.py` exposes universe list, detail, create, update, and selection routes.
- `zet/web/static/zet.js` and `zet/web/templates/index.html` own universe controls and the dashboard shell. Compare also has universe selectors.
- `zet/web/static/narrative.js` builds its own universe selector. `zet/web/static/auxiliary_task_context.js` restores recorded universe context for auxiliary pages.
- `zet/web/static/ai_queue.js` receives all-universe job rows and universe filter options from `/api/ai/jobs`, backed by `zet/services/ai_queue_query_service.py`. Hiding names in universe selectors alone would leave NSFW job activity visible.
- Workspace preferences are already remembered in browser local storage by `loadStoredWorkspacePreferences` and `saveWorkspacePreferences` in `zet.js`.
- `zet/services/llm_role_service.py` owns AI role definitions and model resolution. [LLM roles](../../Docs/COMPONENTS/LLM_ROLES.md) documents explicit task/session choices, role overrides, and inherited defaults.
- [Model aliases](../../Config/Modelfiles/README.md) defines Zet-Image-2 and identifies `ollama:Zet-Image-2:latest` as the provider-qualified model ID. Availability and capabilities must come from AI_Proxy's existing catalog.
- No application code has been changed. Model availability has not been checked against a live service.

## Behavior examples

| Action or condition | Required result |
| --- | --- |
| Check Show NSFW | NSFW universes become available. |
| Open Zet without a saved Show NSFW preference | Show NSFW starts unchecked. |
| Return to Zet in the same browser | Restore the saved Show NSFW value. |
| Uncheck it while a non-NSFW universe is selected | Keep the selected universe. |
| Uncheck it while an NSFW universe is selected and a non-NSFW universe exists | Select the first available non-NSFW universe. |
| Uncheck it when every universe is NSFW | Keep the current universe selected. |
| Uncheck it while AI Queue contains NSFW jobs | Hide those jobs and their contributions to filters, counts, recent harvests, and summaries; background work continues. |
| Prepare a configurable AI task in an NSFW universe without a manual model choice | Default to Zet-Image-2 when the task supports it. |
| Manually choose another model for a task or scene in an NSFW universe | Use that explicit choice. |

## Implemented design

- Store a boolean `nsfw` in each universe's `universe.json`, owned by `UniverseService`. Missing flags and new unchecked universes mean false. Validate supplied flags as booleans and preserve unrelated descriptor fields.
- Put the NSFW checkbox in New Universe and Universe Settings. Put Show NSFW after all existing Tools menu items, including utilities moved there by responsive layout. Reuse existing control styling and accessible labels.
- Apply one browser visibility preference to the header selector, Universes page, Compare selectors, and Narrative selector. Apply the same eligibility when restoring a saved or linked universe so navigation cannot silently reselect a hidden universe when a non-NSFW fallback exists.
- Keep full descriptor metadata separate from visible options where needed for current-universe styles and fallback decisions. Do not erase current-universe metadata by filtering a shared state array used for other purposes.
- If all universes are NSFW, preserve the active workspace and its content as requested; filtered universe lists can be empty. Keep Tools accessible so Show NSFW can be re-enabled.
- Interpret first available as the first non-NSFW entry in the existing discovery order. Do not introduce a new sorting rule.
- Reconcile selection on startup, disabling Show NSFW, and saving an NSFW flag that makes the current universe hidden. Use existing guarded transitions and save/flush behavior. If a required save or switch fails or is cancelled, preserve the workspace and restore a consistent toggle state with an error message.
- Send the browser preference with dashboard list/activity requests. Keep reusable visibility decisions in `UniverseService`, and keep browser preference and navigation handling shared between dashboard consumers. Internal discovery, background collection, and shared queue snapshots stay unfiltered. A browser's choice must not change another browser's preference or cached activity data.
- In `AIQueueQueryService`, filter the snapshot by visible universe ownership before deriving rows, pagination, totals, universe/workflow filter options, counts, recent harvests, and stale/activity summaries. Do not filter only the current page of results. Clear an invalid universe filter, discard stale responses, and reset the pagination cursor when visibility changes.
- Keep visibility separate from file/API ownership rules. This feature is a dashboard display preference; it adds no authentication or content classification for individual images. Queue records whose universe is unknown keep existing handling; do not guess their classification from task text.
- Resolve new eligible AI requests in this order: explicit task/scene/session choice, NSFW default, global role override, original configured default. Existing explicit choices remain explicit under the current legacy compatibility rules.
- Keep provider restrictions in the role registry. Some current tasks, including comparative ranking and Inventory identity description, accept only Codex; these are outside the Zet-Image-2-compatible set unless Joe separately authorizes changing their contracts.
- Use the existing AI_Proxy catalog validation and report an unavailable or incompatible model through existing error handling. Do not silently substitute another model for the NSFW default.
- Keep already prepared requests and frozen retries unchanged. Changing a universe's flag affects future resolution; cached universe apps must see the new setting without changing unrelated universes or rewriting shared configuration.
- Config and task controls should show the effective inherited model and its NSFW source without writing the derived default into global role settings or turning it into a manual override on a routine save. Image renderer/workflow choices are unchanged: Zet-Image-2 is an Ollama language/vision model alias, not a ComfyUI rendering profile.

## Implementation packets

These are Luna sized work packets for one implementer. Each owns one bounded responsibility. Source file paths below are relative to the repository root.

### WP1 - Persist the universe NSFW flag

- Dependencies: none.
- Files/interfaces: `zet/services/universe_service.py`; universe routes in `zet/web/app.py`.
- Work: extend descriptor, creation, and partial settings updates with the flag; include it in public metadata. Add reusable visibility/fallback policy with explicit visibility input while preserving full internal discovery.
- Acceptance: true and false survive save/reload; missing and legacy flags read false; flag-only PATCH works; malformed values are rejected; art styles and scene text settings survive unrelated updates.
- Validation: disposable service/API checks using temporary universe roots; existing `npm.cmd run test:e2e -- --grep "universe style and species"`; `git diff --check`.
- Status: complete.

### WP2 - Add controls, saved preference, and selection transitions

- Dependencies: WP1.
- Files/interfaces: `zet/web/templates/index.html`, `zet/web/static/zet.js`; `zet/web/static/zet.css` only if existing control styles need a localized adjustment.
- Work: add create/settings checkboxes and the final Tools item; store the browser preference with an unchecked default; centralize browser preference access and universe navigation integration. Preserve separate full metadata and visible options. Reconcile startup, settings saves, and user toggles through existing guarded selection.
- Acceptance: preference survives reload; header and Universes list filter correctly; first eligible fallback follows existing order; all-NSFW keeps the workspace selected; failures preserve unsaved work; responsive Tools placement remains last.
- Validation: `node --check zet/web/static/zet.js`; disposable isolated browser checks for each transition and save/cancel/failure case; inspect desktop and narrow Tools layouts.
- Status: complete.

### WP3 - Apply visibility to remaining navigation consumers

- Dependencies: WP2.
- Files/interfaces: Compare and startup/route restoration in `zet/web/static/zet.js`; `zet/web/static/narrative.js`; `zet/web/static/auxiliary_task_context.js`; their template script bindings if a focused shared browser module is needed.
- Work: reuse the shared preference/visibility path for every discovered selector and recorded/link restoration. Clear universe-specific route context when fallback changes the universe. Handle stale Compare/Narrative choices without loading hidden content.
- Acceptance: hidden universes do not appear in Compare or Narrative choices; saved or linked NSFW context uses the same fallback and all-NSFW exception; a request for the former universe cannot repaint the new workspace.
- Validation: JavaScript syntax checks for changed files; disposable isolated Compare/Narrative and link-restoration journeys; existing `npm.cmd run test:e2e -- --grep "library and narrative authoring"`.
- Status: complete.

### WP4 - Filter AI Queue responses and summaries

- Dependencies: WP1 and WP2.
- Files/interfaces: `zet/services/ai_queue_query_service.py`; activity/history endpoints in `zet/web/app.py` consumed by the dashboard; `zet/web/static/ai_queue.js`.
- Work: pass explicit display eligibility into query projection, apply it before aggregates/pagination, and preserve the shared raw snapshot. Reset browser rows, filters, cursor, and request generation when visibility changes.
- Acceptance: active and completed NSFW jobs disappear from rows, details, links, facets, totals, counts, recent harvests, and status summaries when hidden. Re-enabling restores them. Two browser preferences coexist; jobs still collect in the background; an all-NSFW hidden queue is empty.
- Validation: disposable multi-universe prepared-response checks, including more than one page, mixed statuses, cached data, and stale requests; existing `npm.cmd run test:e2e -- --grep "unified AI queue"`; JavaScript syntax check.
- Status: complete.

### WP5 - Resolve shared NSFW model defaults

- Dependencies: WP1.
- Files/interfaces: `zet/services/config_service.py`, `UniverseService.bind_config`, `zet/services/llm_role_service.py`, cached universe app handling in `zet/web/app.py`, and `PipelineControlService.managed_llm_roles` in `zet/services/pipeline_control_service.py`.
- Work: expose the universe flag in bound runtime configuration; resolve compatible active roles with the stated precedence; refresh affected cached app instances after flag changes using existing locks/lifetime rules. Show the effective inherited default and preserve actual global overrides on Config saves.
- Acceptance: NSFW defaults resolve to `ollama:Zet-Image-2:latest`; explicit choices win; Codex-only roles and non-NSFW universes retain existing behavior; changing the flag affects newly prepared work in the same server process; saving Config does not persist a derived override.
- Validation: disposable resolution checks for text/vision roles, explicit/global overrides, provider restrictions, flag changes, and separate universe caches; existing S4 model-picker check via `npm.cmd run test:e2e -- --grep "unified AI queue"` after integration with WP4.
- Status: complete.

### WP6 - Verify producers and saved model choices

- Dependencies: WP5.
- Files/interfaces: existing resolution callers in `character_wizard_service.py`, `costume_wizard_service.py`, `quick_character_wizard_service.py`, `minor_character_service.py`, `image_prompt_generation_service.py`, `image_reconstruction_service.py`, `narrative_scene_service.py`, `narrative_generation_service.py`, and `narrative_proxy_service.py`, all under `zet/services`. Inspect other active callers of `resolve_role_model` and direct model-setting reads; change only proven bypasses.
- Work: verify every configurable active task receives the shared default and its displayed default matches request preparation. Correct inherited values incorrectly passed as explicit choices. Preserve the current `model_explicit` compatibility contract and frozen request/retry behavior.
- Acceptance: representative Character, Costume, Minor Character, Image Generation/reconstruction, and Narrative tasks inherit Zet-Image-2 where supported; manual choices still win; missing models report existing validation errors; frozen retries retain their original model and inputs. Retired workflows remain retired.
- Validation: disposable prepared-request checks across these producers; existing focused Character/Costume Wizard and Narrative scenarios where a changed producer is exercised. Do not claim that prepared responses prove live model output quality.
- Status: complete.

### WP7 - Verify integration and update affected knowledge

- Dependencies: WP1 through WP6.
- Files/interfaces: `Docs/DATA_MODEL.md`, `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/COMPONENTS/LLM_ROLES.md`, `Docs/COMPONENTS/AI_JOBS.md`, `Docs/CODE_MAP.md` if responsibilities or important entry points change, and this plan. Add a short ADR under `Docs/DECISIONS` for the durable model-precedence policy using its README convention.
- Work: update only affected knowledge; record observed checks and gaps; review the final diff. Move this plan to `plans/completed/` only after implementation and validation finish.
- Acceptance: all agreed cases pass, documentation matches actual behavior, and no unrelated changes or creative-data mutations appear in the diff.
- Validation: run the approved full `npm.cmd run test:e2e` once after integration because the change spans shared universe/configuration paths; `git diff --check`; inspect `git diff` and newly added files. Rerun only when failures or further changes justify it.
- Status: complete.

## Validation coverage and limits

Implementation progress: WP1 through WP7 are complete and validated. A shared `universe_visibility.js` browser helper carries the saved preference; `UniverseService` owns eligibility/fallback and `AIQueueQueryService` filters projections without mutating shared snapshots. The producer audit found and fixed a Minor Character inherited-default bypass, Narrative options using the raw global default, and Narrative replay resolving a new model rather than preserving its frozen model. Disposable service checks passed for descriptor compatibility, validation, first/all-NSFW fallback, all compatible active roles, explicit/global precedence, missing catalog models, and multi-page queue aggregates.

- Existing universe/species coverage checks creation, settings persistence, revision fencing, and the Universes page. It does not establish NSFW filtering or fallback.
- Existing S4 checks background collection across universes, durable ownership, activity filtering, and capability-aware model selection. It does not establish NSFW aggregate filtering or universe-specific default precedence.
- Existing authoring, Wizard, reconstruction, and Narrative scenarios provide regression checks for their maintained purposes. Use disposable isolated checks for the new contracts listed in the packets. No permanent scenario additions or coverage expansion are authorized.
- Planning used source and approved scenario inspection. Implementation validation results are recorded below; live model/catalog checks were not run.

## Approval and validation limits

- Joe accepted the whole plan and requested implementation on 2026-12-02.
- Review points: existing universes default to non-NSFW; all-NSFW preserves the active content while lists and AI Queue can be empty; Codex-only tasks keep their restrictions; an unavailable Zet-Image-2 reports an error instead of silently selecting a different model.
- Runtime model availability remains unverified. Implementation validation will use prepared catalog/model responses and temporary libraries; a live quality or availability check requires a separate request.

## Constraints

- Implementation is authorized for this plan. External writes and live checks remain outside this scope.
- Use one agent and preserve unrelated user changes.
- Keep universe isolation, ownership, saved production records, frozen retry inputs, and AI_Proxy dispatch intact.
- Use isolated temporary fixtures for validation. Do not run live inference or change the normal library while planning.
- Follow [the repository plan convention](../README.md).


## Final results

- Implemented all seven packets. Universe descriptors/configuration, API presentation,
  the shared browser helper, dashboard creation/settings/Tools/navigation, queue
  projections, and compatible active model defaults now follow the accepted behavior.
- The producer audit fixed inherited defaults passed as explicit choices in Minor
  Character authoring and raw Narrative options. Narrative replay preserves the
  captured model even after scene/default changes. Reconstruction/legacy Minor
  catalog checks and the model picker normalize the optional Ollama provider prefix
  while saved request provenance keeps the chosen model string.
- Updated the data model, dashboard UI, LLM roles, AI jobs, code map, testing record,
  and ADR 0064. No permanent tests, dependencies, or normal-library data changed.
- `npm.cmd run test:e2e`: all 20 approved fast scenarios passed in 2.3 minutes.
- `npm.cmd run test:e2e -- --grep "Image Generation reconstructs"`: one scenario
  passed in 13.5 seconds after the catalog comparison adjustment.
- Disposable service checks under ignored `test-results/nsfw/` passed descriptor
  compatibility and preservation, strict booleans, first/all-NSFW fallback, every
  compatible active role, explicit/global precedence, unavailable catalog models,
  and queue filtering before pagination and aggregates.
- Disposable browser/API checks passed create/settings controls, remembered/default
  preference, separate browser preferences, cancelled dirty-state prompts,
  failed-switch rollback, automatic and linked-context fallback, Compare filtering,
  hidden queue rows/facets/counts, all-NSFW selection preservation, actual native
  AI_Proxy model capture, manual scene override, frozen replay, reconstruction
  alias acceptance, and Config saves without derived override persistence.
- Final desktop/900px inspection passed the bottom Tools position, 44px target,
  all-hidden message, and provider-qualified alias in the model picker. Screenshots
  were inspected. These are CSS viewport checks, not physical tablet validation.
- Python AST parsing, changed JavaScript syntax checks, final diff review, brief/doc
  local links, and `git diff --check` passed. The initial disposable fixture reset
  was rejected by the harness containment guard; a contained isolated fixture was
  used for the successful runs. Disposable assertion/setup corrections did not
  require changes to the approved scenario suite.
- No live inference or renderer ran. Model output quality and current installed
  availability remain unverified. Restart the running Zet process to load the
  local backend changes; no production restart or deployment was performed.
