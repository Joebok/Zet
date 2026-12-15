"""Shared bounded, cached image previews."""
from __future__ import annotations

from io import BytesIO
import hashlib
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError
from zet.services.atomic_file_service import replace_with_retry


class ImageThumbnailService:
    REVISION = "png-alpha-v2"
    SIZES = {"card": 480, "working": 960}

    def __init__(self, cache: Path, *, max_side: int = 480):
        self.cache = Path(cache)
        self.max_side = max_side

    def create(self, source: Path, expected_version: str = "") -> Path:
        source = Path(source).resolve()
        try:
            stat = source.stat()
            revision = f"{stat.st_size}-{stat.st_mtime_ns}"
            key = hashlib.sha256(
                f"{source}\0{revision}\0{expected_version}\0{self.max_side}\0{self.REVISION}".encode()
            ).hexdigest()
            destination = self.cache / f"{key}.png"
            if destination.is_file():
                return destination
            contents = source.read_bytes()
            if expected_version and expected_version not in {revision, hashlib.sha256(contents).hexdigest()}:
                raise FileNotFoundError("Preview image changed. Refresh the overview.")
            after = source.stat()
            if (stat.st_size, stat.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise FileNotFoundError("Preview image changed. Refresh the overview.")
            with Image.open(BytesIO(contents)) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGBA")
                image.thumbnail((self.max_side, self.max_side), Image.Resampling.LANCZOS)
                output = BytesIO()
                image.save(output, format="PNG")
        except (OSError, ValueError, UnidentifiedImageError) as exc:
            raise FileNotFoundError("Preview image is unavailable or changed.") from exc
        self.cache.mkdir(parents=True, exist_ok=True)
        temporary = self.cache / f".{key}.{uuid4().hex}.tmp"
        try:
            temporary.write_bytes(output.getvalue())
            if not destination.is_file():
                try:
                    replace_with_retry(temporary, destination)
                except PermissionError:
                    if not destination.is_file():
                        raise
        finally:
            temporary.unlink(missing_ok=True)
        return destination
