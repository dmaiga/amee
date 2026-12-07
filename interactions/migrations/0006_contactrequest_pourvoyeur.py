from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("interactions", "0005_demandecontact_demandeur_destinataire"),
    ]

    operations = [
        migrations.RenameField(model_name="contactrequest", old_name="client", new_name="pourvoyeur"),
    ]
