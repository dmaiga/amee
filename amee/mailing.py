"""Emails d'accès. Aucun mot de passe n'est envoyé: l'utilisateur en choisit un
via un lien à durée limitée. Les échecs d'envoi sont journalisés et renvoyés à
l'appelant, jamais ignorés."""
import logging
import secrets

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMessage, send_mail
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

logger = logging.getLogger(__name__)


def absolute_url(path):
    return settings.SITE_URL.rstrip("/") + path


def login_url():
    return absolute_url(reverse("login"))


def set_unknown_password(user):
    """Mot de passe aléatoire que personne ne connaît (le lien de définition le remplace)."""
    user.set_password(secrets.token_urlsafe(32))


def password_setup_url(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    return absolute_url(reverse("password_reset_confirm", args=[uid, token]))


def salutation(prenom=""):
    """« Bonjour Aminata, » ou « Bonjour, » sans espace parasite quand le prénom est inconnu."""
    prenom = (prenom or "").strip()
    return f"Bonjour {prenom}," if prenom else "Bonjour,"


def send_mail_logged(subject, message, recipient, reply_to=None, bcc=None):
    """Envoi direct, réservé à `amee.courrier` (canal immédiat): tout le reste passe par `courrier.envoyer`.

    Renvoie True si l'envoi a réussi, False sinon (erreur journalisée)."""
    try:
        if reply_to or bcc:
            EmailMessage(
                subject, message, None, [recipient], bcc=list(bcc or []), reply_to=[reply_to] if reply_to else None,
            ).send(fail_silently=False)
        else:
            send_mail(subject, message, None, [recipient], fail_silently=False)
    except Exception:
        logger.exception("Échec d'envoi de l'email « %s » à %s", subject, recipient)
        return False
    return True


def send_password_setup_email(user, subject, intro):
    days = settings.PASSWORD_RESET_TIMEOUT // 86400
    message = (
        f"{intro}\n\n"
        f"Identifiant : {user.email}\n\n"
        f"Choisissez votre mot de passe avec ce lien (valable {days} jours) :\n"
        f"{password_setup_url(user)}\n\n"
        f"Ensuite, connectez-vous ici : {login_url()}\n\n"
        f"L'équipe AMEE"
    )
    from amee import courrier

    return courrier.envoyer(courrier.TypeCourrier.ACCES_MOT_DE_PASSE, user.email, subject, message, utilisateur=user)
