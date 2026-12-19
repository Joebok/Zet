# Contextual Ask in Template Editor and Narrative

Status: implementation complete. Approved by Joe through the issue handoff command. Validation passed.
[Issue #271 and visual reference](https://github.com/Joebok/Zet/issues/271) | Base 0322a9ed

## Outcome and review decisions

Keep header Ask available everywhere for general questions. Open workspace Ask from a separate toggle, initially closed, beside the work. Pin it to the current object. Use the same compact conversation and composer in both places. Ask remains read-only with respect to creative work.

Proposed defaults for approval:

- Use the current editor draft, including unsaved edits, and the whole template. Offer named sections, never infer scope from a caret or text selection. Show the template name, draft status, section and matching Help link.
- Keep one stored short conversation per universe per [ADR 0079](../../Docs/DECISIONS/0079-short-general-question-chat.md). Show prior turns with scope labels. Only the contiguous turns for the current scope feed the model. Switching away and sending starts a fresh context segment. Clear and chat limits still apply to the full transcript. This avoids silent deletion and new thread storage. Label Clear accordingly.
- Offer zero to two renders in one template question within the existing two-image conversation limit. No file, inventory or paste bypass in template mode. Keep general attachments and existing Narrative evidence rules. No new model, automatic edits, renders or new workspace kinds.

## Findings and shared contracts

- In zet/web/static/zet.js, ZetAskContext.capture delegates to Narrative or captures a source range, including implicit selected lines. general_chat_ui.js assumes one dialog, one selectedFile and a context-image blob re-upload. general_chat_router.py and GeneralChatService.send take one image. AskContextService.preview already checks universe, source and digest. Its character-root relative label fails for fit Template.md under _state/FittingRooms even though SourceEditorService.template_kind recognizes it.
- fitting_room.js supplies a display name and return URL. A validated origin must identify the actual board. The same master can open from several places. Never infer a board from the last visible page, a return URL or a filename alone.
- Extend the existing offer, preview and send flow. For source_document add optional structured origin and section. Server resolves template kind, canonical source identity, scope, section and guidance. Bind identity, origin, revision, basis and section to the preview digest even for identical text. Keep a stable conversation scope key separate from the changing snapshot digest. Persist it with new user turns. Treat unclassified legacy turns as a boundary, keeping them readable and existing retries intact.
- Use one active browser controller and one mounted Ask surface. Hosts provide explicit scope capture and invalidation. No fallback to general on missing workspace data. Preserve provider routing, attempt fencing, frozen retries, ordered image snapshots and universe ownership. No new database or queue.

## Luna work packets

WP1 through WP9 complete. Run disposable checks against isolated fixtures with ZET_WORKER_MODE=1. For Python packets run python3 -B -m compileall -q on touched Python files and exercise the specified service calls. For browser packets run node --check on each changed script and exercise the stated flow in the isolated dashboard. Record results here.

### WP1 - Resolve template snapshots and sections
Depends on none. In zet/services/ask_context_service.py and source_editor_service.py reuse template_validation_service.py and the compiler's marker/source mapping to return ordered section choices and extract exact draft or saved text. Handle fit labels through verified fit ownership. Keep choices available when whole-text preview exceeds 16 KiB by separating section discovery from preview. Retain the 64 KiB offer guard and explain oversize drafts. Reject ambiguous or stale sections without widening. Retain legacy lines only for compatible callers, mutually exclusive with section.

Check preview for Character, Costume and fit, including unsaved section changes, malformed markers, identical text across fits, wrong universe and oversized whole context with a valid small section.

### WP2 - Bind template advice to the actual kind
Depends on WP1. In general_chat_service.py _prepare_attempt and llm_skill_service.py extend the fixed consultation profiles. Use the same kind mapping and source material as template_manual_service.py and character_template_layout_service.py. Select concise relevant guidance server-side, preserve question answering instead of requiring a generated template, count instructions in provider budgets and freeze provenance. Treat draft text as data.

Inspect prepared Codex and AI_Proxy requests offline for character versus costume including outerwear, general and Narrative. Verify guidance, budget rejection and retry stability without provider calls.

### WP3 - Separate provider history by scope
Depends on WP1. In general_chat_service.py extend existing story history filtering before preparing messages, images and instructions. Key by universe and general mode, template plus origin and section, or Narrative kind and object IDs. Preserve stricter story digest and diagnostic evidence restrictions. Pair replies with their user turn. Keep general_chat_repository.py compatible with old records. Distinguish transcript limits from provider estimates.

Inspect prepared follow-ups within a scope and across fit A, fit B, header and story. Verify no previous-scope pixels, answers or guidance cross over. Check restart, legacy records, Clear and retry.

### WP4 - Resolve eligible workspace renders
Depends on WP1. Extend AskContextService._image_choices and context_image using fitting_room_service.py and character_asset_container_service.py board reads. Verify character, phase, pipeline, costume, outerwear, fit ID and governing source as applicable. Fit choices come only from that fit's own completed outputs across views, including unselected candidates. Exclude inherited inputs, originals, references and other fits. For master board launches use only matching outputs on that board. For broader launchers use only explicitly attributable workspace outputs. If no render owner exists, explain the empty picker. Never scan the library.

Inspect disposable boards with selected and unselected outputs, missing files, sibling fit and main costume. Verify list and thumbnail access reject forged scope, mismatched source and changed bytes. Avoid reading all full-size images on each keystroke.

### WP5 - Submit ordered image selections
Depends on WP3 and WP4. Extend zet/web/general_chat_router.py and GeneralChatService.send with ordered context image references using existing asset IDs and checksums. Re-resolve against the fresh offer and digest at send, validate and snapshot the same bytes in order before committing the turn. Reject mixed upload/reference requests, duplicate IDs, stale or excess images and arbitrary template uploads. Keep legacy general upload and Narrative behavior. Account for every image in limits, dispatch and retry.

Exercise preview, context-image and send through isolated HTTP with dispatch stubbed. Check reversed pairs, remaining capacity, stale second image with no partial turn or orphan, and frozen retry after source removal.

### WP6 - Share the compact Ask surface
Depends on WP3 and WP5. Refactor zet/web/templates/index.html, static/general_chat_ui.js and static/zet.css under zet/web. Keep header Ask as the general dialog with no workspace selector. Follow the issue screenshot with right-aligned questions, readable answers, inline copy, independently scrolling history and a bottom composer. Put labeled glyph buttons for attachments, model, scope details and settings in or below the question box. Keep blockers visible, details expandable and send reachable. Preserve draft and scroll position while reading. Scope pending requests, attachments and focus to the host. Stop polling on hide or settlement.

Check keyboard, touch, long answers, model selection, general upload, retry, clear, close/reopen and late responses after switching hosts. Verify only one active poller.

### WP7 - Connect Template Editor and launchers
Depends on WP2, WP4 and WP6. In zet.js, template_editor.js, fitting_room.js, character_asset_container.js, character_hub.js and local_template_improvement.js pass explicit origin through openSourceEditorForSource, including reload and save. Audit wizard and direct source links for available ownership. Reuse #272 Help's wide pane and compact dialog behavior. Switch between Help and Ask without stacking or losing work. Replace line controls with section choice and ordered removable thumbnails. Invalidate stale captures on edit, save, conflict, route or universe change. Refresh on demand and block stale sends.

Check a dirty draft through Ask, Help, diff and return. Compare two fits and main board, verify no preselection requirement, test no-board launch and confirm editor focus, selection and unsaved text survive.

### WP8 - Connect existing Narrative contexts
Depends on WP6. In narrative.js, narrative_studies.js and zet.js route existing ZetNarrativeAskContext and ZetNarrativeStudyAskContext offers to the shared sidebar. Bind story discussion, scene, target and study to their current selections. Preserve applicable saved/editor choices, field subsets, whole-story disclosure and explicit Explain diagnostic current/candidate actions. Keep existing study proposals and Apply separate. Disable unavailable modes and invalidate on navigation.

Exercise each handoff with disposable data, including a target change during capture, study field selection, diagnostic evidence and header Ask afterward. Verify no implicit broadening to story or general.

### WP9 - Validate and document
Depends on WP7 and WP8. Run npm run test:e2e and git diff --check. The approved workflow-template-edit.spec.mjs checks save and conflict preservation. workflow-character-board-safety.spec.mjs checks board review and protected cleanup. Neither establishes Ask scope or layout. Use the disposable checks above plus desktop and compact viewport inspection against the issue reference. No permanent expansion or live Narrative check.

Update Docs/COMPONENTS/DASHBOARD_UI.md, Docs/CODE_MAP.md and a short ADR supplementing 0079 for history boundaries. Record observed results, limitations and changed files here, then archive in plans/completed/.

## Progress and risks

Implemented the shared Ask controller, named section capture, template consultation profiles, workspace render attachment checks, and scoped conversation history. The fit's canonical template path establishes ownership even when opened directly. Board and overview launchers supply explicit board identity when one is available. Direct and legacy template launches without an attributable board show an empty render picker.

The desktop Help panel briefly overlapped the editor during disposable browser testing. Its grid placement now reserves its own column so Ask, Help and unsaved editing work together. A restrained context and settings row follows the issue reference within Zet's dashboard styling.

## Observed validation

- Python compilation, Node syntax checks and git diff whitespace checks passed.
- The approved fast E2E suite passed all 20 scenarios on both runs.
- A disposable browser flow verified desktop and compact layouts, the whole editor draft default, named section selection, draft invalidation, Help switching, Narrative scene and story context, and header Ask independence. It created two isolated fitting rooms, rejected a mismatched fit digest, opened the first fit's template through its Edit button, and submitted two unselected renders in reversed slot order through the Ask composer.
- A disposable service check verified rejection when the second attachment is stale, preservation of image order on retry, active scope isolation from general Ask and after restart, and enforcement of the shared image limit. Dispatch was stubbed for that check.
- Additional isolated checks verified Narrative Study field selection and refresh, Explain prompt with current target evidence, main-board output ownership, oversize whole-draft handling, malformed section rejection, universe isolation and image capacity after Clear.
- No permanent scenarios were added. Real provider output and Test acceptance remain separate from these checks.
