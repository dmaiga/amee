"""Fichiers statiques de l'application, avec une version dans l'adresse.

Sans version, le navigateur peut réutiliser pendant des heures un CSS ou un script périmé après une mise à jour :
la page s'affiche alors sans les nouvelles classes. `{% static_v %}` ajoute `?v=<empreinte du contenu>` ; l'adresse
ne change que lorsque le fichier change.
"""
import hashlib
import os

from django import template
from django.contrib.staticfiles import finders
from django.templatetags.static import static

register = template.Library()
_empreintes = {}  # (chemin, date de modification, taille) -> empreinte


def _empreinte(chemin_absolu):
    stat = os.stat(chemin_absolu)
    cle = (chemin_absolu, stat.st_mtime_ns, stat.st_size)
    if cle not in _empreintes:
        with open(chemin_absolu, "rb") as fichier:
            _empreintes[cle] = hashlib.md5(fichier.read()).hexdigest()[:10]
    return _empreintes[cle]


@register.simple_tag
def static_v(chemin):
    """Adresse statique versionnée ; sans fichier source retrouvable, l'adresse ordinaire."""
    adresse = static(chemin)
    trouve = finders.find(chemin)
    if not trouve or isinstance(trouve, (list, tuple)):
        return adresse
    try:
        return f"{adresse}?v={_empreinte(trouve)}"
    except OSError:
        return adresse
