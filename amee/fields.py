"""Champs fichier qui contrôlent et compressent ce qu'ils enregistrent."""
import os
import uuid

from django.db import models

from amee import uploads
from amee.storage import private_storage


class SecureFieldMixin:
    """Valide le contenu réel à l'enregistrement, nomme le fichier de façon opaque
    et, pour une image, la redresse, la réduit et retire ses métadonnées.

    `private=True` range le fichier dans le stockage privé.
    """

    def __init__(self, *args, profile=uploads.PIECE_JUSTIFICATIVE, private=False,
                 max_side=uploads.MAX_IMAGE_SIDE, **kwargs):
        self.profile = profile
        self.private = private
        self.max_side = max_side
        if private:
            kwargs["storage"] = private_storage
        super().__init__(*args, **kwargs)
        self.validators.append(uploads.UploadValidator(profile))

    def deconstruct(self):
        name, path, args, kwargs = super().deconstruct()
        kwargs["profile"] = self.profile
        if self.private:
            kwargs["private"] = True
            kwargs.pop("storage", None)
        if self.max_side != uploads.MAX_IMAGE_SIDE:
            kwargs["max_side"] = self.max_side
        return name, path, args, kwargs

    def generate_filename(self, instance, filename):
        # Jamais le nom d'origine: caractères, doublons et noms devinables.
        ext = os.path.splitext(filename)[1].lower()
        return super().generate_filename(instance, f"{uuid.uuid4().hex}{ext}")

    def pre_save(self, model_instance, add):
        file = getattr(model_instance, self.attname)
        if file and not file._committed:
            content, ext = uploads.sanitize_upload(file.file, self.profile, max_side=self.max_side)
            file.file = content
            file.name = f"{uuid.uuid4().hex}.{ext}"
        return super().pre_save(model_instance, add)


class SecureFileField(SecureFieldMixin, models.FileField):
    pass


class SecureImageField(SecureFieldMixin, models.ImageField):
    def __init__(self, *args, profile=uploads.IMAGE, **kwargs):
        super().__init__(*args, profile=profile, **kwargs)
