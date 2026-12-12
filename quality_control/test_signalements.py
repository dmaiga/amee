"""Signalements ouverts aux deux parties, journal du Bureau, comptes restreints, reprise des anciens incidents."""
import html
import importlib
from datetime import date, timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from interactions import services as contacts
from interactions.models import ContactRequest
from memberships.models import Membership
from messagerie import services as messagerie
from missions.models import Mission
from portals.models import Notification, PourvoyeurProfile
from quality_control import sanctions, signalements
from quality_control.models import Feedback, IncidentReview, JournalIncident, Sanction, Signalement
from quality_control.restrictions import compte_restreint
from quality_control.resume import resume_evaluations
from roster.models import ConsultantProfile
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db
TEXTE = "Les livrables prévus n'ont pas été remis malgré plusieurs relances."


def _consultant(email="consultant@test.ml"):
    user = User.objects.create_user(email=email, password="x", role="CONSULTANT", first_name="Aminata", last_name="KONATE")
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=200))
    ConsultantProfile.objects.create(user=user, statut="VALIDE", titre_professionnel="EIES", date_validation=timezone.now())
    return user


def _pourvoyeur(email="rh@test.ml"):
    user = User.objects.create_user(email=email, password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=email, nom_entreprise="Entreprise SA", nom_contact="Awa",
                                     secteur_activite="Mines", est_verifie=True, statut_onboarding="VALIDE")
    return user


@pytest.fixture
def consultant(db):
    return _consultant()


@pytest.fixture
def pourvoyeur(db):
    return _pourvoyeur()


@pytest.fixture
def bureau(db):
    return User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU", first_name="Moussa", last_name="BUREAU")


def _collaboration(pourvoyeur, consultant, statut="MISSION_CONFIRME"):
    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Audit eau", description="d", domaine="Eau")
    return ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=pourvoyeur, consultant=consultant,
                                         mission=mission, statut=statut)


# ---------- Dépôt ----------

def test_le_pourvoyeur_et_le_consultant_peuvent_chacun_signaler(consultant, pourvoyeur, bureau):
    contact = _collaboration(pourvoyeur, consultant)
    s1 = signalements.creer_signalement(pourvoyeur, contact, "TRAVAIL", TEXTE)
    s2 = signalements.creer_signalement(consultant, contact, "ENGAGEMENT", TEXTE)
    assert s1.cible == consultant and s2.cible == pourvoyeur
    assert contact.incidents.count() == 2
    incident = s2.incident
    assert incident.cible == pourvoyeur and incident.statut == "OUVERT"
    assert list(incident.journal.values_list("action", flat=True)) == ["RECEPTION"]
    assert Notification.objects.filter(user=bureau, type="SIGNALEMENT").count() == 2


def test_collaboration_non_confirmee_ou_tiers_refuses(consultant, pourvoyeur):
    invitation = _collaboration(pourvoyeur, consultant, statut="ENVOYE")
    with pytest.raises(signalements.SignalementImpossible, match="collaboration"):
        signalements.creer_signalement(pourvoyeur, invitation, "AUTRE", TEXTE)
    contact = _collaboration(pourvoyeur, consultant)
    tiers = _consultant("tiers@test.ml")
    with pytest.raises(signalements.SignalementImpossible):
        signalements.creer_signalement(tiers, contact, "AUTRE", TEXTE)


def test_description_trop_courte_et_doublon_en_cours_refuses(consultant, pourvoyeur):
    contact = _collaboration(pourvoyeur, consultant)
    with pytest.raises(signalements.SignalementImpossible, match="20 caractères"):
        signalements.creer_signalement(pourvoyeur, contact, "AUTRE", "trop court")
    signalements.creer_signalement(pourvoyeur, contact, "AUTRE", TEXTE)
    with pytest.raises(signalements.SignalementImpossible, match="déjà un signalement"):
        signalements.creer_signalement(pourvoyeur, contact, "AUTRE", TEXTE)
    from workflow.transitions import transition_status
    transition_status(contact.incidents.get(), "CLOTURE", reason="test")
    assert signalements.creer_signalement(pourvoyeur, contact, "AUTRE", TEXTE).pk  # un nouveau problème reste possible


def test_depot_depuis_l_ecran_par_chaque_partie_et_confidentialite(client, consultant, pourvoyeur):
    contact = _collaboration(pourvoyeur, consultant)
    for user in (pourvoyeur, consultant):
        client.force_login(user)
        reponse = client.post(reverse("signalement_nouveau", args=[contact.pk]),
                              {"categorie": "COMPORTEMENT", "description": TEXTE})
        assert reponse.status_code == 302
    assert Signalement.objects.count() == 2

    # la personne visée ne voit rien: sa liste ne contient que ses propres déclarations
    client.force_login(consultant)
    page = html.unescape(client.get(reverse("signalement_liste")).content.decode())
    assert page.count("Audit eau") == 1 and "Reçu, en attente d'examen" in page


def test_un_tiers_et_le_bureau_ne_peuvent_pas_deposer(client, consultant, pourvoyeur, bureau):
    contact = _collaboration(pourvoyeur, consultant)
    client.force_login(_consultant("tiers@test.ml"))
    assert client.get(reverse("signalement_nouveau", args=[contact.pk])).status_code == 403
    client.force_login(bureau)
    assert client.get(reverse("signalement_nouveau", args=[contact.pk])).status_code == 403


def test_etat_feedback_signale_un_incident_declare(consultant, pourvoyeur):
    contact = _collaboration(pourvoyeur, consultant, statut="MISSION_TERMINEE")
    Feedback.objects.create(contact_request=contact, pourvoyeur=pourvoyeur, note=2)
    assert contact.etat_feedback == "OK"
    signalements.creer_signalement(pourvoyeur, contact, "TRAVAIL", TEXTE)
    contact.refresh_from_db()
    assert contact.etat_feedback == "INCIDENT"


def test_le_feedback_ne_porte_plus_la_declaration(client, consultant, pourvoyeur):
    from quality_control.forms import FeedbackForm

    assert set(FeedbackForm.Meta.fields) == {"note", "commentaire"}
    contact = _collaboration(pourvoyeur, consultant, statut="MISSION_TERMINEE")
    Feedback.objects.create(contact_request=contact, pourvoyeur=pourvoyeur, note=1, incident_signale=True)
    assert not IncidentReview.objects.exists()  # plus de création automatique à l'enregistrement


def test_le_resume_anonyme_compte_les_signalements(consultant, pourvoyeur):
    for i in range(10):
        p = _pourvoyeur(f"p{i}@test.ml")
        contact = _collaboration(p, consultant, statut="MISSION_TERMINEE")
        Feedback.objects.create(contact_request=contact, pourvoyeur=p, note=4)
        if i < 3:
            signalements.creer_signalement(p, contact, "TRAVAIL", TEXTE)
    assert resume_evaluations(consultant)["taux_sans_incident"] == 70


# ---------- Journal du Bureau ----------

def test_les_actions_du_bureau_sont_journalisees(client, consultant, pourvoyeur, bureau):
    contact = _collaboration(pourvoyeur, consultant)
    incident = signalements.creer_signalement(pourvoyeur, contact, "TRAVAIL", TEXTE).incident
    client.force_login(bureau)
    client.post(reverse("bo_affecter_incident", args=[incident.pk]), {"enqueteur": bureau.pk})
    client.post(reverse("bo_statuer_incident", args=[incident.pk]),
                {"decision": "SANCTION", "rapport_enquete": "Faits établis", "duree_mois": ""})
    sanction = Sanction.objects.get(incident=incident)
    client.post(reverse("bo_sanction_action", args=[sanction.pk]),
                {"action": "mediation", "date": "2026-11-12", "commentaire": "Rencontre tenue"})

    lignes = list(incident.journal.values_list("action", "acteur"))
    assert lignes == [("RECEPTION", pourvoyeur.pk), ("AFFECTATION", bureau.pk), ("SANCTION", bureau.pk), ("MEDIATION", bureau.pk)]


def test_non_lieu_et_levee_automatique_sont_journalises(client, consultant, pourvoyeur, bureau):
    incident = signalements.creer_signalement(pourvoyeur, _collaboration(pourvoyeur, consultant), "AUTRE", TEXTE).incident
    incident.enqueteur = bureau
    incident.save()
    client.force_login(bureau)
    client.post(reverse("bo_statuer_incident", args=[incident.pk]), {"decision": "NON_LIEU", "rapport_enquete": "Rien à signaler"})
    assert incident.journal.last().action == "CLOTURE_SANS_SUITE" and incident.journal.last().acteur == bureau

    autre = signalements.creer_signalement(consultant, _collaboration(pourvoyeur, consultant), "AUTRE", TEXTE).incident
    autre.creer_sanction(2, "Rapport", duree_mois=1, acteur=bureau)
    Sanction.objects.filter(incident=autre).update(date_fin=timezone.now() - timedelta(minutes=1))
    assert sanctions.lever_suspensions_echues() == 1
    derniere = autre.journal.last()
    assert derniere.action == "SUSPENSION_LEVEE" and derniere.acteur is None


def test_dossier_d_incident_reserve_au_bureau(client, consultant, pourvoyeur, bureau):
    incident = signalements.creer_signalement(consultant, _collaboration(pourvoyeur, consultant), "CONFORMITE", TEXTE).incident
    url = reverse("bo_incident_detail", args=[incident.pk])
    client.force_login(bureau)
    page = html.unescape(client.get(url).content.decode())
    assert TEXTE in page and "Historique" in page and "Signalement reçu" in page
    client.force_login(pourvoyeur)
    assert client.get(url).status_code == 403
    client.force_login(consultant)
    assert client.get(url).status_code == 403


# ---------- Compte restreint, pour les deux rôles ----------

def _sanctionner_pourvoyeur(pourvoyeur, consultant, niveau, duree=None):
    incident = signalements.creer_signalement(consultant, _collaboration(pourvoyeur, consultant), "ENGAGEMENT", TEXTE).incident
    return incident.creer_sanction(niveau, "Rapport", duree_mois=duree)


def test_surveillance_d_un_pourvoyeur_ne_restreint_rien(consultant, pourvoyeur, mailoutbox):
    sanction = _sanctionner_pourvoyeur(pourvoyeur, consultant, 1)
    pourvoyeur.refresh_from_db()
    assert pourvoyeur.statut_qualite == "SURVEILLANCE" and not compte_restreint(pourvoyeur)
    assert "surveillance" in Notification.objects.get(user=pourvoyeur, type="SANCTION").message
    vider_la_file()
    assert any(m.to == [pourvoyeur.email] for m in mailoutbox)
    assert sanctions.sanction_active(pourvoyeur) == sanction


def test_suspension_d_un_pourvoyeur_le_restreint_puis_est_levee(client, consultant, pourvoyeur):
    sanction = _sanctionner_pourvoyeur(pourvoyeur, consultant, 2, duree=1)
    pourvoyeur.refresh_from_db()
    assert pourvoyeur.statut_qualite == "SUSPENDU" and compte_restreint(pourvoyeur)

    autre = _consultant("autre@test.ml")
    with pytest.raises(contacts.DemandeImpossible, match="restreint"):
        contacts.creer_demande(pourvoyeur, autre)
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("pourvoyeur_mission_create"))
    assert reponse.status_code == 302 and reponse.url == reverse("pourvoyeur-dashboard")
    assert "restreint" in client.get(reverse("pourvoyeur-dashboard")).content.decode()

    sanctions.lever_suspension(sanction)
    pourvoyeur.refresh_from_db()
    assert not compte_restreint(pourvoyeur)
    assert contacts.creer_demande(pourvoyeur, autre).statut == "EN_ATTENTE"


def test_un_compte_restreint_ne_peut_plus_ecrire_mais_peut_lire(consultant, pourvoyeur):
    contacts.repondre(contacts.creer_demande(pourvoyeur, consultant), accepte=True)
    conversation = messagerie.conversation_entre(pourvoyeur, consultant, creer=True)
    messagerie.envoyer(conversation, consultant, "Bonjour")
    _sanctionner_pourvoyeur(pourvoyeur, consultant, 2, duree=1)
    pourvoyeur.refresh_from_db()
    with pytest.raises(messagerie.MessagerieImpossible, match="restreint"):
        messagerie.envoyer(conversation, pourvoyeur, "Réponse")
    assert conversation.messages.count() == 1


def test_le_consultant_suspendu_est_aussi_restreint(consultant, pourvoyeur):
    _sanctionner_pourvoyeur(pourvoyeur, consultant, 1)  # 1re sanction du pourvoyeur, sans effet sur le consultant
    incident = signalements.creer_signalement(pourvoyeur, _collaboration(pourvoyeur, consultant), "COMPORTEMENT", TEXTE).incident
    incident.creer_sanction(2, "Rapport", duree_mois=1)
    consultant.refresh_from_db()
    assert compte_restreint(consultant)
    autre = _consultant("autre@test.ml")
    with pytest.raises(contacts.DemandeImpossible, match="restreint"):
        contacts.creer_demande(consultant, autre)


def test_bannissement_d_un_pourvoyeur_ferme_l_acces_et_la_reintegration_le_leve(consultant, pourvoyeur):
    for _ in range(2):
        _sanctionner_pourvoyeur(pourvoyeur, consultant, sanctions.niveau_suivant(pourvoyeur), duree=1)
    troisieme = _sanctionner_pourvoyeur(pourvoyeur, consultant, sanctions.niveau_suivant(pourvoyeur))
    assert troisieme.niveau == 3 and troisieme.conseil_requis
    sanctions.enregistrer_decision_conseil(troisieme, "BANNISSEMENT", date(2026, 11, 20), "Conseil du 20/11")
    pourvoyeur.refresh_from_db()
    assert pourvoyeur.statut_qualite == "BANNI" and pourvoyeur.is_active_account is False

    autre = _pourvoyeur("autre-rh@test.ml")
    for _ in range(2):
        _sanctionner_pourvoyeur(autre, consultant, sanctions.niveau_suivant(autre), duree=1)
    t3 = _sanctionner_pourvoyeur(autre, consultant, sanctions.niveau_suivant(autre))
    sanctions.enregistrer_decision_conseil(t3, "REINTEGRATION", date(2026, 11, 21), "Faits non établis")
    autre.refresh_from_db()
    assert autre.statut_qualite == "SURVEILLANCE" and not compte_restreint(autre) and autre.is_active_account


# ---------- Reprise des anciens incidents ----------

def test_reprise_des_incidents_du_feedback(consultant, pourvoyeur):
    migration = importlib.import_module("quality_control.migrations.0007_reprise_incidents_feedback")
    from django.apps import apps

    contact = _collaboration(pourvoyeur, consultant, statut="MISSION_TERMINEE")
    feedback = Feedback.objects.create(contact_request=contact, pourvoyeur=pourvoyeur, note=1,
                                       incident_signale=True, description_incident="Retards répétés")
    incident = IncidentReview.objects.create(contact_request=contact, cible=consultant, feedback=feedback)

    migration.feedback_vers_signalements(apps, None)
    migration.feedback_vers_signalements(apps, None)  # sans doublon

    incident.refresh_from_db()
    assert Signalement.objects.count() == 1
    signalement = incident.signalement
    assert signalement.auteur == pourvoyeur and signalement.cible == consultant and signalement.description == "Retards répétés"
    assert signalement.cree_le == feedback.cree_le
    assert JournalIncident.objects.filter(incident=incident, action="RECEPTION").count() == 1


def test_l_enqueteur_est_prevenu_par_notification_et_par_courrier(client, consultant, pourvoyeur, bureau):
    from accounts.models import User
    from courrier.models import EmailEnFile
    from portals.models import Notification

    autre = User.objects.create_user(email="enqueteur@test.ml", password="mdp-de-test-123", role="BUREAU")
    incident = signalements.creer_signalement(pourvoyeur, _collaboration(pourvoyeur, consultant), "TRAVAIL", TEXTE).incident
    client.force_login(bureau)
    client.post(reverse("bo_affecter_incident", args=[incident.pk]), {"enqueteur": autre.pk})
    notification = Notification.objects.get(user=autre, message__startswith="Un dossier de signalement vous est confié")
    assert notification.url == reverse("bo_incident_detail", args=[incident.pk])
    assert EmailEnFile.objects.filter(destinataire="enqueteur@test.ml").exists()
