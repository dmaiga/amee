import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_page_profil_membre_affiche_les_periodes_d_adhesion(client, membre_actif):
    client.force_login(membre_actif)

    reponse = client.get(reverse("member_profile"))

    assert reponse.status_code == 200
    assert list(reponse.context["periodes"]) == list(membre_actif.membership.periodes.all())
