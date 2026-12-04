from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from PIL import Image

from amee.thumbnails import thumbnail_url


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
