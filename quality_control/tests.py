"""Sanctions: niveaux sur 12 mois, suspension avec échéance, examen du Conseil, suivi du Bureau."""
from datetime import date, timedelta

import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from interactions.models import ContactRequest
from memberships.models import Membership
from missions.models import Mission
from portals.models import Notification
from quality_control import sanctions, signalements
from quality_control.models import Feedback, IncidentReview, Sanction
from roster.models import ConsultantProfile
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db


@pytest.fixture
def pourvoyeur():
    return User.objects.create_user(email="pourvoyeur@test.ml", password="x", role="POURVOYEUR")


@pytest.fixture
def bureau():
    return User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")


@pytest.fixture
def consultant():
    user = User.objects.create_user(email="consultant@test.ml", password="x", role="CONSULTANT", first_name="Aminata")
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=200))
    ConsultantProfile.objects.create(user=user, statut="VALIDE", titre_professionnel="EIES", date_validation=timezone.now())
    return user


def _incident(consultant, pourvoyeur, enqueteur=None):
    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre=f"M{Mission.objects.count()}", description="d",
                                     domaine="Eau", duree_estimee_jours=5, budget_estime=100)
    contact = ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=pourvoyeur, consultant=consultant,
                                            mission=mission, statut="MISSION_TERMINEE")
    signalements.creer_signalement(pourvoyeur, contact, "COMPORTEMENT", "Problème grave constaté pendant la mission.")
    incident = IncidentReview.objects.get(contact_request=contact)
    if enqueteur:
        incident.enqueteur = enqueteur
        incident.save()
    return incident


def _sanctionner(consultant, pourvoyeur, duree=None):
    incident = _incident(consultant, pourvoyeur)
    niveau = sanctions.niveau_suivant(consultant)
    return incident.creer_sanction(niveau, "Rapport", duree_mois=duree if niveau == 2 else None)


# ---------- Compteur sur 12 mois ----------

def test_le_niveau_suit_le_nombre_de_sanctions_sur_12_mois(consultant, pourvoyeur):
    assert sanctions.niveau_suivant(consultant) == 1
    _sanctionner(consultant, pourvoyeur)
    assert sanctions.niveau_suivant(consultant) == 2
    _sanctionner(consultant, pourvoyeur, duree=2)
    assert sanctions.niveau_suivant(consultant) == 3
    _sanctionner(consultant, pourvoyeur)
    assert sanctions.niveau_suivant(consultant) == 3  # plafonné


def test_les_sanctions_de_plus_de_12_mois_ne_comptent_plus(consultant, pourvoyeur):
    ancien = _sanctionner(consultant, pourvoyeur)
    Sanction.objects.filter(pk=ancien.pk).update(cree_le=timezone.now() - timedelta(days=400))
    assert sanctions.niveau_suivant(consultant) == 1


def test_ajouter_mois_gere_les_fins_de_mois():
    assert sanctions.ajouter_mois(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert sanctions.ajouter_mois(date(2024, 1, 31), 1) == date(2024, 2, 29)
    assert sanctions.ajouter_mois(date(2026, 11, 15), 3) == date(2027, 2, 15)


# ---------- Niveau 1: surveillance ----------

def test_niveau_1_surveillance_visible_et_prevenu(consultant, pourvoyeur, mailoutbox):
    signalement = _sanctionner(consultant, pourvoyeur)
    consultant.refresh_from_db()
    assert signalement.niveau == 1 and consultant.statut_qualite == "SURVEILLANCE"
    assert consultant.profil_roster in ConsultantProfile.publies()  # reste visible
    assert Notification.objects.filter(user=consultant, type="SANCTION").exists()
    vider_la_file()
    prevenus = [m for m in mailoutbox if "votre profil" in m.subject.lower()]
    assert len(prevenus) == 1 and prevenus[0].to == [consultant.email]


def test_trace_de_la_mediation(consultant, pourvoyeur):
    signalement = _sanctionner(consultant, pourvoyeur)
    with pytest.raises(ValidationError, match="commentaire"):
        sanctions.enregistrer_mediation(signalement, date(2026, 11, 10), " ")
    sanctions.enregistrer_mediation(signalement, date(2026, 11, 10), "Rencontre, formation EIES proposée")
    signalement.refresh_from_db()
    assert signalement.mediation_le == date(2026, 11, 10) and "formation" in signalement.mediation_commentaire


def test_mediation_reservee_au_niveau_1(consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    deuxieme = _sanctionner(consultant, pourvoyeur, duree=1)
    with pytest.raises(ValidationError):
        sanctions.enregistrer_mediation(deuxieme, date.today(), "x")


# ---------- Niveau 2: suspension avec durée ----------

def test_suspension_exige_une_duree_de_1_a_3_mois(consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    incident = _incident(consultant, pourvoyeur)
    for duree in (None, 0, 4):
        with pytest.raises(ValueError, match="1, 2 ou 3 mois"):
            incident.creer_sanction(2, "Rapport", duree_mois=duree)


def test_suspension_masque_le_consultant_jusqu_a_la_date_de_fin(consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    suspension = _sanctionner(consultant, pourvoyeur, duree=2)
    consultant.refresh_from_db()
    profil = consultant.profil_roster
    profil.refresh_from_db()

    assert consultant.statut_qualite == "SUSPENDU" and not profil.est_disponible
    assert profil not in ConsultantProfile.publies()
    assert suspension.duree_mois == 2
    assert suspension.date_fin.date() == sanctions.ajouter_mois(timezone.now(), 2).date()


def test_la_suspension_est_levee_a_l_echeance(consultant, pourvoyeur, mailoutbox):
    _sanctionner(consultant, pourvoyeur)
    suspension = _sanctionner(consultant, pourvoyeur, duree=1)
    vider_la_file()
    mailoutbox.clear()

    assert sanctions.lever_suspensions_echues() == 0  # pas encore échue
    consultant.refresh_from_db()
    assert consultant.statut_qualite == "SUSPENDU"

    Sanction.objects.filter(pk=suspension.pk).update(date_fin=timezone.now() - timedelta(minutes=1))
    assert sanctions.lever_suspensions_echues() == 1

    consultant.refresh_from_db()
    suspension.refresh_from_db()
    profil = ConsultantProfile.objects.get(user=consultant)
    assert consultant.statut_qualite == "NORMAL" and suspension.levee_le
    assert profil.est_disponible and profil in ConsultantProfile.publies()
    vider_la_file()
    assert len([m for m in mailoutbox if "votre profil" in m.subject.lower()]) == 1  # le consultant est prévenu
    assert sanctions.lever_suspensions_echues() == 0  # idempotent


def test_commande_de_levee_des_suspensions(consultant, pourvoyeur):
    from django.core.management import call_command

    _sanctionner(consultant, pourvoyeur)
    suspension = _sanctionner(consultant, pourvoyeur, duree=1)
    Sanction.objects.filter(pk=suspension.pk).update(date_fin=timezone.now() - timedelta(days=1))
    call_command("lever_suspensions")
    consultant.refresh_from_db()
    assert consultant.statut_qualite == "NORMAL"


def test_lever_a_la_main(consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    suspension = _sanctionner(consultant, pourvoyeur, duree=3)
    sanctions.lever_suspension(suspension)
    consultant.refresh_from_db()
    assert consultant.statut_qualite == "NORMAL"
    with pytest.raises(ValidationError):
        sanctions.lever_suspension(suspension)  # déjà levée


# ---------- Niveau 3: examen par le Conseil ----------

def _troisieme(consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    _sanctionner(consultant, pourvoyeur, duree=1)
    return _sanctionner(consultant, pourvoyeur)


def test_niveau_3_suspend_sans_date_de_fin_et_n_est_jamais_leve_automatiquement(consultant, pourvoyeur):
    signalement = _troisieme(consultant, pourvoyeur)
    consultant.refresh_from_db()
    assert signalement.niveau == 3 and signalement.conseil_requis and signalement.date_fin is None
    assert consultant.statut_qualite == "SUSPENDU"
    Sanction.objects.filter(niveau=2).update(date_fin=timezone.now() - timedelta(days=5))
    sanctions.lever_suspensions_echues()
    consultant.refresh_from_db()
    # la suspension de niveau 2 est levée... mais le niveau 3 bloque encore le consultant
    assert sanctions.sanction_active(consultant).niveau == 3


def test_bannissement_decide_par_le_conseil(consultant, pourvoyeur):
    signalement = _troisieme(consultant, pourvoyeur)
    with pytest.raises(ValidationError, match="commentaire"):
        sanctions.enregistrer_decision_conseil(signalement, "BANNISSEMENT", date(2026, 11, 20), "")
    sanctions.enregistrer_decision_conseil(signalement, "BANNISSEMENT", date(2026, 11, 20), "Conseil du 20/11, à l'unanimité")
    consultant.refresh_from_db()
    signalement.refresh_from_db()
    assert consultant.statut_qualite == "BANNI"
    assert signalement.decision_conseil == "BANNISSEMENT" and signalement.date_conseil == date(2026, 11, 20)
    assert consultant.profil_roster not in ConsultantProfile.publies()
    with pytest.raises(ValidationError):  # une seule décision par examen
        sanctions.enregistrer_decision_conseil(signalement, "REINTEGRATION", date(2026, 11, 21), "x")


def test_le_conseil_peut_reintegrer_sous_surveillance(consultant, pourvoyeur):
    signalement = _troisieme(consultant, pourvoyeur)
    sanctions.enregistrer_decision_conseil(signalement, "REINTEGRATION", date(2026, 11, 20), "Faits non établis")
    consultant.refresh_from_db()
    profil = ConsultantProfile.objects.get(user=consultant)
    assert consultant.statut_qualite == "SURVEILLANCE" and profil.est_disponible
    assert profil in ConsultantProfile.publies()


def test_decision_du_conseil_inconnue(consultant, pourvoyeur):
    signalement = _troisieme(consultant, pourvoyeur)
    with pytest.raises(ValidationError):
        sanctions.enregistrer_decision_conseil(signalement, "EXIL", date.today(), "x")


# ---------- Backoffice ----------

def test_cloture_d_incident_calcule_le_niveau(client, consultant, pourvoyeur, bureau):
    incident = _incident(consultant, pourvoyeur, enqueteur=bureau)
    client.force_login(bureau)
    url = reverse("bo_statuer_incident", args=[incident.pk])

    page = client.get(url).content.decode()
    assert "niveau 1" in page and 'name="niveau"' not in page  # le niveau n'est plus saisi

    client.post(url, {"rapport_enquete": "Faits établis", "decision": "SANCTION"})
    assert incident.sanction.niveau == 1


def test_cloture_non_lieu_sans_sanction(client, consultant, pourvoyeur, bureau):
    incident = _incident(consultant, pourvoyeur, enqueteur=bureau)
    client.force_login(bureau)
    client.post(reverse("bo_statuer_incident", args=[incident.pk]), {"rapport_enquete": "Rien", "decision": "NON_LIEU"})
    incident.refresh_from_db()
    assert incident.statut == "CLOTURE" and not Sanction.objects.exists()
    consultant.refresh_from_db()
    assert consultant.statut_qualite == "NORMAL"


def test_la_duree_est_exigee_pour_la_deuxieme_sanction(client, consultant, pourvoyeur, bureau):
    _sanctionner(consultant, pourvoyeur)
    incident = _incident(consultant, pourvoyeur, enqueteur=bureau)
    client.force_login(bureau)
    url = reverse("bo_statuer_incident", args=[incident.pk])
    assert "Durée de la suspension" in client.get(url).content.decode()

    sans = client.post(url, {"rapport_enquete": "Faits établis", "decision": "SANCTION"})
    assert sans.status_code == 200 and not Sanction.objects.filter(incident=incident).exists()

    client.post(url, {"rapport_enquete": "Faits établis", "decision": "SANCTION", "duree_mois": "3"})
    assert incident.sanction.niveau == 2 and incident.sanction.duree_mois == 3


def test_suivi_des_sanctions_par_le_bureau(client, consultant, pourvoyeur, bureau):
    signalement = _sanctionner(consultant, pourvoyeur)
    client.force_login(bureau)
    assert "Médiation à tenir" in client.get(reverse("bo_sanctions")).content.decode()

    url = reverse("bo_sanction_action", args=[signalement.pk])
    client.post(url, {"action": "mediation", "date": "2026-11-12", "commentaire": "Entretien tenu"})
    signalement.refresh_from_db()
    assert signalement.mediation_le == date(2026, 11, 12)

    suspension = _sanctionner(consultant, pourvoyeur, duree=1)
    client.post(reverse("bo_sanction_action", args=[suspension.pk]), {"action": "lever"})
    suspension.refresh_from_db()
    assert suspension.levee_le


def test_suivi_des_sanctions_reserve_au_bureau(client, consultant, pourvoyeur):
    client.force_login(pourvoyeur)
    assert client.get(reverse("bo_sanctions")).status_code == 403
    assert client.post(reverse("bo_sanction_action", args=[1]), {"action": "lever"}).status_code == 403


def test_le_consultant_voit_sa_situation(client, consultant, pourvoyeur):
    _sanctionner(consultant, pourvoyeur)
    _sanctionner(consultant, pourvoyeur, duree=2)
    client.force_login(consultant)
    page = client.get(reverse("roster_dashboard")).content.decode()
    assert "Votre profil est suspendu jusqu&#x27;au" in page or "Votre profil est suspendu jusqu'au" in page


# ---------- Résumé anonymisé des évaluations ----------

from quality_control.resume import SEUIL_EVALUATIONS, resume_evaluations  # noqa: E402


def _evaluations(consultant, pourvoyeur, notes, commentaire="Très bon travail"):
    for note in notes:
        mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre=f"R{Mission.objects.count()}", description="d",
                                         domaine="Eau", duree_estimee_jours=5, budget_estime=100)
        contact = ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=pourvoyeur, consultant=consultant,
                                                mission=mission, statut="MISSION_TERMINEE")
        Feedback.objects.create(contact_request=contact, pourvoyeur=pourvoyeur, note=note, commentaire=commentaire)


def test_resume_indisponible_sous_le_seuil_et_sans_aucun_detail(consultant, pourvoyeur):
    _evaluations(consultant, pourvoyeur, [5] * (SEUIL_EVALUATIONS - 1), commentaire="SECRET-IDENTIFIANT")
    resume = resume_evaluations(consultant)
    assert resume == {"disponible": False, "total": SEUIL_EVALUATIONS - 1, "seuil": SEUIL_EVALUATIONS, "manque": 1}


def test_resume_a_partir_de_10_evaluations(consultant, pourvoyeur):
    _evaluations(consultant, pourvoyeur, [5, 5, 4, 4, 4, 3, 3, 2, 5, 5])
    resume = resume_evaluations(consultant)
    assert resume["disponible"] and resume["total"] == 10
    assert resume["moyenne"] == 4.0
    assert {r["note"]: r["nombre"] for r in resume["repartition"]} == {5: 4, 4: 3, 3: 2, 2: 1, 1: 0}
    assert resume["taux_sans_incident"] == 100
    assert all(set(c) == {"note", "texte"} for c in resume["commentaires"])  # ni auteur, ni mission, ni date


def test_les_evaluations_d_un_autre_consultant_ne_comptent_pas(consultant, pourvoyeur):
    autre = User.objects.create_user(email="autre@test.ml", password="x", role="CONSULTANT")
    _evaluations(autre, pourvoyeur, [5] * 12)
    assert resume_evaluations(consultant)["disponible"] is False


def test_page_des_evaluations_du_consultant(client, consultant, pourvoyeur):
    _evaluations(consultant, pourvoyeur, [4] * 10, commentaire="Ponctuel et rigoureux")
    client.force_login(consultant)
    page = client.get(reverse("roster_evaluations")).content.decode()
    assert "Note moyenne" in page and "Ponctuel et rigoureux" in page
    assert pourvoyeur.email not in page and "R0" not in page  # ni pourvoyeur, ni titre de mission


def test_page_des_evaluations_sous_le_seuil(client, consultant, pourvoyeur):
    _evaluations(consultant, pourvoyeur, [1, 2, 3], commentaire="CONFIDENTIEL")
    client.force_login(consultant)
    page = client.get(reverse("roster_evaluations")).content.decode()
    assert "Pas encore disponible" in page and "CONFIDENTIEL" not in page and "il en manque 7" in page.lower()
