"""Normalize Fitting Room recipes and order their selected view dependencies."""
from __future__ import annotations

from zet.services.costume_mode_conditioning_service import MODES
from zet.services.view_conditioning_service import DISPLAY_VIEW_ORDER


class FittingRoomRecipeError(ValueError):
    pass


def effective_recipe(settings: dict | None = None) -> dict[str, dict[str, str]]:
    settings = settings if isinstance(settings, dict) else {}
    recipe = {}
    for view in DISPLAY_VIEW_ORDER:
        if view == "FRONT":
            continue
        saved = settings.get(view) if isinstance(settings.get(view), dict) else {}
        mode = saved.get("mode", MODES[0])
        reference = str(saved.get("costume_reference_view") or "FRONT").upper()
        if mode not in MODES:
            raise FittingRoomRecipeError(f"Choose a supported Dressing mode for {view}.")
        if mode == "doll-dressing-no-ref":
            reference = ""
        elif reference not in DISPLAY_VIEW_ORDER or reference == view:
            raise FittingRoomRecipeError(f"Choose a different reference view for {view}.")
        recipe[view] = {"mode": mode, "costume_reference_view": reference}
    return recipe


def plan_views(roots: list[str], recipe: dict[str, dict[str, str]], *, front_available: bool = False) -> list[str]:
    if (not isinstance(roots, list) or any(view not in DISPLAY_VIEW_ORDER for view in roots)
            or len(set(roots)) != len(roots)):
        raise FittingRoomRecipeError("Select one or more valid views to regenerate.")
    if not roots and not front_available:
        raise FittingRoomRecipeError("Select FRONT or choose a fit with an available selected FRONT.")
    normalized = effective_recipe(recipe)
    required = set()
    regenerate_front = "FRONT" in roots

    def include(view: str, path: set[str]) -> None:
        if view in path:
            raise FittingRoomRecipeError("The Dressing reference settings contain a cycle.")
        if view in required:
            return
        required.add(view)
        if view == "FRONT":
            if front_available and not regenerate_front:
                required.remove(view)
            return
        reference = normalized[view]["costume_reference_view"]
        if reference:
            include(reference, path | {view})

    for view in roots:
        include(view, set())
    ordered = ["FRONT"] if regenerate_front else []
    remaining = set(required)
    remaining.difference_update(ordered)
    while remaining:
        ready = [view for view in DISPLAY_VIEW_ORDER if view in remaining and
                  (view == "FRONT" or not normalized[view]["costume_reference_view"] or
                  normalized[view]["costume_reference_view"] in ordered or
                  (front_available and normalized[view]["costume_reference_view"] == "FRONT"))]
        if not ready:
            raise FittingRoomRecipeError("The Dressing reference settings contain a cycle.")
        ordered.extend(ready)
        remaining.difference_update(ready)
    return ordered
