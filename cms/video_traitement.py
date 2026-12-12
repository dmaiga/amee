"""Traitement des vidéos téléversées: conversion ffmpeg en MP4 720p léger.

Flux: l'envoi dépose l'original dans une zone privée (`Video.source`, jamais servie), statut « en attente ».
`traiter_videos` (lancé juste après l'envoi et par cron) convertit, enregistre la version prête dans
`Video.fichier`, puis supprime l'original. Si la conversion échoue, l'original est gardé et le statut
passe à « échec » avec le message d'erreur, pour pouvoir relancer.
"""
import logging
import os
import shutil
import subprocess
import sys
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.utils import timezone

from amee import uploads
from cms.models import Video

journal = logging.getLogger("amee")


def ffmpeg_bin():
    return getattr(settings, "FFMPEG_BIN", "") or shutil.which("ffmpeg") or ""


def traitement_actif():
    """Vrai si les vidéos téléversées passent par la conversion (réglage actif et ffmpeg trouvé)."""
    return bool(getattr(settings, "VIDEO_TRAITEMENT", True) and ffmpeg_bin())


def _commande(source, sortie):
    # Un seul fil par défaut : un hébergement mutualisé limite les processus et ffmpeg y échoue sinon (« Resource temporarily unavailable »).
    threads = str(getattr(settings, "VIDEO_THREADS", 1))
    return [
        ffmpeg_bin(), "-y", "-v", "error", "-threads", threads, "-filter_threads", threads, "-i", str(source),
        "-vf", "scale=-2:min(720\\,ih)",            # 720p au plus, jamais agrandie
        "-c:v", "libx264", "-threads", threads, "-crf", "25", "-preset", getattr(settings, "VIDEO_PRESET", "medium"),
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(sortie),
    ]


def _zone_temporaire():
    dossier = Path(settings.PRIVATE_MEDIA_ROOT) / "videos" / "tmp"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def _reprendre_les_oublies():
    """Un traitement « en cours » depuis trop longtemps (processus tué) repart en attente."""
    limite = timezone.now() - timedelta(seconds=getattr(settings, "VIDEO_TRAITEMENT_TIMEOUT", 1800) + 300)
    return Video._base_manager.filter(statut_traitement=Video.EN_COURS, traitement_debut__lt=limite).update(
        statut_traitement=Video.ATTENTE
    )


def _reserver(video):
    """Prend la vidéo pour soi: évite qu'un autre passage (cron + envoi) la traite en double."""
    return Video._base_manager.filter(pk=video.pk, statut_traitement=Video.ATTENTE).update(
        statut_traitement=Video.EN_COURS, traitement_debut=timezone.now(), erreur_traitement=""
    ) == 1


def _echec(video, message):
    journal.warning("Traitement vidéo %s en échec: %s", video.pk, message)
    Video._base_manager.filter(pk=video.pk).update(statut_traitement=Video.ECHEC, erreur_traitement=message[:2000])


def traiter(video):
    """Convertit une vidéo en attente. Renvoie True si elle est prête."""
    if not _reserver(video):
        return False
    video.refresh_from_db()
    if not video.source or not os.path.exists(video.source.path):
        _echec(video, "Fichier original introuvable.")
        return False
    if not ffmpeg_bin():
        _echec(video, "ffmpeg est introuvable sur ce serveur.")
        return False

    sortie = _zone_temporaire() / f"{uuid.uuid4().hex}.mp4"
    try:
        resultat = subprocess.run(
            _commande(video.source.path, sortie), capture_output=True, text=True,
            timeout=getattr(settings, "VIDEO_TRAITEMENT_TIMEOUT", 1800),
        )
        if resultat.returncode != 0:
            _echec(video, (resultat.stderr or "ffmpeg a échoué sans message.").strip()[-1500:])
            return False
        if not sortie.exists() or sortie.stat().st_size < 1024:
            _echec(video, "La conversion n'a produit aucun fichier exploitable.")
            return False
        with sortie.open("rb") as flux:
            if uploads.detect_kind(flux) != "mp4":
                _echec(video, "Le fichier converti n'est pas un MP4 valide.")
                return False
            ancien = video.fichier.name if video.fichier else ""
            video.fichier.save(f"{uuid.uuid4().hex}.mp4", File(flux), save=False)
    except subprocess.TimeoutExpired:
        _echec(video, "Délai dépassé pendant la conversion.")
        return False
    except OSError as erreur:
        _echec(video, f"Erreur système : {erreur}")
        return False
    finally:
        sortie.unlink(missing_ok=True)

    # La version prête est enregistrée: on peut retirer l'original (et l'ancienne version remplacée)
    video.source.delete(save=False)
    if ancien and ancien != video.fichier.name:
        video.fichier.storage.delete(ancien)
    video.statut_traitement = Video.PRET
    video.erreur_traitement = ""
    video.save(update_fields=["fichier", "source", "statut_traitement", "erreur_traitement"])
    journal.info("Vidéo %s convertie et publiable.", video.pk)
    return True


def traiter_en_attente(limite=3):
    """Traite jusqu'à `limite` vidéos en attente. Renvoie (réussies, échouées)."""
    _reprendre_les_oublies()
    reussies = echouees = 0
    for video in list(Video._base_manager.filter(statut_traitement=Video.ATTENTE).order_by("ajoute_le")[:limite]):
        if traiter(video):
            reussies += 1
        else:
            video.refresh_from_db()
            echouees += video.statut_traitement == Video.ECHEC
    return reussies, echouees


def declencher_en_arriere_plan():
    """Lance `traiter_videos` sans attendre (le cron reste le filet de sécurité)."""
    if not (getattr(settings, "VIDEO_TRAITEMENT_AUTO", True) and traitement_actif()):
        return
    options = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000008 | 0x00000200}
    try:
        subprocess.Popen(
            [sys.executable, str(Path(settings.BASE_DIR) / "manage.py"), "traiter_videos"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **options,
        )
    except OSError as erreur:
        journal.warning("Impossible de lancer le traitement des vidéos en arrière-plan: %s", erreur)
