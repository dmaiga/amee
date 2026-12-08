"""Pages qui renvoyaient une erreur 500 sur le serveur de test (balayage des URL avec les données importées)."""
import pytest
from django.urls import reverse

from accounts.models import User

pytestmark = pytest.mark.django_db


def test_la_connexion_de_l_admin_ne_plante_pas_pour_un_anonyme(client):
    assert client.get("/admin/login/").status_code == 200


@pytest.mark.parametrize("modele", ["expertise", "langue", "secteuractivite", "zonegeographique"])
def test_ajout_d_une_entree_de_catalogue_dans_l_admin(client, modele):
    admin = User.objects.create_user(email="sa@test.ml", password="x", role="SUPERADMIN", is_superuser=True, is_staff=True)
    client.force_login(admin)
    assert client.get(f"/admin/roster/{modele}/add/").status_code == 200


def test_le_lien_de_la_demande_de_retour_ne_plante_pas(client):
    """Le lien de l'e-mail (`pourvoyeur_feedback` avec le seul identifiant) vise une mission inexistante: 404, jamais 500."""
    pourvoyeur = User.objects.create_user(email="p@test.ml", password="x", role="POURVOYEUR")
    client.force_login(pourvoyeur)
    assert client.get(reverse("pourvoyeur_feedback", args=[12345])).status_code in (302, 404)


def test_ajout_d_un_profil_pourvoyeur_dans_l_admin(client):
    admin = User.objects.create_user(email="sa2@test.ml", password="x", role="SUPERADMIN", is_superuser=True, is_staff=True)
    client.force_login(admin)
    assert client.get("/admin/portals/pourvoyeurprofile/add/").status_code == 200
