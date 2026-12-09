"""Menu du membre et du consultant selon la situation, et accès refusé côté serveur aux entrées absentes."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from amee import espaces
from memberships.models import Membership
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 piece"


def _compte(email, role, adhesion=True):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role=role,
                                    first_name="Aminata", last_name="KONATE", email_confirme_le=timezone.now())
    if adhesion:
        Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    return user


def _profil(user, statut):
    return ConsultantProfile.objects.create(
        user=user, statut=statut, titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("e.pdf", PDF, "application/pdf"), date_validation=timezone.now())


@pytest.fixture
def candidat(db):
    return _compte("candidat@test.ml", "VISITEUR", adhesion=False)


@pytest.fixture
def membre(db):
    return _compte("membre@test.ml", "MEMBER")


@pytest.fixture
def candidat_roster(db):
    user = _compte("roster@test.ml", "MEMBER")
    _profil(user, "SOUMIS")
    return user


@pytest.fixture
def consultant(db):
    user = _compte("consultant@test.ml", "CONSULTANT")
    _profil(user, "VALIDE")
    return user


# Entrées de menu : nom d'URL -> situations qui la voient.
TOUS = {espaces.CANDIDAT, espaces.MEMBRE_ACTIF, espaces.CANDIDAT_ROSTER, espaces.CONSULTANT}
MEMBRES = {espaces.MEMBRE_ACTIF, espaces.CANDIDAT_ROSTER, espaces.CONSULTANT}
ENTREES = {
    "ticket_liste": TOUS,                                 # Assistance
    "portal_dashboard": MEMBRES,                          # Accueil des membres (le candidat a son dossier)
    "adhesion_dossier": {espaces.CANDIDAT},
    "publications": {espaces.CANDIDAT},                   # articles publics du candidat
    "member_profile": MEMBRES,
    "article_list": MEMBRES,
    "opportunities_list": MEMBRES,
    "resources_list": MEMBRES,
    "consultant_mission_list": MEMBRES,                   # lecture seule pour les non-consultants
    "sollicitations_list": {espaces.CONSULTANT},          # Invitations
    "consultant_missions": {espaces.CONSULTANT},          # Mes missions
    "reseau_consultants": {espaces.CONSULTANT},
    "mises_en_contact": {espaces.CONSULTANT},             # Mises en relation
    "messagerie_liste": {espaces.CONSULTANT},
    "signalement_liste": {espaces.CONSULTANT},
}


def _menu(client, user):
    client.force_login(user)
    page = client.get(reverse("ticket_liste"))
    assert page.status_code == 200
    html = page.content.decode()
    return html[html.index('aria-label="Menu principal"'):html.index("</nav>", html.index('aria-label="Menu principal"'))]


@pytest.mark.parametrize("fixture,attendue", [
    ("candidat", espaces.CANDIDAT),
    ("membre", espaces.MEMBRE_ACTIF),
    ("candidat_roster", espaces.CANDIDAT_ROSTER),
    ("consultant", espaces.CONSULTANT),
])
def test_le_menu_montre_exactement_les_entrees_de_la_situation(client, request, fixture, attendue):
    user = request.getfixturevalue(fixture)
    assert espaces.situation(user) == attendue
    menu = _menu(client, user)
    assert f'data-situation="{attendue}"' in menu
    for nom, situations in ENTREES.items():
        present = f'href="{reverse(nom)}"' in menu
        assert present == (attendue in situations), f"{nom} {'absent' if not present else 'présent'} pour {attendue}"


def test_un_consultant_voit_les_blocs_dans_l_ordre_du_travail(client, consultant):
    menu = _menu(client, consultant)
    ordre = [menu.index(titre) for titre in ("Communauté", "Mon activité", "Mon réseau", "Aide")]
    assert ordre == sorted(ordre)
    assert menu.index(reverse("consultant_mission_list")) < menu.index(reverse("sollicitations_list")) < menu.index(reverse("consultant_missions"))
    assert menu.count(f'href="{reverse("consultant_mission_list")}"') == 1


def test_assistance_pour_tous_y_compris_le_candidat_a_l_adhesion(client, candidat):
    client.force_login(candidat)
    assert client.get(reverse("ticket_liste")).status_code == 200
    reponse = client.post(reverse("ticket_nouveau"), {"sujet": "Question", "categorie": "QUESTION", "texte": "Bonjour"})
    assert reponse.status_code == 302
    # la page du dossier mène à l'assistance et aux articles publics
    page = client.get(reverse("adhesion_dossier")).content.decode()
    assert reverse("ticket_liste") in page and reverse("publications") in page


# ---------- Le menu n'est jamais la seule protection ----------

@pytest.mark.parametrize("nom", ["sollicitations_list", "consultant_missions", "mises_en_contact", "reseau_consultants"])
@pytest.mark.parametrize("fixture", ["membre", "candidat_roster"])
def test_une_entree_reservee_aux_consultants_est_refusee_aux_autres_membres(client, request, nom, fixture):
    client.force_login(request.getfixturevalue(fixture))
    reponse = client.get(reverse(nom))
    assert reponse.status_code == 302 and reponse.url == reverse("portal_dashboard")


@pytest.mark.parametrize("nom", ["messagerie_liste", "signalement_liste"])
def test_messagerie_et_signalements_restent_fermes_aux_membres(client, membre, nom):
    client.force_login(membre)
    assert client.get(reverse(nom)).status_code == 403


def test_le_consultant_garde_l_acces_a_ses_pages(client, consultant):
    client.force_login(consultant)
    for nom in ("sollicitations_list", "consultant_missions", "mises_en_contact", "reseau_consultants"):
        assert client.get(reverse(nom)).status_code == 200, nom


def test_un_consultant_indisponible_retrouve_ses_invitations(client, consultant):
    consultant.profil_roster.est_disponible = False
    consultant.profil_roster.save(update_fields=["est_disponible"])
    client.force_login(consultant)
    assert client.get(reverse("sollicitations_list")).status_code == 200


def test_un_membre_ne_peut_pas_candidater_meme_en_postant_directement(client, membre):
    from missions.models import Mission, MissionApplication
    from portals.models import PourvoyeurProfile

    pourvoyeur = User.objects.create_user(email="rh@entreprise.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=pourvoyeur, email_pro=pourvoyeur.email, nom_entreprise="Entreprise SA",
                                     secteur_activite="Mines", nom_contact="Awa", est_verifie=True, statut_onboarding="VALIDE")
    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre="EIES", description="D", domaine="Eau",
                                     statut="ACTIVE", type_publication="PUBLIQUE")
    client.force_login(membre)
    url = reverse("consultant_mission_detail", args=[mission.pk])
    assert client.get(url).status_code == 200
    reponse = client.post(url, {"message": "Je postule", "proposition_technique": "x", "proposition_financiere": "y"})
    assert reponse.status_code == 302
    assert not MissionApplication.objects.exists()


def test_l_accueil_d_un_membre_ne_propose_pas_de_reponses_a_donner(client, membre, consultant):
    client.force_login(membre)
    page = client.get(reverse("portal_dashboard")).content.decode()
    assert "Réponses à donner" not in page and "membre-consultant" not in page
    client.force_login(consultant)
    assert "Réponses à donner" in client.get(reverse("portal_dashboard")).content.decode()
