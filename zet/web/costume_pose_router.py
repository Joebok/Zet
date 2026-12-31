"""Universe-guarded transport for Costume Poses."""
from fastapi import APIRouter, Body, HTTPException, Query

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

    @router.get("/api/costume-poses/pair")
    def pair(character: str = Query(...), phase: str = Query(...), costume: str = Query(...),
             body_view: str = Query(...), head_view: str = Query(...), outerwear: str = Query(""),
             universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            service = CostumePoseService(app)
            return {"pair": service.pair_detail(character, phase, costume, outerwear, body_view, head_view),
                    "revision": service.repository.read(character, phase, costume, outerwear)["revision"]}
        except CostumePoseError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/run")
    def run_pair(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                 costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                 outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).prepare(character, phase, costume, outerwear, body_view, head_view,
                quality=payload.get("quality"), expected_revision=payload.get("expected_revision"),
                approved_effects=payload.get("approved_effects", []))
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/costume-poses/pair/progress")
    def progress(character: str = Query(...), phase: str = Query(...), costume: str = Query(...),
                 body_view: str = Query(...), head_view: str = Query(...), outerwear: str = Query(""),
                 universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).progress(character, phase, costume, outerwear, body_view, head_view)
        except CostumePoseError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    return router
