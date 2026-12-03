# Costume Wizard Ollama reliability

Make Costume Wizard interviews produce concise, valid costume facts when supplied multiple references. Use Vess's Sleepwear failures to guide repairs and advise Joe whether Ollama output limits need adjustment.

## In scope

- Repair the Upper body response failures and Equipment response contract, including empty equipment and footwear ownership.
- Preserve reference order, captions, operator direction, saved evidence, session revisions, and explicit retries through AI_Proxy.
- Explain known output truncation accurately in the shared result path.
- Assess task output budgets using recorded token counts and a bounded live replay after implementation, as Joe requested.
- Implement only after Joe accepts the plan and asks to proceed. Each packet below is Luna sized; packet boundaries are progress checkpoints.

## Evidence and output limit advice

The supplied job IDs belong to Vess in the Space universe. Both drafts supplied the same two reference images in the same order to `ollama:Zet-Image-2:latest`.

| Task | Recorded result | Generated tokens |
| --- | --- | --- |
| Overview | Completed | 54 and 57 |
| Lower body and footwear | Completed | 58 and 62 |
| Upper body, AI_9459fcb9b50e70a1f4701f18706f65fb | HTTP 500; underlying server detail unavailable | Unknown |
| Upper body, AI_563fb931a29b599b93020fbd79de64ab | Unfinished JSON; done_reason=length | 12,288 |
| Upper body retry, AI_c6215a4d9904c2e02dc218da303619d2 | Unfinished JSON; done_reason=length | 12,288 |
| Equipment, AI_9ac31294f7436f3344702ad34d6cc824 | JSON string array accepted by transport; item labels rejected by domain validation | 21 |

The observed 12,288-token output limit is ample for these short section interviews. Reaching it twice for Upper body suggests excessive generation or model instability. The retained evidence does not establish the generated text's exact failure pattern. Increasing the limit has no demonstrated benefit for these failures.

Keep advice scoped to these interviews. Full template revisions, private test reviews, and unrelated Ollama tasks have different output needs. Do not lower a shared model limit based on this small sample. Evaluate any smaller task override only after correcting prompts and checking complete responses; hitting a smaller cap alone does not establish a repair.

Output allowance and context capacity are separate settings. Ollama documents `num_predict` as the generation ceiling and `num_ctx` as the context window. The receipt's 65,536 context length is not a 65,536-token answer allowance. See the [Ollama parameter reference](https://docs.ollama.com/modelfile#valid-parameters-and-values).

The proposed starting point is `num_predict=2048`, `temperature=0`, and `think=false` for new section interviews only. This is a containment budget with substantial room over the recorded successful answers, pending live validation. Keep shared model settings and larger wizard operations unchanged. If the replay produces useful, non-repeating output that legitimately needs more room, report the evidence and recommend an increase; do not silently raise the global limit. If it produces repetition or meaningless padding, changing the ceiling does not solve the generation defect.

Ollama recommends including the response schema in the prompt as well as the format field and lowering temperature for more consistent structured output. Use those controls through the existing request options. See [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

## Proposed repair areas

- Tighten section instructions and the response contract. Use an explicit empty-object example containing an empty facts array for absent equipment, exclude footwear from Equipment, keep reference roles clear, and bound the expected prose. Exact limits remain an engineering proposal pending inspection and validation.
- Trace the current request options and effective limit before proposing task settings. Evaluate concise generation controls for new section requests while preserving already published requests and broader tasks.
- Recognize truncation from runtime metadata across JSON error wordings. Preserve the actual distinction between provider errors, JSON failures, and domain validation failures.
- Use the approved Costume Wizard E2E scenario and disposable checks. Permanent tests, unrelated workflow changes, model replacement, and global output-limit changes require separate authorization.

## Current implementation and affected documentation

- `CostumeWizardService._section_job` sends all source images in order for each enabled interview. `section_prompt` supplies their captions. Retain this path; a per-image extraction pipeline would add calls and is not justified by current evidence.
- The section schema requires a facts array of strings but has no size bounds. The prompt lists upper-body attributes without showing a concrete response. Equipment prefixes are enforced later by `normalize_lines`.
- `_ask` uses the session's saved model, following the model-selection change now committed in `1bfc2f12`. `AIJobService.submit_text` already accepts native request options; AI_Proxy's Ollama worker forwards temperature and num_predict and supplies think=false by default. No provider integration or dependency is needed.
- `AIJobService._decode_structured_output` recognizes output truncation when it parses a payload. The durable failed-receipt path only recognizes one JSON error wording; the ready-answer failure path reports the raw error. `AIJobCoordinator._structured` also parses directly instead of using the shared decoder. Its failed-result cache can preserve the original unhelpful error.
- Update the Costume Wizard guide and the owning Costume Wizard section of Local Characters for behavior and retry guidance. Update AI Jobs for the shared diagnostic contract and Pipeline LLM Requirements for section attachments/output allowances. Its category prose still describes the older one-image observation path although the role table lists the active ordered references. Update Testing with observed results. Architecture, data model, code map and ADR changes are not expected because ownership and storage formats remain stable; revisit only if implementation changes that conclusion.

## Proposed behavior

For Vess's two saved references, Upper body should return a short JSON object describing the top and relevant waist facts. Equipment should return `{"facts":[]}` when no supported equipment exists. Slippers and other shoes belong to Lower body and footwear.

Treat captions as labels for the ordered attachments and combine their relevant evidence into one costume. Preserve explicit summary/revision instructions over incidental reference styling. Omit unseen attributes instead of filling every named category. Keep an optional private render distinct from source references during refinement.

Keep the existing facts-array response and saved section text format. Constrain newly requested AI prose without adding limits to Joe's manual edits or retroactively invalidating saved text. Invalid AI responses remain actionable section errors; do not repair malformed strings by guessing their intended facts, accept truncated JSON, or convert arbitrary invalid equipment into an empty section.

## Implementation packets

### WP1 - Make section responses concise and unambiguous

- Dependencies: whole-plan acceptance and authorization to implement.
- Files/interfaces: `zet/services/costume_wizard_sections.py`; schema construction and AI response validation in `zet/services/costume_wizard_service.py`.
- Work: centralize the section response contract with its prompt owner. Add a compact valid example and the exact empty-equipment example. Exclude footwear and ordinary garments from Equipment. State attachment numbering, relevant caption scope, explicit operator precedence, and omission of unseen attributes. Request at most 3 overview facts and 12 facts in a detailed section, each at most 240 characters. Put supported bounds in the schema and validate the same limits for newly requested AI output in the wizard, since the proxy does not enforce string maxLength. Preserve required labels and current public response shape. Leave manual edit validation unchanged.
- Acceptance: valid facts normalize to existing bullets; absent equipment becomes an empty READY section; footwear stays out of Equipment; malformed labels and oversized AI responses produce clear section errors. Current text, unrelated facts, revision directions and saved model remain available after a failure. One-reference requests and optional render feedback keep their existing roles and order.
- Validation: disposable checks invoking the real prompt/schema/AI normalization helpers with the saved Equipment response, empty facts, normal upper facts, size failures, and refinement context. Capture generated requests without inference. Run `git diff --check`. Use a verified Python 3 interpreter with `-B`; do not add permanent tests.
- Status: complete; offline validation passed.

### WP2 - Apply a budget only to Ollama section interviews

- Dependencies: WP1.
- Files/interfaces: `CostumeWizardService._ask` and `_section_job` in `zet/services/costume_wizard_service.py`; reuse `AIJobService.generate_json` and `submit_text` options unchanged.
- Work: pass `num_predict=2048`, `temperature=0`, and `think=false` only for Ollama section interviews and refinements. Keep Codex requests and the legacy synthesis/evidence/private-render-review operations on their existing policies. Freeze options in the new request as today. Preserve the selected session model; do not create an extra model picker, global setting, or new option transport.
- Acceptance: captured native requests contain the expected settings for sections and preserve ordered image bytes, captions, guidance and ownership. Other task types receive no new output ceiling. Published requests remain immutable; changed prompts or schemas are used only for fresh work or explicit retry. Do not deploy changes while affected wizard continuations are active.
- Validation: disposable request capture through the actual wizard-to-AIJobService boundary, covering Ollama sections, Codex, and one non-section call. Confirm no inference and no real queue publication in offline checks. Run `git diff --check`.
- Status: complete; offline validation passed.

### WP3 - Report truncation consistently through collection and replay

- Dependencies: none after authorization; integrate before WP4.
- Files/interfaces: `zet/services/ai_job_service.py` and `zet/services/ai_job_coordinator.py`.
- Work: reuse one output-limit formatter/decoder for malformed structured payloads and explicit length-stop failures. Apply it to ready failed answers, durable failed receipts, coordinator collection, and newly written structured error caches. Use runtime/ollama_runtime metadata as available and retain token counts. Preserve original messages for HTTP failures and failures without truncation evidence. Do not treat valid JSON as failed solely because the worker reports a length stop. Do not rewrite historical receipts, cached failures, or session errors on read.
- Acceptance: the recorded Unterminated string and other JSON error wordings with done_reason=length report output-limit truncation and token count. HTTP 500 remains a provider failure. Foreground collection, background collection and continuation replay of a newly cached failure agree, and collection never queues another model execution.
- Validation: disposable isolated checks using the actual recorded runtime and representative malformed payloads, failed manifests, receipts, and newly generated error caches. Cover valid JSON and HTTP 500 controls. Run `npm.cmd run test:e2e -- workflow-costume-wizard.spec.mjs` and `npm.cmd run test:e2e -- fast.spec.mjs --grep "unified AI queue"` for the approved Costume Wizard and shared queue scenarios. Run `git diff --check`.
- Status: complete; offline validation passed.

### WP4 - Run the approved bounded replay and report model behavior

- Dependencies: WP1-WP3 and their offline checks pass; implementation has been authorized. Joe has approved including this replay in acceptance.
- Files/interfaces: disposable harness outside tracked source; existing Zet AI-job publication, collection and schema/domain validation services; the running AI_Proxy; a local evidence artifact linked from this plan.
- Work: read the saved Vess sessions `b4cdc40bc2a64e6ca6676d4a56681bc5` and `2638d4abdaa14fe6b0d061d96e8a1426` and their two references. Verify recorded hashes. Submit Upper body and Equipment once for each saved summary/caption set, at most four new jobs, sequentially, through Zet and AI_Proxy. Use the failing model `ollama:Zet-Image-2:latest` explicitly even if the session's selected model has since changed. Set distinct diagnostic ownership so answers cannot apply to the wizard session. Do not invoke session mutation, acceptance, rendering, or publication methods.
- Bounds: use existing proxy execution timeout and recovery policy; add no harness retries or extra model sweeps. Record any provider retry performed by the proxy, since four jobs does not guarantee four backend invocations. If shared work prevents admission, defer the replay and report the blocker. Track submitted work to settlement or report a pending job explicitly; a caller timeout alone is not terminal failure. Stop submitting remaining cases after a repeated truncation or HTTP failure and retain evidence.
- Evidence: keep request/job IDs, exact effective model and digest, prompts/schema/options, image order/hashes, returned text when retained, facts and normalization result, done_reason, generated tokens and duration. Compare the relevant saved session/template bytes before and after to establish that the creative draft was unchanged. Preserve diagnostic records under normal retention; no queue cleanup sweep.
- Acceptance: both summaries produce usable Upper body facts without runaway output, and both Equipment responses pass the domain contract without footwear or placeholder None entries. Review facts against the two images and explicit operator summary, including the slippers direction in the earlier draft. Record whether the 2,048-token budget leaves adequate headroom. Offline success alone cannot satisfy this packet.
- Failure handling: if HTTP 500 recurs, retain available proxy/backend detail and report the provider issue as unresolved. Do not claim a prompt fix resolved it, silently switch models, increase global limits, or expand into a proxy/backend refactor. Any newly identified fix outside these packets requires a scoped plan update before implementation.
- Validation: run the disposable harness command recorded at execution time through a verified Python 3 environment. Verify no changes to the saved draft/template. Do not invoke the unrelated live Narrative scenario.
- Status: complete; four live diagnostic jobs passed schema/domain validation with normal stops.

### WP5 - Record results and finish affected knowledge

- Dependencies: WP1-WP4.
- Files: this plan; `Docs/COSTUME_WIZARD_GUIDE.md`; Costume Wizard section of `Docs/COMPONENTS/LOCAL_CHARACTERS.md`; `Docs/COMPONENTS/AI_JOBS.md`; `Docs/PIPELINE_LLM_REQUIREMENTS.md`; relevant results entry in `Docs/Testing.md`.
- Work: document section budgets, empty equipment, footwear ownership and retry behavior. Reconcile the stale category prose about attachment count. Record exact offline commands and live outcomes, separate inference facts from hypotheses, and give Joe a final output-limit recommendation. Review the final diff for unrelated edits. Archive the plan only after acceptance checks pass and required work is complete.
- Acceptance: docs match the implementation and observed live result. The report names any unresolved HTTP/model issue and any unverified larger task budget. No permanent scenarios, dependencies, model aliases or creative records were added or changed by this work.
- Validation: `git diff --check`; check affected relative documentation links; review `git diff --stat` and the final diff. Re-run tests only if subsequent edits affect behavior or invalidate earlier results.
- Status: complete; live results and limits recorded, final diff reviewed.

## Open questions

Joe accepted the plan and authorized implementation. No product questions remain. WP4 established representative live response validity and ample output headroom.

## Constraints and related work

- Work with one agent, following Joe's repository instructions.
- Joe authorized implementation and the bounded replay. Saved creative draft edits remain outside scope.
- Preserve other Costume Wizard work. Model selection has now landed in `1bfc2f12`; use that saved-model contract. At the latest inspection, this brief was the only untracked/modified repository file.
- Follow [the plan convention](../README.md), [Costume Wizard guide](../../Docs/COSTUME_WIZARD_GUIDE.md), [AI job ownership](../../Docs/COMPONENTS/AI_JOBS.md), and [testing policy](../../Docs/Testing.md).

## Validation observed

The preceding read-only investigation reproduced the saved Equipment validation error in a disposable Python check and confirmed empty equipment is accepted. Saved receipts establish both output-limit failures. No live inference was run for this investigation. The HTTP 500 cause remains unresolved.

Planning inspected the current service, prompt helper, native options path, coordinator/cache behavior, existing Costume Wizard E2E scenario, npm forwarding script and documentation owners. `git diff --check` passed after the initial brief. No application code or tests were changed or run during planning.

## Decisions and review

- 2026-12-03: Joe chose a bounded live replay after implementation. WP4 defines its scope and creative-data boundary.
- Planning uses one agent under Joe's working agreements.
- 2026-12-03: Joe authorized the complete repair plan. WP1-WP3 implemented; offline checks passed. WP4 blocked before any job submission by the existing issue-worker production-config guard. WP5 documentation records this limitation; the plan remains active.

## Implementation validation

- Costume Wizard E2E: passed, 21.4 seconds. Unified AI queue E2E: passed, 13.1 seconds. Commands are recorded in Docs/Testing.md.
- Disposable contract, truncation and wizard request options checks passed using `.venv/Scripts/python.exe -B` and a temporary script.
- Live command: `.venv/Scripts/python.exe -B $env:TEMP/zet_wizard_live.py`. It failed at ConfigService.load with the issue-worker production-config guard. No jobs were submitted. Do not disable the guard to complete validation.
- Required next action: run WP4 from an authorized local runtime, record the live results and then complete WP5. The original HTTP 500 and live effectiveness of the new prompt remain unverified.

- Follow-up: discovered the documented `ConfigService.load(..., worker_render_root=...)` opt-in in Docs/DEVELOPMENT.md. It preserves the worker guard and confines creative paths to test-results while retaining AI_Proxy transport. The corrected harness submitted its first diagnostic job. The earlier claim that an ordinary local runtime was required was too broad.

## Final results

The documented worker_render_root opt-in enabled the replay without disabling the worker guard. Four jobs completed through AI_Proxy on Zet-Image-2:latest (digest 368c31ce3edf32491acce32e7b7b11f38ee8bdbf961c1b77f16be62c84947aea):

| Case | Job | Tokens | Stop |
| --- | --- | --- | --- |
| b4cdc40b upper | AI_3c18414c81dd4773928820ffe597f3ad | 34 | stop |
| b4cdc40b equipment | AI_fbabb9cd7d814b03878f5cf513ccd368 | 6 | stop |
| 2638d4ab upper | AI_6a019a5da0ab419c9f04c2161e4f705b | 55 | stop |
| 2638d4ab equipment | AI_3a40319bfe544889a22debeb0d24141b | 6 | stop |

Evidence: [live request/result records](../../test-results/costume-wizard-live-20261203/results.json). Inputs were copied into that private directory. The harness confirmed all protected saved session/template hashes unchanged. No render, draft edit or acceptance action ran. All four jobs settled; no harness retries were needed.

The 2,048-token section allowance has ample headroom for this representative case. Keep shared model limits unchanged. The original HTTP 500 did not recur; its original cause remains unknown. One output says Fleece material without a clear garment scope, so factual review remains necessary before applying the suggested prose.

WP1-WP5 are complete. The earlier blocked notes above record the initial attempt and are superseded by these observed results. The final checks include both approved E2E scenarios, disposable transport/contract checks, and git diff --check.
