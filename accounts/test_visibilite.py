"""Lot 22 : profil privé. Tests d'opacité sur chaque liste de personnes (à ne pas régresser)."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import Consentement, User
from accounts.visibilite import definir_visibilite
from audit.models import AuditEvent
from interactions import services as contacts
from memberships.models import Membership
from messagerie import services as messagerie
from missions.models import Mission, MissionApplication
from portals.models import Notification, PourvoyeurProfile
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db


def _consultant(email, prenom, nom):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="CONSULTANT",
                                    first_name=prenom, last_name=nom)
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    ConsultantProfile.objects.create(
        user=user, statut="VALIDE", titre_professionnel="Hydrologue", resume_public="R.", domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("e.pdf", b"%PDF-1.4 x", "application/pdf"), date_validation=timezone.now())
    return user


@pytest.fixture
def prive(db):
    u = _consultant("prive@test.ml", "Pia", "PRIVEE")
    definir_visibilite(u, False)
    return u


@pytest.fixture
def visible(db):
    return _consultant("visible@test.ml", "Vera", "VISIBLE")


@pytest.fixture
def rh(db):
    u = User.objects.create_user(email="rh@test.ml", password="mdp-de-test-123", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=u, email_pro=u.email, nom_entreprise="Entreprise", secteur_activite="Mines",
                                     nom_contact="Awa", est_verifie=True, statut_onboarding="VALIDE")
    return u


@pytest.fixture
def moi(db):
    return _consultant("moi@test.ml", "Moi", "MEME")


def _mission(rh):
    return Mission.objects.create(pourvoyeur=rh, titre="Étude", description="D.", domaine="Eau", statut="ACTIVE",
                                  type_publication="PUBLIQUE")


def test_annuaire_du_pourvoyeur_ne_liste_que_les_profils_visibles(client, rh, prive, visible):
    client.force_login(rh)
    html = client.get(reverse("pourvoyeur_experts")).content.decode()
    assert "Vera VISIBLE" in html and "PRIVEE" not in html and "Pia" not in html


def test_fiche_d_un_profil_prive_introuvable_pour_le_pourvoyeur(client, rh, prive):
    client.force_login(rh)
    assert client.get(reverse("pourvoyeur_expert_detail", args=[prive.profil_roster.pk])).status_code == 404
    assert client.post(reverse("pourvoyeur_demander_contact", args=[prive.profil_roster.pk])).status_code == 404


def test_reseau_des_consultants_exclut_les_profils_prives(client, moi, prive, visible):
    client.force_login(moi)
    html = client.get(reverse("reseau_consultants")).content.decode()
    assert "Vera VISIBLE" in html and "PRIVEE" not in html
    assert client.post(reverse("reseau_demander", args=[prive.profil_roster.pk])).status_code == 404


def test_aucune_nouvelle_mise_en_relation_avec_un_profil_prive(rh, moi, prive):
    with pytest.raises(contacts.DemandeImpossible):
        contacts.creer_demande(rh, prive)
    with pytest.raises(contacts.DemandeImpossible):
        contacts.creer_demande(moi, prive)


def test_pas_d_invitation_a_un_profil_prive_sauf_candidat_de_l_appel(client, rh, prive):
    mission = _mission(rh)
    client.force_login(rh)
    donnees = {"mission_id": mission.pk, "consultant_id": prive.profil_roster.pk}
    client.post(reverse("request_contact_pourvoyeur"), donnees)
    assert not mission.contacts.exists()
    MissionApplication.objects.create(mission=mission, consultant=prive)
    client.post(reverse("request_contact_pourvoyeur"), donnees)
    assert mission.contacts.count() == 1


def test_un_appel_public_ne_notifie_pas_un_profil_prive(client, rh, prive, visible):
    client.force_login(rh)
    client.post(reverse("pourvoyeur_mission_create"), {
        "titre": "Nouvel appel", "description": "Description", "domaine": "Eau", "type_publication": "PUBLIQUE",
        "statut": "ACTIVE", "devise": "XOF"})
    assert not Notification.objects.filter(user=prive, type="MISSION_PUBLIQUE").exists()


def test_le_registre_garde_la_messagerie_ouverte_avec_un_profil_prive(moi, visible):
    contacts.repondre(contacts.creer_demande(moi, visible), accepte=True)
    definir_visibilite(visible, False)
    assert messagerie.peut_ecrire(moi, visible) and messagerie.peut_ecrire(visible, moi)


def test_un_profil_prive_reste_ouvert_a_son_registre_pour_le_pourvoyeur(client, rh, visible):
    contacts.repondre(contacts.creer_demande(rh, visible), accepte=True)
    definir_visibilite(visible, False)
    client.force_login(rh)
    assert client.get(reverse("pourvoyeur_expert_detail", args=[visible.profil_roster.pk])).status_code == 200
    assert "VISIBLE" not in client.get(reverse("pourvoyeur_experts")).content.decode()


def test_le_bureau_voit_un_profil_prive_avec_trace_d_audit(client, prive):
    bureau = User.objects.create_user(email="bu@test.ml", password="mdp-de-test-123", role="BUREAU")
    client.force_login(bureau)
    assert client.get(reverse("bo_roster_detail", args=[prive.profil_roster.pk])).status_code == 200
    trace = AuditEvent.objects.get(action="consultation_profil_prive")
    assert trace.acteur == bureau and trace.instantane["personne"] == prive.email


def test_message_permanent_et_retour_en_visible(client, prive):
    client.force_login(prive)
    page = client.get(reverse("portal_dashboard")).content.decode()
    assert "Votre profil est privé" in page and "Rendre mon profil visible" in page
    client.post(reverse("profil_visibilite"), {"visible": "1"})
    prive.refresh_from_db()
    assert not prive.profil_prive


def test_inscription_membre_horodate_le_consentement_au_reseau(client, db):
    from amee import inscription
    user = inscription.creer_compte_inactif(email="n@test.ml", role="VISITEUR", donnees_acceptees=True, reseau_accepte=True)
    assert user.consentement_reseau_le and not user.profil_prive
    assert set(Consentement.objects.filter(user=user).values_list("type", flat=True)) == {"DONNEES", "RESEAU"}


def test_les_comptes_existants_restent_visibles(visible):
    assert visible.profil_prive is False and visible.consentement_reseau_le is None
