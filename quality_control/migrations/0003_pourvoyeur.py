from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("quality_control", "0002_sanctions"),
    ]

    operations = [
        migrations.RenameField(model_name="consultantfeedback", old_name="client", new_name="pourvoyeur"),
        migrations.RenameField(model_name="feedback", old_name="client", new_name="pourvoyeur"),
    ]
