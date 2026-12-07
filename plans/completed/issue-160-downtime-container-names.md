# Costume and outerwear names in Downtime Rendering

Status: complete - implemented and validated for review handoff; merge/deployment require Joe.
Related issue: [Zet #160 - Show Costume and Outerwear names on Downtime Rendering page](https://github.com/Joebok/Zet/issues/160)
Review copy: [plan and approval request on the issue](https://github.com/Joebok/Zet/issues/160#issuecomment-7498318759); [approved rename extension](https://github.com/Joebok/Zet/issues/160#issuecomment-7498633136); [draft PR #161](https://github.com/Joebok/Zet/pull/161).
Prepared: 2026-12-07. Source baseline: `f4c0209a` (`origin/main`, includes merged issue #147).

## Goal

Show the canonical Costume name and, when present, Outerwear name for each
enrolled Costume Dressing container on the Downtime Rendering page. The names
must come from the current container templates so renames are reflected after
refresh. Other workflow rows keep their current labels.

Joe approved this plan for implementation on 2026-12-07. The isolated worktree
starts from current `origin/main`, including the completed issue #147 outerwear
behavior. The original checkout and its existing changes are untouched.

## Current behavior and evidence

- [DowntimeRenderService](../../zet/services/downtime_render_service.py) reads
  universe-owned enrollment rows and returns their saved `label`, identity and
  board URL. [The browser list](../../zet/web/static/downtime_render.js) renders
  that saved label without resolving current container details.
- [LocalCharacterOverviewService.enable_downtime](../../zet/services/local_character_overview_service.py)
  enrolls each unlocked view. Its label includes the Character, phase, pipeline,
  base costume slug and view, but omits outerwear. Renames can also leave that
  saved label stale.
- Since issue #147, Character Dressing identity includes optional `outerwear`;
  old identities normalize to base-only. `CostumeService.list_costumes` exposes
  canonical template names and costume type. `CharacterAssetContainerService`
  resolves the base and optional outerwear in the character's phase.
- The issue #147 implementation was merged and deployed in revision `05686e17`.
  The shared container identity/storage and Costume type boundaries should be
  reused; this issue does not change either contract.
- [CODE_MAP.md](../../Docs/CODE_MAP.md#current-maintenance-routes) maps the
  downtime service, router, repository, and browser list. No approved E2E
  scenario asserts Costume/Outerwear names on this page.

## Desired behavior and acceptance

1. A base-only Costume Dressing row shows its canonical Costume name and omits
   any Outerwear name.
2. A layered row shows both canonical Costume and Outerwear names, clearly
   distinguished, alongside its existing Character, phase, pipeline, and view
   context.
3. Costume or Outerwear template renames update matching enrollment identity
   fields while preserving enrollment IDs, so the renamed row and board link
   continue to target the renamed container after refresh. Existing base-only
   enrollment identities remain readable.
4. Non-Dressing workflows retain their current saved labels. A missing or
   unreadable template does not hide the enrolled row or prevent unrelated rows
   from loading; use a safe readable slug fallback for the unavailable name.
5. Each row remains linked to its exact universe/container identity, and its
   Turn off action still disables only that enrollment.

## Impact and invariants

- Runtime projection and per-universe name formatting belong in
  `DowntimeRenderService`, not in browser code or the router. Reuse
  `CostumeService.costume_name_from_slug` and the container identity owners from
  #147; do not duplicate slug rules.
- The UI presents a resolved display label. Rename handling changes only the
  matching Costume or Outerwear field in existing enrollment identity records;
  it preserves enrollment IDs and unrelated fields. Do not change admission,
  polling, or universe binding.
- Preserve a row on a stale or missing source. The saved label remains a useful
  fallback for legacy/non-Dressing rows.
- No new dependencies, permanent tests, live render dispatch, or creative-data
  edits are in scope. A permanent E2E scenario would require separate approval.

## Implementation steps

### WP1 - Resolve and display current Dressing names

- Dependencies: approval of this plan; implementation against merged #147
  behavior in current `main`.
- Files/interfaces: `zet/services/downtime_render_service.py`,
  `zet/web/static/downtime_render.js`, `Docs/CODE_MAP.md`, and the observed
  validation record in `Docs/Testing.md` if implementation changes are made.
- Work: enrich only Character Costume Dressing rows with a display projection
  resolved in the owning universe. Format canonical base and optional outerwear
  names through the current Costume service. Keep saved
  labels for other workflow kinds and use readable identity slugs if a source
  cannot be resolved. Render the resolved names in the existing row and retain
  the current link and Turn off behavior.
- Acceptance: all five desired-behavior criteria pass for base-only, layered,
  renamed, legacy, and missing-template rows; other workflow labels and exact
  links remain unchanged.
- Validation: isolated disposable service/API/browser checks with prepared
  enrollments; `node --check zet/web/static/downtime_render.js` and
  `git diff --check`. Run the approved E2E baseline only if needed to check
  neighboring dashboard behavior; do not add a permanent scenario without
  approval. Never dispatch downtime work during development validation.
- Status: complete.

### WP2 - Preserve downtime enrollments across template renames

- Dependencies: WP1; Joe approved this narrow scope extension on 2026-12-07.
- Files/interfaces: `zet/repositories/downtime_render_repository.py`,
  `zet/services/costume_service.py`, and this plan.
- Work: add an atomic, universe-bound repository operation to rename matching
  Costume Dressing identity fields. Invoke it after the existing Costume/Outerwear
  rename moves affected container identities. Preserve enrollment IDs and labels.
  Detect destination-key collisions without overwriting another row.
- Acceptance: base Costume renames update base-only and layered enrollments;
  Outerwear renames update every matching layered enrollment; identity keys and
  board URLs follow the renamed container; enrollment IDs and unrelated entries
  stay unchanged; collisions fail without changing the enrollment file.
- Validation: disposable repository records and rename integration checks;
  approved E2E baseline, syntax checks, and diff review.
- Status: complete.

## Validation

- `npm.cmd run test:e2e`: passed all 20 approved scenarios after both display and
  rename changes (2.2 minutes).
- Disposable `python3 -B -` service projection check: passed base-only, layered,
  legacy base-only, non-Dressing labels, and board URLs.
- Disposable `python3 -B -` `/api/downtime-boards` handler check: passed prepared
  base/layered enrollments, other workflow labels, and layered board URL identity.
- Disposable rename repository check: passed Costume/Outerwear identity updates,
  legacy and unrelated row preservation, enrollment ID retention, and collision
  rejection without changing the source records.
- Disposable `CostumeService.update_costume` integration check: passed template
  rename and base/layered enrollment rebinding with enrollment IDs preserved.
- Disposable Costume rename collision preflight: passed with original template
  and enrollment file unchanged.
- Prepared Chromium row check: passed base-only, layered, non-Dressing labels,
  and exact links.
- Python AST parsing for the changed service/repository modules: passed.
- `node --check zet/web/static/downtime_render.js`: passed.
- `git diff --check`: passed.

The maintained E2E inventory and coverage rules live in
[Docs/Testing.md](../../Docs/Testing.md#maintained-e2e-baseline-2026-11-23).

## Risks and alternatives

- Continuing to render the enrollment's saved label is the smallest code change,
  but it cannot show the new outerwear field consistently and becomes stale on
  rename. Resolving display names on listing keeps `CostumeService` authoritative
  and avoids a persistence-format change.
- Display formatting uses the Costume service's canonical slug formatter, avoiding
  template scans for each enrolled row.
- A disappeared template may no longer have a canonical name. Preserve the row
  with the stored label or a slug fallback rather than turning presentation into
  an admission or enrollment error.

## Progress and decisions

- 2026-12-07: issue #160 and current downtime owners inspected. Confirmed #147
  is closed and its outerwear implementation was deployed in `05686e17`; worktree
  starts from current `origin/main`.
- Applied `in-progress`. Sync project board Action run
  [47935105256](https://github.com/Joebok/Zet/actions/runs/47935105256) succeeded.
  Read-only project preview showed Status `In Progress`, Horizon `Now`,
  Attention `None`, with no pending field changes.
- 2026-12-07: Joe approved the bounded plan and review handoff. Issue 160 returned
  to `in-progress`; implementation started in isolated worktree
  `C:/Users/Joe/.codex/worktrees/issue-160/Zet` from `f4c0209a`.
- WP1 implemented: listing projection formats canonical Costume/Outerwear names
  from the Costume service's canonical slug resolver; browser uses it for the
  existing row while preserving other workflow labels and actions.
- Inspection found Costume renames move container identities without updating
  downtime enrollment identity. Joe approved updating only those identity fields
  while preserving enrollment IDs and rejecting destination-key collisions.
- WP2 implemented using the enrollment repository lock before container locks,
  matching the downtime sweep's lock order. Destination conflicts fail before
  the template/container rename begins; registration writes occur after those
  renames succeed.
- Validation passed as recorded above. No permanent scenario, live downtime
  dispatch, production data edit, dependency, or merge/deployment was performed.
- Draft PR #161 includes implementation commit `4aa080b6`. The issue is labeled `needs-input`;
  sync Action [47940117384](https://github.com/Joebok/Zet/actions/runs/47940117384)
  succeeded. Board preview verified Status `In Progress`, Horizon `Now`, and
  Attention `Needs Joe`.
- Review handoff posted in
  [issue comment](https://github.com/Joebok/Zet/issues/160#issuecomment-7498873675).

## Final results

Implementation and validation are complete. The draft PR is ready for review.
Merge and deployment to Test have not been performed and require Joe's approval.
