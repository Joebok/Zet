# Consumer audit and consolidation gate

Implementation started after Joe approved the plan. Read-only source applicability capture found 50 current masters and no section parsing/view-conditioning errors. The baseline is saved under ignored `test-results/template-layout-baseline/source-applicability.json`. This is a source-level baseline, not yet the complete final-generation/analysis comparison required by WP1.

## Mapping findings

| Proposed merge | Existing consumer distinction | Result |
| --- | --- | --- |
| Assembly requirements/general/view instructions | Active task template emits all three; explicit body domain must survive | Candidate for consolidation without new source roles |
| Body facts/view overrides/suppression | Source selection can request overrides alone; Body line review permits facts/overrides but excludes suppression | Preserve roles inside the consolidated description or retain boundaries |
| Costume facts/view overrides/suppression | Normalization derives equipment presence from facts and suppresses selected view prose by different rules; source selection distinguishes overrides | Preserve roles inside the consolidated description or retain boundaries |
| Equipment facts/view overrides | Equipment presence and sidedness derive from fact labels; view normalization and selected source groups differ | Preserve roles inside the consolidated description or retain boundaries |
| Head Edit operation sections | FRONT/source/phase-change and generation/analysis choose different subsets | Retain separate operation sections |
| Identity and scene sections | Named source-selection groups choose feature-specific text | Retain separate role boundaries |

## Confirmed counterexample

A disposable call to the existing costume normalizer with a green-coat fact and a view-only anatomical-left coat instruction removes the view instruction when no sided equipment exists. Moving that same instruction into the fact section preserves it. Thus a plain concatenation changes emitted instructions even with identical words and view tags. The observed result is saved in `test-results/template-layout-baseline/merge-counterexample.json`.

This is evidence of existing behavior, not a request to repair or reinterpret the normalizer. Prompt tuning remains outside scope.

## Resolved decision and implementation

Joe approved short role subheadings. The shared reader now expands grouped physical sections into the original logical compiler roles with actual physical line positions. Body, Costume, Equipment and Assembly use grouped blocks; Head Edit and identity roles remain separate. All 50 current masters passed role-content/applicability comparisons; 88 representative final compiler comparisons passed.

See [rollout](rollout.md) for validation and the pending compatible-release prerequisite. Persistent libraries remain unchanged.
