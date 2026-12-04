from django.db import migrations, models


def publier_existantes(apps, schema_editor):
    Gallery = apps.get_model("cms", "Gallery")
    Gallery.objects.update(publie=True)


class Migration(migrations.Migration):

    dependencies = [
        ("cms", "0004_mandat_mot_president_approuve_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="gallery",
            name="publie",
            field=models.BooleanField(default=False, verbose_name="Publiée"),
        ),
        migrations.RunPython(publier_existantes, migrations.RunPython.noop),
    ]
