# Contextual Help for template editing

**Status** Implemented and submitted for review

**Issue** [Zet #272 · Help Screens](https://github.com/Joebok/Zet/issues/272)

## Goal

Open the relevant instructions from the dashboard's Help button while the user keeps working in Template Editor. Give pages without contextual help a short, dismissible message.

## Current behavior

- The header Help dropdown and the compact section picker both navigate to `page=help`. The legacy page has a manual selector, rendered instructions, Copy Markdown, Download Markdown, and existing guidance for Create task. Character Setup and Costumes also have explicit manual links. [Shell markup](../../zet/web/templates/index.html) · [Shell navigation and manual controls](../../zet/web/static/zet.js)
- All canonical and private-fit editors load through `openSourceEditorForSource` and `renderSourceEditor`. `SourceEditorService.template_kind` classifies loaded sources as `character`, `costume`, or plain source. Private costume and outerwear fits use `costume`, and the Costume manual includes an Outerwear section. The editor emits `zet:source-editor-changed` after loading the source. [Source editor service](../../zet/services/source_editor_service.py) · [Costume manual](../../Shared_Library/Characters/_Shared/Costume_Template_Instructions.md)
- `TemplateManualService` owns the two repository manuals. `GET /api/help/template-manuals` supplies Markdown, rendered HTML and download links. `GET /api/help/template-manuals/{manual_id}/download` serves the files. [Manual service](../../zet/services/template_manual_service.py) · [Help routes](../../zet/web/app.py)
- The approved template-editor test verifies the save and stale-master conflict through the API. It does not exercise the Help button, editor layout or unsaved browser state. [Approved scenarios](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23) · [Template editor scenario](../../tests/e2e/workflow-template-edit.spec.mjs)

## Desired behavior

| Context | Header Help behavior |
| --- | --- |
| Loaded Character template | Open Character Template Instructions. |
| Loaded Costume template, including outerwear and private fits | Open Costume Template Instructions. |
| Editor with no loaded template, plain-source editor, or another dashboard page | Show “Help not yet available, you are on your own.” in a dismissible dialog. |

- Open with one click. Above 1360 CSS pixels, a loaded template gets a right-hand help pane beside the editor. Both remain usable, and the manual scrolls independently. At 1360 CSS pixels and below, the manual opens in a modal over the editor with a visible Close button and Escape dismissal. Use Zet's existing desktop and compact shell boundary. [Responsive shell](../../Docs/COMPONENTS/DASHBOARD_UI.md#responsive-shell-and-viewing)
- Opening, closing or resizing Help preserves the source, URL and history, unsaved text, caret and selection, editor scroll, and the active view, search, or diff. Close restores focus to the invoking control. A resize across the breakpoint keeps the open manual and its reading position.
- Keep the explicit Character Setup and Costumes manual links, existing `?page=help` bookmarks, manual selection, copy/download actions and Create task guidance available through the legacy manual page.

## Ownership and constraints

- The dashboard shell supplies the active page and loaded `template_kind`. Match only the supported IDs. Use the displayed source as the authority, including when a retained editor source is still visible. Header selections and filenames are independent of the displayed source.
- Keep manual lookup, rendering and file downloads on their existing paths. Share the browser manual loader and view between contextual Help and the legacy page. The header uses an exact manual match and no picker. The legacy view retains its picker.
- Help is read-only presentation. Opening it must make no editor save, load, reload, analysis or navigation call. Context changes follow the ordinary navigation and source-change lifecycle. Existing editor guard and save/conflict contracts apply to actual navigation.
- Reuse Zet's native dialog and dashboard layout conventions. Keep repository-owned rendered HTML at the existing trust boundary. No data migration, new manual, production dependency, or deployment is needed.

## Implementation packets

### WP1 - Share the manual loader and display

- **Dependencies** None.
- **Files** `zet/web/static/dashboard_help.js` (new browser controller), `zet/web/static/zet.js`, `zet/web/templates/index.html`.
- **Work** Move browser manual fetching, exact-ID lookup, rendered content, and copy/download feedback into one controller that accepts the shell's request and clipboard helpers. Use the controller for the legacy picker and the contextual panel. Fetch lazily, share an in-flight request, cache successful results, and allow retry after an error. Show local loading and error feedback. Clear stale content and disable unavailable manual actions during a new selection.
- **Acceptance** The legacy page and explicit links still open the correct manuals. The picker, Copy Markdown, Download Markdown, and Create task guidance remain usable. Rejected clipboard writes get local feedback. A missing manual never displays the other template's instructions in contextual Help.
- **Validation** Run `node --check` on the changed scripts. Check the legacy page with copied manuals in the isolated browser fixture.
- **Status** Complete.

### WP2 - Connect and lay out contextual Help

- **Dependencies** WP1.
- **Files** `zet/web/static/dashboard_help.js`, `zet/web/static/zet.js`, `zet/web/static/zet.css`, `zet/web/templates/index.html`.
- **Work** Replace the dropdown with a direct Help button. Remove the legacy Help destination from the compact section picker while keeping the explicit manual links and bookmark route. Resolve the topic on click from the active page and loaded source. Use one labelled help dialog and content instance for the contextual surface. Place it in the editor's second grid column and open it nonmodally at desktop widths. Use native modal behavior for compact Help and for the fallback dialog at any width.
- **Work** Keep the editor DOM mounted. Reuse the shell's 1360 px media query for mode changes. Constrain long content to its own scroll region and keep Close reachable. Wire focus, Escape and dismissal for both modes. Close on committed page departure, refresh an open desktop pane when the displayed source changes, and ignore late fetch/copy feedback from a dismissed or superseded presentation. Distinguish a missing topic from a failed request so the latter can be retried.
- **Acceptance** Help opens the correct manual or exact fallback for every row above. Desktop allows typing while the pane is open. Compact modal keeps keyboard focus inside and returns focus on dismissal. Help makes no history or save changes. Close, resize and real navigation behave correctly with a dirty draft and delayed manual response.
- **Validation** Run `node --check` on the changed scripts and the targeted disposable browser checks below.
- **Status** Complete.

### WP3 - Verify and update dashboard documentation

- **Dependencies** WP2.
- **Files** `Docs/COMPONENTS/DASHBOARD_UI.md`, `Docs/CODE_MAP.md`, this plan.
- **Work** Document the header behavior, manual mapping and layout in the dashboard component, and update the manual controller ownership and test references in the code map. Record results here and archive the completed plan.
- **Acceptance** Verification covers both manual selections, each presentation mode, the unsupported context, and draft preservation. Document any unverified device behavior.
- **Validation** Run the approved fast suite and review the final diff.
- **Status** Complete.

## Validation to run during implementation

- In an isolated Chromium check, open Character, Costume and a private fit through their actual editor entry points and verify the manual title and a representative section. Confirm fallback on an empty editor and another workspace, including after visiting a supported editor. Verify the legacy bookmark and explicit links, copy/download, and local feedback when manual loading fails and is retried.
- On a loaded template, enter a dirty draft, set the caret and editor scroll, and open Help at 1440 px. Confirm both columns are usable. At 1024 px and 390 px confirm modal containment, Close and Escape, keyboard focus restoration, and no horizontal overflow. Resize an open manual across the breakpoint and check its reading position. Verify the draft, editor controls and browser history survive and no source save fires. Dismiss or switch source with a manual request delayed and confirm the previous result does not take over.
- Run `$env:ZET_WORKER_MODE = '1'` then `npm.cmd run test:e2e`. The approved template conflict scenario covers the save contract, S1 covers template upload/restore, and S2 covers the character-to-costume dashboard flow. Use disposable browser checks for Help behavior and the private-fit editor handoff. Run `git diff --check`. [Testing baseline and command](../../Docs/Testing.md#commands-and-prerequisites)

## Planning decisions and status

- Use the compact shell breakpoint instead of creating a separate cutoff. The desktop help column must leave enough width for the editor toolbar and text. Check both sides of the breakpoint for wrapping before settling the column width. Include 1360 px and 1361 px in the layout check.
- Preserve the old manual page as a reference destination. Use the same header Help button in the desktop and compact layouts.
- Planning used source, documentation and test inspection on the fetched `origin/main` baseline `997b3e17`. Implementation is committed in PR #273. The approved fast suite passed all 20 scenarios. Contextual Help-specific browser behavior and visual checks remain unverified.
