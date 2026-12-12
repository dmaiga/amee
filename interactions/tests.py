"""Mise en contact entre pourvoyeurs d'emploi et consultants."""
from datetime import timedelta
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import User
from interactions import services
from interactions.models import DemandeContact
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile
from courrier.testing import vider_la_file

PDF = b"%PDF-1.4 cv"


def _png():
    out = BytesIO()
    Image.new("RGB", (20, 20), "white").save(out, "PNG")
    return out.getvalue()


@pytest.fixture
def consultant(db):
    user = User.objects.create_user(
        email="consultant@test.ml", password="mdp-de-test-123", role="CONSULTANT",
        first_name="Aminata", last_name="KONATE", phone="+22370000001",
    )
    user.photo = SimpleUploadedFile("p.png", _png(), "image/png")
    user.save()
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    return user


@pytest.fixture
def profil(consultant):
    return ConsultantProfile.objects.create(
        user=consultant, statut="VALIDE", titre_professionnel="Spécialiste EIES", resume_public="Résumé.",
        domaines_expertise="Eau", lien_linkedin="https://linkedin.com/in/aminata",
        cv_public=SimpleUploadedFile("cv.pdf", PDF, "application/pdf"),
        cv_document=SimpleUploadedFile("eval.pdf", PDF, "application/pdf"),
        date_validation=timezone.now(),
    )


def _pourvoyeur(email="rh@entreprise.ml"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(
        user=user, email_pro=email, nom_entreprise="Entreprise SA", secteur_activite="Mines",
        nom_contact="Awa", telephone_pro="1", est_verifie=True, statut_onboarding="VALIDE")
    return user


@pytest.fixture
def pourvoyeur(db):
    return _pourvoyeur()


# ---------- Règles du service ----------

def test_demande_puis_acceptation(consultant, pourvoyeur):
    demande = services.creer_demande(pourvoyeur, consultant, message="Bonjour")
    assert demande.statut == "EN_ATTENTE" and not services.pourvoyeur_a_acces(pourvoyeur, consultant)
    services.repondre(demande, accepte=True)
    assert services.pourvoyeur_a_acces(pourvoyeur, consultant)


def test_une_seule_demande_vivante(consultant, pourvoyeur):
    services.creer_demande(pourvoyeur, consultant)
    with pytest.raises(services.DemandeImpossible, match="déjà en attente"):
        services.creer_demande(pourvoyeur, consultant)


def test_nouvelle_demande_bloquee_apres_refus_puis_possible(consultant, pourvoyeur):
    demande = services.creer_demande(pourvoyeur, consultant)
    services.repondre(demande, accepte=False)
    with pytest.raises(services.DemandeImpossible, match="refaire"):
        services.creer_demande(pourvoyeur, consultant)

    DemandeContact.objects.filter(pk=demande.pk).update(
        repondu_le=timezone.now() - timedelta(days=services.delai_nouvelle_demande_jours() + 1))
    assert services.creer_demande(pourvoyeur, consultant).statut == "EN_ATTENTE"


def test_retrait_de_l_acces(consultant, pourvoyeur):
    demande = services.creer_demande(pourvoyeur, consultant)
    services.repondre(demande, accepte=True)
    services.retirer_acces(demande)
    assert not services.pourvoyeur_a_acces(pourvoyeur, consultant)


def test_seul_un_pourvoyeur_peut_demander(consultant):
    autre = User.objects.create_user(email="m@test.ml", password="x", role="MEMBER")
    with pytest.raises(services.DemandeImpossible):
        services.creer_demande(autre, consultant)


def test_plafond_de_demandes_en_attente(pourvoyeur):
    from web_public.models import ParametresAssociation

    ParametresAssociation.objects.update_or_create(pk=1, defaults={"max_demandes_contact_en_attente": 2})
    for i in range(2):
        services.creer_demande(pourvoyeur, User.objects.create_user(email=f"c{i}@test.ml", password="x", role="CONSULTANT"))
    with pytest.raises(services.DemandeImpossible, match="demandes en attente"):
        services.creer_demande(pourvoyeur, User.objects.create_user(email="c9@test.ml", password="x", role="CONSULTANT"))


def test_mission_confirmee_accorde_l_acces(consultant, pourvoyeur):
    from interactions.models import ContactRequest
    from missions.models import Mission

    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre="EIES", description="d", domaine="Eau",
                                     duree_estimee_jours=10, budget_estime=1000)
    ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=pourvoyeur, consultant=consultant,
                                  mission=mission, statut="MISSION_CONFIRME")
    assert services.pourvoyeur_a_acces(pourvoyeur, consultant)


# ---------- Parcours complet ----------

def test_parcours_pourvoyeur_et_consultant(client, profil, consultant, pourvoyeur, mailoutbox):
    detail = reverse("pourvoyeur_expert_detail", args=[profil.pk])

    # Avant: le nom est visible (profil visible), mais ni coordonnées ni lien vers le CV.
    client.force_login(pourvoyeur)
    html = client.get(detail).content.decode()
    assert "Aminata" in html and consultant.email not in html and "linkedin.com/in/aminata" not in html
    assert "Demander une mise en relation" in html

    # Demande.
    reponse = client.post(reverse("pourvoyeur_demander_contact", args=[profil.pk]), {"message": "Mission EIES"})
    assert reponse.status_code == 302
    demande = DemandeContact.objects.get()
    assert demande.statut == "EN_ATTENTE"
    vider_la_file()
    assert len(mailoutbox) == 1 and mailoutbox[0].to == [consultant.email]
    assert "Demande envoyée" in client.get(detail).content.decode()

    # Le consultant voit la demande, avec la fenêtre d'acceptation explicite.
    client.force_login(consultant)
    page = client.get(reverse("mises_en_contact")).content.decode()
    assert "Entreprise SA" in page and "Mission EIES" in page
    assert "CV d&#x27;évaluation" in page or "CV d'évaluation" in page
    assert "jusqu'à ce que vous le retiriez" in page or "jusqu&#x27;à ce que vous le retiriez" in page

    client.post(reverse("mise_en_contact_repondre", args=[demande.pk]), {"action": "accepter"})
    demande.refresh_from_db()
    assert demande.statut == "ACCEPTEE"

    # Après: coordonnées et CV public visibles, pas le CV d'évaluation.
    client.force_login(pourvoyeur)
    html = client.get(detail).content.decode()
    assert "Aminata" in html and consultant.email in html and "+22370000001" in html
    assert "linkedin.com/in/aminata" in html
    assert client.get(profil.cv_public.url).status_code == 200
    assert client.get(profil.cv_document.url).status_code == 403
    assert client.get(consultant.photo.url).status_code == 200

    # Retrait.
    client.force_login(consultant)
    client.post(reverse("mise_en_contact_repondre", args=[demande.pk]), {"action": "retirer"})
    client.force_login(pourvoyeur)
    assert consultant.email not in client.get(detail).content.decode()
    assert client.get(profil.cv_public.url).status_code == 403


def test_profil_inactif_disparait_de_la_liste_et_du_detail(client, profil, consultant, pourvoyeur):
    client.force_login(pourvoyeur)
    liste = reverse("pourvoyeur_experts")
    detail = reverse("pourvoyeur_expert_detail", args=[profil.pk])

    consultant.membership.date_expiration = timezone.now().date() - timedelta(days=1)
    consultant.membership.save(update_fields=["date_expiration"])
    assert "Spécialiste EIES" not in client.get(liste).content.decode()
    assert client.get(detail).status_code == 404

    consultant.membership.date_expiration = timezone.now().date() + timedelta(days=100)
    consultant.membership.save(update_fields=["date_expiration"])
    consultant.statut_qualite = "SUSPENDU"
    consultant.save(update_fields=["statut_qualite"])
    assert "Spécialiste EIES" not in client.get(liste).content.decode()
    assert client.get(detail).status_code == 404


def test_pourvoyeur_desactive_ne_voit_plus_le_roster_ni_le_cv(client, profil, consultant, pourvoyeur):
    demande = services.creer_demande(pourvoyeur, consultant)
    services.repondre(demande, accepte=True)
    pourvoyeur.is_active_account = False
    pourvoyeur.save(update_fields=["is_active_account"])

    client.force_login(pourvoyeur)
    assert client.get(profil.cv_public.url).status_code == 403
    assert client.get(reverse("pourvoyeur_experts")).status_code == 302
    assert client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).status_code == 302
    assert not services.pourvoyeur_a_acces(pourvoyeur, consultant)


def test_un_consultant_ne_repond_pas_a_la_demande_d_un_autre(client, profil, consultant, pourvoyeur):
    autre = User.objects.create_user(email="autre@test.ml", password="x", role="CONSULTANT")
    Membership.objects.create(user=autre, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=10))
    ConsultantProfile.objects.create(
        user=autre, statut="VALIDE", titre_professionnel="Autre", resume_public="R.", domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("autre.pdf", PDF, "application/pdf"), date_validation=timezone.now(),
    )
    demande = services.creer_demande(pourvoyeur, consultant)
    client.force_login(autre)
    reponse = client.post(reverse("mise_en_contact_repondre", args=[demande.pk]), {"action": "accepter"})
    assert reponse.status_code == 404
    demande.refresh_from_db()
    assert demande.statut == "EN_ATTENTE"


def test_un_membre_sans_profil_consultant_ne_repond_pas_a_une_demande(client, profil, consultant, pourvoyeur):
    """Répondre à une mise en relation est réservé aux consultants validés, même pour une demande qui le vise."""
    simple = User.objects.create_user(email="simple@test.ml", password="x", role="MEMBER")
    Membership.objects.create(user=simple, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=10))
    demande = services.creer_demande(pourvoyeur, consultant)
    client.force_login(simple)
    reponse = client.post(reverse("mise_en_contact_repondre", args=[demande.pk]), {"action": "accepter"})
    assert reponse.status_code == 302 and reponse.url == reverse("portal_dashboard")
    demande.refresh_from_db()
    assert demande.statut == "EN_ATTENTE"


def test_un_pourvoyeur_ne_peut_pas_demander_pour_un_profil_non_publie(client, profil, pourvoyeur):
    profil.statut = "SOUMIS"
    profil.save()
    client.force_login(pourvoyeur)
    assert client.post(reverse("pourvoyeur_demander_contact", args=[profil.pk])).status_code == 404


# ---------- Visibilité : profil privé (lot 22) ----------

def test_un_profil_visible_est_nomme_aux_pourvoyeurs_et_un_profil_prive_disparait(client, profil, consultant, pourvoyeur):
    from accounts.visibilite import definir_visibilite

    assert client.get(consultant.photo.url).status_code == 302
    client.force_login(pourvoyeur)
    html = client.get(reverse("pourvoyeur_experts")).content.decode()
    consultant.refresh_from_db()
    assert "Aminata KONATE" in html and consultant.photo_miniature.url in html
    assert consultant.email not in html and "linkedin.com/in/aminata" not in html
    assert client.get(consultant.photo.url).status_code == 200

    definir_visibilite(consultant, False)
    assert "Aminata" not in client.get(reverse("pourvoyeur_experts")).content.decode()
    assert client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).status_code == 404
    assert client.get(consultant.photo.url).status_code == 403


def test_la_visibilite_se_choisit_depuis_l_accueil_sans_revalidation(client, profil, consultant):
    client.force_login(consultant)
    page = client.get(reverse("portal_dashboard")).content.decode()
    assert "Passer en profil privé" in page
    client.post(reverse("profil_visibilite"), {"visible": "0"})
    consultant.refresh_from_db(); profil.refresh_from_db()
    assert consultant.profil_prive and profil.statut == "VALIDE"
    assert "Votre profil est privé" in client.get(reverse("portal_dashboard")).content.decode()
    client.post(reverse("profil_visibilite"), {"visible": "1"})
    consultant.refresh_from_db()
    assert not consultant.profil_prive


def test_nom_visible_du_pourvoyeur_sans_coordonnees(client, profil, pourvoyeur):
    client.force_login(pourvoyeur)
    html = client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).content.decode()
    assert "Aminata" in html
    assert "consultant@test.ml" not in html  # le nom est visible, pas les coordonnées


def test_date_de_reprise_et_delai_reglable(consultant, pourvoyeur):
    from web_public.models import ParametresAssociation

    demande = services.creer_demande(pourvoyeur, consultant)
    services.repondre(demande, accepte=False)
    reprise = services.reprise_possible_le(pourvoyeur, consultant)
    assert reprise and (reprise - timezone.now()).days in (29, 30)
    with pytest.raises(services.DemandeImpossible, match=f"{timezone.localtime(reprise):%d/%m/%Y}"):
        services.creer_demande(pourvoyeur, consultant)
    ParametresAssociation.objects.update_or_create(pk=1, defaults={"delai_nouvelle_demande_jours": 1})
    DemandeContact.objects.filter(pk=demande.pk).update(repondu_le=timezone.now() - timedelta(days=2))
    assert services.reprise_possible_le(pourvoyeur, consultant) is None
    assert services.creer_demande(pourvoyeur, consultant).statut == "EN_ATTENTE"
