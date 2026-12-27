# Universe style guidance and suggestions

Completed plan for [Zet #291](https://github.com/Joebok/Zet/issues/291). Based on c6c73b78. Implementation approved and validated.

## Outcome and review decision

Help an editor describe a consistent finish without accidentally redesigning subjects. Limit this to Universe Settings. Leave New Universe, generation, prompt compilation and existing assets unchanged.

Approve two field-specific Suggest buttons with one shared task model picker. Each click makes one request focused on that field, using both current drafts. Show both proposed texts with the requested field first and a shared rationale. Each has its own Apply button. This reconciles the issue's paired output with individual editing control. Dismiss leaves unapplied fields alone. Save Settings remains the only persistence step.

## Current behavior and ownership

- zet/web/templates/index.html has separate creation and settings forms. Settings has a brief static hint. zet/web/static/zet.js loads by universeSettingsId, guards loads with universeSettingsGeneration and compares live values to saved snapshots for navigation. An editor can open a different universe from the selected one.
- zet/web/app.py returns managed roles through universe_role_models bound to the path ID. Request middleware reads a header or query parameter. Explicitly resolve the settings universe for suggestions using the existing resolve_job_app binding after validating the ID. Never change selection or silently use the active app.
- UniverseService.update_settings owns the combined PATCH. Keep canonical_art_style and environmental_art_style, role overrides and other settings on that path. No schema migration or additional draft storage.
- llm_role_service.py owns model eligibility and inheritance. Image prompt rewrite expects image context and general chat carries conversation state. Use a dedicated text role and AIJobService.generate_json through the existing structured job collector and AI_Proxy. No new worker, direct provider access or background timer.

## Luna work packets

### WP1 - In-place help | Complete | Independent

Edit zet/web/templates/index.html and zet/web/static/zet.css. Replace the hint with a keyboard-operable Style help disclosure beside the grouped textareas. Keep it open while typing. Stack at narrow widths without horizontal scrolling. Preserve labels, IDs and form controls.

Draft concise copy in three parts:

- **Shared finish.** Describe medium, strokes, shading, edges, color, highlights and texture on specified materials. Carry that finish into Environmental style. Add only recurring techniques, such as fine gradation for existing depth. Pair period cues like 1980s paperback art with concrete marks.
- **Check the subject.** Try a head crop, garment detail, empty room and wide exterior. Put anatomy and expression in character templates, garment construction and material choices in costume templates, objects, light and framing in image direction.
- **Check a fresh request.** A head without a base can use the style directly. Base edits preserve source style and batches may freeze it. Check Narrative overrides and use Write Prompt on inheriting targets.

Verify the workflow wording against current consumers before publishing. Inspect desktop and narrow isolated fixture layouts, tab order, toggle and draft retention. Run git diff --check.

### WP2 - Paired suggestion contract | Complete | Independent

In zet/services/llm_role_service.py register universe_style_suggestion with text capability, configured Codex default and supported Codex/Ollama choices. Use task-specific editorial guidance without render prompt boilerplate. In zet/services/universe_style_suggestion_service.py implement one app-bound suggestion operation. Use existing role resolution and structured inference, passing explicit role and model metadata. Respect task choice, saved universe override then global default. Reject unsupported choices before dispatch.

Accept focus (canonical or environmental), both draft strings and optional model. Treat drafts as data. With neither draft, ask for a starting cue locally. With one, use its finish as the foundation. Require either two nonblank plain-text replacements and a brief rationale, or a clarification question with no applicable edits. Validate the decoded response before returning it.

Encode the issue's review rubric once. Keep identity, separate material treatment from selection and requested light from lighting design, flag implied changes and name their proper owner. Check head, costume, tight interior and wide exterior. Explain kept, changed and displaced cues. Ask about consequential gaps instead of inventing defaults. Space is an example only.

Validate with a disposable Python 3 fake job probe inspecting role, model precedence, focus and exact drafts. Exercise one blank field, ambiguous direction, malformed output and unsupported model. Confirm no settings writes.

### WP3 - Universe-scoped transport | Complete | Depends on WP2

Add POST /api/universes/{universe_id}/style-suggestion beside detail in zet/web/app.py. Delegate to WP2 on the validated bound app. Use a synchronous FastAPI handler off the event loop and the shared job timeout/error handling. Return only validated advice or an actionable error. Do not PATCH, select a universe or retry automatically.

Use a disposable isolated FastAPI probe with fake inference. Select A, edit B, verify B's model and submitted drafts, and compare both settings files and selection before and after. Check unknown ID, invalid focus, provider failure and successful clarification. Verify ordinary settings reads remain responsive during a delayed call.

### WP4 - Review and apply | Complete | Depends on WP1 and WP3

In zet/web/templates/index.html, zet/web/static/zet.js and zet/web/static/zet.css add non-submit buttons, a task-only picker using managed role choices and an inline review area. Keep the picker outside role override serialization and dirty tracking. Show the effective default. Explain that unsaved role changes need saving to become defaults.

Show local busy feedback and prevent duplicate requests. Account for setUniverseSettingsBusy enabling form elements. Invalidate pending and displayed results on navigation, reload, save, model changes or manual edits to either source. Check request identity, settings ID, generation and draft snapshot before display and apply. After one Apply advance the expected snapshot so its companion stays usable. Render output as text. Preserve unrelated edits and saved snapshots. Allow dismissal, clarification and retry after failure.

Run node --check zet/web/static/zet.js and a disposable browser check against isolated fixtures with intercepted replies. Exercise both buttons, edit during delay, switch universes, dismiss, apply one then both, discard, save and reload. Verify only Save sends PATCH and failures leave drafts editable.

### WP5 - Integration and handoff | Complete | Depends on WP4

Update Docs/COMPONENTS/DASHBOARD_UI.md, Docs/COMPONENTS/LLM_ROLES.md, Docs/PIPELINE_LLM_REQUIREMENTS.md and Docs/CODE_MAP.md for the interaction, role, text-only payload and service entry point. Run npm run test:e2e and git diff --check. Inspect the final diff. Record actual results and archive this plan in plans/completed/ when complete.

## Validation limits and risks

Docs/Testing.md S4 exercises shared model selection and queue collection. S1 covers authoring persistence elsewhere. Neither asserts this form or editorial quality. Use the disposable checks above and review a synthetic Space-like example against the issue. No permanent scenarios, live Narrative checks, production data changes or new dependencies. Mocked results cannot establish real model quality. A dismissed request may finish in the shared queue. Its result must never overwrite later work.

## Progress and results

- Implemented the paired advice, in-place help, scoped endpoint and draft review in the issue worktree.
- The first fast suite attempt exposed an existing module with the name originally proposed for the suggestion service. Restored the shared style resolver and placed editorial advice in its own module.
- `npm run test:e2e` passed all 20 approved scenarios, including the existing Universe style and species settings scenario.
- A disposable API probe with fake inference covered requested-universe binding, explicit and inherited model resolution, exact drafts, a blank companion field, unknown universe, invalid focus, clarification, malformed output, provider failure, unchanged settings and selection, and settings reads during delayed inference.
- A disposable Chromium probe covered help at desktop and narrow widths, the model picker default, both Suggest buttons, dismiss, edits during a request, discard and universe switching, independent Apply buttons, Save, reload, and local provider error feedback.
- `node --check zet/web/static/zet.js` and `git diff --check` passed. Live provider output quality remains unverified.
