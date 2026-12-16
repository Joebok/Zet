# Compact Template Editor header

Status: complete

Related issue: [Zet #251](https://github.com/Joebok/Zet/issues/251)

## Goal

Give the template text more usable vertical space, especially on short screens. Keep the actions people need while editing within reach. Record the same principle in the dashboard UI guide for all viewport sizes.

## Current behavior

- The [editor markup](../../zet/web/templates/index.html) shows a template picker panel above the editor and puts Search, Save, Display, View, Reload, Refresh diff, and contextual navigation inside one sticky toolbar. The [stylesheet](../../zet/web/static/zet.css) stacks the toolbar on narrow screens.
- [`zet.js`](../../zet/web/static/zet.js) loads choices for the current character and phase, rejects stale responses, and shares one guarded source-opening path across the picker, direct links, and reload. A Fitting Room source carries its exact fit return URL. Canonical costume sources can link to Costume Dressing.
- [`template_editor.js`](../../zet/web/static/template_editor.js) owns literal, case-insensitive Find, the match count, view highlighting, and the Full file and Diff displays. The editor uses one native textarea, whose draft, caret, and undo history must survive layout and display changes.

## Proposed layout and acceptance

| Area | Controls and information |
| --- | --- |
| Sticky editing strip | Search within the open template and its match count, Save glyph and compact save feedback, and back-arrow **Fitting Room** when editing a private fit. |
| Scrolling editor page | Title and source identity, **Choose a template**, Display, View, **Reload**, Refresh diff when applicable, Costume Dressing when applicable, details and diagnostics, and the Full file or Diff content. |
| Choose a template dialog | Current character and phase, existing Character.md and costume choices, **Open template**, **Reload choices**, and **Cancel**. Show loading, missing scope, empty, and error feedback where the choices appear. |

- **Choose a template** opens a keyboard-accessible dialog. Close or Escape restores focus to the trigger and preserves the editor draft. Opening a different source passes through the existing Save, Discard, or Cancel guard. Failed opens leave the current draft visible and show the error. Only a source successfully selected for the current scope can replace the editor contents.
- Search means the existing Find text field. Preserve its counting and highlighting in Full file and Diff. Keep Save disabled until a source is loaded and while saving. Give its glyph the existing context-specific accessible name and hover/focus label. Keep saving, dirty, success, and error feedback available next to Save, with detailed errors and diagnostics reachable.
- On a private fit, **Fitting Room** returns to that fit through the existing unsaved-change guard. On a canonical costume, Costume Dressing stays available in the scrolling controls. Keep existing plain-source editing behavior and its Save action, with template-specific controls hidden as appropriate.
- Use one compact row where space allows. At constrained widths, let the essential controls wrap without clipping them or forcing a vertical stack of full-width buttons. Preserve touch targets and keyboard focus. Verify that the sticky strip leaves useful vertical space for editing and stays clear of the shared shell.

## Ownership and constraints

This is a dashboard presentation and navigation change. Keep source scope, direct callers, validation, revision-conflict handling, universe isolation, fit identity, and the existing load/save/analyze/diff requests. The existing [source editing contract](../../Docs/COMPONENTS/PROMPTS.md#character-and-costume-source-editing-2026-10-26) continues to own the backend rules. The shared glyph helper supplies presentation only. Other dashboard pages receive the updated guidance when they are next brought into alignment.

## Implementation packets

### 1. Move template selection into a dialog

- **Files and interfaces.** `zet/web/templates/index.html`, `zet/web/static/zet.js`, and picker styles in `zet/web/static/zet.css`. Reuse the native dialog pattern, `loadSourceEditorTemplateChoices`, and `openSourceEditorForSource`.
- **Dependencies.** None.
- **Work.** Replace the in-page picker panel with the scrolling trigger. Keep the scoped choice loader and explicit Open and Reload choices controls. Close the picker before invoking the existing unsaved dialog, and retain the existing load error feedback in a visible position. Preserve stale-response checks and revalidate the chosen source against the current scope before opening it.
- **Acceptance and validation.** Run `node --check zet/web/static/zet.js`. In an isolated browser fixture, open Character.md and a costume from the dialog, verify keyboard opening, Escape and focus restore, and exercise a dirty switch, a delayed stale choice response, and a failed load. Confirm direct source entry still opens the same source.
- **Status.** Complete.

### 2. Keep the editing strip compact

- **Files and interfaces.** `zet/web/templates/index.html`, `zet/web/static/zet.css`, `zet/web/static/zet.js`, and `zet/web/static/template_editor.js`. Use the shared `ZetImageCardUI` glyphs. Add a back-arrow glyph to `zet/web/static/image_card_ui.js` if the shared set still lacks one.
- **Dependencies.** Packet 1 establishes the scrolling picker trigger.
- **Work.** Split the sticky and scrolling controls. Keep Search and its match count gated by the same specialized-source state after the split. Reuse the existing Save handler and shared disk glyph, keeping its accessible name current without replacing the icon. Retain the validated fit URL and return handler with a left-arrow glyph and visible **Fitting Room** text. Keep Reload and Refresh diff distinct. Scope the new layout rules to the Template Editor.
- **Acceptance and validation.** Run `node --check` for the changed JavaScript. In the isolated browser, scroll Full file and Diff at desktop, short landscape tablet, and narrow portrait sizes. Measure the sticky area before and after in the same fixture. Check reachability, no horizontal overflow, touch target sizing, local save feedback, search results in both displays, reload with unsaved changes, plain-source behavior, and the exact fit return.
- **Status.** Complete.

### 3. Update guidance and verify delivery

- **Files and interfaces.** `Docs/UI_STYLE_GUIDE.md`, `Docs/COMPONENTS/DASHBOARD_UI.md`, and this plan.
- **Dependencies.** Packets 1 and 2.
- **Work.** Add the viewport-independent rule and a page review check to the UI guide. A persistent header should use as little space as possible and hold only actions needed while working through scrolled content, plus concise feedback tied to those actions. Put secondary controls and extended context in the page flow. Update the component guide with the actual picker, sticky actions, Reload label, and guarded fit return.
- **Acceptance and validation.** Confirm the documented layout matches the browser checks. Run the isolated approved baseline and review the final diff. Record results and archive the plan after implementation is complete.
- **Status.** Complete.

## Validation

- During implementation, set `ZET_WORKER_MODE=1`, run `npm.cmd run test:e2e -- workflow-template-edit.spec.mjs` for the existing save and stale-master regression, and run `npm.cmd run test:e2e` before delivery. The focused scenario exercises the source endpoints and fixture on disk. It does not exercise the picker or sticky controls.
- Use a disposable browser check for the planned interface coverage. Use seeded or prepared fixture sources for canonical and private-fit cases. Include clean and dirty drafts, successful and rejected saves, explicit Reload, dialog keyboard behavior, a desktop viewport around 1440 × 900, a short landscape tablet viewport around 1024 × 600, and a narrow portrait viewport around 390 × 844. Record the observed browser and distinguish viewport emulation from physical iPad verification.
- Run `git diff --check` and review affected callers and docs. Keep live services, user library files, and the maintained test inventory outside the checks.

## Risks and open questions

- Putting the picker in a modal adds a focus transition before the unsaved-change guard. Dismiss the picker before opening the guard and verify focus and draft retention on Cancel and failed loads.
- A short or narrow viewport can leave the editor covered by stacked controls. Check with the private-fit return visible and with longer source names and save errors, which must not expand the sticky area unnecessarily.
- The issue supplies the scope and required controls. The mapping of Search to the existing Find text field and retaining explicit **Open template** inside the dialog are proposed interaction details for review.

## Progress

Reviewed the issue, current editor markup and controllers, Fitting Room entry, shared glyphs, dashboard guidance, and the existing save/conflict scenario against `origin/main` at `32a59eef`. The approved change is implemented and validated. See results below.

## Final results

- Added the template picker dialog, compact sticky actions, and updated UI guidance. Shared glyphs supply Save and back navigation icons.
- `npm.cmd run test:e2e` passed all 20 scenarios. JavaScript syntax checks and `git diff --check` passed.
- Disposable Chromium checks covered picker opening, Escape and focus restoration, Full file and Diff, and width containment at 1440x900, 1024x600 and 390x844. Physical iPad behavior and private-fit navigation remain unverified.
