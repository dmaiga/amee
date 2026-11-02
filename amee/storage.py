"""Stockage privé des fichiers contenant des données personnelles.

Les fichiers sont écrits hors de `MEDIA_ROOT` (jamais servi par le serveur web)
et ne sont délivrés que par la vue `private_file`, après contrôle des droits.
"""
import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.urls import reverse


class PrivateMediaStorage(FileSystemStorage):
    # Lus à chaque appel pour suivre PRIVATE_MEDIA_ROOT (réglage d'environnement, tests).
    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        return reverse("private_file", args=[str(name).replace("\\", "/")])


def private_storage():
    # Callable: les migrations référencent cette fonction, pas un chemin local.
    return PrivateMediaStorage()
