"""Universe-guarded transport for Costume Poses."""
from fastapi import APIRouter, HTTPException, Query

from zet.services.costume_pose_service import CostumePoseError, CostumePoseService


def create_costume_pose_router(resolve_app):
    router = APIRouter()

    @router.get("/api/costume-poses")
    def overview(character: str = Query(...), phase: str = Query(...), costume: str = Query(...),
                 outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).overview(character, phase, costume, outerwear)
        except CostumePoseError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    return router
