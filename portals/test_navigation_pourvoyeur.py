"""Navigation du pourvoyeur et séparation des quatre objets du parcours."""

import pytest
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta

from accounts.models import User
from interactions.models import ContactRequest, DemandeContact
from missions.models import Mission, MissionApplication
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db


def test_le_suivi_separe_invitation_mission_candidature_et_mise_en_relation(client):
    pourvoyeur = User.objects.create_user(email="rh-navigation@test.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=pourvoyeur, email_pro=pourvoyeur.email, nom_entreprise="Entreprise", est_verifie=True)
    consultant = User.objects.create_user(email="consultant-navigation@test.ml", password="x", role="CONSULTANT",
                                          first_name="Awa", last_name="Traore")
    ConsultantProfile.objects.create(user=consultant, statut="VALIDE", titre_professionnel="Eau")
    appel = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Étude eau", description="Étude", domaine="Eau", statut="ACTIVE")
    MissionApplication.objects.create(mission=appel, consultant=consultant, statut="EN_ATTENTE")
    invitation = ContactRequest.objects.create(pourvoyeur=pourvoyeur, consultant=consultant, mission=appel,
                                               initie_par="POURVOYEUR", statut="ENVOYE")
    DemandeContact.objects.create(demandeur=pourvoyeur, destinataire=consultant, statut="EN_ATTENTE")
    client.force_login(pourvoyeur)

    tableau = client.get(reverse("pourvoyeur-dashboard")).content.decode()
    assert "candidature" in tableau and "Missions" in tableau and "Retours d’expérience" in tableau
    assert "À traiter maintenant" in tableau and "Appels à mission récents" in tableau
    assert "Étude eau" in tableau and reverse("pourvoyeur_mission_detail", args=[appel.pk]) in tableau
    menu = tableau[tableau.index('class="menu pourvoyeur-sidebar'):]
    assert menu.index("Besoin") < menu.index("Suivi") < menu.index("Échanges") < menu.index("Aide")
    assert "Missions et invitations" not in menu
    assert "demande de contact" not in tableau.lower() and "collaboration" not in tableau.lower()

    annuaire = client.get(reverse("pourvoyeur_experts")).content.decode()
    assert "Annuaire" in annuaire and "Mes mises en relation" in annuaire
    relations = client.get(reverse("pourvoyeur_mises_en_relation")).content.decode()
    assert "En attente du consultant" in relations
    invitations = client.get(reverse("pourvoyeur_invitations")).content.decode()
    assert "Étude eau" in invitations and "En attente du consultant" in invitations
    assert "À examiner" not in invitations
    for page in (tableau, annuaire, relations, invitations):
        assert "collaboration" not in page.lower()
        assert "demande de contact" not in page.lower()
    assert client.get(reverse("pourvoyeur_missions_confirmees")).status_code == 200
    assert client.get(reverse("pourvoyeur_collaborations")).url == reverse("pourvoyeur_invitations")
    assert client.get(reverse("pourvoyeur_collaborations") + "?candidature_statut=EN_ATTENTE&mission=" + str(appel.pk)).url == reverse("pourvoyeur_mission_detail", args=[appel.pk])
    appel_html = client.get(reverse("pourvoyeur_mission_detail", args=[appel.pk])).content.decode()
    assert "Inviter un consultant" in appel_html and "Awa Traore" in appel_html

    invitation.statut = "MISSION_CONFIRME"
    invitation.save()
    missions = client.get(reverse("pourvoyeur_missions_confirmees")).content.decode()
    assert "Awa Traore" in missions and "En cours" in missions


def test_compte_restreint_garde_les_entrees_et_ne_peut_pas_inviter(client):
    pourvoyeur = User.objects.create_user(email="rh-restreint@test.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=pourvoyeur, email_pro=pourvoyeur.email, nom_entreprise="Entreprise", est_verifie=True)
    consultant = User.objects.create_user(email="consultant-restreint@test.ml", password="x", role="CONSULTANT")
    profil = ConsultantProfile.objects.create(user=consultant, statut="VALIDE", titre_professionnel="Eau")
    appel = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Étude", description="Étude", domaine="Eau", statut="ACTIVE")
    pourvoyeur.statut_qualite = "SUSPENDU"
    pourvoyeur.save(update_fields=["statut_qualite"])
    client.force_login(pourvoyeur)
    tableau = client.get(reverse("pourvoyeur-dashboard")).content.decode()
    assert "Invitations" in tableau and "Missions" in tableau and "Assistance" in tableau
    liste_appels = client.get(reverse("pourvoyeur_missions")).content.decode()
    assert "disabled" in liste_appels and "Votre compte est restreint" in tableau
    reponse = client.post(reverse("request_contact_pourvoyeur"), {"mission_id": appel.pk, "consultant_id": profil.pk})
    assert reponse.status_code == 302
    assert not ContactRequest.objects.filter(mission=appel, consultant=consultant).exists()


def test_annuaire_selectionne_un_consultant_visible_sans_exposer_les_profils_anonymes(client):
    pourvoyeur = User.objects.create_user(email="rh-filtres@test.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=pourvoyeur, email_pro=pourvoyeur.email,
                                     nom_entreprise="Entreprise", est_verifie=True)
    profils = []
    for prenom, visible in (("Awa", True), ("Binta", False)):
        consultant = User.objects.create_user(email=f"{prenom.lower()}-filtres@test.ml", password="x",
                                              role="CONSULTANT", first_name=prenom, last_name="Traore",
                                              profil_prive=not visible)
        Membership.objects.create(user=consultant, statut="VALIDE",
                                  date_expiration=timezone.now().date() + timedelta(days=100))
        profils.append(ConsultantProfile.objects.create(
            user=consultant, statut="VALIDE", titre_professionnel="Hydrologie",
            date_validation=timezone.now()))
    client.force_login(pourvoyeur)

    html = client.get(reverse("pourvoyeur_experts")).content.decode()
    assert 'name="consultant" class="select select-bordered js-searchable"' in html
    assert f'<option value="{profils[0].pk}"' in html
    assert f'<option value="{profils[1].pk}"' not in html
    assert "Afficher les résultats" in html and "Réinitialiser" in html
    assert "theme/js/searchable_select.js" in html

    selection = client.get(reverse("pourvoyeur_experts"), {"consultant": profils[0].pk}).context
    assert list(selection["experts"]) == [profils[0]]
    libre = client.get(reverse("pourvoyeur_experts"), {"q": "Awa"}).context
    assert not list(libre["experts"])


def test_la_liste_des_missions_du_consultant_gere_les_candidatures_sans_invitation(client):
    """Régression : une candidature sans invitation ne doit pas faire planter la page (erreur 500)."""
    from missions.models import Mission, MissionApplication

    rh = User.objects.create_user(email="rh-liste@test.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=rh, email_pro=rh.email, nom_entreprise="Entreprise", est_verifie=True)
    c = User.objects.create_user(email="cand@test.ml", password="x", role="CONSULTANT", first_name="Cand", last_name="Idat")
    Membership.objects.create(user=c, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    ConsultantProfile.objects.create(user=c, statut="VALIDE", titre_professionnel="Eau", date_validation=timezone.now())
    seule = Mission.objects.create(pourvoyeur=rh, titre="Sans invitation", description="D", domaine="Eau", statut="ACTIVE")
    suivie = Mission.objects.create(pourvoyeur=rh, titre="Avec invitation", description="D", domaine="Eau", statut="ACTIVE")
    MissionApplication.objects.create(mission=seule, consultant=c)
    MissionApplication.objects.create(mission=suivie, consultant=c)
    ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=rh, consultant=c, mission=suivie)
    client.force_login(c)
    reponse = client.get(reverse("consultant_missions"))
    assert reponse.status_code == 200
    assert [a.mission.titre for a in reponse.context["applications"]] == ["Sans invitation"]


def test_le_profil_membre_n_affiche_ni_none_ni_valeurs_vides_brutes(client):
    c = User.objects.create_user(email="vide@test.ml", password="x", role="CONSULTANT", first_name="Vide", last_name="Profil")
    Membership.objects.create(user=c, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    client.force_login(c)
    html = client.get(reverse("member_profile")).content.decode()
    assert "None" not in html and "ID ---" not in html and "Aucun paiement" in html
    assert "Non renseignée" in html and "Compléter" in html
