from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("roster", "0007_structure_inscription"),
    ]

    operations = [
        migrations.AddField(
            model_name="consultantprofile",
            name="reglement_version_acceptee",
            field=models.CharField(max_length=32, blank=True),
        ),
    ]
