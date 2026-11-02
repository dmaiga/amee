"""Lève les suspensions de consultants dont la date de fin est passée.

À planifier chaque jour (voir docs/deploy.md). Le consultant redevient visible dans le roster
et il est prévenu. Une suspension peut aussi être levée à la main depuis « Sanctions » dans le
backoffice. Les suspensions en attente de l'examen du Conseil (niveau 3) ne sont jamais levées
automatiquement.
"""
from django.core.management.base import BaseCommand

from quality_control.sanctions import lever_suspensions_echues


class Command(BaseCommand):
    help = "Lève les suspensions échues."

    def handle(self, *args, **options):
        n = lever_suspensions_echues()
        self.stdout.write(self.style.SUCCESS(f"{n} suspension(s) levée(s)."))
