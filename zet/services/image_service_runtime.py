"""Per-app image service construction shared by web and background consumers.

Callers retain their existing universe locks and lifecycle ownership.
"""
from pathlib import Path


def image_services(app):
    generation = getattr(app, "_image_generation_service", None)
    if generation is None:
        from zet.services.ad_hoc_image_generation_service import AdHocImageGenerationService
        generation = app._image_generation_service = AdHocImageGenerationService(app, Path(__file__).resolve().parents[2])
        app.quick_character_wizard_service.generation_service = generation
    prompt = getattr(app, "_image_prompt_generation_service", None)
    if prompt is None:
        from zet.services.image_prompt_generation_service import ImagePromptGenerationService
        prompt = app._image_prompt_generation_service = ImagePromptGenerationService(app, Path(__file__).resolve().parents[2])
    return generation, prompt
