"""Recopie les consentements épars dans la table `Consentement` (lot 22). Aucun nouveau consentement n'est demandé :
les comptes existants restent visibles. `donnees_acceptees_le` et les champs du règlement restent en place."""
from django.db import migrations


def recopier(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Consentement = apps.get_model("accounts", "Consentement")
    Profil = apps.get_model("roster", "ConsultantProfile")
    lignes = []
    for user_id, quand in User.objects.exclude(donnees_acceptees_le=None).values_list("pk", "donnees_acceptees_le"):
        lignes.append(Consentement(user_id=user_id, type="DONNEES", accepte_le=quand))
    for user_id, quand, version in Profil.objects.exclude(reglement_accepte_le=None).values_list(
            "user_id", "reglement_accepte_le", "reglement_version_acceptee"):
        lignes.append(Consentement(user_id=user_id, type="REGLEMENT_ROSTER", version=version or "", accepte_le=quand))
    # L'ancienne acceptation de publication du nom vaut acceptation de la règle du réseau.
    for user_id, quand in Profil.objects.exclude(publication_acceptee_le=None).values_list("user_id", "publication_acceptee_le"):
        lignes.append(Consentement(user_id=user_id, type="RESEAU", accepte_le=quand))
    Consentement.objects.bulk_create(lignes)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0011_profil_prive_consentement"),
        ("roster", "0023_niveau_langue_simple"),
    ]
    operations = [migrations.RunPython(recopier, migrations.RunPython.noop)]
