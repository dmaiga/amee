from django.db import migrations


def normalize_known_values(apps, schema_editor):
    Mission = apps.get_model("missions", "Mission")
    IncidentReview = apps.get_model("quality_control", "IncidentReview")
    Mission.objects.filter(statut="TERMINEE ").update(statut="TERMINEE")
    IncidentReview.objects.filter(statut="EN_ANALYSE").update(statut="ANALYSE")


class Migration(migrations.Migration):
    dependencies = [
        ("workflow", "0001_initial"),
        ("missions", "0004_alter_missionapplication_statut"),
        ("quality_control", "0002_sanctions"),
    ]

    operations = [
        migrations.RunPython(normalize_known_values, migrations.RunPython.noop),
    ]
