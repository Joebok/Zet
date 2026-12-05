"""Thin HTTP interface to downtime enrollment; admission belongs to domain services."""
from fastapi import APIRouter, Body, HTTPException, Query

from zet.services.downtime_render_service import DowntimeRenderService


def create_downtime_render_router(provider, resolve_app):
    router = APIRouter()

    @router.get("/api/downtime-boards")
    def listing(show_nsfw: bool = True):
        owner = provider()
        exports = owner.story_animation_video_schedule_service.list_all(resolve_app, show_nsfw)
        return {"boards": DowntimeRenderService(owner).list_all(resolve_app, show_nsfw), "exports": exports}

    @router.get("/api/downtime-boards/enrollment")
    def status(identity: str = Query(...), universe_id: str = Query(...)):
        import json
        try:
            return DowntimeRenderService(resolve_app(universe_id)).status(json.loads(identity))
        except (ValueError, KeyError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.put("/api/downtime-boards/enrollment")
    def update(payload: dict = Body(...), universe_id: str = Query(...)):
        try:
            return DowntimeRenderService(resolve_app(universe_id)).set(
                payload.get("identity"), payload.get("enabled"), payload.get("label", ""))
        except (ValueError, KeyError) as exc:
            raise HTTPException(400, str(exc)) from exc

    return router
