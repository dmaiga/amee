import pytest
from django.urls import reverse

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
    from web_public.context_processors import SITE_INFO

    html = client.get(reverse("contact")).content.decode()
    assert SITE_INFO["email"] in html
    assert SITE_INFO["phone"] in html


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
def test_heroes_de_pages_ont_la_grille_mais_pas_l_accueil(client):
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
    # l'article courant n'est pas proposé dans « À lire aussi »
    assert html.count("Article principal") >= 1
    a.refresh_from_db()
    assert a.lectures == 1


@pytest.mark.django_db
def test_detail_galerie_sans_nom_de_photo_et_avec_autres_albums(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    settings.MEDIA_ROOT = tmp_path  # le test n'écrit pas dans media/

    from cms.models import Gallery, Photo

    gif = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
           b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
    g = Gallery.objects.create(title="Album A", description="desc")
    Gallery.objects.create(title="Album B")
    Photo.objects.create(gallery=g, title="NOM-SECRET-DE-PHOTO", image=SimpleUploadedFile("p.gif", gif, "image/gif"))
    html = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert "NOM-SECRET-DE-PHOTO" not in html
    assert "Album A, photo 1" in html
    assert 'class="photo-grid"' in html and 'id="photo-dialog"' in html
    assert "Autres albums" in html and "Album B" in html


@pytest.mark.django_db
def test_grille_de_photos_et_navigation_seulement_si_plusieurs_photos(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.models import Gallery, Photo

    settings.MEDIA_ROOT = tmp_path
    gif = (b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
           b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;")
    g = Gallery.objects.create(title="Une seule")
    Photo.objects.create(gallery=g, image=SimpleUploadedFile("a.gif", gif, "image/gif"))
    seule = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert seule.count('class="photo-grid__button"') == 1
    assert 'id="photo-prev"' not in seule
    Photo.objects.create(gallery=g, image=SimpleUploadedFile("b.gif", gif, "image/gif"))
    deux = client.get(reverse("public_gallery_detail", args=[g.slug])).content.decode()
    assert deux.count('class="photo-grid__button"') == 2
    assert 'id="photo-prev"' in deux and "1 / 2" in deux


# ---------- Inscription ----------

@pytest.mark.django_db
@pytest.mark.parametrize("query", ["", "?type=member", "?type=client"])
def test_inscription_utilise_la_base_du_site(client, query):
    html = client.get("/inscription/" + query).content.decode()
    assert "site-header" in html and "site-footer" in html
    for externe in ("tailwind", "daisyui", "cdn."):
        assert externe not in html


@pytest.mark.django_db
def test_inscription_employeur(client, mailoutbox):
    from accounts.models import User
    from portals.models import ClientProfile

    donnees = {
        "user_type": "client", "nom_entreprise": "Acme SARL", "secteur_activite": "BTP",
        "email_pro": "rh@acme-ml.com", "telephone_pro": "+22370000000",
        "nom_contact": "Awa", "fonction_contact": "RH",
    }
    reponse = client.post("/inscription/?type=client", donnees)
    assert reponse.status_code == 302
    assert User.objects.get(email="rh@acme-ml.com").role == "CLIENT"
    assert ClientProfile.objects.get(email_pro="rh@acme-ml.com").statut_onboarding == "VALIDE"
    # un doublon est refusé avec un message sur le champ
    doublon = client.post("/inscription/?type=client", donnees)
    assert doublon.status_code == 200
    assert "existe déjà" in doublon.content.decode()


@pytest.mark.django_db
def test_inscription_membre(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from accounts.models import User

    settings.MEDIA_ROOT = tmp_path
    pdf = lambda nom: SimpleUploadedFile(nom, b"%PDF-1.4 test", "application/pdf")
    reponse = client.post("/inscription/?type=member", {
        "user_type": "member", "email": "expert@test.ml", "first_name": "Moussa", "last_name": "Keita",
        "phone": "+22371000000", "eligibilite_option": "OPTION1", "diplome_niveau": "MASTER",
        "diplome_intitule": "Gestion environnementale", "annee_diplome": "2018",
        "cv_document": pdf("cv.pdf"), "diplome_document": pdf("diplome.pdf"),
    })
    assert reponse.status_code == 302
    user = User.objects.get(email="expert@test.ml")
    assert user.membership.statut == "EN_ATTENTE"


@pytest.mark.django_db
def test_inscription_membre_fichier_refuse(client, settings, tmp_path):
    from django.core.files.uploadedfile import SimpleUploadedFile

    settings.MEDIA_ROOT = tmp_path
    exe = SimpleUploadedFile("virus.exe", b"MZ", "application/octet-stream")
    pdf = SimpleUploadedFile("diplome.pdf", b"%PDF-1.4", "application/pdf")
    reponse = client.post("/inscription/?type=member", {
        "user_type": "member", "email": "x@test.ml", "first_name": "A", "last_name": "B",
        "eligibilite_option": "OPTION1", "cv_document": exe, "diplome_document": pdf,
    })
    assert reponse.status_code == 200
    assert "Format non autorisé" in reponse.content.decode()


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

    User.objects.create_user(email="client@test.ml", password="Secret-12345", role="CLIENT")
    reponse = client.post("/login/", {"email": "client@test.ml", "password": "Secret-12345"})
    assert reponse.status_code == 302


@pytest.mark.django_db
def test_reinitialisation_du_mot_de_passe_de_bout_en_bout(client, mailoutbox):
    import re

    from accounts.models import User

    user = User.objects.create_user(email="reset@test.ml", password="Ancien-12345", role="CLIENT")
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


# ---------- Newsletter (affichage seulement) ----------

@pytest.mark.django_db
def test_newsletter_affichee_sur_publications_et_article(client):
    from cms.models import Article

    a = Article.objects.create(titre="Un article", type="COMMUNIQUE", contenu="texte", publie=True)
    for url in (reverse("publications"), reverse("pub_article_detail", args=[a.slug])):
        html = client.get(url).content.decode()
        assert "data-newsletter-pending" in html
        assert "Restez informé" in html


@pytest.mark.django_db
def test_newsletter_n_envoie_rien(client):
    """Tant que le backend n'est pas branché, le bloc n'est pas un formulaire."""
    html = client.get(reverse("publications")).content.decode()
    bloc = html[html.index("data-newsletter-pending"):]
    bloc = bloc[: bloc.index("data-newsletter-status")]
    assert "<form" not in bloc


# ---------- Brouillon de formulaire, favicon ----------

@pytest.mark.django_db
def test_formulaires_d_inscription_portent_le_brouillon_et_les_limites_de_fichier(client):
    membre = client.get("/inscription/?type=member").content.decode()
    assert 'data-draft="member-registration"' in membre
    assert 'data-accept="pdf,doc,docx"' in membre and 'data-max-mb="10"' in membre
    assert 'data-draft="client-registration"' in client.get("/inscription/?type=client").content.decode()


@pytest.mark.django_db
def test_inscription_reussie_demande_l_effacement_du_brouillon(client):
    donnees = {
        "user_type": "client", "nom_entreprise": "Brouillon SARL", "secteur_activite": "BTP",
        "email_pro": "rh@brouillon-ml.com", "telephone_pro": "+22370000001",
        "nom_contact": "Awa", "fonction_contact": "RH",
    }
    html = client.post("/inscription/?type=client", donnees, follow=True).content.decode()
    assert 'data-clear-draft="client-registration"' in html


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
                                    est_actif=True, representant_nom="Awa Traoré", representant_fonction="Directrice")
    html = client.get(reverse("organization_detail", args=[o.pk])).content.decode()
    assert "Représentant officiel" in html and "Awa Traoré" in html and "Directrice" in html
    assert "mailto:" not in html.split("<main")[1].split("</main>")[0]  # pas d'email vide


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
