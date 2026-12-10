from django.utils import translation

from .error_views import render_error

# Codes déjà pris en charge par des gestionnaires dédiés (voir amee/urls.py).
GERES = {400, 403, 404, 500}


class FrenchPublicLanguageMiddleware:
    """Use French as the public site's default; translated detail URLs select English explicitly."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/" or request.path.startswith("/web/"):
            translation.activate("fr")
            request.LANGUAGE_CODE = "fr"
        return self.get_response(request)


class ErrorPagesMiddleware:
    """Habille les réponses d'erreur 4xx/5xx sans contenu (405, 410, 429, 502...).

    Les réponses qui ont déjà un corps (JSON, fichier, page personnalisée) et les
    requêtes qui n'attendent pas du HTML ne sont pas modifiées.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        status = response.status_code
        if (
            status >= 400
            and status not in GERES
            and not response.streaming
            and not response.content
            and "text/html" in request.headers.get("Accept", "")
        ):
            return render_error(request, status)
        return response
