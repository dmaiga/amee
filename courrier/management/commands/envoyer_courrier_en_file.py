"""Envoie les e-mails déposés dans la file (`courrier.EmailEnFile`).

À planifier chaque minute (voir docs/deploy/cron.md). Quand rien n'est dû, la commande s'arrête
aussitôt; sinon elle envoie au plus un lot (réglable dans les paramètres du site) et laisse le reste
au passage suivant. Le plafond horaire de l'hébergeur (paramètres du site) borne le total.
"""
from django.core.management.base import BaseCommand

from amee.courrier import traiter_la_file


class Command(BaseCommand):
    help = "Envoie les e-mails en attente, par lots."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Compte sans envoyer.")
        parser.add_argument("--lot", type=int, default=None, help="Taille maximale du lot (sinon, paramètres du site).")

    def handle(self, *args, dry_run=False, lot=None, **options):
        envoyes, echecs, restants = traiter_la_file(lot=lot, dry_run=dry_run)
        prefixe = "Simulation : " if dry_run else ""
        self.stdout.write(self.style.SUCCESS(f"{prefixe}{envoyes} envoyé(s), {echecs} en échec, {restants} restant(s)."))
