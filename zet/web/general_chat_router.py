"""Universe-bound JSON API for the general question chat."""
import base64
import binascii

from fastapi import APIRouter, HTTPException, Request


def create_general_chat_router(resolve_app):
    router = APIRouter()

    def service():
        return resolve_app().general_chat_service

    @router.get("/api/general-chat")
    def detail(request: Request):
        return service().detail(request.query_params.get("draft", ""), int(request.query_params.get("image_count", "0")))

    @router.post("/api/general-chat/context")
    def context(payload: dict):
        try:
            return resolve_app().ask_context_service.preview(payload)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/general-chat/sections")
    def sections(payload: dict):
        try:
            return resolve_app().ask_context_service.preview(payload, sections_only=True)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/general-chat/context-image")
    def context_image(payload: dict):
        from fastapi.responses import Response
        try:
            data, label = resolve_app().ask_context_service.context_image(
                payload.get("offer"), payload.get("digest"), payload.get("asset_id"), payload.get("checksum"))
            return Response(data, media_type="application/octet-stream", headers={"X-Image-Name": label})
        except (ValueError, KeyError, TypeError, OSError) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/general-chat/model")
    def set_model(payload: dict):
        try:
            return service().set_model(payload.get("model"))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/general-chat/send")
    def send(payload: dict):
        try:
            image = base64.b64decode(payload.get("image", ""), validate=True) if payload.get("image") else b""
            return service().send(payload.get("text", ""), image_bytes=image, context=payload.get("context"),
                                  context_images=payload.get("context_images"), image_name=payload.get("image_name", ""), operation_id=payload.get("operation_id", ""))
        except (ValueError, KeyError, TypeError, OSError, binascii.Error) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.post("/api/general-chat/clear")
    def clear():
        return service().clear()

    @router.post("/api/general-chat/retry/{turn_id}")
    def retry(turn_id: str):
        try:
            return service().retry(turn_id)
        except (ValueError, StopIteration) as exc:
            raise HTTPException(400, str(exc)) from exc

    @router.get("/api/general-chat/image/{image_id}")
    def image(image_id: str):
        from fastapi.responses import FileResponse
        import re
        if not re.fullmatch(r"[a-f0-9]{32}", image_id):
            raise HTTPException(404)
        path = service().root / "attachments" / f"{image_id}.png"
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path)

    return router
