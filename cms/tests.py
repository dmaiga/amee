from io import BytesIO
from datetime import date

import pytest
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.urls import reverse
from PIL import Image

from accounts.models import User
from amee.thumbnails import thumbnail_url
from cms.models import BoardMembership, BoardRole, Mandat
from memberships.models import Membership


def test_miniature_ne_modifie_pas_original(tmp_path):
    storage = FileSystemStorage(location=tmp_path, base_url="/media/")
    image = Image.new("RGB", (1200, 800), "red")
    buffer = BytesIO()
    image.save(buffer, format="JPEG")
    original = buffer.getvalue()
    storage.save("public/photo.jpg", ContentFile(original))

    class Field:
        name = "public/photo.jpg"
        url = "/media/public/photo.jpg"

    field = Field()
    field.storage = storage
    assert thumbnail_url(field, 640) == "/media/public/photo.thumb-640.webp"
    assert storage.open(field.name).read() == original
    with Image.open(storage.open("public/photo.thumb-640.webp")) as thumb:
        assert thumb.width <= 640
        assert thumb.getexif() == {}


@pytest.mark.django_db
def test_mot_president_publie_seulement_apres_validation_et_revalide_apres_edition(client):
    bureau = User.objects.create_user(email="bureau@example.test", password="secret", role="BUREAU")
    compta = User.objects.create_user(email="compta@example.test", password="secret", role="COMPTA")
    membre = User.objects.create_user(email="membre@example.test", password="secret", role="MEMBER")
    adhesion = Membership.objects.create(user=membre, eligibilite_option="OPTION1")
    role = BoardRole.objects.create(titre="Président")
    mandat = Mandat.objects.create(
        nom="Mandat", date_debut=date(2026, 1, 1), date_fin=date(2027, 1, 1),
        mot_president_fr="Message officiel initial",
    )
    BoardMembership.objects.create(membership=adhesion, mandat=mandat, role=role)
    public = reverse("board_list")
    approve = reverse("mandat_approuver_mot", args=[mandat.pk])

    assert "Message officiel initial" not in client.get(public).content.decode()
    client.force_login(membre)
    assert client.post(approve).status_code == 403
    client.force_login(compta)
    assert client.get(approve).status_code == 405
    assert client.post(approve).status_code == 302
    assert "Message officiel initial" in client.get(public).content.decode()

    mandat.refresh_from_db()
    mandat.mot_president_fr = "Nouveau message officiel"
    mandat.save()
    mandat.refresh_from_db()
    assert not mandat.mot_president_approuve
    assert "Nouveau message officiel" not in client.get(public).content.decode()
    client.force_login(bureau)
    assert client.post(approve).status_code == 302
    assert "Nouveau message officiel" in client.get(public).content.decode()


@pytest.mark.django_db
def test_activer_un_mandat_desactive_le_mandat_precedent():
    ancien = Mandat.objects.create(
        nom="Ancien mandat", date_debut=date(2024, 1, 1), date_fin=date(2025, 12, 31), actif=True,
    )
    nouveau = Mandat.objects.create(
        nom="Nouveau mandat", date_debut=date(2026, 1, 1), date_fin=date(2027, 12, 31), actif=False,
    )

    nouveau.actif = True
    nouveau.save()

    ancien.refresh_from_db()
    assert ancien.actif is False


def _bureau_de(nom, debut, fin, actif=True, equipe=()):
    """Un mandat avec ses membres (des consultants, pas des comptes Bureau): renvoie (mandat, [utilisateurs])."""
    mandat = Mandat.objects.create(nom=nom, date_debut=debut, date_fin=fin, actif=actif)
    utilisateurs = []
    for i, titre in enumerate(equipe):
        user = User.objects.create_user(email=f"{nom}-{i}@example.test".replace(" ", ""), password="x", role="CONSULTANT")
        adhesion = Membership.objects.create(user=user, eligibilite_option="OPTION1")
        adhesion.statut = "VALIDE"
        adhesion.date_expiration = date(2099, 1, 1)
        adhesion.save()
        role, _ = BoardRole.objects.get_or_create(titre=titre)
        BoardMembership.objects.create(membership=adhesion, mandat=mandat, role=role)
        utilisateurs.append(User.objects.get(pk=user.pk))
    return mandat, utilisateurs


@pytest.mark.django_db
def test_le_bureau_en_place_garde_l_acces_apres_la_date_de_fin_du_mandat():
    _, (president,) = _bureau_de("M1", date(2020, 1, 1), date(2021, 1, 1), equipe=("Président",))
    assert president.est_membre_bureau_actif  # mandat échu mais reconduit de fait : rien ne coupe


@pytest.mark.django_db
def test_un_nouveau_mandat_vide_ne_ferme_pas_la_porte_a_l_ancien_bureau():
    _, (sortant,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Président",))
    nouveau, _ = _bureau_de("M2", date(2026, 1, 1), date(2027, 12, 31), actif=True)  # activé, sans membres
    assert Mandat.objects.get(pk=nouveau.pk).actif
    assert User.objects.get(pk=sortant.pk).est_membre_bureau_actif


@pytest.mark.django_db
def test_un_mandat_cloture_sans_suite_ne_ferme_pas_la_porte():
    mandat, (sortant,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Président",))
    mandat.actif = False
    mandat.save()
    assert User.objects.get(pk=sortant.pk).est_membre_bureau_actif


@pytest.mark.django_db
def test_la_main_passe_des_que_le_nouveau_bureau_est_saisi():
    _, (sortant,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Président",))
    _, (entrant,) = _bureau_de("M2", date(2026, 1, 1), date(2027, 12, 31), equipe=("Président",))
    assert User.objects.get(pk=entrant.pk).est_membre_bureau_actif
    assert not User.objects.get(pk=sortant.pk).est_membre_bureau_actif


@pytest.mark.django_db
def test_sans_aucun_mandat_ou_sans_adhesion_active_pas_d_acces():
    assert not User.objects.create_user(email="x@example.test", password="x", role="CONSULTANT").est_membre_bureau_actif
    _, (membre,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Trésorier",))
    adhesion = membre.membership
    adhesion.date_expiration = date(2020, 1, 1)
    adhesion.save()
    assert not User.objects.get(pk=membre.pk).est_membre_bureau_actif


@pytest.mark.django_db
def test_un_membre_du_bureau_en_mandat_accede_au_backoffice_et_aux_parametres(client):
    _, (membre,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Secrétaire",))
    client.force_login(membre)
    assert client.get(reverse("bo_dashboard")).status_code == 200
    assert client.get(reverse("bo_parametres")).status_code == 200
    assert client.get(reverse("bo_courrier")).status_code == 200


# --- Documents joints aux actualités -------------------------------------------------

_PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def _donnees_article(prefixe_total=0, **extra):
    donnees = {
        "titre_fr": "Atelier de juin", "titre_en": "", "type": "ACTUALITE",
        "contenu_fr": "Programme de l'atelier.", "contenu_en": "", "publie": "on",
        "documents-TOTAL_FORMS": "2", "documents-INITIAL_FORMS": "0",
        "documents-MIN_NUM_FORMS": "0", "documents-MAX_NUM_FORMS": "1000",
    }
    donnees.update(extra)
    return donnees


@pytest.mark.django_db
def test_un_document_envoye_avec_l_actualite_est_affiche_au_public(client):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Article

    admin = User.objects.create_superuser(email="gestion-docs@example.org", password="x-Secret-12345")
    client.force_login(admin)
    reponse = client.post(reverse("bo_article_create"), _donnees_article(**{
        "documents-0-titre": "Programme",
        "documents-0-fichier": SimpleUploadedFile("programme.pdf", _PDF, content_type="application/pdf"),
    }))
    assert reponse.status_code == 302
    article = Article.objects.get(titre_fr="Atelier de juin")
    assert article.documents.count() == 1
    doc = article.documents.get()
    assert doc.libelle == "Programme" and doc.extension == "PDF"

    client.logout()
    html = client.get(reverse("pub_article_detail", args=[article.slug])).content.decode()
    assert "Documents à télécharger" in html and "Programme" in html and doc.fichier.url in html


@pytest.mark.django_db
def test_un_fichier_non_autorise_est_refuse_et_l_article_n_est_pas_cree(client):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Article

    admin = User.objects.create_superuser(email="gestion-docs2@example.org", password="x-Secret-12345")
    client.force_login(admin)
    reponse = client.post(reverse("bo_article_create"), _donnees_article(**{
        "documents-0-fichier": SimpleUploadedFile("script.exe", b"MZ\x90\x00", content_type="application/octet-stream"),
    }))
    assert reponse.status_code == 200
    assert not Article.objects.filter(titre_fr="Atelier de juin").exists()


# --- Corbeille (suppression douce) et « à la une » -----------------------------------

@pytest.mark.django_db
def test_supprimer_un_article_le_met_en_corbeille_et_le_retire_du_public(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Article

    admin = User.objects.create_superuser(email="corbeille@example.org", password="x-Secret-12345")
    a = Article.objects.create(titre="À retirer", type="ACTUALITE", contenu="x", publie=True)
    client.force_login(admin)
    assert client.post(reverse("bo_article_delete", args=[a.pk])).status_code == 302
    assert not Article.objects.filter(pk=a.pk).exists()
    assert Article.tous.filter(pk=a.pk, supprime_le__isnull=False, supprime_par=admin).exists()
    assert client.get(reverse("pub_article_detail", args=[a.slug])).status_code == 404
    assert "À retirer" in client.get(reverse("bo_corbeille")).content.decode()

    client.post(reverse("bo_corbeille"), {"famille": "article", "pk": a.pk})
    assert Article.objects.filter(pk=a.pk).exists()


@pytest.mark.django_db
def test_la_suppression_en_masse_et_le_slug_ne_cassent_pas_avec_la_corbeille():
    from cms.models import Article

    a = Article.objects.create(titre="Même titre", type="ACTUALITE", contenu="x")
    Article.objects.filter(pk=a.pk).delete()
    assert Article.tous.filter(pk=a.pk).exists() and not Article.objects.filter(pk=a.pk).exists()
    b = Article.objects.create(titre="Même titre", type="ACTUALITE", contenu="y")
    assert b.slug != a.slug


@pytest.mark.django_db
def test_l_article_a_la_une_passe_en_tete_de_l_accueil_et_des_publications(client):
    from django.urls import reverse

    from cms.models import Article

    Article.objects.create(titre="Plus récent", type="ACTUALITE", contenu="x", publie=True)
    Article.objects.create(titre="Programme du colloque", type="EVENEMENT", contenu="y", publie=True,
                           a_la_une=True, date_publication=__import__("django.utils.timezone", fromlist=["x"]).now() - __import__("datetime").timedelta(days=30))
    for nom in ("acceuil", "publications"):
        reponse = client.get(reverse(nom))
        titre = reponse.context["featured_article"].titre if nom == "acceuil" else reponse.context["a_la_une"].titre
        assert titre == "Programme du colloque"
