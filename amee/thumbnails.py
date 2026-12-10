"""Derived public images. Original media are opened read-only and never rewritten.

La miniature est préparée en arrière-plan juste après l'envoi de l'image (voir `cms/signals.py`),
pour que ni la personne qui envoie ni le premier visiteur n'attendent. Tant qu'elle n'existe pas,
la page affiche l'image d'origine (déjà réduite à 1600 px à l'envoi).
"""
import threading
from io import BytesIO
from pathlib import PurePosixPath

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

WIDTHS = (96, 640)
_en_cours = set()
_verrou = threading.Lock()


def _derived_name(source, width):
    path = PurePosixPath(source)
    return str(path.with_name(f"{path.stem}.thumb-{width}.webp"))


def _generer(storage, source, width):
    derived = _derived_name(source, width)
    with storage.open(source, "rb") as original:
        with Image.open(original) as image:
            image.draft("RGB", (width * 2, width * 2))  # JPEG: décodage réduit, bien plus rapide
            image = ImageOps.exif_transpose(image)
            image.thumbnail((width, width if width == 96 else 1200))
            if width == 96:
                image = ImageOps.fit(image, (96, 96))
            if image.mode not in ("RGB", "RGBA"):
                image = image.convert("RGB")
            result = BytesIO()
            image.save(result, format="WEBP", quality=78, method=4)
    if storage.exists(derived):  # un autre traitement a fini avant nous
        return derived
    return storage.save(derived, ContentFile(result.getvalue()))


def _en_arriere_plan():
    return getattr(settings, "MINIATURES_ARRIERE_PLAN", True)


def _tache(storage, source):
    try:
        for width in WIDTHS:
            if not storage.exists(_derived_name(source, width)):
                _generer(storage, source, width)
    except (OSError, ValueError):
        pass  # la page garde l'image d'origine
    finally:
        with _verrou:
            _en_cours.discard(source)


def preparer_miniatures(field_file):
    """Prépare les miniatures sans faire attendre : un fil par image, jamais deux pour la même."""
    if not field_file:
        return
    storage, source = field_file.storage, field_file.name
    if all(storage.exists(_derived_name(source, w)) for w in WIDTHS):
        return
    if not _en_arriere_plan():
        _tache(storage, source)
        return
    with _verrou:
        if source in _en_cours:
            return
        _en_cours.add(source)
    threading.Thread(target=_tache, args=(storage, source), daemon=True).start()


def thumbnail_url(field_file, width=640, force=False):
    if not field_file:
        return ""
    storage = field_file.storage
    source = field_file.name
    width = int(width)
    if width not in WIDTHS:
        raise ValueError("Unsupported thumbnail width")
    derived = _derived_name(source, width)
    if force and storage.exists(derived):
        storage.delete(derived)
    if not storage.exists(derived):
        if _en_arriere_plan() and not force:
            preparer_miniatures(field_file)
            return field_file.url
        try:
            derived = _generer(storage, source, width)
        except (OSError, ValueError):
            return field_file.url
    return storage.url(derived)
