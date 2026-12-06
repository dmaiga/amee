from django.db import migrations


SECTEURS = [
    ("agriculture-elevage", "Agriculture et élevage"),
    ("eau-assainissement", "Eau et assainissement"),
    ("energie", "Énergie"),
    ("environnement-biodiversite", "Environnement et biodiversité"),
    ("infrastructures-transport", "Infrastructures et transport"),
    ("mines-industries", "Mines et industries"),
    ("sante", "Santé"),
    ("urbanisme-habitat", "Urbanisme et habitat"),
]

ZONES = [
    ("mali", "Mali", "PAYS"),
    ("afrique-ouest", "Afrique de l’Ouest", "ZONE"),
    ("afrique", "Afrique", "ZONE"),
    ("international", "International", "ZONE"),
]


def seed_catalogues(apps, schema_editor):
    alias = schema_editor.connection.alias
    Secteur = apps.get_model("roster", "SecteurActivite")
    Zone = apps.get_model("roster", "ZoneGeographique")
    for ordre, (code, libelle) in enumerate(SECTEURS, start=1):
        Secteur.objects.using(alias).get_or_create(
            code=code,
            defaults={"libelle": libelle, "ordre": ordre, "version": 1},
        )
    for ordre, (code, libelle, type_zone) in enumerate(ZONES, start=1):
        Zone.objects.using(alias).get_or_create(
            code=code,
            defaults={"libelle": libelle, "type_zone": type_zone, "ordre": ordre, "version": 1},
        )


class Migration(migrations.Migration):
    dependencies = [("roster", "0017_consultantprofile_secteurs_autres_and_more")]
    operations = [migrations.RunPython(seed_catalogues, migrations.RunPython.noop)]
