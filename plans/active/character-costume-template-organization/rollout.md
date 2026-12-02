# Test rollout complete; production pending

Local implementation and isolated validation are complete. All 23 Test current masters have been migrated. Production's 27 current masters still match their original hashes.

## Runtime prerequisite and initial observations

Before rollout, active-release inspection found these releases lacked the new layout reader:

- Test: `75711fba5483d670e78684379ecfc25d125b3fa5`.
- Production: `a4e8bf3a4487fac5af5906a276d756e9080d2c6e`.

Publish and deploy compatible code through the separately authorized release workflow
before applying either migration. Joe has authorized code publication, Test deployment and the 23-master Test migration. Production rollout remains separately gated.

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

The plan stays active until compatible rollout and both approved migrations complete.

## Pre-publication review

Review repaired optional empty-role compatibility for older wizard drafts and converted layout failures into editor diagnostics. The existing Character Wizard/editor pair passed again (2 tests, 13.4 seconds). Publication and Test rollout results will be recorded after execution.

Review also fixed an overbroad heading-removal expression. Refreshed previews preserve identity/expression/scene headings outside merged groups. Original source hashes are unchanged.

## Test deployment and migration (2026-12-02)

PR #85 merged as `19aef4814d7f2dd83c2f81cb8590d768c0f749c6`. The normal Test updater ran all 20 approved E2E scenarios successfully (2.3 minutes), then deployed that exact release. Test dashboard and harvester were stopped for the approved migration and restarted afterward. The journal records 23 completed atomic replacements for manifest `cd135d8ce7c64722bf6334840a85600f499f491411c28b4da0863ce78f1f0e04`.

Post-migration editor loads for all 23 masters have zero diagnostics. A fresh Dressing FRONT prompt compiles without guide/role-heading leakage. A representative completed selected/locked candidate retained its exact container bytes, captured prompt, ordered render inputs, Inventory ID and both image hashes. The existing image endpoint still serves it. Browser smoke opened character and costume templates without page errors or saves; screenshots were inspected. A subsequent dry-run reports all 23 masters unchanged/compliant. Production's 27 preimages remain unchanged.

Final review also repaired shared-template section loading and canonical logical-role source positions in SourceEditorService. Disposable shared-section load checks and the existing editor E2E scenario passed. That follow-up merged in PR #86 and deployed to Test as `aa175c8a2f6a0897b0f2981fe7cbe47427c3ba46`. Its fresh 20-scenario release suite passed in 2.3 minutes.

Machine-local evidence: `live-test-verification.json`, `live-ui-verification.json`, `live-character-editor.png`, `live-costume-editor.png`, and `test-post-apply-report/` under `test-results/template-layout-baseline/`. Backup and journal files remain in the Test evidence directory listed above. Production migration and deployment have not run.

## Final Test sign-off

Final Test revision: `aa175c8a2f6a0897b0f2981fe7cbe47427c3ba46`; health and active-release identity agree, with boot `10e80e8f0d5344f98a2bce86081de23a`. All 23 migrated masters match the reviewed postimages and load without diagnostics. Fresh Dressing prompt compilation, exact completed-container/image preservation, and no-save browser smoke passed again on this final release. Both canonical Character/Costume logical-role links report their physical source positions; shared Character logical-section loading works through the deployed API.

The existing canonical-costume confinement guard still rejects direct API editing of the repository's shared `Costume_Template.md`; its role extraction was checked locally and normal canonical costume editing passes. Shared template maintenance remains repository-owned. No broader editor permission change was made.

The final release suite emitted one nonfatal Windows PermissionError while resuming an isolated fixture workflow; all 20 scenarios passed and live Test checks were clean. No live model/render check or new permanent test scenario was added.

Production's 27 current masters match the original preimages and its release remains unchanged. The overall plan stays active for separately approved production deployment and migration. Test backup/restore evidence is retained in the durable runtime state directory above.
