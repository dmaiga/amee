"""Retours d'expérience du pourvoyeur : liste filtrable, formulaire de note, détail (système de composants)."""
import pytest
from django.urls import reverse

from accounts.models import User
from interactions.models import ContactRequest
from missions.models import Mission
from portals.models import PourvoyeurProfile
from quality_control.models import Feedback
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db


def _consultant(email, prenom, nom):
    u = User.objects.create_user(email=email, password="x", role="CONSULTANT", first_name=prenom, last_name=nom)
    ConsultantProfile.objects.create(user=u, statut="VALIDE", titre_professionnel="Eau")
    return u


@pytest.fixture
def decor(client):
    pourvoyeur = User.objects.create_user(email="rh-retours@test.ml", password="x", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=pourvoyeur, email_pro=pourvoyeur.email, nom_entreprise="Entreprise", est_verifie=True)
    awa, oumar = _consultant("awa-retours@test.ml", "Awa", "Traore"), _consultant("oumar-retours@test.ml", "Oumar", "Sidibé")
    m1 = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Audit eau", description="x", domaine="Eau", statut="ACTIVE")
    m2 = Mission.objects.create(pourvoyeur=pourvoyeur, titre="Suivi mine", description="x", domaine="Eau", statut="ACTIVE")
    a_donner = ContactRequest.objects.create(pourvoyeur=pourvoyeur, consultant=awa, mission=m1, initie_par="POURVOYEUR", statut="MISSION_TERMINEE")
    donne = ContactRequest.objects.create(pourvoyeur=pourvoyeur, consultant=oumar, mission=m2, initie_par="POURVOYEUR", statut="MISSION_TERMINEE")
    retour = Feedback.objects.create(contact_request=donne, pourvoyeur=pourvoyeur, note=4, commentaire="Rigoureux")
    client.force_login(pourvoyeur)
    return {"a_donner": a_donner, "retour": retour, "awa": awa, "oumar": oumar}


def test_la_liste_montre_les_deux_etats_et_filtre(client, decor):
    html = client.get(reverse("pourvoyeur_feedback_list")).content.decode()
    assert "Audit eau" in html and "Suivi mine" in html
    assert "Donner mon retour" in html and "Voir le retour" in html and "4 sur 5" in html
    assert "À traiter (1)" in html
    filtre = client.get(reverse("pourvoyeur_feedback_list") + "?statut=donne").content.decode()
    assert "Suivi mine" in filtre and "Audit eau" not in filtre
    par_consultant = client.get(reverse("pourvoyeur_feedback_list") + f"?consultant={decor['awa'].pk}").content.decode()
    assert "Audit eau" in par_consultant and "Suivi mine" not in par_consultant


def test_liste_vide_et_filtres_trop_stricts(client, decor):
    strict = client.get(reverse("pourvoyeur_feedback_list") + "?statut=a_donner&consultant=" + str(decor["oumar"].pk)).content.decode()
    assert "Aucun retour ne correspond à ces filtres" in strict
    Feedback.objects.all().delete()
    ContactRequest.objects.all().delete()
    vide = client.get(reverse("pourvoyeur_feedback_list")).content.decode()
    assert "Aucune mission terminée pour le moment" in vide and "Afficher les résultats" not in vide


def test_le_formulaire_refuse_une_note_absente_ou_hors_echelle(client, decor):
    url = reverse("pourvoyeur_feedback", args=["contact", decor["a_donner"].pk])
    assert "Audit eau" in client.get(url).content.decode()
    sans_note = client.post(url, {"commentaire": "Bien"})
    assert sans_note.status_code == 200 and "Choisissez une note de 1 à 5." in sans_note.content.decode()
    hors = client.post(url, {"note": "99", "commentaire": "Bien"})
    assert hors.status_code == 200 and not Feedback.objects.filter(contact_request=decor["a_donner"]).exists()
    ok = client.post(url, {"note": "5", "commentaire": ""})
    assert ok.status_code == 302 and Feedback.objects.get(contact_request=decor["a_donner"]).note == 5


def test_le_detail_d_un_retour(client, decor):
    html = client.get(reverse("pourvoyeur_feedback_detail", args=[decor["retour"].pk])).content.decode()
    assert "4 sur 5" in html and "Rigoureux" in html and "Aucun incident signalé" in html


def test_parametres_du_profil_affichent_l_etat_de_verification(client, decor):
    html = client.get(reverse("pourvoyeur_profile_settings")).content.decode()
    assert "Compte vérifié" in html
    PourvoyeurProfile.objects.update(est_verifie=False)
    assert "Vérification en cours" in client.get(reverse("pourvoyeur_profile_settings")).content.decode()


def test_creation_d_appel_erreur_resumee_avec_lien_vers_le_champ(client, decor):
    reponse = client.post(reverse("pourvoyeur_mission_create"), {"titre": "", "description": "x", "domaine": "eau", "type_publication": "PUBLIQUE"})
    html = reponse.content.decode()
    assert reponse.status_code == 200 and 'class="error-summary"' in html and "champs à corriger" in html
    assert 'href="#id_titre"' in html and 'aria-invalid="true"' in html


def test_les_listes_du_pourvoyeur_sont_paginees_a_25_lignes(client, decor):
    pourvoyeur = decor["a_donner"].pourvoyeur
    for i in range(30):
        c = _consultant(f"pag{i}@test.ml", "Pag", f"N{i:02d}")
        m = Mission.objects.create(pourvoyeur=pourvoyeur, titre=f"Appel pagine {i:02d}", description="x", domaine="Eau", statut="ACTIVE")
        ContactRequest.objects.create(pourvoyeur=pourvoyeur, consultant=c, mission=m, initie_par="POURVOYEUR", statut="ENVOYE")
    for nom, marque in (("pourvoyeur_invitations", "invitations"), ("pourvoyeur_missions", "appels")):
        page1 = client.get(reverse(nom) + "?tri=titre").content.decode()
        assert 'aria-label="Pagination"' in page1 and "Page 1 sur 2" in page1, nom
        page2 = client.get(reverse(nom) + "?tri=titre&page=2").content.decode()
        assert "Page 2 sur 2" in page2 and "tri=titre" in page2 and "Précédent" in page2, nom
    assert client.get(reverse("pourvoyeur_invitations") + "?page=999").status_code == 200
    assert "Pagination" not in client.get(reverse("pourvoyeur_feedback_list")).content.decode()


def test_fiche_consultant_modales_sans_mention_du_dossier_et_historique(client, decor):
    from missions.models import MissionApplication
    from datetime import timedelta
    from django.utils import timezone
    from memberships.models import Membership
    Membership.objects.create(user=decor["awa"], statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    decor["awa"].is_active_account = True
    decor["awa"].save()
    profil = decor["awa"].profil_roster
    html = client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).content.decode()
    assert "Réservé à la personne et à la gestion" not in html and "jamais visibles par un pourvoyeur" not in html
    assert 'data-dialog-open="dlg-inviter"' in html and 'id="dlg-inviter"' in html
    assert 'id="dlg-demande"' not in html  # déjà en relation : plus de demande à faire
    assert 'id="inviter"' not in html and 'id="demande-contact"' not in html
    assert "Audit eau" in html and "Historique de collaboration" in html  # mission terminée avec ce consultant
    candidature = MissionApplication.objects.create(mission=decor["a_donner"].mission, consultant=decor["awa"], statut="EN_ATTENTE")
    page = client.get(f"/portals/applications/{candidature.pk}/detail/").content.decode()
    assert "Historique de collaboration" in page and "Audit eau" in page


def test_document_d_appel_format_refuse_sans_erreur_500(client, decor):
    from django.core.files.uploadedfile import SimpleUploadedFile
    mission = decor["a_donner"].mission
    url = reverse("mission_add_document", args=[mission.pk])
    refuse = client.post(url, {"fichier": SimpleUploadedFile("photo.png", b"\x89PNG\r\n\x1a\n" + b"0" * 50, content_type="image/png")}, follow=True)
    assert refuse.status_code == 200 and "Format non autorisé" in refuse.content.decode()
    assert not mission.documents.exists()
    assert "Choisissez un fichier" in client.post(url, {}, follow=True).content.decode()


def test_messagerie_deux_volets_sans_conversation_fantome_et_suivant_non_lu(client, decor):
    from messagerie import services
    pourvoyeur = decor["a_donner"].pourvoyeur
    awa, oumar = decor["awa"], decor["oumar"]
    # Awa : conversation sans aucun message ; Oumar : un message non lu
    services.conversation_entre(pourvoyeur, awa, creer=True)
    conv = services.conversation_entre(pourvoyeur, oumar, creer=True)
    services.envoyer(conv, oumar, "Bonjour")
    etat = client.get(reverse("messagerie_api_etat"))
    noms = [c["nom"] for c in etat.json()["conversations"]]
    assert noms == [services.nom_affiche(oumar)] and "no-store" in etat["Cache-Control"]
    liste = client.get(reverse("messagerie_liste"))
    assert "Choisissez une conversation" in liste.content.decode() and "no-store" in liste["Cache-Control"]
    ouverte = client.get(reverse("messagerie_fil", args=[awa.pk])).content.decode()
    assert 'class="conv-list"' in ouverte and "Envoyer et passer au suivant non lu" in ouverte
    envoi = client.post(reverse("messagerie_fil", args=[awa.pk]), {"texte": "Salut", "suivant": "1"})
    assert envoi.status_code == 302 and envoi.url == reverse("messagerie_fil", args=[oumar.pk])


def test_menu_met_en_evidence_mes_mises_en_relation_et_non_trouver_un_consultant(client, decor):
    html = client.get(reverse("pourvoyeur_mises_en_relation")).content.decode()
    actif = [l for l in html.splitlines() if 'nav-item is-active' in l]
    assert len(actif) == 1 and "Mes mises en relation" in actif[0]


def test_resume_liste_limite_les_langues():
    from theme.templatetags.ds_forms import resume_liste
    assert resume_liste("Français (courant), Anglais (notions), Bambara, Arabe, Peul", 2) == "Français, Anglais +3"
    assert resume_liste("Français (courant)", 2) == "Français" and resume_liste("", 2) == ""
