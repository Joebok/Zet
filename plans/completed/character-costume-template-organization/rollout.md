# Character and costume template rollout complete

Implementation, validation and both approved migrations are complete: 23 Test masters and 27 production masters, 50 total.

## Runtime prerequisite and initial observations

Before rollout, active-release inspection found these releases lacked the new layout reader:

- Test: `75711fba5483d670e78684379ecfc25d125b3fa5`.
- Production: `a4e8bf3a4487fac5af5906a276d756e9080d2c6e`.

Publish and deploy compatible code through the separately authorized release workflow
before applying either migration. Joe has authorized code publication, Test deployment and the 23-master Test migration. Joe subsequently authorized production deployment and migration, which are complete as recorded below.

## Concrete migration artifacts

Initial machine-local review evidence lives under ignored `test-results/template-layout-baseline/`. The applied Test manifest, exact backups, proposed bytes, diffs and completed journal were also copied to the durable Test runtime state directory `C:/Users/Joe/Projects/Zet_Runtime_Test/state/template-migrations/character-costume-layout-20261202`. All 23 backup/proposed hashes and the manifest digest were reverified there. Use that durable copy for future restore.
Each directory contains a manifest, unified diffs, exact backups and proposed bytes.
Refresh the report if any current master changes.

| Target | Masters | Evidence directory | Manifest SHA256 |
| --- | --- | --- | --- |
| Test | 23 | `test-heading-preserved-review` | `cd135d8ce7c64722bf6334840a85600f499f491411c28b4da0863ce78f1f0e04` |
| Production | 27 | `production-heading-preserved-review` | `b570d365588302f46b2d661f70b10fd191e195b485b74b619a339e2343c1d22e` |

## Tool use

Run `python3 -B -m zet.scripts.migrate_character_templates --help` for exact options.
`report --library-root <root> --evidence <new-directory>` stages evidence outside the
library. The evidence directory must not already exist.

After compatible deployment, manifest approval and writer quiescence, use `apply`
with the exact library root and evidence directory, `--approved-manifest-sha256`,
`--runtime-state`, `--queue-root`, `--compatible-runtime` and `--writers-quiesced`.
Runtime state is the target runtime's state directory; queue root is its configured
queue directory. The tool takes the existing template change and promotion fences.

`resume` rechecks bytes and completes the same apply after interruption. `restore`
uses verified backups and refuses later human edits. Journaled atomic per-file writes
avoid claiming multi-file atomicity. Verify Test's current-master counts and representative
editor/preview/completed-record behavior before requesting production approval.

## Initial isolated validation

- Five focused existing E2E scenarios passed; all 20 approved scenarios passed in
  2.2 minutes. A final two-scenario Character Wizard/editor rerun passed after the
  alias/save integration change.
- 88 final generation/analysis/review and ordered-reference comparisons passed across
  four pipelines, eight views and supported costume modes. Rotation is generation-only.
  Declared analysis checks used the preview context directly because the existing
  preview wrapper expects a generation manifest; that unrelated behavior was unchanged.
- Real copied-reference Body transport matched exactly. Same-phase/source FRONT and
  phase-change FRONT Head prompts matched before/after conversion.
- All 50 masters passed logical-content and view/mode applicability comparisons.
  Independent head/body defaults and malformed-role rejection passed disposable checks.
- Disposable migration checks passed apply, no-op reapply, interrupted resume, restore,
  later-edit refusal, physical source/role editing, and unchanged frozen input and
  selected/locked record bytes. Existing E2E verifies application publication using
  prepared responses. These initial isolated checks used no live model or persistent-library write; the later authorized Test migration is recorded below.

Both approved migrations are complete; the plan is archived with its validation evidence.

## Pre-publication review

Review repaired optional empty-role compatibility for older wizard drafts and converted layout failures into editor diagnostics. The existing Character Wizard/editor pair passed again (2 tests, 13.4 seconds). Publication and rollout results are recorded below.

Review also fixed an overbroad heading-removal expression. Refreshed previews preserve identity/expression/scene headings outside merged groups. Original source hashes are unchanged.

## Test deployment and migration (2026-12-02)

PR #85 merged as `19aef4814d7f2dd83c2f81cb8590d768c0f749c6`. The normal Test updater ran all 20 approved E2E scenarios successfully (2.3 minutes), then deployed that exact release. Test dashboard and harvester were stopped for the approved migration and restarted afterward. The journal records 23 completed atomic replacements for manifest `cd135d8ce7c64722bf6334840a85600f499f491411c28b4da0863ce78f1f0e04`.

Post-migration editor loads for all 23 masters have zero diagnostics. A fresh Dressing FRONT prompt compiles without guide/role-heading leakage. A representative completed selected/locked candidate retained its exact container bytes, captured prompt, ordered render inputs, Inventory ID and both image hashes. The existing image endpoint still serves it. Browser smoke opened character and costume templates without page errors or saves; screenshots were inspected. A subsequent dry-run reports all 23 masters unchanged/compliant. Production's 27 preimages remain unchanged.

Final review also repaired shared-template section loading and canonical logical-role source positions in SourceEditorService. Disposable shared-section load checks and the existing editor E2E scenario passed. That follow-up merged in PR #86 and deployed to Test as `aa175c8a2f6a0897b0f2981fe7cbe47427c3ba46`. Its fresh 20-scenario release suite passed in 2.3 minutes.

Machine-local evidence: `live-test-verification.json`, `live-ui-verification.json`, `live-character-editor.png`, `live-costume-editor.png`, and `test-post-apply-report/` under `test-results/template-layout-baseline/`. Backup and journal files remain in the Test evidence directory listed above. At that Test checkpoint, production deployment and migration had not yet run.

## Final Test sign-off

Final Test revision: `aa175c8a2f6a0897b0f2981fe7cbe47427c3ba46`; health and active-release identity agree, with boot `10e80e8f0d5344f98a2bce86081de23a`. All 23 migrated masters match the reviewed postimages and load without diagnostics. Fresh Dressing prompt compilation, exact completed-container/image preservation, and no-save browser smoke passed again on this final release. Both canonical Character/Costume logical-role links report their physical source positions; shared Character logical-section loading works through the deployed API.

The existing canonical-costume confinement guard still rejects direct API editing of the repository's shared `Costume_Template.md`; its role extraction was checked locally and normal canonical costume editing passes. Shared template maintenance remains repository-owned. No broader editor permission change was made.

The final release suite emitted one nonfatal Windows PermissionError while resuming an isolated fixture workflow; all 20 scenarios passed and live Test checks were clean. No live model/render check or new permanent test scenario was added.

At Test sign-off production was still unchanged. The subsequent authorized production rollout is recorded below. Test backup/restore evidence remains in its durable runtime state directory.

## Production completion (2026-12-02)

Joe authorized production deployment and migration. `Update_Release.ps1` deployed merged revision `35204f2f6cbcc1d910fa786682dda26b1214d7c1` after its fresh approved 20-scenario E2E suite passed (2.5 minutes) and release/template guards passed. Deployment operation: `cd20d58b45ab49fb94d1c2ea222fb284`.

All 27 production masters matched the reviewed preimages and had zero editor diagnostics before migration. Exact original backups, proposed bytes and diffs were copied to `C:/Users/Joe/Projects/Zet_Runtime/state/template-migrations/character-costume-layout-20261202` and hash-verified. The approved manifest SHA256 is `b570d365588302f46b2d661f70b10fd191e195b485b74b619a339e2343c1d22e`.

After the compatible release was healthy, the managed production dashboard and harvester were stopped using their recorded configuration/process identities. The deployed migration CLI applied all 27 masters under the template write fences, then the managed runtime launcher restarted production and its harvester. The durable journal records all 27 completed replacements. Test remained healthy throughout.

Final production revision: `35204f2f6cbcc1d910fa786682dda26b1214d7c1`, boot `9da47dfa0b534b6eb2518c376e8eb1b3`. All 27 postimages match the approved hashes and load in the deployed editor without diagnostics. A new canonical Dressing FRONT prompt compiles without guide/role-heading leakage. The sampled selected/locked Tsaeytte candidate's entire container file, captured prompt, render request, Inventory ID and both image hashes remain exact. The image endpoint still serves the original image. Production character/costume editor browser smoke passed without page errors or saves; screenshots were visually inspected.

A post-apply dry-run reports all 27 production masters unchanged/compliant. Test's 23 masters remain at their reviewed postimages and Test remains healthy on `aa175c8`. Machine-local production verification evidence and screenshots are under `test-results/template-layout-baseline/production-*`; durable backups and journal are in production runtime state as above. The comparison harness reads UTF-8 explicitly, matching production storage.

Both libraries are migrated, all work packets are complete, and no implementation or rollout blockers remain. No permanent test scenario, dependency declaration, live model/render check, frozen input, archived/deleted source or image was changed by the migration. Future rollback to a pre-grouping reader requires restoring the matching verified master backups first.
