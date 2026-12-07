from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("interactions", "0004_blocage"),
    ]

    operations = [
        migrations.RemoveConstraint(model_name="demandecontact", name="unique_demande_contact_active"),
        migrations.RenameField(model_name="demandecontact", old_name="pourvoyeur", new_name="demandeur"),
        migrations.RenameField(model_name="demandecontact", old_name="consultant", new_name="destinataire"),
        migrations.AddConstraint(
            model_name="demandecontact",
            constraint=models.UniqueConstraint(
                condition=models.Q(("statut__in", ["EN_ATTENTE", "ACCEPTEE"])),
                fields=("demandeur", "destinataire"),
                name="unique_demande_contact_active",
            ),
        ),
    ]
