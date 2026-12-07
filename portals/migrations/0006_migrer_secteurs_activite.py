from django.db import migrations

SEED = [
    "Bureau d'études",
    "ONG / Association",
    "Entreprise privée",
    "Institution publique",
    "Bailleur de fonds / Partenaire technique et financier",
    "Agriculture",
    "Mines",
    "BTP / Infrastructures",
    "Énergie",
    "Industrie",
    "Santé",
    "Éducation",
    "Environnement et biodiversité",
]


def migrer_secteurs(apps, schema_editor):
    ClientProfile = apps.get_model("portals", "ClientProfile")
    SecteurActivitePourvoyeur = apps.get_model("portals", "SecteurActivitePourvoyeur")

    termes_par_cle = {}

    def terme_pour(libelle, ordre):
        cle = libelle.strip().lower()
        if cle in termes_par_cle:
            return termes_par_cle[cle]
        terme, _ = SecteurActivitePourvoyeur.objects.get_or_create(
            libelle__iexact=libelle.strip(),
            defaults={"libelle": libelle.strip(), "ordre": ordre},
        )
        termes_par_cle[cle] = terme
        return terme

    for ordre, libelle in enumerate(SEED):
        terme_pour(libelle, ordre)

    ordre_suivant = len(SEED)
    for profil in ClientProfile.objects.exclude(secteur_activite="").exclude(secteur_activite__isnull=True):
        libelle = profil.secteur_activite.strip()
        if not libelle:
            continue
        cle = libelle.lower()
        if cle not in termes_par_cle:
            terme = terme_pour(libelle, ordre_suivant)
            ordre_suivant += 1
        else:
            terme = termes_par_cle[cle]
        profil.secteur_activite_catalogue = terme
        profil.save(update_fields=["secteur_activite_catalogue"])


def inverser(apps, schema_editor):
    ClientProfile = apps.get_model("portals", "ClientProfile")
    SecteurActivitePourvoyeur = apps.get_model("portals", "SecteurActivitePourvoyeur")
    ClientProfile.objects.update(secteur_activite_catalogue=None)
    SecteurActivitePourvoyeur.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("portals", "0005_secteuractivitepourvoyeur_and_more"),
    ]

    operations = [
        migrations.RunPython(migrer_secteurs, inverser),
    ]
