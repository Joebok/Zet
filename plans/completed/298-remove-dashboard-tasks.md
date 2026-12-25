# Remove dashboard GitHub tasks and legacy story Git

Status: active, awaiting implementation approval

Related issue: [Zet #298](https://github.com/Joebok/Zet/issues/298)

Planning baseline: origin/main at 8e08fb31

## Goal and acceptance

- Remove the dashboard Tasks button, Create task actions and GitHub issues link. Remove dashboard issue capture, screenshots attached to reports, context recording and restoration, and issue/PR attention and quota polling. The dashboard sends no capture or status requests, and the web process starts no GitHub attention refresher.
- Remove the pre-Narrative story Git status, pull, commit and push implementation and remnants, including the corresponding offline Scene Builder archive excerpts. The Stories dashboard continues to use Narrative, and existing story and scene read compatibility still works.
- Keep the separate To Do reminders and asset filters, image review and upload actions, normal workspace links, CLI issue workflow and board Action, and Restart, deployment and template recovery. Existing GitHub issue links can still open a workspace through normal routing. Exact capture-only selection restoration is retired.
- Leave existing issue reports, evidence, drafts, database records, story files, libraries and Git metadata in place. This change retires source paths and does not require a data cleanup, dependency change or deployment.

## Current behavior and boundaries

- The dashboard includes the task dialog through `render_task_capture_page`. The toolbar, Image Generation review, Narrative candidate board and legacy review markup expose capture actions. `zet.js`, `narrative.js` and workspace modules supply frozen context, selection restore and missing-selection notices through `ZetTaskCapture`. `task_attention.js` reads status on initial load and while its dialog is open. Server requests can wake `TaskStatusService`, which also refreshes on a timed wake.
- `/api/tasks` mixes browser routes with the authenticated loopback worker endpoint. The scheduled `issue_worker` CLI and bridge use retained claims, trusted-user settings and existing evidence URLs. Board sync also uses `GitHubClient`. The issue's GitHub removal is scoped to the dashboard issue integration. Preserve the worker endpoint path for installed clients, its authentication/claim fencing and existing evidence reads. The bridge must never offer public issue capture.
- `TaskService` currently bundles capture, the shared state repository and local Git revision discovery. Health, Restart, the version badge, `DeploymentService` and the terminal updater depend on revision identity or the store. The task panel is the only checked-in consumer of the merged-update hint that comes from the GitHub status cache. Restart and the updater have their own deployment and template controls, and promotion resolves merged main at execution.
- `ZetApp.story_git_has_changes()` already returns false. The read-only `GET /api/stories` still includes that field, and the browser has dead command and warning handling. The old Git routes currently fall under the retired Scene Builder 410 handler. The only implementation found that runs Git against the legacy Stories tree is in `Archive/scene-builder/`, outside the runtime. The archive manifest records the original revision and checksums.
- `workflow_root` and the existing state configuration also serve deployment, To Do and Recent Renders. Preserve explicit GitHub/Runtime state path precedence and the existing state filename/schema. Keep `/api/narrative`, `NarrativeStories`, the retired scene fallback and offline migration entry points.

## Implementation packets

### WP1 - Separate release identity and retained worker dependencies

- Dependencies. None.
- Files and interfaces. `zet/app.py`, `zet/web/app.py`, `zet/services/runtime_state_service.py`, `deployment_service.py`, `worker_bridge_service.py`, `github_client.py`, `config_service.py`, `zet/scripts/update_release.py` and `issue_worker.py`.
- Move the existing bounded local revision and commit-date lookup to runtime identity ownership. Use one lookup per checkout context for the dashboard version, health, restart and deployment preflight. Pass the existing workflow store directly to deployment and the bridge, and give the bridge the GitHub client and usage service explicitly. Move repository-name validation to the GitHub transport owner so config and the helper can still use it after capture code is removed.
- Move the worker endpoint into a focused worker router while retaining `POST /api/tasks/worker/{action}` as the installed CLI protocol. Preserve registry location, role guard, boot binding, scoped operations and historic evidence reads. Initialize configured reserve and trusted-user settings once when publishing the bridge, before helpers can discover it. Leave quota refresh to the worker's existing on-demand path.
- Remove the obsolete remote-main hint from the deployment status payload after confirming caller inventory. Keep local deployment receipts, status, template recovery and the existing update controls. Avoid introducing a replacement background fetch.
- Acceptance and validation. With temporary state and mocked outbound calls, verify known checkout revision, health/restart/terminal preflight identity, existing deployment receipt access, configured worker settings, authorized and rejected worker requests, and no outbound GitHub lookup from dashboard status. Confirm no deployment or publication runs.
- Status. Complete.

### WP2 - Remove dashboard issue capture and attention end to end

- Dependencies. WP1.
- Files and interfaces. `zet/web/templates/index.html`, `task_capture.html`, `zet/web/static/{zet.js,task_capture.js,task_attention.js,task_capture.css,auxiliary_task_context.js,image_generation.js,image_card_ui.js,narrative.js,narrative_candidate_board.js,narrative.css,local_batch_status.js}`, `zet/web/{app.py,task_router.py}`, `zet/app.py` and `zet/services/{task_service.py,task_report_service.py,task_status_service.py}`.
- Remove task toolbar and review actions, help text, capture providers, capture-only route state and notices, form and style assets, publish/preview/config/attachment/status endpoints, facade methods and refresher startup/shutdown. Remove only the capture-specific code in shared navigation, modal and image-review paths. Transfer Restart/template-publication dialog styling to its surviving owner before deleting the capture stylesheet.
- Trace each `task_context` and `task_*` reader before removal. Retain ordinary page/workspace/selection links and any active universe scoping, especially Batches and Narrative. An old Return to Zet URL with obsolete fields should open a valid workspace or its existing fallback without an exception or an unexpected universe change. Leave existing local draft storage untouched.
- Acceptance and validation. Use a disposable Playwright smoke check in the isolated fixture for toolbar, Image Generation, Narrative candidate review, Batches, an old capture URL and the Restart dialog. Verify absent capture controls and zero dashboard traffic to `/api/tasks`, and check retired dashboard endpoints return 404. Exercise existing Image Generation and Narrative/character review scenarios through the final baseline.
- Status. Complete.

### WP3 - Remove the legacy story Git paths

- Dependencies. WP2 for shared shell edits.
- Files and interfaces. `zet/app.py`, `zet/web/app.py`, `zet/services/story_service.py`, `zet/models/{story.py,__init__.py}`, `zet/web/templates/index.html`, `zet/web/static/{zet.js,zet.css}`, and the story-Git fragments in `Archive/scene-builder/{app-facade.py,web-routes.py,dashboard-panels.html,dashboard-retired.js,zet/services/story_service.py}`.
- Remove the constant-false facade, unused result model/imports/serializer, story Git payload reads and field, stale warning and action UI. Keep the story/scene list response data and existing 410 for retired write paths. In the archive remove Git helpers, route/UI excerpts, Git result fields and archive-only hooks that commit before deletion. Keep the non-Git excerpts and geometry/migration sources, and update the touched manifest hashes and archive note with the original source revision retained.
- Acceptance and validation. Search active code and archive for story Git command and payload remnants. Verify the story list and Narrative authoring still load and the old Git requests return 410 without spawning Git. Run the existing Narrative authoring and Zine scenarios through the final baseline and verify touched archive manifest hashes.
- Status. Complete.

### WP4 - Update owning docs and validate delivery

- Dependencies. WP1 through WP3.
- Files and interfaces. `Docs/GitHub_Task_Workflow.md`, `Docs/{INDEX,CODE_MAP,ARCHITECTURE,DATA_MODEL,INVARIANTS,DEVELOPMENT}.md`, `Docs/COMPONENTS/{DASHBOARD_UI,NARRATIVE,SCENE_BUILDER}.md` where affected, and `.github/{CODEX_WORKFLOW,SCHEDULED_PICKUP}.md`. Check live references in README/Tutorial and record observed checks in the plan. Record the retirement boundary in a short ADR linked from the code map and supersede only the capture portion of ADR 0008.
- Retire current capture and attention instructions. Preserve links to worker, deployment and template-recovery sections and historical validation. Document that issues and reviews still use GitHub directly, with settings and bridge contracts owned by the headless worker.
- Acceptance and validation. Run `npm.cmd run test:e2e` from the worktree with `ZET_WORKER_MODE=1`, `node --check` on changed browser scripts, Python syntax/import checks using verified Python 3 and `git diff --check`. Review the deletion diff, callers and stale-link search. Record actual results and move the plan to `plans/completed/` after implementation and validation.
- Status. Complete.

## Validation boundaries

The maintained baseline covers normal dashboard startup, character and Narrative review, Narrative authoring and Zines, and Image Generation. It does not directly cover removal of task traffic, historic URLs, worker transport or release recovery. Use the disposable checks above for those gaps. Use temporary state and mocked remote calls, with no new maintained scenarios, real GitHub publication, live Narrative run or Test/Production deployment during validation.

## Planning progress

Issue scope and dependencies were checked. Dashboard capture and attention routes, UI and services were removed. The authenticated worker bridge and release identity remain. Narrative and batch context capture hooks were removed while normal workspace routing and universe scoping were retained. The active story Git stub and offline Scene Builder Git excerpts were removed. Owning documentation and the archive manifest entries for touched files were updated. The approved E2E baseline and final checks are running before delivery.


## Final results

- Removed dashboard issue creation, evidence upload, status polling, capture controls, context providers and obsolete task route restoration. Normal workspace links, direct GitHub usage, local To Do and active review/Inventory behavior remain.
- Preserved the authenticated scheduled worker protocol, state repository, project board synchronization and Restart/template publication controls. Moved local checkout revision and commit timestamp lookup into RuntimeIdentityService. Initialized configured trusted users and quota reserve before publishing the worker bridge.
- Removed active story Git reporting stubs and archived legacy Story Git transport/UI excerpts. Updated touched archive manifest hashes.
- Updated issue workflow, architecture, component, data, invariant and testing documentation. Added ADR 0092, which supersedes the dashboard capture portion of ADR 0008.
- Validation: the approved 20-scenario E2E baseline passed; Python compileall, changed browser-script Node syntax checks, touched archive hash checks and git diff --check passed. No live Narrative or deployment checks were run.
- No saved user reports, evidence, drafts, libraries, story data or runtime records were deleted or migrated.

Status: complete, ready for PR review.
