"""Universe-bound Fitting Room authoring and private candidate transport."""
import json
from pathlib import Path

from fastapi import APIRouter, Body, HTTPException, Query, Request
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool

from zet.services.fitting_room_service import FittingRoomError, FittingRoomPromotionConflict
from zet.web.image_preview import preview_response
from zet.web.image_multipart import MAX_IMAGE_FORM_BYTES, parse_image_multipart
from zet.web.inventory_context import inventory_request_universe


def create_fitting_room_router(resolve_app):
    router = APIRouter()

    def service(universe_id: str):
        app = resolve_app()
        if universe_id and universe_id != app.universe_id:
            raise HTTPException(status_code=404, detail="The requested universe is not active.")
        from zet.services.fitting_room_service import FittingRoomService
        return FittingRoomService(app, Path(__file__).resolve().parents[2])

    def template_service(universe_id, character, phase, costume, fit_id, outerwear=""):
        fitting = service(universe_id)
        from zet.services.fitting_room_service import FittingRoomTemplateService
        return FittingRoomTemplateService(fitting.app, Path(__file__).resolve().parents[2], fitting,
            character, phase, costume, fit_id, outerwear=outerwear)

    @router.get("/api/fitting-rooms")
    def listing(character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            return service(universe_id).list(character, phase, costume, outerwear=outerwear)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/original")
    def original_detail(character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            return service(universe_id).original_detail(character, phase, costume, outerwear=outerwear)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits")
    def create(payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).create(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), payload.get("name", ""), outerwear=payload.get("outerwear", ""),
                parent_id=payload.get("parent_id", ""))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}")
    def detail(fit_id: str, character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            return service(universe_id).detail(character, phase, costume, fit_id, outerwear=outerwear)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.patch("/api/fitting-rooms/fits/{fit_id}")
    def rename(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).rename(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, payload.get("name", ""), outerwear=payload.get("outerwear", ""))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/api/fitting-rooms/fits/{fit_id}")
    def delete(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            service(universe_id).delete(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, outerwear=payload.get("outerwear", ""))
            return {"deleted": True}
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/try-on")
    def try_on(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).start_run(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, payload.get("views", []),
                outerwear=payload.get("outerwear", ""), modes=payload.get("modes", {}),
                aspect_ratio=payload.get("aspect_ratio", ""),
                expected_revision=payload.get("expected_revision", -1),
                approved_effects=payload.get("approved_effects", []))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/resume")
    def resume(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).resume_attempt(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, outerwear=payload.get("outerwear", ""),
                expected_attempt_id=payload.get("expected_attempt_id", ""))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.put("/api/fitting-rooms/fits/{fit_id}/views/{view}/settings")
    def save_view_settings(fit_id: str, view: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).save_view_settings(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, view, payload.get("settings", {}),
                outerwear=payload.get("outerwear", ""), expected_revision=payload.get("expected_revision", -1),
                approved_effects=payload.get("approved_effects", []))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/stop")
    def stop(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).stop(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, outerwear=payload.get("outerwear", ""),
                expected_attempt_id=payload.get("expected_attempt_id", ""))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/run-status")
    def run_status(fit_id: str, character: str, phase: str, costume: str, outerwear: str = "",
                   universe_id: str = Query("")):
        try:
            return service(universe_id).run_status(character, phase, costume, fit_id, outerwear=outerwear)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/promotion-preview")
    def promotion_preview(fit_id: str, character: str, phase: str, costume: str, outerwear: str = "",
                          universe_id: str = Query(""), clear_original: bool = True, preserve_locked: bool = True):
        try:
            return service(universe_id).promotion_preview(character, phase, costume, fit_id, outerwear=outerwear,
                clear_original=clear_original, preserve_locked=preserve_locked)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/promote")
    def promote(fit_id: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            return service(universe_id).promote(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, payload, outerwear=payload.get("outerwear", ""))
        except FittingRoomPromotionConflict as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/references")
    def references(fit_id: str, request: Request, character: str, phase: str, costume: str, outerwear: str = ""):
        try:
            universe_id = inventory_request_universe(request.headers, request.query_params)
            return service(universe_id).references(character, phase, costume, fit_id, outerwear=outerwear)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/api/fitting-rooms/fits/{fit_id}/references")
    async def save_references(fit_id: str, request: Request, character: str, phase: str, costume: str, outerwear: str = ""):
        try:
            universe_id = inventory_request_universe(request.headers, request.query_params)
            fitting = service(universe_id)
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_IMAGE_FORM_BYTES:
                    raise HTTPException(413, "Image uploads exceed the total size limit.")
                body.extend(chunk)
            form = await run_in_threadpool(parse_image_multipart, request.headers.get("content-type", ""),
                                           bytes(body), reject_duplicates=True)
            entries = json.loads(form.get("references", "null"))
            if not isinstance(entries, list) or len(entries) > 3:
                raise ValueError("Choose up to three design references.")
            references = []
            for index, entry in enumerate(entries, 1):
                if not isinstance(entry, dict):
                    raise ValueError("Invalid design reference.")
                upload = form.pop(f"image_{index}", None)
                if upload is not None:
                    if not isinstance(upload, dict) or "id" in entry:
                        raise ValueError("Choose one upload or saved image per reference.")
                    references.append({**upload, "caption": entry.get("caption")})
                else:
                    references.append({"id": entry.get("id"), "caption": entry.get("caption")})
            if any(key.startswith("image_") for key in form):
                raise ValueError("Choose up to three design references.")
            return await run_in_threadpool(fitting.save_references, character, phase, costume, fit_id,
                                           references, form.get("expected_revision"), outerwear=outerwear)
        except (ValueError, TypeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/references/{reference_id}")
    def reference_image(fit_id: str, reference_id: str, request: Request,
                        character: str, phase: str, costume: str, outerwear: str = ""):
        try:
            universe_id = inventory_request_universe(request.headers, request.query_params)
            fitting = service(universe_id)
            path = fitting.reference_image(character, phase, costume, fit_id, reference_id, outerwear=outerwear)
            return preview_response(path, fitting.app.config, "card", request)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/template-reviews")
    def start_template_review(fit_id: str, request: Request, payload: dict = Body(...), character: str = Query(...),
                              phase: str = Query(...), costume: str = Query(...), outerwear: str = Query(""),
                              universe_id: str = Query("")):
        try:
            if "expected_reference_revision" in payload:
                universe_id = inventory_request_universe(request.headers, request.query_params)
            return template_service(universe_id, character, phase, costume, fit_id, outerwear).start_review(
                character, phase, "costume-dressing", costume, payload, outerwear=outerwear)
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/template-proposals")
    def latest_template_proposal(fit_id: str, character: str = Query(...), phase: str = Query(...),
                                 costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query("")):
        try:
            instance = template_service(universe_id, character, phase, costume, fit_id, outerwear)
            return instance.latest(character, phase, "costume-dressing", costume, outerwear=outerwear)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/template-proposals/{proposal_id}")
    def template_proposal(fit_id: str, proposal_id: str, character: str = Query(...), phase: str = Query(...),
                          costume: str = Query(...), outerwear: str = Query(""), universe_id: str = Query("")):
        try:
            instance = template_service(universe_id, character, phase, costume, fit_id, outerwear)
            return instance.detail(character, phase, "costume-dressing", costume, proposal_id, outerwear=outerwear)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.put("/api/fitting-rooms/fits/{fit_id}/template-proposals/{proposal_id}/decisions")
    def decide_template_review(fit_id: str, proposal_id: str, payload: dict = Body(...), character: str = Query(...),
                               phase: str = Query(...), costume: str = Query(...), outerwear: str = Query(""),
                               universe_id: str = Query("")):
        try:
            instance = template_service(universe_id, character, phase, costume, fit_id, outerwear)
            return instance.decide(character, phase, "costume-dressing", costume, proposal_id,
                payload.get("selected_ids"), outerwear=outerwear)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/template-proposals/{proposal_id}/accept")
    def accept_template_review(fit_id: str, proposal_id: str, payload: dict = Body(...), character: str = Query(...),
                               phase: str = Query(...), costume: str = Query(...), outerwear: str = Query(""),
                               universe_id: str = Query("")):
        try:
            instance = template_service(universe_id, character, phase, costume, fit_id, outerwear)
            return instance.accept_review(character, phase, "costume-dressing", costume, proposal_id,
                confirm=payload.get("confirm") is True, outerwear=outerwear)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/board")
    def board(fit_id: str, character: str, phase: str, costume: str, outerwear: str = "",
              universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            return fitting.board_service(character, phase, costume, fit_id, outerwear=outerwear).detail(
                character, phase, "costume-dressing", costume, outerwear=outerwear)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/views/{view}/candidates")
    def generate(fit_id: str, view: str, payload: dict = Body(...), universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            board_service = fitting.board_service(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, outerwear=payload.get("outerwear", ""))
            value = board_service.detail(payload["character"], payload["phase"], "costume-dressing",
                payload["costume"], outerwear=payload.get("outerwear", ""))
            return board_service.generate(payload["character"], payload["phase"], "costume-dressing",
                payload["costume"], view, count=payload.get("count", 4), render_mode="draft",
                expected_revision=value["revision"], costume_settings=payload.get("costume_settings"),
                outerwear=payload.get("outerwear", ""))
        except (FittingRoomError, ValueError, KeyError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/fitting-rooms/fits/{fit_id}/views/{view}/candidates/{candidate_id}/action")
    def candidate_action(fit_id: str, view: str, candidate_id: str, payload: dict = Body(...),
                         universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            board_service = fitting.board_service(payload.get("character", ""), payload.get("phase", ""),
                payload.get("costume", ""), fit_id, outerwear=payload.get("outerwear", ""))
            action = str(payload.get("action") or "")
            if action not in {"select", "unselect", "cancel"}:
                raise FittingRoomError("Only select, unselect, or cancel is available on a private test fit.")
            return board_service.board_action(payload["character"], payload["phase"], "costume-dressing",
                payload["costume"], view, candidate_id, action,
                expected_revision=payload.get("expected_revision", -1),
                expected_candidate_id=payload.get("expected_candidate_id", ""),
                expected_attempt_id=payload.get("expected_attempt_id", ""), outerwear=payload.get("outerwear", ""))
        except (FittingRoomError, ValueError, KeyError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/image/{view}")
    def image(fit_id: str, view: str, character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            result = service(universe_id).detail(character, phase, costume, fit_id, outerwear=outerwear)
            candidate_id = result["container"]["boards"].get(view, {}).get("selected_id")
            if not candidate_id:
                raise FittingRoomError("No selected image exists for this view.")
            candidate = result["container"]["boards"][view]["candidates"].get(candidate_id)
            image_path = Path(str((candidate or {}).get("image_path") or "")).resolve()
            if not image_path.is_relative_to(service(universe_id).library_root) or not image_path.is_file():
                raise FittingRoomError("The selected image is unavailable.")
            return FileResponse(image_path)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/original-image/{view}")
    def original_image(view: str, character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            app = resolve_app()
            if universe_id and universe_id != app.universe_id:
                raise FittingRoomError("The requested universe is not active.")
            from zet.services.character_asset_container_service import CharacterAssetContainerService
            board_service = CharacterAssetContainerService(app)
            detail = board_service.detail(character, phase, "costume-dressing", costume, outerwear=outerwear)
            board = detail["boards"].get(view) or {}
            candidate_id = board.get("selected_id")
            if not candidate_id:
                raise FittingRoomError("Original has no selected image for this view.")
            return FileResponse(board_service.candidate_image(character, phase, "costume-dressing", costume,
                view, candidate_id, outerwear=outerwear))
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/views/{view}/candidates/{candidate_id}/inputs/{index}")
    def candidate_input(fit_id: str, view: str, candidate_id: str, index: int, request: Request,
                        character: str, phase: str, costume: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            path = fitting.candidate_input(character, phase, costume, fit_id, view, candidate_id, index, outerwear=outerwear)
            return preview_response(path, fitting.app.config, "card", request)
        except (ValueError, OSError, KeyError) as exc:
            raise HTTPException(status_code=404, detail="Captured input is unavailable.") from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/candidates/{candidate_id}/image")
    def candidate_image(fit_id: str, candidate_id: str, character: str, phase: str, costume: str,
                        view: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            detail = fitting.detail(character, phase, costume, fit_id, outerwear=outerwear)
            board = detail["container"]["boards"].get(view) or {}
            candidate = (board.get("candidates") or {}).get(candidate_id)
            if candidate_id not in board.get("slots", []):
                raise FittingRoomError("Candidate is no longer in this view's board.")
            image_path = Path(str((candidate or {}).get("image_path") or "")).resolve()
            if not image_path.is_relative_to(fitting.library_root) or not image_path.is_file():
                raise FittingRoomError("The candidate image is unavailable.")
            return FileResponse(image_path)
        except (FittingRoomError, ValueError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/api/fitting-rooms/fits/{fit_id}/candidates/{candidate_id}/thumbnail")
    def candidate_thumbnail(fit_id: str, candidate_id: str, character: str, phase: str, costume: str,
                            view: str, outerwear: str = "", universe_id: str = Query("")):
        try:
            fitting = service(universe_id)
            detail = fitting.detail(character, phase, costume, fit_id, outerwear=outerwear)
            board = detail["container"]["boards"].get(view) or {}
            candidate = (board.get("candidates") or {}).get(candidate_id)
            if candidate_id not in board.get("slots", []):
                raise FittingRoomError("Candidate is no longer in this view's board.")
            image_path = Path(str((candidate or {}).get("image_path") or "")).resolve()
            if not image_path.is_relative_to(fitting.library_root) or not image_path.is_file():
                raise FittingRoomError("The candidate image is unavailable.")
            from zet.services.image_thumbnail_service import ImageThumbnailService
            runtime = str(getattr(fitting.app.config, "runtime_root", "") or "")
            cache = (Path(runtime) if runtime else fitting.library_root) / "cache" / "fitting-room-thumbnails"
            stat = image_path.stat()
            thumbnail = ImageThumbnailService(cache, max_side=480).create(
                image_path, f"{stat.st_size}-{stat.st_mtime_ns}")
            return FileResponse(thumbnail)
        except (FittingRoomError, ValueError, OSError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
