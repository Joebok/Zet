"""Image admission shared by costume design-reference workflows."""
import io

from PIL import Image

MAX_COSTUME_REFERENCE_BYTES = 25 * 1024 * 1024


def costume_reference_suffix(data: bytes, index: int) -> str:
    if not isinstance(data, bytes) or not data or len(data) > MAX_COSTUME_REFERENCE_BYTES:
        raise ValueError("Each image must be readable and no larger than 25 MiB.")
    try:
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
            image_format = str(image.format or "").lower()
    except Exception as exc:
        raise ValueError(f"Reference image {index} is not a valid image.") from exc
    suffix = {"jpeg": ".jpg", "png": ".png", "webp": ".webp", "gif": ".gif", "bmp": ".bmp"}.get(image_format)
    if not suffix:
        raise ValueError(f"Reference image {index} must be JPEG, PNG, WEBP, GIF, or BMP.")
    return suffix
