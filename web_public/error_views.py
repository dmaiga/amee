"""Pages d'erreur du site (400, 403, 404, 500, échec CSRF et autres 4xx/5xx).

Les gestionnaires sont déclarés dans amee/urls.py (handler400, handler403,
handler404, handler500) et dans settings.py (CSRF_FAILURE_VIEW).
Le gestionnaire 500 n'utilise ni base de données ni processeur de contexte:
il doit fonctionner même quand le reste de l'application est en panne.
"""
import logging
import uuid

from django.http import HttpResponse
from django.shortcuts import render
from django.template import loader

logger = logging.getLogger("django.request")

# code -> (titre, message, indication)
MESSAGES = {
    400: ("Requête invalide",
          "Le serveur n'a pas pu comprendre cette demande.",
          "Revenez à la page précédente et recommencez."),
    403: ("Accès refusé",
          "Vous n'avez pas les droits nécessaires pour consulter cette page.",
          "Si vous pensez que c'est une erreur, contactez-nous."),
    404: ("Page introuvable",
          "La page demandée n'existe pas ou a été déplacée.",
          "Vérifiez l'adresse, ou repartez de l'accueil."),
    405: ("Action non autorisée",
          "Cette page n'accepte pas cette action.",
          "Revenez à la page précédente."),
    410: ("Contenu supprimé",
          "Cette page n'est plus disponible.",
          "Repartez de l'accueil pour retrouver nos publications."),
    429: ("Trop de demandes",
          "Vous avez envoyé trop de demandes en peu de temps.",
          "Patientez quelques instants avant de réessayer."),
    500: ("Une erreur est survenue",
          "Le serveur a rencontré un problème. Ce n'est pas de votre faute.",
          "Réessayez dans un instant. Si le problème persiste, contactez-nous en indiquant la référence ci-dessous."),
    502: ("Service momentanément indisponible",
          "Le serveur ne répond pas correctement pour le moment.",
          "Réessayez dans quelques minutes."),
    503: ("Service momentanément indisponible",
          "Le site est en maintenance ou surchargé.",
          "Réessayez dans quelques minutes."),
    504: ("Le serveur met trop de temps à répondre",
          "La demande a pris trop de temps.",
          "Réessayez dans quelques minutes."),
}


def _generic_message(status):
    if 400 <= status < 500:
        return MESSAGES[400]
    return MESSAGES[500]


def render_error(request, status, **extra):
    """Rend la page d'erreur générique avec le bon code HTTP."""
    title, message, hint = MESSAGES.get(status) or _generic_message(status)
    if not hasattr(request, "user"):
        # Erreur levée avant l'authentification (ex. hôte non autorisé => 400): les processeurs de contexte
        # lisent `request.user`; sans lui, la page d'erreur provoquait elle-même une 500.
        from django.contrib.auth.models import AnonymousUser

        request.user = AnonymousUser()
    context = {"code": status, "title": title, "message": message, "hint": hint}
    context.update(extra)
    try:
        return render(request, "error.html", context, status=status)
    except Exception:
        # Hôte non autorisé et autres requêtes malformées: les processeurs de contexte (qui lisent l'hôte ou
        # la session) échouent à leur tour. On rend alors la page sans contexte de requête plutôt qu'une 500.
        logger.warning("Page d'erreur %s rendue sans contexte de requête", status, exc_info=True)
        return HttpResponse(loader.render_to_string("error.html", context), status=status)


def bad_request(request, exception=None):
    return render_error(request, 400)


def permission_denied(request, exception=None):
    return render_error(request, 403)


def page_not_found(request, exception=None):
    return render_error(request, 404)


def csrf_failure(request, reason=""):
    """Formulaire périmé: la session ou le jeton a expiré."""
    return render_error(
        request, 403,
        title="Votre session a expiré",
        message="Pour votre sécurité, le formulaire n'a pas été envoyé car la page est restée ouverte trop longtemps.",
        hint="Rechargez la page et recommencez. Si le formulaire n'a pas été envoyé, un brouillon peut être récupéré sur cet appareil pendant 24 h.",
        csrf=True,
    )


def server_error(request):
    """Erreur 500: page autonome, sans base de données ni contexte de requête."""
    reference = uuid.uuid4().hex[:8].upper()
    logger.error("Erreur 500 (référence %s) sur %s", reference, getattr(request, "path", "?"), exc_info=True)
    template = loader.get_template("500.html")
    return HttpResponse(template.render({"reference": reference}), status=500)
