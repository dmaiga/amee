"""Supprime les fichiers privés orphelins (vidéos en conversion abandonnée, pièces sans ligne en base) et les originaux
de vidéos en échec depuis plus de 30 jours. À planifier chaque nuit ; --dry-run pour voir sans supprimer."""
from django.core.management.base import BaseCommand

from amee import fichiers_orphelins


class Command(BaseCommand):
    help = "Supprime les fichiers privés orphelins."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Liste sans supprimer.")

    def handle(self, *args, dry_run=False, **options):
        bilan = fichiers_orphelins.purger(dry_run=dry_run)
        for chemin, raison in bilan["detail"]:
            self.stdout.write(f"{chemin} : {raison}")
        self.stdout.write(f"{bilan['orphelins']} fichier(s) orphelin(s), {bilan['echecs_video']} original(aux) de vidéo en échec ancien(s).")
        self.stdout.write(self.style.SUCCESS("Simulation terminée." if dry_run else "Purge terminée."))
