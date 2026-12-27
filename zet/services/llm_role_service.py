"""One inventory for creative LLM callers, model inheritance and Config cards."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LLMRole:
    key: str
    label: str
    description: str
    model_setting: str
    skill: str = "off"
    capabilities: tuple[str, ...] = ("text",)
    providers: tuple[str, ...] = ("codex", "ollama")
    status: str = "active"
    prompt_fields: tuple[str, ...] = ()
    template_contract: str = ""
    task_profile: str = ""
    task_package: str = ""


ROLES = (
    LLMRole("universe_style_suggestion", "Universe style suggestions",
            "Reviews both Universe style drafts and proposes editable rendering guidance.", "codex_default_model"),
    LLMRole("general_chat", "General Question chat", "Answers one short user conversation; no prompt authoring guidance.", "codex_default_model", capabilities=("text",), providers=("codex", "ollama")),
    LLMRole("prompt_rewrite", "Prompt rewriting", "Rewrites an existing image prompt from operator instructions and active references.", "ai_image_prompt_generation_model", "authoring", ("vision",), prompt_fields=("prompt",)),
    LLMRole("character_wizard", "Character Wizard", "Drafts Body, Head, and Hair facts for review.", "ai_character_wizard_model", capabilities=("vision",), template_contract="facts"),
    LLMRole("narrative_interview", "Narrative interview", "Proposes editable scene fields and resolves intent; not a render prompt.", "ai_narrative_scene_model", task_profile="narrative-staging-v1"),
    LLMRole("narrative_study", "Narrative study development", "Proposes reviewed edits to reusable narrative studies.", "ai_narrative_scene_model", providers=("codex", "ollama"), task_profile="study-edit-v1"),
    LLMRole("narrative_story_wizard", "Narrative storyboard drafting", "Proposes bounded, reviewable storyboard draft scopes.", "ai_narrative_scene_model", providers=("codex", "ollama"), task_profile="storyboard-draft-v1"),
    LLMRole("narrative_revision", "Narrative story revision", "Proposes bounded existing-story edits for explicit review.", "ai_narrative_scene_model", providers=("codex", "ollama"), task_profile="narrative-revision-v1"),
    LLMRole("narrative_prompt", "Narrative prompt writing", "Writes scene, backdrop adaptation and assembly prompts.", "ai_narrative_scene_model", "authoring", prompt_fields=("scene", "rendering")),
    LLMRole("image_prompt", "Image-to-prompt drafting", "Writes a complete generation prompt from an image.", "ai_image_prompt_generation_model", "authoring", ("vision",), prompt_fields=("prompt", "negative_prompt")),
    LLMRole("inventory_identity", "Inventory identity description", "Extracts stable identifying facts, not image-generation prose.", "codex_default_model", capabilities=("vision",), providers=("codex",)),
    LLMRole("inventory_metadata", "Inventory catalog metadata", "Extracts stable identity and costume metadata.", "ai_image_description_model", capabilities=("vision",)),
    LLMRole("reconstruction_prompt", "Reconstruction prompt drafting", "Writes the intended result independently of analysis-only source pixels.", "ai_image_prompt_generation_model", "authoring", ("vision",), prompt_fields=("content_prompt",)),
    LLMRole("reconstruction_review", "Reconstruction review", "Compares target and candidate; writes scoped correction suggestions.", "ai_image_prompt_generation_model", "review", ("vision",), prompt_fields=("items[].correction",)),
    LLMRole("minor_intake", "Minor Character intake", "Fills blank shared template fields from the Inventory source image.", "ai_quick_character_wizard_model", capabilities=("vision",)),
    LLMRole("minor_interview", "Minor Character interview", "Proposes editable character fields.", "ai_quick_character_wizard_model", capabilities=("vision",)),
    LLMRole("minor_prompt", "Minor Character prompt writing", "Writes a reference-based character prompt.", "ai_quick_character_wizard_model", "authoring", ("vision",), prompt_fields=("prompt",)),
    LLMRole("character_description", "Minor / Quick Character description", "Drafts reusable appearance prose; keeps observations and identity separate.", "ai_quick_character_wizard_model", "fragments", ("vision",), prompt_fields=("description",)),
    LLMRole("character_review", "Minor / Quick Character review", "Reviews visible deviations and suggests scoped edits.", "ai_quick_character_wizard_model", "review", ("vision",), prompt_fields=("items[].correction", "refinements")),
    LLMRole("costume_observation", "Costume reference observation", "Extracts visible source facts without rewriting prompts.", "ai_costume_wizard_model", capabilities=("vision",), template_contract="facts"),
    LLMRole("costume_template", "Costume template drafting / revision", "Writes image-generation wording inside protected template structure.", "ai_costume_wizard_model", "fragments", prompt_fields=("costume_role", "footwear", "footwear_contact", "facts", "view_overrides", "view_suppression", "equipment_facts", "equipment_view_overrides", "identity_rules", "scene_identity", "scene_anchors", "markdown"), template_contract="structured"),
    LLMRole("costume_evidence_review", "Costume draft evidence review", "Checks unsupported facts and template structure; does not rewrite.", "ai_costume_wizard_model", capabilities=("vision",), template_contract="review"),
    LLMRole("costume_render_review", "Costume render review", "Suggests targeted corrections to a test render.", "ai_costume_wizard_model", "review", ("vision",), prompt_fields=("refinements",), template_contract="review"),
    LLMRole("character_prompt_review", "Character governing-template review", "Proposes selectable corrections to source wording and compiled previews.", "codex_default_model", "review", prompt_fields=("findings[].after",), template_contract="edits"),
    LLMRole("character_template_line_review", "Character template line review", "Selects one editable template line for a focused correction.", "codex_default_model", "off", prompt_fields=("edits[].replacement",), template_contract="lines"),
    LLMRole("template_revision", "Historical template revision", "Continues historical image-evidence template proposals.", "codex_default_model", "review", ("vision",), status="compatibility", prompt_fields=("edits[].text",), template_contract="edits"),
    LLMRole("local_prompt_improvement", "Local prompt improvement", "Diagnoses prompt wording from rendered evidence.", "codex_default_model", "review", ("vision",), ("codex",), prompt_fields=("observations",), template_contract="review"),
    LLMRole("post_render_character_prompt", "Post-render Character.md improvement", "Proposes scoped Character.md edits from observations and rendered evidence.", "codex_default_model", "review", ("vision",), ("codex",), prompt_fields=("findings[].after",), template_contract="edits"),
    LLMRole("post_render_costume_template", "Post-render costume template improvement", "Proposes scoped costume source-line edits against unfinished visual criteria.", "codex_default_model", "review", ("vision",), ("codex",), prompt_fields=("findings[].after",), template_contract="lines"),
    LLMRole("post_render_costume_evaluation", "Costume trial acceptance review", "Assesses four private images against unfinished costume criteria; accomplishment remains a human decision.", "codex_default_model", capabilities=("vision",)),
    LLMRole("prompt_generator", "Local prompt generator pilot", "Drafts a render prompt from a frozen, compiler-owned packet and explicit image bindings.", "codex_default_model", "authoring", ("vision",), status="retired", prompt_fields=("prompt", "reference_ids", "proposals")),
    LLMRole("prompt_generator_evaluation", "Pilot image evaluation", "Scores each frozen pilot image against versioned acceptance criteria; human corrections remain separate.", "codex_default_model", capabilities=("vision",), status="retired"),
    LLMRole("prompt_generator_direction", "Pilot refinement directions", "Proposes evidence-backed changes from all four images and confirmed human conclusions.", "codex_default_model", "review", ("vision",), status="retired", prompt_fields=("direction",)),
    LLMRole("character_refinement", "Dedicated character image refinement", "Suggests scoped corrections to the selected character image.", "codex_default_model", "review", ("vision",), prompt_fields=("items[].correction",)),
    LLMRole("image_ranking", "Comparative candidate ranking", "Orders candidates by visible compliance; not a prompt-writing task.", "codex_default_model", capabilities=("vision",), providers=("codex",)),
    LLMRole("body_review_codex", "Body candidate assessment — Codex", "Assesses anatomy, orientation and visible compliance.", "codex_default_model", capabilities=("vision",), providers=("codex",)),
    LLMRole("body_review_local", "Body candidate assessment — local", "Assesses anatomy, orientation and visible compliance.", "local_body_reference_review_model", capabilities=("vision",)),
    LLMRole("recipe_qa", "Recipe Lab visual QA", "Scores rubric evidence; explicitly excludes prompt edits.", "local_body_reference_review_model", capabilities=("vision",)),
    LLMRole("asset_workflow", "Traditional asset workflow", "Compatibility asset-stage responses; traditional character generation is retired.", "ai_asset_workflow_model", status="compatibility"),
    LLMRole("prompt_condense", "Traditional prompt condensation", "Compatibility prompt rewriting; does not reactivate retired workflows.", "prompt_condense_model", "authoring", status="compatibility", prompt_fields=("response",)),
    LLMRole("scene_builder", "Scene Builder", "Retired configuration; no active request producer.", "ai_scene_builder_model", status="retired"),
    LLMRole("prompt_analysis", "Scene prompt analysis", "Retired configuration; no active request producer.", "ai_prompt_analysis_model", "review", status="retired"),
)
ROLE_BY_KEY = {role.key: role for role in ROLES}


def skill_modules(role: LLMRole, operation: str = "mixed") -> list[str]:
    """Declare applicable instruction sources for runtime and Config inspection."""
    if role.skill == "off" or role.status == "retired":
        return []
    if operation not in {"generate", "edit", "composite", "mixed"}:
        raise ValueError(f"{role.label} needs an explicit generate/edit/composite/mixed render operation.")
    modules = ["SKILL.md"]
    if operation in {"generate", "mixed"}:
        modules.append("references/t2i_rules.md")
    if operation in {"edit", "composite", "mixed"}:
        modules.append("references/edit_rules.md")
    if role.skill == "authoring":
        modules.append("references/cheat_sheet.md")
    return modules + ["adapters/contract.md", f"adapters/{role.skill}.md"]


def get_role(key: str) -> LLMRole:
    try:
        return ROLE_BY_KEY[key]
    except (KeyError, TypeError):
        raise ValueError(f"Unknown LLM role: {key!r}. Register the request's purpose before publication.") from None


def validate_overrides(values) -> dict[str, str]:
    if not isinstance(values, dict):
        raise ValueError("LLMRoles.Models must be a role-to-model table.")
    result = {}
    for key, value in values.items():
        role = get_role(key)
        if not isinstance(value, str):
            raise ValueError(f"Model override for {key} must be text.")
        model = value.strip()
        if model:
            validate_provider(role, model)
            result[key] = model
    return result


def validate_provider(role: LLMRole, model: str) -> None:
    provider = "codex" if model.startswith("codex:") else "ollama"
    if provider not in role.providers:
        raise ValueError(f"{role.label} supports {', '.join(role.providers)} models.")


def global_role_default(config, role: LLMRole | str, *, fallback: str = "") -> str:
    role = get_role(role) if isinstance(role, str) else role
    default = str(getattr(config, role.model_setting, fallback) or fallback)
    if role.model_setting == "ai_narrative_scene_model" and default in {"", "general:latest"}:
        return "codex:gpt-6-luna"
    if role.model_setting == "codex_default_model" and not default.startswith("codex:"):
        default = "codex:" + default
    return default


def role_models(config, *, scope: str = "global") -> list[dict]:
    if scope not in {"global", "universe"}:
        raise ValueError("LLM role scope must be global or universe.")
    result = []
    for role in ROLES:
        base = global_role_default(config, role)
        global_override = getattr(config, "llm_role_models", {}).get(role.key, "")
        default = global_override or base
        role_overrides = (getattr(config, "universe_llm_role_models", {}) if scope == "universe"
                          else getattr(config, "llm_role_models", {}))
        override = role_overrides.get(role.key, "")
        effective = override or default
        result.append({"key": role.key, "label": role.label, "description": role.description,
                       "status": role.status, "providers": list(role.providers), "required": list(role.capabilities),
                       "model_setting": role.model_setting, "global_default": default,
                       "inherited_model": default, "model_override": override, "model": effective,
                       "default_source": "Global role override" if scope == "universe" and global_override else role.model_setting,
                       "skill_application": role.skill if role.status != "retired" else "off"})
    return result


def validate_catalog_changes(config, values: dict[str, str], previous: dict[str, str]) -> None:
    from zet.services.ai_model_catalog_service import AIModelCatalogService
    catalog = AIModelCatalogService(config.base_ai_queue_path, config=config)
    for key, model in values.items():
        if model != previous.get(key):
            catalog.validate(model, required=list(get_role(key).capabilities))


def resolve_role_model(config, key: str, explicit: str = "", *, fallback: str = "") -> str:
    role = get_role(key)
    default = global_role_default(config, role, fallback=fallback)
    model = str(explicit or getattr(config, "universe_llm_role_models", {}).get(key)
                or getattr(config, "llm_role_models", {}).get(key) or default).strip()
    validate_provider(role, model)
    return model


# Explicit callers still select the profile by workflow and operation.
REFERENCE_VISIBILITY_ROLES = frozenset({
    "character_prompt_review", "character_template_line_review", "template_revision",
    "local_prompt_improvement", "post_render_character_prompt", "post_render_costume_template",
    "character_wizard", "costume_template", "costume_evidence_review", "costume_render_review",
    "minor_interview", "minor_prompt",
})
