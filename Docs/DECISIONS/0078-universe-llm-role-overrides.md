# 0078 - Universe LLM role overrides
Status: accepted
Date: 2026-12-08

## Context

Managed LLM roles have shared Config defaults and task/session model choices.
The NSFW flag previously selected Zet-Image-2 automatically for eligible roles.
Operators need independent Universe defaults while keeping explicit choices and
the global fallback behavior.

## Decision

Store optional role-keyed `llm_role_models` in each Universe's `universe.json`.
Missing and empty entries inherit the current computed global role default.
Resolve explicit task, scene, target or session choices first, then the Universe
override, Config role override and original configured setting. The NSFW flag
does not affect model resolution; model choices remain subject to registered
provider/capability validation.

Config edits global defaults. Universe Settings edits only that Universe's
overrides. Changing the global default affects roles without a Universe override.
Clearing an override restores inheritance. Existing captured requests, saved
explicit session choices and retries retain their recorded models.

## Consequences

Old descriptors need no migration and begin inheriting global defaults. Saves
persist sparse choices only. Universe binding copies settings into the runtime
config; changing overrides refreshes the existing cached application lifecycle.
The visibility and filtering decisions in [ADR 0064](0064-nsfw-universe-defaults.md)
remain in effect. Its model-default decision is superseded by this record.

## Related implementation

- [Role resolution](../../zet/services/llm_role_service.py)
- [Universe persistence](../../zet/services/universe_service.py)
- [Role guide](../COMPONENTS/LLM_ROLES.md#model-inheritance-and-config)
