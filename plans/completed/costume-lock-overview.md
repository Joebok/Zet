# Restore costume locks in Character Overview

Status: complete, implementation and isolated validation passed; review delivery pending.
Related issue/specification: Joe's direct report in this chat, 2026-12-07. No issue number supplied; no issue or board writes made.
Branch: `codex/costume-lock-overview-plan`.
Worktree: `C:/Users/Joe/.codex/worktrees/costume-lock-overview/Zet`.
Investigated revision: `3e71fc39`, fetched `origin/main` on 2026-12-07.

## Goal

Make Character Overview display the current published Costume-Dressing locks that
already appear on their Candidate Boards and in Inventory. Preserve the existing
selected candidates, symbolic Inventory IDs, locked image bytes and prompts.

This is a code correction. The inspected records do not require library repair,
index rebuilding, lock reconciliation, relocking, regeneration or schema changes.
Joe approved implementation after requesting a commit and draft PR for review.
Deployment remains subject to separate approval.

## Current behavior and diagnosis

The reported example is [Moonsea / Tsaeytte / Adult / Canonical Adventure Gear / FRONT](https://zet.schonbok.net/?page=character-asset-container&character=Tsaeytte&phase=Adult&universe_id=Moonsea&pipeline=costume-dressing&view=FRONT&costume=Canonical_Adventure_Gear).

- Saved container: `_state/CharacterAssetContainers/Tsaeytte/Adult/costume-dressing/Canonical_Adventure_Gear/container.json` under the Moonsea universe.
- FRONT selects locked Final candidate `f89c4700d56e41a1874ad575a6f1e733`, physical slot 2.
- Inventory ID: `e154a6af-60bf-46c3-8245-8976b8259e8b`.
- The approved catalog row has the matching container/view owner, candidate and
  `images/e154a6af-60bf-46c3-8245-8976b8259e8b.png` lock path. The image exists and
  its SHA-256 matches the candidate's recorded hash. No publication is pending.
- `LocalAssetSourceService.list_sources` returns the current lock with
  `base_costume = "Canonical_Adventure_Gear"`.
- `LocalCharacterOverviewService.overview` builds its source lookup using that
  slug, but looks up the group using `"Canonical Adventure Gear"`. It therefore
  emits `locked: false` and an empty thumbnail URL.
- `thumbnail` and `image` already compare slugs consistently and resolve this
  image. The browser never receives the thumbnail URL because overview matching
  fails first. `character_hub.js` renders the returned empty state correctly.
- Commit `6d7df3ce` (outerwear overview/prompt fix, PR #162) removed underscore
  conversion from the source lookup, while retaining it on the group lookup.
  This is the confirmed introduction of the asymmetric comparison.

Read-only inspection of immediate universe roots found:

| Universe | Selected locked Dressing views | Hidden by key mismatch | Affected costume scopes | Catalog/file/owner discrepancies checked |
| --- | ---: | ---: | ---: | ---: |
| Moonsea | 28 | 22 | 7 | 0 |
| Space | 30 | 13 | 3 | 0 |
| ZetTester | 0 | 0 | 0 | 0 |

All 58 selected locked views were also passed through the actual source and
overview services with read-only SQLite connections. All image resolvers and
thumbnail source resolvers succeeded; exactly 35 overview cards were false.
Thumbnail generation was replaced in memory by a no-write return of its resolved
source. This validates resolution, not HTTP transport or generated thumbnail bytes.
The 23 remaining overview cards matched correctly.

Affected Moonsea scopes: Tsaeytte Adult `Canonical_Adventure_Gear`, `Romulan_Dress`;
Tsaeytte Youth `Forest_Nightgown`, `School_Outfit`, `Woodland_outfit`; Valindia Adult
`Crop_Top`, `School_Outfit`. Affected Space scopes: Mia Adult `Space_Suit`, Syn
Adult `Crop_Top_and_Skirt`, Vess Adult `Space_Suit`. These are 10 character/phase/
costume scopes across five characters. Single-word examples such as Tsaeytte Adult
`Catsuit` and `RockStar` continue to work.

This is a bounded lock-projection audit, not a complete library integrity audit.
The externally hosted URL could not be opened through the web tool; diagnosis
uses authoritative local records and the fetched repository code, not an observed
production browser session or verified deployed revision.

## Desired behavior and acceptance

1. Tsaeytte Adult Canonical Adventure Gear FRONT displays the existing slot 2
   published image on Character Overview. Its thumbnail, full-image action and
   Candidate Board link refer to the same costume/view.
2. All current published locks whose base costume IDs contain underscores are
   visible, across characters, phases and universes. Single-word IDs still work.
3. Base-only and layered outfits remain distinct. A layer never borrows the
   base-only lock or another combination's lock. Saved empty combinations remain
   listed with empty cards, as required by the recent outerwear fix.
4. Non-Dressing cards and unavailable/unlocked-image behavior remain consistent
   with current source eligibility. No fallback to retired legacy locks is added.
5. `enable_downtime`, which derives unlocked views from `overview`, excludes
   these existing locks again. Verify its enrollment calls with a fake scheduler;
   do not dispatch downtime work or modify existing live enrollments.
6. Existing candidate selections, lock metadata, Inventory IDs and image bytes
   stay unchanged. Users do not need to relock or regenerate images.

## Architecture and impact

Ownership remains in `zet/services/local_character_overview_service.py`.
Use canonical scope identifiers for matching and human-readable labels only for
presentation. Introduce one small private identity-key helper in this existing
service, shared by overview matching and thumbnail/full-image row selection:
`(pipeline.casefold(), base_costume_slug.casefold(), outerwear_slug, view.upper())`.
Retain the current exact outerwear comparison and existing base-costume fallback
for rows lacking `base_costume`. Empty costume/outerwear values remain empty;
do not normalize them through a slug function that substitutes `Costume`.

This removes the one-sided display-name conversion and makes the three readers
follow the same matching rule. Do not change `LocalAssetSourceService`'s public
payload, catalog schema, source eligibility, publication logic or browser routes.
No new service, dependency, persistence mechanism or polling is needed.

Inspected adjacent consumers: CostumeService currently converts both sides
consistently for its asset counts; Turnaround groups the source rows directly;
Identity Keys resolve category keys. No corresponding mismatch was established
there, so changes to those consumers are outside this fix.

Affected callers are `overview`, `thumbnail`, `image` and indirectly
`enable_downtime`, exposed by the existing `/api/local/character-overview` route
family in `zet/web/app.py` and consumed by `zet/web/static/character_hub.js`.
The Candidate Board remains the authoritative workflow owner.

Documentation owners: `Docs/COMPONENTS/LOCAL_CHARACTERS.md` for overview identity
behavior, `Docs/Testing.md` for observed validation, and this plan for progress.
No code-map ownership move or significant new architecture decision is proposed;
an ADR or code-map rewrite is unnecessary unless implementation discovers one.
Read `Docs/INVARIANTS.md` sections 1, 3 and 5 and ADR 0049 when implementing.

## Invariants and constraints

- Live/Test sources remain read-only. Do not construct a normal ZetApp against
  the live configuration for diagnostic checks; startup/recovery can write.
- Preserve universe isolation, current-board ownership and approved-catalog/file
  eligibility. Do not make stale source metadata or saved checksum drift a new
  display or lock blocker; ADR 0045 continues to govern finished images.
- No permanent tests, scenario expansion or dependencies are approved. Use
  disposable probes plus existing approved E2E scenarios.
- Implementation, commit/push and draft PR publication are authorized by Joe's
  follow-up requests. Merge, Test/production deployment, library migration and
  creative-data changes remain outside the current authorization.
- The identity helper is local to the overview responsibility. Do not broaden
  this into a system-wide identity refactor.

## Implementation packets

### WP1 - Correct and unify overview identity matching

- Dependencies: Joe's implementation approval, received in this chat.
- Files/interfaces: `zet/services/local_character_overview_service.py` private
  identity helper and the three read methods; the Character Overview section of
  `Docs/COMPONENTS/LOCAL_CHARACTERS.md`.
- Work: implement the helper described above; use it on both sides of group/source
  matching and for thumbnail/image row selection. Keep saved combination discovery,
  template actions, labels, URLs and source availability rules intact.
- Acceptance: existing multiword locks match again; base-only/layered identity
  remains distinct; all three readers agree; no serialized data changes.
- Validation: create a disposable service probe under ignored
  `test-results/costume-lock-overview/verify_fix.py`; execute
  `$env:PYTHONPATH = (Get-Location).Path; python3 -B test-results/costume-lock-overview/verify_fix.py`.
  Cover a multiword base, a single-word control, empty combinations, two bases
  sharing a layer, two layers sharing a base, non-Dressing, unavailable/unlocked
  outputs, and mixed Draft/Final current locks. Check mocked downtime enrollment
  excludes locked views. Use a private fixture, not live writes.
- Status: complete; shared matching helper, component documentation and disposable
  service checks passed.

### WP2 - Verify transport and visible behavior, then finish documentation

- Dependencies: WP1.
- Files/interfaces: disposable checks under `test-results/costume-lock-overview/`,
  existing `tests/e2e/fast.spec.mjs` and Character management/source-consumption
  scenarios without permanent coverage changes, `Docs/Testing.md`, this plan.
- Work: in the isolated fixture, publish a costume lock and inspect overview JSON,
  thumbnail HTTP response, full-image response and Candidate Board navigation.
  Use the existing multiword `Test_Travel_Outfit` fixture and a temporary layered
  example. Inspect the rendered card and empty combination. Confirm protected
  metadata/image bytes are unchanged by overview reads. A small staged Dev copy
  may supply Tsaeytte's real example if needed, following `Docs/DEV_ENVIRONMENT.md`;
  do not render or enable downtime there.
- Acceptance: the reported visible failure is resolved in an isolated browser/API
  check, with matching identity across transport and service boundaries. Existing
  workflows pass. Review the diff for unnecessary changes and duplication.
- Validation: run `npm.cmd run test:e2e` (approved 20-scenario baseline), the
  disposable transport/browser check, and `git diff --check`. Existing S2 proves
  Dressing publication and board persistence; Character management only checks
  overview HTTP success, so neither alone proves this thumbnail regression.
  Re-run the read-only investigation probe after the fix if useful, updating its
  expected mismatch assertions to require zero hidden eligible locks.
- Documentation: record actual results and any limits, complete this plan and
  archive it under `plans/completed/` only after acceptance passes. Prepare the
  review handoff under the subsequently authorized delivery workflow.
- Status: complete; the approved baseline and disposable transport/browser check
  passed. Validation documentation updated and plan archived for review.

## Observed investigation validation

- `git fetch origin main`: passed; isolated branch starts at `3e71fc39`.
- Verified Python: `python3` reports Python 3.14.6. All probes used `python3 -B`.
- Disposable probe retained at
  `test-results/costume-lock-overview/investigate.py`; run from this worktree with
  `$env:PYTHONPATH = (Get-Location).Path; python3 -B test-results/costume-lock-overview/investigate.py`.
  Output is retained in `test-results/costume-lock-overview/evidence.json`.
  Both are ignored local investigation artifacts, not permanent tests.
- Probe passed catalog status/owner/candidate/path and file-availability checks
  for all 58 selected locked Dressing views, with no discrepancies. Sample SHA-256
  check passed for Tsaeytte Adult Canonical Adventure Gear FRONT.
- Actual-service reproduction passed for all 58 current Dressing source rows:
  35 missing overview images, 23 visible images, all full-image and thumbnail
  source resolvers successful, no missing overview groups. All SQLite connections
  were `mode=ro` with `query_only=ON`; no startup, queue, recovery or publication
  method was called.
- Initial audit query referenced a nonexistent `lock_candidate_id` column and
  failed read-only. It was corrected to the schema's `lock_candidate`; all results
  above come from the corrected successful run.
- At the investigation handoff, E2E/browser/HTTP and post-fix checks were planned
  and product code was unchanged. Implementation results follow below.

## Observed implementation validation

- `python3 -B test-results/costume-lock-overview/verify_fix.py`: passed.
  Private files and fake enrollment covered multiword/single-word IDs, distinct
  base/layer combinations, empty/unlocked groups, Draft and Final sources, all
  overview pipelines, absent/outside-universe images, legacy-shaped row fallback,
  pipeline/view/base case handling, thumbnail JPEG generation, source preservation
  and exclusion of locked views from downtime enrollment.
- The investigation probe was rerun with read-only SQLite and output saved to
  `test-results/costume-lock-overview/evidence-after.json`. All 28 Moonsea and
  30 Space Dressing locks now appear in overview; image/thumbnail source resolution
  also passed for all 58. No catalog/owner/path/file discrepancy was found.
- `npm.cmd run test:e2e`: all 20 approved scenarios passed in 2.3 minutes.
  Existing locked npm dependencies were installed by the approved setup hook;
  no dependency declarations or maintained scenarios changed.
- `node test-results/costume-lock-overview/browser.mjs`: passed against a private
  prepared fixture on port 8779. Verified overview JSON, thumbnail JPEG transport,
  exact original image bytes, separate base/layer publications, empty saved layer,
  decoded browser images, correct Candidate Board links and locked physical slot 2.
  Container JSON and image SHA-256 snapshots were unchanged by the reads/navigation.
- Inspected `overview-fixed.png` and `slot-2-fixed.png` under that ignored results
  directory. The fixture uses blue/green prepared images, not live creative data.
  The private fixture server was stopped after validation.
- Disposable harness corrections: its first fixture location was rejected because
  task workflow state cannot live inside a Git checkout; it was moved to a private
  OS temporary directory. Browser assertions were corrected to avoid a detached
  scroll target during initial refresh and to check the persisted Unlock control,
  rather than expecting the acknowledgement shown only immediately after locking.
  No product change was needed for these harness failures.
- `node --check test-results/costume-lock-overview/browser.mjs` and
  `git diff --check`: passed. Final source review found no unrelated behavior or
  serialization changes. `origin/main` was fetched again with no new divergence.

## Risks, alternatives and rollout

Canonical slug matching also preserves the outerwear distinction that motivated
PR #162. Reverting that PR or converting identifiers to display labels on both
sides would introduce unnecessary scope and weaker identity semantics.

The current audit found no damaged locks to repair. Any later missing or revoked
image should remain unavailable under existing rules and be investigated on its
own evidence. Do not run reconciliation or rebuild tools to address this defect.
Existing downtime enrollments are not automatically removed by fixing the
overview; inspect them only if separately requested or evidence requires it.

Once approved and implemented, deliver the validated code for review. Deployment
requires Joe's authorization; after an authorized deployment, refresh the overview
and verify the reported Tsaeytte slot 2 image. No library migration is expected.

## Progress and final results

Both packets are complete. `LocalCharacterOverviewService` now uses its private
`_image_key` helper for overview cards, thumbnail resolution and original-image
resolution. Local character documentation and testing evidence are updated.
The plan is archived under `plans/completed/costume-lock-overview.md`.

No library repair, creative-data write, live model/render, permanent test,
dependency change, merge or deployment was performed. Live production browser
acceptance remains unverified until Joe authorizes deployment. The implemented
candidate is ready for the requested commit/push and draft PR review handoff.
