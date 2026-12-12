from unittest.mock import patch

import pytest
from django.urls import reverse
from django.urls import resolve

from accounts.models import User
from interactions.models import DemandeContact
from memberships.models import Membership
from portals.models import PourvoyeurProfile


def test_routes_corrigees_et_anciens_liens(client):
    assert reverse("gallery_update", args=[7]) == "/backoffice/cms/galleries/7/modifier/"
    assert reverse("photo_delete", args=[7]) == "/backoffice/cms/galleries/photo/7/supprimer/"
    assert reverse("bo_paiement_bureau") == "/backoffice/tresorerie/paiement-bureau/"
    assert reverse("article_list") == "/portals/espace/articles/"
    assert resolve("/backoffice/backoffice/tresorerie/paiement-bureau/")
    assert resolve("/portals/espace/articke/")
    assert client.get("/backoffice/backoffice/tresorerie/paiement-bureau/").url == reverse("bo_paiement_bureau")
    assert client.get("/portals/espace/articke/").url == reverse("article_list")
    assert client.get("/backoffice/backoffice/tresorerie/paiement-bureau/7/").url == reverse(
        "bo_paiement_bureau_org", args=[7]
    )
    assert client.get(reverse("bo_paiement_bureau_org", args=[7])).url == reverse("bo_paiement_bureau")
    assert client.get("/backoffice/7/modifier/").url == reverse("gallery_update", args=[7])
    assert resolve("/backoffice/photo/7/supprimer/").func == resolve(
        reverse("photo_delete", args=[7])
    ).func
    assert reverse("pourvoyeur_feedback", args=[7]) == "/portals/pourvoyeur/donner-feedback/7/"
    assert reverse("pourvoyeur_feedback", args=["contact", 7]) == "/portals/pourvoyeur/feedback/contact/7/"


@pytest.mark.django_db
def test_demandes_contact_filtre_et_droits(client):
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    pourvoyeur = User.objects.create_user(email="client@example.test", password="secret", role="POURVOYEUR")
    consultant = User.objects.create_user(email="expert@example.test", password="secret", role="CONSULTANT")
    attente = DemandeContact.objects.create(demandeur=pourvoyeur, destinataire=consultant)
    DemandeContact.objects.create(demandeur=pourvoyeur, destinataire=consultant, statut="REFUSEE")
    url = reverse("bo_demandes_contact")

    client.force_login(pourvoyeur)
    assert client.get(url).status_code == 403
    client.force_login(bureau)
    response = client.get(url, {"statut": "EN_ATTENTE", "pourvoyeur": pourvoyeur.pk})
    assert response.status_code == 200
    assert list(response.context["demandes"]) == [attente]


@pytest.mark.django_db
def test_demandes_contact_signale_un_demandeur_proche_du_plafond(client):
    """Repérer un abus: un pourvoyeur avec beaucoup de demandes en attente simultanées est signalé."""
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    pourvoyeur = User.objects.create_user(email="client@example.test", password="secret", role="POURVOYEUR")
    for i in range(15):
        consultant = User.objects.create_user(
            email=f"expert{i}@example.test", password="secret", role="CONSULTANT",
        )
        DemandeContact.objects.create(demandeur=pourvoyeur, destinataire=consultant)

    client.force_login(bureau)
    response = client.get(reverse("bo_demandes_contact"))

    assert response.status_code == 200
    surveiller = list(response.context["demandeurs_a_surveiller"])
    assert len(surveiller) == 1
    assert surveiller[0]["demandeur_id"] == pourvoyeur.pk
    assert surveiller[0]["nb_en_attente"] == 15
    assert "15 / 20" in response.content.decode()


@pytest.mark.django_db
def test_renvoi_acces_ne_cree_pas_de_compte_et_signale_echec(client):
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    pourvoyeur = User.objects.create_user(email="client@example.test", password="secret", role="POURVOYEUR")
    profil = PourvoyeurProfile.objects.create(
        user=pourvoyeur, nom_entreprise="Exemple", secteur_activite="Conseil",
        email_pro=pourvoyeur.email, nom_contact="Contact", est_verifie=True,
    )
    url = reverse("bo_renvoyer_acces_pourvoyeur", args=[profil.pk])
    client.force_login(pourvoyeur)
    assert client.post(url).status_code == 403
    client.force_login(bureau)
    assert client.get(url).status_code == 405
    compte = User.objects.count()
    with patch("backoffice.member_views.send_password_setup_email", return_value=False) as envoyer:
        response = client.post(url, follow=True)
    assert response.status_code == 200
    assert envoyer.call_count == 1
    assert User.objects.count() == compte
    assert "échoué" in response.content.decode()


@pytest.mark.django_db
def test_renvoi_acces_membre_echec_visible_sans_nouveau_compte(client):
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    membre = User.objects.create_user(email="membre@example.test", password="secret", role="MEMBER")
    Membership.objects.create(user=membre, eligibilite_option="OPTION1")
    url = reverse("bo_renvoyer_acces_membre", args=[membre.pk])
    client.force_login(membre)
    assert client.post(url).status_code == 403
    client.force_login(bureau)
    assert client.get(url).status_code == 405
    compte = User.objects.count()
    with patch("backoffice.member_views.send_password_setup_email", return_value=False):
        response = client.post(url, follow=True)
    assert User.objects.count() == compte
    assert "échoué" in response.content.decode()


@pytest.mark.django_db
def test_signalements_est_une_page_a_part_reservee_a_la_gestion(client):
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    pourvoyeur = User.objects.create_user(email="client@example.test", password="secret", role="POURVOYEUR")
    url = reverse("bo_signalements")
    client.force_login(pourvoyeur)
    assert client.get(url).status_code == 403
    client.force_login(bureau)
    reponse = client.get(url)
    assert reponse.status_code == 200
    assert "Signalements" in reponse.content.decode()
    assert "incidents" not in client.get(reverse("bo_demandes_contact")).context


@pytest.mark.django_db
def test_modifier_un_bureau_corrige_la_date_d_affiliation_et_suspend_au_besoin(client):
    from datetime import date
    from organizations.models import Organization

    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    org = Organization.objects.create(nom="Bureau Test", email_contact="b@test.ml", est_affilie=True)
    client.force_login(bureau)
    reponse = client.post(reverse("bo_organisation_edit", args=[org.pk]), {
        "nom": "Bureau Test", "email_contact": "b@test.ml", "date_affiliation": "2020-01-15",
    })
    assert reponse.status_code == 302
    org.refresh_from_db()
    assert org.date_affiliation == date(2020, 1, 15) and org.date_affiliation_verifiee
    client.post(reverse("bo_organisation_basculer", args=[org.pk]))
    org.refresh_from_db()
    assert org.est_actif is False
