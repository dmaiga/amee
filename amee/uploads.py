"""Règles communes pour les fichiers téléversés.

Un seul endroit pour les types acceptés, la taille maximale, le contrôle du
contenu réel (signature) et la compression des images.
"""
import io
import os
import zipfile

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils.deconstruct import deconstructible
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 Mo
MAX_IMAGE_SIDE = 1600
MINIATURE_MAX_SIDE = 320
JPEG_QUALITY = 82

# Profils nommés: type de fichier -> extensions acceptées.
DOCUMENT = "document"
IMAGE = "image"
PIECE_JUSTIFICATIVE = "piece"
OFFICE = "office"
MESSAGERIE = "messagerie"
VIDEO = "video"

KIND_EXTENSIONS = {
    "pdf": {"pdf"},
    "docx": {"docx"},
    "doc": {"doc"},
    "xlsx": {"xlsx"},
    "pptx": {"pptx"},
    "jpeg": {"jpg", "jpeg"},
    "png": {"png"},
    "webp": {"webp"},
    "mp4": {"mp4"},
    "webm": {"webm"},
}

PROFILES = {
    DOCUMENT: ("pdf", "doc", "docx"),
    IMAGE: ("jpeg", "png", "webp"),
    PIECE_JUSTIFICATIVE: ("pdf", "doc", "docx", "jpeg", "png", "webp"),
    OFFICE: ("pdf", "doc", "docx", "xlsx", "pptx"),
    MESSAGERIE: ("pdf", "jpeg", "png", "webp"),
    VIDEO: ("mp4", "webm"),
}

# Taille maximale propre à un profil (octets); sinon MAX_UPLOAD_BYTES.
PROFILE_MAX_BYTES = {MESSAGERIE: 5 * 1024 * 1024, VIDEO: 300 * 1024 * 1024}

PROFILE_LABELS = {
    DOCUMENT: "PDF ou Word (.doc, .docx)",
    IMAGE: "image JPG, PNG ou WebP",
    PIECE_JUSTIFICATIVE: "PDF, Word ou image (JPG, PNG, WebP)",
    OFFICE: "PDF, Word, Excel ou PowerPoint",
    MESSAGERIE: "PDF ou image (JPG, PNG, WebP)",
    VIDEO: "vidéo MP4 ou WebM",
}

IMAGE_KINDS = {"jpeg", "png", "webp"}

OLE_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")


def accepted_extensions(profile):
    """Extensions (avec le point) acceptées par un profil, pour l'attribut `accept`."""
    exts = []
    for kind in PROFILES[profile]:
        exts.extend(sorted(KIND_EXTENSIONS[kind]))
    return exts


def max_bytes(profile=None):
    if profile == VIDEO:
        # Réglable sans toucher au code: VIDEO_MAX_MB dans les réglages (300 par défaut)
        from django.conf import settings

        return int(getattr(settings, "VIDEO_MAX_MB", 300)) * 1024 * 1024
    return PROFILE_MAX_BYTES.get(profile, MAX_UPLOAD_BYTES)


def max_mb(profile=None):
    return max_bytes(profile) // (1024 * 1024)


def _stream(upload):
    return getattr(upload, "file", upload)


def detect_kind(upload):
    """Type réel du fichier d'après son contenu, jamais d'après son nom."""
    stream = _stream(upload)
    stream.seek(0)
    head = stream.read(16)
    stream.seek(0)

    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] == b"ftyp" and head[8:12] in (b"isom", b"iso2", b"mp41", b"mp42", b"avc1", b"dash"):
        return "mp4"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm"
    if head.startswith(OLE_SIGNATURE):
        return "doc"
    if head.startswith(b"PK"):
        try:
            with zipfile.ZipFile(stream) as archive:
                names = set(archive.namelist())
        except zipfile.BadZipFile:
            return None
        finally:
            stream.seek(0)
        if "word/document.xml" in names:
            return "docx"
        if "xl/workbook.xml" in names:
            return "xlsx"
        if "ppt/presentation.xml" in names:
            return "pptx"
    return None


def validate_upload(upload, profile):
    """Refuse un fichier trop gros, d'un type non accepté ou dont le nom ment."""
    if upload.size > max_bytes(profile):
        raise ValidationError(f"Le fichier dépasse {max_mb(profile)} Mo.")

    kind = detect_kind(upload)
    if kind is None or kind not in PROFILES[profile]:
        raise ValidationError(f"Format non autorisé. Fichier attendu : {PROFILE_LABELS[profile]}.")

    ext = os.path.splitext(upload.name)[1].lower().lstrip(".")
    if ext not in KIND_EXTENSIONS[kind]:
        raise ValidationError("L'extension du fichier ne correspond pas à son contenu.")

    if kind in IMAGE_KINDS:
        _open_image(upload)
    return kind


def _open_image(upload):
    stream = _stream(upload)
    stream.seek(0)
    try:
        with Image.open(stream) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise ValidationError("Image illisible ou corrompue.")
    finally:
        stream.seek(0)


@deconstructible
class UploadValidator:
    """Validateur Django réutilisable (champs de modèle et de formulaire)."""

    def __init__(self, profile=PIECE_JUSTIFICATIVE):
        self.profile = profile

    def __call__(self, value):
        # Un fichier déjà enregistré n'est pas revérifié.
        if getattr(value, "_committed", False):
            return
        validate_upload(value, self.profile)

    def __eq__(self, other):
        return isinstance(other, UploadValidator) and self.profile == other.profile


def optimize_image(upload, kind, max_side=MAX_IMAGE_SIDE, convert_png=True):
    """Image redressée (EXIF), réduite, sans métadonnées (GPS compris), recompressée.

    Renvoie (ContentFile, extension). Un PNG sans transparence devient un JPEG,
    sauf si `convert_png=False` (le nom du fichier ne change alors jamais).
    """
    stream = _stream(upload)
    stream.seek(0)
    with Image.open(stream) as source:
        source.draft("RGB", (max_side * 2, max_side * 2))  # JPEG: décodage réduit, 2 à 3 fois plus rapide
        img = ImageOps.exif_transpose(source)
        img.load()

    if max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

    has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
    out = io.BytesIO()

    if kind == "png" and (has_alpha or not convert_png):
        img.convert("RGBA").save(out, "PNG", optimize=True)
        ext = "png"
    elif kind == "webp":
        img.convert("RGBA" if has_alpha else "RGB").save(out, "WEBP", quality=JPEG_QUALITY, method=6)
        ext = "webp"
    else:
        img.convert("RGB").save(out, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        ext = "jpg"

    return ContentFile(out.getvalue()), ext


def generer_miniature(upload, max_side=MINIATURE_MAX_SIDE):
    """Miniature JPEG/PNG/WebP à partir d'une image déjà validée. Renvoie (ContentFile, extension)."""
    kind = detect_kind(upload)
    return optimize_image(upload, kind, max_side=max_side)


def maj_miniature(instance, champ_source, champ_miniature, image_avant, max_side=MINIATURE_MAX_SIDE):
    """Régénère la miniature après l'enregistrement du champ source, si celui-ci a changé.

    `image_avant` est le nom du fichier source tel qu'il était en base avant cet
    enregistrement (`None` pour une création). À appeler juste après `super().save()`,
    puis sauvegarder l'instance avec `update_fields=[champ_miniature]` si `True` est renvoyé.
    """
    import uuid

    source = getattr(instance, champ_source)
    miniature = getattr(instance, champ_miniature)

    if not source:
        if miniature:
            miniature.delete(save=False)
            return True
        return False

    if image_avant == source.name and miniature:
        return False

    with source.open("rb") as fichier:
        contenu, ext = generer_miniature(fichier, max_side=max_side)
    miniature.save(f"{uuid.uuid4().hex}.{ext}", contenu, save=False)
    return True


def sanitize_upload(upload, profile, max_side=MAX_IMAGE_SIDE):
    """Valide puis, pour une image, compresse. Renvoie (fichier, extension)."""
    kind = validate_upload(upload, profile)
    if kind in IMAGE_KINDS:
        return optimize_image(upload, kind, max_side=max_side)
    stream = _stream(upload)
    stream.seek(0)
    return upload, sorted(KIND_EXTENSIONS[kind])[0]
