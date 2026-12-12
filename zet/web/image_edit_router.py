"""HTTP boundary for deterministic Inventory image edits."""
from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import Response

from zet.services.image_edit_service import ImageEditSourceChanged


def create_image_edit_router(app_provider):
    router = APIRouter(prefix="/api/entity-library/image-editor", tags=["image-editor"])

    def call(method, *args):
        try:
            return method(*args)
        except ImageEditSourceChanged as exc:
            raise HTTPException(409, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(404, detail=str(exc).strip("'")) from exc
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(400, detail=str(exc)) from exc

    @router.post("/source")
    def source(data: dict = Body(...)):
        return call(app_provider().image_edit_service.source, data)

    @router.post("/preview")
    def preview(data: dict = Body(...)):
        payload, dimensions = call(app_provider().image_edit_service.preview, data)
        return Response(payload, media_type="image/png", headers={
            "Cache-Control": "no-store", "X-Image-Width": str(dimensions["width"]),
            "X-Image-Height": str(dimensions["height"]),
        })

    @router.post("/copies")
    def save_copy(data: dict = Body(...)):
        return call(app_provider().image_edit_service.save_copy, data)

    return router
