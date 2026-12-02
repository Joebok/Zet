# Shared AI template authoring contract

Status: complete

## Goal and scope

Give character/costume helpers explicit, shared instructions for grouped template
roles. Reuse the role registry, layout definitions and common AI_Proxy publication
boundary. Cover current wizards, legacy interviews, source reviews and post-render
template edits. Keep independent Minor Character schemas, image-only assessments,
render prompts, provider selection and response schemas unchanged.

## Current behavior and constraints

`character_template_layout_service.GROUPS` owns physical/logical role mappings.
`llm_role_service` owns role/provider policy; `llm_skill_service.compose_request`
composes effective instructions once for new requests and retains hashes for replay.
Current wizard observation calls return plain facts; the backend assembles templates.
Legacy Character interviews return named logical section bodies. Several review
helpers receive the editing guide indirectly but lack an explicit shared AI contract.

Preserve frozen asks, saved interview baselines, retry instructions, image/reference
order and current source validation. Do not rewrite production/Test masters or deploy
as part of this local instruction update. Preserve Joe's existing AGENTS.md edits.
No new dependencies, permanent tests, provider permissions or live model calls.

## Luna sized work packets

### WP1 - Shared layout contract and role routing

- Files: `zet/services/character_template_layout_service.py`, `llm_role_service.py`.
- Work: derive role mappings from GROUPS; define output-specific instructions in
  the existing layout owner; declare applicable roles in the existing registry.
- Acceptance: facts, logical section bodies, full/structured edits, line edits and
  reviews receive appropriate output rules. Codex tool/file boundaries and Ollama
  literal/payload guidance preserve the same application contract.
- Validation: disposable direct contract checks; Python syntax checks.
- Dependencies: none. Status: complete.

### WP2 - Compose once at publication

- Files: `llm_skill_service.py`, `character_wizard_service.py`,
  `local_template_revision_service.py`.
- Work: compose alongside existing guidance for named roles, including skill-free
  wizard/line-review calls. Inventory/hash effective instructions. Supply the legacy
  interview's section-body output context; remove duplicate generic marker guidance.
- Acceptance: both providers receive the contract, existing options/schemas/images
  remain unchanged, repeated preparation and frozen requests do not acquire new text.
- Validation: disposable captured native-request/ask-manifest checks for both providers.
- Dependencies: WP1. Status: complete.

### WP3 - Verify supported workflows

- Files: disposable scripts under ignored `test-results/`; existing E2E scenarios.
- Work: check instruction routing, legacy output context, non-template role isolation,
  frozen replay, actual publication artifacts and role-heading preservation.
- Acceptance: focused wizard/editor/container tasks and integration checks pass.
- Validation: focused existing E2E, then `npm.cmd run test:e2e` once for the shared
  request boundary; `git diff --check`. No new permanent test scenario.
- Dependencies: WP2. Status: complete.

### WP4 - Synchronize affected knowledge

- Files: Docs/COMPONENTS/PROMPTS.md, LLM_ROLES.md, Docs/CODE_MAP.md,
  Docs/Testing.md and this plan.
- Work: document instruction ownership, provider accommodations, role scope and
  frozen-request behavior. Record observed checks and archive the completed plan.
- Acceptance: runtime instructions have one owner; limitations and validation are clear.
- Validation: new links/whitespace and final diff review.
- Dependencies: WP3. Status: complete.

## Progress and decisions

- The shared layout owner derives all grouped role IDs/headings from `GROUPS`.
  The existing registry routes 11 template-related roles, including skill-free
  observation and line-review calls. Independent schemas/assessments are excluded.
- The existing common publication boundary appends the contract after any Qwen
  modules and inventories/hashes the effective instructions. No producer reimplements
  the grouped layout. Legacy Character interviews explicitly request section bodies.
- Source review found distinct line contracts: Head reviews return complete lines;
  costume post-render suggestions return prose with separate scope fields. Shared
  instructions preserve both. Observation metadata remains valid outside fact prose.
- Disposable isolated publication checks passed 214 assertions across all 11 roles,
  supported providers, legacy interviews, excluded roles, invalid overrides, byte-exact
  frozen replay and four actual publications (native/manifest, Codex/Ollama).
- Four focused approved E2E scenarios passed in 48.1 seconds. An early full-suite
  attempt collided with that run's occupied port 8765 and did not start tests; a
  sequential rerun passed all 20 approved scenarios in 2.5 minutes. No live inference
  or normal-library access.

## Final results

- Five implementation files changed: shared layout instructions, role routing,
  common composition/provenance, legacy Character output context and removal of
  duplicate generic marker guidance from local template revision context.
- Updated Prompts, LLM Roles, Code Map and Testing documentation. Archived this plan.
- Final disposable provider/publication checks passed 214 assertions. The five changed
  Python modules parse; added documentation links/anchors and diff whitespace pass.
- Reviewed the complete scoped diff. No unrelated cleanup, permanent tests,
  dependencies, template rewrites, commits or deployment. Joe's AGENTS.md changes
  are retained separately. Local implementation is complete; live AI behavior is
  unverified.
