"""HTTP delivery for authorized image previews."""
from pathlib import Path
import os

from fastapi import HTTPException, Request, Response
from fastapi.responses import FileResponse

from zet.services.image_thumbnail_service import ImageThumbnailService


def preview_response(source: Path, config, size: str, request: Request):
    side = ImageThumbnailService.SIZES.get(size)
    if side is None:
        raise HTTPException(400, "Unknown preview size.")
    root = Path(config.runtime_root or Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "Zet")
    cache = root / "cache" / "image-previews"
    try:
        preview = ImageThumbnailService(cache, max_side=side).create(source)
    except OSError as exc:
        raise HTTPException(404, "Preview image unavailable.") from exc
    etag = f'"{preview.stem}"'
    headers = {"ETag": etag, "Cache-Control": "private, no-cache"}
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)
    return FileResponse(preview, media_type="image/png", headers=headers)
