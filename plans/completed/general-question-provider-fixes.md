# General Question provider fixes

Make General Question work with Codex and local models on Test. Fix the missing LLM purpose and make the AI_Proxy HTTP connection usable and discoverable through Zet.

Related issue: [Zet #175](https://github.com/Joebok/Zet/issues/175). Existing implementation: [PR #176](https://github.com/Joebok/Zet/pull/176).

## In scope

- Fix the Codex request rejected with `Unknown LLM role: None. Register the request's purpose before publication.`
- Fix local chat failing with `Configure AIProxy.HttpBaseURL to use local chat models.` Include how an operator finds and sets this value.
- Preserve the agreed single conversation until Clear chat, visible context limit, and guardrails for short conversations on local models.
- Investigate existing configuration ownership, saving, deployment propagation, and AI_Proxy HTTP support before selecting the design.

## Current evidence

- `GeneralChatService._run` calls `AIJobService.submit_text` without `role`. Zet's `FileProxyClient` invokes `llm_skill_service.compose_request`, which rejects the missing role before publication. This error does not require an AI_Proxy change.
- `ConfigService` reads and validates `AIProxy.HttpBaseURL`, defaulting to an empty string. `AIProxyHttpService.chat` raises the reported local-model error when it is empty.
- Whether the Config page exposes and saves the value, and how Test retains it across deployments, still need investigation. The current AI_Proxy listener's availability is unverified.

## Verified findings

- Config's existing pipeline-controls endpoint owns settings display and save. `AutomationSettings`, `PipelineControlService.automation_settings`, `_automation_settings_from_payload`, and `save_automation_settings` omit the HTTP address. The HTML and JavaScript omit it too.
- `PipelineControlService._update_config_values` prepares a temporary TOML file, validates it with `ConfigService.load`, backs up the previous file, and replaces it. Extend this path instead of creating another settings writer or URL validation policy.
- Saving calls `_reload_app` in `zet/web/app.py`, which constructs fresh `ZetApp` objects. `GeneralChatService.__init__` treats saved active turns as interrupted. A settings save must therefore preserve an existing in-flight chat service and its completion handling.
- Test stages each release from `Zet_Runtime_Test/config.test.toml`; Config currently edits the active release's `config.runtime.toml`. A saved HTTP address would otherwise disappear on the next Test deploy.
- On 2026-12-08, a read-only GET to `http://127.0.0.1:11433/_proxy/status` succeeded. Process arguments and status identify the shared `D:/Zet/AI_Queue` proxy used by Test. Test's source config has `[AIProxy]` and `SubscriberId = "zet_test"`, with no `HttpBaseURL` entry.
- AI_Proxy already queues `/api/chat`. No AI_Proxy source or shared service configuration change is indicated. Real chat inference has not been exercised during planning.

## Desired behavior and architecture

**Editable connection setting.** Joe chose an editable Config field. Label it `AI_Proxy HTTP address`, load the effective value, include it in the existing save and unsaved-change flow, and persist it as `[AIProxy].HttpBaseURL`. Explain that this is the proxy listener, with an example such as `http://127.0.0.1:11433`, rather than the direct Ollama endpoint.

**Validated optional address.** Reuse ConfigService's HTTP(S) origin rules: reject credentials, paths, query strings, and fragments. Keep empty valid so Codex-only setups can save Config. Invalid input must preserve the previous file and effective configuration. An unreachable listener must not prevent saving a valid address.

**Clear local setup guidance.** When a local model is selected with no configured address, show an actionable message linking to Config and prevent Send and Retry before adding a queued turn or staging attachments. Codex remains usable. Expose configuration state through the existing General Chat service/detail API; avoid a second browser-owned configuration source. Distinguish a missing address from a connection failure, with no automatic replay of an ambiguous HTTP request.

**Registered Codex purpose.** Add a skill-free `general_chat` role to Zet's existing role inventory, supporting text and optional images and both providers. Pass it explicitly in the queued Codex request. Preserve the current explicit chat model selection and frozen instructions; do not apply image-prompt authoring guidance or repurpose another workflow's role.

**Immediate application and chat continuity.** After Save, newly submitted local requests use the new address without restarting Zet. A request already executing retains its captured configuration and can save its reply. Reuse the existing service lifetime and rebind patterns when refreshing Config, preserving universe isolation, Clear generation fencing, and the single-active-turn rule.

**Persistence across Test updates.** Preserve the effective HTTP address from the identified active Test release when staging the next release, including an explicitly empty value. Merge only this setting into the new runtime config; retain Test's source configuration for subscriber identity, roots, and other deployment policy. Use the existing guarded Test identity checks and TOML setter; when no active release exists, use `config.test.toml`. Inspect the production updater to ensure its existing active-config carry-forward preserves this value, without changing unrelated deployment settings.

The expected flow is: Config address -> validated saved TOML -> refreshed application configuration -> local chat via AI_Proxy `/api/chat`. Codex chat goes through the existing file queue with `llm_role = "general_chat"`.

## Impact and documentation

- Backend owners: `zet/services/llm_role_service.py`, `general_chat_service.py`, `config_service.py`, `pipeline_control_service.py`, and the existing HTTP transport service.
- Presentation: `zet/web/app.py`, `pipeline_controls_router.py`, `general_chat_router.py`, `templates/index.html`, `static/zet.js`, and `static/general_chat_ui.js` as needed.
- Deployment: `zet/scripts/manage_test_release.py`; inspect `deploy_release.py` and `update_release.py` for preservation and rollback contracts.
- Knowledge owners: `Docs/COMPONENTS/AI_JOBS.md`, `Docs/COMPONENTS/LLM_ROLES.md`, `Docs/PIPELINE_LLM_REQUIREMENTS.md`, and `Docs/DEVELOPMENT.md`. Update the code map only if significant ownership or entry points change.
- Existing stored conversations and configuration stay readable; no creative-data migration or new dependency is needed.

## Implementation packets

### WP1: Register General Question requests

- Dependencies: none.
- Files: `llm_role_service.py`, `general_chat_service.py`, and role documentation.
- Work: register `general_chat`, pass the role on Codex submission, and preserve explicit model choice and optional image capability checks.
- Acceptance: real Zet request preparation reaches publication with the registered role and skill-free guidance; retry of a previously failed question creates a valid fresh request.
- Validation: disposable isolated Python 3 check using the actual queue staging/publication code and a private queue, with no provider execution. Inspect the manifest and instruction provenance; run `git diff --check`.
- Status: complete.

### WP2: Edit and apply the HTTP address through Config

- Dependencies: none; WP1 role metadata may appear in the same Config response.
- Files: `config_service.py`, `pipeline_control_service.py`, `web/app.py`, `templates/index.html`, `static/zet.js`; reuse the existing pipeline-controls router.
- Work: round-trip the address in AutomationSettings, default omitted fields to their existing values, reuse server validation and atomic persistence, and connect display, dirty tracking, save acknowledgement, and reload. Preserve active GeneralChatService instances across a same-universe settings refresh and rebind their application configuration safely.
- Acceptance: valid values save, reload, and affect the next request; blank remains valid; malformed values leave config unchanged. A save in one universe neither fails a pending reply nor loses another cached universe's chat state.
- Validation: disposable fixture API/browser check for field visibility, save/reload, invalid input, omitted-field compatibility, and pending-chat continuity; `node --check zet/web/static/zet.js` and `git diff --check`.
- Status: complete.

### WP3: Explain and enforce local chat setup

- Dependencies: WP2.
- Files: `general_chat_service.py`, `general_chat_router.py`, `ai_proxy_http_service.py`, `static/general_chat_ui.js`.
- Work: expose whether the address is configured; show the Config action for missing setup; enforce the same prerequisite on Send and Retry before durable queue/attachment changes. Preserve entered text and the short-conversation limits. Show connection failures clearly without periodic health polling or automatic retries.
- Acceptance: an unconfigured local model cannot create a pending question; configuring the address enables the next send; Codex remains available. Prepared local replies and follow-ups retain context and existing admission limits.
- Validation: disposable fixture browser/service checks with a fake local HTTP transport for missing setup, recovery after Save, connection failure, follow-up history, and existing context guardrails; `node --check zet/web/static/general_chat_ui.js` and `git diff --check`.
- Status: complete.

### WP4: Retain the setting during Test deployment and finish validation

- Dependencies: WP1-WP3.
- Files: `zet/scripts/manage_test_release.py`, affected documentation, and this plan.
- Work: carry forward only the saved HTTP address from the verified active Test config into staged candidates. Preserve deliberate clearing, first-deploy fallback, identity checks, and rollback. Update documentation with observed behavior and setup steps.
- Acceptance: an offline staging simulation retains the saved value across releases, retains a deliberate empty value, and leaves Test subscriber, queue/library roots, and rollback files unchanged. Production's existing active-config path is verified for this setting.
- Validation: disposable staging/config simulation using temporary files and mocked deployment/process operations; run `npm.cmd run test:e2e` for the 20 approved scenarios and `git diff --check`. Review the complete diff. Record the exact tested revision before handoff.
- Status: complete.

## Validation boundaries and rollout

The maintained suite checks surrounding authoring, queue, and Universe settings behavior. It does not establish every General Chat HTTP and pending-save contract; disposable role, URL carry-forward, syntax, and API checks supplement that baseline without adding permanent scenarios.

Test deployment and actual Codex/local-model prompts remain rollout actions with recorded authorization and outcomes. Live acceptance should exercise a short question, one follow-up, an image-capable model, limit guidance, and Clear chat for each provider as relevant. Do not claim live inference success from prepared replies or a healthy listener.

## Open questions

No product questions remain. Listener health is verified; live model execution remains unverified and awaits Test acceptance.

## Progress and decisions

- 2026-12-08: Joe chose an editable Config field.
- 2026-12-08: Read-only research confirmed both causes, the existing queued HTTP listener, the settings reload lifetime hazard, and the Test deployment configuration gap.
- 2026-12-08: Implementation started after Joe's “Go go go” approval. The registered role, editable Config address, safe application refresh, local setup guidance, Test address carry-forward, and owning documentation are implemented. The 20 approved E2E scenarios and focused disposable checks passed. No Test deployment or live inference was run.
- 2026-12-08: Final refresh review found that replacement app construction could mark a pending turn failed before service reuse. App refresh now skips that startup-only recovery; normal process startup retains it. The approved 20-scenario E2E baseline passed again after this correction.

## Planning constraints

- Test deployment and live inference remain subject to explicit rollout authorization.
- Use one agent. Keep AI_Proxy calls behind Zet's shared services. Changes to AI_Proxy's shared service configuration require explicit discussion.
- Use existing approved validation. Permanent test additions or expanded scenarios require Joe's approval.
