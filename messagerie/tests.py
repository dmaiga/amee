"""Messagerie interne: relation acceptée, fichiers, lecture seule, blocage, rafraîchissement AJAX."""
from datetime import timedelta
from io import BytesIO

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from accounts.models import User
from interactions import services as contacts
from memberships.models import Membership
from messagerie import services
from messagerie.models import Conversation, Message
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 piece jointe"


def _jpeg():
    sortie = BytesIO()
    Image.new("RGB", (20, 20), "white").save(sortie, "JPEG")
    return sortie.getvalue()


def _consultant(email, prenom="Aminata", nom="KONATE"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="CONSULTANT",
                                    first_name=prenom, last_name=nom)
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    ConsultantProfile.objects.create(
        user=user, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("e.pdf", PDF, "application/pdf"), date_validation=timezone.now())
    return user


def _pourvoyeur(email="rh@entreprise.ml"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=email, nom_entreprise="Entreprise SA", secteur_activite="Mines",
                                     nom_contact="Awa", est_verifie=True, statut_onboarding="VALIDE")
    return user


def _relier(demandeur, destinataire):
    contacts.repondre(contacts.creer_demande(demandeur, destinataire), accepte=True)


@pytest.fixture
def a(db):
    return _consultant("a@test.ml", "Awa", "TRAORE")


@pytest.fixture
def b(db):
    return _consultant("b@test.ml", "Boubacar", "DIALLO")


@pytest.fixture
def rh(db):
    return _pourvoyeur()


@pytest.fixture
def relies(a, b):
    _relier(a, b)
    return a, b


# ---------- Règles ----------

def test_on_n_ecrit_qu_a_une_relation_acceptee(a, b):
    assert not services.peut_ecrire(a, b)
    contacts.creer_demande(a, b)
    assert not services.peut_ecrire(a, b)  # demande en attente seulement
    contacts.repondre(a.demandes_contact_envoyees.get(), accepte=True)
    assert services.peut_ecrire(a, b) and services.peut_ecrire(b, a)


def test_une_conversation_par_paire_dans_les_deux_sens(relies):
    a, b = relies
    assert services.conversation_entre(a, b) is None
    c1 = services.conversation_entre(a, b, creer=True)
    c2 = services.conversation_entre(b, a, creer=True)
    assert c1 == c2 and Conversation.objects.count() == 1
    assert c1.participant_a_id < c1.participant_b_id


def test_envoi_texte_et_pieces_jointes_autorisees(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    texte = services.envoyer(conversation, a, "Bonjour")
    pdf = services.envoyer(conversation, a, "", SimpleUploadedFile("rapport.pdf", PDF, "application/pdf"))
    image = services.envoyer(conversation, b, "", SimpleUploadedFile("photo.jpg", _jpeg(), "image/jpeg"))
    assert texte.texte == "Bonjour" and pdf.nom_fichier == "rapport.pdf" and image.fichier
    conversation.refresh_from_db()
    assert conversation.dernier_message_le == image.cree_le


@pytest.mark.parametrize("nom,contenu", [
    ("script.exe", b"MZ\x90\x00 programme"),
    ("faux.pdf", b"MZ\x90\x00 programme"),
    ("note.docx", b"PK\x03\x04 word/document.xml"),
    ("image.png", PDF),
])
def test_types_de_fichiers_refuses(relies, nom, contenu):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    with pytest.raises(ValidationError):
        services.envoyer(conversation, a, "", SimpleUploadedFile(nom, contenu))
    assert not Message.objects.exists()


def test_fichier_de_plus_de_5_mo_refuse(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    gros = SimpleUploadedFile("gros.pdf", PDF + b"0" * (5 * 1024 * 1024))
    with pytest.raises(ValidationError, match="5 Mo"):
        services.envoyer(conversation, a, "", gros)


def test_message_vide_refuse(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    with pytest.raises(services.MessagerieImpossible):
        services.envoyer(conversation, a, "   ")


def test_conversation_en_lecture_seule_quand_la_relation_prend_fin(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    services.envoyer(conversation, a, "Bonjour")
    contacts.retirer_acces(a.demandes_contact_envoyees.get())
    with pytest.raises(services.MessagerieImpossible, match="plus active"):
        services.envoyer(conversation, b, "Réponse")
    assert conversation.messages.count() == 1


def test_non_lus_et_marquage_de_lecture(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    services.envoyer(conversation, a, "un")
    services.envoyer(conversation, a, "deux")
    assert services.nombre_non_lus(b) == 2 and services.nombre_non_lus(a) == 0
    services.marquer_lus(conversation, b)
    assert services.nombre_non_lus(b) == 0


def test_le_blocage_masque_la_conversation_et_les_non_lus(relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    services.envoyer(conversation, a, "Bonjour")
    contacts.bloquer(b, a)
    assert services.nombre_non_lus(b) == 0
    lignes, sans = services.resume_conversations(b)
    assert lignes == [] and sans == []


# ---------- Écrans ----------

def test_parcours_pourvoyeur_consultant(client, a, rh):
    _relier(rh, a)
    client.force_login(rh)
    page = client.get(reverse("messagerie_liste")).content.decode()
    assert "Démarrer une conversation" in page and "Awa TRAORE" in page
    client.post(reverse("messagerie_fil", args=[a.pk]), {"texte": "Bonjour, une mission ?"})
    client.force_login(a)
    assert "Entreprise SA" in client.get(reverse("messagerie_liste")).content.decode()
    fil = client.get(reverse("messagerie_fil", args=[rh.pk])).content.decode()
    assert "Bonjour, une mission ?" in fil
    assert services.nombre_non_lus(a) == 0  # ouvert = lu


def test_envoi_avec_fichier_depuis_l_ecran_et_fichier_invalide(client, relies):
    a, b = relies
    client.force_login(a)
    url = reverse("messagerie_fil", args=[b.pk])
    client.post(url, {"texte": "Voir ci-joint", "fichier": SimpleUploadedFile("note.pdf", PDF, "application/pdf")})
    message = Message.objects.get()
    assert message.fichier and message.nom_fichier == "note.pdf"
    reponse = client.post(url, {"texte": "", "fichier": SimpleUploadedFile("virus.exe", b"MZ\x90\x00")})
    assert reponse.status_code == 200 and Message.objects.count() == 1


def test_acces_refuse_sans_relation_au_bureau_et_aux_visiteurs(client, a, b, rh):
    client.force_login(a)
    assert client.get(reverse("messagerie_fil", args=[b.pk])).status_code == 404
    bureau = User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")
    visiteur = User.objects.create_user(email="v@test.ml", password="x", role="VISITEUR")
    for user in (bureau, visiteur):
        client.force_login(user)
        assert client.get(reverse("messagerie_liste")).status_code == 403
    client.logout()
    assert client.get(reverse("messagerie_liste")).status_code == 302


def test_api_etat_et_api_nouveaux(client, relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    premier = services.envoyer(conversation, a, "Premier")
    client.force_login(b)
    etat = client.get(reverse("messagerie_api_etat")).json()
    assert etat["non_lus"] == 1 and etat["conversations"][0]["nom"] == "Awa TRAORE"
    assert etat["conversations"][0]["extrait"] == "Premier"

    second = services.envoyer(conversation, a, "Second")
    donnees = client.get(reverse("messagerie_api_nouveaux", args=[a.pk]) + f"?apres={premier.pk}").json()
    assert [m["id"] for m in donnees["messages"]] == [second.pk] and donnees["messages"][0]["moi"] is False
    assert donnees["ouverte"] is True
    assert services.nombre_non_lus(b) == 0
    assert client.get(reverse("messagerie_api_etat")).headers["Cache-Control"] == "private, no-store"


def test_badge_et_script_de_rafraichissement_dans_les_deux_espaces(client, a, rh):
    for user in (a, rh):
        client.force_login(user)
        page = client.get(reverse("ticket_liste")).content.decode()
        assert "data-messagerie-badge" in page and "messagerie/js/messagerie.js" in page


def test_aucun_script_de_messagerie_pour_les_roles_sans_messagerie(client, db):
    membre = User.objects.create_user(email="membre@test.ml", password="x", role="MEMBER")
    client.force_login(membre)
    page = client.get(reverse("ticket_liste")).content.decode()
    assert "messagerie/js/messagerie.js" not in page


# ---------- Fichiers privés ----------

def test_la_piece_jointe_n_est_livree_qu_aux_deux_participants(client, relies):
    a, b = relies
    conversation = services.conversation_entre(a, b, creer=True)
    message = services.envoyer(conversation, a, "", SimpleUploadedFile("note.pdf", PDF, "application/pdf"))
    url = message.fichier.url
    assert url.startswith("/fichiers/messagerie/pieces/")

    for participant in (a, b):
        client.force_login(participant)
        assert client.get(url).status_code == 200
    tiers = _consultant("tiers@test.ml")
    bureau = User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")
    for exclu in (tiers, bureau):
        client.force_login(exclu)
        assert client.get(url).status_code == 403
    client.logout()
    assert client.get(url).status_code == 302

    contacts.bloquer(b, a)
    client.force_login(a)
    assert client.get(url).status_code == 403


# ---------- Lot 19 : démarrer depuis la personne ----------

def _candidature(consultant, pourvoyeur):
    from missions.models import Mission, MissionApplication
    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Étude d'impact", description="D.", domaine="Eau",
                                     statut="ACTIVE")
    MissionApplication.objects.create(mission=mission, consultant=consultant, message="Je postule")
    return mission


def test_une_candidature_recue_vaut_accord_de_contact(a, rh):
    assert not services.peut_ecrire(rh, a)
    _candidature(a, rh)
    assert services.peut_ecrire(rh, a) and services.peut_ecrire(a, rh)
    assert rh in services.interlocuteurs_actifs(a)


def test_raison_de_lecture_seule(relies):
    a, b = relies
    assert services.raison_lecture_seule(a, b) == ""
    DemandeContact = contacts.DemandeContact
    DemandeContact.objects.update(statut="RETIREE")
    assert "plus active" in services.raison_lecture_seule(a, b)


def test_bouton_ecrire_et_nouveau_message(client, relies):
    a, b = relies
    client.force_login(a)
    html = client.get(reverse("messagerie_liste")).content.decode()
    assert "Nouveau message" in html and 'class="select select-bordered js-searchable' in html
    assert reverse("messagerie_fil", args=[b.pk]) in html
    _relier_fin = contacts.DemandeContact.objects.update(statut="RETIREE")
    html = client.get(reverse("messagerie_liste")).content.decode()
    assert "Nouveau message" not in html and "Consulter mon réseau" in html


def test_page_pourvoyeur_propose_ecrire_au_candidat(client, a, rh):
    mission = _candidature(a, rh)
    client.force_login(rh)
    html = client.get(reverse("pourvoyeur_mission_detail", args=[mission.pk])).content.decode()
    assert reverse("messagerie_fil", args=[a.pk]) in html


def test_aucun_indicateur_en_ligne(client, relies):
    a, b = relies
    client.force_login(a)
    html = client.get(reverse("messagerie_fil", args=[b.pk])).content.decode().lower()
    assert "en ligne" not in html and "vu à" not in html


def test_la_photo_du_candidat_est_visible_du_pourvoyeur_qui_a_recu_sa_candidature(client, a, rh):
    a.photo = SimpleUploadedFile("p.jpg", _jpeg(), "image/jpeg")
    a.save()
    autre_rh = _pourvoyeur("autre@entreprise.ml")
    User.objects.filter(pk=a.pk).update(profil_prive=True)  # privé : seule la candidature ouvre la photo
    _candidature(a, rh)
    client.force_login(autre_rh)
    assert client.get(a.photo.url).status_code == 403
    client.force_login(rh)
    assert client.get(a.photo.url).status_code == 200
