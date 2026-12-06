from django.db import migrations


def normalize_closed_applications(apps, schema_editor):
    MissionApplication = apps.get_model("missions", "MissionApplication")
    MissionApplication.objects.filter(statut="TERMINEE").update(statut="RETENU")


class Migration(migrations.Migration):
    dependencies = [
        ("missions", "0002_alter_missionapplication_proposition_financiere_and_more"),
    ]

    operations = [
        migrations.RunPython(normalize_closed_applications, migrations.RunPython.noop),
    ]
