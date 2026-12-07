"""Génère la miniature manquante des photos de profil déjà en base.

Nécessaire une seule fois après l'ajout du champ `photo_miniature`: les comptes créés
avant n'ont pas encore de miniature, celle-ci n'étant générée qu'à l'enregistrement
de `User.photo`. Idempotente: ignore les comptes qui ont déjà une miniature, sauf
avec `--force`.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from amee import uploads

User = get_user_model()


class Command(BaseCommand):
    help = "Génère la miniature des photos de profil qui n'en ont pas encore."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Régénérer aussi les miniatures déjà présentes.")

    def handle(self, *args, force=False, **options):
        candidats = User.objects.exclude(photo="")
        if not force:
            candidats = candidats.filter(photo_miniature="")

        total = 0
        for user in candidats.iterator():
            if uploads.maj_miniature(user, "photo", "photo_miniature", None if force else user.photo.name):
                user.save(update_fields=["photo_miniature"])
                total += 1
                self.stdout.write(user.email)

        self.stdout.write(self.style.SUCCESS(f"{total} miniature(s) générée(s)."))
