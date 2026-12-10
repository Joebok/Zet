"""Universe-bound HTTP adapters for manual narrative studies."""
from fastapi import APIRouter, Body, HTTPException, Query

from zet.services.narrative_study_service import NarrativeStudyConflict


def create_narrative_study_router(app_provider):
    router = APIRouter(prefix="/api/narrative-studies", tags=["narrative-studies"])

    def call(method, *args):
        try:
            return method(*args)
        except NarrativeStudyConflict as exc:
            raise HTTPException(409, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(404, detail=str(exc).strip("'")) from exc
        except (ValueError, TypeError) as exc:
            raise HTTPException(400, detail=str(exc)) from exc

    @router.get("")
    def listing(q: str = Query(""), kind: str = Query(""), offset: int = Query(0), limit: int = Query(50)):
        return call(app_provider().narrative_study_service.list_studies, q, kind, offset, limit)

    @router.post("")
    def create(data: dict = Body(...)):
        app = app_provider()
        if data.get("universe_id") != app.universe_id:
            raise HTTPException(400, "Study request belongs to another universe.")
        return {"study": call(app.narrative_study_service.create_study, data)}

    @router.get("/{study_id}")
    def detail(study_id: str, universe_id: str = Query(...)):
        app = app_provider()
        if universe_id != app.universe_id:
            raise HTTPException(409, "Select the study's universe before opening it.")
        return {"study": call(app.narrative_study_service.get_study, study_id)}

    @router.patch("/{study_id}")
    def update(study_id: str, data: dict = Body(...)):
        app = app_provider()
        if data.get("universe_id") != app.universe_id:
            raise HTTPException(409, "Study request belongs to another universe.")
        return {"study": call(app.narrative_study_service.update_study, study_id, data)}

    @router.get("/{study_id}/assistance")
    def assistance_detail(study_id: str):
        return call(app_provider().narrative_study_assistance_service.detail, study_id)

    @router.post("/{study_id}/assistance")
    def assistance_start(study_id: str, data: dict = Body(...)):
        return call(app_provider().narrative_study_assistance_service.start, study_id, data)

    @router.post("/{study_id}/assistance/answer")
    def assistance_answer(study_id: str, data: dict = Body(...)):
        return call(app_provider().narrative_study_assistance_service.answer, study_id, data)

    @router.post("/{study_id}/assistance/retry")
    def assistance_retry(study_id: str, data: dict = Body(...)):
        return call(app_provider().narrative_study_assistance_service.retry, study_id, data)

    @router.post("/{study_id}/assistance/cancel")
    def assistance_cancel(study_id: str, data: dict = Body(...)):
        return call(app_provider().narrative_study_assistance_service.cancel, study_id, data)

    @router.post("/{study_id}/assistance/apply")
    def assistance_apply(study_id: str, data: dict = Body(...)):
        app = app_provider()
        return {"study": call(app.narrative_study_service.assistance_apply, study_id, data)}

    return router
