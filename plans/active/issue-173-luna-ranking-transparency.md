# Luna ranking and transparency

Status: active - plan ready for review; implementation not started
Related issue: [Zet #173](https://github.com/Joebok/Zet/issues/173)
Planning baseline: `119d813b81e38efe3fb8ac9a4c18de2085a56c0c`, 2026-12-08
Branch: `codex/issue-173-luna-transparency`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-173/Zet`

## Goal

Make Luna Candidate Board reviews judge the visible image rather than RGB colors
hidden beneath transparent pixels. Address the shared review path across Character,
Narrative, and Minor Character workspaces, preserving useful criticism of actual
opaque backgrounds and visible edge defects. Explain whether review uses thumbnails
or originals and verify the reported Vess example.

This is a planning-only handoff. Joe's approval is required before implementation.
No rendering changes, image rewriting, automatic reranking of saved boards, UI
thumbnail redesign, AI_Proxy changes, dependencies, or permanent tests are proposed.

## Current behavior and evidence

- `zet/services/local_image_ranking_service.py::review_images_with_luna` owns
  on-demand board ranking. Character containers, Narrative generation, and Minor
  Character review call it with candidate image paths. Finished outputs come first,
  followed by hash-checked, deduplicated evidence. Current prompts govern review;
  captured render inputs remain historical comparison evidence.
- Head Edit, Body Reference, Narrative, and Minor Character review attach original
  images. They do not use `ImageThumbnailService` or dashboard thumbnail URLs.
  Character Assembly and Dressing set `visible_labels=True`: the nested
  `labeled_copy` alpha-composites originals onto white canvases and adds a label
  band. This already hides RGB values under zero alpha for those callers.
- `rank_images_with_luna` is the other shared ranking entry point. Its surviving
  local Body, Head, and Character pipeline callers send original reference images
  before candidates. Preserve this different numbering contract while applying
  the same image preparation and transparency guidance.
- `AIJobService.submit_text` copies supplied image bytes into immutable staging.
  Read-only inspection of AI_Proxy's `file_proxy/ai_worker.py` confirmed that Codex
  receives those files through `--image`; the Ollama path base64-encodes bytes.
  Neither transport resizes images. The `image_ranking` role is currently
  Codex-only. Provider-internal image decoding/resizing remains unverified.
- A read-only Pillow probe inspected the saved Space/Vess/Adult Head Edit FRONT
  board and images, without loading application config or starting services.
  Slot 1 is a 2048 x 2048 RGBA PNG with alpha range 0-255 and 802,928 fully
  transparent pixels out of 4,194,304. One hidden pixel is `(128,114,156,0)`,
  consistent with the reported purple. Its SHA-256 is
  `0afe42814aec7b61e2af7f5b5da0bc3a0153696fed2775d7e948672f93a78050`,
  matching the saved review hash. Slots 2-4 also have many fully transparent pixels.
  Slot 7 has alpha range 253-255 and no fully transparent pixels: the presence of
  an alpha channel alone is insufficient evidence of a transparent background.
- `ImageQualityReviewService._review_image` separately makes 768px RGB JPEGs for
  Recipe Lab. `ImageThumbnailService` also drops alpha for display JPEGs. Neither
  supplies these Candidate Board rankings. Leave them outside this issue unless
  implementation finds an authoritative active board caller that contradicts this.

The evidence establishes correct alpha in the reported source and an inconsistent
review preparation boundary. It does not prove the provider's internal decoder
behavior or establish that every reported halo is false.

## Desired behavior and acceptance

1. Every shared ranking request presents transparent pixels consistently on a
   documented neutral matte. Hidden purple RGB cannot become visible background.
   Original full resolution is retained; this issue introduces no downscaling.
2. Review text identifies the matte as a presentation aid, not generated artwork.
   Per-attachment facts come from original pixels: alpha range and fully
   transparent/partially transparent/opaque proportions, or a concise equivalent
   with enough information to distinguish meaningful transparency from 253-255
   near-opacity. RGBA, LA, and palette transparency are interpreted correctly.
3. Guidance says not to penalize transparency or the supplied matte as an opaque
   background, and not to infer a valid cutout from alpha-channel presence or a
   small number of translucent pixels. Judge actual visible fringe, holes, cropping,
   and opaque backgrounds against the current task; express uncertainty where the
   matte or model resolution prevents a reliable edge judgment.
4. Evidence and output identities, attachment order/count, reference deduplication,
   missing-evidence behavior, visible labels, schema validation, and advisory review
   behavior remain intact. Original candidate hashes still fence stale results.
5. A new review of a copied Vess board in Dev no longer calls the transparent
   region an opaque purple background. Opaque candidates remain eligible for
   legitimate criticism. This is a representative model-quality check, not a
   guarantee of all future model judgments.

## Solution architecture and impact

Keep the policy in `local_image_ranking_service.py`, the existing domain owner.
Extract its existing alpha-composition behavior into one internal preparation
path used by both ranking entry points, including their candidate and comparison
attachments. Do not put task-specific transformations in `AIJobService`, web code,
or AI_Proxy. No new public service or serialized schema is needed.

Use a shared light neutral gray matte, RGB `(192,192,192)`, so pale
edge artifacts remain visible. Composite alpha before any optional conversion;
save deterministic RGB PNG copies for every input with any alpha below 255, at
original artwork dimensions. Retain the
existing white label band and wording when labels are requested. Ordinary opaque
unlabeled inputs can retain their original bytes. Record which attachments were
matted and their original alpha facts in the saved request prompt. Do not claim
that the matte was present in the original image.

Inspect original pixels before adding labels. Preserve original-path/hash identity
for evidence deduplication and stale-result checks; prepared paths are transport
artifacts only. Manage temporary files with a context covering preparation and the
entire `generate_json` call, including exceptions and resumable `AIPending` exits.
Deterministic bytes and prompt facts must preserve continuation request identity
across replay. Never make a saved request pick up newly installed guidance.

Affected documentation owners are `Docs/COMPONENTS/LOCAL_CHARACTERS.md` for review
semantics, `Docs/COMPONENTS/AI_JOBS.md` for subscriber preparation versus unchanged
transport, and `Docs/CODE_MAP.md` for the shared ranking entry point. Update
`Docs/Testing.md` with observed validation and explicit coverage limits. Narrative
and Minor Character callers should need no new preparation logic. No library,
queue, container, candidate, or review schema migration is proposed.

## Invariants and constraints

- Preserve universe ownership, ordered evidence, original production records,
  immutable queued asks, review attempt fences, human choices, and publication.
- No source image, prompt, saved review, selection, or lock is changed by preparing
  a review. Existing saved reviews remain until an explicit new Luna Review.
- Keep `ZET_WORKER_MODE=1`; use isolated fixtures/private Dev roots only for
  execution. Read-only source inspection is allowed. No Test or Production
  deployment, live-source review writes, scheduled renders, or image generation.
- Follow `Docs/Testing.md`: use existing scenarios and disposable checks; adding
  permanent tests or expanding maintained scenarios requires separate approval.
- Work remains in this issue worktree. Implementation approval does not authorize
  delegation, merge, deployment, or shared AI_Proxy configuration/code changes.

## Implementation work packets

### WP1 - Shared image presentation for ranking

- Status: pending.
- Dependencies: approval of this plan.
- Files/interfaces: `zet/services/local_image_ranking_service.py`, both public
  ranking functions and the existing nested `labeled_copy` implementation.
- Work: implement one internal context-managed preparation path; derive original
  alpha facts; matte every input containing non-opaque pixels consistently; retain optional
  labels and original dimensions. Route both ranking functions through it without
  changing caller APIs, attachment mapping, deduplication, or original hashes.
- Acceptance: transparent hidden colors disappear from provider inputs; opaque
  colors remain; label and evidence ordering is unchanged; temporary artifacts
  exist during dispatch and are removed after success, errors, and pending exits.
  Repeated preparation produces identical image bytes.
- Validation: disposable Python 3 request-capture checks under ignored
  `test-results/issue-173/`, using synthetic purple-under-zero-alpha RGBA,
  partially transparent edges, LA, palette transparency, RGB, and near-opaque
  inputs. Capture both entry points with and without labels, original-file hashes,
  dimensions, pixel values, numbering, and lifecycle. No model calls in these checks.

### WP2 - Transparency-aware shared review instructions

- Status: pending.
- Dependencies: WP1.
- Files/interfaces: `zet/services/local_image_ranking_service.py`; inspect unchanged
  callers in `character_asset_container_service.py`, `narrative_generation_service.py`,
  `minor_character_service.py`, and the three local legacy ranking adapters.
- Work: build one shared guidance block from prepared attachment facts. Explain
  matte/background distinction, meaningful transparency versus alpha presence,
  hidden color irrelevance, and continued scrutiny of visible defects. Map facts
  to the existing attachment labels for each entry point. Preserve current-prompt
  fidelity, reference roles, response schema, model resolution, and saved prompt.
- Acceptance: all active board families receive identical transparency policy;
  opaque/near-opaque candidates receive accurate facts, never a blanket exemption.
  Frozen asks/replay retain their existing immutable contract; no review auto-runs.
- Validation: extend the disposable capture to Character Head and labeled
  Assembly/Dressing, Narrative, and Minor Character call shapes. Inspect prepared
  bytes and effective prompts at the AIJobService staging boundary, including
  deterministic continuation signatures and original-hash result fencing.

### WP3 - Representative acceptance, regression, and documentation

- Status: pending.
- Dependencies: WP1-WP2.
- Files/interfaces: affected documentation above; this plan; disposable evidence in
  `test-results/issue-173/`. Existing E2E files remain unchanged unless repairing
  an existing assertion is necessary to preserve its approved purpose.
- Work: run isolated checks; stage the reported Head container with the documented
  `dev_environment stage-character-container` command and read-only source config.
  Request one ordinary Luna Review of the copied completed board through AI_Proxy,
  with no renders. Compare transparent slots and the near-opaque candidate; retain
  request evidence, input hashes, response, and any quality limitation. Update only
  affected knowledge, record final validation, and archive the completed plan.
- Acceptance: Dev review meets the representative transparency criterion; no live
  source bytes/reviews are changed. A contradictory provider result is investigated
  and reported rather than declared a pass. Regression suite and final diff pass.
- Validation commands: verified Python 3 disposable scripts; focused existing
  `npm.cmd run test:e2e -- fast.spec.mjs --grep "character-to-costume|narrative interview"`;
  then `npm.cmd run test:e2e` for the full twenty-scenario approved baseline;
  `git diff --check`. Keep E2E runs serial. Record exact commands/results.

## Validation scope

Existing S2 checks Character board ranking/publication and S3 checks Narrative
generation/assembly around this boundary. The Minor Character maintained scenario
checks management rather than image ranking. Prepared responses in the baseline
do not establish real alpha interpretation or artistic quality. Disposable pixel,
request-capture, staging, and replay checks cover those software gaps; the copied
Vess Dev review supplies one real provider acceptance case. No new permanent
scenario is requested. No Test acceptance/deployment is required by this plan.

## Risks and alternatives

- Prompt-only guidance leaves hidden RGB interpretation provider-dependent; a
  deterministic matte plus original alpha facts addresses both presentation and
  judgment. Passing raw alpha alone cannot establish what a model sees.
- One matte can reduce visibility of matching colors. Neutral gray preserves more
  pale-halo contrast than the existing white. Avoid adding paired images or
  checkerboards because that would alter attachment count/mapping and introduce
  more presentation artifacts. Revisit only if the representative Dev check fails.
- Alpha statistics establish pixel facts, not semantic background removal quality.
  Preserve review of visible faults and uncertainty; no arbitrary automatic
  pass/fail threshold or rank override is proposed.
- Shared Recipe Lab and UI thumbnail alpha handling may deserve separate work,
  but they are not the inputs to the reported workflow. Do not expand into those
  consumers without evidence that this issue requires it.

## Progress and decisions

- 2026-12-08: applied `in-progress` to issue 173, fetched current `origin/main`,
  created and attached the feature worktree, and verified its root/branch before
  writing this plan. The local worker store contains no retained claim for #173.
- Inspected authoritative shared review, caller, staging, model-role, thumbnail,
  and provider transport code; confirmed no review downscaling by Zet/AI_Proxy.
- Read-only source probe confirmed the reported original transparency and matching
  saved review hash. No services or models were started; no creative data changed.
- `plans/README.md` still asks for board read-backs; the current workflow and
  AGENTS.md explicitly prohibit routine read-backs. Follow the current workflow.
- All implementation packets remain pending approval. Plan review is the next gate.

## Final results

Planning only. Application behavior is unchanged. Runtime regression and provider
acceptance checks listed above have not yet run and are implementation work.
