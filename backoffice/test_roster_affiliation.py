"""Filtres du roster et vérification manuelle des dates d'affiliation."""

from datetime import date

import pytest
from django.urls import reverse

from accounts.models import User
from organizations.models import Organization
from roster.models import ConsultantProfile


@pytest.mark.django_db
def test_filtre_domaine_roster_pour_bureau_et_compta(client):
    eau = User.objects.create_user(email="eau@test.ml", password="test-123", role="CONSULTANT")
    mines = User.objects.create_user(email="mines@test.ml", password="test-123", role="CONSULTANT")
    ConsultantProfile.objects.create(user=eau, statut="SOUMIS", mots_cles=["eau"])
    ConsultantProfile.objects.create(user=mines, statut="SOUMIS", mots_cles=["mines"])

    for role in ("BUREAU", "COMPTA"):
        agent = User.objects.create_user(email=f"{role.lower()}@test.ml", password="test-123", role=role)
        client.force_login(agent)
        reponse = client.get(reverse("bo_roster"), {"domaine": "eau"})
        assert reponse.status_code == 200
        assert [p.user_id for p in reponse.context["profils"]] == [eau.pk]
        assert reponse.context["selected_domaine"] == "eau"


@pytest.mark.django_db
def test_date_affiliation_verifiee_apres_saisie_autorisee(client):
    organisation = Organization.objects.create(
        nom="Bureau Test", email_contact="bureau@test.ml", est_affilie=True,
        date_affiliation=date(2026, 4, 12),
    )
    url = reverse("bo_organisation_detail", args=[organisation.pk])
    public = reverse("organization_detail", args=[organisation.pk])
    assert "Membre depuis" not in client.get(public).content.decode()

    pourvoyeur_user = User.objects.create_user(email="client@test.ml", password="test-123", role="POURVOYEUR")
    client.force_login(pourvoyeur_user)
    assert client.post(url, {"date_affiliation": "2020-01-15"}).status_code == 403
    organisation.refresh_from_db()
    assert not organisation.date_affiliation_verifiee

    for role in ("BUREAU", "COMPTA"):
        agent = User.objects.create_user(email=f"{role.lower()}@test.ml", password="test-123", role=role)
        client.force_login(agent)
        reponse = client.post(url, {"date_affiliation": "2020-01-15"})
        assert reponse.status_code == 302
        organisation.refresh_from_db()
        assert organisation.date_affiliation == date(2020, 1, 15)
        assert organisation.date_affiliation_verifiee

    assert "Membre depuis le 15/01/2020" in client.get(public).content.decode()
