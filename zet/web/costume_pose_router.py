"""Universe-guarded transport for Costume Poses."""
from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.responses import FileResponse
from zet.web.image_preview import preview_response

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

    @router.post("/api/costume-poses/run")
    def run_selected(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                     costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).prepare_many(character, phase, costume, outerwear,
                payload.get("pairs", []), quality=payload.get("quality"),
                expected_revision=payload.get("expected_revision"),
                approved_effects=payload.get("approved_effects", {}))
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

    @router.post("/api/costume-poses/pair/stop")
    def stop_pair(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                  costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                  outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).stop(character, phase, costume, outerwear, body_view, head_view,
                                                payload.get("expected_revision"))
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/retry")
    def retry_pair(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                   costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                   outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).retry(character, phase, costume, outerwear, body_view, head_view,
                expected_revision=payload.get("expected_revision"),
                approved_effects=payload.get("approved_effects", []))
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/candidates/{candidate_id}/{action}")
    def candidate_action(candidate_id: str, action: str, payload: dict = Body(...),
                         character: str = Query(...), phase: str = Query(...), costume: str = Query(...),
                         body_view: str = Query(...), head_view: str = Query(...), outerwear: str = Query(""),
                         universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).action(character, phase, costume, outerwear, body_view, head_view,
                candidate_id, action, payload.get("expected_revision"))
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/review")
    def start_review(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                     costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                     outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).start_review(character, phase, costume, outerwear,
                body_view, head_view, payload.get("expected_revision"))
        except CostumePoseError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/costume-poses/pair/image/{candidate_id}")
    def candidate_image(candidate_id: str, request: Request, character: str = Query(...), phase: str = Query(...),
                        costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                        outerwear: str = Query(""), universe_id: str = Query(""), preview: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            image = CostumePoseService(app).candidate_image(character, phase, costume, outerwear,
                                                             body_view, head_view, candidate_id)
            return preview_response(image, app.config, preview, request) if preview else FileResponse(image)
        except CostumePoseError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/costume-poses/source/{pipeline}/{view}")
    def source_image(pipeline: str, view: str, request: Request, character: str = Query(...), phase: str = Query(...),
                     costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query(""),
                     preview: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            image = CostumePoseService(app).source_image(character, phase, costume, outerwear, pipeline, view)
            return preview_response(image, app.config, preview, request) if preview else FileResponse(image)
        except CostumePoseError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
