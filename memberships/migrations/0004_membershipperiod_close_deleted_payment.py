import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("memberships", "0003_membershipperiod")]

    operations = [
        migrations.AlterField(
            model_name="membershipperiod",
            name="source_transaction",
            field=models.OneToOneField(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="periode_adhesion_emise",
                to="tresorerie.transaction",
            ),
        ),
        migrations.AlterField(
            model_name="membershipperiod",
            name="statut",
            field=models.CharField(
                choices=[
                    ("VALIDE", "Période valide"),
                    ("ANNULEE", "Période clôturée après suppression d’une écriture"),
                    ("CORRIGEE", "Période remplacée par correction"),
                ],
                default="VALIDE",
                max_length=12,
            ),
        ),
    ]
