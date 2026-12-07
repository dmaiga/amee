from django.core.management.base import BaseCommand
from cms.models import Mandat
from datetime import date

MOT_PRESIDENT_PROVISOIRE = """Chères consœurs, chers confrères,

Depuis sa création en 2016, l'AMEE rassemble les professionnels de l'évaluation environnementale et sociale du Mali autour d'une exigence commune : mettre une expertise rigoureuse au service d'un développement qui respecte les populations et les milieux dans lesquels nous intervenons.

Ce mandat poursuit ce travail de fond : renforcer la reconnaissance de notre profession, resserrer les liens de solidarité et d'échange technique entre nos membres, et faire avancer notre objectif de long terme, la création de l'Ordre des environnementalistes du Mali.

Le Président de l'AMEE"""


class Command(BaseCommand):
    help = "Seed du mandat actif 2025-2026"

    def handle(self, *args, **kwargs):

        mandat, created = Mandat.objects.get_or_create(
            nom="Mandat 2025-2026",
            defaults={
                "date_debut": date(2025, 1, 1),
                "date_fin": date(2026, 12, 31),
                "actif": True,
                "mot_president": MOT_PRESIDENT_PROVISOIRE,
            }
        )

        if created:
            self.stdout.write(self.style.SUCCESS(" Mandat créé"))
        else:
            self.stdout.write(" Mandat déjà existant")

        # Sécurité : garantir qu'il est actif
        mandat.actif = True
        mandat.save()

        self.stdout.write(self.style.SUCCESS(" Seed mandat terminé"))