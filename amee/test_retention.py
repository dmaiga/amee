"""Purge des données échues: durées des paramètres, exceptions protégées, fichiers, simulation."""
import io
from datetime import date, timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from amee import retention
from interactions import services as contacts
from interactions.models import ContactRequest
from memberships.models import Membership
from messagerie import services as messagerie
from messagerie.models import Conversation, Message
from missions.models import Mission
from portals.models import Notification, PourvoyeurProfile
from quality_control import sanctions, signalements
from quality_control.models import IncidentReview, Sanction, Signalement
from roster.models import ConsultantProfile
from tickets import services as tickets
from tickets.models import Ticket
from web_public.models import ParametresAssociation

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 piece"
TEXTE = "Les livrables prévus n'ont pas été remis malgré plusieurs relances."


def _jours(n):
    return timezone.now() - timedelta(days=n)


def _consultant(email):
    user = User.objects.create_user(email=email, password="x", role="CONSULTANT", first_name="Aminata", last_name="KONATE")
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=300))
    ConsultantProfile.objects.create(user=user, statut="VALIDE", titre_professionnel="EIES", date_validation=timezone.now())
    return user


def _pourvoyeur(email):
    user = User.objects.create_user(email=email, password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=email, nom_entreprise="Entreprise SA", nom_contact="Awa",
                                     secteur_activite="Mines", est_verifie=True, statut_onboarding="VALIDE")
    return user


@pytest.fixture
def a(db):
    return _consultant("a@test.ml")


@pytest.fixture
def b(db):
    return _consultant("b@test.ml")


@pytest.fixture
def rh(db):
    return _pourvoyeur("rh@test.ml")


@pytest.fixture
def bureau(db):
    return User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")


# ---------- Messagerie ----------

def _conversation_ancienne(x, y, jours, avec_fichier=False):
    conversation = messagerie.conversation_entre(x, y, creer=True)
    fichier = SimpleUploadedFile("note.pdf", PDF, "application/pdf") if avec_fichier else None
    message = messagerie.envoyer(conversation, x, "Bonjour", fichier)
    Conversation.objects.filter(pk=conversation.pk).update(dernier_message_le=_jours(jours))
    return conversation, message


def test_conversation_echue_sans_relation_active_supprimee_avec_ses_fichiers(a, b):
    contacts.repondre(contacts.creer_demande(a, b), accepte=True)
    conversation, message = _conversation_ancienne(a, b, 30 * 24 + 10, avec_fichier=True)
    nom = message.fichier.name
    storage = message.fichier.storage
    assert storage.exists(nom)
    contacts.retirer_acces(a.demandes_contact_envoyees.get())  # la relation prend fin

    assert retention.purger(dry_run=True)["messages"] == 1
    assert Conversation.objects.exists() and storage.exists(nom)  # la simulation ne supprime rien

    assert retention.purger()["messages"] == 1
    assert not Conversation.objects.exists() and not Message.objects.exists()
    assert not storage.exists(nom)


def test_conversation_echue_mais_relation_active_ou_recente_conservee(a, b, rh):
    contacts.repondre(contacts.creer_demande(a, b), accepte=True)
    _conversation_ancienne(a, b, 30 * 30)  # très ancienne mais la relation est active
    contacts.repondre(contacts.creer_demande(rh, a), accepte=True)
    _conversation_ancienne(rh, a, 5)
    contacts.retirer_acces(rh.demandes_contact_envoyees.get())  # fin de relation mais conversation récente
    assert retention.purger()["messages"] == 0
    assert Conversation.objects.count() == 2


def test_la_suppression_d_un_message_retire_son_fichier(a, b):
    contacts.repondre(contacts.creer_demande(a, b), accepte=True)
    _, message = _conversation_ancienne(a, b, 1, avec_fichier=True)
    nom, storage = message.fichier.name, message.fichier.storage
    message.delete()
    assert not storage.exists(nom)


# ---------- Tickets ----------

def test_tickets_resolus_echus_supprimes_les_autres_conserves(a, bureau):
    resolu_ancien = tickets.ouvrir_par_utilisateur(a, "Ancien résolu", "QUESTION", "Bonjour")
    resolu_recent = tickets.ouvrir_par_utilisateur(a, "Récent résolu", "QUESTION", "Bonjour")
    ouvert_ancien = tickets.ouvrir_par_utilisateur(a, "Ancien ouvert", "QUESTION", "Bonjour")
    for ticket in (resolu_ancien, resolu_recent):
        tickets.changer_statut(ticket, bureau, "RESOLU")
    Ticket.objects.filter(pk=resolu_ancien.pk).update(mis_a_jour_le=_jours(30 * 25))
    Ticket.objects.filter(pk=ouvert_ancien.pk).update(mis_a_jour_le=_jours(30 * 40))
    assert retention.purger()["tickets"] == 1
    assert set(Ticket.objects.values_list("pk", flat=True)) == {resolu_recent.pk, ouvert_ancien.pk}


# ---------- Signalements ----------

def _collaboration(rh, consultant):
    mission = Mission.objects.create(pourvoyeur=rh, titre="Audit eau", description="d", domaine="Eau")
    return ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=rh, consultant=consultant,
                                         mission=mission, statut="MISSION_TERMINEE")


def _incident(rh, consultant):
    return signalements.creer_signalement(rh, _collaboration(rh, consultant), "TRAVAIL", TEXTE).incident


def _clore_sans_suite(incident, jours):
    from workflow.transitions import transition_status
    transition_status(incident, "CLOTURE", reason="test")
    IncidentReview.objects.filter(pk=incident.pk).update(date_cloture=_jours(jours))


def test_incidents_sans_suite(a, rh):
    ancien, recent, ouvert = _incident(rh, a), _incident(rh, a), _incident(rh, a)
    _clore_sans_suite(ancien, 30 * 13)
    _clore_sans_suite(recent, 30 * 6)
    IncidentReview.objects.filter(pk=ouvert.pk).update(cree_le=_jours(30 * 50))  # ancien mais ouvert
    assert retention.purger()["incidents_sans_suite"] == 1
    assert set(IncidentReview.objects.values_list("pk", flat=True)) == {recent.pk, ouvert.pk}
    assert Signalement.objects.count() == 2  # le signalement de l'incident supprimé a disparu aussi


def test_incident_clos_sans_date_utilise_le_journal(a, rh):
    incident = _incident(rh, a)
    from workflow.transitions import transition_status
    transition_status(incident, "CLOTURE", reason="test")
    incident.journaliser(None, "CLOTURE_SANS_SUITE", "ancien")
    from quality_control.models import JournalIncident
    JournalIncident.objects.filter(incident=incident, action="CLOTURE_SANS_SUITE").update(cree_le=_jours(30 * 14))
    assert retention.purger()["incidents_sans_suite"] == 1


def _sanctionne(rh, cible, niveau, duree=None):
    return _incident(rh, cible).creer_sanction(niveau, "Rapport", duree_mois=duree)


def test_sanctions_dont_les_effets_sont_termines_depuis_assez_longtemps(a, rh):
    sanction = _sanctionne(rh, a, 2, duree=1)
    sanctions.lever_suspension(sanction)
    Sanction.objects.filter(pk=sanction.pk).update(levee_le=_jours(30 * 37))
    incident_pk = sanction.incident_id
    assert retention.purger()["incidents_sanction"] == 1
    assert not IncidentReview.objects.filter(pk=incident_pk).exists() and not Sanction.objects.exists()
    assert not Signalement.objects.exists()


def test_sanctions_protegees(a, rh):
    suspension = _sanctionne(rh, a, 2, duree=1)  # non levée
    Sanction.objects.filter(pk=suspension.pk).update(cree_le=_jours(30 * 60))

    b = _consultant("b@test.ml")
    attente = _sanctionne(rh, b, 3)  # examen du Conseil en attente
    Sanction.objects.filter(pk=attente.pk).update(cree_le=_jours(30 * 60))

    c = _consultant("c@test.ml")
    banni = _sanctionne(rh, c, 3)
    sanctions.enregistrer_decision_conseil(banni, "BANNISSEMENT", date(2020, 1, 1), "Conseil")
    Sanction.objects.filter(pk=banni.pk).update(date_conseil=date(2020, 1, 1))

    d = _consultant("d@test.ml")
    surveillance = _sanctionne(rh, d, 1)  # toujours sous surveillance
    Sanction.objects.filter(pk=surveillance.pk).update(cree_le=_jours(30 * 80))

    e = _consultant("e@test.ml")
    recente = _sanctionne(rh, e, 2, duree=1)
    sanctions.lever_suspension(recente)  # levée aujourd'hui

    assert retention.purger()["incidents_sanction"] == 0
    assert Sanction.objects.count() == 5


def test_reintegration_et_avertissement_termines_sont_supprimes(a, rh):
    sanction = _sanctionne(rh, a, 3)
    sanctions.enregistrer_decision_conseil(sanction, "REINTEGRATION", date(2020, 1, 1), "Faits non établis")
    b = _consultant("b@test.ml")
    avertissement = _sanctionne(rh, b, 1)
    b.statut_qualite = "NORMAL"
    b.save()
    Sanction.objects.filter(pk=avertissement.pk).update(cree_le=_jours(30 * 60))
    assert retention.purger()["incidents_sanction"] == 2


# ---------- Notifications, paramètres, commande, page ----------

def test_notifications_lues_echues(a):
    ancienne_lue = Notification.objects.create(user=a, type="TICKET", message="x", is_read=True)
    ancienne_non_lue = Notification.objects.create(user=a, type="TICKET", message="y", is_read=False)
    recente_lue = Notification.objects.create(user=a, type="TICKET", message="z", is_read=True)
    Notification.objects.filter(pk__in=[ancienne_lue.pk, ancienne_non_lue.pk]).update(created_at=_jours(30 * 13))
    assert retention.purger()["notifications"] == 1
    assert set(Notification.objects.values_list("pk", flat=True)) == {ancienne_non_lue.pk, recente_lue.pk}


def test_les_durees_viennent_des_parametres(a, b):
    contacts.repondre(contacts.creer_demande(a, b), accepte=True)
    _conversation_ancienne(a, b, 30 * 3)
    contacts.retirer_acces(a.demandes_contact_envoyees.get())
    assert retention.purger(dry_run=True)["messages"] == 0
    ParametresAssociation.objects.update_or_create(pk=1, defaults={"conservation_messages_mois": 2})
    assert retention.purger(dry_run=True)["messages"] == 1


def test_commande_en_simulation_et_en_reel(a):
    ancienne = Notification.objects.create(user=a, type="TICKET", message="x", is_read=True)
    Notification.objects.filter(pk=ancienne.pk).update(created_at=_jours(30 * 13))
    sortie = io.StringIO()
    call_command("purger_donnees_anciennes", "--dry-run", stdout=sortie)
    assert "1 notification(s) lue(s) échue(s)" in sortie.getvalue() and "Simulation terminée" in sortie.getvalue()
    assert Notification.objects.exists()
    call_command("purger_donnees_anciennes", stdout=io.StringIO())
    assert not Notification.objects.exists()


def test_la_page_de_confidentialite_affiche_les_durees_en_vigueur(client):
    page = client.get(reverse("politique_confidentialite")).content.decode()
    for attendu in ("24 mois après le dernier message", "12 mois après la clôture du dossier",
                    "36 mois après la fin des effets de la sanction", "tous les 5 ans"):
        assert attendu in page
    assert "aucune suppression automatique" not in page
    ParametresAssociation.objects.update_or_create(pk=1, defaults={"conservation_messages_mois": 18})
    assert "18 mois après le dernier message" in client.get(reverse("politique_confidentialite")).content.decode()


def test_les_durees_se_reglent_au_back_office(client):
    admin = User.objects.create_user(email="admin@test.ml", password="x", role="SUPERADMIN")
    client.force_login(admin)
    assert "conservation_tickets_mois" in client.get(reverse("bo_parametres")).content.decode()
    donnees = {
        "adresse": "Siège", "telephone": "70 00 00 00", "telephone_href": "+22370000000", "email": "a@amee-ml.com",
        "linkedin": "", "recepisse": "N° 1", "date_creation": "2016-10-12", "frais_adhesion": "5000",
        "cotisation_annuelle": "10000", "cotisation_bureau_etude": "100000", "max_demandes_contact_en_attente": "20", "delai_nouvelle_demande_jours": "30",
        "apdp_recepisse": "", "conservation_messages_mois": "24", "conservation_tickets_mois": "30",
        "conservation_incidents_sans_suite_mois": "12", "conservation_incidents_sanction_mois": "36",
        "conservation_notifications_mois": "12", "conservation_contacts_mois": "24",
        "conservation_courrier_jours": "30", "conservation_courrier_echec_jours": "90",
        "courrier_taille_lot": "30", "courrier_plafond_heure": "100",
    }
    assert client.post(reverse("bo_parametres"), donnees).status_code == 302
    assert ParametresAssociation.charger().conservation_tickets_mois == 30


def test_la_cloture_d_un_incident_enregistre_rapport_decision_et_date(client, a, rh, bureau):
    incident = _incident(rh, a)
    incident.enqueteur = bureau
    incident.save()
    client.force_login(bureau)
    client.post(reverse("bo_statuer_incident", args=[incident.pk]), {"decision": "NON_LIEU", "rapport_enquete": "Rien à signaler"})
    incident.refresh_from_db()
    assert incident.statut == "CLOTURE" and incident.decision == "NON_LIEU"
    assert incident.rapport_enquete == "Rien à signaler" and incident.date_cloture is not None
