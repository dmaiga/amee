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
