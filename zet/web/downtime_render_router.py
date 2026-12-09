"""Thin HTTP interface to downtime enrollment; admission belongs to domain services."""
from fastapi import APIRouter, Body, HTTPException, Query
from fastapi.responses import JSONResponse

from zet.services.downtime_render_service import DowntimeRenderService


def create_downtime_render_router(provider, resolve_app, coordinator):
    router = APIRouter()

    @router.get("/api/downtime-boards")
    def listing(show_nsfw: bool = True):
        owner = provider()
        service = DowntimeRenderService(owner)
        exports = owner.story_animation_video_schedule_service.list_all(resolve_app, show_nsfw)
        boards = service.list_all(resolve_app, show_nsfw)
        estimate = service.next_run(bool(boards), bool(exports))
        availability = service.manual_availability(bool(boards))
        return {"boards": boards, "exports": exports, "next_run": estimate, "run_now": availability}

    @router.post("/api/downtime-boards/run-now")
    def run_now(payload: dict = Body(...)):
        try:
            result = coordinator.run_downtime_now(payload)
        except TimeoutError as exc:
            raise HTTPException(503, "Downtime status or storage timed out. Refresh before trying again.") from exc
        except (ValueError, KeyError) as exc:
            raise HTTPException(400, str(exc)) from exc
        except OSError as exc:
            raise HTTPException(503, "Downtime storage is unavailable. Refresh before trying again.") from exc
        if result["outcome"] == "rejected":
            status = 503 if result["reason"] == "unavailable" else 409
            return JSONResponse(result, status_code=status)
        return result

    @router.post("/api/downtime-boards/turn-all-off")
    def turn_all_off(payload: dict = Body(...)):
        try:
            return DowntimeRenderService(provider()).turn_all_off(resolve_app, payload)
        except (ValueError, KeyError) as exc:
            raise HTTPException(400, str(exc)) from exc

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
