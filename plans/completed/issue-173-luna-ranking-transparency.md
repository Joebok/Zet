# Luna ranking and thumbnail transparency

Status: complete - implemented and validated, pending review and rollout
Related issue: [Zet #173](https://github.com/Joebok/Zet/issues/173)
Planning baseline: `119d813b81e38efe3fb8ac9a4c18de2085a56c0c`, 2026-12-08
Branch: `codex/issue-173-luna-transparency`
Worktree: `C:/Users/Joe/.codex/worktrees/issue-173/Zet`

## Goal

Make Luna Candidate Board reviews judge the visible image rather than RGB colors
hidden beneath transparent pixels. Address the shared review path across Character,
Narrative, and Minor Character workspaces, preserving useful criticism of actual
opaque backgrounds and visible edge defects. Explain whether review uses thumbnails
or originals and verify the reported Vess example. Also fix shared thumbnail
generation so Character Overview and other consumers display transparent images
without exposing hidden RGB colors. Use PNG for all shared thumbnails.

Joe approved implementation with "Go go go" on 2026-12-08.
No rendering changes, source-image rewriting, automatic reranking of saved boards,
UI redesign, AI_Proxy changes, dependencies, or permanent tests are proposed.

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
- `ImageThumbnailService.create` performs `convert("RGB")` before resizing and
  writes a JPEG, discarding alpha rather than compositing it. Character Overview
  uses this service through `LocalCharacterOverviewService.thumbnail`.
  `LocalPipelineThumbnailService` and Minor Character candidate/locked thumbnails
  also use it. Its cache key includes source hash and size but no algorithm revision.
- Joe's supplied 480 x 480 thumbnail was reproduced pixel-for-pixel by replaying
  that conversion on Vess's locked FRONT Head image: RGB difference bounds were
  empty and mean error was `[0,0,0]`. The locked source is the RGBA image/hash above.
  Its fully transparent corner `(128,114,156,0)` becomes opaque `(160,59,199)` after
  conversion, resampling, and JPEG encoding. This proves the thumbnail defect
  independently of model interpretation.
- Overview and Minor Character candidate thumbnail routes hard-code `image/jpeg`;
  locked Minor thumbnails infer their type from the path. Thumbnail URLs and disk
  cache identities must change so unchanged sources cannot reuse old purple JPEGs.
- `ImageQualityReviewService._review_image` separately makes 768px RGB JPEGs for
  Recipe Lab. It supplies neither these thumbnails nor Candidate Board ranking;
  leave Recipe Lab outside this issue unless an active caller contradicts this.

The evidence establishes correct alpha in the reported source and an inconsistent
review preparation boundary, plus a reproduced alpha-discarding thumbnail defect.
It does not prove the provider's internal decoder
behavior or establish that every reported halo is false.

### Direct Luna diagnostic, 2026-12-08

Joe explicitly authorized a direct Luna call outside AI_Proxy for this diagnostic.
Used the saved review's model, `gpt-6-luna`, with high reasoning effort and the
exact locked original above through Codex CLI `--image`. A neutral background-only
question provided no alpha facts, prior review, or expected color, and prohibited
tools/metadata inspection. Luna reported a solid vivid purple background, appearing
opaque, while acknowledging that purple could represent displayed transparency.

A second call used the same question/model and a temporary full-resolution PNG
alpha-composited onto RGB `(192,192,192)`. Luna reported uniform light gray,
appearing opaque, and again noted that displayed appearance cannot prove alpha.
That is correct for the deliberately opaque control; future review guidance must
still supply original alpha facts rather than ask the model to infer them.

The raw-image misinterpretation reproduces without the review prompt, thumbnail,
or AI_Proxy staging. It therefore does not require a staging conversion to occur.
This supports explicit compositing plus alpha facts for ranking, while leaving
the precise internal CLI/provider decoding behavior unproven. The shared review
code passes raw Head Edit image paths and `AIJobService.submit_text` copies their
bytes unchanged. Do not claim that the head-transparency update introduced a new
staging conversion: it supplied transparent images that expose this handling gap.

Evidence is retained under ignored `test-results/issue-173/direct-luna/`: question,
both full responses/CLI logs, gray control, original path/hash, dimensions, and
alpha range. The original hash remains the recorded SHA-256 above. No source image,
saved ranking, or live application state was modified. This two-call diagnostic
does not replace the planned mixed-board Dev ranking acceptance.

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
6. All thumbnails produced by the shared service use lossless PNG. Preserve alpha,
   including partially transparent edges, rather than displaying hidden purple RGB.
   Keep existing bounds, aspect ratio, orientation, source-version validation,
   ownership checks, and atomic cache writes. Opaque inputs also produce PNG.
7. Old thumbnails are bypassed automatically, including when source bytes have
   not changed. Endpoints return `image/png`; Character Overview, pipeline
   previews, and Minor Character previews continue to load. Original/full-image
   responses and published image bytes are unchanged.

## Solution architecture and impact

Keep the policy in `local_image_ranking_service.py`, the existing domain owner.
Extract its existing alpha-composition behavior into one internal preparation
path used by both ranking entry points, including their candidate and comparison
attachments. Do not put task-specific transformations in `AIJobService`, web code,
or AI_Proxy. No new public service or serialized schema is needed.

Thumbnail ownership stays in `image_thumbnail_service.py`. Keep alpha during
orientation and alpha-aware resampling, then save PNG for every shared thumbnail.
Do not introduce PNG/JPEG branching. Preserve the current size limit and on-demand
cache. Existing Pillow operations suffice; no new image framework is needed.
Keep the ranking matte policy with ranking: browser thumbnails can retain alpha,
while model presentation requires an explicit matte and original alpha facts.

Version the thumbnail cache namespace/algorithm and use `.png` destinations.
Expose one shared presentation revision to URL producers as needed, separate from
original source hashes/version fencing. Update JPEG-specific response declarations
to PNG or infer the type from the returned path. Preserve cache and ownership
guards. Regenerate requested thumbnails only, with no library scan or destructive
cache purge. Verify browser revalidation at each consumer so normal refreshes
cannot reuse old thumbnail URL results for unchanged source files.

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
transport, and `Docs/CODE_MAP.md` for shared ranking/thumbnail entry points.
`Docs/COMPONENTS/DASHBOARD_UI.md` owns thumbnail display/transport guidance. Update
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

- Status: complete.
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

- Status: complete.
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

### WP3 - PNG thumbnails, delivery, and cache invalidation

- Status: complete.
- Dependencies: approval of this revised plan; independent of WP1-WP2.
- Files/interfaces: `zet/services/image_thumbnail_service.py`,
  `local_character_overview_service.py`, `local_pipeline_thumbnail_service.py`,
  `minor_character_service.py`, thumbnail endpoint in `zet/web/app.py`, and
  `zet/web/minor_character_router.py`, and the Minor Character script URL in
  `zet/web/templates/index.html`; trace pipeline delivery and thumbnail URL
  producers to their authoritative owners before editing.
- Work: preserve alpha during bounded resizing; encode every shared thumbnail as
  PNG; revise derived cache identity and browser URL identity consistently; remove
  forced JPEG response types. Reuse bounds, EXIF handling, digest/version checks,
  atomic writes, and caller-specific ownership. Do not rewrite original images.
- Acceptance: Vess's transparent background stays transparent in the thumbnail;
  all shared consumers load bounded PNG previews with correct type. Existing
  purple JPEGs and cached URL results are bypassed without changing source bytes,
  eagerly regenerating the library, or purging old caches.
- Validation: disposable pixel checks for RGBA, LA, palette transparency, partial
  edges, opaque inputs, and EXIF orientation. Verify dimensions, PNG type, alpha,
  visible edge compositing against a reference, cache reuse, stale-version
  rejection, old-cache bypass for unchanged sources, and original-file hashes.
  Disposable API/browser checks cover content type, refreshed overview URL
  identity, and one pipeline and Minor Character thumbnail consumer. Use isolated
  fixtures or the copied Vess Dev session; no new maintained scenario.

### WP4 - Representative acceptance, regression, and documentation

- Status: complete.
- Dependencies: WP1-WP3.
- Files/interfaces: affected documentation above; this plan; disposable evidence in
  `test-results/issue-173/`. Existing E2E files remain unchanged unless repairing
  an existing assertion is necessary to preserve its approved purpose.
- Work: run isolated checks; stage the reported Head container with the documented
  `dev_environment stage-character-container` command and read-only source config.
  Request one ordinary Luna Review of the copied completed board through AI_Proxy,
  with no renders. Compare transparent slots and the near-opaque candidate; retain
  request evidence, input hashes, response, and any quality limitation. Inspect
  the copied Vess overview Head FRONT card in a browser and compare its thumbnail
  with the original and Joe's reproduced purple example. Update only
  affected knowledge, record final validation, and archive the completed plan.
- Acceptance: Dev review meets the representative transparency criterion; no live
  source bytes/reviews are changed; the overview thumbnail no longer exposes hidden
  purple. A contradictory provider result is investigated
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
request-capture, staging, replay, thumbnail pixel/cache, and browser checks cover
those software gaps; the copied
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
- Recipe Lab remains separate because it supplies neither board ranking nor the
  reported thumbnails. Shared thumbnail consumers are explicitly included by
  Joe's scope amendment.
- PNG can produce larger thumbnails than JPEG. Joe requested PNG throughout;
  retain the 480px bound and on-demand cache. No mixed-format optimization,
  thumbnail matte, checkerboard UI, or unrelated source-format migration is needed.

## Progress and decisions

- 2026-12-08: applied `in-progress` to issue 173, fetched current `origin/main`,
  created and attached the feature worktree, and verified its root/branch before
  writing this plan. The local worker store contains no retained claim for #173.
- Inspected authoritative shared review, caller, staging, model-role, thumbnail,
  and provider transport code; confirmed no review downscaling by Zet/AI_Proxy.
- Read-only source probe confirmed the reported original transparency and matching
  saved review hash. No services or models were started; no creative data changed.
- 2026-12-08 scope amendment: Joe requested fixing the Vess Character Overview
  thumbnail as well. Replaying the existing conversion on its locked source
  reproduced every attached RGB pixel. Added WP3 for PNG thumbnails, MIME
  consistency, and disk/browser cache invalidation; final validation is now WP4.
  Joe then requested PNG throughout rather than retaining JPEG for opaque previews;
  the revised plan follows that simpler format contract. Joe subsequently approved
  implementation with "Go go go".
- `plans/README.md` still asks for board read-backs; the current workflow and
  AGENTS.md explicitly prohibit routine read-backs. Follow the current workflow.
- Joe approved the complete revised plan; all implementation packets are complete.
- Direct Luna diagnostic completed at Joe's request: raw locked Vess PNG appeared
  purple; explicit gray composite appeared gray. This confirms the raw-input
  presentation problem independently of staging. The one-time direct-call
  authorization does not change normal AI_Proxy ownership of Zet requests.

## Final results

Both shared ranking functions now prepare deterministic full-resolution gray
composites and original alpha facts, retaining original image identities and
ordering. Label generation and temporary-file cleanup use that same context.
Shared thumbnails preserve alpha as PNG; overview and Minor Character response
types and browser/disk cache identities were updated. The Minor Character script
URL was bumped so cached clients load the updated thumbnail URL binding.
Minor Character URL binding
now handles existing query strings so the presentation revision retains the
universe parameter. No schema migration or dependency was introduced.

Observed validation:

- Focused Character/Narrative E2E: 2/2 passed (41.1 seconds).
- Initial full E2E: 18/20 passed. Character Wizard cleanup hit Windows `EBUSY`;
  its retained fixture then changed Costume Wizard's initial character choice.
  Added the recovery scenario's existing bounded `rm` retry to the two guarded
  Wizard cleanup paths. No new scenario or weakened assertion. Focused Wizard
  pair passed (2/2, 30.9 seconds); full rerun passed (20/20, 2.3 minutes).
- `test-results/issue-173/check_transparency.py`: 65 disposable checks passed,
  including real AIJobService staging-copy bytes and continuation job identity.
- Dev `issue173accept` copied 55 files / 454 MiB through the supported stager.
  A real five-candidate Luna review through private AI_Proxy completed as
  `1a57de111bae4b06bb38e7001451442f`. The locked Vess slot 1 was described as a
  transparent result without a purple penalty, and the near-opaque slot 7 retained
  an opaque-background criticism. This review used the existing no-current-prompt
  fallback; live prompt-fidelity accuracy was not established. The separate
  non-phase-change Dev compile endpoint succeeded. No render was requested.
- Dev browser/API checks passed overview PNG/alpha, cache revision URL and reload,
  Minor overview/board PNG/type and universe query; screenshots were inspected.
  A disposable selector initially matched a hidden overview image on another
  page; scoping it to Minor Characters corrected the driver and the check passed.
  The initial Vess probe expected alpha zero at one downsampled corner; the actual
  alpha-aware result was 1 due to resampling. The corrected probe accepts this
  nearly transparent value; synthetic checks verify complete reference pixels.
- Original live image hashes remain unchanged. The live review still has its old
  review ID. A later whole-container JSON comparison detected concurrent live
  state changes after the successful initial equality check; no source document
  was restored or overwritten. Every diagnostic mutation used the marked Dev
  session, whose paths and private API port were recorded in the evidence.
- Python AST, JavaScript syntax, documentation references and `git diff --check`
  passed. All evidence remains ignored; no permanent test was added.

Affected component/code-map/validation documentation is synchronized. Ready for
draft PR review after final clean-revision checks. Test/Production rollout and
merge still require Joe's authorization. Existing saved reviews need an explicit
new Luna Review; corrected thumbnails regenerate on request without cache purges.
