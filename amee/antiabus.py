"""Contrôle anti-abus des formulaires publics (inscription, renvoi, connexion).

Aucun service externe: un champ piège, un délai minimal de remplissage signé et des
limites de fréquence par adresse IP et par email. Une inscription détectée comme robot
ou menace ne reçoit aucun email, et la réponse affichée reste la même que pour une
inscription normale, pour ne rien révéler du contrôle.
"""
import hashlib
import logging
from datetime import timedelta

from django.conf import settings
from django.core import signing
from django.utils import timezone

from accounts.models import Tentative

logger = logging.getLogger(__name__)

PIEGE = "site_web_url"  # champ caché que seuls les robots remplissent
SALT = "amee.antiabus.formulaire"
DUREE_MAX_FORMULAIRE = 24 * 3600


def ip_client(request):
    """Adresse IP du visiteur. L'en-tête X-Forwarded-For n'est lu que derrière un proxy de confiance."""
    if getattr(settings, "ANTIABUS_PROXY_DE_CONFIANCE", False):
        transmise = request.META.get("HTTP_X_FORWARDED_FOR", "")
        if transmise:
            return transmise.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def empreinte(valeur):
    return hashlib.sha256(f"{settings.SECRET_KEY}|{valeur}".lower().encode()).hexdigest()


def jeton_formulaire():
    """Jeton signé portant l'heure d'affichage du formulaire."""
    return signing.dumps(timezone.now().timestamp(), salt=SALT)


def _delai_valide(jeton):
    try:
        affiche = signing.loads(jeton, salt=SALT, max_age=DUREE_MAX_FORMULAIRE)
    except signing.BadSignature:
        return False
    return timezone.now().timestamp() - affiche >= settings.ANTIABUS_DELAI_MINIMAL


def nombre_recent(kind, cle, fenetre):
    depuis = timezone.now() - fenetre
    return Tentative.objects.filter(kind=kind, cle=empreinte(cle), cree_le__gte=depuis).count()


def noter(kind, cle):
    Tentative.objects.create(kind=kind, cle=empreinte(cle))


def limite_atteinte(kind, cle, maximum, fenetre):
    return nombre_recent(kind, cle, fenetre) >= maximum


def controler_formulaire(request, kind, email=None):
    """Renvoie None si la soumission est saine, sinon la raison (journalisée, jamais affichée)."""
    if request.POST.get(PIEGE):
        return "champ piège rempli"
    if not _delai_valide(request.POST.get("antiabus_jeton", "")):
        return "jeton absent, invalide ou formulaire envoyé trop vite"

    ip = ip_client(request)
    if limite_atteinte(kind, ip, settings.ANTIABUS_MAX_PAR_IP_HEURE, timedelta(hours=1)):
        return "trop de soumissions depuis cette adresse"
    if email and limite_atteinte(kind, email, settings.ANTIABUS_MAX_PAR_EMAIL_JOUR, timedelta(days=1)):
        return "trop de soumissions pour cet email"
    return None


def enregistrer_soumission(request, kind, email=None):
    noter(kind, ip_client(request))
    if email:
        noter(kind, email)


def journaliser_blocage(request, kind, raison):
    logger.warning("Soumission %s écartée (%s) depuis %s", kind, raison, empreinte(ip_client(request))[:12])


def connexion_bloquee(request, email):
    """Trop d'échecs de connexion récents pour cette adresse IP ou cet email."""
    fenetre = timedelta(minutes=15)
    return (
        limite_atteinte("connexion", ip_client(request), settings.ANTIABUS_MAX_ECHECS_CONNEXION * 3, fenetre)
        or limite_atteinte("connexion", email or "", settings.ANTIABUS_MAX_ECHECS_CONNEXION, fenetre)
    )


def noter_echec_connexion(request, email):
    noter("connexion", ip_client(request))
    noter("connexion", email or "")
