"""Tickets d'assistance: Bureau ↔ utilisateurs, et Bureau ↔ Bureau."""
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cms.models import BoardMembership, BoardRole, Mandat
from memberships.models import Membership
from portals.models import Notification, PourvoyeurProfile
from tickets import services
from tickets.models import Ticket
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db


def _user(email, role, **extra):
    return User.objects.create_user(email=email, password="mdp-de-test-123", role=role, **extra)


def _membre(email, role="CONSULTANT"):
    user = _user(email, role, first_name="Aminata", last_name="KONATE")
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    return user


@pytest.fixture
def consultant(db):
    return _membre("consultant@test.ml")


@pytest.fixture
def pourvoyeur(db):
    user = _user("rh@entreprise.ml", "POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=user.email, nom_entreprise="Entreprise SA",
                                     secteur_activite="Mines", nom_contact="Awa", est_verifie=True)
    return user


@pytest.fixture
def bureau(db):
    return _user("bureau@test.ml", "BUREAU", first_name="Moussa", last_name="BUREAU")


@pytest.fixture
def bureau2(db):
    return _user("bureau2@test.ml", "BUREAU", first_name="Fanta", last_name="SECOND")


# ---------- Ouverture ----------

def test_un_utilisateur_ouvre_un_ticket_et_le_bureau_est_prevenu(consultant, bureau, bureau2):
    ticket = services.ouvrir_par_utilisateur(consultant, "Problème de paiement", "PAIEMENT", "Bonjour")
    assert ticket.statut == "OUVERT" and ticket.utilisateur == consultant and not ticket.interne
    assert ticket.messages.count() == 1
    assert set(Notification.objects.filter(type="TICKET").values_list("user_id", flat=True)) == {bureau.pk, bureau2.pk}


def test_le_bureau_ouvre_un_ticket_pour_un_utilisateur_avec_mail_et_notification(bureau, pourvoyeur, mailoutbox):
    ticket = services.ouvrir_par_bureau(bureau, "Pièce manquante", "COMPTE", "Merci d'envoyer…", utilisateur=pourvoyeur)
    assert ticket.utilisateur == pourvoyeur and ticket.ouvert_par == bureau
    assert Notification.objects.filter(user=pourvoyeur, type="TICKET").count() == 1
    vider_la_file()
    assert len(mailoutbox) == 1 and mailoutbox[0].to == [pourvoyeur.email]


def test_ticket_interne_entre_membres_du_bureau(bureau, bureau2, consultant, mailoutbox):
    ticket = services.ouvrir_par_bureau(bureau, "Point cotisation", "AUTRE", "Qui s'en occupe ?", interne=True, assigne_a=bureau2)
    assert ticket.interne and ticket.utilisateur is None and ticket.assigne_a == bureau2
    assert Notification.objects.filter(user=bureau2, type="TICKET").count() == 1
    assert not mailoutbox
    assert not services.peut_voir(consultant, ticket)
    assert services.peut_voir(bureau2, ticket)


def test_un_utilisateur_ne_peut_pas_ouvrir_un_ticket_bureau(consultant, pourvoyeur):
    with pytest.raises(services.TicketImpossible):
        services.ouvrir_par_bureau(consultant, "x", "AUTRE", "x", utilisateur=pourvoyeur)


def test_un_ticket_bureau_exige_un_utilisateur_ou_l_option_interne(bureau):
    with pytest.raises(services.TicketImpossible, match="utilisateur concerné"):
        services.ouvrir_par_bureau(bureau, "x", "AUTRE", "x")


def test_un_membre_du_bureau_ne_peut_pas_etre_destinataire_d_un_ticket_utilisateur(bureau, bureau2):
    with pytest.raises(services.TicketImpossible):
        services.ouvrir_par_bureau(bureau, "x", "AUTRE", "x", utilisateur=bureau2)


def test_les_membres_du_mandat_en_cours_font_partie_du_bureau(consultant):
    mandat = Mandat.objects.create(nom="2026", date_debut=timezone.now().date(), date_fin=timezone.now().date() + timedelta(days=365))
    role = BoardRole.objects.create(titre="Secrétaire")
    BoardMembership.objects.create(membership=consultant.membership, mandat=mandat, role=role)
    assert consultant in services.membres_bureau()
    assert services.est_bureau(consultant)
    # il n'ouvre alors plus de ticket comme simple utilisateur
    assert not services.peut_ouvrir_comme_utilisateur(consultant)


# ---------- Réponses et statuts ----------

def test_reponse_du_bureau_passe_en_cours_et_previent_l_utilisateur(consultant, bureau, mailoutbox):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    services.repondre(ticket, bureau, "Voici la réponse")
    ticket.refresh_from_db()
    assert ticket.statut == "EN_COURS" and ticket.messages.count() == 2
    assert Notification.objects.filter(user=consultant, type="TICKET").exists()
    vider_la_file()
    assert len(mailoutbox) == 1 and "Voici la réponse" not in mailoutbox[0].body  # le contenu reste sur la plateforme


def test_l_utilisateur_qui_repond_a_un_ticket_resolu_le_rouvre(consultant, bureau):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    services.changer_statut(ticket, bureau, "RESOLU")
    services.repondre(ticket, consultant, "Finalement non")
    ticket.refresh_from_db()
    assert ticket.statut == "OUVERT"


def test_l_utilisateur_peut_seulement_marquer_resolu(consultant):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    with pytest.raises(services.TicketImpossible):
        services.changer_statut(ticket, consultant, "EN_COURS")
    services.changer_statut(ticket, consultant, "RESOLU")
    ticket.refresh_from_db()
    assert ticket.statut == "RESOLU"


def test_assignation_reservee_au_bureau_et_a_un_membre_du_bureau(consultant, bureau, bureau2, pourvoyeur):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    with pytest.raises(services.TicketImpossible):
        services.assigner(ticket, consultant, bureau)
    with pytest.raises(services.TicketImpossible):
        services.assigner(ticket, bureau, pourvoyeur)
    services.assigner(ticket, bureau, bureau2)
    ticket.refresh_from_db()
    assert ticket.assigne_a == bureau2
    assert Notification.objects.filter(user=bureau2, message__contains="assigné").exists()


# ---------- Écrans et cloisonnement ----------

def test_un_utilisateur_ne_voit_que_ses_tickets(client, consultant, pourvoyeur, bureau):
    mien = services.ouvrir_par_utilisateur(consultant, "Mon sujet unique", "QUESTION", "Bonjour")
    autre = services.ouvrir_par_utilisateur(pourvoyeur, "Sujet du pourvoyeur", "QUESTION", "Bonjour")
    interne = services.ouvrir_par_bureau(bureau, "Sujet interne confidentiel", "AUTRE", "Entre nous", interne=True)

    client.force_login(consultant)
    page = client.get(reverse("ticket_liste")).content.decode()
    assert "Mon sujet unique" in page
    assert "Sujet du pourvoyeur" not in page and "Sujet interne confidentiel" not in page
    assert client.get(reverse("ticket_detail", args=[mien.pk])).status_code == 200
    assert client.get(reverse("ticket_detail", args=[autre.pk])).status_code == 403
    assert client.get(reverse("ticket_detail", args=[interne.pk])).status_code == 403


def test_le_bureau_voit_tout_et_repond_depuis_l_ecran(client, consultant, bureau):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    interne = services.ouvrir_par_bureau(bureau, "Note interne", "AUTRE", "Entre nous", interne=True)
    client.force_login(bureau)
    page = client.get(reverse("ticket_liste")).content.decode()
    assert "Aide" in page and "Note interne" in page
    client.post(reverse("ticket_detail", args=[ticket.pk]), {"action": "repondre", "texte": "Bien reçu"})
    ticket.refresh_from_db()
    assert ticket.statut == "EN_COURS" and ticket.messages.count() == 2
    client.post(reverse("ticket_detail", args=[interne.pk]), {"action": "statut", "statut": "RESOLU"})
    interne.refresh_from_db()
    assert interne.statut == "RESOLU"


def test_ouverture_depuis_l_ecran_utilisateur_et_pourvoyeur(client, consultant, pourvoyeur, bureau):
    for user in (consultant, pourvoyeur):
        client.force_login(user)
        reponse = client.post(reverse("ticket_nouveau"), {"sujet": "Question", "categorie": "QUESTION", "texte": "Bonjour"})
        assert reponse.status_code == 302
    assert Ticket.objects.count() == 2


def test_ouverture_par_le_bureau_avec_adresse_inconnue_refusee(client, bureau):
    client.force_login(bureau)
    reponse = client.post(reverse("ticket_nouveau"), {
        "sujet": "S", "categorie": "AUTRE", "texte": "T", "email_utilisateur": "inconnu@test.ml"})
    assert reponse.status_code == 200 and "email_utilisateur" in reponse.context["form"].errors


def test_anonyme_redirige_et_visiteur_refuse(client, db):
    assert client.get(reverse("ticket_liste")).status_code == 302
    visiteur = _user("visiteur@test.ml", "VISITEUR")
    client.force_login(visiteur)
    assert client.get(reverse("ticket_liste")).status_code == 403


def test_compteur_du_bureau_et_gabarits_des_trois_espaces(client, consultant, pourvoyeur, bureau):
    services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    for user in (consultant, pourvoyeur, bureau):
        client.force_login(user)
        assert client.get(reverse("ticket_liste")).status_code == 200
        assert client.get(reverse("ticket_nouveau")).status_code == 200
    client.force_login(bureau)
    assert 'title="Tickets d\'assistance"' in client.get(reverse("bo_dashboard")).content.decode()
