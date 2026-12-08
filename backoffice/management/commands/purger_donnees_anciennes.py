"""Supprime les données dont la durée de conservation est dépassée.

Durées réglables dans le back-office (paramètres du site, « Durées de conservation »):
messages et pièces jointes, tickets résolus, signalements classés sans suite, signalements avec
sanction (après la fin de ses effets) et notifications lues. Un bannissement, un ticket non résolu,
une enquête ouverte, une sanction en cours et une relation active ne sont jamais supprimés.

À planifier chaque jour. Utiliser --dry-run pour voir sans supprimer.
"""
from django.core.management.base import BaseCommand

from amee import retention


class Command(BaseCommand):
    help = "Supprime les données échues selon les durées de conservation du site."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Compte sans supprimer.")

    def handle(self, *args, dry_run=False, **options):
        comptes = retention.purger(dry_run=dry_run)
        for cle in retention.CLES:
            self.stdout.write(f"{comptes[cle]} {retention.LIBELLES[cle]}")
        self.stdout.write(self.style.SUCCESS("Simulation terminée." if dry_run else "Purge terminée."))
