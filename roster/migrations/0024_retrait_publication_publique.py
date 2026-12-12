from django.db import migrations


class Migration(migrations.Migration):
    """`publication_publique` est remplacé par `User.profil_prive` (lot 22). Les consentements sont déjà recopiés."""

    dependencies = [
        ("roster", "0023_niveau_langue_simple"),
        ("accounts", "0012_consentements_recopies"),
    ]
    operations = [
        migrations.RemoveField(model_name="consultantprofile", name="publication_publique"),
        migrations.RemoveField(model_name="consultantprofile", name="publication_acceptee_le"),
    ]
