# Image Generation prompt rewriting

Status: complete. Implemented and validated locally on 2026-12-01.
Related request: Image Generation prompt rewriting, 2026-12-01.

## Goal

Let Joe revise an Image Generation prompt by describing a change, such as "change the spacesuit to be blue and have short sleeves." An LLM uses the current prompt, the requested change, and Qwen Image 2.1 guidance to return an updated prompt.

## In scope

- Stage 1 adds a rewrite instruction input and action to the Image Generation workspace.
- Support both `txt2img` and `img2img`.
- The result updates the editable generation prompt.
- Design reusable service hooks so character asset workspaces can adopt rewriting later.
- Use Zet's shared AI services and AI_Proxy for local model calls.
- Produce an implementation plan in Luna sized work packets before any feature implementation.

## Current behavior and research

- [Image Generation controller](../../zet/web/static/image_generation.js): `render` supplies the shared Candidate Board prompt fields. `markDirty` and `flush` autosave editable inputs with an expected asset revision. `scope` and `live` protect UI updates after navigation.
- [Workspace service](../../zet/services/image_generation_workspace_service.py): `update_asset` checks the asset revision and saves inputs. `progress` exposes compact render state. Inputs include generation mode, positive/negative prompts, aspect ratio, ordered reference images, and style/provenance settings.
- [Narrative prompt composition](../../zet/services/narrative_prompt_service.py): `llm_request` supplies structured scene context and role-specific instructions. Narrative synthesis uses its own response fields and deterministic reference bindings; reuse the shared AI boundary rather than its scene schema.
- [LLM roles](../../zet/services/llm_role_service.py) and [skill preparation](../../zet/services/llm_skill_service.py) already support authoring guidance, model inheritance, explicit downstream operation, and frozen instruction provenance. Runtime reads `Config/LLM_Skills/qwen-image-2.1`, not Joe's personal skill installation.
- [Shared AI jobs](../../Docs/COMPONENTS/AI_JOBS.md) provides resumable work and universe-owned request/result collection through AI_Proxy.
- The supplied live example URL could not be opened by the web tool. Current UI and storage findings come from local source inspection.

## Desired behavior

- **Replace immediately with Undo.** A successful rewrite replaces the editable generation prompt directly. Joe can undo that replacement; a proposal review step is unnecessary.
- **Include attached references.** Send the workspace's active reference images to the LLM with their labels and original order. Choose a vision-capable model. Reference pixels inform the rewrite; requested changes take precedence over conflicting source appearance.
- **Keep editing available.** Prompt and reference editing remain available during rewriting. A result based on older inputs is retained for review or discard and never automatically replaces newer edits.
- **Support both generation modes.** Text to image rewrites produce generation prose. Image to image rewrites produce instructions appropriate to the active ordered inputs. Mode changes during a request prevent automatic application.
- Rewriting updates prompt text for subsequent generation. Existing image records retain their captured production prompts and inputs.

## Proposed design

- Add a focused shared prompt rewrite service. The Image Generation adapter supplies current text and workflow context; the shared service composes and validates the LLM request/result. Future character adapters can supply their own context without coupling the service to Image Generation storage.
- Register a dedicated authoring role using the repository-managed Qwen guidance. Select guidance by downstream generation/edit/composite intent; changing prompt text does not by itself mean the downstream render is an image edit.
- Preserve unaffected prompt details while applying the latest requested change. Return a complete replacement prompt without commentary.
- Freeze the current prompt, instructions, active mode, aspect ratio, negative prompt as context, ordered reference bytes/labels, and applicable saved style/settings. Do not silently insert a new universe style or attach the selected rendered candidate. Stage 1 replaces the positive prompt only.
- Use a dedicated `prompt_rewrite` authoring role with vision capability and `ai_image_prompt_generation_model` inheritance, matching current image-to-prompt/reconstruction defaults. Config's existing role override provides a separate model choice; a new workspace selector is not proposed for Stage 1.
- Use the existing autosave/conflict path for the replacement and Undo. A rewrite alone does not dispatch a render.
- Persist request ownership, frozen inputs, model/guidance provenance, result, and application status. Register a focused continuation in `AIWorkflowService` so a restart or tab change does not require another inference. Use compact polling only while visible work is active.
- Before application, compare the inputs relevant to rewriting rather than rejecting unrelated render-progress revisions. Recheck universe/asset/attempt ownership and the current prompt/reference context on the server; keep the existing asset revision check for writes. If relevant inputs changed, retain the result for explicit review and application or discard.

## Walkthrough

1. Joe enters "change the spacesuit to be blue and have short sleeves" beside the current prompt and presses Rewrite prompt.
2. The adapter saves current edits and freezes prompt context plus active references in render order. A shared service stages one vision-capable LLM request with Qwen authoring guidance through AI_Proxy.
3. The LLM returns a complete prompt with the requested suit change and unaffected scene details preserved. Invalid or empty output leaves the current prompt intact and reports a useful error.
4. If the input context still matches, the result replaces the positive prompt, follows normal saving, and exposes Undo. Existing candidates stay available with their original captured prompts.
5. Joe can generate images using the rewritten prompt through the existing controls.

## Interface and behavior for review

Place a small "Rewrite instructions" text area below the editable positive prompt in the Candidate Board's Prompt authoring section. Place Rewrite prompt and Undo rewrite in the existing prompt action row. Show progress and errors locally. Keep the negative prompt collapsed and preserve its text.

The existing Candidate Board accepts prompt fields and prompt actions. Use that adapter contract for the new input and buttons. Store rewrite instructions as authoring state rather than adding them to render inputs. A held result can open a small comparison dialog showing current and rewritten text, with Replace current prompt and Discard actions. This review appears only when inputs changed.

| Situation | Result |
| --- | --- |
| `txt2img` | Send current text/context with Qwen generation guidance. Saved inactive references are neither attached nor described as render inputs. |
| `img2img` | Send active images with labels and order, using edit/composite guidance. One image uses the natural single-image convention; multiple images retain their existing citation/binding contract. |
| Prompt/context unchanged when ready | Replace and save the positive prompt, with Undo available. |
| Relevant inputs edited while pending | Keep current edits. Show "Rewrite ready; inputs changed" and allow review or discard. |
| Only candidate progress or selection changes | Do not invalidate the rewrite. Those fields were not supplied to the LLM. |
| Tab hidden, navigation, reload, or restart | Keep durable work. Stop browser polling while hidden/away; refresh on return and safely apply or hold the ready result. |
| Empty instructions, empty current prompt, invalid mode/reference input, incompatible model | Reject before staging, with a local error. Preserve the prompt. |
| Failed inference or malformed/empty output | Preserve the prompt and instructions. Show the error; another user-requested rewrite starts a new attempt. |
| Duplicate request or apply response lost | Reuse the same client request ID or application receipt. Do not submit or apply twice. |
| Asset deleted or a newer request owns the asset | Preserve transport evidence; the old result cannot recreate the asset or change the new request. |
| Undo | Restore the exact pre-application positive prompt through a checked save. Disable Undo after intervening prompt edits; leave unrelated settings intact. |

Only one rewrite may run per asset at a time. New instructions may be edited while it runs, but the queued request keeps its frozen instructions. Changing that instruction box alone does not invalidate a ready result; it is a draft for another request. Starting another request supersedes any unapplied prior result and clears its UI ownership. Normal prompt editing and existing render controls remain usable.

## Proposed service and API contract

The names below are implementation targets for review, not existing APIs.

### Shared service

Add `zet/services/prompt_rewrite_service.py` with a focused `PromptRewriteService`:

- Accept an owner identity, current prompt, instructions, explicit downstream operation, protected context, ordered reference descriptors, and an optional model override. Image Generation resolves bytes and validates ownership before passing references. The shared service does not know about slots, character masters, or prompt publication.
- Compose a new request using `AIJobService.generate_json`, an explicit `prompt_rewrite` role, and the existing `AIWorkflowService` continuation mechanism. Do not change Narrative's request schema or reactivate retired prompt-generator services.
- Request a strict object containing one nonempty string field, `prompt`. Preserve required subject counts, exclusions, literal text, style and reference bindings unless the latest direction explicitly changes an editable detail. Eliminate contradictions introduced by the requested change. Reject malformed/empty responses instead of treating the old prompt as a successful rewrite.
- Use the existing role/guidance publication boundary to freeze model, image bytes/order, instructions, operation and effective Qwen module hashes. With no images, validate text capability; with active images, require vision capability and fail clearly if the configured model cannot accept them.
- Store versioned, universe-owned request snapshots and validated output under `_state/PromptRewriteJobs/<request-id>/`, using existing atomic writes and locks. Copy active references into that job folder before dispatch. The request remains immutable; mutable state records pending/ready/failed/superseded status separately.
- Derive `generate` for `txt2img`; use `edit` for reference-based `img2img`, with `composite` only when existing input roles explicitly establish composition. Attachment count by itself does not define intent.

### Image Generation adapter

Keep admission, current-input comparison, application and Undo in a focused `image_generation_prompt_rewrite_service.py`. Construct it from the universe-bound generation service and reuse it for continuation resolution after settings reload. Add its wiring to `AdHocImageGenerationService` and the shared workflow registry/resolver.

Proposed routes under `/api/image-generation/assets/{asset_id}`:

- `POST /rewrite`: accept `expected_revision`, `client_request_id` and instructions. Flush browser edits first. Under the workspace lock, validate the current asset and reserve one attempt; capture all LLM context from server-owned saved inputs. Return compact request state promptly.
- `GET /rewrite`: return current request ID, status/error, captured input-basis digest, and application/Undo availability. Return prompt text only for a settled result or explicit review. Do not return reference bytes during routine polling.
- `POST /rewrite-apply`: accept request identity, expected current revision/input basis, and whether this is explicit application of a held result. Recheck ownership and current state under the workspace lock. Normal application requires the captured basis to match. Explicit held-result application requires the basis shown in the review dialog to match, so edits made after opening the dialog remain protected.
- `POST /rewrite-discard`: clear ownership of an unapplied settled result; do not change the prompt.
- `POST /rewrite-undo`: restore the previous prompt only if this is still the latest application and the current prompt equals its recorded replacement. Handle duplicate Undo idempotently.

Use existing 400/404/409 route conventions. Keep routes thin. Do not hold the workspace lock while waiting for inference.

### State and application rules

- Keep the asset's current version 2 format, adding an optional backend-owned `prompt_rewrite` field for active request identity and latest application receipt. Existing assets without that field continue to load unchanged. Keep editable instructions separately under `authoring.rewrite_instructions`. Generic saves must not let clients overwrite backend-owned receipts.
- The input basis covers the exact positive/negative prompt, active mode, aspect ratio, ordered active reference byte hashes/labels, and effective saved style/render options actually supplied to the LLM. Exclude candidates, selection, progress, asset name, mutable next-request instructions and inactive references.
- The continuation collects and persists output without writing the editable prompt. The visible UI flushes pending edits before asking the adapter to apply. This protects unsaved typing that has not reached the server. The server still checks revisions and basis to protect other tabs.
- Update the prompt and its application receipt in the same atomic asset write. That receipt is authoritative if a response is lost or a continuation is replayed. Shared job output remains immutable. A revision conflict caused only by unrelated progress can refresh and retry application against the same result; it never triggers another inference.
- Retain one Undo step across reload in the latest application receipt. A new application replaces that receipt. Undo changes only the positive prompt, restores its exact previous text, and uses the same ownership/revision protections.
- Poll compact rewrite state only while the visible workspace has pending work. Fetch settled result details once, then stop. Refresh on entry, tab return, relevant actions and explicit refresh. Do not add completed-image scans or whole-library polling.

### Future character integration

A later character adapter can supply compiled prompt text, immutable source constraints, ordered image bindings and a downstream operation to the same shared service. That adapter will own any preview, source revision checks and application policy. Stage 1 makes no changes to character compilers, masters, candidate storage, selection or locking.

## Impact analysis

| Area | Files and responsibility |
| --- | --- |
| Reusable inference and durable output | New `zet/services/prompt_rewrite_service.py`; shared `llm_role_service.py` and `ai_workflow_service.py` |
| Image Generation ownership and application | New `zet/services/image_generation_prompt_rewrite_service.py`; `ad_hoc_image_generation_service.py`; `image_generation_workspace_service.py` |
| Transport | `zet/web/ad_hoc_image_generation_router.py` |
| Prompt controls and lifecycle | `zet/web/static/image_generation.js`; `zet/web/templates/index.html` for the module cache token if required |
| UI styling | Reuse current Candidate Board styles; change `candidate_board.css` only for a demonstrated layout gap |
| Serialized state | Optional asset metadata and new versioned prompt-rewrite jobs; no catalog/index migration or old-job rewrite |
| Knowledge owners | `Docs/COMPONENTS/PROMPTS.md`, `LLM_ROLES.md`, `AI_JOBS.md`, `DASHBOARD_UI.md`; `Docs/PIPELINE_LLM_REQUIREMENTS.md`, `DATA_MODEL.md`, `CODE_MAP.md` |

The Candidate Board already supports extra prompt fields and actions. Start without changing its shared component. If an adapter limitation appears, document it before making the smallest optional extension; existing subscribers must retain their behavior.

## Invariants and constraints

- Preserve universe isolation, server ownership checks, ordered bindings, attempt identity, frozen requests, and existing asset revision checks.
- A prompt rewrite neither submits a render nor alters completed candidates, selected/locked images, or their captured production records. Existing Earlier prompt behavior remains advisory.
- Use repository-owned Qwen guidance through shared AI services. Do not load Joe's personal skill at runtime or call Ollama/ComfyUI directly.
- No new dependencies, permanent test scenarios, live model calls, production writes, or character workflow implementation are included in this plan's validation authority.
- Use local isolated fixtures and prepared responses. Existing user changes must be preserved. One agent implements each authorized scope unless Joe requests delegation.

## Implementation steps

Each packet is Luna sized: one bounded responsibility with named interfaces, dependencies and an observable acceptance check. Joe requested implementation on 2026-12-01.

### WP1 - Shared rewrite request and result service

- Dependencies: accepted plan.
- Files/interfaces: new `prompt_rewrite_service.py`; `llm_role_service.py`; `ai_workflow_service.py` registry and resolver.
- Work: register the role, implement validated frozen inputs/reference snapshots, compose the strict response contract, and stage/collect through resumable shared AI requests. Keep application outside the service.
- Acceptance: prepared text-only and ordered-image requests select the correct guidance and model capability; validated output survives service recreation; malformed output fails without reporting success; replay does not submit twice.
- Validation: disposable isolated prepared-response service checks using a verified Python 3 interpreter; inspect captured `ai_request.json` and guidance hashes. No live inference.
- Status: complete.

### WP2 - Image Generation admission and atomic application

- Dependencies: WP1.
- Files/interfaces: new `image_generation_prompt_rewrite_service.py`; `ad_hoc_image_generation_service.py`; `image_generation_workspace_service.py`; backend-owned optional asset metadata.
- Work: bind the shared service to the active universe/asset; capture saved context for each mode; enforce one active attempt and input-basis checks; implement apply/held apply/discard/Undo and request idempotency. Preserve old version 2 asset compatibility and settings-reload/restart behavior.
- Acceptance: unchanged inputs apply once; edited inputs hold; unrelated candidate progress does not block; Undo restores exact text; foreign/deleted/superseded owners cannot apply; existing candidates and production prompts remain byte-for-byte unchanged.
- Validation: disposable service checks in a temporary library/private queue, including one representative completed-image record and interrupted/lost-response application. Review atomic write and lock ordering.
- Status: complete.

### WP3 - Thin API and compact status transport

- Dependencies: WP2.
- Files/interfaces: `ad_hoc_image_generation_router.py`; adapter methods and proposed routes above.
- Work: expose admission/status/apply/discard/Undo with current error conventions and request-universe binding. Keep result text and reference bytes out of pending progress payloads.
- Acceptance: HTTP requests preserve universe, asset, request and revision checks; stale application returns a conflict; pending requests return promptly; there is no inference or application logic in routes.
- Validation: disposable isolated API checks for a happy path and rejected stale/foreign application, plus the focused approved Image Generation scenarios.
- Status: complete.

### WP4 - Image Generation prompt rewrite controls

- Dependencies: WP3.
- Files/interfaces: `image_generation.js`; optional script cache token in `index.html`; existing Candidate Board field/action adapter.
- Work: add instructions, Rewrite prompt, status, Undo, and held-result review/discard. Save instructions separately from render inputs; flush edits before admission/application; fence navigation; refresh/recover pending work; poll only while visible and active. Preserve editing focus and typed values when status or candidates update.
- Acceptance: both modes follow the agreed flow; typing while inference runs remains intact; automatic replacement occurs only on matching inputs; held-result review is safe against further edits; Undo and reload recovery work; no rewrite action creates a render job.
- Validation: disposable prepared-response browser checks at desktop and 1133x610 landscape, including typing during a delayed result and navigating away/back. Run the focused approved Image Generation scenarios.
- Status: complete.

### WP5 - Documentation and final verification

- Dependencies: WP1-WP4.
- Files/interfaces: the affected knowledge owners listed above and this plan. Repair only stale code-map/test statements in the affected capability entries. Add a short ADR only if implementation introduces a significant durable choice beyond these existing service/receipt patterns.
- Work: document both modes, request context, model inheritance, held-result behavior, optional state and future adapter boundary. Record observed checks and remaining quality limits; review the final diff; archive this plan only after implementation is complete.
- Acceptance: documentation matches the actual implementation, requested behavior is demonstrated with isolated prepared answers, and existing approved workflows pass without new scenarios/dependencies.
- Validation: approved fast suite where shared service/component changes justify it; `git diff --check`; final scoped diff review.
- Status: complete.

## Validation

Planned implementation commands from the repository root:

```powershell
npm.cmd run test:e2e -- tests/e2e/workflow-image-generation.spec.mjs tests/e2e/workflow-image-reconstruction.spec.mjs
git diff --check
```

After shared workflow/role changes, run the existing S3/S4 assertions using the current test titles: `npm.cmd run test:e2e -- --grep "narrative interview|unified AI queue"`. Run the full `npm.cmd run test:e2e` once at final integration because role/continuation changes affect shared paths. Do not repeatedly broaden testing after a passing final run without a new failure or concern.

The maintained Image Generation scenarios cover render/save/publication/cancellation and reconstruction regression behavior. They do not assert rewriting. Disposable prepared-response checks establish the new transport boundary, both modes, ordered images and guidance, stale edits, Undo, replay and completed-image integrity. These are one-time checks, not additions to maintained coverage. Live LLM adherence and final image quality remain unverified unless Joe requests a separate live trial.

Planning validation observed: source inspection, plan-link checks and dash checks passed; `git diff --check` passed for tracked changes. The live example could not be reached through the web tool. No application tests or inference have run during planning. The only workspace change is this new plan file; it remains untracked.

## Risks and alternatives

- A rewrite can change more than requested despite clear instructions. Preserve the original for Undo, pass explicit protected context and keep the output editable. Prepared answers cannot establish model quality.
- Up to ten attached references can increase latency/context use or exceed a model's image limits. Validate against the existing catalog/capability boundary and report failures; never silently drop/reorder references.
- Two browser tabs and unsaved typing require both client dirty-state protection and server basis/revision checks. A shared asset revision alone is insufficient because render progress also changes it.
- Keep the shared service small. Extending character authoring or introducing a general workflow engine would expand Stage 1 materially and needs a separate plan.

## Open questions

No unresolved product questions remain. The design above is proposed for whole-plan review, including positive-prompt-only replacement, model inheritance with a Config role override, durable recovery, one-step Undo and separate rendering. Joe accepted the plan and authorized implementation on 2026-12-01.

## Progress and decisions

- 2026-12-01: Created the planning brief. Feature implementation has not begun.
- Character workspace integration is a future use of the shared boundary; Stage 1 delivers the Image Generation UI.
- This local brief follows the repository's `plans/README.md` destination convention.
- 2026-12-01: Joe chose immediate replacement, including the offered Undo behavior. Inspected workspace autosave/revision checks and the shared Qwen role/guidance boundary. Planning only; no feature files changed or AI calls submitted.
- 2026-12-01: Joe chose to include attached reference images. The existing shared services support frozen ordered images and resumable work. Current maintained tests include `workflow-image-generation.spec.mjs` and `workflow-image-reconstruction.spec.mjs`; older code-map claims of no ad hoc scenario are stale. Validation will use the actual maintained tests and disposable checks without adding scenarios.
- 2026-12-01: Joe chose to keep editing available while rewriting. Changed context holds the result for review or discard.
- 2026-12-01: Joe explicitly required both `img2img` and `txt2img`. The plan uses active mode to choose guidance and attachments; inactive saved references in `txt2img` remain excluded, matching current render preparation.

## Implementation progress (2026-12-01)

- WP1-WP4 implemented through shared request and Image Generation adapter services, thin routes, and existing Candidate Board prompt fields/actions.
- The adapter is constructed from the current request-bound generation service instead of adding a cached member/rebind path to `AdHocImageGenerationService`. The continuation reconstructs its shared core from the universe-bound app. This keeps settings reload behavior and reduces integration changes. No edits to the shared board component, workspace storage service, template markup or CSS were needed. `zet.js` owns the Image Generation module cache token.
- Focused approved Image Generation scenarios passed: 2 tests, 17.1 seconds.
- Disposable prepared-response browser checks passed for both modes, guidance/attachment selection, auto replacement, typing during a pending request, held-result application, Undo, reload recovery, missing identity and foreign request rejection. Latest focused run: 1 check, 15.3 seconds. The initial disposable helper matched a previous request; filtering by operation fixed that check.
- Disposable completed-image projection check passed after fixing a missing request ID in its prepared job fixture. Selected slot, stored image bytes and production prompt remained intact; the existing Earlier prompt marker stayed advisory and Undo restored the prior prompt.
- Python syntax, JavaScript syntax and `git diff --check` passed. Full approved fast suite plus the temporary rewrite check passed: 21 tests, 2.5 minutes. No live model/render calls or production writes were made.

## Final results

- Delivered Image Generation rewriting for `txt2img` and `img2img`, active ordered reference snapshots, Qwen guidance, editable pending inputs, automatic safe replacement, held-result review/discard, reload recovery and one-step Undo.
- Changed two new backend services, shared role/continuation registration, the image router, the Image Generation controller and its loader cache token. Updated only affected knowledge owners.
- `npm.cmd run test:e2e` passed all 20 approved scenarios plus the temporary rewrite scenario: 21 passed in 2.5 minutes. The temporary scenario was then removed; no permanent tests or scenarios were added.
- Disposable checks passed for empty-output rejection, foreign-universe reads, representative completed-image projection/production-prompt preservation and idempotent Undo. The first projection fixture omitted `request_id`; adding that required field corrected the disposable fixture.
- Python and JavaScript syntax checks and `git diff --check` passed. Final scope review found no unrelated changes.
- No dependencies, live AI calls, production data writes, commits or deployment. Live model adherence and actual image quality remain unverified. Restart the local application to load the new backend role and continuation when ready.
