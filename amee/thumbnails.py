"""Derived public images. Original media are opened read-only and never rewritten."""
from io import BytesIO
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from PIL import Image, ImageOps


def thumbnail_url(field_file, width=640, force=False):
    if not field_file:
        return ""
    storage = field_file.storage
    source = field_file.name
    width = int(width)
    if width not in (96, 640):
        raise ValueError("Unsupported thumbnail width")
    path = PurePosixPath(source)
    derived = str(path.with_name(f"{path.stem}.thumb-{width}.webp"))
    if force and storage.exists(derived):
        storage.delete(derived)
    if not storage.exists(derived):
        try:
            with storage.open(source, "rb") as original:
                with Image.open(original) as image:
                    image = ImageOps.exif_transpose(image)
                    image.thumbnail((width, width if width == 96 else 1200))
                    if width == 96:
                        image = ImageOps.fit(image, (96, 96))
                    if image.mode not in ("RGB", "RGBA"):
                        image = image.convert("RGB")
                    result = BytesIO()
                    image.save(result, format="WEBP", quality=78, method=4)
            storage.save(derived, ContentFile(result.getvalue()))
        except (OSError, ValueError):
            return field_file.url
    return storage.url(derived)
