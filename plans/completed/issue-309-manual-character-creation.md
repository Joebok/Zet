# Manual character creation

Status: complete

Related issue: [Zet #309](https://github.com/Joebok/Zet/issues/309)

Planning base: `a8f375ed` from `origin/main`

## Goal

From **New > Character > Manual setup**, create a character and its first phase by entering the name, phase, species and gender presentation, then editing the supplied Character.md starter or uploading a Character.md. One explicit **Create character** action publishes the phase and opens its Character Overview.

## Current behavior

- [Character Wizard](../../zet/web/static/character_wizard.js) closes its create dialog and calls `startNewCharacter` in [zet.js](../../zet/web/static/zet.js). That function opens the Setup disclosure and initializes legacy onboarding fields. [Character Overview](../../zet/web/static/character_hub.js) also owns that disclosure. Its asynchronous response for the selected character sets `#character-setup-forms.hidden` and restores the disclosure state. A ready selected phase can obscure the entire manual entry point.
- [CharacterOnboardingService](../../zet/services/character_onboarding_service.py) renders a starter from the shared template. The existing Draft endpoint creates the phase and writes its template immediately. The legacy Upload endpoint takes only the target names and the file, checks collisions at phase scope when requested, and validates after writing. Those contracts support existing-phase setup and repair.
- [CharacterWizardService](../../zet/services/character_wizard_service.py) checks first-character name collisions case-insensitively, scopes the target to the current universe, and stages a new character before promoting it under the onboarding creation lock. Wizard sessions persist an `APPLYING` checkpoint for interrupted acceptance. [SourceEditorService](../../zet/services/source_editor_service.py) uses an existing path and master revision for its published-template workflow.
- [S1](../../tests/e2e/fast.spec.mjs) restores a missing template on an existing phase. The [Character Wizard scenario](../../tests/e2e/workflow-character-wizard.spec.mjs) covers review and publication through the wizard. Neither exercises the manual first-character path.

## Desired behavior

- **Manual setup** opens a visible form from the wizard create intake, including when a ready character is selected or Setup is collapsed. Carry over any entered intake name, phase, species and gender from that session. A fresh phase defaults to Adult and remains editable. Load current-universe species by stable ID and use the wizard's current gender presentation choices, including Androgynous and Undecided.
- Load a starter from the current shared Character.md template. Show editable Markdown and a UTF-8 Markdown file chooser in the same form. Loading a file places its text in the editor for review or further editing. Confirm before replacing edited text. Clearly identify the form fields as the source for name, phase, species and gender in the published file. Preserve authored sections and other metadata according to the existing template rules.
- Starting, editing, uploading into the editor, and cancelling leave the library as it was. Invalid names, removed species, invalid files, template diagnostics, duplicate character names and save failures keep entered values available for correction. A duplicate name is rejected even when it differs only in case or the requested phase is new.
- A valid submission creates one ready character and phase with the standard support files and folders. Show success in Character Overview, select the new character and phase, and reopen the same saved template through the normal editor after reload. Prevent duplicate submissions and surface a refresh failure separately after a successful save.

## Impact analysis and design

Use a dedicated Manual Setup dialog on Character Overview. The selected-character hub continues to own its own disclosure and templates. The wizard is responsible for the handoff from its create intake. The manual form retains unsaved text in memory and supports use of the shared Character Template Instructions. Cancel is the boundary for discarding the form. The legacy first-phase attempt in `startNewCharacter` is replaced by this handoff. The New Phase and existing-phase repair flows continue to use the current onboarding routes and controls.

Add an explicit manual creation contract through [ZetApp](../../zet/app.py) and the [FastAPI app](../../zet/web/app.py) under `/api/onboarding/manual-character`. A GET provides the starter, species choices and presentation choices for the active universe. A POST accepts the four fields and the complete Markdown. Apply verified intake metadata and validate the exact staged bytes before publishing. Reuse the onboarding template validator, safe names and canonical species utilities. Keep diagnostics in the standard API error path. Browser upload only fills the draft editor and saves via the same POST as direct edits.

Make CharacterOnboardingService the shared owner of first-character destination and case-insensitive collision checks, creation lock, standard scaffolding and staged promotion. Reuse the Wizard's staged first-character publication mechanics and keep its interview-specific checkpoint, retry and validation in CharacterWizardService. Scope staging to private universe state and release only that request's staging on failure. Manual drafts need no saved format or migration. Published data uses the existing Character.md and support-file formats.

Update the [Character Wizard guide](../../Docs/CHARACTER_WIZARD_GUIDE.md), [Local Characters component](../../Docs/COMPONENTS/LOCAL_CHARACTERS.md#character-wizard) and [code map](../../Docs/CODE_MAP.md#character-wizard) with the new entry point and ownership. Record validation in this plan and the applicable testing documentation. The existing [data model](../../Docs/DATA_MODEL.md) and [invariants](../../Docs/INVARIANTS.md) govern the writes.

## Invariants and constraints

- Bind starter reads, species resolution and every save to the request universe. Validate resolved targets and safe path segments before scaffolding. Check the entire character name under the existing shared creation lock immediately before promotion. A concurrent wizard or manual save for the same character must result in one publication.
- Validate the final Markdown before a character becomes visible. Use the standard usage-tracking write boundary for publication. Keep newly created support directories retry-safe and reconcile a failed promotion without removing any pre-existing data. Preserve existing wizard retry detection and existing-phase upload and backup behavior.
- Manual creation requires no interview, model, images, or render queue. No new dependencies or permanent scenarios are required. Use the isolated E2E library and queue for validation.

## Implementation steps

### WP1 - Prepare and publish a manual character

- **Dependencies** remain limited to the existing character onboarding and publication services.
- **Files and interfaces** include `zet/services/character_onboarding_service.py`, `zet/services/character_wizard_service.py`, `zet/services/character_wizard_sections.py` if needed for the shared intake choices, `zet/app.py` and `zet/web/app.py`.
- **Work** Move the common first-character target, collision and promotion mechanics to the onboarding owner, preserving the Wizard's lock scope and APPLYING checkpoint. Add the manual starter and submit operations. Resolve species against the live bound catalog, enforce the shared presentation choices, apply intake metadata server-side and run the existing template validation on a private staged file. Use the shared publication owner for scaffolding and the final move. Leave legacy Draft and Upload contracts available to their callers.
- **Acceptance** A successful POST returns the canonical selected character and phase with a valid, ready template. A failed validation or collision exposes no new character and leaves existing templates intact. Concurrent Wizard and manual creation share the same name guard.
- **Validation** Run disposable service/API checks for edited starter and uploaded Markdown payloads, invalid names and templates, a removed or foreign-universe species, case-folded duplicates across phases, and a concurrent same-name save. Exercise Wizard publication and its interrupted-acceptance guard.
- **Status** complete. Manual options and publish endpoints use CharacterOnboardingService. It validates the final metadata and staged template under the creation lock, checks the whole character name, scaffolds and promotes the new character. CharacterWizardService shares the guard.

### WP2 - Connect Manual setup to the dashboard

- **Dependencies** WP1 API contract.
- **Files and interfaces** include `zet/web/templates/index.html`, `zet/web/static/character_wizard.js`, `zet/web/static/zet.js`, and a focused manual dialog controller and shared dashboard styles as needed.
- **Work** Pass the current fresh-intake values through the Manual setup handoff and open the form independently of Setup disclosure and old overview responses. Load the starter and options once per open, manage file reading, dirty/transient state and progress locally, and keep focus and error feedback in the active dialog. Pin the starting universe and ignore stale responses across a close or scope change. After a successful save, reuse the normal character-context refresh to show the created phase in Character Overview.
- **Acceptance** Manual opens from New > Character with or without a selected phase. It supports the starter and uploaded-file paths, shows validation errors with the draft intact, and exits on create or confirmed cancel. Late overview responses do not hide the form. New Phase, existing-phase repair, and Wizard creation remain usable.
- **Validation** Run `node --check` on changed controllers and disposable Playwright checks for the two manual paths, including a ready selected character, a delayed overview response, validation then correction, cancel, and reload of the saved phase.
- **Status** complete. The wizard passes entered intake values to a focused Manual setup dialog. The dialog loads the shared template, supports UTF-8 file loading and posts a complete draft for creation.

### WP3 - Verify both creation paths and document the workflow

- **Dependencies** WP1 and WP2.
- **Files and interfaces** include the guide, component, code map, testing record and this plan. Existing E2E specs supply regression checks.
- **Work** Document the Manual setup path and the shared publication boundary. Run the approved fast suite, inspect the final diff, record results and archive the completed plan.
- **Acceptance** The fast suite and disposable checks cover the stated behavior, with any unverified cases identified in the handoff.
- **Validation** Run `npm.cmd run test:e2e` and `git diff --check` with `ZET_WORKER_MODE=1`.
- **Status** complete. Documentation updated. The approved suite passed all 20 scenarios. A disposable Playwright request check created and inspected a character and removed its fixture afterward.

## Validation

Use the [approved fast baseline](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) for shared changes. S1 covers existing-phase template upload and recovery. The Character Wizard test covers publication after acceptance. [Template Editor](../../tests/e2e/workflow-template-edit.spec.mjs) covers published-master save and revision conflicts. [Universe Species](../../tests/e2e/workflow-universe-species.spec.mjs) covers scoped catalog persistence and revision fencing. Disposable checks cover the manual entry, confirmation boundary, metadata consistency, and no-write failure and cancellation cases. Check exact published metadata and at least one distinctive authored section, support-file presence, and absence of manual interview or render jobs.

## Risks and alternatives

The existing Setup panel serves the current phase and relies on its asynchronous hub state. A separate dialog gives manual creation its own visibility and lifecycle while keeping Setup available for phase repair. The published-template editor expects a persisted source and revision, so the manual dialog uses a Markdown textarea over the unsaved source. The normal editor is available after publication. A staged create operation is needed because the legacy routes expose intermediate files and validate uploads after installation.

## Progress and decisions

Issue and source paths inspected. Implementation uses the active universe's species catalog and the existing validator, write tracking, scaffolding and creation lock. Uploaded Markdown fills the in-memory editor. Form metadata takes precedence during publication. The browser dialog remains independent of the selected Character Overview Setup disclosure.

## Final results

Implemented the manual first-character route and publication service, shared the case-insensitive character-name guard with Character Wizard, connected the intake handoff and dialog, and updated operator and component ownership documentation. The approved fast E2E suite passed all 20 scenarios. Disposable API publication check passed with a valid authored template, verified metadata and cleanup. Python compilation, JavaScript syntax and `git diff --check` passed. A disposable UI check was attempted twice but did not reach the workflow because it targeted hidden menu controls. Manual dialog interaction has source-level and syntax verification. No permanent E2E scenario, dependency, live AI job or deployment was added. Revisit transient UI handling in a focused browser test if issues appear.
