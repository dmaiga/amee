"""Retire `User.donnees_acceptees_le` : la table `Consentement` est la seule source (lot 22, nettoyage).
Une dernière recopie, sans doublon, protège les consentements enregistrés depuis la migration 0012."""
from django.db import migrations


def completer(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Consentement = apps.get_model("accounts", "Consentement")
    Profil = apps.get_model("roster", "ConsultantProfile")
    deja = set(Consentement.objects.filter(type="DONNEES").values_list("user_id", flat=True))
    for user_id, quand in User.objects.exclude(donnees_acceptees_le=None).values_list("pk", "donnees_acceptees_le"):
        if user_id not in deja:
            Consentement.objects.create(user_id=user_id, type="DONNEES", accepte_le=quand)
    deja = set(Consentement.objects.filter(type="REGLEMENT_ROSTER").values_list("user_id", flat=True))
    for user_id, quand, version in Profil.objects.exclude(reglement_accepte_le=None).values_list(
            "user_id", "reglement_accepte_le", "reglement_version_acceptee"):
        if user_id not in deja:
            Consentement.objects.create(user_id=user_id, type="REGLEMENT_ROSTER", version=version or "", accepte_le=quand)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0012_consentements_recopies"),
        ("roster", "0024_retrait_publication_publique"),
    ]
    operations = [
        migrations.RunPython(completer, migrations.RunPython.noop),
        migrations.RemoveField(model_name="user", name="donnees_acceptees_le"),
    ]
