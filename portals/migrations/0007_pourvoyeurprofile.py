from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("portals", "0006_migrer_secteurs_activite"),
    ]

    operations = [
        migrations.RenameModel(old_name="ClientProfile", new_name="PourvoyeurProfile"),
    ]
