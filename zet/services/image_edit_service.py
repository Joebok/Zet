"""Deterministic whole-image adjustments saved as independent Inventory copies."""
from __future__ import annotations

from io import BytesIO
import hashlib
import json
import math
import re

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from zet.services.entity_library_service import EntityLibraryServiceError


MAX_SOURCE_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 32_000_000
MAX_OUTPUT_BYTES = 32 * 1024 * 1024
RECIPE_VERSION = 1
_SAVE_ID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)


class ImageEditSourceChanged(ValueError):
    """The selected image binding or bytes changed since the editor opened."""


class ImageEditService:
    def __init__(self, zet_app):
        self.app = zet_app

    @staticmethod
    def _selector(data: dict) -> tuple[str, str]:
        allowed = {"asset_id", "reference_key", "source_sha256", "source_width", "source_height", "label", "animated"}
        if not isinstance(data, dict) or set(data) - allowed:
            raise ValueError("Choose one Inventory image to edit.")
        asset_id = data.get("asset_id", "")
        reference_key = data.get("reference_key", "")
        if not asset_id and not reference_key:
            raise ValueError("Choose one Inventory image to edit.")
        if not all(isinstance(value, str) for value in (asset_id, reference_key)):
            raise ValueError("Image identity must be text.")
        return asset_id, reference_key

    def _asset(self, data: dict) -> tuple[dict, bytes, dict]:
        asset_id, reference_key = self._selector(data)
        library = self.app.entity_library_service
        try:
            if reference_key:
                binding = library.resolve_reference(reference_key)
                if asset_id and binding["asset_id"] != asset_id:
                    raise ImageEditSourceChanged("The logical reference now points to another image. Reopen the editor.")
                asset_id = binding["asset_id"]
            asset = library.image_binding(asset_id)
        except (EntityLibraryServiceError, KeyError) as exc:
            raise ValueError(str(exc)) from exc
        payload = self.app.path_service.resolve_served_path(asset["image_path"]).read_bytes()
        if not payload or len(payload) > MAX_SOURCE_BYTES:
            raise ValueError("Reference image must be no larger than 32 MiB.")
        digest = hashlib.sha256(payload).hexdigest()
        expected = data.get("source_sha256", "")
        if expected and (not isinstance(expected, str) or expected != digest):
            raise ImageEditSourceChanged("The reference changed. Reopen the editor before continuing.")
        try:
            with Image.open(BytesIO(payload)) as image:
                if image.format not in {"PNG", "JPEG", "WEBP", "GIF"}:
                    raise ValueError("Choose a PNG, JPEG, WEBP, or GIF reference image.")
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError("Reference image exceeds the 32 million pixel editor limit.")
                image.seek(0)
                oriented = ImageOps.exif_transpose(image).convert("RGBA")
        except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
            raise ValueError("Reference image is invalid or too large to edit.") from exc
        source = {"asset_id": asset_id, "reference_key": reference_key,
                  "source_sha256": digest, "source_width": oriented.width,
                  "source_height": oriented.height, "label": asset.get("label") or asset_id,
                  "animated": bool(getattr(image, "is_animated", False))}
        return asset, payload, {**source, "image": oriented}

    def source(self, data: dict) -> dict:
        _, _, source = self._asset(data)
        source.pop("image")
        return source

    @staticmethod
    def normalize_recipe(data: dict) -> dict:
        if not isinstance(data, dict) or set(data) - {"version", "rotation", "flip_horizontal", "flip_vertical", "saturation", "blur", "opacity", "crop"}:
            raise ValueError("Image adjustments contain an unsupported setting.")
        version = data.get("version", RECIPE_VERSION)
        if type(version) is not int or version != RECIPE_VERSION:
            raise ValueError("Image adjustment recipe version is unsupported.")
        rotation = data.get("rotation", 0)
        saturation = data.get("saturation", 1)
        blur = data.get("blur", 0)
        opacity = data.get("opacity", 1)
        if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
               for value in (rotation, saturation, blur, opacity)):
            raise ValueError("Image adjustments must be finite numbers.")
        if not -180 <= rotation <= 180 or not 0 <= saturation <= 2 or not 0 <= blur <= 20 or not 0 <= opacity <= 1:
            raise ValueError("Image adjustment is outside its supported range.")
        flips = (data.get("flip_horizontal", False), data.get("flip_vertical", False))
        if any(not isinstance(value, bool) for value in flips):
            raise ValueError("Flip settings must be true or false.")
        crop = data.get("crop")
        if crop is not None and (not isinstance(crop, list) or len(crop) != 4
                                 or any(type(value) is not int for value in crop)):
            raise ValueError("Crop bounds must contain four whole-pixel values.")
        return {"version": RECIPE_VERSION, "rotation": float(rotation),
                "flip_horizontal": flips[0], "flip_vertical": flips[1],
                "saturation": float(saturation), "blur": float(blur),
                "opacity": float(opacity), "crop": list(crop) if crop is not None else None}

    @staticmethod
    def transform(image: Image.Image, recipe: dict) -> Image.Image:
        settings = ImageEditService.normalize_recipe(recipe)
        output = image.copy()
        if settings["flip_horizontal"]:
            output = ImageOps.mirror(output)
        if settings["flip_vertical"]:
            output = ImageOps.flip(output)
        if settings["rotation"]:
            radians = math.radians(settings["rotation"])
            rotated_width = math.ceil(abs(output.width * math.cos(radians))
                                      + abs(output.height * math.sin(radians)))
            rotated_height = math.ceil(abs(output.width * math.sin(radians))
                                       + abs(output.height * math.cos(radians)))
            if (rotated_width + 2) * (rotated_height + 2) > MAX_PIXELS:
                raise ValueError("Edited image exceeds the 32 million pixel output limit.")
            # Pillow's RGBa mode keeps the transparent edge colors premultiplied
            # while the interpolation kernel creates new edge pixels.
            output = output.convert("RGBa").rotate(
                -settings["rotation"], resample=Image.Resampling.BICUBIC,
                expand=True, fillcolor=(0, 0, 0, 0),
            ).convert("RGBA")
        if output.width * output.height > MAX_PIXELS:
            raise ValueError("Edited image exceeds the 32 million pixel output limit.")
        if settings["saturation"] != 1:
            alpha = output.getchannel("A")
            output = ImageEnhance.Color(output.convert("RGB")).enhance(settings["saturation"]).convert("RGBA")
            output.putalpha(alpha)
        if settings["blur"]:
            output = output.convert("RGBa").filter(
                ImageFilter.GaussianBlur(settings["blur"])
            ).convert("RGBA")
        if settings["opacity"] != 1:
            output.putalpha(output.getchannel("A").point(lambda value: round(value * settings["opacity"])))
        if settings["crop"] is not None:
            left, top, right, bottom = settings["crop"]
            if left < 0 or top < 0 or right <= left or bottom <= top or right > output.width or bottom > output.height:
                raise ValueError("Crop must be a positive rectangle inside the transformed image.")
            output = output.crop((left, top, right, bottom))
        return output

    def preview(self, data: dict) -> tuple[bytes, dict]:
        if not isinstance(data, dict) or set(data) != {"source", "recipe"} or not isinstance(data["source"], dict):
            raise ValueError("Preview requires a source and adjustments.")
        _, _, source = self._asset(data["source"])
        image = self.transform(source["image"], data["recipe"])
        output = BytesIO()
        image.save(output, format="PNG", optimize=False)
        payload = output.getvalue()
        if len(payload) > MAX_OUTPUT_BYTES:
            raise ValueError("Edited preview exceeds the 32 MiB output limit.")
        return payload, {"width": image.width, "height": image.height}

    def save_copy(self, data: dict) -> dict:
        if (not isinstance(data, dict) or set(data) != {"source", "recipe", "label", "save_id"}
                or not isinstance(data["source"], dict) or not isinstance(data["label"], str)
                or not data["label"].strip() or len(data["label"]) > 200
                or not isinstance(data["save_id"], str) or not _SAVE_ID.fullmatch(data["save_id"])):
            raise ValueError("Edited copy needs a label and valid save identity.")
        recipe = self.normalize_recipe(data["recipe"])
        selector = data["source"]
        if not re.fullmatch(r"[0-9a-f]{64}", str(selector.get("source_sha256", "")), re.I):
            raise ValueError("Reopen the source before saving an edited copy.")
        selector_key = selector.get("reference_key") or selector.get("asset_id")
        origin_key = "image-edit:" + data["save_id"]
        library = self.app.entity_library_service
        existing = library.repository.fetchone("SELECT asset_id FROM assets WHERE origin_key=?", (origin_key,))
        if existing:
            result = library.get_asset(existing["asset_id"])
            provenance = next((item for item in result.get("provenance", [])
                               if item["relation_type"] == "generated_from"), None)
            details = json.loads(provenance["details_json"]) if provenance else {}
            if (details.get("source_sha256") != selector.get("source_sha256")
                    or details.get("source_selector") != selector_key
                    or details.get("recipe") != recipe
                    or result.get("label") != data["label"].strip()):
                raise ValueError("This save was already used for a different edit. Reopen and save again.")
            return {"asset": result, "width": result.get("width"), "height": result.get("height"), "reused": True}
        _, _, source = self._asset(selector)
        image = self.transform(source["image"], recipe)
        output = BytesIO()
        image.save(output, format="PNG", optimize=False)
        payload = output.getvalue()
        if len(payload) > MAX_OUTPUT_BYTES:
            raise ValueError("Edited image exceeds the 32 MiB output limit.")
        digest = hashlib.sha256(payload).hexdigest()
        provenance = {"source": "image_editor", "source_asset_id": source["asset_id"],
                      "source_selector": selector_key, "source_sha256": source["source_sha256"],
                      "source_width": source["source_width"], "source_height": source["source_height"],
                      "recipe": recipe, "output_sha256": digest}
        try:
            asset = self.app.entity_library_import(data["label"].strip(), "image/png", payload,
                origin="image_edit", origin_key=origin_key, provenance_details=provenance)
        except Exception:
            # An origin-key retry can race another request. Verify it before reuse.
            existing = library.repository.fetchone("SELECT asset_id FROM assets WHERE origin_key=?", (origin_key,))
            if not existing:
                raise
            result = library.get_asset(existing["asset_id"])
            record = next((item for item in result.get("provenance", [])
                           if item["relation_type"] == "generated_from"), None)
            details = json.loads(record["details_json"]) if record else {}
            if details != provenance or result.get("label") != data["label"].strip():
                raise ValueError("This save was already used for a different edit.")
            asset = result
        return {"asset": asset, "width": image.width, "height": image.height, "reused": False}
