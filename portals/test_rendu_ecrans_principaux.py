"""Rendu des écrans principaux des espaces connectés, sous Django 5.2 (voir docs/deploy.md).

Le code vise Django 6; seuls quelques tests ciblaient jusqu'ici son rendu sous 5.2 (voir
docs/audit/suivi-ecarts-restants.md, item P2 « Django 5.2 »). Ce module parcourt les écrans
principaux des espaces membre/consultant et pourvoyeur pour repérer une régression de rendu
silencieuse, sans tester la logique métier déjà couverte ailleurs.
"""
import pytest
from django.urls import reverse

from portals.models import PourvoyeurProfile

ECRANS_MEMBRE_CONSULTANT = [
    "portal_dashboard",
    "member_profile",
    "edit_profile",
    "roster_dashboard",
    "membership_detail",
    "resources_list",
    "article_list",
    "opportunities_list",
    "consultant_mission_list",
]

# Réservés aux consultants validés : un membre sans profil validé en est refusé (voir test_menu_situations.py),
# leur rendu pour un consultant est couvert par `test_le_consultant_garde_l_acces_a_ses_pages`.

ECRANS_POURVOYEUR = [
    "pourvoyeur-dashboard",
    "pourvoyeur_experts",
    "pourvoyeur_missions",
    "pourvoyeur_invitations",
    "pourvoyeur_missions_confirmees",
    "pourvoyeur_mises_en_relation",
    "pourvoyeur_feedback_list",
    "pourvoyeur_profile_settings",
]


@pytest.fixture
def pourvoyeur_verifie(db, django_user_model):
    user = django_user_model.objects.create_user(
        email="pourvoyeur-rendu@test.ml", password="mdp-de-test-123", role="POURVOYEUR",
    )
    PourvoyeurProfile.objects.create(
        user=user, nom_entreprise="Exemple SARL", secteur_activite="Conseil",
        email_pro=user.email, telephone_pro="+22300000000", nom_contact="Contact Test",
        fonction_contact="Directeur", est_verifie=True,
    )
    return user


@pytest.mark.parametrize("nom", ECRANS_MEMBRE_CONSULTANT)
def test_ecrans_membre_sans_profil_roster(client, membre_actif, nom):
    """Un membre actif sans profil consultant encore déposé voit ses écrans sans erreur."""
    client.force_login(membre_actif)
    assert client.get(reverse(nom)).status_code == 200, nom


@pytest.mark.parametrize("nom", ECRANS_POURVOYEUR)
def test_ecrans_pourvoyeur_verifie(client, pourvoyeur_verifie, nom):
    client.force_login(pourvoyeur_verifie)
    assert client.get(reverse(nom)).status_code == 200, nom
