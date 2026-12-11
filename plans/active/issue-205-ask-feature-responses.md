# Ask response readability and context images

Status: active - plan ready for review; implementation not started
Related issue: [#205 - Ask feature responses](https://github.com/Joebok/Zet/issues/205)
Coordination: [#177](https://github.com/Joebok/Zet/issues/177), [assistance roadmap](zet-assistance-roadmap.md)

## Goal

Make Ask answers easier to read and reuse, keep essential actions reachable, and
let Joe explicitly attach an image already linked to the selected context.
Implement this in the existing shared Ask dialog so future assistance milestones
inherit the behavior. This is a planning-only deliverable until Joe approves it.

Scope includes line/paragraph preservation, answer Copy glyphs, a wider compact
dialog, a non-scrolling top action bar, informative status pills, and opt-in
context-image attachment. Exclude rich Markdown rendering, automatic image
attachment, new provider protocols, story-wizard implementation, new permanent
tests, dependencies, merge and deployment.

## Current behavior and evidence

Inspected fetched `origin/main` at `a9cdd4f4` on 2026-12-10 in isolated worktree
`C:/Users/Joe/.codex/worktrees/issue-205/Zet`, branch
`codex/issue-205-ask-feature-responses`.

- `zet/web/static/general_chat_ui.js:render` assigns `message.content` to a
  paragraph's `textContent`. The chat CSS has no whitespace-preservation rule.
  HTML's normal whitespace handling therefore collapses supplied line breaks.
- `GeneralChatService.apply` stores the answer unchanged. `AIProxyHttpService.chat`
  returns the local answer content, and `AIJobCoordinator._general_chat` decodes
  Codex result bytes without flattening lines. These inspected paths support a
  presentation defect; actual provider output still needs a disposable transport
  comparison before deciding any backend formatting change is necessary.
- `zet/web/templates/index.html` owns the shared dialog. Close is in its header,
  Clear chat in its footer. `zet.css` limits width to 620px and adds 20px panel
  padding. The dialog can scroll as a whole, with another scroll region for chat.
- The controller rebuilds message articles on polling. There is no answer Copy
  action. Preserve transcript position and local feedback when changing this path.
- `AskContextService.preview` validates bounded, explicit-universe context and
  returns `{context, digest, summary}`. Pixels are deliberately absent. Send
  revalidates the digest; Retry uses frozen per-attempt context and attachments.
- `ZetAskContext.capture` in `zet.js` and `ZetNarrativeAskContext` in `narrative.js`
  provide the existing scope choices. Study offers use explicit selected fields.
  Story continuity offers intentionally have distinct history/isolation rules.
- Narrative scene elements have explicit `asset_id` or `reference_key` bindings;
  `NarrativeSceneService.element_asset` resolves these via the entity library.
  Narrative studies separately store `supporting_asset_ids`. These are bounded
  existing sources for contextual image choices, without name-based discovery.
- The current attachment flow already supports upload, paste and Inventory.
  `inventory_client.js:imageFile` reads a universe-bound asset into a File;
  `GeneralChatService.send` validates and snapshots image bytes and prepares both
  providers with vision admission and the existing two-image conversation limit.
- Reuse `ZetImageCardUI.decorate(..., 'copy')`, `writeClipboardText` in `zet.js`,
  the existing `.status-badge` pill treatment and shared theme tokens. Check the
  clipboard fallback inside a modal because its temporary textarea currently
  lives outside the dialog.

No runtime UI inspection or feature tests have been performed during planning.
Issue #205 has no attached screenshots or comments as of pickup.

## Desired behavior and acceptance

1. Multiline answers retain blank lines, indentation and line endings visually;
   long lines wrap within the dialog. Answer content remains literal text, so
   HTML-like model output cannot become executable markup.
2. Each completed answer has an accessible Copy glyph that copies the original
   answer text, with nearby success/failure feedback. Refreshes do not reset the
   reader's transcript position or immediately erase that feedback.
3. Close and Clear chat share a top bar outside the scrolling content. Both stay
   visible with a long transcript, expanded context details, keyboard focus and
   blocked Send. Clear retains its current server-side generation fencing.
4. Target desktop width is 820px, clamped to viewport margins; panel spacing uses
   8px gaps and 12px padding where appropriate. At 600px and 390px, controls wrap,
   content fits without page-level horizontal scrolling and touch targets remain
   at least 44px. Keep the readable body font size.
5. Informational context notices use an information pill; stale context/near-limit
   notices use warning treatment; actual failures use error treatment. Color
   reinforces text and accessible announcements. Long pills wrap naturally.
6. Where the captured scope has explicit available image bindings, offer
   **Attach context image**. One image offers a preview directly; multiple images
   offer labeled thumbnail choices. Selection populates the existing pending
   image preview and does not Send. Replacing an existing pending attachment
   requires an explicit replacement choice; provide a Remove attachment action.
7. No-context, whole-story continuity, and scopes without an explicit image binding
   offer no contextual image action. Manual upload/paste/Inventory still work.
   Do not infer artwork from a study's identity links or scan a story/library for it.
8. Merely opening Ask, refreshing context or viewing choices never attaches pixels,
   dispatches work, saves authoring state, generates crops or changes source data.
   Show separately whether metadata and an image are attached. Earlier transcript
   images still count toward the existing limits.

## Architecture and shared interfaces

- Keep one dialog/controller for all supported workspaces. Backend domain owners
  determine image eligibility; browser providers continue supplying explicit
  context offers rather than discovering files or trusting arbitrary paths.
- Extend `AskContextService.preview` additively with an `image_choices` list outside
  the existing textual `context` and its digest. Each choice identifies a bound
  asset, readable label and checksum. Avoid inserting pixel bytes or a library
  inventory into provider context or changing the meaning of existing digests.
- Domain projection ownership: Narrative scene context offers its explicitly
  assigned element images; target context offers only its effective assigned
  elements, honoring editor-snapshot element IDs. Study context offers only that
  study's explicit supporting assets. Reuse `element_asset`, `get_study` and
  `EntityLibraryService` resolution, extracting a narrow read-only projection
  only where needed. Do not call `target()`, `references()` or crop preparation.
- Canonical Source Editor text has no image binding in the present Ask offer.
  Leave its contextual image list empty rather than introducing path/name-based
  inference. A future explicit binding can extend this same owner/interface.
- Add a thin universe-guarded `POST /api/general-chat/context-image` route. Proposed
  request: the original `offer`, preview `digest`, selected `asset_id` and expected
  `checksum`. `AskContextService` revalidates the current offer/digest, current
  membership, ownership, file availability and checksum, and resolves the file.
  Return image bytes using the existing served-path restrictions. Never accept a
  browser-supplied filesystem path. Stale choices require refresh and reselection.
- Convert those bytes to a File and feed the same pending-attachment handler used
  by upload/Inventory. Keep `/send`, transcript persistence, snapshot hashing,
  image ordering, budgets, vision checks and Retry semantics authoritative in
  `GeneralChatService`. No second attachment store or chat schema migration.
- Once explicitly attached, the pending File is a pixel snapshot independent of
  later context refresh; show its source label separately. Context refresh must
  never silently replace/remove that image. Send uses its exact bytes, and Retry
  must not reread the contextual source. This matches existing manual attachments.
- Reuse lifecycle/capture serials for image reads. Ignore late results after
  refresh, close, universe change or replacement selection; revoke preview object
  URLs when replaced, removed or cleared. Preserve active-only polling.

## Impact analysis and constraints

Primary files: `general_chat_ui.js`, `index.html`, the scoped chat block in
`zet.css`, `ask_context_service.py`, `general_chat_router.py`, and narrow read-only
projection additions in `narrative_scene_service.py` / `narrative_study_service.py`
if existing methods do not suffice. `zet.js` may need a focused clipboard-helper
extension for a modal-local fallback. Reuse `inventory_client.js`, `image_input.js`
and `image_card_ui.js`; change shared helpers only if their actual contract needs it.

Keep source records, catalog data, completed images, selected/locked bytes,
serialization versions and frozen attempt records unchanged. Old chats must
render without new fields. Preserve explicit-universe transport and stale-result
fencing. An unavailable image should not prevent an otherwise valid text question.

Documentation owners: `Docs/COMPONENTS/DASHBOARD_UI.md` for interaction and layout,
`Docs/COMPONENTS/AI_JOBS.md` for opt-in attachment/context contracts, and the
discovery log in `plans/active/zet-assistance-roadmap.md` for future milestones.
Update `Docs/CODE_MAP.md` for the new context-image entry point. `Docs/DATA_MODEL.md`
and `Docs/INVARIANTS.md` were considered; existing storage and invariants should
remain unchanged. No ADR is expected for an additive use of established ownership.

## Implementation packets

### WP1 - Preserve and copy answers

- Dependencies: approval.
- Files/interfaces: `general_chat_ui.js:render`, scoped message CSS, existing
  `writeClipboardText` helper only if modal fallback requires it.
- Work: compare multiline local/Codex prepared answers through result, stored
  transcript and API; preserve whitespace in text rendering; add shared Copy
  glyphs and per-message feedback; preserve transcript scroll across refresh.
- Acceptance: literal multiline and HTML-like answers display safely, copy exactly,
  survive reopen, and stay readable during active polling.
- Validation: disposable prepared-response service/browser check; `node --check`
  on changed JavaScript; `git diff --check`.
- Status: pending.

### WP2 - Make dialog actions and status reachable

- Dependencies: WP1.
- Files/interfaces: `index.html`, `general_chat_ui.js`, chat selectors in `zet.css`.
- Work: move Clear beside Close in a non-scrolling top bar; give the remaining
  content a bounded scroll area; widen/compact the layout; use existing pill,
  theme, focus and touch-control patterns. Preserve message/context scroll intent.
- Acceptance: top actions stay visible with long content and blocked Send;
  notices distinguish information/warning/error without depending on color.
- Validation: disposable Playwright screenshots and geometry assertions at
  1365x900, 820x1180, 600x900 and 390x844, including expanded context and keyboard
  navigation; inspect screenshots; `node --check`; `git diff --check`.
- Status: pending.

### WP3 - Resolve contextual images through existing services

- Dependencies: approval; independent of WP1-WP2.
- Files/interfaces: `ask_context_service.py`, `general_chat_router.py`; existing
  Narrative/study read-only projections and entity-library resolvers.
- Work: implement the additive image-choice response and context-image endpoint
  described above; keep policy in services and the route thin; deduplicate bound
  assets while retaining deterministic order and labels. Missing bindings produce
  no attachable choice with a local explanation, without failing text preview.
- Acceptance: scene/target/study choices match explicit scope; draft target
  assignment is honored; foreign, stale, unbound, missing or changed images are
  rejected. Reads cause no source/crop/catalog mutation or provider dispatch.
- Validation: disposable isolated two-universe service/API checks, including
  before/after representative source/catalog/image hashes; Python AST/compile
  checks for changed files and `git diff --check`.
- Status: pending.

### WP4 - Attach a chosen context image using the shared pending input

- Dependencies: WP2 and WP3.
- Files/interfaces: `general_chat_ui.js`, `index.html`, scoped chat CSS; existing
  attachment input and `/send` contract.
- Work: show labeled choices/previews; fetch a selected image explicitly; route it
  through one shared pending-attachment setter used by manual and contextual
  sources. Add remove/explicit replace, local feedback, URL cleanup and lifecycle
  fencing. Keep the metadata/pixel disclosure accurate after refresh and Send.
- Acceptance: both providers receive the exact chosen snapshot; image count and
  vision admission remain enforced; no image is attached automatically; refresh
  and Retry never silently substitute source pixels. Close, Clear, universe switch
  and rapid re-selection reject delayed UI results.
- Validation: disposable browser/API checks with prepared text/image replies,
  exact prepared-request image hashes and frozen Retry after source change;
  `node --check`; `git diff --check`.
- Status: pending.

### WP5 - Verify integration and preserve the roadmap contract

- Dependencies: WP1-WP4.
- Files/interfaces: affected docs listed above, this plan and its completed archive.
- Work: record the new shared Ask behavior and image interface in owning docs;
  add a dated roadmap discovery entry for M6-M9; review the complete diff and
  original issue checklist, resolve failures, record observed validation and
  archive only after all acceptance criteria are satisfied.
- Acceptance: each #205 request is demonstrated, no unsupported automatic image
  context is implied, and downstream milestones reuse the shared dialog/services.
- Validation: `npm run test:e2e` (all 20 approved isolated scenarios), changed-file
  syntax checks, local Markdown link checks and `git diff --check`.
- Status: pending.

## Validation strategy and limits

The maintained suite covers shared authoring, Narrative jobs, image publication,
Inventory and queue integration. S1 and S3 are representative shared-workflow
checks; no maintained scenario directly proves Ask formatting, clipboard,
context-image choice or top-bar geometry. Use ignored disposable checks under
`test-results/issue-205/` for those contracts, without expanding permanent coverage.
Prepare the isolated fixture/environment using the documented issue workspace
helper; keep `ZET_WORKER_MODE=1` and run fixtures serially. Do not load the normal
library/config, use live providers or deploy Test merely to validate this change.

Real touch keyboards, OS clipboard permissions and model creative quality are
outside prepared desktop/browser evidence. If a real-device limitation remains,
report it with the exact observed behavior. No tests were run for this plan-only
change; planned commands above are not completed results.

## Risks and alternatives

- Plain text with preserved whitespace directly fixes the evidenced symptom.
  Markdown parsing would add rendering/security scope and is deferred unless
  actual captured answers establish a separate approved requirement.
- Nested scrolling and DOM replacement can hide controls or move the reader.
  Keep one bounded main dialog scroll region below the header and a transcript
  region only where it improves usability; verify geometry and position explicitly.
- Existing asset hydration may carry compatibility behavior. Inspect the exact
  bounded lookup path before reuse; use read-only authoritative resolution rather
  than introducing an inventory rebuild or broad scan.
- Images can disappear/change between preview and click. Reject stale choices at
  retrieval, then treat an explicitly attached File as the independent snapshot
  already supported by Ask. Do not block completed-image selection or locking.
- Image choices remain outside the textual context digest to preserve text-only
  semantics. The retrieval request fences selected-image identity separately.

## Progress and decisions

- Planning: selected #205, the only open issue with project Status Todo; applied
  `in-progress` and created/attached the isolated issue worktree from fetched main.
- Read original issue, #177 and current roadmap; traced shared Ask, provider result,
  context, attachment, glyph, clipboard and status ownership. No subagents used.
- Implementation approval remains required. Publish this plan on the issue branch
  and link it on #205 with `needs-input` plus `plan-ready` per CODEX_WORKFLOW.

## Final results

Planning only. Implementation packets and feature validation are pending Joe's
approval. No application code, tests, dependencies or production data changed.
