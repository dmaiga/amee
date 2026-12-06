from django.db import migrations


EXPERTISES = [
    ("eies", "Étude d'impact environnemental et social (EIES)"),
    ("audit", "Audit environnemental"),
    ("pges", "Plan de gestion environnementale et sociale (PGES)"),
    ("ees", "Évaluation environnementale stratégique"),
    ("reinstallation", "Plan d'action de réinstallation"),
    ("participation", "Consultation et participation du public"),
    ("eau", "Eau et assainissement"),
    ("mines", "Mines et carrières"),
    ("agriculture", "Agriculture et élevage"),
    ("energie", "Énergie"),
    ("infrastructures", "Infrastructures et transport"),
    ("biodiversite", "Biodiversité et aires protégées"),
    ("climat", "Changement climatique"),
    ("pollution", "Déchets et pollution"),
    ("hse", "Hygiène sécurité et environnement (HSE)"),
    ("genre", "Genre et inclusion sociale"),
    ("suivi_evaluation", "Suivi-évaluation"),
    ("sig", "Cartographie et SIG"),
    ("normes", "Normes de la Banque mondiale et de l'IFC"),
    ("foresterie", "Foresterie"),
]

LANGUES = [
    ("fr", "Français"),
    ("en", "Anglais"),
    ("bm", "Bambara"),
    ("ar", "Arabe"),
    ("pt", "Portugais"),
    ("es", "Espagnol"),
]


def seed_catalogue(apps, schema_editor):
    alias = schema_editor.connection.alias
    Expertise = apps.get_model("roster", "Expertise")
    Langue = apps.get_model("roster", "Langue")

    for ordre, (code, libelle) in enumerate(EXPERTISES, start=1):
        Expertise.objects.using(alias).get_or_create(
            code=code,
            defaults={"libelle": libelle, "ordre": ordre, "version": 1},
        )

    for ordre, (code, libelle) in enumerate(LANGUES, start=1):
        Langue.objects.using(alias).get_or_create(
            code=code,
            defaults={"libelle": libelle, "ordre": ordre, "version": 1},
        )


class Migration(migrations.Migration):
    dependencies = [
        ("roster", "0010_catalogue_profils_repetables"),
    ]

    operations = [
        migrations.RunPython(seed_catalogue, migrations.RunPython.noop),
    ]
