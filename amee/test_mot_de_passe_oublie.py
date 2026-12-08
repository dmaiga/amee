"""Mot de passe oublié: réponse identique pour tous, e-mail seulement pour un compte actif."""
import pytest
from django.urls import reverse

from accounts.models import User

pytestmark = pytest.mark.django_db


def _demander(client, email):
    return client.post(reverse("password_reset"), {"email": email}, follow=True)


def test_la_reponse_est_la_meme_et_seul_un_compte_actif_recoit_un_email(client, mailoutbox):
    User.objects.create_user(email="actif@test.ml", password="x", role="MEMBER")
    non_confirme = User.objects.create_user(email="inactif@test.ml", password="x", role="VISITEUR")
    non_confirme.is_active = False
    non_confirme.save()

    pages = {}
    for email in ("inconnu@test.ml", "inactif@test.ml", "actif@test.ml"):
        reponse = _demander(client, email)
        assert reponse.redirect_chain[-1][0] == reverse("password_reset_done")
        pages[email] = reponse.content.decode()
    # aucune différence visible: la page ne révèle pas l'existence d'un compte
    assert pages["inconnu@test.ml"] == pages["inactif@test.ml"] == pages["actif@test.ml"]
    assert [m.to[0] for m in mailoutbox] == ["actif@test.ml"]


def test_la_page_explique_le_cas_d_un_compte_non_confirme_et_reste_conditionnelle(client):
    page = _demander(client, "inconnu@test.ml").content.decode()
    assert "Si un compte existe pour cette adresse" in page
    assert reverse("renvoyer_confirmation") in page
    formulaire = client.get(reverse("password_reset")).content.decode()
    assert "Si un compte existe pour cette adresse, nous vous enverrons" in formulaire
