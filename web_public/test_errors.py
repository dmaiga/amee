"""Pages d'erreur: 400, 403, 404, 500, CSRF et autres codes 4xx/5xx."""
import pytest
from django.core.exceptions import PermissionDenied, SuspiciousOperation
from django.http import HttpResponse, JsonResponse
from django.urls import include, path
from django.views.decorators.http import require_POST

handler400 = "web_public.error_views.bad_request"
handler403 = "web_public.error_views.permission_denied"
handler404 = "web_public.error_views.page_not_found"
handler500 = "web_public.error_views.server_error"


def _interdit(request):
    raise PermissionDenied


def _invalide(request):
    raise SuspiciousOperation("test")


def _plante(request):
    raise RuntimeError("secret interne: mot-de-passe-db")


@require_POST
def _seulement_post(request):
    return HttpResponse("ok")


def _indisponible(request):
    return HttpResponse(status=503)


def _api_json(request):
    return JsonResponse({"erreur": "x"}, status=429)


urlpatterns = [
    path("interdit/", _interdit),
    path("invalide/", _invalide),
    path("plante/", _plante),
    path("seulement-post/", _seulement_post),
    path("indisponible/", _indisponible),
    path("api-json/", _api_json),
    path("", include("amee.urls")),  # adresses nommées du site (accueil, connexion, contact)
]

pytestmark = pytest.mark.urls("web_public.test_errors")


def test_404(client):
    reponse = client.get("/n-existe-pas/")
    html = reponse.content.decode()
    assert reponse.status_code == 404
    assert "Page introuvable" in html and "site-header" in html and "site-footer" in html


def test_403_permission_refusee(client):
    reponse = client.get("/interdit/")
    assert reponse.status_code == 403
    html = reponse.content.decode()
    assert "Accès refusé" in html
    assert "Se connecter" in html  # visiteur anonyme: on lui propose de se connecter


@pytest.mark.django_db
def test_403_connecte_ne_propose_pas_la_connexion(client):
    from accounts.models import User

    client.force_login(User.objects.create_user(email="a@test.ml", password="x", role="POURVOYEUR"))
    html = client.get("/interdit/").content.decode()
    assert "Accès refusé" in html and "Se connecter" not in html.split("<main")[1].split("</main>")[0]


def test_400(client):
    reponse = client.get("/invalide/")
    assert reponse.status_code == 400
    assert "Requête invalide" in reponse.content.decode()


def test_500_page_autonome_sans_fuite(client):
    client.raise_request_exception = False
    reponse = client.get("/plante/")
    html = reponse.content.decode()
    assert reponse.status_code == 500
    assert "Une erreur est survenue" in html and "référence" in html
    # aucun détail technique n'est exposé à l'utilisateur
    assert "mot-de-passe-db" not in html and "RuntimeError" not in html and "Traceback" not in html


def test_500_affiche_une_reference_qui_est_journalisee(client, caplog):
    import re

    client.raise_request_exception = False
    with caplog.at_level("ERROR", logger="django.request"):
        html = client.get("/plante/").content.decode()
    reference = re.search(r'mono-sm">([0-9A-F]{8})<', html).group(1)
    assert any(reference in r.getMessage() for r in caplog.records)


def test_csrf_failure(client):
    from django.test import Client

    strict = Client(enforce_csrf_checks=True)
    reponse = strict.post("/seulement-post/", {})
    html = reponse.content.decode()
    assert reponse.status_code == 403
    assert "Votre session a expiré" in html and "Revenir au formulaire" in html


def test_405_est_habille(client):
    reponse = client.get("/seulement-post/", HTTP_ACCEPT="text/html")
    assert reponse.status_code == 405
    assert "Action non autorisée" in reponse.content.decode()


def test_503_est_habille(client):
    reponse = client.get("/indisponible/", HTTP_ACCEPT="text/html")
    assert reponse.status_code == 503
    assert "Service momentanément indisponible" in reponse.content.decode()


def test_les_reponses_non_html_ne_sont_pas_modifiees(client):
    # une API ou un client qui n'attend pas du HTML garde sa réponse d'origine
    assert client.get("/indisponible/", HTTP_ACCEPT="application/json").content == b""
    json = client.get("/api-json/", HTTP_ACCEPT="text/html")
    assert json.status_code == 429 and json["Content-Type"] == "application/json"
