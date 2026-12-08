from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("quality_control", "0004_alter_consultantfeedback_pourvoyeur"),
    ]

    operations = [
        migrations.RenameModel(old_name="Signalement", new_name="Sanction"),
        migrations.RenameField(model_name="sanction", old_name="consultant", new_name="cible"),
        migrations.RenameField(model_name="incidentreview", old_name="consultant", new_name="cible"),
    ]
