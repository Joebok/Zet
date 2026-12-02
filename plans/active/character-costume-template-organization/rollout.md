# Persistent rollout remains pending

Local implementation and isolated validation are complete. Neither persistent library
has been modified. All 50 current source hashes match their earlier dry-run manifests.

## Runtime prerequisite

Active-release inspection found these installed releases lack the new layout reader:

- Test: `75711fba5483d670e78684379ecfc25d125b3fa5`.
- Production: `a4e8bf3a4487fac5af5906a276d756e9080d2c6e`.

Publish and deploy compatible code through the separately authorized release workflow
before applying either migration. Joe has authorized code publication, Test deployment and the 23-master Test migration. Production rollout remains separately gated.

## Concrete migration artifacts

Machine-local evidence lives under ignored `test-results/template-layout-baseline/`.
Each directory contains a manifest, unified diffs, exact backups and proposed bytes.
Refresh the report if any current master changes.

| Target | Masters | Evidence directory | Manifest SHA256 |
| --- | --- | --- | --- |
| Test | 23 | `test-review-ff73ef2e` | `077e38554882b4211aaa83d5bc844fa6fe5cf8129361cf9ebdb889037eeb9b60` |
| Production | 27 | `production-review-7a835fd7` | `b315b18ab862dd7360f248e8e3ab2e8b4e1f5b5906f716d7d7470e8f8589f56d` |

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

## Observed validation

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
  prepared responses. No live model or persistent-library write ran.

The plan stays active until compatible rollout and both approved migrations complete.

## Pre-publication review

Review repaired optional empty-role compatibility for older wizard drafts and converted layout failures into editor diagnostics. The existing Character Wizard/editor pair passed again (2 tests, 13.4 seconds). Publication and Test rollout results will be recorded after execution.
