"""Lot 16c : profils et appel à mission rendus par le composant commun de champ."""

import pytest
from django.urls import reverse

from portals.test_rendu_ecrans_principaux import pourvoyeur_verifie  # noqa: F401  (fixture)


def _page(client, nom):
    reponse = client.get(reverse(nom))
    assert reponse.status_code == 200
    return reponse.content.decode()


@pytest.mark.django_db
def test_profil_membre_champs_communs(client, membre_actif):
    client.force_login(membre_actif)
    html = _page(client, "edit_profile")
    assert html.count("amee-champ-libelle") >= 7
    for libelle in ("Prénom", "Nationalité", "Pays de résidence", "Téléphone officiel", "Photo de profil"):
        assert libelle in html
    assert "input-bordered" not in html and 'id="photoInput"' in html


@pytest.mark.django_db
def test_profil_membre_erreur_sous_le_champ(client, membre_actif):
    client.force_login(membre_actif)
    reponse = client.post(reverse("edit_profile"), {"first_name": "A", "last_name": "B", "phone": "12"})
    assert reponse.status_code == 200
    assert "Numéro invalide" in reponse.content.decode()
    assert "amee-champ-erreur" in reponse.content.decode()


@pytest.mark.django_db
def test_profil_pourvoyeur_champs_communs(client, pourvoyeur_verifie):  # noqa: F811
    client.force_login(pourvoyeur_verifie)
    html = _page(client, "pourvoyeur_profile_settings")
    for libelle in ("Logo", "Email professionnel", "Nom du contact", "Fonction"):
        assert libelle in html
    assert "input-bordered" not in html and "amee-section" in html


@pytest.mark.django_db
def test_appel_a_mission_etapes_et_champs_communs(client, pourvoyeur_verifie):  # noqa: F811
    client.force_login(pourvoyeur_verifie)
    html = _page(client, "pourvoyeur_mission_create")
    assert html.count('class="amee-section mission-step-content') == 5
    assert "Visible par tous les consultants validés." in html
    assert "<option value=\"PUBLIQUE\" selected>Public</option>" in html
    for libelle in ("Titre de l&#x27;appel à mission", "Date limite de candidature", "Visibilité", "Mode de travail"):
        assert libelle in html or libelle.replace("&#x27;", "'") in html
    assert "input-bordered" not in html
    assert "Appel à mission public : visible par tous" not in html


@pytest.mark.django_db
def test_appel_a_mission_erreur_conservee_sous_le_champ(client, pourvoyeur_verifie):  # noqa: F811
    client.force_login(pourvoyeur_verifie)
    reponse = client.post(reverse("pourvoyeur_mission_create"), {
        "titre": "Évaluation d'impact", "description": "x", "domaine": "eau", "type_publication": "PUBLIQUE",
    })
    html = reponse.content.decode()
    assert reponse.status_code == 200
    assert "Une mission publique doit avoir une date de fin." in html
    assert "Évaluation d&#x27;impact" in html
