from django.db import migrations

# Liste de départ générique (docs/conception/candidature-consultant.md), à ajuster par l'équipe de gestion.
# (code, libellé, organisme)
CERTIFICATIONS = [
    ("pmp", "Gestion de projet (PMP)", "PMI"),
    ("prince2", "Gestion de projet (PRINCE2)", "AXELOS"),
    ("gcp", "Gestion du cycle de projet (GCP)", ""),
    ("suivi-evaluation", "Suivi-évaluation de projets et programmes (certification)", ""),
    ("iso-14001", "ISO 14001 : management environnemental", "ISO"),
    ("iso-45001", "ISO 45001 : santé et sécurité au travail", "ISO"),
    ("iso-9001", "ISO 9001 : management de la qualité", "ISO"),
    ("auditeur-iso", "Auditeur interne ou auditeur principal (ISO 14001, 45001, 9001)", ""),
    ("normes-sfi-banque-mondiale", "Normes de performance de la SFI (IFC) et cadre environnemental et social de la Banque mondiale", ""),
    ("eies-formation", "Évaluation d'impact environnemental et social (formation certifiante)", ""),
    ("reinstallation-evaluation-sociale", "Réinstallation involontaire et évaluation sociale (formation certifiante)", ""),
    ("hse-nebosh-iosh", "Hygiène, sécurité et environnement (HSE) : NEBOSH ou IOSH", ""),
    ("sig", "Systèmes d'information géographique (SIG : ArcGIS ou QGIS)", ""),
    ("passation-marches-bailleurs", "Passation de marchés et procédures des bailleurs (Banque mondiale, BAD, Union européenne)", ""),
    ("agrement-national-eies", "Agrément national d'expert ou de bureau d'études en évaluation environnementale (le cas échéant)", ""),
]


def seed_certifications(apps, schema_editor):
    alias = schema_editor.connection.alias
    Certification = apps.get_model("roster", "Certification")
    for ordre, (code, libelle, organisme) in enumerate(CERTIFICATIONS, start=1):
        Certification.objects.using(alias).get_or_create(
            code=code,
            defaults={"libelle": libelle, "organisme": organisme, "ordre": ordre, "version": 1},
        )


class Migration(migrations.Migration):
    dependencies = [("roster", "0021_certification_catalogue")]

    operations = [migrations.RunPython(seed_certifications, migrations.RunPython.noop)]
