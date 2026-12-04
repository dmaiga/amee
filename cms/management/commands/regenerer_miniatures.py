from django.core.management.base import BaseCommand

from amee.thumbnails import thumbnail_url
from cms.models import Article, Gallery, Photo


class Command(BaseCommand):
    help = "Génère les miniatures publiques manquantes sans modifier les originaux."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Remplacer les miniatures dérivées existantes")

    def handle(self, *args, **options):
        total = 0
        for model, field in ((Article, "image"), (Gallery, "cover_image"), (Photo, "image")):
            for obj in model.objects.exclude(**{field: ""}).iterator():
                image = getattr(obj, field)
                if not image:
                    continue
                for width in (96, 640):
                    thumbnail_url(image, width, force=options["force"])
                    total += 1
        self.stdout.write(self.style.SUCCESS(f"{total} miniatures vérifiées."))
