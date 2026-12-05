# Lossless PNG investigation

Status: complete; production implementation not started.
Related specification: Joe's PNG optimization request, 2026-12-04.

## Goal and scope

Plan an investigation into reducing the size of future generated PNGs while preserving image quality and downstream behavior. Measure whether savings justify added processing time before proposing implementation.

- Use `C:\Users\Joe\Projects\DevilsDaughter` and its `Demo` directory as read-only comparison evidence. Do not alter, replace, or optimize any existing image.
- Investigate compression settings, PNG filtering, interlacing, metadata, and removal of an alpha channel only when every pixel is fully opaque.
- Preserve existing embedded prompts, seeds, and workflow data in future generated PNGs. Joe settled this policy on 2026-12-04; metadata removal experiments must exclude these fields.
- Preserve dimensions, native sample precision, color interpretation, transparency, and RGB values even under transparent pixels. Treat ordinary 16-bit to 8-bit conversion as lossy and exclude it from the lossless recommendation.
- Investigate downstream risks in generation provenance, image editing, references, publication, hashing, caching, and print/export behavior.
- This investigation phase makes no production changes. It does not optimize or replace existing images.

## Starting evidence and limits

Joe reports smaller GIMP exports and believes the originals were already 8 bits per channel with alpha retained. The cause and magnitude of the savings are unverified; GIMP export settings alone cannot establish exact pixel equality.

[GIMP's export documentation](https://docs.gimp.org/3.2/en/file-png-export.html) confirms that PNG compression is lossless and that higher compression can take longer. Its export options also include color profiles, resolution, and preservation of color values under transparent pixels, so indiscriminate stripping needs review.

[The PNG specification](https://www.w3.org/TR/png-3/#4Concepts.Encoding) permits omitting alpha when every alpha sample has its maximum value. An all-zero alpha channel is fully transparent and must remain meaningful.

Repository navigation identifies `ImageProductionService`, `AIJobCoordinator`, active domain generation services, and the entity library as relevant investigation entry points. Their exact write order, metadata consumers, and hash boundaries remain unverified. Use the current routes in [the code map](../../Docs/CODE_MAP.md#current-maintenance-routes) before selecting implementation files.

### Current uses of embedded generation data

A targeted read-only check on 2026-12-04 found no code in the searched Zet and AI_Proxy Python/JavaScript/TypeScript sources that parses PNG text chunks for embedded prompts or workflow graphs. This supports a limited conclusion about these repositories, not a claim about every installed ComfyUI custom node or external tool.

- [Image Generation](../../zet/services/ad_hoc_image_generation_service.py), specifically `inventory_prompts`, reads prompts from saved job metadata, including the saved upscale source. [Inventory import](../../zet/services/entity_library_service.py), specifically `import_asset`, stores supplied prompts separately in the catalog.
- [Narrative generation](../../zet/services/narrative_generation_service.py) freezes candidate prompts and render requests in its own records. [Image production](../../zet/services/image_production_service.py) uses manifests and prompt files for queue submission and collection.
- [AI_Proxy's ComfyUI worker](../../../AI_Proxy/file_proxy/ai_worker.py), specifically `run_comfyui`, takes its graph from `request["workflow"]`, records the submission/history separately, and copies returned image bytes without extracting embedded metadata.
- [ComfyUI's official metadata documentation](https://github.com/Comfy-Org/docs/blob/main/development/api-development/workflow-metadata.mdx) describes a functional use outside Zet: reopening a generated file to restore its workflow. Embedded generation data therefore has value beyond diagnostics. A recovered workflow still needs its models, inputs, and custom nodes.
- Other image metadata does have current programmatic consumers: [reference preparation](../../zet/services/qwen_reference_preparation_service.py) applies EXIF orientation and checks transparency. Preserve this distinction when considering unrelated metadata removal.

Actual metadata presence and size in Joe's examples, installed custom-node behavior, and end-to-end restoration remain untested. The future investigation should verify preservation of existing generation fields, rather than assuming every provider currently embeds them.

## Investigation results

### Devil's Daughter comparison

The six same-named originals and Demo exports were read without writing to either folder. All six pairs have matching dimensions, RGBA mode, and byte-for-byte identical decoded RGBA samples. The Demo files are 34.1% to 38.9% smaller, about 36.6% on average. Their alpha ranges all include values below 255, so every sample has some transparency and the alpha channel must be retained.

The originals each contain a PNG `tEXt` `prompt` chunk of about 3.4-3.8 KB. The Demo exports omit it. Demo exports instead contain `cHRM`, `gAMA`, `sRGB`, and `pHYs` chunks that the originals lack. Thus pixel samples match, but metadata did change. In particular, color profile/gamma declarations can affect display or conversion in color-managed tools; pixel equality alone does not prove equivalent color appearance in all consumers. Exact GIMP options and displayed appearance across software were not available for this comparison.

A temporary Pillow 12.2.0 check encoded each original with `optimize=False` and `optimize=True`, then decoded and compared RGBA samples. All samples matched exactly. `optimize=True` took about 1.5-1.9 seconds per image and produced files about 31.5-36.0% smaller than their corresponding originals. This is close to the observed GIMP result, but it does not reproduce GIMP's encoder settings. A separate `interlace=1` request produced the same size and similar time in Pillow; that is not evidence about GIMP's Adam7 output or other encoders. The test variants did not carry the original PNG text chunks because Pillow was asked to save the pixels only.

### Zet / AI_Proxy consequences

- Zet stores job prompts, candidate render requests, inputs, and provenance in service-owned records and queue manifests. AI_Proxy receives a workflow graph in its request and returns image bytes. Neither inspected code path parses embedded PNG workflow or prompt chunks.
- Zet validates image bytes, copies them into workflow storage, and records the hash of the applied bytes. The entity library computes a checksum for stored asset bytes and includes it in catalog/revision identity. Re-encoding before those records are committed is technically possible, but changing bytes after hashing/publication would invalidate integrity checks and receipts. The future implementation boundary must be before the saved artifact hash/receipt is finalized, and it must make the optimized bytes the one consistently stored and hashed.
- Other tools can use ComfyUI's embedded workflow chunk to restore an editable graph. Preserve prompt/workflow chunks per Joe's decision. GIMP removed the observed `prompt` chunk in these examples, illustrating the risk.
- Do not strip color profile, gamma, resolution, EXIF orientation, or other non-prompt chunks as a side effect without separate evidence and policy. Zet reads EXIF orientation and transparency while preparing references; profile and resolution matter to some downstream editors and print workflows.

### Recommendation

There is promising headroom from lossless pixel re-encoding: in this six-image sample, re-encoding with Pillow's optimization reduced bytes by roughly the same amount as Joe's GIMP exports while preserving decoded samples. The sample is small and its color metadata changed between versions, so this supports a benchmark and a controlled future pipeline prototype, not immediate production rollout.

For a future prototype, encode only after the provider result has been collected and validated, but before persistent artifact hashes, receipts, or library checksums are finalized. Carry forward embedded prompt/workflow chunks and color-related metadata under an explicit policy; preserve alpha unless every alpha sample is fully opaque; verify full pixel equality and metadata retention on the output. Compare a representative set of opaque and transparent renders, record encoding time, and reject output when required data cannot be retained. Do not convert 16-bit to 8-bit.

No changes were made to generated images, Zet production code, AI_Proxy, dependencies, or maintained tests. A temporary comparison script was removed after use. The original and Demo source hashes were captured during comparison; the folders were not written.

## Proposed Luna sized investigation packets

These are bounded research tasks. Exact scripts, commands, and any later implementation packets will be settled as the brief develops.

### WP1 - Explain the GIMP savings

- Dependencies: accepted investigation scope.
- Files/interfaces: the two Devil's Daughter directories, opened read-only; a disposable results location outside both directories.
- Work: match original/export pairs; inventory size, dimensions, sample depth, color type, interlacing, PNG chunk sizes, profiles, and alpha range. Compare decoded native samples without silently reducing precision or applying color conversions.
- Acceptance: explain measured savings and identify any changes beyond compression; explicitly flag unmatched or non-equivalent pairs.
- Validation: a reproducible comparison report and unchanged source-file hashes. No experiments run during planning.
- Status: complete; all six matching pairs had identical dimensions and RGBA samples. GIMP exports omitted prompt text and added color metadata. See Investigation results.

### WP2 - Trace production and downstream contracts

- Dependencies: none after scope acceptance; WP1 informs priorities.
- Files/interfaces: `zet/services/image_production_service.py`, `zet/services/ai_job_coordinator.py`, authoritative callers and consumers discovered through the code map; read AI_Proxy ownership documentation if needed.
- Work: trace generation, collection, permanent storage, receipts, hashes, metadata, selection/locking, references, editing, and export. Identify the safest future encoding boundary and whether Zet or AI_Proxy should own it.
- Acceptance: a source-backed map of affected contracts and required metadata; no production changes.
- Validation: targeted code inspection, mapped existing scenarios, and explicit coverage gaps.
- Status: complete; inspected Zet collection, image storage, prompt/provenance records, hashes/receipts, reference preparation, and AI_Proxy ComfyUI execution. Relevant sources and risks are summarized above.

### WP3 - Design controlled lossless benchmarks

- Dependencies: WP1 and WP2 findings.
- Files/interfaces: disposable copies and existing declared imaging tools; no new dependencies without approval.
- Work: define representative opaque and transparent samples and isolated variants for compression/filtering, interlacing, and removal of only unrelated metadata judged safe in WP2. Preserve embedded generation fields in every recommended variant. Plan combined variants after isolating causes. Record total bytes saved, encode time, peak memory where practical, and decode compatibility.
- Acceptance: strict sample equality at native precision, equivalent color interpretation, retained required metadata, and preserved transparency. Compare RGB and RGBA using an implicit fully opaque alpha channel where appropriate. Avoid assuming a missing explicit alpha channel produces a fixed percentage reduction in compressed size.
- Validation: disposable checks only; preserve originals and baseline hashes. Do not run live model services or add permanent tests.
- Status: complete for a focused disposable comparison of Pillow `optimize=False/True` and interlacing request. Pixel equality held; `optimize=True` reduced size substantially with higher encode time. A broader representative benchmark remains future work before implementation.

### WP4 - Make the recommendation

- Dependencies: WP1 through WP3.
- Files/interfaces: this plan and a linked investigation report; affected documentation owners selected from [the knowledge index](../../Docs/INDEX.md).
- Work: report measured benefits, processing costs, downstream risks, metadata policy, failure behavior, and a proposed insertion point before persistent identity/receipts are finalized. Recommend no change if savings do not justify cost or compatibility risk.
- Acceptance: a concrete go/no-go recommendation with evidence and, if warranted, separate Luna sized implementation packets. Existing images remain outside scope.
- Validation: review evidence, map future regression checks to [Testing.md](../../Docs/Testing.md), and review the final documentation diff.
- Status: complete; recommendation is to proceed to a separately authorized, bounded future prototype after deciding exact profile/resolution metadata retention and testing more image types. No implementation packet is authorized by this investigation.

## Open questions

No product choices remain open for the investigation plan. Encoding ownership, measured savings, exact safe metadata policy, and downstream compatibility are research questions for WP1 through WP4.

## Progress and validation

- Read the repository knowledge index, plan convention, code map, invariants, AI Jobs, Library, and testing guidance. Reviewed GIMP export documentation, the PNG specification, and ComfyUI's workflow metadata documentation.
- Recorded Joe's decision to preserve embedded generation information. Checked repository metadata readers and the AI_Proxy ComfyUI worker; reviewed official ComfyUI metadata documentation. This was a planning clarification, not execution of the image comparison or benchmark packets.
- Read-only scan found six matching PNG pairs. Decoded RGBA samples matched exactly, dimensions matched, all images contain transparency, and mean Demo size reduction was 36.6%. Original hashes were captured in transient output, and the source directories were not written.
- Disposable Pillow 12.2.0 re-encoding checks passed exact decoded RGBA comparison; `optimize=True` gave about 31.5-36.0% reduction at about 1.5-1.9 seconds per image. Interlace request had no measurable effect in this particular Pillow run.
- No production code, AI_Proxy code, existing image, dependency, permanent test, queue, or live model was changed or run. `git diff --check` passed. An unrelated pre-existing modification to `Docs/DEVELOPMENT.md` was left untouched.
