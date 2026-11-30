# 0056 - Temporary ComfyUI output after durable capture

Date: 2026-11-30
Status: accepted locally

## Context
Zet's SaveImage nodes retained a second permanent image collection in ComfyUI's
output directory. Joe requested temporary output with cleanup for file and HTTP
jobs. Native file workers and retained HTTP adapters already retrieve standard
filename/type records; WebSocket-only image delivery would change that transport.

## Decision
All active Zet graph builders use PreviewImage. AI_Proxy cleans the captured
temporary file only after durable file-result publication or HTTP cache/history
publication. Retained Zet file-worker HTTP capture follows the same trusted-root
contract. Check contained non-link paths and matching captured bytes; preserve
originals on failed capture/publication and keep cleanup best effort.

Configure managed ComfyUI with --force-output-rerun so inference caches can be
reused while output nodes regenerate files removed after an earlier request.
Do not rewrite published envelopes or sweep existing output folders. Do not
delete unowned backend files without a trusted managed filesystem root.

## Consequences and verification
Temporary PNGs preserve full-size image pixels and embedded workflow metadata.
Queue results, library images and proxy HTTP caches retain their normal ownership
and retention. A failed cleanup can leave a temporary file behind. Restart both
applications after active jobs settle to load the change.
The approved fast Zet suite and isolated HTTP lifecycle fixture verify packaging,
capture/cleanup and cached restart retrieval; disposable checks exercise failed
capture and path/ownership guards. Installed-model inference was not run.
The interface owner is [AI jobs](../COMPONENTS/AI_JOBS.md#comfyui-temporary-output).
