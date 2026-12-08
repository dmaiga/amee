"""E-mails de la plateforme: salutation, liens absolus, envoi unique, vocabulaire."""
import re
from datetime import timedelta

import pytest
from django.conf import settings
from django.urls import resolve, reverse
from django.utils import timezone

from accounts.models import User
from amee.mailing import salutation
from interactions.models import ContactRequest
from memberships.models import Membership
from missions.models import Mission
from portals.models import PourvoyeurProfile
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db
INTERDITS = re.compile(r"sollicit|mise en contact|Bonjour ,", re.I)


def _consultant(prenom="Aminata"):
    user = User.objects.create_user(email="consultant@test.ml", password="x", role="CONSULTANT",
                                    first_name=prenom, last_name="KONATE")
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=200))
    return user


def _pourvoyeur():
    user = User.objects.create_user(email="rh@test.ml", password="x", role="POURVOYEUR", first_name="Awa")
    PourvoyeurProfile.objects.create(user=user, email_pro=user.email, nom_entreprise="Entreprise SA", nom_contact="Awa",
                                     secteur_activite="Mines", est_verifie=True, statut_onboarding="VALIDE")
    return user


def _invitation(pourvoyeur, consultant):
    mission = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Audit eau", description="d", domaine="Eau",
                                     duree_estimee_jours=12)
    return ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=pourvoyeur, consultant=consultant,
                                         mission=mission, statut="ENVOYE")


def _chemin(url):
    return url.replace(settings.SITE_URL.rstrip("/"), "", 1)


def test_salutation_sans_espace_parasite():
    assert salutation("Aminata") == "Bonjour Aminata,"
    assert salutation("") == "Bonjour," and salutation(None) == "Bonjour," and salutation("  ") == "Bonjour,"


def test_la_confirmation_de_mission_previent_chaque_partie_une_seule_fois(mailoutbox):
    pourvoyeur, consultant = _pourvoyeur(), _consultant()
    contact = _invitation(pourvoyeur, consultant)
    assert not mailoutbox  # une invitation n'envoie rien ici

    from workflow.transitions import transition_status
    transition_status(contact, "MISSION_CONFIRME", reason="test")
    vider_la_file()
    assert sorted(m.to[0] for m in mailoutbox) == sorted([pourvoyeur.email, consultant.email])
    pour_pourvoyeur = next(m for m in mailoutbox if m.to == [pourvoyeur.email])
    pour_consultant = next(m for m in mailoutbox if m.to == [consultant.email])
    assert pour_pourvoyeur.subject == "Mission confirmée : Audit eau - AMEE"
    assert "Aminata KONATE a accepté votre invitation" in pour_pourvoyeur.body
    assert "Vous avez accepté l'invitation de Entreprise SA" in pour_consultant.body
    assert "Durée estimée : 12 jours" in pour_pourvoyeur.body
    assert "/messagerie/" in pour_consultant.body and settings.SITE_URL in pour_consultant.body
    assert pour_pourvoyeur.from_email == settings.DEFAULT_FROM_EMAIL
    assert not any(INTERDITS.search(m.subject + m.body) for m in mailoutbox)

    contact.nb_relances = 3
    contact.save()  # un autre enregistrement ne renvoie rien
    assert len(mailoutbox) == 2


def test_la_demande_de_retour_pointe_vers_une_page_existante_et_part_une_fois(mailoutbox):
    pourvoyeur, consultant = _pourvoyeur(), _consultant()
    contact = _invitation(pourvoyeur, consultant)
    contact.statut = "MISSION_CONFIRME"
    contact.save(update_fields=["statut"])
    vider_la_file()
    mailoutbox.clear()

    contact.terminer(par=pourvoyeur)
    vider_la_file()
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.to == [pourvoyeur.email] and mail.subject == "Évaluez la mission « Audit eau » - AMEE"
    lien = re.search(r"Donner mon retour : (\S+)", mail.body).group(1)
    assert lien.startswith(settings.SITE_URL)
    assert resolve(_chemin(lien)).url_name == "pourvoyeur_feedback"
    assert mail.body.startswith("Bonjour Awa,") and "Signalez-le au Bureau" in mail.body
    contact.refresh_from_db()
    assert contact.suivi_envoye is True

    contact.save()
    assert len(mailoutbox) == 1


def test_la_relance_du_bureau_ne_double_pas_l_envoi_automatique(client, mailoutbox):
    pourvoyeur, consultant = _pourvoyeur(), _consultant()
    bureau = User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")
    contact = _invitation(pourvoyeur, consultant)
    contact.statut = "MISSION_CONFIRME"
    contact.save(update_fields=["statut"])
    contact.terminer(par=pourvoyeur)
    vider_la_file()
    mailoutbox.clear()

    client.force_login(bureau)
    client.post(reverse("bo_demander_feedback", args=[contact.pk]))
    assert not mailoutbox  # déjà envoyée automatiquement

    ContactRequest.objects.filter(pk=contact.pk).update(suivi_envoye=False)
    client.post(reverse("bo_demander_feedback", args=[contact.pk]))
    vider_la_file()
    assert not mailoutbox  # même sans le drapeau, la référence de l'e-mail empêche tout doublon
    contact.refresh_from_db()
    assert contact.suivi_envoye is True


def test_reinitialisation_du_mot_de_passe_en_francais_aux_couleurs_de_l_amee(client, mailoutbox):
    User.objects.create_user(email="membre@test.ml", password="x", role="MEMBER", first_name="Aminata")
    client.post(reverse("password_reset"), {"email": "membre@test.ml"})
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.subject == "Réinitialisation de votre mot de passe - AMEE"
    assert mail.body.startswith("Bonjour Aminata,") and "L'équipe AMEE" in mail.body
    assert f"valable {settings.PASSWORD_RESET_TIMEOUT // 86400} jours" in mail.body
    lien = re.search(r"(https?://\S+/reset/\S+)", mail.body).group(1)
    assert resolve(re.sub(r"^https?://[^/]+", "", lien)).url_name == "password_reset_confirm"


def test_aucun_email_d_acces_ne_commence_par_bonjour_virgule(mailoutbox):
    from amee import inscription

    user = inscription.creer_compte_inactif(email="sans-prenom@test.ml", role="VISITEUR")
    inscription.envoyer_confirmation(user)
    assert mailoutbox[0].body.startswith("Bonjour,\n")
