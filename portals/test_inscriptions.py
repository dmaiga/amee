"""Inscriptions: contrôle anti-abus, confirmation par email, espace limité du candidat."""
import re
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import Tentative, User
from amee import antiabus as module_antiabus
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db

PDF = b"%PDF-1.4 piece"
MDP = "Choisi-par-moi-12345"

POURVOYEUR = {
    "user_type": "pourvoyeur", "nom_entreprise": "Entreprise SA",
    "secteur_activite_choix": "autre", "secteur_activite_autre": "Mines",
    "email_pro": "rh@gmail.com", "telephone_pro": "+22370000000", "nom_contact": "Awa Traoré",
}
CANDIDAT = {
    "user_type": "member", "first_name": "Moussa", "last_name": "Keita", "email": "moussa@yahoo.fr",
    "phone": "+22371000000", "accepte_donnees": "on", "accepte_reseau": "on",
}


def _lien(mail):
    return re.search(r"https?://[^/\s]+(/inscription/confirmer/[^\s]+)", mail.body).group(1)


def _inscrire_candidat(client, mailoutbox, antiabus, **extra):
    client.post("/inscription/?type=member", {**CANDIDAT, **antiabus, **extra})
    return _lien(mailoutbox[-1])


# ---------- Pourvoyeur d'emploi ----------

def test_pourvoyeur_gmail_valide_apres_confirmation_sans_le_bureau(client, mailoutbox, antiabus):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    user = User.objects.get(email="rh@gmail.com")
    assert not user.is_active

    lien = _lien(mailoutbox[0])
    page = client.get(lien)
    assert page.status_code == 200 and "Confirmer mon inscription" in page.content.decode()

    reponse = client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    assert reponse.status_code == 302 and "dashboard" in reponse.url or "pourvoyeur" in reponse.url
    user.refresh_from_db()
    profil = PourvoyeurProfile.objects.get(user=user)
    assert user.is_active and user.email_confirme_le and user.check_password(MDP)
    assert profil.statut_onboarding == "VALIDE" and profil.est_verifie
    assert "_auth_user_id" in client.session  # connecté d'emblée


def test_lien_a_usage_unique(client, mailoutbox, antiabus):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    lien = _lien(mailoutbox[0])
    client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    client.logout()
    reponse = client.get(lien, follow=True)
    assert "déjà confirmée" in reponse.content.decode()


def test_lien_invalide_ou_expire(client):
    reponse = client.get("/inscription/confirmer/pas-un-jeton/")
    assert reponse.status_code == 400
    assert "n&#x27;est plus valide" in reponse.content.decode() or "n'est plus valide" in reponse.content.decode()


def test_lien_expire_apres_sept_jours(client, mailoutbox, antiabus, monkeypatch):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    lien = _lien(mailoutbox[0])
    from amee import inscription

    monkeypatch.setattr(inscription, "VALIDITE", -1)
    assert client.get(lien).status_code == 400


def test_mot_de_passe_trop_court_refuse(client, mailoutbox, antiabus):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    lien = _lien(mailoutbox[0])
    reponse = client.post(lien, {"new_password1": "abc", "new_password2": "abc"})
    assert reponse.status_code == 200
    assert not User.objects.get(email="rh@gmail.com").is_active


# ---------- Candidat à l'adhésion ----------

def test_candidat_arrive_dans_l_espace_limite(client, mailoutbox, antiabus):
    lien = _inscrire_candidat(client, mailoutbox, antiabus)
    reponse = client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    assert reponse.status_code == 302 and reponse.url == reverse("adhesion_dossier")

    page = client.get(reverse("adhesion_dossier")).content.decode()
    assert "Éligibilité et pièces justificatives" in page and 'type="file"' in page
    # cet espace est son seul accès
    for url in ("espace/", "pourvoyeur/dashboard/"):
        assert client.get("/portals/" + url).status_code in (302, 403, 404)


def test_depot_du_dossier(client, mailoutbox, antiabus):
    lien = _inscrire_candidat(client, mailoutbox, antiabus)
    client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    user = User.objects.get(email="moussa@yahoo.fr")
    assert user.etape_inscription == "DOSSIER_A_COMPLETER"

    pdf = lambda nom: SimpleUploadedFile(nom, PDF, "application/pdf")
    reponse = client.post(reverse("adhesion_dossier"), {
        "eligibilite_option": "OPTION1", "diplome_niveau": "MASTER", "diplome_intitule": "Gestion de l'environnement",
        "annee_diplome": "2018", "cv_document": pdf("cv.pdf"), "diplome_document": pdf("diplome.pdf"),
    })
    assert reponse.status_code == 302
    user = User.objects.get(pk=user.pk)
    assert user.membership.statut == "EN_ATTENTE" and user.etape_inscription == "EN_ATTENTE"
    assert "en cours d&#x27;examen" in client.get(reverse("adhesion_dossier")).content.decode() or \
        "en cours d'examen" in client.get(reverse("adhesion_dossier")).content.decode()


def test_depot_du_dossier_refuse_un_faux_document(client, mailoutbox, antiabus):
    lien = _inscrire_candidat(client, mailoutbox, antiabus)
    client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    exe = SimpleUploadedFile("cv.pdf", b"MZ\x90 programme", "application/pdf")
    pdf = SimpleUploadedFile("diplome.pdf", PDF, "application/pdf")
    reponse = client.post(reverse("adhesion_dossier"), {
        "eligibilite_option": "OPTION1", "diplome_niveau": "MASTER", "diplome_intitule": "X",
        "annee_diplome": "2018", "cv_document": exe, "diplome_document": pdf,
    })
    assert reponse.status_code == 200 and "Format non autorisé" in reponse.content.decode()
    assert not Membership.objects.filter(user__email="moussa@yahoo.fr").exists()


def test_espace_candidat_reserve_aux_visiteurs(client):
    membre = User.objects.create_user(email="m@test.ml", password="x", role="MEMBER")
    client.force_login(membre)
    assert client.get(reverse("adhesion_dossier")).status_code == 302
    client.logout()
    assert client.get(reverse("adhesion_dossier")).status_code == 302  # anonyme -> connexion


def test_paiement_de_l_adhesion_respecte_le_mot_de_passe_du_candidat(
    client, mailoutbox, antiabus, django_capture_on_commit_callbacks
):
    from tresorerie.services import TresorerieService

    lien = _inscrire_candidat(client, mailoutbox, antiabus)
    client.post(lien, {"new_password1": MDP, "new_password2": MDP})
    candidat = User.objects.get(email="moussa@yahoo.fr")
    vider_la_file()
    mailoutbox.clear()

    with django_capture_on_commit_callbacks(execute=True):
        TresorerieService.enregistrer_paiement(
            user=None, data={"type_transaction": "ENTREE", "categorie": "ADHESION", "montant": 5000,
                             "email_payeur": candidat.email, "membre": candidat})
    candidat.refresh_from_db()
    assert candidat.check_password(MDP)  # pas écrasé
    assert candidat.role == "MEMBER" and candidat.id_membre_association
    vider_la_file()
    assert len(mailoutbox) == 1 and "/reset/" not in mailoutbox[0].body  # pas de lien de mot de passe


# ---------- Contrôle anti-abus ----------

def _ecarte(client, mailoutbox, donnees, url="/inscription/?type=pourvoyeur"):
    reponse = client.post(url, donnees, follow=True)
    html = reponse.content.decode()
    assert mailoutbox == []
    return html


def test_champ_piege_rempli_ecarte_sans_email_ni_compte(client, mailoutbox, antiabus):
    html = _ecarte(client, mailoutbox, {**POURVOYEUR, **antiabus, "site_web_url": "http://spam.example"})
    assert "Inscription enregistrée" in html  # même réponse qu'une inscription saine
    assert not User.objects.filter(email="rh@gmail.com").exists()


def test_jeton_absent_ecarte(client, mailoutbox):
    _ecarte(client, mailoutbox, POURVOYEUR)
    assert not User.objects.filter(email="rh@gmail.com").exists()


def test_jeton_falsifie_ecarte(client, mailoutbox):
    _ecarte(client, mailoutbox, {**POURVOYEUR, "antiabus_jeton": "n-importe-quoi"})
    assert not User.objects.filter(email="rh@gmail.com").exists()


def test_envoi_trop_rapide_ecarte(client, mailoutbox, antiabus, settings):
    settings.ANTIABUS_DELAI_MINIMAL = 3600
    _ecarte(client, mailoutbox, {**POURVOYEUR, **antiabus})
    assert not User.objects.filter(email="rh@gmail.com").exists()


def test_ecartee_ne_efface_pas_le_brouillon(client, mailoutbox):
    html = _ecarte(client, mailoutbox, POURVOYEUR)
    assert "data-clear-draft" not in html


def test_limite_par_adresse_ip(client, mailoutbox, settings):
    settings.ANTIABUS_MAX_PAR_IP_HEURE = 2
    for i in range(3):
        donnees = {**POURVOYEUR, "email_pro": f"rh{i}@gmail.com", "antiabus_jeton": module_antiabus.jeton_formulaire()}
        client.post("/inscription/?type=pourvoyeur", donnees)
    assert User.objects.filter(email__startswith="rh").count() == 2
    assert len(mailoutbox) == 2


def test_limite_par_email(client, mailoutbox, settings):
    settings.ANTIABUS_MAX_PAR_EMAIL_JOUR = 1
    Tentative.objects.create(kind="inscription", cle=module_antiabus.empreinte("rh@gmail.com"))
    _ecarte(client, mailoutbox, {**POURVOYEUR, "antiabus_jeton": module_antiabus.jeton_formulaire()})
    assert not User.objects.filter(email="rh@gmail.com").exists()


def test_ip_lue_derriere_proxy_de_confiance_seulement(rf, settings):
    requete = rf.get("/", HTTP_X_FORWARDED_FOR="203.0.113.9, 10.0.0.1", REMOTE_ADDR="10.0.0.1")
    assert module_antiabus.ip_client(requete) == "10.0.0.1"  # en-tête ignoré par défaut
    settings.ANTIABUS_PROXY_DE_CONFIANCE = True
    assert module_antiabus.ip_client(requete) == "203.0.113.9"


def test_aucune_donnee_en_clair_dans_le_journal(client, antiabus, mailoutbox):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    for ligne in Tentative.objects.all():
        assert "gmail" not in ligne.cle and "127.0.0.1" not in ligne.cle and len(ligne.cle) == 64


# ---------- Renvoi du lien ----------

def test_renvoi_du_lien_pour_un_compte_non_confirme(client, mailoutbox, antiabus):
    client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus})
    vider_la_file()
    mailoutbox.clear()
    reponse = client.post("/inscription/renvoyer/", {"email": "rh@gmail.com", **module_antiabus_champs()}, follow=True)
    assert len(mailoutbox) == 1 and "/inscription/confirmer/" in mailoutbox[0].body
    assert "Si une inscription" in reponse.content.decode()


def module_antiabus_champs():
    return {"antiabus_jeton": module_antiabus.jeton_formulaire()}


def test_renvoi_meme_reponse_pour_un_compte_inconnu_ou_confirme(client, mailoutbox):
    User.objects.create_user(email="actif@test.ml", password="x", role="POURVOYEUR")  # confirmé (migration/ancien compte)
    User.objects.filter(email="actif@test.ml").update(email_confirme_le=timezone.now())
    for email in ("actif@test.ml", "inconnu@test.ml"):
        reponse = client.post("/inscription/renvoyer/", {"email": email, **module_antiabus_champs()}, follow=True)
        assert "Si une inscription" in reponse.content.decode()
    assert mailoutbox == []


# ---------- Connexion ----------

def test_connexion_suit_le_parametre_next(client):
    User.objects.create_user(email="u@test.ml", password=MDP, role="POURVOYEUR")
    reponse = client.post("/login/", {"email": "u@test.ml", "password": MDP, "next": "/web/publications/"})
    assert reponse.status_code == 302 and reponse.url == "/web/publications/"


def test_connexion_refuse_une_redirection_externe(client):
    User.objects.create_user(email="u@test.ml", password=MDP, role="POURVOYEUR")
    reponse = client.post("/login/", {"email": "u@test.ml", "password": MDP, "next": "https://evil.example/"})
    assert reponse.status_code == 302 and "evil.example" not in reponse.url


def test_ancien_detail_roster_anonyme_retourne_a_l_accueil(client):
    reponse = client.get("/web/roster/1/")
    assert reponse.status_code == 302 and reponse.url == reverse("acceuil")


def test_echecs_de_connexion_repetes_bloquent_temporairement(client, settings):
    settings.ANTIABUS_MAX_ECHECS_CONNEXION = 3
    User.objects.create_user(email="cible@test.ml", password=MDP, role="POURVOYEUR")
    for _ in range(3):
        assert client.post("/login/", {"email": "cible@test.ml", "password": "faux"}).status_code == 200
    bloque = client.post("/login/", {"email": "cible@test.ml", "password": MDP})  # même le bon mot de passe
    assert bloque.status_code == 429
    assert "_auth_user_id" not in client.session


# ---------- Purge ----------

def test_purge_des_inscriptions_abandonnees(db):
    import io

    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.core.management import call_command
    from PIL import Image

    from amee.storage import private_storage

    ancien = timezone.now() - timedelta(days=30)
    neuf = User.objects.create_user(email="neuf@test.ml", password="x", role="VISITEUR")
    vieux = User.objects.create_user(email="vieux@test.ml", password="x", role="VISITEUR")

    tampon = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(tampon, "JPEG")
    vieux.photo = SimpleUploadedFile("vieux.jpg", tampon.getvalue(), "image/jpeg")
    vieux.save()
    nom_photo, nom_miniature = vieux.photo.name, vieux.photo_miniature.name
    assert private_storage().exists(nom_photo)

    User.objects.filter(pk=neuf.pk).update(email_confirme_le=None)
    User.objects.filter(pk=vieux.pk).update(email_confirme_le=None, date_joined=ancien)
    confirme = User.objects.create_user(email="confirme@test.ml", password="x", role="VISITEUR")
    User.objects.filter(pk=confirme.pk).update(email_confirme_le=ancien, date_joined=ancien)
    avec_dossier = User.objects.create_user(email="dossier@test.ml", password="x", role="VISITEUR")
    User.objects.filter(pk=avec_dossier.pk).update(email_confirme_le=None, date_joined=ancien)
    Membership.objects.create(user=avec_dossier)
    Tentative.objects.create(kind="inscription", cle="a" * 64)
    Tentative.objects.filter().update(cree_le=ancien)

    call_command("purger_inscriptions", "--dry-run")
    assert User.objects.filter(email="vieux@test.ml").exists() and Tentative.objects.exists()

    call_command("purger_inscriptions")
    restants = set(User.objects.values_list("email", flat=True))
    assert "vieux@test.ml" not in restants  # jamais confirmé depuis plus de 7 jours
    assert {"neuf@test.ml", "confirme@test.ml", "dossier@test.ml"} <= restants
    assert not Tentative.objects.exists()
    # la photo du compte supprimé ne doit pas rester orpheline sur le disque
    assert not private_storage().exists(nom_photo) and not private_storage().exists(nom_miniature)

    call_command("purger_inscriptions", "--jours-dossier", "10")  # confirmé, sans dossier, ancien
    assert not User.objects.filter(email="confirme@test.ml").exists()
    assert User.objects.filter(email="dossier@test.ml").exists()


# ---------- Bureau: suspension ----------

def test_bureau_suspend_et_reactive_un_pourvoyeur(client):
    bureau = User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")
    user = User.objects.create_user(email="rh@test.ml", password=MDP, role="POURVOYEUR")
    profil = PourvoyeurProfile.objects.create(
        user=user, email_pro="rh@test.ml", nom_entreprise="E", secteur_activite="x", nom_contact="A",
        est_verifie=True, statut_onboarding="VALIDE")
    client.force_login(bureau)

    client.post(reverse("suspendre_pourvoyeur", args=[profil.pk]), {"action": "suspendre"})
    user.refresh_from_db(); profil.refresh_from_db()
    assert not user.is_active and profil.statut_onboarding == "SUSPENDU"
    client.logout()
    assert client.post("/login/", {"email": "rh@test.ml", "password": MDP}).status_code == 200  # refusé

    client.force_login(bureau)
    client.post(reverse("suspendre_pourvoyeur", args=[profil.pk]), {"action": "reactiver"})
    user.refresh_from_db()
    assert user.is_active


def test_suspension_reservee_au_bureau(client):
    autre = User.objects.create_user(email="c@test.ml", password="x", role="POURVOYEUR")
    client.force_login(autre)
    assert client.post(reverse("suspendre_pourvoyeur", args=[1]), {"action": "suspendre"}).status_code == 403


# ---------- Réinitialisation du mot de passe: limites ----------

def test_reinitialisation_normale_envoie_un_email(client, mailoutbox):
    User.objects.create_user(email="u@test.ml", password=MDP, role="POURVOYEUR")
    reponse = client.post("/password-reset/", {"email": "u@test.ml"})
    assert reponse.status_code == 302 and len(mailoutbox) == 1


def test_reinitialisation_limitee_par_email_avec_la_meme_reponse(client, mailoutbox, settings):
    settings.ANTIABUS_MAX_PAR_EMAIL_JOUR = 2
    User.objects.create_user(email="u@test.ml", password=MDP, role="POURVOYEUR")
    reponses = [client.post("/password-reset/", {"email": "u@test.ml"}) for _ in range(5)]
    assert len(mailoutbox) == 2  # les suivantes n'envoient rien...
    assert {r.status_code for r in reponses} == {302} and {r.url for r in reponses} == {"/password-reset/done/"}  # ...sans le dire


def test_reinitialisation_limitee_par_adresse_ip(client, mailoutbox, settings):
    settings.ANTIABUS_MAX_PAR_IP_HEURE = 1  # soit 2 demandes par heure et par adresse
    for i in range(4):
        User.objects.create_user(email=f"u{i}@test.ml", password=MDP, role="POURVOYEUR")
        client.post("/password-reset/", {"email": f"u{i}@test.ml"})
    assert len(mailoutbox) == 2


def test_email_deja_inscrit_meme_reponse_et_aucun_nouveau_compte(client, mailoutbox, antiabus):
    User.objects.create_user(email="rh@gmail.com", password=MDP, role="POURVOYEUR")
    reponse = client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus}, follow=True)
    html = reponse.content.decode()
    assert "Inscription enregistrée" in html and "existe déjà" not in html
    assert User.objects.filter(email="rh@gmail.com").count() == 1
    assert len(mailoutbox) == 1 and "existe déjà" in mailoutbox[0].subject
    assert "/inscription/confirmer/" not in mailoutbox[0].body


def test_pourvoyeur_deja_profile_meme_reponse(client, mailoutbox, antiabus):
    """Email déjà porté par un PourvoyeurProfile (pas seulement un User nu): pas de fuite non plus.

    Avant correction, l'unicité automatique de Django sur PourvoyeurProfile.email_pro faisait
    échouer le ModelForm avec un message "existe déjà" avant même que la vue ne gère le cas.
    """
    from portals.models import PourvoyeurProfile

    titulaire = User.objects.create_user(email="rh@gmail.com", password=MDP, role="POURVOYEUR")
    PourvoyeurProfile.objects.create(
        user=titulaire, nom_entreprise="Ancienne entreprise", secteur_activite="Mines",
        email_pro="rh@gmail.com", telephone_pro="+22370000000", nom_contact="Awa Traoré",
        est_verifie=True,
    )
    reponse = client.post("/inscription/?type=pourvoyeur", {**POURVOYEUR, **antiabus}, follow=True)
    html = reponse.content.decode()
    assert "Inscription enregistrée" in html and "existe déjà" not in html
    assert PourvoyeurProfile.objects.filter(email_pro="rh@gmail.com").count() == 1
    assert len(mailoutbox) == 1 and "existe déjà" in mailoutbox[0].subject


def test_candidat_email_deja_inscrit_meme_reponse(client, mailoutbox, antiabus):
    User.objects.create_user(email="moussa@yahoo.fr", password=MDP, role="MEMBER")
    html = client.post("/inscription/?type=member", {**CANDIDAT, **antiabus}, follow=True).content.decode()
    assert "Inscription enregistrée" in html and "existe déjà" not in html
    assert User.objects.filter(email="moussa@yahoo.fr").count() == 1
