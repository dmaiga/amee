"""Comptes importés de l'ancienne base: photo présente, miniature absente (NULL)."""
from io import BytesIO, StringIO

import pytest
from django.core.management import call_command
from django.template import Context, Template
from PIL import Image

from accounts.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def compte_importe(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    dossier = tmp_path / "avatars" / "members"
    dossier.mkdir(parents=True)
    tampon = BytesIO()
    Image.new("RGB", (400, 300), "navy").save(tampon, "PNG")
    (dossier / "ancienne_photo.png").write_bytes(tampon.getvalue())
    user = User.objects.create_user(email="importe@test.ml", password="x", role="MEMBER", first_name="Awa", last_name="Diallo")
    # Comme l'import: photo renseignée, miniature NULL.
    User.objects.filter(pk=user.pk).update(photo="avatars/members/ancienne_photo.png", photo_miniature=None)
    return User.objects.get(pk=user.pk)


def test_l_avatar_s_affiche_sans_miniature(compte_importe):
    html = Template('{% include "web_public/components/avatar.html" with user=u size=96 %}').render(Context({"u": compte_importe}))
    assert "<img" in html and "ancienne_photo.png" in html


def test_l_avatar_sans_photo_affiche_les_initiales(db):
    user = User.objects.create_user(email="sans@test.ml", password="x", role="MEMBER", first_name="Awa", last_name="Diallo")
    html = Template('{% include "web_public/components/avatar.html" with user=u size=96 %}').render(Context({"u": user}))
    assert "AD" in html and "<img" not in html


def test_la_commande_genere_la_miniature_des_comptes_importes(compte_importe):
    sortie = StringIO()
    call_command("generer_miniatures_avatars", stdout=sortie)
    assert "1 miniature(s) générée(s)" in sortie.getvalue()
    compte_importe.refresh_from_db()
    assert compte_importe.photo_miniature
    sortie = StringIO()
    call_command("generer_miniatures_avatars", stdout=sortie)
    assert "0 miniature(s) générée(s)" in sortie.getvalue()  # idempotente


def test_la_page_de_presentation_s_affiche_avec_un_bureau_importe(client, compte_importe):
    from datetime import date

    from cms.models import BoardMembership, BoardRole, Mandat
    from memberships.models import Membership

    adhesion = Membership.objects.create(user=compte_importe, eligibilite_option="OPTION1")
    Membership.objects.filter(pk=adhesion.pk).update(statut="VALIDE", date_expiration=date(2099, 1, 1))
    mandat = Mandat.objects.create(nom="M", date_debut=date(2025, 1, 1), date_fin=date(2027, 1, 1), actif=True)
    BoardMembership.objects.create(membership=adhesion, mandat=mandat, role=BoardRole.objects.create(titre="Président"))
    reponse = client.get("/web/association/presentation/")
    assert reponse.status_code == 200
