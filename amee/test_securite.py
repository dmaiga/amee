"""Droits d'accès au backoffice, contrôle des fichiers téléversés et fichiers privés."""
import io
import logging
import zipfile

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from accounts.models import User
from amee import uploads
from memberships.models import Membership

PDF = b"%PDF-1.4 contenu de test"


def _user(email, role, **extra):
    return User.objects.create_user(email=email, password="mdp-de-test-123", role=role, **extra)


@pytest.fixture
def roles(db):
    return {r: _user(f"{r.lower()}@test.ml", r) for r in ("SUPERADMIN", "BUREAU", "COMPTA", "POURVOYEUR", "MEMBER")}


def _connecte(client, user):
    client.force_login(user)
    return client


# ---------- Backoffice: matrice des rôles ----------

URLS_BUREAU = ["bo_roster", "pourvoyeurs_list", "bo_missions", "bo_incidents", "bo_cms_dashboard",
               "mandat_list", "boardrole_list", "gallery_list", "bo_organisations_list"]
URLS_TRESORERIE = ["bo_enrolement_dashboard", "bo_transactions", "bo_depense"]
URLS_MEMBRES = ["bo_membres", "bo_dashboard"]


@pytest.mark.parametrize("nom", URLS_BUREAU + URLS_TRESORERIE + URLS_MEMBRES)
def test_backoffice_anonyme_est_renvoye_vers_la_connexion(client, db, nom):
    reponse = client.get(reverse(nom))
    assert reponse.status_code == 302
    assert reponse.url.startswith("/login/")


@pytest.mark.parametrize("nom", URLS_BUREAU + URLS_TRESORERIE + URLS_MEMBRES)
@pytest.mark.parametrize("role", ["POURVOYEUR", "MEMBER"])
def test_backoffice_interdit_aux_clients_et_membres(client, roles, nom, role):
    assert _connecte(client, roles[role]).get(reverse(nom)).status_code == 403


@pytest.mark.parametrize("nom", URLS_BUREAU)
def test_compta_accede_aux_ecrans_du_bureau(client, roles, nom):
    assert _connecte(client, roles["COMPTA"]).get(reverse(nom)).status_code == 200


@pytest.mark.parametrize("nom", URLS_TRESORERIE)
def test_bureau_n_accede_pas_a_la_tresorerie(client, roles, nom):
    assert _connecte(client, roles["BUREAU"]).get(reverse(nom)).status_code == 403


@pytest.mark.parametrize("role,noms", [
    ("BUREAU", URLS_BUREAU + URLS_MEMBRES),
    ("COMPTA", URLS_BUREAU + URLS_TRESORERIE + URLS_MEMBRES),
    ("SUPERADMIN", URLS_BUREAU + URLS_TRESORERIE + URLS_MEMBRES),
])
def test_roles_autorises(client, roles, role, noms):
    _connecte(client, roles[role])
    for nom in noms:
        assert client.get(reverse(nom)).status_code == 200, nom


def test_creation_anonyme_de_mandat_impossible(client, db):
    from cms.models import Mandat

    reponse = client.post(reverse("mandat_create"), {"nom": "X"})
    assert reponse.status_code == 302 and reponse.url.startswith("/login/")
    assert Mandat.objects.count() == 0


def test_decision_roster_refusee_a_un_pourvoyeur(client, roles):
    reponse = _connecte(client, roles["POURVOYEUR"]).post(reverse("bo_roster_decision", args=[1]), {"action": "valider"})
    assert reponse.status_code == 403


def test_compte_desactive_perd_l_acces(client, roles):
    bureau = roles["BUREAU"]
    bureau.is_active_account = False
    bureau.save()
    assert _connecte(client, bureau).get(reverse("bo_roster")).status_code == 403


# ---------- Fichiers téléversés ----------

def _docx():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("word/document.xml", "<w/>")
    return out.getvalue()


def _jpeg(taille=(3000, 2000), exif=False):
    out = io.BytesIO()
    img = Image.new("RGB", taille, "white")
    kwargs = {}
    if exif:
        e = Image.Exif()
        e[0x010F] = "AppareilTest"  # fabricant
        e[0x0112] = 6  # rotation
        kwargs["exif"] = e
    img.save(out, "JPEG", **kwargs)
    return out.getvalue()


def test_faux_pdf_est_refuse():
    with pytest.raises(ValidationError):
        uploads.validate_upload(SimpleUploadedFile("cv.pdf", b"MZ\x90 programme"), uploads.DOCUMENT)


def test_extension_qui_ment_est_refusee():
    with pytest.raises(ValidationError, match="extension"):
        uploads.validate_upload(SimpleUploadedFile("cv.docx", PDF), uploads.DOCUMENT)


def test_formats_valides_acceptes():
    assert uploads.validate_upload(SimpleUploadedFile("a.pdf", PDF), uploads.DOCUMENT) == "pdf"
    assert uploads.validate_upload(SimpleUploadedFile("a.docx", _docx()), uploads.DOCUMENT) == "docx"
    assert uploads.validate_upload(SimpleUploadedFile("a.jpg", _jpeg((10, 10))), uploads.IMAGE) == "jpeg"


def test_image_refusee_pour_un_profil_document():
    with pytest.raises(ValidationError):
        uploads.validate_upload(SimpleUploadedFile("a.jpg", _jpeg((10, 10))), uploads.DOCUMENT)


def test_fichier_trop_gros_refuse(monkeypatch):
    monkeypatch.setattr(uploads, "MAX_UPLOAD_BYTES", 5)
    with pytest.raises(ValidationError, match="dépasse"):
        uploads.validate_upload(SimpleUploadedFile("a.pdf", PDF), uploads.DOCUMENT)


def test_image_redimensionnee_et_nettoyee(db, settings):
    user = _user("photo@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("IMG_001 mon visage.JPG", _jpeg(exif=True), "image/jpeg")
    user.save()
    user.refresh_from_db()

    assert "IMG_001" not in user.photo.name  # nom d'origine non conservé
    with Image.open(user.photo.path) as img:
        assert max(img.size) <= 800  # photo de profil: 800 px maximum
        assert not img.getexif()  # métadonnées retirées
    assert user.photo.size < len(_jpeg(exif=True))


def test_image_publique_limitee_a_1600_px(db, settings):
    from cms.models import Article

    article = Article.objects.create(titre="T", contenu="c", image=SimpleUploadedFile("a.jpg", _jpeg(), "image/jpeg"))
    with Image.open(article.image.path) as img:
        assert max(img.size) == 1600
    assert str(settings.MEDIA_ROOT) in article.image.path  # image publique: dans media/


def test_miniature_d_avatar_generee_et_limitee(db):
    from amee import uploads

    user = _user("photo-mini@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("moi.jpg", _jpeg(), "image/jpeg")
    user.save()
    user.refresh_from_db()

    assert user.photo_miniature
    with Image.open(user.photo_miniature.path) as img:
        assert max(img.size) == uploads.MINIATURE_MAX_SIDE


def test_miniature_d_avatar_regeneree_seulement_si_photo_changee(db, monkeypatch):
    from amee import uploads

    appels = []
    original = uploads.generer_miniature

    def espion(upload, max_side=uploads.MINIATURE_MAX_SIDE):
        appels.append(1)
        return original(upload, max_side=max_side)

    monkeypatch.setattr(uploads, "generer_miniature", espion)

    user = _user("photo-regen@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("moi.jpg", _jpeg(), "image/jpeg")
    user.save()
    assert len(appels) == 1

    user.first_name = "Autre"
    user.save()
    assert len(appels) == 1  # pas de nouvel appel: la photo n'a pas changé

    user.photo = SimpleUploadedFile("moi2.jpg", _jpeg(taille=(500, 500)), "image/jpeg")
    user.save()
    assert len(appels) == 2


def test_commande_generer_miniatures_avatars(db):
    from django.core.management import call_command

    from amee.storage import private_storage

    user = _user("sans-miniature@test.ml", "MEMBER")
    User.objects.filter(pk=user.pk).update(photo="avatars/members/deja-la.jpg")
    private_storage().save("avatars/members/deja-la.jpg", io.BytesIO(_jpeg()))
    user.refresh_from_db()
    assert user.photo and not user.photo_miniature

    call_command("generer_miniatures_avatars")
    user.refresh_from_db()
    assert user.photo_miniature

    ancienne_miniature = user.photo_miniature.name
    call_command("generer_miniatures_avatars")  # idempotente sans --force
    user.refresh_from_db()
    assert user.photo_miniature.name == ancienne_miniature

    call_command("generer_miniatures_avatars", "--force")
    user.refresh_from_db()
    assert user.photo_miniature.name != ancienne_miniature


def test_miniature_d_avatar_reste_privee(client, db):
    user = _user("photo-mini-privee@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("moi.jpg", _jpeg(), "image/jpeg")
    user.save()
    user.refresh_from_db()

    assert user.photo_miniature
    url = f"/fichiers/{user.photo_miniature.name}"
    assert client.get(url).status_code == 302 and client.get(url).url.startswith("/login/")

    autre = _user("autre-mini@test.ml", "MEMBER")
    assert _connecte(client, autre).get(url).status_code == 403
    assert _connecte(client, user).get(url).status_code == 200


def test_suppression_compte_efface_aussi_la_photo_du_disque(db):
    from amee.storage import private_storage

    user = _user("a-supprimer@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("moi.jpg", _jpeg(), "image/jpeg")
    user.save()
    user.refresh_from_db()

    storage = private_storage()
    nom_photo, nom_miniature = user.photo.name, user.photo_miniature.name
    assert storage.exists(nom_photo) and storage.exists(nom_miniature)

    user.delete()

    assert not storage.exists(nom_photo)
    assert not storage.exists(nom_miniature)


# ---------- Fichiers privés ----------

@pytest.fixture
def adherent(roles):
    user = _user("expert@test.ml", "MEMBER")
    membership = Membership.objects.create(
        user=user,
        cv_document=SimpleUploadedFile("Mon CV.pdf", PDF, "application/pdf"),
        diplome_document=SimpleUploadedFile("diplome.pdf", PDF, "application/pdf"),
    )
    return user, membership


def test_fichiers_prives_ecrits_hors_de_media(adherent, settings):
    _, membership = adherent
    assert str(settings.PRIVATE_MEDIA_ROOT) in membership.cv_document.path
    assert str(settings.MEDIA_ROOT) not in membership.cv_document.path
    assert "Mon CV" not in membership.cv_document.name
    assert membership.cv_document.url.startswith("/fichiers/adhesion/cv/")


def test_cv_inaccessible_en_anonyme(client, adherent):
    reponse = client.get(adherent[1].cv_document.url)
    assert reponse.status_code == 302 and reponse.url.startswith("/login/")


def test_cv_inaccessible_a_un_autre_utilisateur(client, adherent, roles):
    url = adherent[1].cv_document.url
    for role in ("POURVOYEUR", "MEMBER"):
        assert _connecte(client, roles[role]).get(url).status_code == 403


def test_cv_accessible_au_proprietaire_et_au_staff(client, adherent, roles):
    url = adherent[1].cv_document.url
    for user in (adherent[0], roles["BUREAU"], roles["COMPTA"], roles["SUPERADMIN"]):
        reponse = _connecte(client, user).get(url)
        assert reponse.status_code == 200
        assert b"".join(reponse.streaming_content) == PDF
        assert reponse["Cache-Control"] == "private, no-store"
        assert reponse["X-Content-Type-Options"] == "nosniff"


def test_chemin_hors_registre_ou_inconnu_introuvable(client, roles):
    _connecte(client, roles["SUPERADMIN"])
    assert client.get("/fichiers/../../etc/passwd").status_code == 404
    assert client.get("/fichiers/adhesion/cv/inexistant.pdf").status_code == 404
    assert client.get("/fichiers/autre/dossier/x.pdf").status_code == 404


def test_document_mission_interdit_aux_autres_membres(client, roles, db):
    from datetime import timedelta

    from django.utils import timezone
    from interactions.models import ContactRequest
    from missions.models import Mission, MissionDocument

    membre = roles["MEMBER"]
    Membership.objects.create(
        user=membre, eligibilite_option="OPTION1", statut="VALIDE",
        date_expiration=timezone.now().date() + timedelta(days=30),
    )
    mission = Mission.objects.create(pourvoyeur=roles["POURVOYEUR"], titre="Mission privée", description="x", domaine="x")
    document = MissionDocument.objects.create(
        mission=mission, type_document="TOR", nom="Document",
        fichier=SimpleUploadedFile("mission.pdf", PDF, "application/pdf"),
    )
    url = document.fichier.url

    assert client.get(url).status_code == 302
    assert _connecte(client, membre).get(url).status_code == 403
    assert _connecte(client, roles["POURVOYEUR"]).get(url).status_code == 200

    ContactRequest.objects.create(
        mission=mission, pourvoyeur=roles["POURVOYEUR"], consultant=membre, initie_par="POURVOYEUR",
    )
    assert _connecte(client, membre).get(url).status_code == 200


def test_cv_public_visible_par_un_pourvoyeur_apres_acceptation_seulement(client, adherent, roles):
    from interactions.services import accorder_acces
    from roster.models import ConsultantProfile

    profil = ConsultantProfile.objects.create(
        user=adherent[0],
        cv_public=SimpleUploadedFile("pub.pdf", PDF, "application/pdf"),
        cv_document=SimpleUploadedFile("eval.pdf", PDF, "application/pdf"),
    )
    _connecte(client, roles["POURVOYEUR"])
    assert client.get(profil.cv_public.url).status_code == 403  # pas de demande acceptée

    accorder_acces(roles["POURVOYEUR"], adherent[0])
    assert client.get(profil.cv_public.url).status_code == 200
    assert client.get(profil.cv_document.url).status_code == 403  # le CV d'évaluation reste interne


def test_photo_privee_sauf_membre_du_bureau_en_mandat(client, roles, db):
    from unittest import mock

    user = _user("avatar@test.ml", "MEMBER")
    user.photo = SimpleUploadedFile("a.jpg", _jpeg((50, 50)), "image/jpeg")
    user.save()
    url = user.photo.url

    reponse = client.get(url)
    assert reponse.status_code == 302 and reponse.url.startswith("/login/")
    assert _connecte(client, roles["POURVOYEUR"]).get(url).status_code == 403  # un autre compte ne la voit pas
    assert _connecte(client, user).get(url).status_code == 200  # le propriétaire oui

    client.logout()
    with mock.patch.object(User, "est_membre_bureau_actif", True):
        assert client.get(url).status_code == 200


def test_ressource_reservee_aux_membres(client, roles, db):
    from cms.models import Resource

    reservee = Resource.objects.create(
        titre="R", fichier=SimpleUploadedFile("r.pdf", PDF, "application/pdf"),
        categorie=Resource._meta.get_field("categorie").choices[0][0], reserve_aux_membres=True)
    libre = Resource.objects.create(
        titre="L", fichier=SimpleUploadedFile("l.pdf", PDF, "application/pdf"),
        categorie=Resource._meta.get_field("categorie").choices[0][0], reserve_aux_membres=False)

    assert client.get(libre.fichier.url).status_code == 200
    assert client.get(reservee.fichier.url).status_code == 302
    assert _connecte(client, roles["POURVOYEUR"]).get(reservee.fichier.url).status_code == 403
    assert _connecte(client, roles["BUREAU"]).get(reservee.fichier.url).status_code == 200


# ---------- Emails d'accès ----------

def test_validation_pourvoyeur_envoie_un_lien_et_pas_de_mot_de_passe(client, roles, mailoutbox):
    from portals.models import PourvoyeurProfile

    user = _user("client2@test.ml", "POURVOYEUR", is_active=False)
    profil = PourvoyeurProfile.objects.create(
        user=user, email_pro="client2@test.ml", nom_entreprise="ACME", secteur_activite="x",
        nom_contact="Awa", telephone_pro="1", est_verifie=False, statut_onboarding="EN_ATTENTE")

    _connecte(client, roles["BUREAU"]).get(reverse("valider_pourvoyeur", args=[profil.pk]))

    assert len(mailoutbox) == 1
    corps = mailoutbox[0].body
    assert "/reset/" in corps and "Mot de passe :" not in corps
    user.refresh_from_db()
    assert user.is_active and not user.check_password("changeMe")


def test_echec_d_envoi_journalise_et_signale(client, roles, monkeypatch, caplog):
    from portals.models import PourvoyeurProfile

    def panne(*args, **kwargs):
        raise OSError("SMTP indisponible")

    monkeypatch.setattr("amee.mailing.send_mail", panne)
    user = _user("client3@test.ml", "POURVOYEUR", is_active=False)
    profil = PourvoyeurProfile.objects.create(
        user=user, email_pro="client3@test.ml", nom_entreprise="ACME", secteur_activite="x",
        nom_contact="Awa", telephone_pro="1", est_verifie=False, statut_onboarding="EN_ATTENTE")

    with caplog.at_level(logging.ERROR, logger="amee"):
        reponse = _connecte(client, roles["BUREAU"]).get(reverse("valider_pourvoyeur", args=[profil.pk]), follow=True)

    assert "client3@test.ml" in caplog.text
    assert any("n'a pas pu être envoyé" in str(m) for m in reponse.context["messages"])


def test_inscription_pourvoyeur_ne_transmet_pas_de_mot_de_passe(client, db, mailoutbox, antiabus):
    reponse = client.post("/inscription/?type=pourvoyeur", {
        "user_type": "pourvoyeur", "nom_entreprise": "Entreprise SA",
        "secteur_activite_choix": "autre", "secteur_activite_autre": "Mines",
        "email_pro": "contact@entreprise-sa.ml", "telephone_pro": "+22370000000",
        "nom_contact": "Awa Traoré", "fonction_contact": "DRH", **antiabus,
    })
    assert reponse.status_code == 302
    assert len(mailoutbox) == 1
    assert "/inscription/confirmer/" in mailoutbox[0].body and "Mot de passe :" not in mailoutbox[0].body


# ---------- Phase 2: transactions, validation roster, bugs ----------

def _transaction(categorie, **extra):
    from datetime import date

    from tresorerie.models import Transaction

    return Transaction.objects.create(
        type_transaction="ENTREE", categorie=categorie, montant=5000,
        date_transaction=date.today(), statut="BROUILLON", **extra)


def test_valider_transaction_est_idempotent(db):
    from tresorerie.services import appliquer_transaction, valider_transaction

    adhesion = _transaction("ADHESION", email_payeur="nouveau@test.ml")
    assert valider_transaction(adhesion) is True
    membre = adhesion.membre
    assert membre.role == "MEMBER" and membre.id_membre_association

    cotisation = _transaction("COTISATION", membre=membre)
    valider_transaction(cotisation)
    membre.membership.refresh_from_db()
    expiration = membre.membership.date_expiration

    # rejouer ne prolonge pas une seconde fois
    assert appliquer_transaction(cotisation) is False
    membre.membership.refresh_from_db()
    assert membre.membership.date_expiration == expiration


def test_appliquer_refuse_un_brouillon(db):
    from tresorerie.services import appliquer_transaction

    with pytest.raises(ValueError):
        appliquer_transaction(_transaction("ADHESION", email_payeur="x@test.ml"))


@pytest.fixture
def admin_django(db):
    return User.objects.create_superuser(email="root@test.ml", password="mdp-de-test-123")


def test_valider_depuis_l_admin_applique_les_effets(client, admin_django, db):
    adhesion = _transaction("ADHESION", email_payeur="admin-flow@test.ml")
    client.force_login(admin_django)
    reponse = client.post(
        reverse("admin:tresorerie_transaction_changelist"),
        {"action": "valider_transactions", "_selected_action": [adhesion.pk]},
    )
    assert reponse.status_code == 302
    adhesion.refresh_from_db()
    assert adhesion.statut == "VALIDEE" and adhesion.appliquee_le
    assert User.objects.get(email="admin-flow@test.ml").id_membre_association


def test_enregistrement_direct_dans_l_admin_est_bloque(client, admin_django, db):
    """La création directe d'une transaction en admin est désactivée (phase 2): seul le
    service qui crée une opération idempotente peut en produire une."""
    from tresorerie.models import Transaction

    client.force_login(admin_django)
    reponse = client.post(reverse("admin:tresorerie_transaction_add"), {
        "statut": "VALIDEE", "type_transaction": "ENTREE", "categorie": "ADHESION", "montant": "5000",
        "description": "", "date_transaction": "2026-11-02", "email_payeur": "direct@test.ml",
    })
    assert reponse.status_code == 403
    assert not Transaction.objects.filter(email_payeur="direct@test.ml").exists()


def test_annuler_dans_l_admin_ne_touche_pas_une_transaction_validee(client, admin_django, db):
    from tresorerie.services import valider_transaction

    validee = _transaction("ADHESION", email_payeur="gardee@test.ml")
    valider_transaction(validee)
    client.force_login(admin_django)
    client.post(reverse("admin:tresorerie_transaction_changelist"),
                {"action": "annuler_transactions", "_selected_action": [validee.pk]})
    validee.refresh_from_db()
    assert validee.statut == "VALIDEE"


def _candidat(email="candidat@test.ml"):
    from roster.models import ConsultantProfile

    user = _user(email, "VISITEUR")
    Membership.objects.create(user=user)
    return ConsultantProfile.objects.create(user=user, statut="SOUMIS", eligibilite_decision="ELIGIBLE_OPTION1")


def test_validation_roster_refusee_sans_paiement(db, roles):
    profil = _candidat()
    with pytest.raises(ValidationError) as erreur:
        profil.valider(validateur=roles["BUREAU"])
    assert len(erreur.value.messages) == 2
    profil.refresh_from_db()
    assert profil.statut == "SOUMIS"


def test_validation_roster_refusee_si_cotisation_manquante(db, roles):
    from tresorerie.services import valider_transaction

    profil = _candidat("adhesion-seule@test.ml")
    valider_transaction(_transaction("ADHESION", membre=profil.user, email_payeur=profil.user.email))
    with pytest.raises(ValidationError, match="cotisation"):
        profil.valider(validateur=roles["BUREAU"])


def test_validation_roster_acceptee_apres_paiement(db, roles):
    from tresorerie.services import valider_transaction

    profil = _candidat("paye@test.ml")
    valider_transaction(_transaction("ADHESION", membre=profil.user, email_payeur=profil.user.email))
    valider_transaction(_transaction("COTISATION", membre=profil.user))
    profil.user.refresh_from_db()
    profil.valider(validateur=roles["BUREAU"])
    profil.refresh_from_db()
    assert profil.statut == "VALIDE"


def test_decision_roster_affiche_le_blocage(client, db, roles):
    profil = _candidat("bloque@test.ml")
    client.force_login(roles["BUREAU"])
    reponse = client.post(reverse("bo_roster_decision", args=[profil.pk]), {"action": "valider"}, follow=True)
    profil.refresh_from_db()
    assert profil.statut == "SOUMIS"
    assert any("trésorerie" in str(m) or "cotisation" in str(m) for m in reponse.context["messages"])
    assert "Validation impossible" in reponse.content.decode()


def test_filtre_localisation_des_experts_ne_plante_plus(client, db, roles, membre_actif):
    from roster.models import ConsultantProfile

    ConsultantProfile.objects.create(user=membre_actif, statut="VALIDE", experience_geographique="Kayes, Sikasso")
    client.force_login(roles["POURVOYEUR"])

    trouve = client.get(reverse("pourvoyeur_experts"), {"localisation": "kayes"})
    assert trouve.status_code == 200
    assert membre_actif.profil_roster in list(trouve.context["object_list"])

    absent = client.get(reverse("pourvoyeur_experts"), {"localisation": "Tombouctou"})
    assert absent.status_code == 200 and not list(absent.context["object_list"])


def test_page_mon_adhesion_affiche_actif_pour_un_membre_a_jour(client, membre_actif):
    client.force_login(membre_actif)
    reponse = client.get(reverse("membership_detail"))
    assert reponse.status_code == 200
    assert reponse.context["statut"] == "ACTIF"


# ---------- Commandes: identifiants membres et seeds ----------

def test_corriger_ids_membres(db, mailoutbox):
    from datetime import date

    from django.core.management import call_command

    from tresorerie.models import Transaction

    def membre_paye(email, annee):
        user = _user(email, "MEMBER")
        Transaction.objects.create(
            type_transaction="ENTREE", categorie="ADHESION", montant=5000, membre=user,
            email_payeur=email, date_transaction=date(annee, 3, 1), statut="VALIDEE")
        return user

    ancien = membre_paye("ancien@test.ml", 2025)
    recent_a = membre_paye("recent-a@test.ml", 2026)
    recent_b = membre_paye("recent-b@test.ml", 2026)
    deja = membre_paye("deja@test.ml", 2026)
    deja.id_membre_association = "MEM-2026-007"
    deja.save()
    candidat = _user("candidat@test.ml", "VISITEUR")
    Membership.objects.create(user=candidat, statut="EN_ATTENTE")

    call_command("corriger_ids_membres", "--dry-run")
    ancien.refresh_from_db()
    assert ancien.id_membre_association is None

    call_command("corriger_ids_membres")
    for u in (ancien, recent_a, recent_b, deja, candidat):
        u.refresh_from_db()
    assert ancien.id_membre_association == "MEM-2025-001"
    assert recent_a.id_membre_association == "MEM-2026-008"  # après le 007 existant
    assert recent_b.id_membre_association == "MEM-2026-009"
    assert deja.id_membre_association == "MEM-2026-007"
    assert candidat.id_membre_association is None
    assert mailoutbox == []

    call_command("corriger_ids_membres")  # idempotent
    ancien.refresh_from_db()
    assert ancien.id_membre_association == "MEM-2025-001"


def test_seed_membres_cree_avec_mot_de_passe_sans_email(db, mailoutbox):
    from django.core.management import call_command

    from backoffice.management.commands.seed_members_be import MEMBRES

    User.objects.create_superuser(email="root-seed@test.ml", password="mdp-de-test-123")
    call_command("seed_members_be", "--password", "Defaut-123", "--confirmer-production")

    assert mailoutbox == []
    assert User.objects.filter(role="CONSULTANT").count() == len(MEMBRES)
    user = User.objects.get(email="sm.diakite@amee.com")
    assert user.check_password("Defaut-123")
    assert user.id_membre_association and user.membership.est_membre_actif
    assert user.profil_roster.statut == "VALIDE"

    # relance: idempotente, même avec un autre mot de passe
    call_command("seed_members_be", "--password", "Autre-456")
    assert User.objects.filter(role="CONSULTANT").count() == len(MEMBRES)
    user.refresh_from_db()
    assert user.check_password("Defaut-123")
    assert user.transactions.filter(categorie="ADHESION").count() == 1


def test_seed_membres_sans_mot_de_passe_refuse_de_creer(db, mailoutbox):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    with pytest.raises(CommandError, match="--password"):
        call_command("seed_members_be")
    assert not User.objects.filter(email__endswith="@amee.com").exists()
    assert mailoutbox == []


def test_seed_membres_comptes_existants_seul_l_identifiant_est_complete(db, mailoutbox):
    from django.core.management import call_command

    from backoffice.management.commands.seed_members_be import MEMBRES

    for _, email in MEMBRES:
        User.objects.create_user(email=email, password="Mdp-existant-1", role="MEMBER")
    avec_id = User.objects.get(email=MEMBRES[0][1])
    avec_id.id_membre_association = "MEM-2024-001"
    avec_id.save()

    call_command("seed_members_be")  # aucun --password nécessaire: rien à créer

    assert mailoutbox == []
    for _, email in MEMBRES:
        user = User.objects.get(email=email)
        assert user.id_membre_association
        assert user.check_password("Mdp-existant-1")  # mot de passe inchangé
        assert user.role == "MEMBER"  # rien d'autre n'est modifié
        assert not user.transactions.exists()
    assert User.objects.get(email=MEMBRES[0][1]).id_membre_association == "MEM-2024-001"
    assert len({u.id_membre_association for u in User.objects.filter(email__in=[e for _, e in MEMBRES])}) == len(MEMBRES)


def test_seed_membres_mixte_exige_le_mot_de_passe_pour_les_manquants(db):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    from backoffice.management.commands.seed_members_be import MEMBRES

    User.objects.create_user(email=MEMBRES[0][1], password="Mdp-existant-1", role="MEMBER")
    with pytest.raises(CommandError):
        call_command("seed_members_be")
    assert User.objects.get(email=MEMBRES[0][1]).id_membre_association is None  # rien écrit

    User.objects.create_superuser(email="root-seed@test.ml", password="mdp-de-test-123")
    call_command("seed_members_be", "--password", "Defaut-123", "--confirmer-production")
    existant = User.objects.get(email=MEMBRES[0][1])
    assert existant.id_membre_association and existant.check_password("Mdp-existant-1")
    assert User.objects.get(email=MEMBRES[1][1]).check_password("Defaut-123")


def test_createsuperuser_cree_un_superadmin(client, db):
    root = User.objects.create_superuser(email="root2@test.ml", password="mdp-de-test-123")
    assert root.role == "SUPERADMIN" and root.is_staff and root.is_superuser
    client.force_login(root)
    assert client.get(reverse("bo_dashboard")).status_code == 200
    assert client.get("/login/").status_code == 302 and "dashboard" in client.get("/login/").url


def test_seed_membres_hors_developpement_demande_une_confirmation(db, mailoutbox):
    from django.core.management import call_command
    from django.core.management.base import CommandError

    User.objects.create_superuser(email="root-seed2@test.ml", password="mdp-de-test-123")
    with pytest.raises(CommandError, match="--confirmer-production"):
        call_command("seed_members_be", "--password", "Defaut-123")
    assert not User.objects.filter(email__endswith="@amee.com").exists()
    assert mailoutbox == []
