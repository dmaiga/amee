from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("missions", "0005_mission_devise_mission_mode_travail_and_more"),
    ]

    operations = [
        migrations.RenameField(model_name="mission", old_name="client", new_name="pourvoyeur"),
    ]
