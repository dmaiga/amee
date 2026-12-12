"""Fichiers privés orphelins : présents sur le disque, mais plus référencés par aucune ligne de la base.

Causes : conversion de vidéo interrompue (zone temporaire), envoi dont l'enregistrement a échoué, ou ligne supprimée
sans que le fichier soit retiré. On ne touche qu'aux fichiers de plus de `AGE_MIN_JOURS` jours (un envoi en cours
n'est jamais supprimé). Les originaux de vidéos en échec sont gardés `ECHEC_JOURS` jours, le temps de relancer.
"""
import time
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.utils import timezone

AGE_MIN_JOURS = 2
ECHEC_JOURS = 30
TMP_JOURS = 1


def _fichiers(dossier):
    racine = Path(settings.PRIVATE_MEDIA_ROOT) / dossier
    if not racine.is_dir():
        return
    for chemin in racine.rglob("*"):
        if chemin.is_file():
            yield chemin


def _plus_vieux_que(chemin, jours):
    return chemin.stat().st_mtime < time.time() - jours * 86400


def _noms_references(modele, champ):
    return {str(n).replace("\\", "/") for n in modele._base_manager.exclude(**{champ: ""}).values_list(champ, flat=True)}


def orphelins():
    """Liste de (chemin, raison) des fichiers à supprimer."""
    from cms.models import Video
    from messagerie.models import Message
    from tickets.models import TicketMessage

    racine = Path(settings.PRIVATE_MEDIA_ROOT)
    trouves = []

    for chemin in _fichiers("videos/tmp"):
        if _plus_vieux_que(chemin, TMP_JOURS):
            trouves.append((chemin, "conversion de vidéo abandonnée"))

    references = {
        "videos/a_traiter": _noms_references(Video, "source"),
        "tickets/pieces": _noms_references(TicketMessage, "fichier"),
        "messagerie/pieces": _noms_references(Message, "fichier"),
    }
    for dossier, noms in references.items():
        for chemin in _fichiers(dossier):
            relatif = chemin.relative_to(racine).as_posix()
            if relatif not in noms and _plus_vieux_que(chemin, AGE_MIN_JOURS):
                trouves.append((chemin, f"fichier sans ligne en base ({dossier})"))
    return trouves


def vieux_echecs_video(maintenant=None):
    """Vidéos dont la conversion a échoué depuis plus de `ECHEC_JOURS` jours : l'original est abandonné."""
    from cms.models import Video

    maintenant = maintenant or timezone.now()
    seuil = maintenant - timedelta(days=ECHEC_JOURS)
    return list(Video._base_manager.filter(statut_traitement=Video.ECHEC, traitement_debut__lt=seuil).exclude(source=""))


def purger(dry_run=False):
    trouves = orphelins()
    echecs = vieux_echecs_video()
    if not dry_run:
        for chemin, _ in trouves:
            chemin.unlink(missing_ok=True)
        for video in echecs:
            video.source.storage.delete(video.source.name)
            type(video)._base_manager.filter(pk=video.pk).update(source="")
    return {"orphelins": len(trouves), "echecs_video": len(echecs), "detail": [(str(c), r) for c, r in trouves]}
