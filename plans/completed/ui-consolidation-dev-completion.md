# Complete UI consolidation with isolated Dev evidence

Completed with recorded evidence limits, 2026-12-06. This follow-up closes the remaining UI verification findings from the [committed UI consolidation plan](../completed/ui-consolidation/implementation.md). The original WP01-WP34 and their historical evidence remain the delivered baseline.

## Goal and scope

Verify the remaining desktop and landscape tablet concerns against current code, fix reproduced UI defects, and produce a clear final disposition. Use the authorized worktree Dev environment to work with realistic copied data without waiting for Test deployment.

- Reconcile the original findings with current source, subsequent fixes, and retained evidence. Historical pending labels do not establish current failures.
- Verify Recent Renders navigation, selected route labels, and return navigation, including direct entry and refresh.
- Verify Story and Scene context visibility with long names at landscape tablet size while keeping candidate actions usable.
- Check the shared candidate review tasks and the latest Costume Wizard action fix on copied data. Render new images only when an unresolved workflow defect requires it.
- Retain explicit evidence limits for physical tablet input and the previously intermittent Reconstruction report-write warning.
- Update affected knowledge and close this follow-up after all in-scope findings have evidence or an agreed disposition.

Image Inventory-specific work remains assigned to its separate effort. Joe selected UI work only on 2026-12-06. Costume image quality differences, such as extra straps, necklace detail, and uncertain ear visibility, remain recorded observations; correcting those assets is outside this follow-up.

## Current repository evidence

- Planning baseline: clean checkout at `980f3dc2` (`Documentation cleanup`). All earlier work is committed. Start implementation from the latest committed revision and record it anew.
- [Current maintenance routes](../../Docs/CODE_MAP.md#current-maintenance-routes) and the [Dev guide](../../Docs/DEV_ENVIRONMENT.md) own current tooling and boundaries.
- `RESPONSIVE_TOOL_PAGES` in `zet/web/static/zet.js` already includes Recent Renders. Its menu renderer assigns the matching selected route. UI-23 needs browser evidence before further changes are justified.
- The responsive header rules in `zet/web/static/zet.css` already provide compact layouts. UI-24 needs realistic long-name screenshots and task checks against current code.
- The old Costume Wizard refinement blocker was fixed and verified on Test `75711fba`; AI Queue identified both authoring and render models. It does not require repeating the old AI run to establish that historical result.
- Zet_Tester `run.mjs` currently requires `active_release`, a release directory, `config.runtime.toml`, and matching health revision/boot/instance. Its existing `tester.evidence.toml` points to Test port 8082. Merely replacing its port is insufficient for Dev.
- The Dev feature has passed isolated process, staging, preparation, and prepared-result checks. The guide explicitly leaves real provider execution as a first-use check. This work does not require replaying copied pending jobs by default.

## Execution approach for review

```text
Committed Zet baseline + read-only source data
                    |
              stage into Dev
                    |
       private library + queue + runtime
                    |
     current worktree UI checks and fixes
                    |
      retained screenshots and findings
                    |
           final disposition and docs
```

### Dev session boundaries

Create one `codex/ui-consolidation-dev-completion` worktree. Use a verified Python 3 interpreter and the existing declared dependencies. Select the source config and universe from current records rather than copying historical drive paths from this plan.

Prefer one `stage-universe` session for this cross-page review because it needs Recent Renders, Narrative story context, and saved Wizard drafts together. Focused `stage-narrative-target` or `stage-character-container` sessions are suitable for a later isolated reproduction only when their dependency manifests include the required state. A focused Character container copy does not promise to include Wizard drafts.

Use `inspect` before launch. Check missing dependencies, catalog bindings, completed images, rebased paths, and selected source scope. Do all staging before first launch. Leave copied pending jobs and continuations unactivated so preparation cancels their copied execution state. Create fresh Dev jobs through the UI only if needed.

Launch with the documented CLI and selected worktree. Use its returned loopback URL, private queue, runtime, and session config. Preserve source library and queue data read-only. Downtime rendering and scheduled video exports stay disabled. AI_Proxy code and shared configuration changes require discussion if they become necessary.

## Luna sized work packets

### D01 - Reconcile remaining findings and choose copied data

- Dependencies: acceptance of this follow-up plan as a whole.
- Files/interfaces: this plan; original `review.md` findings UI-23/UI-24; current maintenance routes and owning browser modules.
- Work: record implementation revision and source data choices; map each remaining item to current evidence, a needed check, or an existing deferral. Select one populated Recent Renders state, one long-named story/scene with reviewable images, and a saved Wizard draft if available.
- Acceptance: a short disposition table contains no ambiguous historical pending items. Image quality and Inventory exclusions are explicit.
- Validation: targeted source and retained-record reads only. No new rendering or deployment.

### D02 - Stage and verify the isolated review session

- Dependencies: D01.
- Files/interfaces: documented `zet.scripts.dev_environment` CLI, generated session config and `session.json`; evidence directory outside source creative data.
- Work: stage the selected universe, inspect dependencies, launch the selected worktree, and record actual session root, port, private runtime/queue, code revision, dirty state, health boot, and universe. Do not activate copied jobs. Preserve stage manifests and the relevant source-copy hashes.
- Acceptance: dashboard data is sufficient for the chosen checks; all writable roots are inside the managed Dev destinations; Dev health identifies the launched worktree/session. Missing data is resolved by a new documented source copy or an explicitly recorded limitation.
- Validation: `stage-universe`, `inspect`, `launch`, then read-only health/config checks using actual returned paths. Do not change the Dev feature to bypass a missing dependency.

### D03 - Bind Zet_Tester evidence to Dev identity

- Dependencies: D02.
- Files/interfaces: sibling `Zet_Tester/run.mjs`, its existing evidence metadata owner discovered from callers, README, and a separate disposable Dev runner config.
- Work: add a bounded explicit Dev target path if the current runner still lacks one. Validate the actual managed session manifest, session config, runtime, loopback URL, worktree revision/dirty state, boot, and universe. Preserve Test's existing release checks. Tag every capture as Dev; never fabricate a Test active-release record. Record enough source/diff identity to distinguish captures before and after local edits, and refresh identity after restart.
- Acceptance: the runner accepts the matching managed Dev session, rejects a mismatched config/instance/boot, and labels its evidence accurately. Existing Test configuration stays intact. Prefer existing configuration fields and modules over parallel runner implementations.
- Validation: JS syntax plus disposable matching/mismatched identity checks and one read-only browser capture. No permanent test or scenario addition. If integration is more extensive than this packet, record the concrete problem and use the existing Playwright capture tools for immediate UI evidence rather than disabling identity validation.

### D04 - Verify and close Recent Renders navigation

- Dependencies: D02 and D03, or the documented capture fallback.
- Files/interfaces: `zet/web/static/zet.js`, relevant shell markup/CSS only if a defect reproduces; original UI-23 disposition.
- Work: inspect direct entry, current selected label, refresh, workspace switching, review/viewer entry, Open board, and return navigation with populated copied records. Capture desktop and 1133x610 landscape. Correct only reproduced menu/route/state defects.
- Acceptance: Recent Renders has a visible selected label; intended boards and viewers open; return navigation preserves meaningful context; no horizontal overflow or obscured primary actions.
- Validation: existing approved Character/Narrative scenario only if affected behavior warrants it; syntax on changed JS; disposable UI checks and screenshot inspection. No AI work is needed for completed-image navigation.

### D05 - Verify and close Story/Scene context layout

- Dependencies: D04.
- Files/interfaces: shared header markup, `zet.js`, `zet.css`, `narrative.js`/`narrative.css` only as supported by the reproduced cause; original UI-24 disposition.
- Work: inspect populated Story and Scene routes with long names at full desktop and 1133x610 landscape. Make the current story and scene identifiable, using available width and a readable full context label if a select cannot display the full name. Verify changing context reaches the right scene and preserves existing draft guards.
- Acceptance: active context can be identified without guessing from identical truncated prefixes; header/menu controls fit; render queueing and candidate review/select/lock actions remain reachable in a short landscape viewport. Full-screen zoom and navigation remain usable.
- Validation: focused existing Narrative scenario when layout or interaction changes; changed JS syntax; disposable context/overflow and completed-image checks. Any selection/lock mutation uses only Dev copies. Record measured viewport and visible content.

### D06 - Final task checks and closure evidence

- Dependencies: D04-D05.
- Files/interfaces: this plan, original finding disposition links, `Docs/Testing.md`, affected component docs; retained Dev evidence and manifest.
- Work: perform representative candidate review, select, lock, and available render-queue controls on Dev copies; verify the section-specific Wizard controls on a retained draft. Use prepared results for routine transport checks. If actual inference is necessary, submit one fresh scoped Dev request through the private proxy and record completion/error and provider model. Do not make provider replay a new completion requirement.
- Work: retain the old Reconstruction write warning as a historical observation unless it recurs during an in-scope task. If it recurs, record writer/error/job evidence and investigate the current owner before proposing a fix; do not change ACLs speculatively.
- Acceptance: every remaining UI finding is verified fixed, disproved on current code, or explicitly deferred for a stated reason. Each evidence item identifies Dev, code/session/boot/universe, viewport, and task state. Separate preexisting image-quality differences from UI defects. Physical tablet results are described only for actual device work.
- Validation: smallest relevant approved scenarios after each code change, then one final `npm.cmd run test:e2e` if application behavior changed; `git diff --check`; final diff review. If only documentation/evidence changed, do not rerun the whole suite without a new concern. Stop the Dev session after recording evidence; retain its manifest and evidence outside any reset target. Archive this follow-up only after its acceptance results are recorded.

## Commands and evidence policy

Use the exact CLI forms in [DEV_ENVIRONMENT.md](../../Docs/DEV_ENVIRONMENT.md); these placeholders are intentional until D01-D02 identify the current source and generated session:

```powershell
<verified-python3> -B -m zet.scripts.dev_environment stage-universe --source-config <source-config> --universe <universe-id>
<verified-python3> -B -m zet.scripts.dev_environment inspect <session-path>
<verified-python3> -B -m zet.scripts.dev_environment launch <session-path> --worktree <selected-worktree>
<verified-python3> -B -m zet.scripts.dev_environment stop <session-path>
```

Inspect pixels as well as DOM geometry. Use desktop and landscape tablet as the required profiles. A physical tablet check can add confidence when available; its absence is documented and does not erase Joe's already completed gesture acceptance. Portrait is outside the agreed acceptance target.

The approved scenario inventory remains owned by [Testing.md](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23). Keep all new checks disposable. No deployment, commit, push, or external write is required by this plan; Dev evidence must not be labeled as Test or Production evidence.

## Documentation impact

Maintain one current result table here and link it from the historical UI review, preserving recorded old-release results. Update `Docs/Testing.md` for actual observed checks and `Docs/COMPONENTS/DASHBOARD_UI.md` only if behavior changes. Update the code map only if ownership or significant entry points move. Update the Dev guide or Zet_Tester README if their supported evidence integration changes.

## Scope decision and open questions

**Complete UI work only.** Joe selected this scope on 2026-12-06. Keep costume image differences as observations and exclude creative asset correction. An AI request may still be used when necessary to verify an in-scope UI workflow, without creating an image-quality acceptance target.

No product scope questions remain. Joe accepted the whole plan and requested implementation on 2026-12-06.

## Implementation progress

Joe extended implementation authority on 2026-12-06 to fix issues encountered during first Dev use and improve its efficiency. Additional packets precede resuming D02-D06:

### D02a - Prepare real-world copied records safely

- Files: `dev_environment_preparation.py`, Dev guide and testing notes.
- Work: distinguish compiler source provenance and local Wizard image URLs from executable filesystem destinations; retain original source evidence in Dev and reject external output destinations. Reuse the staged session after verifying no preparation changes were published.
- Acceptance: real staged data prepares and launches; historical evidence remains recorded; executable path isolation still holds.
- Validation: disposable provenance/URL/unsafe-output checks, real session launch, approved E2E baseline after related changes.

### D02b - Reduce unnecessary staging work

- Files: `dev_environment_service.py`, `dev_environment.py`, Dev guide.
- Work: provide an explicit option to omit the universe's archived `deleted` directory for active UI work, record that omission in the manifest, retain existing default full-copy behavior, and explain session destinations and ID constraints.
- Acceptance: opted-in copies omit archives and retain active records; default callers preserve full-copy behavior; source data stays read-only.
- Validation: disposable source fixture staging in both modes, manifest checks and source hash preservation.

- D01 complete: selected the populated Test `ZetTester` universe through its current `config.test.toml`, with source reads only. Registered worktree `C:/Users/Joe/Projects/Zet-ui-completion` on branch `codex/ui-consolidation-dev-completion`, baseline `980f3dc2`.
- D02 blocked at launch: staging session `uicompletion20261206` completed, 10,547 files / 3631.9 MiB, zero reported missing dependencies and zero held jobs/workflows. Destination is `E:/Zet/Zet_Library_Dev/sessions/uicompletion20261206/lib/ZetTester`. No copied jobs activated. A first human-readable session ID was rejected before copying because IDs must be alphanumeric and at most 24 characters.
- Launch preparation rejects `source_path` pointing to `Zet_Runtime_Test/releases/827fbc30.../Config/Prompt_Templates/body_reference_v2.md` inside an archived `deleted/20261112_152434_580574_Luna-RZ_Adult_phase/.../prompt-previews/FRONT/Prompt_Source_Map.json`. Five archived source-map documents reference that release. The recursive typed-path pass validates all copied JSON, including historical prompt provenance. It fails before publishing preparation changes or starting processes; session remains ready/unprepared. Preserve the staged session for diagnosis.
- Proposed prerequisite correction, requiring a scope decision: trace archived and current prompt source-map consumers, distinguish read-only provenance from executable paths in the Dev preparation owner, and add a disposable representative check that launch can retain historical source evidence while external executable destinations still fail. Do not remove all path checks or rewrite recorded production provenance merely to launch. Files: `dev_environment_preparation.py`, current reference-field owner if needed, Dev guide/testing notes. After correction, retry this session only if its preparation remains unpublished; otherwise restage. This is a Dev preparation change beyond the planned UI fixes.
- D03 approach: use the packet's capture fallback. `run.mjs` assumes Test release filesystem and health identity; direct use of the existing Zet_Tester `evidence.mjs` collector preserves these guards. A disposable Playwright driver will validate Dev identity and attach session/revision/boot/diff metadata. No sibling project source change is needed for this completion pass.

### Evidence behind the costume scope choice

These observations do not establish a regression caused by the UI consolidation. The final Wizard accessibility commit `75711fba` added two section-specific `aria-label` attributes; it did not change render submission or compilation. The follow-up also changed costume wording and generated a fresh image, so it was not a controlled comparison of software versions.

| Observation | When it was recorded | Current disposition |
| --- | --- | --- |
| Embroidery placement and blouse length | Original November 26 workflow renders, before the final accessibility fix | Earlier source and image fidelity differences. Subsequent source clarification and fresh Dressing outputs met the correction criteria. Conflicting reference/text instructions explain part of the difficulty; this does not prove the original rendering cause. |
| Weak neckline ruffle | First render of the separate private provenance draft on `3c6d66a` | Stronger section wording produced a visibly scalloped ruffle on `75711fba`. Resolved for that private render. |
| Pointed ears not visible | First private provenance render on `3c6d66a`, before the accessibility fix | Unresolved identity observation for that image; the later report did not reassess ears. |
| Extra diagonal hip straps | Second private render after the neckline wording refinement on `75711fba`; absent from its prior private image and source | A newly observed difference in the regenerated image. No evidence ties it to the UI code change. |
| Indistinct layered necklace | Latest private render review | Recorded image detail limitation. The reports do not establish its first occurrence or cause. |

The relevant source reports are indexed in [Testing.md](../../Docs/Testing.md#costume-wizard-neckline-refinement-and-render-provenance-2026-11-26). These image observations are retained for separate asset-fidelity work if requested.

## Planning validation

Read current maintenance routes, Dev documentation and CLI, responsive menu/header source, Zet_Tester release guards, the approved test inventory, and historical plan results. No data was staged, application launched, provider request submitted, or implementation changed while planning.

## Final implementation results

The progress entries above retain the encountered launch failure; D02a resolved it without restaging or bypassing output isolation. No implementation blocker remains.

| Packet | Result |
| --- | --- |
| D01 | Complete. Reconciled current source and selected populated Test data. |
| D02 | Complete. Staged 10,547 files / 3631.9 MiB under the authorized Dev root, prepared 1,727 documents and cancelled 116 copied active states. Launched private processes successfully, then stopped them. Session retained. |
| D02a | Complete. Historical external compiler references became inert evidence with originals retained; local Wizard URLs were recognized. External executable destinations and traversal remained rejected. |
| D02b | Complete. Added explicit `--exclude-deleted`; disposable checks covered both modes, recorded omissions and source hash preservation. For this universe it would omit 3,291 files / 859 MiB. Added preparation progress output and destination documentation. |
| D03 | Complete via approved fallback. Used unchanged Zet_Tester evidence collector from a disposable Playwright driver, validating the actual Dev health instance/revision and recording session, boot, worktree diff and universe. Test runner guards unchanged. |
| D04 | Complete for route/label finding UI-23. Direct entry, return and refresh showed Recent Renders at desktop and landscape, without overflow. Copied data exposed no reviewable latest-image row, so row-specific actions were not exercised again; historical row evidence remains revision-specific. |
| D05 | Complete. Reproduced UI-24 and removed the desktop selector cap at compact widths. Both selected names became fully visible in 400px controls at 1133x610. Desktop unchanged. |
| D06 | Complete with limits. Fresh copied-scene viewer zoom/reset/close passed on desktop and landscape. Approved prepared-result scenarios passed selection/locking, Wizard and queue workflows. Physical hardware, real inference and the absent Recent Renders row state were not newly tested. No creative image correction or Inventory work added. |

Validation: full approved E2E suite 20/20 (2.4 minutes); focused Narrative journey after CSS change 1/1 (25.9 seconds); Python syntax and `git diff --check`; disposable safe-path/provenance/URL and staging-mode checks. Five representative source image hashes still matched the staging manifest. Test/Production source data was not written by this work. Early harness errors were corrected and are recorded in Testing.md. No maintained tests, dependencies, commits or deployments were added.

Retained evidence: `C:/Users/Joe/Projects/Zet/.codex_tmp/ui-completion/header-fixed` for long-name comparison and `final-tasks` for the final copied-scene viewer tasks. Both use explicit Dev metadata. Dev session `E:/Zet/Zet_Library_Dev/sessions/uicompletion20261206` is stopped; its source manifest and originals remain available. Reproducing historical pending provider jobs remains outside this UI completion pass.
