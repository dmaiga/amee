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
def test_un_siege_au_bureau_n_ouvre_pas_la_gestion_sans_acces_du_groupe(client):
    from accounts.models import AccesGestion
    _, (membre,) = _bureau_de("M1", date(2024, 1, 1), date(2025, 12, 31), equipe=("Secrétaire",))
    client.force_login(membre)
    assert client.get(reverse("bo_dashboard")).status_code == 403
    AccesGestion.objects.create(user=membre, role="BUREAU")
    assert membre.role != "BUREAU"  # l'identité ne change pas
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


# --- Vidéos des galeries ---------------------------------------------------------------

_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x00" * 64
_WEBM = b"\x1a\x45\xdf\xa3" + b"\x00" * 64


@pytest.mark.parametrize("lien,fournisseur,embed", [
    ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=10", "youtube", "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"),
    ("https://youtu.be/dQw4w9WgXcQ?si=abc", "youtube", "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"),
    ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "youtube", "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"),
    ("https://vimeo.com/123456789", "vimeo", "https://player.vimeo.com/video/123456789"),
    ("https://vimeo.com/123456789/abcdef1234", "vimeo", "https://player.vimeo.com/video/123456789?h=abcdef1234"),
    ("https://drive.google.com/file/d/1AbCdEfGhIjKlMn/view?usp=sharing", "drive", "https://drive.google.com/file/d/1AbCdEfGhIjKlMn/preview"),
    ("https://drive.google.com/open?id=1AbCdEfGhIjKlMn", "drive", "https://drive.google.com/file/d/1AbCdEfGhIjKlMn/preview"),
])
def test_les_liens_video_acceptes_sont_integres_depuis_le_fournisseur(lien, fournisseur, embed):
    from cms.videos import analyser

    infos = analyser(lien)
    assert infos["fournisseur"] == fournisseur and infos["embed"] == embed


@pytest.mark.parametrize("lien", [
    "https://exemple.org/video.mp4", "https://evil.com/?v=dQw4w9WgXcQ", "https://youtube.com.evil.com/watch?v=dQw4w9WgXcQ",
    "javascript:alert(1)", "https://www.youtube.com/watch?v=court", "ftp://youtu.be/dQw4w9WgXcQ", "",
])
def test_les_autres_liens_sont_refuses(lien):
    from cms.videos import analyser

    with pytest.raises(ValueError):
        analyser(lien)


def _galerie():
    from cms.models import Gallery

    return Gallery.objects.create(title="Colloque", publie=True)


@pytest.mark.django_db
def test_le_formulaire_exige_un_lien_ou_un_fichier_mais_pas_les_deux():
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.forms import GalleryVideoForm

    assert not GalleryVideoForm({}, {}).is_valid()
    fichier = {"fichier": SimpleUploadedFile("a.mp4", _MP4, content_type="video/mp4")}
    assert not GalleryVideoForm({"lien": "https://youtu.be/dQw4w9WgXcQ"}, fichier).is_valid()
    assert GalleryVideoForm({"lien": "https://youtu.be/dQw4w9WgXcQ"}).is_valid()
    assert GalleryVideoForm({}, fichier).is_valid()
    refuse = GalleryVideoForm({"lien": "https://exemple.org/x"})
    assert not refuse.is_valid() and "lien" in refuse.errors


@pytest.mark.django_db
def test_le_fichier_video_est_controle_sur_son_contenu_et_sa_taille(settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.forms import GalleryVideoForm

    def form(nom, contenu):
        return GalleryVideoForm({}, {"fichier": SimpleUploadedFile(nom, contenu)})

    assert form("clip.webm", _WEBM).is_valid()
    assert not form("clip.mp4", b"MZ\x90\x00" + b"\x00" * 64).is_valid()      # exécutable renommé
    assert not form("clip.mp4", _WEBM).is_valid()                              # extension qui ment
    assert not form("clip.mov", _MP4).is_valid()                               # format non accepté
    settings.VIDEO_MAX_MB = 0
    assert not form("clip.mp4", _MP4).is_valid()                               # trop lourd


@pytest.mark.django_db
def test_ajout_d_une_video_par_lien_et_par_fichier_puis_affichage_public(client):
    from django.core.files.uploadedfile import SimpleUploadedFile
    from django.urls import reverse

    from accounts.models import User

    galerie = _galerie()
    client.force_login(User.objects.create_superuser(email="videos@example.org", password="x-Secret-12345"))
    url = reverse("gallery_detail", args=[galerie.pk])
    assert client.post(url, {"action": "video", "titre": "Ouverture", "lien": "https://youtu.be/dQw4w9WgXcQ"}).status_code == 302
    assert client.post(url, {"action": "video", "titre": "Clip",
                             "fichier": SimpleUploadedFile("clip.mp4", _MP4, content_type="video/mp4")}).status_code == 302
    assert galerie.videos.count() == 2

    client.logout()
    html = client.get(reverse("public_gallery_detail", args=[galerie.slug])).content.decode()
    assert "youtube-nocookie.com/embed/dQw4w9WgXcQ" in html and "<video" in html and "2 vidéos" in html


@pytest.mark.django_db
def test_supprimer_une_video_la_met_en_corbeille_et_elle_se_restaure(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Video

    galerie = _galerie()
    video = Video.objects.create(gallery=galerie, titre="À retirer", lien="https://youtu.be/dQw4w9WgXcQ")
    client.force_login(User.objects.create_superuser(email="videos2@example.org", password="x-Secret-12345"))
    client.post(reverse("video_delete", args=[video.pk]))
    assert not galerie.videos.exists() and Video.tous.filter(pk=video.pk).exists()
    assert "À retirer" in client.get(reverse("bo_corbeille")).content.decode()
    client.post(reverse("bo_corbeille"), {"famille": "video", "pk": video.pk})
    assert galerie.videos.count() == 1


# --- Vidéo indépendante (sans galerie) ---------------------------------------------------

@pytest.mark.django_db
def test_une_video_seule_se_cree_et_s_affiche_sur_l_accueil_et_les_publications(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Video

    client.force_login(User.objects.create_superuser(email="vseule@example.org", password="x-Secret-12345"))
    reponse = client.post(reverse("bo_video_create"), {
        "titre": "Campagne reboisement", "description": "Clip de 25 secondes", "lien": "https://youtu.be/dQw4w9WgXcQ", "publie": "on",
    })
    assert reponse.status_code == 302
    video = Video.objects.get(titre="Campagne reboisement")
    assert video.gallery is None and video.publie

    client.logout()
    for page in ("/", reverse("publications")):
        html = client.get(page).content.decode()
        assert "Campagne reboisement" in html and 'data-video-embed="https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"' in html
        assert 'id="video-dialog"' in html


@pytest.mark.django_db
def test_seules_les_videos_publiees_sont_visibles_et_celles_d_une_galerie_non_publiee_sont_masquees(client):
    from cms.models import Gallery, Video

    brouillon = Video.objects.create(titre="Brouillon", lien="https://youtu.be/aaaaaaaaaaa", publie=False)
    masquee = Video.objects.create(titre="Dans galerie cachée", lien="https://youtu.be/bbbbbbbbbbb",
                                   gallery=Gallery.objects.create(title="Privée", publie=False))
    visible = Video.objects.create(titre="Visible", lien="https://youtu.be/ccccccccccc")
    assert list(Video.publiees()) == [visible]
    html = client.get("/").content.decode()
    assert "Visible" in html and "Brouillon" not in html and "Dans galerie cachée" not in html
    assert brouillon and masquee


@pytest.mark.django_db
def test_ranger_et_sortir_une_video_d_une_galerie_sans_la_supprimer(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Gallery, Video

    galerie = Gallery.objects.create(title="Colloque", publie=True)
    video = Video.objects.create(titre="Libre", lien="https://youtu.be/dQw4w9WgXcQ")
    client.force_login(User.objects.create_superuser(email="vrange@example.org", password="x-Secret-12345"))
    client.post(reverse("gallery_detail", args=[galerie.pk]), {"action": "rattacher", "video": video.pk})
    video.refresh_from_db()
    assert video.gallery_id == galerie.pk
    client.post(reverse("video_detacher", args=[video.pk]))
    video.refresh_from_db()
    assert video.gallery_id is None and Video.objects.filter(pk=video.pk).exists()


@pytest.mark.django_db
def test_la_couverture_exige_une_galerie_dans_le_formulaire_complet():
    from cms.forms import VideoForm

    base = {"titre": "Clip", "lien": "https://youtu.be/dQw4w9WgXcQ", "publie": "on"}
    assert VideoForm(base).is_valid()
    assert not VideoForm({**base, "est_couverture": "on"}).is_valid()
    assert not VideoForm({"lien": "https://youtu.be/dQw4w9WgXcQ"}).is_valid()   # titre obligatoire hors galerie


@pytest.mark.django_db
def test_les_pages_video_du_backoffice_s_ouvrent(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Gallery, Video

    galerie = Gallery.objects.create(title="G", publie=True)
    video = Video.objects.create(titre="V", lien="https://youtu.be/dQw4w9WgXcQ")
    client.force_login(User.objects.create_superuser(email="vpages@example.org", password="x-Secret-12345"))
    for nom, args in (("bo_cms_dashboard", ()), ("bo_videos_list", ()), ("bo_video_create", ()),
                      ("bo_video_edit", (video.pk,)), ("gallery_detail", (galerie.pk,)), ("bo_corbeille", ())):
        assert client.get(reverse(nom, args=args)).status_code == 200, nom
    assert "Vidéos" in client.get(reverse("bo_cms_dashboard")).content.decode()


# --- Traitement des vidéos téléversées (ffmpeg) ------------------------------------------------

@pytest.fixture(autouse=True)
def _dossiers_temporaires(settings, tmp_path):
    """Les fichiers envoyés par les tests de ce module restent dans un dossier temporaire."""
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.PRIVATE_MEDIA_ROOT = tmp_path / "private"


class _FauxFfmpeg:
    """Remplace subprocess.run: écrit un MP4 factice à l'adresse de sortie, ou échoue."""

    def __init__(self, code=0, erreur=""):
        self.code, self.erreur, self.appels = code, erreur, []

    def __call__(self, commande, **options):
        import subprocess

        self.appels.append(commande)
        if self.code == 0:
            with open(commande[-1], "wb") as sortie:
                sortie.write(b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"\x01" * 4096)
        return subprocess.CompletedProcess(commande, self.code, stdout="", stderr=self.erreur)


def _video_en_attente():
    from django.core.files.base import ContentFile

    from cms.models import Video

    video = Video(titre="Spot", statut_traitement=Video.ATTENTE)
    video.source.save("spot.mp4", ContentFile(_MP4 + b"\x00" * 2048), save=False)
    video.save()
    return video


@pytest.mark.django_db
def test_un_envoi_avec_ffmpeg_attend_la_conversion_et_reste_invisible(settings):
    from django.core.files.uploadedfile import SimpleUploadedFile

    from cms.forms import VideoForm
    from cms.models import Video

    settings.VIDEO_TRAITEMENT = True
    settings.FFMPEG_BIN = "ffmpeg-factice"
    form = VideoForm({"titre": "Spot", "publie": "on"}, {"fichier": SimpleUploadedFile("spot.mp4", _MP4, content_type="video/mp4")})
    assert form.is_valid(), form.errors
    video = form.save()
    assert video.statut_traitement == Video.ATTENTE and video.source and not video.fichier
    assert video not in Video.publiees()


@pytest.mark.django_db
def test_la_conversion_publie_la_version_legere_et_supprime_l_original(monkeypatch, settings):
    import os

    from cms import video_traitement
    from cms.models import Video

    settings.FFMPEG_BIN = "ffmpeg-factice"
    faux = _FauxFfmpeg()
    monkeypatch.setattr(video_traitement.subprocess, "run", faux)
    video = _video_en_attente()
    chemin_original = video.source.path
    assert os.path.exists(chemin_original)

    assert video_traitement.traiter(video) is True
    video.refresh_from_db()
    assert video.statut_traitement == Video.PRET and video.fichier and not video.source
    assert os.path.exists(video.fichier.path) and not os.path.exists(chemin_original)
    assert video in Video.publiees()
    assert "scale=-2:min(720\\,ih)" in faux.appels[0] and "libx264" in faux.appels[0]


@pytest.mark.django_db
def test_une_conversion_en_echec_garde_l_original_et_peut_etre_relancee(monkeypatch, settings, client):
    import os

    from django.urls import reverse

    from accounts.models import User
    from cms import video_traitement
    from cms.models import Video

    settings.FFMPEG_BIN = "ffmpeg-factice"
    monkeypatch.setattr(video_traitement.subprocess, "run", _FauxFfmpeg(code=1, erreur="Invalid data found"))
    video = _video_en_attente()
    assert video_traitement.traiter(video) is False
    video.refresh_from_db()
    assert video.statut_traitement == Video.ECHEC and "Invalid data" in video.erreur_traitement
    assert video.source and os.path.exists(video.source.path) and video not in Video.publiees()

    client.force_login(User.objects.create_superuser(email="relance@example.org", password="x-Secret-12345"))
    assert client.post(reverse("bo_video_relancer", args=[video.pk])).status_code == 302
    video.refresh_from_db()
    assert video.statut_traitement == Video.ATTENTE


@pytest.mark.django_db
def test_la_commande_traite_les_videos_en_attente_et_ignore_les_autres(monkeypatch, settings):
    from django.core.management import call_command

    from cms import video_traitement
    from cms.models import Video

    settings.FFMPEG_BIN = "ffmpeg-factice"
    monkeypatch.setattr(video_traitement.subprocess, "run", _FauxFfmpeg())
    en_attente = _video_en_attente()
    deja_pretes = Video.objects.create(titre="Lien", lien="https://youtu.be/dQw4w9WgXcQ")
    call_command("traiter_videos")
    en_attente.refresh_from_db()
    deja_pretes.refresh_from_db()
    assert en_attente.statut_traitement == Video.PRET and deja_pretes.statut_traitement == Video.PRET


@pytest.mark.django_db
def test_un_traitement_reste_bloque_repart_en_attente(settings):
    from datetime import timedelta

    from django.utils import timezone

    from cms import video_traitement
    from cms.models import Video

    video = _video_en_attente()
    Video._base_manager.filter(pk=video.pk).update(
        statut_traitement=Video.EN_COURS, traitement_debut=timezone.now() - timedelta(hours=3))
    assert video_traitement._reprendre_les_oublies() == 1
    video.refresh_from_db()
    assert video.statut_traitement == Video.ATTENTE


@pytest.mark.django_db
def test_conversion_reelle_avec_ffmpeg_si_present(settings):
    """Test d'intégration: ignoré si ffmpeg n'est pas installé (FFMPEG_BIN ou PATH)."""
    import os
    import shutil
    import subprocess

    from cms import video_traitement
    from cms.models import Video

    binaire = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg")
    if not binaire:
        pytest.skip("ffmpeg absent")
    settings.FFMPEG_BIN = binaire
    court = settings.PRIVATE_MEDIA_ROOT / "court.mp4"
    court.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([binaire, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=25:duration=1",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:v", "libx264", "-c:a", "aac", "-shortest", str(court)], check=True)
    from django.core.files.base import ContentFile

    video = Video(titre="Réel", statut_traitement=Video.ATTENTE)
    video.source.save("court.mp4", ContentFile(court.read_bytes()), save=False)
    video.save()
    assert video_traitement.traiter(video) is True
    video.refresh_from_db()
    assert video.statut_traitement == Video.PRET and video.fichier.size > 1000 and not video.source


@pytest.mark.django_db
def test_une_video_se_met_a_la_une_depuis_la_liste_et_passe_en_tete(client):
    from django.urls import reverse

    from accounts.models import User
    from cms.models import Video

    ancienne = Video.objects.create(titre="Ancienne", lien="https://youtu.be/aaaaaaaaaaa")
    recente = Video.objects.create(titre="Récente", lien="https://youtu.be/bbbbbbbbbbb")
    assert list(Video.publiees()) == [recente, ancienne]

    client.force_login(User.objects.create_superuser(email="vune@example.org", password="x-Secret-12345"))
    reponse = client.post(reverse("bo_video_une", args=[ancienne.pk]), {"retour": "/backoffice/cms/videos/?q=Anc"})
    assert reponse.status_code == 302 and reponse.url == "/backoffice/cms/videos/?q=Anc"
    ancienne.refresh_from_db()
    assert ancienne.a_la_une and list(Video.publiees()) == [ancienne, recente]

    client.logout()
    html = client.get(reverse("public_gallery_list")).content.decode()
    assert html.index("Ancienne") < html.index("Récente") and "badge--une" in html

    client.force_login(User.objects.get(email="vune@example.org"))
    client.post(reverse("bo_video_une", args=[ancienne.pk]))          # un second clic la retire
    ancienne.refresh_from_db()
    assert not ancienne.a_la_une
    # une adresse de retour extérieure au back-office est ignorée
    assert client.post(reverse("bo_video_une", args=[ancienne.pk]), {"retour": "https://evil.example/"}).url == reverse("bo_videos_list")


# --- Lot 20 : contenus et publication -----------------------------------------------------

@pytest.fixture
def gestion(client, django_user_model):
    client.force_login(django_user_model.objects.create_superuser(email="lot20@example.org", password="x-Secret-12345"))
    return client


@pytest.mark.django_db
def test_un_article_programme_n_est_visible_qu_a_sa_date():
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Article

    futur = Article.objects.create(titre="Futur", type="ACTUALITE", contenu="x", publie=True,
                                   date_publication=timezone.now() + timedelta(days=3))
    passe = Article.objects.create(titre="Passé", type="ACTUALITE", contenu="x", publie=True,
                                   date_publication=timezone.now() - timedelta(days=3))
    sans_date = Article.objects.create(titre="Maintenant", type="ACTUALITE", contenu="x", publie=True)
    brouillon = Article.objects.create(titre="Brouillon", type="ACTUALITE", contenu="x", publie=False,
                                       date_publication=timezone.now() - timedelta(days=3))
    assert (futur.etat, passe.etat, sans_date.etat, brouillon.etat) == ("PROGRAMME", "PUBLIE", "PUBLIE", "BROUILLON")
    assert set(Article.objects.visibles()) == {passe, sans_date}
    assert not Article.objects.get(pk=brouillon.pk).publie            # un brouillon ne se publie plus tout seul
    # à l'arrivée de la date, l'article programmé devient visible sans autre action
    Article.objects.filter(pk=futur.pk).update(date_publication=timezone.now() - timedelta(minutes=1))
    assert futur in Article.objects.visibles()


@pytest.mark.django_db
def test_opportunites_et_ressources_se_programment_comme_les_articles(client):
    from datetime import timedelta

    from django.utils import timezone

    from cms.models import Opportunity, Resource

    futur = timezone.now() + timedelta(days=2)
    Opportunity.objects.create(titre="Offre bientôt", description="d", type="EMPLOI", reserve_aux_membres=False, date_publication=futur)
    Opportunity.objects.create(titre="Offre ouverte", description="d", type="EMPLOI", reserve_aux_membres=False)
    from django.core.files.base import ContentFile
    libre = Resource(titre="Guide programmé", categorie="GUIDE", reserve_aux_membres=False, date_publication=futur)
    libre.fichier.save("g.pdf", ContentFile(b"%PDF-1.4\n%%EOF\n"), save=False)
    libre.save()
    assert libre.etat == "PROGRAMME"
    html = client.get("/web/publications/").content.decode()
    assert "Offre ouverte" in html and "Offre bientôt" not in html and "Guide programmé" not in html
    assert client.get(f"/web/publications/ressources/{libre.pk}/").status_code == 404


@pytest.mark.django_db
def test_la_page_des_contenus_a_des_onglets_une_recherche_transversale_et_des_filtres(gestion):
    from django.urls import reverse

    from cms.models import Article, Gallery, Opportunity, Video

    Article.objects.create(titre="Colloque : programme", type="EVENEMENT", contenu="x", publie=True)
    Article.objects.create(titre="Brouillon colloque", type="ACTUALITE", contenu="x", publie=False)
    Opportunity.objects.create(titre="Expert colloque", description="d", type="EMPLOI")
    Gallery.objects.create(title="Photos du colloque", publie=True)
    Video.objects.create(titre="Spot colloque", lien="https://youtu.be/dQw4w9WgXcQ")
    Article.objects.create(titre="Autre sujet", type="ACTUALITE", contenu="x", publie=True)

    accueil = gestion.get(reverse("bo_cms_dashboard")).content.decode()
    for onglet in ("Articles", "Opportunités", "Ressources", "Galeries", "Vidéos"):
        assert f">{onglet} <span" in accueil
    assert "+ Nouveau" in accueil and "Contenus et publications" in accueil and "← Retour" not in accueil

    # recherche sur l'ensemble des familles
    trouve = gestion.get(reverse("bo_cms_dashboard") + "?q=colloque").content.decode()
    for titre in ("Colloque : programme", "Brouillon colloque", "Expert colloque", "Photos du colloque", "Spot colloque"):
        assert titre in trouve
    assert "Autre sujet" not in trouve
    # filtre d'état + même vocabulaire d'état et d'audience
    brouillons = gestion.get(reverse("bo_cms_dashboard") + "?etat=brouillon").content.decode()
    assert "Brouillon colloque" in brouillons and "Colloque : programme" not in brouillons
    membres = gestion.get(reverse("bo_cms_dashboard") + "?audience=membres").content.decode()
    assert "Expert colloque" in membres and "Autre sujet" not in membres
    assert "Public" in trouve and "Membres" in trouve and "Publié" in trouve and "Brouillon" in trouve


@pytest.mark.django_db
def test_chaque_liste_de_famille_a_son_retour_et_les_memes_actions(gestion):
    from django.urls import reverse

    from cms.models import Article

    Article.objects.create(titre="Un article", type="ACTUALITE", contenu="x", publie=True)
    for nom in ("bo_articles_list", "bo_opportunities_list", "bo_ressources_list", "gallery_list", "bo_videos_list"):
        html = gestion.get(reverse(nom)).content.decode()
        assert f'href="{reverse("bo_cms_dashboard")}" class="link text-sm">← Retour aux contenus et publications' in html, nom
        assert "+ Nouveau" in html, nom
    html = gestion.get(reverse("bo_articles_list")).content.decode()
    # ligne entière cliquable vers la fiche, puis icônes Modifier et Supprimer (dans cet ordre)
    article = Article.objects.get(titre="Un article")
    assert f'data-href="{reverse("bo_article_detail", args=[article.pk])}"' in html
    assert html.index('aria-label="Modifier :') < html.index('aria-label="Supprimer :')
    assert ">Voir</a>" not in html


@pytest.mark.django_db
def test_chaque_ligne_dit_de_quel_type_est_le_contenu_et_son_etat_dans_les_informations(gestion):
    from django.urls import reverse

    from cms.models import Article, Gallery, Video

    Article.objects.create(titre="Un article", type="EVENEMENT", contenu="Une description assez longue pour être raccourcie sous le titre de la ligne dans la liste", publie=True)
    Gallery.objects.create(title="Une galerie", publie=False)
    Video.objects.create(titre="Une vidéo", lien="https://youtu.be/dQw4w9WgXcQ")
    html = gestion.get(reverse("bo_cms_dashboard")).content.decode()
    assert "<th>Type</th>" in html and "<th>Informations</th>" in html
    for famille in ("Article", "Galerie", "Vidéo"):
        assert f">{famille}</span>" in html
    # l'état est dit en toutes lettres dans « Informations », sans pastille ni couleur ; icône de famille neutre
    assert "Publié · Public" in html and "Brouillon · Public" in html
    assert "h-2 w-2 rounded-full" not in html and "bg-primary/10" not in html and "text-success" not in html
    assert "Une description assez longue pour être raccourcie sous" in html and "dans la liste" not in html   # résumé coupé
    # une vidéo n'a pas de fiche : sa ligne ouvre la modification, et son lien s'ouvre à part
    video = Video.objects.get(titre="Une vidéo")
    assert f'data-href="{reverse("bo_video_edit", args=[video.pk])}"' in html


@pytest.mark.django_db
def test_l_interrupteur_a_la_une_des_articles_et_des_galeries(gestion):
    from django.urls import reverse

    from cms.models import Article, Gallery

    article = Article.objects.create(titre="Un article", type="ACTUALITE", contenu="x", publie=True)
    galerie = Gallery.objects.create(title="Une galerie", publie=True)
    reponse = gestion.post(reverse("bo_article_une", args=[article.pk]), {"retour": "/backoffice/cms/articles/?q=Un"})
    assert reponse.status_code == 302 and reponse.url == "/backoffice/cms/articles/?q=Un"
    article.refresh_from_db()
    assert article.a_la_une
    gestion.post(reverse("bo_gallery_une", args=[galerie.pk]))
    galerie.refresh_from_db()
    assert galerie.is_featured
    gestion.post(reverse("bo_article_une", args=[article.pk]))
    article.refresh_from_db()
    assert not article.a_la_une


@pytest.mark.django_db
def test_les_types_retires_ne_se_proposent_plus_mais_les_anciens_articles_les_gardent():
    from backoffice.forms import ArticleForm
    from cms.models import Article

    nouveau = dict(ArticleForm().fields["type"].choices)
    assert not {"OPPORTUNITE", "APPEL", "PARTENARIAT"} & set(nouveau) and "ACTUALITE" in nouveau
    ancien = Article.objects.create(titre="Ancien", type="APPEL", contenu="x", publie=True)
    assert "APPEL" in dict(ArticleForm(instance=ancien).fields["type"].choices)
    assert ancien.get_type_display()                      # toujours affiché


@pytest.mark.django_db
def test_l_apercu_montre_un_brouillon_sans_le_publier_ni_compter_de_lecture(gestion):
    from django.urls import reverse

    from cms.models import Article, Opportunity

    article = Article.objects.create(titre="Brouillon à relire", type="ACTUALITE", contenu="Texte du brouillon", publie=False)
    reponse = gestion.get(reverse("bo_article_apercu", args=[article.pk]))
    html = reponse.content.decode()
    assert reponse.status_code == 200 and "Texte du brouillon" in html and "Aperçu" in html and "Brouillon" in html
    assert reponse["X-Robots-Tag"].startswith("noindex")
    article.refresh_from_db()
    assert not article.publie and article.lectures == 0
    opp = Opportunity.objects.create(titre="Offre à relire", description="d", type="EMPLOI", publie=False)
    page = gestion.get(reverse("bo_opportunity_apercu", args=[opp.pk])).content.decode()
    assert "Offre à relire" in page and "Aperçu" in page
    gestion.logout()
    assert gestion.get(reverse("bo_article_apercu", args=[article.pk])).status_code == 302   # réservé à la gestion


@pytest.mark.django_db
def test_la_gouvernance_a_ses_propres_gabarits_hors_du_module_de_contenu(gestion):
    from pathlib import Path

    from django.urls import reverse

    assert gestion.get(reverse("mandat_list")).status_code == 200 and gestion.get(reverse("boardrole_list")).status_code == 200
    racine = Path(__file__).resolve().parent.parent / "backoffice" / "templates" / "backoffice"
    assert (racine / "gouvernance" / "mandat_list.html").exists() and not (racine / "cms" / "governance").exists()


@pytest.mark.django_db
def test_toutes_les_fiches_de_contenu_ont_la_meme_barre_retour_puis_modifier_puis_supprimer(gestion):
    from django.core.files.base import ContentFile
    from django.urls import reverse

    from cms.models import Article, Gallery, Opportunity, Resource

    article = Article.objects.create(titre="A", type="ACTUALITE", contenu="x", publie=True)
    opportunite = Opportunity.objects.create(titre="O", description="d", type="EMPLOI")
    ressource = Resource(titre="R", categorie="GUIDE")
    ressource.fichier.save("r.pdf", ContentFile(b"%PDF-1.4\n%%EOF\n"), save=False)
    ressource.save()
    galerie = Gallery.objects.create(title="G", publie=True)
    fiches = [
        (reverse("bo_article_detail", args=[article.pk]), "Retour aux articles"),
        (reverse("bo_opportunity_detail", args=[opportunite.pk]), "Retour aux opportunités"),
        (reverse("bo_ressource_detail", args=[ressource.pk]), "Retour aux ressources"),
        (reverse("gallery_detail", args=[galerie.pk]), "Retour aux galeries"),
    ]
    for url, retour in fiches:
        html = gestion.get(url).content.decode()
        assert html.index(retour) < html.index(">Modifier</a>") < html.index(">Supprimer</button>"), url
        assert "text-primary hover:underline" in html and "Public" in html or "Membres" in html


# ---------- Textes « en gras » copiés d'un réseau social, miniatures en arrière-plan ----------

def test_normaliser_texte_ne_touche_que_les_lettres_decoratives():
    from amee.texte import normaliser_texte

    gras = "𝟏𝐞𝐫 𝐂𝐨𝐥𝐥𝐨𝐪𝐮𝐞 𝘀𝗰𝗶𝗲𝗻𝘁𝗶𝗳𝗶𝗾𝘂𝗲"
    assert normaliser_texte(gras) == "1er Colloque scientifique"
    normal = "La 27ᵉ édition — à Bamako 🌍  ok"
    assert normaliser_texte(normal) == normal
    assert normaliser_texte("") == "" and normaliser_texte(None) is None


@pytest.mark.django_db
def test_un_titre_en_gras_unicode_est_remis_en_lettres_ordinaires():
    from cms.models import Article, Gallery

    article = Article.objects.create(titre_fr="𝐀𝐬𝐬𝐞𝐦𝐛𝐥é𝐞 𝐠é𝐧é𝐫𝐚𝐥𝐞", contenu_fr="𝗧𝗲𝘅𝘁𝗲 𝗲𝗻 𝗴𝗿𝗮𝘀")
    article.refresh_from_db()
    assert article.titre_fr == "Assemblée générale"
    assert article.contenu_fr == "Texte en gras"
    galerie = Gallery.objects.create(title="𝐀𝐥𝐛𝐮𝐦")
    galerie.refresh_from_db()
    assert galerie.title == "Album"


def _champ_image(tmp_path, nom="public/grande.jpg", taille=(1800, 1200)):
    storage = FileSystemStorage(location=tmp_path, base_url="/media/")
    buffer = BytesIO()
    Image.new("RGB", taille, "green").save(buffer, format="JPEG")
    storage.save(nom, ContentFile(buffer.getvalue()))

    class Champ:
        name = nom
        url = f"/media/{nom}"

    champ = Champ()
    champ.storage = storage
    return champ, storage


def test_miniature_en_arriere_plan_sert_l_original_puis_la_miniature(tmp_path, settings):
    import time

    from amee import thumbnails

    settings.MINIATURES_ARRIERE_PLAN = True
    champ, storage = _champ_image(tmp_path)
    # Pas d'attente : l'image d'origine est servie tout de suite…
    assert thumbnail_url(champ, 640) == "/media/public/grande.jpg"
    # …et la miniature arrive peu après.
    for _ in range(100):
        if not thumbnails._en_cours:
            break
        time.sleep(0.05)
    assert storage.exists("public/grande.thumb-640.webp") and storage.exists("public/grande.thumb-96.webp")
    assert thumbnail_url(champ, 640) == "/media/public/grande.thumb-640.webp"


def test_preparer_miniatures_cree_les_deux_tailles(tmp_path):
    from amee.thumbnails import preparer_miniatures

    champ, storage = _champ_image(tmp_path)
    preparer_miniatures(champ)  # sans arrière-plan en test
    assert storage.exists("public/grande.thumb-640.webp") and storage.exists("public/grande.thumb-96.webp")
    preparer_miniatures(champ)  # déjà prêtes : rien ne se refait


def test_adoucir_majuscules_garde_sigles_noms_propres_et_titres_normaux():
    from amee.texte import adoucir_majuscules as a

    assert a("1er COLLOQUE SCIENTIFIQUE INTERNATIONAL") == "1er colloque scientifique international"
    assert a("📢 WEBINAIRE | CE QU'IL FAUT SAVOIR !") == "📢 Webinaire | ce qu'il faut savoir !"
    assert a("RÉUNION DES EES AU MALI ET EN AFRIQUE") == "Réunion des EES au Mali et en Afrique"
    assert a("INVITATION À L'ASSEMBLÉE DE L'AMEE") == "Invitation à l'assemblée de l'AMEE"
    # titres déjà normaux ou courts : jamais modifiés
    assert a("L'AMEE participe activement à la 27ᵉ édition") == "L'AMEE participe activement à la 27ᵉ édition"
    assert a("Webinaire sur l'Evaluation Environnementale") == "Webinaire sur l'Evaluation Environnementale"
    assert a("AG") == "AG" and a("") == "" and a(None) is None


@pytest.mark.django_db
def test_un_titre_en_majuscules_est_enregistre_en_minuscules():
    from cms.models import Article

    article = Article.objects.create(titre_fr="APPEL À COMMUNICATION : DATES REPOUSSÉES", contenu_fr="TEXTE EN MAJUSCULES")
    article.refresh_from_db()
    assert article.titre_fr == "Appel à communication : dates repoussées"
    assert article.contenu_fr == "TEXTE EN MAJUSCULES"  # seuls les titres sont adoucis


def test_les_types_du_cms_finissent_par_autre():
    from cms.models import Article, Opportunity, Resource

    for choix in (Article.TYPE_CHOICES, Opportunity.TYPE_CHOICES, Resource.CATEGORIE_CHOICES):
        assert choix[-1][0] == "AUTRE" and str(choix[-1][1]) == "Autre"


@pytest.mark.django_db
def test_formulaire_video_une_seule_source_a_la_fois(client):
    gestion = User.objects.create_user(email="gestion-video@example.test", password="x", role="BUREAU", is_staff=True)
    client.force_login(gestion)
    from django.urls import reverse as r

    html = client.get(r("bo_video_create")).content.decode()
    # un seul choix de source (lien par défaut) ; lien et fichier dans deux blocs dont un seul est visible
    assert html.count("data-source-choix") >= 1
    assert '<option value="lien" selected>' in html
    assert 'data-source="lien"' in html and 'data-source="fichier" class="hidden"' in html
