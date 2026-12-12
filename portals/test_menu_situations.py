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
    "adhesion_dossier": {espaces.CANDIDAT},               # l'accueil du candidat est son dossier
    "publications": set(),                                # le site public n'est plus dans le menu de l'espace
    "member_profile": TOUS,
    "article_list": TOUS,                                 # lisibles dès l'inscription, en attendant la validation
    "opportunities_list": MEMBRES,
    "resources_list": TOUS,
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
    return html[html.index('aria-label="Navigation principale"'):html.index("</nav>", html.index('aria-label="Navigation principale"'))]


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
    ordre = [menu.index(titre) for titre in ("Opportunités", "Suivi", "Réseau", "Échanges", "Profil", "Aide")]
    assert ordre == sorted(ordre)
    assert menu.index(reverse("consultant_mission_list")) < menu.index(reverse("sollicitations_list")) < menu.index(reverse("consultant_missions"))
    assert menu.count(f'href="{reverse("consultant_mission_list")}"') == 1


def test_assistance_pour_tous_y_compris_le_candidat_a_l_adhesion(client, candidat):
    client.force_login(candidat)
    assert client.get(reverse("ticket_liste")).status_code == 200
    reponse = client.post(reverse("ticket_nouveau"), {"sujet": "Question", "categorie": "QUESTION", "texte": "Bonjour"})
    assert reponse.status_code == 302
    # le dossier est dans l'espace (menu), pas sur le gabarit du site public
    reponse = client.get(reverse("adhesion_dossier"))
    page = reponse.content.decode()
    gabarits = {t.name for t in reponse.templates}
    assert "base_espace.html" in gabarits and "base_site.html" not in gabarits
    assert 'data-situation="CANDIDAT"' in page and reverse("ticket_liste") in page
    assert "Devenir membre" not in page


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


# ---------- Le candidat à l'adhésion dans l'espace ----------

def test_le_candidat_lit_les_articles_les_ressources_et_son_profil(client, candidat):
    client.force_login(candidat)
    for nom in ("article_list", "resources_list", "member_profile", "edit_profile", "membership_detail", "ticket_liste"):
        assert client.get(reverse(nom)).status_code == 200, nom


@pytest.mark.parametrize("nom", ["opportunities_list", "portal_dashboard", "consultant_mission_list", "roster_profile",
                                 "roster_dashboard", "sollicitations_list", "consultant_missions", "reseau_consultants",
                                 "mises_en_contact"])
def test_le_candidat_est_ramene_a_son_dossier_sans_message_d_erreur(client, candidat, nom):
    client.force_login(candidat)
    reponse = client.get(reverse(nom))
    assert reponse.status_code == 302 and reponse.url == reverse("adhesion_dossier"), nom
    page = client.get(reponse.url).content.decode()
    assert "n'est pas validée" not in page and "n&#x27;est pas validée" not in page


def test_le_candidat_ne_voit_que_les_ressources_non_reservees(client, candidat):
    from cms.models import Resource

    fichier = SimpleUploadedFile("guide.pdf", PDF, "application/pdf")
    Resource.objects.create(titre="Guide ouvert", categorie="GUIDE", fichier=fichier, reserve_aux_membres=False)
    Resource.objects.create(titre="Guide des membres", categorie="GUIDE",
                            fichier=SimpleUploadedFile("m.pdf", PDF, "application/pdf"), reserve_aux_membres=True)
    client.force_login(candidat)
    page = client.get(reverse("resources_list")).content.decode()
    assert "Guide ouvert" in page and "Guide des membres" not in page
    reservee = Resource.objects.get(titre="Guide des membres")
    reponse = client.get(reverse("resource_download", args=[reservee.pk]))
    assert reponse.status_code == 302 and reponse.url == reverse("resources_list")


def test_un_pourvoyeur_n_entre_pas_dans_les_pages_de_l_espace_membre(client, db):
    from portals.models import PourvoyeurProfile

    user = User.objects.create_user(email="rh@entreprise.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=user.email, nom_entreprise="Entreprise SA",
                                     secteur_activite="Mines", nom_contact="Awa", est_verifie=True, statut_onboarding="VALIDE")
    client.force_login(user)
    # Les articles et les ressources lui sont ouverts, dans son propre gabarit (voir test_formulaires_lot16c.py).
    assert client.get(reverse("article_list")).status_code == 200
    for nom in ("member_profile", "edit_profile", "membership_detail"):
        reponse = client.get(reverse(nom))
        assert reponse.status_code == 302 and reponse.url == reverse("pourvoyeur-dashboard"), nom


def test_le_dossier_se_transmet_depuis_l_espace(client, candidat):
    client.force_login(candidat)
    page = client.get(reverse("adhesion_dossier")).content.decode()
    for nom in ("eligibilite_option", "diplome_niveau", "diplome_intitule", "annee_diplome", "cv_document", "diplome_document"):
        assert f'name="{nom}"' in page
    assert "amee-section" in page and 'class="input"' not in page
