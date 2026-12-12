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


def test_les_membres_du_groupe_de_gestion_font_partie_du_bureau(consultant):
    from accounts.models import AccesGestion
    mandat = Mandat.objects.create(nom="2026", date_debut=timezone.now().date(), date_fin=timezone.now().date() + timedelta(days=365))
    role = BoardRole.objects.create(titre="Secrétaire")
    BoardMembership.objects.create(membership=consultant.membership, mandat=mandat, role=role)
    assert consultant not in services.membres_bureau()  # un siège seul n'ouvre pas la gestion
    AccesGestion.objects.create(user=consultant, role="BUREAU")
    assert consultant in services.membres_bureau()
    assert services.est_bureau(consultant)
    # son accès de gestion ne lui retire pas l'assistance de son espace personnel
    assert services.peut_ouvrir_comme_utilisateur(consultant)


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
    page = client.get(reverse("bo_tickets_liste")).content.decode()
    assert "Aide" in page and "Note interne" in page
    client.post(reverse("bo_ticket_detail", args=[ticket.pk]), {"action": "repondre", "texte": "Bien reçu"})
    ticket.refresh_from_db()
    assert ticket.statut == "EN_COURS" and ticket.messages.count() == 2
    client.post(reverse("bo_ticket_detail", args=[interne.pk]), {"action": "statut", "statut": "RESOLU"})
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
    reponse = client.post(reverse("bo_ticket_nouveau"), {
        "sujet": "S", "categorie": "AUTRE", "texte": "T", "email_utilisateur": "inconnu@test.ml"})
    assert reponse.status_code == 200 and "email_utilisateur" in reponse.context["form"].errors


def test_anonyme_redirige_et_visiteur_refuse(client, db):
    assert client.get(reverse("ticket_liste")).status_code == 302
    # le candidat à l'adhésion (VISITEUR) a droit à l'assistance, un compte désactivé non
    visiteur = _user("visiteur@test.ml", "VISITEUR")
    client.force_login(visiteur)
    assert client.get(reverse("ticket_liste")).status_code == 200
    visiteur.is_active_account = False
    visiteur.save(update_fields=["is_active_account"])
    assert client.get(reverse("ticket_liste")).status_code == 403


def test_compteur_du_bureau_et_gabarits_des_trois_espaces(client, consultant, pourvoyeur, bureau):
    services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    for user in (consultant, pourvoyeur):
        client.force_login(user)
        assert client.get(reverse("ticket_liste")).status_code == 200
        assert client.get(reverse("ticket_nouveau")).status_code == 200
    client.force_login(bureau)
    assert client.get(reverse("bo_tickets_liste")).status_code == 200
    assert client.get(reverse("bo_ticket_nouveau")).status_code == 200
    assert 'title="Tickets d\'assistance"' in client.get(reverse("bo_dashboard")).content.decode()


# ---------- Espaces: le gabarit suit l'espace, pas le rôle ----------

@pytest.fixture
def consultant_du_bureau(consultant):
    """Consultant qui siège au Bureau: deux espaces, une seule identité."""
    mandat = Mandat.objects.create(nom="2026", date_debut=timezone.now().date(), date_fin=timezone.now().date() + timedelta(days=365))
    role = BoardRole.objects.create(titre="Secrétaire")
    BoardMembership.objects.create(membership=consultant.membership, mandat=mandat, role=role)
    from accounts.models import AccesGestion
    AccesGestion.objects.create(user=consultant, role="BUREAU")
    return consultant


def _gabarits(reponse):
    return {t.name for t in reponse.templates}


def test_un_consultant_du_bureau_garde_son_gabarit_dans_son_espace(client, consultant_du_bureau):
    client.force_login(consultant_du_bureau)
    for nom in ("ticket_liste", "ticket_nouveau"):
        page = client.get(reverse(nom))
        assert page.status_code == 200
        assert "base_espace.html" in _gabarits(page) and "backoffice/base.html" not in _gabarits(page)
    gestion = client.get(reverse("bo_tickets_liste"))
    assert "backoffice/base.html" in _gabarits(gestion)


def test_un_consultant_du_bureau_ouvre_et_suit_son_propre_ticket_dans_son_espace(client, consultant_du_bureau, bureau):
    client.force_login(consultant_du_bureau)
    reponse = client.post(reverse("ticket_nouveau"), {"sujet": "Ma question", "categorie": "QUESTION", "texte": "Bonjour"})
    assert reponse.status_code == 302 and reponse.url == reverse("ticket_detail", args=[Ticket.objects.get().pk])
    ticket = Ticket.objects.get()
    assert "base_espace.html" in _gabarits(client.get(reponse.url))

    # sa réponse depuis son espace compte comme celle d'un utilisateur, pas du Bureau
    client.post(reponse.url, {"action": "repondre", "texte": "Précision"})
    ticket.refresh_from_db()
    assert ticket.statut == "OUVERT"
    # il n'est pas prévenu de son propre ticket
    assert not Notification.objects.filter(user=consultant_du_bureau, type="TICKET").exists()
    assert Notification.objects.filter(user=bureau, type="TICKET", url__startswith="/backoffice/tickets/").exists()


def test_un_consultant_du_bureau_ne_voit_pas_les_tickets_des_autres_dans_son_espace(client, consultant_du_bureau, pourvoyeur):
    autre = services.ouvrir_par_utilisateur(pourvoyeur, "Sujet du pourvoyeur", "QUESTION", "Bonjour")
    client.force_login(consultant_du_bureau)
    assert list(client.get(reverse("ticket_liste")).context["page"]) == []
    # un ancien lien mène à la gestion, où son accès lui permet de le traiter
    reponse = client.get(reverse("ticket_detail", args=[autre.pk]))
    assert reponse.status_code == 302 and reponse.url == reverse("bo_ticket_detail", args=[autre.pk])
    assert client.get(reponse.url).status_code == 200


def test_un_consultant_ordinaire_n_a_aucun_acces_a_la_gestion_des_tickets(client, consultant, pourvoyeur):
    ticket = services.ouvrir_par_utilisateur(pourvoyeur, "Aide", "QUESTION", "Bonjour")
    client.force_login(consultant)
    assert client.get(reverse("bo_tickets_liste")).status_code == 403
    assert client.get(reverse("bo_ticket_detail", args=[ticket.pk])).status_code == 403
    assert client.get(reverse("bo_ticket_nouveau")).status_code == 403
    assert client.get(reverse("bo_dashboard")).status_code == 403
    mien = services.ouvrir_par_utilisateur(consultant, "Mien", "QUESTION", "x")
    client.post(reverse("ticket_detail", args=[mien.pk]), {"action": "assigner", "assigne_a": str(consultant.pk)})
    mien.refresh_from_db()
    assert mien.assigne_a is None


def test_le_bureau_sans_espace_personnel_est_redirige_vers_la_gestion(client, bureau):
    client.force_login(bureau)
    assert client.get(reverse("ticket_liste")).url == reverse("bo_tickets_liste")
    assert client.get(reverse("ticket_nouveau")).status_code == 302


def test_assistance_dans_le_menu_d_un_membre_non_consultant(client, db):
    membre = _membre("simple@test.ml", role="MEMBER")
    client.force_login(membre)
    page = client.get(reverse("portal_dashboard"))
    assert page.status_code == 200
    assert reverse("ticket_liste") in page.content.decode()
    assert reverse("bo_dashboard") not in page.content.decode()


def test_bascule_d_espace_selon_les_acces(client, consultant, bureau):
    # consultant ordinaire: pas de bascule
    client.force_login(consultant)
    assert "data-bascule-espace" not in client.get(reverse("portal_dashboard")).content.decode()
    # gestion seule: pas de bascule non plus
    client.force_login(bureau)
    assert "data-bascule-espace" not in client.get(reverse("bo_dashboard")).content.decode()


def test_bascule_d_espace_pour_un_consultant_du_bureau(client, consultant_du_bureau):
    client.force_login(consultant_du_bureau)
    perso = client.get(reverse("portal_dashboard")).content.decode()
    assert "data-bascule-espace" in perso and reverse("bo_dashboard") in perso
    assert "Espace Bureau" not in perso and "Espace<br>membre-consultant" not in perso
    assert "brand__logo" in perso and "logo-amee.png" in perso
    gestion = client.get(reverse("bo_dashboard")).content.decode()
    assert "data-bascule-espace" in gestion and reverse("portal_dashboard") in gestion


# ---------- Pastilles « Assistance » ----------

def _badge(client, user, nom="ticket_liste"):
    client.force_login(user)
    page = client.get(reverse(nom)).content.decode()
    return page, "data-assistance-badge" in page


def test_la_reponse_du_bureau_allume_la_pastille_de_l_utilisateur_jusqu_a_l_ouverture(client, consultant, bureau):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    services.marquer_lu(ticket, consultant)           # il a vu son propre message
    assert services.non_lus_utilisateur(consultant) == 0
    _, allumee = _badge(client, consultant)
    assert not allumee

    services.repondre(ticket, bureau, "Bien reçu", gestion=True)
    assert services.non_lus_utilisateur(consultant) == 1
    page, allumee = _badge(client, consultant)
    assert allumee and "Nouvelle réponse" in page

    client.get(reverse("ticket_detail", args=[ticket.pk]))      # il ouvre le ticket
    assert services.non_lus_utilisateur(consultant) == 0
    assert not _badge(client, consultant)[1]


def test_sa_propre_reponse_n_allume_pas_la_pastille(consultant, bureau):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    services.repondre(ticket, bureau, "Bien reçu", gestion=True)
    services.marquer_lu(ticket, consultant)
    services.repondre(ticket, consultant, "Merci", gestion=False)
    assert services.non_lus_utilisateur(consultant) == 0


def test_la_pastille_ne_compte_que_ses_propres_tickets_et_jamais_les_internes(consultant, pourvoyeur, bureau, bureau2):
    autre = services.ouvrir_par_utilisateur(pourvoyeur, "Autre", "QUESTION", "Bonjour")
    services.repondre(autre, bureau, "Réponse", gestion=True)
    services.ouvrir_par_bureau(bureau, "Note", "AUTRE", "Entre nous", interne=True)
    assert services.non_lus_utilisateur(consultant) == 0
    assert services.non_lus_utilisateur(pourvoyeur) == 1


def test_un_ticket_ouvert_par_le_bureau_pour_l_utilisateur_allume_sa_pastille(consultant, bureau):
    services.ouvrir_par_bureau(bureau, "Votre dossier", "COMPTE", "Il manque une pièce.", utilisateur=consultant)
    assert services.non_lus_utilisateur(consultant) == 1


def test_la_pastille_apparait_aussi_dans_le_menu_du_pourvoyeur(client, pourvoyeur, bureau):
    ticket = services.ouvrir_par_utilisateur(pourvoyeur, "Aide", "QUESTION", "Bonjour")
    services.marquer_lu(ticket, pourvoyeur)
    services.repondre(ticket, bureau, "Bien reçu", gestion=True)
    assert _badge(client, pourvoyeur, "pourvoyeur-dashboard")[1]


def test_le_candidat_a_la_pastille_de_l_assistance(client, bureau, db):
    visiteur = _user("candidat@test.ml", "VISITEUR")
    ticket = services.ouvrir_par_utilisateur(visiteur, "Mon dossier", "COMPTE", "Bonjour")
    services.marquer_lu(ticket, visiteur)
    services.repondre(ticket, bureau, "Nous l'examinons", gestion=True)
    assert _badge(client, visiteur)[1]


def test_la_gestion_voit_aussi_la_reponse_d_un_utilisateur_sur_un_ticket_en_cours(consultant, bureau):
    from portals.context_processors import backoffice_counts
    from django.test import RequestFactory

    def compteur():
        requete = RequestFactory().get("/")
        requete.user = bureau
        return backoffice_counts(requete)["bo_tickets_ouverts"]

    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    assert compteur() == 1                                       # nouveau ticket
    services.repondre(ticket, bureau, "Bien reçu", gestion=True)  # passe en cours, le Bureau a répondu
    assert compteur() == 0
    services.repondre(ticket, consultant, "Autre question", gestion=False)
    assert compteur() == 1                                       # le dernier message vient de l'utilisateur
    services.changer_statut(ticket, bureau, "RESOLU", gestion=True)
    assert compteur() == 0


def test_les_tickets_existants_avant_la_mise_en_service_sont_reputes_lus(consultant, bureau):
    """La migration marque les tickets existants comme lus : pas de rafale de pastilles au déploiement."""
    from importlib import import_module
    from django.apps import apps
    from django.db import connection

    ticket = services.ouvrir_par_utilisateur(consultant, "Ancien", "QUESTION", "Bonjour")
    services.repondre(ticket, bureau, "Réponse ancienne", gestion=True)
    Ticket.objects.filter(pk=ticket.pk).update(lu_par_utilisateur_le=None)
    assert services.non_lus_utilisateur(consultant) == 1
    import_module("tickets.migrations.0004_marquer_existants_comme_lus").marquer_comme_lus(apps, type("E", (), {"connection": connection})())
    assert services.non_lus_utilisateur(consultant) == 0


def test_piece_jointe_d_un_ticket_reservee_au_bureau_et_au_demandeur(client, consultant, pourvoyeur, bureau, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    settings.PRIVATE_MEDIA_ROOT = tmp_path
    client.force_login(consultant)
    pdf = SimpleUploadedFile("justificatif.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", content_type="application/pdf")
    reponse = client.post(reverse("ticket_nouveau"), {"sujet": "Reçu", "categorie": "PAIEMENT", "texte": "Voici mon reçu.", "fichier": pdf})
    assert reponse.status_code == 302
    message = Ticket.objects.get().messages.get()
    assert message.fichier and message.nom_fichier == "justificatif.pdf"
    assert client.get(message.fichier.url).status_code == 200
    client.force_login(bureau)
    assert client.get(message.fichier.url).status_code == 200
    client.force_login(pourvoyeur)
    assert client.get(message.fichier.url).status_code == 403


def test_un_ticket_n_est_plus_assigne_et_tout_le_bureau_est_prevenu(client, consultant, bureau, bureau2):
    from tickets.models import Ticket

    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    assert ticket.assigne_a is None
    assert Notification.objects.filter(user=bureau, type="TICKET").exists()
    assert Notification.objects.filter(user=bureau2, type="TICKET").exists()
    client.force_login(bureau)
    assert "Assigné" not in client.get(reverse("bo_ticket_detail", args=[ticket.pk])).content.decode()


def test_la_liste_dit_a_qui_est_le_tour(client, consultant, bureau):
    ticket = services.ouvrir_par_utilisateur(consultant, "Aide", "QUESTION", "Bonjour")
    client.force_login(bureau)
    assert client.get(reverse("bo_tickets_liste")).context["page"].object_list[0].tour == "vous"
    services.repondre(ticket, bureau, "Voici la réponse", gestion=True)
    page = client.get(reverse("bo_tickets_liste")).context["page"]
    assert page.object_list[0].tour == "autre"
    assert not client.get(reverse("bo_tickets_liste"), {"tour": "vous"}).context["page"].object_list
    assert len(client.get(reverse("bo_tickets_liste"), {"tour": "autre"}).context["page"].object_list) == 1
    client.post(reverse("bo_ticket_detail", args=[ticket.pk]), {"action": "statut", "statut": "RESOLU"})
    ticket.refresh_from_db()
    assert ticket.statut == "RESOLU"
