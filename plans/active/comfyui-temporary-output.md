# ComfyUI temporary output and capture cleanup
Status: active
Related specification: Joe's 2026-11-30 request, all Zet ComfyUI file and HTTP jobs.

## Goal and current behavior
Zet compilers emit SaveImage. Native AI_Proxy file workers retrieve the last image
through history/view and retain its original. HTTP proxy archival removes owned
managed output duplicates but excludes temp artifacts. Legacy Zet HTTP adapters
also retrieve images through history/view.

## Desired behavior and constraints
New Zet graphs use PreviewImage with lossless full-size temporary PNGs. Delete
only captured job artifacts after durable image and completion publication.
Preserve failed captures, immutable queued envelopes, attempt fencing, prompt and
reference records, universe isolation, and existing library images. No broad
directory cleanup, new dependencies, maintained scenarios, or live inference.
Managed ComfyUI must use --force-output-rerun so cleaned output nodes execute
again when upstream inference is cached. External runtimes require the same flag
and must be accessed through AI_Proxy for cleanup.

## Impact and documentation
Zet workflow registry, Narrative and Body reference graphs, offline capability
fallback and E2E fixture; legacy HTTP capture service. AI_Proxy owns trusted
managed roots, native file capture, HTTP cache cleanup and launch configuration.
Owners: Zet AI_JOBS.md, CODE_MAP.md; AI_Proxy AI_PROVIDERS.md,
HTTP_TRANSPORT.md, INVARIANTS.md, CODE_MAP.md and runtime examples. No wire
version or ownership changes; add only a trusted worker environment value.

## Luna sized work packets
### WP1 - Temporary graphs
- Dependencies: none.
- Files: Zet compiler registry, narrative_qwen_workflow.py,
  local_body_reference_service.py, ai_request_preparation_service.py, test fixture.
- Work: replace output nodes and capability requirements with PreviewImage.
- Acceptance: every newly compiled image graph has a temporary output node.
- Validation: graph inspection and approved fast E2E baseline.
- Status: pending.

### WP2 - File capture and cleanup
- Dependencies: WP1.
- Files: AI_Proxy comfyui_artifacts.py, engine.py, ai_worker.py;
  Zet comfyui_render_service.py and focused cleanup service.
- Work: pass an owned managed temp root to file workers; atomically save the
  image, publish successful completion, then remove only the matching captured
  temporary file. Legacy HTTP adapters use the same trusted worker root.
- Acceptance: capture/publication failure and unsafe references preserve originals.
- Validation: disposable isolated transport/filesystem checks and existing proxy
  native ComfyUI scenario. No real queue/backend access.
- Status: pending.

### WP3 - HTTP archive and runtime policy
- Dependencies: WP2 helper.
- Files: AI_Proxy http_proxy.py, runtime-config.example.json, ignored local runtime
  configuration; existing HTTP lifecycle scenario fixture.
- Work: safely resolve temp roots, archive before cleanup, preserve cache-backed
  retrieval after restart, enable output-node reruns in the configured runtime.
- Acceptance: HTTP temp original is removed only after durable cache/history;
  cached history and view still work after restart.
- Validation: existing isolated HTTP ComfyUI lifecycle scenario and diff checks.
- Status: pending.

### WP4 - Knowledge and final validation
- Dependencies: WP1-WP3.
- Work: update only affected docs, record exact checks, review both diffs, archive.
- Acceptance: documented rollout and validation limitations match implementation.
- Validation: npm.cmd run test:e2e; selected isolated proxy pytest scenarios;
  git diff --check in both repositories.
- Status: pending.

## Risks and decisions
Use trusted runtime configuration, never payload-provided absolute roots.
Check containment, links and captured bytes before individual file deletion.
Cleanup is best effort; a failed delete must not discard a successful result.
Previously queued graphs remain frozen. Existing output folders are not swept.
The proxy needs a restart to load changed code/configuration; do not interrupt
live work as part of implementation.

## Final results
Pending.
