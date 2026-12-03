# 0064 - NSFW universe visibility and AI defaults
Status: accepted
Date: 2026-12-02

## Context

Joe requested a universe NSFW flag, a remembered Show NSFW toggle at the bottom
of Tools, and Zet-Image-2 defaults for compatible configurable AI tasks. The
approved plan also includes AI Queue display filtering and manual model choices.

## Decision

`UniverseService` owns the persisted flag and visibility/fallback policy. Missing
flags mean false. Show NSFW is a browser preference, initially false. Hiding an
NSFW selected universe selects the first non-NSFW universe in existing discovery
order; if none exists, preserve the selected workspace and its content.

Filter AI activity before pagination and summaries using the recorded universe
owner. Preserve shared snapshots, background processing, and API ownership rules.
This is display filtering, not authentication or per-image classification.

For active roles accepting Ollama, resolve explicit task/scene/session choice,
then `ollama:Zet-Image-2:latest` in an NSFW universe, then the global role override,
then its original configured default. Keep Codex-only, compatibility, retired,
and image-renderer contracts intact. Validate the selected model through the
existing AI_Proxy catalog and report errors without silently substituting models.
Keep captured requests and frozen replay models unchanged.

## Rationale

The universe flag applies consistently across workflows while a local browser
preference controls presentation. Explicit model selections remain useful for
individual tasks. Keeping derived defaults out of shared configuration avoids
changing other universes when a flag is toggled or Config is saved.

## Alternatives and tradeoffs

Filtering only universe dropdowns would leave NSFW job details visible in AI Queue.
Filtering only a queue page would give incorrect totals and empty pages. Filtering
the shared snapshot would let one browser affect another browser's view. Resetting
the preference on every visit and forcing the model were considered in planning;
Joe chose remembered visibility and overridable defaults.

Codex-only roles remain outside the compatible set. The all-NSFW exception leaves
the active content accessible even with Show NSFW unchecked. These boundaries were
included in the accepted implementation plan.

## Consequences

Browser consumers share visibility lookup and navigation handling. The web routes
pass display eligibility to the owning services, leaving collectors unfiltered.
Flag changes refresh runtime configuration through the existing app cache and
locking path. Config shows the effective default without persisting it as a role
override. Existing approved scenarios provide regressions; disposable checks
exercise the new visibility, aggregate, and model-resolution contracts.

## Related code and documentation

- [UniverseService](../../zet/services/universe_service.py)
- [Model resolution](../../zet/services/llm_role_service.py)
- [Queue projection](../../zet/services/ai_queue_query_service.py)
- [Dashboard UI](../COMPONENTS/DASHBOARD_UI.md#nsfw-universe-visibility-2026-12-02)
- [LLM roles](../COMPONENTS/LLM_ROLES.md#model-inheritance-and-config)
