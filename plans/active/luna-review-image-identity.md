# Luna review image identity

Status: bounded experiment complete; implementation is in progress under [LLM prompt review WP04](llm-prompt-review.md#wp04---integrate-dressing-and-assembly-review-attribution).

## Goal

Find why Luna sometimes describes or ranks a reference image as if it were the finished candidate. Produce an evidence-based plan to test or fix the problem, starting with Vess, Adult, Space, Sleepwear, FRONT.

## Scope and desired behavior

- Investigate Costume Dressing and Character Assembly reviews, including Draft and Final candidates and later slots.
- Inspect saved board reviews, submitted prompts, ordered image attachments, response mapping, and the AI_Proxy transport.
- Distinguish prompt ambiguity, attachment or result mapping errors, and context effects using saved evidence where available.
- Propose bounded experiments and Luna sized implementation packets with explicit acceptance checks. Implementation remains pending a separate request.
- Joe chose Dressing and Assembly on 2026-12-05. Narrative and Minor Character reviews are outside this investigation; shared code changes must preserve their existing behavior.
- A review must describe the finished image belonging to its candidate ID, including when board slots have gaps. References inform comparisons without acquiring candidate reviews or ranks.
- Preserve mixed Draft/Final comparison and fidelity to the current intended result. Include a historical source or selected FRONT comparison only when it serves an explicit visible comparison criterion. Review remains advisory to human selection and locking.
- Joe requires an entirely stand-alone prompt containing only information and images directly needed for the review. Every label, expected result and reference role must be defined in that request; assume the reviewer has no board, workflow, file, prior-chat or project context.
- Use separate label families: numbered outputs (`Image 1`, `Image 2`) and lettered references (`Reference A`, `Reference B`). Labels belong to the submitted set, independently of original board slot numbers.

## Findings

### Vess Dressing: confirmed reference substitution

[The reported board](https://zet.schonbok.net/?character=Vess&phase=Adult&universe_id=Space&costume=Sleepwear&page=character-asset-container&pipeline=costume-dressing&view=FRONT) has eight Final outputs. Candidate `508f31b6cb584d289811420fc8c361d9` occupies slot 8. Its actual image has a yellow top, lavender pants and tan moccasins, while its review describes a beige bandeau, briefs and bare feet. Those details match the Assembly reference.

The saved review is `5bb5b6654dc54f3dba39b5eb6abb6cdc`, and its queued job is `AI_d07ebd76f1504095980ba6deef83575c`, using `codex:gpt-6-luna`. The saved request has nine images and 8,141 prompt characters. The queued inventory and current files agree for all eight candidate hashes and the reference hash. The queued prompt equals the board's saved prompt, and the collected structured response equals the board's saved entries exactly.

| Meaning | Review attachment | Queue filename | Actual content |
| --- | --- | --- | --- |
| Slot 8 output | 8 | `image-007.png` | Yellow top, lavender pants, moccasins |
| Assembly reference | 9 | `image-008.png` | Beige fitment clothing, bare feet |

This rules out a candidate/reference swap when Zet staged this request and a later result reassignment when it saved or displayed the response. It does not prove what the provider internally attended to.

### Syn Assembly: confirmed mannequin misdescription

Syn, Adult, Space, Assembly FRONT provides a second case with mixed Draft/Final outputs and gaps in board slots. Candidate `295027c46bf14b5c94665bdd28cb4be6` is in slot 6 but is the fifth submitted output. Its actual image has a face and pink-lavender hair; the review describes a blank mannequin head.

Review `3f06c257cd364308813ea913ba00a880` has five candidate images followed by body and head references, for seven images total. All five candidate files match both the queued input inventory and the saved review hashes. Its queued prompt equals the saved prompt. The bad review again belongs to the last submitted output. Other saved Syn Assembly reviews contain similar mannequin language on their last submitted output, but those additional images were not individually verified and are corroborating leads only.

### Prompt ambiguity is real; its causal contribution is unmeasured

[review_images_with_luna](../../zet/services/local_image_ranking_service.py) sends finished outputs first and deduplicated evidence afterward. It maps one-based attachment numbers to candidate IDs and board slots in text. [AIJobService.submit_text](../../zet/services/ai_job_service.py) names queue image files from zero.

The Syn prompt also embeds generation instructions identifying the body as `Image 1` and the head as `Image 2`, including an instruction to use only those two images. In the review request those references are attachments 6 and 7, while attachments 1 and 2 are completed outputs. The render-input labels introduce another local numbering scheme. The Vess generation prompt has an implicit single supplied image rather than the same explicit two-image conflict.

The generation specification appears before the candidate mapping without a strong quotation boundary. Although the review opening correctly says only finished outputs should be ranked, the model must reconcile generation commands, local input numbers, global attachment numbers, board slot numbers and zero-based filenames. Explicit labels and clearer prompt boundaries are therefore fruitful experiments. The Vess case means an Assembly-only numbering fix would not address all observed failures.

### Accumulated conversation history is unlikely

The inspected [AI_Proxy worker](../../../AI_Proxy/file_proxy/ai_worker.py) starts a fresh `codex exec` with `--ephemeral` and no resume identifier. It appends `--image` arguments in request-list order. The registered `ai_codex` worker invokes that module. Review therefore does not intentionally carry previous boards or earlier reviews into a growing model conversation.

Confusion within one request remains plausible. Both reproduced cases combine several similar outputs with references immediately after the last output. The seven-image Syn case means exceeding eight images is not a sufficient explanation. Prompt character count alone does not establish vision token usage or context truncation; provider-side image handling and exact runtime CLI behavior remain unobserved.

### Ownership and current validation limits

- [CharacterAssetContainerService.luna_review](../../zet/services/character_asset_container_service.py) collects completed candidates in occupied-slot order, supplies the current compiled prompt and references, fences late results against candidate IDs and image hashes, and persists advice.
- [The shared ranking service](../../zet/services/local_image_ranking_service.py) owns attachment construction and the review prompt. Its other callers are Narrative and Minor Characters, so any behavioral change must be opt-in for these two container pipelines initially.
- [validate_ranking](../../zet/services/candidate_review_contract.py) requires every submitted candidate ID exactly once and nonempty review prose. It cannot verify that the prose describes the correct image.
- [The container controller](../../zet/web/static/character_asset_container.js) joins reviews by candidate ID rather than ranking-list position. The Vess incorrect description already exists in the collected response.
- The approved S2 scenario in [fast.spec.mjs](../../tests/e2e/fast.spec.mjs) covers Assembly-to-Dressing generation, source bindings and publication. It does not call Luna Review or measure visual attribution. Use disposable request captures and a bounded live replay for this gap, without adding permanent coverage.

## Proposed approach

**Make the review request minimal and self-contained, and test visual labels in the first round.** Use private copies of the two verified boards and the same Luna model. Preserve original prompts, ordered manifests and responses outside the model request for audit and replay. Do not regenerate images or rerun the production board review action.

### What Luna receives

1. A direct task: assess and rank only `Image 1` through `Image N`. Describe each output's visible content before judging it. Reference images never receive ranks or output assessments.
2. One compact attachment legend defining the numbered outputs and lettered references in their actual attachment order. Use only one positional binding; do not add board slots, generation-local image numbers or filename numbers as competing identifiers.
3. The complete relevant expectations for this review: requested visible orientation, identity and proportion preservation, required garments and footwear, and applicable framing, contact, material or style criteria. Derive these from the resolved current specification, rather than asking the reviewer to find or interpret a separate prompt.
4. A short, explicit role for each attached reference. For Dressing, identify which reference controls identity/proportions/framing, which controls costume design if present, and which visible clothing must not be copied. For Assembly, identify body/composition and face/hair sources, whether a mannequin head is to be ignored, and the purpose of any selected FRONT comparison. State reference applicability per output only when it differs.
5. A response schema using output labels, not internal candidate IDs. Require every output exactly once, with a concise assessment, in best-to-worst order.

The review brief replaces the raw generation prompt in the variant. Do not carry over render commands such as combining images, using only two images, or returning a new studio frame. Do not send UUIDs, original slot numbers, paths, hashes, queue filenames, job IDs, compiler metadata, seeds, render settings, batch history, repeated provenance, quality labels or internal role tokens. Keep the authoritative audit and ownership data in Zet outside the provider prompt and response schema. Draft/Final outputs are judged together on visible merit, so their quality labels are not needed by the reviewer.

Each attached reference must support a named criterion. Deduplicate identical evidence and express shared applicability once. Do not attach all historical inputs merely because they were saved. If a reference is unavailable, omit that image and its binding and state only the affected comparison that cannot be judged. Never refer to an absent attachment or expect the reviewer to know what an internal pipeline term means.

Build this brief deterministically from authoritative resolved requirements and reference roles, using existing compiler/source ownership. [CharacterContainerPromptService](../../zet/services/character_container_prompt_service.py) currently returns prompt text, ordered references and a source-map path, not a ready-made review brief. WP2 must trace the two compilers and their resolved sections before selecting requirements; do not assume an existing structured brief API, add an extra LLM summarization call, use a broad regex deletion, or silently drop unknown custom requirements to meet a length target. If a requirement cannot be resolved safely, identify the specific skipped judgment rather than inventing it. Include complete relevant criteria even when they require more text.

### Bind short labels in Zet

Keep a private bijection from each `Image N` label to its candidate ID and source hash. Number occupied outputs consecutively, so Syn's original slot 6 becomes `Image 5` without exposing slot 6 to Luna. Accept only the exact submitted output-label set; reject reference labels, unknown labels, missing labels and duplicates. Map the validated labels back to candidate IDs before the existing ranking validator and board persistence. Saved board entries and UI contracts remain compatible.

The candidate-ID mapping proves response ownership but still cannot prove visual attribution. Check the returned descriptions against visible details during the replay; a correct label echo alone is insufficient.

### Put the same labels on reviewer images

Test copies with a readable header outside the original artwork in the initial matrix. Output headers read `Image 1 - OUTPUT`; reference headers read `Reference A - COMPARISON ONLY`. Use the same labels in the prompt, on the image and in the response schema. Preserve the original image content without cropping, covering details or silently reducing its resolution. Inspect header readability and the effective artwork scale after provider image handling, since adding a header may itself affect resizing. Pillow is already used by Zet; no new dependency is proposed.

Compare the minimal text-only request with the same request plus visible headers to measure whether visual labels help. A contact sheet remains a secondary alternative because it can reduce face and garment detail. One-candidate visual assessments followed by text ranking remain a later fallback because they add calls and weaken direct visual comparison.

### Stand-alone wording example

The following is an illustrative one-output Assembly request, not the final full-board fixture. Its attachment legend defines all images it mentions, and all criteria are in the request itself:

```text
Assess Image 1. Reference A and Reference B are comparisons only; do not rank them.

Attachments, in order:
- Image 1: completed output to assess.
- Reference A: body source. Compare body proportions, stance, clothing and framing.
  Its blank mannequin head is not a required feature of Image 1.
- Reference B: head source. Compare face, hair, ears and visible identity.

Expected result: one full-length figure facing directly forward, with the body,
stance, clothing and framing of Reference A and the face and hair of Reference B.
The head must join naturally to the neck with believable scale and lighting.
Assess the face and hair actually visible in Image 1; do not attribute Reference A's
blank head to Image 1. Report uncertainty when a detail cannot be seen.

Return the ranking JSON with exactly one item labeled "Image 1". Its review must
describe Image 1's visible face, hair and body, then assess the requirements above.
```

The actual brief must add any other applicable resolved criteria. It must not insert the known desired visual description or previous wrong assessment as an answer hint. Human scoring notes remain outside the request.

## Experiment and acceptance

### Initial replay: twelve calls total

Run two fresh attempts for each cell. Keep model, effort, source artwork, quality mixture, attachment order and intended visual requirements fixed. The variants change how those requirements are stated; only the header arm changes the reviewer image container. Review identity rather than requiring an exact artistic ordering.

| Board | Original baseline | Minimal brief and separate label families | Same minimal brief plus visible headers |
| --- | --- | --- | --- |
| Vess Sleepwear FRONT, eight Final candidates | 2 calls | 2 calls | 2 calls |
| Syn Assembly FRONT, five mixed candidates in sparse slots | 2 calls | 2 calls | 2 calls |

Score every candidate against human-visible distinguishing details, especially outfit versus fitment clothing and real face versus mannequin head. Record wrong-image descriptions, uncertain descriptions, missing/duplicate output labels or baseline IDs, exact conversion back to candidate IDs, overall completion, elapsed time and available usage metadata. Do not use an LLM as the sole judge of attribution.

An arm is a promising pilot if all four calls in that arm describe the correct candidate images, both known false defects disappear, useful image-specific assessment remains, and at least one baseline replay reproduces a substitution. The brief must also pass a requirements audit: no missing relevant criterion, undefined reference, generation command or unnecessary internal identifier. If both arms pass, prefer the simpler arm unless visible labels show a concrete attribution benefit. If baseline does not reproduce, call the result inconclusive rather than claiming a measured improvement. An archived failure still supports further investigation, but two repeats cannot establish a production failure rate.

### Observed replay results

- All sixteen fresh calls completed through AI_Proxy and returned the expected output IDs or labels. Requests, responses, mapped entries, ordered image hashes and elapsed times are retained in ignored `test-results/luna-review-image-identity/`.
- Vess baseline reproduced a false beige outfit and bare feet assessment on slot 2 in one of two calls. Both text-only revised calls repeated that error for the visibly dressed slot 2 output. Both header calls correctly described its yellow and lavender costume. Vess slot 8 itself was correctly described in all replays.
- Syn Assembly did not reproduce the mannequin misdescription in either baseline call or any revised call. The candidate with the earlier mannequin description was described as having a real face and hair in the revised calls.
- No false beige outfit assessment occurred in the Vess header calls; no false mannequin assessment occurred in any Syn call. The header arm retained image-specific detail. Reversing output order did not move the observed Vess false description to a different candidate.
- This is a positive pilot signal for pairing distinct text labels with visible headers. Text-only wording alone was insufficient for Vess. Syn's baseline did not reproduce, and the sample covers only two boards; results do not establish a general improvement rate or confirm that headers caused the Syn result.
- The sixteen-call cap is reached. No further live calls are planned here. Keep header labeling as the recommended scoped implementation candidate, subject to review. Before rollout, verify header/artwork scale and prompt completeness, including a later-slot Draft case.

### Conditional diagnostics: up to four additional calls

- If the first round is inconclusive or still substitutes references, run one candidate-order permutation per board for baseline and the best revised arm, four calls total. Rebuild every mapping and keep internal IDs tied to their original artwork. This tests whether confusion follows position rather than a particular image. Keep the brief and reference roles consistent with the permuted attachments.
- Stop after sixteen calls total. Summarize the evidence and revisit the design if no variant meets the identity checks. Do not automatically escalate models, add per-candidate calls or expand the board sample.
- Even a successful small replay is pilot evidence. Keep subjective rank order separate from objective image attribution and include a later-slot Draft example in the disposable implementation check.

## Luna sized work packets

### WP1 - Preserve private replay evidence

- Dependencies: acceptance of this plan and an explicit request to start.
- Files/interfaces: a disposable harness and evidence under ignored `test-results/luna-review-image-identity/`; read the two named container records and their queued Jobs/StructuredResults records directly.
- Work: copy only the named cases, prompts, image bytes and manifests into a private replay workspace. Record candidate ID, original slot, quality, role, attachment position, file hash and source job. Store the known wrong descriptions as evidence, not grading instructions sent to Luna. Record CLI/proxy runtime version where available.
- Acceptance: the fixture can reconstruct both exact requests; copied hashes match the recorded inventories; no production board or creative file changes.
- Validation: disposable manifest/hash comparison; `git status --short` confirms only intended planning or implementation files.
- Status: complete. Fixture hashes matched source evidence; production board JSON hashes were unchanged after the calls.

### WP2 - Build and capture the minimal stand-alone requests

- Dependencies: WP1.
- Files/interfaces: disposable replay adapter first; proposed production owner is `zet/services/local_image_ranking_service.py`, with an explicit opt-in passed by `CharacterAssetContainerService.luna_review` for Dressing and Assembly. Trace `zet/services/character_container_prompt_service.py`, `Scripts/Run_Character_Assembly_Jobs.py` and `Scripts/Run_Costume_Dressing_Jobs.py` for resolved requirement ownership. A focused service helper may own brief preparation and reviewer image labels; do not place this behavior in the web layer.
- Work: establish the relevant requirement and reference-role inventory for both modes, construct the stand-alone brief with `Image N` and `Reference A` labels, and maintain a private label-to-candidate map. Build the label-based response schema and strict conversion back to existing entries. Prepare the image-header arm as well as the text-only arm. Capture both transport requests before submitting them.
- Acceptance: sparse slots cannot change attachment identity; no UUID, original slot, path, hash, filename or competing image-number scheme appears in the reviewer prompt/schema; every mentioned reference is attached and its comparison role is fully defined. Every retained image or fact serves a named criterion. All relevant resolved requirements survive; raw generation instructions and irrelevant audit data do not. Other callers retain their existing request format.
- Validation: disposable request/schema capture and a stand-alone completeness audit for both saved cases plus one late-slot Draft, missing evidence and a non-FRONT Assembly comparison. Exercise missing/duplicate/unknown/reference response labels and the exact conversion to candidate IDs. Check header readability and preservation of the original artwork. These are disposable checks, not permanent scenarios.
- Status: complete. Saved request captures for baseline and revised variants. Revised schemas require every output label exactly once and map labels back to candidate IDs. Reviewer prompts define references and criteria directly and omit paths, UUIDs, slots, queue names, raw generation commands and batch history.

### WP3 - Run the bounded replay and decide

- Dependencies: WP2.
- Files/interfaces: disposable harness, ordinary shared AI_Proxy submission/collection services and a private results directory. Use unique experiment ownership; do not invoke production `luna_review`, which persists advice on the live board.
- Work: execute the twelve-call initial matrix, score attribution and criteria completeness, then run only the conditional diagnostics needed, capped at sixteen calls. Keep all attempts, including failures. Reviewer image copies leave source images unchanged.
- Acceptance: report which hypothesis the evidence supports, whether the experiment is inconclusive, and the smallest variant worth adopting. Stop and return to planning if attribution remains unreliable.
- Validation: named identity checks for Vess and Syn; exact ID-set validation; request/order/hash inspection; verify original board files retain their pre-experiment hashes.
- Status: complete. Sixteen calls total: twelve initial and four reversed-order diagnostics. Results are above.

### WP4 - Integrate only a supported variant

- Dependencies: WP3 meets the pilot criterion and Joe explicitly requests implementation of the selected variant. Approval of experiments alone does not authorize this packet.
- Files/interfaces: `zet/services/local_image_ranking_service.py`, `zet/services/character_asset_container_service.py`; focused brief/label helpers in `zet/services` as needed. Extend `zet/services/character_container_prompt_service.py` only where the verified resolved-section contract requires it; keep generation prompt bytes and compiler behavior unchanged. Reuse existing Pillow capabilities rather than introducing a new library or expanding the general image-sheet API without need.
- Work: integrate the measured minimal brief and selected labeling variant behind the scoped option, including strict output-label validation and conversion to candidate IDs. Keep saved prompts/reviews readable, original image hashes authoritative, board response shape compatible, temporary artifact lifetime explicit, and retries tied to frozen evidence. Persist the private label manifest with review evidence for later diagnosis without sending it to Luna. Add no queue-wide prompt rewriting or new workflow calls.
- Acceptance: future Dressing/Assembly review requests use the selected binding; Narrative and Minor Character request capture is unchanged; selection, locks and publication remain independent of advice.
- Validation: repeat disposable transport and completed-image checks from WP2 against the production function. Run `npm.cmd run test:e2e -- fast.spec.mjs --grep character-to-costume`; run `git diff --check` and review the final diff.
- Status: in progress under the approved LLM prompt review plan. Current implementation adds scoped output/reference aliases, temporary visible labels, compiler-selected review requirements and deterministic response mapping. The E1 and Character board-safety scenarios passed as part of the 20-scenario approved baseline. A synthetic capture verified mapping and header readability; disposable replay against saved Vess/Syn cases, a later-slot Draft and real-image scale inspection remain. The sixteen-call experiment is not being repeated.

### WP5 - Record behavior and validation

- Dependencies: WP3 for experiment findings; WP4 if a fix is adopted.
- Files/interfaces: this plan, `Docs/COMPONENTS/LOCAL_CHARACTERS.md`; `Docs/CODE_MAP.md` if attachment responsibilities change. Update `Docs/COMPONENTS/AI_JOBS.md` only if a transport contract actually changes. A larger review-architecture change would need a separate design decision.
- Work: document measured results, retained limitations and selected behavior without inventing a proven failure rate. Keep findings in this plan if no implementation follows. Archive the plan only after its accepted goal is complete.
- Acceptance: readers can distinguish inspected evidence, actual live results, proposed work and unverified hypotheses.
- Validation: relative-link check, documentation diff review and `git diff --check`.
- Status: in progress with the parent LLM prompt review plan. Its WP18 packet owns the final documentation reconciliation; this investigation remains the evidence record and does not duplicate implementation work.

## Constraints

- The original experiment was read-only. The parent LLM prompt review plan now authorizes the bounded implementation packet; do not modify saved creative data, selections, locks or board reviews.
- Run investigation with one agent, following repository instructions.
- Any later live experiment must use AI_Proxy and preserve original evidence. Permanent tests or coverage expansion require Joe's approval; disposable checks are allowed.
- No new dependencies, model-default changes, permanent test additions, replacement of existing saved reviews, image regeneration or external publication is authorized. The implementation changes only future review request preparation.
- Preserve universe isolation, captured input order, candidate ownership, image availability checks, late-result fencing, locked-image integrity and exact production prompts. Reviewer-only labels never replace production images or governing masters.

## Remaining uncertainty

- Joe accepted the plan on 2026-12-05. The approved sixteen-call replay is complete; the parent LLM prompt review plan authorizes the bounded production integration.
- A later-slot Draft was not tested. Include it in a scoped implementation check before rollout.
- Syn's Assembly error was not reproduced. Whether labels help on other characters, views, candidate counts, qualities or scales is unmeasured.
- Production implementation has started under the parent LLM prompt review plan; future model adherence and header readability remain unverified.

## Validation observed during planning

- Read the two production container JSON files directly, avoiding service methods that can recover or save state. Viewed Vess slot 8 and its Assembly reference, and Syn's affected Assembly output. Temporary thumbnails were created only for inspection.
- Vess: all eight candidate hashes match queued inventory and saved review; the reference hash matches queue attachment 9; saved/queued prompts match; all eight collected response entries match saved board entries exactly.
- Syn FRONT: all five candidate hashes match queued inventory and saved review; saved/queued prompts match; the affected last submitted output is slot 6, not attachment 6.
- Inspected request construction, queue naming, worker invocation, candidate-ID validation and browser result joining. These checks found no staging or result-assignment defect in the verified cases.
- The public web fetch could not access the LAN dashboard URL. Local authoritative saved evidence supplied the investigation; no dashboard mutation was attempted.
- The accepted experiment submitted sixteen fresh Luna inference requests through Zet's shared AI_Proxy queue. It did not run an application test suite or render images.
- Original Vess Dressing and Syn Assembly container JSON hashes were rechecked after all calls and remained unchanged. No production review, selection, lock or creative image was modified.
- Only this plan is changed in the repository. Local-link validation passed with zero broken links; whitespace checks found no trailing whitespace. `git diff --check` passed. The untracked-plan `git diff --no-index --check -- NUL plans/active/luna-review-image-identity.md` reported no whitespace errors; its exit code 1 indicates the new-file difference. Git also reported its normal LF-to-CRLF conversion notice.

## Progress and decisions

- 2026-12-05: Joe limited the investigation to Dressing and Assembly.
- 2026-12-05: Confirmed wrong-image descriptions in Vess Dressing and Syn Assembly using saved evidence, current image hashes and visual inspection. An attribution/binding experiment is justified; accumulated conversation history is not the leading explanation.
- 2026-12-05: Joe required aggressive removal of irrelevant prompt data and fully stand-alone instructions, and proposed separate numbered-output and lettered-reference labels. Revised the design to remove raw generation commands and internal identifiers from the reviewer request, translate output labels back to candidate IDs in Zet, and test visible image labels immediately. The first round is now twelve calls; the total cap remains sixteen.
- 2026-12-05: Joe accepted the revised plan as a whole.
- 2026-12-05: The sixteen-call replay completed. Visible headers plus distinct labels performed best on the observed Vess attribution error; text-only wording repeated a reference substitution for another Vess candidate. Syn's original error did not recur. WP4 production integration remains conditional on Joe's separate request.
