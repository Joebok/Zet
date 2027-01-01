"""Universe-guarded transport for Costume Poses."""
from fastapi import APIRouter, BackgroundTasks, Body, HTTPException, Query, Request
from fastapi.responses import FileResponse
from zet.web.image_preview import preview_response

from zet.services.costume_pose_service import CostumePoseError, CostumePoseService
from zet.services.costume_pose_template_service import CostumePoseTemplateError, CostumePoseTemplateService


def create_costume_pose_router(resolve_app):
    router = APIRouter()

    @router.get("/api/costume-poses/template")
    def get_template(scope: str = Query(...), character: str = Query(""), phase: str = Query(""),
                     costume: str = Query(""), outerwear: str = Query(""), body_view: str = Query(""),
                     head_view: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseTemplateService(app).read(scope, character, phase, costume, outerwear,
                                                         body_view, head_view)
        except CostumePoseTemplateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.put("/api/costume-poses/template")
    def save_template(payload: dict = Body(...), scope: str = Query(...), character: str = Query(""),
                      phase: str = Query(""), costume: str = Query(""), outerwear: str = Query(""),
                      body_view: str = Query(""), head_view: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseTemplateService(app).save(scope, character, phase, costume, outerwear,
                payload.get("text"), payload.get("expected_revision"), body_view, head_view)
        except CostumePoseTemplateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/costume-poses/template/preview")
    def preview_template(character: str = Query(...), phase: str = Query(...), costume: str = Query(...),
                         body_view: str = Query(...), head_view: str = Query(...), outerwear: str = Query(""),
                         universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            prompt, provenance = CostumePoseTemplateService(app).compile(
                character, phase, costume, outerwear, body_view, head_view)
            return {"prompt": prompt, "provenance": provenance}
        except CostumePoseTemplateError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/template/proposals")
    def start_template_proposal(payload: dict = Body(...), scope: str = Query(...),
                                character: str = Query(...), phase: str = Query(...),
                                costume: str = Query(...), body_view: str = Query(...),
                                head_view: str = Query(...), outerwear: str = Query(""),
                                universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseTemplateService(app).start_proposal(
                character, phase, costume, outerwear, body_view, head_view,
                scope=scope, direction=payload.get("direction", ""),
                expected_revision=payload.get("expected_revision"),
                candidate_id=payload.get("candidate_id", ""))
        except (CostumePoseTemplateError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/costume-poses/template/proposals/{proposal_id}")
    def template_proposal(proposal_id: str, universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseTemplateService(app).proposal(proposal_id)
        except CostumePoseTemplateError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/api/costume-poses/template/proposals/{proposal_id}/accept")
    def accept_template_proposal(proposal_id: str, payload: dict = Body(...),
                                 universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseTemplateService(app).accept_proposal(
                proposal_id, payload.get("expected_revision"))
        except (CostumePoseTemplateError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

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
            detail = service.pair_detail(character, phase, costume, outerwear, body_view, head_view)
            return {"pair": detail, "revision": detail["revision"]}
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
                approved_effects=payload.get("approved_effects", []), slot=payload.get("slot"),
                expected_candidate_id=payload.get("expected_candidate_id"))
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/run/preview")
    def preview_run(payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                    costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).run_preview(character, phase, costume, outerwear,
                payload.get("body_views", []), payload.get("quality"), payload.get("clear_locked") is True)
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/run")
    def run_selected(background_tasks: BackgroundTasks, payload: dict = Body(...),
                     character: str = Query(...), phase: str = Query(...),
                     costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            if "body_views" in payload:
                service = CostumePoseService(app)
                result = service.run_views(character, phase, costume, outerwear,
                    payload["body_views"], quality=payload.get("quality"),
                    clear_locked=payload.get("clear_locked") is True,
                    expected_revision=payload.get("expected_revision"),
                    approved_effects=payload.get("approved_effects", []))
                accepted = [{"body_view": item["key"].split(":", 1)[0],
                             "head_view": item["key"].split(":", 1)[1],
                             "candidate_ids": item.get("candidate_ids", [])}
                            for item in result["results"] if item["status"] == "ACCEPTED"]
                if accepted:
                    background_tasks.add_task(service.dispatch_prepared, character, phase, costume, outerwear, accepted)
                return result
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
                candidate_id, action, payload.get("expected_revision"), payload.get("confirm_selected") is True)
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/bulk-candidates/{mode}/preview")
    def preview_bulk_candidates(mode: str, character: str = Query(...), phase: str = Query(...),
                                costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                                outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).bulk_delete_preview(
                character, phase, costume, outerwear, body_view, head_view, mode)
        except (CostumePoseError, ValueError, OSError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/costume-poses/pair/bulk-candidates/{mode}")
    def bulk_candidates(mode: str, payload: dict = Body(...), character: str = Query(...), phase: str = Query(...),
                        costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                        outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            return CostumePoseService(app).bulk_delete(
                character, phase, costume, outerwear, body_view, head_view, mode,
                payload.get("expected_revision"), payload.get("approved_effects", []))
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

    @router.get("/api/costume-poses/pair/candidates/{candidate_id}/inputs/{index}")
    def candidate_input(candidate_id: str, index: int, character: str = Query(...), phase: str = Query(...),
                        costume: str = Query(...), body_view: str = Query(...), head_view: str = Query(...),
                        outerwear: str = Query(""), universe_id: str = Query("")):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        try:
            path = CostumePoseService(app).candidate_input(character, phase, costume, outerwear,
                                                            body_view, head_view, candidate_id, index)
            return FileResponse(path, content_disposition_type="inline",
                                headers={"Cache-Control": "private, no-cache"})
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
