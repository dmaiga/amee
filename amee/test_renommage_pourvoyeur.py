"""Renommage client → pourvoyeur: anciennes adresses et migrations de données."""
import importlib

import pytest
from django.urls import reverse

from accounts.models import User

pytestmark = pytest.mark.django_db


def test_anciennes_adresses_client_redirigent_vers_pourvoyeur(client):
    nouveau = reverse("pourvoyeur-dashboard")
    ancien = nouveau.replace("/pourvoyeur/", "/client/", 1)
    reponse = client.get(ancien + "?x=1")
    assert reponse.status_code == 301
    assert reponse["Location"] == nouveau + "?x=1"


def test_ancien_lien_d_inscription_type_client_ouvre_le_formulaire_pourvoyeur(client):
    html = client.get("/inscription/?type=client").content.decode()
    assert 'data-draft="pourvoyeur-registration"' in html


def test_migration_du_role_client_vers_pourvoyeur():
    from django.apps import apps

    migration = importlib.import_module("accounts.migrations.0008_alter_user_role")
    ancien = User.objects.create_user(email="ancien@test.ml", password="x", role="POURVOYEUR")
    User.objects.filter(pk=ancien.pk).update(role="CLIENT")
    migration.client_vers_pourvoyeur(apps, None)
    ancien.refresh_from_db()
    assert ancien.role == "POURVOYEUR"
    migration.pourvoyeur_vers_client(apps, None)
    ancien.refresh_from_db()
    assert ancien.role == "CLIENT"


def test_migration_de_l_initiative_client_vers_pourvoyeur():
    from django.apps import apps

    migration = importlib.import_module("interactions.migrations.0007_alter_contactrequest_initie_par_and_more")
    assert callable(migration.client_vers_pourvoyeur) and callable(migration.pourvoyeur_vers_client)
