from django.db import migrations


class Migration(migrations.Migration):
    """Le règlement accepté est dans `accounts.Consentement` (recopié par accounts 0013)."""

    dependencies = [
        ("roster", "0024_retrait_publication_publique"),
        ("accounts", "0013_retrait_champs_consentement"),
    ]
    operations = [
        migrations.RemoveField(model_name="consultantprofile", name="reglement_accepte_le"),
        migrations.RemoveField(model_name="consultantprofile", name="reglement_version_acceptee"),
    ]
