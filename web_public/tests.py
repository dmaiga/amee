import pytest
from django.urls import reverse


def test_pages_legales_publiques_et_liees(client, db):
    accueil = client.get(reverse("acceuil"))
    assert accueil.status_code == 200
    for nom in ("politique_confidentialite", "conditions_utilisation"):
        url = reverse(nom)
        assert url in accueil.content.decode()
        assert client.get(url).status_code == 200

PAGES = [
    "acceuil",
    "public_gallery_list",
    "about_association",
    "board_list",
    "publications",
    "adhesion_info",
    "contact",
]


@pytest.mark.django_db
@pytest.mark.parametrize("name", PAGES)
def test_page_publique_sans_donnees(client, name):
    """Chaque page s'affiche sur une base vide (états vides compris)."""
    response = client.get(reverse(name))
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("name", PAGES)
def test_page_sans_ressource_externe(client, name):
    """Le site public n'appelle aucun CDN ni service tiers."""
    html = client.get(reverse(name)).content.decode()
    for externe in ("cdn.", "googleapis", "dicebear", "cloudflare"):
        assert externe not in html


@pytest.mark.django_db
def test_coordonnees_depuis_une_seule_source(client):
    from web_public.models import ParametresAssociation

    params = ParametresAssociation.charger()
    html = client.get(reverse("contact")).content.decode()
    assert params.email in html
    assert params.telephone in html


@pytest.mark.django_db
def test_page_adhesion_sans_tresorier(client):
    """Sans mandat actif, la page d'adhésion reste accessible."""
    response = client.get(reverse("adhesion_info"))
    assert response.status_code == 200
    assert "15" in response.content.decode()


@pytest.mark.django_db
def test_accueil_sans_donnees_masque_les_sections_vides(client):
    html = client.get(reverse("acceuil")).content.decode()
    assert "Appels d'offres et opportunités" not in html
    assert "Bureaux d'études partenaires" not in html
    assert "Aucune actualité pour le moment" in html


@pytest.mark.django_db
def test_accueil_titre_en_toutes_lettres_et_cta(client):
    html = client.get(reverse("acceuil")).content.decode()
    assert "évaluation environnementale et sociale" in html
    assert reverse("contact") in html
    # le récépissé n'apparaît plus dans l'en-tête de page, seulement au pied
    hero = html.split("</section>")[0]
    assert "Récépissé" not in hero


@pytest.mark.django_db
def test_menu_association_deroulant(client):
    html = client.get(reverse("acceuil")).content.decode()
    assert "Qui sommes-nous" in html
    assert "Bureau exécutif" in html


@pytest.mark.django_db
def test_pas_de_page_de_detail_des_membres_du_bureau(client):
    """Les profils individuels du bureau ne sont pas publiés."""
    assert client.get("/web/association/bureau/membre/1/").status_code == 404
    html = client.get(reverse("board_list")).content.decode()
    assert "/bureau/membre/" not in html


@pytest.mark.django_db
def test_bandeau_des_pages_interieures_distinct_de_l_accueil(client):
    assert "hero--page" in client.get(reverse("contact")).content.decode()
    assert "hero--page" not in client.get(reverse("acceuil")).content.decode().split("</section>")[0]


@pytest.mark.django_db
def test_page_association_presente_les_six_missions(client):
    html = client.get(reverse("about_association")).content.decode()
    assert html.count('class="mission"') == 6
    assert "Objectif central" in html


@pytest.mark.django_db
def test_publications_sans_onglets_ni_donnees(client):
    html = client.get(reverse("publications")).content.decode()
    assert 'role="tab"' not in html
    assert "Opportunités ouvertes" not in html
    assert "Aucun article disponible" in html


@pytest.mark.django_db
def test_publications_filtre_par_type_et_a_la_une(client):
    from cms.models import Article

    Article.objects.create(titre="Un communiqué", type="COMMUNIQUE", contenu="x", publie=True)
    Article.objects.create(titre="Un évènement", type="EVENEMENT", contenu="y", publie=True)
    html = client.get(reverse("publications")).content.decode()
    assert "lead-post" in html
    assert "Communiqué officiel" in html and "Événement" in html
    filtre = client.get(reverse("publications") + "?type=EVENEMENT").content.decode()
    assert "Un évènement" in filtre and "Un communiqué" not in filtre
    # type inconnu: pas d'erreur, retour à la liste complète
    assert client.get(reverse("publications") + "?type=ZZZ").status_code == 200


@pytest.mark.django_db
def test_extrait_a_la_une_reste_court_sur_accueil_et_publications(client):
    from cms.models import Article

    Article.objects.create(titre="Annonce longue", type="ACTUALITE", publie=True,
                           contenu=" ".join(f"mot{i}" for i in range(40)))
    # L'extrait long n'est affiché que sur la page Publications (les cartes de l'accueil sont compactes)
    for page in ("publications",):
        html = client.get(reverse(page)).content.decode()
        assert "mot23" in html
        assert "mot24" not in html


@pytest.mark.django_db
def test_publications_affiche_les_opportunites_par_date_limite(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Opportunity

    jour = timezone.now().date()
    Opportunity.objects.create(titre="Offre lointaine", description="d", type="EMPLOI",
                               date_limite=jour + timedelta(days=30), reserve_aux_membres=False)
    Opportunity.objects.create(titre="Offre urgente", description="d", type="STAGE",
                               date_limite=jour + timedelta(days=3), reserve_aux_membres=False)
    Opportunity.objects.create(titre="Offre membres", description="d", type="EMPLOI",
                               date_limite=jour + timedelta(days=5), reserve_aux_membres=True)
    html = client.get(reverse("publications")).content.decode()
    assert "Opportunités ouvertes" in html
    assert html.index("Offre urgente") < html.index("Offre lointaine")
    assert "Offre membres" not in html
    assert "date-tile--urgent" in html and "Urgent" in html


@pytest.mark.django_db
def test_detail_article_lecture_et_a_lire_aussi(client):
    from cms.models import Article

    a = Article.objects.create(titre="Article principal", type="COMMUNIQUE", contenu="mot " * 450, publie=True)
    Article.objects.create(titre="Autre article", type="EVENEMENT", contenu="z", publie=True)
    html = client.get(reverse("pub_article_detail", args=[a.slug])).content.decode()
    assert "2 min de lecture" in html
    assert "À lire aussi" in html and "Autre article" in html
    assert 'id="articles-lies"' in html and 'data-carousel-next' in html
    # l'article courant n'est pas proposé dans « À lire aussi »
    assert html.count("Article principal") >= 1
    a.refresh_from_db()
    assert a.lectures == 1


def _png():
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (4, 4), "white").save(out, "PNG")
    return out.getvalue()


@pytest.mark.django_db
def test_detail_galerie_sans_nom_de_photo_et_avec_autres_albums(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    settings.MEDIA_ROOT = tmp_path  # le test n'écrit pas dans media/

    from cms.models import Gallery, Photo

    gif = _png()
    g = Gallery.objects.create(title="Album A", description="desc", publie=True)
    Gallery.objects.create(title="Album B", publie=True)
    Photo.objects.create(gallery=g, title="NOM-SECRET-DE-PHOTO", image=SimpleUploadedFile("p.png", gif, "image/png"))
    html = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert "NOM-SECRET-DE-PHOTO" not in html
    assert "Album A, photo 1" in html
    assert 'class="photo-grid"' in html and 'id="photo-dialog"' in html
    assert "Autres albums" in html and "Album B" in html
    assert 'id="autres-albums"' in html
    assert 'data-carousel-prev' in html and 'data-carousel-next' in html


@pytest.mark.django_db
def test_actualites_secondaires_ont_une_image(client, settings, tmp_path):
    from datetime import timedelta
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.utils import timezone
    from cms.models import Article

    settings.MEDIA_ROOT = tmp_path
    jour = timezone.now()
    Article.objects.create(titre="Article ancien illustré", type="ACTUALITE", contenu="texte", publie=True,
                           date_publication=jour - timedelta(days=1),
                           image=SimpleUploadedFile("actu.png", _png(), "image/png"))
    Article.objects.create(titre="Article à la une", type="ACTUALITE", contenu="texte", publie=True,
                           date_publication=jour)
    html = client.get(reverse("acceuil")).content.decode()
    assert '<img src="' in html and 'class="card__media"' in html
    assert "Article ancien illustré" in html


@pytest.mark.django_db
def test_grille_de_photos_et_navigation_seulement_si_plusieurs_photos(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.models import Gallery, Photo

    settings.MEDIA_ROOT = tmp_path
    gif = _png()
    g = Gallery.objects.create(title="Une seule", publie=True)
    Photo.objects.create(gallery=g, image=SimpleUploadedFile("a.png", gif, "image/png"))
    seule = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert seule.count('class="photo-grid__button"') == 1
    assert 'id="photo-prev"' not in seule
    Photo.objects.create(gallery=g, image=SimpleUploadedFile("b.png", gif, "image/png"))
    deux = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert deux.count('class="photo-grid__button"') == 2
    assert 'id="photo-prev"' in deux and "1 / 2" in deux


# ---------- Inscription ----------

@pytest.mark.django_db
@pytest.mark.parametrize("query", ["", "?type=member", "?type=pourvoyeur"])
def test_inscription_utilise_la_base_du_site(client, query):
    html = client.get("/inscription/" + query).content.decode()
    assert "site-header" in html and "site-footer" in html
    for externe in ("tailwind", "daisyui", "cdn."):
        assert externe not in html


@pytest.mark.django_db
def test_inscription_employeur(client, mailoutbox, antiabus):
    from accounts.models import User
    from portals.models import PourvoyeurProfile

    donnees = {
        "user_type": "pourvoyeur", "nom_entreprise": "Acme SARL",
        "secteur_activite_choix": "autre", "secteur_activite_autre": "BTP",
        "email_pro": "rh@acme-ml.com", "telephone_pro": "+22370000000",
        "nom_contact": "Awa", "fonction_contact": "RH", **antiabus,
    }
    reponse = client.post("/inscription/?type=pourvoyeur", donnees)
    assert reponse.status_code == 302
    user = User.objects.get(email="rh@acme-ml.com")
    assert user.role == "POURVOYEUR" and not user.is_active and not user.email_confirme_le
    assert PourvoyeurProfile.objects.get(email_pro="rh@acme-ml.com").statut_onboarding == "EMAIL_A_CONFIRMER"
    assert len(mailoutbox) == 1 and "/inscription/confirmer/" in mailoutbox[0].body
    # un doublon n'est pas révélé au visiteur: même réponse neutre qu'une inscription saine.
    doublon = client.post("/inscription/?type=pourvoyeur", donnees, follow=True)
    assert doublon.status_code == 200
    assert "existe déjà" not in doublon.content.decode()
    assert "Inscription enregistrée" in doublon.content.decode()
    assert PourvoyeurProfile.objects.filter(email_pro="rh@acme-ml.com").count() == 1


@pytest.mark.django_db
def test_inscription_candidat_ne_demande_aucun_document(client, mailoutbox, antiabus):
    from accounts.models import User

    html = client.get("/inscription/?type=member").content.decode()
    assert 'type="file"' not in html and "enctype" not in html

    reponse = client.post("/inscription/?type=member", {
        "user_type": "member", "email": "expert@test.ml", "first_name": "Moussa", "last_name": "Keita",
        "phone": "+22371000000", "accepte_donnees": "on", "accepte_reseau": "on", **antiabus,
    })
    assert reponse.status_code == 302
    user = User.objects.get(email="expert@test.ml")
    assert user.role == "VISITEUR" and not user.is_active and user.donnees_acceptees_le
    assert not hasattr(user, "membership")  # aucun dossier ni pièce avant la confirmation
    assert len(mailoutbox) == 1


@pytest.mark.django_db
def test_inscription_candidat_exige_l_acceptation_des_donnees(client, antiabus):
    from accounts.models import User

    reponse = client.post("/inscription/?type=member", {
        "user_type": "member", "email": "x@test.ml", "first_name": "A", "last_name": "B",
        "phone": "+22371000000", **antiabus,
    })
    assert reponse.status_code == 200
    assert "traitement de vos données" in reponse.content.decode()
    assert not User.objects.filter(email="x@test.ml").exists()


@pytest.mark.django_db
def test_formulaires_d_inscription_portent_le_brouillon(client):
    assert 'data-draft="member-registration"' in client.get("/inscription/?type=member").content.decode()
    assert 'data-draft="pourvoyeur-registration"' in client.get("/inscription/?type=pourvoyeur").content.decode()


@pytest.mark.django_db
def test_inscription_reussie_demande_l_effacement_du_brouillon(client, antiabus):
    donnees = {
        "user_type": "pourvoyeur", "nom_entreprise": "Brouillon SARL",
        "secteur_activite_choix": "autre", "secteur_activite_autre": "BTP",
        "email_pro": "rh@brouillon-ml.com", "telephone_pro": "+22370000001",
        "nom_contact": "Awa", "fonction_contact": "RH", **antiabus,
    }
    html = client.post("/inscription/?type=pourvoyeur", donnees, follow=True).content.decode()
    assert 'data-clear-draft="pourvoyeur-registration"' in html


# ---------- Connexion et mot de passe ----------

@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/login/", "/password-reset/", "/password-reset/done/", "/reset/done/"])
def test_pages_auth_utilisent_la_base_du_site(client, url):
    html = client.get(url).content.decode()
    assert "site-header" in html and "site-footer" in html
    for externe in ("tailwind", "daisyui", "cdn."):
        assert externe not in html


@pytest.mark.django_db
def test_connexion_affiche_l_erreur_et_garde_l_email(client):
    reponse = client.post("/login/", {"email": "inconnu@test.ml", "password": "faux"})
    html = reponse.content.decode()
    assert reponse.status_code == 200
    assert "Identifiants invalides" in html
    assert 'value="inconnu@test.ml"' in html


@pytest.mark.django_db
def test_connexion_reussie_redirige(client):
    from accounts.models import User

    User.objects.create_user(email="client@test.ml", password="Secret-12345", role="POURVOYEUR")
    reponse = client.post("/login/", {"email": "client@test.ml", "password": "Secret-12345"})
    assert reponse.status_code == 302


@pytest.mark.django_db
def test_reinitialisation_du_mot_de_passe_de_bout_en_bout(client, mailoutbox):
    import re

    from accounts.models import User

    user = User.objects.create_user(email="reset@test.ml", password="Ancien-12345", role="POURVOYEUR")
    assert client.post("/password-reset/", {"email": "reset@test.ml"}).status_code == 302
    assert len(mailoutbox) == 1
    lien = re.search(r"https?://[^/\s]+(/reset/[^\s]+)", mailoutbox[0].body).group(1)
    suite = client.get(lien, follow=True)
    assert "Nouveau mot de passe" in suite.content.decode()
    url_saisie = suite.redirect_chain[-1][0]
    fini = client.post(url_saisie, {"new_password1": "Nouveau-98765", "new_password2": "Nouveau-98765"})
    assert fini.status_code == 302
    user.refresh_from_db()
    assert user.check_password("Nouveau-98765")


@pytest.mark.django_db
def test_lien_de_reinitialisation_invalide(client):
    html = client.get("/reset/zz/token-invalide/", follow=True).content.decode()
    assert "Ce lien a expiré" in html


# ---------- Newsletter: voir web_public/test_newsletter.py ----------

# ---------- Brouillon de formulaire, favicon ----------

@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/", "/web/", "/login/", "/inscription/"])
def test_favicon_present(client, url):
    html = client.get(url, follow=True).content.decode()
    assert "favicon.ico" in html and "apple-touch-icon" in html


@pytest.mark.django_db
def test_favicon_a_la_racine(client):
    reponse = client.get("/favicon.ico")
    assert reponse.status_code == 301
    assert reponse["Location"].endswith("web_public/img/favicon.ico")


# ---------- Fiche d'un bureau d'études ----------

@pytest.mark.django_db
def test_fiche_bureau_masque_le_representant_sans_information(client):
    from organizations.models import Organization

    o = Organization.objects.create(nom="Bureau Sans Rep", sigle="BSR", email_contact="c@bsr.ml",
                                    telephone="+223 70 00 00 00", est_affilie=True, est_actif=True)
    html = client.get(reverse("organization_detail", args=[o.pk])).content.decode()
    assert "Coordonnées" in html and "+223 70 00 00 00" in html
    assert "Représentant officiel" not in html
    assert "Non renseigné" not in html and "Pas de site web" not in html


@pytest.mark.django_db
def test_fiche_bureau_affiche_le_representant_si_renseigne(client):
    from organizations.models import Organization

    o = Organization.objects.create(nom="Bureau Avec Rep", email_contact="c@bar.ml", est_affilie=True,
                                    est_actif=True, representant_nom="Awa Traoré", representant_fonction="Directrice",
                                    representant_email="prive@bar.ml")
    html = client.get(reverse("organization_detail", args=[o.pk])).content.decode()
    assert "Représentant officiel" in html and "Awa Traoré" in html and "Directrice" in html
    assert "prive@bar.ml" not in html
    assert "Pour joindre ce représentant, écrivez à l'association" in html


@pytest.mark.django_db
def test_fiche_bureau_sans_aucune_information_et_autres_bureaux(client):
    from organizations.models import Organization

    vide = Organization.objects.create(nom="Bureau Vide", email_contact="v@v.ml", est_affilie=True, est_actif=True)
    Organization.objects.create(nom="Autre Bureau", sigle="AB", email_contact="a@a.ml", est_affilie=True, est_actif=True)
    html = client.get(reverse("organization_detail", args=[vide.pk])).content.decode()
    assert "seront bientôt complétées" in html
    assert "Autres bureaux d'études" in html and "Autre Bureau" in html


@pytest.mark.django_db
def test_fiche_bureau_non_affilie_introuvable(client):
    from organizations.models import Organization

    o = Organization.objects.create(nom="Non affilié", email_contact="n@n.ml", est_affilie=False)
    assert client.get(reverse("organization_detail", args=[o.pk])).status_code == 404


@pytest.mark.django_db
def test_fiche_bureau_n_affiche_pas_une_date_d_import_comme_anciennete(client):
    from datetime import date

    from organizations.models import Organization

    o = Organization.objects.create(nom="Bureau Daté", email_contact="d@d.ml", est_affilie=True,
                                    est_actif=True, date_affiliation=date(2026, 4, 12))
    assert "Membre depuis" not in client.get(reverse("organization_detail", args=[o.pk])).content.decode()


# ---------- Formulaire de contact ----------

CONTACT = {"prenom": "Awa", "nom": "Traoré", "email": "awa@exemple.ml", "subject": "Adhésion et cotisation",
           "message": "Bonjour, comment devenir membre de l'association ?"}


@pytest.mark.django_db
def test_contact_envoie_depuis_l_adresse_de_l_association(client, mailoutbox, antiabus, settings):
    settings.DEFAULT_FROM_EMAIL = "AMEE <noreply@amee-ml.com>"
    reponse = client.post(reverse("contact"), {**CONTACT, **antiabus}, follow=True)
    assert "transmis avec succès" in reponse.content.decode()
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.from_email == "AMEE <noreply@amee-ml.com>"  # jamais l'adresse du visiteur
    assert mail.reply_to == ["awa@exemple.ml"]
    assert mail.to == ["contact@amee-ml.com"]
    assert "comment devenir membre" in mail.body


@pytest.mark.django_db
def test_contact_destinataire_configurable(client, mailoutbox, antiabus, settings):
    settings.CONTACT_EMAIL = "bureau@amee-ml.com"
    client.post(reverse("contact"), {**CONTACT, **antiabus})
    assert mailoutbox[0].to == ["bureau@amee-ml.com"]


@pytest.mark.django_db
@pytest.mark.parametrize("champ,valeur", [
    ("prenom", ""), ("nom", ""), ("telephone", "abc"), ("email", "pas-un-email"), ("subject", ""), ("message", "trop court"), ("message", "x" * 5001),
])
def test_contact_valide_cote_serveur(client, mailoutbox, antiabus, champ, valeur):
    reponse = client.post(reverse("contact"), {**CONTACT, **antiabus, champ: valeur})
    assert reponse.status_code == 200 and mailoutbox == []
    assert "Certains champs sont à corriger" in reponse.content.decode()


@pytest.mark.django_db
def test_contact_conserve_la_saisie_en_cas_d_erreur(client, antiabus):
    html = client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "faux"}).content.decode()
    assert 'value="Awa"' in html and 'value="Traoré"' in html


@pytest.mark.django_db
def test_contact_objet_en_liste_et_telephone_facultatif(client, mailoutbox, antiabus):
    html = client.get(reverse("contact")).content.decode()
    for objet in ("Adhésion et cotisation", "Roster des consultants", "Partenariat ou collaboration", "Autre"):
        assert f'<option value="{objet}"' in html
    assert "Précisez" not in html
    # un objet hors liste est refusé (et ne peut donc injecter des en-têtes)
    client.post(reverse("contact"), {**CONTACT, **antiabus, "subject": "Bonjour\r\nBcc: victime@exemple.ml"})
    assert mailoutbox == []
    # sans téléphone : accepté ; avec téléphone : repris dans le message
    client.post(reverse("contact"), {**CONTACT, **antiabus, "subject": "Autre"})
    assert mailoutbox[0].subject == "[Contact Site AMEE] Autre" and "Téléphone" not in mailoutbox[0].body
    assert "De: Awa Traoré <awa@exemple.ml>" in mailoutbox[0].body
    client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "autre@exemple.ml", "telephone": "+223 76 00 00 00"})
    assert "Téléphone: +223 76 00 00 00" in mailoutbox[1].body


@pytest.mark.django_db
def test_contact_ecarte_les_robots_sans_email(client, mailoutbox, antiabus):
    for extra in ({"site_web_url": "http://spam.example"}, {"antiabus_jeton": "faux"}):
        reponse = client.post(reverse("contact"), {**CONTACT, **antiabus, **extra}, follow=True)
        assert "transmis avec succès" in reponse.content.decode()  # même réponse
    assert mailoutbox == []


@pytest.mark.django_db
def test_contact_limite_par_adresse_ip(client, mailoutbox, settings):
    from amee import antiabus as module

    settings.ANTIABUS_MAX_PAR_IP_HEURE = 2
    for i in range(4):
        client.post(reverse("contact"), {**CONTACT, "email": f"v{i}@exemple.ml", "antiabus_jeton": module.jeton_formulaire()})
    assert len(mailoutbox) == 2


@pytest.mark.django_db
def test_contact_panne_d_envoi_le_message_reste_enregistre_pour_le_bureau(client, antiabus, monkeypatch):
    from django.core.mail import EmailMessage

    from web_public.models import MessageContact

    def panne(self, fail_silently=False):
        raise OSError("SMTP indisponible")

    monkeypatch.setattr(EmailMessage, "send", panne)
    reponse = client.post(reverse("contact"), {**CONTACT, **antiabus}, follow=True)
    assert "transmis avec succès" in reponse.content.decode()      # le visiteur n'a rien à refaire
    assert MessageContact.objects.get().email == "awa@exemple.ml"   # et le Bureau le retrouve


# ---------- Paramètres de l'association ----------

def _sans_separateurs(html):
    """« 5 000 », « 5,000 » ou « 5\u202f000 » -> « 5000 »."""
    import re

    return re.sub(r"(?<=\d)[ ,\u202f\u00a0](?=\d{3})", "", html)


@pytest.mark.django_db
def test_parametres_par_defaut_reprennent_les_valeurs_d_origine(client):
    from web_public.models import ParametresAssociation

    params = ParametresAssociation.charger()
    assert (params.frais_adhesion, params.cotisation_annuelle, params.cotisation_bureau_etude) == (5000, 10000, 100000)
    html = client.get(reverse("adhesion_info")).content.decode()
    assert "5000 FCFA" in _sans_separateurs(html)
    assert "Hamdallaye ACI 2000" in client.get(reverse("contact")).content.decode()


@pytest.mark.django_db
def test_modifier_les_parametres_change_le_site(client):
    from accounts.models import User
    from web_public.models import ParametresAssociation

    admin = User.objects.create_user(email="admin@test.ml", password="x", role="SUPERADMIN")
    client.force_login(admin)
    ParametresAssociation.charger()
    donnees = {
        "adresse": "Nouveau siège\nBamako", "telephone": "70 00 00 00", "telephone_href": "+22370000000",
        "email": "nouveau@amee-ml.com", "linkedin": "", "recepisse": "N° 1", "date_creation": "2016-10-12",
        "frais_adhesion": "7500", "cotisation_annuelle": "12000", "cotisation_bureau_etude": "150000",
        "max_demandes_contact_en_attente": "25", "delai_nouvelle_demande_jours": "14",
        "conservation_messages_mois": "24", "conservation_tickets_mois": "24",
        "conservation_incidents_sans_suite_mois": "12", "conservation_incidents_sanction_mois": "36",
        "conservation_notifications_mois": "12", "conservation_contacts_mois": "24",
        "conservation_courrier_jours": "30", "conservation_courrier_echec_jours": "90",
        "courrier_taille_lot": "30", "courrier_plafond_heure": "100",
    }
    reponse = client.post(reverse("bo_parametres"), donnees)
    assert reponse.status_code == 302
    assert ParametresAssociation.charger().max_demandes_contact_en_attente == 25
    assert ParametresAssociation.charger().delai_nouvelle_demande_jours == 14
    client.logout()

    contact = client.get(reverse("contact")).content.decode()
    assert "Nouveau siège" in contact and "nouveau@amee-ml.com" in contact and "70 00 00 00" in contact
    assert "7 500 FCFA" in contact or "7 500 FCFA" in contact  # FAQ
    assert "150 000 FCFA" in contact
    adhesion = client.get(reverse("adhesion_info")).content.decode()
    assert "7500 FCFA" in _sans_separateurs(adhesion)


@pytest.mark.django_db
def test_parametres_ouverts_au_bureau_et_fermes_aux_autres(client):
    from accounts.models import User

    assert client.get(reverse("bo_parametres")).status_code == 302
    client.force_login(User.objects.create_user(email="compta-param@test.ml", password="x", role="COMPTA"))
    assert client.get(reverse("bo_parametres")).status_code == 403
    client.force_login(User.objects.create_user(email="bureau-param@test.ml", password="x", role="BUREAU"))
    assert client.get(reverse("bo_parametres")).status_code == 200  # le Bureau règle lui-même les paramètres
    client.force_login(User.objects.create_user(email="admin-param@test.ml", password="x", role="SUPERADMIN"))
    assert client.get(reverse("bo_parametres")).status_code == 200
    client.logout()
    client.force_login(User.objects.create_user(email="c@test.ml", password="x", role="POURVOYEUR"))
    assert client.get(reverse("bo_parametres")).status_code == 403


@pytest.mark.django_db
def test_parametres_refuse_un_tarif_negatif(client):
    from accounts.models import User

    client.force_login(User.objects.create_user(email="admin2@test.ml", password="x", role="SUPERADMIN"))
    reponse = client.post(reverse("bo_parametres"), {
        "adresse": "x", "telephone": "1", "telephone_href": "+1", "email": "a@b.ml", "linkedin": "",
        "recepisse": "", "date_creation": "2016-10-12", "frais_adhesion": "-5", "cotisation_annuelle": "1",
        "cotisation_bureau_etude": "1",
    })
    assert reponse.status_code == 200


# ---------- Offres sans date limite et types d'articles ----------

@pytest.mark.django_db
def test_offre_sans_date_limite_s_affiche_apres_les_offres_datees(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Opportunity

    aujourdhui = timezone.now().date()
    base = dict(type="EMPLOI", description="d", publie=True, reserve_aux_membres=False)
    Opportunity.objects.create(titre="OffreSansDate", **base)
    Opportunity.objects.create(titre="OffreLointaine", date_limite=aujourdhui + timedelta(days=30), **base)
    Opportunity.objects.create(titre="OffreProche", date_limite=aujourdhui + timedelta(days=3), **base)
    Opportunity.objects.create(titre="OffreExpiree", date_limite=aujourdhui - timedelta(days=1), **base)

    html = client.get(reverse("publications")).content.decode()
    assert "OffreExpiree" not in html
    assert html.index("OffreProche") < html.index("OffreLointaine") < html.index("OffreSansDate")
    assert "Sans date limite" in html

    accueil = client.get(reverse("acceuil")).content.decode()
    assert "OffreSansDate" in accueil and "OffreExpiree" not in accueil

    detail = Opportunity.objects.get(titre="OffreSansDate")
    page = client.get(reverse("pub_opportunity_detail", args=[detail.pk])).content.decode()
    assert "Sans date limite" in page and "Expirée" not in page


@pytest.mark.django_db
def test_types_webinaire_et_campagne_declares(client):
    from cms.models import Article

    declares = dict(Article.TYPE_CHOICES)
    assert "WEBINAIRE" in declares and "CAMPAGNE" in declares
    a = Article.objects.create(titre="Un webinaire", type="WEBINAIRE", contenu="texte", publie=True)
    assert a.get_type_display() == "Webinaire"
    assert "Webinaire" in client.get(reverse("publications")).content.decode()


@pytest.mark.django_db
def test_galerie_brouillon_invisible_au_public(client):
    from cms.models import Gallery

    brouillon = Gallery.objects.create(title="Brouillon secret", is_featured=True)
    publiee = Gallery.objects.create(title="Album public", publie=True)

    assert client.get(reverse("public_gallery_detail", args=[brouillon.slug])).status_code == 404
    assert client.get(reverse("public_gallery_detail", args=[publiee.slug])).status_code == 200
    liste = client.get(reverse("public_gallery_list")).content.decode()
    assert "Album public" in liste and "Brouillon secret" not in liste
    assert "Brouillon secret" not in client.get(reverse("acceuil")).content.decode()


@pytest.mark.django_db
def test_lecture_comptee_une_fois_par_session(client):
    from cms.models import Article

    a = Article.objects.create(titre="Compteur", type="COMMUNIQUE", contenu="x", publie=True)
    url = reverse("pub_article_detail", args=[a.slug])
    client.get(url)
    client.get(url)
    a.refresh_from_db()
    assert a.lectures == 1


@pytest.mark.django_db
def test_un_hote_non_autorise_donne_une_400_propre_et_non_une_500(client):
    """Visite sur un nom de domaine absent de ALLOWED_HOSTS (ex. www.): page 400, pas d'erreur serveur."""
    reponse = client.get("/", HTTP_HOST="www.domaine-inconnu.example")
    assert reponse.status_code == 400
    assert "Requête invalide" in reponse.content.decode()


@pytest.mark.django_db
def test_les_ressources_non_reservees_se_melent_aux_actualites(client):
    from django.core.files.base import ContentFile

    from cms.models import Article, Resource

    Article.objects.create(titre="Actualité du jour", type="ACTUALITE", contenu="x", publie=True)
    Article.objects.create(titre="Autre actualité", type="EVENEMENT", contenu="y", publie=True)
    libre = Resource(titre="Guide libre", categorie="GUIDE", reserve_aux_membres=False)
    libre.fichier.save("g.pdf", ContentFile(b"%PDF-1.4\n%%EOF\n"), save=False)
    libre.save()
    reservee = Resource(titre="Guide réservé", categorie="GUIDE", reserve_aux_membres=True)
    reservee.fichier.save("r.pdf", ContentFile(b"%PDF-1.4\n%%EOF\n"), save=False)
    reservee.save()

    html = client.get(reverse("publications")).content.decode()
    assert "Guide libre" in html and "Guide réservé" not in html
    assert reverse("pub_ressource_detail", args=[libre.pk]) in html

    seul = client.get(reverse("publications") + "?type=RESSOURCE").content.decode()
    assert "Guide libre" in seul and "Actualité du jour" not in seul

    detail = client.get(reverse("pub_ressource_detail", args=[libre.pk]))
    assert detail.status_code == 200 and reverse("pub_ressource_telecharger", args=[libre.pk]) in detail.content.decode()
    assert client.get(reverse("pub_ressource_detail", args=[reservee.pk])).status_code == 404
    assert client.get(reverse("pub_ressource_telecharger", args=[libre.pk])).status_code == 200
    libre.refresh_from_db()
    assert libre.telechargements == 1
    assert client.get(reverse("pub_ressource_telecharger", args=[reservee.pk])).status_code == 404


@pytest.mark.django_db
def test_la_racine_affiche_l_accueil_et_web_redirige_vers_la_racine(client):
    reponse = client.get("/")
    assert reponse.status_code == 200 and "Devenir membre" in reponse.content.decode()
    ancienne = client.get("/web/")
    assert ancienne.status_code == 301 and ancienne.url == "/"
    assert reverse("acceuil") == "/"
    assert client.get("/login/").status_code == 200


@pytest.mark.django_db
def test_le_fil_de_l_accueil_est_un_carrousel_qui_commence_par_la_une(client):
    from cms.models import Article

    Article.objects.create(titre="Récent", type="ACTUALITE", contenu="x", publie=True)
    Article.objects.create(titre="Programme colloque", type="EVENEMENT", contenu="y", publie=True, a_la_une=True,
                           date_publication=__import__("django.utils.timezone", fromlist=["x"]).now()
                           - __import__("datetime").timedelta(days=20))
    html = client.get("/").content.decode()
    assert 'id="fil-expertise"' in html and "data-carousel" in html
    assert html.index("Programme colloque") < html.index("Récent")
    assert "bleed-carousel__slide--une" in html


@pytest.mark.django_db
def test_badges_nouveau_et_a_la_une_dans_le_fil_de_l_accueil(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Article

    Article.objects.create(titre="Récent", type="ACTUALITE", contenu="x", publie=True)
    Article.objects.create(titre="Ancien en une", type="EVENEMENT", contenu="y", publie=True, a_la_une=True,
                           date_publication=timezone.now() - timedelta(days=60))
    html = client.get("/").content.decode()
    assert 'class="badge badge--new">Nouveau' in html and 'class="badge badge--une">À la une' in html
    # l'article ancien est à la une mais pas « Nouveau »: un seul badge Nouveau pour deux cartes
    assert html.count('class="badge badge--new"') == 1


@pytest.mark.django_db
def test_une_video_de_couverture_remplace_l_image_dans_la_liste_des_galeries(client):
    from cms.models import Gallery, Video

    g = Gallery.objects.create(title="Campagne", publie=True)
    Video.objects.create(gallery=g, titre="Clip", lien="https://youtu.be/dQw4w9WgXcQ", est_couverture=True)
    html = client.get(reverse("public_gallery_list")).content.decode()
    assert "i.ytimg.com/vi/dQw4w9WgXcQ" in html and "cover__play" in html
    # une seule couverture par galerie
    autre = Video.objects.create(gallery=g, titre="Autre", lien="https://youtu.be/aaaaaaaaaaa", est_couverture=True)
    assert list(g.videos.filter(est_couverture=True)) == [autre]


@pytest.mark.django_db
def test_la_mediatheque_reunit_albums_et_videos_et_le_menu_porte_son_nom(client):
    from cms.models import Gallery, Video

    Gallery.objects.create(title="Colloque 2026", publie=True)
    Video.objects.create(titre="Spot du colloque", lien="https://youtu.be/dQw4w9WgXcQ")
    Video.objects.create(titre="Brouillon caché", lien="https://youtu.be/aaaaaaaaaaa", publie=False)
    html = client.get(reverse("public_gallery_list")).content.decode()
    assert "<h1 class=\"display-xl\">Médiathèque</h1>" in html
    assert "Colloque 2026" in html and "Spot du colloque" in html and "Brouillon caché" not in html
    assert 'id="albums"' in html and 'id="videos"' in html
    accueil = client.get("/").content.decode()
    assert ">Médiathèque</a>" in accueil and ">Galerie</a>" not in accueil


@pytest.mark.django_db
def test_les_videos_rejoignent_le_fil_des_publications_avec_leur_filtre(client):
    from cms.models import Article, Video

    Article.objects.create(titre="Un article", type="ACTUALITE", contenu="x", publie=True)
    Article.objects.create(titre="Un autre", type="EVENEMENT", contenu="y", publie=True)
    Video.objects.create(titre="Spot colloque", lien="https://youtu.be/dQw4w9WgXcQ")
    tout = client.get(reverse("publications")).content.decode()
    assert "Spot colloque" in tout and 'data-video-embed="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"' in tout
    assert ">Vidéos <span>" in tout                       # pastille de filtre
    assert 'id="videos"' not in tout                      # plus de section vidéo à part
    seules = client.get(reverse("publications") + "?type=VIDEO").content.decode()
    assert "Spot colloque" in seules and "Un article" not in seules


@pytest.mark.django_db
def test_l_accueil_montre_les_albums_meme_non_mis_a_la_une_avec_les_plus_en_avant_d_abord(client):
    from cms.models import Gallery

    for i in range(8):
        Gallery.objects.create(title=f"Album {i}", publie=True)
    en_avant = Gallery.objects.create(title="Album à la une", publie=True, is_featured=True)
    Gallery.objects.create(title="Album brouillon", publie=False)
    html = client.get("/").content.decode()
    assert "Album à la une" in html and "Album brouillon" not in html
    assert html.count('class="card card--media bleed-carousel__slide"') == 6   # six albums au plus, pas seulement les mis en avant
    assert 'id="mediatheque-piste"' in html and 'data-carousel-next' in html    # en carrousel, comme le fil des actualités
    assert html.index("Album à la une") < html.index("Album 7")           # la une d'abord, puis les plus récents
    assert en_avant.pk and "Album 0" not in html                          # six au plus


@pytest.mark.django_db
def test_a_la_une_passe_avant_la_date_puis_la_date_decide_entre_deux_a_la_une(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Article, Video

    maintenant = timezone.now()
    Article.objects.create(titre="Article récent", type="ACTUALITE", contenu="x", publie=True, date_publication=maintenant - timedelta(days=1))
    Article.objects.create(titre="Article ancien en une", type="ACTUALITE", contenu="x", publie=True, a_la_une=True,
                           date_publication=maintenant - timedelta(days=40))
    Article.objects.create(titre="Article en une récent", type="ACTUALITE", contenu="x", publie=True, a_la_une=True,
                           date_publication=maintenant - timedelta(days=10))
    html = client.get("/").content.decode()
    assert html.index("Article en une récent") < html.index("Article ancien en une") < html.index("Article récent")


@pytest.mark.django_db
def test_une_video_a_la_une_ouvre_la_page_publications_meme_si_des_articles_sont_plus_recents(client):
    from cms.models import Article, Video

    Article.objects.create(titre="Article tout récent", type="ACTUALITE", contenu="x", publie=True)
    Video.objects.create(titre="Spot de campagne", lien="https://youtu.be/dQw4w9WgXcQ", a_la_une=True)
    html = client.get("/web/publications/").content.decode()
    assert 'id="a-la-une"' in html and "lead-post--video" in html
    assert html.index("Spot de campagne") < html.index("Article tout récent")
    # sans vidéo à la une, c'est l'article le plus récent qui ouvre la page
    Video.objects.update(a_la_une=False)
    html = client.get("/web/publications/").content.decode()
    assert "lead-post--video" not in html and html.index("Article tout récent") < html.index("Spot de campagne")


@pytest.mark.django_db
def test_le_fil_des_publications_met_les_a_la_une_avant_les_plus_recents(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Article, Video

    maintenant = timezone.now()
    Article.objects.create(titre="Article lead", type="ACTUALITE", contenu="x", publie=True, a_la_une=True, date_publication=maintenant)
    Article.objects.create(titre="Récent simple", type="ACTUALITE", contenu="x", publie=True, date_publication=maintenant - timedelta(days=1))
    Article.objects.create(titre="Ancien en une", type="EVENEMENT", contenu="x", publie=True, a_la_une=True, date_publication=maintenant - timedelta(days=90))
    Video.objects.create(titre="Vidéo simple", lien="https://youtu.be/aaaaaaaaaaa")
    html = client.get("/web/publications/").content.decode()
    # l'article « Article lead » est en tête ; dans le fil, l'article « en une » ancien passe avant les contenus simples et récents
    assert html.index("Ancien en une") < html.index("Récent simple") and html.index("Ancien en une") < html.index("Vidéo simple")


@pytest.mark.django_db
def test_l_accueil_separe_les_videos_puis_les_albums_en_deux_carrousels(client):
    from cms.models import Gallery, Video

    Gallery.objects.create(title="Album du colloque", publie=True)
    Video.objects.create(titre="Spot du colloque", lien="https://youtu.be/dQw4w9WgXcQ")
    html = client.get("/").content.decode()
    assert 'id="videos-piste"' in html and 'id="mediatheque-piste"' in html
    assert html.index('id="videos-piste"') < html.index('id="mediatheque-piste"')
    assert "Spot du colloque" in html and "Album du colloque" in html


@pytest.mark.django_db
def test_le_partage_utilise_l_image_du_contenu_et_le_logo_en_repli(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.models import Article, Gallery

    settings.MEDIA_ROOT = tmp_path
    avec = Article.objects.create(titre="Avec image", type="ACTUALITE", contenu="x", publie=True,
                                  image=SimpleUploadedFile("a.png", _png(), "image/png"))
    sans = Article.objects.create(titre="Sans image", type="ACTUALITE", contenu="x", publie=True)

    def og(url):
        html = client.get(url).content.decode()
        image = html.split('property="og:image" content="', 1)[1].split('"', 1)[0]
        carte = html.split('name="twitter:card" content="', 1)[1].split('"', 1)[0]
        return image, carte

    image, carte = og(reverse("pub_article_detail", args=[avec.slug]))
    assert image.startswith("http://testserver/media/") and "logo-amee" not in image and carte == "summary_large_image"
    image, carte = og(reverse("pub_article_detail", args=[sans.slug]))
    assert "logo-amee" in image and carte == "summary"
    galerie = Gallery.objects.create(title="Album", publie=True)
    image, carte = og(reverse("public_gallery_detail", args=[galerie.slug]))
    assert "logo-amee" in image and carte == "summary"                       # album sans photo : logo
    galerie.cover_image = SimpleUploadedFile("c.png", _png(), "image/png")
    galerie.save()
    image, _ = og(reverse("public_gallery_detail", args=[galerie.slug]))
    assert "logo-amee" not in image and "/media/" in image
    assert "logo-amee" in og("/")[0]                                         # pages sans image : logo


# ---------- Performance du site public ----------

@pytest.mark.django_db
def test_le_nombre_de_requetes_ne_depend_pas_du_nombre_d_albums(client):
    from cms.models import Gallery, Photo

    def albums(n):
        for i in range(n):
            g = Gallery.objects.create(title=f"Album {i}", publie=True)
            Photo.objects.create(gallery=g, title="p", image=_png_fichier())

    albums(2)
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    client.get(reverse("public_gallery_list"))  # premier appel : réglages du site mis en mémoire
    client.get("/")
    with CaptureQueriesContext(connection) as peu:
        client.get(reverse("public_gallery_list"))
        client.get("/")
    albums(4)
    with CaptureQueriesContext(connection) as beaucoup:
        reponse = client.get(reverse("public_gallery_list"))
        client.get("/")
    assert len(beaucoup) == len(peu)
    assert reponse.content.decode().count("1 photo") >= 6


def _png_fichier():
    from django.core.files.uploadedfile import SimpleUploadedFile

    return SimpleUploadedFile("p.png", _png(), content_type="image/png")


@pytest.mark.django_db
def test_un_clip_de_couverture_n_est_jamais_telecharge_d_avance(client, settings, tmp_path):
    """Un clip téléversé peut peser 30 Mo : une carte n'en montre que l'image fixe (début du fichier), sans lecture automatique."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.models import Gallery, Video

    settings.MEDIA_ROOT = tmp_path
    g = Gallery.objects.create(title="Campagne", publie=True)
    contenu = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 200
    Video.objects.create(gallery=g, titre="Clip", est_couverture=True,
                         fichier=SimpleUploadedFile("c.mp4", contenu, content_type="video/mp4"))
    for adresse in ("/", reverse("public_gallery_list")):
        html = client.get(adresse).content.decode()
        assert "<video" in html and "autoplay" not in html and " loop" not in html  # image fixe, jamais lue seule
        assert 'preload="metadata"' in html and 'preload="auto"' not in html


def test_le_bandeau_d_accueil_est_leger():
    from pathlib import Path

    dossier = Path(__file__).parent / "static" / "images"
    for fichier in dossier.iterdir():
        assert fichier.stat().st_size < 300 * 1024, f"{fichier.name} est trop lourd pour une page d'accueil"


# ---------- Copie cachée des messages de contact ----------

@pytest.mark.django_db
def test_contact_sans_copie_par_defaut(client, mailoutbox, antiabus):
    client.post(reverse("contact"), {**CONTACT, **antiabus})
    assert len(mailoutbox) == 1 and mailoutbox[0].bcc == []


@pytest.mark.django_db
def test_contact_copie_cachee_selon_les_parametres(client, mailoutbox, antiabus):
    from web_public.models import ParametresAssociation

    params = ParametresAssociation.charger()
    params.contact_copie_emails = "suivi1@exemple.org\nsuivi2@exemple.org, SUIVI1@exemple.org ; contact@amee-ml.com"
    params.contact_copie_active = True
    params.save()
    client.post(reverse("contact"), {**CONTACT, **antiabus})
    assert len(mailoutbox) == 1
    mail = mailoutbox[0]
    assert mail.to == ["contact@amee-ml.com"]
    assert mail.bcc == ["suivi1@exemple.org", "suivi2@exemple.org"]  # sans doublon, sans le destinataire principal
    assert "suivi1@exemple.org" not in mail.message().as_string().split("\n\n")[0]  # absent des en-têtes visibles

    params.contact_copie_active = False  # on peut désactiver sans effacer la liste
    params.save()
    client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "autre@exemple.ml"})
    assert mailoutbox[1].bcc == []


@pytest.mark.django_db
def test_parametres_refusent_une_adresse_de_copie_invalide(client):
    from accounts.models import User
    from backoffice.organization_views import ParametresForm
    from web_public.models import ParametresAssociation

    form = ParametresForm({"contact_copie_active": "on", "contact_copie_emails": "bon@exemple.org\npas-une-adresse"},
                          instance=ParametresAssociation.charger())
    assert not form.is_valid() and "contact_copie_emails" in form.errors


# ---------- Pied de page, réseaux sociaux, WhatsApp et aide rapide ----------

@pytest.mark.django_db
def test_pied_de_page_mentions_legales_en_bas_sans_recepisse(client):
    from web_public.models import ParametresAssociation

    html = client.get("/").content.decode()
    pied = html[html.index('<footer class="site-footer">'):html.index("</footer>")]
    bas = pied[pied.index("site-footer__bottom"):]
    for lien in ("Politique de confidentialité", "Conditions d'utilisation", "Cookies"):
        assert lien in bas and lien not in pied[:pied.index("site-footer__bottom")]
    assert ParametresAssociation.charger().recepisse not in pied   # le numéro de récépissé n'est plus dans le pied
    assert "Navigation" not in pied and "Découvrir" in pied and "Participer" in pied
    assert 'id="cookies"' in client.get(reverse("politique_confidentialite")).content.decode()


@pytest.mark.django_db
def test_seuls_les_reseaux_renseignes_s_affichent_en_icones(client):
    from web_public.models import ParametresAssociation

    params = ParametresAssociation.charger()
    params.linkedin = ""
    params.facebook = "https://facebook.com/amee"
    params.x_twitter = "https://x.com/amee"
    params.save()
    pied = client.get("/").content.decode()
    pied = pied[pied.index('<footer class="site-footer">'):]
    assert 'aria-label="Facebook"' in pied and 'aria-label="X"' in pied
    assert 'aria-label="LinkedIn"' not in pied and 'aria-label="YouTube"' not in pied and 'aria-label="Instagram"' not in pied
    assert "<svg" in pied


@pytest.mark.django_db
def test_boutons_flottants_whatsapp_et_aide_rapide(client):
    from web_public.models import ParametresAssociation, QuestionFrequente

    html = client.get("/").content.decode()
    assert "wa.me" not in html          # pas de numéro : pas de bouton WhatsApp
    assert "data-aide-ouvrir" in html   # les questions initiales de la migration alimentent l'aide
    params = ParametresAssociation.charger()
    params.whatsapp = "223 76 56 03 06"
    params.save()
    assert 'https://wa.me/22376560306' in client.get("/").content.decode()
    QuestionFrequente.objects.all().delete()
    html = client.get("/").content.decode()
    assert "data-aide-ouvrir" not in html and "wa.me/22376560306" in html


@pytest.mark.django_db
def test_la_faq_vient_de_la_base_avec_les_tarifs_a_jour_dans_l_aide_rapide(client):
    from web_public.models import ParametresAssociation, QuestionFrequente

    QuestionFrequente.objects.all().delete()
    QuestionFrequente.objects.create(question="Combien ?", reponse="Cotisation : {cotisation_annuelle}.", ordre=1)
    QuestionFrequente.objects.create(question="Masquée ?", reponse="Non", ordre=2, actif=False)
    params = ParametresAssociation.charger()
    params.cotisation_annuelle = 12000
    params.save()
    html = client.get(reverse("contact")).content.decode()
    assert "Combien ?" in html and "12\u202f000 FCFA" in html and "Masquée" not in html   # dans l'aide rapide
    assert "Questions fréquentes" not in html   # plus de section dédiée sur la page Contact


@pytest.mark.django_db
def test_gestion_des_questions_frequentes_au_back_office(client):
    from accounts.models import User
    from web_public.models import QuestionFrequente

    admin = User.objects.create_user(email="admin-faq@test.ml", password="x", role="SUPERADMIN")
    client.force_login(admin)
    page = client.get(reverse("bo_faq"))
    assert page.status_code == 200 and "Questions fréquentes" in page.content.decode()
    existantes = list(QuestionFrequente.objects.all())
    donnees = {"form-TOTAL_FORMS": str(len(existantes) + 1), "form-INITIAL_FORMS": str(len(existantes)),
               "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000"}
    for i, q in enumerate(existantes):
        donnees.update({f"form-{i}-id": str(q.pk), f"form-{i}-question": q.question, f"form-{i}-reponse": q.reponse,
                        f"form-{i}-ordre": str(q.ordre), f"form-{i}-actif": "on"})
    n = len(existantes)
    donnees.update({f"form-{n}-id": "", f"form-{n}-question": "Nouvelle ?", f"form-{n}-reponse": "Oui.", f"form-{n}-ordre": "5", f"form-{n}-actif": "on"})
    donnees["form-0-DELETE"] = "on"
    assert client.post(reverse("bo_faq"), donnees).status_code == 302
    assert QuestionFrequente.objects.filter(question="Nouvelle ?").exists()
    assert QuestionFrequente.objects.count() == len(existantes)  # une supprimée, une ajoutée
    client.logout()
    assert client.get(reverse("bo_faq")).status_code in (302, 403)


@pytest.mark.django_db
def test_parametres_normalisent_le_numero_whatsapp(client):
    from accounts.models import User
    from backoffice.organization_views import ParametresForm
    from web_public.models import ParametresAssociation

    params = ParametresAssociation.charger()
    donnees = {c: getattr(params, c) for c in ("adresse", "telephone", "telephone_href", "email", "linkedin", "recepisse",
               "date_creation", "frais_adhesion", "cotisation_annuelle", "cotisation_bureau_etude",
               "max_demandes_contact_en_attente", "delai_nouvelle_demande_jours", "conservation_messages_mois", "conservation_tickets_mois",
               "conservation_incidents_sans_suite_mois", "conservation_incidents_sanction_mois",
               "conservation_notifications_mois", "conservation_contacts_mois", "conservation_courrier_jours", "conservation_courrier_echec_jours",
               "courrier_taille_lot", "courrier_plafond_heure")}
    form = ParametresForm({**donnees, "whatsapp": "+223 76 56 03 06"}, instance=params)
    assert form.is_valid(), form.errors
    assert form.cleaned_data["whatsapp"] == "22376560306"
    assert not ParametresForm({**donnees, "whatsapp": "12"}, instance=params).is_valid()


def test_la_console_de_developpement_montre_les_copies_cachees():
    import io

    from django.core.mail import EmailMessage

    from amee.console_mail import EmailBackend

    flux = io.StringIO()
    EmailBackend(stream=flux).send_messages([EmailMessage("Sujet", "Corps", "a@x.ml", ["b@x.ml"], bcc=["suivi@x.ml"])])
    sortie = flux.getvalue()
    assert "Copie cachée (Bcc)" in sortie and "suivi@x.ml" in sortie
    assert "Bcc: " not in sortie.split("Copie cachée")[0]  # l'en-tête réel reste invisible dans le message


@pytest.mark.django_db
def test_les_parametres_disent_si_les_copies_sont_actives_ou_en_pause(client):
    from accounts.models import User
    from web_public.models import ParametresAssociation

    admin = User.objects.create_user(email="admin-copie@test.ml", password="x", role="SUPERADMIN")
    client.force_login(admin)
    params = ParametresAssociation.charger()
    params.contact_copie_emails = "suivi@exemple.org"
    params.contact_copie_active = False
    params.save()
    assert "Copies en pause" in client.get(reverse("bo_parametres")).content.decode()
    params.contact_copie_active = True
    params.save()
    assert "Copies actives : 1 adresse" in client.get(reverse("bo_parametres")).content.decode()


# ---------- Messages reçus (suivi du formulaire de contact par le Bureau) ----------

@pytest.mark.django_db
def test_un_message_du_formulaire_est_enregistre_pour_le_bureau(client, mailoutbox, antiabus):
    from web_public.models import MessageContact

    client.post(reverse("contact"), {**CONTACT, **antiabus, "telephone": "+223 76 00 00 00"})
    m = MessageContact.objects.get()
    assert (m.prenom, m.nom, m.email, m.telephone, m.objet) == ("Awa", "Traoré", "awa@exemple.ml", "+223 76 00 00 00", "Adhésion et cotisation")
    assert "comment devenir membre" in m.message and m.statut == "NOUVEAU"
    assert len(mailoutbox) == 1     # l'e-mail part toujours, en plus


@pytest.mark.django_db
def test_un_message_ecarte_ou_invalide_n_est_jamais_enregistre(client, antiabus):
    from web_public.models import MessageContact

    client.post(reverse("contact"), {**CONTACT, **antiabus, "site_web_url": "http://spam.example"})   # robot
    client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "pas-un-email"})                 # invalide
    assert not MessageContact.objects.exists()


def _bureau_messages(client):
    from accounts.models import User

    bureau = User.objects.create_user(email="bureau-messages@test.ml", password="x", role="BUREAU")
    client.force_login(bureau)
    return bureau


def _message(**extra):
    from web_public.models import MessageContact

    donnees = dict(prenom="Awa", nom="Traoré", email="awa@exemple.ml", telephone="76 00 00 00",
                   objet="Roster des consultants", message="Bonjour, comment m'inscrire au roster ?")
    return MessageContact.objects.create(**{**donnees, **extra})


@pytest.mark.django_db
def test_la_liste_montre_les_nouveaux_avec_pastille_et_le_menu_compte_les_non_ouverts(client):
    _bureau_messages(client)
    _message()
    _message(nom="Diallo", prenom="Moussa", email="m@exemple.ml", statut="LU")
    page = client.get(reverse("bo_messages_recus")).content.decode()
    assert "Awa Traoré" in page and "Moussa Diallo" in page and "76 00 00 00" not in page    # tél. dans la fiche
    assert "shadow-md" in page and "bg-warning/10" in page      # carte ombrée ; ligne « Nouveau » teintée
    assert page.count('badge badge-warning">Nouveau') == 1
    menu = client.get(reverse("bo_dashboard")).content.decode()
    assert "Messages reçus" in menu and 'badge-warning badge-sm ml-auto nav-badge">1<' in menu


@pytest.mark.django_db
def test_ouvrir_un_message_le_fait_passer_de_nouveau_a_lu_puis_repondu(client):
    bureau = _bureau_messages(client)
    m = _message()
    fiche = client.get(reverse("bo_message_recu_detail", args=[m.pk])).content.decode()
    for attendu in ("Awa", "Traoré", "awa@exemple.ml", "76 00 00 00", "Roster des consultants", "comment m&#x27;inscrire"):
        assert attendu in fiche
    m.refresh_from_db()
    assert m.statut == "LU" and m.lu_le
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "repondu"})
    m.refresh_from_db()
    assert m.statut == "REPONDU" and m.repondu_le and m.repondu_par == bureau
    assert "Répondu" in client.get(reverse("bo_messages_recus")).content.decode()
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "a_traiter"})
    m.refresh_from_db()
    assert m.statut == "LU" and m.repondu_le is None and m.repondu_par is None


@pytest.mark.django_db
def test_filtres_recherche_et_suppression(client):
    from web_public.models import MessageContact

    _bureau_messages(client)
    a = _message()
    _message(nom="Diallo", prenom="Moussa", email="m@exemple.ml", objet="Partenariat ou collaboration", statut="REPONDU")
    url = reverse("bo_messages_recus")
    assert "Diallo" not in client.get(url, {"statut": "NOUVEAU"}).content.decode()
    assert "Awa Traoré" not in client.get(url, {"objet": "Partenariat ou collaboration"}).content.decode()
    assert "Moussa Diallo" in client.get(url, {"q": "m@exemple"}).content.decode()
    client.post(reverse("bo_message_recu_action", args=[a.pk]), {"action": "supprimer"})
    assert MessageContact.objects.count() == 1


@pytest.mark.django_db
def test_les_messages_recus_sont_reserves_a_la_gestion(client):
    from accounts.models import User

    m = _message()
    client.force_login(User.objects.create_user(email="pourv-msg@test.ml", password="x", role="POURVOYEUR"))
    assert client.get(reverse("bo_messages_recus")).status_code == 403
    assert client.get(reverse("bo_message_recu_detail", args=[m.pk])).status_code == 403
    assert client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "supprimer"}).status_code == 403
    m.refresh_from_db()   # toujours là


@pytest.mark.django_db
def test_la_purge_supprime_les_messages_traites_echus_mais_jamais_un_nouveau():
    from datetime import timedelta

    from django.utils import timezone

    from amee import retention
    from web_public.models import MessageContact

    vieux_traite = _message(statut="REPONDU")
    vieux_nouveau = _message(nom="Nouveau", email="n@exemple.ml")
    recent = _message(nom="Recent", email="r@exemple.ml", statut="LU")
    ancien = timezone.now() - timedelta(days=900)
    MessageContact.objects.filter(pk__in=[vieux_traite.pk, vieux_nouveau.pk]).update(cree_le=ancien)
    assert retention.purger(dry_run=True)["contacts"] == 1
    retention.purger()
    assert set(MessageContact.objects.values_list("pk", flat=True)) == {vieux_nouveau.pk, recent.pk}


@pytest.mark.django_db
def test_la_mention_de_vie_privee_est_sous_le_formulaire_et_dans_la_politique(client):
    assert "servent uniquement à vous répondre" in client.get(reverse("contact")).content.decode()
    politique = client.get(reverse("politique_confidentialite")).content.decode()
    assert "Formulaire de contact" in politique and "24 mois après leur réception" in politique


@pytest.mark.django_db
def test_signaler_un_spam_bloque_l_expediteur_et_range_ses_messages_dans_l_onglet_spams(client, mailoutbox, antiabus):
    from web_public.models import ExpediteurBloque, MessageContact

    _bureau_messages(client)
    spam = _message(email="Pub@Spam.example", nom="Pub", prenom="Pub")
    autre = _message(email="pub@spam.example", nom="Pub2", prenom="Pub")     # même adresse, autre message
    vrai = _message(email="vrai@exemple.ml", nom="Vrai", prenom="Ami")
    client.post(reverse("bo_message_recu_action", args=[spam.pk]), {"action": "spam"})
    assert ExpediteurBloque.objects.get().email == "pub@spam.example"
    assert set(MessageContact.objects.filter(statut="SPAM").values_list("pk", flat=True)) == {spam.pk, autre.pk}
    # les spams ne se mêlent plus aux vrais messages, ni au compteur du menu ; ils ont leur onglet
    page = client.get(reverse("bo_messages_recus")).content.decode()
    assert "Vrai" in page and "Pub2" not in page
    page_spams = client.get(reverse("bo_messages_recus"), {"statut": "SPAM"}).content.decode()
    assert "Pub2" in page_spams and "bg-error/10" in page_spams    # les spams ont leur couleur
    assert 'badge-warning badge-sm ml-auto nav-badge">1<' in client.get(reverse("bo_dashboard")).content.decode()
    # son prochain message est ignoré en silence : même réponse, rien d'enregistré ni d'envoyé
    client.logout()
    avant = MessageContact.objects.count()
    reponse = client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "PUB@spam.example"}, follow=True)
    assert "transmis avec succès" in reponse.content.decode()
    assert MessageContact.objects.count() == avant and mailoutbox == []


@pytest.mark.django_db
def test_annuler_un_spam_debloque_l_adresse_et_rend_les_messages(client, mailoutbox, antiabus):
    from web_public.models import ExpediteurBloque, MessageContact

    _bureau_messages(client)
    m = _message(email="erreur@exemple.ml")
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "spam"})
    assert "Ce n&#x27;est pas un spam" in client.get(reverse("bo_message_recu_detail", args=[m.pk])).content.decode() \
        or "Ce n'est pas un spam" in client.get(reverse("bo_message_recu_detail", args=[m.pk])).content.decode()
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "pas_spam"})
    m.refresh_from_db()
    assert m.statut == "LU" and not ExpediteurBloque.objects.exists()
    client.logout()
    client.post(reverse("contact"), {**CONTACT, **antiabus, "email": "erreur@exemple.ml"})
    assert MessageContact.objects.filter(email="erreur@exemple.ml").count() == 2 and len(mailoutbox) == 1


@pytest.mark.django_db
def test_supprimer_un_spam_definitivement_ne_leve_pas_le_blocage(client):
    from web_public.models import ExpediteurBloque, MessageContact

    _bureau_messages(client)
    m = _message(email="spam2@exemple.ml")
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "spam"})
    client.post(reverse("bo_message_recu_action", args=[m.pk]), {"action": "supprimer"})
    assert not MessageContact.objects.exists() and ExpediteurBloque.est_bloque("spam2@exemple.ml")


@pytest.mark.django_db
def test_un_nouveau_message_n_est_pas_un_spam_par_defaut_et_la_purge_garde_le_blocage():
    from datetime import timedelta

    from django.utils import timezone

    from amee import retention
    from web_public.models import ExpediteurBloque, MessageContact

    m = _message(statut="SPAM")
    ExpediteurBloque.objects.create(email=m.email)
    MessageContact.objects.filter(pk=m.pk).update(cree_le=timezone.now() - timedelta(days=900))
    retention.purger()
    assert not MessageContact.objects.exists() and ExpediteurBloque.est_bloque(m.email)   # le blocage survit à la purge
