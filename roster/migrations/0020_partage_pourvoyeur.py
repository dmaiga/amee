from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("roster", "0019_remove_consultantprofile_dernier_rappel_le_and_more"),
    ]

    operations = [
        migrations.RenameField(model_name="consultantexpertise", old_name="partage_client", new_name="partage_pourvoyeur"),
        migrations.RenameField(model_name="consultantsecteur", old_name="partage_client", new_name="partage_pourvoyeur"),
        migrations.RenameField(model_name="consultantlangue", old_name="partage_client", new_name="partage_pourvoyeur"),
        migrations.RenameField(model_name="consultantzonegeographique", old_name="partage_client", new_name="partage_pourvoyeur"),
        migrations.RenameField(model_name="consultantcertification", old_name="partage_client", new_name="partage_pourvoyeur"),
        migrations.RenameField(model_name="consultantexperience", old_name="partage_client", new_name="partage_pourvoyeur"),
    ]
